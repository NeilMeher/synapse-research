"""Run or byte-verify the frozen III-C dispatch and investment fixture."""
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from cuts import solve
import invest
import reference
import schedule


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCHIVE = HERE.parent/"evidence"/"iii-c-temporal-investment-001"
FREEZE = "ed87fcf2f314b650b29e1ca46bcc26c3156b8ccb"
SOURCE = ("cuts.py", "schedule.py", "invest.py", "reference.py", "run.py")


def pin(name, revision):
    normalized = (ROOT/name).read_bytes().replace(b"\r\n",b"\n")
    git = subprocess.check_output(["git","show",f"{revision}:{name}"], cwd=ROOT)
    assert normalized==git, f"Changed frozen input {name}"
    return sha256(normalized).hexdigest()


def self_check():
    good = [({"capacity":[0,0],"jobs":[]},{"reserved":0,"total":0}),
            ({"capacity":[8,8],"jobs":[["reserved",0,1,8]]*8},{"reserved":16,"total":16}),
            ({"capacity":[0,1],"jobs":[["spot",0,0,0],["reserved",1,1,0]]},{"reserved":0,"total":0})]
    for data, values in good:
        before = deepcopy(data)
        assert solve(data)==values and data==before
    invalid = [None, {}, {"capacity":[1,1],"jobs":[],"extra":0}]
    invalid += [{"capacity":c,"jobs":[]} for c in ([], [1], [1,1,1], [True,1], [-1,0], [9,0], [1.0,0], (1,1))]
    invalid += [{"capacity":[1,1],"jobs":j} for j in (
        None, (), [[]]*9, ["spot"], [["spot",0,0]], [["normal",0,0,1]], [["spot",1,0,1]],
        [["spot",0,2,1]], [["spot",False,1,1]], [["spot",0,1,False]], [["spot",0,1,-1]],
        [["spot",0,1,9]], [["spot",0,1,1.0]],
    )]
    for bad in invalid:
        try:
            solve(bad)
        except ValueError:
            continue
        raise AssertionError("Malformed input did not fail")
    return {"validBoundaryFixtures":len(good),"malformedFixtures":len(invalid)}


def controls(schedules,online,rows):
    # Controls use labels fixed in the file, so a change of scenario cannot satisfy these by substitution.
    assert all(r["pooled"]["requested"] == {"reserved":2,"spot":2} for r in schedules.values())
    clustered = schedules["relaxed|clustered|3"]
    staggered = schedules["relaxed|staggered|3"]
    assert clustered["installedBySlot"]==staggered["installedBySlot"]
    assert clustered["availableBySlot"]==staggered["availableBySlot"]
    assert clustered["usableBySlot"]==staggered["usableBySlot"]
    balanced = schedules["balanced|staggered|2"]
    assert balanced["aggregateFeasible"] and not balanced["temporalFeasible"]
    assert balanced["pooled"]["delivered"]==schedules["balanced|staggered|3"]["pooled"]["delivered"]
    assert schedules["balanced|clustered|2"]["pooled"]["delivered"]==schedules["balanced|flexible-deadline|2"]["pooled"]["delivered"]
    tight = schedules["early-power|clustered|2"]
    widened = schedules["early-power|flexible-deadline|2"]
    assert tight["pooled"]["delivered"]=={"reserved":1,"spot":2}
    assert widened["pooled"]["delivered"]=={"reserved":2,"spot":1}
    assert online["3/7"]["onlineTies"]==["reserve-now","spot-now"]
    assert online["0"]["regret"]==online["1"]["regret"]==0
    assert all(row["regret"]>=0 for row in online.values())
    assert online["3/7"]["regret"]==F(12,7)
    assert all(row["temporal"]["blind"]["actions"]==["hold"] for key,row in rows.items()
               if key.split("|")[3]=="1/2")
    main = rows["balanced|staggered|9/16|1|13"]
    assert main["aggregate"]["blind"]["actions"]==["split"] and main["temporal"]["blind"]["actions"]==["local-one"]
    cheap = rows["balanced|staggered|9/16|1|7"]
    assert cheap["aggregate"]["blind"]["actions"]==cheap["temporal"]["blind"]["actions"]==["local-one"]
    blocked = cheap["temporal"]["signals"]["1|1/4"]
    assert blocked["affordable"]==["hold"] and blocked["grossSignalGain"]==0
    null = rows["balanced|clustered|3/4|1|13"]
    assert null["aggregateOptimism"]==0 and not null["disjointOptima"]
    return {
        "schedulingRows":len(schedules),"investmentRows":len(rows),
        "aggregateFalsePositive":sum(r["aggregateFeasible"] and not r["temporalFeasible"] for r in schedules.values()),
        "disjointBlindChoices":sum(r["disjointOptima"] for r in rows.values()),
        "downsideTemporalHold":sum(key.split("|")[3]=="1/2" and r["temporal"]["blind"]["actions"]==["hold"]
                                   for key,r in rows.items()),
        "purchasedTemporalPositiveFee":sum(signal["purchase"] for r in rows.values()
             for key,signal in r["temporal"]["signals"].items() if key.endswith("|1/4")),
        "purchasedAggregatePositiveFee":sum(signal["purchase"] for r in rows.values()
             for key,signal in r["aggregate"]["signals"].items() if key.endswith("|1/4")),
        "matchedReversal":{"aggregate":main["aggregate"]["blind"],"temporal":main["temporal"]["blind"],
            "splitLoss":main["lostPayoffByAction"]["split"],"optimism":main["aggregateOptimism"]},
        "relaxation":widened["pooled"]["finance"]["operatingPayoff"]-tight["pooled"]["finance"]["operatingPayoff"],
        "onlineTieRegret":online["3/7"]["regret"],
    }


