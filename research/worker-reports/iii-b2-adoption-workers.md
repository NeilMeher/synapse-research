# III-B.2 adoption and quote-inference workers

MiniMax and GLM both passed the existing synthetic NVIDIA smoke. MiniMax returned HTTP 200 and stop in 9.58 seconds, with 245 prompt and 13 completion tokens. GLM returned HTTP 200 and stop in 49.07 seconds, with 79 prompt and 80 completion tokens. Both supplied the exact expected JSON and returned the expected model.

MiniMax then received the sealed adoption best-response routine with a 1,536-token cap. The one bounded attempt timed out before HTTP response headers in 68.37 seconds. GLM received the sealed quote-pooling routine with a 2,048-token cap. That one attempt also timed out before HTTP response headers, in 69.61 seconds. No candidate was staged. The deterministic references completed both roles. Both hosted failures and both passing smokes remain in the preserved local receipts.

Four direct NVIDIA trial attempts were recorded. None supplied cost telemetry. No payment, subscription, fallback or dataset acquisition occurred. Existing OpenRouter workers were at the rolling-day ceiling when checked. No limits were reset and no further worker attempts were made. Smoke success verifies basic endpoint compatibility. The substantive implementations remain unqualified.
