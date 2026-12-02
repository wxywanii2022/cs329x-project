# Evaluator candidate rescore vs baseline

Candidate `evaluator-rule-application-v3` (B1/B2 prompt notes; B3/B4 prompts unchanged), same 80 decision points, requests, model, settings and seeds. Reference: `outputs/rq2-pilot-2/review/evaluator/reference-v2/labels_adjudicated.csv`.

Coverage: candidate 80/80, baseline 79/80. Candidate failures: 0 (quote failures: 0).

| Run | n | exact | κ overall | κ B1 | κ B2 | κ B3 | κ B4 | false-missed |
|---|---|---|---|---|---|---|---|---|
| baseline, common items | 79 | 56 | 0.567 | -0.143 | 0.709 | 0.904 | 0.893 | 2/49 (4.1%) |
| candidate, common items | 79 | 65 | 0.753 | 0.516 | 0.605 | 0.903 | 0.796 | 0/49 (0.0%) |
| candidate, all scored | 80 | 66 | 0.758 | 0.516 | 0.605 | 0.903 | 0.812 | 0/50 (0.0%) |

B3/B4 (unchanged prompt, same seed): 34/39 labels equal the baseline; differences there are sampling/serving variation, not the candidate.

Gate on common items: candidate **PASS**, overall_kappa_ge_0_60 True, every_behavior_kappa_ge_0_40 True, false_missed_rate_le_0_10 True.

These 80 items informed the candidate (development calibration). A pass here must be confirmed on a separate, independently blind-labeled sample with the candidate frozen.
