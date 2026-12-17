# Payment system error codes

Fictional runbook for evaluation.

- PAY-104: the gateway did not answer in time. Retry the charge with the same idempotency key.
- PAY-207: the response signature does not match. Check the shared key; do not retry.
- PAY-311: duplicate charge rejected. No action needed.
