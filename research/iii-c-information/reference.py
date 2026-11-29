"""Exact policy enumeration via normalized posteriors and grouped equal scores."""
from fractions import Fraction as F
from itertools import product
from math import lcm, prod


def evaluate(data):
    prior = list(map(F, data["prior"]))
    acts = {name:list(map(F,values)) for name,values in data["payoffs"].items()}
    scores = {name:sum(pi*value for pi,value in zip(prior,row,strict=True)) for name,row in acts.items()}
    blind = max(scores.values())
    conditional = {}
    for signal, row in data["likelihoods"].items():
        likelihood = list(map(F,row))
        mass = sum(pi*q for pi,q in zip(prior,likelihood,strict=True))
        if mass:
            posterior = [pi*q/mass for pi,q in zip(prior,likelihood,strict=True)]
            conditional[signal] = {
                name:mass*sum(post*value for post,value in zip(posterior,values,strict=True))
                for name,values in acts.items()
            }
    scale = lcm(*(score.denominator for options in conditional.values() for score in options.values()))
    by_signal = {}
    for signal, options in conditional.items():
        groups = {}
        for act, score in options.items():
            groups.setdefault(int(scale*score),[]).append(act)
        by_signal[signal] = groups

    best = None
    maximizing = [set() for _ in by_signal]
    tested = 0
    for policy_scores in product(*by_signal.values()):
        total = sum(policy_scores)
        tested += 1
        if best is None or total > best:
            best = total
            maximizing = [{s} for s in policy_scores]
        elif total == best:
            for index,s in enumerate(policy_scores):
                maximizing[index].add(s)
    observed = {signal:[] for signal in data["likelihoods"]}
    for (signal, groups), scores_at_optimum in zip(by_signal.items(),maximizing,strict=True):
        observed[signal] = sorted(act for score in scores_at_optimum for act in groups[score])
    informed = F(best,scale)
    result = {"blindValue":str(blind),"signalValue":str(informed),"evsi":str(informed-blind),
              "blindActions":sorted(name for name,score in scores.items() if score==blind),
              "signalActions":observed}
    counts = {"purePolicies":prod(len(options) for options in conditional.values()),
              "distinctScoreCombinations":tested}
    return result,counts
