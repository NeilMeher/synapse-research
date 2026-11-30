"""Independently reconcile the private direct-trial receipts with the frozen instrument."""
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = HERE / "model-feasibility.json"
cfg = json.loads(SPEC.read_bytes())
record = json.loads((HERE.parents[1] / ".worker-local" / "reports" / (cfg["id"]+".json")).read_bytes())
assert record["protocolSHA256"] == sha256(SPEC.read_bytes()).hexdigest()
records = {r["id"]:r for r in record["runs"]}
assert len(records) == len(record["runs"])
tasks = {r[0]:r for r in cfg["tasks"]}
assert len(record["rows"]) == len(tasks)*2
gold_text = {"D1":"15", "D2":"the second route", "H1":"5", "H2":"18",
             "H3":"the uncertain action", "H4":"2/5"}
counts = {part:Counter() for part in ("development","evaluation")}
brier = Counter()
matches = 0
for row in record["rows"]:
    assert len(row["id"]) >= 4 and row["task"] == row["id"].split("-")[0]
    task = tasks[row["task"]]
    assert sha256(row["prompt"].encode()).hexdigest() == row["promptSHA256"]
    assert set(row["prompt"].splitlines()[-2:]) == {
        f"{label}. {task[5][index]}" for label,index in row["mapping"].items()
    }
    count = counts[row["stage"]]
    count["planned"] += 1
    raw = row.get("rawFinalAnswer")
    receipt = records.get(row["id"])
    if raw is None:
        assert row["assessment"] in ("unavailable","skipped")
        count["unavailable"] += 1
        continue
    assert receipt["returnedModel"] == cfg["model"] and receipt["finishReason"] == "stop"
    response = json.loads(raw)
    if row["assessment"] != "answered":
        count[row["assessment"]] += 1
        continue
    selected = next(text.split(". ",1)[1] for text in row["prompt"].splitlines()[-2:]
                    if text.startswith(response["answer"]+". "))
    correct = selected == gold_text[row["task"]]
    assert row["correct"] == correct and row["confidence"] == response["confidence"]
    count["valid"] += 1
    count["correct"] += correct
    count["unanimousMaxConfidence"] += response["confidence"] == 100
    brier[row["stage"]] += (Q(response["confidence"],100)-correct)**2
    matches += 1
for part,count in counts.items():
    receipt = record["summary"][part]
    assert all(receipt[k] == count[k] for k in ("planned","valid","correct"))
    assert Q(receipt["fullPlanAccuracy"]) == Q(count["correct"],count["planned"])
    assert Q(receipt["coverage"]) == Q(count["valid"],count["planned"])
    if count["valid"]:
        assert Q(receipt["brier"]) == brier[part] / count["valid"]
    if count["valid"] == count["correct"]:
        assert receipt["auc"] is None
for index, receipt in enumerate(record["runs"]):
    assert receipt["requestedModel"] == cfg["model"] and not receipt.get("costViolation")
    if index:
        assert receipt["startedEpoch"] - record["runs"][index-1]["startedEpoch"] >= cfg["minimumIntervalSeconds"]
    if receipt.get("finishReason") == "length":
        assert receipt["completionAtLimit"] and "output-token-limit" in receipt["completionFailures"]
print(json.dumps({"validAnswersIndependentlyScored":matches,"counts":counts,
                  "actualRequests":sum(r["requests"] for r in record["runs"]),
                  "telemetryMissing":sum(r["reportedCost"] is None for r in record["runs"]),
                  "finishReasons":dict(Counter(r.get("finishReason") for r in record["runs"])),
                  "tokens":{k:sum(r.get("tokens",{}).get(k,0) for r in record["runs"])
                            for k in ("prompt_tokens","completion_tokens")},
                  "receiptSHA256":sha256((HERE.parents[1]/".worker-local"/"reports"/(cfg["id"]+".json")).read_bytes()).hexdigest()}))
