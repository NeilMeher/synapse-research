"""Independent rational referee for the one-slot continuation game."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
CONFIG = json.loads((Path(__file__).parent / "protocol.json").read_text(encoding="utf-8"))
BITS = (0, 1)
EFFORTS = ("shirk", "work")
KEYS = ("buyer1", "buyer2", "seller", "welfare")
TOLERANCE = F(str(CONFIG["tolerance"]))


def assert_close(actual, expected):
    if isinstance(expected, bool) or expected is None or isinstance(expected, str):
        assert actual == expected, (actual, expected)
    else:
        assert abs(F(str(actual)) - expected) <= TOLERANCE, (actual, expected)


def read_case(raw):
    case = CONFIG | raw
    case["terms"] = [{**CONFIG[name], "value": tuple(map(F, raw.get("buyer1Value", CONFIG[name]["value"])
                     if name == "buyer1" else CONFIG[name]["value"]))} for name in ("buyer1", "buyer2")]
    case["reports"] = (None,) if raw["channel"] == "none" else BITS
    case["true_prior"] = F(CONFIG["prior"])
    case["subjective_prior"] = F(raw.get("buyer2Prior", CONFIG["prior"]))
    case["discount"] = F(case["discount"])
    case["charge"] = F(0) if raw["channel"] == "none" else F(case["opportunityCost"])
    case["skill"] = F(raw.get("accuracy", CONFIG["accuracy"].get(raw["channel"], 0)))
    case["delivery"] = {key: tuple(map(F, row)) for key, row in CONFIG["delivery"].items()}
    case["histories"] = tuple(product(BITS, case["reports"]))
    return case


def chance_paths(case, effort, prior):
    """Use unconditional joint masses, retaining structural zero cells."""
    slots = {}
    for theta, (delivered, report) in product(BITS, case["histories"]):
        theta_mass = prior if theta else 1 - prior
        success = case["delivery"][effort][theta]
        target = theta if case["channel"] == "T" else int(effort == "work")
        emitted = F(1) if report is None else case["skill"] if report == target else 1 - case["skill"]
        slots[(theta, delivered, report)] = theta_mass * (success if delivered else 1 - success) * emitted
    assert sum(slots.values()) == 1
    return slots


def posterior(masses, delivered, report, *, use_report=True):
    lo, hi = (sum(prob for (theta, d, y), prob in masses.items()
                  if theta == state and d == delivered and (y == report or not use_report)) for state in BITS)
    assert lo + hi > 0
    return hi / (hi + lo)


def policies(case, effort):
    true = chance_paths(case, effort, case["true_prior"])
    subjective = chance_paths(case, effort, case["subjective_prior"])
    terms1, terms2 = case["terms"]
    histories = case["histories"]

    def net(masses, terms, choices):
        return sum(prob * (terms["value"][theta] - terms["price"])
                   for (theta, d, y), prob in masses.items() if choices[histories.index((d, y))])

    maps = tuple(product((False, True), repeat=len(histories)))
    greedy1 = max(maps, key=lambda choices: net(true, terms1, choices))
    greedy2 = max(maps, key=lambda choices: net(subjective, terms2, choices))
    if case.get("rule") == "report":
        assert case["channel"] == "E" and case["announced"]
        actual1 = tuple(y == 1 for _, y in histories)
    elif case.get("rule") == "delivery":
        actual1 = tuple(d == 1 for d, _ in histories)
    else:
        actual1 = greedy1
    return {(d, y): {"afterDelivery": posterior(true, d, y, use_report=False),
                      "posterior": posterior(true, d, y),
                      "buyer2Posterior": posterior(subjective, d, y),
                      "discretionary": greedy1[i], "order1": actual1[i], "order2": greedy2[i]}
            for i, (d, y) in enumerate(histories)}


def paths_and_values(case, effort, policy):
    work = effort == "work"
    endowment = case["sellerCash"]
    upfront = case["advance"]
    effort_input = case["effortCost"] * work
    if upfront + endowment < effort_input:
        return None
    a, b = case["terms"]
    costs = case["charge"]
    delta = case["discount"]
    values = dict.fromkeys(KEYS, F(0))
    delivery = renew = F(0)
    paths = {}
    for (state, d, y), weight in chance_paths(case, effort, case["true_prior"]).items():
        if not weight:
            continue
        decisions = policy[d, y]
        n1, n2 = (int(decisions[key]) for key in ("order1", "order2"))
        installment = (case["price"] - upfront) * d
        initial_price = upfront + installment
        assert a["cash"] >= (case["price"] if case.get("escrow") else initial_price)
        initial_margin = initial_price - effort_input
        final_margin = (a["price"] - a["cost"]) * n1 + (b["price"] - b["cost"]) * n2
        goods_value = case["initialValue"] + case["deliveryValue"] * d
        utility = {
            "buyer1": goods_value - initial_price - costs + delta * n1 * (a["value"][state] - a["price"]),
            "buyer2": delta * n2 * (b["value"][state] - b["price"]),
            "seller": initial_margin + delta * final_margin,
            "welfare": goods_value - effort_input - costs + delta * sum(
                n * (terms["value"][state] - terms["cost"]) for n, terms in ((n1, a), (n2, b))),
        }
        assert sum(utility[key] for key in KEYS[:3]) == utility["welfare"]
        a_first = a["cash"] - initial_price
        early = [a_first, b["cash"], endowment + initial_margin, 0, effort_input]
        cash = [a_first - a["price"] * n1, b["cash"] - b["price"] * n2, early[2] + final_margin,
                0, effort_input + a["cost"] * n1 + b["cost"] * n2]
        assert min(early + cash) >= 0
        assert sum(early) == sum(cash) == a["cash"] + b["cash"] + endowment
        produced = 1 + n1 + n2
        consumed = 1 + d + n1 + n2
        destroyed = 1 - d
        assert 1 + produced == consumed + destroyed

        for key, value in utility.items():
            values[key] += weight * value
        delivery += weight * d
        renew += weight * n1
        paths[state, d, y] = {"cash": cash, "earlyCash": early, "mass": weight, "produced": produced,
                             "consumed": consumed, "destroyed": destroyed, "outcome": utility}
    return values, delivery, renew, paths


def compare_case(raw, archived):
    case = read_case(raw)
    assessments = {effort: policies(case, effort) for effort in EFFORTS}
    assert [x["order1"] for x in assessments["work"].values()] == [
        x["order1"] for x in assessments["shirk"].values()]
    trials = {effort: paths_and_values(case, effort, assessments["shirk"]) for effort in EFFORTS}
    rejection = F(0)
    best = max([rejection] + [trial[0]["seller"] for trial in trials.values() if trial is not None])
    assert best > rejection
    responses = [effort for effort, trial in trials.items() if trial is not None and trial[0]["seller"] == best]
    picked = responses[0]
    assert archived["selected"] == picked
    assert archived["bestResponses"] == responses
    assert archived["channel"] == case["channel"]
    assert archived["announced"] == bool(case.get("announced"))
    assert_close(archived["opportunityCost"], case["charge"])
    assert archived["uses"] == int(case["channel"] != "none") <= CONFIG["budget"]
    assert archived["workFeasible"] == (trials["work"] is not None)
    observations = archived["observations"]
    assert len(observations) == archived["uses"] + bool(case.get("copy"))
    assert len({row["id"] for row in observations}) == archived["uses"]
    assert all(row["kind"] == case["channel"] for row in observations)
    current = assessments[picked]
    for actual in archived["publicHistories"]:
        for key, value in current[actual["delivery"], actual["report"]].items():
            assert_close(actual[key], value)
    assert len(archived["publicHistories"]) == len(current)
    count = 0
    selected_values = None
    for effort in EFFORTS:
        ref = paths_and_values(case, effort, current)
        observed = archived["deviations"][effort]
        if ref is None:
            assert observed is None
            continue
        values, delivery, renew, paths = ref
        assert trials[effort][0]["seller"] == values["seller"]
        for key, value in values.items():
            assert_close(observed["payoffs"][key], value)
        assert_close(observed["deliveryRate"], delivery)
        assert_close(observed["renewalRate"], renew)
        for row in observed["paths"]:
            expected = paths[row["theta"], row["delivery"], row["report"]]
            for key, value in expected.items():
                if key == "outcome":
                    for actor, payoff in value.items():
                        assert_close(row[key][actor], payoff)
                else:
                    if isinstance(value, list):
                        assert row[key] == value
                    else:
                        assert_close(row[key], value)
        assert len(observed["paths"]) == len(paths)
        count += len(paths)
        if effort == picked:
            assert archived["participation"] == {"buyer1": values["buyer1"] >= 0, "buyer2": True, "seller": True}
            for key, value in values.items():
                assert_close(archived["payoff"][key], value)
            assert_close(archived["deliveryRate"], delivery)
            assert_close(archived["renewalRate"], renew)
            selected_values = values
    return selected_values, count


def check_all_rules(study):
    for name, channel in (("delivery", "none"), ("transit", "T")):
        case = read_case({"channel": channel})
        prior = case["true_prior"]
        work, shirk = [chance_paths(case, e, prior) for e in ("work", "shirk")]
        gaps = {history: sum(work[theta, *history] - shirk[theta, *history] for theta in BITS)
                for history in case["histories"]}
        delivery_gap = sum(gap for (d, _), gap in gaps.items() if d)
        limit = sum(gap for gap in gaps.values() if gap > 0)
        assert limit == F(1, 4)
        rows = study["enforceableRules"][name]
        for rule in rows:
            gap = sum(gaps[key] for idx, key in enumerate(case["histories"]) if rule["rule"] & (1 << idx))
            slope = delivery_gap * (case["price"] - case["advance"]) - case["effortCost"]
            gain = slope + case["discount"] * (case["terms"][0]["price"] - case["terms"][0]["cost"]) * gap
            assert_close(rule["renewalGap"], gap)
            assert_close(rule["effortGap"], gain)
            assert gain <= -F(1, 8)
        assert {row["rule"] for row in rows} == set(range(2**len(case["histories"])))


def check_mechanisms(study, values):
    case = study["cases"]
    assert case["none"]["selected"] == case["transit"]["selected"] == "shirk"
    assert case["effort"]["selected"] == "work"
    assert case["transit"]["publicHistories"] == case["transit-announced"]["publicHistories"]
    assert case["transit"]["publicHistories"] == case["transit-copy"]["publicHistories"]
    assert values["transit"] == values["transit-announced"] == values["transit-copy"]
    for identifier in ("transit-chance", "effort-no-incentive", "effort-unannounced", "effort-no-commitment"):
        assert case[identifier]["selected"] == "shirk"
        assert all(h["posterior"] == h["afterDelivery"] or
                   abs(h["posterior"] - h["afterDelivery"]) <= float(TOLERANCE)
                   for h in case[identifier]["publicHistories"])
        for key in KEYS:
            assert values[identifier][key] == values["none"][key] - (
                F(1, 4) if key in {"buyer1", "welfare"} else 0)
    for identifier in ("effort", "effort-no-commitment", "effort-cannot-withhold"):
        rows = case[identifier]["publicHistories"]
        assert all(h["discretionary"] == (identifier == "effort-cannot-withhold") for h in rows)
    assert case["effort-chance"]["selected"] == case["effort-low-patience"]["selected"] == "shirk"
    assert case["effort-discount-tie"]["bestResponses"] == list(EFFORTS)
    assert not case["effort-no-capital"]["workFeasible"]
    assert case["effort-seller-capital"]["selected"] == "work"
    assert case["delivery-covenant"]["selected"] == "shirk"
    assert case["delivery-higher-price"]["selected"] == "work"
    assert values["transit-costly"]["welfare"] < values["none"]["welfare"]
    assert values["effort-costly"]["welfare"] < values["none"]["welfare"]
    assert case["transit-wrong-prior"]["selected"] == "shirk"
    assert case["transit-wrong-prior"]["publicHistories"] != case["transit"]["publicHistories"]
    assert values["transit-wrong-prior"]["welfare"] < values["transit"]["welfare"]

    for row, (p, effort) in zip(study["identification"]["equivalents"], ((F(1, 2),0), (F(1, 4),F(1, 2)))):
        assert_close(row["prior"], p)
        assert_close(row["effortProbability"], effort)
        assert_close(row["delivery"], F(1, 4) + p/2 + effort/4)
        assert_close(row["transitPositive"], F(1, 10) + F(4, 5)*p)
        assert_close(row["effortPositive"], F(1, 4) + effort/2)
    mixed = study["identification"]["mixedTie"]
    assert_close(mixed["workProbability"], F(1, 2))
    assert_close(mixed["afterFailure"], F(1, 6))
    assert_close(mixed["afterFailureAndEffortPositive"], F(1, 10))


def main():
    path = ROOT / "research" / "evidence" / CONFIG["id"] / "game.json"
    study = json.loads(path.read_text(encoding="utf-8"))
    assert [study[key] for key in ("id", "evidence", "stage")] == [
        CONFIG[key] for key in ("id", "evidence", "stage")]
    values = {}
    paths = 0
    for raw in CONFIG["cases"]:
        identifier = raw["id"]
        values[identifier], count = compare_case(raw, study["cases"][identifier])
        paths += count
    assert set(values) == set(study["cases"])
    for key in KEYS:
        assert study["rankings"][key] == sorted(CONFIG["primary"], key=lambda x: values[x][key], reverse=True)
    check_all_rules(study)
    check_mechanisms(study, values)
    show = {identifier: {key: str(value) for key, value in vals.items()} for identifier, vals in values.items()}
    if "--details" in sys.argv:
        print(json.dumps(show, indent=2))
    print(f"Verified {len(values)} exact settings, {paths} deviation paths, 20 delivery/transit renewal maps, "
          "each continuation strategy, assent, posterior, cash and welfare ledger.")


if __name__ == "__main__":
    main()
