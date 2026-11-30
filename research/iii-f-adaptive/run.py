"""Enumerate adaptive claim discovery, fresh validation, and two audit slots exactly."""
from collections import defaultdict
from fractions import Fraction as Q
from functools import cache
from hashlib import sha256
from itertools import product
from math import comb
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CFG = json.loads((HERE/"protocol.json").read_bytes())
ARCHIVE = ROOT/"research/evidence"/CFG["id"]
FREEZE = "7dc03eaf83505e4101beb947d86a2873df66127b"
TYPES = CFG["types"]
PRIOR = {k:tuple(map(Q,v)) for k,v in CFG["candidates"].items()}
DISC, ROUTINE, SENT, BLIND = [tuple(map(Q,CFG[key])) for key in ("discovery","routine","sentinel","blindSentinel")]
CF, CW = CFG["cost"]["falseReport"], CFG["cost"]["withholdTrue"]
A = CFG["amount"]
ZERO = Q(0)
HALF = Q(1,2)


def weight(p,n,k):
    return p**k*(1-p)**(n-k)


def norm(weights):
    z = sum(weights)
    return z, tuple(w/z for w in weights) if z else None


def condition(post, rates, n, k):
    return norm(tuple(a*weight(b,n,k) for a,b in zip(post,rates)))


def contexts():
    for ds in product(range(A["discoveryPerCandidate"]+1),repeat=len(PRIOR)):
        prior, mass = {}, Q(1)
        for (key, p), c in zip(PRIOR.items(),ds):
            z, prior[key] = condition(p,DISC,A["discoveryPerCandidate"],c)
            mass *= z*comb(A["discoveryPerCandidate"],c)
        selected = sorted(PRIOR,key=lambda k:(-ds[list(PRIOR).index(k)],k))[:A["selected"]]
        for scores in product(range(A["routinePerSelected"]+1),repeat=len(selected)):
            state, probability = [],mass
            for k,c in zip(selected,scores):
                z, posterior = condition(prior[k],ROUTINE,A["routinePerSelected"],c)
                probability *= z*comb(A["routinePerSelected"],c)
                state.append(posterior)
            yield tuple(state), tuple(c==A["routinePerSelected"] for c in scores), probability


def audit(past, posterior, law, rates):
    if law=="copy" and past:
        return ((past[0],Q(1),posterior),)
    return tuple((bit,*condition(posterior,rates,1,bit)) for bit in (0,1))


def action_loss(post, eligible):
    return min(CF*(1-post[0]),CW*post[0]) if eligible else CW*post[0]


def replace(pair, index, value):
    return (value,pair[1]) if index==0 else (pair[0],value)


@cache
def optimal(state, history, eligible, law, remaining):
    if not remaining:
        return sum(action_loss(p,e) for p,e in zip(state,eligible)), None
    options = []
    for i in (0,1):
        val = sum(
            z*optimal(replace(state,i,p),replace(history,i,history[i]+(bit,)),
                      eligible,law,remaining-1)[0]
            for bit,z,p in audit(history[i],state[i],law,SENT))
        options.append((val,i))
    return min(options)


def choice(policy, state, history, eligible, law, remaining):
    if policy=="random":
        return ((0,HALF),(1,HALF))
    if policy in ("uniform","oracle"):
        where = A["auditSlots"]-remaining
    elif policy=="discovery":
        where = 0
    elif policy=="risk":
        where = max((i for i in (0,1) if eligible[i]), key=lambda i:(state[i][1],-i), default=0)
    else:
        where = optimal(state,history,eligible,law,1 if policy=="greedy" else remaining)[1]
    return ((where,Q(1)),)


def paths(nominal, actual, history, eligible, law, rates, policy, remaining):
    if not remaining:
        yield actual,nominal,history,Q(1)
        return
    for i,w in choice(policy,nominal,history,eligible,law,remaining):
        model = {bit:p for bit,_,p in audit(history[i],nominal[i],law,SENT)}
        for bit,z,p in audit(history[i],actual[i],law,rates):
            for act,nom,used,weight in paths(replace(nominal,i,model[bit]),replace(actual,i,p),
                                           replace(history,i,history[i]+(bit,)),eligible,
                                           law,rates,policy,remaining-1):
                yield act,nom,used,w*z*weight


