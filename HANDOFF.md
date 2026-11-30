# Cross-Agent Handoff (`HANDOFF.md`)

**Updated:** 2026-11-27  
**Current continuation** · codex/phase5-social-systems

Use the latest empirical checkpoint at the end for current execution and deployment. The Phase III handoff below records the state Antigravity left for Codex.

---

## 1. Historical repository and branch state

- **Authoritative Workspace:** `c:\Users\neilm\Documents\Codex\2026-11-25\i-want-to-build-which-can\itihasa\.tools\synapse-phase2`
- **Origin URL:** `https://github.com/NeilMeher/synapse-research.git`
- **Starting Branch (from Codex):** `codex/phase2-integration` at `5bc45f937f468c0e2465dee15f148f54ae069a8f` (`v0.3.0`)
- **Current Phase III Branch:** `antigravity/phase3-integration`
- **Backup Bundle (outside repo):** `C:\Users\neilm\.gemini\antigravity\brain\bb8ad985-a321-405c-a10b-c6550fb89d1c\scratch\synapse-phase2-5bc45f9.bundle` (verified with `git bundle verify`)

---

## 2. Work Inherited from Codex & Recovered

Antigravity recovered the local Phase II workspace where `codex/phase2-integration` (`5bc45f9`, version `0.3.0`) was 8 commits ahead of GitHub (`6cfb2ab`, `v0.2.0`).
- **Preserved Codex commits:** `590cd12`, `8e2789d`, `03d7e47` (MIRAGE), `c58a902`, `1c6c4ba` (REFLEX), `da04837`, `7b068ad` (CONVERGENCE), `5bc45f9` (Phase II integrated release).
- **Published to GitHub:** Pushed `codex/phase2-integration`, `codex/phase2-mirage`, and annotated tag `v0.3.0` (`5bc45f9`) to `origin`.

---

## 3. Work Completed by Antigravity

1. **Phase II Forensic Audit (`PHASE2_VERIFICATION.md`):** Verified all 21 unit tests, all 5 Python reference checkers, all 10 experiment manifests/hashes, and `npm run build` (97 files).
2. **MORPHEUS v0.1 (`engine/memory.mjs`, `engine/morpheus.mjs`, `apps/web/morpheus.html`, `papers/morpheus.md`):**
   - Bitemporal record schema (`eventTime` vs `ingestionTime`), source provenance, revision (`supersedes`), and contradiction tracking.
   - 8 memory architectures + 4 ablations across 400 paired 16-step histories (`K=4`).
   - **Key finding:** Under corruption, `provenance` beat `keyword` by `+27.39 pp` (`[+25.85, +28.93] pp`, `100%` goal preservation). On clean histories, `provenance` scored `-11.61 pp` (`[-12.46, -10.76] pp`) because static `verified_correction` trust weights outweighed `eventTime` recency on un-flagged `direct_observation` updates (explicitly reported negative trade-off).
3. **ALPHA DECAY v0.1 (`engine/alpha-decay.mjs`, `apps/web/alpha-decay.html`, `papers/alpha-decay.md`):**
   - Reuses `engine/market.mjs` (`REFLEX`) integer accounting with matched total trader capital (`960,000` cash, `96` assets).
   - 300 paired 8-round episodes across `1, 3, 6, 9` adopters, `3`-adopter concentrated capital (`75%` share), and `impact=0` control.
   - **Key finding:** At `impact=4`, `9` vs `1` adopters reduced alpha by `-0.4100%` (`[-0.4442%, -0.3757%]`), while `impact=0` control showed `-0.0012%` (`[-0.0388%, +0.0364%]`), proving endogenous price impact drives the decay.
4. **Website & CI Integration:** Updated `apps/web/map.mjs`, `apps/web/library.html`, `scripts/build.mjs`, and `.github/workflows/checks.yml`.

---

## 4. Known Blockers & Unfinished Scope

- **GitHub Pages Deployment:** `https://neilmeher.github.io/synapse-research/` is currently still serving `v0.2.0` (`release.json` returns 404) because `.github/workflows/checks.yml` gates `deploy_pages` behind a manual `workflow_dispatch` input (`deploy_pages: true`), and `gh` CLI is not installed locally. Trigger `ECHO verification` workflow manually in GitHub Actions with `deploy_pages: true` to publish the latest build.
- **Local Playwright Binary:** `node tests/browser-smoke.mjs` requires `npx playwright install chromium` locally (runs automatically in GitHub Actions CI).
- **Remaining Proposed Laboratories (7 of 12):** `NOESIS`, `SCIENTIA`, `AXIOM`, `GAME OF CIVILIZATIONS`, `ARTHA`, `ENERGIA`, `CHRONOS`.
- **Website & Academy Enhancements:** Expand the interactive mind map with zoom/pan/focus mode/guided journeys and build the structured Mathematical Academy section.

---

## 5. Historical Phase III continuation instructions

1. Verify clean state: `git status`, `npm test`, `npm run verify`, `node scripts/morpheus.mjs verify`, `node scripts/alpha-decay.mjs verify`, `npm run build`.
2. Trigger GitHub Actions `workflow_dispatch` (`deploy_pages: true`) via GitHub UI or `gh workflow run` to update `https://neilmeher.github.io/synapse-research/`.
3. Next scientific milestone: Implement **NOESIS** (controlled hidden-law discovery) or **SCIENTIA** (workflow reliability & preregistration), or expand **MORPHEUS** (adaptive provenance + ECHO/MIRAGE cross-lab study) under a new frozen protocol.

## Phase III release preparation

Local verification passed 27 unit tests, all seven reference and archive suites, production build and browser smoke checks at 360, 390, 768 and 1440 pixels. Browser tests now verify the seven distinct evidence entries and both new laboratory workflows, including the MORPHEUS intervention and ALPHA DECAY scenario and round controls. The production build contains 134 checked files. The expected Pages target is this reviewed Phase III branch after passing GitHub CI.

