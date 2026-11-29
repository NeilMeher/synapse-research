"""Exact Bayes action kernel for the approved synthetic contract."""
from fractions import Fraction as F
import re


NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:/[1-9][0-9]*)?")


def numbers(row, length=None):
    if type(row) is not list or not row or (length is not None and len(row)!=length):
        raise ValueError("A numeric row must match the state dimension")
    if any(type(x) is not str or not NUMBER.fullmatch(x) or x=="-0" for x in row):
        raise ValueError("An exact rational string is required")
    return [F(x) for x in row]


def table(source, width):
    if type(source) is not dict or not source or any(type(name) is not str or not name for name in source):
        raise ValueError("A nonempty labelled table is required")
    return {name:numbers(row,width) for name,row in source.items()}


def best_actions(payoffs, weights):
    scores = {name:sum(weight*value for weight,value in zip(weights,row,strict=True))
              for name,row in payoffs.items()}
    best = max(scores.values())
    return best,sorted(name for name,score in scores.items() if score==best)


def solve(data):
    if type(data) is not dict or set(data)!={"prior","payoffs","likelihoods"}:
        raise ValueError("Unexpected decision fields")
    prior = numbers(data["prior"])
    if min(prior)<0 or sum(prior)!=1:
        raise ValueError("Invalid prior")
    actions = table(data["payoffs"],len(prior))
    likelihoods = table(data["likelihoods"],len(prior))
    if any(min(row)<0 for row in likelihoods.values()) or any(
        sum(column)!=1 for column in zip(*likelihoods.values(),strict=True)
    ):
        raise ValueError("Invalid likelihood law")
    blind, blind_actions = best_actions(actions,prior)
    informed = F(0)
    replies = {}
    for signal, row in likelihoods.items():
        weights = [prob*q for prob,q in zip(prior,row,strict=True)]
        if not sum(weights):
            replies[signal] = []
            continue
        value, replies[signal] = best_actions(actions,weights)
        informed += value
    return {"blindValue":str(blind),"signalValue":str(informed),"evsi":str(informed-blind),
            "blindActions":blind_actions,"signalActions":replies}
