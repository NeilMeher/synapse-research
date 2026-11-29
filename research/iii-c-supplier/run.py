"""Enumerate the frozen matched-uptime procurement study and verify its cash flows."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
FREEZE = "79b1b4f62110767fbe39f79bb12492466e549b02"
ARCHIVE = ROOT.parent/"evidence"/"iii-c-supplier-dependence-001"
ORDERS = {"hold":(0,0),"local:1":(1,0),"local:2":(2,0),"split":(1,1),"alternative:1":(0,1),"alternative:2":(0,2)}


def revenue(service, first, total):
    return first*min(service,1)+(total-first)*max(0,service-1)


def evaluate(order, joint, costs, deposit, quality, first, total):
    expected = dict.fromkeys(("payoff","revenue","spend","forfeiture","delivered","service","any","full","partial"),F(0))
    for (up_local,up_alt), prob in joint.items():
        local,alt = order[0]*up_local,order[1]*up_alt
        delivered = local+alt
        missing = sum(order)-delivered
        service = local+quality*alt
        rev = revenue(service,first,total)
        spent = local*costs[0]+alt*costs[1]
        forfeited = missing*deposit
        row = (rev-spent-forfeited,rev,spent,forfeited,delivered,service,
               delivered>0,delivered==sum(order) and delivered>0,0<delivered<sum(order))
        for field,value in zip(expected,row,strict=True):
            expected[field] += prob*value
    return expected


def verify_accounts(order, outcome, p, q, costs, deposit, quality, first, total):
    """Explicit marginal/account identities independent of the joint-state loop."""
    left,right = order
    n = left+right
    if not n:
        assert all(value==0 for value in outcome.values())
        return
    singles = (p,p,F(0))
    if left and right:
        availability = (2*p-q,q,2*(p-q))
        income = q*revenue(1+quality,first,total)+(p-q)*(
            revenue(F(1),first,total)+revenue(quality,first,total)
        )
    else:
        availability = singles
        income = p*revenue(left+quality*right,first,total)
    spend = p*(left*costs[0]+right*costs[1])
    forfeiture = (1-p)*n*deposit
    expected = {
        "revenue":income,"spend":spend,"forfeiture":forfeiture,"payoff":income-spend-forfeiture,
        "delivered":p*n,"service":p*(left+quality*right),
        "any":availability[0],"full":availability[1],"partial":availability[2],
    }
    if expected!=outcome:
        raise AssertionError("Marginal and directly enumerated procurement accounts differ")


def study(config):
    p = F(config["uptime"])
    base, deposit = F(config["baseDeliveredCost"]), F(config["failedDeposit"])
    rows = {}
    for name, joint, premium, grade in product(config["revenue"],config["jointUptime"],
                                               config["premiums"],config["alternativeQuality"]):
        q,surcharge,quality = map(F,(joint,premium,grade))
        first,total = map(F,config["revenue"][name])
        law = {(0,0):1-2*p+q,(0,1):p-q,(1,0):p-q,(1,1):q}
        if min(law.values())<0 or sum(law.values())!=1:
            raise ValueError("Incoherent joint uptime")
        costs = (base,base+surcharge)
        plans = {label:evaluate(order,law,costs,deposit,quality,first,total) for label,order in ORDERS.items()}
        for label,outcome in plans.items():
            verify_accounts(ORDERS[label],outcome,p,q,costs,deposit,quality,first,total)
        split, local = plans["split"], plans["local:2"]
        contrast = split["payoff"]-local["payoff"]
        if quality==1 and contrast!=(p-q)*(2*first-total)-p*surcharge:
            raise AssertionError("Curvature and price formula failed")
        best = max(row["payoff"] for row in plans.values())
        label = f"{name}|{joint}|{premium}|{grade}"
        rows[label] = {
            "jointUptime":joint,"correlation":str((q-p*p)/(p*(1-p))),
            "jointMass":{str(a)+str(b):str(prob) for (a,b),prob in law.items()},
            "diversificationPremium":str(contrast),
            "bestActions":sorted(action for action,row in plans.items() if row["payoff"]==best),
            "actions":{action:{key:str(value) for key,value in row.items()} for action,row in plans.items()},
        }
    assert rows["diminishing|9/16|0|1"]["diversificationPremium"]=="9/16"
    assert rows["linear|9/16|0|1"]["diversificationPremium"]=="0"
    assert rows["complementary|9/16|0|1"]["diversificationPremium"]=="-9/16"
    assert rows["diminishing|3/4|0|1"]["diversificationPremium"]=="0"
    assert all(row["bestActions"]==["hold"] for name,row in rows.items() if name.startswith("downside|"))
    return {"cases":len(rows),"cashAccountsChecked":len(rows)*len(ORDERS),"rows":rows}


def dump(data):
    return (json.dumps(data,sort_keys=True,indent=2)+"\n").encode()


def main():
    if sys.argv[1:] not in (["verify"],["record"]):
        raise SystemExit("Use record or verify")
    registered = {}
    for name in ("protocol.json","protocol.md"):
        path = ROOT/name
        data = path.read_bytes().replace(b"\r\n",b"\n")
        git_name = path.relative_to(REPO).as_posix()
        if subprocess.check_output(["git","show",f"{FREEZE}:{git_name}"],cwd=REPO)!=data:
            raise ValueError("The frozen supplier protocol changed")
        registered[git_name] = sha256(data).hexdigest()
    config = json.loads((ROOT/"protocol.json").read_bytes())
    result = study(config)
    raw = dump(result)
    manifest = dump({"id":config["id"],"evidenceClass":"C exact synthetic scenario",
                     "freeze":{"revision":FREEZE,"sha256":registered},
                     "sourceSha256":sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest(),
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
    elif (ARCHIVE/"results.json").read_bytes()!=raw or (ARCHIVE/"manifest.json").read_bytes()!=manifest:
        raise ValueError("Supplier archive did not replay")
    print(json.dumps({key:result[key] for key in ("cases","cashAccountsChecked")}))


if __name__=="__main__":
    main()
