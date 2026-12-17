# 500 errors in the inventory API

Fictional runbook for evaluation.

## Symptoms
500 responses when querying stock levels.

## Diagnosis
It is almost always because the central warehouse, an external system, is not responding.

## Actions
Do not roll back or restart. Turn on read-only mode by hand and contact the warehouse provider.
