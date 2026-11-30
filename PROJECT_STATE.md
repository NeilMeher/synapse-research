# Development state

Use the latest empirical checkpoint for the current branch, results and release. Earlier sections preserve the state recorded at each milestone.

Milestones 0 and 1 have working deliverables. Milestone 2 ECHO has an executed, computationally validated first slice with human review pending. Eleven other laboratories were proposed at the v0.1.0 baseline.

| ID | Evidence | Status |
|---|---|---|
| S-001 | [Portfolio audit](PORTFOLIO_AUDIT.md) with exact public revisions. Four selected suites passed 13 tests. | Initial source audit complete |
| S-002 | [Literature](research/echo-literature.md), [model](research/echo-mathematics.md), [pilot protocol](research/echo-protocol-pilot.md), [confirmatory protocol](research/echo-protocol-confirmatory.md) | Protocol frozen |
| S-003 | Engine, schema, eight math/contract tests, [pilot artifacts](results/pilot.manifest.json) | Computationally validated |
| S-004 | [Confirmatory run](results/confirmatory.manifest.json), separate exact Python reference and checked digests | Experiments executed |
| S-005 | Static research map, interactive scenario, comparison, archive and export, results linked to actual artifacts | Implemented |
| S-006 | [Manuscript](papers/echo.md), [audit](research/echo-audit.md), release pipeline and [reproduction steps](REPRODUCIBILITY.md) | Human review pending |

## Reproduction and provenance

- Pilot `echo-pilot-001` used 400 tasks and source commit `801a459`.
- Confirmatory run `echo-confirmatory-001` used 8,000 tasks and protocol commit `f7baa9a`. The observed batch runtime was 2.94 seconds and process RSS was about 68 MB on the recorded host.
- Use `git log -1 --format=%H` for the current source revision. Generated run metadata has the full frozen commit IDs.
- Local scientific gates passed `npm test`, `npm run reference` and `npm run verify`. The static bundle passed `npm run build`. Chrome 158 local smoke checks passed at 360, 390, 768 and 1440 px, including the 503 artifact fallback. Deployment status follows the repository workflow.

## Next work

1. Independent human review of the mathematics and code. Follow the [learning checks](docs/echo-learning.md).
2. Specify a second dependence law with matched marginals and pairwise correlation, and add weight sensitivity in a new protocol before running it.
3. Establish portfolio reuse permissions and extend the shared foundation to MIRAGE and REFLEX only after defining their control and reference cases.

The first slice is open software for research and education. Use of human data, paid resources, and verified external replication would require separate work.

## Phase II · ECHO dependence milestone

The v0.1.0 archived release is the baseline. Its CI run 45879539759 passed on commit 7d0d9cc7780bf1ffebc69cfec0fb61b81063ed22 and its live confirmatory checksum matched e102516726740cf13d140c35bc35a3c5a2fa5de5de761e253a03f2ec118212ec. Local npm ci, test, reference, verify and build also passed at that baseline. ECHO v1 and v2 use separate frozen configs, protocols, run IDs and artifacts.

| Phase II gate | Evidence |
|---|---|
| Preserve v1 and audit published state | v0.1.0 tag, verified run and byte-identical v1 archives |
| Matched dependence and sharp moment bounds | [Mathematics](research/echo2-mathematics.md), independent Fraction reference and unit tests |
| ECHO 2.0 pilot and confirmatory | [Pilot](results/echo2-pilot.manifest.json), [protocol](research/echo2-confirmatory.md), [run](results/echo2-confirmatory.manifest.json) and [manuscript](papers/echo2.md) |
| ECHO 2.0 site | Matched-law explorer and archived study at #robustness |
| Review | [Internal adversarial audit](research/echo2-audit.md). Human review pending. |

The first Phase II confirmatory study used 16,000 simulations at each of six correlations and completed its local batch in 337 ms with observed RSS of 24,965,120 bytes. The main results are exact. The paired samples cross-check the calculation and provide sampling error separately.

Phase II continued through the integrated slice below. The next scientific extension to ECHO is a heterogeneous reliability and information-source model with feasible joint moments. Clustered dependence, adaptive trust and empirical LLM experiments remain open.

## Phase II · Integrated slice

The Phase II requested sequence reached CONVERGENCE. The reviewed ECHO 2.0 tag is v0.2.0 at 6cfb2ab with successful GitHub Pages deployment 45882798690 and verified live v1/v2 checksums. The next release integrates three additional versioned task families.

| Milestone | Actual output | Reproduction |
|---|---|---|
| MIRAGE v0.1 | 350-case pilot and 6,000-task confirmatory evaluation per regime. First-order accuracy was 71.97%; trained error AUROC fell from .7355 to .4894 under misleading cues. | python scripts/reference_mirage.py and node scripts/mirage.mjs verify |
| REFLEX v0.1 | 40-episode pilot and 400 paired six-round confirmatory markets. Higher impact reduced simulated error by 6.43 ticks. Reference replay checked 207 archived confirmatory fills and all balances. | python scripts/reference_reflex.py and node scripts/reflex.mjs verify |
| CONVERGENCE | 48-episode pilot and 1,200 paired confirmatory episodes across 22 arms. Both adjusted primary intervals include zero. Independent reconstruction checked 478 confirmatory fills, source moments and archived decision traces. | python scripts/reference_convergence.py and node scripts/convergence.mjs verify |
| Review | [Phase II audit](research/phase2-audit.md) with corrected pre-release issues. | Confirm no byte differences in v1 artifacts and review one witness, estimate and ledger by hand. |

