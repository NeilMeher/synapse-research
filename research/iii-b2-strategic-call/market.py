"""Exact quantity equilibrium for a two-buyer call with convex funding cost."""
from fractions import Fraction as F
from itertools import pairwise


def quantities(edge, curvature, limit, beta):
    def response(total):
        return tuple(min(cap, max(F(0), (a-beta*total)/k))
                     for a,k,cap in zip(edge,curvature,limit,strict=True))

    ceiling = sum(limit)
    points = {F(0), ceiling}
    points.update((a-k*x)/beta for a,k,cap in zip(edge,curvature,limit,strict=True)
                  for x in (0,cap) if 0 < (a-k*x)/beta < ceiling)
    if not ceiling or not sum(response(F(0))):
        return response(F(0))
    for lo,hi in pairwise(sorted(points)):
        residual_lo = sum(response(lo))-lo
        residual_hi = sum(response(hi))-hi
        if residual_lo>=0>=residual_hi:
            root = lo+(hi-lo)*residual_lo/(residual_lo-residual_hi)
            answer = response(root)
            assert sum(answer)==root
            return answer
    raise AssertionError("A continuous decreasing residual must cross zero")


def balanced_call(edge, risk, limit, beta):
    strategic = quantities(edge, [r+beta for r in risk], limit, beta)
    competitive = quantities(edge, risk, limit, beta)
    total = sum(strategic)
    price = beta*total
    funding = beta*total**2/2
    dealer = price*total-funding
    buyers = [a*q-r*q**2/2-price*q for a,r,q in zip(edge,risk,strategic,strict=True)]
    welfare = sum(buyers)+dealer
    efficient = sum(a*q-r*q**2/2 for a,r,q in zip(edge,risk,competitive,strict=True))-beta*sum(competitive)**2/2
    assert efficient>=welfare
    assert welfare==sum(a*q-r*q**2/2 for a,r,q in zip(edge,risk,strategic,strict=True))-funding
    return {"lots":strategic,"plannerLots":competitive,"concession":price,"buyerCashAdjusted":buyers,
            "dealerCash":dealer,"fundingCost":funding,"welfare":welfare,"maxWelfare":efficient,"wedge":efficient-welfare}
