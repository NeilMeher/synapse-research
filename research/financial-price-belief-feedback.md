# A price can be useful and still be dependent evidence

A trader's own first signal enters aggregate orders and therefore enters the first price. The model publishes only the sign of that price relative to the anchor. With j the public opening skew and R that public report, the correct likelihood is P(X_i,R | V,j). The independent counterfactual instead uses P(X_i | V)P(R | V,j). Even when the eight first signals are independent conditional on V, R contains a transformation of X_i. Their conditional dependence is endogenous to the reporting process.

| Shared-report law, second-call rule | Brier | Gross requested lots | Unfilled lots | Price MSE, ticks² |
| --- | ---: | ---: | ---: | ---: |
| Ignore price | .21000 | 3.2000 | 1.8965 | 222.944 |
| Conditional Bayes | .14828 | 4.8701 | 4.3252 | 224.756 |
| Naive independent likelihood | .16619 | 5.9373 | 5.1311 | 224.756 |
| Square the correct odds | .16342 | 6.7387 | 6.1938 | 224.756 |

Correct conditioning improved forecasts, but there were more aligned requests and unfilled lots than under the ignore rule. Its higher error in the second clearing price comes from the resulting inventory wedge, even while the dealer retains the same fundamental valuation. Against naive conditioning, Bayes reduced both Brier loss and unfilled exposure. Yet the naive and correct rules had identical dealer fills and closing-price MSE in the shared-law arm. The cap clipped away the additional net demand. Under the beta law, naive independent updating did change executed dealer volume and raised MSE slightly. These contrasting results are expected if the link between intended and executed demand can be active or saturated. None establishes a self-sustaining crisis.

All three laws, directions and histories use the same second-call sizing transformation, 2p−1 lots. As a deliberately distorted synthetic confidence rule, squared odds produce greater requested exposure and worse calibration than the correct conditional posterior. No model weights, actual market forecasting responses, feedback inferred from trade profit or analyst interventions enter. The timing makes the observation conservative. Traders use the prescribed price summary with their own signal. The dealer sees raw first orders, and does not forget its earlier order information when the second book arrives. [Full exact metrics](evidence/reflex-endogenous-liquidity-003/study.json) · [Model](reflex-endogenous-liquidity-model.md)
