"""Replay the prospectively registered wealth boundary and analytic controls."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

from market import spot
from run import Study,encode,pin


HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parent/"evidence"/"iii-b2-wealth-boundary-001"
FREEZE = "ffe3fc0dfad59d72348561d12adf36232ebea4a5"


def main():
    if sys.argv[1:] not in (["record"],["verify"]):
        raise SystemExit("Use record or verify")
    base = json.loads((HERE/"protocol.json").read_bytes())
    cfg = json.loads((HERE/"access-protocol.json").read_bytes())
    frozen={p:pin(HERE/p,FREEZE) for p in ("access-protocol.json","access-protocol.md")}
    inherited = {f"research/{HERE.name}/{p}":pin(HERE/p,cfg["parent"])
                 for p in ("run.py","market.py","protocol.json")}
    row=base["types"][cfg["opening"]]
    original = (tuple(map(F,row["wealth"])),*(F(base[p]) for p in
               ("initialDealer","initialReserve","initialInventory","initialMark")))
    cap,fee = F(cfg["cap"]),F(cfg["fee"])
    quality,law=tuple(map(F,row["quality"])),cfg["law"]
    markets = {}
    for mode,reset in product(cfg["modes"],(False,True)):
        study=Study(base,quality,fee,cap,law,mode,F(0),reset)
        markets[f"{mode}|{int(reset)}"]=study.run(original)
    assert all(not markets[f"{mode}|1"]["metrics"]["earnedAccess"] for mode in cfg["modes"])
    fixed = Study(base,quality,fee,cap,law,"funding",F(0),False).branches(original,F(1,2),"00")
    settled = {row["theta"]:row["state"][0][1] for row in fixed}
    assert settled[1]==F(437,4096) and settled[-1]==F(181,4096)
    assert original[0][1]<fee<=settled[1] and settled[-1]<fee
    perturbations=[]
    for d in (-F(cfg["width"]),F(cfg["width"])):
        wealth = tuple((F(cfg["initialTotal"])+t*d)/2 for t in (1,-1))
        bounds = tuple(w/F(4) for w in wealth)
        q,s=spot(F(cfg["positiveEdge"]),F(1),bounds,F(1,3),"funding")
        assert q==bounds and s==F(1,2)
        slopes = {}
        for payout in (F(-1),F(3)):
            closed=tuple(w+(payout-s)*x for w,x in zip(wealth,q,strict=True))
            observed = (closed[0]-closed[1])/d
            assert observed==1+(payout-s)/4
            slopes[str(payout)]=observed
        assert slopes=={"-1":F(5,8),"3":F(13,8)}
        perturbations.append({"gap":d,"quote":s,"multipliers":slopes})
    reductions = 0
    for capital,edge,n,mode in product(map(F,(2,3,4)),map(F,(0,1,3)),(1,2),cfg["modes"]):
        beta,aggregate = 1/capital,capital/3
        upper = aggregate/n
        bounds = (upper,F(0)) if n==1 else (upper,upper)
        lots,price = spot(edge,F(1),bounds,beta,mode)
        denominator = 1+(n+1)*beta if mode=="funding" else 2+n*beta
        expected = min(upper,edge/denominator)
        assert lots==(expected,F(0) if n==1 else expected)
        expected_price = (beta*n*expected if mode=="funding" else edge-expected) if expected else F(0)
        assert price==expected_price
        reductions+=1
    summary={"fundingEndogenousEarnedAccess":markets["funding|0"]["metrics"]["earnedAccess"],
             "dealerEndogenousEarnedAccess":markets["dealer|0"]["metrics"]["earnedAccess"],
             "resetEarnedAccess":F(0),"positiveWalletClosing":settled[1],"negativeWalletClosing":settled[-1],
             "positiveGapMultiplier":F(13,8),"negativeGapMultiplier":F(5,8),"inheritedSpotChecks":reductions}
    result=encode({"summary":summary,"markets":markets,"fixedFirstRound":fixed,"walletGapChecks":perturbations})
    metadata=encode({"id":cfg["id"],"evidenceClass":"C exact synthetic scenario",
      "freeze":{"revision":FREEZE,"sha256":frozen},"inherited":{"revision":cfg["parent"],"sha256":inherited},
      "sourceSha256":sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest(),
      "outputs":{"results.json":{"bytes":len(result),"sha256":sha256(result).hexdigest()}}})
    if sys.argv[1]=="record":
        ARCHIVE.mkdir()
        (ARCHIVE/"results.json").write_bytes(result)
        (ARCHIVE/"manifest.json").write_bytes(metadata)
    else:
        assert (ARCHIVE/"results.json").read_bytes()==result and (ARCHIVE/"manifest.json").read_bytes()==metadata
    print(json.dumps({"summary":summary,"sha256":sha256(result).hexdigest()},default=str))


if __name__=="__main__":
    main()
