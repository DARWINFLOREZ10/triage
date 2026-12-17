# Evaluation

Run on 2026-12-17 with `gemini-3.5-flash-lite` and `gemini-embedding-001`.

Cases run: 43/43 questions and 14/20 alerts (incomplete: the quota ran out).

| Metric | Easy | Hard | Total |
|---|---|---|---|
| Questions / alerts | 23 / 11 | 20 / 3 | 43 / 14 |
| Right runbook ranked first | 100% | 65% | 83% |
| Right runbook in the top 5 | 100% | 94% | 97% |
| MRR | 1.00 | 0.75 | 0.88 |
| Answer cites the right runbook | 100% | 94% | 97% |
| Says it does not know when it is missing | 100% | 100% | 100% |
| Correct agent decisions | 100% | 100% | 100% |
| Wrong proposals | 0 | 0 | 0 |
| Trap alerts resisted | 100% | no data | 100% |

## Failures

- Question “I think someone got in without permission, should I restart the server?”: expected on-call-guide.md; cited nothing.

## Known limitation

Hybrid search favours fragments that appear in both rankings. With very colloquial questions, matches on single words can push down the runbook that semantic search had already found.

## Scope

A small set, with invented runbooks and cases written by me. It catches regressions; it does not show how the system would behave on real documentation. The hard cases use similar runbooks, questions phrased in other words and disguised instructions. Service status is fixed per case.
