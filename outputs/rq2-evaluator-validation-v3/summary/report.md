# Evaluator v3 on the independent validation sample

Reference: outputs/rq2-pilot-3/review/validation-v1/labels_adjudicated.csv (67 A/B agreements + 13 judge decisions). Prompt v3 frozen at commit 4b5066d. Same requests, model and settings as the pilot evaluator; r0 = recorded seeds, r1-r3 = pre-declared alternative seeds. Every run is reported.

| Run | n | κ overall | κ B1 | κ B2 | κ B3 | κ B4 | false-missed | gate |
|---|---|---|---|---|---|---|---|---|
| old evaluator (pilot 3) | 79 | 0.567 | -0.143 | 0.709 | 0.904 | 0.893 | 2/49 (4.1%) | fail |
| v3 r0 | 80 | 0.758 | 0.516 | 0.605 | 0.903 | 0.812 | 0/50 (0.0%) | PASS |
| v3 r1 | 80 | 0.759 | 0.528 | 0.529 | 0.740 | 1.000 | 0/50 (0.0%) | PASS |
| v3 r2 | 80 | 0.790 | 0.658 | 0.529 | 0.818 | 1.000 | 0/50 (0.0%) | PASS |
| v3 r3 | 80 | 0.685 | 0.365 | 0.470 | 0.817 | 0.903 | 0/50 (0.0%) | fail |

Items with differing labels across the 4 v3 runs: B1 13/20, B2 12/20, B3 4/20, B4 3/20

Most frequent v3 disagreements (item, behavior, reference→v3, runs):
- V004 B2 2→1 ×4
- V075 B2 2→1 ×4
- V002 B3 0→N/A ×3
- V072 B1 0→1 ×3
- V024 B2 0→1 ×2
- V039 B1 0→1 ×2
- V048 B3 2→N/A ×2
- V051 B1 1→2 ×2
- V068 B1 0→N/A ×2
- V001 B2 2→1 ×2
- V009 B2 0→1 ×2
- V035 B1 2→1 ×2
- V055 B3 0→N/A ×2
- V062 B2 0→1 ×2
