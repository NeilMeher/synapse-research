"""Analytic reference for the frozen examples, independent of the enumerator."""
from fractions import Fraction as Q
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[2]
A=json.loads((ROOT/"research/evidence/iii-g-feasible-information-001/results.json").read_bytes())

assert Q(A["menu"]["oneGuess"]["signalValue"])==0
assert Q(A["menu"]["bothGuesses"]["signalValue"])==Q(3,4)-Q(1,2)
assert Q(A["menu"]["safeAct"]["signalValue"])==0
assert Q(A["menu"]["supportComplement"])==Q(1,4)
assert Q(A["menu"]["safeSubstitute"])==-Q(1,4)

def score(p,access):
    return p+access+(1-access)/2

for name,p in (("fixed",Q(0)),("rebated",Q(3,4)),("free",Q(1))):
    row=A["feedback"][name]
    with_early=score(Q(3,4),p)
    base=score(Q(1,2),1)
    assert Q(row["acquire"]["date2Access"])==p
    assert Q(row["acquire"]["lifetime"])==with_early
    assert Q(row["skip"]["lifetime"])==base
    assert Q(row["takingDifference"])==with_early-base
    assert Q(row["optionalValue"])==max(0,with_early-base)

e,g=Q(1,4),Q(1,2)
closed={"single":e,"copy":e,"independent":1-(1-e)**2,"contingent":e+(1-e)*g*e}
for arm,bound in closed.items():
    row=A["witness"][arm]
    assert Q(row["tv"])==bound
    assert Q(row["minimumError"])==(1-bound)/2
    p,q=({k:Q(v) for k,v in w.items() if Q(v)>0} for w in row["laws"])
    assert sum(p.values())==sum(q.values())==1
    common=set(p)&set(q)
    assert all(p[k]==q[k] for k in common)
    assert sum(p[k] for k in common)==1-bound
    assert all("0" in k for k in (set(p)-common))
    assert all("1" in k for k in (set(q)-common))
print("Independent menu, budget, and sharp transcript separation reference verified.")
