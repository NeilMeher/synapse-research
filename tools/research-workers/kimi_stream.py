"""Bounded SSE transport for the single approved NVIDIA Kimi text route."""
from codecs import getincrementaldecoder
from http.client import HTTPException
import json
from math import isfinite
from multiprocessing import get_context
import os
import re
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener

from provider_routes import BASE, KEY, KIMI_MODEL, NoRedirect, PhaseConnection, PhaseHandler
from provider_routes import ProviderError, TransportError, rate_limits, zero


READ_TIMEOUT = 20
HEADER_LIMIT = 45
OVERALL_MARGIN = 15
WIRE_LIMIT = 131_072
FINAL_LIMIT = 8192


class StreamConnection(PhaseConnection):
    def getresponse(self):
        sock = self.sock
        response = super().getresponse()
        # HTTPConnection may clear self.sock on Connection: close. The open
        # response file still holds the socket until its body is closed.
        if sock is not None:
            sock.settimeout(READ_TIMEOUT)
        return response


class StreamHandler(PhaseHandler):
    def https_open(self, req):
        return self.do_open(StreamConnection, req, context=self._context)


def sse_data(read_chunk):
    """Yield UTF-8 data events. A blank line is required to dispatch an event."""
    decoder = getincrementaldecoder("utf-8-sig")()
    received = 0
    pending = ""
    data = []
    while True:
        chunk = read_chunk(4096)
        received += len(chunk)
        if received > WIRE_LIMIT:
            raise TransportError("response-too-large")
        pending += decoder.decode(chunk, final=not chunk)
        # An ending CR may be followed by LF in the next block.
        carry = "\r" if chunk and pending.endswith("\r") else ""
        lines = re.split(r"\r\n|[\r\n]", pending[:-1] if carry else pending)
        pending = lines.pop() + carry
        for line in lines:
            if not line:
                if data:
                    yield "\n".join(data)
                    data.clear()
                continue
            field, _, value = line.partition(":")
            if field == "data":
                data.append(value.removeprefix(" "))
        if not chunk:
            return


def usage_fields(raw):
    counters = ("prompt_tokens", "completion_tokens", "total_tokens", "reasoning_tokens")
    usage = {name: raw[name] for name in counters if type(raw.get(name)) is int and raw[name] >= 0}
    details = raw.get("completion_tokens_details")
    if isinstance(details, dict) and type(details.get("reasoning_tokens")) is int and details["reasoning_tokens"] >= 0:
        usage["completion_tokens_details"] = {"reasoning_tokens": details["reasoning_tokens"]}
    cost = raw.get("cost")
    if cost is not None:
        if type(cost) is int or (type(cost) is float and isfinite(cost)):
            usage["cost"] = cost
        else:
            usage["cost"] = 0 if zero(cost) else "unverified"
    return usage


def assemble(read_chunk):
    """Build the runner's usual completion shape without retaining reasoning text."""
    usage = {}
    model = finish = native = None
    parts = []
    final_size = events = reasoning_deltas = 0

    def result():
        return ({"model": model, "choices": [
            {"finish_reason": finish, "native_finish_reason": native,
             "message": {"content": "".join(parts)}}
        ], "usage": usage},
                {"streamEvents": events, "reasoningDeltas": reasoning_deltas})

    for event in sse_data(read_chunk):
        if event == "[DONE]":
            if model is None or finish is None:
                break
            return result()
        chunk = json.loads(event)
        events += 1
        if not isinstance(chunk, dict) or chunk.get("error"):
            raise TransportError("invalid-api-response")
        packet_model = chunk.get("model")
        if packet_model is not None:
            if packet_model != KIMI_MODEL:
                raise TransportError("returned-model-mismatch")
            model = packet_model
        raw = chunk.get("usage")
        if raw is not None:
            if not isinstance(raw, dict):
                raise TransportError("invalid-stream-usage")
            usage.update(usage_fields(raw))
            # The ordinary runner's charge guard handles this even if the stream
            # subsequently would have ended without its final marker.
            if "cost" in usage and not zero(usage["cost"]):
                return result()

        choices = chunk.get("choices")
        if choices == []:
            continue
        if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
            raise TransportError("invalid-stream-choice")
        choice = choices[0]
        index = choice.get("index", 0)
        if type(index) is not int or index != 0 or choice.get("error") or finish is not None:
            raise TransportError("invalid-stream-choice")
        delta = choice.get("delta", {})
        if (not isinstance(delta, dict) or delta.get("role") not in (None, "assistant")
                or delta.get("tool_calls") or delta.get("function_call")):
            raise TransportError("invalid-stream-delta")
        content = delta.get("content")
        reasoning = delta.get("reasoning_content")
        if any(value is not None and not isinstance(value, str) for value in (content, reasoning)):
            raise TransportError("invalid-stream-delta")
        if reasoning:
            reasoning_deltas += 1
        if content:
            final_size += len(content.encode("utf-8"))
            if final_size > FINAL_LIMIT:
                raise TransportError("invalid-text-completion")
            parts.append(content)
        reason = choice.get("finish_reason")
        if reason is not None:
            if not isinstance(reason, str) or not reason:
                raise TransportError("invalid-stream-choice")
            finish, native = reason, choice.get("native_finish_reason")
    raise TransportError("incomplete-stream")


