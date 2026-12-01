# Evaluator replicate runs: baseline vs candidate

Same 80 decision points, requests and model settings; only the sample seed differs between replicates (r0 = recorded seed, r1-r3 = pre-declared alternative seeds). Every run is reported. Common items: 71.

| Run | coverage | κ overall | κ B1 | κ B2 | κ B3 | κ B4 | false-missed |
|---|---|---|---|---|---|---|---|
| baseline r0 (pilot) | 78/80 | 0.532 | 0.122 | 0.284 | 0.671 | 0.578 | 4/46 (8.7%) |
| baseline r1 | 80/80 | 0.558 | -0.017 | 0.414 | 0.761 | 0.694 | 5/46 (10.9%) |
| baseline r2 | 80/80 | 0.530 | 0.042 | 0.346 | 0.527 | 0.826 | 4/46 (8.7%) |
| baseline r3 | 78/80 | 0.507 | 0.070 | 0.219 | 0.671 | 0.683 | 4/46 (8.7%) |
| candidate r0 | 80/80 | 0.575 | 0.418 | 0.362 | 0.409 | 0.683 | 6/46 (13.0%) |
| candidate r1 | 79/80 | 0.676 | 0.277 | 0.695 | 0.594 | 0.683 | 2/46 (4.3%) |
| candidate r2 | 78/80 | 0.714 | 0.682 | 0.389 | 0.594 | 0.826 | 5/46 (10.9%) |
| candidate r3 | 78/80 | 0.710 | 0.490 | 0.362 | 0.869 | 0.683 | 6/46 (13.0%) |

## Label stability across replicates (common items)

| Prompt | scope | items with differing labels | mean pairwise agreement |
|---|---|---|---|
| baseline | overall | 28/71 | 0.791 |
| baseline | B1 | 7/16 | 0.781 |
| baseline | B2 | 11/17 | 0.647 |
| baseline | B3 | 7/19 | 0.816 |
| baseline | B4 | 3/19 | 0.904 |
| candidate | overall | 25/71 | 0.793 |
| candidate | B1 | 10/16 | 0.646 |
| candidate | B2 | 6/17 | 0.784 |
| candidate | B3 | 8/19 | 0.746 |
| candidate | B4 | 1/19 | 0.974 |

## Candidate vs baseline over all run pairings (common items)

Count of (candidate run, baseline run) pairs in which the candidate is better: overall 16/16, B1 16/16, B2 13/16, B3 6/16, B4 6/16, false_missed_lower 4/16.

Development calibration only: these 80 items informed the candidate.
