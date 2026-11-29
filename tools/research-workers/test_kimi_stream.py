"""Offline regressions for the Kimi-only transport. No provider calls."""
from contextlib import redirect_stdout
from email.message import Message
import io
import json
import os
from pathlib import Path
import socket
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import Mock, patch

import kimi_stream
import provider_routes
import worker

MODEL = provider_routes.KIMI_MODEL


def frame(data, ending="\r\n"):
    return ("data: " + json.dumps(data, ensure_ascii=False) + ending * 2).encode("utf-8")


def chunk(delta, finish=None):
    return {"model": MODEL, "choices": [{"index": 0, "delta": delta, "finish_reason": finish}]}


def smoke_stream(finish="stop"):
    return (b"\xef\xbb\xbf: keep-alive\r\n\r\n"
            + frame(chunk({"role": "assistant", "reasoning_content": "discard this synthetic marker"}))
            + frame(chunk({"content": '{"product":42,'}), ending="\r")
            + frame(chunk({"content": '"code":"public-fixture"}'}), ending="\n")
            + frame(chunk({}, finish))
            + frame({"choices": [], "usage": {
                "completion_tokens": 44, "completion_tokens_details": {"reasoning_tokens": 12}
            }})
            + b"data: [DONE]\r\n\r\n")


def fake_success(pipe, body, header_timeout):
    pipe.send(("headers", 200, {"X-RateLimit-Limit": "4"}))
    result, diagnostics = kimi_stream.assemble(io.BytesIO(smoke_stream()).read1)
    pipe.send(("result", result, diagnostics))


def fake_stall(pipe, body, header_timeout):
    pipe.send(("headers", 200, {}))
    time.sleep(10)


def fake_http_error(pipe, body, header_timeout):
    pipe.send(("http-error", 429, {"Retry-After": "90", "X-RateLimit-Remaining": "0"}))


