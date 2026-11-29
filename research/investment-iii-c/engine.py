"""Exact backward induction under the approved SYNAPSE III-C contract."""
from fractions import Fraction
import re


RATIONAL = re.compile(r"(?:0|[1-9][0-9]{0,8})(?:/[1-9][0-9]{0,8})?")
STATE_ID = re.compile(r"[a-z][a-z0-9_-]{0,31}")
STATE_FIELDS = {"id", "probability", "feasible", "receipt"}
INPUT_FIELDS = {"states", "purchase_cost", "verification_cost"}


def rational(value):
    if type(value) is not str or not RATIONAL.fullmatch(value):
        raise ValueError("Expected a nonnegative rational string")
    return Fraction(value)


def solve(data: dict) -> dict:
    if type(data) is not dict or data.keys() != INPUT_FIELDS:
        raise ValueError("Unexpected investment fields")
    states = data["states"]
    if type(states) is not list or not 1 <= len(states) <= 16:
        raise ValueError("Expected 1 to 16 states")
    purchase = rational(data["purchase_cost"])
    fee = rational(data["verification_cost"])

    probability = Fraction(0)
    blind = Fraction(0)
    verified = -fee
    contingent = {}
    for state in states:
        if type(state) is not dict or state.keys() != STATE_FIELDS:
            raise ValueError("Unexpected state fields")
        name = state["id"]
        feasible = state["feasible"]
        if (type(name) is not str or not STATE_ID.fullmatch(name) or name in contingent
                or type(feasible) is not bool):
            raise ValueError("Invalid state identifier or feasibility flag")
        weight = rational(state["probability"])
        receipt = rational(state["receipt"])
        payoff = (receipt if feasible else 0) - purchase
        continuation = max(0, payoff)
        contingent[name] = [
            action for action, value in (("hold", 0), ("buy", payoff)) if value == continuation
        ]
        probability += weight
        blind += weight * payoff
        verified += weight * continuation
    if probability != 1:
        raise ValueError("State probabilities must sum to one")

    values = {"hold": Fraction(0), "blind_buy": blind, "verify": verified}
    best = max(values.values())
    return {
        "values": {action: str(value) for action, value in values.items()},
        "optimal": [action for action, value in values.items() if value == best],
        "after_verification": contingent,
    }
