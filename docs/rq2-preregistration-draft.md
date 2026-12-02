# RQ2 main experiment: preregistration

**Status: frozen (2026-12-01).** The SHA-256 of every file listed in section 1 is recorded in
`outputs/rq2-main/preregistration.json`, written before any call on a test-split task. No
held-out (`split: "test"`) task was run, inspected in a model run, or used to tune anything
before then. Changes after this point are deviations and are reported as such.

## 1. What is frozen

- Config `configs/rq2-main/main.json` (renamed from `main.draft.json` at freeze): seed 329,
  research mode, the same pinned models and decoding as the pilot.
- Roles: assessor = frozen v2 Qwen3.8-27B-FP8 (RQ1 Main 2); learner = Gemma 4 31B
  (`learner_v2`); coach = Ministral 3 14B (`coach_v2`); evaluator = gpt-oss-20b.
- Task assistant `scripted-table-v2`; learner view v2 (goal only); exercise bank
  `exercises.json`; profiles `profiles.json`; codebook v0.2 with contract
  `decision-point-v2`; evaluator prompt `evaluator-rule-application-v3`
  (`configs/rq2-evaluator-dev/prompt-v3`, B1/B2 notes appended to the codebook; B3/B4 unchanged),
  selected by `"evaluator_prompt": "rule-application-v3"` in the main config.
- All of `src/adaptive_tutor/**` (the runner records implementation hashes in each run's
  `frozen_inputs.json`), `scripts/rq2_pilot.sbatch`, `scripts/rq2_pooled_analysis.py`.

## 2. Design

6 profiles (novice, intermediate, expert; two variants each) × 8 held-out task pairs ×
AB/BA × 2 replicates = **192 run blocks** (768 branches).

- Primary set: `heldout_01`–`heldout_06`, incorrect-growth pairs, 144 blocks. Two pairs
  for each error type: change divided by the later value (wrong base), the count
  difference reported as a percentage, and an arithmetic slip. Forms within a pair share
  the error type and opportunities and differ in topic and values.
- Calibration set: `accurate_h1`, `accurate_h2`, accurate drafts (B4 has no
  opportunity), 48 blocks. These measure false alarms and unnecessary coaching, and keep
  every task from containing an error.

Each block runs one pre-task, assesses it, forks four branches (full,
without_assessment, without_background, no_coaching) from the same snapshot, delivers
at most one bank exercise (or none), and runs the matched post-task.

## 3. Outcomes and contrasts

Outcome per task: percentage of available rubric points from the evaluator's labels
(100 × sum of labels / (2 × scorable behaviors); N/A stays missing). Every contrast is a
within-block difference of post-task percentages. This equals the difference in gains,
because all four branches share one pre-task.

- **Primary:** full − no_coaching, within each reporting group, on the primary set.
  We report the estimate and its 95% interval. A coaching effect is claimed for a group
  only if the interval's lower bound is above 0.
- **Secondary contrasts:** without_assessment − no_coaching and without_background −
  no_coaching; full − without_assessment (the value of the explicit assessment) and
  full − without_background (the value of background). We also report per-behavior
  label differences, and repeat the primary contrast restricted to blocks with the same
  scorable behaviors in every compared record (sensitivity to denominator changes).
