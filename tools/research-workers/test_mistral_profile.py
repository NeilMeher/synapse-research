"""Offline tests for Mistral's NVIDIA JSON worker profile."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

import provider_routes
import worker

MODEL = provider_routes.MISTRAL_MODEL


def reply():
    return {
        "model": MODEL,
        "choices": [{"index": 0, "finish_reason": "stop", "message": {
            "role": "assistant",
            "content": '{"product":42,"code":"public-fixture"}',
            "reasoning_content": "synthetic reasoning marker",
        }}],
        "usage": {"prompt_tokens": 70, "completion_tokens": 30, "total_tokens": 100,
                  "completion_tokens_details": {"reasoning_tokens": 15}},
    }


class MistralProfileChecks(unittest.TestCase):
    def test_documented_profile_uses_only_approved_text_controls(self):
        for task_kind, reason, cap in (("smoke","none",1024),("units","none",2048),("proposal","high",4096),("proposal-direct","none",2048)):
            self.assertEqual(worker.output_budget("nvidia",task_kind,"mistral"),cap)
            body = provider_routes.payload("nvidia",MODEL,None,worker.SYNTHETIC_SMOKE,cap,task_kind=task_kind)
            expected={"model":MODEL,"messages":[{"role":"user","content":[
                {"type":"text","text":worker.SYNTHETIC_SMOKE}]}],"stream":False,"max_tokens":cap}
            if reason!="none":
                expected["reasoning_effort"]=reason
            self.assertEqual(body,expected)
            with self.assertRaisesRegex(provider_routes.Blocked,"approved task profile"):
                provider_routes.payload("nvidia",MODEL,None,"synthetic",cap+1,task_kind=task_kind)

    def test_mistral_profile_fingerprints_reasoning_and_timeout(self):
        smoke = worker.request_profile("nvidia","mistral","synthetic",1024,60)
        proposal = worker.request_profile("nvidia","mistral","synthetic",1024,60,task_kind="proposal")
        self.assertEqual((smoke["responseMode"],smoke["reasoningEffort"]),("json","none"))
        self.assertEqual((smoke["connectTimeoutSeconds"],smoke["headerTimeoutSeconds"],smoke["readTimeoutSeconds"]),
                         (10,60,60))
        self.assertEqual(proposal["reasoningEffort"],"high")
        self.assertNotEqual(proposal["requestProfileSHA256"],smoke["requestProfileSHA256"])

    def test_bounded_explicit_none_profile(self):
        profile = "proposal-explicit-none"
        body = provider_routes.payload("nvidia",MODEL,None,"synthetic",1024,task_kind=profile)
        self.assertEqual((body["stream"],body["reasoning_effort"],body["max_tokens"]), (False,"none",1024))
        explicit = worker.request_profile("nvidia","mistral","synthetic",1024,65,task_kind=profile)
        omitted = worker.request_profile("nvidia","mistral","synthetic",1024,65,task_kind="proposal-direct")
        self.assertTrue(explicit["reasoningFieldExplicit"])
        self.assertNotEqual(explicit["requestProfileSHA256"],omitted["requestProfileSHA256"])
        with self.assertRaises(provider_routes.Blocked):
            provider_routes.payload("nvidia",MODEL,None,"synthetic",1025,task_kind=profile)

    def test_hosted_proposal_uses_json_and_discards_reasoning_text(self):
        route = {"model":MODEL,"upstream":"Nvidia","endpoint":None}
        with (patch.object(worker,"preflight",return_value={"mistral":route}),
              patch.object(worker,"account",return_value=("synthetic-key",{"trialOnlyConfirmedByOwner":True})),
              patch.object(provider_routes,"request",return_value=(reply(),200,{})) as request):
            answer, receipt = worker.hosted("mistral","synthetic",75,"nvidia",True,4096,task_kind="proposal")
        request.assert_called_once()
        uri, = request.call_args.args
        self.assertEqual(uri,"https://integrate.api.nvidia.com/v1/chat/completions")
        self.assertEqual(request.call_args.kwargs["timeout"],75)
        body = request.call_args.kwargs["payload"]
        self.assertEqual((body["stream"],body["max_tokens"],body["reasoning_effort"]),(False,4096,"high"))
        self.assertEqual(json.loads(answer),{"product":42,"code":"public-fixture"})
        self.assertEqual((receipt["httpStatus"],receipt["returnedModel"],receipt["finishReason"]),([200],MODEL,"stop"))
        self.assertEqual((receipt["reasoningPresent"],receipt["reasoningTokens"],receipt["reportedCost"]),(True,15,None))
        self.assertNotIn("synthetic reasoning marker",json.dumps(receipt))

    def test_model_finish_content_and_cost_checks_fail_closed(self):
        for field, value, failure in (
            ("model","mistralai/different-model","returned-model-mismatch"),
            ("finish_reason","length","output-token-limit"),
            ("role","tool","invalid-mistral-message"),
            ("reasoning_content",[],"invalid-mistral-message"),
            ("content","synthetic-key","credential-in-response"),
            ("cost",1,"nonzero"),
        ):
            with self.subTest(field=field):
                record = deepcopy(reply())
                choice = record["choices"][0]
                if field=="model":
                    record[field]=value
                elif field=="cost":
                    record["usage"][field]=value
                elif field=="finish_reason":
                    choice[field]=value
                else:
                    choice["message"][field]=value
                with patch.object(provider_routes,"request",return_value=(record,200,{})):
                    answer, receipt = provider_routes.completion("nvidia",{"model":MODEL},"synthetic-key",
                                                                 "text",60,1024)
                self.assertIsNone(answer)
                self.assertIn(failure,json.dumps(receipt))
                self.assertNotIn("synthetic-key",json.dumps(receipt))
