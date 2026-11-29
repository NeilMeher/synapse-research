def solve(data):
    RESOURCES = ("power", "network", "water", "capital", "supply", "producer0", "producer1", "site")
    MIN_CAP = 0
    MAX_CAP = 1000000000
    MIN_REQ = 1
    MAX_REQ = 1000000000

    if not isinstance(data, dict):
        raise ValueError("data must be a dict")
    if set(data.keys()) != {"capacities", "per_rack"}:
        raise ValueError("data must contain exactly the keys capacities and per_rack")

    capacities = data["capacities"]
    per_rack = data["per_rack"]

    if not isinstance(capacities, dict) or not isinstance(per_rack, dict):
        raise ValueError("capacities and per_rack must be dicts")
    if set(capacities.keys()) != set(RESOURCES):
        raise ValueError("capacities must contain exactly the eight resource keys")
    if set(per_rack.keys()) != set(RESOURCES):
        raise ValueError("per_rack must contain exactly the eight resource keys")

    for resource in RESOURCES:
        cap = capacities[resource]
        req = per_rack[resource]
        if isinstance(cap, bool) or not isinstance(cap, int):
            raise ValueError("capacity for %s must be an integer" % resource)
        if isinstance(req, bool) or not isinstance(req, int):
            raise ValueError("per_rack for %s must be an integer" % resource)
        if cap < MIN_CAP or cap > MAX_CAP:
            raise ValueError("capacity for %s out of range" % resource)
        if req < MIN_REQ or req > MAX_REQ:
            raise ValueError("per_rack for %s out of range" % resource)

    by_resource = {}
    for resource in RESOURCES:
        by_resource[resource] = capacities[resource] // per_rack[resource]

    max_racks = min(by_resource.values())
    binding = [r for r in RESOURCES if by_resource[r] == max_racks]
    binding.sort()

    return {"max_racks": max_racks, "by_resource": by_resource, "binding": binding}
