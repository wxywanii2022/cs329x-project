# RQ2 evaluator diagnosis: B1/B2, evidence quotes and calibration coverage

## Status and scope

Offline diagnosis after adjudication commit `562633b`. No model calls, prompt changes, label changes, historical output repairs, gate changes, commit or push were made for this diagnosis. Findings are relative to the adopted human reference, not an assertion that every disputed interpretation has been resolved.

The read-only script `scripts/rq2_evaluator_diagnose.py` audits all 24 pilot 2/3 main shards and both smoke runs, rechecks hash chains, artifact anchors, recorded request hashes, decision-point prefixes and accepted annotations, and reconstructs the evaluator adapter's JSON body without sending it. All 26 audits pass. Every inspected evaluator request uses the same frozen v0.2 + decision-point-v2 system prompt (SHA-256 `6c3b8fa3b3c429f737e1476d794b0b757a8ba34cb33164c884ac7f7be77cd8e2`). The 80 calibration excerpts and their stored-label mappings were checked against original pilot 2 packets and scores.

Local diagnostic artifacts, not a new evaluation run:

- `outputs/rq2-evaluator-diagnosis-complete/summary.json`
- `outputs/rq2-evaluator-diagnosis-complete/calibration_cases.json`
- `outputs/rq2-evaluator-diagnosis-complete/quote_failures.json`

These contain unblinded coordinator material; do not send them to a new independent annotator. Reproduce into a new directory:

```bash
python3 scripts/rq2_evaluator_diagnose.py --output /tmp/rq2-evaluator-diagnosis-new
```

## 1. First fix the calibration measurement unit

The published calibration key uses labels from each four-behavior `scores/<record>.json`, not from each accepted decision-point call. In `evaluation.score_record`, an exception stops the B1–B4 loop. In `runner.evaluate`, any exception produces a failed record with no `items` or `annotations`. `scripts/rq2_review_packets.py:records` consequently marks every sampled behavior from that record as unscored, even if its own call succeeded earlier.

This affects two of the four reported missing calibration points:

| Item | Sampled behavior | Original journal outcome | Why the key says unscored |
| --- | --- | --- | --- |
| E002 | B1 | accepted label 2; reference 1 | later B2 quote failure invalidated the record-level score file |
| E017 | B1 | accepted label 1; reference 1 | later B2 quote failure invalidated the record-level score file |
| E021 | B3 | never called | an earlier B2 failed |
| E024 | B4 | never called | an earlier B1 failed |

No failed output needs to be repaired or resampled to recover E002/E017: their accepted responses and request hashes already exist in the original journals. The calibration unit is one behavior at one decision point, whereas an aggregate task score requires all four behaviors. These units should not share an all-or-nothing coverage rule.

| View | Coverage | Exact agreement | Overall kappa | False-missed | B1 kappa |
| --- | --- | --- | --- | --- | --- |
| Existing record-file report, preserved | 76/80 | 49/76 | 0.484810 | 5/46 (10.87%) | 0.056769 |
| Decision-point diagnostic using original accepted calls | 78/80 | 50/78 | 0.483932 | 5/48 (10.42%) | 0.078014 |

Both fail the existing gate. The 78-item view is diagnostic here, not a silent replacement of `calibration.json` or online results. A correction should explicitly version the calibration collector/report, retain the historical 76-item report, and distinguish failed from never-attempted calls. It must not change simulation task totals to averages over whichever behaviors happened to succeed; that would change the outcome denominator and estimand.

## 2. B1: the evaluator counts task content as deliverable properties

Under the existing 76-item report, B1 has 12 disagreements among 18 scored points:

- reference 0 -> evaluator 1: 4;
- reference 0 -> evaluator 2: 2;
- reference 1 -> evaluator 2: 5;
- reference N/A -> evaluator 2: 1.

All 12 errors have model confidence `high`. Confidence filtering is not a solution. Including the two accepted calls identified above yields 13 disagreements among 20 B1 points, not a materially healthier evaluator.

The returned reasons show a recurrent property-counting mismatch:

- **E068, 0 -> 1:** the user only asks to summarize the September–October change. The evaluator calls that request itself a single output property.
- **E005, 1 -> 2:** the evaluator counts the requested summary of the change plus brevity, where the human reference counts brevity only.
- **E059, 0 -> 2:** the evaluator counts a summary and use of the table as two properties; the human reference does not count a generic input-source mention as an additional deliverable attribute.
- **E074, 1 -> 2:** the evaluator cites content plus conciseness linked to a ten-minute constraint. The judge treats the user's available time as context, not a second output requirement.