The integrated pages link to all run manifests, protocols, published metrics, manuscripts and learning guides. The original ECHO controls remain available. Use the current branch's GitHub CI and deployed release.json to identify the latest revision. Human peer review is pending. Future scope includes heterogeneous/confounded cues, clustered dependence, more realistic source provenance, varied communication strength and longer-horizon market outcomes. The seven remaining labs remain proposed.

## Phase III · MORPHEUS & ALPHA DECAY

| Milestone | Actual output | Reproduction |
|---|---|---|
| Phase II preservation & audit | Verified all 21 tests, 5 Python references, and 10 manifests at `5bc45f9`; pushed `codex/phase2-integration`, `codex/phase2-mirage`, and tag `v0.3.0` to GitHub. | [PHASE2_VERIFICATION.md](PHASE2_VERIFICATION.md) |
| MORPHEUS v0.1 | 60-history pilot and 400 paired 16-step confirmatory histories across 8 architectures & 4 ablations (`K=4`). Under corruption, `provenance` beat `keyword` by `+27.39 pp` (`[25.85, 28.93] pp`, `100%` goal preservation); on clean histories, `provenance` scored `-11.61 pp` (`[-12.46, -10.76] pp`) due to static trust weighting over un-flagged `direct_observation` updates. | `python scripts/reference_morpheus.py` and `node scripts/morpheus.mjs verify` |
| ALPHA DECAY v0.1 | 40-episode pilot and 300 paired 8-round confirmatory episodes across 7 arms reusing `engine/market.mjs`. At `impact=4`, `9` vs `1` adopters reduced alpha by `-0.4100%` (`[-0.4442%, -0.3757%]`); `impact=0` control showed `-0.0012%` (`[-0.0388%, +0.0364%]`). Python replayed 1,223 confirmatory fills. | `python scripts/reference_alpha_decay.py` and `node scripts/alpha-decay.mjs verify` |

## Historical Phase III release preparation

Local verification passed 27 unit tests, all seven reference and archive suites, production build and browser smoke checks at 360, 390, 768 and 1440 pixels. Browser tests now verify the seven distinct evidence entries and both new laboratory workflows, including the MORPHEUS intervention and ALPHA DECAY scenario and round controls. The production build contains 134 checked files. The expected Pages target is this reviewed Phase III branch after passing GitHub CI.

## Phase IV · Recovered NOESIS

All ten recovered files are preserved in the verified bundle and GitHub WIP snapshot at 7670acf. Both NOESIS v1 archives pass deterministic reproduction and independent reconstruction of 400 total worlds. The null primary contrasts stay unchanged. The packaged laboratory offers an archival replay and separate bounded practice challenge. SCIENTIA is the next standalone experiment.

