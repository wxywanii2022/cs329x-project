"""Prepare an evaluator-only prompt candidate offline; does not run inference.

The live simulator/assessor defaults are not changed. A subsequent approved runner
must explicitly use this candidate and preserve original requests and outputs.
"""

import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from adaptive_tutor.rq1.core import rubric_prompt, validate_payload
from adaptive_tutor.schema import BEHAVIORS, require

VERSION = "evaluator-rule-application-v1"
CONTRACT = "decision-point-v2"
NOTES = ROOT / "configs/rq2-evaluator-dev/prompt-v1"
REQUEST_KEYS = {"protocol_version", "role", "session_id", "system_prompt", "prompt_version",
                "payload", "sample_seed", "model", "limits"}


def candidate_prompt(behavior, notes_dir=NOTES, version=VERSION):
    require(behavior in BEHAVIORS, "Unknown behavior")
    base = rubric_prompt("v0.2", CONTRACT)
    if behavior not in {"B1", "B2"}:
        return base, CONTRACT + "/v0.2"
    notes = (notes_dir / (behavior.lower() + ".txt")).read_text(encoding="utf-8")
    return base + "\n\n" + notes, version + "/" + behavior + "/" + CONTRACT + "/v0.2"


def candidate_request(original, notes_dir=NOTES, version=VERSION):
    """Change only the evaluator system prompt/version; never repair payloads."""
    require(set(original) == REQUEST_KEYS, "Unexpected request fields")
    require(original["role"] == "evaluator", "Candidate is evaluator-only")
    require(original["system_prompt"] == rubric_prompt("v0.2", CONTRACT) and
            original["prompt_version"] == CONTRACT + "/v0.2", "Expected frozen baseline request")
    validate_payload(original["payload"])
    result = copy.deepcopy(original)
    result["system_prompt"], result["prompt_version"] = candidate_prompt(original["payload"]["behavior"], notes_dir, version)
    return result


def prepare(output):
    require(not output.exists(), "Output already exists; refusing to overwrite")
    prompts = {b: candidate_prompt(b) for b in BEHAVIORS}
    manifest = {
        "candidate_version": VERSION,
        "status": "prepared_not_run; candidate requires review before inference",
        "base_contract": CONTRACT,
        "changed_behaviors": ["B1", "B2"],
        "unchanged_behaviors": ["B3", "B4"],
        "schema_validator_decoding_and_input_rendering_changed": False,
        "assessor_or_live_simulator_defaults_changed": False,
        "source_sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in [Path(__file__), NOTES / "b1.txt", NOTES / "b2.txt",
                                    ROOT / "src/adaptive_tutor/rq1/rubrics/specification_verification_v02.md",
                                    ROOT / "src/adaptive_tutor/rq1/core.py"]},
        "prompts": {b: {"prompt_version": version,
                        "sha256": hashlib.sha256(text.encode()).hexdigest(), "characters": len(text)}
                    for b, (text, version) in prompts.items()},
        "limitations": "Offline composition tests do not establish labeling quality or a passing calibration gate."}
    output.mkdir(parents=True, exist_ok=False)
    for behavior, (text, _) in prompts.items():
        (output / (behavior + ".txt")).write_text(text, encoding="utf-8")
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists; refusing to overwrite")
    prepare(args.output)
    print(f"Prepared {VERSION} without model calls -> {args.output}")


if __name__ == "__main__":
    main()
