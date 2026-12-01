# Evaluator candidate rescore vs baseline

Candidate `evaluator-rule-application-v1` (B1/B2 prompt notes; B3/B4 prompts unchanged), same 80 decision points, requests, model, settings and seeds. Reference: `outputs/rq2-pilot-2/review/evaluator/reference-v2/labels_adjudicated.csv`.

Coverage: candidate 78/80, baseline 78/80. Candidate failures: 2 (quote failures: 2).

| Run | n | exact | κ overall | κ B1 | κ B2 | κ B3 | κ B4 | false-missed |
|---|---|---|---|---|---|---|---|---|
| baseline, common items | 76 | 50 | 0.506 | 0.096 | 0.277 | 0.671 | 0.578 | 5/47 (10.6%) |
| candidate, common items | 76 | 61 | 0.713 | 0.652 | 0.457 | 0.594 | 0.826 | 5/47 (10.6%) |
| candidate, all scored | 78 | 63 | 0.722 | 0.652 | 0.457 | 0.600 | 0.857 | 5/48 (10.4%) |

B3/B4 (unchanged prompt, same seed): 33/38 labels equal the baseline; differences there are sampling/serving variation, not the candidate.

Gate on common items: candidate **FAIL**, overall_kappa_ge_0_60 True, every_behavior_kappa_ge_0_40 True, false_missed_rate_le_0_10 False.

These 80 items informed the candidate (development calibration). A pass here must be confirmed on a separate, independently blind-labeled sample with the candidate frozen.

## Candidate failures

- E063 (B1): validation: Evidence quote not in cited turn
- E077 (B1): validation: Evidence quote not in cited turn
