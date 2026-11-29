"""Read-only audit of the selected two-round terminal ledgers."""
from fractions import Fraction as F
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def eq(actual, expected):
    assert F(actual)==expected


def audit_row(row, opening, legacy):
    W,K,R,I,s0 = opening
    q=tuple(map(F,row["q"]))
    Q=sum(q)
    s=F(row["quote"])
    fees=tuple(map(F,row["fees"]))
    realized=1+2*row["theta"]
    settled,K2,R2,I2,last = row["state"]
    op = s*Q-F(row["funding"])
    obligation=legacy*(s-s0)
    eq(row["mark"],obligation)
    eq(row["payoff"],realized*Q)
    eq(K2,K+op-obligation)
    eq(R2,R+sum(fees)+F(row["funding"])+obligation-realized*Q)
    eq(I2,I-Q)
    eq(last,s)
    for i in range(2):
        eq(row["charges"][i],s*q[i])
        eq(settled[i],W[i]-fees[i]+(realized-s)*q[i])
        eq(row["utility"][i],F(settled[i])-W[i]-q[i]**2/2)
        assert fees[i]<=W[i] and 4*q[i]<=W[i]-fees[i]
    eq(row["welfare"],realized*Q-sum(x*x for x in q)/2-F(row["funding"])-sum(fees))
    assert Q<=F(row["aggregateCap"])
    return (tuple(map(F,settled)),F(K2),F(R2),F(I2),F(last))


def main():
    data=json.loads((ROOT/"research/evidence/iii-b2-endogenous-wealth-001/results.json").read_bytes())
    cfg=json.loads((HERE/"protocol.json").read_bytes())
    checked=0
    for key,case in data["cases"].items():
        kind,_,_,_,_,legacy,reset=key.split("|")
        init=(tuple(map(F,cfg["types"][kind]["wealth"])),F(3),F(40),F(6),F(1,3))
        assert sum(F(x["weight"]) for x in case["paths"])==1
        for branch in case["paths"]:
            after=audit_row(branch["first"],init,F(legacy))
            W,K,R,I,s=branch["secondState"]
            next_state=(tuple(map(F,W)),F(K),F(R),F(I),F(s))
            if reset=="1":
                assert next_state==(init[0],init[1],after[2]+sum(after[0])+after[1]-sum(init[0])-init[1],after[3],after[4])
            else:
                assert next_state==after
            assert F(branch["priorPlus"])==(F(3,4) if branch["first"]["theta"]==1 else F(1,4))
            assert sum(F(x["conditionalWeight"]) for x in branch["outcomes"])==1
            checked+=1
            for final in branch["outcomes"]:
                audit_row(final,next_state,F(legacy))
                checked+=1
    print(f"Independent wealth-ledger audit reconciled {checked} selected settlement rows.")


if __name__=="__main__":
    main()
