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
| `python -B tools/research-workers/worker.py run iii-c-units-pilot` | Starts the approved hosted pilot once its role has passed smoke testing. |
| `python -B tools/research-workers/worker.py verify iii-c-baseline-replay` | Repeats the three deterministic baseline checks within the pinned local worktree. |
| `python -B tools/research-workers/worker.py resume iii-c-units-pilot` | Checks a preserved candidate or makes a bounded second attempt after a recorded interruption. |
| `python -B tools/research-workers/worker.py review iii-c-units-pilot` | Prints the compact record for Codex and owner review, including actual requests, tests, candidate hash and file scope where available. |

The live route uses `opencode/nemotron-3.5-lightning-free` or `opencode/nemotron-3.5-super-vl-free`. A pinned standalone OpenCode runs in a fresh local scratch directory with an isolated home and a minimal environment. The request guard sends one sanitized prompt through the selected anonymous free endpoint, with no tools, at most 2,048 output tokens and no retry. It excludes the CLI's generated machine and project context from the message body. The runner uses one lock and respects `Retry-After` across both models. A second launch requires explicit resume and remains subject to the per-task limit. The worker child inherits no API tokens, GitHub credentials, or provider configuration. The original units workflow stages a data proposal. III-C investment tasks can stage source for static inspection. The runner never imports or executes model-generated code.

An approved task package is versioned in [the queue](../../research/task-board/queue.json). Pass explicit synthetic inputs only. The two trial models' terms permit use of logs for security and product improvement. Keep unpublished or personal data local. The routes below apply to the synthetic smoke, the existing synthetic units fixture and the approved one-rack contract. [Prices and NVIDIA trial privacy](https://opencode.ai/docs/console/models/) · [Public pricing API](https://opencode.ai/docs/console/api/models/)

The local runner writes only an accepted, previously absent candidate into an isolated worktree starting from the pinned scientific revision. It rejects unrelated changes and does not publish anything. The worker leaves the scientific state at awaiting review. Resume preserves the prior candidate and its checksum. Hosted attempts and safe local receipts live under `.worker-local/reports`, which Git ignores. Historical archives and production are outside the worker's output boundary. [Constitution](../../RESEARCH_CONSTITUTION.md)

Kimi K3.1 Pro is eligible for a direct NVIDIA trial smoke after reevaluation of the current Build instructions. The retired K3 endpoint and paid Kimi routes remain excluded. [Current route review](../../research/worker-reports/nvidia-worker-pool.md)

## OpenRouter free account

Use PowerShell 7 from the SYNAPSE checkout. Create a key on a free account without adding credits, a payment method or a bring-your-own-key provider. Enter it at the masked prompt. Run the commands in the same PowerShell session and keep the key out of chat, command text and source control. [OpenRouter key settings](https://openrouter.ai/settings/keys) · [Free account limits](https://openrouter.ai/docs/api/reference/limits)

```powershell
$env:OPENROUTER_API_KEY = Read-Host 'OpenRouter API key' -MaskInput
python -B tools/research-workers/worker.py smoke lightning --provider openrouter
if ($LASTEXITCODE -eq 0) {
    python -B tools/research-workers/worker.py run iii-c-units-pilot --provider openrouter
    python -B tools/research-workers/worker.py review iii-c-units-pilot
}
Remove-Item Env:OPENROUTER_API_KEY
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
python -B $worker smoke kimi @trial
```

Wait at least 61 seconds after each completed launch before starting another NVIDIA command that can send inference. Run `python -B $worker smoke glm @trial` to qualify the second family. Use `mistral` or `minimax` as alternatives if a priority model fails its content or model check. HTTP 402 or 429 applies to all NVIDIA models. Follow the recorded cooldown and remaining trial allowance. The local limit remains one per rolling minute and four per rolling 24 hours, shared by all NVIDIA models. A passing smoke does not need repeating. A missing cost field stays null. See the [receipt and limit register](../../research/worker-reports/nvidia-worker-pool.md).

## Scientific handoff

The III-C units pilot is approved in this checkout. After two distinct families pass live smoke tests, run the queue from the authenticated PowerShell session when allowance is available.

```powershell
python -B $worker queue @trial
# Run again when the next request is eligible.
python -B $worker queue @trial
python -B $worker review iii-c-investment-engine
python -B $worker review iii-c-investment-reference
```

Each NVIDIA queue invocation selects at most one task from the committed board. An empty result means no approved task can launch at that moment. To select an explicit model, append `--model kimi` to `run iii-c-investment-engine @trial`, or `--model glm` to `run iii-c-investment-reference @trial`. Aliases and exact API IDs both work. Namespaces are the conservative family comparison for this registered pool. All Nemotron aliases count as one family across providers. Failed task attempts are preserved and another task attempt requires explicit resume. The queue leaves successful candidates awaiting scientific review.

Review source in each assigned worktree. After trusted source review, collect the implementation and reference outputs for the checker’s `fixtures` inputs as two local JSON maps. For each fixture name record either `{"result": ...}` or `{"error": "ValueError"}`. Then run `python -B research/specifications/iii-c-investment-acceptance.py verify implementation.json reference.json`. This validates the recorded values and errors without executing either proposal. Clear the session key when finished with `Remove-Item Env:NVIDIA_API_KEY`.
