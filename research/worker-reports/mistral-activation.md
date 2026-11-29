# NVIDIA Mistral Large 4 activation · 29 November 2026

## Provider configuration

The runner verified the public free prototype listing for `mistralai/mistral-large-4-1t-a52b` and found the NVIDIA key in its environment. The existing protected preflight still requires trial-only confirmation and checks the authenticated model catalogue before each possible inference. This turn used only the public documentation and public listing. [NVIDIA Build](https://build.nvidia.com/mistralai/mistral-large-4-1t-a52b/build) · [API reference](https://build.nvidia.com/mistralai/mistral-large-4-1t-a52b/apireference)

NVIDIA requires the model and messages in the request body, with bearer authorization and JSON request content. The runner selects `application/json` with the optional `Accept` header. The example's stream flag, reasoning effort, token limit, temperature, top-p and penalties are adjustable. The tour defaults for temperature, top-p and the penalties are 0.5, 1, 0 and 0. The runner uses the server's sampling defaults. The API describes reasoning effort `none` and `high`; an omitted effort is served as `none` even though the UI preset is high. The token cap counts reasoning and answer tokens. The reference does not list a forced response schema argument.

| Task | Reasoning effort | Completion cap | Time bounds |
| --- | --- | --- | --- |
| Minimal text smoke | `none` | 1,024 | 10 s connection and 60 s per response phase |
| Approved units fixture, if assigned | `none` | 2,048 | 10 s connection and up to 60 s per response phase |
| Approved domestic-ledger proposal | `high` | 4,096 | 10 s connection and 75 s per response phase |

Each request uses the existing non-streaming JSON transport. The runner requires the exact returned model, a normal stop, and a nonempty assistant answer. The smoke accepts only the predetermined fixture. The proposal must pass the scoped Python shape and worktree checks before it can await review. Reasoning text is discarded and the receipt records only its presence and numeric usage where reported. HTTP result, elapsed time, token counters, timeout category, finish reason and cost telemetry remain sanitized. Tested failures include truncation, wrong model, erroneous response shape and a nonzero reported charge.

## Live status and scientific preparation

The NVIDIA rolling-day limit was **4 of 4** and the local gate rejected dispatch. No authenticated API call or inference occurred, so there is no Mistral HTTP result, token measurement, provider cost telemetry or candidate file. Additional expenditure was $0. The first shared slot is due on **30 November 2026 at 17:03:46 IST**, subject to cooldown and other use. The shared one-per-minute guard also applies. The queue still prefers Mistral for `iii-c-domestic-ledger`, with the previously approved alternatives. A permanent reference or review role requires successful substantive evidence.

The [independent ledger verifier](../iii-c-integrated/verify_domestic.py) checks the unique gross-output solution by substitution into both producer balances, each column's domestic value added, canonical exact fractions and monetary closure. The existing procurement bill gives direct-import amounts of 1 per local-heavy rack and 5 per alternative rack in the frozen date-zero monetary units. The closed two-sector input accounting has no separate intermediate-import coefficient. The verifier cross-checks four source-by-rack-count procurement balances, four other exact cases and ten malformed inputs. Its self-check used the existing trusted numerical study and independently matched the hand-derived one-rack answers. These are offline acceptance preparations, with no claimed Mistral result. The worker contract and frozen results remain unchanged.

## Authorized handoff after capacity returns

In the authenticated trial-only PowerShell session, run the smoke once. Run the task only after a passing receipt and another eligible NVIDIA launch slot.

```powershell
python -B tools/research-workers/worker.py smoke mistral --provider nvidia --nvidia-trial-only
python -B tools/research-workers/worker.py run iii-c-domestic-ledger --provider nvidia --model mistral --nvidia-trial-only
python -B tools/research-workers/worker.py review iii-c-domestic-ledger
python -B research/iii-c-integrated/verify_domestic.py self-check
```

Review the assigned proposal and its hash before collecting results from approved source. `python -B research/iii-c-integrated/verify_domestic.py fixtures` emits the inputs. For each input label record either `{"result": ...}` or `{"error": "ValueError"}`. Then run `python -B research/iii-c-integrated/verify_domestic.py verify replies.json`. The verifier reads result data and does not execute worker proposals. Keep the acceptance inputs and expected values out of provider prompts. Programme III-B.2 remains the next dedicated financial investigation.
