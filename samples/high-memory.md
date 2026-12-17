# High memory on a service

Fictional runbook for testing.

## Symptoms
A service uses more than 90% of its memory and it does not go down.

## Diagnosis
1. Check whether memory keeps growing, which points to a leak.
2. Identify the process that uses the most.

## Actions
- Restart the service to free the memory.
- Open a ticket to fix the leak.
