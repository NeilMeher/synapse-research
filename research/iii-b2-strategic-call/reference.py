"""Independent exact active-set market and capital-series verification."""
from fractions import Fraction as F
from itertools import product


def exact_active_sets(a, r, limits, b, strategic):
    accepted = set()
    diagonal = [k+(2 if strategic else 1)*b for k in r]
    for status in product((0,1,2),repeat=2):
        q = [limits[i] if status[i]==2 else F(0) for i in range(2)]
        free = [i for i in range(2) if status[i]==1]
        if len(free)==2:
            d0,d1 = diagonal
            determinant = d0*d1-b*b
            q = [(a[0]*d1-b*a[1])/determinant, (a[1]*d0-b*a[0])/determinant]
        elif free:
            i = free[0]
            q[i] = (a[i]-b*q[1-i])/diagonal[i]
        g = [a[i]-diagonal[i]*q[i]-b*q[1-i] for i in range(2)]
        if all(0<=q[i]<=limits[i] and
               (not limits[i] or (g[i]<=0 if status[i]==0 else g[i]==0 if status[i]==1 else g[i]>=0))
               for i in range(2)):
            accepted.add(tuple(q))
    assert len(accepted)==1
    return accepted.pop()


def exact_derivatives(a,r,eta,k0,rho,exposure):
    # Expand numerator and denominator of the shifted capital map at K0.
    m = r*k0+3*eta
    n1 = rho*m**2+2*eta*a*a*(1-2*k0*r/m)+2*exposure*eta*a*r
    n2 = 2*rho*m*r-2*eta*a*a*k0*r*r/(m*m)+2*exposure*eta*a*r*r/m
    slope = n1/(m*m)
    curvature = 2*(n2/(m*m)-2*r*n1/m**3)
    return slope,curvature
