# Free worker provider recovery · 29 November 2026

Continued from `fa150eece120e3a20a56eca2b1783e1394786fdb` on `codex/research-workers`, with the SYNAPSE v1.10.0 scientific baseline at `4f58ede97e10c0680e31ab07563cb224ce768665`.

## Actual provider checks

| Route | Public evidence | Inference outcome |
| --- | --- | --- |
| OpenRouter Ultra · `nvidia/nemotron-3-ultra-550b-a55b:free` | Live model and Nvidia endpoint `nvidia` listed at zero prompt and completion prices. | Pre-dispatch block. `OPENROUTER_API_KEY` absent. |
| OpenRouter Super · `nvidia/nemotron-3.5-super-vl:free` | Live model and Nvidia endpoint `nvidia` listed at zero prompt and completion prices. | Pre-dispatch block. Same missing key. |
| OpenRouter Lightning · `nvidia/nemotron-3.5-lightning:free` | Live model and Nvidia endpoint `nvidia/nvfp4` listed at zero prompt and completion prices. | Pre-dispatch block. Same missing key. |
| Direct NVIDIA Super · `nvidia/nemotron-3.5-super-vl-120b-a12b` | Official Build page advertises free programmatic prototype access and the official NVIDIA integration base. | Pre-dispatch block. `NVIDIA_API_KEY` absent. Account entitlement remains unverified. |
| Direct NVIDIA Lightning · `nvidia/nemotron-3.5-lightning-30b-a3b` | Same public Build verification. | Pre-dispatch block. Same missing key and unresolved entitlement. |
| OpenCode Lightning · `nemotron-3.5-lightning-free` | Previous pricing and runtime checks retained. | Prior attempt was one HTTP 429 in 5.31 seconds, with no completion, token count or cost telemetry. No replay this turn. |
| OpenCode Super · `nemotron-3.5-super-vl-free` | Previous pricing check retained. | Shares OpenCode cooldown. Zero dispatches. |

All three OpenRouter model catalogue and matching endpoint records returned explicit zero input and output prices. They omitted separate request and cache tariffs. The free model designation is the service-level zero-price commitment. The runner rejects any nonzero tariff reported by either record, caps the supported prompt, completion, request and image ceilings at zero, and requires an explicit zero inference cost and the registered Nvidia provider in the live completion. Confirm the free account tier and remaining quota before dispatch. [OpenRouter free models](https://openrouter.ai/collections/free-models/) · [Routing and maximum price](https://openrouter.ai/docs/guides/routing/provider-selection) · [Free account eligibility](https://openrouter.ai/docs/api/reference/limits)

Direct NVIDIA requires a key from an eligible trial-only account, an explicit per-command confirmation of remaining free allowance and no linked paid service, and authenticated model listing. The official trial terms require a separate subscription to continue past trial access. The public check cannot establish a user's remaining trial allowance. Trial prompts are restricted to approved synthetic content, and NVIDIA may log them for security and product improvement. [Super Build](https://build.nvidia.com/nvidia/nemotron-3.5-super-vl-120b-a12b/build) · [Lightning Build](https://build.nvidia.com/nvidia/nemotron-3.5-lightning-30b-a3b/build) · [NVIDIA trial terms §§1.4–1.5](https://assets.ngc.nvidia.com/products/api-catalog/legal/NVIDIA%20API%20Trial%20Terms%20of%20Service.pdf) · [NVIDIA data handling through OpenRouter](https://openrouter.ai/nvidia/nemotron-3.5-lightning%3Afree)

OpenCode remains under cooldown until **30 November 2026 at 05:30 IST** (00:00:01 UTC including the recorded margin). The original receipt SHA-256 remains `601201ec6be42a98e0432c31bd13adcd1c70078440c575e871ad3c2972eda63a`. Kimi remains excluded on the terms and availability documented in the [bootstrap report](bootstrap.md).

## Scientific queue and verification

The ten Python runner checks and 87 existing JavaScript tests passed. The test for staging and accepting a pilot used a mocked completion. The programme verifier rechecked 80 archived outputs across 57 manifests and 20 registered claim references across 12 laboratories.

The [finite one-rack worker contract](../specifications/iii-c-investment-worker-contract.md) is approved for synthetic proposals. Exact fractions independently evaluated by backward induction and contingent-policy enumeration agree on five initial-policy examples and two final-policy checks. The initial two-state break-even verification fee is 3/2 in synthetic date-zero money units. The [mathematical verification cases](../specifications/iii-c-first-investment-boundary.md) remain outside the prompt.

The actual III-C unit-conversion pilot is pending a passing Lightning completion and its review package. The implementation task prefers Ultra, with Super as an explicitly selectable alternative. The reference task uses Super and receives only the contract and its independent algorithm instruction. The runner blocks a second proposal from the same model family even across providers. Both tasks depend on review and acceptance of the units pilot. Generated code can be staged and syntax checked; source review and independent numerical checks are required before running any proposal. Programme III-B.2 remains the next dedicated financial research investigation.

No hosted completion, pilot candidate, new scientific observation, research-data acquisition or additional expenditure occurred during provider recovery. The OpenCode HTTP 429 remains the sole archived live inference attempt. The research-data authorization balance remains 59,334,795 bytes. [Secure Windows setup and commands](../../tools/research-workers/README.md)
