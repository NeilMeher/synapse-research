import json
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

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
                return subprocess.check_output(["git",*args],cwd=repo,text=True,stderr=subprocess.STDOUT).strip()
            git("init","-q")
            (repo/".gitignore").write_text("/.worker-local/\n",encoding="utf-8")
            git("add",".gitignore")
            git("-c","user.name=Fixture","-c","user.email=fixture@example.test","commit","-qm","Base")
            task={
                "revision":git("rev-parse","HEAD"),"id":"test-units","state":"ready for worker","class":"E",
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
                worker,"hosted",return_value=(fake,{"model":"test-double","requests":0})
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


if __name__=="__main__":
    unittest.main()
