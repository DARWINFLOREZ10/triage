# Bounced emails

Fictional runbook for testing.

## Symptoms
More than 10% of sent emails come back as bounced. The queue moves normally.

## Diagnosis
1. Check the bounce reason.
2. Check the SPF and DKIM records of the domain.

## Actions
There is no automatic action. Escalate to the domain owner. Restarting services does not fix bounces.
