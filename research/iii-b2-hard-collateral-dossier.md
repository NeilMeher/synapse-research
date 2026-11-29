# III-B.2 hard dealer collateral · exact synthetic results

The study extends the previous strategic call by bounding dealer output and giving each of two buyers an equal nontransferable share of that capacity. The dealer posts marginal cost, fills feasible orders, and earns the same quadratic funding cash account as before. The rule specifies how orders clear even at the cap. An institutional comparison with transferable capacity is reported separately. [Frozen protocol](iii-b2-hard-collateral/protocol.md) · [Raw archive](evidence/iii-b2-hard-collateral-001/results.json) · [Manifest](evidence/iii-b2-hard-collateral-001/manifest.json)

## Why the constraint changes local stability

For symmetric interior buyers, the unconstrained individual order at capital K is aK/(rK + 3η). Each hard right is αK/2. The equal-rights equilibrium is the minimum of those quantities. The switch occurs at K* = (2a/α − 3η)/r when it is positive. Below it, Q = αK and the price concession ηα is constant. Dealer cash is ηα²K/2. The left-side capital multiplier is therefore ρ + ηα²/2 where the cap binds. The incremental legacy margin has derivative zero on that side. Attraction requires that multiplier to be less than one in the registered nonnegative-retention setting.

At the matched anchor K = 3, α = 1/3, both regimes have price 1/3, quantity one and dealer net cash 1/6. At legacy exposure 18, the cap changed the below-anchor multiplier from the soft benchmark's 3/2 to 5/9. The above-anchor multiplier stayed 3/2 because the constraint is slack there. Exact rational paths confirm attraction below and repulsion above. The slack α = 1/2 control shows 3/2 on both sides. At exposure nine, the upper derivative is one and the inherited negative quadratic term yields attraction from above for the frozen local perturbations. The below-anchor attraction remains.

## Welfare and verification

In the asymmetric single-active-buyer case, half of the one-lot capacity went unused. The equal-rights welfare benchmark is 5/6 credit, while the centralized aggregate-cap planner can reach 4/3 by reassigning the unused right. The half-credit loss is due to the rights rule in this case. It does not cover the incentives or transaction costs of a secondary market for rights.

The replay compares 60 scenarios against independent active-set enumeration and checks 604 unilateral buyer and dealer deviations. It reconciles the payment by buyers with funding cost plus dealer cash. It verifies 27 capital paths and one-sided slopes against exact updates. Run `python -B research/iii-b2-hard-collateral/run.py verify` to confirm the archive bytes and frozen checksums.

The funding-cap idea is established. The contribution is isolating which side of a collateral kink transmits a legacy-price feedback under a specified clearing rule and showing an associated cost of nontransferable rights. This result uses public buyer edges, a posted concession and a one-period cash update. Alternative auction and margin rules can retain feedback on the binding side. See the prior dossier for the underlying static strategy and soft-feedback derivations. [Brunnermeier and Pedersen, §§2.3 and 4](https://www.princeton.edu/~markus/research/papers/Mkt_Fun_Liquidity.pdf) · [Soft-funding comparison](iii-b2-strategic-dossier.md)

## Next question

Freeze a comparison with an explicit reallocation price for rights or a different rationing rule at the same collateral cap. Separate allocative recovery from a scarcity-price feedback into legacy funding. Verify a slack control and an asymmetric binding case before adding private beliefs and adoption.
