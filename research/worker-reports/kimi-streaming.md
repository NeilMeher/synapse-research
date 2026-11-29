# NVIDIA Kimi streaming review · 29 November 2026

## The documented profile and the observed failure

The previous trial used one text message, `stream: false`, `Accept: application/json`, and a 1,024-token cap. It omitted seed and reasoning effort. NVIDIA documents both response formats. Its streaming defaults are 16,384 tokens, seed 0 and low reasoning effort. The second live receipt says the runner timed out waiting for response headers before it received an HTTP status. The receipt supplies no evidence of parameter rejection or of whether streaming would have completed. [Kimi API reference](https://build.nvidia.com/moonshotai/kimi-k3_1-pro/apireference)

The narrowly scoped alternative uses the same NVIDIA trial endpoint with `stream: true`, `Accept: text/event-stream`, `reasoning_effort: low`, seed 0, and the documented optional usage reporting. It sends the existing synthetic text fixture with a 1,024-token cap. Larger approved work still obeys the existing NVIDIA task cap. The smoke has a 10-second connection timeout, 45 seconds for response headers, 20 seconds of read inactivity and 75 seconds for the full streamed POST. The total cutoff includes process startup. Preflight retains its existing separate limits.

The adapter assembles only final answer deltas, discards reasoning text, and requires one choice, the expected model, a finish reason and a complete `[DONE]` event. The existing completion guard requires a successful stop, and the smoke compares the resulting JSON against the exact fixture. Execution receipts retain safe HTTP and rate-limit metadata, timeout stage, validated usage counters where offered, and stream event counts. The adapter reads the existing environment key and adds no new credential store or inference command.

## Other NVIDIA routes checked separately

| Model | Documented behavior | Worker profile |
| --- | --- | --- |
| Mistral Large 4 | Supports JSON and SSE. Reasoning effort is `none` or `high`. Omitting the field serves `none`, even though the playground preset is `high`. [Mistral API](https://build.nvidia.com/mistralai/mistral-large-4-1t-a52b/apireference) | Keep non-streaming, with effort omitted. |
| GLM 5.3 Flash | Defaults to non-streaming and 1,024 tokens. Streaming is documented as optional. [GLM API](https://build.nvidia.com/z-ai/glm-5-3-flash/apireference) | Keep non-streaming and the present smoke limit. |
| MiniMax M3.1 Flash | Documents both formats and defaults to streaming, seed 0 and 16,384 tokens. [MiniMax API](https://build.nvidia.com/minimaxai/minimax-m3.1-flash/apireference) | Keep the supported JSON response and small smoke cap. |

## Verification and live gate

Ten offline tests passed, including byte-fragmented UTF-8, framing, reasoning separation, truncated streams, malformed final JSON, the idle and overall timeout paths, cost violations and shared retry limits. The 18 existing runner tests still pass. No live call was dispatched and no additional expenditure occurred.

At inspection, the shared NVIDIA budget held 4 of 4 launches. The earliest slot becomes eligible on **30 November 2026 at 17:03:46 IST**, subject to provider cooldown and any subsequent use. Kimi has also used its separate two-launch smoke allowance. The streaming change does not reset either limit. Both earlier receipts stay on record. The approved III-C domestic ledger remains pending an eligible model family. [Prior activation record](final-activation.md)
