# Evaluator candidate rescore vs baseline

Candidate `evaluator-rule-application-v1` (B1/B2 prompt notes; B3/B4 prompts unchanged), same 80 decision points, requests, model, settings and seeds. Reference: `outputs/rq2-pilot-2/review/evaluator/reference-v2/labels_adjudicated.csv`.

Coverage: candidate 79/80, baseline 78/80. Candidate failures: 1 (quote failures: 1).

| Run | n | exact | κ overall | κ B1 | κ B2 | κ B3 | κ B4 | false-missed |
|---|---|---|---|---|---|---|---|---|
| baseline, common items | 77 | 50 | 0.493 | 0.078 | 0.315 | 0.671 | 0.578 | 4/46 (8.7%) |
| candidate, common items | 77 | 58 | 0.645 | 0.262 | 0.714 | 0.594 | 0.683 | 2/46 (4.3%) |
| candidate, all scored | 79 | 60 | 0.656 | 0.262 | 0.714 | 0.600 | 0.733 | 2/47 (4.3%) |

B3/B4 (unchanged prompt, same seed): 34/38 labels equal the baseline; differences there are sampling/serving variation, not the candidate.

Gate on common items: candidate **FAIL**, overall_kappa_ge_0_60 True, every_behavior_kappa_ge_0_40 False, false_missed_rate_le_0_10 True.

These 80 items informed the candidate (development calibration). A pass here must be confirmed on a separate, independently blind-labeled sample with the candidate frozen.

## Candidate failures

- E045 (B2): validation: Evidence quote not in cited turn
