"""The simulator's v3 evaluator prompt must be exactly the prompt validated on 2026-12-01."""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from adaptive_tutor.evaluation import evaluator_prompt
from adaptive_tutor.runner import ExperimentRunner
from adaptive_tutor.rq1.core import rubric_prompt
from adaptive_tutor.schema import BEHAVIORS, ExperimentConfig, ValidationError
from adaptive_tutor.storage import Journal, read_json

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import rq2_evaluator_prompt as cand  # noqa: E402

V3_NOTES = ROOT / "configs/rq2-evaluator-dev/prompt-v3"
V3_NAME = "evaluator-rule-application-v3"
VALIDATED = ROOT / "outputs/rq2-evaluator-validation-v3/candidate-r0/manifest.json"


def config(**updates):
    value = read_json(ROOT / "configs" / "demo.json")
    value.update(updates)
    return ExperimentConfig.parse(value)


class EvaluatorRuntimePromptTest(unittest.TestCase):
    def test_notes_in_the_package_are_the_validated_files(self):
        for b in ("b1", "b2"):
            self.assertEqual((ROOT / f"src/adaptive_tutor/prompts/evaluator_v3_{b}.txt").read_bytes(),
                             (V3_NOTES / f"{b}.txt").read_bytes())

    def test_v3_prompt_equals_the_validated_composition(self):
        manifest = read_json(VALIDATED)["prompts"]
        for behavior in BEHAVIORS:
            text, version = evaluator_prompt("rule-application-v3", behavior, "v0.2")
            self.assertEqual((text, version), cand.candidate_prompt(behavior, V3_NOTES, V3_NAME))
            self.assertEqual(version, manifest[behavior]["prompt_version"])
            self.assertEqual(hashlib.sha256(text.encode()).hexdigest(), manifest[behavior]["sha256"])

    def test_codebook_variant_and_v3_b3_b4_are_the_original_prompt(self):
        base = rubric_prompt("v0.2", "decision-point-v2")
        for behavior in BEHAVIORS:
            self.assertEqual(evaluator_prompt("codebook", behavior, "v0.2"), (base, "decision-point-v2/v0.2"))
        for behavior in ("B3", "B4"):
            self.assertEqual(evaluator_prompt("rule-application-v3", behavior, "v0.2"), (base, "decision-point-v2/v0.2"))
        with self.assertRaises(ValidationError):
            evaluator_prompt("v4", "B1", "v0.2")

    def test_config_default_main_config_and_unknown_variant(self):
        self.assertEqual(config().evaluator_prompt, "codebook")
        self.assertEqual(read_json(ROOT / "configs/rq2-main/main.draft.json")["evaluator_prompt"], "rule-application-v3")
        self.assertEqual(read_json(ROOT / "configs/rq2-pilot/pilot.json").get("evaluator_prompt", "codebook"), "codebook")
        with self.assertRaises(ValidationError):
            config(evaluator_prompt="v4")

    def test_mock_run_sends_v3_for_b1_b2_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            ExperimentRunner(config(evaluator_prompt="rule-application-v3"), Path(tmp) / "run").run()
            seen = {}
            for e in Journal.read(Path(tmp) / "run" / "events.jsonl"):
                if e["kind"] == "call_attempt" and e["request"]["role"] == "evaluator":
                    behavior = e["request"]["payload"]["behavior"]
                    seen.setdefault(behavior, set()).add((e["request"]["prompt_version"], e["request"]["system_prompt"]))
                elif e["kind"] == "call_attempt" and e["request"]["role"] == "assessment":
                    self.assertEqual(e["request"]["system_prompt"], rubric_prompt("v0.2", "decision-point-v2"))
        self.assertEqual(set(seen), set(BEHAVIORS))
        for behavior, prompts in seen.items():
            self.assertEqual(prompts, {evaluator_prompt("rule-application-v3", behavior, "v0.2")[::-1]})


if __name__ == "__main__":
    unittest.main()
