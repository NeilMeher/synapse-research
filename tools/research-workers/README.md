# Run a SYNAPSE worker on Windows

Run from the SYNAPSE checkout root using Python 3.14, Git and Node. The worker CLI is installed locally at `.worker-local/opencode/opencode.exe`. The verified executable is OpenCode **2.4.2** from the official Windows x64 ZIP. It is pinned by its SHA-256. No global provider account or project-wide OpenCode settings are configured. To move to a new machine or version, verify the official distribution and update the pin and smoke checks after review. [OpenCode Windows installation](https://opencode.ai/docs/) · [Noninteractive CLI](https://opencode.ai/docs/cli/commands/)

| Windows command | Effect |
| --- | --- |
| `python -B tools/research-workers/worker.py list` | Lists ready, blocked and review tasks, including a provider cooldown. |
| `python -B tools/research-workers/worker.py show iii-c-units-pilot` | Shows the checked task, allowed file, spec, limits and dependencies. |
| `python -B tools/research-workers/worker.py validate` | Confirms the pinned CLI and retrieves the live public catalogue with exact zero input, output and cache pricing. A catalogue entry only establishes eligibility. |
| `python -B tools/research-workers/worker.py smoke lightning` | Checks the approved synthetic product fixture with the free Lightning endpoint. |
| `python -B tools/research-workers/worker.py smoke super` | Makes the analogous check with Super. Both respect any OpenCode cooldown. |
| `python -B tools/research-workers/worker.py queue` | Executes up to two approved, dependency-ready tasks in sequence, skipping hosted tasks without a passing smoke test or during a cooldown. |
| `python -B tools/research-workers/worker.py run TASK` | Starts a pending approved task after its route passed a smoke test. |
| `python -B tools/research-workers/worker.py verify iii-c-baseline-replay` | Repeats the three deterministic baseline checks within the pinned local worktree. |
| `python -B tools/research-workers/worker.py resume TASK` | Checks a preserved candidate or makes one bounded retry of a changed request for a still-approved task. |
| `python -B tools/research-workers/worker.py review iii-c-units-pilot` | Prints the compact record for Codex and owner review, including actual requests, tests, candidate hash and file scope where available. |

The live route uses `opencode/nemotron-3.5-lightning-free` or `opencode/nemotron-3.5-super-vl-free`. A pinned standalone OpenCode runs in a fresh local scratch directory with an isolated home and a minimal environment. The request guard sends one sanitized prompt through the selected anonymous free endpoint, with no tools, at most 2,048 output tokens and no retry. It excludes the CLI's generated machine and project context from the message body. The runner uses one lock and respects `Retry-After` across both models. A second launch requires explicit resume and remains subject to the per-task limit. The worker child inherits no API tokens, GitHub credentials, or provider configuration. The original units workflow stages a data proposal. III-C investment tasks can stage source for static inspection. The runner never imports or executes model-generated code.

An approved task package is versioned in [the queue](../../research/task-board/queue.json). Pass explicit synthetic inputs only. The two trial models' terms permit use of logs for security and product improvement. Keep unpublished or personal data local. The routes below apply to the synthetic smoke, the existing synthetic units fixture and the approved one-rack contract. [Prices and NVIDIA trial privacy](https://opencode.ai/docs/console/models/) · [Public pricing API](https://opencode.ai/docs/console/api/models/)

The local runner writes only an accepted, previously absent candidate into an isolated worktree starting from the pinned scientific revision. It rejects unrelated changes and does not publish anything. The worker leaves the scientific state at awaiting review. Resume preserves the prior candidate and its checksum. Hosted attempts and safe local receipts live under `.worker-local/reports`, which Git ignores. Historical archives and production are outside the worker's output boundary. [Constitution](../../RESEARCH_CONSTITUTION.md)

Kimi K3.1 Pro is eligible for a direct NVIDIA trial smoke after reevaluation of the current Build instructions. The retired K3 endpoint and paid Kimi routes remain excluded. [Current route review](../../research/worker-reports/nvidia-worker-pool.md)

## OpenRouter free account

Use PowerShell 7 from the SYNAPSE checkout. Create a key on a free account without adding credits, a payment method or a bring-your-own-key provider. Enter it at the masked prompt. Run the commands in the same PowerShell session and keep the key out of chat, command text and source control. [OpenRouter key settings](https://openrouter.ai/settings/keys) · [Free account limits](https://openrouter.ai/docs/api/reference/limits)

```powershell
python -B tools/research-workers/worker.py validate --provider openrouter
# Set the session key only when an approved hosted task is ready.
$env:OPENROUTER_API_KEY = Read-Host 'OpenRouter API key' -MaskInput
```

Use `smoke ultra --provider openrouter` and `smoke super --provider openrouter` with the same Python entry point and masked key for the other two routes. Catalogues can be checked without credentials using `validate --provider openrouter` or `validate --provider nvidia`. The actual names, status and source links are in the [provider recovery report](../../research/worker-reports/provider-recovery.md).

Each OpenRouter request checks live prices, exact model and endpoint, and remaining quota on a free account. Requests pin the one approved Nvidia endpoint, with zero price ceilings and provider fallback disabled. Smoke passes require valid synthetic JSON, the reported Nvidia upstream and zero reported cost. The local limit is four launches per minute and twelve per 24 hours. Provider limits continue to apply.

## Direct NVIDIA Build trial

Use a trial-only NVIDIA Build account with remaining free trial allowance, no commercial subscription or linked billing, and current trial terms accepted. With allowance and no billing confirmed, create a key, use a masked PowerShell 7 prompt, and confirm those conditions per command. [NVIDIA Build](https://build.nvidia.com/) · [NVIDIA trial terms](https://assets.ngc.nvidia.com/products/api-catalog/legal/NVIDIA%20API%20Trial%20Terms%20of%20Service.pdf)

```powershell
if (-not $env:NVIDIA_API_KEY) {
    $env:NVIDIA_API_KEY = Read-Host 'NVIDIA Build trial API key' -MaskInput
}
$worker = 'tools/research-workers/worker.py'
$trial = @('--provider', 'nvidia', '--nvidia-trial-only')
python -B $worker list --provider nvidia
```

HTTP 402 or 429 applies to all NVIDIA models. The checkout allows up to 5 launches per rolling minute and 30 per rolling 24 hours, shared by all NVIDIA models, with one concurrent worker enforced by the existing lock. These are local ceilings. Use only confirmed trial credit and observe any lower provider or model limit. Qualify a model only for a pending task that needs it. Confirmed zero-request NVIDIA catalogue and account failures stay in the ledger without using inference slots. Dispatched and unresolved attempts use slots. Provider cooldowns apply even when a preflight sent zero inference requests. A passing smoke stays on record. A missing cost field stays null. See the [receipt and limit register](../../research/worker-reports/nvidia-worker-pool.md).

## Scientific handoff

The III-C units pilot is approved and the one-rack implementation and reference are complete locally. Rerun the exact review and inspect the preserved hosted failure without a key.

```powershell
python -B research/investment-iii-c/verify.py
python -B tools/research-workers/worker.py review iii-c-investment-engine
```

For a future approved hosted task, `queue` stages checked proposals for scientific review. Each NVIDIA invocation selects at most one task. Override selection with `--model` followed by an allowlisted alias or exact API ID. All Nemotron aliases count as one family across providers.

For an open, blocked task, inspect its receipt using `review TASK`. After the defect is addressed, use `resume TASK --provider openrouter --model ultra` if that model is permitted by the task. A second launch requires a changed request profile and remains subject to the original attempt cap. Pending worktrees and receipts remain available for review. Clear the session key when finished with `Remove-Item Env:OPENROUTER_API_KEY` or `Remove-Item Env:NVIDIA_API_KEY`. [Repair details](../../research/worker-reports/worker-execution-repair.md)

## Integrated III-C queue

The Super VL capacity kernel is complete and prospectively verified. Run `python -B research/iii-c-integrated/verify.py` to recheck the exact archive. The bounded queue still holds `iii-c-domestic-ledger`, with a separate model family preferred. From the authenticated trial-only session, run `python -B tools/research-workers/worker.py queue --provider nvidia --nvidia-trial-only` after an allowed model has passed a live smoke and the shared window permits dispatch. The runner preserves failed attempts and halts at scientific review. [Activation and queue record](../../research/worker-reports/final-activation.md)

## Kimi streaming profile

The Kimi route supports the documented NVIDIA SSE format with low reasoning effort, seed 0 and the existing text-only smoke cap. It requires a complete terminal event and the exact smoke JSON. Its receipt exposes timeout phases and usage counters, while reasoning text is discarded. The ordinary two-launch Kimi smoke cap applies. The owner authorized one additional streaming smoke with `--kimi-streaming-retest`, an 85-second response-header allowance, and no change to the token budget. The flag requires the two preserved failed attempts and cannot be reused after the third receipt. [Profile comparison and verification](../../research/worker-reports/kimi-streaming.md)

## Mistral JSON profile

Mistral uses the existing non-streaming NVIDIA transport with low-budget direct answers for smokes and reasoning effort `high` for the approved ledger proposal. For exact settings, the timing gate and review commands, see the [activation record](../../research/worker-reports/mistral-activation.md). The domestic-ledger verifier checks recorded output without executing the proposal.
