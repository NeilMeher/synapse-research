# III-C exact resource-capacity worker task

Implement a pure Python function solve(data) with no imports, tools, external calls or file I/O. Return only plain Python source. No examples or extra text.

Input is a dict with exact keys capacities and per_rack. Each value is a dict with the same exact keys power, network, water, capital, supply, producer0, producer1, and site. Capacity values are integers from zero through 1000000000 inclusive. Per-rack requirements are integers from one through 1000000000 inclusive. Reject Boolean values, wrong types, keys and ranges by raising ValueError. Resource units are matched within each pair. The firm installs a whole number of racks.

For each resource compute the maximum whole racks it can individually support. The overall limit is the minimum of these eight counts. List every constraint whose individual whole-rack limit equals the overall limit, sorted lexicographically, including ties at zero. A constraint can bind in whole racks despite having unused physical units. Return exactly {"max_racks": int, "by_resource": {resource: int}, "binding": [resource, ...]}. Keep the input unchanged. Define solve(data) at module scope. A local independent enumerator will verify your work.
