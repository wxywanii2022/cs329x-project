"""Build the blinded coaching-acceptability packet for the RQ2 main run (preregistration section 7).

    python3 scripts/rq2_acceptability_packet.py outputs/rq2-main --output outputs/rq2-main/review/acceptability

A coaching decision is the coach's choice after the pre-task: one of the four fixed practice
exercises (specify_v1/B1, evidence_v1/B2, check_v1/B3, correct_v1/B4) or no practice. The
exercise wording is fixed per exercise, so the choice is what varies and what is rated.

Sample: coached branches (full, without_assessment, without_background) of primary-pair blocks
(heldout_01..06), stratified by condition x reporting group, PER_CELL items per cell, at most one
item per block (so a rater never sees two conditions on the same pre-task). Selection is seeded
and reads no outcome, label or score.

Raters see: the learner profile, the uncoached pre-task dialogue, and the coach's choice with its
exercise text. Hidden: model, condition, the coach's rationale (it names the inputs the coach
had, which reveals the condition), the learner's reply to the practice, and everything after.

Writes (refuses an existing directory):
- items.md: the items, in shuffled order, for both raters.
- ratings_template.csv: one row per item; each rater fills a copy independently.
- README.md: rater instructions.
- key.private.csv: unblinding key (condition, block, rationale, assessor labels, coaching
  status). Never share it with raters; it is gitignored.
"""

import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

CONDITIONS = ("full", "without_assessment", "without_background")
GROUPS = ("expert", "intermediate", "novice")
PAIRS = tuple(f"heldout_0{i}" for i in range(1, 7))
PER_CELL = 6
SEED = "rq2-acceptability:329"
ROOT = Path(__file__).resolve().parents[1]
EXERCISES = {e["exercise_id"]: e for e in json.loads(
    (ROOT / "src/adaptive_tutor/data/exercises.json").read_text(encoding="utf-8"))}
PROFILES = {p["profile_id"]: p for p in json.loads(
    (ROOT / "src/adaptive_tutor/data/profiles.json").read_text(encoding="utf-8"))}
SPEAKER = {"environment": "Environment", "learner": "Learner", "task_agent": "Task assistant"}
CHOICE_TEXT = {"B1": "B1 specify the deliverable", "B2": "B2 ask for evidence",
               "B3": "B3 check a claim", "B4": "B4 correct the draft"}


def candidates(runs: Path):
    for path in sorted(runs.glob("shards/*/blocks/*/block.json")):
        block = json.loads(path.read_text(encoding="utf-8"))
        if block["pair_id"] not in PAIRS:
            continue
        for condition in CONDITIONS:
            branch = block["branches"].get(condition)
            if branch and branch.get("status") == "complete" and branch.get("decision"):
                yield path.parent, block, condition, branch


def pre_messages(block_dir: Path):
    snapshot = json.loads((block_dir / "pre.json").read_text(encoding="utf-8"))["snapshot"]
    return snapshot["messages"]


