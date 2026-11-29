"""Exact spot allocation, certified signals and adoption selection."""
from collections import defaultdict
from fractions import Fraction as F
from functools import lru_cache
from itertools import pairwise, product
from math import prod


SIGNS = (-1,1)


@lru_cache
def signals(prior, accuracy, law):
    weights = defaultdict(lambda:[F(0),F(0)])
    n = len(accuracy)
    for i,theta in enumerate(SIGNS):
        prior_mass = (1-prior,prior)[i]
        for flags in product((False,True),repeat=n):
            if law=="independent":
                prob = prod((p if g else 1-p for g,p in zip(flags,accuracy,strict=True)),start=F(1))
            else:
                lower = max((p for g,p in zip(flags,accuracy,strict=True) if not g),default=F(0))
                upper = min((p for g,p in zip(flags,accuracy,strict=True) if g),default=F(1))
                prob = max(F(0),upper-lower)
            if prob*prior_mass:
                tape = tuple(theta if g else -theta for g in flags)
                weights[tape][i] += prob*prior_mass
    assert tuple(map(sum,zip(*weights.values(),strict=True)))==(1-prior,prior)
    for idx,a in enumerate(accuracy):
        assert sum(row[t] for s,row in weights.items() for t in range(2) if s[idx]==SIGNS[t])==a
    return {tape:tuple(w) for tape,w in weights.items()}


def mean(weights):
    return (weights[1]-weights[0])/sum(weights)


def dealer_optimum(a,r,limits,beta):
    def demand(s):
        return tuple(min(c,max(F(0),(a-s)/r)) for c in limits)

    def profit(s):
        Q = sum(demand(s))
        return s*Q-beta*Q*Q/2

    points = sorted({F(0),a,*[max(F(0),a-r*c) for c in limits]})
    candidates = set(points)
    reference = set(points)
    for low,high in pairwise(points):
        d = (sum(demand(low))-sum(demand(high)))/(high-low)
        if d:
            intercept = sum(demand(low))+d*low
            root = intercept*(1+beta*d)/(d*(2+beta*d))
            if low<root<high:
                candidates.add(root)
        # Independently reconstruct the quadratic from profit differences on the interval.
        mid = (low+high)/2
        first = (profit(mid)-profit(low))/(mid-low)
        second = (profit(high)-profit(mid))/(high-mid)
        if second<first:
            vertex = (low+mid)/2+first*(mid-low)/(first-second)
            if low<vertex<high:
                reference.add(vertex)
    key = lambda s:(profit(s),sum(demand(s)),-s)
    quote = max(candidates,key=key)
    assert quote==max(reference,key=key)
    return demand(quote),quote


@lru_cache
def spot(a,r,limits,beta,mode):
    if a<=0 or not sum(limits):
        return (F(0),F(0)),F(0)
    if mode=="dealer":
        return dealer_optimum(a,r,limits,beta)
    diagonal = r+beta
    points = sorted({F(0),sum(limits),*(x for cap in limits for x in ((a-diagonal*cap)/beta,a/beta)
                                       if 0<x<sum(limits))})

    def demand(total):
        return tuple(min(cap,max(F(0),(a-beta*total)/diagonal)) for cap in limits)

    for left,right in pairwise(points):
        lo,hi = sum(demand(left))-left,sum(demand(right))-right
        if lo>=0>=hi:
            Q = left+(right-left)*lo/(lo-hi)
            q = demand(Q)
            assert sum(q)==Q
            for i in range(2):
                slope = a-(r+2*beta)*q[i]-beta*q[1-i]
                cap = limits[i]
                assert not cap or q[i]==0 and slope<=0 or q[i]==cap and slope>=0 or 0<q[i]<cap and slope==0
                def utility(x):
                    return a*x-r*x*x/2-beta*x*(x+q[1-i])
                assert all(utility(x)<=utility(q[i]) for x in (F(0),cap,q[i]/2,(q[i]+cap)/2))
            return q,beta*Q
    raise AssertionError("The residual must cross zero")


def choose(matrix):
    pure = []
    for profile,payoff in matrix.items():
        if all((other:=profile[:i]+str(1-int(profile[i]))+profile[i+1:]) not in matrix
               or payoff[i]>=matrix[other][i] for i in range(2)):
            pure.append(profile)

    def mixing(i):
        zeros,ones = ("10","11") if i==0 else ("01","11")
        base0,base1 = ("00","01") if i==0 else ("00","10")
        lo = matrix[zeros][i]-matrix[base0][i]
        hi = matrix[ones][i]-matrix[base1][i]
        p = -lo/(hi-lo)
        assert 0<p<1 and (1-p)*lo+p*hi==0
        return p

    if pure:
        selected = {min(pure,key=lambda a:(a.count("1"),a)):F(1)}
    else:
        assert len(matrix)==4
        p,q = mixing(1),mixing(0)
        selected = {a:(p if a[0]=="1" else 1-p)*(q if a[1]=="1" else 1-q) for a in matrix}
        assert sum(selected.values())==1
        for i in range(2):
            opponents = (1-(q if i==0 else p),q if i==0 else p)
            by_action = [sum(opponents[int(a[1-i])]*row[i] for a,row in matrix.items() if a[i]==choice)
                         for choice in ("0","1")]
            assert by_action[0]==by_action[1]
    return pure,selected
