# III-C integrated rack investment review

The frozen [protocol](protocol.md) covers eight equally weighted synthetic states and two whole-project sourcing modes. The local firm chooses hold, a blind procurement plan, or perfect verification before committing. The grid, capital and concurrency factors are fully crossed. The joint feasibility and accounting model is conditional and has no site or market interpretation.

| Outcome | Local-heavy source only | Both sourcing modes |
| --- | --- | --- |
| Best blind plan and expected value | One local rack, 4 | One local rack, 4 |
| Expected value with free verification | 4 | 9/2 |
| Break-even verification fee | 0 | 1/2 |
| Best initial decision at the registered 1/2 fee | Blind commitment | Blind commitment and verification tie |

Alternative sourcing raises the feasible cap from one to two in three of eight states. The added source changes the **strictly preferred funded plan** only in the ample-grid, ample-capital, high-concurrency state. It ties the local plan in the two low-concurrency states with ample capital and space for two alternatives. With scarce grid and ample capital, raising concurrency reduces the alternative cap from two to one. In the ample-grid, ample-capital, high-concurrency state, power, network and the second producer capacity co-bind on two alternative racks. Tight capital caps both sources at one. The first producer capacity limits the local-heavy plan throughout.

Under payoff-maximizing verified policies with both sources, expected rack count ranges from 9/8 to 11/8 and domestic value added is always 6. The best blind plan delivers one expected rack and domestic value added of 6. Verification raises expected direct imports from 1 to a range of 17/8 to 35/8, depending on how the exact payoff ties are resolved. Gross domestic producer output and value added are tracked separately from project value. The direct funding bill closes against domestic value added plus imported equipment in every funded plan. Failed plans incur the commitment deposit in the private ledger and carry zero production in this design.

## Verification and provenance

Nemotron 3.5 Super VL implemented the eight-resource whole-rack cap kernel. Its reviewed source was copied unchanged from the assigned worktree, with SHA-256 `ebc417177774297b7add41ae97c21f1ac6482c79ca4d34b3fce51047fc5c95c7`. Manual review confirmed no imports, I/O, execution hooks or calls outside the numerical function. Independent multiplication-based enumeration checked 256 exact inputs, the upper integer boundary and 12 malformed inputs, including tied zero limits and immutability.

The primary study uses the reviewed kernel, exact producer accounts and statewise optimization. The reference independently eliminates a producer equation, enumerates whole racks using inequalities, and evaluates all 15,552 funded contingent policies with both sources and all 256 with one source. The complete results agree exactly, including the policy ties and producer accounts. This is computational verification by distinct methods. A human review and any field calibration remain open. [Results](archive/results.json) · [Manifest](archive/manifest.json) · [Verifier](verify.py) · [Worker execution record](../worker-reports/final-activation.md)

The result is sensitive to the modeled information fee, incremental producer capacity and all-or-nothing commitment. The next numerical task is an independently implemented two-sector ledger for sensitivity work. Codex work should focus on whether imperfect verification, partial fulfillment and sourcing substitution justify a later protocol. Programme III-B.2 remains the next dedicated financial investigation.
