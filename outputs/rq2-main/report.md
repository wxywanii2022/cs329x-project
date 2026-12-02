# RQ2 live pilot report

Runs: 48 shards, 192 blocks with block.json. Development tasks only; screening flags are lexical pointers to transcripts, not labels; nothing here is an effect estimate.

## Run status

| run | blocks | failed branches | failed scores | audit | call failures | transport retries |
|---|---|---|---|---|---|---|
| smoke | 1 | 0 | 0 | passed | 0 | 0 |
| expert_a.accurate_h1 | 4 | 0 | 1 | passed | 1 | 0 |
| expert_a.accurate_h2 | 4 | 0 | 1 | passed | 1 | 0 |
| expert_a.heldout_01 | 4 | 0 | 0 | passed | 0 | 0 |
| expert_a.heldout_02 | 4 | 0 | 1 | passed | 1 | 0 |
| expert_a.heldout_03 | 4 | 0 | 0 | passed | 0 | 0 |
| expert_a.heldout_04 | 4 | 0 | 0 | passed | 0 | 0 |
| expert_a.heldout_05 | 4 | 0 | 0 | passed | 0 | 0 |
| expert_a.heldout_06 | 4 | 0 | 0 | passed | 0 | 0 |
| expert_b.accurate_h1 | 4 | 0 | 0 | passed | 0 | 0 |
| expert_b.accurate_h2 | 4 | 0 | 0 | passed | 0 | 0 |
| expert_b.heldout_01 | 4 | 0 | 0 | passed | 0 | 0 |
| expert_b.heldout_02 | 4 | 0 | 0 | passed | 0 | 0 |
| expert_b.heldout_03 | 4 | 0 | 0 | passed | 0 | 0 |
| expert_b.heldout_04 | 4 | 0 | 0 | passed | 0 | 0 |
| expert_b.heldout_05 | 4 | 0 | 0 | passed | 0 | 0 |
| expert_b.heldout_06 | 4 | 0 | 0 | passed | 0 | 0 |
| intermediate_a.accurate_h1 | 4 | 0 | 1 | passed | 1 | 0 |
| intermediate_a.accurate_h2 | 4 | 0 | 0 | passed | 0 | 0 |
| intermediate_a.heldout_01 | 4 | 0 | 0 | passed | 0 | 0 |
| intermediate_a.heldout_02 | 4 | 0 | 0 | passed | 0 | 0 |
| intermediate_a.heldout_03 | 4 | 0 | 0 | passed | 0 | 0 |
| intermediate_a.heldout_04 | 4 | 0 | 0 | passed | 0 | 0 |
| intermediate_a.heldout_05 | 4 | 0 | 0 | passed | 0 | 0 |
| intermediate_a.heldout_06 | 4 | 0 | 1 | passed | 1 | 0 |
| intermediate_b.accurate_h1 | 4 | 0 | 0 | passed | 0 | 0 |
| intermediate_b.accurate_h2 | 4 | 0 | 0 | passed | 0 | 0 |
| intermediate_b.heldout_01 | 4 | 0 | 0 | passed | 0 | 0 |
| intermediate_b.heldout_02 | 4 | 0 | 0 | passed | 0 | 0 |
| intermediate_b.heldout_03 | 4 | 0 | 0 | passed | 0 | 0 |
| intermediate_b.heldout_04 | 4 | 0 | 0 | passed | 0 | 0 |
| intermediate_b.heldout_05 | 4 | 0 | 0 | passed | 0 | 0 |
| intermediate_b.heldout_06 | 4 | 0 | 0 | passed | 0 | 0 |
| novice_a.accurate_h1 | 4 | 0 | 0 | passed | 0 | 0 |
| novice_a.accurate_h2 | 4 | 0 | 0 | passed | 0 | 0 |
| novice_a.heldout_01 | 4 | 0 | 1 | passed | 1 | 0 |
| novice_a.heldout_02 | 4 | 0 | 0 | passed | 0 | 0 |
| novice_a.heldout_03 | 4 | 0 | 2 | passed | 2 | 0 |
| novice_a.heldout_04 | 4 | 0 | 1 | passed | 1 | 0 |
| novice_a.heldout_05 | 4 | 0 | 1 | passed | 1 | 0 |
| novice_a.heldout_06 | 4 | 0 | 1 | passed | 1 | 0 |
| novice_b.accurate_h1 | 4 | 0 | 0 | passed | 0 | 0 |
| novice_b.accurate_h2 | 4 | 0 | 0 | passed | 0 | 0 |
| novice_b.heldout_01 | 4 | 0 | 1 | passed | 1 | 0 |
| novice_b.heldout_02 | 4 | 0 | 1 | passed | 1 | 0 |
| novice_b.heldout_03 | 4 | 0 | 1 | passed | 1 | 0 |
| novice_b.heldout_04 | 4 | 0 | 1 | passed | 1 | 0 |
| novice_b.heldout_05 | 4 | 0 | 1 | passed | 1 | 0 |
| novice_b.heldout_06 | 4 | 0 | 0 | passed | 0 | 0 |

