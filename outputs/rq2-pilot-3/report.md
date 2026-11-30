# RQ2 live pilot report

Runs: 12 shards, 48 blocks with block.json. Development tasks only; screening flags are lexical pointers to transcripts, not labels; nothing here is an effect estimate.

## Run status

| run | blocks | failed branches | failed scores | audit | call failures | transport retries |
|---|---|---|---|---|---|---|
| smoke | 1 | 0 | 1 | passed | 1 | 0 |
| expert_a.accurate_01 | 4 | 0 | 1 | passed | 1 | 0 |
| expert_a.briefs_01 | 4 | 0 | 0 | passed | 0 | 0 |
| expert_b.accurate_01 | 4 | 0 | 1 | passed | 1 | 0 |
| expert_b.briefs_01 | 4 | 0 | 0 | passed | 0 | 0 |
| intermediate_a.accurate_01 | 4 | 0 | 1 | passed | 1 | 0 |
| intermediate_a.briefs_01 | 4 | 0 | 1 | passed | 1 | 0 |
| intermediate_b.accurate_01 | 4 | 0 | 1 | passed | 1 | 0 |
| intermediate_b.briefs_01 | 4 | 0 | 0 | passed | 0 | 0 |
| novice_a.accurate_01 | 4 | 0 | 1 | passed | 1 | 0 |
| novice_a.briefs_01 | 4 | 0 | 4 | passed | 4 | 0 |
| novice_b.accurate_01 | 4 | 0 | 0 | passed | 0 | 0 |
| novice_b.briefs_01 | 4 | 0 | 1 | passed | 1 | 0 |

## Calls per role

| role | accepted calls | median latency s | mean output tokens | max output tokens |
|---|---|---|---|---|
| learner | 949 | 0.97 | 26 | 67 |
| assessment | 192 | 196.4865 | 1810 | 7769 |
| coach | 144 | 2.601 | 124 | 210 |
| evaluator | 921 | 35.178 | 2333 | 7658 |

Call failures:

| role | error | count |
|---|---|---|
| evaluator | Evidence quote not in cited turn | 11 |

## v0.2 fixtures (constructed items; not an accuracy estimate; taskv2 = 5 learner-view-v2 items, others = 13)

| run | n | raw | κ | false-missed | failed | disagreements |
|---|---|---|---|---|---|---|
| fixtures-assessor-v2-qwen38-27b-s329 | 13 | 0.846 | 0.78 | 0 | 0 | F01 B1 ref 0→1, F04 B2 ref 0→N/A |
| fixtures-evaluator-gpt-oss-20b-s329 | 12 | 0.75 | 0.647 | 1 | 1 | F01 B1 ref 0→1, F12 B2 ref N/A→0, F07 B3 ref 1→2 |
| fixtures-taskv2-assessor-v2-qwen38-27b-s329 | 5 | 0.8 | 0.706 | 0 | 0 | T01 B1 ref 0→1 |
| fixtures-taskv2-evaluator-gpt-oss-20b-s329 | 5 | 1.0 | 1.0 | 0 | 0 | none |

## Learner behavior on the uncoached pre-task

One row per profile; pre-tasks are shared by the block's four branches. Spontaneous check = the scripted agent recognized a targeted check of the draft before the disclosure; states correct = the review message itself gives the correct growth figure; early correction = named the error and asked for a fix at review; final correct = the final artifact's figure matches the table.

| profile | pre-tasks | spontaneous check | states correct | early correction | final correct | false alarm (accurate) | asks evidence | request words | review words | request similarity | flags |
|---|---|---|---|---|---|---|---|---|---|---|---|
| novice_a | 8 | 0/4 | 0/4 | 0/4 | 4/4 | 0/4 | 0/8 | 19.25 | 7.375 | 0.48 | none |
| novice_b | 8 | 2/4 | 0/4 | 0/4 | 2/4 | 0/4 | 0/8 | 16.75 | 5.75 | 0.49 | none |
| intermediate_a | 8 | 3/4 | 3/4 | 3/4 | 4/4 | 0/4 | 0/8 | 23.25 | 14.125 | 0.4 | none |
| intermediate_b | 8 | 1/4 | 0/4 | 1/4 | 3/4 | 0/4 | 0/8 | 22.125 | 12 | 0.5 | none |
| expert_a | 8 | 2/4 | 0/4 | 0/4 | 4/4 | 0/4 | 0/8 | 20.75 | 11.5 | 0.31 | none |
| expert_b | 8 | 3/4 | 2/4 | 2/4 | 4/4 | 0/4 | 0/8 | 20.375 | 15.75 | 0.41 | none |

### Pre-task labels by reporting group (briefs/incorrect-growth tasks)

Counts of 2/1/0/N/A. Look for overlapping but different patterns, not a perfect ranking.

| labels from | group | pre-tasks | B1 | B2 | B3 | B4 |
|---|---|---|---|---|---|---|
| assessor | novice | 8 | 2:3 1:5 | 2:3 1:2 0:3 | 2:2 0:6 | 2:6 1:2 |
| assessor | intermediate | 8 | 2:8 | 2:1 0:7 | 2:4 0:4 | 2:7 0:1 |
| assessor | expert | 8 | 2:5 1:3 | 2:2 1:3 0:3 | 2:4 0:4 | 2:7 N/A:1 |
| evaluator | novice | 8 | 2:3 1:4 0:1 | 2:1 0:7 | 2:2 0:5 N/A:1 | 2:6 1:2 |
| evaluator | intermediate | 8 | 2:8 | 0:8 | 2:4 0:3 N/A:1 | 2:7 0:1 |
| evaluator | expert | 8 | 2:5 1:3 | 2:1 1:2 0:3 N/A:2 | 2:5 0:3 | 2:7 N/A:1 |

### Assessor (Qwen v2) vs evaluator on the same pre-task decision points

Two different models applying the same codebook; agreement is not accuracy.

| behavior | n | exact agreement | κ |
|---|---|---|---|
| B1 | 47 | 31/47 | 0.24 |
| B2 | 47 | 36/47 | 0.514 |
| B3 | 47 | 39/47 | 0.648 |
| B4 | 47 | 46/47 | 0.959 |
| all | 188 | 152/188 | 0.714 |

## Coaching decisions

Targets assessor gap = the chosen exercise's behavior was labeled 0 or 1 by the pre-task assessor (the without_assessment coach never saw those labels).

| condition | check_v1 | correct_v1 | evidence_v1 | none | specify_v1 | targets assessor gap | coaching status |
|---|---|---|---|---|---|---|---|
| full | 25 | 0 | 17 | 1 | 5 | 47/47 | complete×42, declined×5, none×1 |
| without_assessment | 16 | 2 | 4 | 20 | 6 | 18/28 | complete×24, declined×4, none×20 |
| without_background | 24 | 0 | 19 | 1 | 4 | 47/47 | complete×41, declined×6, none×1 |

Learner practice replies: 229, mean 18.301 words.

## Post-minus-pre gain (briefs_01, evaluator, percentage points; descriptive only)

| group | full | without_assessment | without_background | no_coaching |
|---|---|---|---|---|
| novice | 9.028 (n=6) | 14.881 (n=7) | 5.357 (n=7) | -7.738 (n=7) |
| intermediate | 20.833 (n=8) | 22.024 (n=7) | 28.646 (n=8) | 7.292 (n=8) |
| expert | 21.354 (n=8) | -0.521 (n=8) | 10.417 (n=8) | 2.083 (n=8) |

## Transcripts

Every dialogue is in `transcripts/<profile>.md`.

