"""Exact reference based on rational conditional laws and transaction settlement."""
from fractions import Fraction as F
from itertools import product
from math import comb, prod
from pathlib import Path
import json
import sys

BASE = Path(__file__).resolve().parents[2]
CFG = json.loads((Path(__file__).parent / "protocol.json").read_bytes())
N, ACC, RHO = CFG["traders"], F(CFG["accuracy"]), F(CFG["correlation"])
V = (CFG["anchor"] - CFG["shock"], CFG["anchor"] + CFG["shock"])
LIMIT = F(str(CFG["tolerance"]))
BITS = (0, 1)


def match(archived, actual, loc="root"):
    if isinstance(actual, dict):
        assert archived.keys() == actual.keys(), loc
        for key, value in actual.items():
            match(archived[key], value, f"{loc}.{key}")
    elif isinstance(actual, (tuple, list)):
        assert len(archived) == len(actual), loc
        for i, value in enumerate(actual):
            match(archived[i], value, f"{loc}[{i}]")
    elif isinstance(actual, F):
        assert abs(F(str(archived)) - actual) <= LIMIT, (loc, archived, actual)
    else:
        assert archived == actual, (loc, archived, actual)


def conditional_count(law):
    rising = lambda s, k: prod(s+i for i in range(k))
    a, b = ACC*(1/RHO-1), (1-ACC)*(1/RHO-1)
    probabilities = []
    for k in range(N+1):
        iid = comb(N,k) * ACC**k * (1-ACC)**(N-k)
        if law == "shared":
            common = 1-ACC if k == 0 else ACC if k == N else 0
            probabilities.append((1-RHO)*iid + RHO*common)
        elif law == "beta":
            probabilities.append(comb(N,k)*rising(a,k)*rising(b,N-k)/rising(a+b,N))
        else:
            probabilities.append(iid)
    assert all(p > 0 for p in probabilities)
    assert sum(probabilities) == 1
    return probabilities


def verify_moments(law, law_mass):
    # Resolve every labelled correctness mask using exchangeability. This
    # independently checks weighted exposures which need not be exchangeable.
    paths = [(x, law_mass[sum(x)] / comb(N, sum(x))) for x in product(BITS, repeat=N)]
    mean = [sum(w * x[i] for x, w in paths) for i in range(N)]
    assert all(a == ACC for a in mean)
    triples = sum(w*x[0]*x[1]*x[2] for x,w in paths)
    second = sum(w*x[0]*x[1] for x,w in paths)
    correlation = (second-ACC**2)/(ACC*(1-ACC))
    assert correlation == (0 if law == "independent" else RHO)
    exposures = [sum(w*(sum(k*(2*hit-1) for k,hit in zip(size,x))-(2*ACC-1)*sum(size))**2
                     for x,w in paths) for size in CFG["exposure"]]
    return {
        "mass":law_mass, "meanReliability":ACC, "correlation":correlation,
        "majority":sum(w*(1 if sum(x)>N/2 else F(1,2) if sum(x)*2==N else 0) for x,w in paths),
        "unanimousError":law_mass[0], "unanimousCorrect":law_mass[-1],
        "variance":sum(w*(sum(x)-N*ACC)**2 for x,w in paths),
        "third":triples, "exposure":exposures,
    }


def accounts(skew, sizes):
    return ([CFG["traderCash"]*x for x in sizes]+[CFG["dealerCash"],0],
            [CFG["traderAssets"]*x for x in sizes]+[CFG["inventoryTarget"]+skew,0])


