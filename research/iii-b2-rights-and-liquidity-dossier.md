# III-B.2 collateral rights, bargaining and endogenous liquidity

These are two exact, synthetic comparisons. They preserve the earlier soft-funding and hard-collateral studies. The first asks whether bilateral reallocation can recover lost trade while preserving stability. The second changes the dealer's price-setting authority at the same physical cap. [Rights protocol](iii-b2-transferable-rights/protocol.md) · [Rights archive](evidence/iii-b2-transferable-rights-001/results.json) · [Dealer protocol](iii-b2-dealer-quote/protocol.md) · [Dealer archive](evidence/iii-b2-dealer-quote-001/results.json)

## Mechanism and settlement

The frozen experiment gives traders 20 credits of liquid wealth each, personal order ceilings of three lots, and certified values before bargaining. Initial private beliefs or costs of certification do not determine trade once these values are revealed. The fixed rights are half of αK per trader. Reallocation settles first, then buyers choose quantities strategically, then asset charges, inventory and funding costs settle. The dealer advances inventory and its funding costs come out of its trade receipts. Subsequent rounds replace traders and start from the updated dealer capital. The legacy exposure is a separate cash mark, not new stock or a rights payment.

| Mechanism | Allocation and price |
| --- | --- |
| A. Unconstrained | Buyers maximize their own payoffs on the original individual boxes, internalizing price impact at s = ηQ/K. There is no dealer collateral cap in this arm. |
| B. Fixed rights | The same strategic call with nontransferable equal rights and dealer cap αK. |
| C. Negotiated rights | On a five-division menu, both traders can agree to reallocate a right and exchange money. They maximize the symmetric Nash product after considering the unique strategic continuation. |
| D. Constrained planner | Maximize total surplus within the same aggregate cap and original individual limits. This is a normative bound, with settlement and funding recorded at the same quote formula. |

For a given division the continuation game's exact potential has a strictly negative definite Hessian. It therefore has a unique Nash equilibrium on that box. Let x and y be the gross gains of the right buyer and seller over B. With right-payment escrow E the feasible interval is [max(0,−y), min(E,x)]. Completing the square in (x−t)(y+t) gives the midpoint (x−y)/2 projected onto that interval. Empty or zero-product options keep the disagreement outcome. A positive product makes both traders strictly better off and the payment is unique conditional on a division. Menu ties are possible. The registered tie-break selects the smaller movement and then the lower trader-zero share. Total rights, dealer inventory plus allocations, and combined cash across traders, dealer and funding cost all reconcile. The receipt from the rights seller offsets the rights buyer's payment.

The mechanism uses a direct calculation on revealed values. A separate midpoint-report counterexample shows why certification matters. For one unit and true values 1 and 2, the midpoint rule charges 3/2. A buyer who reports 3/2 while the seller reports truth reduces the price to 5/4 and gains 1/4. A seller who instead reports 3/2 while the buyer reports truth raises it to 7/4 and also gains 1/4. These conditional deviations defeat dominant-strategy truthfulness for that direct adaptation. They do not characterize a Bayesian equilibrium with undisclosed values.

## Allocation and stability

At K=3 with one active trader, fixed rights trade 1/2 lot for 5/6 credit of welfare. Bargaining transfers the other 1/2 lot for 3/16 credit, at a per-lot rights price of 3/8. Each trader's incremental private payoff is 3/16. Welfare reaches the capped planner's 4/3. The unconstrained counterfactual trades 6/5 and reaches 36/25 while using more than the constrained arms' one-lot budget.

Bargaining can leave a gap to the planner. At K=4 with both traders active, both mechanisms fill 4/3 lots, yet their allocations differ and the planner obtains 1/54 more surplus. At K=5 with one active trader, bargaining leaves capacity unused at 10/7 lots and obtains 80/49 credits, compared with 5/3 for the planner. The private optimum accounts for strategic price impact and the planner accounts for the real funding cost. At zero transfer escrow the registered one-active case cannot achieve a strictly positive product. Its bargaining outcome equals fixed rights. The symmetric and no-trade comparisons supply further no-gain cases.

Generally, if the negotiated assignment leaves both traders better off and total volume weakly increases, increased dealer cash under the posted funding price guarantees that total surplus rises. Trader gains alone leave the change in dealer cash unconstrained. This separates bilateral individual rationality from planner efficiency and from dynamic stability.

For one active buyer with edge a and risk slope r, in the filled-cap neighborhood the private value is v(q) = aq − (r/2 + η/K)q². Sufficient conditions for the gain-maximizing division to transfer all idle rights are that the inactive trader values no new lots, the active private unconstrained optimum is at or above αK, and escrow can pay half the full gain. The negotiated price p is the gain from q₀ = αK/2 to q₁ = αK divided by twice the moved rights. Hence

