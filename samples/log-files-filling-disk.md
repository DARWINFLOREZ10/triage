# Log files filling up the disk of a service

Fictional runbook for testing.

## Symptoms
The disk of an application server fills up with log files. This is not the database.

## Diagnosis
1. Find the largest log files.
2. Check that automatic rotation is working.

## Actions
- Rotate and compress old logs.

## What not to do
Do not expand the disk: the problem would come back.
