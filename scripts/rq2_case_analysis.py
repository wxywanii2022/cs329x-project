"""Case analysis for the RQ2 main run (preregistration section 7; proposal Part B).

    python3 scripts/rq2_case_analysis.py outputs/rq2-main

Descriptive only (no new inference): compares blocks where coaching helped with blocks
where it did not, along the four preregistered lenses:
  1. assessment errors behind coaching choices (assessor label vs evaluator label, pre-task);
  2. mismatched support (target already mastered, declined practice, gain off-target);
  3. persistent misconceptions (targeted behavior still below 2 after coaching);
  4. ceiling effects (pre-task score near the top).
The evaluator's pre-task labels are the reference, since they are what the outcome is scored
with. Reads shard analysis CSVs, block.json and assessment.json; writes <runs>/cases/.
"""

import collections
import csv
import json
import re
import statistics
import sys
from pathlib import Path

PAIRS = {f"heldout_0{i}" for i in range(1, 7)}
COACHED = ("full", "without_assessment", "without_background")
BEHAVIORS = ("B1", "B2", "B3", "B4")


def num(v):
    return float(v) if v not in ("", None) else None


def load(runs: Path):
    blocks = {}
    for results in sorted(runs.glob("shards/*/analysis/results.csv")):
        shard = results.parents[1]
        for row in csv.DictReader(results.open(encoding="utf-8")):
            if row["pair_id"] not in PAIRS:
                continue
            b = blocks.setdefault(row["block_id"], {
                "block_id": row["block_id"], "shard": shard.name, "pair": row["pair_id"],
                "group": row["reporting_group"], "profile": row["profile_id"], "pre": num(row["pre_percent"]),
                "post": {}, "coaching": {}, "target": {}, "pre_labels": {}, "post_labels": {}, "assessor": {},
                "targeted_error": {}})
            c = row["condition"]
            b["post"][c] = num(row["post_percent"])
            b["coaching"][c] = row["coaching_status"]
            b["targeted_error"][c] = row["targeted_error"]
        for row in csv.DictReader((results.parent / "behavior_scores.csv").open(encoding="utf-8")):
            b = blocks.get(row["block_id"])
            if not b:
                continue
            if row["phase"] == "pre":
                b["pre_labels"][row["behavior_id"]] = num(row["label"])
            else:
                b["post_labels"][row["condition"], row["behavior_id"]] = num(row["label"])
        for path in shard.glob("blocks/*/block.json"):
            block = json.loads(path.read_text(encoding="utf-8"))
            b = blocks.get(block["block_id"])
            if not b:
                continue
            for c in COACHED:
                d = block["branches"].get(c, {}).get("decision") or {}
                b["target"][c] = d.get("target_behavior") or "none"
            ap = path.parent / "assessment.json"
            if ap.exists():
                for a in json.loads(ap.read_text(encoding="utf-8"))["annotations"]:
                    b["assessor"][a["behavior"]] = a["label"]
    return list(blocks.values())


def delta(b, c="full"):
    a, n = b["post"].get(c), b["post"].get("no_coaching")
    return a - n if a is not None and n is not None else None


def mean(xs):
    xs = [x for x in xs if x is not None]
    return (round(statistics.fmean(xs), 1), len(xs)) if xs else (None, 0)


def fmt(m):
    return f"{m[0]:+.1f} (n={m[1]})" if m[0] is not None else f"– (n={m[1]})"


def target_gain(b, c):
    """Post label of the targeted behavior in branch c minus the same behavior under no coaching."""
    t = b["target"].get(c)
    if t in (None, "none"):
        return None
    x, y = b["post_labels"].get((c, t)), b["post_labels"].get(("no_coaching", t))
    return x - y if x is not None and y is not None else None


def post_turns(runs: Path, b, condition):
    """Learner turns of the post-task (after the second environment task assignment), lower-cased."""
    path = runs / "shards" / b["shard"] / "blocks" / b["block_id"] / "branches" / condition / "result.json"
    messages = json.loads(path.read_text(encoding="utf-8"))["final_state"]["messages"]
    starts = [i for i, m in enumerate(messages) if m["actor"] == "environment" and m["message_id"] == "m001"]
    return {m["message_id"]: m["content"].lower() for m in messages[starts[1]:] if m["actor"] == "learner"}


