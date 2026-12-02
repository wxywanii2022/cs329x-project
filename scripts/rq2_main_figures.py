"""Draw the RQ2 main-experiment figures with matplotlib. No model calls.

    python3 scripts/rq2_main_figures.py [outputs/rq2-main]

Reads <runs>/pooled/analysis.json (the preregistered analysis) and the per-shard
analysis/results.csv files, and writes PNG (200 dpi) and PDF files to <runs>/figures/.
Only the primary task pairs (heldout_01-06) are used, matching the analysis.
"""

import collections
import csv
import json
import statistics
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RUNS = Path(sys.argv[1] if len(sys.argv) > 1 else "outputs/rq2-main")
OUT = RUNS / "figures"
PAIRS = {f"heldout_0{i}" for i in range(1, 7)}
GROUPS = ["expert", "intermediate", "novice"]
COLOR = {"expert": "#2a78d6", "intermediate": "#eb6834", "novice": "#1baf7a", "all": "#52514e"}
MARKER = {"expert": "o", "intermediate": "s", "novice": "D", "all": "o"}
CONDITIONS = ["no_coaching", "without_assessment", "without_background", "full"]
COND_LABEL = {"no_coaching": "No\ncoaching", "without_assessment": "Without\nassessment",
              "without_background": "Without\nbackground", "full": "Full\ncoach"}
CONTRASTS = [("full-no_coaching", "Full − no coaching"),
             ("without_assessment-no_coaching", "Without assessment − no coaching"),
             ("without_background-no_coaching", "Without background − no coaching"),
             ("full-without_assessment", "Full − without assessment"),
             ("full-without_background", "Full − without background")]
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": MUTED,
                     "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": "white"})

analysis = json.loads((RUNS / "pooled/analysis.json").read_text())
C, B = analysis["contrasts"], analysis["behaviors"]


def save(fig, name):
    OUT.mkdir(exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def zero_line(ax):
    ax.axvline(0, color=MUTED, lw=1, ls="--", zorder=1)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)


def point(ax, y, est, color, marker, label=None):
    lo, hi = est["ci95"]
    ax.plot([lo, hi], [y, y], color=color, lw=2, solid_capstyle="round", zorder=2)
    ax.plot(est["mean"], y, ls="none", marker=marker, ms=8, color=color, mec="white", mew=1.5, zorder=3, label=label)


# Figure 1: primary contrast by reporting group.
fig, ax = plt.subplots(figsize=(6.4, 3.0))
rows = GROUPS + ["all"]
for i, g in enumerate(rows):
    y = len(rows) - 1 - i - (0.4 if g == "all" else 0)
    est = C[f"{g}:full-no_coaching"]
    point(ax, y, est, COLOR[g], MARKER[g])
    lo, hi = est["ci95"]
    verdict = "descriptive" if g == "all" else ("effect" if lo > 0 else "no effect")
    ax.text(26.5, y, f"{est['mean']:+.1f} [{lo:.1f}, {hi:.1f}]  {verdict}", va="center", fontsize=9, color=INK)
ax.set_yticks([len(rows) - 1 - i - (0.4 if g == "all" else 0) for i, g in enumerate(rows)])
ax.set_yticklabels([f"{g.capitalize()} (n={C[f'{g}:full-no_coaching']['n']})" if g != "all"
                    else f"All groups (n={C['all:full-no_coaching']['n']})" for g in rows])
zero_line(ax)
ax.set_xlim(-6, 26)
ax.set_xlabel("Full coach − no coaching, post-task score (percentage points)")
ax.set_title("Coaching effect on the post-task score, held-out tasks", loc="left", fontsize=11, color=INK)
save(fig, "fig1_primary_effect")

# Figure 2: all paired contrasts, one row per contrast, groups offset.
fig, ax = plt.subplots(figsize=(7.2, 4.2))
offsets = {"expert": 0.22, "intermediate": 0, "novice": -0.22}
for i, (key, label) in enumerate(CONTRASTS):
    y = len(CONTRASTS) - 1 - i
    for g in GROUPS:
        point(ax, y + offsets[g], C[f"{g}:{key}"], COLOR[g], MARKER[g], label=g.capitalize() if i == 0 else None)
    if i == 2:
        ax.axhline(y - 0.5, color=GRID, lw=1)
ax.set_yticks(range(len(CONTRASTS)))
ax.set_yticklabels([label for _, label in CONTRASTS][::-1])
zero_line(ax)
ax.set_xlabel("Difference in post-task score (percentage points), 95% bootstrap interval")
ax.set_title("Which coach component matters: paired contrasts by group", loc="left", fontsize=11, color=INK)
ax.legend(frameon=False, loc="lower right", fontsize=9)
save(fig, "fig2_component_contrasts")

