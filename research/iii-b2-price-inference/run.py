"""Exact two-date Bayesian audit of endogenous quotes with matched signal moments."""
from collections import defaultdict
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations, product
import importlib.util
import json
from math import prod
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRIOR = HERE.parent/"iii-b2-technology-adoption"/"run.py"
ARCHIVE = HERE.parent/"evidence"/"iii-b2-price-inference-001"
FREEZE = "76525873d174c34b1dd3f08e49f8c3c8463380c1"
SIGNS = (-1,1)
TAPES = tuple(product(SIGNS,repeat=3))
spec = importlib.util.spec_from_file_location("adoption_market",PRIOR)
market = importlib.util.module_from_spec(spec)
spec.loader.exec_module(market)


def pinned(path, revision):
    name = path.relative_to(ROOT).as_posix()
    data = path.read_bytes().replace(b"\r\n",b"\n")
    assert data==subprocess.check_output(["git","show",f"{revision}:{name}"],cwd=ROOT)
    return sha256(data).hexdigest()


def posterior(mass):
    lo,hi = mass
    return (hi-lo)/(lo+hi)


def atom_law(accuracy,shift):
    out = {c:prod((p if x==1 else 1-p for x,p in zip(c,accuracy,strict=True)),start=F(1))
           +shift*prod(c) for c in TAPES}
    assert sum(out.values())==1 and all(p>0 for p in out.values())
    for width in (1,2):
        for support in combinations(range(3),width):
            for pattern in product(SIGNS,repeat=width):
                target = prod((accuracy[i] if x==1 else 1-accuracy[i] for i,x in zip(support,pattern,strict=True)),start=F(1))
                assert sum(w for flag,w in out.items() if tuple(flag[i] for i in support)==pattern)==target
    return out


def name(tape):
    return "".join("+" if s>0 else "-" for s in tape)


def infer(cfg,law,mode):
    k,cap,r,eta,limit,b,h = (F(cfg[k]) for k in ("capital","cap","risk","eta","limit","edge","loading"))
    def quote(m):
        return market.trade(k,cap,b+h*m,r,eta,limit,mode)["quote"]

    # Precompute likelihoods and observed quote buckets independently of the eventual state.
    likelihood = {obs:tuple(law[tuple(theta*x for x in obs)] for theta in SIGNS) for obs in TAPES}
    first = {obs:quote(posterior(mass)) for obs,mass in likelihood.items()}
    groups1,groups2,history = (defaultdict(lambda:[F(0),F(0)]) for _ in range(3))
    raw = []
    for left,right in product(TAPES,repeat=2):
        prior_first, fresh = likelihood[left],likelihood[right]
        weights = tuple(x*y/2 for x,y in zip(prior_first,fresh,strict=True))
        full = posterior(weights)
        # Independent sequential odds update checks the joint likelihood formula.
        odds_after_first = prior_first[1]/prior_first[0]
        odds = odds_after_first*fresh[1]/fresh[0]
        assert full==(odds-1)/(odds+1)
        q1,q2 = first[left],quote(full)
        for i,p in enumerate(weights):
            groups1[q1][i]+=p
            groups2[q2][i]+=p
            history[(q1,q2)][i]+=p
        raw.append((left,right,q1,q2,full,weights))
    counts = defaultdict(int)
    errors = dict(fullFirst=F(0),fullTwo=F(0),priceFirst=F(0),priceTwo=F(0),naiveTwo=F(0))
    subloss,lost = F(0),F(0)
    result = []
    for left,right,q1,q2,full,weights in raw:
        correct = posterior(history[(q1,q2)])
        bilinear = tuple(x*y for x,y in zip(groups1[q1],groups2[q2],strict=True))
        naive = posterior(bilinear)
        first_full = posterior(likelihood[left])
        first_quote = posterior(groups1[q1])
        mass = sum(weights)
        subloss += mass*(full-correct)**2
        lost += mass*(correct-naive)**2
        for key,value in (("fullFirst",first_full),("fullTwo",full),("priceFirst",first_quote),
                          ("priceTwo",correct),("naiveTwo",naive)):
            errors[key]+=sum(p*(theta-value)**2 for p,theta in zip(weights,SIGNS,strict=True))
            if key=="naiveTwo" and value!=correct:
                counts["naiveMismatchHistories"]+=1
        result.append({"tapes":[name(left),name(right)],"weightedStates":weights,"quotes":[q1,q2],
                       "full":full,"correctPrice":correct,"naivePrice":naive})
    assert sum(sum(row[-1]) for row in raw)==1
    assert errors["priceTwo"]==errors["fullTwo"]+subloss
    assert errors["naiveTwo"]==errors["priceTwo"]+lost
    assert errors["priceTwo"]==1-sum(sum(w)*posterior(w)**2 for w in history.values())
    assert errors["fullTwo"]<=errors["fullFirst"] and errors["priceTwo"]<=errors["priceFirst"]
    return {"errors":errors,"coarseningLoss":subloss,"falseIndependenceLoss":lost,
            "distinctFirstQuotes":len(groups1),"distinctQuoteHistories":len(history),
            "naiveMismatchHistories":counts["naiveMismatchHistories"],"histories":result}


