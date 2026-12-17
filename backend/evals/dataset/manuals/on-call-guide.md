# General on-call guide

Fictional runbook for evaluation.

## Before acting
Confirm that the alert is still active and nobody else is handling it. Note in the incident channel who takes ownership, so two people do not apply different actions at once.

## Severity
An incident is critical when customers cannot pay or cannot sign in. It is high when an important feature is degraded but there is an alternative. It is medium when it affects internal processes and can wait for working hours.

## Communication
For critical incidents a first update is published within fifteen minutes and then every thirty. The message says what is affected, since when and what is being done. No fix times that cannot be met are promised.

## Escalation
If there is no clear hypothesis after twenty minutes, call the second on-call person. If unauthorised access is suspected, tell the security lead immediately and restart nothing, to preserve evidence.

## Afterwards
Every critical incident gets a blameless review within five days, with the causes, what worked and the pending tasks, each with an owner and a date.
