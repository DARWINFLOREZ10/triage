# Rising 500 errors in the payments API

Fictional runbook for testing.

## Symptoms
The rate of 500 responses stays above 5% for more than five minutes.

## Diagnosis
1. Check whether there was a deployment in the last 30 minutes.
2. Check the usage of the database connection pool.
3. Find the most repeated exception in the logs.

## Actions
- If it matches a deployment, roll back to the previous version.
- If the pool is exhausted, restart the API service.

## Approval
Rolling back to a previous version requires approval from an administrator.
