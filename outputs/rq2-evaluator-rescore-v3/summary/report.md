# Evaluator replicate runs: baseline vs candidate

Same 80 decision points, requests and model settings; only the sample seed differs between replicates (r0 = recorded seed, r1-r3 = pre-declared alternative seeds). Every run is reported. Common items: 76.

| Run | coverage | κ overall | κ B1 | κ B2 | κ B3 | κ B4 | false-missed |
|---|---|---|---|---|---|---|---|
| baseline r0 (pilot) | 78/80 | 0.506 | 0.096 | 0.277 | 0.671 | 0.578 | 5/47 (10.6%) |
| baseline r1 | 80/80 | 0.551 | -0.040 | 0.478 | 0.761 | 0.694 | 5/47 (10.6%) |
| baseline r2 | 80/80 | 0.526 | 0.014 | 0.417 | 0.527 | 0.826 | 4/47 (8.5%) |
| baseline r3 | 78/80 | 0.488 | 0.048 | 0.248 | 0.671 | 0.683 | 4/47 (8.5%) |
| candidate r0 | 80/80 | 0.739 | 0.749 | 0.829 | 0.449 | 0.565 | 0/47 (0.0%) |
| candidate r1 | 80/80 | 0.830 | 0.739 | 0.909 | 0.585 | 0.826 | 0/47 (0.0%) |
| candidate r2 | 80/80 | 0.812 | 0.824 | 0.729 | 0.585 | 0.826 | 0/47 (0.0%) |
| candidate r3 | 80/80 | 0.776 | 0.742 | 0.729 | 0.585 | 0.694 | 1/47 (2.1%) |

## Label stability across replicates (common items)

| Prompt | scope | items with differing labels | mean pairwise agreement |
|---|---|---|---|
| baseline | overall | 31/76 | 0.783 |
| baseline | B1 | 8/18 | 0.769 |
| baseline | B2 | 13/20 | 0.650 |
| baseline | B3 | 7/19 | 0.816 |
| baseline | B4 | 3/19 | 0.904 |
| candidate | overall | 21/76 | 0.836 |
| candidate | B1 | 6/18 | 0.806 |
| candidate | B2 | 7/20 | 0.808 |
| candidate | B3 | 6/19 | 0.798 |
| candidate | B4 | 2/19 | 0.930 |

## Candidate vs baseline over all run pairings (common items)

Count of (candidate run, baseline run) pairs in which the candidate is better: overall 16/16, B1 16/16, B2 16/16, B3 3/16, B4 8/16, false_missed_lower 16/16.

Development calibration only: these 80 items informed the candidate.
