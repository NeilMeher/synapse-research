"""Independent exact tests and seed-level replay of the multi-claim experiment."""
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from itertools import product
from math import comb,isclose,sqrt
from pathlib import Path
import argparse
import json
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
spec=HERE/"protocol.json"
cfg=json.loads(spec.read_bytes())
noesis=HERE.parent/"noesis-finite"
sys.path.insert(0,str(noesis))
from study import sequential
from reference import prediction
previous=noesis/"protocol.json"
discovery=json.loads(previous.read_bytes())
archive=HERE.parent/"evidence"/cfg["id"]
alpha=F(str(cfg["alpha"]))
alt=F(str(cfg["eAlternative"]))
models=discovery["models"]
sites=cfg["claimSites"]
sentinel=cfg["sentinel"]
points=[discovery["initial"],*discovery["queries"]]
# JavaScript enumerates canonical integer property names before other keys.
archive_points=sorted((x for x in points if x.isdecimal()),key=int)+[x for x in points if not x.isdecimal()]


def hashfile(p):
    b=p.read_bytes()
    return {"bytes":len(b),"sha256":sha256(b).hexdigest()}


def generator(n):
    mask=(1<<32)-1
    while True:
        n=(n+0x6d2b79f5)&mask
        a=((n^(n>>15))*(n|1))&mask
        a^=(a+((a^(a>>7))*(a|61)))&mask
        yield (a^(a>>14))/(mask+1)


def chance(model,x):
    return F(1,2)+F(model["amplitude"])*F(x)**model["exponent"]


@lru_cache
def family_selection(bits):
    fit=sequential("hypothesisInformation",dict(zip(points,map(int,bits),strict=True)))
    weights=fit["weights"]
    selected=[]
    for i,x in enumerate(sites):
        p=prediction(weights,[chance(model,x) for model in models])
        selected.append((i,int(p>=F(1,2)),abs(p-F(1,2))))
    selected.sort(key=lambda v:(-round(float(v[2]),12),v[0]))
    return fit["used"],selected[:cfg["claimCount"]]


@lru_cache
def tail(n,k,p):
    return sum(comb(n,j)*p**j*(1-p)**(n-j) for j in range(k,n+1))


def p_adequacy(n,k):
    return max(min(F(1),2*min(tail(n,k,p),tail(n,n-k,1-p)))
               for p in (chance(model,sentinel) for model in models))


def adjusted(p):
    order=sorted(range(len(p)),key=lambda i:p[i])
    scores={}
    prev=F()
    for j,i in enumerate(order):
        prev=max(prev,(len(p)-j)*p[i])
        scores[i]=prev
    return tuple(int(scores[i]<=alpha) for i in range(len(p)))


@lru_cache
def crosses(string):
    successes=0
    for n,bit in enumerate(string,1):
        successes+=bit
        if (2*alt)**successes*(2*(1-alt))**(n-successes)>=cfg["claimCount"]/alpha:
            return 1
    return 0


def simulate(s,random):
    choice=int(next(random)*len(models))
    linear=models[1]
    fit=models[choice] if s["world"]=="library" else discovery["stress"] if s["world"]=="cubic" else linear
    def q(x):
        return F(1,2) if s["world"]=="null" else chance(fit,x)
    rates=[F(1,2),F(8,25),F(1,2),F(73,100)] if s["world"]=="mixed" else list(map(q,sites))
    diagnostic=F(1,10) if s["world"]=="shift" else q(sentinel)
    potential="".join(str(int(next(random)<float(q(x)))) for x in points)
    sanity="".join(str(int(next(random)<float(diagnostic))) for _ in range(cfg["adequacyReads"]))
    paths=[]
    for t in range(cfg["totalPanels"]):
        shared=next(random)<cfg["sharedChance"]
        common=next(random)
        external=list(next(random) for _ in rates)
        next_row=[int((common if shared and s["law"]!="independent" else u)<float(truth))
                  for u,truth in zip(external,rates,strict=True)]
        paths.append(paths[0] if t and s["law"]=="copied" else next_row)
    model=choice if s["world"]=="library" else None
    return potential,model,sanity,paths,rates


