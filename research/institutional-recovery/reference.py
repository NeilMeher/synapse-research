"""Rational forward-mass planning and independent recorded-world reconstruction."""
from fractions import Fraction as F
from functools import cache
from hashlib import sha256
from itertools import product
from math import fsum, isclose, sqrt
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "research/institutional-recovery"
BITS = (0, 1)
TOL = 1e-10


def load(path):
    return json.loads(path.read_bytes(), parse_float=F)


def verify(observed, expected, path="result"):
    if isinstance(expected, dict):
        if observed.keys() != expected.keys():
            raise ValueError(f"{path}: different fields")
        for key, value in expected.items():
            verify(observed[key], value, f"{path}/{key}")
    elif isinstance(expected, (list, tuple)):
        for i, (x, y) in enumerate(zip(observed, expected, strict=True)):
            verify(x, y, f"{path}/{i}")
    elif isinstance(expected, (float, int, F)) and not isinstance(expected, bool):
        if observed is None or not isclose(float(observed), float(expected), abs_tol=TOL, rel_tol=0):
            raise ValueError(f"{path}: {observed} versus {expected}")
    elif observed != expected:
        raise ValueError(f"{path}: {observed!r} versus {expected!r}")


def identity(path):
    data = path.read_bytes()
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def markov_plans(cfg, scene):
    """Optimize over conditional trees using unnormalized joint masses."""
    horizon, discount = cfg["horizon"], cfg["discount"]
    trade_plus = (cfg["lowDelivery"], cfg["highDelivery"])
    audit_plus = (1-scene["accuracy"], scene["accuracy"])
    prior = scene.get("prior", cfg["prior"])
    restore, fail = scene["restore"], scene["fail"]

    def move(low, high):
        return ((1-restore)*low+fail*high, restore*low+(1-fail)*high)

    def restrict(weights, positive, bit):
        return tuple(w*(p if bit else 1-p) for w, p in zip(weights, positive, strict=True))

    @cache
    def solve(t, low, high, remaining, fixed, blind):
        if t == horizon:
            assert not remaining
            return (0, 0, None, {})
        weights = low, high
        mandatory = remaining and (fixed == t or fixed is None and t == horizon-2)
        actions = ["audit"] if mandatory else ["wait", "trade"]
        if remaining and fixed is None and not mandatory:
            actions.append("audit")
        best = None
        for action in actions:
            shown = action == "trade" or action == "audit" and not blind
            children = {}
            b, s = F(0), F(0)
            for label in BITS if shown else (None,):
                mass = weights if label is None else restrict(weights, trade_plus if action=="trade" else audit_plus, label)
                branch = solve(t+1, *move(*mass), remaining and action!="audit", fixed, blind)
                children[label] = branch
                b += discount*branch[0]
                s += discount*branch[1]
                if action=="trade":
                    b += sum(mass)*((cfg["value"]-cfg["price"])*label-cfg["setup"])
                    s += sum(mass)*(cfg["price"]*label-cfg["effort"])
            if best is None or b>best[0]:
                if best is not None and b-best[0]<=cfg["tolerance"]*sum(weights):
                    raise ValueError("Nonzero exact action difference within the floating tie tolerance.")
                best = b, s, action, children
        return best

    histories = [restrict((1-prior, prior), trade_plus, bit) for bit in BITS]

    def plan(fixed, blind, token=True):
        trees = [solve(0, *move(*mass), token, fixed, blind) for mass in histories]
        buyer = sum(tree[0] for tree in trees)-(cfg["auditCost"] if token else 0)
        supplier = sum(tree[1] for tree in trees)
        return dict(slot=fixed, masked=blind, buyer=buyer, supplier=supplier,
                    welfare=buyer+supplier), trees

    def calendar(blind):
        return max((plan(t, blind) for t in range(horizon-1)), key=lambda row: row[0]["buyer"])

    candidates = dict(trigger=plan(None, False), calendar=calendar(False), maskedTrigger=plan(None, True),
                      maskedCalendar=calendar(True), noAudit=plan(None, False, False))
    values = {name: value for name, (value, _) in candidates.items()}
    trees = {name: trees for name, (_, trees) in candidates.items()}
    return values, trees, sum(histories[1]), [move(*m)[1]/sum(m) for m in histories]