Phase III v0.3.1 was deployed from a9f1cb0 by [Pages run 45954910522](https://github.com/NeilMeher/synapse-research/actions/runs/45954910522). The public revision, artifact hashes and four browser widths were verified.

## Phase IV · SCIENTIA v1

The SCIENTIA pilot used 1,600 synthetic programmes. The frozen confirmation used 20,000. Unadjusted minus Holm all-null FWER was 59.06 pp with adjusted interval 57.50 to 60.62 pp. Unadjusted minus BH FDR in the smaller mixed sample was 15.32 pp with adjusted interval 14.69 to 15.95 pp. Full archive reconstruction passed. Exact normal tails changed one BH decision and reduced the FDR contrast by 0.01 pp. The audit records the failed exact-decision criterion and independently reproduced inferences. The interactive laboratory uses the archived procedure implementation. See the [audit](research/scientia-audit.md).

## Phase IV · EPISTEME, atlas and Mathematical Academy

EPISTEME completed a 200-task exploratory study and a 2,400-task confirmation. NOESIS-style predictive-mean disagreement increased correct final family claims by 4.00 pp in the closed library, adjusted interval 0.41 to 7.59 pp. It increased false proposals by 4.25 pp outside the library, adjusted interval 1.78 to 6.72 pp. Outside-library false final claims were 12.17% random and 11.50% disagreement after two independent blocks. This secondary comparison is descriptive. The full recursive Python reference, deterministic JavaScript archive verification and residual controls were run.

The atlas uses registry v1 to index twelve laboratories and ten study entries. CONVERGENCE and EPISTEME are cross-laboratory studies. The registry drives the static evidence library, asset integrity checks and atlas evidence panels. The five Academy modules have live examples for joint probabilities, calibration, the synthetic market ledger, discrete information gain and multiple testing. The remaining five laboratory proposals are AXIOM, GAME OF CIVILIZATIONS, ARTHA, ENERGIA and CHRONOS.

## Verified Phase IV release

The public site is at v0.5.0 from commit e5e40c307f07851b88721c8938802b49326b38e8. [Candidate CI 45962138534](https://github.com/NeilMeher/synapse-research/actions/runs/45962138534) and [Pages run 45962338932](https://github.com/NeilMeher/synapse-research/actions/runs/45962338932) passed. The public release metadata agreed with that commit, and all six Phase IV result files matched their local SHA-256 hashes. Chrome passed the production and public smoke suites at 360, 390, 768 and 1440 pixels plus the intentional 503 fallback. The final unit suite passed 42 of 42. Twelve documents passed the four versioned JSON schemas. All ten study families ran deterministic and independent reference checks in CI. The workflow currently emits a deprecation notice for pinned actions that target Node 20 and run on Node 24.

AXIOM has a [design checkpoint](research/axiom-design.md). The next implementation is its payoff-permutation and inverse scoring control and finite pilot. Human review is pending.

## Phase V · AXIOM exact benchmark

Phase V starts from be654087d558a79e0df11e2acfb3369cef4d5457 on codex/phase5-social-systems. AXIOM froze its exact benchmark inputs at f0fce74. The executed archive contains 20 tasks, 80 valid presentations and 40 deliberate belief-remapping controls. Zero utility, tie or equivalence failures occurred in valid views. The positional rule changed in all 40 row swaps. Improper belief remapping made 32 views inequivalent, changed 24 utility vectors and changed 16 utility response distributions. The independent Fraction reference checked all traces. The next scientific slice is a small conserved artificial barter economy with matched information treatments and a hand-calculated specialization control.

## Phase V · Conserved artificial economy

The pilot froze at 74e334d. The confirmation was frozen at 03b7373 before execution. The two runs used 120 and 800 matched worlds, respectively. The primary stress contrast for pooled minus fixed-prior delivery information was −9.61 pp in need satisfaction, 95% paired interval −9.80 to −9.41 pp. Pooled history reduced attempts and completed trades despite higher completion conditional on attempting. The exact physical balances and all aggregate estimates were independently reconstructed. The world laboratory replays the registered run and supports a separate seeded sandbox. Next validate POLIS using the same world schedule and a decision function from the AXIOM kernel.

The finite AXIOM workbench shipped in [v0.6.0](https://github.com/NeilMeher/synapse-research/releases/tag/v0.6.0). The economy candidate passed 50 unit tests and four browser widths locally, with its resource and archive checks recorded in the reproducibility guide.

## Phase V · POLIS

The two matched-policy studies used 90 exploratory worlds and 800 confirmatory worlds. The confirmation was frozen at 0205577. In the primary stress condition joint gain increased fulfillment by 9.49 pp against pooled payer gain, with paired 95% interval 9.29 to 9.70 pp. The joint and fixed-prior controls produced the same physical outcomes in every world. Fourteen agent-world observations still had lower intake under joint gain. Python independently reconstructed all results after fixing an integral-mean assertion that was accidentally exact at summary level. The original research archives were preserved. The next model comparison would vary both surplus valuation and whether payment clears only on delivery.

GitHub's hosted runners now run JavaScript Actions on Node 24. The existing immutable action pins still declare Node 20 and produce a runner notice. No operational failure was observed. A separate maintenance change can verify updated official action releases, runner requirements and commit SHAs before replacing pins. [GitHub runtime notice](https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/)

## Verified Phase V release

[AXIOM v0.6.0](https://github.com/NeilMeher/synapse-research/releases/tag/v0.6.0), [GAME OF CIVILIZATIONS v0.7.0](https://github.com/NeilMeher/synapse-research/releases/tag/v0.7.0) and [the integrated v0.8.0 release](https://github.com/NeilMeher/synapse-research/releases/tag/v0.8.0) were deployed incrementally. The current public revision is f0c9d3af0380afa957d7e87d295e3c7e5c7a160b. GitHub's exact-commit candidate run 45995010007 and Pages dispatch 45995327237 both passed. The live site serves the 13-study registry and eight Academy modules. All five new study data files and five manifests matched their local bytes. Local and live browser suites passed 360, 390, 768 and 1440 pixels. The exact AXIOM weight animation was also verified with browser reduced motion both enabled and disabled. The tracked Phase IV result files are unchanged. The continuation branch adds this deployment record as a documentation commit.

## Phase VI · POLIS 2.0

The robustness pilot and confirmation were frozen at cf82618 and 645462b. Settlement after successful delivery makes joint and payer-gain decisions exactly equivalent under matched choice draws. At surplus value 2 the prepayment benefit was 9.60 pp, and the registered delivery-minus-prepayment interaction was −9.60 pp. The new archives and both references passed. Prior archives remain immutable.

## Phase VI · ARTHA checkpoint

ARTHA executed 12 conditional comparative statics under artha-scenario-001. The ADB India's 2023 and 2024 source totals reconcile within 2.71×10⁻⁹ million USD. The official-data workbench and nine Academy modules are included in the v0.9.0 candidate. The next scientific task is to validate ENERGIA's engineering and finance accounting under explicitly hypothetical prices.

POLIS 2.0 v0.8.1 served commit `118bbb3a76a2003e5d731377de28c36c55975c7a` from Pages run [46000269749](https://github.com/NeilMeher/synapse-research/actions/runs/46000269749). The public archive digest and browser suite at 360, 390, 768 and 1440 pixels matched.

## Phase VI · ENERGIA checkpoint

ENERGIA ran energia-scenario-001. The independent reference matched six complete annual schedules, 59 sensitivity points, project NPV break evens and both bounded decision sets. The baseline shows project NPV −$648,033 and a year-five uncovered payment of $60,064 after the reserve. A single all-equity option satisfied the registered design constraints despite negative NPV. The v0.10.0 candidate adds the public terminal and Academy energy and finance modules. Next, verify the independent NEXUS procurement-to-final-demand bridge.

## Phase VI integrated checkpoint

NEXUS executed nexus-scenario-001 after independent validation of both input labs. All four engineering–finance–production bridges, supplier links, and accounting vectors were reproduced independently. The frozen capital bill is $1.936m, including $896,000 of explicit accelerator imports. Higher stipulated domestic equipment sourcing raises domestic gross output from $1.209m to $1.565m. Changing the cooling assumptions reduces modeled annual facility energy by 50.22 MWh without changing the capital demand vector. The initial Phase VI scope now adds 12 Academy modules and 17 evidence entries in the v0.11.0 candidate. The next scientific milestone is the [CHRONOS source checkpoint](research/chronos-source-checkpoint.md).

## Phase VII · CHRONOS milestone

The Phase VII/VIII branch started from v0.11.0, `a1c02c48708d09e66200a818cfe78a440f374c9d`. CHRONOS executed chronos-scenario-001 after its design freeze at `9cb494d`. The independent reference reproduced 102 values, 18 spans, nine association pairs, four conditional scenarios and five exact synthetic cases. Historical causal estimation is withheld for incompatible geography, missing comparable outcomes and missing comparison units. The v0.12.0 candidate adds the validated historical workbench, and the next development task is typed knowledge graph, search, evidence catalogue and Academy consolidation.

## Phase VIII integrated checkpoint

The registry now drives the 12-laboratory atlas, 18-study catalogue, documented finding classifications, deterministic search and 16 Academy lessons. Historical figures and the teaching data have different scope. Further empirical work and external reviewer verification remain pending. The default release branch is `codex/foundation`, restricted by the existing Pages environment. The stable release metadata and shared release notes record exact validated revisions.


## First empirical checkpoint · 2026-11-28

| Checkpoint | Evidence and status |
| --- | --- |
| Baseline | v1.0.0 `775c78a`, clean local checkout, release and Pages verified, 80 baseline JavaScript tests passed. |
| Model access | Pinned local SmolLM2-135M-Instruct Q4_K_M and llama.cpp b12823 checksums, development runs and resource estimates recorded. Zero additional expense. |
| Protocol | MIRAGE frozen at `3221e08` before pilot. 8 development, 8 calibration, 64 pilot items independently validated. |
| Experiment | `mirage-empirical-pilot-001`, archive at `5aed77e`. 128 genuine responses, 116 scorable, 12 neutral abstentions. 52 Brier pairs. |
| Independent checks | Task solutions and rational Brier, accuracy, confidence, and calibration checked with separate code. Human review is pending. |
| Site | Empirical Observatory with paired outcomes, calibration, risk-coverage plots and raw response inspection. Results link from atlas, library, Academy and synthetic MIRAGE. |
| Next | Short counterbalanced MIRAGE mechanism study for constant-position response and conditional-probability missingness before ECHO. No ensemble has been evaluated. |

[Pilot report and links to archives](research/mirage-empirical-results.md)


## Empirical Phase II · 2026-11-28

| Work | Evidence |
| --- | --- |
| Starting point | Clean `codex/v2-empirical-intelligence`, v1.1.0 `64c76d1`, live release and GitHub tag confirmed. |
| Audit | Reconstructed original answer, position, confidence and family distributions without changing its archive. |
| Development | 36 genuine responses, all scorable, stored separately. |
| Frozen study | `mirage-empirical-robustness-002`, protocol `22c5d8b`, archive `813052b`. 512/512 scorable. |
| Finding | Primary difference −0.02217, 95% interval −0.08851 to +0.04096. Letter bias persisted. Reordering equivalent grammar changed zero of 128 paired raw outputs. |
| Site | Response-bias matrices, matched cue effects and recorded permutation replay, linked from the Observatory. New experimental design and measurement-bias Academy lesson. |
| Blocker | Qwen candidate not yet evaluated. Obtain authorization for 491 MB and recheck host memory. ECHO prerequisites remain open. |

[Execution results](research/mirage-robustness-results.md)


## Empirical Phase III · 2026-11-28

| Work | Evidence |
| --- | --- |
| Baseline | v1.2.0 tag, Pages, review branch and local HEAD agreed at `230e46a`. Prior archives are intact. |
| MIRAGE 003 | 512 exact matched requests and 12 disjoint capability controls prepared. Qwen download authorization and a safe runtime configuration are pending. |
| MIRAGE 004 | Protocol `35e2a14`. Archive `36733d1`. 192 genuine outputs, 183 scorable, nine abstentions, no infrastructure failures. |
| Result | A selection fell 26.25 pp comparing T=0.7 with T=0.3. Accuracy stayed 23.75%. The registered ECHO reasoning gate failed both accuracy criteria. |
| Backend | Portable Vulkan detected the GTX 1650. Four SmolLM2 development probes with mixed startup and latency results are preserved separately. |
| Site | Actual decoding replay, comparison tables, distribution explorer, prepared Qwen record and a response-distributions Academy lesson. |
| Next | Obtain authorization, freeze Qwen capability route, measure 12 controls and check memory before the matched run. |

[Full results](research/mirage-decoding-results.md)


## MIRAGE 003 · Qwen continuation · 2026-11-28

| Checkpoint | Result |
| --- | --- |
| Baseline | Clean v1.3.0 `3022959`, tag and public revision independently checked. |
| Artifact | Pinned official Qwen 491,400,032-byte Q4_K_M, exact SHA-256 and Apache-2.0 verified. |
| Resource safety | Mapped startup stopped at 648.81 MiB. Non-mapped Vulkan passed unchanged guards and peaked at 343.10 MiB. |
| Development | 12 genuine scorable outputs. Five correct. Retrieval and remapping both 0/2. |
| Research gate | Failed prespecified capability thresholds. Zero of 512 matched Qwen requests; ECHO remains unexecuted. |
| Next | Obtain bounded same-split predictions from two DataDecide checkpoints before a separately registered objective-correctness analysis. |

[Actual development evidence](research/mirage-qwen-capability-results.md)

## Empirical Phase IV · ECHO public-archive studies 001 and 002 · 2026-11-28

| Work | Evidence |
| --- | --- |
| Baseline | v1.3.1 tag, production branch, Pages and local HEAD agreed at `88f5011`. |
| Data | 22 pinned files, 101,539,044 bytes, 7 configurations from 5 families. One physics item and its 7 predictions were excluded for duplicate option text. |
| Aligned evidence | 2,142 questions, 2,132 source groups, 14,994 genuine archived predictions. No new inference or paid resources. |
| Freeze | Protocol at `fb0c976`, calibration selections at `eefce10`, held-out archive at `032cd14`. |
| ECHO 001 | Strict majority 44.23% versus 71.88% for calibration-selected Qwen3.5-9B. Difference −27.65 pp with 95% paired interval [−30.45, −24.91]. All seven failed on 144 of 1,074 held-out items. |
| ECHO 002 | Enumerated 35 trios and 21 quintets. Complementarity and direct methods repeated the accuracy-selected subsets. Distinct-family quintet +0.56 pp with a descriptive interval [−1.02, +2.15]. |
| Next | Verify English, Hindi and Marathi source-aligned option maps before opening multilingual results. Independent human review is pending. |

[Manuscript](papers/echo-public.md) · [Protocol](research/echo-public-protocol.md) · [Audit](research/echo-public-audit.md)

## Second-generation ECHO and MORPHEUS checkpoint

| Work | Validated evidence |
| --- | --- |
| Baseline audit | Twelve laboratories, 18 foundational study entries, 31 historical computational and 20 empirical output hashes verified. |
| ECHO Hindi | 806 aligned pairs, 402 withheld Hindi outcomes in 399 groups, six compatible model configurations. Hindi minus English strict-majority accuracy −29.85 pp [−34.75, −25.00]. |
| Selective consensus | Fixed quorum, fallback and reliability policies, matched question support, agreement-only Brier and utility comparisons independently verified. The comparison combines language, translation and extraction. |
| Heterogeneous bounds | All 128 states used. Three fixed triples tightened calibration majority bounds to 29.28–62.62%. Thirty-six exact endpoint certificates checked. |
| MORPHEUS trust | In 480 histories per arm, rolling versus fixed age-adjusted trust gave +29.43 pp during the source failure and −13.75 pp after restoration. |
| Scope | ECHO consolidation complete at this checkpoint. MORPHEUS dynamic trust is the first completed second-generation cognition investigation. Independent human review and bilingual review are pending. |
| Access | 190,665,205 of 250,000,000 authorized public research bytes used. No new model downloads or inference. |

[Register](research/second-generation-register.md) · [Hindi](research/echo-hindi-results.md) · [Bounds](research/echo-moments-results.md) · [MORPHEUS](research/morpheus-trust-results.md)

## Phase B checkpoint

| Study | Evidence | State |
| --- | --- | --- |
| MIRAGE M1 | [Measurement synthesis and estimand register](research/mirage-measurement-synthesis.md) | Completed retrospective archive replay, 896 requests and four separate device probes, zero new inference |
| MORPHEUS 3.0 foundations | [Adaptive trust mathematics and exact fixtures](research/morpheus-adaptive-mathematics.md) | 31 independently checked finite cases and two exact information examples |
| AXIOM decision foundations | [Thresholds, utility scale and value of information](research/morpheus-adaptive-mathematics.md#4-trust-evidence-and-decisions) | Exact decision examples and derivations, strategic interaction experiment pending |
| Integrated architecture | [Theory links and verification assumptions](research/morpheus-adaptive-mathematics.md#5-verification-and-transfer) | Mathematical and website connections implemented, joint experimental intervention pending |

The follow-on branch checkpoint completed [adaptive-trust development](research/morpheus-adaptive-development.md) with 80 environment-history pairs and 30,720 independently replayed decisions. It also checked [12 two-round AXIOM policy cases](research/axiom-delayed-trade.md) with exogenous reliability. These are synthetic development and finite mathematical evidence respectively. The held-out adaptive benchmark, strategic counterparty and integrated empirical study remain open.

## MO2 confirmatory cognition milestone

Completed `morpheus-adaptive-reliability-confirmatory-002`. The sole primary burst comparison was −5.69 points [−6.29, −5.09] for corrected EWMA versus corrected cumulative estimation, using 384 paired 64-step histories. The matched memory-by-correction interaction was −0.71 points [−1.14, −0.29]. Stationary degradation and excess restoration loss versus fixed trust remain visible. Corrected EWMA also incurred more burst-history loss than naive EWMA. The exact chance-audit control separates model-based trust changes from information in the observed bits. [Frozen protocol](research/morpheus-confirmatory-protocol.md) · [Results](research/morpheus-audit-confirmatory-results.md)

## Phase B cognition completion

MO2, the AXIOM strategic commitment fixture and the registered exact belief-dynamics experiment meet the bounded cognition stopping point. The integrated study tested audit delay and dependence, calibration and decision loss as separate outcomes. Later transfers require calibration of source and audit laws, and relaxation of the buyer's commitment assumption. Phase C starts with a finite coherent NOESIS discovery model. [Cognition evidence and owner defence](research/belief-dynamics-results.md)

## Phase C finite scientific discovery

- Corrected NOESIS uses coherent Bernoulli observations and disjoint measurement and evaluation domains. Six acquisition policies, 384 traces and 320 potential-outcome cells were independently evaluated. The registered focal loss difference was exactly zero. Its misspecification and ranking reversals are archived. [NOESIS results](research/noesis-finite-results.md)
- SCIENTIA checked 1,024 browser-side stopping paths and exactly reproduced the matched-budget test. Unadjusted repeated looks raised the null rejection rate. The evidence process controlled it under the declared conditional null with reduced power. [Sequential results](research/scientia-adaptive-results.md)
- The linked EPISTEME calculation tests fresh sign claims after NOESIS selection and scores gated AXIOM action. The 3+9 duplicate-boundary control yields 50% false reports when the conditional null is violated. Independent human review, multi-claim confirmation, library expansion and external replication remain pending.

## Completed Phase C multi-claim checkpoint

Five procedures compared 6,144 programmes with frozen discovery selection, explicit observation dependence and equal paid panels. Full Holm FWER was 2.34% under valid shared panels and 85.68% under copied panels. The omnibus gate detects the sentinel shift but loses valid local discoveries, and the cubic inadequacy escaped detection. The [dossier](research/episteme-multiclaim-results.md) and [scientific transfer matrix](research/programme-dependency-audit.md) record scope and reproducibility. Human review remains pending.

## Phase D conserved institution

The institutional checkpoint separates effort, transit, transaction selection and verification. Equal-cost independent audit access restored the damaged supplier's trade share by 40.38 points [37.68, 43.07]. Total modeled welfare rose with heterogeneous individual incidence. Repeated copies changed weighting without adding independent evidence. Full resource validation and exact abandonment controls are complete. [Results](research/institutional-trust-results.md)

## Phase E market information and capacity

The matched Phase E checkpoint compares 384 synthetic episodes with 23 arms. Shared signals increased mean absolute closing-price error by 0.451 ticks [0.285, 0.618]. At fixed headcount, increasing adopters' capital from 25% to 50% lowered net marked return by 166.84 basis points [145.95, 187.73 lower]. At fixed total capital, concentration reduced the incremental effect of dependence by 0.072 ticks [0.010, 0.134 lower]. Each ledger conserves inventory and cash including fees. Phase C is public as v1.7.0. Phases D and E are research checkpoints with evidence class B. Human review and external validation remain pending. [Market results](research/market-fragility-results.md) · [Public release](https://github.com/NeilMeher/synapse-research/releases/tag/v1.7.0)

## Phase F conditional infrastructure checkpoint

Independently reproduced eight layouts and 56 rack candidates. The efficient design supports five whole racks with negative project NPV and positive modeled domestic value added. A grid upgrade leaves five racks because capital binds, and the domestic electrical procurement cap leaves two. Four replacement comparisons prefer keeping aged equipment under the registered assumptions. CHRONOS has matched national observations and zero eligible corridor treatment–outcome rows. [Results, limits and source audit](research/infrastructure-capacity-results.md)

## Programme evidence and publication status

The claim register covers all twelve laboratories and four integrations. The reproducibility audit checked all 74 archived outputs and 13 explicit newer protocol freezes. The monograph has an evidence-linked outline and a completed technical synthesis section. The proposed discovery, dynamic trust and empirical methodology drafts remain research-stage candidates. The programme checkpoint is provisional while claim-specific adequacy and measurement validity remain open. Historical causal effects and real site validation remain behind their own data gates. [Provisional manifest](research/programme-checkpoint.json) · [Claim ledger](research/claim-ledger.json) · [Monograph outline](research/monograph-outline.md)

## Programme III-A institutional checkpoint

A 4,096-world primary comparison found +0.0854 discounted buyer units [0.0473, 0.1235] for history-dependent placement against the best fixed slot at equal paid verification. The masked timing contrast and the four-policy timing interaction delimit the information claim, and the no-inspection planner beat mandatory inspection in recovering-regime buyer payoff and welfare. The companion exact grid separates working capital, continuation incentives and two-buyer public information. All 6,400 worlds and 1,248 commitment options were independently checked. The formal programme freeze remains provisional. [Dossier](research/institutional-v3-results.md)


## Programme III-A.2 · Exact institutional continuation

At matched cost 0.25, buyer 1 prefers enforceable effort verification (4.6000 vs 4.5000 with none and 4.2500 with transit). Transit gives greater welfare (11.7250 vs 10.9750 effort and 10.0625 none). An announcement alone did not change effort. Discretion does not support the report-contingent renewal. No delivery/transit renewal map induces work at the registered price. A higher installment and a biased prior are explicit boundaries. The Class A institutional milestone is complete, with a research-stage manuscript outline. No III-B investigation has begun. [Results](research/institutional-continuation-results.md)


## Programme III-B · Matched-moment execution and strategic adoption

REFLEX 003 is Class A exact. Tight dealer inventory rejects 2.16105 versus 2.14516 lots under the two matched joint laws, with zero under deep liquidity and a ranking reversal across centered widths. ALPHA DECAY 003 computes all unilateral access deviations and shows different pure equilibria when the cap or revelation changes. CONVERGENCE's bounded second-call game checks price-conditioned belief, duplicated evidence and net dealer execution. Field validation and human scientific review remain pending. [Financial results](research/reflex-endogenous-liquidity-results.md) · [Synthesis](research/financial-v3-dossier.md)

## Worker provider recovery · 29 November 2026

The local runner verified three exact zero-price OpenRouter routes and two publicly advertised NVIDIA Build trial endpoints. Host access still requires the corresponding key, and direct NVIDIA additionally requires verified trial-only entitlement. No authenticated dispatch occurred. OpenCode's existing HTTP 429 and cooldown through 30 November at 05:30 IST were preserved. The units pilot is pending. The bounded synthetic one-rack investment contract is approved and its two proposal tasks are queued behind pilot acceptance. The exact boundary checks are preserved separately from worker prompts. Programme III-B.2 remains the next dedicated finance investigation. Zero additional spending and no research-data acquisition. [Provider recovery evidence](research/worker-reports/provider-recovery.md) · [Approved contract](research/specifications/iii-c-investment-worker-contract.md)

## NVIDIA worker pool and III-C acceptance · 29 November 2026

Accepted the real OpenRouter Lightning units pilot after exact recomputation and worktree verification. Reviewed ten direct NVIDIA candidates. Nine have public free prototype documentation consistent with their canonical IDs, and Bolt is held until the documented staging ID and authenticated listing agree. Direct NVIDIA Lightning already passed its smoke. Additional direct inference requires the owner's authenticated trial session. Both investment tasks are dependency-ready with different-family selection. The exact threshold for a perfect verification fee equals the smaller of the expected positive and negative buy payoff magnitudes. The prospective comparison registers eight exact and nine invalid-input cases. [Model evidence and receipts](research/worker-reports/nvidia-worker-pool.md) · [Boundary and acceptance](research/specifications/iii-c-first-investment-boundary.md)

## Worker repair and exact III-C investment closure · 29 November 2026

The Ultra receipt reached the 2,048-token cap, but its old diagnostic omitted the returned model and finish reason. The NVIDIA Kimi and GLM receipts omitted the transport failure category. The runner now records those facts and checks task-specific output ceilings and changed-request recovery. The OpenRouter key was unavailable for the repaired attempt, so the one-rack implementation and separately derived exact reference were completed locally. Both passed all 17 frozen acceptance cases and agreed on 648 additional grid cases and the full-support sixteen-state check. The break-even verification fee in the two-state example remains 3/2. No additional inference or spending. Programme III-B.2 remains the next dedicated finance investigation. [Scientific review](research/investment-iii-c/review.md) · [Execution evidence](research/worker-reports/worker-execution-repair.md)

## Verified worker implementation and integrated III-C investment · 29 November 2026

Nemotron Super VL produced the approved whole-rack cap kernel through the free OpenRouter route. Source scope, hash and deterministic acceptance passed. The integrated eight-state study now couples physical and capital constraints, source choice, workload concurrency and exact two-sector producer accounts before comparing blind and verified plans. The alternative mode raises the break-even information fee from 0 to 1/2. At the registered 1/2 fee it ties the best blind commitment. The second implementation reproduced all outputs by enumerating 15,552 two-source contingent policies and 256 local-only policies. This is synthetic scenario evidence. The direct NVIDIA Kimi response-header timeout used the last rolling-day slot, and the independent domestic ledger task remains approved for the next eligible model. No additional expenditure. Programme III-B.2 remains the next dedicated finance investigation. [Study](research/iii-c-integrated/review.md) · [Worker receipts and queue](research/worker-reports/final-activation.md)

## Kimi stream transport review · 29 November 2026

NVIDIA documents JSON and SSE for Kimi. The earlier receipt shows a timeout waiting for response headers and cannot establish whether streaming would have completed. Implemented the Kimi-only SSE profile with bounded timeouts and verified it using the existing synthetic fixture offline. No live rerun was dispatched. The NVIDIA window was at four launches, and Kimi had already used both smoke attempts. The approved III-C domestic-ledger task and Programme III-B.2 remain on the existing roadmap. [Kimi streaming review](research/worker-reports/kimi-streaming.md)

## Mistral profile and domestic-ledger acceptance · 29 November 2026

Prepared the NVIDIA Mistral JSON worker profile and verified the public free prototype listing. The shared window was at four launches, so no authenticated call or inference was dispatched. The independent domestic-ledger task remains ready for a passing smoke. Eight exact reference cases, including four procurement accounts, and ten malformed inputs are registered for proposal review. The frozen III-C results and Programme III-B.2 remain in the research programme. [Activation record and verifier](research/worker-reports/mistral-activation.md)

## III-C first master-directive batch · 29 November 2026

Three frozen exact studies now cover imperfect verification, matched supplier failures and imported production inputs. The binary action-switch threshold is 21/23 in the inherited rack scenario, and the quarter-fee threshold is 22/23. Perfect concurrency alone has zero decision value. The split-order contrast reverses under complementary workload returns. The accounting companion separates gross output from value added at fixed spend. The approved domestic interface passed locally while the separate Mistral verification remains queued. Two zero-price Super VL attempts produced no valid proposal and both receipts are preserved. The public v1.10.0 revision was checked against live Pages and GitHub. [Dossier](research/iii-c-first-batch-dossier.md) · [Master roadmap](research/master-roadmap.md)

## Programme III-C temporal service

Protocol `ed87fcf` and the independent verifier reconcile 48 schedules and 72 investment cases. Aggregate time pooling yields three false positives and six investment choice reversals. One free Super VL proposal failed the valid empty-input test and is preserved. NVIDIA trial was at 4/4 requests. Scope, bounds, and the publication gate are in the [temporal dossier](research/iii-c-temporal-dossier.md).

## Verified release and first III-B.2 tranche

v1.11.0 is published and Pages serves the exact release commit. The separately branched III-B.2 exact call finds local multipliers 1/2, 1 and 3/2 under matched legacy exposure changes, and 1/2 in the high-exposure fixed-depth control. Independent active sets and quotient series agree, and accepted Super VL code is used for the symmetric cash subroutine. [Dossier](research/iii-b2-strategic-dossier.md) | [Master roadmap](research/master-roadmap.md)

## NVIDIA credential and inference accounting

On 29 November 2026 the worker inherited an NVIDIA credential. The read-only authenticated catalogue returned HTTP 200 and listed Mistral, GLM and MiniMax. Their free prototype listings passed the public route check. Catalogue visibility records no live model qualification. The rolling guards now exclude only NVIDIA catalogue or account failures whose receipt confirms zero inference requests. Dispatched and unresolved attempts remain counted and provider cooldowns still apply. All 34 worker tests passed. Four actual inference attempts filled the rolling day, so no inference ran and incremental expenditure was zero. The first local slot opens at 17:03:46 IST on 30 November, barring a cooldown or intervening use. Mistral remains the first candidate for the approved domestic ledger.

## NVIDIA cap expansion and hard collateral checkpoint

The owner authorized the local 30-per-day, 5-per-minute and one-concurrent limits. All prior receipts and provider cooldowns are retained. All 36 worker tests passed. Four direct trial attempts ran. Mistral qualified on the adjusted text-parts smoke and was assigned the bounded III-B.2 cash task, which hit its completion cap. Kimi timed out before headers on the single explicitly authorized retest. No generated candidate was staged. The [worker report](research/worker-reports/nvidia-budget-expansion.md) records the outcomes, trial-only scope and cost telemetry limits.

The [hard-collateral comparison](research/iii-b2-hard-collateral-dossier.md) is independently replayable over 60 synthetic markets and 27 capital paths. At the matched anchor and legacy exposure 18, the below-anchor local multiplier is 5/9 and the above-anchor multiplier is 3/2. Continue by freezing an explicit rights-reallocation price or alternate clearing rule at the same cap. No public release was made.

## III-B.2 negotiated rights and dealer pricing

The registered asymmetric bargain at capital 3 restores half a credit of welfare. Rights-price pass-through 16/81 gives the neutral binding-region threshold, with a 5/9 multiplier at zero and 101/36 at full pass-through. At capital 4 and no pass-through the below and above multipliers are 5/9 and 40/27. The new exact dealer-led quote experiment holds quantity and welfare fixed at its binding anchor and raises the multiplier from 5/9 to 61/9. See the [research dossier](research/iii-b2-rights-and-liquidity-dossier.md) and [worker record](research/worker-reports/iii-b2-rights-workers.md). The next tractable gate is a costly technology entry-and-withdrawal game under matched dealer pricing. No public release was made.

## III-B.2 adoption and sequential quote inference

The adoption study uses binary renewal under matched funding-price and dealer-led rules. At fee 1/16 one adopter is privately stable while two maximize welfare. At fee 5/128 the equilibrium selection crosses a jump of -35/32 at the B=18 anchor. The B=36 adverse path ends at nonpositive capital. The sequential price experiment holds capital fixed and checks 384 latent tape histories with heterogeneous precision and higher-order dependence. Naive quote independence increases error in all six cases. See the [dossier](research/iii-b2-adoption-and-inference-dossier.md) and [master roadmap](research/master-roadmap.md). No public release was made.

MiniMax and GLM passed their trial-only smokes. Both assigned reference tasks timed out awaiting response headers. The local deterministic references completed verification, and provider receipts were preserved. [Worker record](research/worker-reports/iii-b2-adoption-workers.md)

## III-B.2 final bounded financial scope

The wealth tree reconciles 312 exact environments, 20,178 deviations and 37,094 evaluated branches. An independent read-only check verifies 2,870 selected settlement rows. In a separately registered near-fee case, favourable cash settlement creates affordability with probability 3/8 under funding pricing and 1/2 with dealer-led pricing. The wallet reset removes both crossings. Six primary-grid cases reverse initial rank through differential fees. The complete synthetic dossier defines the contribution and outside review gates. [Synthesis](research/iii-b2-financial-synthesis.md)

## III-D public freight source concordance

The bounded historical comparison identifies reported starts for both named sections and reconciles the 16 monthly network train-count observations in the operator’s 2021–22 report. Two months differ across the operator’s reporting vintages. The reviewed sources yield zero repeated comparable pre-opening observations and zero eligible untreated donors. Close the public-source causal branch descriptively. The v1.12.0 financial release is publicly verified at commit `9054a88cadb7b375b4c735eaac6f8e391fa9b610`. [Source concordance](research/iii-d-freight-source-concordance.md) · [Verified release](https://github.com/NeilMeher/synapse-research/releases/tag/v1.12.0)

## III-E cognition and measurement

The registered exact comparison and its independent reference verified all panel likelihood and decision rows, 45 source-versus-world audit cases and 31 hidden-state response histories. The internal 12-request feasibility study opened its evaluation gate. The held-aside instrument yields no discriminability estimate. Trial material stays in the private receipt area. This checkpoint closes the scoped measurement work and leaves a suitably powered capable-model confirmation open. [Dossier](research/iii-e-cognition-dossier.md)

## III-F first exact comparison

Synthetic claim-targeted sentinels improved separation from a specified harmful omission and preserved true claims under the irrelevant anomaly relative to generic checks. Copied checks do not compound evidence. A blind omitted mechanism remains observationally equivalent to the valid case. All 40 reporting cells independently checked. v1.13.0 remains the public III-D/III-E release at `1a0a57da3b39c1790d524a8593c780960699c70b`. [III-F local result](research/iii-f-sentinel-results.md) · [Public release](https://github.com/NeilMeher/synapse-research/releases/tag/v1.13.0)

## III-F adaptive verification closure

The immutable prior sentinel comparison replayed exactly. The 12-slot adaptive design checked 243 contexts and 28 policy cells with an independent rational reference. The nominal loss benefit over uniform reverses when the harmful omission shares the valid audit law. Hosted scoring did not produce an accepted candidate. [Dossier](research/iii-f-adaptive-dossier.md) · [Worker comparison](research/worker-reports/iii-f-worker-evaluation.md)

## Programme III-G and IV final preparation

The mathematical menu and transcript fixtures reproduce independently. The final package provides two defensible manuscript candidates, the monograph, a claim-ledger audit and a specialist objection matrix. Prior archives and draft history are preserved. Review and journal submission remain pending. [Monograph](research/final-monograph.md) · [Review package](research/final-review-package.md)