def add(outputs, actual, nominal, history, eligible, law, policy, mass):
    selected, reports, ranks = outputs
    true = [0,0]
    for i in (0,1):
        report = eligible[i] and CF*(1-nominal[i][0])<=CW*nominal[i][0]
        for j,t in enumerate(TYPES):
            z = mass*actual[i][j]
            if policy=="oracle":
                report = eligible[i] and j==0
            selected[t] += z
            ranks[i]["selected"+t] += z
            if report:
                reports["report"+t] += z
                ranks[i]["report"+t] += z
            if t=="H" and 0 in history[i]:
                reports["HDiscordant"] += z
        true[i] = eligible[i] and (policy=="oracle" or CF*(1-nominal[i][0])<=CW*nominal[i][0])
    for i,j in product(range(3),repeat=2):
        z = mass*actual[0][i]*actual[1][j]
        uses = [true[0],true[1]] if policy!="oracle" else [eligible[0] and i==0,eligible[1] and j==0]
        n = sum(uses)
        false = int(uses[0] and i!=0)+int(uses[1] and j!=0)
        if false:
            reports["anyFalse"] += z
            reports["fdp"] += z*Q(false,n)
        if false==2:
            reports["bothFalse"] += z
    reports["distinctAudits"] += mass*sum((int(bool(h)) if law=="copy" else len(h)) for h in history)


def trial():
    context = list(contexts())
    assert sum(w for _,_,w in context)==1
    result = {}
    for scenario,law in product(CFG["scenarios"],CFG["laws"]):
        rates = SENT if scenario=="nominal" else BLIND
        arms = result.setdefault(scenario,{})
        cells = arms.setdefault(law,{})
        for policy in CFG["policies"]:
            selected,reports,ranks = defaultdict(Q),defaultdict(Q),[defaultdict(Q),defaultdict(Q)]
            for state,eligible,m in context:
                mass = Q(0)
                for actual,nominal,history,w in paths(state,state,((),()),eligible,law,rates,policy,A["auditSlots"]):
                    assert sum(map(len,history))==A["auditSlots"]
                    mass += w
                    add((selected,reports,ranks),actual,nominal,history,eligible,law,policy,m*w)
                assert mass==1
            assert sum(selected.values())==A["selected"]
            expected = dict(reports)
            for name in ("anyFalse","fdp","bothFalse","HDiscordant","reportV","reportH","reportN"):
                expected[name] = reports[name]
            expected["withheldV"] = selected["V"]-reports["reportV"]
            expected["loss"] = CF*(reports["reportH"]+reports["reportN"])+CW*expected["withheldV"]
            for tag in TYPES:
                expected["reportGiven"+tag] = reports["report"+tag]/selected[tag]
            cells[policy] = {"outcomes":expected,"selected":dict(selected),
                             "rankReportGivenType":[{t:r["report"+t]/r["selected"+t] for t in TYPES} for r in ranks]}
    assert A["discoveryPerCandidate"]*len(PRIOR)+A["routinePerSelected"]*A["selected"]+A["auditSlots"]==A["totalSlots"]
    return {"id":CFG["id"],"contexts":len(context),"results":result}


def encoded(value):
    return (json.dumps(value,indent=2,sort_keys=True,default=str)+"\n").encode("utf-8")


def sha(data):
    return sha256(data).hexdigest()


if __name__=="__main__":
    args=sys.argv[1:] or ["verify"]
    if args not in (["verify"],["record"]):
        raise SystemExit("Use record once or verify.")
    raw=encoded(trial())
    manifest=encoded({"id":CFG["id"],"evidenceClass":"A exact finite mathematics",
        "freeze":{"revision":FREEZE,"sha256":{n:sha((HERE/n).read_bytes()) for n in ("protocol.md","protocol.json","worker-contract.md")}},
        "sourceSha256":{n:sha((HERE/n).read_bytes()) for n in ("run.py","reference.py")},
        "outputs":{"results.json":{"sha256":sha(raw),"bytes":len(raw)}}})
    if args==["record"]:
        ARCHIVE.mkdir(exist_ok=False,parents=True)
        for name,data in (("results.json",raw),("manifest.json",manifest)):
            with (ARCHIVE/name).open("xb") as stream:
                stream.write(data)
    else:
        assert raw==(ARCHIVE/"results.json").read_bytes()
        assert manifest==(ARCHIVE/"manifest.json").read_bytes()
    print("Exact adaptive verification",sha(raw))
