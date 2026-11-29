"""Preregistered exact comparison of strategic calls, bilateral negotiation and welfare."""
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
PRIOR = HERE.parent/"iii-b2-strategic-call"
HARD = HERE.parent/"iii-b2-hard-collateral"
ARCHIVE = HERE.parent/"evidence"/"iii-b2-transferable-rights-001"
FREEZE = "0e937b5321aed6bbcbedc673b38ce0b9f5f2b804"


def load(path):
    spec = importlib.util.spec_from_file_location(f"prior_{path.parent.name}_{path.stem}",path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


market = load(PRIOR/"market.py")
reference = load(PRIOR/"reference.py")
hard = load(HARD/"run.py")


def pinned(path, revision):
    data = path.read_bytes().replace(b"\r\n",b"\n")
    rel = path.relative_to(ROOT).as_posix()
    assert data==subprocess.check_output(["git","show",f"{revision}:{rel}"],cwd=ROOT)
    return sha256(data).hexdigest()


def nash_payment(buyer, seller, escrow):
    lo, hi = max(F(0),-seller), min(escrow,buyer)
    if lo>hi:
        return None
    t = min(hi,max(lo,(buyer-seller)/2))
    return t if (buyer-t)*(seller+t)>0 else None


def payment_reference(buyer, seller, escrow):
    # A quadratic can only attain its maximum at a feasible endpoint or stationary point.
    points = {F(0),escrow,buyer,-seller,(buyer-seller)/2}
    feasible = [(buyer*s + buyer*seller-s*seller-s*s,s) for s in points
                if 0<=s<=escrow and buyer>=s and seller>=-s]
    if not feasible:
        return None
    score,t = max(feasible)
    return t if score>0 else None


def settle(orders, beta, edges, risks, wealth, rights=None, signed=F(0), price=F(0), moved=F(0)):
    q = sum(orders)
    s = beta*q
    charges = tuple(s*x for x in orders)
    transfers = (-signed,signed)
    cash = tuple(w-p+t for w,p,t in zip(wealth,charges,transfers,strict=True))
    utilities = tuple(a*x-r*x*x/2-p+t for a,r,x,p,t in zip(edges,risks,orders,charges,transfers,strict=True))
    opening_inventory = F(6)
    inventory = opening_inventory-q
    funding = beta*q*q/2
    dealer = sum(charges)-funding
    assert min(*cash,inventory)>=0 and inventory+sum(orders)==opening_inventory
    assert sum(transfers)==0 and sum(cash)+dealer+funding==sum(wealth)
    assert not rights or all(0<=x<=r for x,r in zip(orders,rights,strict=True))
    assert abs(signed)==price*moved
    return {"orders":orders,"quantity":q,"rights":rights,"transferredRights":moved,"signedPayment":signed,
            "rightsPrice":price,"assetPrice":s,"traderUtilities":utilities,"traderCash":cash,
            "dealerInventory":inventory,"funding":funding,"dealerCash":dealer,"welfare":sum(utilities)+dealer}


def strategies(edges, risks, limits, beta):
    chosen = market.quantities(edges,[r+beta for r in risks],limits,beta)
    assert chosen==reference.exact_active_sets(edges,risks,limits,beta,True)
    checks = 0
    for i in range(2):
        q,other = chosen[i],chosen[1-i]
        def payoff(x):
            return edges[i]*x-risks[i]*x*x/2-beta*(x+other)*x
        for x in {F(0),limits[i],q/2,(q+limits[i])/2}:
            assert payoff(x)<=payoff(q)
            checks+=1
    return chosen,checks


def outcomes(cfg,k,group):
    edge,risk,escrow = (tuple(map(F,group[name])) for name in ("edges","risk","escrow"))
    wealth,limits = (tuple(map(F,cfg[name])) for name in ("wealth","personalLimits"))
    cap,beta = F(cfg["alpha"])*k,F(cfg["eta"])/k

    def strategy(rights):
        bounds = limits if rights is None else tuple(map(min,limits,rights))
        return strategies(edge,risk,bounds,beta)

    q,checks = strategy(None)
    a = settle(q,beta,edge,risk,wealth)
    initial = (cap/2,cap/2)
    q,count = strategy(initial)
    checks+=count
    b = settle(q,beta,edge,risk,wealth,initial)
    d0 = b["traderUtilities"]
    deals, audit = [], []
    for share in map(F,cfg["rightsShares"]):
        rights = (share*cap,(1-share)*cap)
        assert sum(rights)==cap
        if rights==initial:
            continue
        buyer = 0 if rights[0]>initial[0] else 1
        seller = 1-buyer
        moved = abs(rights[0]-initial[0])
        q,count = strategy(rights)
        checks+=count
        no_payment = settle(q,beta,edge,risk,wealth,rights)
        dg = tuple(x-y for x,y in zip(no_payment["traderUtilities"],d0,strict=True))
        pmt = nash_payment(dg[buyer],dg[seller],escrow[buyer])
        assert pmt==payment_reference(dg[buyer],dg[seller],escrow[buyer])
        audit.append({"share":share,"buyer":buyer,"buyerGain":dg[buyer],"sellerGain":dg[seller],
                      "escrow":escrow[buyer],"payment":pmt})
        if pmt is None:
            continue
        result = settle(q,beta,edge,risk,wealth,rights,pmt if buyer==0 else -pmt,pmt/moved,moved)
        increments = tuple(x-y for x,y in zip(result["traderUtilities"],d0,strict=True))
        assert min(increments)>0 and 0<=pmt<=escrow[buyer]<=wealth[buyer]
        assert result["quantity"]<=cap
        deals.append((increments[0]*increments[1],-moved,-share,result))
    c = max(deals,key=lambda row:row[:3])[3] if deals else b
    ties = sum(row[0]==max(deals,key=lambda item:item[0])[0] for row in deals)
    planner_q = hard.transferable_planner(edge,risk,limits,beta,cap)
    d = settle(planner_q,beta,edge,risk,wealth)
    assert d["quantity"]<=cap and d["welfare"]>=max(b["welfare"],c["welfare"])
    # A concave optimum has no positive directional derivative toward any feasible vertex.
    g = [edge[i]-risk[i]*planner_q[i]-beta*sum(planner_q) for i in range(2)]
    for q0 in {F(0),min(limits[0],cap),max(F(0),cap-limits[1])}:
        for q1 in {F(0),min(limits[1],cap-q0)}:
            assert sum(grad*(x-current) for grad,x,current in zip(g,(q0,q1),planner_q,strict=True))<=0
    for state in (b,c):
        assert sum(state["rights"])==cap
    return {"A":a,"B":b,"C":c,"D":d,"positiveProductMaximizers":ties,
            "paymentOptions":audit,"strategicDeviations":checks,"cap":cap}


def derivatives(key,k,eta,alpha,side):
    # The registered dynamic group has a=2, r=1. Choices are single-active locally.
    q0, dq0 = alpha*k/2,alpha/2
    capped = key in ("B","D") or key=="C" and (k<4 or k==4 and side<0)
    if capped:
        dq = alpha/2 if key=="B" else alpha
        q = dq*k
    else:
        q = 2*k/(k+2*eta)
        dq = 4*eta/(k+2*eta)**2
    s, ds = eta*q/k,eta*(dq-q/k)/k
    dcash = eta*q/k*(dq-q/(2*k))
    dp = F(0)
    if key=="C":
        def net(x):
            return 2*x-x*x/2-eta*x*x/k
        def dnet(x,dx):
            return (2-x-2*eta*x/k)*dx+eta*x*x/k**2
        dp = (dnet(q,dq)-dnet(q0,dq0)-(net(q)-net(q0))/k)/(alpha*k)
    return ds,dcash,dp


def dynamic(cfg):
    rho,eta,alpha = (F(cfg[p]) for p in ("rho","eta","alpha"))
    settings = cfg["types"]["asymmetric"]
    market_cache = {}
    def at(k):
        if k not in market_cache:
            market_cache[k]=outcomes(cfg,k,settings)
        return market_cache[k]
    out = {}
    for anchor,b,l,key in product(map(F,cfg["anchors"]),map(F,cfg["legacy"]),map(F,cfg["passThrough"]),"ABCD"):
        baseline = at(anchor)[key]
        def step(k):
            x = at(k)[key]
            return (anchor+rho*(k-anchor)+x["dealerCash"]-baseline["dealerCash"]
                    -b*(x["assetPrice"]-baseline["assetPrice"]+l*(x["rightsPrice"]-baseline["rightsPrice"])))
        slopes = []
        for side in (-1,1):
            ds,dc,dp = derivatives(key,anchor,eta,alpha,side)
            slope = rho+dc-b*(ds+l*dp)
            delta = side*F(1,10_000)
            assert abs((step(anchor+delta)-anchor)/delta-slope)<F(1,1000)
            slopes.append(slope)
        paths = {}
        for offset in cfg["offsets"]:
            k = anchor+F(offset)
            path = [k]
            for _ in range(cfg["steps"]):
                assert k>0
                k = step(k)
                path.append(k)
            paths[offset]=path
        assert all(k==anchor for k in paths["0"])
        out[f"{anchor}|{b}|{l}|{key}"]={"below":slopes[0],"above":slopes[1],"paths":paths}
    return out


def midpoint_example():
    seller,buyer = F(1),F(2)
    truth = (seller+buyer)/2
    low_bid = (seller+F(3,2))/2
    high_ask = (F(3,2)+buyer)/2
    assert low_bid<truth<high_ask
    return {"honestPrice":truth,"buyerShadingPrice":low_bid,"sellerInflationPrice":high_ask,
            "buyerGainFromMisreport":truth-low_bid,"sellerGainFromMisreport":high_ask-truth}


def encode(obj):
    return (json.dumps(obj,sort_keys=True,indent=2,default=str)+"\n").encode()


def main():
    if sys.argv[1:] not in (["record"],["verify"]):
        raise SystemExit("Use record or verify")
    cfg=json.loads((HERE/"protocol.json").read_bytes())
    inherited={p.relative_to(ROOT).as_posix():pinned(p,cfg["parent"]) for p in
               (PRIOR/"market.py",PRIOR/"reference.py",HARD/"run.py")}
    registration={name:pinned(HERE/name,FREEZE) for name in ("protocol.json","protocol.md","worker-contract.md")}
    cases={f"{k}|{group}":outcomes(cfg,k,cfg["types"][group])
           for k,group in product(map(F,cfg["capitals"]),cfg["types"])}
    paths=dynamic(cfg)
    match=cases["3|asymmetric"]
    assert match["C"]["welfare"]==match["D"]["welfare"]==F(4,3)
    assert match["C"]["welfare"]-match["B"]["welfare"]==F(1,2)
    threshold=paths["3|18|16/81|C"]
    assert threshold["paths"]["-1/100"]==[F(299,100)]*5 and threshold["paths"]["1/100"]==[F(301,100)]*5
    assert all(cases[f"{k}|cashBlocked"]["C"]==cases[f"{k}|cashBlocked"]["B"] for k in cfg["capitals"])
    assert all(cases[f"{k}|noTrade"]["C"]["quantity"]==0 for k in cfg["capitals"])
    assert cases["5|asymmetric"]["C"]["welfare"]<cases["5|asymmetric"]["D"]["welfare"]
    summary={"matchedWelfareRecovered":F(1,2),"matchedRightsPrice":match["C"]["rightsPrice"],
             "stableWithNoMark":paths["3|18|0|C"]["below"],
             "fullPassThroughMultiplier":paths["3|18|1|C"]["below"],
             "neutralPassThrough":F(16,81),
             "kinkLeft":paths["4|18|0|C"]["below"],"kinkRight":paths["4|18|0|C"]["above"],
             "marketCases":len(cases),"strategicDeviations":sum(x["strategicDeviations"] for x in cases.values()),
             "bargainingCandidates":sum(len(x["paymentOptions"]) for x in cases.values()),
             "capitalPaths":sum(len(row["paths"]) for row in paths.values())}
    result=encode({"summary":summary,"markets":cases,"capital":paths,"midpointCounterexample":midpoint_example()})
    metadata=encode({"id":cfg["id"],"evidenceClass":"C exact synthetic scenario",
                     "freeze":{"revision":FREEZE,"sha256":registration},
                     "inherited":{"revision":cfg["parent"],"sha256":inherited},
                     "sourceSha256":sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest(),
                     "outputs":{"results.json":{"sha256":sha256(result).hexdigest(),"bytes":len(result)}}})
    if sys.argv[1]=="record":
        ARCHIVE.mkdir()
        (ARCHIVE/"results.json").write_bytes(result)
        (ARCHIVE/"manifest.json").write_bytes(metadata)
    else:
        assert (ARCHIVE/"results.json").read_bytes()==result and (ARCHIVE/"manifest.json").read_bytes()==metadata
    print(json.dumps({"summary":summary,"sha256":sha256(result).hexdigest()},default=str))


if __name__=="__main__":
    main()
