"""Reproduce the III-G decision-menu, feedback, and transcript fixtures."""
from collections import defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CFG=json.loads((HERE/"protocol.json").read_bytes())
ARCHIVE=ROOT/"research/evidence"/CFG["id"]
FREEZE="c57490a5e57766ec5745a5b0b0dbc26b6ec4da55"


def draws(p,truth):
    return ((truth,p),(1-truth,1-p))


def menu(cfg):
    p,a,s=(Q(cfg[key]) for key in ("prior","accuracy","safe"))
    pairs=defaultdict(lambda:[Q(0),Q(0)])
    for state,w in ((0,1-p),(1,p)):
        for observed,z in draws(a,state):
            pairs[observed][state]+=w*z
    rewards=((1,0),(0,1),(s,s))
    result={}
    prior=(1-p,p)
    for name,n in (("oneGuess",1),("bothGuesses",2),("safeAct",3)):
        def best(weights):
            return max(sum(v*w for v,w in zip(r,weights)) for r in rewards[:n])
        base=best(prior)
        post=sum(best(weights) for weights in pairs.values())
        result[name]={"baseline":base,"withSignal":post,"signalValue":post-base}
    result["supportComplement"]=result["bothGuesses"]["signalValue"]-result["oneGuess"]["signalValue"]
    result["safeSubstitute"]=result["safeAct"]["signalValue"]-result["bothGuesses"]["signalValue"]
    return result


def decisions(cfg):
    opening,cost,accuracy,threshold=(Q(cfg[k]) for k in
        ("openingBudget","signalCost","signalAccuracy","followupThreshold"))
    result={}
    for name, fee, rebate in (("fixed",cost,Q(cfg["rebates"][0])),
                               ("rebated",cost,Q(cfg["rebates"][1])),("free",Q(0),Q(0))):
        choices={}
        for acquire in (False,True):
            outcomes=defaultdict(list)
            for theta in (0,1):
                for x,z in draws(accuracy,theta) if acquire else ((-1,Q(1)),):
                    outcomes[x].append((theta,z/2))
            score, correct, feasible = Q(0),Q(0),Q(0)
            for x, rows in outcomes.items():
                options=[]
                for guess in (0,1):
                    utility, first, future=Q(0),Q(0),Q(0)
                    for theta,m in rows:
                        hit=theta==guess
                        reach=opening-acquire*fee+hit*rebate>=threshold
                        first+=m*hit
                        future+=m*reach
                        utility+=m*(hit+(Q(1) if reach else Q(1,2)))
                    options.append((utility,first,future))
                u,c,b=max(options)
                score+=u
                correct+=c
                feasible+=b
            choices["acquire" if acquire else "skip"]={"lifetime":score,"date1Correct":correct,"date2Access":feasible}
        choices["takingDifference"]=choices["acquire"]["lifetime"]-choices["skip"]["lifetime"]
        choices["optionalValue"]=max(Q(0),choices["takingDifference"])
        result[name]=choices
    return result


def witnesses(cfg):
    epsilon=Q(cfg["probability"])
    grant=Q(cfg["grantAfterErasure"])
    result={}
    for mode in ("single","independent","copy","contingent"):
        law=[defaultdict(Q),defaultdict(Q)]
        for theta in (0,1):
            for x,p in ((str(theta),epsilon),("?",1-epsilon)):
                if mode=="single":
                    law[theta][x]+=p
                elif mode=="copy":
                    law[theta][x+"/"+x]+=p
                elif mode=="contingent" and x!="?":
                    law[theta][x+"/stop"]+=p
                else:
                    eligible=grant if mode=="contingent" else Q(1)
                    if eligible<1:
                        law[theta][x+"/denied"]+=p*(1-eligible)
                    for y,q in ((str(theta),epsilon),("?",1-epsilon)):
                        law[theta][x+"/grant/"+y]+=p*eligible*q
            assert sum(law[theta].values())==1
        support=set(law[0])|set(law[1])
        tv=sum(abs(law[0][s]-law[1][s]) for s in support)/2
        result[mode]={"tv":tv,"minimumError":sum(min(law[0][s],law[1][s]) for s in support)/2,
                      "laws":[dict(x) for x in law]}
    return result


def pack(data):
    return (json.dumps(data,indent=2,sort_keys=True,default=str)+"\n").encode("utf-8")


def digest(b):
    return sha256(b).hexdigest()


if __name__=="__main__":
    args=sys.argv[1:] or ["verify"]
    if args not in (["record"],["verify"]):
        raise SystemExit("Use record once or verify.")
    raw=pack({"id":CFG["id"],"menu":menu(CFG["menu"]),"feedback":decisions(CFG["feedback"]),
              "witness":witnesses(CFG["witness"])})
    mf=pack({"id":CFG["id"],"evidenceClass":"A exact finite mathematics",
             "freeze":{"revision":FREEZE,"sha256":{n:digest((HERE/n).read_bytes()) for n in ("protocol.md","protocol.json","worker-contract.md")}},
             "sourceSha256":{n:digest((HERE/n).read_bytes()) for n in ("run.py","reference.py")},
             "outputs":{"results.json":{"bytes":len(raw),"sha256":digest(raw)}}})
    if args==["record"]:
        ARCHIVE.mkdir(exist_ok=False,parents=True)
        for n,data in (("results.json",raw),("manifest.json",mf)):
            with (ARCHIVE/n).open("xb") as f:
                f.write(data)
    else:
        assert raw==(ARCHIVE/"results.json").read_bytes()
        assert mf==(ARCHIVE/"manifest.json").read_bytes()
    print("III-G exact illustration",digest(raw))