def verify_programme(row,s,random):
    potential,model,sanity,series,rates=simulate(s,random)
    packed="".join(str(x) for panel in series for x in panel)
    mapped=dict(zip(points,potential,strict=True))
    archived_potential="".join(mapped[x] for x in archive_points)
    assert (archived_potential,model,sanity,packed)==tuple(row[x] for x in ("potential","model","sentinel","panels")), (s["id"],row["index"])
    distinct=1 if s["law"]=="copied" else cfg["totalPanels"]
    assert row["sourcePanels"]==distinct
    used,selected=family_selection(potential)
    assert row["discovery"]==used and row["selection"]==[[j,sig] for j,sig,_ in selected]
    k=len(selected)
    nulls=[p==F(1,2) or int(p>F(1,2))!=sign for (i,sign,_),p in zip(selected,(rates[i] for i,_,_ in selected))]
    hit=[tuple(int(panel[i]==sign) for panel in series) for i,sign,_ in selected]
    cut=cfg["adequacyReads"]
    withheld=p_adequacy(cut,sum(map(int,sanity)))<=alpha
    assert row["withheld"]==withheld
    p=[tail(cfg["totalPanels"],sum(h),F(1,2)) for h in hit]
    split=adjusted([tail(cfg["totalPanels"]-cut,sum(h[cut:]),F(1,2)) for h in hit])
    outcomes={"fullHolm":adjusted(p),"splitHolm":split,"gatedHolm":(0,)*k if withheld else split,
              "unadjusted":[int(x<=alpha) for x in p],"eBonferroni":[crosses(h) for h in hit]}
    all_true=sum(x!=F(1,2) for x in rates)
    scores={}
    for arm,bits in outcomes.items():
        row_arm=row["outcomes"][arm]
        assert row_arm["bits"]=="".join(map(str,bits))
        true=sum(b and not h for b,h in zip(bits,nulls))
        false=sum(bits)-true
        use=cfg["totalPanels"]-cut if arm in ("splitHolm","gatedHolm") else cfg["totalPanels"]
        if arm=="gatedHolm" and withheld:use=0
        diagnostic=cut if arm=="gatedHolm" else 0
        result={"trueReports":true,"falseReports":false,"anyFalse":int(false>0),
            "fdp":F(false,sum(bits)) if sum(bits) else F(),"coverage":F(sum(bits),k),
            "power":F(true,all_true) if all_true else None,
            "confidentFalse":sum(bool(b and h and gap+F(1,2)>=F(str(cfg["strongForecast"])))
              for b,h,(_,_,gap) in zip(bits,nulls,selected)),
            "correctWithheld":sum(b and not h for b,h in zip(split,nulls)) if arm=="gatedHolm" and withheld else 0,
            "observedCost":cfg["totalPanels"]+len(used),"validationPanels":use,
            "distinctValidationPanels":1 if use and s["law"]=="copied" else use,
            "unusedPanels":cfg["totalPanels"]-use-diagnostic,"diagnosticPanels":diagnostic,
            "loss":cfg["declaredFalseCost"]*false+all_true-true}
        for q,value in result.items():
            check(row_arm[q],value)
        scores[arm]=result
    return scores,withheld


def check(x,y):
    if y is None:
        assert x is None
    else:
        assert isclose(x,float(y),abs_tol=cfg["tolerance"],rel_tol=0),(x,y)


