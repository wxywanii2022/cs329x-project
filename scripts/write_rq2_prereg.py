"""Write outputs/rq2-main/preregistration.json (refuses to overwrite). No model calls.

    python3 scripts/write_rq2_prereg.py

Run from a clean working tree at the freeze commit, before any call on a test-split task. Pins the
SHA-256 of every file listed in section 1 of docs/rq2-preregistration-draft.md, every file under
src/adaptive_tutor/ (the runner also hashes these into each run's frozen_inputs.json), and the
gate evidence the freeze relies on.
"""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from adaptive_tutor.evaluation import evaluator_prompt  # noqa: E402
from adaptive_tutor.runner import build_bundle  # noqa: E402
from adaptive_tutor.schema import BEHAVIORS, ExperimentConfig  # noqa: E402
from adaptive_tutor.storage import digest, read_json  # noqa: E402

OUT = ROOT / "outputs/rq2-main"
CONFIG = ROOT / "configs/rq2-main/main.json"
PINNED = [
    "configs/rq2-main/main.json",
    "docs/rq2-preregistration-draft.md",
    "scripts/rq2_pilot.sbatch",
    "scripts/rq2_pooled_analysis.py",
    "scripts/rq2_pilot_report.py",
    "scripts/write_rq2_prereg.py",
    "configs/rq2-evaluator-dev/prompt-v3/b1.txt",
    "configs/rq2-evaluator-dev/prompt-v3/b2.txt",
    "configs/v2/assessment.qwen38-27b-fp8.json",
    "configs/rq2-pilot/evaluator.gpt-oss-20b.json",
    "data/rq2/v02_fixtures/items.jsonl",
    "data/rq2/v02_fixtures/reference.csv",
    "data/rq2/task_v2_fixtures/items.jsonl",
    "data/rq2/task_v2_fixtures/reference.csv",
    "tests/test_rq2_evaluator_runtime_prompt.py",
    # Gate evidence the freeze relies on.
    "outputs/rq2-pilot-3/review/fidelity/results.md",
    "outputs/rq2-pilot-2/review/fidelity/results.md",
    "outputs/rq2-pilot-2/review/evaluator/results.md",
    "outputs/rq2-pilot-3/review/validation-v1/labels_adjudicated.csv",
    "outputs/rq2-evaluator-validation-v3/summary/report.md",
    "outputs/rq2-coach-nogap/summary.md",
]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def main():
    dest = OUT / "preregistration.json"
    if dest.exists():
        raise SystemExit("Refusing to overwrite the RQ2 main preregistration")
    if git("status", "--porcelain", "--untracked-files=no"):
        raise SystemExit("Commit tracked changes first; the record pins the files at HEAD")
    if any(OUT.glob("shards")) or (OUT / "smoke").exists():
        raise SystemExit("A main run already exists; the preregistration must precede it")
    config = ExperimentConfig.parse(read_json(CONFIG))
    assert config.split == "test" and config.mode == "research" and config.evaluator_prompt == "rule-application-v3"
    bundle = build_bundle(config)
    package = ROOT / "src/adaptive_tutor"
    record = {
        "purpose": "RQ2 main experiment preregistration, recorded before any call on a test-split (held-out) task.",
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_head": git("rev-parse", "HEAD"),
        "git_head_meaning": "Freeze commit at record creation; this record is committed on top of it.",
        "decided_by": "Yuan Tian (coordinator), 2026-12-01: all section 6 gates recorded as passing; evaluator gate judged on the pre-declared r0 run of prompt v3 with all four validation runs reported.",
        "design": {"profiles": list(config.profiles), "pairs": list(config.pairs), "orientations": list(config.orientations),
                   "replicates": config.replicates, "blocks": len(config.profiles) * len(config.pairs) * len(config.orientations) * config.replicates,
                   "conditions": ["full", "without_assessment", "without_background", "no_coaching"],
                   "primary_set": [p for p in config.pairs if p.startswith("heldout_")],
                   "calibration_set": [p for p in config.pairs if not p.startswith("heldout_")], "seed": config.seed},
        "primary_rule": "full - no_coaching post-task percentage, within each reporting group, primary set; two-stage percentile bootstrap (pairs, then blocks), 10,000 resamples, seed 329; a coaching effect is claimed for a group only if the 95% interval's lower bound is above 0.",
        "analysis_command": "python3 scripts/rq2_pooled_analysis.py outputs/rq2-main --pairs heldout_01 heldout_02 heldout_03 heldout_04 heldout_05 heldout_06",
        "models": {role: {"model_id": spec.model_id, "temperature": spec.temperature} for role, spec in config.models.items()},
        "evaluator_prompt": {"variant": config.evaluator_prompt,
                             "prompts": {b: dict(zip(("sha256", "prompt_version"),
                                                     (hashlib.sha256(evaluator_prompt(config.evaluator_prompt, b, config.rubric_version)[0].encode()).hexdigest(),
                                                      evaluator_prompt(config.evaluator_prompt, b, config.rubric_version)[1])))
                                         for b in BEHAVIORS}},
        "frozen_inputs_digest": digest(bundle),
        "frozen_inputs_digest_meaning": "digest() of runner.build_bundle(main.json): config, profiles, tasks, exercise bank and implementation hashes. Each shard config differs (one profile x pair), so shard frozen_inputs.json files are checked against implementation_sha256 below.",
        "held_out_boundary": "No test-split task has been run, inspected in a model run or used for tuning before this record. outputs/rq2-main does not exist before it.",
        "failure_policy": "Transport failures retried up to 3 times; model outputs never resampled for content; failed branches stay missing and are reported by condition (section 5).",
        "sha256": {p: sha(ROOT / p) for p in PINNED},
        "implementation_sha256": {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(package.rglob("*"))
                                  if p.is_file() and "__pycache__" not in p.parts},
    }
    OUT.mkdir(parents=True, exist_ok=False)
    dest.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {dest} at HEAD {record['git_head'][:7]}; {len(record['sha256'])} pinned files, "
          f"{len(record['implementation_sha256'])} implementation files")


if __name__ == "__main__":
    main()