def random_words(seed):
    """Mulberry32 using explicit modular arithmetic at each signed-word boundary."""
    cap = 4294967296
    while True:
        seed = (seed+0x6D2B79F5) % cap
        z = ((seed ^ (seed >> 15))*(seed | 1)) % cap
        z ^= (z + ((z ^ (z >> 7))*(z | 61)) % cap) % cap
        yield F(z ^ (z >> 14), cap)


def states(cfg, scene, draws):
    rates = [cfg["lowDelivery"], cfg["highDelivery"]]
    high = int(next(draws)<scene.get("prior", cfg["prior"]))
    initial = int(next(draws)<rates[high])
    branches = []
    for _ in range(cfg["horizon"]):
        high = int(next(draws)<[scene["restore"], 1-scene["fail"]][high])
        shipped = int(next(draws)<rates[high])
        report = int(next(draws)<[1-scene["accuracy"], scene["accuracy"]][high])
        branches.append((high, shipped, report))
    return initial, branches


def replay(cfg, scene, initial, branches, arm, trees):
    ticks = cfg["horizon"]
    paid = arm not in ("noAudit", "passive")
    masked = arm.startswith("masked")
    tree = None if arm=="passive" else trees[arm][initial]
    trust = cfg["lowDelivery"]+scene.get("prior", cfg["prior"])*(cfg["highDelivery"]-cfg["lowDelivery"])
    trust = (1-cfg["alpha"])*trust+cfg["alpha"]*initial
    trace = []
    revenues = yields = audited = excluded = destroyed = 0
    audit_date, high_trade = None, ticks
    buyer = -cfg["auditCost"] if paid else F(0)
    supplier = F(0)
    for t, (high, shipped, label) in enumerate(branches):
        action = tree[2] if tree else ("trade" if (cfg["value"]-cfg["price"])*trust>cfg["setup"] else "wait")
        signal = None
        weight = cfg["discount"]**t
        if action=="trade":
            signal = shipped
            old = revenues
            revenues += shipped
            yields += 1
            destroyed += 1-shipped
            assert 0<=old+shipped<=ticks
            if high and high_trade==ticks:
                high_trade=t
            buyer+=weight*(cfg["value"]*shipped-cfg["price"]*(revenues-old)-cfg["setup"])
            supplier+=weight*(cfg["price"]*(revenues-old)-cfg["effort"])
            trust = (1-cfg["alpha"])*trust+cfg["alpha"]*shipped
            trace.append(str(shipped))
        else:
            excluded+=high
            if action=="audit":
                audited+=1
                audit_date=t
                signal = None if masked else label
                trace.append("m" if masked else "a" if label else "b")
            else:
                trace.append("-")
        if tree:
            tree=tree[3][signal]
        assert revenues+destroyed==yields
    assert audited==int(paid)
    return dict(trace="".join(trace), auditDate=audit_date, buyer=buyer, supplier=supplier,
                welfare=buyer+supplier, trades=yields, audits=audited, exclusion=excluded,
                everHighTrade=int(high_trade<ticks), firstHighTrade=high_trade,
                cashTokens=ticks-revenues, delivered=revenues, destroyed=destroyed)


def exact_traps():
    cases={}
    for name, chance, delay in [("passive",F(0),1),("immediate",F(1,2),1),("late",F(1,2),2)]:
        masses = [F(0)]*5
        unresolved = F(0)
        for offer_path in product((None,0,1), repeat=4):
            probability = F(1)
            for label in offer_path:
                probability *= (1-chance) if label is None else chance*(F(4,5) if label else F(1,5))
            arrive = {time+delay: label for time, label in enumerate(offer_path) if label is not None}
            reputation = F(1,4)
            for t in range(1,5):
                if t in arrive:
                    reputation = (reputation+arrive[t])/2
                if reputation>=F(3,4):
                    masses[t]+=probability
                    break
            else:
                unresolved+=probability
        cases[name]=dict(masses=masses,unresolved=unresolved,restricted=sum(i*m for i,m in enumerate(masses))+4*unresolved)
    return cases


