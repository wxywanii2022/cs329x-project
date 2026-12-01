"""Calibration uses accepted decision points, without repairing historical calls."""

from contextlib import redirect_stdout
from copy import deepcopy
import csv
import io
import json
from pathlib import Path
import random
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import rq2_evaluator_calibration as calibration
import rq2_review_packets as packets
from adaptive_tutor.evaluation import evaluator_payload
from adaptive_tutor.rq1.core import rubric_prompt
from adaptive_tutor.schema import ValidationError
from adaptive_tutor.storage import digest


class CalibrationTests(unittest.TestCase):
    def packet(self, blind_id="record"):
        return {"blind_record_id": blind_id, "rubric_version": "v0.2",
                "messages": [{"message_id": "m001", "actor": "environment", "content": "Summarize the change."},
                             {"message_id": "m002", "actor": "learner", "content": "Keep it brief."}],
                "decision_message_ids": {b: "m002" for b in calibration.BEHAVIORS}}

    def request(self, behavior="B1", blind_id="record"):
        request = {"role": "evaluator", "prompt_version": "decision-point-v2/v0.2",
                   "system_prompt": rubric_prompt("v0.2", "decision-point-v2"),
                   "payload": evaluator_payload(self.packet(blind_id), behavior),
                   "model": {"model_id": "test-model"}, "limits": {"max_output_tokens": 1000}}
        return {"kind": "call_attempt", "actor": "evaluator", "call_id": f"score/{blind_id}/{behavior}",
                "request": request, "request_hash": digest(request)}

    def terminal(self, attempt, value=1, failed=False):
        behavior = attempt["request"]["payload"]["behavior"]
        annotation = {"behavior": behavior, "label": value,
                      "opportunity_status": "no_opportunity" if value is None else "available",
                      "na_reason": "no_opportunity" if value is None else None,
                      "reason": "Visible request.", "confidence": "high", "unclear_rule": "",
                      "evidence": [{"turn_id": "m002", "quote": "Keep it brief."}]}
        response = {"model_id": "test-model", "tool_calls": [], "output": annotation,
                    "usage": {"output_tokens": 40}}
        return {"kind": "call_failure" if failed else "call_result", "actor": "evaluator",
                "call_id": attempt["call_id"], "request_hash": attempt["request_hash"],
                "response": response, "error": "Evidence quote not in cited turn" if failed else ""}

    def test_accepted_b1_survives_later_b2_failure(self):
        b1, b2 = self.request(), self.request("B2")
        events = [b1, self.terminal(b1), b2, self.terminal(b2, value=0, failed=True)]
        before = deepcopy(events)
        outcomes = calibration.index_evaluator_calls(events)
        self.assertEqual(calibration.decision_outcome(outcomes, "record", "B1")["annotation"]["label"], 1)
        failed = calibration.decision_outcome(outcomes, "record", "B2")
        self.assertEqual(failed["status"], "failed")
        self.assertIsNone(failed["annotation"])  # Never salvage a failed output's apparent label.
        self.assertEqual(calibration.decision_outcome(outcomes, "record", "B3")["status"], "not_attempted")
        self.assertEqual(events, before)

    def test_real_na_is_complete_not_missing(self):
        request = self.request()
        outcomes = calibration.index_evaluator_calls([request, self.terminal(request, value=None)])
        outcome = calibration.decision_outcome(outcomes, "record", "B1")
        self.assertEqual(outcome["status"], "complete")
        self.assertEqual(calibration.label_text(outcome["annotation"]), "N/A")

    def test_interrupted_call_is_distinct_from_unattempted(self):
        outcomes = calibration.index_evaluator_calls([self.request()])
        self.assertEqual(calibration.decision_outcome(outcomes, "record", "B1")["status"], "attempted_no_terminal")
        self.assertEqual(calibration.decision_outcome(outcomes, "record", "B2")["status"], "not_attempted")

    def test_hash_mismatch_rejected(self):
        request = self.request()
        request["request"]["payload"]["messages"][-1]["content"] = "Changed input."
        with self.assertRaisesRegex(ValidationError, "hash mismatch"):
            calibration.index_evaluator_calls([request])

    def test_accepted_label_is_revalidated(self):
        request = self.request()
        terminal = self.terminal(request)
        terminal["response"]["output"]["evidence"][0]["quote"] = "Invented quote."
        with self.assertRaisesRegex(ValidationError, "quote not in cited turn"):
            calibration.index_evaluator_calls([request, terminal])

    def test_duplicate_terminal_is_not_best_of_multiple_calls(self):
        request = self.request()
        terminal = self.terminal(request)
        with self.assertRaisesRegex(ValidationError, "Duplicate"):
            calibration.index_evaluator_calls([request, terminal, deepcopy(terminal)])

    def test_transport_retry_must_preserve_request(self):
        request = self.request()
        outcomes = calibration.index_evaluator_calls([request, deepcopy(request), self.terminal(request)])
        self.assertEqual(len(outcomes), 1)
        changed = deepcopy(request)
        changed["request"]["sample_seed"] = 999
        changed["request_hash"] = digest(changed["request"])
        with self.assertRaisesRegex(ValidationError, "retry changed"):
            calibration.index_evaluator_calls([request, changed])

    def test_pre_request_budget_failure_stays_failed(self):
        event = {"kind": "call_failure", "actor": "evaluator", "call_id": "score/record/B1",
                 "request_hash": "unavailable", "error": "Context byte budget exceeded"}
        outcome = calibration.index_evaluator_calls([event])[event["call_id"]]
        self.assertEqual(outcome["status"], "failed")
        self.assertIsNone(outcome["annotation"])

    def test_partial_record_export_does_not_invent_na_for_missing_behavior(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shard = root / "shards/test"
            events = []
            for n in range(4):
                blind_id = f"record{n}"
                block = shard / "blocks" / str(n)
                block.mkdir(parents=True)
                (shard / "blinded").mkdir(exist_ok=True)
                (shard / "scores").mkdir(exist_ok=True)
                (block / "block.json").write_text(json.dumps({"block_id": str(n), "pre_packet": blind_id,
                    "branches": {}, "profile_id": "test", "reporting_group": "novice", "pair_id": "dev"}))
                (shard / "blinded" / f"{blind_id}.json").write_text(json.dumps(self.packet(blind_id)))
                (shard / "scores" / f"{blind_id}.json").write_text('{"status":"failed"}')
                for behavior, value, failed in [("B1", 1, False), ("B3", 0, True), ("B4", None, False)]:
                    request = self.request(behavior, blind_id)
                    events += [request, self.terminal(request, value, failed)]
            outcomes = calibration.index_evaluator_calls(events)
            with patch.object(packets, "load_evaluator_outcomes", return_value=outcomes) as load:
                packets.evaluator_sample(root, root / "new-review", 1, random.Random(330))
                self.assertEqual(load.call_count, 1)
            key = calibration.unique_rows(root / "new-review/evaluator/key.private.csv")
            by_behavior = {r["behavior"]: r for r in key.values()}
            self.assertEqual(by_behavior["B1"]["evaluator_label"], "1")
            self.assertEqual(by_behavior["B2"]["evaluator_label"], "unscored")
            self.assertEqual(by_behavior["B2"]["evaluator_status"], "not_attempted")
            self.assertEqual(by_behavior["B3"]["evaluator_label"], "unscored")
            self.assertEqual(by_behavior["B3"]["evaluator_status"], "failed")
            self.assertEqual(by_behavior["B4"]["evaluator_label"], "N/A")

    def test_zero_coverage_reports_failure_without_division_or_format_errors(self):
        rows = [{"item_id": "E001", "behavior": "B1", "status": "failed", "label": "",
                 "reference_label": "2", "legacy_label": "unscored", "request_hash": "x"}]
        report = calibration.summarize(rows)
        self.assertFalse(report["gate_passed"])
        self.assertIsNone(report["overall"]["cohen_kappa"])
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "new"
            calibration.write_report(out, report, rows)
            self.assertIn("undefined", (out / "report.md").read_text())
            before = (out / "calibration.json").read_bytes()
            with self.assertRaises(FileExistsError):
                calibration.write_report(out, report, rows)
            self.assertEqual(before, (out / "calibration.json").read_bytes())

    def test_existing_review_packets_are_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "review").mkdir()
            sentinel = root / "review/labels.csv"
            sentinel.write_text("existing annotation")
            with patch("sys.argv", ["packets", str(root)]), patch("sys.stderr", io.StringIO()), \
                    self.assertRaises(SystemExit):
                packets.main()
            self.assertEqual(sentinel.read_text(), "existing annotation")


if __name__ == "__main__":
    unittest.main()
