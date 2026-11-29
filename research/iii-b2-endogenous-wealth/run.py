"""Exact two-date wealth, acquisition and collateral tree."""
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from itertools import product
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

from market import choose,mean,signals,spot


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCHIVE = HERE.parent/"evidence"/"iii-b2-endogenous-wealth-001"
FREEZE = "82b952bd7213d4ffae9c695881dba35aa9d17d2e"
PRIOR = HERE.parent/"iii-b2-strategic-call"/"reference.py"
spec = importlib.util.spec_from_file_location("old_active_sets",PRIOR)
reference = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reference)


def pin(path, revision):
    rel = path.relative_to(ROOT).as_posix()
    data = path.read_bytes().replace(b"\r\n",b"\n")
    assert data==subprocess.check_output(["git","show",f"{revision}:{rel}"],cwd=ROOT)
    return sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2,default=str)+"\n").encode()


def cash_total(wealth,k,reserve):
    return sum(wealth)+k+reserve


def gap(wealth):
    return abs(wealth[0]-wealth[1])/sum(wealth) if sum(wealth) else F(0)


def lower_tail(values,h=F(1,8)):
    left,total = h,F(0)
    for x,p in sorted(values):
        mass = min(p,left)
        total += x*mass
        left -= mass
        if not left:
            return total/h
    raise AssertionError("Not enough probability mass")


