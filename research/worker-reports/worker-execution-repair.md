# Worker execution repair · 29 November 2026

## Diagnosis from preserved receipts

| Attempt | What the receipt proves | What remains unknown |
| --- | --- | --- |
| OpenRouter Ultra investment engine | HTTP 200, $0 reported, 582 prompt tokens, exactly 2,048 completion tokens at the configured cap, 45.54 s. The old payload sent plain text without a forced response schema. The old completion gate then failed before any Python validation. | The old gate merged a returned model mismatch, unexpected choice count and any non-stop finish reason. The receipt lacks the returned model, finish reason, generation ID, final text and reasoning usage. Token exhaustion is consistent with the count. Truncation, reasoning consumption, model mismatch and response-shape failures cannot be established individually. |
| NVIDIA Kimi K3.1 Pro smoke | Completion stage was reached after trial preflight. One attempt, 83.80 s, no HTTP status recorded. | The old client merged connection and response timeouts, malformed responses and other transport errors. Timing includes preflight and cannot classify the error. |
| NVIDIA GLM 5.3 Flash smoke | Completion stage was reached after trial preflight. One attempt, 84.90 s, no HTTP status recorded. | Same diagnostic limitation. |

The original three receipts were preserved byte for byte. The repaired Ultra recovery command was stopped by the missing OpenRouter key before dispatch. The NVIDIA key was also unavailable. No authenticated request, provider retry or additional spending occurred.

## Bounded repair

- OpenRouter budgets are 1,024 completion tokens for smokes, 4,096 for exact units fixtures and 8,192 for source proposals. The live zero-price endpoint records confirmed that `max_tokens` is supported with ceilings of 65,536 for Ultra, 131,072 for Super VL and 65,536 for Lightning. The runner rechecks endpoint ceilings before sending. NVIDIA Direct and OpenCode retain the conservative 2,048-token ceiling for tasks, and use 1,024 for smokes. [Ultra endpoint](https://openrouter.ai/api/v1/models/nvidia/nemotron-3-ultra-550b-a55b:free/endpoints) · [Super endpoint](https://openrouter.ai/api/v1/models/nvidia/nemotron-3.5-super-vl:free/endpoints) · [Lightning endpoint](https://openrouter.ai/api/v1/models/nvidia/nemotron-3.5-lightning:free/endpoints)
- The client records sanitized requested and returned model IDs, normalized and native finish reasons, HTTP status, configured budget, reasoning usage if supplied, timeout phase and validation failure. For OpenRouter it also records the generation ID when it fits the documented identifier shape. A length stop always fails. JSON and Python validation remain local. [OpenRouter response and usage schema](https://openrouter.ai/docs/api_reference/overview#finish-reason)
- The HTTPS client distinguishes connection, write, header and body timeouts. Malformed or incomplete responses get their own categories. The connect socket timeout is capped at 10 seconds. The smoke response timeout is 60 seconds, units at most 60 seconds, and investment proposals remain at their manifest setting of 75 seconds. These are I/O limits with a separate body-read budget and preflight checks. Elapsed time is measured across the full operation.
- A blocked, still-approved task can use explicit `resume` after a changed route or request budget. The runner checks a hash over the provider, model, approved prompt, token budget and timeout. The two-attempt cap and existing cooldown, quota and approval gates remain in force. A candidate already staged can still be checked on resume without contacting the provider.

The bounded investment task was completed locally. The failed hosted attempt remains in the review view, while the queue closes the two completed scientific tasks. [Scientific review](../investment-iii-c/review.md)
