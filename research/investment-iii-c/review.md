# Programme III-C one-rack investment review

## Scope and evidence

The approved synthetic contract and prospective acceptance cases are unchanged. The calculation is exact for one indivisible rack, a finite state distribution, and a perfect private verification before the final buy or hold decision. Values are in common date-zero money units. Physical feasibility is an input, and verification leaves capacity and receipts unchanged. This case establishes no site-level effect or empirical claim. [Approved contract](../specifications/iii-c-investment-worker-contract.md) · [Exact boundary](../specifications/iii-c-first-investment-boundary.md)

## Two implementations

[Primary solver](engine.py) uses backward induction. It computes the best conditional payoff in each state and weights it by the state's probability. [Reference solver](reference.py) validates the input independently, scales weighted payoffs to a common integer denominator, and explicitly enumerates the full hold–buy policy set. It evaluates conditional ties from the state payoff. The algorithms and input validation share no implementation. Codex authored and reviewed both, so the evidence supports computational independence and has no independent human review.

Both solvers passed all **17 frozen cases** (eight valid, nine malformed) and preserved their input objects. They matched the exact registered oracle in an additional grid of **648** valid cases, and agreed on a full-support 16-state case. The reference enumerated 65,536 policies for that 16-state case. [Verification runner](verify.py) · [Frozen acceptance checker](../specifications/iii-c-investment-acceptance.py)

## Main result

For the registered two-state example, hold is worth 0 and blind buying is worth 1. The verified payoff is 5/2 less the verification fee. The break-even fee is **3/2**.

| Verification fee | Verified payoff | Optimal initial actions |
| --- | --- | --- |
| 0 | 5/2 | Verify |
| 3/2 | 1 | Blind buy and verify |
| 2 | 1/2 | Blind buy |

The general threshold is the smaller of the probability-weighted positive buy payoffs and the probability-weighted magnitude of negative buy payoffs. The condition for a strictly positive threshold is positive probability of both a gain and a loss from buying. The tests retain conditional decisions in zero-probability states and all ties in the specified order.

The hosted implementation attempt remained a failed attempt. No model output contributed to either solver. This closes the bounded synthetic investment milestone. Real-site feasibility, sourcing bounds and external validation remain subject to the existing roadmap. Programme III-B.2 remains the next dedicated financial investigation. [Worker execution record](../worker-reports/worker-execution-repair.md)
