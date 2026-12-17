# Database disk almost full

Fictional runbook for testing.

## Symptoms
Disk usage on the database server is above 90%.

## Diagnosis
1. Identify the tables that grew the most in the last week.
2. Check the size of logs and temporary files.

## Actions
- Rotate and compress old logs.
- Expand the volume if the growth is legitimate.

## What not to do
Do not delete rows or data files by hand.
