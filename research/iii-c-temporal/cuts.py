"""Exact cut counts for two-slot homogeneous service."""
from collections import Counter


def solve(data):
    if not isinstance(data, dict) or data.keys() != {"capacity", "jobs"}:
        raise ValueError("Expected a capacity vector and jobs")
    capacity, jobs = data["capacity"], data["jobs"]
    if not isinstance(capacity, list) or len(capacity) != 2 or any(
        type(c) is not int or not 0 <= c <= 8 for c in capacity
    ):
        raise ValueError("Capacity needs two integers in 0..8")
    if not isinstance(jobs, list) or len(jobs) > 8:
        raise ValueError("Expected at most eight jobs")
    demand = Counter()
    for row in jobs:
        if not isinstance(row, list) or len(row) != 4:
            raise ValueError("A job needs kind, start, end and units")
        kind, start, end, units = row
        if kind not in ("reserved", "spot") or type(start) is not int or type(end) is not int or (
            not 0 <= start <= end <= 1 or type(units) is not int or not 0 <= units <= 8
        ):
            raise ValueError("Invalid job")
        demand[kind, start, end] += units

    def service(kinds):
        total = sum(n for (kind, _, _), n in demand.items() if kind in kinds)
        trapped = [sum(demand[kind, t, t] for kind in kinds) for t in range(2)]
        missing = max(0, trapped[0]-capacity[0], trapped[1]-capacity[1], total-sum(capacity))
        return total-missing

    return {"reserved": service(("reserved",)), "total": service(("reserved", "spot"))}