def exact_controls():
    n=cfg["development"]["horizon"]
    results={}
    for law in ("independent","shared","copied"):
        start={tuple([0]*cfg["claimCount"]):F(1)}
        probabilities={}
        for bits in product((0,1),repeat=cfg["claimCount"]):
            base=F(1,2)**cfg["claimCount"]
            probabilities[bits]=base if law=="independent" else base/2+(F(1,4) if len(set(bits))==1 else 0)
        for _ in range(1 if law=="copied" else n):
            following=Counter()
            for a,b in product(start,probabilities):
                final=tuple(x+(n*y if law=="copied" else y) for x,y in zip(a,b,strict=True))
                following[final]+=start[a]*probabilities[b]
            start=following
        assert sum(start.values())==1
        results[law]={}
        for method in ("holm","unadjusted"):
            total=F()
            for hits,mass in start.items():
                p=[tail(n,k,F(1,2)) for k in hits]
                if any(adjusted(p) if method=="holm" else [q<=alpha for q in p]):
                    total+=mass
            results[law][method]=total
    assert results["copied"]["holm"]==F(11,16)
    assert all(results[x]["holm"]<=alpha for x in ("independent","shared"))
    adequate=[]
    for m in models:
        p=chance(m,sentinel)
        size=sum(comb(cfg["adequacyReads"],hits)*p**hits*(1-p)**(cfg["adequacyReads"]-hits)
                 for hits in range(cfg["adequacyReads"]+1) if p_adequacy(cfg["adequacyReads"],hits)<=alpha)
        assert size<=alpha
        adequate.append(size)
    # Direct boundary factor checks and comparison with the browser evaluator.
    assert F(1,2)*2*alt+F(1,2)*2*(1-alt)==1
    js="""import {testFamily,adequacyP} from './engine/episteme-multiclaim.mjs';
const n=8;
const result=[];
for(const counts of [[8,8,7],[7,7,7],[8,0,0]]){
 const paths=counts.map(k=>Array.from({length:n},(_,i)=>+(i<k)));
 result.push(['holm','unadjusted','eBonferroni'].map(method=>testFamily(paths,.05,method)));
}
console.log(JSON.stringify(result));
"""
    got=json.loads(subprocess.check_output(["node","--input-type=module","-e",js],cwd=ROOT))
    expected=[]
    for counts in ([8,8,7],[7,7,7],[8,0,0]):
        p=[tail(8,k,F(1,2)) for k in counts]
        expected.append([list(adjusted(p)),[int(x<=alpha) for x in p],[crosses((1,)*k+(0,)*(8-k)) for k in counts]])
    assert got==expected
    return {"fwer":results,"adequateRejection":adequate}


def verify():
    m=json.loads((archive/"manifest.json").read_bytes())
    assert re.fullmatch("[0-9a-f]{40}",m["protocolCommit"])
    assert m["protocol"]==hashfile(spec) and m["inputs"]["noesis"]==hashfile(previous)
    for name,identity in m["outputs"].items():
        assert identity==hashfile(archive/name)
    summary=json.loads((archive/"summary.json").read_bytes())
    paired={}
    with (archive/"programmes.ndjson").open(encoding="utf-8") as stream:
        for s in cfg["scenarios"]:
            rng=generator(cfg["seed"])
            n=cfg["programmes"]
            rows=[]
            gated=0
            pop=summary["populations"][s["id"]]
            assert pop["n"]==n
            for i in range(n):
                row=json.loads(next(stream))
                assert (row["scenario"],row["index"])==(s["id"],i)
                assert row["sourcePanels"]==pop["uniquePanelsPerProgramme"]
                analysis,withheld=verify_programme(row,s,rng)
                rows.append(analysis)
                gated+=withheld
            assert gated==pop["gated"]
            for arm,estimates in pop["estimates"].items():
                for key,mean in estimates.items():
                    xs=[r[arm][key] for r in rows if r[arm][key] is not None]
                    check(mean,sum(xs)/len(xs) if xs else None)
            for cmp in [{"id":"primary",**cfg["primary"]},*cfg["secondary"]]:
                if cmp["scenario"]==s["id"]:
                    key=cmp["outcome"]
                    changes=[r[cmp["treatment"]][key]-r[cmp["comparator"]][key] for r in rows]
                    mu=F(sum(changes),n)
                    se=sqrt(sum((x-mu)**2 for x in changes)/(n*(n-1)))
                    output=summary["contrasts"][cmp["id"]]
                    check(output["estimate"],mu)
                    check(output["se"],se)
                    check(output["interval95"][0],float(mu)-cfg["critical"]*se)
                    check(output["interval95"][1],float(mu)+cfg["critical"]*se)
                    paired[cmp["id"]]=output
        assert not stream.read(1)
    print(f"Independently verified {len(cfg['scenarios'])*cfg['programmes']} programmes, five arms per programme and {len(paired)} paired contrasts.")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--development", action="store_true")
    args=parser.parse_args()
    print(json.dumps(exact_controls(),default=str))
    if not args.development:
        verify()