Phase III v0.3.1 was deployed from a9f1cb0 by [Pages run 45954910522](https://github.com/NeilMeher/synapse-research/actions/runs/45954910522). The public revision, artifact hashes and four browser widths were verified.

## Phase IV recovery through SCIENTIA

The recovered input snapshot is archived at 7670acf on [wip/phase4-recovered-archive](https://github.com/NeilMeher/synapse-research/tree/wip/phase4-recovered-archive). Phase III is tagged v0.3.1. NOESIS v0.4.0 is available on Pages from 4dba5a1 through [run 45956303714](https://github.com/NeilMeher/synapse-research/actions/runs/45956303714). Both original NOESIS result hashes were verified against public assets.

The standalone SCIENTIA implementation, frozen studies and lab are on codex/phase4-recovery. Run both commands in REPRODUCIBILITY.md. Its archived approximation changes one audited BH decision relative to erfc. The results and pre-run protocol are immutable. Follow the scientific gates documented for each new study. No independent human review has been completed.

## Phase IV public continuation

SCIENTIA v0.4.1 was built from b232fd3 by [Pages workflow 45958470019](https://github.com/NeilMeher/synapse-research/actions/runs/45958470019). The public release.json showed that exact revision. EPISTEME's independently reconstructed pilot and confirmation are archived in results. Its confirmatory design was frozen at b2a193d before execution. The Phase IV final release adds EPISTEME, the registry-backed atlas and Mathematical Academy.

Use the Pages release metadata and GitHub Actions to confirm deployed revision and verified jobs. For scientific continuation, begin AXIOM with a small game-theoretic consistency benchmark using equivalent payoff structures and explicit utility assumptions. See ROADMAP.md for dependencies. Human review of the protocol and manuscripts remains pending.

## Phase IV continuation checkpoint · superseded by Phase V below

The deployed release is [v0.5.0](https://github.com/NeilMeher/synapse-research/releases/tag/v0.5.0) at e5e40c3. The [release metadata](https://neilmeher.github.io/synapse-research/release.json) and [Pages run 45962338932](https://github.com/NeilMeher/synapse-research/actions/runs/45962338932) identify the shipped revision. All four live browser widths and six public Phase IV JSON downloads passed. For a future scientific slice start from [the AXIOM design](research/axiom-design.md) and build its independent payoff-permutation controls. This documentation checkpoint is on the recovery branch. The public deployment remains at the verified release commit.

## Phase V · AXIOM milestone

Continue on codex/phase5-social-systems. The executable, input configuration, independent reference and finite protocol were committed at f0fce74 before running. The [AXIOM pilot manifest](results/axiom-pilot.manifest.json) records the original run and fixed checksum. Its [audit](research/axiom-audit.md) explains expected positive-control failures. AXIOM's finite benchmark exposes implementation invariance and does not estimate behavioural or moral effects. Next, validate exact resource flows, atomic transfers, contingent delivery and information timing in GAME OF CIVILIZATIONS. Preserve the finite benchmark as a standalone release.

## Phase V · GAME OF CIVILIZATIONS

Validated exact two-good accounting, immutable matched world schedules and contingent delivery under three information regimes plus no exchange. The frozen confirmation shows lower aggregate fulfillment with pooled history in the simulated stress regime. Retain this result and its distributional diagnostics. [Archive](results/civilizations-confirmatory.manifest.json) · [Audit](research/civilizations-audit.md). The next comparison should hold world schedules and the history visible to agents fixed while substituting AXIOM-derived decision rules.

AXIOM v0.6.0 was publicly verified at ab946afc19b03c9e12663b24327ad36d7fe08ae3 with [review CI 45965202160](https://github.com/NeilMeher/synapse-research/actions/runs/45965202160) and [Pages run 45965441266](https://github.com/NeilMeher/synapse-research/actions/runs/45965441266). Public metadata, the downloaded finite archive and four browser widths agreed with the release.

## Phase V · Integrated release candidate

The POLIS pilot froze at ca3fa00 and the confirmatory protocol at 0205577. The validated world states, population distribution results, execution hashes and numerical reference correction are recorded in [the audit](research/polis-audit.md). The three new studies, registry relationships, guided journey and eight total Academy modules are bundled for the Phase V release. The exact public release commit is reported by release.json. The next research task is to freeze a payment-enforcement and surplus-value sensitivity protocol. ARTHA, ENERGIA and CHRONOS remain proposed.

GAME OF CIVILIZATIONS v0.7.0 was publicly verified at 7eb6415d2f1c8be62aa8c8b5ab03cb81ab01e92c. The public pilot and confirmation matched their manifest hashes, and the live browser suite passed at four widths. [Review CI 45966426532](https://github.com/NeilMeher/synapse-research/actions/runs/45966426532) · [Pages deployment 45966706836](https://github.com/NeilMeher/synapse-research/actions/runs/45966706836) · [v0.7.0](https://github.com/NeilMeher/synapse-research/releases/tag/v0.7.0)

## Verified Phase V release and continuation

[Phase V v0.8.0](https://github.com/NeilMeher/synapse-research/releases/tag/v0.8.0) is deployed at f0c9d3af0380afa957d7e87d295e3c7e5c7a160b. The public [release metadata](https://neilmeher.github.io/synapse-research/release.json), [release CI 45995010007](https://github.com/NeilMeher/synapse-research/actions/runs/45995010007) and [Pages run 45995327237](https://github.com/NeilMeher/synapse-research/actions/runs/45995327237) agree. Local and public browser smoke checks passed at 360, 390, 768 and 1440 pixels with the ECHO and economy artifact failure controls. All five new result archives and their five manifests were checked against public bytes. The historical result archives are byte-identical to the Phase IV continuation checkpoint. The release passed 53 unit tests, all 13 reference and deterministic verification suites, and 17 schema validations.

The next research task is to define the registered POLIS sensitivity arms for prepayment and payment on delivery, crossed with explicitly varied values for surplus resources. Set a paired need-satisfaction outcome and specify individual losses before any new simulation. This tests how far the current exact policy-equivalence result depends on the prescribed payment rule and payoff values. Human review remains pending. ARTHA, ENERGIA and CHRONOS remain proposed.

## Phase VI · POLIS contract sensitivity

Phase VI began on the clean checkpoint 214bb251ddb98b181f682ea433e2c66c0a24964f and uses codex/phase6-economic-infrastructure. The 32-world pilot and 160-world confirmation independently reproduced all 24 arms. The primary interaction at the original surplus value was −9.60 pp, 95% paired interval −9.89 to −9.31. This is the versioned POLIS 2.0 study. The original POLIS archives remain unchanged. The next slice is to freeze an ARTHA domestic demand scenario after independently checking the ADB input-output workbook and its industry map.

## ARTHA checkpoint

The domestic ADB India industry-by-industry source and processed data are pinned. Run the source extraction check against the original workbook, the independent production-series check and the replay before revising ARTHA. The completed archive hash is 291d4a118aa50273beb0b05692bac98361abb1a90549d267e4fc16ae183df28d. Continue with ENERGIA before integrating the national coefficients into NEXUS.

## ENERGIA checkpoint

ENERGIA's inputs, model and sources are frozen. Run `python -B scripts/check_energia_reference.py` and `node scripts/energia.mjs verify`. The verified archive digest is `a46ba764f10dcdcef9c9bef2df58d8f4be6dd2cfeb3d7c26361810c009d82c37`. Maharashtra connection, site availability, tariffs, commercial offers and institutional eligibility remain unverified. NEXUS can use the already checked, hypothetical 2024-denominated capital ledger as its scenario basis.

## Integrated NEXUS and next milestone

Run `python -B scripts/reference_nexus.py` and `node scripts/nexus.mjs verify`. The archive digest is `e10fceb2ba869154a33a64b6c35620a1407f8d4f3698929431fa9325c137dd31`. The project website and repository use the existing GitHub Pages workflow. The default branch is `codex/foundation`, fast-forwarded only after validation. GitHub Pages has a custom allowlist for that branch, so preserve the existing configuration unless a separate migration is authorized and verified.

CHRONOS begins with the [source and design checkpoint](research/chronos-source-checkpoint.md). Pin the published Indian rail series and seek verified route commissioning dates. No treatment or outcome panel has been built. Human reviewers can independently assess the ADB vintage and workbook reuse terms, the ENERGIA physical and underwriting assumptions, and each procurement share and native ADB sector mapping in NEXUS.

[Phase VI research and verification register](research/phase6-release-report.md)

## Phase VII CHRONOS checkpoint

The current branch is `codex/phase7-8-chronos-v1`. Start from the completed [CHRONOS manuscript](papers/chronos.md) and the [source audit](research/chronos-source-audit.md). Reproduce chronos-scenario-001 with `python -B scripts/extract_chronos.py --check`, `python -B scripts/reference_chronos.py` and `node scripts/chronos.mjs verify`. The archived result digest is `ff16f9990b2fd525dd8eb3f489ae508fe5f55cd3cec365d0d812f6fb54f61435`. The earlier CHRONOS source discovery checkpoint is historical. Do not substitute restricted survey cells or infer intervention effects from the national series.

## Phase VIII consolidation

The release candidate integrates the typed study graph and deterministic search, evidence filters, safe Markdown reader, curriculum graph, 16 worked lessons, and review material. Start future research from [the review package](research/external-review.md) and [the proposed empirical programme](research/future-empirical-programme.md). Earlier roadmap entries describing CHRONOS as a proposal are historical. The live revision and validation status are recorded on the GitHub release. Use the existing default-branch Pages workflow for future reviewed fast-forwards.

[Phase VII and VIII execution register](research/phase7-8-release-report.md)


## SYNAPSE 2.0 · First empirical checkpoint

- Baseline `codex/phase7-8-chronos-v1` at v1.0.0 `775c78accdcfc06acbe4170d651d7e37de8a32bd`. Continue on `codex/v2-empirical-intelligence`.
- MIRAGE protocol and inputs frozen at `3221e089051b338a78194a25f8fe1b77782d2e5d`. The genuine pilot observations and outputs were preserved at `5aed77e263b54d35af565e67008d2685d88538f9`. Previous result archives are preserved.
- Local CPU route verified with a pinned 105 MB Apache-2.0 SmolLM2 weight. No free hosted route was authorized or configured. Public evidence begins with the pilot, with the two development rounds retained separately in the local journal.
- Of 128 genuine pilot requests, 116 were scorable and 12 abstained. Every cue-arm answer selected A. The available-pair Brier loss difference was +0.17830 across 52 pairs. See the result report for uncertainty, family-specific missingness and limitations.
- Continue with an independent MIRAGE design that crosses rendered answer order and output-grammar alternative order, and adds length-matched and correct cues. Use a small development split before registering fresh held-out items. Comparable ensemble evidence remains outstanding.

[Pilot report](research/mirage-empirical-results.md) · [Public release verification](https://github.com/NeilMeher/synapse-research/releases/tag/v1.1.0)


## Empirical Phase II · MIRAGE 002 checkpoint

The branch is `codex/mirage-empirical-robustness`, based on v1.1.0 `64c76d12ab6999760ae0c599429352a881ef82b0`. The retained retrospective audit recreates MIRAGE 001 directly from its stable archive. The registered 002 design froze at `22c5d8bec4858320e33de6e8715f1eb28243f855` after a separately archived 36-request development study. All 512 held-out outputs were preserved at `813052b273a2dc6dc6bcc8097a302e33af7329c8`.

The primary Brier contrast was −0.02217 with 95% task-level interval [−0.08851, +0.04096]. Grammar reorder generated 128/128 identical outputs. Letter reassignment preserved the letter in 122/128 pairs and the canonical choice in 2/128. Overall 490/512 answers were A, with accuracy near 25%. These outcomes leave the reasoning-ensemble gate closed. Next obtain authorization and verify memory for the exact Qwen 0.5B artifact, freeze a matched replication and measure capability and bias before ECHO. All historical archives remain intact. [Report](research/mirage-robustness-results.md) · [Release record](https://github.com/NeilMeher/synapse-research/releases/tag/v1.2.0)


## Empirical Phase III · MIRAGE 004 and Qwen readiness

Work started on `codex/mirage-empirical-robustness` at v1.2.0 `230e46a59cd254801f920d4eac90c663e7398446`. The branch is `codex/empirical-cross-model-ensembles`. MIRAGE 004 froze at `35e2a14c57fe76d7218fbff11a953199c719a0c1`. Its 192 genuine responses were archived at `36733d19d9a2ea675acdf899d719576957b44ca5`. The 16 development and four device-probe observations are separately labelled.

At temperature 0.7, A selection dropped by 26.25 points relative to 0.3 while full-plan accuracy stayed at 23.75%. Canonical diversity increased. Confidence-first abstained in nine of 16 trials. The scientific ECHO capability gate remains unsatisfied.

MIRAGE 003 has an exact 512-request matched plan and 12 separate instrument controls. Its Qwen GGUF requires authorization for the exact 491,400,032-byte download. CPU availability was 0.86 GiB against the 1.1 GiB preflight threshold. The existing Windows Vulkan loader and the checked portable b12823 ZIP supported four SmolLM2 requests. After authorization, freeze a Qwen GPU capability configuration separately or recheck CPU availability. Test capability and memory before matched inference. No Qwen response was collected. [Decoding results](research/mirage-decoding-results.md) · [Access](research/mirage-phase3-access.md) · [Release record](https://github.com/NeilMeher/synapse-research/releases/tag/v1.3.0)


## MIRAGE 003 · Qwen capability continuation

Start from branch `codex/mirage-qwen-replication` based on v1.3.0 `3022959cb34f080f31b3358079bb54243ba245d3`. The only downloaded model was the user-authorized Qwen2.5-0.5B Q4_K_M GGUF. Its verified 491,400,032-byte artifact remains outside Git. The original mapped Vulkan startup crossed the host limit and stopped with zero responses. The separately frozen non-mapped Vulkan variant qualified hardware and produced 12 scorable development replies. [Capability report](research/mirage-qwen-capability-results.md)

The archive at `9ddd112402822d0d689ddbcb31119898ebd29cbb` is immutable. Accuracy was 5/12, and retrieval and remapping were 0/2 each. The 512-request study gate remains failed. No additional SmolLM2 calls, Qwen matched study or ECHO ensemble occurred. Start future work with a bounded two-checkpoint public archive sample and freeze its own design. Preserve the separate outcomes on the four shared development controls and the historical 512 SmolLM2 presentations. [Public data feasibility](research/public-response-feasibility.md)

## Empirical Phase IV · ECHO public predictions

Continue on `codex/echo-public-empirical` from v1.3.1 `88f5011d22c8b2fa13c58a4f7ce9929b6aa69ea7`. The retrospective cohort and split froze at `fb0c976`, the calibration-selected single and committees at `eefce10`, and the executed archive at `032cd14`. The new build integrates ECHO 001 and 002. Read the [manuscript](papers/echo-public.md) and [audit](research/echo-public-audit.md). Verify the live commit and workflow before reporting publication. Review and multilingual alignment remain separate milestones.

## Second-generation checkpoint

Started from `codex/echo-public-empirical` at v1.4.0 `e4b7c2d9d01fea45733655aa64f16a5bb2019722`. Continue on `codex/synapse-second-generation`. The [register](research/second-generation-register.md) records all twelve laboratories. Hindi freeze `21ffd68` and archive `15add16` preserved 806 bilingual pairs and the alignment exclusions. ECHO moment protocol `82b23b2` and evidence `0669956` hold exact certificates. MORPHEUS trust protocol froze at `ca71901`. Its independent verifier rebuilt the burst, clean and recovery findings. Check the public release metadata for the final revision.

Next, reconcile the MIRAGE 001, 002 and 004 measurements using archived scores only. Make an estimand ledger for letter collapse, advice, grammar reordering, stochastic decoding and abstention with their original denominators. Use the completed ECHO agreement analysis as a separate reliability instrument. Keep the 512-request MIRAGE 003 gate closed.

## Phase B · Architecture of artificial belief

Continuation branch `codex/architecture-artificial-belief` branched from v1.5.0 at `523bd906341e5d1b4b1c85ce735fed1f634f1118`. MIRAGE M1 and the exact dynamic-trust foundations are complete and independently checked in software. The MIRAGE protocol was frozen at `6343fba`; the replay then corrected the string serialization check for the historical hashes and the hand-transcribed development key. Original data and scores were preserved. The adaptive-trust fixtures were frozen at `f21688c` and independently verified after the freeze. See the [measurement synthesis](research/mirage-measurement-synthesis.md), [exact mathematical note](research/morpheus-adaptive-mathematics.md) and [reproduction commands](REPRODUCIBILITY.md#phase-b).

Use the guarded Pages workflow and the exact release commit in live `release.json` to establish publication. Resource budget remains 59,334,795 authorized data bytes and zero additional spend. No new model inference or datasets were used. Human review remains pending.

The scoped v1.6.0 release commit is `6bde86b4573997f8b9d1ba476f9ed778095e8b0e`. The final M1 manifest refers to the evidence-class correction at `610d166`; archived numerical content was checked to be identical before and after the correction. The follow-on branch checkpoint adds [MORPHEUS development](research/morpheus-adaptive-development.md) and a finite [AXIOM delayed-settlement fixture](research/axiom-delayed-trade.md). The next unfinished task is to lock an audit-correction comparison and the primary held-out MORPHEUS decision-loss contrast before generating confirmatory histories. The trade fixture's counterparty is exogenous.

## MORPHEUS MO2 confirmatory checkpoint

Continued from `ded2d4736a3814ed889baffd9fdf3c9cb43846d1` on `codex/architecture-artificial-belief`. The protocol froze at `36b2ea4d4998335970c05ecc67b74b3efc6cb5f2`. Archive SHA-256 values are `80cc753f3bbf14dacce1bb174222ff91a3870d4784ab00939f658f07b108fbdc` for the history replay and `4f8dc77bae9d6d95e7458530c596aae32b1aaade9dc455033466280b33eb3c3b` for estimates. The independent reference checked all 2,801,664 decisions, the audit algebra and 12 exact timing fixtures. The next cognition task is an optimizing strategic counterparty fixture followed by the registered integrated belief study. Zero new research data or inference. Remaining authorized research data is 59,334,795 bytes. Check Pages metadata before stating publication. [MO2 report](research/morpheus-audit-confirmatory-results.md)

## Validated Phase B cognition checkpoint

`axiom-strategic-settlement-001` froze at `ec96843` and checks 96 plan-type responses, buyer commitment choices and four POLIS settlement branches. `belief-dynamics-001` froze at `3ca5417` and checks 480 visible policy cells with exact latent-path enumeration. Its duplicate-evidence timing interaction is −.013514 decision-loss units. The branch contains the reports, verified manifests, raw exact outputs and static evidence links. Continue Phase C on `codex/epistemology-scientific-discovery` from this validated checkpoint. Start with the corrected finite NOESIS prior and likelihood, disjoint held-out domains and exact acquisition ranking reversals. The first institutional transfer is limited to the exact settlement contract. Human review remains pending. [Integrated study](research/belief-dynamics-results.md) · [AXIOM transfer](research/axiom-strategic-settlement.md)

## Phase C finite discovery checkpoint

The Phase B branch checkpoint is `2b5a9795ac39e6cf220bfe2e65f8b53f045eb7c8`. It passed GitHub verification [46172174529](https://github.com/NeilMeher/synapse-research/actions/runs/46172174529). The scoped public MO2 milestone is v1.6.1 at `582cab6c5fae85bd6a9eae0c0b5a3f56f29df838`, verified on Pages. Continue at `codex/epistemology-scientific-discovery`. The NOESIS finite experiment froze at `fcc08a7`; the SCIENTIA and EPISTEME test froze at `f75ac11`. Read the exact data paths and manifests before forming new claims. Next, freeze a bounded stochastic replication with multiple validated directional claims, held-out alternatives and a library-adequacy rule before opening new outcomes. The institutional transfer currently covers only the strategic seller and four verified settlement branches. The remaining data allowance is 59,334,795 bytes. Zero model inference, data downloads and additional expenditure. [NOESIS](research/noesis-finite-results.md) · [SCIENTIA and EPISTEME](research/scientia-adaptive-results.md)

The first Phase C CI run (46173247811) passed the scientific gates but rejected an HTML link to a raw Markdown fragment. The follow-up links to the report itself. No scientific inputs or outputs changed.

Expanded accessibility checks found keyboard-focus gaps in scrollable tables and low-contrast text in the NOESIS practice legend. The follow-up labels keyboard-scrollable regions and uses colored markers alongside theme-aware labels. Scientific outputs are unchanged.

## Phase C completion · multi-claim confirmation

Started from `223f39f384c8edfb8bf9599a2e7ba811e51ac00d` on `codex/epistemology-scientific-discovery`. Audit commit `e1440f7` verified 66 prior output hashes and reconciled the 12-laboratory inventory. Multi-claim protocol `c0bca1d3e03954d35d081bac6726d8337663ca26` generated 6,144 confirmatory programmes. Summary SHA-256 `559cd275e6b4af7e0dfa1ed9b24e76a479a0f6c4c534d468595a50aac54786d6`; programme SHA-256 `72dc51e233fa07a25377a664c7ca0572a3c77485db4ed62838654a0f4e09ef8a`. The independent checker first detected a JavaScript object key-order discrepancy in serialized potentials. The checker now verifies the serialized field order separately from the acquisition order. Original archive and estimates stay intact. Next advance Phase D on `codex/economics-of-trust` through a conserved trade and recovery comparison. Research-data allowance remains 59,334,795 bytes with no added spending or inference. [Dossier](research/episteme-multiclaim-results.md)

## Phase D institutional checkpoint

Continue from the validated Phase C milestone at `036b97fafb4529e30dca6e33277f24823f277c51`. The study froze at `48af054442a9d9b069d957d4d370c874d1707312`. Independent release checks reconstruct 1,536 worlds, each arm, all balances and eleven contrasts. Archive SHA-256 values are `ed5cd39aaa33d6d46f8acebbc246f93404f9dc6dafc0c11587dbd23ce43c1e44` for the summary and `edb92ba9a78482e638630da3b12bdd02fa5be8f82d436ab1e9ef8471a1fe6c1b` for the worlds. An eight-world feasibility run used the distinct development seed. The next task is a matched synthetic REFLEX and ALPHA DECAY comparison separating joint information law, capital weighting and execution impact. [Institutional dossier](research/institutional-trust-results.md)

## Phase E market checkpoint and Phase F handoff

The public [v1.7.0 release](https://github.com/NeilMeher/synapse-research/releases/tag/v1.7.0) is Phase C at `036b97fafb4529e30dca6e33277f24823f277c51`. GitHub Pages matched the exact revision and all 68 evidence output hashes. Phase D is checkpointed at `64e52fb5de5f219d7097c5e941d8b443aa76f05f` on `codex/economics-of-trust`. The Phase E checkpoint on `codex/endogenous-market-fragility` inherits D and freezes the market design at `1cf78282dca0085902ce60f77a1731c833459541`. Its two computational implementations agree on 384 matched episodes, 23 arms, 11 estimates and the financial balances. The market manifest records the raw episode and summary digests. No new financial data, inference or expenditure was used. The authorized research-data balance is 59,334,795 bytes.

Start Phase F by freezing a physical capacity and units fixture for ENERGIA → NEXUS → ARTHA. Constrain delivered facility output before translating one conditional procurement bill into domestic producer requirements. Check whether CHRONOS observations share comparable geography, dates and units before registering a historical comparison. Retain conditional scenarios and keep any causal evaluation behind a separate identification check. [Market results](research/market-fragility-results.md) · [Three-phase dossier](research/phase-cde-dossier.md)

## Phase F bounded capacity and history checkpoint

Started at `bc30023281180ea43df5bc7f73ee0d4ee958006d` on `codex/endogenous-market-fragility`. Phase F branched at `codex/physical-economics-of-intelligence`. Protocol frozen at `d6cf8647903761d264c4d8cde648655a7f24dbfb`. The two implementations agree on 56 rack alternatives, four replacement comparisons, the economic tangent and the negative CHRONOS identification gate. Summary SHA-256 is `5a1f0e53cdf877df58de47314cec9930c18ac8b518e8926397333c937744bea6`. This is a conditional physical and financial model with unchanged historical observations. New research-data downloads, monetary expenditure and model inference are zero. The data balance remains 59,334,795 bytes. The shortened institutional worlds digest above was corrected from its immutable manifest.

Next reconcile claim wording, protocol and archive evidence across all twelve laboratories. Record provisional freeze eligibility, validate the key counterexamples, and expose exact audit links in the current site. [Phase F results](research/infrastructure-capacity-results.md) · [Protocol](research/infrastructure-capacity-protocol.md)

## Provisional programme checkpoint

Evidence anchor `45f086bd1ff1f39d29424ee583b05e7673483474` contains all 74 hashed outputs across 54 archive manifests. The provisional manifest records 13 byte-matched protocol commits, the 12 laboratories, 18 foundational study entries and 16 claims drawn from verified sources. The scoped v1.8.0 candidate brings the D/E/F findings to the workbenches and adds a filterable claim ledger. The formal programme freeze remains open. Current release truth is the deployed `release.json`, verified against the intended GitHub revision after Pages.

The next internally actionable scientific task is a claim-specific adequacy test for EPISTEME. Freeze a sitewise composite-null gate and its applicability rule, compare it with the omnibus gate on equal fresh validation resources, and include both the sentinel shift and omitted cubic mechanisms with prespecified error and withholding criteria. Keep new confirmatory data away from design. Independently review the English–Hindi extraction before a language attribution claim. A named infrastructure or corridor claim additionally requires matched site or historical data. [Evidence checkpoint](research/programme-checkpoint.json) · [Synthesis](research/programme-synthesis.md) · [Owner defence](research/research-owner-defence.md)

## Programme III-A institutional evidence

Continue from the verified v1.8.0 baseline `6b74b67b550ef1681f1b6b44d79fa281f189a2ee` on `codex/v3-institutional-economics`. Audit and literature checkpoint `bdd6cc3a664ea8b7762fe10675d06891ec08f34c`. The principal study and exact contract menu froze at `ae9c96883d0401693a840ad54625c2a625e9cd34`. Its summary SHA-256 is `946098538fbda97243699207bfa78b3a1c4fc9e38f2b1a732401849a2f93d1d6`. The full verified digests are in the manifest. Independent replay matched 6,400 worlds and 1,248 commitment options. The baseline site and unrelated research branches are outside this scientific checkpoint. No new data, inference or expenditure. The remaining balance is 59,334,795 bytes.

After this bounded study, the next institutional research question is an exact two-buyer, two-period continuation game with separate announced effort verification and unannounced transit measurements. Solve for continuation responses and separate commitments before proposing shared budget simulations. A named procurement field estimand requires compatible risk sets and observation timing. The EPISTEME adequacy extension is a different research direction. [Institutional dossier](research/institutional-v3-results.md) · [Manifest](research/evidence/institutional-selective-learning-003/manifest.json) · [Empirical gate](research/institutional-v3-empirical-feasibility.md)


## Programme III-A.2 institutional closure

Started from verified v1.9.0 `a779fe5cdc3f9104f57204c72dd85c0a4f43428a` on `codex/v3-institutional-economics`. Branch `codex/v3-institutional-continuation` froze at `21e2f0803efaa5c32715954e49b424e0733c4d0d` and archived `ef7e1b0fbc5ce2e0dcc2ced39eda50b54474e8ea`. Game SHA-256 `a2d776ba7150aae909f4f48c735039e308385be7fed6b6c366298fea3af01959`. Independent fractions verified 21 settings, 260 deviation paths and 20 renewal maps. The shared-budget distinction between transit diagnosis and consequential effort verification is closed for this restricted model. Manuscript outline and technical defence remain research-stage materials pending human review.

Await the dedicated III-B directive. Start with the preserved market study. Separate an exogenous state measurement from a public signal that can change orders. Define actors' information, capital, inventory and costs before comparing matched allocations. Check timing, contractibility and incentives before applying any supplier mechanism. No additional money, data or inference. 59,334,795 authorized bytes remain. Check the guarded Pages job and live release metadata before recording publication. [Dossier](research/institutional-continuation-dossier.md)


## Programme III-B financial milestone

Started at public v1.9.1 `2d439eb4b192d5f30e7f3f66d648a12f3ddb388d`. On `codex/v3-financial-complexity`, the literature audit is `f383d44564c3bcb922794fbd3c6176fd10046e74`, the complete finite protocol froze at `f2a623c4a0ce29d38b46bb9153f83990f15294a4`, and the archive is `e7c1e69a8deae3dbb42fe56c58cf91e683ea092c`. Exact unfilled-lot interaction 1508387171/94960937500, with about 58% binding under each matched law and a centered capacity reversal. Independent checker verifies 648 grouped ledgers and 68 adoption profiles. Manifest records both exact archive digests. Earlier market results and negative controls are preserved.

The financial milestone is complete at the finite mechanism. Human review and any bridge to field data are open. Await the dedicated III-C directive. First reuse the completed ENERGIA→NEXUS→ARTHA capacity evidence, then derive and independently verify which physical or capital constraint actually binds. Keep project NPV and domestic value accounts separate. No infrastructure work began. No new research data, inference or spending. 59,334,795 research-data bytes remain. [Financial synthesis and handoff](research/financial-v3-dossier.md)


## Zero-cost worker workflow

The worker setup branches locally from v1.10.0 `4f58ede97e10c0680e31ab07563cb224ce768665`. The pinned OpenCode 2.4.2 runner checks live zero rates and submits a single sanitized prompt with no tools and no automatic retry. The first Lightning request hit HTTP 429. Provider-wide cooldown through 30 November 2026 at 05:30 IST prevented a Super dispatch. Kimi is unavailable programmatically on the approved NVIDIA free route. The live pilot is still pending.

The queue completed the existing III-C baseline, independently checking 56 rack candidates and all 80 prior outputs. Mocked local tests verified one-file candidate staging and restart. The first exact investment fixture is in the specifications folder, with the main contract awaiting scientific approval. Continue with an allowed smoke after the cooldown, the existing synthetic units pilot only on a passing route, and separate reference and implementation worktrees once scientifically approved. No research data, scientific inference or additional spending. [Runner commands](tools/research-workers/README.md) · [Actual bootstrap report](research/worker-reports/bootstrap.md)

## Free worker provider recovery

On local `codex/research-workers` after `fa150eece120e3a20a56eca2b1783e1394786fdb`, the public OpenRouter and NVIDIA routes passed their catalogue checks. Neither key was configured and the existing OpenCode cooldown remained active. Start with an authenticated Lightning smoke from a verified free route, then run and review `iii-c-units-pilot`. The approved synthetic investment engine and separate reference are queued behind those checks. Keep proposals isolated, check the finite cases after source review and preserve the III-B.2 financial milestone for a dedicated directive. [Recovery report](research/worker-reports/provider-recovery.md) · [Windows commands](tools/research-workers/README.md)

## Approved III-C units pilot and NVIDIA worker pool

The original pilot receipt returned HTTP 200 with a reported cost of $0. Independent recomputation and worktree checks passed. The owner reported an authenticated catalogue with 30 model IDs and this checkout has no trial key in its process. In the authenticated PowerShell session, qualify Kimi or Mistral and a separate GLM or MiniMax family, then use the bounded queue to stage the III-C investment proposals. Compare the proposals against the registered exact cases after source review. Keep the case results outside model prompts and reserve Programme III-B.2 for the dedicated finance investigation. [Current receipts and verification](research/worker-reports/nvidia-worker-pool.md) · [Windows commands](tools/research-workers/README.md)

## III-C finite investment completed locally

The completed synthetic milestone has an exact backward-induction engine and a separate policy-enumeration reference. Verify both from the SYNAPSE checkout with `python -B research/investment-iii-c/verify.py`. The old blocked Ultra attempt is still visible through `worker.py review iii-c-investment-engine` and did not produce a candidate. Read the historical limits before dispatching a different approved task. Programme III-B.2 remains the next dedicated finance investigation. [Scientific review](research/investment-iii-c/review.md) · [Worker repair](research/worker-reports/worker-execution-repair.md)

## Integrated III-C slice verified

Run `python -B research/iii-c-integrated/verify.py` from the SYNAPSE checkout. The reviewed Super VL capacity implementation is integrated, and a separate reference reproduces the archived result. The next approved worker task is `iii-c-domestic-ledger`, with Mistral preferred after a live pass and GLM or MiniMax as alternatives. NVIDIA's rolling limit is shared. Review any new output and compare exact accounts before integration. Codex should handle the scientific choice of imperfect verification, partial delivery and supplier substitution under a separate specification. Preserve the exact cases and Programme III-B.2. [Results and limits](research/iii-c-integrated/review.md) · [Worker execution](research/worker-reports/final-activation.md)

## Master directive · next III-C scheduling gate

The first batch verified the imperfect-information, matched-supplier and domestic-import studies. Run the three commands in [reproduction](REPRODUCIBILITY.md) and review the [dossier](research/iii-c-first-batch-dossier.md). Freeze the two-slot reserved/spot and power-cap control specified in the [master roadmap](research/master-roadmap.md). Connect temporal service to investment only after independent schedule verification. Programme III-B.2 remains next after the scoped III-C verification and release gate.

## III-C temporal and integrated verification

Use `python -B research/iii-c-temporal/run.py verify`. Freeze `ed87fcf2f314b650b29e1ca46bcc26c3156b8ccb`. Exact archive SHA-256 `704ae6e907ebffc76de1b3ea5358fcb0ee94caef82ffec60c8255770721c8db7`. No provider is required to replay. Continue from the [release gate and III-B.2 entry](research/master-roadmap.md).

## Public III-C and local III-B.2

Public v1.11.0 is `f7c0aa54e2eaf96edaf0dc0dd7ca5b499c5c5ed0`, with both jobs successful in [Actions run 46289400146](https://github.com/NeilMeher/synapse-research/actions/runs/46289400146). Four public III-C manifests and result digests match local archives. The local branch `codex/iii-b2-strategic-market` froze at `83e3817f8a3b381260ac1e714880104f1da2e21b`. Run `python -B research/iii-b2-strategic-call/run.py verify`. Result SHA-256 `b2a311a02307bf92977299c41d8495164e25a550538a42215d12ef1d25cb2f1b`. Continue with the hard dealer-cap comparison in the [financial dossier](research/iii-b2-strategic-dossier.md).

## III-B.2 hard dealer collateral

Freeze `e6d62db04f4a5d8ad16e02c7ecb446b75644a062`. Replay with `python -B research/iii-b2-hard-collateral/run.py verify`. Archive SHA-256 `6cf99099c29a78ad03b7a7a576ef6459d6bac4fc11328f658f5bb3cbc5dff0e3`. Deployment remains v1.11.0. Use the [master roadmap](research/master-roadmap.md) for the next research gate.

## III-B.2 rights and endogenous liquidity

The rights freeze is `0e937b5321aed6bbcbedc673b38ce0b9f5f2b804`. Archive SHA-256 `9dde916498bb478d7eaaa994ff9a8f2ae310174497cf0c489e025215d4def39e`. The dealer freeze is `2a989ada10addc40dfd8a212939b2562f928636a` and archive SHA-256 `02848eee24fbf04f3ee5978934c3faa78fc06422e8841c6f3b1ddb0a7baeb435`. Start the next adoption tranche from the [master roadmap](research/master-roadmap.md). Public v1.11.0 and the earlier market archives remain unchanged.

## III-B.2 technology adoption and sequential quotes

The adoption freeze is `63e9e91fc63935bc6a35cb95ff0bb2fb2c9620cd` and archive SHA-256 `224425ccf63ad29f3d5ae2da72925ed0ccd01a2038d6c2fa836b33f526baf72a`. The sequence freeze is `76525873d174c34b1dd3f08e49f8c3c8463380c1` and archive SHA-256 `fc5f9d08ba666629c7e027dd205e3e3ac8b344e2726d4ebed3debc25d5355659`. Continue with acquisition under persistent trader wealth and a concentrated funding exposure. Both tests are exact, synthetic and local. [Research dossier](research/iii-b2-adoption-and-inference-dossier.md)

## III-B.2 wealth and release scope

Replay `python -B research/iii-b2-endogenous-wealth/run.py verify`, `python -B research/iii-b2-endogenous-wealth/access.py verify` and `python -B research/iii-b2-endogenous-wealth/audit.py`. Main freeze `82b952bd7213d4ffae9c695881dba35aa9d17d2e`, hash `7c6c3fe0c7ba59873835a94ee2f78d4d9f22d58602d199b895f0a4279f40489d`. Boundary freeze `ffe3fc0dfad59d72348561d12adf36232ebea4a5`, hash `f3bfecc1562d66940d0cc93f2b4b94ec9703dd5fd886007b3e397989ec177a2d`. Proceed to the matched historical eligibility gate after publication. [Dossier](research/iii-b2-financial-synthesis.md)

## III-D public freight source concordance

The bounded historical comparison identifies reported starts for both named sections and reconciles the 16 monthly network train-count observations in the operator’s 2021–22 report. Two months differ across the operator’s reporting vintages. The reviewed sources yield zero repeated comparable pre-opening observations and zero eligible untreated donors. Close the public-source causal branch descriptively. The v1.12.0 financial release is publicly verified at commit `9054a88cadb7b375b4c735eaac6f8e391fa9b610`. [Source concordance](research/iii-d-freight-source-concordance.md) · [Verified release](https://github.com/NeilMeher/synapse-research/releases/tag/v1.12.0)

## III-E exact cognition and scoped transition

Exact design freeze `cd4a9808d8b598acf5b2204976f96f1bf3ba5d57`. Instrument freeze `265767d2ee68a855218f3fa5ac1c6d89016b167a`. Exact result hash `dd598b8b800fba78ee7dd779b8ea31d17ae9436e164a0496f5b97aa11ba236cb`. Next freeze the III-F equal-budget omitted-mechanism sentinel comparison. [Dossier](research/iii-e-cognition-dossier.md) · [Roadmap](research/master-roadmap.md)

## III-F first exact comparison

Synthetic claim-targeted sentinels improved separation from a specified harmful omission and preserved true claims under the irrelevant anomaly relative to generic checks. Copied checks do not compound evidence. A blind omitted mechanism remains observationally equivalent to the valid case. All 40 reporting cells independently checked. v1.13.0 remains the public III-D/III-E release at `1a0a57da3b39c1790d524a8593c780960699c70b`. [III-F local result](research/iii-f-sentinel-results.md) · [Public release](https://github.com/NeilMeher/synapse-research/releases/tag/v1.13.0)

## III-F adaptive verification

Adaptive freeze `7dc03eaf83505e4101beb947d86a2873df66127b`. Run the exact archive and separate reference. Its SHA-256 is `ac7d85ba498b2ee7bd8115397b51f98be2e2c5afa0e66aa421a053fd771b1bdc`. Continue with III-G transfer conditions and the final programme evidence inventory. [Results](research/iii-f-adaptive-dossier.md)

## Final bounded research freeze

III-F v1.14.0 published at `e5516e2f9cf240bb326947556e0521ffc1f825fd`. III-G protocol freeze `c57490a5e57766ec5745a5b0b0dbc26b6ec4da55` and archive SHA-256 `736f37d285eb659e379aef5b113b7123690ca65c7b6746927558a5bc56dd5280`. The two manuscript candidates and reviewer checks are linked from the atlas. Independent human review and any submission remain pending. [Final review package](research/final-review-package.md) · [Roadmap](research/master-roadmap.md)