class Study:
    def __init__(self,cfg,quality,fee,cap,law,mode,legacy,reset):
        self.cfg,self.quality,self.fee,self.cap,self.law,self.mode,self.legacy,self.reset = (
            cfg,quality,fee,cap,law,mode,legacy,reset)
        self.eta,self.r,self.margin,self.edge,self.loading,self.limit,self.stay = (
            F(cfg[x]) for x in ("eta","risk","wealthMargin","edge","loading","personalLimit","stay"))
        self.deviations = 0
        self.tape_branches = 0

    @lru_cache
    def branches(self,state,prior,profile):
        W,K,R,I,previous = state
        fees = tuple(int(a)*self.fee for a in profile)
        assert all(f<=w for f,w in zip(fees,W,strict=True))
        budgets = tuple(w-f for w,f in zip(W,fees,strict=True))
        quality = tuple(p for a,p in zip(profile,self.quality,strict=True) if a=="1")
        law = signals(prior,quality,self.law)
        cap = min(I,max(F(0),self.cap*K))
        bounds = tuple(min(self.limit,cap/2,w/self.margin) for w in budgets)
        quotes,events = {},[]
        for tape,mass in sorted(law.items()):
            m = mean(mass)
            a = self.edge+self.loading*m
            if K<=0:
                q,s = (F(0),F(0)),F(0)
                cost=F(0)
            else:
                beta = self.eta/K
                q,s = spot(a,self.r,bounds,beta,self.mode)
                if self.mode=="funding":
                    assert q==reference.exact_active_sets((a,a),(self.r,self.r),bounds,beta,True)
                if self.mode=="dealer" and sum(q)>0:
                    assert q==tuple(min(c,max(F(0),(a-s)/self.r)) for c in bounds)
                cost = beta*sum(q)**2/2
            assert sum(q)<=cap and all(x<=bound for x,bound in zip(q,bounds,strict=True))
            charge = tuple(s*x for x in q)
            risk = tuple(self.r*x*x/2 for x in q)
            mark = self.legacy*(s-previous)
            new_k = K+sum(charge)-cost-mark
            quote_mass = quotes.setdefault(s,[F(0),F(0)])
            for index,theta in enumerate((-1,1)):
                weight = mass[index]
                quote_mass[index] += weight
                if not weight:
                    continue
                payoff = self.edge+self.loading*theta
                closing = tuple(w-f-c+payoff*x for w,f,c,x in zip(W,fees,charge,q,strict=True))
                inc = tuple(b-a-r for a,b,r in zip(W,closing,risk,strict=True))
                payment = payoff*sum(q)
                reserve = R+sum(fees)+cost+mark-payment
                assert min(*closing,reserve,I-sum(q))>=0
                assert cash_total(closing,new_k,reserve)==cash_total(W,K,R)
                # A common quote/payoff and common capped demand preserve post-fee cash rank.
                difference = budgets[0]-budgets[1]
                deltaq = q[0]-q[1]
                assert difference*deltaq>=0 and abs(deltaq)<=abs(difference)/self.margin
                assert difference*(closing[0]-closing[1])>=0
                if difference==0:
                    assert closing[0]==closing[1]
                welfare = payment-sum(risk)-cost-sum(fees)
                assert welfare==sum(inc)+sum(charge)-cost
                events.append({"theta":theta,"weight":weight,"tape":"".join("+" if x>0 else "-" for x in tape),
                    "mean":m,"q":q,"quote":s,"fees":fees,"charges":charge,"funding":cost,"mark":mark,
                    "payoff":payment,"rights":bounds,"aggregateCap":cap,"utility":inc,"welfare":welfare,
                    "state":(closing,new_k,reserve,I-sum(q),s),"correctSignals":sum(x==theta for x in tape)})
        assert sum(row["weight"] for row in events)==1
        full = sum(x["weight"]*(x["theta"]-x["mean"])**2 for x in events)
        price = sum(x["weight"]*(x["theta"]-mean(quotes[x["quote"]]))**2 for x in events)
        assert price-full==sum(x["weight"]*(x["mean"]-mean(quotes[x["quote"]]))**2 for x in events)
        for x in events:
            x["quoteMean"] = mean(quotes[x["quote"]])
        self.tape_branches += len(events)
        return events

    def available(self,state):
        return tuple(w>=self.fee for w in state[0])

    def profiles(self,state):
        choices=[("0","1") if a else ("0",) for a in self.available(state)]
        return ("".join(a) for a in product(*choices))

    def select(self,matrix):
        self.deviations += sum(1 for a in matrix for i in range(2)
                              if a[:i]+str(1-int(a[i]))+a[i+1:] in matrix)
        return choose(matrix)

    @lru_cache
    def final_game(self,state,prior):
        matrix = {}
        for profile in self.profiles(state):
            branches = self.branches(state,prior,profile)
            matrix[profile] = tuple(sum(x["weight"]*x["utility"][i] for x in branches) for i in range(2))
        pure,selection = self.select(matrix)
        value = tuple(sum(p*matrix[a][i] for a,p in selection.items()) for i in range(2))
        return matrix,pure,selection,value

    def second_state(self,state,opening):
        if not self.reset:
            return state
        W,K,R,I,s = state
        reset_reserve = R+sum(W)+K-sum(opening[0])-opening[1]
        assert reset_reserve>=0
        assert cash_total(opening[0],opening[1],reset_reserve)==cash_total(W,K,R)
        return (opening[0],opening[1],reset_reserve,I,s)

    def run(self,opening):
        matrix,schedule = {},{}
        for profile in self.profiles(opening):
            entries = []
            for row in self.branches(opening,F(1,2),profile):
                next_state = self.second_state(row["state"],opening)
                prior = self.stay if row["theta"]==1 else 1-self.stay
                continuation = self.final_game(next_state,prior)
                entries.append((row,next_state,prior,continuation))
            matrix[profile] = tuple(sum(x["weight"]*(x["utility"][i]+c[-1][i]) for x,_,_,c in entries)
                                    for i in range(2))
            schedule[profile] = entries
        pure,selection = self.select(matrix)
        keys=("welfare","firstAdopters","secondAdopters","entry","withdrawal","firstLots","secondLots",
              "secondAffordable","lostAccess","earnedAccess","rankReversal","reinforcement","compression",
              "firstSquareLoss","secondSquareLoss","quoteSquareLoss","terminalGap","belowOpeningWallet",
              "capitalBelowOpening","paidFees","correctSignals","signalsPurchased")
        metrics = {key:F(0) for key in keys}
        terminal,detail=[],[]
        initial_access = self.available(opening)
        d0=opening[0][0]-opening[0][1]
        for a,pa in selection.items():
            for first,s2,prior,(matrix2,pure2,policy2,_) in schedule[a]:
                p1 = pa*first["weight"]
                first_w = first["state"][0]
                d1 = first_w[0]-first_w[1]
                t_access = self.available(s2)
                row = {"firstProfile":a,"weight":p1,"first":first,"secondState":s2,"priorPlus":prior,
                       "secondMatrix":matrix2,"secondPure":pure2,"secondSelection":policy2,"outcomes":[]}
                for b,pb in policy2.items():
                    for last in self.branches(s2,prior,b):
                        p = p1*pb*last["weight"]
                        final_w,final_k = last["state"][:2]
                        realised_cash = sum(final_w)-sum(s2[0])+sum(first_w)-sum(opening[0])
                        terminal.append((realised_cash,p))
                        values = dict(welfare=first["welfare"]+last["welfare"],firstAdopters=a.count("1"),
                            secondAdopters=b.count("1"),entry=sum(x=="0" and y=="1" for x,y in zip(a,b,strict=True)),
                            withdrawal=sum(x=="1" and y=="0" for x,y in zip(a,b,strict=True)),
                            firstLots=sum(first["q"]),secondLots=sum(last["q"]),secondAffordable=sum(t_access),
                            lostAccess=sum(x and not y for x,y in zip(initial_access,t_access,strict=True)),
                            earnedAccess=sum(not x and y for x,y in zip(initial_access,t_access,strict=True)),
                            rankReversal=int(d0*d1<0),reinforcement=int(abs(d1)>abs(d0)),compression=int(abs(d1)<abs(d0)),
                            firstSquareLoss=(first["theta"]-first["mean"])**2,secondSquareLoss=(last["theta"]-last["mean"])**2,
                            quoteSquareLoss=(last["theta"]-last["quoteMean"])**2,terminalGap=gap(final_w),
                            belowOpeningWallet=int(any((f-s)+(x-o)<0 for f,s,x,o in zip(final_w,s2[0],first_w,opening[0],strict=True))),
                            capitalBelowOpening=int(final_k<opening[1]),paidFees=sum(first["fees"]+last["fees"]),
                            correctSignals=first["correctSignals"]+last["correctSignals"],
                            signalsPurchased=a.count("1")+b.count("1"))
                        for key in keys:
                            metrics[key]+=p*values[key]
                        row["outcomes"].append({"profile":b,"conditionalWeight":pb*last["weight"],**last})
                detail.append(row)
        assert sum(p for _,p in terminal)==1
        metrics["lowerEighthCashChange"] = lower_tail(terminal)
        metrics["individualAcquiredAccuracy"] = (
            metrics["correctSignals"]/metrics["signalsPurchased"] if metrics["signalsPurchased"] else None)
        return {"matrix":matrix,"pure":pure,"selection":selection,"metrics":metrics,
                "deviationChecks":self.deviations,"conditionalSettlementBranches":self.tape_branches,"paths":detail}


