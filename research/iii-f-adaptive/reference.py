"""Independent direct likelihood products and closed-form two-stage policy verification."""
from collections import defaultdict
from fractions import Fraction as F
from functools import cache
from itertools import product
from math import comb, prod
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
cfg=json.loads((HERE/"protocol.json").read_bytes())
data=json.loads((HERE.parents[1]/"research/evidence"/cfg["id"]/"results.json").read_bytes())
types=cfg["types"]
priors=[tuple(map(F,p)) for p in cfg["candidates"].values()]
discovery, routine, audit, blind=(tuple(map(F,cfg[key])) for key in ("discovery","routine","sentinel","blindSentinel"))
false, withheld=cfg["cost"]["falseReport"],cfg["cost"]["withholdTrue"]


@cache
def initial(id_, d, v):
    # Columns use direct grouped likelihood products rather than sequential Bayes updates.
    return tuple(p*(a**d*(1-a)**(2-d))*(b**v*(1-b)**(2-v))
                 for p,a,b in zip(priors[id_],discovery,routine))


@cache
def law(weights, bits, rates, copies):
    if copies:
        if len(set(bits))>1:
            return (F(0),)*3
        bits=bits[:1]
    return tuple(w*prod(a if bit else 1-a for bit in bits) for w,a in zip(weights,rates))


def replace_pair(pair,i,bit):
    return tuple(x+(bit,) if j==i else x for j,x in enumerate(pair))


@cache
def terminal(weights,hist,gates,copies):
    posterior=[law(w,h,audit,copies) for w,h in zip(weights,hist)]
    r=F(0)
    for e,p,z in zip(gates,posterior,(sum(p) for p in posterior)):
        if not z:
            return F(0)
        t=p[0]/z
        r+=min(false*(1-t),withheld*t) if e else withheld*t
    return r


def outcome_dist(weights,hist,copy,rates,i):
    base=law(weights[i],hist[i],rates,copy)
    for bit in (0,1):
        z=sum(law(weights[i],hist[i]+(bit,),rates,copy))
        if z:
            yield bit,z/sum(base)


@cache
def single(weights,hist,gates,copies,i):
    return sum(p*terminal(weights,replace_pair(hist,i,b),gates,copies)
               for b,p in outcome_dist(weights,hist,copies,audit,i))


@cache
def first(weights,hist,gates,copies,i):
    return sum(p*min(single(weights,replace_pair(hist,i,b),gates,copies,j) for j in (0,1))
               for b,p in outcome_dist(weights,hist,copies,audit,i))


def assignment(policy, weights,hist,gates,copies,step):
    if policy in ("oracle","uniform"):
        return ((step,1),)
    if policy=="random":
        return ((0,F(1,2)),(1,F(1,2)))
    if policy=="discovery":
        return ((0,1),)
    if policy=="risk":
        risks=[]
        for w,h,e in zip(weights,hist,gates):
            conditional=law(w,h,audit,copies)
            risks.append(conditional[1]/sum(conditional) if e else -1)
        return ((int(risks[1]>risks[0]),1),)
    score = first if policy=="adaptive" and step==0 else single
    return ((int(score(weights,hist,gates,copies,1)<score(weights,hist,gates,copies,0)),1),)


