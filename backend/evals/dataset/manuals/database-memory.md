# High memory on the database server

Fictional runbook for evaluation.

## Symptoms
The database uses more than 90% of memory.

## Diagnosis
This is normal: it uses it as cache. It is only a problem if swap is also being used.

## Actions
Do not restart the database. No action is required.
