# III-F claim-specific sentinel adequacy

Exact finite evidence A · `iii-f-sentinel-adequacy-001`. The claim is that a positive routine effect transfers to a named deployment intervention. All eight policies have six slots. The positive routine test has size exactly 1/8 at the ordinary boundary, with independent randomization at the boundary count. The primary full path enumeration and independent binomial reference agree in all 40 cells. The gate can withhold a claim without supplying evidence for its negation. [Frozen protocol](iii-f-sentinel/protocol.md) · [Exact archive](evidence/iii-f-sentinel-adequacy-001/results.json)

## Reporting with the same budget

| Policy | Valid claim reported | Harmful omission falsely reported | Irrelevant omission with true claim reported | Blind omission falsely reported | Mixture loss |
| --- | ---: | ---: | ---: | ---: | ---: |
| Six routine | 567/1024 | 567/1024 | 567/1024 | 567/1024 | 3639/4096 |
| Reserve one | 243/512 | 243/512 | 243/512 | 243/512 | 1779/2048 |
| Reserve two | 27/64 | 27/64 | 27/64 | 27/64 | 219/256 |
| One claim-specific sentinel | 729/2048 | 243/2048 | 729/2048 | 729/2048 | 4929/8192 |
| Two independent claim-specific sentinels | 243/1024 | 27/1024 | 243/1024 | 243/1024 | 2451/4096 |
| Two copied claim-specific uses | 81/256 | 27/256 | 81/256 | 81/256 | 633/1024 |
| One generic anomaly sentinel | 729/2048 | 243/2048 | 243/2048 | 729/2048 | 5415/8192 |
| Two independent generic sentinels | 243/1024 | 27/1024 | 27/1024 | 243/1024 | 2667/4096 |

Routine evidence has the same distribution under all four omission/valid worlds. Within each split the reserved arms isolate routine power lost through reallocation. At two sentinels, target alignment retains exactly the same rejection of the harmful omission as the generic gate. It raises reporting on the true claim with the irrelevant anomaly from 27/1024 to 243/1024. Under the ordinary routine null, the two-independent-sentinel gate reports with probability 9/128. The blind omission is outside the routine null. Its exact reporting probability equals the valid-world probability for every tested policy.

Take the true-world weight to be 3/4 and harmful false-world weight 1/4, as in the registered mixture. Between one and two target sentinels the lost valid reporting probability is 243/2048 and the avoided false reporting probability is 189/2048. The extra sentinel lowers loss if the ratio of weighted false-report to true-withholding costs exceeds 9/7. The registered ratio is 4/3, so the margin is only 27/8192 loss units. The blind omission has zero weight in that mixture. Giving it positive weight changes the loss comparison, while equality of its likelihood to the valid world persists. There is no universally preferred number of checks.

## Identification and transfer

Let the entire transcript law be \(P_+\) when the target claim holds and \(P_-\) when the mechanism invalidates it. A randomized reporting rule is a function \(\delta\in[0,1]\) of that transcript. Its gap in reporting probabilities obeys
\[
|E_{P_+}\delta-E_{P_-}\delta| \le \|P_+-P_-\|_{\mathrm{TV}}.
\]
For finite transcripts, the upper bound is the sum of the positive point-mass differences, attained by reporting exactly on the positive differences. If the per-action conditional observation kernels agree under both worlds, induction over a policy's observable history gives equality of the transcript laws even when allocation and stopping are adaptive. More observations from that instrument leave the two worlds indistinguishable.

In the registered design the likelihood ratio of all passing sentinel checks under harmful versus valid is \((1/3)^k\) for \(k\) independent records. Two uses of one copied sentinel retain ratio 1/3. An independently confirmed direction is a claim about the routine environment. Transport additionally requires an intervention or an assumption whose evidence distinguishes claim-relevant alternatives. In this case a generic discrepancy is evidence of model mismatch, while a targeted discrepancy addresses the transfer claim. The distinction follows Box’s diagnostic perspective and Rothenberg’s observational equivalence. The synthetic extension standardizes slot budgets and routine size to isolate relevance and dependence. It supplies no field calibration of mechanisms, costs or utilities. [Box, model criticism](https://doi.org/10.2307/2982063) · [Rothenberg, §2](https://pages.stern.nyu.edu/~dbackus/Identification/id/Rothenberg_id_Econometrica_71.pdf) · [Earlier EPISTEME comparison](episteme-multiclaim-results.md) · [Earlier adaptive SCIENTIA study](scientia-adaptive-results.md)

Run `python -B research/iii-f-sentinel/run.py verify` and `python -B research/iii-f-sentinel/reference.py`. Both are deterministic and require no external requests. Remaining III-F work is to connect this claim-specific design to an explicitly adaptive discovery and withholding rule, with the same evidence budget and a prospective misspecification assessment.
