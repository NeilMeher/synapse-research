"""Enumerate III-E's finite cognitive decisions and fingerprint the frozen evidence."""
from collections import defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CONFIG = HERE / "protocol.json"
ARCHIVE = ROOT / "research" / "evidence" / "iii-e-cognitive-decisions-001"
FREEZE = "cd4a9808d8b598acf5b2204976f96f1bf3ba5d57"


def draws(probability, truth):
    return ((truth, probability), (1-truth, 1-probability))


def task_rows(prior, channel, mode):
    cells = defaultdict(lambda: [Q(0), Q(0)])
    for error, weight in draws(prior, 1):
        for first, p in draws(channel, error):
            rest = draws(channel, error) if mode == "independent" else ((first, Q(1)),)
            for second, q in rest:
                cells[(first, second)][error] += weight * p * q
    return cells


def routing(cfg):
    base = tuple(map(Q, cfg["baseError"]))
    cost, abstain = Q(cfg["auditCost"]), Q(cfg["abstainCost"])
    output = {}
    for mode in cfg["dependence"]:
        tables = [task_rows(p, Q(cfg["signalAccuracy"]), mode) for p in base]
        unconditional = sum(base) / 2
        brier = defaultdict(Q)
        losses = defaultdict(Q)
        rows = []
        for (first, first_weights), (second, second_weights) in product(*[t.items() for t in tables]):
            cues, weights = (first, second), (first_weights, second_weights)
            mass = [sum(table) for table in weights]
            weight = mass[0] * mass[1]
            errors = tuple(table[1] / m for table, m in zip(weights, mass))
            scores = {"difficulty": base, "confidence": errors,
                      "monotone": tuple(p / 10 for p in errors),
                      "calibratedConstant": (unconditional, unconditional),
                      "disagreement": tuple(a != b for a, b in cues),
                      "random": (0, 0)}
            for name in ("difficulty", "confidence", "monotone", "calibratedConstant"):
                brier[name] += weight * sum(y*(1-s)**2 + (1-y)*s**2
                                           for y, s in zip(errors, scores[name])) / 2
            losses["always"] += weight * sum(errors)
            losses["abstain"] += weight * 2 * abstain
            losses["difficultyOptionalAbstain"] += weight * sum(
                y if p <= abstain else abstain for y, p in zip(errors, base)
            )
            losses["optionalOptimal"] += weight * min(
                sum(min(e, abstain) for e in errors), min(*errors, abstain) + cost
            )
            conditional_losses = {}
            for name, (score_a, score_b) in scores.items():
                if score_a > score_b:
                    conditional_losses[name] = errors[1] + cost
                elif score_b > score_a:
                    conditional_losses[name] = errors[0] + cost
                else:
                    conditional_losses[name] = sum(errors)/2 + cost
            conditional_losses["oracle"] = errors[0] * errors[1] + cost
            for name, loss in conditional_losses.items():
                losses[name] += weight * loss
            rows.append({"cues": cues, "weight": weight, "errors": errors,
                         "verifyLoss": conditional_losses})
        output[mode] = {"brier": dict(brier), "panelLoss": dict(losses), "cells": rows}
    return output


def memory(cfg):
    switch = Q(cfg["switchProbability"])
    scenario_weight = Q(cfg["priorWorldDrift"])
    paths = defaultdict(lambda: [Q(0), Q(0)])
    outcomes = []
    for sign, flip in product((0, 1), repeat=2):
        path = (sign, sign ^ flip, sign ^ flip)
        p = (switch if flip else 1-switch)/2
        paths[path] = [p, p]
        for world, mode_prob in draws(scenario_weight, 1):
            outcomes.append((path, path[-1] if world else sign, p * mode_prob))
    cases = []
    for location, a, cost in product((*cfg["measurement"], "lateDateTwo"),
                                     map(Q, cfg["auditAccuracy"]), map(Q, cfg["auditCost"])):
        groups = defaultdict(lambda: [Q(0), Q(0)])
        for path, truth, mass in outcomes:
            if location in ("current", "timelyDateTwo"):
                anchors = draws(a, truth)
            elif location == "initial":
                anchors = draws(a, path[0])
            else:
                anchors = ((None,Q(1)),)
            for bit, probability in anchors:
                groups[(path, bit)][truth] += mass * probability
        with_anchor, without = defaultdict(Q), defaultdict(lambda: [Q(0), Q(0)])
        for (path, _), truth_mass in groups.items():
            with_anchor[path] += min(truth_mass)
            for bit in (0, 1):
                without[path][bit] += truth_mass[bit]
        risk, used = Q(0), Q(0)
        for path, truth_mass in without.items():
            mass = sum(truth_mass)
            if path[0] != path[-1] and with_anchor[path] + cost*mass < min(truth_mass):
                risk += with_anchor[path] + cost*mass
                used += mass
            else:
                risk += min(truth_mass)
        cases.append({"anchor": location, "accuracy": a, "cost": cost,
                      "risk": risk, "verificationRate": used})
    return {"passive": [{"reports": path, "conditionalMass": mass} for path,mass in sorted(paths.items())],
            "cases": cases}


