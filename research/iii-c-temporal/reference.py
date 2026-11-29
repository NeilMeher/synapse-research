"""Explicit two-slot assignment and exact posterior-policy reference."""
from fractions import Fraction as F
from itertools import product


WINDOWS = ((0, 0), (1, 1), (0, 1))


def deficits(capacity, jobs):
    return [sum(n for _, a, b, n in jobs if all(mask & (1 << t) for t in range(a, b+1)))
            - sum(c for t, c in enumerate(capacity) if mask & (1 << t)) for mask in range(4)]


def enumerate_units(capacity, jobs):
    """Assign each unit to an eligible slot or mark it unserved, merging identical states."""
    states = {(capacity[0], capacity[1], 0, 0)}
    for kind, start, end, count in jobs:
        for _ in range(count):
            new = set(states)
            for first, second, reserved, spot in states:
                r, s = reserved+(kind=="reserved"), spot+(kind=="spot")
                if start==0 and first:
                    new.add((first-1, second, r, s))
                if end==1 and second:
                    new.add((first, second-1, r, s))
            states = new
    reserved = max(r for _, _, r, _ in states)
    total = max(r+s for _, _, r, s in states)
    assert any(r==reserved and r+s==total for _, _, r, s in states)
    return {"reserved": reserved, "total": total}, states


def verify_cuts(solve):
    counts = {"exactAllocationComparisons": 0, "slotMarginals": 0, "windowMarginals": 0}
    for vector in product(range(3), repeat=6):
        jobs = [[kind, start, end, n]
                for (kind,(start,end)), n in zip(product(("reserved","spot"),WINDOWS),vector,strict=True)]
        for cap in product(range(4), repeat=2):
            observed = solve({"capacity": list(cap), "jobs": jobs})
            expected, _ = enumerate_units(cap, jobs)
            assert observed==expected
            ds = deficits(cap, jobs)
            d = max(ds)
            assert expected["total"]==sum(vector)-d
            tight = [mask for mask in range(4) if ds[mask]==d]
            counts["exactAllocationComparisons"] += 1
            for slot in range(2):
                expanded = [c+(slot==i) for i,c in enumerate(cap)]
                gain = solve({"capacity": expanded, "jobs": jobs})["total"]-expected["total"]
                assert gain==int(all(mask & (1 << slot) for mask in tight))
                counts["slotMarginals"] += 1
            for j in (0,1,3,4):
                broadened = [row[:] for row in jobs]
                broadened[j][1:3] = [0,1]
                revised = deficits(cap, broadened)
                gain = solve({"capacity": list(cap), "jobs": broadened})["total"]-expected["total"]
                strict = all(revised[mask] < ds[mask] for mask in tight)
                assert gain==d-max(revised) and (gain>0)==strict
                counts["windowMarginals"] += 1
    return counts


def verify_signals(mass, payoffs, likelihood, blind_actions, verified_actions, blind, verified):
    """Use a normalized posterior and enumerate every pure two-signal policy."""
    assert sum(mass)==1
    blind_rank = {name:sum(prob*value for prob,value in zip(mass,payoffs[name],strict=True))
                  for name in blind_actions}
    prior_max = max(blind_rank.values())
    assert blind["value"]==prior_max
    assert set(blind["actions"])=={a for a,u in blind_rank.items() if u==prior_max}
    matrices = []
    for i, probabilities in enumerate(likelihood):
        diagonal = [p*s for p,s in zip(mass,probabilities,strict=True)]
        pm = sum(diagonal)
        if pm:
            conditional = {a:sum(weight / pm * x for weight,x in zip(diagonal,payoffs[a],strict=True))
                           for a in verified_actions}
            best = max(conditional.values())
            assert verified["signals"][i]["mass"]==pm
            assert set(verified["signals"][i]["actions"])=={a for a,u in conditional.items() if u==best}
            matrices.append({a:pm*u for a,u in conditional.items()})
        else:
            assert verified["signals"][i]=={"mass":0,"actions":[]}
    policies = [sum(row[a] for row,a in zip(matrices,policy,strict=True))
                for policy in product(verified_actions,repeat=len(matrices))]
    assert verified["value"]==max(policies)
    return len(policies)


def economic_reference(cfg, jobs, site, installed, multiplier, mode):
    requested = sum(row[3] for row in jobs if row[0]=="reserved")
    power, cooling = cfg["physical"][site]["power"], cfg["physical"][site]["cooling"]
    cap = tuple(min(installed, cfg["availability"][t], power[t], cooling[t]) for t in range(2))
    p = cfg["contract"]
    r = multiplier*F(p["reserved"])-F(p["energy"])
    s = multiplier*F(p["spot"])-F(p["energy"])
    if mode=="temporal":
        _, feasible = enumerate_units(cap, jobs)
        return max(r*reserved+s*spot for _, _, reserved, spot in feasible)
    return max(r*reserved+s*spot for reserved in range(requested+1) for spot in range(3)
               if reserved+spot <= sum(cap))
