"""Local exact implementation of the unchanged closed producer-ledger contract."""
from fractions import Fraction as F
import re

RATIONAL = re.compile(r"(?:0|[1-9][0-9]{0,8})(?:/[1-9][0-9]{0,8})?")


def pair(values):
    if type(values) is not list or len(values)!=2 or any(
        type(item) is not str or not RATIONAL.fullmatch(item) for item in values
    ):
        raise ValueError("Expected two nonnegative rational strings")
    return list(map(F,values))


def gross_output(matrix, demand):
    a,b = matrix[0]
    c,d = matrix[1]
    if max(a+c,b+d)>=1:
        raise ValueError("Each domestic column sum must be less than one")
    second = (demand[1]+c*demand[0]/(1-a))/(1-d-c*b/(1-a))
    return [(demand[0]+b*second)/(1-a),second]


def solve(data):
    if type(data) is not dict or set(data)!={"A","d"} or type(data["A"]) is not list or len(data["A"])!=2:
        raise ValueError("Invalid ledger shape")
    matrix = list(map(pair,data["A"]))
    demand = pair(data["d"])
    gross = gross_output(matrix,demand)
    value = [gross[j]*(1-sum(matrix[i][j] for i in range(2))) for j in range(2)]
    return {"gross_output":list(map(str,gross)), "domestic_value_added":list(map(str,value))}
