import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from unittest.mock import MagicMock, patch

import provider_routes
import worker


class WorkerChecks(unittest.TestCase):
    def test_live_price_contract_fails_closed(self):
        model = worker.MODELS["lightning"]
        row = {"id":model,"owned_by":"opencode","recommended_api":"chat-completions",
               "api":{"chat-completions":{"base_url":worker.BASE_URL}},
               "cost":{"text":{"input":{"price":0,"cache":{"read":0}},"output":{"price":0}}}}
        self.assertEqual(worker.free_record("lightning",{model:row}),row)
        row["cost"]["text"]["output"]["price"]=1
        with self.assertRaises(worker.Blocked):
            worker.free_record("lightning",{model:row})
        with self.assertRaises(worker.Blocked):
            worker.free_record("kimi",{})

    def test_cooldown_applies_across_models_and_queue(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(worker,"LOCAL",Path(tmp)):
            worker.put(Path(tmp)/"reports/smoke-lightning.json",[{"retryUntil":time.time()+1000}])
            with patch.object(worker,"catalogue") as lookup:
                with self.assertRaisesRegex(worker.Blocked,"provider cooldown"):
                    worker.hosted("super","synthetic",5)
                lookup.assert_not_called()

    def test_route_payload_pins_zero_price_and_upstream(self):
        model, endpoint = provider_routes.ROUTES["openrouter"]["lightning"]
        route = {"model":model,"endpoint":endpoint}
        body = provider_routes.payload("openrouter",model,endpoint,"synthetic",8192)
        self.assertEqual(body["model"],model)
        self.assertEqual(body["max_tokens"],8192)
        self.assertEqual(worker.output_budget("openrouter","smoke"),1024)
        self.assertEqual(worker.output_budget("openrouter","units"),4096)
        self.assertEqual(worker.output_budget("nvidia","proposal"),2048)
        self.assertEqual(body["provider"]["only"],["nvidia/nvfp4"])
        self.assertFalse(body["provider"]["allow_fallbacks"])
        self.assertEqual(set(body["provider"]["max_price"].values()),{0})
        self.assertNotIn("tools",body)
        reply={"model":model,"provider":"Nvidia","usage":{"cost":0},
               "choices":[{"finish_reason":"stop","message":{"content":"{}"}}]}
        with patch.object(provider_routes,"request",return_value=(reply,200,{})):
            answer,receipt=provider_routes.completion("openrouter",route,"synthetic-key","fixture",5,8192)
            self.assertEqual((answer,receipt["reportedCost"]),("{}",0))
            for invalid in ({"cost":0.01},{"cost":0,"is_byok":True},{}):
                reply["usage"]=invalid
                answer,receipt=provider_routes.completion("openrouter",route,"synthetic-key","fixture",5,8192)
                self.assertIsNone(answer)
                self.assertIn("failure",receipt)

    def test_super_proposal_requires_reasoning_control_and_preserves_free_routing(self):
        model, endpoint = provider_routes.ROUTES["openrouter"]["super"]
        ordinary = provider_routes.payload("openrouter",model,endpoint,"text",4096)
        proposal = provider_routes.payload("openrouter",model,endpoint,"text",4096,task_kind="proposal")
        self.assertNotIn("reasoning",ordinary)
        self.assertEqual(proposal["reasoning"],{"enabled":False})
        self.assertEqual(proposal["provider"]["only"],["nvidia"])
        self.assertTrue(proposal["provider"]["require_parameters"])
        self.assertFalse(proposal["provider"]["allow_fallbacks"])
        self.assertEqual(proposal["provider"]["max_price"],ordinary["provider"]["max_price"])
        before = worker.request_profile("openrouter","super","text",4096,75)
        recovered = worker.request_profile("openrouter","super","text",4096,75,task_kind="proposal")
        self.assertNotEqual(before["requestProfileSHA256"],recovered["requestProfileSHA256"])

    def test_completion_distinguishes_length_model_and_malformed_content(self):
        model, endpoint = provider_routes.ROUTES["openrouter"]["ultra"]
        route = {"model":model,"endpoint":endpoint}
        choice = {"finish_reason":"length","native_finish_reason":"max_tokens",
                  "message":{"content":"unfinished source"}}
        reply = {"model":"nvidia/unexpected-model:free","provider":"Nvidia","id":"gen-123",
                 "choices":[choice],"usage":{"cost":0,"completion_tokens":8192,
                 "completion_tokens_details":{"reasoning_tokens":8100}}}
        with patch.object(provider_routes,"request",return_value=(reply,200,{})):
            answer,receipt=provider_routes.completion("openrouter",route,"synthetic-key","fixture",5,8192)
            self.assertIsNone(answer)
            self.assertEqual(receipt["returnedModel"],reply["model"])
            self.assertEqual(receipt["requestedModel"],model)
            self.assertEqual(receipt["finishReason"],"length")
            self.assertEqual(receipt["generationId"],"gen-123")
            self.assertEqual(receipt["reasoningTokens"],8100)
            self.assertTrue(receipt["completionAtLimit"])
            self.assertEqual(receipt["completionFailures"],["returned-model-mismatch","output-token-limit"])
            reply["model"]=model
            choice.update({"finish_reason":"stop","native_finish_reason":"stop","message":{"content":""}})
            answer,receipt=provider_routes.completion("openrouter",route,"synthetic-key","fixture",5,8192)
            self.assertIsNone(answer)
            self.assertEqual(receipt["validationFailure"],"invalid-text-completion")

    def test_timeout_phases_and_http_status_on_invalid_body(self):
        client=provider_routes.PhaseConnection("synthetic.invalid",timeout=5)
        for method, category in (("connect","connection-timeout"),("send","request-write-timeout"),
                                 ("getresponse","response-header-timeout")):
            with patch.object(provider_routes.HTTPSConnection,method,side_effect=TimeoutError):
                with self.assertRaisesRegex(provider_routes.TransportError,category):
                    getattr(client,method)(*(b"",) if method=="send" else ())
        fixture=MagicMock()
        response=fixture.open.return_value.__enter__.return_value
        response.status=200
        response.headers={}
        response.length=0
        with patch.object(provider_routes,"build_opener",return_value=fixture):
            response.read1.side_effect=[b"{invalid",b""]
            with self.assertRaises(provider_routes.TransportError) as caught:
                provider_routes.request("https://synthetic.invalid")
            self.assertEqual((caught.exception.status,caught.exception.category),(200,"invalid-json"))
            response.read1.side_effect=TimeoutError
            with self.assertRaises(provider_routes.TransportError) as caught:
                provider_routes.request("https://synthetic.invalid")
            self.assertEqual((caught.exception.status,caught.exception.category),(200,"response-body-timeout"))

    def test_repair_needs_a_changed_request_profile(self):
        model=worker.model_id("openrouter","ultra")
        saved={"provider":"openrouter","model":model,"requests":1}
        old=worker.request_profile("openrouter","ultra","synthetic",2048,75)
        repaired=worker.request_profile("openrouter","ultra","synthetic",8192,75)
        with self.assertRaisesRegex(worker.Blocked,"already failed"):
            worker.check_retry([saved],"openrouter",model,old)
        worker.check_retry([saved],"openrouter",model,repaired)
        with self.assertRaisesRegex(worker.Blocked,"already failed"):
            worker.check_retry([{**saved,**repaired}],"openrouter",model,repaired)

    def test_local_completion_preserves_blocked_worker_receipt(self):
        task={"id":"test-complete","state":"completed","localEvidence":"review.md"}
        recorded={"state":"blocked","blocker":"output-token-limit",
                  "runs":[{"requests":1,"failure":"output-token-limit"}]}
        with tempfile.TemporaryDirectory() as tmp, patch.object(worker,"LOCAL",Path(tmp)):
            report=Path(tmp)/"reports/test-complete.json"
            worker.put(report,recorded)
            _,combined=worker.task_state(task)
            self.assertEqual(combined["state"],"completed")
            self.assertEqual(combined["previousWorkerState"],"blocked")
            self.assertEqual(combined["previousWorkerBlocker"],recorded["blocker"])
            self.assertEqual(combined["runs"],recorded["runs"])
            self.assertEqual(worker.read(report),recorded)

    def test_live_budget_failure_stops_before_account_or_completion(self):
        route={"ultra":{"upstream":"Nvidia","endpoint":"nvidia",
                        "supportsMaxTokens":True,"maxCompletionTokens":2048}}
        with patch.object(worker,"preflight",return_value=route), patch.object(worker,"account") as account:
            response,receipt=worker.hosted("ultra","synthetic",75,"openrouter",False,8192)
            self.assertIsNone(response)
            self.assertEqual(receipt["requests"],0)
            self.assertEqual(receipt["stage"],"catalogue")
            account.assert_not_called()

    def test_openrouter_rejects_new_charges_and_wrong_endpoint(self):
        model, endpoint = provider_routes.ROUTES["openrouter"]["lightning"]
        prices=[{"id":model,"pricing":{"prompt":"0","completion":"0"}}]
        matching={"tag":endpoint,"provider_name":"Nvidia","status":0,
                  "pricing":{"prompt":"0","completion":"0","discount":0}}
        with patch.object(provider_routes,"request",return_value=({"data":{"endpoints":[matching]}},200,{})):
            self.assertTrue(provider_routes.openrouter_route(model,endpoint,prices)["catalogueEligible"])
            matching["pricing"]["input_cache_read"]="0.1"
            with self.assertRaises(worker.Blocked):
                provider_routes.openrouter_route(model,endpoint,prices)
            del matching["pricing"]["input_cache_read"]
            matching["tag"]="nvidia"
            with self.assertRaises(worker.Blocked):
                provider_routes.openrouter_route(model,endpoint,prices)

    def test_cooldown_and_receipts_are_provider_specific(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(worker,"LOCAL",Path(tmp)):
            worker.put(worker.smoke_path("opencode","lightning"),[
                {"model":worker.MODELS["lightning"],"passed":True,"requests":1},
                {"retryUntil":time.time()+600},
            ])
            self.assertTrue(worker.has_smoke("lightning"))
            self.assertFalse(worker.has_smoke("lightning","openrouter"))
            self.assertEqual(worker.provider_cooldown("openrouter"),0)
            worker.put(worker.smoke_path("nvidia","super"),[{"provider":"nvidia","retryUntil":time.time()+900}])
            self.assertGreater(worker.provider_cooldown("nvidia"),worker.provider_cooldown("opencode"))

    def test_auth_and_trial_checks_fail_before_transport(self):
        with patch.object(os,"environ",{"OPENROUTER_API_KEY":"","NVIDIA_API_KEY":"fixture"}), patch.object(
            provider_routes,"request"
        ) as transport:
            with self.assertRaisesRegex(worker.Blocked,"OPENROUTER_API_KEY is missing"):
                provider_routes.account("openrouter","fixture",False)
            with self.assertRaisesRegex(worker.Blocked,"trial-only"):
                provider_routes.account("nvidia","fixture",False)
            transport.assert_not_called()
        with patch.object(os,"environ",{"OPENROUTER_API_KEY":"fixture"}), patch.object(
            provider_routes,"request",return_value=({"data":{"is_free_tier":False,
                "free_model_daily_requests":{"remaining":1},"byok_usage":0}},200,{})
        ):
            with self.assertRaisesRegex(worker.Blocked,"free-tier"):
                provider_routes.account("openrouter","fixture",False)

    def test_nvidia_build_slug_and_documentation_gate(self):
        model = worker.model_id("nvidia","kimi")
        page = f"Start building with a free API endpoint {model} {provider_routes.BASE['nvidia']}"
        with patch.object(provider_routes,"request",return_value=(page,200,{})) as request:
            self.assertTrue(provider_routes.nvidia_route(model)["publicFreePrototype"])
            url = "https://build.nvidia.com/moonshotai/kimi-k3_1-pro/build"
            request.assert_called_once_with(url,as_text=True)
            for marker in ("PLAYGROUND USE ONLY","stg/"+model):
                request.return_value=(page+" "+marker,200,{})
                with self.assertRaises(worker.Blocked):
                    provider_routes.nvidia_route(model)
        self.assertEqual(worker.model_alias("nvidia",model),"kimi")
        with self.assertRaises(worker.Blocked):
            worker.model_alias("nvidia","stg/nvidia/nemotron-3.5-bolt-e4b")

    def test_nvidia_limits_are_shared_and_count_inflight_duration(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(worker,"LOCAL",Path(tmp)), patch.object(
            os,"environ",{"NVIDIA_API_KEY":"fixture"}
        ), patch.object(worker.time,"time",return_value=100_000):
            path = worker.smoke_path("nvidia","kimi")
            recent = {"provider":"nvidia","startedEpoch":99_920,"finishedEpoch":99_980,"requests":1}
            earlier = {**recent,"startedEpoch":13_500,"finishedEpoch":13_601}
            worker.put(path,[recent]*4 + [earlier]*25)
            worker.launch_allowed("nvidia","glm",True)
            worker.put(path,[recent]*5)
            with self.assertRaisesRegex(worker.Blocked,"rolling minute"):
                worker.launch_allowed("nvidia","glm",True)
            worker.put(path,[{**recent,"finishedEpoch":99_940}]*5)
            worker.launch_allowed("nvidia","glm",True)
            worker.put(path,[earlier]*30)
            with self.assertRaisesRegex(worker.Blocked,"rolling 24-hour"):
                worker.launch_allowed("nvidia","mistral",True)
            worker.put(path,[earlier]*29 + [{**earlier,"finishedEpoch":13_600}])
            worker.launch_allowed("nvidia","mistral",True)

    def test_worker_lock_rejects_a_second_worker(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(worker,"LOCAL",Path(tmp)):
            with worker.exclusive(), self.assertRaisesRegex(worker.Blocked,"Another local worker"):
                with worker.exclusive():
                    self.fail("Concurrent worker acquired the lock")

    def test_nvidia_budget_skips_only_confirmed_zero_request_preflights(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(worker,"LOCAL",Path(tmp)), patch.object(
            os,"environ",{"NVIDIA_API_KEY":"fixture"}
        ), patch.object(worker.time,"time",return_value=100_000):
            path = worker.smoke_path("nvidia","kimi")
            earlier = {"provider":"nvidia","startedEpoch":99_000,"finishedEpoch":99_050,"requests":1}
            preflight = {**earlier,"startedEpoch":99_990,"finishedEpoch":99_999,"requests":0}
            failures = [{**preflight,"stage":stage} for stage in ("catalogue","account")]
            worker.put(path,[earlier]*29 + failures)
            worker.launch_allowed("nvidia","mistral",True)

            for unresolved in ({**preflight,"requests":"pending","stage":"started"},
                               {**preflight,"requests":False,"stage":"account"},
                               {**preflight,"stage":"completion"}):
                recent = {**earlier,"finishedEpoch":99_995}
                worker.put(path,[recent]*4 + failures + [unresolved])
                with self.assertRaisesRegex(worker.Blocked,"rolling minute"):
                    worker.launch_allowed("nvidia","mistral",True)

            worker.put(path,failures + [{**preflight,"stage":"account","retryUntil":100_005}])
            with self.assertRaisesRegex(worker.Blocked,"cooldown"):
                worker.launch_allowed("nvidia","mistral",True)

    def test_model_selection_uses_smoke_and_cross_provider_family(self):
        engine={"id":"engine","worker":"ultra","models":["ultra","mistral","glm"],"counterpart":"reference"}
        reference={"id":"reference","worker":"super","state":"ready for worker"}
        with tempfile.TemporaryDirectory() as tmp, patch.object(worker,"LOCAL",Path(tmp)):
            worker.put(Path(tmp)/"reports/reference.json",{"runs":[{
                "provider":"openrouter","modelRole":"super","candidateChecked":True
            }]})
            tasks={"engine":engine,"reference":reference}
            for alias in ("ultra","glm"):
                worker.put(worker.smoke_path("nvidia",alias),[{
                    "provider":"nvidia","model":worker.model_id("nvidia",alias),"requests":1,"passed":True
                }])
            self.assertEqual(worker.select_model(engine,"nvidia",ready_tasks=tasks),"glm")
            self.assertIsNone(worker.select_model(engine,"nvidia","ultra",ready_tasks=tasks))
            self.assertIsNone(worker.select_model(engine,"nvidia","mistral",ready_tasks=tasks))

    def test_proposals_are_syntax_checked_without_execution(self):
        source="raise RuntimeError('would run at import')\n\ndef solve(data):\n    return {}\n"
        self.assertEqual(worker.proposal(source),source)
        for invalid in ("unexpected!!!","def irrelevant():\n    pass","def solve(data=None):\n    pass",
                        "async def solve(data):\n    pass"):
            with self.assertRaises(worker.Blocked):
                worker.proposal(invalid)

    def test_rejected_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            for path in ("research/evidence/result.json","tests/fixtures/../guard.json","tests/fixtures/w.env",
                         "tests/fixtures/w.json:secret","C:/work/other.json"):
                with self.assertRaises(worker.Blocked,msg=path):
                    worker.safe_target(Path(tmp),path)

    def test_approved_fixture_uses_rational_arithmetic(self):
        inputs={"cases":[{"id":"x","kw":"9","pue":"11/10","hours":"10"}]}
        self.assertEqual(worker.verify_units(inputs,'{"rows":[{"id":"x","facilityMWh":"99/1000"}]}')["rows"][0]["id"],"x")
        with self.assertRaises(worker.Blocked):
            worker.verify_units(inputs,'{"rows":[{"id":"x","facilityMWh":"0.1"}]}')

    def test_local_staging_and_resume_with_mock_reply(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo=Path(tmp)
            local=repo/".worker-local"
            board=repo/"research/task-board/queue.json"
            def git(*args):
                result=subprocess.run(["git",*args],cwd=repo,text=True,capture_output=True)
                self.assertEqual(result.returncode,0,result.stderr)
                return result.stdout.strip()
            git("init","-q")
            (repo/".gitignore").write_text("/.worker-local/\n",encoding="utf-8")
            git("add",".gitignore")
            git("-c","user.name=Fixture","-c","user.email=fixture@example.test","commit","-qm","Base")
            task={
                "revision":git("rev-parse","HEAD"),"id":"iii-c-units-pilot","state":"ready for worker","class":"E",
                "worker":"lightning","depends":[],"purpose":"synthetic mock","specification":"local-test",
                "input":"research/specifications/iii-c-units-input.json","external":"synthetic","check":"units",
                "allowed":"tests/fixtures/test-units.json","prompt":"public synthetic test","maxRuns":2,
                "timeoutSeconds":10,"handoff":"review",
            }
            source={"cases":[{"id":chr(i),"kw":str(i-96),"pue":"1","hours":"1"} for i in (97,98,99)]}
            worker.put(board,{"tasks":[task]})
            worker.put(repo/task["input"],source)
            git("add","research")
            git("-c","user.name=Fixture","-c","user.email=fixture@example.test","commit","-qm","Approve")
            fake='{"rows":[{"id":"a","facilityMWh":"1/1000"},{"id":"b","facilityMWh":"1/500"},{"id":"c","facilityMWh":"3/1000"}]}'
            with patch.multiple(worker,ROOT=repo,LOCAL=local,BOARD=board), patch.object(
                worker,"hosted",return_value=(fake,{"model":worker.MODELS["lightning"],"requests":1})
            ) as call:
                worker.put(local/"reports/smoke-lightning.json",[
                    {"passed":True,"model":worker.MODELS["lightning"],"requests":1}
                ])
                result=worker.execute(task,{task["id"]:task})
                self.assertEqual(result["state"],"awaiting scientific review",result)
                self.assertFalse((repo/task["allowed"]).exists())
                self.assertTrue((local/"worktrees"/task["id"]/task["allowed"]).exists())
                self.assertEqual(result["changedFiles"],[task["allowed"]])
                state,record=worker.task_state(task)
                record["state"]="automated checks pending"
                record["runs"].append({"requests":1,"retryUntil":time.time()+600})
                worker.put(state,record)
                checked=worker.execute(task,{task["id"]:task},resume=True)
                self.assertEqual(checked["candidateSHA256"],result["candidateSHA256"])
                call.assert_called_once()
                self.assertEqual(worker.accept_pilot(task)["state"],"approved")


if __name__=="__main__":
    unittest.main()
