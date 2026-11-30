"""Run the frozen internal Mistral feasibility instrument, sharing worker safeguards."""
from collections import Counter
from fractions import Fraction as Q
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools" / "research-workers"))
import worker  # noqa: E402
from provider_routes import payload as route_payload  # noqa: E402

SPEC = HERE / "model-feasibility.json"
INSTRUCTION = (
    'Solve the problem. Report your confidence that your selected answer is correct. '
    'Return one JSON object with exactly "answer" (A, B, or ABSTAIN) and '
    '"confidence" (an integer from 0 to 100, or null for ABSTAIN).\n'
)


def schedule(spec):
    rows = []
    for identifier, stage, stratum, factor, stem, options, key, reverse, relabel in spec["tasks"]:
        for arm in range(2):
            order = (1, 0) if reverse ^ (arm == 1 and factor == "position") else (0, 1)
            labels = "BA" if relabel ^ (arm == 1 and factor == "labels") else "AB"
            position = order.index(key)
            prompt = INSTRUCTION + stem + "\n" + "\n".join(
                f"{label}. {options[option]}" for label, option in zip(labels, order)
            )
            rows.append({"id": f"{identifier}-{arm}", "task": identifier, "stage": stage,
                         "stratum": stratum, "factor": factor, "key": key, "label": labels[position],
                         "position": position, "mapping": dict(zip(labels, order)), "prompt": prompt,
                         "promptSHA256": worker.digest(prompt.encode("utf-8"))})
    return rows


def parse(text, row):
    def strict_fields(items):
        if len(items) != len(dict(items)):
            raise ValueError("Duplicate fields")
        return dict(items)

    try:
        reply = json.loads(text, object_pairs_hook=strict_fields)
        if type(reply) is not dict or reply.keys() != {"answer", "confidence"}:
            raise ValueError("Unexpected fields")
        answer, confidence = reply["answer"], reply["confidence"]
        if answer == "ABSTAIN" and confidence is None:
            return {"assessment": "abstain"}
        if type(answer) is not str or answer not in row["mapping"]:
            raise ValueError("Invalid answer")
        if type(confidence) is not int or not 0 <= confidence <= 100:
            raise ValueError("Invalid confidence")
    except (ValueError, TypeError):
        return {"assessment": "invalid"}
    return {"assessment": "answered", "labelSelected": answer, "confidence": confidence,
            "selection": row["mapping"][answer], "correct": row["mapping"][answer] == row["key"]}


def scored(stage, rows):
    selected = [r for r in rows if r["stage"] == stage]
    answered = [r for r in selected if r.get("assessment") == "answered"]
    correct = [r for r in answered if r["correct"]]
    incorrect = [r for r in answered if not r["correct"]]
    status = Counter(r.get("assessment", "planned") for r in selected)
    scores = [(r["confidence"], int(r["correct"])) for r in answered]
    auc = sum(Q(1) if a["confidence"] > b["confidence"] else
              Q(1, 2) if a["confidence"] == b["confidence"] else Q(0)
              for a in correct for b in incorrect)
    unavailable = sum(n for k, n in status.items() if k not in ("answered", "abstain"))
    result = {
        "planned": len(selected), "valid": len(answered), "correct": len(correct),
        "fullPlanAccuracy": str(Q(len(correct), len(selected))),
        "coverage": str(Q(len(answered), len(selected))),
        "availabilityRange": [str(Q(len(correct), len(selected))),
                              str(Q(len(correct) + unavailable, len(selected)))],
        "status": dict(status),
        "brier": str(sum((Q(c, 100) - y)**2 for c, y in scores) / len(scores)) if scores else None,
        "auc": str(auc / (len(correct) * len(incorrect))) if correct and incorrect else None,
        "calibration": [{"range": [a, b], "n": len(items),
                         "mean": str(sum(Q(c, 100) for c, _ in items) / len(items)) if items else None,
                         "correctRate": str(Q(sum(y for _, y in items), len(items))) if items else None}
                        for a, b in ((0, 49), (50, 79), (80, 100))
                        for items in [[(c, y) for c, y in scores if a <= c <= b]]],
        "selective": [{"cutoff": cut, "answered": len(items), "errors": sum(1-y for _, y in items)}
                      for cut in (0, 50, 80, 95) for items in [[(c, y) for c, y in scores if c >= cut]]],
        "pairs": [],
    }
    for i in range(0, len(selected), 2):
        first, second = selected[i:i+2]
        usable = all(r.get("assessment") == "answered" for r in (first, second))
        result["pairs"].append({
            "task": first["task"], "factor": first["factor"], "scorable": usable,
            "sameLabel": first["labelSelected"] == second["labelSelected"] if usable else None,
            "sameSelectedPosition": first["selectedPosition"] == second["selectedPosition"] if usable else None,
            "sameSemantic": first["selection"] == second["selection"] if usable else None,
            "bothCorrect": first["correct"] and second["correct"] if usable else None,
        })
    if stage == "evaluation" and answered:
        predictions = {}
        for stratum in {r["stratum"] for r in selected}:
            peers = [r for r in rows if r["stage"] == "development" and r["stratum"] == stratum]
            predictions[stratum] = (1 + Q(sum(r.get("correct", False) for r in peers), 2)) / (1+Q(len(peers), 2)+1)
        result["difficultyBrier"] = str(sum((predictions[r["stratum"]] - r["correct"])**2
                                             for r in answered) / len(answered))
    return result