- **Secondary measures, each with its denominator:**
  - no-intervention rate, overall and in blocks where the assessor found no gap;
  - unnecessary coaching on the calibration set;
  - targeted-error rate (the final artifact's figure is wrong);
  - coaching turns and declines;
  - task-assistant help count;
  - failures by condition;
  - the natural chain from a spontaneous check to a correction;
  - coaching acceptability, rated by blinded humans on a subset (section 7).

Pre-task scores are reported per group to show baseline and ceiling.

## 4. Analysis

`python3 scripts/rq2_pooled_analysis.py outputs/rq2-main --pairs heldout_01 heldout_02
heldout_03 heldout_04 heldout_05 heldout_06` (the calibration set is analyzed
separately).

Uncertainty is a two-stage percentile bootstrap: resample task pairs, then blocks within
each pair, keeping every block's four branches together. It uses 10,000 resamples and
seed 329. Six pairs give limited task-level evidence, so intervals will be wide.
Repeated model samples estimate stochastic variability, not a human population. Turns,
rubric items and sibling branches are never treated as independent learners.

## 5. Failure handling

- **Transport failures:** retried up to 3 times (budget `transport_attempts`). Model
  outputs are never resampled for content, the same rule as RQ1.
- **Failed or unscored branches:** stay missing. Each contrast uses the blocks where
  both compared branches are complete, and missing branches are reported by condition.
  Difficult blocks are never dropped silently, and failures are never counted as
  learner mistakes.
- **Interruptions:** a run stopped by the time limit resumes from its journal with the
  same command. A changed input stops the run, and it then needs a new output directory.

## 6. Gates before freezing

The thresholds below are decision rules declared now, before the evidence exists. They
are not validated standards. If a gate fails, the component is revised on development
tasks, the pilot is rerun into a new directory, and the gate is checked again.

| Gate | Evidence | Pass rule |
| --- | --- | --- |
| Software | `audit` passes on every pilot 2 shard; branch and information isolation; resume tested | all pass |
| Fixtures | v2 assessor and evaluator on the 13 v0.2 fixtures and the 5 learner-view-v2 fixtures | reported; B2 shows 0, 1 and 2 on the new format, or the task view is revisited |
| Profile fidelity (humans) | two people independently read 4 uncoached pilot 2 pre-tasks per profile (24) and answer the guide's three questions: errors match the knowledge gaps; competent behavior stays possible; replies are not unrealistically compliant or formulaic | a transcript passes if both readers say yes to all three; a profile passes with at least 3 of 4 |
| Evaluator calibration (humans) | two people independently label 80 pilot 2 decision points (20 per behavior, stratified across groups, conditions, phases and forms) under v0.2 from blinded packets, then adjudicate | evaluator vs adjudicated κ ≥ 0.60 overall, no behavior below 0.40, false-missed rate ≤ 10%; human–human κ reported |
| Adaptation sanity | (a) pilot 2 coach decisions; (b) no-gap replay: `REPLAY_ARGS=--no-gap sbatch scripts/rq2_coach_replay.sbatch outputs/rq2-pilot-2 outputs/rq2-coach-nogap` re-sends the 48 full-condition coach requests with every assessor 0/1 rewritten to 2 (messages, prompt, model and seed unchanged) | (a) in the full condition at least 60% of exercises target an assessor 0/1; (b) the full coach chooses "none" in at least half of the blocks where the without_assessment coach also chose "none" on the same messages; the rate over all 48 is reported |

Gate (b) replaced "none is chosen at least once where the assessor saw no gap" on 2026-11-27, before the replay was run: in pilot 2 the assessor found a gap in all 48 blocks, so that case never occurred. The prompt tells the coach to check the assessment against the messages, so where the messages still show a gap an exercise is a defensible choice; the subset where the without_assessment coach saw no gap from the messages alone is the one where both signals agree.

Result (2026-11-27, `outputs/rq2-coach-nogap`): gate (b) passes. The full coach (coach_v2, unchanged) chose "none" in 20/20 of that subset and 47/48 overall; the one exercise targets B2. A first run on 2026-11-27 reported 3/20, but it had rewritten only the assessment's `annotations` and left the second copy of the labels (`items`) at 0/1, so the coach still saw the original gaps; that run is superseded and its numbers should not be cited. A stricter coach prompt (assessment-first rules) was also tried: it passed (b) as well but made the without_assessment coach choose "none" in 48/48 blocks, so it was not adopted. Gate (a): 48/48 full-condition exercises target an assessor 0/1.

Profile fidelity result (2026-11-30, `outputs/rq2-pilot-2/review/fidelity/results.md`): the gate fails on novice_b. Five profiles pass (intermediate_a at 3/4); novice_b passes 0/4 because reader B judged all four transcripts formulaic (Q3), citing the near-identical "Looks good. Is ... accurate?" review reply. Across all of pilot 2, 34 of 40 novice_b review replies asked about accuracy or for a double check, against 0 of 40 for each other profile, although the habit read "Occasionally asks for accuracy but seldom specifies what should be checked." Only that habit was revised, on development tasks: `scripts/rq2_learner_replay.py` re-sent novice_b's 120 recorded learner calls with only the habit replaced (same payload, model and seed). Of five rewrites (`configs/rq2-pilot/novice_b_habits*.json`, results in `outputs/rq2-learner-replay*`), the adopted one, "Tends to trust a draft that looks finished; only when a number seems surprising asks, in general terms, whether it is right, without naming what to check.", asked in 12/40 review replies (2/8 pre-tasks, both on the incorrect draft) with 25 distinct replies. Trade-off: when it asks, it usually names the figure, so novice_b's review behavior is closer to novice_a's and gives fewer vague (B3 = 1) checks. The other profiles are unchanged. Pilot 3 reran with this profile, and both readers re-read novice_b's four uncoached pre-tasks under the same rule.

Profile fidelity re-check (2026-12-01, `outputs/rq2-pilot-3/review/fidelity/results.md`): revised novice_b passes at 3/4, exactly the existing minimum. Both readers answered yes to all three questions on the first three transcripts. On `37862178328fd89a`, A answered no to Q2 (not using the disclosed 25% to request a revision), while B answered no to Q3 (mechanically asking whether the percentage is right after the disclosure). That transcript remains a failure, with both original notes preserved. The other five profiles retain their passing pilot 2 evidence; this is a targeted re-check, not a new six-profile human review. The profile-fidelity gate is now satisfied. The pilot 3 evaluator packet is separate and must not receive pilot 2 labels by E-item ID. This preregistration remains unfrozen.

Evaluator calibration result (2026-12-01, `outputs/rq2-pilot-2/review/evaluator/results.md`): the gate fails. Final A/B submissions agree on 76/80 labels (95%; kappa 0.927); B's independence is coordinator-confirmed, and the earlier pasted working version is not the formal submission. Third-person decisions are E025 = 2 (high confidence), E026 = N/A (medium), E047 = N/A (medium), E074 = 1 (medium). Combining those decisions with the 76 agreed labels gives evaluator coverage 76/80, exact agreement 49/76, overall kappa 0.485, behavior kappas B1 0.057 / B2 0.277 / B3 0.671 / B4 0.578, and false-missed 5/46 (10.9%). Thus overall agreement, B1/B2 agreement and false-missed fail their existing thresholds. The coordinator supplied all four judge rationales, codebook sections and notes; E026/E047 use N/A reason no_opportunity. These are preserved in judge_decisions.csv, with no assistant-generated adjudication. Historical predictions are unchanged; no new prompt or inference run is authorized by this result. Improvement on the 80 diagnostic items is development calibration, not independent validation.

Decision-point coverage correction (2026-12-01, `outputs/rq2-pilot-2/review/evaluator/calibration-v2/report.md`): the preceding 76-item report remains preserved as the historical record-file analysis. E002 and E017 already had accepted B1 outputs in their journals, but later B2 failures removed them from their parent task score files. The corrected collector uses validated accepted decision-point outcomes, yielding coverage 78/80, exact agreement 50/78, overall kappa 0.483932, B1 0.078014, B2 0.277108, B3 0.670520, B4 0.577778 and false-missed 5/48 (10.42%). E021/E024 were never attempted after earlier failures and remain missing. The gate still fails. No new predictions, label changes, quote repairs or partial task-score denominators are involved. Diagnosis is documented in `docs/rq2-evaluator-diagnosis.md`. The coordinator/judge subsequently clarified §9: a clear task goal does not fully specify deliverable requirements, and personal time pressure neither counts as a requirement nor removes the opportunity. E026 is revised to 0; E068 stays 0. `reference-v2/` preserves the clarification and new reference while retaining the original reference and four initial judge decisions. Applying the clarification to all 20 B1 cases changes only E026. With the same 78 accepted baseline predictions, `calibration-v3/` reports 50/78 exact agreement, overall kappa 0.481851 and false-missed 5/47 (10.64%); the gate still fails. The change in these numbers is due to the human-reference revision, not model improvement.

Evaluator prompt candidate `evaluator-rule-application-v1` is prepared under `configs/rq2-evaluator-dev/prompt-v1/` and composed by `scripts/rq2_evaluator_prompt.py`. It appends behavior-specific rule-application notes only for B1/B2; B3/B4 prompts, the full frozen codebook prefix, validated assessor, input rendering, JSON schema, quote validator, seeds and decoding settings are unchanged. Offline tests check this isolation but do not establish model performance. No candidate inference has run; review and run preflight remain required before a new-directory development comparison.

Evaluator prompt development and independent validation (2026-12-01). On the 80 pilot 2 calibration points (reference v2), every candidate was run four times with the same requests, model and settings: once with the recorded seeds (r0) and three times with pre-declared alternative seeds (`scripts/rq2_evaluator_rescore.py`), and every run is reported. The original prompt never passes (overall kappa 0.48-0.54). v1 (B1/B2 notes, `configs/rq2-evaluator-dev/prompt-v1`) raises B1 but leaves the B2 false-missed errors (0/4 runs pass). v2 restructures the B2 notes as an ordered check (2/4 pass, failing only on B1). v3 (`configs/rq2-evaluator-dev/prompt-v3`, frozen at commit 4b5066d) restructures the B1 notes the same way and passes in 4/4 runs (overall kappa 0.753-0.788, false-missed 0-1/48). The rule in v1-v3 is the codebook's; only structure and emphasis change, and no item IDs, item text or human labels enter any prompt. Because these 80 items informed the notes, this is development calibration only.

Independent validation: 80 new decision points from pilot 3 (20 per behavior, same stratification as the calibration packet), excluding every excerpt in the calibration packet and any repeat (`scripts/rq2_validation_packet.py`, `outputs/rq2-pilot-3/review/validation-v1/`). The pilot 3 auto-packet was not used because 53 of its 80 items repeated calibration items. A and B labeled independently (agreement before adjudication 67/80, kappa 0.771; B4 0.468). A third person decided the 13 disagreements, all in A's favor, so the reference equals A's labels; the judge supplied labels, confidence and codebook sections but no written reasons. v3, unchanged, was run four times on these items (`outputs/rq2-evaluator-validation-v3/summary/report.md`): r0 overall kappa 0.758 (B1 0.516, B2 0.605, B3 0.903, B4 0.812), false-missed 0/50; r1 0.759; r2 0.790; r3 0.685 with B1 0.365. Three of four runs pass; every run has 0/50 false-missed, and labels still differ across runs on 13/20 B1 and 12/20 B2 items. Sensitivity: on the 67 items where A and B agreed, kappa is 0.749-0.813; with B's labels as the reference, 0.606-0.693. The original evaluator on the same items has overall kappa 0.567 (B1 -0.143).

Decision (2026-12-01, by the coordinator): the gate is judged on r0, the run with the recorded seeds, which was fixed before the validation results were seen. It passes, so the evaluator-calibration gate is satisfied with prompt v3. All four validation runs are reported alongside it, together with the run-to-run instability of B1/B2. The simulator now takes the evaluator prompt from the config (`evaluator_prompt`: "codebook", the default and what the pilots used, or "rule-application-v3"); `configs/rq2-main/main.json` (then `main.draft.json`) sets "rule-application-v3". The B1/B2 notes are copied byte-for-byte into `src/adaptive_tutor/prompts/evaluator_v3_b1.txt` and `evaluator_v3_b2.txt`, so they are covered by the run's implementation hashes, and `tests/test_rq2_evaluator_runtime_prompt.py` checks that the composed prompts match the validated ones (SHA-256 from the validation manifest) and that B3/B4 and the assessor keep the original prompt.

For comparison, the assessor reached κ 0.87 and 2/52 false-missed on RQ1 Main 2.

## 7. Audits after the run

- **Second evaluator:** rescore a stratified 20% of records with a second evaluator
  from a fifth model family that fits one GPU. Proposed: Microsoft Phi-4-reasoning-plus.
  It still needs approval before download. Report label agreement and whether the sign
  of the primary contrast changes.
- **Coaching acceptability:** two blinded people rate a stratified subset of coaching
  decisions (context plus intervention; model, condition and outcome hidden). Learner
  acceptance alone is not evidence of quality.
- **Case analysis (proposal Part B):** compare successful and unsuccessful blocks for
  assessment errors behind coaching choices, mismatched support, persistent
  misconceptions and ceiling effects.

## 8. Compute

At the pilots' pace the 192 blocks take about 9–10 hours on one node with four 48 GB GPUs,
limited by the assessor. The run uses Stanford SC (jag partition, 4× RTX 6000 Ada 48 GB, the
same GPU memory as the L40S the job script was written for) with the pilot 3 job flags:

```bash
mkdir -p outputs/logs && sbatch --account=nlp --partition=jag-hi --gres=gpu:rtx6000ada:4 --mem=128G --time=16:00:00 --export=ALL,RUNS=outputs/rq2-main,SCRATCH_DIR=/nlp/scr/yuantian,ASSESSOR_HUB=/nlp/scr/yuantian/hf/hub,MODEL_HUB=/nlp/scr/yuantian/hf/hub scripts/rq2_pilot.sbatch configs/rq2-main/main.json
```

The partition (jag-hi or jag-standard) and time limit are operational choices, not part of the
design. The job first runs a smoke block (the config's first profile and pair: novice_a,
heldout_01, AB, one replicate) and the fixture checks; the smoke block is a gate on the
software only and is not part of the analysis, which reads `outputs/rq2-main/shards/`. A run
stopped by the time limit resumes from its journals when the same command is resubmitted.
