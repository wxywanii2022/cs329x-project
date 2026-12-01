# Pilot 2 evaluator calibration: human annotation status

## Final submissions and provenance

The coordinator clarified that the earlier B table pasted in the conversation was an in-progress version supplied by mistake, not B's formal submission. The last supplied 80-item table is B's final submission. The coordinator states that B completed it independently without viewing other materials. This is coordinator-reported provenance, not an independently verified observation.

`labels_B.csv` records that final submission, preserving every supplied label, N/A reason and explanation. `labels_A.csv` is unchanged. Earlier conversational descriptions of the final B table as a post-feedback revision were superseded by the coordinator's clarification. The in-progress table is not the baseline for reporting formal inter-annotator agreement. No annotation was generated or adjudicated by the assistant; the assistant transcribed the supplied labels and calculated agreement.

## Agreement before adjudication

On the 80 pilot 2 items, final A and final B agree on 76/80 (95%); unweighted Cohen's kappa is 0.9272396544. These are the final independent-submission agreement figures, based on the coordinator's provenance statement, not post-adjudication agreement. Reproducible inputs and hashes are recorded in `agreement_before_adjudication.json`.

| Item | Behavior | A | B |
| --- | --- | --- | --- |
| E025 | B3 | 2 | 1 |
| E026 | B1 | 1 | 0 |
| E047 | B4 | 2 | N/A |
| E074 | B1 | 2 | 1 |

The coordinator supplied the third person's decisions: E025 = 2 (high confidence), E026 = N/A (medium), E047 = N/A (medium), E074 = 1 (medium). They are transcribed in `judge_decisions.csv`; the judge's name was not supplied. The initial judge packet contained the full visible prefixes and unchanged v0.2 codebook, without A/B labels, model labels, model identity, conditions, profiles or calibration thresholds.

`labels_adjudicated.csv` combines the 76 A/B-agreed labels with these four decisions. For agreed rows, the reason is copied from A and explicitly identified as such in `reference_source`; this does not imply a third-person review of all 80 items. Original A/B files are preserved. The coordinator subsequently supplied all four judge rationales, codebook section references and notes. E026 and E047 both have N/A reason `no_opportunity`. These fields are transcribed verbatim in `judge_decisions.csv` and the four corresponding final-reference rows; no reasons were inferred by the assistant.

## Remaining work

Evaluator calibration fails the existing gate. Against the adjudicated labels, 76/80 records are scorable: exact agreement 49/76 (64.5%), overall kappa 0.485, B1 0.057, B2 0.277, B3 0.671, B4 0.578, and false-missed 5/46 (10.9%). Overall kappa is below 0.60, B1/B2 are below 0.40, and false-missed exceeds 10%. Four model-unscored records remain missing, not N/A. See `calibration.json` and `results.md`. All final-reference labels and rationale fields are now complete; the remaining blocker is evaluator performance, not unfinished human adjudication.

Next, diagnose evaluator errors against the frozen rules and confirmed human reference. Any evaluator-specific prompt or output-contract revision requires explicit versioning, preserved baseline outputs and a new output directory. Do not silently change the shared assessor prompt, frozen codebook, historical failures or gate thresholds. The coordinator authorized synchronization of this adjudication update to Google Sheet, Google Doc and GitHub. This update does not change prompts, run new inference, freeze the preregistration or launch held-out tasks.
