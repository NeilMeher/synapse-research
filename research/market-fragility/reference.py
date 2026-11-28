"""Recompute all market lots from an independent price-and-account implementation."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from math import ceil,comb,floor,isclose,prod,sqrt
from pathlib import Path
import argparse
import json
import re
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
source=HERE/"protocol.json"
cfg=json.loads(source.read_bytes())
archive=HERE.parent/"evidence"/cfg["id"]


def draws(s):
    mask=(1<<32)-1
    while True:
        s=(s+0x6d2b79f5)&mask
        x=((s^(s>>15))*(s|1))&mask
        y=x^((x+((x^(x>>7))*(x|61)&mask))&mask)
        yield (y^(y>>14))/(mask+1)


def world(rng):
    frames=[]
    for _ in range(cfg["rounds"]):
        u=[next(rng) for _ in range(cfg["participants"]+4)]
        frames.append((int(u[0]<.5),u[1],u[2],u[3:-1],int(u[-1]*cfg["participants"])))
    return frames


def signals(t,q,mode,selector,common,u):
    rho=cfg["correlation"]
    if mode=="adoption":
        return [int(common<q)]*len(u)
    if mode in ("independent","shared"):
        values=[common]*len(u) if mode=="shared" and selector<rho else u
        return [int(x<q) for x in values]
    hits=[]
    for k,x in enumerate(u):
        p=q if not k else (q*(1-rho)+rho*sum(hits))/(1-rho+rho*k)
        hits.append(int(x<p))
    return hits


def account_frame(c):
    investors=[f"trader-{i}" for i in range(cfg["participants"])]
    active=c["study"]=="signals"
    weights=cfg["weights"][c["sizing"]] if active else (
        [F(c["share"],c["count"])]*c["count"]+[F(16-c["share"],len(investors)-c["count"])]*(len(investors)-c["count"]))
    p,q=cfg["budgetPerUnitCash"],cfg["budgetPerUnitAssets"]
    starts=[[floor(p*x),floor(q*x)] for x in weights[:-1]]
    starts.append([16*p-sum(x[0] for x in starts),16*q-sum(x[1] for x in starts)])
    book=dict(zip(investors,starts,strict=True))
    book.update({"maker":[cfg["initialMakerCash"],c["depth"]],"reserve":[0,cfg["maxDepth"]-c["depth"]],"fees":[0,0]})
    return investors,weights,book


def process(frames,arm):
    investors,w,initial=account_frame(arm)
    book={key:units.copy() for key,units in initial.items()}
    start_asset=book["maker"][1]
    possible=tuple(map(sum,zip(*book.values())))
    cfgs=cfg
    peg,spread,f,amp=(cfgs[k] for k in ("anchor","halfSpread","fee","shock"))
    gross=fills=inventory=cash=score_count=0
    implementation=loss=0
    midpoints=[]
    deviations=[]
    weighted=[]
    history=[]
    states=[]
    forecasts=[cfg["reliability"]]*len(investors)
    category=arm["study"]
    is_portfolio=category=="adoption"
    def midpoint():
        return max(spread+f+1,peg+arm["impact"]*(start_asset-book["maker"][1]))
    for t,(state,selector,common,private,rotate) in enumerate(frames):
        trust=arm.get("trust","fixed")
        if trust=="adaptive" and t>=cfg["trustDelay"]:
            # Sum the finite EWMA directly, using only outcomes already available.
            a=cfg["trustAlpha"]
            usable=history[:t-cfg["trustDelay"]+1]
            for i in range(len(investors)):
                forecasts[i]=cfg["reliability"]*(1-a)**len(usable)+sum(a*(1-a)**j*x[i] for j,x in enumerate(reversed(usable)))
        q=cfg["weakReliability"] if arm.get("stress") and 2<=t<4 else cfg["reliability"]
        correct=signals(t,q,"adoption" if is_portfolio else arm["law"],selector,common,private)
        history.append(correct)
        sequence=list(range(arm["count"])) if is_portfolio else [(rotate+j)%len(investors) for j in range(len(investors))]
        signed=0
        records=[]
        for i in sequence:
            direction=int(state==correct[i])
            p=forecasts[i]
            if trust=="distorted":
                p=p*p/(p*p+(1-p)*(1-p))
            fair=peg+amp*(2*direction-1)*(2*p-1)
            if is_portfolio:
                size=arm["share"]//arm["count"]
                limit=500 if direction else 1
            else:
                size=w[i]
                limit=floor(fair) if direction else ceil(fair)
            a=investors[i]
            buyer,seller=(a,"maker") if direction else ("maker",a)
            paid=[]
            reason=None
            for _ in range(size):
                price=midpoint()+spread*(2*direction-1)
                if (direction and price>limit) or (not direction and price<limit):
                    reason="limit"
                    break
                if book[seller][1]==0:
                    reason="inventory"
                    break
                cost=price+direction*f
                if book[buyer][0]<cost:
                    reason="cash"
                    break
                book[buyer][0]-=cost
                book[buyer][1]+=1
                book[seller][0]+=cost-f
                book[seller][1]-=1
                book["fees"][0]+=f
                assert tuple(map(sum,zip(*book.values())))==possible
                assert min(x for account in book.values() for x in account)>=0
                paid.append(price)
            gross+=size
            fills+=len(paid)
            signed+=size*(2*direction-1)
            implementation+=sum((z-peg)*(2*direction-1)+f for z in paid)
            loss+=(p-correct[i])**2
            score_count+=1
            cash+=int(reason=="cash")
            inventory+=int(reason=="inventory")
            records.append([i,direction,size,limit,paid,reason])
        end=midpoint()
        midpoints.append(end)
        deviations.append(abs(end-(peg+amp*(2*state-1))))
        weighted.append(signed)
        states.append({"truth":state,"midpoint":end,"remainingAsk":book["maker"][1],"orders":records})
    terminal=peg+amp*(2*frames[-1][0]-1)
    pnl={a:(book[a][0]-v[0])+(book[a][1]-v[1])*terminal for a,v in initial.items()}
    assert sum(pnl.values())==0
    adopter=None
    if is_portfolio:
        active=investors[:arm["count"]]
        capital=sum(initial[a][0]+peg*initial[a][1] for a in active)
        adopter=F(10000*sum(pnl[a] for a in active),capital)
    n=len(frames)
    measure={"closingError":F(sum(deviations),n),"tail":int(max(deviations)>=cfg["tailTicks"]),
     "maxGap":max(deviations),"squaredChange":F(sum((x-y)**2 for x,y in zip(midpoints,[peg,*midpoints])),n),
     "intendedSquaredFlow":F(sum(x*x for x in weighted),n),"unfilledShare":F(gross-fills,gross),"filled":fills,
     "blockedInventory":inventory,"blockedCash":cash,"minAsk":min(s["remainingAsk"] for s in states),
     "shortfall":F(implementation,fills) if fills else None,"brier":loss/score_count,"adopterBps":adopter}
    return {"trace":states,"ledger":book,"totals":{"cash":possible[0],"assets":possible[1]},"profits":pnl,"measure":measure}


def measure_close(x,y):
    if y is None: assert x is None
    else: assert isclose(x,float(y),abs_tol=cfg["tolerance"],rel_tol=0),(x,y)


def mathematical_fixtures():
    q,r=F(str(cfg["reliability"])),F(str(cfg["correlation"]))
    count=cfg["participants"]
    concentration=q*(1/r-1)
    rest=(1-q)*(1/r-1)
    rising=lambda a,k: prod(a+i for i in range(k))
    masses={}
    for law in ("independent","shared","beta"):
        result=[]
        for k in range(count+1):
            ind=comb(count,k)*q**k*(1-q)**(count-k)
            mixture=(1-r)*ind+r*((1-q) if k==0 else q if k==count else 0)
            beta=comb(count,k)*rising(concentration,k)*rising(rest,count-k)/rising(concentration+rest,count)
            result.append({"shared":mixture,"beta":beta,"independent":ind}[law])
        assert sum(result)==1 and all(x>=0 for x in result)
        assert sum(k*p for k,p in enumerate(result))==count*q
        v=sum(p*(k-count*q)**2 for k,p in enumerate(result))
        pair=F() if law=="independent" else r
        assert v==count*q*(1-q)*(1+(count-1)*pair)
        masses[law]={"allWrong":str(result[0]),"correctCountVariance":str(v)}
    # A fixed aggregate signed order can be partitioned without changing a lot-perfect curve.
    script="""import {initializeMarket,submitOrder,quote,reconcile} from './engine/market.mjs';