# Figure 3: mean pre and post score by condition and group (descriptive).
post = collections.defaultdict(list)
pre = collections.defaultdict(dict)
for path in sorted(RUNS.glob("shards/*/analysis/results.csv")):
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["pair_id"] not in PAIRS:
                continue
            if row["pre_percent"]:
                pre[row["reporting_group"]][row["block_id"]] = float(row["pre_percent"])
            if row["status"] == "complete" and row["post_percent"]:
                post[(row["reporting_group"], row["condition"])].append(float(row["post_percent"]))
fig, axes = plt.subplots(1, 3, figsize=(10.4, 3.8), sharey=True)
for ax, g in zip(axes, GROUPS):
    means = [statistics.mean(post[(g, c)]) for c in CONDITIONS]
    ax.bar(range(4), means, width=0.62, color=[GRID, GRID, GRID, COLOR[g]], edgecolor="white", zorder=2)
    for x, (c, m) in enumerate(zip(CONDITIONS, means)):
        ax.text(x, m + 1.5, f"{m:.0f}", ha="center", fontsize=9, color=INK)
    base = statistics.mean(pre[g].values())
    ax.axhline(base, color=MUTED, ls="--", lw=1, zorder=3)
    ax.text(-0.45, base + 1.5, f"pre {base:.0f}", ha="left", fontsize=8, color=MUTED)
    ax.set_xticks(range(4))
    ax.set_xticklabels([COND_LABEL[c] for c in CONDITIONS], fontsize=8)
    ax.set_title(f"{g.capitalize()}", fontsize=10, color=INK)
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    ax.set_ylim(0, 100)
axes[0].set_ylabel("Mean post-task score (%)")
fig.suptitle("Post-task score by condition (descriptive means; dashed line = mean pre-task score)",
             x=0.01, ha="left", fontsize=11, color=INK)
fig.tight_layout()
save(fig, "fig3_scores_by_condition")

# Figure 4: per-behavior label difference, full − no coaching.
names = {"B1": "B1 deliverable requirements", "B2": "B2 evidence requirements",
         "B3": "B3 select a claim to check", "B4": "B4 correct a found problem"}
fig, axes = plt.subplots(1, 4, figsize=(10.4, 2.9), sharey=True, sharex=True)
for ax, b in zip(axes, ["B1", "B2", "B3", "B4"]):
    for j, g in enumerate(GROUPS + ["all"]):
        y = 3 - j - (0.4 if g == "all" else 0)
        point(ax, y, B[f"{g}:{b}"], COLOR[g], MARKER[g])
    zero_line(ax)
    ax.set_title(names[b], fontsize=9, color=INK)
axes[0].set_yticks([3, 2, 1, -0.4])
axes[0].set_yticklabels(["Expert", "Intermediate", "Novice", "All groups"])
fig.supxlabel("Full − no coaching, post-task label (0–2 scale), 95% bootstrap interval", fontsize=9)
fig.suptitle("Coaching effect by behavior", x=0.01, ha="left", fontsize=11, color=INK)
fig.tight_layout()
save(fig, "fig4_behavior_effects")

# Figure 5: coaching status in the coached conditions, and failed or unscored branches.
status_order = [("complete", "Coaching given"), ("none", "Coach chose no coaching"), ("declined", "Learner declined")]
shades = {"complete": "#2a78d6", "none": "#b9b8b2", "declined": "#e34948"}
fig, (ax, ax2) = plt.subplots(1, 2, figsize=(9.6, 3.0), gridspec_kw={"width_ratios": [3, 2]})
left = [0] * 3
for key, label in status_order:
    vals = [analysis["coaching"][g].get(key, 0) for g in GROUPS]
    ax.barh(range(3), vals, left=left, color=shades[key], edgecolor="white", linewidth=2, label=label, height=0.6)
    for i, v in enumerate(vals):
        if v >= 10:
            ax.text(left[i] + v / 2, i, str(v), ha="center", va="center", fontsize=9,
                    color="white" if key != "none" else INK)
    left = [a + b for a, b in zip(left, vals)]
ax.set_yticks(range(3))
ax.set_yticklabels([g.capitalize() for g in GROUPS])
ax.invert_yaxis()
ax.set_xlabel("Coached branches (3 coached conditions × 48 blocks per group)")
ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper left", bbox_to_anchor=(0, -0.28))
ax.set_title("What the coach did", loc="left", fontsize=11, color=INK)
fails = [sum(analysis["failures"][g].values()) for g in GROUPS]
ax2.barh(range(3), fails, color=[COLOR[g] for g in GROUPS], height=0.6, edgecolor="white")
for i, v in enumerate(fails):
    ax2.text(v + 0.2, i, str(v), va="center", fontsize=9, color=INK)
ax2.set_yticks(range(3))
ax2.set_yticklabels([g.capitalize() for g in GROUPS])
ax2.invert_yaxis()
ax2.set_xlim(0, max(fails) + 2)
ax2.set_xlabel("Failed or unscored branches (of 192 per group)")
ax2.set_title("Missing data", loc="left", fontsize=11, color=INK)
fig.tight_layout()
save(fig, "fig5_coaching_and_missing")

print("wrote", sorted(p.name for p in OUT.glob("*.png")))