def main():
    if sys.argv[1:] not in (["record"],["verify"]):
        raise SystemExit("Use record or verify")
    cfg=json.loads((HERE/"protocol.json").read_bytes())
    modes,laws,caps,fees=cfg["mechanisms"],cfg["laws"],list(map(F,cfg["caps"])),list(map(F,cfg["fees"]))
    frozen={p:pin(HERE/p,FREEZE) for p in ("protocol.json","protocol.md","worker-contract.md")}
    inherited={PRIOR.relative_to(ROOT).as_posix():pin(PRIOR,cfg["parent"])}
    cases = {}
    def add(name,fee,cap,law,mode,legacy,reset):
        row=cfg["types"][name]
        initial = (tuple(map(F,row["wealth"])),*(F(cfg[p]) for p in ("initialDealer","initialReserve","initialInventory","initialMark")))
        assert sum(initial[0])==6
        study=Study(cfg,tuple(map(F,row["quality"])),fee,cap,law,mode,legacy,reset)
        key=f"{name}|{fee}|{cap}|{law}|{mode}|{legacy}|{int(reset)}"
        assert key not in cases
        cases[key]=study.run(initial)
    for name,fee,cap,law,mode in product(cfg["types"],fees,caps,laws,modes):
        add(name,fee,cap,law,mode,F(0),False)
    c=cfg["controls"]
    for name,fee,mode in product(c["types"],map(F,c["fees"]),modes):
        add(name,fee,F(c["cap"]),c["law"],mode,F(0),True)
        add(name,fee,F(c["cap"]),c["law"],mode,F(c["legacy"]),False)
    assert all(not x["metrics"]["firstAdopters"] and not x["metrics"]["secondAdopters"]
               for key,x in cases.items() if key.split("|")[1]=="8")
    assert all(x["metrics"]["quoteSquareLoss"]>=x["metrics"]["secondSquareLoss"] for x in cases.values())
    assert all(x["metrics"]["rankReversal"]==0 for key,x in cases.items() if key.split("|")[1]=="0")
    summary={"cases":len(cases),"deviationChecks":sum(x["deviationChecks"] for x in cases.values()),
             "conditionalSettlementBranches":sum(x["conditionalSettlementBranches"] for x in cases.values()),
             "casesWithAccessGains":sum(x["metrics"]["earnedAccess"]>0 for x in cases.values()),
             "casesWithAccessLoss":sum(x["metrics"]["lostAccess"]>0 for x in cases.values()),
             "casesWithRankReversal":sum(x["metrics"]["rankReversal"]>0 for x in cases.values()),
             "casesWithReinforcementAndCompression":sum(x["metrics"]["reinforcement"]>0 and x["metrics"]["compression"]>0
                                                        for x in cases.values()),
             "mixedFirstCases":sum(not x["pure"] for x in cases.values())}
    result=encode({"summary":summary,"cases":cases})
    manifest=encode({"id":cfg["id"],"evidenceClass":"C exact synthetic scenario",
      "freeze":{"revision":FREEZE,"sha256":frozen},"inherited":{"revision":cfg["parent"],"sha256":inherited},
      "sourceSha256":{n:sha256((HERE/n).read_bytes().replace(b"\r\n",b"\n")).hexdigest() for n in ("market.py","run.py")},
      "outputs":{"results.json":{"bytes":len(result),"sha256":sha256(result).hexdigest()}}})
    if sys.argv[1]=="record":
        ARCHIVE.mkdir()
        (ARCHIVE/"results.json").write_bytes(result)
        (ARCHIVE/"manifest.json").write_bytes(manifest)
    else:
        assert (ARCHIVE/"results.json").read_bytes()==result and (ARCHIVE/"manifest.json").read_bytes()==manifest
    print(json.dumps({"summary":summary,"bytes":len(result),"sha256":sha256(result).hexdigest()}))


if __name__=="__main__":
    main()
