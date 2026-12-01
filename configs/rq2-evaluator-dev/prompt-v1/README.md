# Evaluator rule-application candidate v1

Status: prepared and offline-tested, **not run or validated**. This candidate does not change live simulator defaults. No assessor or frozen codebook file is edited.

## Scope

`scripts/rq2_evaluator_prompt.py` composes the unchanged v0.2 + decision-point-v2 prompt with one behavior-specific supplement:

- `b1.txt`: distinguish the task goal from output properties, count distinct explicitly stated requirements, treat personal time pressure as context rather than an automatic property, and apply the human-confirmed §9 opportunity clarification. Explicitly restated audience/format requirements still count under the frozen codebook.
- `b2.txt`: distinguish absent, broad and usable specific support requirements; do not confuse missing evidence behavior with missing opportunity, or a mention of data with actual visible source material.
- B3/B4 use the exact original prompt and version.

For B1/B2, `candidate_request` changes only `system_prompt` and `prompt_version` in a copy of an original evaluator request. It rejects assessor requests and unexpected fields. It does not receive or append human labels, case IDs, adjudication explanations or example answers. The JSON schema, quote validator, input rendering, model, seed, decoding settings and token budget remain unchanged. The frozen full codebook remains a verbatim prefix.

This is a **rule-application prompt experiment**, not the later evidence-format experiment. The known quote failures have not been fixed by changing a validator or repairing outputs.

## Human reference

Use the separately versioned reference at:

`outputs/rq2-pilot-2/review/evaluator/reference-v2/labels_adjudicated.csv`

It implements the coordinator/judge's §9 clarification: E026 becomes 0, E068 remains 0; all other rows remain unchanged. The baseline under this reference and the corrected decision-point unit is in `calibration-v3/`: 78/80 coverage, 50/78 exact agreement, overall kappa 0.481851, false-missed 5/47 (10.64%); the gate fails. This baseline change is not model improvement.

## Offline preparation

```bash
python3 scripts/rq2_evaluator_prompt.py --output outputs/rq2-evaluator-prompt-v1-prepared
```

The new directory contains four composed prompts and a content-hash manifest. Existing output directories are refused. This is a local content snapshot, not a claim of committed preregistration or authorization to launch.

Eight new tests check frozen-base preservation, evaluator-only use, unchanged B3/B4, unchanged payload/settings/schema, rejection of extra reference fields, prompt hashes and overwrite protection. These tests establish composition/isolation properties, not LLM accuracy. The complete suite has 104 passing tests with the optional jsonschema test dependency; pre-existing mock HTTPError resource warnings under Python 3.14 remain documented in the diagnosis.

## Before any live candidate run

1. Review/approve this prompt candidate and the run configuration; preserve the baseline and both human-reference versions.
2. Prepare the 80 original sampled decision prefixes without resampling; preserve recorded per-call seeds/settings, and explicitly distinguish the two previously unattempted targets from the 78 accepted baselines.
3. Check exact request hashes, tokenizer/context budgets and original payload equality before launch. Do not silently truncate context.
4. Use a new output directory with a frozen candidate manifest and raw request/response journals. Do not retry for content or overwrite an old failed result. No live runner has been enabled by this preparation.
5. Compare candidate and baseline on the common 78 accepted baseline items, report all 80 candidate outcomes and coverage separately, and report behavior-specific errors and quote failures. Do not attribute apparent improvements from changed coverage to the prompt alone.
6. Treat these 80 diagnostic items as development calibration. If the candidate improves, freeze it before a separate blinded human-labeled validation sample. A passing result on tuned-on items alone does not establish independent validation or authorize the held-out main experiment.
