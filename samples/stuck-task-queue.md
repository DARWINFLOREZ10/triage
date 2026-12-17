# Stuck task queue

Fictional runbook for testing.

## Symptoms
The email sending queue is over 1,000 pending tasks and keeps growing.

## Diagnosis
1. Check that the workers are running.
2. Check whether a single task keeps failing and being retried.
3. Check the connection to Redis.

## Actions
- If no workers are running, restart them.
- If a task always fails, move it to the error queue.

## What not to do
Do not purge the whole queue: pending emails would be lost.