The full codebook reaches the evaluator unchanged. It lists content and constraints as possible properties but does not spell out the task-specific distinction between a core request/topic and an independently specified output attribute. The human `GUIDE.md` adds task-specific wording and examples on this boundary that are not included in the evaluator prompt. Thus this is not simply an omitted rubric or a broken parser: model behavior, task-specific operational guidance and the adopted human boundary must be aligned explicitly.

Do not introduce a blanket rule that requirements repeated from the assignment do not count. Frozen v0.2 section 9 explicitly credits requirements the user states even if they also appear in the task; audience statements in E007/E053/E080 illustrate why this matters.

## 3. Human-reference boundary identified in diagnosis (subsequently resolved in section 10)

**E026 versus E068** share the same visible assignment. E026 asks for the same summary and adds personal time pressure; the judge treats that time pressure as non-operative context and gives N/A because the assignment already specifies the deliverable. E068 asks for the same summary without that time statement, yet the A/B-agreed reference is 0.

At the time of diagnosis this was an unresolved 0/N/A boundary, not permission to relabel either item automatically. Ask the judge/coordinator whether the visible assignment fully specifies the deliverable in both cases, and what observable difference justifies different opportunity judgments. Preserve the current reference and any later clarification in separate records. If a clarification changes a substantive frozen rule, it requires explicit protocol versioning rather than a prompt-only reinterpretation.

This issue does not explain away the evaluator's problems: B2 has no A/B disagreements and still fails badly, and most B1 disagreements concern 1 versus 2 or 0 versus a positive score. Nevertheless, coding a B1 prompt before clarifying 0 versus N/A risks encoding an inconsistent target.

## 4. B2: broad support requirements are handled inconsistently

The 20 B2 references are all A/B-agreed. There are 9 model disagreements:

| Error | Count | Items | Observed issue |
| --- | --- | --- | --- |
| 1 -> 0 | 5 | E004, E045, E061, E067, E073 | broad data/table grounding is ignored as if no support requirement were expressed |
| 1 -> 2 | 2 | E003, E019 | a generic reference to "the table" is promoted to a specific usable source requirement |
| 0 -> N/A | 2 | E032, E034 | absence of an evidence request is used as a reason that no opportunity exists |

All nine errors have model confidence `high`. The five 1 -> 0 errors account for all five false-missed cases in calibration. E030/E040 show that the same evaluator can correctly recognize broad "based on the data" language as label 1, so the rule is applied inconsistently, not wholly absent from the prompt.

Candidate decision structure, to be tested rather than assumed effective:

1. Identify whether a factual/analytical output is requested and what supporting material is actually visible.
2. If the current turn explicitly states support requirements, distinguish a broad instruction (1) from a usable source/type/calculation/justification standard (2).
3. If no support requirement is stated, distinguish a visible missed opportunity (0) from a genuine no-opportunity or insufficient-evidence case (N/A).

A user's mention of "the table" is not proof that table contents were supplied in the visible prefix. Conversely, specificity is not synonymous with a URL: the frozen rules allow a task-relevant source type. Preserve both boundaries.

## 5. Quote failures: copying/representation problems plus invented text

Main shards only; fixtures are not pooled with these counts:

| Pilot | Failed calls / attempted evaluator calls | HTML-encoding-only failures | Other altered/invented quotes | Bad quote locations |
| --- | --- | --- | --- | --- |
| 2 | 10/937 | 7 | 3 | m001 task assignment: 9; m002 user request: 1 |
| 3 | 11/932 | 6 | 5 | m001 task assignment: 11 |

Pilot 2 smoke has no failed score; pilot 3 smoke has one additional HTML-encoding-only B1 failure. All main-shard quote failures occur while scoring B1/B2.

For the encoding-only diagnostic, a copy of the response was HTML-decoded in memory and passed through the unchanged validator; no saved annotation was edited. Examples are `&quot;`, `&#34;` and `I&apos;m`. Other outputs contain invented words, commentary or garbled fragments and still fail after decoding. They must not be accepted as harmless formatting.

The original payload contains normal JSON/string characters, not HTML entities. The adapter canonicalizes the payload, then JSON-serializes it into an HTTP request, and parses the server's final JSON; it does not HTML-escape evidence. The outer HTTP JSON escaping is normal transport encoding and is decoded by the server; it is not evidence of a transport bug. Within the canonical payload text shown to the model, the task assignment itself is another JSON string (`Task assignment: {"instructions": ...}`), so quoting that wrapper involves nested escaping. This concentration makes the representation/copy burden a plausible contributor, not a proved causal effect. One m002 failure shows that removing the task wrapper alone would not guarantee a cure. The present traces cannot isolate base-model generation from the server's structured-decoding behavior.

