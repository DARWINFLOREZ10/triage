# Failures after a configuration change

Fictional runbook for evaluation.

## Symptoms
Errors appear after editing an environment variable, without a new version being released.

## Diagnosis
Review the history of configuration changes.

## Actions
Restore the previous value by hand. Rolling back the release does not help, because the code did not change.
