# Pilot 2 evaluator calibration — adjudicated labels

## Human reference

Final independent A/B submissions agree on 76/80 labels (95%), unweighted Cohen's kappa 0.927. B's final-submission independence is coordinator-confirmed; the earlier pasted working version is not treated as a formal submission. See `annotation_status.md` and `agreement_before_adjudication.json`.

The coordinator supplied third-person decisions for the four disagreements:

| Item | Behavior | A | B | Judge | Confidence |
| --- | --- | --- | --- | --- | --- |
| E025 | B3 | 2 | 1 | 2 | high |
| E026 | B1 | 1 | 0 | N/A | medium |
| E047 | B4 | 2 | N/A | N/A | medium |
| E074 | B1 | 2 | 1 | 1 | medium |

The 80-row reference combines the 76 agreed labels with these four decisions. Original A/B submissions remain unchanged. All four judge rationales, codebook section references and notes were supplied by the coordinator and are preserved verbatim in `judge_decisions.csv`. E026/E047 both use `no_opportunity`. The judge's name was not supplied and is recorded only as `third_person`. For agreed items only, reasons are copied from A with explicit source attribution in `labels_adjudicated.csv`.

## Evaluator vs adjudicated reference

All numbers use the original pilot 2 saved scores. No predictions were rerun, repaired or replaced. The four records without complete scores (E002, E017, E021, E024) remain missing, not N/A. Coverage is **76/80 (95%)**.

| Metric | Result | Existing gate | Decision |
| --- | --- | --- | --- |
| Exact agreement | 49/76 (64.5%) | descriptive | — |
| Overall kappa | 0.485 | at least 0.60 | fail |
| B1 kappa | 0.057 (n=18) | at least 0.40 | fail |
| B2 kappa | 0.277 (n=20) | at least 0.40 | fail |
| B3 kappa | 0.671 (n=19) | at least 0.40 | pass |
| B4 kappa | 0.578 (n=19) | at least 0.40 | pass |
| False-missed rate | 5/46 (10.9%) | at most 10% | fail |

False-missed means evaluator = 0 among successful paired predictions whose reference is 1, 2 or N/A. N/A is a fourth nominal label for kappa. Full-precision metrics and reference hashes are in `calibration.json`; calculations use `adaptive_tutor.rq1.metrics.metrics`.

**Evaluator calibration fails; the main experiment remains blocked and the preregistration unfrozen.** The separate profile-fidelity gate passed after the pilot 3 novice_b re-check (3/4); that result does not validate the evaluator.

## Next steps

1. Keep the completed human reference fixed; do not change the recorded decisions merely to improve model agreement.
2. Diagnose B1/B2 rule application separately from quote-validation failures. Keep the v0.2 codebook, gate thresholds and validated assessor unchanged.
3. Propose an evaluator-only, explicitly versioned change; test offline before an approved inference run into a new directory. Do not overwrite historical scores or retry failed content until it passes.
4. Any improvement measured on these 80 diagnostic items is development calibration. Use a separate blinded sample not used for prompt tuning to check generalization before making a validation claim.
