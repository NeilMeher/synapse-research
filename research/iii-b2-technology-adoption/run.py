"""Replay the exact III-B.2 costly-signal adoption and capital experiment."""
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from itertools import product
import importlib.util
import json
from math import prod
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCHIVE = HERE.parent/"evidence"/"iii-b2-technology-adoption-001"
FREEZE = "63e9e91fc63935bc6a35cb95ff0bb2fb2c9620cd"
MODES = ("funding","dealer")
PROFILES = ("00","01","10","11")


def load(path):
    spec = importlib.util.spec_from_file_location(path.parent.name,path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def pinned(path, revision):
    data = path.read_bytes().replace(b"\r\n",b"\n")
    name = path.relative_to(ROOT).as_posix()
    assert data==subprocess.check_output(["git","show",f"{revision}:{name}"],cwd=ROOT)
    return sha256(data).hexdigest()


@lru_cache
def signals(accuracy, n, law):
    tapes = {}
    for obs in product((-1,1),repeat=n):
        if law=="shared" and n and any(x!=obs[0] for x in obs):
            continue
        factors = obs[:1] if law=="shared" else obs
        masses = [prod((accuracy if t==s else 1-accuracy for s in factors),start=F(1))/2 for t in (-1,1)]
        if sum(masses):
            tapes[obs] = (sum(masses),(masses[1]-masses[0])/sum(masses))

    # Independent reference generates all conditional correctness outcomes first.
    reference = {}
    draws = 1 if n and law=="shared" else n
    for theta, flags in product((-1,1),product((False,True),repeat=draws)):
        p = prod((accuracy if correct else 1-accuracy for correct in flags),start=F(1))/2
        if p:
            labels = tuple(theta if x else -theta for x in flags)
            labels = labels*n if law=="shared" and n else labels
            old_mass, old_moment = reference.get(labels,(0,0))
            reference[labels] = (old_mass+p,old_moment+theta*p)
    assert tapes=={o:(mass,moment/mass) for o,(mass,moment) in reference.items()}
    assert sum(p for p,_ in tapes.values())==1
    assert sum(p*m for p,m in tapes.values())==0
    return tapes


def trade(k, cap_rate, a, r, eta, limit, mechanism, n=2):
    beta,upper = eta/k,min(limit,cap_rate*k/n)
    q = min(upper,max(F(0),a/(r+(n+1)*beta) if mechanism=="funding" else a/(2*r+n*beta)))
    Q = n*q
    price = (beta*Q if mechanism=="funding" else a-r*q) if q else F(0)
    if mechanism=="funding":
        # Exact best response given the other orders, with concavity for all unprobed deviations.
        def objective(x):
            return a*x-r*x*x/2-beta*x*(x+(n-1)*q)
        slope = a-r*q-beta*(n+1)*q
        assert (0<q<upper and slope==0 or q==0 and slope<=0 or q==upper and slope>=0)
        assert all(objective(x)<=objective(q) for x in (F(0),upper,q/2,(q+upper)/2))
    else:
        def profit(x):
            return n*(a-r*x)*x-beta*(n*x)**2/2
        curvature = (2*profit(F(1))-profit(F(2)))/2
        vertex = (profit(F(1))+curvature)/(2*curvature)
        probes = [F(0),upper]+([vertex] if 0<vertex<upper else [])
        assert max(probes,key=profit)==q and q==min(upper,max(F(0),(a-price)/r))
    funding = beta*Q**2/2
    dealer = price*Q-funding
    trader = a*q-r*q*q/2-price*q
    assert 0<=q<=upper and Q<=cap_rate*k
    return {"q":q,"quote":price,"dealer":dealer,"trader":trader,"funding":funding,"welfare":n*trader+dealer,
            "binding":Q==cap_rate*k}


class Study:
    def __init__(self,cfg):
        self.cfg = cfg
        self.r,self.eta,self.edge,self.loading,self.wealth,self.limit,self.rho = (
            F(cfg[x]) for x in ("risk","eta","edge","loading","wealth","personalLimit","rho"))

    @lru_cache
    def round(self,k,cap,accuracy,law,mechanism,n):
        totals = dict(trader=F(0),dealer=F(0),quote=F(0),quantity=F(0),q2=F(0),
                      welfare=F(0),binding=F(0),noTrade=F(0),posteriorVariance=F(0))
        events = []
        for tape,(p,m) in signals(accuracy,n,law).items():
            a = self.edge+self.loading*m
            result = trade(k,cap,a,self.r,self.eta,self.limit,mechanism)
            q, s, w = result["q"],result["quote"],self.wealth
            assert q+q+(6-2*q)==6 and 6-2*q>=0
            events.append({"tape":"".join("+" if x>0 else "-" for x in tape),
                           "probability":p,"posterior":m,"edge":a,**result})
            values = {**result,"quantity":2*q,"q2":q*q,"noTrade":int(q==0),"posteriorVariance":m*m}
            for key in totals:
                totals[key]+=p*values[key]
        # Symmetric public signals induce equal quantities; their covariance equals this variance.
        totals["quantityCovariance"] = totals["q2"]-(totals["quantity"]/2)**2
        assert totals["quantityCovariance"]>=0
        return totals,events

    @lru_cache
    def game(self,k,cap,p,law,mechanism,c):
        rounds = [self.round(k,cap,p,law,mechanism,n)[0] for n in range(3)]
        matrix = {}
        for profile in PROFILES:
            n = profile.count("1")
            for event in self.round(k,cap,p,law,mechanism,n)[1]:
                asset = event["q"]*event["quote"]
                balances = [self.wealth-asset-int(x)*c for x in profile]
                assert min(balances)>=0
                assert sum(balances)+event["dealer"]+event["funding"]+n*c==2*self.wealth
            matrix[profile]=[rounds[n]["trader"]-int(x)*c for x in profile]
        d0 = rounds[1]["trader"]-rounds[0]["trader"]-c
        d1 = rounds[2]["trader"]-rounds[1]["trader"]-c
        pure = []
        if d0<=0:
            pure.append("00")
        if d0>=0>=d1:
            pure.extend(["01","10"])
        if d1>=0:
            pure.append("11")
        assert pure
        oracle = []
        for profile,utilities in matrix.items():
            if all(utilities[i]>=matrix[profile[:i]+str(1-int(profile[i]))+profile[i+1:]][i] for i in range(2)):
                oracle.append(profile)
        assert oracle==pure
        interior = -d0/(d1-d0) if d0*d1<0 else None
        if interior is not None:
            assert 0<interior<1
            assert (1-interior)*(matrix["10"][0]-matrix["00"][0])+interior*(matrix["11"][0]-matrix["01"][0])==0
            assert (1-interior)*(matrix["01"][1]-matrix["00"][1])+interior*(matrix["11"][1]-matrix["10"][1])==0
        total = [x["welfare"]-n*c for n,x in enumerate(rounds)]
        chosen = min(pure,key=lambda a:(a.count("1"),a))
        best = max(total)
        return {"d0":d0,"d1":d1,"pure":pure,"interior":interior,"allMixed":d0==d1==0,
                "byCount":rounds,"matrix":matrix,"welfareByCount":total,
                "socialCounts":[n for n,x in enumerate(total) if x==best],
                "selected":chosen}

    def slope(self,k,cap,p,law,mode,n,side,B):
        result = self.rho
        _,events = self.round(k,cap,p,law,mode,n)
        beta = self.eta/k
        for row in events:
            a,q,s = row["edge"],row["q"],row["quote"]
            if not q:
                continue
            x,y = (self.r,3) if mode=="funding" else (2*self.r,2)
            uncapped = a*k/(x*k+y*self.eta)
            collateral = cap*k/2
            if self.limit<=min(collateral,uncapped):
                dq = F(0)
            elif collateral<uncapped or collateral==uncapped and side<0:
                dq = cap/2
            else:
                dq = a*y*self.eta/(x*k+y*self.eta)**2
            dquote = 2*beta*(dq-q/k) if mode=="funding" else -self.r*dq
            Q,dQ = 2*q,2*dq
            dprofit = dquote*Q+s*dQ-beta*Q*dQ+beta*Q**2/(2*k)
            result += row["probability"]*(dprofit-B*dquote)
        return result

    def dynamics(self):
        cfg = self.cfg["dynamics"]
        k0,cap,p,h = (F(cfg[x]) for x in ("anchor","cap","quality","sideProbe"))
        out = {}
        for mode,law,c,B in product(MODES,self.cfg["laws"],map(F,cfg["fees"]),map(F,cfg["legacy"])):
            def selected(k):
                return self.game(k,cap,p,law,mode,c)["selected"].count("1")
            n0 = selected(k0)
            base = self.round(k0,cap,p,law,mode,n0)[0]
            def step(k,n):
                row = self.round(k,cap,p,law,mode,n)[0]
                return k0+self.rho*(k-k0)+row["dealer"]-base["dealer"]-B*(row["quote"]-base["quote"])
            limits = {}
            for side,tag in ((-1,"below"),(1,"above")):
                n = selected(k0+side*h)
                assert n==selected(k0+side*h/2)
                limit = step(k0,n)
                derivative = self.slope(k0,cap,p,law,mode,n,side,B)
                exact_secant = (step(k0+side*h,n)-limit)/(side*h)
                assert abs(exact_secant-derivative)<F(1,500)
                limits[tag] = {"adopters":n,"limit":limit,"slope":derivative}
            paths = {}
            for delta in cfg["offsets"]:
                k = k0+F(delta)
                path = []
                for t in range(cfg["steps"]+1):
                    if k<=0:
                        path.append({"capital":k,"adopters":None,"insolvent":True})
                        break
                    n = selected(k)
                    path.append({"capital":k,"adopters":n})
                    if t<cfg["steps"]:
                        k = step(k,n)
                paths[delta]=path
            assert all(row["capital"]==k0 for row in paths["0"])
            out[f"{mode}|{law}|{c}|{B}"] = {"selectionAtAnchor":n0,"branches":limits,
                                              "jump":limits["above"]["limit"]-limits["below"]["limit"],"paths":paths}
        return out

    def verify_inherited(self):
        prior = load(HERE.parent/"iii-b2-dealer-quote"/"run.py")
        parameters = dict(eta="1",risk="1",alpha="1/3",personalLimit="3",cash="20")
        for k,a,mode in product(map(F,(2,3,4)),map(F,(0,1,3)),MODES):
            old = prior.outcome(parameters,k,a,"reference" if mode=="funding" else mode)
            new = trade(k,F(1,3),a,F(1),F(1),F(3),mode,n=1)
            assert (old["quantity"],old["quote"],old["dealerCash"])==(new["q"],new["quote"],new["dealer"])


def encode(obj):
    return (json.dumps(obj,sort_keys=True,indent=2,default=str)+"\n").encode()


def main():
    if sys.argv[1:] not in (["record"],["verify"]):
        raise SystemExit("Use record or verify")
    cfg=json.loads((HERE/"protocol.json").read_bytes())
    frozen={x:pinned(HERE/x,FREEZE) for x in ("protocol.json","protocol.md","worker-contract.md")}
    parent=HERE.parent/"iii-b2-dealer-quote"/"run.py"
    study=Study(cfg)
    study.verify_inherited()
    markets={}
    for k,cap,p,law,mode,c in product(map(F,cfg["capitals"]),map(F,cfg["caps"]),map(F,cfg["quality"]),
                                       cfg["laws"],MODES,map(F,cfg["fees"])):
        markets[f"{k}|{cap}|{p}|{law}|{mode}|{c}"]=study.game(k,cap,p,law,mode,c)
    dyn=study.dynamics()
    social=markets["3|1/3|3/4|independent|funding|1/16"]
    coordination=markets["3|1/3|3/4|independent|dealer|0"]
    switch=dyn["funding|independent|5/128|18"]
    one=dyn["funding|independent|1/16|36"]
    two=dyn["funding|independent|1/64|36"]
    assert social["pure"]==["01","10"] and social["socialCounts"]==[2]
    assert coordination["pure"]==["00","11"] and coordination["interior"]==F(8,11)
    assert (switch["branches"]["below"]["adopters"],switch["branches"]["above"]["adopters"])==(1,2)
    assert switch["jump"]==F(-35,32)
    assert one["branches"]["above"]["slope"]<1<two["branches"]["above"]["slope"]
    assert switch["paths"]["1/100"][1]["adopters"]==1
    assert all(row["pure"]==["00"] for key,row in markets.items() if key.endswith("|10"))
    assert all(row["byCount"][1]==row["byCount"][2] for key,row in markets.items() if "|shared|" in key)
    summary={"cases":len(markets),"unilateralAdoptionChecks":len(markets)*8,"paths":3*len(dyn),
             "privateSecondGainAtZeroFee":social["d1"]+F(1,16),"socialPreferredAdopters":2,
             "dealerCoordinationMix":coordination["interior"],"discreteSwitchJump":switch["jump"],
             "pathsStoppingAtNonpositiveCapital":sum(last[-1].get("insolvent",False)
                   for row in dyn.values() for last in row["paths"].values()),
             "oneAdopterUpperMultiplier":one["branches"]["above"]["slope"],
             "twoAdopterUpperMultiplier":two["branches"]["above"]["slope"]}
    actual=encode({"summary":summary,"markets":markets,"dynamics":dyn})
    manifest=encode({"id":cfg["id"],"evidenceClass":"C exact synthetic scenario",
        "freeze":{"revision":FREEZE,"sha256":frozen},"inherited":{"revision":cfg["parent"],
            "sha256":{parent.relative_to(ROOT).as_posix():pinned(parent,cfg["parent"])}},
        "sourceSha256":sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest(),
        "outputs":{"results.json":{"bytes":len(actual),"sha256":sha256(actual).hexdigest()}}})
    if sys.argv[1]=="record":
        ARCHIVE.mkdir()
        (ARCHIVE/"results.json").write_bytes(actual)
        (ARCHIVE/"manifest.json").write_bytes(manifest)
    else:
        assert (ARCHIVE/"results.json").read_bytes()==actual and (ARCHIVE/"manifest.json").read_bytes()==manifest
    print(json.dumps({"summary":summary,"sha256":sha256(actual).hexdigest()},default=str))


if __name__=="__main__":
    main()
