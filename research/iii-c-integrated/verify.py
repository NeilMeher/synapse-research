"""Verify the reviewed worker kernel and both exact integrated implementations."""
import argparse
from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from uuid import uuid4

from capacity import solve as capacity
from reference import evaluate as reference
from study import evaluate as primary


ROOT = Path(__file__).resolve().parent
RESOURCES = ("power","network","water","capital","supply","producer0","producer1","site")


def kernel_checks():
    settings = ((0,1),(3,4),(8,3),(9,1))
    count = 0
    for points in product(settings, repeat=4):
        ins = dict(zip(RESOURCES, points + points[1:] + points[:1], strict=True))
        caps = {key:pair[0] for key,pair in ins.items()}
        inputs = {"capacities":caps, "per_rack":{key:pair[1] for key,pair in ins.items()}}
        original = deepcopy(inputs)
        found = capacity(inputs)
        limits = {key:max(n for n in range(cap+1) if n*need<=cap) for key,(cap,need) in ins.items()}
        expected = max(n for n in range(max(caps.values())+1)
                       if all(n*need<=cap for cap,need in ins.values()))
        if (found!={"max_racks":expected,"by_resource":limits,
                    "binding":sorted(key for key,cap in limits.items() if cap==expected)}
                or inputs!=original):
            raise AssertionError("Worker capacity kernel disagreed with exact enumeration or mutated input")
        count += 1
    high = {"capacities":dict.fromkeys(RESOURCES,1_000_000_000),
            "per_rack":dict.fromkeys(RESOURCES,1)}
    if capacity(high)!={"max_racks":1_000_000_000,"by_resource":high["capacities"],"binding":sorted(RESOURCES)}:
        raise AssertionError("Worker kernel upper integer boundary failed")

    invalid = [None, {}, {"capacities":high["capacities"],"per_rack":[]}]
    for key,value in (("capacities",True),("per_rack",False),("capacities",-1),("per_rack",0),
                      ("capacities",1_000_000_001),("per_rack",1_000_000_001),
                      ("per_rack",1.0),("per_rack","1")):
        entry = deepcopy(high)
        entry[key]["power"] = value
        invalid.append(entry)
    wrong = deepcopy(high)
    wrong["capacities"]["extra"] = 0
    invalid.append(wrong)
    for entry in invalid:
        try:
            capacity(entry)
        except ValueError:
            continue
        raise AssertionError("Worker kernel accepted malformed input")
    return {"enumerated":count,"upper_boundary":1,"invalid":len(invalid)}


def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode("utf-8")


def digest(path):
    return sha256((ROOT/path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    args = parser.parse_args()
    counts = kernel_checks()
    data = json.loads((ROOT/"protocol.json").read_bytes())
    actual = primary(data)
    expected, policies = reference(data)
    if actual != expected:
        fields = [key for key in actual.keys() | expected.keys() if actual.get(key)!=expected.get(key)]
        raise AssertionError(f"Independent study disagrees on {fields}")
    archive = ROOT/"archive"
    results = encode(actual)
    manifest = encode({
        "evidence_class":"C synthetic finite scenario",
        "protocol_revision":"79d648ba50bbaecf61cc72aa4480f4f81d8e39cc",
        "sha256":{p:digest(p) for p in ("capacity.py","protocol.json","protocol.md","study.py","reference.py","verify.py")},
        "results_sha256":sha256(results).hexdigest(),
        "kernel_checks":counts,
        "reference_policies":policies,
    })
    if args.record:
        if archive.exists():
            raise SystemExit("Archive already exists")
        prepared = ROOT/f".record-{uuid4().hex}"
        # A normal directory inherits the workspace ACL on Windows.
        prepared.mkdir()
        try:
            (prepared/"results.json").write_bytes(results)
            (prepared/"manifest.json").write_bytes(manifest)
            prepared.rename(archive)
        finally:
            if prepared.exists():
                (prepared/"results.json").unlink(missing_ok=True)
                (prepared/"manifest.json").unlink(missing_ok=True)
                prepared.rmdir()
    elif (archive/"results.json").read_bytes()!=results or (archive/"manifest.json").read_bytes()!=manifest:
        raise AssertionError("Integrated archive differs from independent replay")
    print(json.dumps({"kernel_checks":counts,"reference_policies":policies,
                      "state_count":len(actual["state_caps"]),
                      "results_sha256":sha256(results).hexdigest()}))


if __name__ == "__main__":
    main()