def clearing(orders, state, term, mark, trade_fee, access_fees=None):
    cash, assets = [list(a) for a in state]
    fee_pool, dealer = len(orders)+1, len(orders)
    j = assets[dealer]-CFG["inventoryTarget"]
    assert abs(j) <= term["limit"]
    net = sum(orders)
    room = term["limit"] + (j if net >= 0 else -j)
    dealer_quantity = min(abs(net), room) * (1 if net >= 0 else -1)
    rejected = abs(net-dealer_quantity)
    majority_side = [i for i,o in enumerate(orders) if net*o>0]
    majority_size = sum(abs(orders[i]) for i in majority_side)
    executed = [o/F(1) for o in orders]
    for i in majority_side:
        executed[i] *= 1 - F(rejected)/majority_size
    assert sum(executed) == dealer_quantity
    assert all(abs(left) <= abs(right) and left*right >= 0 for left,right in zip(executed,orders))
    risk = lambda z: F(CFG["inventoryPenalty"],2)*z*z
    if term["quote"] == "prescribed":
        price = CFG["anchor"]+F(CFG["inventoryPenalty"],2)*dealer_quantity
    else:
        price = mark
        if dealer_quantity and term["quote"] == "inventory":
            price += (risk(j-dealer_quantity)-risk(j))/dealer_quantity
    if term["quote"] == "inventory":
        assert dealer_quantity*(price-mark) == risk(j-dealer_quantity)-risk(j)
    fees = access_fees if access_fees is not None else [0]*len(orders)
    for i,q in enumerate(executed):
        charge = abs(q)*trade_fee + fees[i]
        if q > 0:
            assert price <= CFG["bidLimit"]
        if q < 0:
            assert price >= CFG["askLimit"]
        assert cash[i] >= charge + max(q,0)*price and assets[i] >= -q
        cash[i] -= charge + q*price
        assets[i] += q
        cash[fee_pool] += charge
        cash[dealer] += q*price
        assets[dealer] -= q
    assert min(cash+assets)>=0
    assert [sum(cash),sum(assets)] == list(map(sum,state))
    assert assets[dealer] == CFG["inventoryTarget"]+j-dealer_quantity
    assert abs(j-dealer_quantity) <= term["limit"]
    return {"end":(cash,assets),"executed":executed,"price":price,"rejected":rejected,
            "dealer":dealer_quantity,"nextSkew":j-dealer_quantity}


def paths(law_mass, term):
    skews = term.get("skews",CFG["inventorySkews"])
    rows = []
    for state,j,k in product(BITS,skews,range(N+1)):
        raw=[1]*k+[-1]*(N-k)
        mass=law_mass[k if state else N-k]/(2*len(skews))
        p = law_mass[k]/(law_mass[k]+law_mass[N-k])
        mark = p*V[1]+(1-p)*V[0]
        fills = clearing(raw, accounts(j,[1]*N), term, mark, F(CFG["perFillFee"]))
        report = (fills["price"] > CFG["anchor"]) - (fills["price"] < CFG["anchor"])
        rows.append({"state":state,"ones":k,"skew":j,"mass":mass,"mark":mark,"posterior":p,
                     "requested":sum(raw),"report":report,**fills})
    assert sum(row["mass"] for row in rows)==1
    return rows


def average(rows,f):
    return sum(row["mass"]*f(row) for row in rows)


def market(rows):
    error=lambda r:abs(r["price"]-V[r["state"]])
    share=F(CFG["tailMass"])
    # Finite expected shortfall from the stop-loss representation at the quantile.
    losses=sorted(set(error(r) for r in rows))
    q=next(x for x in losses if average(rows,lambda r:error(r)<=x)>=1-share)
    data={
        "states":len(rows),"unfilled":average(rows,lambda r:r["rejected"]),
        "binding":average(rows,lambda r:bool(r["rejected"])),
        "requestedNet":average(rows,lambda r:abs(r["requested"])),
        "dealerLots":average(rows,lambda r:abs(r["dealer"])),
        "grossFilled":average(rows,lambda r:sum(map(abs,r["executed"]))),
        "closingInventory":average(rows,lambda r:abs(r["nextSkew"])),
        "markMSE":average(rows,lambda r:(r["mark"]-V[r["state"]])**2),
        "priceMSE":average(rows,lambda r:error(r)**2),
        "quoteWedgeSquared":average(rows,lambda r:(r["price"]-r["mark"])**2),
        "tailProbability":average(rows,lambda r:error(r)>=CFG["tailThreshold"]),
        "expectedShortfall":q+average(rows,lambda r:max(error(r)-q,0))/share,
        "fees":average(rows,lambda r:r["end"][0][-1]),
        "ledger":[{**{k:r[k] for k in ("state","ones","skew","mass","requested","mark","price","nextSkew")},
                   "executed":r["dealer"],"unfilled":r["rejected"],"cash":r["end"][0],"assets":r["end"][1]} for r in rows]
    }
    assert data["grossFilled"] + data["unfilled"] == N
    assert data["priceMSE"] == data["markMSE"] + data["quoteWedgeSquared"]
    return data


