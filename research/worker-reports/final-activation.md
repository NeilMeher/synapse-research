# Free-model activation and III-C execution record · 29 November 2026

## Actual calls

| Route and model | Result | Attempts this turn |
| --- | --- | --- |
| NVIDIA Kimi K3.1 Pro | Trial preflight passed. The repaired request timed out waiting for response headers after 71.11 s end to end. Configured response wait 60 s, maximum output 1,024 tokens, no HTTP status or usage reported. No successful smoke. | 1 |
| NVIDIA GLM 5.3 Flash | Prior completion-stage failure at 84.90 s remains unclassified. The rolling limit blocked a new diagnostic smoke. | 0 |
| NVIDIA Mistral Large 4 and MiniMax Flash | Documented trial routes. Waiting on the shared rolling window and live smoke. | 0 |
| NVIDIA Direct Ultra and Super | Direct activation pending on the same shared window. The existing OpenRouter successes apply to the OpenRouter routes. | 0 |
| OpenRouter Nemotron Ultra | Reused passing smoke. The prior implementation failure is preserved. | 0 |
| OpenRouter Nemotron 3.5 Super VL | Reused passing smoke. Implemented the III-C resource kernel. HTTP 200, matching model and stop status, 17.52 s, $0 reported. 305 input and 2,574 completion tokens including 2,067 reasoning tokens. The approved ceiling was 4,096. | 1 |
| Nemotron Lightning | Prior successful NVIDIA and OpenRouter smokes and the approved OpenRouter units pilot remain on record. | 0 |

The Kimi request used the documented default low reasoning effort and a non-streaming text reply. The timeout occurred before a response status or validation. GLM documents a non-streaming 1,024-token profile. Mistral documents `reasoning_effort` values `none` and `high`, with omitted effort served as `none`. MiniMax documents token and sampling controls. The runner sends only the supported common parameters and checks response shape locally. No speculative parameter or connectivity retries were dispatched. [Kimi API](https://build.nvidia.com/moonshotai/kimi-k3_1-pro/apireference) · [GLM API](https://build.nvidia.com/z-ai/glm-5-3-flash/apireference) · [Mistral API](https://build.nvidia.com/mistralai/mistral-large-4-1t-a52b/apireference) · [MiniMax API](https://build.nvidia.com/minimaxai/minimax-m3.1-flash/apireference)

Additional expenditure was $0. NVIDIA returned no cost telemetry on the timed-out trial request. At the checkpoint the local NVIDIA budget was 4 of 4 launches in its rolling day. The first reservation expires on 30 November at approximately 17:04 IST, subject to account eligibility and provider limits. OpenRouter used 6 of 12 local rolling-day slots including earlier work. There was no cross-provider paid fallback. The approved trial uses authorized synthetic inputs only.

## Research and remaining queue

Super's substantive source proposal was confined to one file on the pinned worker branch and passed independent exact checks before integration. The durable review identifies the reviewed source checksum and full verification. The original worker receipt and its candidate remain in the worker worktree and local report. Model allocations are provisional and are based on the specific recorded evidence. [Integrated scientific review](../iii-c-integrated/review.md)

The remaining bounded task is `iii-c-domestic-ledger`. The two-sector numerical contract is approved with Mistral as the preferred independent family, then GLM and MiniMax. It can run through the existing queue as soon as one eligible route has a passing smoke and quota. The exact integrated study is already verified using the deterministic reference.

From the SYNAPSE checkout and the existing authenticated, trial-only PowerShell session, qualify the first selected route once eligibility returns. Run the queue only when a slot is available, with at least 61 seconds after a preceding NVIDIA launch.

```powershell
python -B tools/research-workers/worker.py smoke glm --provider nvidia --nvidia-trial-only
python -B tools/research-workers/worker.py queue --provider nvidia --nvidia-trial-only
python -B tools/research-workers/worker.py review iii-c-domestic-ledger
```

The queue continues to enforce the committed task scope, one NVIDIA launch per invocation, two attempts maximum per task with changed-profile recovery, and review before integration. It does not route failures to Codex.