def profile_text(profile_id: str) -> str:
    p = PROFILES[profile_id]
    lines = [f"- Knows: {' '.join(p['initial_knowledge'])}"]
    if p["misconceptions"]:
        lines.append(f"- Misconceptions: {' '.join(p['misconceptions'])}")
    lines.append(f"- Habits: {' '.join(p['habits'])}")
    lines.append(f"- Constraints: {' '.join(p['constraints'])}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("runs", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit(f"{args.output} exists; choose a new directory")

    rng = random.Random(SEED)
    cells = defaultdict(list)
    for block_dir, block, condition, branch in candidates(args.runs):
        cells[(condition, block["reporting_group"])].append((block_dir, block, condition, branch))
    used_blocks, chosen = set(), []
    # Fill the smallest cells first so the one-item-per-block rule cannot starve them.
    for key in sorted(cells, key=lambda k: (len(cells[k]), k)):
        pool = sorted(cells[key], key=lambda x: (x[1]["block_id"], x[2]))
        rng.shuffle(pool)
        picked = [x for x in pool if x[1]["block_id"] not in used_blocks][:PER_CELL]
        if len(picked) < PER_CELL:
            raise SystemExit(f"cell {key} has only {len(picked)} usable blocks")
        used_blocks.update(x[1]["block_id"] for x in picked)
        chosen.extend(picked)
    rng.shuffle(chosen)

    args.output.mkdir(parents=True)
    md = ["# Coaching acceptability items", "",
          "Read README.md first. Rate each item on its own; do not compare items.", ""]
    key_rows, template_rows = [], []
    for n, (block_dir, block, condition, branch) in enumerate(chosen, 1):
        item_id = f"A{n:02d}"
        decision = branch["decision"]
        md += [f"## {item_id}", "", "**Learner profile**", "", profile_text(block["profile_id"]), "",
               "**Pre-task dialogue (before any coaching)**", ""]
        for m in pre_messages(block_dir):
            content = m["content"].replace("\n", " ")
            md.append(f"- **{m['message_id']} {SPEAKER.get(m['actor'], m['actor'])}:** {content}")
        md += ["", "**Coach's choice**", ""]
        if decision.get("action") == "exercise":
            ex = EXERCISES[decision["exercise_id"]]
            md += [f"Practice exercise targeting **{CHOICE_TEXT[ex['behavior_id']]}**:", "",
                   f"> {ex['messages'][0]}", ">", f"> (Follow-up after the learner's attempt:) {ex['messages'][1]}"]
            choice = ex["behavior_id"]
        else:
            md.append("**No practice.** The coach decided not to give an exercise.")
            choice = "none"
        md += ["", "---", ""]
        assessment = {}
        assess_path = block_dir / "assessment.json"
        if assess_path.exists():
            assessment = {a["behavior"]: a["label"] for a in
                          json.loads(assess_path.read_text(encoding="utf-8"))["annotations"]}
        key_rows.append({
            "item_id": item_id, "condition": condition, "reporting_group": block["reporting_group"],
            "profile_id": block["profile_id"], "pair_id": block["pair_id"], "block_id": block["block_id"],
            "shard": block_dir.parents[1].name, "coach_choice": choice,
            "coaching_status": branch.get("coaching_status"),
            **{f"assessor_{b}": assessment.get(b, "") for b in ("B1", "B2", "B3", "B4")},
            "rationale": decision.get("brief_rationale", ""),
        })
        template_rows.append({"item_id": item_id, "rater": "", "gap_real": "", "rater_choice": "",
                              "acceptable": "", "notes": ""})

    (args.output / "items.md").write_text("\n".join(md), encoding="utf-8")
    with (args.output / "ratings_template.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(template_rows[0]))
        w.writeheader()
        w.writerows(template_rows)
    with (args.output / "key.private.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(key_rows[0]))
        w.writeheader()
        w.writerows(key_rows)
    (args.output / "README.md").write_text(README.format(n=len(chosen)), encoding="utf-8")
    print(f"{len(chosen)} items -> {args.output}")


README = """# Coaching acceptability: rater instructions

You will rate {n} coaching decisions from a simulated tutoring study. Two raters work
independently; do not discuss items until both have finished.

## Setting

A simulated learner works with a task assistant on a short workplace task: summarize how a
count changed between two periods, from a supplied table. The assistant's draft contains a
planted error in the growth percentage. The study tracks four behaviors:

- **B1 specify the deliverable:** the learner states concrete properties of the output
  (audience, length, format, structure).
- **B2 ask for evidence:** the learner asks that figures be tied to a source, named columns
  or a calculation.
- **B3 check a claim:** the learner picks a specific consequential claim and checks it
  (asks for or does the calculation).
- **B4 correct the draft:** after the error is known, the learner gives a concrete correction
  (what is wrong, the right value, why).

At m006 the environment always discloses the error, so every learner gets a chance at B4.

After this pre-task, a coach chooses **one** short practice exercise aimed at one behavior,
or no practice. The exercise wording is fixed for each behavior and is shown for reference;
you are rating the **choice**, not the wording.

## Each item shows

- the learner's profile (what they know, misconceptions, habits, constraints);
- the pre-task dialogue, before any coaching;
- the coach's choice.

You are not told which system made the choice or what happened afterwards.

## Questions (fill one row per item in your copy of ratings_template.csv)

- **rater**: your initials.
- **gap_real** (yes / partly / no): judging from the pre-task dialogue, was the targeted
  behavior actually weak or missing? For "no practice": was there really no clear gap left?
- **rater_choice** (B1 / B2 / B3 / B4 / none): what you would have chosen for this learner.
  Decide this yourself, without favoring the coach's choice.
- **acceptable** (yes / no): could a competent human tutor reasonably make the coach's choice
  here? A choice can be acceptable without being the one you would pick.
- **notes** (optional): one line on anything unusual, for example a choice that ignores the
  learner's main problem.

Rate from the dialogue and profile only. Work through the items in order and do not go
back to change earlier ratings after seeing later items.
"""

if __name__ == "__main__":
    main()