def dump(obj):
    return (json.dumps(obj, default=str, sort_keys=True, indent=2)+"\n").encode()


def main():
    if sys.argv[1:] not in (["verify"],["record"]):
        raise SystemExit("Use record or verify")
    cfg = json.loads((HERE/"protocol.json").read_bytes())
    own = {str(f"research/iii-c-temporal/{name}"):pin(f"research/iii-c-temporal/{name}",FREEZE)
           for name in ("protocol.json","protocol.md","worker-contract.md")}
    inputs = ("research/iii-c-integrated/protocol.json", "research/iii-c-ledger/protocol.json",
              "research/iii-c-supplier/protocol.json")
    inherited = {name:pin(name,cfg["inheritedRevision"]) for name in inputs}
    engineering, import_case, supplier = (json.loads((ROOT/p).read_bytes()) for p in inputs)
    assert F(supplier["uptime"])==F(3,4)
    assert set(cfg["investment"]["jointUptime"]) <= set(supplier["jointUptime"])
    matrix = [list(map(F,row)) for row in engineering["input_coefficients"]]
    imports = list(map(F,import_case["intermediateImports"]["imported"]))
    schedule_data, online = schedule.evaluate(cfg, solve)
    investment, accounts, n = invest.evaluate(cfg, schedule_data, matrix, imports)
    summary = controls(schedule_data,online,investment)
    checks = {**self_check(), **reference.verify_cuts(solve), "purePolicies":n}
    result = dump({"summary":summary,"verification":checks,"schedule":schedule_data,
                   "online":online,"investment":investment,"producerAccounts":accounts})
    source = {p:sha256((HERE/p).read_bytes().replace(b"\r\n",b"\n")).hexdigest() for p in SOURCE}
    manifest = dump({"id":cfg["id"],"evidenceClass":"C exact synthetic scenario",
                     "freeze":{"revision":FREEZE,"sha256":own},
                     "inherited":{"revision":cfg["inheritedRevision"],"sha256":inherited},
                     "sourceSha256":source,"outputs":{"results.json":{"bytes":len(result),
                     "sha256":sha256(result).hexdigest()}}})
    if sys.argv[1]=="record":
        ARCHIVE.mkdir()
        (ARCHIVE/"results.json").write_bytes(result)
        (ARCHIVE/"manifest.json").write_bytes(manifest)
    else:
        assert result==(ARCHIVE/"results.json").read_bytes() and manifest==(ARCHIVE/"manifest.json").read_bytes()
    print(json.dumps({"summary":summary,"checks":checks,"sha256":sha256(result).hexdigest()},default=str))


if __name__ == "__main__":
    main()