def feedback(rows, term):
    headers=[]
    policies=CFG["feedback"]["policies"]
    result={name:dict.fromkeys(("brier","exposure","unfilled","priceMSE","dealerLots"),F(0)) for name in policies}
    # Take the distinguished trader's signal by summing equal-mass labelled
    # order vectors in each count group independently of the updating engine.
    labels_by_count={k:[x[0] for x in product(BITS,repeat=N) if sum(x)==k] for k in range(N+1)}
    for j,y in product(CFG["inventorySkews"],(-1,0,1)):
        group=[r for r in rows if (r["skew"],r["report"])==(j,y)]
        if not group:
            continue
        empirical={t:sum(r["mass"] for r in group if r["state"]==t) for t in BITS}
        forecasts={name:[] for name in policies}
        for x in BITS:
            joint=[sum(r["mass"]*F(labels_by_count[r["ones"]].count(x),comb(N,r["ones"]))
                       for r in group if r["state"]==t) for t in BITS]
            correct=joint[1]/sum(joint)
            naive_joint=[empirical[t]*(ACC if x==t else 1-ACC) for t in BITS]
            for name,value in {
                "ignore":ACC if x else 1-ACC, "conditional":correct,"naive":naive_joint[1]/sum(naive_joint),
                "distorted":correct**2/(correct**2+(1-correct)**2)}.items():
                forecasts[name].append(value)
        headers.append({"skew":j,"report":y,"mass":sum(empirical.values()),"forecast":forecasts})
        for r in group:
            for name,pair in forecasts.items():
                p=[pair[1]]*r["ones"]+[pair[0]]*(N-r["ones"])
                orders=[2*pp-1 for pp in p]
                after=clearing(orders,r["end"],term,r["mark"],F(CFG["perFillFee"]))
                metrics={"brier":sum((pp-r["state"])**2 for pp in p)/N,
                         "exposure":sum(map(abs,orders)),"unfilled":after["rejected"],
                         "priceMSE":(after["price"]-V[r["state"]])**2,"dealerLots":abs(after["dealer"])}
                for k,v in metrics.items():
                    result[name][k]+=r["mass"]*v
    assert result["conditional"]["brier"]<=result["naive"]["brier"]
    assert result["conditional"]["brier"]<=result["ignore"]["brier"]
    return {"histories":headers,"metrics":result}


def adoption(lots,width,revealed):
    cost=CFG["adoption"]["fee"]
    profiles=[]
    for key in range(2**len(lots)):
        eligible=[bool(key&(1<<i)) for i in range(len(lots))]
        depth=sum(k for flag,k in zip(eligible,lots) if flag)
        fill=min(depth,width)
        g=0 if revealed else CFG["shock"]*(2*ACC-1)
        average_edge = g-F(CFG["inventoryPenalty"],2)*fill
        profits=[F(k*fill,depth)*average_edge-cost if flag else F(0) for flag,k in zip(eligible,lots)]
        squared=F(0)
        ledgers=[]
        for report in BITS:
            p=ACC if report else 1-ACC
            mark=V[0]+(V[1]-V[0])*(p if revealed and depth else F(1,2))
            sign=2*report-1
            q=[k*sign if flag else 0 for k,flag in zip(lots,eligible)]
            out=clearing(q,accounts(0,lots),{"limit":width,"quote":"inventory"},mark,0,
                         [cost if flag else 0 for flag in eligible])
            value=V[1]*p+V[0]*(1-p)
            for i,transfer in enumerate(out["executed"]):
                assert profits[i]==transfer*(value-out["price"])-(cost if eligible[i] else 0)
            squared+=(p*(out["price"]-V[1])**2+(1-p)*(out["price"]-V[0])**2)/2
            ledgers.append({"signal":report,"price":out["price"],"executed":out["executed"],
                            "cash":out["end"][0],"assets":out["end"][1]})
        profiles.append({"mask":key,"intended":depth,"executed":F(fill),"payoff":profits,
                         "aggregate":sum(profits),"priceMSE":squared,"flows":ledgers})
    equilibria=[p["mask"] for p in profiles if all(
        value>=profiles[p["mask"]^(1<<i)]["payoff"][i] for i,value in enumerate(p["payoff"]))]
    max_profit=[p["mask"] for p in profiles if p["aggregate"]==max(q["aggregate"] for q in profiles)]
    return {"lots":lots,"limit":width,"revealed":revealed,"equilibria":equilibria,
            "maxProfit":max_profit,"profiles":profiles}


