# Evaluator calibration: decision-point journal correction

Analysis version: `decision-point-journal-v1`. Original model outputs are unchanged.

Reference input: `outputs/rq2-pilot-2/review/evaluator/reference-v2/labels_adjudicated.csv`. The collector reads this reference without modifying it; any reference revision is documented separately.

Coverage: **78/80**. Exact agreement: 50/78. Overall kappa: **0.481851**. False-missed: **5/47 (10.64%)**.

| Behavior | Valid n | Kappa |
| --- | --- | --- |
| B1 | 20 | 0.078014 |
| B2 | 20 | 0.277108 |
| B3 | 19 | 0.670520 |
| B4 | 19 | 0.577778 |

Gate: **FAIL**.

Recovered already-accepted calls: E002, E017.
Never attempted: E021, E024.
Failed target calls: none.

The old 76-item report remains in the parent directory as a historical analysis. This analysis uses no model reruns, quote repairs or partial task-score denominators. Changing the supplied reference is not a model improvement; consult its provenance before comparing report versions.
