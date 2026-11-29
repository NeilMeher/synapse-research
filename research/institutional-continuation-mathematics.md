# Incentives, belief revision and the one-slot allocation

## Timing and the likelihood

Let `p=P(θ=H)` and `x=P(e=W)` denote the prior and the supplier's expected action probability before observing delivery. The supplier's effort is selected without a private observation of transit. The evaluated pure actions set `x` to zero or one. For public delivery `d` and reported bit `y`, the posterior is proportional to

`P(theta) × sum_e P(e) P(D=d | e,theta) P(Y=y | e,theta)`.

Under T the last factor is a function of transit only. Under E it is a function of effort only. Under an assigned no-visit policy the unobserved bit is integrated out and contributes one. If audit availability instead depended on a private buyer signal, its selection likelihood would also belong in this expression. Each later buyer's purchase is a function of the public history and known rule, so observing it after that history gives no new likelihood. The two recipients have one underlying signal identifier.

Delivery's marginal mean at the registered rates is `1/4 + p/2 + x/4`. The pairs `(p,x)=(1/2,0)` and `(1/4,1/2)` both yield `P(D=1)=1/2`, with transit-positive rates of 1/2 and 3/10 and effort-positive rates of 1/4 and 1/2. This is observational equivalence for delivery alone. It supplies no diagnosis of intentional default. With pure effort, E changes neither transit posterior given delivery nor buyer 2's purchase rule for that delivery. With mixed effort it can. At the supplier tie, if work is selected independently with probability 1/2, the posterior after failed delivery is 1/6. A further positive effort bit moves it to 1/10.

## Feasibility, incentives and commitment

Cash `K` and advance `a` must satisfy `K+a≥c` to fund the work input `c`. A reserved buyer escrow is excluded from this available cash. With initial price `P`, success probabilities `q_W,q_S`, seller renewal margin `R`, and ordering probabilities `rho_W,rho_S`, the seller's utility difference is

`ΔU = (q_W−q_S)(P−a) − c + δ R (rho_W−rho_S)`.

The baseline gap is `(1/4)·2−1 = −1/2`. Buyer 2's zero-margin standing order adds zero to this gap. A binding effort-contingent order with accuracy (η) has `rho_W−rho_S=2η−1`. At `η=3/4` and `R=2`, the gap is `δ−1/2`. Strict work requires `δ>1/2`, conditional on funding and supplier participation. At equality both actions and every mixture attain the same seller utility. The operational rule chooses shirk and both pure options are recorded. The pure posterior results and welfare ranking exclude this tie as a universal robustness claim.

The owner's discounted first-package value must be nonnegative to enter. Given public history `h`, discretionary order `i` occurs if `E[v_i(theta) | h] > P_i`, subject to its available prepaid cash. Buyer 2 can always decline. The baseline buyer 1 has maximum terminal value 14/5, below price 3,, so renewal would be declined even with perfect information. Under a very valuable-order control with values (4,5), it always renews instead, including after a negative effort report. In both cases the seller predicts constant buyer 1 orders under discretion, so there is no renewal incentive. A contract committing the buyer to buy, and to withhold, is an external institution. It is not shown to be a relational equilibrium.

## Bound for all delivery-and-transit renewal rules

**Proposition.** Suppose work raises delivery probability by a constant `γ>0` in each transit state, the shared diagnostic is independent of effort and delivery conditional on transit, and only one fixed-margin renewal is permitted. Every rule `f(d,y)∈[0,1]`, possibly randomized, has

`rho_W−rho_S = γ · sum_y P(Y=y) [f(1,y)−f(0,y)] ≤ γ`.

Work cannot be a profitable deviation if the upper bound `γ(P−a)−c+δRγ` is strictly negative. Delivery-only renewal attains the upper bound, so in this particular additive law even perfect transit information cannot increase the incentive ceiling.

**Proof.** Condition on transit and the diagnostic. Switching to work moves conditional probability `γ` from failure to delivery. The report probabilities are unchanged. Multiply this mass shift by the difference in renewal probabilities for the two delivery values, then integrate out the state and report. Since each difference is at most one, the expected increase is at most `γ`. Taking `f(d,y)=d` gives equality for every report. If no transit report is purchased, use the same proof with a singleton report space. This is a total variation bound. It concerns effort incentives, not whether the report helps choose a purchase.

For the registered terms the ceiling is `−1/2 + (3/4)·2·(1/4) = −1/8`, while the effort covenant yields `+1/4`. The independent check evaluated four delivery-only and sixteen joint maps. At discount one the delivery-only bound hits a tie. With a larger success installment of 3 and the registered discount, the original delivery rule yields `+1/8` and work becomes strict. Under state-dependent delivery increments the formula changes to a state-weighted sum. A diagnostic can change the incentive ceiling relative to an unconditioned rule when the increments have different signs. Larger renewal margin, state-dependent rewards, alternate transfers and additional audited actions fall outside this fixed-margin result.

## Matched cost and private versus social rankings

At the reference terms buyer 2 buys only after delivery with no measurement, and buys after a positive T bit in the transit policy, regardless of delivery. The resulting order gives the supplier zero incremental margin. Under the effort covenant buyer 1 buys exactly when the effort bit is positive while buyer 2 buys on delivery. Buyer 1's gross gain from the effort policy is (7/20); it loses (k) on T and does not place a continuation order with T. Total modeled gains before cost are (153/80) for T and (93/80) for E. These follow from the joint-state masses and the separate utility ledgers. For example, with T the second buyer's final-period gain is derived from (P(H,Y=1)=9/20) and (P(Y=1)=1/2), yielding `34·9/20−16·1/2 = 73/10`. Under no audit its expected final payoff is (19/4). Discount the difference by (3/4) to get (153/80).

For any equal real slot cost (0<k<7/20), buyer 1 strictly prefers E and the planner strictly prefers T. For (7/20<k<153/80), buyer 1 declines both while the planner chooses T. At (153/80) the planner ties between T and no inspection, then strictly prefers no inspection at greater costs. Equality at (7/20) ties E with no inspection for buyer 1. Rescaling both of buyer 2's payoffs and prices while maintaining its zero margin can reverse the social ranking. For example, halving buyer 2's value, price and real cost keeps its order rule and makes E's surplus exceed T's. Ordinary and intervention outcome distributions and the exposure limitations are detailed in the [results](institutional-continuation-results.md).
