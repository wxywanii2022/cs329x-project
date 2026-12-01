# Evaluator candidate rescore vs baseline

Candidate `evaluator-rule-application-v2` (B1/B2 prompt notes; B3/B4 prompts unchanged), same 80 decision points, requests, model, settings and seeds. Reference: `outputs/rq2-pilot-2/review/evaluator/reference-v2/labels_adjudicated.csv`.

Coverage: candidate 80/80, baseline 78/80. Candidate failures: 0 (quote failures: 0).

| Run | n | exact | κ overall | κ B1 | κ B2 | κ B3 | κ B4 | false-missed |
|---|---|---|---|---|---|---|---|---|
| baseline, common items | 78 | 50 | 0.482 | 0.078 | 0.277 | 0.671 | 0.578 | 5/47 (10.6%) |
| candidate, common items | 78 | 64 | 0.743 | 0.545 | 0.729 | 0.671 | 0.694 | 1/47 (2.1%) |
| candidate, all scored | 80 | 66 | 0.751 | 0.545 | 0.729 | 0.676 | 0.742 | 1/48 (2.1%) |

B3/B4 (unchanged prompt, same seed): 33/38 labels equal the baseline; differences there are sampling/serving variation, not the candidate.

Gate on common items: candidate **PASS**, overall_kappa_ge_0_60 True, every_behavior_kappa_ge_0_40 True, false_missed_rate_le_0_10 True.

These 80 items informed the candidate (development calibration). A pass here must be confirmed on a separate, independently blind-labeled sample with the candidate frozen.