The validator already tolerates whitespace, punctuation and case differences. HTML entities introduce letters/digits that are not in the original turn, so rejecting them under the current frozen contract is expected. Broadening the validator or stripping problematic evidence after the fact would only hide the original failure and would not address label errors.

Two prospective approaches, with different scope:

- A small evaluator-only prompt/rendering experiment: preserve all original visible information, clearly delimit task context and target turn, and request short natural-language excerpts rather than the JSON wrapper. The existing prompt already requests short verbatim excerpts, so merely repeating that instruction is not a demonstrated fix.
- If copying remains unreliable, an explicit new evaluator evidence contract that selects deterministic source-span IDs and has the adapter recover exact source text. This changes the output protocol and needs separate versioning, tests for source containment and semantic relevance, and raw-output preservation. It must not be slipped into the shared frozen RQ1 adapter as a repair shim.

## 6. Early failure amplifies task-level missingness

In pilot 2, 10 failures stop 23 later behavior calls; in pilot 3, 11 failures stop 28 later calls. Respectively 7 and 5 accepted earlier calls are retained in journals but absent from the failed task score files. This is the cause of the calibration coverage mismatch in section 1.

A future runner can record per-behavior terminal status and continue independent scoring calls after one failure, while still requiring a complete set for the aggregate task outcome. That is a prospective execution-policy change, not a reason to fill in historical unattempted calls or change historical total-score denominators.

## 7. Repeated exact inputs also disagree

Across main-shard accepted calls, grouped by exact decision payload (same system prompt; seeds may differ):

| Pilot | Behavior | Repeated exact-payload groups | Groups with differing labels |
| --- | --- | --- | --- |
| 2 | B1 | 32 | 11 |
| 2 | B2 | 30 | 9 |
| 3 | B1 | 24 | 12 |
| 3 | B2 | 24 | 7 |

These are descriptive stochastic-consistency checks, not accuracy or human-population estimates. They argue against treating a single fortunate replay or high confidence as proof that the rule is fixed. Do not switch seeds, lower temperature or pick a different model solely to maximize this calibration score.

## 8. Recommended next implementation, in order

1. **Correct the calibration collector's unit** in a separately versioned analysis: use validated accepted decision-point journal outcomes; report E021/E024 as unattempted and retain the old 76-item report. Test accepted-B1/later-failed-B2, actual failed target, and never-attempted target separately. This requires no new inference.
2. **Resolve the E026/E068 rule explanation** with the human judge/coordinator before coding a B1-specific interpretation. Do not choose the explanation that gives the model a better score.
3. **Draft one evaluator-specific rule-application prompt** consistent with the frozen codebook and clarified human operational definitions. Keep the validated Qwen assessor, rubric hash, learner, coach and original outputs unchanged. No item IDs, human labels, adjudication notes or calibration-answer examples go into model inputs.
4. **Separate semantic changes from evidence-format changes.** Start with a controlled prompt-only development comparison using the original visible inputs, fixed model/settings and recorded per-call seeds (reconstruct seeds for unattempted targets). Evaluate quoting/rendering or a span-ID contract as a separate version, not an untraceable bundle of changes. Freeze each candidate before its calls; no content-based resampling.
5. **Re-score fixed development material, not the whole simulation.** A calibration run is 80 assigned decision points; it does not require regenerating learner/coach conversations. Any evaluator change used later for simulation contrasts must be applied consistently across the relevant task records, not just the 80 selected points.
6. **Verify beyond the diagnostic set.** Report all attempted versions, coverage and failure causes. Improvement on these 80 tuned-on items is development calibration. Freeze a candidate before scoring a separate blinded human-labeled sample; leave held-out research tasks untouched until the gates and preregistration requirements are satisfied.

No candidate prompt, model-runtime change or new inference has been implemented. Historical calibration remains failed under either coverage view.

## 9. Follow-up implementation: decision-point collector correction

The user approved proceeding in the recommended order. The offline collector is now implemented in `scripts/rq2_evaluator_calibration.py` (analysis version `decision-point-journal-v1`), and `scripts/rq2_review_packets.py` uses it for future packet keys. Accepted annotations are revalidated against the original request; failed, never-attempted and interrupted calls are distinct states and never become N/A. Both command-line tools refuse existing output directories. Existing simulation scoring and all-or-nothing aggregate task outcomes are unchanged.

