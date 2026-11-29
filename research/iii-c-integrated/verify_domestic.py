"""Verify recorded III-C domestic-ledger outputs without executing candidate code."""
import argparse
from fractions import Fraction as F
import json
from pathlib import Path

from study import producer_account


ROOT = Path(__file__).resolve().parent


def fixtures():
    protocol = json.loads((ROOT/"protocol.json").read_bytes())
    matrix = protocol["input_coefficients"]
    valid = {
        "zero-demand": {"A": matrix, "d": ["0","0"]},
        "zero-input-matrix": {"A": [["0","0"],["0","0"]], "d": ["0","11/6"]},
        "one-way-supplier": {"A": [["0","1/3"],["0","0"]], "d": ["2/3","3"]},
        "near-productive-boundary": {"A": [["999999998/999999999","0"],["0","1/2"]], "d": ["1","1/3"]},
    }
    bills = {}
    for source, packet in protocol["sources"].items():
        for racks in (1, 2):
            case = f"{source}-{racks}-racks"
            valid[case] = {"A": matrix, "d": [str(racks*value) for value in packet["domestic"]]}
            imported = packet["cost"]-sum(packet["domestic"])
            bills[case] = (racks*packet["cost"],racks*imported)
    invalid = {
        "wrong-keys": {"A":matrix, "d":["1","2"],"imports":"0"},
        "bad-matrix-shape": {"A":[["0","0"]], "d":["1","2"]},
        "bad-demand-shape": {"A":matrix, "d":["1"]},
        "not-a-list": {"A":matrix, "d":{"first":"1","second":"2"}},
        "wrong-rational-type": {"A":matrix, "d":[1,"2"]},
        "negative": {"A":matrix, "d":["-1","2"]},
        "zero-denominator": {"A":matrix, "d":["1/0","2"]},
        "component-too-long": {"A":matrix, "d":["1000000000","2"]},
        "noncanonical-integer": {"A":matrix, "d":["02","1"]},
        "nonproductive-column": {"A":[["1/2","0"],["1/2","0"]],"d":["1","1"]},
    }
    return valid, invalid, bills


def exact_pair(result, key):
    values = result[key]
    if not isinstance(values,list) or len(values)!=2 or any(type(value) is not str for value in values):
        raise ValueError(f"{key} must contain two exact strings")
    try:
        parsed = list(map(F,values))
    except (ValueError,ZeroDivisionError):
        raise ValueError(f"{key} contains an invalid rational string") from None
    if min(parsed)<0 or list(map(str,parsed))!=values:
        raise ValueError(f"{key} must use reduced nonnegative rational strings")
    return parsed


def check_valid(case, inputs, record, bill):
    if not isinstance(record,dict) or set(record)!={"result"}:
        raise ValueError(f"{case} needs a returned result")
    result = record["result"]
    if not isinstance(result,dict) or set(result)!={"gross_output","domestic_value_added"}:
        raise ValueError(f"{case} has wrong result fields")
    demand = list(map(F,inputs["d"]))
    a = [list(map(F,row)) for row in inputs["A"]]
    gross = exact_pair(result,"gross_output")
    va = exact_pair(result,"domestic_value_added")
    # The productive column sums guarantee a unique solution to these identities.
    for i in range(2):
        if gross[i]!=demand[i]+sum(a[i][j]*gross[j] for j in range(2)):
            raise ValueError(f"{case} failed the gross producer balance")
        if va[i]!=gross[i]*(1-sum(a[j][i] for j in range(2))):
            raise ValueError(f"{case} failed the domestic value-added account")
    if sum(va)!=sum(demand):
        raise ValueError(f"{case} failed domestic monetary closure")
    if bill and sum(va)+bill[1]!=bill[0]:
        raise ValueError(f"{case} failed the procurement import balance")


def verify(records, valid, invalid, bills):
    if not isinstance(records,dict) or set(records)!=set(valid)|set(invalid):
        raise ValueError("The recorded replies do not match the fixture labels")
    for case, inputs in valid.items():
        check_valid(case,inputs,records[case],bills.get(case))
    for case in invalid:
        if records[case]!={"error":"ValueError"}:
            raise ValueError(f"{case} must record ValueError")


def self_check(valid, invalid, bills):
    records = {case:{"error":"ValueError"} for case in invalid}
    for case, inputs in valid.items():
        x,v = producer_account([list(map(F,row)) for row in inputs["A"]],list(map(F,inputs["d"])))
        records[case] = {"result":{"gross_output":list(map(str,x)),"domestic_value_added":list(map(str,v))}}
    verify(records,valid,invalid,bills)
    local = records["local-1-racks"]["result"]
    alternate = records["alternative-1-racks"]["result"]
    assert local=={"gross_output":["1280/217","920/217"],"domestic_value_added":["704/217","598/217"]}
    assert alternate=={"gross_output":["380/217","680/217"],"domestic_value_added":["209/217","442/217"]}
    assert bills=={"local-1-racks":(7,1),"local-2-racks":(14,2),
                   "alternative-1-racks":(8,5),"alternative-2-racks":(16,10)}
    alternate["gross_output"][0]="0"
    try:
        verify(records,valid,invalid,bills)
    except ValueError as error:
        assert "gross producer balance" in str(error)
    else:
        raise AssertionError("The verifier accepted an altered producer output")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("fixtures","self-check","verify"))
    parser.add_argument("replies",nargs="?")
    args = parser.parse_args()
    valid, invalid, bills = fixtures()
    if args.action=="fixtures":
        print(json.dumps({**valid,**invalid},indent=2))
    elif args.action=="self-check":
        self_check(valid,invalid,bills)
        print(f"Checked {len(valid)} exact reference cases, including {len(bills)} procurement balances. "
              f"Registered {len(invalid)} malformed inputs.")
    else:
        if args.replies is None:
            parser.error("verify requires the recorded replies JSON")
        with Path(args.replies).open("rb") as handle:
            raw = handle.read(65_537)
        if len(raw)>65_536:
            parser.error("Recorded replies exceed the 64 KiB limit")
        try:
            verify(json.loads(raw),valid,invalid,bills)
        except ValueError as error:
            parser.error(str(error))
        print(f"Matched {len(valid)} exact balances and {len(invalid)} malformed-input cases.")


if __name__=="__main__":
    main()
