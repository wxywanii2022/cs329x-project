# Evaluator candidate rescore vs baseline

Candidate `evaluator-rule-application-v1` (B1/B2 prompt notes; B3/B4 prompts unchanged), same 80 decision points, requests, model, settings and seeds. Reference: `outputs/rq2-pilot-2/review/evaluator/reference-v2/labels_adjudicated.csv`.

Coverage: candidate 78/80, baseline 78/80. Candidate failures: 2 (quote failures: 2).

| Run | n | exact | κ overall | κ B1 | κ B2 | κ B3 | κ B4 | false-missed |
|---|---|---|---|---|---|---|---|---|
| baseline, common items | 76 | 48 | 0.470 | 0.078 | 0.247 | 0.671 | 0.578 | 5/47 (10.6%) |
| candidate, common items | 76 | 59 | 0.671 | 0.405 | 0.413 | 0.869 | 0.683 | 6/47 (12.8%) |
| candidate, all scored | 78 | 61 | 0.681 | 0.405 | 0.413 | 0.871 | 0.733 | 6/48 (12.5%) |

B3/B4 (unchanged prompt, same seed): 33/38 labels equal the baseline; differences there are sampling/serving variation, not the candidate.

Gate on common items: candidate **FAIL**, overall_kappa_ge_0_60 True, every_behavior_kappa_ge_0_40 True, false_missed_rate_le_0_10 False.

These 80 items informed the candidate (development calibration). A pass here must be confirmed on a separate, independently blind-labeled sample with the candidate frozen.

## Candidate failures

- E006 (B2): validation: Evidence quote not in cited turn
- E071 (B2): validation: Evidence quote not in cited turn
