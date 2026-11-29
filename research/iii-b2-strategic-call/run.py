"""Run or verify the registered strategic call and local capital-return experiment."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
import sys

from market import balanced_call
from reference import exact_active_sets, exact_derivatives
from symmetric import solve


ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
ARCHIVE = ROOT.parent/"evidence"/"iii-b2-strategic-call-001"
FREEZE = "83e3817f8a3b381260ac1e714880104f1da2e21b"


def markets(cfg):
    checks, rows = 0, {}
    for k, (index,row) in product(cfg["capital"],enumerate(cfg["buyerCases"])):
        beta = F(cfg["eta"])/F(k)
        a,r,l = (list(map(F,row[key])) for key in ("edge","risk","limit"))
        answer = balanced_call(a,r,l,beta)
        for key,strategic in (("lots",True),("plannerLots",False)):
            assert answer[key]==exact_active_sets(a,r,l,beta,strategic)
        q = answer["lots"]
        for i in range(2):
            deviation = {0,l[i],q[i],q[i]/2,(q[i]+l[i])/2}
            for z in deviation:
                payoff = a[i]*z-r[i]*z*z/2-beta*(z+q[1-i])*z
                assert payoff<=answer["buyerCashAdjusted"][i]
                checks+=1
        if index==3:
            assert q==(0,0) and answer["dealerCash"]==0
        if index==0:
            assert q[0] < answer["plannerLots"][0] and answer["wedge"]>0
        rows[f"{k}|{index}"] = answer
    return rows,checks


def symmetric_cash(k,a,r,eta):
    data = {"capital":str(k),"edge":str(a),"risk":str(r),"eta":str(eta)}
    before = data.copy()
    answer = solve(data)
    assert data==before and answer.keys()=={"lots","concession","dealerCash"}
    assert all(type(x) is str and x==str(F(x)) for x in answer.values())
    return tuple(F(answer[key]) for key in ("lots","concession","dealerCash"))


def verify_worker(capitals):
    for k,a,r,eta in product(map(F,capitals),(F(1,2),F(1),F(2)),(F(1,2),F(1),F(2)),(F(1,2),F(1),F(2))):
        beta = eta/k
        ref = balanced_call([a,a],[r,r],[F(10),F(10)],beta)
        answer = symmetric_cash(k,a,r,eta)
        assert answer==(sum(ref["lots"]),ref["concession"],ref["dealerCash"])
    standard = dict(capital="3",edge="1",risk="1",eta="1")
    invalid = [{**standard,"capital":"0"},{**standard,"edge":"-1"},{**standard,"risk":"2/0"},
               {**standard,"eta":"bad"},{**standard,"unexpected":"1"},{"capital":"1"}]
    for inputs in invalid:
        try:
            solve(inputs)
        except ValueError:
            continue
        raise AssertionError("Invalid worker fixture did not fail")
    return {"valid":len(capitals)*27,"malformed":len(invalid)}


def dynamics(cfg):
    a,r,l,eta,k0,rho = (F(cfg[key]) for key in ("edge","risk","limit","eta","capitalAnchor","retention"))
    results = {}
    exposure = [(x,True) for x in cfg["exposures"]]+[(cfg["matchedFixedDepthExposure"],False)]
    m0 = r*k0+3*eta
    for b,funding in exposure:
        b = F(b)
        beta0 = eta/k0

        def current(k):
            beta = eta/k if funding else beta0
            eq = balanced_call([a,a],[r,r],[l,l],beta)
            assert eq["lots"]==((a/(r+3*beta),)*2)
            lots, concession, cash = symmetric_cash(k if funding else k0,a,r,eta)
            assert (lots,concession,cash)==(sum(eq["lots"]),eq["concession"],eq["dealerCash"])
            return concession,cash

        s0,profit0 = current(k0)
        paths = {}
        for offset in cfg["differences"]:
            k = k0+F(offset)
            path = [k]
            for _ in range(cfg["steps"]):
                if k <= 0:
                    break
                s,profit = current(k)
                next_k = k0+rho*(k-k0)+(profit-profit0)-b*(s-s0)
                assert next_k-k0==rho*(k-k0) + profit-profit0-b*(s-s0)
                k = next_k
                path.append(k)
            paths[offset] = path
        slope = rho
        curvature = F(0)
        if funding:
            slope += 2*eta*a*a*(3*eta-r*k0)/m0**3+2*b*a*eta*r/m0**2
            curvature = (-2*eta*a*a*r/m0**3-6*eta*a*a*r*(3*eta-r*k0)/m0**4
                         -4*b*a*eta*r*r/m0**3)
            assert (slope,curvature)==exact_derivatives(a,r,eta,k0,rho,b)
        marker = f"{b}|{'endogenous' if funding else 'fixed'}"
        results[marker] = {"slope":slope,"curvature":curvature,"paths":paths,"anchorPrice":s0,
                           "anchorDealerCash":profit0}
        assert all(k==k0 for k in paths["0"])
        low = paths["-1/100"]
        high = paths["1/100"]
        assert ((low[-1]>low[0])==(slope<1)) and ((high[-1]<high[0])==(slope<=1))
    assert results["0|endogenous"]["slope"]==results["18|fixed"]["slope"]==F(1,2)
    assert results["9|endogenous"]["curvature"]==F(-19,108)
    assert results["18|endogenous"]["slope"]==F(3,2)
    return results


def encode(data):
    return (json.dumps(data,default=str,sort_keys=True,indent=2)+"\n").encode()


def main():
    if sys.argv[1:] not in (["record"],["verify"]):
        raise SystemExit("Use record or verify")
    names = ("protocol.json","protocol.md","worker-contract.md")
    inputs = {f"research/{ROOT.name}/{p}":(ROOT/p).read_bytes().replace(b"\r\n",b"\n") for p in names}
    for name,data in inputs.items():
        assert data==subprocess.check_output(["git","show",f"{FREEZE}:{name}"],cwd=REPO)
    cfg = json.loads((ROOT/"protocol.json").read_bytes())
    assert subprocess.run(["git","merge-base","--is-ancestor",cfg["releaseParent"],FREEZE],cwd=REPO).returncode==0
    market, checks = markets(cfg["oracle"])
    dynamic = dynamics(cfg["dynamics"])
    summary = {"callCases":len(market),"feasibleDeviations":checks,
               "stableSlope":dynamic["0|endogenous"]["slope"],"unstableSlope":dynamic["18|endogenous"]["slope"],
               "boundaryCurvature":dynamic["9|endogenous"]["curvature"],
               "workerAcceptance":verify_worker(cfg["oracle"]["capital"]),
               "matchedFixedDepthSlope":dynamic["18|fixed"]["slope"]}
    result = encode({"summary":summary,"markets":market,"capital":dynamic})
    sources = {x:sha256((ROOT/x).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
               for x in ("market.py","reference.py","run.py","symmetric.py")}
    manifest = encode({"id":cfg["id"],"evidenceClass":"C exact synthetic scenario",
                      "freeze":{"revision":FREEZE,"sha256":{x:sha256(y).hexdigest() for x,y in inputs.items()}},
                      "sourceSha256":sources,
                      "outputs":{"results.json":{"bytes":len(result),"sha256":sha256(result).hexdigest()}}})
    if sys.argv[1]=="record":
        ARCHIVE.mkdir()
        (ARCHIVE/"results.json").write_bytes(result)
        (ARCHIVE/"manifest.json").write_bytes(manifest)
    else:
        assert (ARCHIVE/"results.json").read_bytes()==result and (ARCHIVE/"manifest.json").read_bytes()==manifest
    print(json.dumps({"summary":summary,"sha256":sha256(result).hexdigest()},default=str))


if __name__=="__main__":
    main()