def encode(obj):
    return (json.dumps(obj,sort_keys=True,indent=2,default=str)+"\n").encode()


def main():
    if sys.argv[1:] not in (["record"],["verify"]):
        raise SystemExit("Use record or verify")
    cfg=json.loads((HERE/"protocol.json").read_bytes())
    assert cfg["rounds"]==2
    frozen={p:pinned(HERE/p,FREEZE) for p in ("protocol.json","protocol.md")}
    prior=pinned(PRIOR,cfg["parent"])
    cases,posterior_first={},{}
    reference=atom_law(tuple(map(F,cfg["accuracy"])),F(0))
    for raw in cfg["parityShift"]:
        shift=F(raw)
        law=atom_law(tuple(map(F,cfg["accuracy"])),shift)
        assert all(law[c]+law[tuple(-s for s in c)]==reference[c]+reference[tuple(-s for s in c)] for c in TAPES)
        posterior_first[raw]={name(c):posterior((law[tuple(-s for s in c)],law[c])) for c in TAPES}
        for mode in cfg["mechanisms"]:
            cases[f"{raw}|{mode}"]=infer(cfg,law,mode)
    summary={"cases":len(cases),"latentHistories":sum(len(case["histories"]) for case in cases.values()),
             "casesWithQuoteLoss":sum(case["coarseningLoss"]>0 for case in cases.values()),
             "casesWithNaivePenalty":sum(case["falseIndependenceLoss"]>0 for case in cases.values()),
             "firstTapeDistributionMatched":True}
    outcome=encode({"summary":summary,"cases":cases,"firstPosterior":posterior_first})
    manifest=encode({"id":cfg["id"],"evidenceClass":"C exact synthetic scenario",
                     "freeze":{"revision":FREEZE,"sha256":frozen},"inherited":{"revision":cfg["parent"],
                       "sha256":{PRIOR.relative_to(ROOT).as_posix():prior}},
                     "sourceSha256":sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest(),
                     "outputs":{"results.json":{"bytes":len(outcome),"sha256":sha256(outcome).hexdigest()}}})
    if sys.argv[1]=="record":
        ARCHIVE.mkdir()
        (ARCHIVE/"manifest.json").write_bytes(manifest)
        (ARCHIVE/"results.json").write_bytes(outcome)
    else:
        assert (ARCHIVE/"manifest.json").read_bytes()==manifest and (ARCHIVE/"results.json").read_bytes()==outcome
    print(json.dumps({"summary":summary,"sha256":sha256(outcome).hexdigest()},default=str))


if __name__=="__main__":
    main()