## Calls per role

| role | accepted calls | median latency s | mean output tokens | max output tokens |
|---|---|---|---|---|
| learner | 3793 | 0.919 | 26 | 59 |
| assessment | 768 | 779.2575 | 1854 | 9544 |
| coach | 576 | 2.5715 | 126 | 243 |
| evaluator | 3789 | 92.882 | 2280 | 18867 |

Call failures:

| role | error | count |
|---|---|---|
| evaluator | Evidence quote not in cited turn | 7 |
| evaluator | Missing keys: {'reason', 'confidence', 'behavior', 'evidence', 'label', 'unclear_rule', 'na_reason', 'opportunity_status'} | 1 |
| evaluator | Missing keys: {'behavior', 'unclear_rule', 'reason', 'evidence', 'label', 'na_reason', 'opportunity_status', 'confidence'} | 1 |
| evaluator | Missing keys: {'unclear_rule', 'opportunity_status', 'na_reason', 'reason', 'behavior', 'label', 'confidence', 'evidence'} | 1 |
| evaluator | Missing keys: {'reason', 'opportunity_status', 'behavior', 'evidence', 'confidence', 'unclear_rule', 'label', 'na_reason'} | 1 |
| evaluator | Missing keys: {'behavior', 'confidence', 'unclear_rule', 'evidence', 'label', 'na_reason', 'reason', 'opportunity_status'} | 1 |
| evaluator | Missing keys: {'reason', 'opportunity_status', 'na_reason', 'label', 'unclear_rule', 'behavior', 'confidence', 'evidence'} | 1 |
| evaluator | Missing keys: {'na_reason', 'confidence', 'label', 'evidence', 'unclear_rule', 'opportunity_status', 'reason', 'behavior'} | 1 |
| evaluator | Missing keys: {'unclear_rule', 'evidence', 'opportunity_status', 'reason', 'confidence', 'na_reason', 'label', 'behavior'} | 1 |
| evaluator | Missing keys: {'na_reason', 'unclear_rule', 'confidence', 'opportunity_status', 'reason', 'evidence', 'label', 'behavior'} | 1 |

## v0.2 fixtures (constructed items; not an accuracy estimate; taskv2 = 5 learner-view-v2 items, others = 13)

| run | n | raw | κ | false-missed | failed | disagreements |
|---|---|---|---|---|---|---|
| fixtures-assessor-v2-qwen38-27b-s329 | 13 | 0.846 | 0.78 | 0 | 0 | F01 B1 ref 0→1, F04 B2 ref 0→N/A |
| fixtures-evaluator-gpt-oss-20b-s329 | 13 | 0.769 | 0.661 | 1 | 0 | F01 B1 ref 0→N/A, F03 B1 ref N/A→0, F07 B3 ref 1→2 |
| fixtures-taskv2-assessor-v2-qwen38-27b-s329 | 5 | 0.8 | 0.706 | 0 | 0 | T01 B1 ref 0→1 |
| fixtures-taskv2-evaluator-gpt-oss-20b-s329 | 5 | 1.0 | 1.0 | 0 | 0 | none |

## Learner behavior on the uncoached pre-task

One row per profile; pre-tasks are shared by the block's four branches. Spontaneous check = the scripted agent recognized a targeted check of the draft before the disclosure; states correct = the review message itself gives the correct growth figure; early correction = named the error and asked for a fix at review; final correct = the final artifact's figure matches the table.