def summarize(scenario, copies, policy):
    values=defaultdict(F)
    rank_reports=[defaultdict(F),defaultdict(F)]
    rank_types=[defaultdict(F),defaultdict(F)]
    rates=blind if scenario=="blind" else audit
    mass=F(0)
    for d in product(range(3),repeat=3):
        chosen=sorted(range(3),key=lambda i:(-d[i],i))[:2]
        omitted=next(i for i in range(3) if i not in chosen)
        outside = sum(p*a**d[omitted]*(1-a)**(2-d[omitted]) for p,a in zip(priors[omitted],discovery))
        for v in product(range(3),repeat=2):
            base=tuple(initial(i,d[i],c) for i,c in zip(chosen,v))
            total=outside*prod(sum(w) for w in base)*2**((*d,*v).count(1))
            gates=tuple(c==2 for c in v)
            h0=((),())
            for i,rule_p in assignment(policy,base,h0,gates,copies,0):
                for first_bit,z1 in outcome_dist(base,h0,copies,rates,i):
                    h1=replace_pair(h0,i,first_bit)
                    for j,p2 in assignment(policy,base,h1,gates,copies,1):
                        for second_bit,z2 in outcome_dist(base,h1,copies,rates,j):
                            h2=replace_pair(h1,j,second_bit)
                            p=total*rule_p*z1*p2*z2
                            mass+=p
                            tprob,fprob=[F(0),F(0)],[F(0),F(0)]
                            for k,(weights,h,e) in enumerate(zip(base,h2,gates)):
                                latent=law(weights,h,rates,copies)
                                nominal=law(weights,h,audit,copies)
                                report=e and (false*sum(nominal[1:])<=withheld*nominal[0])
                                for s,actual in zip(types,latent):
                                    uncond=p*actual/sum(latent)
                                    rank_types[k][s]+=uncond
                                    submit=(e and s=="V") if policy=="oracle" else report
                                    if submit:
                                        rank_reports[k][s]+=uncond
                                        if s=="V":
                                            tprob[k]+=actual/sum(latent)
                                        else:
                                            fprob[k]+=actual/sum(latent)
                                    if s=="H" and 0 in h:
                                        values["HDiscordant"]+=uncond
                            a,b=fprob
                            c,d_true=tprob
                            values["anyFalse"]+=p*(a+b-a*b)
                            values["bothFalse"]+=p*a*b
                            values["fdp"]+=p*(a+b-a*b-(a*d_true+b*c)/2)
                            values["distinctAudits"]+=p*(int(bool(h2[0]))+int(bool(h2[1])) if copies else 2)
    assert mass==1
    selected={s:sum(rank[s] for rank in rank_types) for s in types}
    for s in types:
        values["report"+s]=sum(rank[s] for rank in rank_reports)
        values["reportGiven"+s]=values["report"+s]/selected[s]
    values["withheldV"]=selected["V"]-values["reportV"]
    values["loss"]=false*(values["reportH"]+values["reportN"])+withheld*values["withheldV"]
    return values, selected,[{s:r[s]/t[s] for s in types} for r,t in zip(rank_reports,rank_types)]


if __name__=="__main__":
    assert data["contexts"]==27*9
    for scenario,laws in data["results"].items():
        for law_name,arms in laws.items():
            for policy,record in arms.items():
                measures,selected,ranks=summarize(scenario,law_name=="copy",policy)
                assert measures=={k:F(v) for k,v in record["outcomes"].items()}, (scenario,law_name,policy, measures)
                assert selected=={k:F(v) for k,v in record["selected"].items()}
                assert ranks==[{k:F(v) for k,v in r.items()} for r in record["rankReportGivenType"]]
                assert max(r["N"] for r in ranks) <= F(1,4)
                assert F(record["outcomes"]["distinctAudits"])<=2
            losses={k:F(v["outcomes"]["loss"]) for k,v in arms.items()}
            assert losses["oracle"] <= min(losses.values())
            if scenario=="nominal":
                assert losses["adaptive"] <= min(v for k,v in losses.items() if k!="oracle")
    # With symmetric decision loss in the separate exact greedy boundary fixture.
    p,a=F(4,5),F(3,4)
    risk=lambda n: sum(comb(n,k)*min(p*a**k*(1-a)**(n-k),(1-p)*(1-a)**k*a**(n-k))
                       for k in range(n+1))
    assert risk(0)==risk(1)==F(1,5)
    assert risk(0)-risk(2)==F(1,16)>F(1,100)
    print("Independent direct likelihood replay checked 243 contexts, all 28 cells, exact risk and selection bounds.")