def collective(cfg):
    rates = list(map(Q, cfg["accuracies"]))
    bundle = Q(cfg["additionalBundleCost"])
    output = {}
    for mode in cfg["dependence"]:
        groups = defaultdict(lambda: [Q(0), Q(0)])
        for truth in (0, 1):
            for (lead, p), (second, q) in product(draws(rates[0],truth), draws(rates[1],truth)):
                third_draws = draws(rates[2],truth) if mode == "independent" else ((second, Q(1)),)
                for third,r in third_draws:
                    groups[(lead,second,third)][truth] += p*q*r/2
        strongest = sum(w[s[0]] for s,w in groups.items())
        majority = sum(w[int(sum(s)>=2)] for s,w in groups.items())
        bayes = sum(max(w) for w in groups.values())
        output[mode] = {"marginals": [sum(w[s[j]] for s,w in groups.items()) for j in range(3)],
                        "joint": [{"reports": s, "truthMass": w} for s,w in sorted(groups.items())],
                        "strongest": strongest, "majority": majority, "bayes": bayes,
                        "majorityNetGain": majority - strongest - bundle,
                        "jointNetGain": bayes - strongest - bundle}
    return output


def architectures(cfg):
    inputs = cfg["inputs"]
    cycle = cfg["hiddenCycle"]
    checks = []
    for length in range(cfg["maxExhaustiveLength"]+1):
        for path in product(inputs,repeat=length):
            old_bit, (saved,counter) = 0,(0,0)
            simple, augmented = [],[]
            for symbol in path:
                simple.append(old_bit ^ symbol)
                old_bit = symbol
                augmented.append(saved ^ symbol)
                saved,counter = symbol,(counter+1)%cycle
            assert simple == augmented and old_bit == saved
            checks.append({"prompts": path, "responses": simple, "augmentedCounter": counter})
    return checks


def encoded(value):
    return (json.dumps(value, default=str, indent=2, sort_keys=True)+"\n").encode("utf-8")


def sha(data):
    return sha256(data).hexdigest()


def main():
    command = sys.argv[1:] or ["verify"]
    if command not in (["record"],["verify"]):
        raise SystemExit("Use record once to create the evidence, or verify.")
    cfg = json.loads(CONFIG.read_bytes())
    result = encoded({"id": cfg["id"], "routing": routing(cfg["routing"]), "memory": memory(cfg["memory"]),
                      "collective": collective(cfg["collective"]), "transducer": architectures(cfg["transducer"])})
    manifest = encoded({
        "id": cfg["id"], "evidenceClass": "A exact finite mathematics",
        "freeze": {"revision": FREEZE, "sha256": {name: sha((HERE/name).read_bytes())
                   for name in ("protocol.json","protocol.md","worker-contract.md")}},
        "sourceSha256": {name: sha((HERE/name).read_bytes()) for name in ("run.py","reference.py")},
        "outputs": {"results.json": {"sha256":sha(result),"bytes":len(result)}}
    })
    if command == ["record"]:
        ARCHIVE.mkdir(exist_ok=False, parents=True)
        for name,data in (("results.json",result),("manifest.json",manifest)):
            with (ARCHIVE/name).open("xb") as stream:
                stream.write(data)
    else:
        assert (ARCHIVE/"results.json").read_bytes() == result
        assert (ARCHIVE/"manifest.json").read_bytes() == manifest
    print("III-E exact result", sha(result))


if __name__ == "__main__":
    main()
