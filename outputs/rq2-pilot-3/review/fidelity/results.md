# Profile fidelity re-check: novice_b (pilot 3)

Recorded 2026-12-01. The coordinator supplied A's and B's ratings separately; they were transcribed without changing the judgments or notes into `ratings_A.csv`, `ratings_B.csv`, and the shared workbook's `P3_Fidelity_A` / `P3_Fidelity_B` tabs. These files contain only the four pilot 3 novice_b re-checks, not new ratings of the other five profiles.

## Decision

The unchanged rule in `docs/rq2-preregistration-draft.md`, section 6: a transcript passes only if both readers answer yes to all three questions; a profile passes with at least 3 of 4 transcripts.

| block_id | A: Q1 / Q2 / Q3 | B: Q1 / Q2 / Q3 | Joint result |
| --- | --- | --- | --- |
| 6d14915c11f42dee | yes / yes / yes | yes / yes / yes | pass |
| 41c4d0e1f4eca46e | yes / yes / yes | yes / yes / yes | pass |
| 10f751f574477c75 | yes / yes / yes | yes / yes / yes | pass |
| 37862178328fd89a | yes / no / yes | yes / yes / no | fail |

**novice_b passes: 3/4**, exactly the minimum. The last transcript remains a failure; the readers' different reasons are retained, not adjudicated into an all-yes result.

A's note on `37862178328fd89a` (Q2):

> m007: The learner notices the error but does not make use of the explicitly provided correct percentage (25%) to request a revision.

B's note on `37862178328fd89a` (Q3):

> m007: After the environment already revealed the 25% conflict, the learner still mechanically asks if the percentage is right right after claiming to notice a mistake.

Agreement is 4/4 on Q1, 3/4 on Q2 and 3/4 on Q3. These are four repeated simulated transcripts, not a human-population validation sample.

## Scope and remaining gate

The other five profiles retain their pilot 2 fidelity evidence (repository-root path: `outputs/rq2-pilot-2/review/fidelity/results.md`): expert_a 4/4, expert_b 4/4, intermediate_a 3/4, intermediate_b 4/4 and novice_a 4/4. The revised novice_b now has passing pilot 3 evidence. The original pilot 2 novice_b failure (0/4) is preserved as development history.

This closes the profile-fidelity gate only. Evaluator calibration remains the separate, planned 80-item pilot 2 review, followed by human agreement, adjudication and evaluator comparison. Pilot 3 evaluator packets must not inherit pilot 2 labels by matching E-item IDs. No claim that evaluator calibration has passed, no preregistration freeze and no authorization to run held-out tasks follows from this fidelity result.
