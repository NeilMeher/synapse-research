"""Independent binomial and sensor-law reference for III-F."""
from fractions import Fraction as Q
from math import comb
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CFG = json.loads((HERE/"protocol.json").read_bytes())
DATA = json.loads((ROOT/"research/evidence"/CFG["id"]/"results.json").read_bytes())


def binomial(n,k,p):
    return comb(n,k)*p**k*(1-p)**(n-k)


def test(n, p, decisions):
    return sum(Q(decisions[str(k)])*binomial(n,k,p) for k in range(n+1))


losses = {}
for arm,k,sensor in CFG["policies"]:
    row = DATA["tests"][arm]
    n = CFG["validationSlots"]-k
    assert row["routine"]==n and row["sentinelSlots"]==k
    assert test(n,Q(1,2),row["routineGate"])==Q(1,8)
    # Neyman--Pearson positive tail. Reconstruct the exact randomized boundary.
    tail = Q(0)
    for i in range(n,-1,-1):
        point = binomial(n,i,Q(1,2))
        assert Q(row["routineGate"][str(i)])==min(1,max(0,(Q(1,8)-tail)/point))
        tail += point
    losses[arm] = Q(0)
    for name,world in CFG["worlds"].items():
        power = test(n,Q(world["routine"]),row["routineGate"])
        distinct = 0 if sensor=="none" else 1 if arm=="targetCopy2" else k
        assert distinct==row["distinctSentinels"]
        result = power*(Q(world.get(sensor,1))**distinct)
        data = DATA["worlds"][name][arm]
        assert Q(data["report"])==result
        assert Q(data["falseReport"])==(0 if world["truth"] else result)
        assert Q(data["trueWithheld"])==(1-result if world["truth"] else 0)
        cost = CFG["trueWithholdCost"]*(1-result) if world["truth"] else CFG["falseReportCost"]*result
        losses[arm] += Q(world["mixture"])*cost
    assert losses[arm]==Q(DATA["expected"][arm]["loss"])

worlds = DATA["worlds"]
for arm in losses:
    assert worlds["valid"][arm]["report"]==worlds["blindOmission"][arm]["report"]
assert Q(worlds["harmfulOmission"]["target1"]["report"])/Q(worlds["valid"]["target1"]["report"])==Q(1,3)
assert Q(worlds["harmfulOmission"]["target2"]["report"])/Q(worlds["valid"]["target2"]["report"])==Q(1,9)
assert Q(worlds["harmfulOmission"]["targetCopy2"]["report"])/Q(worlds["valid"]["targetCopy2"]["report"])==Q(1,3)
assert worlds["valid"]["target2"]["report"]==worlds["irrelevantOmission"]["target2"]["report"]
assert Q(worlds["valid"]["global2"]["report"])/Q(worlds["irrelevantOmission"]["global2"]["report"])==9
print("Independent binomial reference verified 40 reporting cells and all cost, copy and blindness controls.")