def label_fixture():
    results={}
    for name, exploration, low_q in [("ordinary", F(1,4),F(1,4)),("rare",F(1,20),F(1,4)),
                                      ("effortChanges",F(1,4),F(3,4))]:
        weighted = second = selected = reported = F(0)
        for p, q in [(1,F(3,4)), (exploration,low_q)]:
            for draw, bit in product(BITS, repeat=2):
                mass = F(1,2)*(p if draw else 1-p)*(q if bit else 1-q)
                weighted += mass*draw*bit/p
                second += mass*(draw*bit/p)**2
                reported += mass*draw*bit
                selected += mass*draw
        results[name]=dict(exposure=selected,completeCase=reported/selected,weighted=weighted,variance=second-weighted**2)
    return results | dict(noSupportBounds=[F(3,8),F(7,8)])


def public_game():
    accuracy = F(17,20)
    value = (2*accuracy-1)/2
    games=[]
    for c in [F(1,5),F(1,2),F(4,5)]:
        action_profiles=list(product(BITS, repeat=2))
        terms={r: tuple((value if sum(r)>0 else 0)-i*c for i in r) for r in action_profiles}
        pure=[r for r in action_profiles if terms[r][0]>=terms[(1-r[0],r[1])][0] and
              terms[r][1]>=terms[(r[0],1-r[1])][1]]
        p=(value-c)/value if c<value else None
        if p is not None:
            assert p*value==value-c
        games.append(dict(cost=c,equilibria=pure,symmetricMixed=p,sharedSurplus=2*value-c,
                          privateSurplus=value-c,costShareSurplus=value-c/2))
    return dict(value=value,provenance=dict(onePositive=accuracy,oneCopied=accuracy,
        twoIndependentPositives=accuracy**2/(accuracy**2+(1-accuracy)**2)),games=games)


def contract_paths(cfg, cash, patience, accuracy, upfront, rule, escrow):
    terms=cfg["terms"]
    payoffs={"decline":dict(buyer=terms["buyerOutside"],seller=terms["sellerOutside"])}
    P, Q, price2, q2 = terms["price"], terms["transit"], terms["secondPrice"], terms["secondTransit"]
    c = terms["effortCost"]
    assert q2*price2-terms["secondCost"] > 0
    fee = terms["auditCost"] if rule in ("audit","lateAudit") else 0
    paths=[]
    for action in ("shirk","work"):
        work = int(action=="work")
        if work and cash+upfront<c:
            continue
        buyer = seller = F(0)
        mass = F(0)
        for delivery, signal, second in product(BITS, repeat=3):
            renew = int(rule=="always" or (rule=="delivery" and delivery) or (rule=="audit" and signal))
            probs = (work*Q, accuracy if work else 1-accuracy, renew*q2)
            chance = (probs[0] if delivery else 1-probs[0])*(probs[1] if signal else 1-probs[1])*(
                probs[2] if second else 1-probs[2])
            if not chance:
                continue
            charge=upfront+(P-upfront)*delivery
            buyer+=chance*(terms["value"]*delivery-charge-fee+patience*(terms["secondValue"]-price2)*second)
            seller+=chance*(charge-work*c+patience*(price2*second-renew*terms["secondCost"]))
            terminal=[P+price2-charge-price2*second,cash+charge-work*c+price2*second,0,work*c]
            assert min(terminal)>=0 and sum(terminal)==P+price2+cash
            production=work+renew
            loss=production-delivery-second
            assert loss>=0
            paths.append(dict(action=action,delivered=delivery,bit=signal,second=second,chance=chance,cash=terminal,
                              produced=production,used=delivery+second,lost=loss))
            mass+=chance
        assert mass==1
        payoffs[action]=dict(buyer=buyer,seller=seller)
    best=max(v["seller"] for v in payoffs.values())
    responses=[k for k,v in payoffs.items() if v["seller"]==best]
    return dict(advance=upfront,rule=rule,escrow=escrow,payoffs=payoffs,bestResponses=responses,
                guaranteedBuyer=min(payoffs[k]["buyer"] for k in responses),paths=paths)


def fixture_report(cfg):
    cases=[]
    for cash, patience, accuracy in product(cfg["initialCash"],cfg["patience"],cfg["accuracy"]):
        rows=[contract_paths(cfg,cash,patience,accuracy,a,rule,False)
              for a,rule in product(cfg["advances"],cfg["rules"])]
        rows.append(contract_paths(cfg,cash,patience,accuracy,0,"delivery",True))
        outside=cfg["terms"]["buyerOutside"]
        best=max(outside,*(r["guaranteedBuyer"] for r in rows))
        winners=[{k:r[k] for k in ("advance","rule","escrow")} for r in rows if r["guaranteedBuyer"]==best]
        cases.append(dict(cash=cash,patience=patience,accuracy=accuracy,best=best,canDecline=best==outside,winners=winners,rows=rows))
    return dict(firstPassage=exact_traps(),eligibility=label_fixture(),collective=public_game(),contracts=cases)