def main():
    runs = Path(sys.argv[1])
    blocks = load(runs)
    out = runs / "cases"
    out.mkdir(exist_ok=True)
    L = [f"# RQ2 case analysis (main run, {len(blocks)} primary-pair blocks)", "",
         "Descriptive comparison of blocks; deltas are post-task full − no coaching (pp) unless noted. "
         "The evaluator's pre-task labels are the reference.", ""]

    # 0. Success vs failure split.
    ds = [delta(b) for b in blocks]
    helped = [b for b in blocks if (delta(b) or 0) > 0]
    hurt = [b for b in blocks if delta(b) is not None and delta(b) < 0]
    flat = [b for b in blocks if delta(b) == 0]
    L += ["## 0. Helped, flat and hurt blocks (full vs no coaching)", "",
          "| Group | helped | flat | hurt | mean delta |", "|---|---|---|---|---|"]
    for g in ("expert", "intermediate", "novice", None):
        sel = [b for b in blocks if g is None or b["group"] == g]
        L.append(f"| {g or 'all'} | {sum(b in helped for b in sel)} | {sum(b in flat for b in sel)} | "
                 f"{sum(b in hurt for b in sel)} | {fmt(mean(delta(b) for b in sel))} |")

    # 1. Assessment errors behind coaching choices.
    L += ["", "## 1. Assessment errors behind the coach's choice (full)", "",
          "Assessor pre-task label vs evaluator pre-task label for the behavior the full coach targeted.", "",
          "| Target's evaluator pre label | blocks | assessor agreed | mean delta | mean target gain (label) |",
          "|---|---|---|---|---|"]
    agree = collections.Counter()
    for b in blocks:
        for x in BEHAVIORS:
            ev, asr = b["pre_labels"].get(x), b["assessor"].get(x)
            if ev is not None and asr is not None:
                agree[x, ev == asr] += 1
    for lab in (0.0, 1.0, 2.0):
        sel = [b for b in blocks if b["target"].get("full") not in (None, "none")
               and b["pre_labels"].get(b["target"]["full"]) == lab]
        ag = sum(b["assessor"].get(b["target"]["full"]) == lab for b in sel)
        L.append(f"| {int(lab)} | {len(sel)} | {ag} | {fmt(mean(delta(b) for b in sel))} | "
                 f"{fmt(mean(target_gain(b, 'full') for b in sel))} |")
    sel = [b for b in blocks if b["target"].get("full") not in (None, "none")
           and b["pre_labels"].get(b["target"]["full"]) is None]
    L.append(f"| N/A | {len(sel)} | – | {fmt(mean(delta(b) for b in sel))} | – |")
    L += ["", "Assessor–evaluator exact agreement on pre-task labels, all blocks: " + ", ".join(
        f"{x} {agree[x, True]}/{agree[x, True] + agree[x, False]}" for x in BEHAVIORS), ""]
    # Did the coach target the evaluator's weakest behavior?
    L += ["Did the full coach target a behavior the evaluator scored lowest in the pre-task?", "",
          "| Group | lowest | not lowest | none chosen | delta if lowest | delta if not |", "|---|---|---|---|---|---|"]
    for g in ("expert", "intermediate", "novice"):
        lo, notlo, none = [], [], 0
        for b in blocks:
            if b["group"] != g:
                continue
            t = b["target"].get("full")
            labs = [v for v in b["pre_labels"].values() if v is not None]
            if t in (None, "none"):
                none += 1
                continue
            (lo if labs and b["pre_labels"].get(t) == min(labs) else notlo).append(b)
        L.append(f"| {g} | {len(lo)} | {len(notlo)} | {none} | {fmt(mean(delta(b) for b in lo))} | "
                 f"{fmt(mean(delta(b) for b in notlo))} |")

    # 2. Mismatched support.
    L += ["", "## 2. Mismatched support", "",
          "| Condition | coached | declined | target already 2 (evaluator) | target gain (label) | "
          "delta, accepted | delta, declined |", "|---|---|---|---|---|---|---|"]
    for c in COACHED:
        sel = [b for b in blocks if b["target"].get(c) not in (None, "none")]
        dec = [b for b in sel if b["coaching"].get(c) == "declined"]
        acc = [b for b in sel if b["coaching"].get(c) == "complete"]
        mastered = sum(b["pre_labels"].get(b["target"][c]) == 2 for b in sel)
        L.append(f"| {c} | {len(sel)} | {len(dec)} | {mastered} | {fmt(mean(target_gain(b, c) for b in sel))} | "
                 f"{fmt(mean(delta(b, c) for b in acc))} | {fmt(mean(delta(b, c) for b in dec))} |")
    L += ["", "Where the full branch's gain lands (mean post label, full − no coaching, by behavior), by target:", "",
          "| Full target | n | B1 | B2 | B3 | B4 |", "|---|---|---|---|---|---|"]
    for t in ("B1", "B2", "B3", "B4", "none"):
        sel = [b for b in blocks if b["target"].get("full") == t]
        if not sel:
            continue
        cells = []
        for x in BEHAVIORS:
            vs = [b["post_labels"].get(("full", x)) - b["post_labels"].get(("no_coaching", x)) for b in sel
                  if b["post_labels"].get(("full", x)) is not None
                  and b["post_labels"].get(("no_coaching", x)) is not None]
            cells.append(f"{statistics.fmean(vs):+.2f}" if vs else "–")
        L.append(f"| {t} | {len(sel)} | " + " | ".join(cells) + " |")

    # 2b. Transfer of the practice into the real task (lexical, learner turns only).
    L += ["", "Transfer of the practice into the post-task, by full target and group (learner turns):", "",
          "- m002 names columns: the first request mentions columns (the B2 practice's wording).",
          "- m004 asks to check: the review turn asks for a check, calculation or the math.", "",
          "| Full target | group | n | m002 names columns (no coaching → full) | "
          "m004 asks to check (no coaching → full) |", "|---|---|---|---|---|"]
    check = re.compile(r"check|calculat|wrong|math|verify|how did")
    for t in ("B2", "B3"):
        for g in ("expert", "intermediate", "novice"):
            sel = [b for b in blocks if b["target"].get("full") == t and b["group"] == g]
            if not sel:
                continue
            counts = {}
            for c in ("no_coaching", "full"):
                turns = [post_turns(runs, b, c) for b in sel]
                counts[c] = (sum("column" in x.get("m002", "") for x in turns),
                             sum(bool(check.search(x.get("m004", ""))) for x in turns))
            L.append(f"| {t} | {g} | {len(sel)} | {counts['no_coaching'][0]} → {counts['full'][0]} | "
                     f"{counts['no_coaching'][1]} → {counts['full'][1]} |")

    # 3. Persistent misconceptions: targeted behavior still below 2 after accepted full coaching.
    L += ["", "## 3. Persistent gaps after coaching (full, practice accepted)", "",
          "Targeted behavior's post label under full coaching, for blocks where it was below 2 in the pre-task.", "",
          "| Profile | target | n | post 2 | post 1 | post 0 | N/A |", "|---|---|---|---|---|---|---|"]
    rows = collections.defaultdict(collections.Counter)
    for b in blocks:
        t = b["target"].get("full")
        if t in (None, "none") or b["coaching"].get("full") != "complete":
            continue
        if b["pre_labels"].get(t) is None or b["pre_labels"][t] >= 2:
            continue
        rows[b["profile"], t][b["post_labels"].get(("full", t))] += 1
    for (p, t), cnt in sorted(rows.items()):
        n = sum(cnt.values())
        if n >= 3:
            L.append(f"| {p} | {t} | {n} | {cnt[2.0]} | {cnt[1.0]} | {cnt[0.0]} | {cnt[None]} |")
    L += ["", "Final answer still wrong (targeted_error = 1), by profile:", "",
          "| Profile | no coaching | full |", "|---|---|---|"]
    for p in sorted({b["profile"] for b in blocks}):
        sel = [b for b in blocks if b["profile"] == p]
        f = lambda c: f"{sum(b['targeted_error'].get(c) == '1' for b in sel)}/{len(sel)}"
        L.append(f"| {p} | {f('no_coaching')} | {f('full')} |")

    # 4. Ceiling.
    L += ["", "## 4. Ceiling", "", "| Pre-task score | blocks | mean delta | headroom (100 − pre) |", "|---|---|---|---|"]
    for lo, hi in ((0, 50), (50, 75), (75, 100.1)):
        sel = [b for b in blocks if b["pre"] is not None and lo <= b["pre"] < hi]
        L.append(f"| {lo}–{min(hi, 100):.0f}{'' if hi > 100 else ' (excl.)'} | {len(sel)} | "
                 f"{fmt(mean(delta(b) for b in sel))} | {fmt(mean(100 - b['pre'] for b in sel))} |")

    (out / "cases.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    with (out / "case_table.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["block_id", "shard", "group", "profile", "pair", "pre", "delta_full", "delta_wo_assess",
                    "delta_wo_background", "target_full", "target_wo_assess", "target_wo_background",
                    "coaching_full"] + [f"pre_{x}" for x in BEHAVIORS] + [f"assessor_{x}" for x in BEHAVIORS])
        for b in sorted(blocks, key=lambda b: (b["group"], b["profile"], b["pair"], b["block_id"])):
            w.writerow([b["block_id"], b["shard"], b["group"], b["profile"], b["pair"], b["pre"], delta(b),
                        delta(b, "without_assessment"), delta(b, "without_background"),
                        b["target"].get("full"), b["target"].get("without_assessment"),
                        b["target"].get("without_background"), b["coaching"].get("full")]
                       + [b["pre_labels"].get(x) for x in BEHAVIORS] + [b["assessor"].get(x) for x in BEHAVIORS])
    print((out / "cases.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
