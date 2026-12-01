"""Offline evaluator diagnosis from immutable pilot journals; never calls a model.

Run from the repository root:
    python3 scripts/rq2_evaluator_diagnose.py --output /tmp/rq2-evaluator-diagnosis

The output directory must not exist. Historical runs, labels and prompts are read-only.
Generated per-case details are coordinator material, not a blinded annotation packet.
"""

import argparse
import collections
import copy
import csv
import hashlib
import html
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from adaptive_tutor.adapters.local_chat import build_body, parse_args
from adaptive_tutor.audit import audit_run
from adaptive_tutor.evaluation import evaluator_payload
from adaptive_tutor.rq1.core import quote_found, rubric_prompt, validate_annotation
from adaptive_tutor.rq1.metrics import metrics
from adaptive_tutor.schema import ValidationError
from adaptive_tutor.storage import Journal, digest

CONTRACT = "decision-point-v2"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def histogram(values):
    return dict(sorted(collections.Counter(values).items()))


def label(value):
    return "N/A" if value is None else str(value)


def inspect_run(run, scope, expected_prompt):
    audit = audit_run(run)
    events = Journal.read(run / "events.jsonl")
    requests = {}
    terminals = {}
    groups = {b: collections.defaultdict(list) for b in ("B1", "B2")}
    failures = []
    config = read_json(run / "frozen_inputs.json")["config"]
    args = parse_args(config["models"]["evaluator"]["command"][3:])
    for event in events:
        if event.get("actor") != "evaluator":
            continue
        call_id = event.get("call_id")
        if event["kind"] == "call_attempt":
            request = event["request"]
            assert digest(request) == event["request_hash"]
            assert request["system_prompt"] == expected_prompt
            assert request["prompt_version"] == CONTRACT + "/v0.2"
            body = build_body(request, args)
            assert json.loads(body["messages"][1]["content"]) == request["payload"]
            requests[call_id] = request
        elif event["kind"] in {"call_result", "call_failure"}:
            assert call_id not in terminals, "Repeated terminal outcome"
            terminals[call_id] = event
            request = requests[call_id]
            assert digest(request) == event["request_hash"]
            payload = request["payload"]
            annotation = event["response"]["output"]
            if event["kind"] == "call_result":
                validate_annotation(annotation, payload, CONTRACT)
                if payload["behavior"] in groups:
                    groups[payload["behavior"]][digest(payload)].append({
                        "label": label(annotation["label"]),
                        "seed": request["sample_seed"], "call_id": call_id})
                continue
            try:
                validate_annotation(annotation, payload, CONTRACT)
            except ValidationError as error:
                assert str(error) == event["error"]
            else:
                raise AssertionError("Historical failure unexpectedly validates")
            visible = {m["turn_id"]: m["content"] for m in payload["messages"]}
            bad = [{"turn_id": e["turn_id"], "quote": e["quote"],
                    "source": visible[e["turn_id"]]}
                   for e in annotation["evidence"]
                   if not (0 < len(e["quote"]) <= 500 and
                           quote_found(e["quote"], visible[e["turn_id"]], CONTRACT))]
            assert bad, "Failure is not accounted for by quote validation"
            decoded = copy.deepcopy(annotation)
            for evidence in decoded["evidence"]:
                evidence["quote"] = html.unescape(evidence["quote"])
            try:
                validate_annotation(decoded, payload, CONTRACT)
                category = "html_encoding_only"
            except ValidationError:
                category = "altered_or_invented_quote"
            failures.append({"run": run.name, "scope": scope,
                             "call_id": call_id, "behavior": payload["behavior"],
                             "error": event["error"], "category": category,
                             "bad_evidence": bad,
                             "html_decoding_is_diagnostic_only": True})
    accepted = sum(e["kind"] == "call_result" for e in terminals.values())
    failed = len(failures)
    planned = 4 * audit["task_records"]
    summary = {"run": run.name, "scope": scope, "audit": audit,
               "evaluator_attempts": len(requests), "accepted_calls": accepted,
               "failed_calls": failed, "unattempted_behaviors": planned - len(terminals),
               "accepted_calls_in_failed_records": accepted - 4 * (audit["task_records"] - audit["failed_scores"]),
               "quote_failure_categories": histogram(f["category"] for f in failures)}
    return summary, failures, groups, requests, terminals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output directory already exists; refusing to overwrite")
    expected_prompt = rubric_prompt("v0.2", CONTRACT)
    summary = {"analysis": "read-only diagnostic, not a new model evaluation",
               "system_prompt_sha256": hashlib.sha256(expected_prompt.encode()).hexdigest(),
               "pilots": {}, "source_journal_sha256": {}}
    quote_cases, calibration_cases = [], []
    p2_requests, p2_terminals = {}, {}
    for pilot in (2, 3):
        base = ROOT / "outputs" / f"rq2-pilot-{pilot}"
        records = []
        combined = {b: collections.defaultdict(list) for b in ("B1", "B2")}
        runs = [(p, "main") for p in sorted((base / "shards").iterdir()) if p.is_dir()]
        runs += [(base / "smoke", "smoke")]
        for run, scope in runs:
            journal = run / "events.jsonl"
            journal_key = str(journal.relative_to(ROOT))
            before = hashlib.sha256(journal.read_bytes()).hexdigest()
            result, failures, groups, requests, terminals = inspect_run(run, scope, expected_prompt)
            assert hashlib.sha256(journal.read_bytes()).hexdigest() == before
            summary["source_journal_sha256"][journal_key] = before
            records.append(result)
            quote_cases.extend({"pilot": pilot, **f} for f in failures)
            if scope == "main":
                for behavior, payloads in groups.items():
                    for payload_hash, values in payloads.items():
                        combined[behavior][payload_hash].extend(values)
                if pilot == 2:
                    p2_requests[run.name] = requests
                    p2_terminals[run.name] = terminals
        repeat = {}
        for behavior, payloads in combined.items():
            repeated = [v for v in payloads.values() if len(v) > 1]
            repeat[behavior] = {"unique_payloads": len(payloads),
                                "repeated_payload_groups": len(repeated),
                                "groups_with_label_disagreement": sum(len({r["label"] for r in v}) > 1 for v in repeated),
                                "accepted_calls": sum(map(len, payloads.values())),
                                "interpretation": "Same payload and prompt; sampling seeds may differ. Not an accuracy estimate."}
        summary["pilots"][str(pilot)] = {"runs": records, "repeated_inputs_main_only": repeat}
    review = ROOT / "outputs/rq2-pilot-2/review/evaluator"
    references = {r["item_id"]: r for r in read_csv(review / "labels_adjudicated.csv")}
    items = {r["item_id"]: r for r in map(json.loads, (review / "items.jsonl").read_text().splitlines())}
    for key in read_csv(review / "key.private.csv"):
        item_id = key["item_id"]
        run = ROOT / "outputs/rq2-pilot-2/shards" / key["shard"]
        packet = read_json(run / "blinded" / (key["blind_record_id"] + ".json"))
        payload = evaluator_payload(packet, key["behavior"])
        assert all(items[item_id][k] == v for k, v in payload.items() if k != "rubric_version")
        score = read_json(run / "scores" / (key["blind_record_id"] + ".json"))
        annotation = next((a for a in score.get("annotations", []) if a["behavior"] == key["behavior"]), None)
        assert key["evaluator_label"] == (label(annotation["label"]) if annotation else "unscored")
        call_id = f"score/{key['blind_record_id']}/{key['behavior']}"
        terminal = p2_terminals[key["shard"]].get(call_id)
        request = p2_requests[key["shard"]].get(call_id)
        if request:
            assert request["payload"] == payload
        if annotation:
            assert terminal["response"]["output"] == annotation
        calibration_cases.append({"item_id": item_id, "behavior": key["behavior"],
                                  "reference": references[item_id]["label"],
                                  "model_label": key["evaluator_label"],
                                  "model_reason": annotation["reason"] if annotation else None,
                                  "confidence": annotation["confidence"] if annotation else None,
                                  "unclear_rule": annotation["unclear_rule"] if annotation else None,
                                  "reference_reason": references[item_id]["reason"],
                                  "target": payload["messages"][-1]["content"],
                                  "payload": payload,
                                  "call_status": terminal["kind"] if terminal else "not_attempted_after_earlier_failure",
                                  "accepted_call_annotation": terminal["response"]["output"]
                                  if terminal and terminal["kind"] == "call_result" else None})
    summary["calibration"] = {}
    for behavior in ("B1", "B2", "B3", "B4"):
        cases = [r for r in calibration_cases if r["behavior"] == behavior]
        successful = [r for r in cases if r["model_label"] != "unscored"]
        errors = [r for r in successful if r["reference"] != r["model_label"]]
        summary["calibration"][behavior] = {
            "total": len(cases), "successful": len(successful), "disagreements": len(errors),
            "confusions_reference_to_model": histogram(r["reference"] + "->" + r["model_label"] for r in errors),
            "high_confidence_errors": sum(r["confidence"] == "high" for r in errors)}
    # A failed four-behavior score file can conceal earlier accepted calls.
    # Compare the native decision-point unit without altering the official report.
    summary["decision_point_sensitivity"] = {
        "status": "diagnostic only; existing calibration report is not replaced",
        "accepted_but_hidden_by_record_failure": [
            r["item_id"] for r in calibration_cases
            if r["model_label"] == "unscored" and r["accepted_call_annotation"] is not None],
        "never_attempted": [r["item_id"] for r in calibration_cases
                            if r["call_status"] == "not_attempted_after_earlier_failure"],
        "metrics": {}}
    for group in ("all", "B1", "B2", "B3", "B4"):
        cases = [r for r in calibration_cases if r["accepted_call_annotation"] is not None
                 and (group == "all" or r["behavior"] == group)]
        summary["decision_point_sensitivity"]["metrics"][group] = metrics(
            [r["reference"] for r in cases],
            [label(r["accepted_call_annotation"]["label"]) for r in cases])
    args.output.mkdir(parents=True)
    for name, value in [("summary.json", summary), ("calibration_cases.json", calibration_cases),
                        ("quote_failures.json", quote_cases)]:
        (args.output / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary["calibration"], indent=2))
    print(f"Audited 26 runs; wrote diagnostic copies only to {args.output}")


if __name__ == "__main__":
    main()
