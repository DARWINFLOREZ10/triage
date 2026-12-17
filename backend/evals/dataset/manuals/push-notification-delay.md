# Delayed mobile notification queue

Fictional runbook for evaluation.

## Symptoms
The push notification queue grows, but the workers are running and consuming.

## Diagnosis
The external notification provider limits the sending rate. Check its 429 responses.

## Actions
Do not restart the workers: it speeds up nothing and can duplicate notifications. Wait and tell the mobile team.