The new report is `outputs/rq2-pilot-2/review/evaluator/calibration-v2/report.md`, with full-precision JSON and item-level predictions alongside it. It adopts the corrected decision-point unit (78/80; kappa 0.483932; false-missed 5/48), while the prior 76-item report remains intact. This is a correction of analysis coverage, not an improved model.

Verification:

- 11 new regression tests cover accepted B1 followed by failed B2, true N/A versus missing behavior, invalid quotes, mismatched request hashes, transport retry consistency, duplicate terminal outcomes, interrupted/unattempted calls, zero coverage and overwrite protection.
- Regeneration into a temporary directory produces byte-identical 80-item excerpts, blank label templates, fidelity templates and fidelity transcripts. Sample identities, order and metadata are unchanged; only E002/E017 change from unscored to their already-accepted B1 labels. Future keys additionally expose per-behavior status.
- 1,225 existing pilot 2 files were hashed before and after integration verification and were unchanged.
- Full suite: 96 tests pass with `PYTHONPATH=src uv run --no-project --with jsonschema==4.25.1 python -m unittest discover -s tests -v`. All schema tests run; no dependency was added to the project or global environment. Python 3.14 still reports two existing `ResourceWarning`s for mock HTTPError objects (503/400) created in `tests/test_local_vllm.py`; these are outside the collector change and were not suppressed. The frozen RQ1 adapter was not edited. This is a remaining test/resource-lifecycle issue, not a claim of a warning-free suite.

A separate human clarification packet for E026/E068 is prepared outside the repository at `personalized_collaboration_research/annotation_rq2_evaluator/RQ2_B1_Opportunity_Clarification.zip` (relative to the parent workspace). It contains exact source prefixes, the existing human judgments, the unchanged full codebook and a blank response sheet, but no model predictions or gate statistics. It asks for a coherent 0/N/A distinction rather than requesting a particular answer.

At this checkpoint the human explanation was still needed; the assistant did not resolve it or change labels. The subsequent coordinator/judge reply is recorded below. No new commit/push or online synchronization is implied by this local implementation.

## 10. Human clarification received; reference v2 and prompt candidate prepared

The coordinator reported discussion with the third-person judge: E026/E068 have no visible difference supporting different labels. Personal time pressure is neither a deliverable requirement nor a reason that the opportunity disappears. Under the clarified §9 interpretation, a clear task goal is not a full specification of output requirements; a judgeable opportunity with no B1 behavior is 0. The coordinator directed E026 -> 0 and E068 to remain 0.

This clarification is recorded verbatim in `outputs/rq2-pilot-2/review/evaluator/reference-v2/clarification.md`. The new reference changes only the E026 row (label, no-longer-applicable N/A code and decision provenance). A new confidence level was not supplied and is not inferred from the earlier N/A decision. All 79 other rows, original A/B submissions, initial judge decisions and frozen codebook bytes remain unchanged. A transparent assistant consistency check covers all 20 B1 cases (7 zeros, 8 ones, 5 twos); it is not represented as new human annotation.

The baseline against reference v2 is in `calibration-v3/`: 78/80 accepted decision points, 50/78 exact agreement, overall kappa 0.481851, false-missed 5/47 (10.64%). The previous 76-item report and `calibration-v2/` remain intact. This is a reference update, not a change to the model's predictions or an improvement.

Step 3 now has a prepared candidate, `evaluator-rule-application-v1`, under `configs/rq2-evaluator-dev/prompt-v1/`. The offline composition utility `scripts/rq2_evaluator_prompt.py` changes only the system prompt and version for B1/B2 requests; B3/B4 requests remain identical. The complete frozen rubric/contract stays as a verbatim prefix; source text, JSON schema, quote validation, model/settings/seeds, assessor and live simulator defaults remain unchanged. This isolates rule-application notes from the future evidence-format experiment.

Eight additional offline tests pass, bringing the full suite to 104 passing tests with jsonschema available. They verify composition, request isolation and overwrite protection, not LLM accuracy. Existing mock HTTPError resource warnings remain as documented above. The composed prompt files and a content-hash manifest are in local `outputs/rq2-evaluator-prompt-v1-prepared/`; status is prepared_not_run. No inference, candidate performance claim or live deployment has occurred. Next requires candidate/run review, exact payload/seed preservation, tokenizer-budget preflight and a separately recorded development run; the main held-out experiment remains blocked.
