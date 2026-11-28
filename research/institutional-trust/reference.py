"""Exact context controls and an independent path/ledger implementation."""
from collections import defaultdict
from fractions import Fraction as F
from hashlib import sha256
from math import isclose,sqrt
from pathlib import Path
import argparse
import json
import re
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
protocol=HERE/"protocol.json"
cfg=json.loads(protocol.read_bytes())
archive=HERE.parent/"evidence"/cfg["id"]


def uniforms(s):
    cap=1<<32
    while True:
        s=(s+0x6d2b79f5)%cap
        x=((s^(s>>15))*(s|1))%cap
        y=x^((x+((x^(x>>7))*(x|61))%cap)%cap)
        yield (y^(y>>14))/cap


def law(history,s):
    worlds=[]
    for t in range(cfg["steps"]):
        damaged=cfg["shockStart"]<=t and (s["regime"]=="permanent" or (s["regime"]=="temporary" and t<cfg["restore"]))
        qualities=list(cfg["quality"])
        if damaged:
            qualities[0]=cfg["shockQuality"]
        pair=[int(next(history)<q) for q in qualities]
        probe=int(next(history)<qualities[0])
        good=next(history)<cfg["auditAccuracy"]
        worlds.append((qualities,pair,probe,good))
    return worlds


def payoff(p,contract):
    return p*cfg["buyerValue"]-cfg["price"]*(1 if contract=="prepay" else p)


def emulate(world,s,contract,policy):
    records=[[],[]]
    sellerCash=[0,0]
    sellerStock=[0,0]
    labor=[0,0]
    buyerCash=cfg["initialFunds"]
    meters=dict.fromkeys(("trades","fulfilled","shirks","transportFailures","audits","defaultPayments","restoredOffers",
        "falseExclusion","correctExclusion","exploratoryTrades","buyerUtility","auditCost"),0)
    first=cfg["steps"]-cfg["restore"]
    trace=defaultdict(list)
    alpha=cfg["alpha"]
    for t,(qualities,deliver,probing,accurate) in enumerate(world):
        for j in range(2):
            sellerStock[j]+=cfg["dailyUnits"][j]
        trust=list(cfg["trustPrior"])
        if policy!="fixed":
            for j in range(2):
                observed=[q for due,q in records[j] if due<=t]
                count=len(observed)
                value=trust[j]*(1-alpha)**count + sum(
                    alpha*y*(1-alpha)**i for i,y in enumerate(reversed(observed)))
                trust[j]=min(1,max(0,value))
        expected=list(payoff(q,contract) for q in trust)
        best=int(expected[1]-expected[0]>cfg["tolerance"])
        trade=best if expected[best]-cfg["reservation"]>cfg["tolerance"] else -1
        scheduled=t%cfg["scheduleEvery"]==1
        if scheduled and policy=="explore" and trade!=0:
            trade=0
            meters["exploratoryTrades"]+=1
        willing=[int(contract=="delivery" and q*cfg["price"]>cost) for q,cost in zip(qualities,cfg["effortCosts"],strict=True)]
        quality_scores=[payoff(q*w,contract) for q,w in zip(qualities,willing,strict=True)]
        if trade!=0:
            meters["falseExclusion" if quality_scores[0]>max(cfg["reservation"],quality_scores[1]) else "correctExclusion"]+=1
        if trade==0 and t>=cfg["restore"]:
            meters["restoredOffers"]+=1
            first=min(first,t-cfg["restore"])
        exert=willing[trade] if trade>=0 else 0
        success=exert*deliver[trade] if trade>=0 else 0
        trace["offers"].append(trade+1)
        trace["successes"].append(success)
        trace["effort"].append(exert)
        if trade<0:
            meters["buyerUtility"]+=cfg["reservation"]
        else:
            charged=int(contract=="prepay" or success)
            buyerCash-=charged
            sellerCash[trade]+=charged
            sellerStock[trade]-=success
            labor[trade]+=exert*cfg["effortCosts"][trade]
            meters["trades"]+=1
            meters["fulfilled"]+=success
            meters["shirks"]+=1-exert
            meters["transportFailures"]+=exert*(1-success)
            meters["buyerUtility"]+=success*cfg["buyerValue"]-charged*cfg["price"]
            meters["defaultPayments"]+=(1-success)*charged*cfg["price"]
            records[trade].append((t+cfg["tradeDelay"],success))
        if scheduled and policy in ("masked","audited","duplicate"):
            meters["audits"]+=1
            meters["buyerUtility"]-=cfg["auditCost"]
            meters["auditCost"]+=cfg["auditCost"]
            observed=(probing*willing[0])^int(not accurate)
            trace["probes"].append("m" if policy=="masked" else observed)
            if policy!="masked":
                eta=cfg["auditAccuracy"]
                corrected=(observed+eta-1)/(2*eta-1)
                records[0].extend([(t+s["auditDelay"],corrected)]*(2 if policy=="duplicate" else 1))
        else:
            trace["probes"].append("-")
        assert buyerCash+sum(sellerCash)==cfg["initialFunds"]
        assert sum(sellerStock)+meters["fulfilled"]==(t+1)*sum(cfg["dailyUnits"])
        assert min(buyerCash,*sellerCash,*sellerStock)>=0
    utilities=[cash*cfg["price"]-effort for cash,effort in zip(sellerCash,labor,strict=True)]
    meters.update({"supplier0":utilities[0],"supplier1":utilities[1],"welfare":sum(utilities)+meters["buyerUtility"],
        "noReentry":int(meters["restoredOffers"]==0),"recoveryLag":first,
        "recoveryShare":F(meters["restoredOffers"],cfg["steps"]-cfg["restore"]),
        "unmet":cfg["steps"]-meters["fulfilled"]})
    ledger={"cargo":[[buyerCash,0],*[list(x) for x in zip(sellerCash,sellerStock,strict=True)]],
            "produced":[0,cfg["steps"]*sum(cfg["dailyUnits"])],"consumed":[0,meters["fulfilled"]]}
    return {"trace":{k:"".join(map(str,v)) for k,v in trace.items()},"ledger":ledger,"measures":meters}


