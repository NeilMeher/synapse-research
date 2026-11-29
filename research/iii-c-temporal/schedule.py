"""Slot ledger for the preregistered homogeneous GPU-hour fixture."""
from fractions import Fraction
from itertools import product


def allocate(jobs, capacity):
    # Track the best reserved count and canonical allocation at each used-capacity pair.
    frontier = {(0, 0): (0, ())}
    for kind, start, end, units in jobs:
        choices = [(a, b) for a, b in product(
            range(min(units, capacity[0]) + 1 if start == 0 else 1),
            range(min(units, capacity[1]) + 1 if end == 1 else 1),
        ) if a+b <= units]
        next_frontier = {}
        for (used0, used1), (reserved, allocation) in frontier.items():
            for a, b in choices:
                used = used0+a, used1+b
                if used[0] <= capacity[0] and used[1] <= capacity[1]:
                    candidate = reserved + (a+b if kind == "reserved" else 0), allocation+((a,b),)
                    if used not in next_frontier or candidate > next_frontier[used]:
                        next_frontier[used] = candidate
        frontier = next_frontier
    return max((reserved, sum(used), alloc) for used, (reserved, alloc) in frontier.items())


def fixed_pools(jobs, capacity):
    allocated = [[0, 0] for _ in jobs]
    order = sorted(range(len(jobs)), key=lambda i: jobs[i][2])
    for slot, usable in enumerate(capacity):
        reserve = min(1, usable)
        budgets = {"reserved": reserve, "spot": usable-reserve}
        for i in order:
            kind, start, end, units = jobs[i]
            if start <= slot <= end:
                delivered = min(budgets[kind], units-sum(allocated[i]))
                allocated[i][slot] = delivered
                budgets[kind] -= delivered
    return allocated


def quantities(jobs, allocation):
    demand = {kind: sum(job[3] for job in jobs if job[0] == kind) for kind in ("reserved", "spot")}
    delivered = {kind: sum(sum(row) for job, row in zip(jobs, allocation, strict=True) if job[0] == kind)
                 for kind in demand}
    booked = {kind: demand[kind]-delivered[kind] for kind in demand}
    return demand, delivered, booked


def revenue(demand, delivered, prices, multiplier=Fraction(1)):
    prepaid = multiplier * Fraction(prices["reserved"]) * demand["reserved"]
    refund = multiplier * Fraction(prices["reserved"]) * (demand["reserved"]-delivered["reserved"])
    spot = multiplier * Fraction(prices["spot"]) * delivered["spot"]
    energy = Fraction(prices["energy"]) * sum(delivered.values())
    retained = prepaid-refund
    return {"reservedBooking": prepaid, "reservedRefund": refund, "reservedRevenue": retained,
            "spotRevenue": spot, "serviceRevenue": retained+spot, "energy": energy,
            "operatingPayoff": retained+spot-energy}


def ledger(jobs, capacity, allocation, prices):
    demand, delivered, unserved = quantities(jobs, allocation)
    by_slot = [sum(row[t] for row in allocation) for t in range(2)]
    for (_, start, end, units), row in zip(jobs, allocation, strict=True):
        assert sum(row) <= units and all(n >= 0 and (start <= t <= end or n == 0)
                                        for t, n in enumerate(row))
    assert all(used <= limit for used, limit in zip(by_slot, capacity, strict=True))
    return {"requested": demand, "allocatedBySlot": by_slot, "allocationByBucket": allocation,
            "allocated": delivered, "delivered": delivered, "unserved": unserved,
            "deadlineViolations": unserved, "finance": revenue(demand, delivered, prices)}


def evaluate(cfg, solve):
    rows = {}
    for n, (site, plant), (workload, jobs) in product(cfg["installed"], cfg["physical"].items(),
                                                      cfg["workloads"].items()):
        installed = [n, n]
        available = [min(n, c) for c in cfg["availability"]]
        usable = list(map(min, zip(available, plant["power"], plant["cooling"], strict=True)))
        best_reserved, best_total, allocation = allocate(jobs, usable)
        answer = solve({"capacity": usable, "jobs": jobs})
        assert answer == {"reserved": best_reserved, "total": best_total}
        pooled = ledger(jobs, usable, allocation, cfg["contract"])
        fixed = ledger(jobs, usable, fixed_pools(jobs, usable), cfg["contract"])
        aggregate_reserved = min(pooled["requested"]["reserved"], sum(usable))
        aggregate_spot = min(pooled["requested"]["spot"], sum(usable)-aggregate_reserved)
        aggregate = {"reserved": aggregate_reserved, "spot": aggregate_spot}
        assert pooled["finance"]["operatingPayoff"] >= fixed["finance"]["operatingPayoff"]
        assert revenue(pooled["requested"], aggregate, cfg["contract"])["operatingPayoff"] >= (
            pooled["finance"]["operatingPayoff"])
        rows[f"{site}|{workload}|{n}"] = {
            "installedBySlot": installed, "availableBySlot": available, "usableBySlot": usable,
            "power": plant["power"], "cooling": plant["cooling"], "pooled": pooled, "fixed": fixed,
            "aggregateDelivered": aggregate, "aggregateFeasible": sum(usable)>=sum(pooled["requested"].values()),
            "temporalFeasible": best_total==sum(pooled["requested"].values()),
        }
    online = {}
    reserved = Fraction(cfg["contract"]["reserved"])-Fraction(cfg["contract"]["energy"])
    spot = Fraction(cfg["contract"]["spot"])-Fraction(cfg["contract"]["energy"])
    for value in cfg["onlineSecondSlotProbabilities"]:
        p = Fraction(value)
        candidates = {"reserve-now": reserved, "spot-now": spot+p*reserved, "idle-now": p*reserved}
        best = max(candidates.values())
        oracle = reserved+p*spot
        online[value] = {"commitmentValues": candidates, "onlineValue": best,
                         "onlineTies": [k for k, amount in candidates.items() if amount==best],
                         "oracleValue": oracle, "regret": oracle-best}
    return rows, online
