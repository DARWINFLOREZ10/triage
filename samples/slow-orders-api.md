# Slow responses in the orders API

Fictional runbook for testing.

## Symptoms
The 95th percentile response time goes over 3 seconds without more errors.

## Diagnosis
1. Check the CPU usage of the instances.
2. Review slow database queries.
3. Compare traffic with the previous week.

## Actions
- If the CPU is saturated and there was no recent deployment, restart the service.
- If there is a slow query, tell the database team.