def main():
    root=BASE/"research"/"evidence"/CFG["id"]
    archived=json.loads((root/"study.json").read_bytes(),parse_float=F)
    markets,moments,cognition={},{},{}
    for law in CFG["laws"]:
        mass=conditional_count(law)
        moments[law]=verify_moments(law,mass)
        markets[law]={}
        for term in CFG["arms"]:
            rows=paths(mass,term)
            markets[law][term["id"]]=market(rows)
            if term["id"]==CFG["feedback"]["arm"]:
                cognition[law]=feedback(rows,term)
    for moment in ("meanReliability","correlation","variance"):
        assert moments["shared"][moment] == moments["beta"][moment]
    for law in ("shared","beta"):
        assert markets[law]["bandInventory"]["binding"]>0
        assert markets[law]["deepInventory"]["unfilled"]==0
        assert markets[law]["bandInventory"]["unfilled"]==markets[law]["bandBayes"]["unfilled"]
    def gap(arm):
        return markets["shared"][arm]["unfilled"]-markets["beta"][arm]["unfilled"]
    contrast=gap("bandInventory")-gap("deepInventory")
    assert gap("centerTight")<0<gap("centerWide")
    study={"id":CFG["id"],"evidence":"A","stage":"exact","markets":markets,
           "moments":moments,"contrast":contrast,"cognition":cognition}
    match(archived,study)
    settings=CFG["adoption"]
    a={"id":settings["id"],"deep":adoption(settings["lots"],settings["deep"],False),
       "band":adoption(settings["lots"],settings["band"],False),
       "concentrated":adoption(settings["concentrated"],settings["deep"],False),
       "revealed":adoption(settings["lots"],settings["deep"],True),
       "partition":adoption([4,4],settings["deep"],False)}
    match(json.loads((root/"adoption.json").read_bytes(),parse_float=F),a)
    assert a["deep"]["profiles"][15]["priceMSE"] == a["partition"]["profiles"][3]["priceMSE"]
    assert a["deep"]["profiles"][15]["aggregate"] != a["partition"]["profiles"][3]["aggregate"]
    cells=sum(len(arm["ledger"]) for law in markets.values() for arm in law.values())
    profiles=sum(len(arm["profiles"]) for k,arm in a.items() if k!="id")
    if "--details" in sys.argv:
        details={"contrast":str(contrast),"gaps":{arm:str(gap(arm)) for arm in markets["shared"]},
                 "markets":{law:{arm:{k:float(v[k]) for k in
                    ("unfilled","binding","dealerLots","priceMSE","markMSE","tailProbability","expectedShortfall")}
                    for arm,v in rows.items()} for law,rows in markets.items()},
                 "feedback":{law:{name:{k:float(v) for k,v in row.items()} for name,row in x["metrics"].items()}
                    for law,x in cognition.items()},
                 "adoption":{name:{"equilibria":x["equilibria"],"maxProfit":x["maxProfit"]}
                    for name,x in a.items() if name!="id"}}
        print(json.dumps(details,indent=2))
    print(f"Verified 3 labelled signal laws, {cells} grouped ledgers, second-call histories, "
          f"{profiles} complete adoption profiles and their unilateral deviations. Primary interaction {contrast} lots.")


if __name__ == "__main__":
    main()
