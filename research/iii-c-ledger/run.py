"""Replay the approved ledger contract and an exact import-account sensitivity."""
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

from solver import gross_output, solve

ROOT = Path(__file__).resolve().parent
INHERITED = ROOT.parent/"iii-c-integrated"
REPO = ROOT.parents[1]
FREEZE = "7c4445298101f4ec9767cceab58afc18557a0d07"
ARCHIVE = ROOT.parent/"evidence"/"iii-c-import-accounts-001"


def contract_check():
    sys.path.insert(0,str(INHERITED))
    from verify_domestic import fixtures, verify

    valid, invalid, bills = fixtures()
    records = {}
    for name,inputs in {**valid,**invalid}.items():
        supplied = deepcopy(inputs)
        try:
            records[name] = {"result":solve(supplied)}
        except ValueError:
            records[name] = {"error":"ValueError"}
        assert supplied==inputs
    verify(records,valid,invalid,bills)
    return {"valid":len(valid),"invalid":len(invalid),"procurementBills":len(bills)}


def ledger(matrix, demand, m, final):
    x = gross_output(matrix,demand)
    a,b = matrix[0]
    c,d = matrix[1]
    determinant = (1-a)*(1-d)-b*c
    adjugate = [((1-d)*demand[0]+b*demand[1])/determinant,
                (c*demand[0]+(1-a)*demand[1])/determinant]
    assert x==adjugate
    coefficient = [1-m[j]-sum(matrix[i][j] for i in range(2)) for j in range(2)]
    assert min(coefficient)>0
    inter = sum(x[j]*m[j] for j in range(2))
    va = [coefficient[j]*x[j] for j in range(2)]
    direct = final-sum(demand)
    assert direct>=0 and sum(va)+inter+direct==final
    flows = [[matrix[i][j]*x[j] for j in range(2)] for i in range(2)]
    for i in range(2):
        assert x[i]==demand[i]+sum(flows[i])
        assert x[i]==va[i]+x[i]*m[i]+sum(row[i] for row in flows)
    return {"gross":list(map(str,x)),"grossTotal":str(sum(x)),"domesticIntermediate":str(sum(map(sum,flows))),
            "valueAdded":list(map(str,va)),"domesticValueAdded":str(sum(va)),
            "intermediateImports":str(inter),"directEquipmentImports":str(direct),
            "finalSpend":str(final)}


def evaluate(cfg, old):
    baseline = [list(map(F,row)) for row in old["input_coefficients"]]
    revised = deepcopy(baseline)
    revised[0][1] += F(cfg["coefficientBump"])
    matrices = {"base":baseline,"strengthened":revised}
    rows = {}
    for (supplier, packet), (technology, a), (import_case, m) in product(
        old["sources"].items(),matrices.items(),cfg["intermediateImports"].items()
    ):
        rows[f"{supplier}|{technology}|{import_case}"] = ledger(
            a,packet["domestic"],list(map(F,m)),packet["cost"]
        )
    for name,packet in old["sources"].items():
        assert rows[f"{name}|base|closed"]["domesticValueAdded"]==str(sum(packet["domestic"]))
        for tech in matrices:
            assert rows[f"{name}|{tech}|closed"]["gross"]==rows[f"{name}|{tech}|imported"]["gross"]
        assert F(rows[f"{name}|strengthened|imported"]["grossTotal"])>F(rows[f"{name}|base|imported"]["grossTotal"])
        assert F(rows[f"{name}|strengthened|imported"]["domesticValueAdded"])<F(rows[f"{name}|base|imported"]["domesticValueAdded"])
    return {"accounts":len(rows),"contractAcceptance":contract_check(),"rows":rows}


def pinned(path, revision):
    name = path.relative_to(REPO).as_posix()
    ours = path.read_bytes().replace(b"\r\n",b"\n")
    original = subprocess.check_output(["git","show",f"{revision}:{name}"],cwd=REPO)
    assert ours==original, f"Protocol changed for {name}"
    return sha256(ours).hexdigest()


def dump(data):
    return (json.dumps(data,sort_keys=True,indent=2)+"\n").encode()


def main():
    if sys.argv[1:] not in (["verify"],["record"]):
        raise SystemExit("Use record or verify")
    cfg = json.loads((ROOT/"protocol.json").read_bytes())
    registered = {name:pinned(ROOT/name,FREEZE) for name in ("protocol.json","protocol.md")}
    archived = {name:pinned(INHERITED/name,cfg["inheritedRevision"])
                for name in ("protocol.json","domestic-worker-contract.md")}
    result = evaluate(cfg,json.loads((INHERITED/"protocol.json").read_bytes()))
    raw = dump(result)
    manifest = dump({"id":cfg["id"],"evidenceClass":"C exact synthetic scenario",
                     "freeze":{"revision":FREEZE,"sha256":registered},"inherited":archived,
                     "sources":{name:sha256((ROOT/name).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                                for name in ("run.py","solver.py")},
                     "outputs":{"results.json":{"bytes":len(raw),"sha256":sha256(raw).hexdigest()}}})
    if sys.argv[1]=="record":
        if ARCHIVE.exists():
            raise SystemExit("Refusing to overwrite an existing study archive")
        prepared = ARCHIVE.parent/f".record-{uuid4().hex}"
        prepared.mkdir()
        try:
            (prepared/"results.json").write_bytes(raw)
            (prepared/"manifest.json").write_bytes(manifest)
            prepared.rename(ARCHIVE)
        finally:
            if prepared.exists():
                (prepared/"results.json").unlink(missing_ok=True)
                (prepared/"manifest.json").unlink(missing_ok=True)
                prepared.rmdir()
    else:
        assert (ARCHIVE/"results.json").read_bytes()==raw
        assert (ARCHIVE/"manifest.json").read_bytes()==manifest
    print(json.dumps({key:result[key] for key in ("accounts","contractAcceptance")}))


if __name__=="__main__":
    main()
