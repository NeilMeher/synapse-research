"""Independent integer likelihood and closed-form checks of the III-E archive."""
from fractions import Fraction as Q
from itertools import combinations, product
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parents[1] / "research" / "evidence" / "iii-e-cognitive-decisions-001"
DATA = json.loads((ARCHIVE / "results.json").read_bytes())


def likelihood(bits, error, independent):
    present = bits if independent else bits[:1]
    return 3**sum(bit == error for bit in present)


def routing():
    cost, abstain = Q(1,16), Q(2,5)
    for name, study in DATA["routing"].items():
        independent = name == "independent"
        valid = ((0,0),(0,1),(1,0),(1,1)) if independent else ((0,0),(1,1))
        assert {tuple(map(tuple,r["cues"])) for r in study["cells"]} == set(product(valid,repeat=2))
        losses = {k: Q(0) for k in study["panelLoss"]}
        scores = {k: Q(0) for k in study["brier"]}
        weight_total = Q(0)
        for row in study["cells"]:
            probs, p_errors = [], []
            for bits, counts in zip(row["cues"], ((3,1),(1,1))):
                good, bad = [n * likelihood(bits, i, independent) for i,n in enumerate(counts)]
                p_errors.append(Q(bad, good+bad))
                probs.append(Q(good+bad, sum(counts) * (16 if independent else 4)))
            e, h = p_errors
            weight = probs[0]*probs[1]
            weight_total += weight
            assert weight == Q(row["weight"])
            assert p_errors == list(map(Q,row["errors"]))
            left, right = [a != b for a,b in row["cues"]]
            disagreement = h if left > right else e if right > left else (e+h)/2
            profiles = {"confidence": min(e,h), "monotone": min(e,h), "difficulty": e,
                        "random": (e+h)/2, "calibratedConstant": (e+h)/2,
                        "disagreement": disagreement, "oracle": e*h}
            for name, post in profiles.items():
                assert Q(row["verifyLoss"][name]) == cost + post
                losses[name] += weight * (cost + post)
            losses["always"] += weight*(e+h)
            losses["abstain"] += weight*2*abstain
            losses["difficultyOptionalAbstain"] += weight*(e+abstain)
            # Enumerate every feasible pair of acts, including an optional perfect audit.
            risks = [[p, abstain, cost] for p in (e,h)]
            choices = [risks[0][i]+risks[1][j] for i,j in product(range(3),repeat=2)
                       if (i,j)!=(2,2)]
            losses["optionalOptimal"] += weight*min(choices)
            for name, forecasts in {"confidence": (e,h), "monotone": (e/10,h/10),
                                    "calibratedConstant": (Q(3,8),Q(3,8)),
                                    "difficulty": (Q(1,4),Q(1,2))}.items():
                scores[name] += weight * sum(p*(1-p)+(guess-p)**2
                                             for p,guess in zip((e,h),forecasts))/2
            actions = choices[:]
            scaled = [3 * q + 2 for q in actions]
            assert all((actions[i]-actions[j])*3 == scaled[i]-scaled[j]
                       for i,j in combinations(range(len(actions)),2))
            # Display order changes the labels. Mathematical choice sets only permute.
            swapped = [risks[1][i]+risks[0][j] for i,j in product(range(3), repeat=2) if (i,j)!=(2,2)]
            assert sorted(swapped) == sorted(actions)
        assert weight_total == 1
        assert losses == {k:Q(v) for k,v in study["panelLoss"].items()}
        assert scores == {k:Q(v) for k,v in study["brier"].items()}
        assert losses["confidence"] == losses["monotone"] < losses["calibratedConstant"]
        assert scores["monotone"] > scores["calibratedConstant"]


def other_mechanisms():
    assert len(DATA["memory"]["passive"]) == 4
    for case in DATA["memory"]["passive"]:
        switched = case["reports"][0] != case["reports"][-1]
        assert list(map(Q,case["conditionalMass"])) == [Q(1 if switched else 3,8)]*2
    assert len(DATA["memory"]["cases"]) == 45
    for row in DATA["memory"]["cases"]:
        a, cost = Q(row["accuracy"]), Q(row["cost"])
        benefit = a-Q(1,2)-cost if row["anchor"] in ("current","timelyDateTwo") else 0
        assert Q(row["risk"]) == Q(1,8)-Q(1,4)*max(0,benefit)
        assert Q(row["verificationRate"]) == (Q(1,4) if benefit>0 else 0)
    for kind, collective in DATA["collective"].items():
        independent = kind == "independent"
        expected = Q(4,5)*(1-Q(1,4)**2) + Q(1,5)*Q(3,4)**2 if independent else Q(3,4)
        bayes = expected if independent else Q(4,5)
        assert Q(collective["majority"]) == expected
        assert Q(collective["bayes"]) == bayes
        assert Q(collective["strongest"]) == Q(4,5)
        assert Q(collective["majorityNetGain"]) == expected-Q(4,5)-Q(1,16)
        assert Q(collective["jointNetGain"]) == bayes-Q(4,5)-Q(1,16)
        assert list(map(Q,collective["marginals"])) == [Q(4,5),Q(3,4),Q(3,4)]
        assert len(collective["joint"]) == (8 if independent else 4)
        assert sum(Q(v) for row in collective["joint"] for v in row["truthMass"]) == 1
        for row in collective["joint"]:
            first, middle, last = row["reports"]
            for truth, weight in enumerate(row["truthMass"]):
                p = Q(4 if first==truth else 1,5)
                q = Q(3 if middle==truth else 1,4)
                r = Q(3 if last==truth else 1,4) if independent else int(last==middle)
                assert p*q*r/2 == Q(weight)
    assert len(DATA["transducer"]) == 31
    for row in DATA["transducer"]:
        xs = row["prompts"]
        assert row["responses"] == [int(a != b) for a,b in zip([0]+xs,xs)]
        assert row["augmentedCounter"] == len(xs)%3
    # The quotient relation identifies all phases that share their remembered bit.
    for bit, phase, x in product(range(2),range(3),range(2)):
        assert ((bit + x)%2, x) == (int(bit != x), ((x,(phase+1)%3))[0])


routing()
other_mechanisms()
print("Independent integer masses, all policy rows, 45 audit cases and 31 response paths verified.")
