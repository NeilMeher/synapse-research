"""Exact replay of the preregistered collateral comparison."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import importlib.util
import json
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRIOR = HERE.parent / "iii-b2-strategic-call"
ARCHIVE = HERE.parent / "evidence" / "iii-b2-hard-collateral-001"
FREEZE = "e6d62db04f4a5d8ad16e02c7ecb446b75644a062"


def load_module(name):
    spec = importlib.util.spec_from_file_location(f"soft_funding_{name}", PRIOR/f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


market = load_module("market")
reference = load_module("reference")


def pinned(path, revision):
    name = path.relative_to(ROOT).as_posix()
    data = path.read_bytes().replace(b"\r\n", b"\n")
    assert data == subprocess.check_output(["git","show",f"{revision}:{name}"], cwd=ROOT)
    return sha256(data).hexdigest()


def gross_surplus(q, edges, risks, beta):
    return sum(a*x-r*x*x/2 for a,r,x in zip(edges,risks,q,strict=True))-beta*sum(q)**2/2


def transferable_planner(edges, risks, limits, beta, cap):
    # If the unconstrained optimum breaches the cap, maximize on the face x0+x1=cap.
    # Concavity and feasibility rule out a strict-slack optimum in that case.
    unconstrained = reference.exact_active_sets(edges,risks,limits,beta,False)
    if sum(unconstrained) <= cap:
        return unconstrained
    x0 = (edges[0]-edges[1]+risks[1]*cap)/sum(risks)
    x0 = min(limits[0],cap,max(F(0),cap-limits[1],x0))
    return x0,cap-x0


def case(k, alpha, eta, traders):
    edges, risks, limits = (tuple(map(F,traders[name])) for name in ("edge","risk","limit"))
    cap = alpha*k
    rights = tuple(min(limit,cap/2) for limit in limits)
    beta = eta/k
    result = market.balanced_call(edges,risks,rights,beta)
    q = result["lots"]
    assert q==reference.exact_active_sets(edges,risks,rights,beta,True)
    assert result["plannerLots"]==reference.exact_active_sets(edges,risks,rights,beta,False)
    quantity, price = sum(q), result["concession"]
    assert quantity<=cap and price==beta*quantity
    assert sum(price*x for x in q)==result["dealerCash"]+result["fundingCost"]
    alternatives = {F(0),cap,quantity/2,(quantity+cap)/2}
    assert all(price*y-beta*y*y/2<=result["dealerCash"] for y in alternatives)
    checks = len(alternatives)
    for i in range(2):
        deviations = {F(0),rights[i],q[i]/2,(q[i]+rights[i])/2}
        for x in deviations:
            payoff = edges[i]*x-risks[i]*x*x/2-beta*(x+q[1-i])*x
            assert payoff<=result["buyerCashAdjusted"][i]
        checks += len(deviations)
    planner = transferable_planner(edges,risks,limits,beta,cap)
    surplus = gross_surplus(planner,edges,risks,beta)
    assert surplus>=result["maxWelfare"]>=result["welfare"]
    return {**result,"cap":cap,"rights":rights,"unfilledRights":cap-quantity,
            "transferablePlannerLots":planner,"transferablePlannerSurplus":surplus,
            "entitlementLoss":surplus-result["maxWelfare"],"deviationChecks":checks}


def dynamics(cfg):
    k0, eta, rho = (F(cfg[name]) for name in ("anchor","eta","rho"))
    edges, risks, limits = (tuple(map(F,cfg["buyers"]["symmetric"][key])) for key in ("edge","risk","limit"))
    a,r = edges[0],risks[0]
    results = {}
    for alpha,b in product(map(F,cfg["capRates"]),map(F,cfg["exposures"])):
        boundary = (2*a/alpha-3*eta)/r
        cash_slope = rho+eta*alpha**2/2
        soft_slope,soft_curvature = reference.exact_derivatives(a,r,eta,k0,rho,b)
        low_slope = cash_slope if k0<=boundary else soft_slope
        high_slope = cash_slope if k0<boundary else soft_slope

        def cash(k):
            beta = eta/k
            q = min(a*k/(r*k+3*eta),alpha*k/2)
            assert q<min(limits)
            eq = market.balanced_call(edges,risks,[min(limit,alpha*k/2) for limit in limits],beta)
            assert eq["lots"]==(q,q)
            return beta*2*q,beta*(2*q)**2/2

        s0,p0 = cash(k0)

        def step(k):
            s,p = cash(k)
            return k0+rho*(k-k0)+(p-p0)-b*(s-s0)

        paths = {}
        for offset in cfg["offsets"]:
            k = k0+F(offset)
            path = [k]
            for _ in range(cfg["steps"]):
                assert k>0
                k = step(k)
                path.append(k)
            paths[offset]=path

        for side,slope in ((-1,low_slope),(1,high_slope)):
            h = side*F(1,10000)
            assert abs((step(k0+h)-k0)/h-slope) < F(1,1000)
        assert paths["0"]==[k0]*(cfg["steps"]+1)
        lower, upper = paths["-1/100"],paths["1/100"]
        assert (lower[-1]>lower[0])==(low_slope<1)
        assert (upper[-1]<upper[0])==(high_slope<1 or high_slope==1 and soft_curvature<0)
        results[f"{alpha}|{b}"]={"cutoff":boundary,"anchorPrice":s0,"anchorDealerCash":p0,
                                  "belowMultiplier":low_slope,"aboveMultiplier":high_slope,"paths":paths}
    return results


def encode(obj):
    return (json.dumps(obj,sort_keys=True,indent=2,default=str)+"\n").encode()


def main():
    if sys.argv[1:] not in (["record"],["verify"]):
        raise SystemExit("Use record or verify")
    cfg = json.loads((HERE/"protocol.json").read_bytes())
    old = {p.name:pinned(p,cfg["parent"]) for p in (PRIOR/"market.py",PRIOR/"reference.py")}
    registered = {name:pinned(HERE/name,FREEZE) for name in ("protocol.json","protocol.md","worker-contract.md")}
    static = {}
    for k,alpha,(name,buyers) in product(map(F,cfg["capital"]),map(F,cfg["capRates"]),cfg["buyers"].items()):
        static[f"{k}|{alpha}|{name}"] = case(k,alpha,F(cfg["eta"]),buyers)
    dynamic = dynamics(cfg)
    high = dynamic["1/3|18"]
    asymmetric = static["3|1/3|single-active"]
    assert (high["belowMultiplier"],high["aboveMultiplier"])==(F(5,9),F(3,2))
    assert (asymmetric["unfilledRights"],asymmetric["entitlementLoss"])==(F(1,2),F(1,2))
    assert static["3|1/3|no_trade"]["welfare"]==0
    assert dynamic["1/2|18"]["belowMultiplier"]==dynamic["1/2|18"]["aboveMultiplier"]==F(3,2)
    summary={"staticMarkets":len(static),"deviationChecks":sum(row["deviationChecks"] for row in static.values()),
             "capitalPaths":sum(len(row["paths"]) for row in dynamic.values()),
             "matchedBelowMultiplier":high["belowMultiplier"],"matchedAboveMultiplier":high["aboveMultiplier"],
             "illustrativeUnusedCapacity":asymmetric["unfilledRights"],
             "illustrativeEntitlementLoss":asymmetric["entitlementLoss"]}
    results = encode({"summary":summary,"markets":static,"capital":dynamic})
    manifest = encode({"id":cfg["id"],"evidenceClass":"C exact synthetic scenario",
                       "freeze":{"revision":FREEZE,"sha256":registered},
                       "inherited":{"revision":cfg["parent"],"sha256":old},
                       "sourceSha256":sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest(),
                       "outputs":{"results.json":{"bytes":len(results),"sha256":sha256(results).hexdigest()}}})
    if sys.argv[1]=="record":
        ARCHIVE.mkdir()
        (ARCHIVE/"results.json").write_bytes(results)
        (ARCHIVE/"manifest.json").write_bytes(manifest)
    else:
        assert (ARCHIVE/"results.json").read_bytes()==results and (ARCHIVE/"manifest.json").read_bytes()==manifest
    print(json.dumps({"summary":summary,"sha256":sha256(results).hexdigest()},default=str))


if __name__=="__main__":
    main()