def artifact(path):
    b=path.read_bytes()
    return {"bytes":len(b),"sha256":sha256(b).hexdigest()}


def close(x,y):
    assert isclose(x,float(y),rel_tol=0,abs_tol=cfg["tolerance"]),(x,y)


def fixtures():
    # Economic counterexample: no observation arrives once a supplier drops below the trade threshold.
    a=F(7,20)
    after_losses=F(9,10)*(1-a)**2
    assert after_losses==F(1521,4000)<F(3,5)
    after_probes=1-(1-after_losses)*(1-a)**2
    assert after_probes>F(3,5)
    # Delivery alone cannot distinguish half effort and perfect transit from certain effort and half transit.
    assert F(1,2)*1==1*F(1,2)
    # A fixed IID symmetric audit is marginally fair for a fair latent delivery bit.
    eta=F(9,10)
    assert eta*F(1,2)+(1-eta)*F(1,2)==F(1,2)
    # Under independent fixed windows positive Holm evidence differs from repeated copying.
    js="""import {sellerEffort} from './engine/institutional-trust.mjs';
import {testFamily} from './engine/episteme-multiclaim.mjs';
const cases=[.9,.18].flatMap(quality=>['prepay','delivery'].map(c=>sellerEffort({quality,cost:12,price:100},c)));
console.log(JSON.stringify({cases,holm:testFamily([Array(8).fill(1),Array(8).fill(0)],.05,'holm')}));
"""
    actual=json.loads(subprocess.check_output(["node","--input-type=module","-e",js],cwd=ROOT))
    assert actual=={"cases":[0,1,0,1],"holm":[1,0]}
    return {"passiveLockEstimate":str(after_losses),"twoPositiveAuditEstimate":str(after_probes),"contracts":actual["cases"]}


def verify():
    m=json.loads((archive/"manifest.json").read_bytes())
    assert m["protocol"]==artifact(protocol) and re.fullmatch("[0-9a-f]{40}",m["protocolCommit"])
    for name,entry in m["outputs"].items():
        assert entry==artifact(archive/name)
    summary=json.loads((archive/"summary.json").read_bytes())
    with (archive/"worlds.ndjson").open() as stream:
        for scenario in cfg["scenarios"]:
            rows=[]
            random=uniforms(cfg["seed"])
            for i in range(cfg["worlds"]):
                row=json.loads(next(stream))
                assert (row["scenario"],row["index"])==(scenario["id"],i)
                worlds=law(random,scenario)
                scores={}
                for name,observed in row["arms"].items():
                    c,p=name.split("/")
                    expected=emulate(worlds,scenario,c,p)
                    for key in ("trace","ledger"):
                        assert observed[key]==expected[key],(i,name,key)
                    for key,expected_value in expected["measures"].items():
                        close(observed["measures"][key],expected_value)
                    scores[name]=expected["measures"]
                rows.append(scores)
            for name,scores in summary["stats"][scenario["id"]].items():
                baseline=name.split("/")[0]+"/passive"
                for key,value in scores.items():
                    if key=="individualLoss":
                        for party,risk in value.items():
                            close(risk,F(sum(row[name][party]<row[baseline][party] for row in rows),len(rows)))
                    else:
                        close(value,sum(row[name][key] for row in rows)/len(rows))
            for c in [cfg["primary"],*cfg["secondary"]]:
                if c["scenario"]!=scenario["id"]:
                    continue
                x=[r[c["treatment"]][c["outcome"]]-r[c["comparator"]][c["outcome"]] for r in rows]
                n=len(x)
                mu=F(sum(x),n)
                err=sqrt(sum((a-mu)**2 for a in x)/(n*(n-1)))
                result=summary["contrasts"][c["id"]]
                for actual,expected in zip([result["estimate"],result["se"],*result["interval95"]],
                    [mu,err,float(mu)-cfg["critical"]*err,float(mu)+cfg["critical"]*err],strict=True):
                    close(actual,expected)
        assert not stream.read(1)
    print(f"Verified {cfg['worlds']*len(cfg['scenarios'])} institutional worlds, each policy trace, integer ledger and paired contrast.")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--fixtures",action="store_true")
    args=parser.parse_args()
    print(json.dumps(fixtures()))
    if not args.fixtures:
        verify()
