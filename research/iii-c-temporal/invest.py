"""Date-zero discrete procurement with one costly supplier observation."""
from collections import defaultdict
from fractions import Fraction as F
from itertools import product

from reference import economic_reference, verify_signals
from schedule import revenue


def producer_account(action, matrix, m):
    d0, d1 = map(F, action["domestic"])
    (a,b),(c,d) = matrix
    determinant = (1-a)*(1-d)-b*c
    assert determinant>0 and max(a+c,b+d)<1
    x0 = (d0+b*(d1+c*d0/(1-a))/(1-d-b*c/(1-a)))/(1-a)
    x1 = (d1+c*x0)/(1-d)
    assert x0==((1-d)*d0+b*d1)/determinant and x1==(c*d0+(1-a)*d1)/determinant
    direct = action["capex"]-d0-d1
    assert direct>=0
    va0, va1 = x0*(1-a-c-m[0]), x1*(1-b-d-m[1])
    imports = m[0]*x0+m[1]*x1
    assert min(va0,va1,imports)>=0
    assert x0==d0+a*x0+b*x1 and x1==d1+c*x0+d*x1
    assert va0+va1+imports+direct==action["capex"]
    return {"gross":[x0,x1], "grossTotal":x0+x1, "domesticValueAdded":va0+va1,
            "intermediateImports":imports, "directImports":direct, "capex":action["capex"]}


def best_choice(mass, payoffs, actions):
    by_action = {a:sum(w*x for w,x in zip(mass,payoffs[a],strict=True)) for a in actions}
    value = max(by_action.values())
    return {"value": value, "actions": [a for a,v in by_action.items() if v==value]}


def signal_policy(prior, payoffs, likelihoods, names):
    signals = []
    value = F(0)
    for likelihood in likelihoods:
        weights = [p*q for p,q in zip(prior,likelihood,strict=True)]
        mass = sum(weights)
        if mass:
            best = best_choice(weights,payoffs,names)
            value += best["value"]
            signals.append({"mass":mass, "actions":best["actions"]})
        else:
            signals.append({"mass":0, "actions":[]})
    return {"value":value, "signals":signals}


def distribution(mass, values):
    out = defaultdict(F)
    for p,value in zip(mass,values,strict=True):
        if p:
            out[value] += p
    return {"mean":sum(value*p for value,p in out.items()),
            "negativeProbability":sum(p for value,p in out.items() if value<0),
            "mass":{str(value):out[value] for value in sorted(out)}}


def state_table(cfg, schedules, site, law, multiplier, joint):
    model = cfg["investment"]
    p = F(3,4)
    supplier = [(0,0,1-2*p+joint), (0,1,p-joint), (1,0,p-joint), (1,1,joint)]
    states = [(name, local, alternative, F(weights)*weight)
              for (name,weights),(local,alternative,weight) in product(law.items(),supplier)]
    assert all(row[3]>=0 for row in states) and sum(row[3] for row in states)==1
    for side in (1,2):
        assert sum(row[3] for row in states if row[side])==p
    payoffs = {mode:{a:[] for a in model["actions"]} for mode in ("temporal","aggregate")}
    for workload, local, alternative, _ in states:
        jobs = cfg["workloads"][workload]
        for name, action in model["actions"].items():
            n = sum(c*u for c,u in zip(action["ordered"],(local,alternative),strict=True))
            row = schedules[f"{site}|{workload}|{n}"]
            for mode,delivered in (("temporal",row["pooled"]["delivered"]),("aggregate",row["aggregateDelivered"])):
                operating = revenue(row["pooled"]["requested"],delivered,cfg["contract"],multiplier)["operatingPayoff"]
                assert operating==economic_reference(cfg,jobs,site,n,multiplier,mode)
                payoffs[mode][name].append(F(cfg["contract"]["discount"])*operating-action["capex"])
    for name in model["actions"]:
        assert all(x>=y for x,y in zip(payoffs["aggregate"][name],payoffs["temporal"][name],strict=True))
    return states, payoffs


def evaluate(cfg, schedules, matrix, imports):
    model = cfg["investment"]
    actions = model["actions"]
    assert all(value["capex"]>=0 for value in actions.values())
    accounts = {name:producer_account(action,matrix,imports) for name,action in actions.items()}
    rows, policies_checked = {}, 0
    for site, (law_name,law), joint, multiplier, capital in product(
        model["sites"],model["laws"].items(),model["jointUptime"],model["priceMultipliers"],model["capital"]
    ):
        states, payoffs = state_table(cfg, schedules, site, law, F(multiplier), F(joint))
        prior = [row[3] for row in states]
        options = [name for name,a in actions.items() if a["capex"]<=capital]
        assert "hold" in options
        both = {}
        for mode, values in payoffs.items():
            blind = best_choice(prior,values,options)
            signal_rows = {}
            for accuracy, fee in product(model["accuracy"],model["fees"]):
                p, expense = F(accuracy), F(fee)
                cond = [p if local else 1-p for _,local,_,_ in states]
                likelihood = [cond,[1-x for x in cond]]
                within = [a for a in options if actions[a]["capex"]+expense<=capital]
                yes = signal_policy(prior,values,likelihood,within)
                policies_checked += verify_signals(prior,values,likelihood,options,within,blind,yes)
                within_blind = best_choice(prior,values,within)["value"]
                gross_gain = yes["value"]-within_blind
                financing_loss = blind["value"]-within_blind
                net_gain = gross_gain-financing_loss-expense
                assert min(gross_gain,financing_loss)>=0 and net_gain==yes["value"]-expense-blind["value"]
                if p==F(1,2):
                    assert gross_gain==0
                signal_rows[f"{accuracy}|{fee}"] = {"affordable":within, "grossSignalGain":gross_gain,
                    "financingLoss":financing_loss, "netGain":net_gain, "purchase":net_gain>0,
                    "tiedChoice":net_gain==0, "signals":yes["signals"], "verifiedValueBeforeFee":yes["value"]}
            variance = {name:distribution(prior,by_state) for name,by_state in values.items()}
            both[mode] = {"blind":blind, "actions":variance, "signals":signal_rows}
        delta = both["aggregate"]["blind"]["value"]-both["temporal"]["blind"]["value"]
        loss_by_action = {a:both["aggregate"]["actions"][a]["mean"]-both["temporal"]["actions"][a]["mean"]
                          for a in options}
        assert 0<=delta<=max(loss_by_action.values())
        rows[f"{site}|{law_name}|{joint}|{multiplier}|{capital}"] = {
            **both, "states":[{"workload":w,"local":l,"alternative":z,"probability":m} for w,l,z,m in states],
            "aggregateOptimism":delta, "lostPayoffByAction":loss_by_action,
            "disjointOptima":set(both["aggregate"]["blind"]["actions"]).isdisjoint(both["temporal"]["blind"]["actions"]),
        }
    return rows,accounts,policies_checked