def _receive_stream(pipe, body, header_timeout):
    """Started by the worker only after its existing route and trial checks."""
    key = os.environ.get(KEY["nvidia"], "").strip()
    if not key:
        pipe.send(("failure", "missing-nvidia-key"))
        return
    headers = {"Authorization": "Bearer " + key, "Accept": "text/event-stream",
               "Content-Type": "application/json"}
    request = Request(BASE["nvidia"]+"/chat/completions", json.dumps(body).encode("utf-8"), headers)
    try:
        with build_opener(StreamHandler(), NoRedirect()).open(request, timeout=header_timeout) as response:
            pipe.send(("headers", response.status, rate_limits(response.headers)))
            if response.headers.get_content_type() != "text/event-stream":
                raise TransportError("unexpected-stream-content-type")
            result, diagnostics = assemble(response.read1)
            if key in result["choices"][0]["message"]["content"]:
                raise TransportError("credential-in-response")
        pipe.send(("result", result, diagnostics))
    except HTTPError as error:
        failure = ProviderError(error.code, error.headers)
        retry = failure.retry_after
        safe_headers = dict(failure.limits)
        if retry and len(retry) <= 96 and retry.isascii() and key not in retry:
            safe_headers["Retry-After"] = retry
        pipe.send(("http-error", failure.status, safe_headers))
    except TransportError as error:
        pipe.send(("failure", error.category))
    except TimeoutError:
        pipe.send(("failure", "response-body-timeout"))
    except URLError as error:
        category = "network-timeout" if isinstance(error.reason, TimeoutError) else "network-error"
        pipe.send(("failure", category))
    except HTTPException:
        pipe.send(("failure", "incomplete-http-response"))
    except OSError:
        pipe.send(("failure", "network-error"))
    except ValueError:
        pipe.send(("failure", "invalid-stream-json"))


def request_kimi(body, timeout, *, header_limit=HEADER_LIMIT):
    """Bound the entire SSE POST, including a stalled connection or trickling stream."""
    deadline = time.monotonic() + timeout + OVERALL_MARGIN
    context = get_context("spawn")
    status, limits = None, {}
    reader, writer = context.Pipe(duplex=False)
    with reader, writer:
        process = context.Process(target=_receive_stream,
                                  args=(writer, body, min(header_limit, timeout)), daemon=True)
        try:
            process.start()
        except OSError:
            process.close()
            raise TransportError("stream-worker-start-failed") from None
        writer.close()
        try:
            while time.monotonic() < deadline and reader.poll(max(0, deadline-time.monotonic())):
                try:
                    kind, *data = reader.recv()
                except EOFError:
                    raise TransportError("stream-worker-failed", status, limits) from None
                if kind == "headers":
                    status, limits = data
                elif kind == "result":
                    result, diagnostics = data
                    return result, status, limits, diagnostics
                elif kind == "http-error":
                    raise ProviderError(*data)
                elif kind == "failure":
                    raise TransportError(data[0], status, limits)
            raise TransportError("stream-overall-timeout", status, limits)
        finally:
            process.join(timeout=0.1)
            if process.is_alive():
                process.terminate()
                process.join(timeout=1)
            if process.is_alive():
                process.kill()
                process.join(timeout=1)
            if process.is_alive():
                raise TransportError("stream-worker-stop-failed", status, limits)
            process.close()