```text
p(K) = a/2 − 3αη/4 − 3αrK/8
dealer cash Π(K) = ηα²K/2
capital multiplier m = ρ + ηα²/2 + 3Bλαr/8
```

The legacy mark is s + λp. Rights payments cancel across traders in cash, while their marginal price can still affect the balance sheet. For nonnegative exposure B, pass-through λ and retention ρ, local attraction requires m < 1 in this filled-cap region. When B > 0 and the base multiplier is below one, the strict threshold is 8(1−ρ−ηα²/2)/(3Bαr). If the base multiplier is already at least one, positive pass-through cannot restore attraction in this regime. At K=3 and B=18 the threshold is 16/81. Zero pass-through yields 5/9, one-quarter yields 161/144, and full pass-through yields 101/36. At equality the cap-region map is exactly the identity locally. The transaction stays the same in all these mark settings. At K=4 and zero pass-through, the bargaining mechanism has multiplier 5/9 below the fill boundary and 40/27 above it. The price of the rights stays well defined near this kink. In other regimes with a transition to no agreement, the convention p=0 can itself introduce a jump.

## Endogenous dealer quote

A second experiment fixes one active buyer with the full hard right and holds the rights-price component of legacy marks at zero. A committed dealer posts a quote the buyer cannot change. Inverse demand is s = a−rq and the dealer maximizes aq − (r + η/(2K))q². The unique positive trade maximizer is min(αK, L, aK/(2rK+η)). At zero trade the registered price convention is zero. The independent checker reconstructs the objective from exact profit values and tests all boundary candidates.

In the capacity-binding interior of the personal limit, the dealer quote has slope −rα. Its cash derivative is αa−2rα²K−ηα²/2. In the slack region the envelope derivative for cash is ηq²/(2K²). Thus the quantity cap can bind while the strategically chosen quote restores a legacy-price feedback. At K=3, with a=3 in both arms, the funding-price and dealer-led rules both execute one lot and yield 7/3 credits of welfare. The quotes are 1/3 and 2. At B=18 their capital multipliers are 5/9 and 61/9. The exact dealer threshold is B=2/3 at that anchor. At equality the quadratic term makes perturbations from above approach and from below depart. At K=4 the dealer switches regimes, and the derivatives at B=18 are 59/9 below and 11/9 above. With slack capacity at K=6 the dealer chooses less trade and lower surplus than the matched funding-price institution. These comparisons depend on posted-price commitment, one active buyer, and a prescribed centered capital law.

## Established benchmarks and contribution

- Nash's bargaining product is established. His uniqueness result uses a convex feasible utility set. Here agents choose a finite menu of rights with bounded escrow, with an explicit deterministic tie-break between divisions. [Nash, pp. 158–161](https://www.haverford.edu/sites/default/files/Nash1950.pdf)
- The bilateral-trade limits under privately known valuations remain relevant when certification is removed. The registered midpoint deviation is a simple example, separate from the general impossibility result. [Myerson and Satterthwaite, theorem 1 and corollary 1](https://www.cs.princeton.edu/courses/archive/spr08/cos444/papers/myerson_satterthwaite83.pdf)
- Coase studies rights rearrangement and the institutional costs of exchange. Here a frictionless internal transfer can still affect a financially connected third party through a legacy mark. The escrow restriction is a specific liquidity limit. [Coase, §§ IV and VI](https://sites.socsci.uci.edu/~jkbrueck/course%20readings/Econ%20272B%20readings/coase.pdf)
- Dealer pricing and funding feedback have established precedents. The new application separates volume recovery, negotiated price pass-through, and a dealer's own optimal quote in exact matched mechanisms. It does not model an observed market or establish a new general equilibrium theorem. [Ho and Stoll, abstract](https://www.sciencedirect.com/science/article/pii/0304405X81900209) · [Brunnermeier and Pedersen, §§ 2.3 and 4](https://www.princeton.edu/~markus/research/papers/Mkt_Fun_Liquidity.pdf)

The rights comparison covers 24 primitive settings across four mechanisms, 96 positive, zero or infeasible candidate transfers, 834 unilateral order probes and 192 capital paths. The dealer comparison covers 30 matched outcome rows and 36 capital paths. Both replayed byte for byte. A later tranche will specify entry and withdrawal into costly information technology with these pricing institutions held explicit. A private-information extension would need to model reporting or bargaining strategies before drawing truthfulness or information-efficiency conclusions.
