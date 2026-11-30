"""Exact joint enumeration of the registered claim-specific validation comparison."""
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SPEC = HERE / "protocol.json"
ARCHIVE = ROOT / "research" / "evidence" / "iii-f-sentinel-adequacy-001"
FREEZE = "98f6f272f0acc4351ce330d6eeccd503895c98e7"


def bit_paths(n):
    return tuple(product((0,1), repeat=n))


def weight(path, p):
    out = Q(1)
    for bit in path:
        out *= p if bit else 1-p
    return out


def routine_gate(paths, null, alpha):
    base = {c:sum(weight(bits,null) for bits in paths if sum(bits)==c)
            for c in range(len(paths[0])+1)}
    threshold = {}
    remaining = alpha
    for count in reversed(tuple(base)):
        share = min(remaining,base[count])
        threshold[count] = share/base[count]
        remaining -= share
    assert remaining == 0
    return threshold


def run(cfg):
    worlds = {}
    tests = {}
    for arm, allocation, channel in cfg["policies"]:
        routine_paths = bit_paths(cfg["validationSlots"]-allocation)
        threshold = routine_gate(routine_paths, Q(cfg["routineNull"]), Q(cfg["routineSize"]))
        distinct = (1 if arm=="targetCopy2" else allocation) if channel != "none" else 0
        sensor_paths = bit_paths(distinct)
        tests[arm] = {"routine":len(routine_paths[0]),"sentinelSlots":allocation,"distinctSentinels":distinct,
                      "routineGate":threshold}
        for name,w in cfg["worlds"].items():
            accepted, joint_mass = Q(0),Q(0)
            for routine, sensor in product(routine_paths,sensor_paths):
                active = sensor + sensor if arm=="targetCopy2" else sensor
                p = weight(routine,Q(w["routine"]))*weight(sensor,Q(w.get(channel,0)))
                joint_mass += p
                if all(active):
                    accepted += p*threshold[sum(routine)]
            assert joint_mass == 1
            worlds.setdefault(name,{})[arm] = {
                "report":accepted, "falseReport":accepted if not w["truth"] else 0,
                "trueWithheld":1-accepted if w["truth"] else 0
            }
    expected = {}
    for arm in tests:
        false = sum(Q(w["mixture"])*worlds[k][arm]["falseReport"] for k,w in cfg["worlds"].items())
        missing = sum(Q(w["mixture"])*worlds[k][arm]["trueWithheld"] for k,w in cfg["worlds"].items())
        expected[arm] = {"falseReports":false, "trueWithheld":missing,
                         "loss":cfg["falseReportCost"]*false+cfg["trueWithholdCost"]*missing}
    return {"id":cfg["id"],"worlds":worlds,"tests":tests,"expected":expected}


def pack(obj):
    return (json.dumps(obj,indent=2,sort_keys=True,default=str)+"\n").encode("utf-8")


def sha(raw):
    return sha256(raw).hexdigest()


if __name__=="__main__":
    options = sys.argv[1:] or ["verify"]
    if options not in (["record"],["verify"]):
        raise SystemExit("Use record once or verify.")
    result = pack(run(json.loads(SPEC.read_bytes())))
    manifest = pack({"id":json.loads(SPEC.read_bytes())["id"], "evidenceClass":"A exact finite mathematics",
                     "freeze":{"revision":FREEZE,"sha256":{n:sha((HERE/n).read_bytes())
                               for n in ("protocol.md","protocol.json")}},
                     "sourceSha256":{n:sha((HERE/n).read_bytes()) for n in ("run.py","reference.py")},
                     "outputs":{"results.json":{"sha256":sha(result),"bytes":len(result)}}})
    if options==["record"]:
        ARCHIVE.mkdir(exist_ok=False,parents=True)
        for filename,data in (("results.json",result),("manifest.json",manifest)):
            with (ARCHIVE/filename).open("xb") as stream:
                stream.write(data)
    else:
        assert result == (ARCHIVE/"results.json").read_bytes()
        assert manifest == (ARCHIVE/"manifest.json").read_bytes()
    print("Verified exact sentinel evidence",sha(result))
