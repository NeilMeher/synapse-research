"""Run both trusted III-C solvers against the frozen acceptance fixtures."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

from engine import solve as engine
from reference import solve as reference


ACCEPTANCE = Path(__file__).resolve().parents[1] / "specifications" / "iii-c-investment-acceptance.py"


def collect(solver, inputs):
    records = {}
    for name, data in inputs.items():
        scratch = deepcopy(data)
        try:
            records[name] = {"result": solver(scratch)}
        except ValueError:
            records[name] = {"error": "ValueError"}
        if scratch != data:
            raise AssertionError(f"{solver.__module__} mutated input {name}")
    return records


def both(data):
    answers = collect(engine, {"case": data}), collect(reference, {"case": data})
    if answers[0] != answers[1] or "result" not in answers[0]["case"]:
        raise AssertionError("Exact cross-check diverged")
    return answers[0]["case"]["result"]


def main():
    approved = runpy.run_path(str(ACCEPTANCE))
    valid, invalid = approved["cases"]()
    inputs = {**valid, **invalid}
    with TemporaryDirectory(prefix="synapse-iii-c-") as tmp:
        replies = []
        for solver in (engine, reference):
            reply = Path(tmp) / f"{solver.__module__}.json"
            reply.write_text(json.dumps(collect(solver, inputs)), encoding="utf-8")
            replies.append(str(reply))
        subprocess.run([sys.executable, "-B", str(ACCEPTANCE), "verify", *replies], check=True)

    case = approved["case"]
    count = 0
    for receipts, flags, fee in product(
        product(("0", "3", "8"), repeat=3),
        product((False, True), repeat=3),
        ("0", "1", "3/2"),
    ):
        data = case(zip(("1/6", "1/3", "1/2"), flags, receipts, strict=True), fee=fee)
        if both(data) != approved["oracle"](data):
            raise AssertionError("Cross-check disagreed with the frozen mathematical oracle")
        count += 1
    largest = case([("1/16", index < 8, "8") for index in range(16)], fee="3/2")
    if both(largest)["optimal"] != ["blind_buy", "verify"]:
        raise AssertionError("Sixteen-state full-support tie failed")
    print(f"{len(valid)} valid and {len(invalid)} invalid registered cases per solver.")
    print(f"{count} matched grid cases plus one full-support, sixteen-state tie.")


if __name__ == "__main__":
    main()
