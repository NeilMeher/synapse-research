"""Exact assessment of dealer-led posted prices under hard collateral."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCHIVE = HERE.parent/"evidence"/"iii-b2-dealer-quote-001"
FREEZE = "2a989ada10addc40dfd8a212939b2562f928636a"


def outcome(cfg,k,a,mode):
    eta,r,alpha,l,w = (F(cfg[key]) for key in ("eta","risk","alpha","personalLimit","cash"))
    beta,cap = eta/k,min(alpha*k,l)
    critical = a/(2*r+beta) if mode=="dealer" else a/(r+2*beta)
    q = min(cap,critical)
    s = a-r*q if mode=="dealer" and q else beta*q

    def profit(x):
        return (a-r*x)*x-beta*x*x/2

    if mode=="dealer":
        # Reconstruct the curvature independently from two profit evaluations.
        quadratic = (2*profit(F(1))-profit(F(2)))/2
        linear = profit(F(1))+quadratic
        vertex = linear/(2*quadratic)
        options = [F(0),cap]+([vertex] if 0<vertex<cap else [])
        assert q==max(options,key=profit)
        assert q==min(cap,max(F(0),(a-s)/r))
    else:
        for x in {F(0),cap,q/2,(cap+q)/2}:
            assert a*x-r*x*x/2-beta*x*x <= a*q-r*q*q/2-beta*q*q
    cost = beta*q*q/2
    transfer = s*q
    cash = transfer-cost
    assert w-transfer>=0 and w-transfer+cash+cost==w
    assert 0<=q<=cap and 3-q>=0 and q+(3-q)==3
    welfare = a*q-r*q*q/2-cost
    efficient = min(cap,a/(r+beta))
    max_welfare = a*efficient-(r+beta)*efficient**2/2
    assert max_welfare>=welfare
    return {"quantity":q,"quote":s,"dealerCash":cash,"buyerCash":w-transfer,
            "buyerUtility":a*q-r*q*q/2-transfer,"inventory":3-q,
            "cap":cap,"welfare":welfare,"funding":cost,"plannerWelfare":max_welfare}


def derivatives(k,a,eta,r,alpha,mode,side):
    if mode=="reference":
        # Both frozen anchors lie in the strictly binding marginal-price regime.
        assert alpha*k<a/(r+2*eta/k)
        return F(0),eta*alpha**2/2
    boundary = (a/alpha-eta)/(2*r)
    bind = k<boundary or k==boundary and side<0
    q = alpha*k if bind else a*k/(2*r*k+eta)
    dq = alpha if bind else a*eta/(2*r*k+eta)**2
    return -r*dq,(a-2*r*q-eta*q/k)*dq+eta*q*q/(2*k*k)


def dynamics(cfg):
    eta, r, a, alpha, rho = (F(cfg[key]) for key in ("eta","risk","edge","alpha","rho"))
    rows={}
    for k,b,mode in product(map(F,cfg["anchors"]),map(F,cfg["legacy"]),("reference","dealer")):
        base = outcome(cfg,k,a,mode)
        def step(state):
            now = outcome(cfg,state,a,mode)
            return k+rho*(state-k)+(now["dealerCash"]-base["dealerCash"])-b*(now["quote"]-base["quote"])
        sides = []
        for side in (-1,1):
            dp,dc = derivatives(k,a,eta,r,alpha,mode,side)
            slope = rho+dc-b*dp
            h = side*F(1,10_000)
            assert abs((step(k+h)-k)/h-slope)<F(1,1000)
            sides.append(slope)
        paths = {}
        for offset in cfg["offsets"]:
            state = k+F(offset)
            path = [state]
            for _ in range(cfg["steps"]):
                assert state>0
                state = step(state)
                path.append(state)
            paths[offset]=path
        assert all(x==k for x in paths["0"])
        rows[f"{k}|{b}|{mode}"]={"below":sides[0],"above":sides[1],"paths":paths}
    return rows


def encode(obj):
    return (json.dumps(obj,sort_keys=True,indent=2,default=str)+"\n").encode()


def main():
    if sys.argv[1:] not in (["record"],["verify"]):
        raise SystemExit("Use record or verify")
    cfg=json.loads((HERE/"protocol.json").read_bytes())
    names=("protocol.json","protocol.md","worker-contract.md")
    digests={}
    for name in names:
        path=HERE/name
        data=path.read_bytes().replace(b"\r\n",b"\n")
        assert data==subprocess.check_output(["git","show",f"{FREEZE}:{path.relative_to(ROOT).as_posix()}"],cwd=ROOT)
        digests[name]=sha256(data).hexdigest()
    cases={f"{k}|{a}|{mode}":outcome(cfg,k,a,mode) for k,a,mode in
           product(map(F,cfg["capitals"]),map(F,cfg["edges"]),("reference","dealer"))}
    paths=dynamics(cfg)
    assert cases["3|3|reference"]["quantity"]==cases["3|3|dealer"]["quantity"]==1
    assert cases["3|3|reference"]["welfare"]==cases["3|3|dealer"]["welfare"]==F(7,3)
    assert cases["6|3|dealer"]["welfare"]<cases["6|3|reference"]["welfare"]
    assert paths["3|18|reference"]["below"]==F(5,9)
    assert paths["3|18|dealer"]["below"]==F(61,9)
    critical=paths["3|2/3|dealer"]
    assert critical["below"]==critical["above"]==1
    assert critical["paths"]["-1/100"][-1]<F(299,100) and critical["paths"]["1/100"][-1]<F(301,100)
    summary={"matchedQuantity":F(1),"matchedWelfare":F(7,3),
             "referenceMultiplier":paths["3|18|reference"]["below"],"dealerMultiplier":paths["3|18|dealer"]["below"],
             "criticalExposure":F(2,3),"dealerKinkBelow":paths["4|18|dealer"]["below"],
             "dealerKinkAbove":paths["4|18|dealer"]["above"],"marketCases":len(cases),
             "capitalPaths":sum(len(row["paths"]) for row in paths.values())}
    result=encode({"summary":summary,"markets":cases,"capital":paths})
    metadata=encode({"id":cfg["id"],"evidenceClass":"C exact synthetic scenario",
                     "freeze":{"revision":FREEZE,"sha256":digests},
                     "sourceSha256":sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest(),
                     "outputs":{"results.json":{"sha256":sha256(result).hexdigest(),"bytes":len(result)}}})
    if sys.argv[1]=="record":
        ARCHIVE.mkdir()
        (ARCHIVE/"results.json").write_bytes(result)
        (ARCHIVE/"manifest.json").write_bytes(metadata)
    else:
        assert (ARCHIVE/"results.json").read_bytes()==result and (ARCHIVE/"manifest.json").read_bytes()==metadata
    print(json.dumps({"summary":summary,"sha256":sha256(result).hexdigest()},default=str))


if __name__=="__main__":
    main()
