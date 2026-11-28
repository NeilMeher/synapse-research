# Multi-claim discovery, dependence and model adequacy

`episteme-dependent-multiclaim-002` · exact controls A, confirmatory synthetic computation B

The registered study evaluated 6,144 programmes, 768 per scenario. NOESIS fixed three signed claims after four discovery observations. SCIENTIA evaluated five procedures using a common cap of 32 acquired validation panels. The main contrast asked what an omnibus library gate costs when an independent sentinel exposes a real model failure while the directional predictions at other sites remain true. [Preregistered protocol](episteme-multiclaim-protocol.md) · [Manifest](evidence/episteme-dependent-multiclaim-002/manifest.json) · [Exact replayable summaries](evidence/episteme-dependent-multiclaim-002/summary.json)

## Results

| Contrast | Mean difference [95% paired interval] |
| --- | --- |
| **Primary** · True reports, gated minus full Holm, strong sentinel shift | **−0.930 per programme [−0.991, −0.868]** |
| True reports, same last 24 validation panels, gate on minus off | −0.719 [−0.774, −0.663] |
| True reports, split minus full Holm, shared well-specified library | −0.085 [−0.120, −0.049] |
| FWER, full Holm minus unadjusted, valid shared null | −4.95 percentage points [−6.48, −3.41] |
| FWER, full Holm minus unadjusted, copied null | 0, with designs agreeing in every programme |

The adequacy test flagged **762/768** strongly shifted programmes, **6/768** correctly specified programmes, and **0/768** omitted-cubic programmes. The check was sensitive to the sentinel shift and insensitive to the cubic's undiscriminating sentinel probability. In the shifted condition an ungated full Holm programme reported .939 true effects on average, split Holm .728, and gated Holm .009. All three had zero false reports there. Spending eight panels on adequacy reduced directional power, and applying the gate to the same validation records withheld additional correct claims. This does not imply withholding is never worthwhile. The loss here values correct directional findings, and a global family claim would have a different truth condition.

| Reading condition | Full Holm FWER | Unadjusted FWER | Evidence-process family FWER |
| --- | ---: | ---: | ---: |
| Independent boundary null | 2.86% | 6.90% | 2.86% |
| Shared factors within fresh rounds | 2.34% | 7.29% | 2.47% |
| Reused validation record across rounds | 85.68% | 85.68% | 85.68% |
| Mixed valid shared effects | 0.78% | 2.99% | 1.30% |

Under the registered law, the conditional information set includes the frozen selection and previous valid panel vectors. Within-round dependence leaves the per-claim binomial margins valid across independent rounds. Holm controls programme error for valid p-values, and the sequential family rule uses the union bound on valid per-claim supermartingales. Under copied data, the underlying conditional claims fail. In the separate eight-round fixed-direction exact control, Holm FWER was 1.17% independent, 1.06% shared, and 68.75% copied. This exact control uses equal directions and a different shared probability, so its copied risk need not match the simulated 85.68%.

All procedures paid for four discovery acquisitions and 32 panel slots. The gate used eight sentinel measurements, and if it passed it had 24 directional validation panels. The split control left the reserved eight untested. A copied arm could have 32 statistical uses of one distinct directional record. Programme-level FDR, power, confident false reports, withheld correct effects, distinct records, and loss are separately archived. Gate rejection is bounded by .05 for each fitted model state in the exact sentinel control. Its in-library achieved size varied by state. Directional evidence does not validate a whole family. [Holm, 1979](https://www.ime.usp.br/~abe/lista/pdf4R8xPVzCnX.pdf) · [Box, 1980](https://doi.org/10.2307/2982063) · [Sequential bounds](https://doi.org/10.1214/18-PS321)

## Phase C dossier and scientific defence

The original finite discovery study established coherent generation and distinct acquisition, prediction and decision criteria. The sequential single-claim study established that valid stopping depends on the conditional null. This follow-up connects both to multi-claim correction and an independent falsification gate at a fixed resource cost. Its strongest negative finding is that accurately detecting global misspecification can destroy correct local discoveries when a workflow applies an omnibus gate to a local scientific claim. Further work should compare a location-specific adequacy or claim-scope rule, with a calibrated measurement dependence model. [NOESIS acquisition](noesis-finite-results.md) · [Single-claim SCIENTIA and EPISTEME](scientia-adaptive-results.md) · [Transfer matrix](programme-dependency-audit.md)

To defend the result, derive why the maximum of valid component p-values controls a composite library null. Then explain why rejecting the library at one location does not imply that a directional prediction fails elsewhere. Finally distinguish copying evidence from observing several correlated channels once in each fresh round.

Node reproduced the immutable archive. The independent Python reference reconstructed the RNG, posterior selection, exact binomial and Holm decisions, capped evidence paths, losses and all five intervals at absolute tolerance \(10^{-12}\). Its first comparison exposed that JavaScript sorts integer-named properties before other fields when packing the potential-discovery response string. The reference now checks that serialization order separately from chronological acquisition and replays the original bytes. No outcome, policy or data changed. This is computational verification. Independent human research review remains pending.
