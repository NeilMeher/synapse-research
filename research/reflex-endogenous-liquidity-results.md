# REFLEX 003 · An active inventory constraint

Class A exact model evidence. The primary shared-minus-beta increase in unfilled demand from the deep to constrained regime is **0.0158843 lots per call**, exactly 1508387171/94960937500. The difference is small beside the approximately two lots unfilled under each law. All first-call outputs enumerate the finite support without sampling. [Protocol](reflex-endogenous-liquidity-protocol.md) · [Archive](evidence/reflex-endogenous-liquidity-003/study.json)

| Signal law | Deep unfilled | Band unfilled | Band binds | Deep dealer lots | Band dealer lots |
| --- | ---: | ---: | ---: | ---: | ---: |
| Independent | 0 | 0.93508 | 31.04% | 3.48246 | 2.54738 |
| Shared | 0 | 2.16105 | 58.62% | 5.28948 | 3.12843 |
| Beta mixture | 0 | 2.14516 | 57.88% | 5.35731 | 3.21214 |

The cap alone changed traded and unfilled quantities. In the unanimous buy feasibility case with opening skew −2, eight requested lots filled eight in the deep regime and only two in the band. A balanced book cleared through crossing in both. No other limit, funding requirement or borrow constraint bound in the registered regimes. Cash, inventory and both per-lot fees reconcile after every settlement. With the same centered inventory state, the shared-minus-beta unfilled gap was **−0.05699** at width 2 and **+0.08876** at width 6. These differences show that the primary ranking depends on the actual inventory headroom. [Derivation and boundary](financial-dependence-mathematics.md)

## Comparisons with the same fills

The Bayesian valuation and the inventory reservation account use identical allocations at matched caps. A pure Bayesian quote's MSE was 220.003 ticks² under shared and 284.653 under beta. With the inventory adjustment and active band these rose to 238.001 and 302.788. For the same band, the crude preset price produced 333.072 and 343.393 ticks². Thus changing the conditional valuation can substantially change pricing accuracy even when fills are identical. The risk-neutral Bayesian price is the minimum-MSE mark given the dealer's order information. The inventory price covers the exact incremental penalty in expected gain and need not minimize pricing error.

The inventory-adjusted absolute error exceeded or equaled 30 ticks with probability 15.48% shared and 13.15% beta in the band. The 95% expected shortfall moved in the other direction, 37.247 ticks shared versus 38.948 beta. In the Bayesian control the threshold probability was 3.47% shared versus 4.77% beta. The preset benchmark's support stayed below the threshold under both laws, despite its larger MSE. In the inventory regime the narrower band improved MSE versus deep liquidity but left the 30-tick event probability unchanged under both matched laws. These are finite pricing-error measures. They neither estimate actual crash frequencies nor constitute a market-efficiency welfare ranking.

Independent rational calculations checked all three labelled signal laws, **648 grouped first-call ledgers**, the closed-form expected-shortfall identity, **432 second-call comparisons**, and 68 adoption profiles and their deviations. Absolute tolerance for the versioned JavaScript decimals was 1e-10. Exact expectations require no sampling interval. All old market-study intervals were preserved, including the inconclusive equal-moment price-tail contrast and inert historical liquidity control. [Reference](financial-v3/reference.py) · [Phase E archive](market-fragility-results.md)
