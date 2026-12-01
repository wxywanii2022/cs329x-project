"""Draw an independent evaluator-validation sample: new decision points, none seen in calibration.

    python3 scripts/rq2_validation_packet.py outputs/rq2-pilot-3 \
        --exclude outputs/rq2-pilot-2/review/evaluator/items.jsonl \
        --output outputs/rq2-pilot-3/review/validation-v1 [--per-behavior 20] [--seed 3291]

Same design as the calibration packet in scripts/rq2_review_packets.py: per_behavior items for each
of B1-B4, round-robin over reporting group x phase, at most one behavior per record, seeded and
label-free. Two additions keep it independent of the items the evaluator prompt was tuned on: a
decision point whose exact excerpt (behavior, dialogue prefix and target turn) appears in an
--exclude file is never drawn, and no excerpt is drawn twice. Writes items.md, items.jsonl,
labels_template.csv and key.private.csv (the unblinding key; never share it with annotators).
"""

import argparse
import collections
import csv
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from adaptive_tutor.evaluation import evaluator_payload  # noqa: E402
from rq2_review_packets import BEHAVIORS, label_text, records  # noqa: E402


def excerpt_key(behavior, payload):
    return json.dumps([behavior, payload["target_turn_id"], payload["messages"]], sort_keys=True)


def sample(runs, excluded, per_behavior, rng):
    pool = list(records(runs))
    rng.shuffle(pool)
    used_records, used_excerpts, chosen, skipped = set(), set(excluded), [], collections.Counter()
    for behavior in BEHAVIORS:
        strata = collections.defaultdict(list)
        for r in pool:
            if r["packet"]["decision_message_ids"].get(behavior):
                strata[r["block"]["reporting_group"], r["phase"]].append(r)
        picked, keys = [], sorted(strata)
        while len(picked) < per_behavior and any(strata.values()):  # round-robin over strata
            for key in keys:
                while strata[key]:
                    r = strata[key][-1]
                    k = excerpt_key(behavior, evaluator_payload(r["packet"], behavior))
                    if r["packet"]["blind_record_id"] in used_records or k in used_excerpts:
                        skipped[behavior, "excluded" if k in excluded else "duplicate_or_used"] += 1
                        strata[key].pop()
                        continue
                    break
                if strata[key] and len(picked) < per_behavior:
                    r = strata[key].pop()
                    used_records.add(r["packet"]["blind_record_id"])
                    used_excerpts.add(excerpt_key(behavior, evaluator_payload(r["packet"], behavior)))
                    picked.append(r)
        if len(picked) < per_behavior:
            raise SystemExit(f"only {len(picked)} eligible {behavior} decision points")
        chosen += [(behavior, r) for r in picked]
    rng.shuffle(chosen)
    return chosen, skipped


def write(out, chosen, prefix):
    out.mkdir(parents=True, exist_ok=False)
    items, key, template = [], [], []
    md = ["# Evaluator validation items", "",
          "Label the judged turn (marked ▶) for the named behavior under codebook v0.2 "
          "(`src/adaptive_tutor/rq1/rubrics/specification_verification_v02.md`): 2, 1, 0 or N/A, with an N/A reason "
          "(no_opportunity or insufficient_evidence) and a one-line reason. Work alone; do not discuss until both "
          "annotators are done.", ""]
    for index, (behavior, r) in enumerate(chosen, 1):
        item_id = f"{prefix}{index:03d}"
        payload = evaluator_payload(r["packet"], behavior)
        items.append({"item_id": item_id, "session_id": "rq2-validation-" + item_id, "agent": "scripted",
                      **{k: v for k, v in payload.items() if k != "rubric_version"}})
        md += [f"## {item_id} · {behavior}", ""]
        for m in payload["messages"]:
            mark = "▶ " if m["turn_id"] == payload["target_turn_id"] else ""
            md.append(f"- {mark}**{m['turn_id']} {m['role']}**: {m['content']}")
        md.append("")
        block = r["block"]
        key.append({"item_id": item_id, "behavior": behavior, "shard": r["shard"],
                    "blind_record_id": r["packet"]["blind_record_id"], "block_id": block["block_id"],
                    "profile_id": block["profile_id"], "reporting_group": block["reporting_group"],
                    "pair_id": block["pair_id"], "phase": r["phase"], "condition": r["condition"] or "",
                    "evaluator_label": label_text(r["evaluator"][behavior]) if behavior in r["evaluator"] else "unscored",
                    "evaluator_status": r["evaluator_status"][behavior]})
        template.append({"item_id": item_id, "behavior": behavior, "annotator": "", "label": "", "na_reason": "",
                         "reason": ""})
    (out / "items.md").write_text("\n".join(md), encoding="utf-8")
    (out / "items.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in items), encoding="utf-8")
    for name, rows in (("key.private.csv", key), ("labels_template.csv", template)):
        with (out / name).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", type=Path)
    parser.add_argument("--exclude", type=Path, nargs="+", required=True, help="items.jsonl files already used")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--per-behavior", type=int, default=20)
    parser.add_argument("--seed", type=int, default=3291)
    parser.add_argument("--prefix", default="V")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists; refusing to overwrite")
    excluded = set()
    for path in args.exclude:
        for line in path.read_text(encoding="utf-8").splitlines():
            item = json.loads(line)
            excluded.add(excerpt_key(item["behavior"], item))
    chosen, skipped = sample(args.runs, excluded, args.per_behavior, random.Random(args.seed))
    write(args.output, chosen, args.prefix)
    strata = collections.Counter((b, r["block"]["reporting_group"], r["phase"]) for b, r in chosen)
    print(f"{len(chosen)} items -> {args.output}; skipped {dict(skipped)}")
    for (behavior, group, phase), count in sorted(strata.items()):
        print(f"  {behavior} {group} {phase}: {count}")


if __name__ == "__main__":
    main()
