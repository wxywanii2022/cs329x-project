"""Report evaluator calibration at the decision-point unit, using accepted journals.

No model calls or historical edits. Existing output directories are refused.
Example:
  python3 scripts/rq2_evaluator_calibration.py outputs/rq2-pilot-2 \
    --output outputs/rq2-pilot-2/review/evaluator/calibration-v2
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from adaptive_tutor.audit import audit_run
from adaptive_tutor.evaluation import evaluator_payload
from adaptive_tutor.rq1.core import rubric_prompt, validate_annotation, validate_payload
from adaptive_tutor.rq1.metrics import metrics
from adaptive_tutor.schema import BEHAVIORS, require
from adaptive_tutor.storage import Journal, digest, read_json

VERSION = "decision-point-journal-v1"
CONTRACT = "decision-point-v2"


def index_evaluator_calls(events):
    """Validate accepted calls independently of their parent task's score status.

    Failed outputs never become labels, even if they contain a plausible label.
    An attempted but interrupted call remains distinct from an unattempted call.
    """
    requests, outcomes = {}, {}
    prompt = rubric_prompt("v0.2", CONTRACT)
    for event in events:
        if event.get("actor") != "evaluator":
            continue
        kind = event["kind"]
        if kind not in {"call_attempt", "call_result", "call_failure"}:
            continue
        call_id = event["call_id"]
        parts = call_id.split("/")
        require(len(parts) == 3 and parts[0] == "score" and parts[2] in BEHAVIORS,
                "Malformed evaluator call ID")
        if kind == "call_attempt":
            request = event["request"]
            require(call_id not in outcomes, "Attempt after a terminal outcome")
            require(digest(request) == event["request_hash"], "Request hash mismatch")
            require(request["role"] == "evaluator", "Wrong request role")
            require(request["prompt_version"] == CONTRACT + "/v0.2" and
                    request["system_prompt"] == prompt, "Unexpected evaluator prompt version")
            validate_payload(request["payload"])
            require(request["payload"]["behavior"] == parts[2], "Call behavior mismatch")
            if call_id in requests:
                require(digest(requests[call_id]) == digest(request), "Transport retry changed request")
            requests[call_id] = request
        else:
            require(call_id not in outcomes, "Duplicate evaluator terminal outcome")
            request = requests.get(call_id)
            if request is not None:
                require(digest(request) == event["request_hash"], "Terminal request hash mismatch")
            outcome = {"status": "failed", "annotation": None,
                       "request_hash": event["request_hash"],
                       "payload": request["payload"] if request else None,
                       "error": event.get("error", "")}
            if kind == "call_result":
                require(request is not None, "Accepted response without request")
                response = event["response"]
                require(response["model_id"] == request["model"]["model_id"], "Wrong response model")
                require(response["tool_calls"] == [], "Unexpected tool calls")
                annotation = validate_annotation(response["output"], request["payload"], CONTRACT)
                require(response["usage"]["output_tokens"] <= request["limits"]["max_output_tokens"],
                        "Accepted output exceeds token limit")
                outcome.update(status="complete", annotation=annotation)
            outcomes[call_id] = outcome
    for call_id, request in requests.items():
        if call_id not in outcomes:
            outcomes[call_id] = {"status": "attempted_no_terminal", "annotation": None,
                                 "request_hash": digest(request), "payload": request["payload"],
                                 "error": ""}
    return outcomes


def load_evaluator_outcomes(run):
    audit_run(run)  # Hash chains, artifact anchors and original decision prefixes.
    return index_evaluator_calls(Journal.read(run / "events.jsonl"))


def decision_outcome(outcomes, blind_id, behavior):
    return outcomes.get(f"score/{blind_id}/{behavior}",
                        {"status": "not_attempted", "annotation": None,
                         "request_hash": "", "payload": None, "error": ""})


def label_text(annotation):
    return "N/A" if annotation["label"] is None else str(annotation["label"])


def unique_rows(path):
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    ids = [r["item_id"] for r in rows]
    require(len(ids) == len(set(ids)) and all(ids), "Duplicate or empty item IDs")
    return {r["item_id"]: r for r in rows}


def summarize(rows):
    successful = [r for r in rows if r["status"] == "complete"]
    def score(group):
        chosen = [r for r in successful if group is None or r["behavior"] == group]
        return metrics([r["reference_label"] for r in chosen], [r["label"] for r in chosen])
    overall = score(None)
    by_behavior = {b: score(b) for b in BEHAVIORS}
    checks = {
        "overall_kappa_ge_0_60": overall["cohen_kappa"] is not None and overall["cohen_kappa"] >= .60,
        "every_behavior_kappa_ge_0_40": all(m["cohen_kappa"] is not None and m["cohen_kappa"] >= .40
                                            for m in by_behavior.values()),
        "false_missed_rate_le_0_10": overall["false_missed_rate"] is not None and overall["false_missed_rate"] <= .10}
    return {"analysis_version": VERSION, "total_items": len(rows),
            "coverage": {"valid": len(successful), "total": len(rows),
                         "fraction": len(successful) / len(rows) if rows else None},
            "overall": overall, "by_behavior": by_behavior,
            "statuses": {s: [r["item_id"] for r in rows if r["status"] == s]
                         for s in ("complete", "failed", "not_attempted", "attempted_no_terminal")},
            "recovered_accepted_items": [r["item_id"] for r in successful if r["legacy_label"] == "unscored"],
            "gate_checks": checks, "gate_passed": all(checks.values())}


def build_report(runs, reference):
    review = runs / "review/evaluator"
    refs = unique_rows(reference)
    keys = unique_rows(review / "key.private.csv")
    item_rows = [json.loads(s) for s in (review / "items.jsonl").read_text(encoding="utf-8").splitlines()]
    items = {r["item_id"]: r for r in item_rows}
    require(len(items) == len(item_rows) and refs.keys() == keys.keys() == items.keys(),
            "Reference, key and sampled-item sets must match exactly")
    cache, rows = {}, []
    source_paths = [reference, review / "key.private.csv", review / "items.jsonl"]
    for item_id, key in keys.items():
        require(refs[item_id]["label"] in {"0", "1", "2", "N/A"}, "Unfinished reference label")
        require(key["behavior"] == refs[item_id]["behavior"] == items[item_id]["behavior"],
                "Item behavior mismatch")
        run = (runs / "shards" / key["shard"]).resolve()
        require(run.parent == (runs / "shards").resolve(), "Invalid shard path")
        if run not in cache:
            cache[run] = load_evaluator_outcomes(run)
            source_paths.append(run / "events.jsonl")
        packet_path = (run / "blinded" / (key["blind_record_id"] + ".json")).resolve()
        require(packet_path.parent == run / "blinded", "Invalid record path")
        packet = read_json(packet_path)
        payload = evaluator_payload(packet, key["behavior"])
        require(all(items[item_id][k] == v for k, v in payload.items() if k != "rubric_version"),
                "Sampled excerpt differs from recorded prefix")
        outcome = decision_outcome(cache[run], key["blind_record_id"], key["behavior"])
        if outcome["payload"] is not None:
            require(outcome["payload"] == payload, "Journal payload differs from sampled excerpt")
        current = label_text(outcome["annotation"]) if outcome["status"] == "complete" else ""
        rows.append({"item_id": item_id, "behavior": key["behavior"], "status": outcome["status"],
                     "label": current, "reference_label": refs[item_id]["label"],
                     "legacy_label": key["evaluator_label"], "request_hash": outcome["request_hash"]})
    report = summarize(rows)
    report["reference_input"] = (str(reference.resolve().relative_to(ROOT))
                                 if reference.resolve().is_relative_to(ROOT) else str(reference.resolve()))
    report["source_sha256"] = {
        str(p.resolve().relative_to(ROOT)) if p.resolve().is_relative_to(ROOT) else str(p.resolve()):
        hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths}
    report["collector_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    report["interpretation"] = ("Corrected measurement unit, not new predictions: accepted decision-point calls "
                                "are retained even if a later behavior fails. Historical task scores, references "
                                "and legacy report remain unchanged. Never-attempted and failed outputs are not N/A.")
    legacy = review / "calibration.json"
    if legacy.exists():
        old = read_json(legacy)
        report["legacy_comparison"] = {"valid": old["paired_successful_predictions"],
                                        "overall": old["overall"],
                                        "source_sha256": hashlib.sha256(legacy.read_bytes()).hexdigest()}
    return report, rows


def write_report(out, report, rows):
    out.mkdir(parents=True, exist_ok=False)
    (out / "calibration.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (out / "predictions.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    m = report["overall"]
    exact = round(m["raw_agreement"] * m["n"]) if m["raw_agreement"] is not None else 0
    kappa_text = f"{m['cohen_kappa']:.6f}" if m["cohen_kappa"] is not None else "undefined"
    rate_text = f"{100 * m['false_missed_rate']:.2f}%" if m["false_missed_rate"] is not None else "undefined"
    lines = ["# Evaluator calibration: decision-point journal correction", "",
             f"Analysis version: `{VERSION}`. Original model outputs are unchanged.", "",
             f"Reference input: `{report.get('reference_input', 'provided reference')}`. "
             "The collector reads this reference without modifying it; any reference revision is documented separately.", "",
             f"Coverage: **{report['coverage']['valid']}/{report['total_items']}**. "
             f"Exact agreement: {exact}/{m['n']}. "
             f"Overall kappa: **{kappa_text}**. "
             f"False-missed: **{m['false_missed_count']}/{m['non_missed_reference_count']} "
             f"({rate_text})**.", "",
             "| Behavior | Valid n | Kappa |", "| --- | --- | --- |"]
    for behavior, value in report["by_behavior"].items():
        kappa = value["cohen_kappa"]
        lines.append(f"| {behavior} | {value['n']} | {kappa:.6f} |" if kappa is not None
                     else f"| {behavior} | {value['n']} | undefined |")
    lines += ["", "Gate: **" + ("PASS" if report["gate_passed"] else "FAIL") + "**.", "",
              "Recovered already-accepted calls: " + ", ".join(report["recovered_accepted_items"]) + ".",
              "Never attempted: " + ", ".join(report["statuses"]["not_attempted"]) + ".",
              "Failed target calls: " + (", ".join(report["statuses"]["failed"]) or "none") + ".", "",
              "The old 76-item report remains in the parent directory as a historical analysis. "
              "This analysis uses no model reruns, quote repairs or partial task-score denominators. "
              "Changing the supplied reference is not a model improvement; consult its provenance before comparing report versions.", ""]
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists; refusing to overwrite")
    reference = args.reference or args.runs / "review/evaluator/labels_adjudicated.csv"
    report, rows = build_report(args.runs, reference)
    write_report(args.output, report, rows)
    print(f"{report['coverage']['valid']}/{report['total_items']} valid; "
          f"gate {'passed' if report['gate_passed'] else 'failed'} -> {args.output}")


if __name__ == "__main__":
    main()
