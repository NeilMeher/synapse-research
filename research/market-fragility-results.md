# Joint information, strategy deployment and market outcomes

`market-information-fragility-001` · registered synthetic evidence B and exact controls A

All 384 matched episodes, 23 arms and 11 registered contrasts reproduced in a separate implementation. Each episode has six fundamental draws and up to eight orders per round. The historical REFLEX, ALPHA DECAY and CONVERGENCE archives were replayed. This study keeps their prescribed execution mechanism and leaves CONVERGENCE's inconclusive findings intact. [Protocol](market-fragility-protocol.md) · [Manifest](evidence/market-information-fragility-001/manifest.json) · [Estimates](evidence/market-information-fragility-001/summary.json)

## Market information and liquidity

At equal individual signal accuracy, capital, intended size, maker depth and impact, shared errors raised mean absolute closing error by **0.451 ticks** versus independent errors [0.285, 0.618]. With an absolute error threshold of 20 ticks, any-round exceedance was 23.96% under independent signals and 64.06% under shared signals. The descriptive paired difference was +40.10 percentage points [34.69, 45.52]. Mean unfilled lot share rose from 35.41% to 54.50%. Quote changes and execution constraints contribute to these differences.

At the same .70 marginal accuracy and .40 pair correlation, shared-shock and beta signal laws had exact correct-count variance 798/125. The probability all eight were wrong was about 12.004% for shared shock and 4.775% for beta mixture. Independent probability was .006561%. Yet beta minus shared market tail exceedance was +3.13 percentage points [−3.21, +9.46]. This interval does not resolve a signed market-tail difference between the equal-moment laws. The tail of raw reports need not rank the tail of prices after constrained execution and multiple rounds.

The thinner-maker arm lowered resting inventory and left its matched executed quantities, closing prices and unfilled fractions unchanged. An active limit cut off net purchases before the available maker inventory was exhausted. The no-impact arm fixed each midpoint at 100 so closing error stayed at 16 ticks and the registered 20-tick event never occurred. The two laws still produced different fill volumes. These negative controls distinguish market participation, liquidity capacity and the configured impact channel.

## Allocation, confidence and adaptation

Changing equal lot weights to the concentrated allocation raised mean error under both independent and shared signals. The registered interaction was **−0.072 ticks** [−0.134, −0.010]. The absolute effect of concentration was smaller under the shared law. The descriptive tail interaction was −10.16 points [−14.08, −6.23]. The result rejects a universal interpretation of concentration as an amplifier of a dependence contrast in this model. For fixed total weight and homogeneous pair correlation, the conditional weighted count variance is
\[
q(1-q)\left[(1-\rho)\sum_i w_i^2+\rho\left(\sum_i w_i\right)^2\right].
\]
Concentrating a fixed total raises the first term, with coefficient \(1-\rho\). This linear calculation supplies one reason amplification can be smaller at high correlation. It does not determine the price interaction under nonlinear limits, matching and inventory.

During degraded information, delayed EWMA reduced mean closing error by .434 ticks [−.605, −.263] and increased both Brier loss and observed tail exceedance. The displayed overconfidence transform increased Brier by .0388 [.0349, .0426] while lowering mean closing error and raising tail exceedance. In these synthetic policies, average pricing error, calibration and tail risk moved in different directions.

## Adoption headcount and committed capital

| Impact | Committed share | Adopters | Marked net return, basis points |
| --- | ---: | ---: | ---: |
| 2 | 25% | 2 | −208.13 |
| 2 | 25% | 4 | −208.13 |
| 2 | 50% | 2 | −374.97 |
| 2 | 50% | 4 | −374.97 |
| 0 | 25% | 2 | −41.64 |
| 0 | 50% | 2 | −44.39 |

At two adopters, raising committed capital from 25% to 50% changed net marked return by **−166.84 basis points** [−187.73, −145.95]. At fixed 25% share, two versus four adopters gave exactly the same outcome in every matched impact-2 episode. In the zero-impact control the capital contrast was −2.75 [−9.78, +4.28]. These returns use the common terminal fundamental and the initial book marked at the common anchor as the committed-capital denominator. They include fees and are not risk-adjusted historical returns. In the exact unconstrained order fixture the price curve depends on aggregate filled lots, so splitting the same order preserves its prices. Finite account constraints can break that identity, as observed in one small zero-impact low-share diagnostic. The study does not model endogenous strategy switching or infer empirical capacity.

## Audit and empirical eligibility

Independent reconstruction posted every lot in each matched arm, reconciled the cash, inventories and fees, and verified the archived initial episode traces, terminal accounts, scores and paired intervals. This is computational verification at absolute tolerance \(10^{-10}\). The data retain infeasible orders, through the recorded pricing and volume measures, and the first replays expose reasons for rejected lots. No real orders or datasets were used.

SEC Form 13F metadata lists quarterly holdings and explicitly describes coverage and extraction limitations. The listed June–August 2026 ZIP is 96.05 MB, above the 59,334,795-byte research balance. A smaller historical filing would still lack strategy intent, information provenance and synchronized execution. SEC Market Structure metadata describes aggregate trade and quote observables. These may support a distinct descriptive replication of liquidity metrics, while identifying the simulator's allocation and belief-channel effects would require compatible trader, strategy, information and order records. No financial file was downloaded. [SEC 13F metadata](https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets) · [SEC market structure](https://www.sec.gov/securities-topics/market-structure-analytics/midas-market-information-data-analytics-system)

The closest established comparisons concern informed price formation, common ownership and correlated liquidity needs, or publication-related decay. This experiment's defensible contribution is the matched joint-law and capital construction with exact settlement, and the measured failures of broader amplification claims within its stated mechanism. Generalizing to real assets or AI-mediated trading requires separately identified empirical evidence. Human review remains pending. [Kyle](https://doi.org/10.2307/1913210) · [Glosten and Milgrom](https://doi.org/10.1016/0304-405X(85)90044-3) · [Greenwood and Thesmar](https://doi.org/10.1016/j.jfineco.2011.06.003)
