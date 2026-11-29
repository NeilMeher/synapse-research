"""Exact finite rack investment with separate project and producer accounts."""
from fractions import Fraction as F
from itertools import product

from capacity import solve as capacity


def producer_account(matrix, demand):
    a, b = matrix[0]
    c, d = matrix[1]
    determinant = (1-a)*(1-d)-b*c
    if determinant <= 0 or min(1-a-c, 1-b-d) < 0:
        raise ValueError("Unproductive input coefficient matrix")
    x = (((1-d)*demand[0]+b*demand[1])/determinant,
         (c*demand[0]+(1-a)*demand[1])/determinant)
    va = ((1-a-c)*x[0], (1-b-d)*x[1])
    if sum(va) != sum(demand) or any(
        x[index] != demand[index] + sum(k*v for k, v in zip(row, x, strict=True))
        for index, row in enumerate(matrix)
    ):
        raise AssertionError("Producer accounting does not reconcile")
    return x, va


def states(config):
    matrix = [[F(v) for v in row] for row in config["input_coefficients"]]
    for grid, capital, work in product(config["grid"], config["capital"], config["workload"]):
        name = f"{grid}/{capital}/{work}"
        workload = config["workload"][work]
        shared = {**config["fixed"], "power": config["grid"][grid], "capital": config["capital"][capital]}
        sources = {}
        for key, source in config["sources"].items():
            domestic = source["domestic"]
            output, va = producer_account(matrix, domestic)
            imported = source["cost"] - sum(domestic)
            if imported < 0 or not 0 <= config["deposit"] <= source["cost"]:
                raise ValueError("Invalid procurement spend or commitment deposit")
            limits = {**shared, "supply": source["supply"]}
            need = {resource: workload[resource] for resource in ("power","network","water")}
            need.update({"supply": 1, "site": 1, "capital": source["cost"]})
            for idx, amount in enumerate(output):
                # Convert the exact rational producer capacity comparison to integer units.
                resource = f"producer{idx}"
                limits[resource] *= amount.denominator
                need[resource] = amount.numerator
            record = capacity({"capacities":limits, "per_rack":need})
            sources[key] = {
                "cap": record["max_racks"],
                "binding": record["binding"],
                "margin": workload["revenue"] - source["cost"],
                "value_added": sum(va),
                "gross_output": sum(output),
                "imports": imported,
            }
        yield name, sources


def mean(values):
    values = list(values)
    return F(sum(values),len(values))


def scenario(profiles, allowed, config):
    hold = ("hold",0)
    all_actions = [hold]+[(key,n) for key in allowed for n in range(1,config["fixed"]["site"]+1)]
    def label(action):
        key,n = action
        return key if not n else f"{key}:{n}"

    def funded(a, state):
        key,n = a
        return n == 0 or n <= state[key]["cap"]

    def payoff(a, state):
        key,n = a
        if not n:
            return 0
        return n*(state[key]["margin"] if funded(a,state) else -config["deposit"])

    def ledger(a,state,field):
        key,n=a
        if n == 0 or not funded(a,state):
            return 0
        if field=="racks":
            return n
        return n*state[key][field]

    action_means = {a:mean(payoff(a,s) for s in profiles.values()) for a in all_actions}
    blind = max(action_means.values())
    blind_best = [a for a in all_actions if action_means[a] == blind]
    options = {name:[a for a in all_actions if funded(a,s)] for name,s in profiles.items()}
    conditional = {}
    for name,s in profiles.items():
        top = max(payoff(a,s) for a in options[name])
        conditional[name] = [a for a in options[name] if payoff(a,s)==top]
    gross = mean(payoff(conditional[name][0],s) for name,s in profiles.items())
    threshold = gross-blind
    fee = F(config["verification_fee"])
    fields = ("racks","value_added","gross_output","imports")
    verified_ranges = {}
    blind_ranges = {}
    for field in fields:
        limits = [list(ledger(a,s,field) for a in conditional[name]) for name,s in profiles.items()]
        verified_ranges[field] = [str(mean(min(x) for x in limits)),str(mean(max(x) for x in limits))]
        blinded = [mean(ledger(a,s,field) for s in profiles.values()) for a in blind_best]
        blind_ranges[field] = [str(min(blinded)),str(max(blinded))]
    def decision(price):
        value=gross-price
        if value > blind:
            return "verify"
        return "tie" if value == blind else "unverified"

    return {
        "blind_action_values": {label(a):str(v) for a,v in action_means.items()},
        "blind_best": [label(a) for a in blind_best],
        "conditional_best": {name:[label(a) for a in choices] for name,choices in conditional.items()},
        "blind_value": str(blind),
        "verification_gross": str(gross),
        "break_even_fee": str(threshold),
        "verification_net": str(gross-fee),
        "net_advantage": str(gross-fee-blind),
        "choice_at_fee": decision(fee),
        "fee_sensitivity": {str(x):decision(x) for x in (F(0),fee,threshold,threshold+F(1,8))},
        "funded_plan_counts": {name:len(choices)-1 for name,choices in options.items()},
        "verified_ranges": verified_ranges,
        "blind_ranges": blind_ranges,
    }


def evaluate(config):
    profiles = dict(states(config))
    return {
        "state_caps": {name:{key:{f:src[f] for f in ("cap","binding")} for key,src in state.items()}
                       for name,state in profiles.items()},
        "both_sources": scenario(profiles,list(config["sources"]),config),
        "local_only": scenario(profiles,["local"],config),
        "concurrency_cap_delta": {
            f"{grid}/{capital}": {
                key:profiles[f"{grid}/{capital}/high"][key]["cap"]-profiles[f"{grid}/{capital}/low"][key]["cap"]
                for key in config["sources"]
            }
            for grid,capital in product(config["grid"],config["capital"])
        },
    }
