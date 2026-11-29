# III-C · initial exact investment design

The inherited scenario already enumerates 56 rack candidates and checks grid, device, water, network, initial finance and domestic producer requirements. This design adds one finite decision with costly information, before a separate III-C protocol freeze. It is an exact illustration and has no empirical site interpretation.

At date zero choose among hold, purchase an irreversible one-rack project, or purchase a perfect site-capacity verification for cost K before deciding. The state is feasible with probability 1/2. An irreversible purchase pays sunk capital 3. Terminal net receipts are 8 if physically feasible and 0 if unavailable. No resale, borrowing or additional discounting enters this unit example. Verification informs the decision and changes no physical capacity. All utilities measured per candidate in one common date-zero unit. Payoffs are 0 for hold, 1 for blind purchase, and 5/2−K for verified choice. Gross value of information is 3/2. At K=3/2 record both optimal policies. This is a decision under capacity uncertainty, without an assumption of mandatory delay.

Before implementing a scenario extension, define each state's capacity predicate from the power, device and sourcing ledger supplied in the existing case. Require a complete prospective definition of spare domestic supply, timing and dollar basis. Keep private project NPV distinct from domestic value added and avoid dividing rack counts into fractional deliveries. The two-state fixture is approved for local reasoning and bounded prototyping. Real site parameters, sourcing substitution, cost decomposition and a confirmatory estimand remain scientific review tasks.

When the reference and implementation workers can operate, assign the same approved input/output contract in separate worktrees, with the reference writer blind to implementation and expected computed reports. Use explicit path enumeration in the reference and action-value recursion in the implementation. Approve generated source before executing it. No infrastructure result has been produced by this design document.

## Exact verification cases

The [worker contract](iii-c-investment-worker-contract.md) freezes the input and output for this bounded prototype. The engine works backward from the last decision. In each state `s`, buying pays `b[s] = (receipt[s] if feasible[s] else 0) − purchase_cost`. At the final decision the best value is `max(0, b[s])`. With state weights `p[s]`, the initial values are `0`, `Σ p[s] b[s]`, and `Σ p[s] max(0, b[s]) − verification_cost`. Explicitly enumerating binary hold and buy decisions across the finite states yields the same maximum because state payoffs are additive and the weights are nonnegative. For a zero-weight state the final policy still follows its own conditional comparison.

- In the illustrated two-state case, at fees 0, 3/2 and 2 the verified value is respectively 5/2, 1 and 1/2. Verification is uniquely optimal at fee 0. Blind buying and verification tie at fee 3/2. Blind buying is uniquely optimal at fee 2. Hold appears first in any tie that includes hold.
- If purchase cost equals receipt in a feasible state, hold and buy both maximize the conditional value. If all states earn zero and both costs are zero, all initial and contingent choices tie.
- With purchase cost 3, verification fee 0 and a feasible state of weight zero with receipt 8, that state's optimal contingent action is buy. If the only positive weight is on an infeasible state, blind buying is worth −3 and hold ties verification at zero.
- Reordering states can reorder the contingent map but leaves values and optimal lists unchanged. Reject invalid Boolean values, duplicate IDs, unexpected fields and nonnormalized probabilities.

The separate worker prompt excludes these expected outputs. Keep the speculative extension to real grid, cost and sourcing ledgers under a later protocol.

## Exact verification-fee boundary

Let G be the probability-weighted sum of positive buy payoffs and L the probability-weighted magnitude of negative buy payoffs. Buying blind has value G − L. Perfect verification before its fee has value G, because the decision maker buys only in profitable states. The best value without verification is max(0, G − L). Their difference is min(G, L). Verification is strictly preferred below that fee, ties the best unverified action at the fee, and is inferior above the fee. If both profitable and loss-making states have positive probability, there is a strictly positive interval of fees for which verification is worth buying. Otherwise the threshold is zero.

The [deterministic acceptance checker](iii-c-investment-acceptance.py) enumerates contingent policies for eight exact cases, checks this identity and registers nine malformed inputs. It compares recorded result JSON against the exact answers without loading proposal code. These inputs and expected results are outside the worker prompts. A passing source proposal still requires isolated review and agreement across the two implementations.
