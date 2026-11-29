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

Kimi remains disabled. NVIDIA describes K3.1 Pro as playground-only and the K3 free endpoint as deprecated. OpenCode lists paid Kimi variants. [K3.1 Pro build page](https://build.nvidia.com/moonshotai/kimi-k3_1-pro/build) · [K3 build page](https://build.nvidia.com/moonshotai/kimi-k3/build)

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
$env:NVIDIA_API_KEY = Read-Host 'NVIDIA Build trial API key' -MaskInput
python -B tools/research-workers/worker.py smoke lightning --provider nvidia --nvidia-trial-only
Remove-Item Env:NVIDIA_API_KEY
```

Use `smoke super` with the same provider and trial flags for the other direct route. The direct runner checks the free prototype page and authenticated model visibility before dispatch. The account holder verifies the remaining free entitlement. The local ceiling is one launch per minute and four per 24 hours. If Lightning passes there first, use `run iii-c-units-pilot --provider nvidia --nvidia-trial-only` for the approved pilot. Successful receipts record reported cost when the service returns it. An absent field stays null.

## Scientific handoff

After inspecting the successful pilot's receipt and candidate, the operator can record acceptance with `python -B tools/research-workers/worker.py accept-pilot iii-c-units-pilot`. The command rechecks the exact output and candidate digest. The two investment tasks then need their own live smokes. Use `run iii-c-investment-engine --provider openrouter` for Ultra and `run iii-c-investment-reference --provider openrouter` for Super. The engine can also use Super with `--model-role super`. A matching model family on two providers does not count as an independent source, and the runner blocks reuse of that family for the counterpart. Proposals require source review and independent numerical verification before integration.
