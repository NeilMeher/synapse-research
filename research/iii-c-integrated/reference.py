"""Independently enumerate rack choices and complete contingent policies."""
from fractions import Fraction
from itertools import product


def evaluate(data):
    tables = {}
    resources = {}
    keys = tuple(data["sources"])
    max_size = data["fixed"]["site"]
    coeff = [[Fraction(n) for n in row] for row in data["input_coefficients"]]
    for g, k, w in product(data["grid"], data["capital"], data["workload"]):
        name = f"{g}/{k}/{w}"
        rates = data["workload"][w]
        tables[name] = {"hold":(0,0,0,0,0)}
        resources[name] = {}
        for key in keys:
            terms = data["sources"][key]
            d0,d1 = terms["domestic"]
            first,second = coeff
            # Eliminate the first equation before substituting back.
            x1 = (d1+second[0]*d0/(1-first[0]))/(1-second[1]-second[0]*first[1]/(1-first[0]))
            x0 = (d0+first[1]*x1)/(1-first[0])
            domestic = x0+x1-sum(coeff[i][j]*x for i in range(2) for j,x in enumerate((x0,x1)))
            imports = terms["cost"]-d0-d1
            if domestic+imports != terms["cost"] or imports < 0:
                raise AssertionError("Failed independent spend closure")

            def violations(n):
                tests = {
                    "power": n*rates["power"] > data["grid"][g],
                    "capital": n*terms["cost"] > data["capital"][k],
                    "network": n*rates["network"] > data["fixed"]["network"],
                    "water": n*rates["water"] > data["fixed"]["water"],
                    "site": n > max_size,
                    "supply": n > terms["supply"],
                    "producer0": n*x0 > data["fixed"]["producer0"],
                    "producer1": n*x1 > data["fixed"]["producer1"],
                }
                return sorted(resource for resource,v in tests.items() if v)

            accepted = [n for n in range(max_size+1) if not violations(n)]
            cap = max(accepted)
            resources[name][key] = {"cap":cap,"binding":violations(cap+1)}
            for n in range(1,max_size+1):
                label = f"{key}:{n}"
                if n in accepted:
                    tables[name][label] = (n*(rates["revenue"]-terms["cost"]),n,n*domestic,n*(x0+x1),n*imports)
                else:
                    tables[name][label] = (-n*data["deposit"],0,0,0,0)

    result = {
        "state_caps": resources,
        "concurrency_cap_delta": {
            f"{g}/{k}": {key:resources[f"{g}/{k}/high"][key]["cap"]-resources[f"{g}/{k}/low"][key]["cap"]
                         for key in keys}
            for g,k in product(data["grid"],data["capital"])
        },
    }

    num_states = len(tables)
    fee = Fraction(data["verification_fee"])
    fields = ("racks","value_added","gross_output","imports")
    policies_checked = {}
    for name,available in (("both_sources",keys),("local_only",("local",))):
        plans = ["hold"]+[f"{source}:{n}" for source in available for n in range(1,max_size+1)]
        state_names = list(tables)
        options = [[a for a in plans if a=="hold" or tables[state][a][1]>0] for state in state_names]
        blind_totals = {plan:sum(state[plan][0] for state in tables.values()) for plan in plans}
        blind = max(blind_totals.values())
        best_blind = [plan for plan in plans if blind_totals[plan]==blind]
        best_total = None
        verified_policies = []
        count = 0
        for policy in product(*options):
            value = sum(tables[state][plan][0] for state,plan in zip(state_names,policy,strict=True))
            count += 1
            if best_total is None or value > best_total:
                best_total = value
                verified_policies = [policy]
            elif value == best_total:
                verified_policies.append(policy)
        policies_checked[name] = count

        def summarize(policies):
            totals = [[] for _ in fields]
            for policy in policies:
                selected = [tables[state][a] for state,a in zip(state_names,policy,strict=True)]
                for i in range(len(fields)):
                    totals[i].append(sum(record[i+1] for record in selected))
            return {field:[str(Fraction(min(values),num_states)),str(Fraction(max(values),num_states))]
                    for field,values in zip(fields,totals,strict=True)}

        def decision(cost):
            diff = Fraction(best_total-blind,num_states)-cost
            return ("verify" if diff>0 else "unverified") if diff else "tie"

        optimal_by_state = {}
        for idx,state in enumerate(state_names):
            selected = {policy[idx] for policy in verified_policies}
            optimal_by_state[state] = [plan for plan in plans if plan in selected]
        threshold = Fraction(best_total-blind,num_states)
        result[name] = {
            "blind_action_values": {plan:str(Fraction(value,num_states)) for plan,value in blind_totals.items()},
            "blind_best": best_blind,
            "conditional_best": optimal_by_state,
            "blind_value": str(Fraction(blind,num_states)),
            "verification_gross": str(Fraction(best_total,num_states)),
            "break_even_fee": str(threshold),
            "verification_net": str(Fraction(best_total,num_states)-fee),
            "net_advantage": str(threshold-fee),
            "choice_at_fee": decision(fee),
            "fee_sensitivity": {str(x):decision(x) for x in (Fraction(0),fee,threshold,threshold+Fraction(1,8))},
            "funded_plan_counts": {state:len(choices)-1 for state,choices in zip(state_names,options,strict=True)},
            "verified_ranges": summarize(verified_policies),
            "blind_ranges": summarize([[plan]*num_states for plan in best_blind]),
        }
    return result, policies_checked
