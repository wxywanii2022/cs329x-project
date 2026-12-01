"""Offline candidate isolation tests, not evidence that the model labels correctly."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import rq2_evaluator_prompt as candidate
from adaptive_tutor.adapters.local_chat import build_body, parse_args
from adaptive_tutor.rq1.core import prepare_payload, rubric_prompt, V02_SHA256
from adaptive_tutor.schema import ValidationError


class EvaluatorPromptTests(unittest.TestCase):
    def request(self, behavior):
        payload = prepare_payload({"behavior": behavior, "target_turn_id": "m2",
            "messages": [{"turn_id": "m1", "role": "evidence", "content": "Describe changes for a colleague."},
                         {"turn_id": "m2", "role": "user", "content": "Please make it brief."}]})
        return {"protocol_version": "1", "role": "evaluator", "session_id": "test/" + behavior,
                "system_prompt": rubric_prompt("v0.2", "decision-point-v2"),
                "prompt_version": "decision-point-v2/v0.2", "payload": payload, "sample_seed": 329,
                "model": {"model_id": "test", "temperature": 1.0, "supports_seed": True},
                "limits": {"max_output_tokens": 32768, "max_total_tokens": None}}

    def test_frozen_base_is_preserved_verbatim(self):
        base = rubric_prompt("v0.2", "decision-point-v2")
        rubric = ROOT / "src/adaptive_tutor/rq1/rubrics/specification_verification_v02.md"
        self.assertEqual(hashlib.sha256(rubric.read_bytes()).hexdigest(), V02_SHA256)
        for behavior in ("B1", "B2"):
            prompt, version = candidate.candidate_prompt(behavior)
            self.assertTrue(prompt.startswith(base + "\n\n"))
            self.assertTrue(version.startswith(candidate.VERSION + "/" + behavior))

    def test_b3_and_b4_requests_are_byte_equivalent(self):
        for behavior in ("B3", "B4"):
            original = self.request(behavior)
            self.assertEqual(candidate.candidate_request(original), original)

    def test_only_system_prompt_and_version_change(self):
        for behavior in ("B1", "B2"):
            original = self.request(behavior)
            saved = deepcopy(original)
            revised = candidate.candidate_request(original)
            self.assertEqual(original, saved)
            changed = {k for k in original if original[k] != revised[k]}
            self.assertEqual(changed, {"system_prompt", "prompt_version"})
            revised["payload"]["messages"][0]["content"] = "mutation check"
            self.assertEqual(original, saved)

    def test_assessor_and_extra_reference_fields_are_rejected(self):
        request = self.request("B1")
        request["role"] = "assessment"
        with self.assertRaisesRegex(ValidationError, "evaluator-only"):
            candidate.candidate_request(request)
        request = self.request("B1")
        request["reference_label"] = "1"
        with self.assertRaisesRegex(ValidationError, "Unexpected request fields"):
            candidate.candidate_request(request)

    def test_future_prompt_or_malformed_payload_cannot_silently_reuse_candidate(self):
        request = self.request("B1")
        request["prompt_version"] = "future"
        with self.assertRaises(ValidationError):
            candidate.candidate_request(request)
        request = self.request("B1")
        request["payload"]["gold_label"] = 1
        with self.assertRaises(ValidationError):
            candidate.candidate_request(request)

    def test_wire_schema_decoding_and_user_message_are_unchanged(self):
        args = parse_args(["--schema", "annotation", "--thinking", "default", "--reasoning-effort", "high",
                           "--top-p", "1.0", "--top-k", "0", "--min-p", "0",
                           "--presence-penalty", "0", "--repetition-penalty", "1.0", "--http-timeout", "1700"])
        original = self.request("B2")
        baseline = build_body(original, args)
        revised = build_body(candidate.candidate_request(original), args)
        self.assertNotEqual(baseline["messages"][0], revised["messages"][0])
        revised["messages"][0] = baseline["messages"][0]
        self.assertEqual(revised, baseline)

    def test_candidate_text_has_no_item_ids_or_model_answers(self):
        for path in candidate.NOTES.glob("*.txt"):
            text = path.read_text()
            self.assertNotRegex(text, r"\bE\d{3}\b")
            self.assertNotIn("adjudicated", text)
            self.assertNotIn("reference_label", text)
        b1 = (candidate.NOTES / "b1.txt").read_text()
        self.assertIn("Personal time pressure neither performs the behavior nor removes the opportunity", b1)
        self.assertIn("still counts even if the assignment also mentions it", b1)

    def test_preparation_has_hashes_no_calls_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "candidate"
            manifest = candidate.prepare(output)
            self.assertIn("prepared_not_run", manifest["status"])
            for behavior, entry in manifest["prompts"].items():
                self.assertEqual(hashlib.sha256((output / (behavior + ".txt")).read_bytes()).hexdigest(), entry["sha256"])
            before = (output / "manifest.json").read_bytes()
            with self.assertRaisesRegex(ValidationError, "refusing to overwrite"):
                candidate.prepare(output)
            self.assertEqual(before, (output / "manifest.json").read_bytes())


if __name__ == "__main__":
    unittest.main()
