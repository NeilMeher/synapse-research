# III-B.2 · Strategic quantity and dealer funding

This is the first registered III-B.2 tranche, after verified III-C publication. The evidence is exact and synthetic. It tests whether an auction with optimizing order quantities and an optimizing supply response can amplify a capital disturbance through an explicitly specified collateral channel. It leaves the public III-C release intact. [Protocol](iii-b2-strategic-call/protocol.md) · [Manifest](evidence/iii-b2-strategic-call-001/manifest.json) · [Results](evidence/iii-b2-strategic-call-001/results.json)

## Static clearing

Buyer i chooses qᵢ in [0,Lᵢ]. Given a net trading edge aᵢ, quadratic curvature rᵢ > 0, and common concession s, the buyer earns aᵢqᵢ − rᵢqᵢ²/2 − sqᵢ. Each internalizes its price impact. The price-taking dealer maximizes sQ − ηQ²/(2K) at public capital K > 0, with η > 0 and nonnegative supply. Its inverse supply is s = βQ for β = η/K. Matching quantity clears across the two sides.

The game has a strictly concave exact potential. Writing Q = q₁ + q₂, the potential is

```text
Σᵢ aᵢqᵢ − Σᵢ (rᵢ + β)qᵢ²/2 − βQ²/2 .
```

Its partial derivatives equal each buyer's marginal private payoff. Its negative Hessian is a positive diagonal matrix plus β times the rank-one all-ones matrix. Compact box constraints give a maximizer; strict concavity gives uniqueness. Product constraints make the coordinate first-order conditions necessary and sufficient for that maximizer and for Nash equilibrium. The aggregate implementation intersects Q with the sum of box-projected responses `(aᵢ − βQ)/(rᵢ + β)`. The sum is nonincreasing and continuous, so the residual crosses zero uniquely.

Welfare removes the dealer receipt and buyer payment as equal transfers and subtracts the actual quadratic funding cost. The efficient marginal equations replace `rᵢ + β` by `rᵢ` in the projected response. In symmetric interior trade, the strategic buyer orders `a/(r+3β)` and the planner chooses `a/(r+2β)`. At K = 3, a = r = η = 1, these are 1/2 and 3/5 lots each. Welfare is 7/12 versus 3/5 credits, a wedge of 1/60. The no-positive-edge control gives zero trade, zero cash and zero wedge. Quantity bounds can also eliminate a private-versus-planner gap. The table contains 40 market settings and 308 unilateral deviation probes. The reference enumerates all nine bound/interior combinations using exact linear algebra. Agreement with a second algorithm is independent computational verification.

## Local dynamics

For positive symmetric interior trades, the concession is `s(K) = 2aη/(rK+3η)` and dealer net cash is `Π(K) = 2ηa²K/(rK+3η)²`. The law of motion centers both flows at K*. Let B denote size of the legacy short book. Its incremental collateral call is B times the concession change. Holding the same anchor K* under each exposure permits a matched perturbation. The reference estimates nothing from price as an independent observation. Price is mechanically endogenous to quantity and funding in this model.

The derivative of the update is `ρ + Π′(K*) − B s′(K*)`. Since s′ < 0, B increases the local multiplier. At K* = 3η/r, Π′ = 0. With 0 < ρ < 1 and B ≥ 0, the stability boundary is `(1 − ρ)/(−s′(K*))`. This uses the interior optimum and the quoted collateral rule. A cap that changes the active set or a different mark rule needs a new analysis.

| Matched setting | Local multiplier | Direction in the registered perturbations |
| --- | --- | --- |
| Endogenous depth, no legacy exposure | 1/2 | Returns toward the anchor from both sides |
| Endogenous depth, exposure 9 | 1 | Approaches from above and moves farther away from below |
| Endogenous depth, exposure 18 | 3/2 | Moves farther away from both sides |
| Fixed depth, exposure 18 | 1/2 | Returns toward the anchor from both sides |

The boundary case has zero first-order change in the displacement and second derivative −19/108. The expansion for a small signed displacement δ is `δ′ = δ − (19/216)δ² + O(δ³)`. A small positive displacement shrinks, with its sign preserved, while a small negative displacement becomes more negative. This explains the one-sided result without naming a neutral linear multiplier stable. A separate exact quotient-series derivation matches both analytical derivatives. The 12 finite paths use four transitions each. Local repulsion does not establish a market crash or global dynamics.

## Literature and scope

Kyle §2 and Theorem 1 link optimal insider orders and conditional market-maker pricing. Here buyers have public net edges and the supply curve comes from an explicit convex funding cost. Glosten and Milgrom's opening analysis locates spreads in adverse selection. Here there is no adverse-selection spread or independently informative price. Ho and Stoll pp. 57–59, equations 18–19, derive optimal quote adjustment under inventory and uncertainty. This tractable supply response holds the cash-cost technology fixed at the quoted capital, and the legacy margin loss is a separate transfer. Brunnermeier and Pedersen study liquidity and funding jointly, including destabilizing margins on their own equilibrium assumptions. This tranche applies an explicit mark-to-market channel and checks a matched fixed-depth counterfactual. It does not claim replication or new general microstructure theory. [Kyle](https://people.hec.edu/lovo/wp-content/uploads/sites/28/2019/03/Continuous-auctions-and-insider-trading.pdf) · [Glosten and Milgrom](https://www.sciencedirect.com/science/article/pii/0304405X85900443) · [Ho and Stoll](https://www.dir.uniupo.it/pluginfile.php/1460498/mod_folder/content/0/Optimal%20dealer%20pricing%20under%20transactions%20and%20return%20uncertainty%20Ho%20and%20Stoll.pdf) · [Brunnermeier and Pedersen working paper](https://www.princeton.edu/~markus/research/papers/Mkt_Fun_Liquidity.pdf)

Public net valuations, one-sided trade, short-lived buyers, a prescription for retained cash, and a maintained legacy position control the mechanism. Technology adoption, private information, price discovery, hard dealer collateral and replenishment incentives remain separate research gates. The next essential step is a hard funding constraint with an explicit lawful clearing or rationing rule. At a kink, compare one-sided returns and audit quantity and cash before any adoption or contagion extension.

## Worker and reproducibility

Super VL supplied the symmetric cash subroutine through one approved OpenRouter request, with HTTP 200, finish `stop`, 191 prompt and 261 completion tokens, zero reasoning tokens, 4.20 seconds and reported $0. Source and isolation were checked before execution. The contract mentioned both individual and aggregate quantity without explicitly naming the output convention. The proposal returns total lots, which is how the verified caller interprets it. The unchanged source passed 135 exact comparisons against the general quantity solver and six malformed-input cases. It is used for the capital paths and checked against the equilibrium implementation at each state. The failed III-C candidate stays in its own isolated worktree. This batch used no new research data, model downloads or model-subject inference. [Reproduce with the runner](iii-b2-strategic-call/run.py)
