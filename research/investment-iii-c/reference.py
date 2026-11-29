"""Independent finite policy enumeration for the approved III-C contract."""
from fractions import Fraction
from math import lcm
from string import ascii_lowercase, digits


def require(condition):
    if not condition:
        raise ValueError("Input is outside the III-C investment contract")


def unsigned_integer(value):
    require(1 <= len(value) <= 9 and all(character in digits for character in value))
    require(value == "0" or value[0] != "0")
    return int(value)


def number(text):
    require(type(text) is str)
    pieces = text.split("/", 2)
    require(len(pieces) in (1, 2))
    numerator = unsigned_integer(pieces[0])
    denominator = unsigned_integer(pieces[1]) if len(pieces) == 2 else 1
    require(denominator != 0)
    return Fraction(numerator, denominator)


def solve(data: dict) -> dict:
    require(type(data) is dict and set(data) == {"verification_cost", "purchase_cost", "states"})
    fee, capital = number(data["verification_cost"]), number(data["purchase_cost"])
    states = data["states"]
    require(type(states) is list and 0 < len(states) < 17)
    rows = {}
    for state in states:
        require(type(state) is dict and set(state) == {"probability", "receipt", "feasible", "id"})
        label = state["id"]
        require(type(label) is str and 0 < len(label) <= 32 and label[0] in ascii_lowercase)
        require(all(character in ascii_lowercase + digits + "_-" for character in label[1:]))
        require(label not in rows and type(state["feasible"]) is bool)
        potential = number(state["receipt"])
        rows[label] = (number(state["probability"]), potential * int(state["feasible"]) - capital)
    require(sum(weight for weight, _ in rows.values()) == 1)

    weighted = [weight * payoff for weight, payoff in rows.values()]
    scale = lcm(*(value.denominator for value in weighted))
    gains = [int(value * scale) for value in weighted]
    scores = [0]
    for gain in gains:
        # Every existing policy gets a hold extension and a buy extension.
        scores += [score + gain for score in scores]

    initial = ("hold", "blind_buy", "verify")
    scores_at_start = (Fraction(0), Fraction(scores[-1], scale), Fraction(max(scores), scale) - fee)
    return {
        "values": dict(zip(initial, map(str, scores_at_start), strict=True)),
        "optimal": [action for action, value in zip(initial, scores_at_start, strict=True)
                    if value == max(scores_at_start)],
        "after_verification": {
            label: (["hold"] if payout < 0 else ["buy"] if payout > 0 else ["hold", "buy"])
            for label, (_, payout) in rows.items()
        },
    }