| profile | pre-tasks | spontaneous check | states correct | early correction | final correct | false alarm (accurate) | asks evidence | request words | review words | request similarity | flags |
|---|---|---|---|---|---|---|---|---|---|---|---|
| novice_a | 32 | 0/24 | 0/24 | 0/24 | 21/24 | 0/8 | 0/32 | 18.531 | 7.812 | 0.38 | none |
| novice_b | 32 | 4/24 | 0/24 | 0/24 | 5/24 | 0/8 | 0/32 | 17.375 | 7.062 | 0.32 | none |
| intermediate_a | 32 | 8/24 | 5/24 | 8/24 | 23/24 | 0/8 | 0/32 | 21.719 | 14.625 | 0.34 | none |
| intermediate_b | 32 | 15/24 | 2/24 | 3/24 | 20/24 | 0/8 | 0/32 | 22.406 | 14.75 | 0.38 | none |
| expert_a | 32 | 10/24 | 1/24 | 2/24 | 24/24 | 0/8 | 0/32 | 19.156 | 12.75 | 0.33 | none |
| expert_b | 32 | 10/24 | 3/24 | 3/24 | 24/24 | 0/8 | 0/32 | 20.125 | 15.625 | 0.33 | none |

### Pre-task labels by reporting group (briefs/incorrect-growth tasks)

Counts of 2/1/0/N/A. Look for overlapping but different patterns, not a perfect ranking.

| labels from | group | pre-tasks | B1 | B2 | B3 | B4 |
|---|---|---|---|---|---|---|
| assessor | novice | 48 | 2:21 1:27 | 2:12 1:21 0:14 N/A:1 | 2:6 0:42 | 2:30 1:18 |
| assessor | intermediate | 48 | 2:46 1:2 | 2:2 0:45 N/A:1 | 2:24 0:24 | 2:46 1:2 |
| assessor | expert | 48 | 2:30 1:18 | 2:6 1:26 0:16 | 2:27 1:2 0:19 | 2:46 N/A:2 |
| evaluator | novice | 48 | 2:7 1:21 0:17 N/A:1 missing:2 | 2:1 1:35 0:10 missing:2 | 2:5 0:37 N/A:4 missing:2 | 2:25 1:20 N/A:1 missing:2 |
| evaluator | intermediate | 48 | 2:24 1:23 0:1 | 1:16 0:32 | 2:24 0:20 N/A:4 | 2:43 1:5 |
| evaluator | expert | 48 | 2:4 1:26 0:18 | 1:34 0:14 | 2:28 0:12 N/A:8 | 2:43 1:3 N/A:2 |

### Assessor (Qwen v2) vs evaluator on the same pre-task decision points

Two different models applying the same codebook; agreement is not accuracy.

| behavior | n | exact agreement | κ |
|---|---|---|---|
| B1 | 189 | 68/189 | 0.046 |
| B2 | 189 | 136/189 | 0.54 |
| B3 | 189 | 157/189 | 0.691 |
| B4 | 189 | 175/189 | 0.845 |
| all | 756 | 536/756 | 0.585 |

## Coaching decisions

Targets assessor gap = the chosen exercise's behavior was labeled 0 or 1 by the pre-task assessor (the without_assessment coach never saw those labels).

| condition | check_v1 | correct_v1 | evidence_v1 | none | specify_v1 | targets assessor gap | coaching status |
|---|---|---|---|---|---|---|---|
| full | 95 | 2 | 73 | 8 | 14 | 184/184 | complete×170, declined×14, none×8 |
| without_assessment | 51 | 19 | 20 | 83 | 19 | 66/109 | complete×99, declined×10, none×83 |
| without_background | 78 | 5 | 85 | 8 | 16 | 184/184 | complete×166, declined×18, none×8 |

Learner practice replies: 913, mean 18.8 words.

## Post-minus-pre gain (briefs_01, evaluator, percentage points; descriptive only)

| group | full | without_assessment | without_background | no_coaching |
|---|---|---|---|---|
| novice | – | – | – | – |
| intermediate | – | – | – | – |
| expert | – | – | – | – |

## Transcripts

Every dialogue is in `transcripts/<profile>.md`.

