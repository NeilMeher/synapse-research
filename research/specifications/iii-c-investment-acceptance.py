"""Check recorded III-C result data without importing either worker proposal."""
import argparse
from copy import deepcopy
from fractions import Fraction
from itertools import product
import json
from pathlib import Path


INITIAL = ("hold", "blind_buy", "verify")
CONTINGENT = ("hold", "buy")


def case(rows, cost="3", fee="0"):
    states = [
        {"id": f"s{index}", "probability": probability, "feasible": feasible, "receipt": receipt}
        for index, (probability, feasible, receipt) in enumerate(rows)
    ]
    return {"states": states, "purchase_cost": cost, "verification_cost": fee}


def cases():
    pair = [("1/2", True, "8"), ("1/2", False, "8")]
    fractional = case([
        ("1/3", True, "5/2"),
        ("1/6", False, "50"),
        ("1/2", True, "1/2"),
    ], cost="1", fee="1/4")
    reordered = deepcopy(fractional)
    reordered["states"].reverse()
    wide = case([("0", True, str(index)) for index in range(15)] + [("1", False, "1")])
    valid = {
        "verification_improves": case(pair),
        "threshold_tie": case(pair, fee="3/2"),
        "above_threshold": case(pair, fee="2"),
        "all_tie": case([("1", True, "0")], cost="0"),
        "mixed_fractional": fractional,
        "states_reordered": reordered,
        "sixteen_states": wide,
        "blind_negative_verify_optimal": case([("1/4", True, "8"), ("3/4", False, "0")]),
    }
    wrong_weight = case(pair)
    wrong_weight["states"][0]["probability"] = "1"
    duplicate = case(pair)
    duplicate["states"][1]["id"] = duplicate["states"][0]["id"]
    wrong_flag = case(pair)
    wrong_flag["states"][0]["feasible"] = 1
    unknown = case(pair)
    unknown["states"][0]["other"] = "0"
    missing = case(pair)
    del missing["states"][0]["receipt"]
    invalid = {
        "bad_probability_sum": wrong_weight,
        "duplicate_id": duplicate,
        "integer_feasibility": wrong_flag,
        "unknown_state_key": unknown,
        "missing_receipt": missing,
        "non_string_cost": case(pair, cost=3),
        "invalid_fraction": case(pair, fee="1/0"),
        "no_states": case([]),
        "too_many_states": case([("0", False, "0")] * 16 + [("1", True, "0")]),
    }
    return valid, invalid


def oracle(data):
    weights = [Fraction(s["probability"]) for s in data["states"]]
    cost = Fraction(data["purchase_cost"])
    payoffs = [Fraction(s["receipt"]) * s["feasible"] - cost for s in data["states"]]
    weighted = [weight * payoff for weight, payoff in zip(weights, payoffs, strict=True) if weight]
    blind = sum(weighted, Fraction(0))
    policies = (
        sum((gain * buy for gain, buy in zip(weighted, choices, strict=True)), Fraction(0))
        for choices in product((0, 1), repeat=len(weighted))
    )
    gross = max(policies)
    fee = Fraction(data["verification_cost"])
    gain = sum(max(0, value) for value in weighted)
    loss = sum(max(0, -value) for value in weighted)
    assert gross - max(0, blind) == min(gain, loss)
    values = (Fraction(0), blind, gross - fee)
    return {
        "values": dict(zip(INITIAL, map(str, values), strict=True)),
        "optimal": [name for name, value in zip(INITIAL, values, strict=True) if value == max(values)],
        "after_verification": {
            state["id"]: [name for name, value in zip(CONTINGENT, (0, payoff), strict=True)
                          if value == max(0, payoff)]
            for state, payoff in zip(data["states"], payoffs, strict=True)
        },
    }


def expected(valid, invalid):
    return {
        **{name: {"result": oracle(data)} for name, data in valid.items()},
        **{name: {"error": "ValueError"} for name in invalid},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("fixtures", "self-check", "verify"))
    parser.add_argument("replies", nargs="*")
    args = parser.parse_args()
    valid, invalid = cases()
    if args.action == "fixtures":
        print(json.dumps({**valid, **invalid}, indent=2))
        return
    answers = expected(valid, invalid)
    assert answers["threshold_tie"]["result"]["values"] == {"hold": "0", "blind_buy": "1", "verify": "1"}
    assert answers["threshold_tie"]["result"]["optimal"] == ["blind_buy", "verify"]
    assert answers["all_tie"]["result"]["optimal"] == list(INITIAL)
    assert answers["mixed_fractional"] == answers["states_reordered"]
    assert answers["sixteen_states"]["result"]["after_verification"]["s3"] == list(CONTINGENT)
    if args.action == "self-check":
        print(f"Derived {len(valid)} exact cases and registered {len(invalid)} invalid inputs.")
        return
    if not args.replies:
        parser.error("verify requires at least one recorded JSON reply")
    failed = False
    for file in args.replies:
        with Path(file).open("rb") as handle:
            raw = handle.read(65_537)
        if len(raw) > 65_536:
            parser.error("A recorded reply exceeded the 64 KiB limit")
        actual = json.loads(raw)
        if not isinstance(actual, dict):
            parser.error("A recorded reply must be an object keyed by case name")
        differences = sorted(key for key in set(actual) | set(answers)
                             if key not in actual or key not in answers or actual[key] != answers[key])
        if differences:
            failed = True
            print(f"{file}: unexpected, missing or wrong cases: {', '.join(differences)}")
        else:
            print(f"{file}: {len(answers)} recorded cases matched.")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