def confirm(cfg, saved, trace):
    groups={}
    for scene in cfg["scenarios"]:
        name=scene["id"]
        n=scene["worlds"]
        vals, trees, positive, priors=markov_plans(cfg,scene)
        record=saved["scenarios"][name]
        verify(record["plans"],vals,name)
        verify(record["qualification"],positive,name)
        verify(record["initialBeliefs"],priors,name)
        verify(record["worlds"],n,name)
        rng=random_words(scene["seed"])
        replayed=[]
        for i in range(n):
            data=json.loads(next(trace))
            qualified, latent=states(cfg,scene,rng)
            verify(data["scenario"],name)
            verify(data["index"],i)
            verify(data["qualification"],qualified)
            verify(data["potentials"],"".join(str(4*h+2*y+a) for h,y,a in latent))
            decisions={arm:replay(cfg,scene,qualified,latent,arm,trees) for arm in cfg["arms"]}
            verify(data["arms"],decisions,f"{name}/{i}")
            replayed.append(decisions)
        groups[name]=replayed
        for arm in cfg["arms"]:
            metrics={}
            for key in ("buyer","supplier","welfare","trades","audits","exclusion","everHighTrade",
                        "firstHighTrade","cashTokens","delivered","destroyed"):
                metrics[key]=fsum(x[arm][key] for x in replayed)/n
            metrics["auditDates"]=[sum(x[arm]["auditDate"]==t for x in replayed) for t in range(cfg["horizon"]-1)]
            for party in ("buyer","supplier"):
                metrics[party+"LosesVsCalendar"]=sum(x[arm][party]<x["calendar"][party]-cfg["tolerance"] for x in replayed)/n
            verify(record["averages"][arm],metrics,f"averages/{name}/{arm}")
    if next(trace,None) is not None:
        raise ValueError("Unexpected additional worlds.")
    for spec in [cfg["primary"],*cfg["secondary"]]:
        a=[sum(weight*world[arm][spec["outcome"]] for arm,weight in spec["terms"].items())
           for world in groups[spec["scenario"]]]
        n=len(a)
        estimate=fsum(a)/n
        sd=sqrt(fsum((x-estimate)**2 for x in a)/(n-1))
        pad=float(cfg["critical"])*sd/sqrt(n)
        verify(saved["contrasts"][spec["id"]],spec | dict(trials=n,estimate=estimate,sd=sd,interval=[estimate-pad,estimate+pad]))
    return sum(map(len,groups.values()))


def main():
    cfg=load(BASE/"protocol.json")
    contracts=load(BASE/"contracts.json")
    if "--development" in sys.argv:
        dev=load(BASE/"development.json")
        results=json.load(sys.stdin)
        for scene in dev["scenarios"]:
            vals, _, _, _=markov_plans(dev,scene)
            verify(results["scenarios"][scene["id"]]["plans"],vals)
        print("Rational exact planning matched all four development regimes.")
        return
    if "--fixtures" in sys.argv:
        verify(json.load(sys.stdin),fixture_report(contracts))
        print("Verified exact hitting law, selection, public-information game and 1,248 commitment options.")
        return
    archive=ROOT/"research/evidence"/cfg["id"]
    manifest=load(archive/"manifest.json")
    verify(manifest["protocol"],identity(BASE/"protocol.json"))
    verify(manifest["inputs"]["contracts"],identity(BASE/"contracts.json"))
    verify(manifest["outputs"],{name:identity(archive/name) for name in ("summary.json","worlds.ndjson","fixtures.json")})
    verify(load(archive/"fixtures.json"),fixture_report(contracts))
    with (archive/"worlds.ndjson").open(encoding="utf-8") as trace:
        count=confirm(cfg,load(archive/"summary.json"),trace)
    print(f"Verified {count} independent worlds, six paired policies, all balances and 1,248 enumerated commitment options.")


if __name__=="__main__":
    main()