const check=(parts,impact)=>{
 const start=[{id:'maker',cash:7000,assets:8},...parts.map((_,i)=>({id:'trader-'+i,cash:1000,assets:0}))];
 const m=initializeMarket(start,{anchor:100,halfSpread:1,impact,fee:1});
 const prices=parts.flatMap((quantity,i)=>submitOrder(m,{actor:'trader-'+i,side:'buy',limit:120,quantity}).fills.map(f=>f.price));
 reconcile(m);
 return [quote(m).midpoint,prices];
};
console.log(JSON.stringify([check([2,2],2),check([1,1,1,1],2),check([2,2],0)]));
"""
    check=json.loads(subprocess.check_output(["node","--input-type=module","-e",script],cwd=ROOT))
    assert check==[[108,[101,103,105,107]],[108,[101,103,105,107]],[100,[101,101,101,101]]]
    return masses


def fingerprint(path):
    b=path.read_bytes()
    return {"bytes":len(b),"sha256":sha256(b).hexdigest()}


def verify():
    manifest=json.loads((archive/"manifest.json").read_bytes())
    assert manifest["protocol"]==fingerprint(source) and re.fullmatch("[a-f0-9]{40}",manifest["protocolCommit"])
    for key,expected in manifest["outputs"].items():
        assert expected==fingerprint(archive/key)
    summary=json.loads((archive/"summary.json").read_bytes())
    archived_first=json.loads((archive/"first-replays.json").read_bytes())
    reg=cfg["regimes"]
    rng=draws(cfg["seed"])
    all_metrics=[]
    with (archive/"episodes.ndjson").open() as fp:
        for i in range(cfg["trials"]):
            row=json.loads(next(fp))
            assert row["index"]==i
            evidence=world(rng)
            measurements={}
            for arm in reg:
                key=arm["id"]
                checked=process(evidence,arm)
                received=row["arms"][key]
                assert (received["ledger"],received["profits"])==(checked["ledger"],checked["profits"]),(i,key)
                if i==0:
                    assert archived_first[key]["trace"]==checked["trace"] and archived_first[key]["totals"]==checked["totals"],key
                for field,value in checked["measure"].items():
                    measure_close(received["measure"][field],value)
                measurements[key]=checked["measure"]
            all_metrics.append(measurements)
        assert not fp.read(1)
    for key,measures in summary["arms"].items():
        for m,v in measures.items():
            x=[r[key][m] for r in all_metrics if r[key][m] is not None]
            measure_close(v,sum(x)/len(x) if x else None)
    for contrast in cfg["contrasts"]:
        key=contrast["metric"]
        differences=[sum(r[a][key]*b for a,b in contrast["coefficients"].items()) for r in all_metrics]
        mu=sum(differences)/len(differences)
        se=sqrt(sum((x-mu)**2 for x in differences)/(len(differences)*(len(differences)-1)))
        value=summary["contrasts"][contrast["id"]]
        for a,b in zip([value["estimate"],value["se"],*value["interval95"]],
            [mu,se,float(mu)-cfg["critical"]*se,float(mu)+cfg["critical"]*se],strict=True):
            measure_close(a,b)
    print(f"Verified {len(all_metrics)} matched episodes, {len(reg)} arms, all bounded lot settlements and {len(cfg['contrasts'])} contrasts.")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--fixtures",action="store_true")
    args=p.parse_args()
    print(json.dumps(mathematical_fixtures()))
    if not args.fixtures:
        verify()