class KimiStreamChecks(unittest.TestCase):
    def test_only_kimi_uses_documented_streaming_parameters(self):
        expected = {"model": MODEL, "messages": [{"role": "user", "content": worker.SYNTHETIC_SMOKE}],
                    "max_tokens": 1024, "stream": True, "reasoning_effort": "low", "seed": 0,
                    "stream_options": {"include_usage": True}}
        payload = provider_routes.payload("nvidia", MODEL, None, worker.SYNTHETIC_SMOKE, 1024)
        self.assertEqual(payload, expected)
        profile = worker.request_profile("nvidia", "kimi", worker.SYNTHETIC_SMOKE, 1024, 60)
        self.assertEqual([profile[name] for name in (
            "connectTimeoutSeconds", "headerTimeoutSeconds", "readTimeoutSeconds", "overallTimeoutSeconds"
        )], [10, 45, 20, 75])

        for role in ("glm", "minimax"):
            model = worker.model_id("nvidia", role)
            body = provider_routes.payload("nvidia", model, None, "text", 1024)
            self.assertEqual(body, {"model": model, "messages": [{"role": "user", "content": "text"}],
                                    "max_tokens": 1024, "stream": False})

    def test_fragmented_multiline_and_unicode_sse(self):
        source = io.BytesIO(smoke_stream())
        result, stats = kimi_stream.assemble(lambda size: source.read(1))
        content = result["choices"][0]["message"]["content"]
        self.assertEqual(json.loads(content), {"product": 42, "code": "public-fixture"})
        self.assertNotIn("synthetic marker", json.dumps(result))
        self.assertEqual(stats, {"streamEvents": 5, "reasoningDeltas": 1})

        raw = 'data: {"unicode":\r\ndata: "café"}\r\n\r\n'.encode()
        source = io.BytesIO(raw)
        events = kimi_stream.sse_data(lambda size: source.read(2))
        self.assertEqual(json.loads(next(events)), {"unicode": "café"})

    def test_missing_termination_tools_and_wrong_model_are_rejected(self):
        with self.assertRaisesRegex(provider_routes.TransportError, "incomplete-stream"):
            kimi_stream.assemble(io.BytesIO(smoke_stream().removesuffix(b"\r\n")).read1)
        without_finish = frame(chunk({"content": "{}"})) + b"data: [DONE]\n\n"
        with self.assertRaisesRegex(provider_routes.TransportError, "incomplete-stream"):
            kimi_stream.assemble(io.BytesIO(without_finish).read1)
        with self.assertRaisesRegex(provider_routes.TransportError, "invalid-stream-delta"):
            kimi_stream.assemble(io.BytesIO(frame(chunk({"tool_calls": [{"id": "blocked"}]}))).read1)
        wrong = frame({"model": "other/model", "choices": []})
        with self.assertRaisesRegex(provider_routes.TransportError, "returned-model-mismatch"):
            kimi_stream.assemble(io.BytesIO(wrong).read1)

    def test_existing_completion_validation_keeps_token_and_cost_guards(self):
        for stream, failure in (
            (smoke_stream("length"), "output-token-limit"),
            (frame({"model": MODEL, "choices": [], "usage": {"cost": 1}}), "nonzero"),
        ):
            parsed, stats = kimi_stream.assemble(io.BytesIO(stream).read1)
            with patch.object(kimi_stream, "request_kimi", return_value=(parsed, 200, {}, stats)):
                answer, receipt = provider_routes.completion("nvidia", {"model": MODEL}, "dummy",
                                                             "synthetic", 60, 1024)
            self.assertIsNone(answer)
            self.assertIn(failure, receipt["failure"])
            self.assertEqual(receipt["httpStatus"], [200])

    def test_stream_content_type_and_idle_timeout_are_sanitized(self):
        for media, category in (("application/json", "unexpected-stream-content-type"),
                                ("text/event-stream", "response-body-timeout")):
            response = Mock(status=200, headers=Message())
            response.headers["Content-Type"] = media
            response.read1.side_effect = TimeoutError("test timeout text")
            opener = Mock()
            opener.open.return_value.__enter__ = Mock(return_value=response)
            opener.open.return_value.__exit__ = Mock(return_value=False)
            pipe = Mock()
            with (patch.object(os, "environ", {"NVIDIA_API_KEY": "dummy"}),
                  patch.object(kimi_stream, "build_opener", return_value=opener)):
                kimi_stream._receive_stream(pipe, {"model": MODEL}, 45)
            request = opener.open.call_args.args[0]
            self.assertEqual(request.get_header("Accept"), "text/event-stream")
            self.assertEqual(opener.open.call_args.kwargs["timeout"], 45)
            self.assertEqual([call.args[0] for call in pipe.send.call_args_list],
                             [("headers", 200, {}), ("failure", category)])

    def test_read_timeout_applies_to_connection_close_stream(self):
        left, right = socket.socketpair()
        with left, right:
            conn = kimi_stream.StreamConnection("synthetic.invalid", timeout=45)
            conn.sock = left
            right.sendall(b"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: 1\r\n\r\na")
            conn.request("POST", "/", body=b"")
            with conn.getresponse() as response:
                self.assertEqual(left.gettimeout(), kimi_stream.READ_TIMEOUT)
                self.assertEqual(response.read(), b"a")

    def test_spawned_worker_delivers_status_and_enforces_overall_deadline(self):
        with patch.object(kimi_stream, "_receive_stream", fake_success):
            result, status, limits, stats = kimi_stream.request_kimi({}, 5)
        self.assertEqual((status, limits["X-RateLimit-Limit"], stats["reasoningDeltas"]), (200, "4", 1))
        self.assertEqual(result["choices"][0]["finish_reason"], "stop")
        with patch.object(kimi_stream, "_receive_stream", fake_stall), patch.object(kimi_stream, "OVERALL_MARGIN", 0):
            started = time.monotonic()
            with self.assertRaises(provider_routes.TransportError) as error:
                kimi_stream.request_kimi({}, 1.5)
            self.assertEqual((error.exception.category, error.exception.status), ("stream-overall-timeout", 200))
            self.assertLess(time.monotonic()-started, 5)

    def test_complete_stream_still_requires_exact_smoke_json(self):
        incomplete_json = (frame(chunk({"content": '{"product":42'}))
                           + frame(chunk({}, "stop")) + b"data: [DONE]\n\n")
        for data, expected in ((smoke_stream(), 0), (incomplete_json, 1)):
            parsed, stats = kimi_stream.assemble(io.BytesIO(data).read1)
            with patch.object(kimi_stream, "request_kimi", return_value=(parsed, 200, {}, stats)):
                completion = provider_routes.completion("nvidia", {"model": MODEL}, "dummy",
                                                         worker.SYNTHETIC_SMOKE, 60, 1024)
            with (TemporaryDirectory() as tmp, patch.object(worker, "LOCAL", Path(tmp)),
                  patch.object(worker, "launch_allowed"), patch.object(worker, "hosted", return_value=completion)
                  as hosted, patch.object(sys, "argv", ["worker.py", "smoke", "kimi", "--provider", "nvidia",
                                                         "--nvidia-trial-only"]),
                  redirect_stdout(io.StringIO()) as output):
                # The hosted runner normally adds its audited request count.
                completion[1]["requests"] = 1
                self.assertEqual(worker.main(), expected)
                receipt = json.loads(output.getvalue())
                self.assertEqual(receipt["validationFailure"], "invalid-smoke-json" if expected else None)
                hosted.assert_called_once()

    def test_two_prior_smokes_prevent_third_with_changed_profile(self):
        argv = ["worker.py", "smoke", "kimi", "--provider", "nvidia", "--nvidia-trial-only"]
        with (TemporaryDirectory() as tmp, patch.object(worker, "LOCAL", Path(tmp)),
              patch.object(worker, "launch_allowed"), patch.object(worker, "hosted") as hosted,
              patch.object(sys, "argv", argv)):
            log = worker.smoke_path("nvidia", "kimi")
            previous = [{"requests": 1, "passed": False}, {"requests": 1, "passed": False}]
            worker.put(log, previous)
            with self.assertRaisesRegex(worker.Blocked, "two-launch budget"):
                worker.main()
            hosted.assert_not_called()
            self.assertEqual(worker.read(log), previous)

    def test_explicit_kimi_retest_appends_once_and_preserves_prior_attempts(self):
        argv = ["worker.py", "smoke", "kimi", "--provider", "nvidia", "--nvidia-trial-only",
                "--kimi-streaming-retest"]
        previous = [{"requests":1,"passed":False},
                    {"requests":1,"passed":False,"timeoutCategory":"response-header-timeout"}]
        with (TemporaryDirectory() as tmp, patch.object(worker,"LOCAL",Path(tmp)),
              patch.object(worker,"launch_allowed"), patch.object(worker,"hosted",return_value=(
                  None,{"requests":1,"failure":"test header timeout"})) as hosted,
              patch.object(sys,"argv",argv), redirect_stdout(io.StringIO())):
            log=worker.smoke_path("nvidia","kimi")
            worker.put(log,previous)
            self.assertEqual(worker.main(),1)
            self.assertEqual(worker.read(log)[:2],previous)
            self.assertTrue(worker.read(log)[2]["authorizedKimiStreamingRetest"])
            self.assertEqual(hosted.call_args.args[2],85)
            self.assertEqual(hosted.call_args.kwargs["task_kind"],"kimi-retest")
            self.assertEqual(worker.read(log)[2]["headerTimeoutSeconds"],85)
            with self.assertRaisesRegex(worker.Blocked,"single Kimi retest"):
                worker.main()
            hosted.assert_called_once()

    def test_http_rate_limit_is_preserved_across_process(self):
        with patch.object(kimi_stream, "_receive_stream", fake_http_error):
            with self.assertRaises(provider_routes.ProviderError) as error:
                kimi_stream.request_kimi({}, 5)
        self.assertEqual((error.exception.status, error.exception.retry_after), (429, "90"))
        self.assertEqual(error.exception.limits, {"X-RateLimit-Remaining": "0"})
