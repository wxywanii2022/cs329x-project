"""Replay one profile's recorded learner turns with revised habits, holding every other input fixed.

    python3 scripts/rq2_learner_replay.py --pilot outputs/rq2-pilot-2 --profile novice_b \
        --habits candidates.json --output outputs/rq2-learner-replay [--config configs/rq2-pilot/pilot.json]

candidates.json maps a candidate name to a habits list, e.g. {"v2": ["Seldom ..."]}. Every
recorded learner call of the profile (request, review and correction stages; practice replies are
skipped) is re-sent once per candidate with the same payload, model, limits and sample seed, and
initial_background.habits replaced. TUTOR_LEARNER_LOCAL_URL must point at the learner's loopback
vLLM server. Results go to <output>/replies.jsonl (resumable) and <output>/summary.md.

This is a development check of wording, not a pilot: the observed history still contains the
original turns, so each reply is the first one written under the new habits.
"""

import argparse
import collections
import concurrent.futures
import copy
import json
import re
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from adaptive_tutor.adapters.command import CommandAdapter, TransportError  # noqa: E402
from adaptive_tutor.schema import ExperimentConfig, ValidationError, parse_utterance  # noqa: E402
from adaptive_tutor.storage import read_json  # noqa: E402

STAGES = ("request", "review", "correction")
# The novice_b template B flagged: a stock opener followed by "is it accurate / double check".
ACCURACY_ASK = re.compile(r"\baccura|\bcorrect\?|\bright\?|double[- ]check|make sure", re.I)


def recorded_calls(pilot: Path, profile: str):
    """Yield (call_id, stage, phase, request, original reply) for the profile's learner calls."""
    for events_path in sorted(pilot.glob(f"shards/{profile}.*/events.jsonl")):
        attempts, results = {}, {}
        for line in events_path.read_text(encoding="utf-8").splitlines():
            event = json.loads(line)
            if event.get("actor") != "learner":
                continue
            if event["kind"] == "call_attempt":
                attempts.setdefault(event["call_id"], event["request"])
            elif event["kind"] == "call_result":
                results[event["call_id"]] = event["response"]["output"]
        for call_id, output in sorted(results.items()):
            parts = call_id.split("/")
            if parts[-1] in STAGES:
                yield f"{events_path.parent.name}/{call_id}", parts[-1], parts[2], attempts[call_id], output


def opener(text):
    return re.split(r"[.!,?]", text.strip(), maxsplit=1)[0].strip().lower()


def summarize(rows, names):
    lines = ["# Learner habit replay", "",
             "Recorded learner calls re-sent with only `initial_background.habits` replaced (same payload, "
             "model and seed). Accuracy ask = the reply asks whether the draft is accurate/correct or asks "
             "for a double check. Top openers = the most common first clause.", "",
             "| candidate | stage | n | accuracy ask | distinct openers | top openers |", "|---|---|---|---|---|---|"]
    for name in names:
        for stage in STAGES:
            group = [r[name] for r in rows if r["stage"] == stage and name in r]
            if not group:
                continue
            asks = sum(bool(ACCURACY_ASK.search(t)) for t in group)
            openers = collections.Counter(opener(t) for t in group)
            top = ", ".join(f"\"{k}\" {v}" for k, v in openers.most_common(3))
            lines.append(f"| {name} | {stage} | {len(group)} | {asks}/{len(group)} | {len(openers)} | {top} |")
    lines += ["", "## Review-stage replies", ""]
    for r in sorted(rows, key=lambda r: r["call_id"]):
        if r["stage"] == "review":
            lines.append(f"- `{r['call_id']}` ({r['phase']})")
            for name in names:
                if name in r:
                    lines.append(f"  - {name}: {r[name]}")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", type=Path, required=True)
    parser.add_argument("--profile", required=True)
    parser.add_argument("--habits", type=Path, required=True, help="JSON: {candidate name: [habit, ...]}")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/rq2-pilot/pilot.json")
    parser.add_argument("--workers", type=int, default=16)
    args = parser.parse_args()

    candidates = read_json(args.habits)
    model = ExperimentConfig.parse(read_json(args.config)).models["learner"]
    calls = list(recorded_calls(args.pilot, args.profile))
    args.output.mkdir(parents=True, exist_ok=True)
    out_path = args.output / "replies.jsonl"
    done = {}
    if out_path.exists():
        for line in out_path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            done[(row["call_id"], row["candidate"])] = row
    adapter, lock = CommandAdapter(), threading.Lock()

    def replay(item):
        (call_id, stage, phase, request, _), name = item
        new = copy.deepcopy(request)
        new["payload"]["initial_background"]["habits"] = candidates[name]
        for attempt in range(3):
            try:
                response = adapter.generate(new, model)
                break
            except TransportError:
                if attempt == 2:
                    raise
        row = {"call_id": call_id, "candidate": name, "stage": stage, "phase": phase,
               "content": parse_utterance(response["output"])["content"], "usage": response["usage"]}
        with lock, out_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, sort_keys=True) + "\n")
        return row

    todo = [(c, n) for c in calls for n in candidates if (c[0], n) not in done]
    print(f"{len(calls)} calls x {len(candidates)} candidates; {len(done)} done, {len(todo)} to replay", flush=True)
    failures = 0
    with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        for future in concurrent.futures.as_completed([pool.submit(replay, item) for item in todo]):
            try:
                row = future.result()
                done[(row["call_id"], row["candidate"])] = row
            except (TransportError, ValidationError) as exc:
                failures += 1
                print(f"failed: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
    merged = {}
    for call_id, stage, phase, _, output in calls:
        merged[call_id] = {"call_id": call_id, "stage": stage, "phase": phase,
                           "original": parse_utterance(output)["content"]}
    for (call_id, name), row in done.items():
        merged[call_id][name] = row["content"]
    names = ["original", *candidates]
    (args.output / "summary.md").write_text(summarize(list(merged.values()), names), encoding="utf-8")
    print(f"{len(done)} replies, {failures} failures; summary in {args.output / 'summary.md'}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
