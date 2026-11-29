"""Execute or replay the frozen imperfect-information batch."""
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

from kernel import solve
from reference import evaluate
from study import instances, source_inputs, spending_gate

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
FREEZE = "19461fc5867f6004d1cd8e9ff26d87245884a85d"
ARCHIVE = ROOT.parent/"evidence"/"iii-c-imperfect-information-001"


def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()


def check(condition, description):
    if not condition:
        raise AssertionError(description)


def exact(data):
    original = deepcopy(data)
    primary = solve(data)
    reference, counts = evaluate(original)
    check(data==original,"The solver mutated its input")
    check(primary==reference,"The exact action kernel disagreed with exhaustive policies")
    return primary,counts


def boundary_cases():
    control = {"prior":["1","0"],"payoffs":{"hold":["0","0"],"loss":["-1","2"]},
               "likelihoods":{"certain":["1","0"],"impossible":["0","1"]}}
    result,_ = exact(control)
    check(result["signalActions"]=={"certain":["hold"],"impossible":[]},"Zero-mass rule changed")
    malformed = [None,{}, {**control,"prior":["1","1"]},{**control,"prior":["1/0","0"]},
                 {**control,"prior":[True,"0"]},{**control,"prior":["1.0","0"]},
                 {**control,"payoffs":{"a":["0"]}},{**control,"likelihoods":{"a":["1","1/3"]}},
                 {**control,"likelihoods":{"a":["1","-1"]},"extra":[]}]
    for row in malformed:
        try:
            solve(row)
        except ValueError:
            continue
        raise AssertionError("Malformed input was accepted")
    return len(malformed)


def execution(config):
    recorded,states,payoffs = source_inputs(config)
    results = {}
    policy_counts = {"purePolicies":0,"distinctScoreCombinations":0}
    for menu,row,data in instances(config,states,payoffs):
        value, counts = exact(data)
        for name, count in counts.items():
            policy_counts[name] += count
        value["fees"] = {fee:spending_gate(value["evsi"],fee) for fee in config["fees"]}
        results.setdefault(menu,{})[row] = value
    both, local = results["both_sources"], results["local_only"]
    target = states.index(config["target"])
    gaps = [F(new)-F(old) for new,old in zip(payoffs["alternative:2"],payoffs["local:1"],strict=True)]
    gain = gaps[target]
    remainder = sum(gaps)-gain
    check(gain==4 and remainder==-42,"Frozen payoff gap changed")
    check(all(all(F(r)<=F(b) for r,b in zip(row,payoffs["local:1"],strict=True))
              for name,row in payoffs.items() if name!="alternative:2"),"An omitted action was undominated")
    for p in config["accuracies"]:
        expected = max(0,(gain*F(p)+remainder*(1-F(p)))/len(states))
        check(F(both[p]["evsi"])==expected and local[p]["evsi"]=="0","Closed-form EVSI check failed")
    for menu in ("both_sources","local_only"):
        for key in ("blindValue","signalValue"):
            old_key = "blind_value" if key=="blindValue" else "verification_gross"
            check(results[menu]["full_revelation"][key]==recorded[menu][old_key],"Frozen perfect-information replay failed")
    check(both["concurrency"]["evsi"]=="0","Concurrency placebo became actionable")
    check(both["1"]["signalValue"]==both["full_revelation"]["signalValue"],"Perfect target event lost value")
    check(results["outside_before"]["full_revelation"]["evsi"]=="1" and
          results["outside_after"]["full_revelation"]["evsi"]=="1/2","Menu counterexample changed")
    check(results["outside_before"]["3/4"]["evsi"]=="1/4" and
          results["outside_after"]["3/4"]["evsi"]=="0","Noisy menu counterexample changed")
    check(results["negative_investment"]["full_revelation"]["blindActions"]==["hold"],"Negative investment control failed")
    check(sum(s["alternative"]["cap"]>s["local"]["cap"] for s in recorded["state_caps"].values())==3,
          "Archived sourcing capacity comparison changed")
    return {
        "menus":results,"states":states,"registeredRows":sum(map(len,results.values())),
        "independentEnumeration":policy_counts,
        "acceptance":{"malformedInputs":boundary_cases(),"zeroMassSignal":1},
        "thresholds":{"positiveSignalSwitch":str(-remainder/(gain-remainder)),
                      "purchaseAtQuarterFee":str((F(len(states),4)-remainder)/(gain-remainder)),
                      "perfectTargetEVSI":both["1"]["evsi"],
                      "perfectConcurrencyEVSI":both["concurrency"]["evsi"]},
    }


def pinned(path, commit):
    name = path.relative_to(REPO).as_posix()
    old = subprocess.check_output(["git","show",f"{commit}:{name}"],cwd=REPO)
    current = path.read_bytes().replace(b"\r\n",b"\n")
    check(old==current,f"Frozen Git bytes changed for {name}")
    return {"path":name,"sha256":sha256(current).hexdigest(),"bytes":len(current)}


def main():
    if sys.argv[1:] not in (["record"],["verify"]):
        raise SystemExit("Use record or verify")
    config = json.loads((ROOT/"protocol.json").read_bytes())
    frozen = [pinned(ROOT/name,FREEZE) for name in ("protocol.json","protocol.md","worker-contract.md")]
    inherited = [pinned(ROOT.parent/"iii-c-integrated"/name,config["sourceRevision"])
                 for name in ("protocol.json","archive/results.json")]
    result = execution(config)
    raw = encode(result)
    manifest = encode({"id":config["id"],"evidenceClass":"C exact synthetic scenario",
                       "freeze":{"revision":FREEZE,"files":frozen},"inherited":inherited,
                       "sources":{name:sha256((ROOT/name).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                                  for name in ("kernel.py","reference.py","study.py","verify.py")},
                       "outputs":{"results.json":{"bytes":len(raw),"sha256":sha256(raw).hexdigest()}}})
    if sys.argv[1]=="record":
        if ARCHIVE.exists():
            raise SystemExit("Refusing to overwrite an existing study archive")
        prepared = ARCHIVE.parent/f".record-{uuid4().hex}"
        prepared.mkdir()
        try:
            (prepared/"results.json").write_bytes(raw)
            (prepared/"manifest.json").write_bytes(manifest)
            prepared.rename(ARCHIVE)
        finally:
            if prepared.exists():
                (prepared/"results.json").unlink(missing_ok=True)
                (prepared/"manifest.json").unlink(missing_ok=True)
                prepared.rmdir()
    else:
        check((ARCHIVE/"results.json").read_bytes()==raw,"Result archive did not replay")
        check((ARCHIVE/"manifest.json").read_bytes()==manifest,"Manifest did not replay")
    print(json.dumps({key:result[key] for key in ("registeredRows","independentEnumeration","thresholds","acceptance")}))


if __name__=="__main__":
    main()