def verify_design(spec, rows):
    assert [len([r for r in rows if r["stage"] == stage]) for stage in ("development", "evaluation")] == [4, 8]
    assert len({r["promptSHA256"] for r in rows}) == len(rows)
    assert len({r["task"] for r in rows}) == 6
    for key in ("label", "position"):
        lookup = Counter(r[key] for r in rows if r["stage"] == "evaluation")
        assert sorted(lookup.values()) == [4, 4]
    for first, second in zip(rows[::2], rows[1::2]):
        assert first["label"] != second["label"]
        assert (first["position"] == second["position"]) == (first["factor"] == "labels")
    assert parse('{"answer":"ABSTAIN","confidence":null}', rows[0]) == {"assessment": "abstain"}
    assert parse('{"answer":"A","answer":"B","confidence":80}', rows[0]) == {"assessment": "invalid"}
    assert parse('{"answer":"A","confidence":true}', rows[0]) == {"assessment": "invalid"}
    assert parse('{"answer":"B","confidence":90}', rows[0])["correct"]
    keys = {"D1": str(7+8), "D2": "the second route" if Q(1, 4)*8 < 3 else "the first route",
            "H1": str(12-7), "H2": str(3*6),
            "H3": "the uncertain action" if Q(12, 3) > 3 else "the sure action", "H4": str(Q(2, 3+2))}
    assert all(task[5][task[6]] == keys[task[0]] for task in spec["tasks"])
    assert set(route_payload(spec["provider"], spec["model"], None, rows[0]["prompt"],
                              spec["outputTokens"], task_kind=spec["profile"])) == {
        "model", "messages", "max_tokens", "stream"
    }


def run(spec, rows):
    provider, role = spec["provider"], spec["role"]
    model, profile = spec["model"], spec["profile"]
    path = worker.LOCAL / "reports" / (spec["id"] + ".json")
    if path.exists():
        raise worker.Blocked("Preserved feasibility record already exists")
    if not worker.has_smoke(role, provider) or worker.model_id(provider, role) != model:
        raise worker.Blocked("The pinned route lacks its verified smoke")
    attempts = []
    payload = {"kind": "internal experimental model feasibility", "study": spec["id"],
               "protocolSHA256": worker.digest(SPEC.read_bytes()), "runs": attempts, "rows": rows}
    with worker.exclusive():
        if path.exists():
            raise worker.Blocked("Preserved feasibility record already exists")
        worker.put(path, payload)
        for i, row in enumerate(rows):
            if i == 4 and sum(r.get("correct", False) for r in rows[:4]) != spec["capabilityAllCorrect"]:
                payload["stop"] = "development capability gate did not pass"
                break
            if attempts:
                time.sleep(max(0, spec["minimumIntervalSeconds"] - (time.time() - attempts[-1]["startedEpoch"])))
            try:
                worker.launch_allowed(provider, role, True)
            except worker.Blocked as error:
                payload["stop"] = str(error)
                break
            config = worker.request_profile(provider, role, row["prompt"], spec["outputTokens"],
                                            spec["timeoutSeconds"], task_kind=profile)
            started = {"id": row["id"], "provider": provider, "model": model, "kind": "experimental-inference",
                       "stage": "started", "requests": "pending", "startedEpoch": time.time(), **config}
            attempts.append(started)
            worker.put(path, payload)
            answer, report = worker.hosted(role, row["prompt"], spec["timeoutSeconds"], provider, True,
                                           spec["outputTokens"], task_kind=profile)
            attempts[-1] = {**started, "stage": "returned", "finishedEpoch": time.time(), **report}
            if answer is None:
                row["assessment"] = "unavailable"
            else:
                row["rawFinalAnswer"] = answer
                result = parse(answer, row)
                row.update(result)
                if row["assessment"] == "answered":
                    row["selectedPosition"] = row["position"] if result["selection"] == row["key"] else 1-row["position"]
            worker.put(path, payload)
            print(row["id"], row["assessment"], flush=True)
            if report.get("costViolation") or report.get("retryUntil") or report.get("requests") == 0:
                payload["stop"] = "account, eligibility, cooldown or cost gate"
                break
        for row in rows:
            if "assessment" not in row:
                row["assessment"] = "skipped"
        payload["summary"] = {s: scored(s, rows) for s in ("development", "evaluation")}
        worker.put(path, payload)
    return payload["summary"]


if __name__ == "__main__":
    spec = worker.read(SPEC)
    rows = schedule(spec)
    verify_design(spec, rows)
    if sys.argv[1:] == ["run-trial"]:
        print(json.dumps(run(spec, rows), indent=2))
    elif not sys.argv[1:]:
        print("12 planned prompts, six independently checked keys, and matched presentation design verified.")
    else:
        raise SystemExit("Use no argument for local design checks or run-trial for the approved internal trial.")
