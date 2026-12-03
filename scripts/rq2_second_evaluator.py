"""Preregistered second-evaluator audit of the RQ2 main run (Phi-4-reasoning-plus).

    prepare  python3 scripts/rq2_second_evaluator.py prepare outputs/rq2-main --output DIR
    run      python3 scripts/rq2_second_evaluator.py run DIR [--workers 48]   (needs TUTOR_EVALUATOR_LOCAL_URL)
    compare  python3 scripts/rq2_second_evaluator.py compare DIR

Sample (fixed before any rescoring): one block drawn at random from each primary-pair shard
(seed "rq2-second-evaluator:329"), i.e. 36 of 144 blocks, stratified by profile, reporting group and
task pair. Every record of a drawn block (the pre-task and the four post-tasks) is rescored on B1-B4, so
the primary contrast can be recomputed within blocks. Block selection never looks at scores or outcomes.

prepare takes each decision point's original evaluator request from the shard journal (frozen v3 prompt,
payload, seed) and checks the payload against the blinded record. A call the runner never attempted is
rebuilt from a sibling request of the same record, as in scripts/rq2_evaluator_rescore.py. Only the model
field changes (model id, temperature); the output cap is set at run time to the server context minus the
prompt token count. The server's chat template is replaced so the system prompt is not dropped (see the
config's server note).

run sends each request once (transport errors retried up to 3 times; never for content), appends raw
outputs and failures to calls.jsonl, and skips items with a terminal outcome on a rerun.

compare reports label agreement with the original evaluator (exact agreement, Cohen's kappa overall and by
behavior, false-missed rate with the original as reference), and the primary contrast full - no_coaching
per reporting group under both evaluators on the same blocks (pair-then-block bootstrap, 10,000 resamples,
seed 329), flagging any change of sign.
"""

import argparse
import collections
import concurrent.futures
import copy
import csv
import hashlib
import json
import os
import random
import sys
import threading
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from adaptive_tutor.adapters.command import CommandAdapter, TransportError  # noqa: E402
from adaptive_tutor.evaluation import evaluator_payload, percentage  # noqa: E402
from adaptive_tutor.rq1.core import validate_annotation  # noqa: E402
from adaptive_tutor.rq1.metrics import metrics  # noqa: E402
from adaptive_tutor.schema import BEHAVIORS, ModelSpec, ValidationError, require  # noqa: E402
from adaptive_tutor.storage import canonical, digest, read_json  # noqa: E402
from rq2_evaluator_rescore import evaluator_requests, rebuild  # noqa: E402
from rq2_pooled_analysis import estimate  # noqa: E402

CONFIG = ROOT / "configs/rq2-main/second-evaluator.phi4.json"
CONTRACT = "decision-point-v2"
CONDITIONS = ("no_coaching", "without_assessment", "without_background", "full")
GROUPS = ("expert", "intermediate", "novice")
MIN_OUTPUT_TOKENS = 4096


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rel(path):
    path = Path(path).resolve()
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def load_jsonl(path):
    return [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def label_text(label):
    return "N/A" if label is None else str(label)


def original_labels(shard, blind):
    """behavior -> label text from the runner's score file, or {} if the record was not fully scored."""
    path = shard / "scores" / f"{blind}.json"
    if not path.exists():
        return {}
    score = read_json(path)
    if score.get("status") != "complete":
        return {}
    return {x["behavior_id"]: label_text(x["label"]) for x in score["items"]}


def prepare(runs, output):
    require(not output.exists(), "Output already exists; refusing to overwrite")
    config = read_json(CONFIG)
    spec = config["evaluator"]
    ModelSpec.parse(spec)
    pairs = set(config["sample"]["pairs"])
    shards = sorted(p for p in (runs / "shards").iterdir() if p.name.split(".", 1)[1] in pairs)
    require(len(shards) == 36, f"Expected 36 primary-pair shards, found {len(shards)}")
    rows, blocks, sources, prompts = [], [], {}, {}
    for shard in shards:
        manifest = read_json(shard / "manifest.json")
        candidates = sorted(manifest["blocks"], key=lambda b: b["block_id"])
        rng = random.Random(f"{config['sample']['seed']}:{shard.name}")
        block = rng.choice(candidates)
        records = [("pre", None, block["pre_packet"])]
        records += [("post", c, block["branches"][c].get("packet")) for c in CONDITIONS]
        blocks.append({"shard": shard.name, "block_id": block["block_id"], "profile_id": block["profile_id"],
                       "reporting_group": block["reporting_group"], "pair_id": block["pair_id"],
                       "pre_record": block["pre_packet"],
                       "post_records": {c: block["branches"][c].get("packet") for c in CONDITIONS},
                       "branch_status": {c: block["branches"][c]["status"] for c in CONDITIONS}})
        requests = evaluator_requests(shard / "events.jsonl")
        run_seed = read_json(shard / "config.json")["seed"]
        sources[rel(shard / "events.jsonl")] = sha(shard / "events.jsonl")
        sources[rel(shard / "manifest.json")] = sha(shard / "manifest.json")
        for phase, condition, blind in records:
            if blind is None:
                continue  # failed branch: no record exists to score
            record = read_json(shard / "blinded" / f"{blind}.json")
            originals = original_labels(shard, blind)
            for behavior in BEHAVIORS:
                call_id = f"score/{blind}/{behavior}"
                payload = evaluator_payload(record, behavior)
                if call_id in requests:
                    original, origin = requests[call_id], "journal"
                    require(original["payload"] == payload, f"Journal payload differs from the blinded record: {call_id}")
                else:
                    siblings = [requests[f"score/{blind}/{b}"] for b in BEHAVIORS if f"score/{blind}/{b}" in requests]
                    require(siblings, f"No request for any behavior of {blind}")
                    original, origin = rebuild(siblings[0], payload, call_id, run_seed), "rebuilt_unattempted"
                    # rebuild keeps the sibling's system prompt; the v3 prompt differs by behavior
                    same = [r for r in requests.values() if r["payload"]["behavior"] == behavior]
                    require(same, f"No {behavior} request in {shard.name} to take the prompt from")
                    original["system_prompt"], original["prompt_version"] = same[0]["system_prompt"], same[0]["prompt_version"]
                require(original["sample_seed"] == int(digest([run_seed, call_id])[:8], 16), "Seed formula mismatch")
                prompts.setdefault(behavior, set()).add((original["prompt_version"], hashlib.sha256(original["system_prompt"].encode()).hexdigest()))
                new = copy.deepcopy(original)
                new["model"] = {"model_id": spec["model_id"], "supports_seed": spec["supports_seed"],
                                "temperature": spec["temperature"]}
                rows.append({"item_id": f"{shard.name}/{blind}/{behavior}", "shard": shard.name,
                             "block_id": block["block_id"], "reporting_group": block["reporting_group"],
                             "pair_id": block["pair_id"], "phase": phase, "condition": condition or "",
                             "blind_record_id": blind, "behavior": behavior, "call_id": call_id, "origin": origin,
                             "original_label": originals.get(behavior, ""),
                             "original_request_hash": digest(original), "request": new})
    require(all(len(v) == 1 for v in prompts.values()), "Evaluator prompts differ across shards")
    for path in (CONFIG, ROOT / config["server"]["chat_template"], Path(__file__),
                 ROOT / "scripts/rq2_evaluator_rescore.py", ROOT / "scripts/rq2_pooled_analysis.py",
                 ROOT / "src/adaptive_tutor/adapters/local_chat.py", ROOT / "src/adaptive_tutor/rq1/core.py"):
        sources[rel(path)] = sha(path)
    output.mkdir(parents=True)
    with (output / "requests.jsonl").open("w", encoding="utf-8") as handle:
        for r in rows:
            handle.write(json.dumps(r, sort_keys=True) + "\n")
    manifest = {"status": "prepared", "model": spec, "server": config["server"], "sample": config["sample"],
                "blocks": blocks, "items": len(rows),
                "records": len({r["blind_record_id"] for r in rows}),
                "counts": {"origin": dict(collections.Counter(r["origin"] for r in rows)),
                           "group": dict(collections.Counter(b["reporting_group"] for b in blocks)),
                           "pair": dict(collections.Counter(b["pair_id"] for b in blocks))},
                "prompts": {b: sorted(v)[0] for b, v in prompts.items()},
                "request_hashes": {r["item_id"]: digest(r["request"]) for r in rows},
                "source_sha256": sources}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def token_counts(output, rows):
    """Server-side prompt token counts with the served chat template; cached in preflight.json."""
    path = output / "preflight.json"
    if path.exists():
        return read_json(path)
    url = os.environ["TUTOR_EVALUATOR_LOCAL_URL"].replace("/v1/chat/completions", "/tokenize")
    counts = {}
    for r in rows:
        req = r["request"]
        body = {"model": req["model"]["model_id"], "add_generation_prompt": True,
                "messages": [{"role": "system", "content": req["system_prompt"]},
                             {"role": "user", "content": canonical(req["payload"])}]}
        http = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(http, timeout=120) as response:
            counts[r["item_id"]] = json.load(response)["count"]
    context = read_json(CONFIG)["server"]["max_model_len"]
    report = {"server_context_tokens": context, "max_prompt_tokens": max(counts.values()),
              "min_output_cap": context - max(counts.values()), "prompt_tokens": counts}
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def run(output, workers):
    manifest = read_json(output / "manifest.json")
    rows = load_jsonl(output / "requests.jsonl")
    require(all(digest(r["request"]) == manifest["request_hashes"][r["item_id"]] for r in rows),
            "requests.jsonl differs from the manifest")
    spec = ModelSpec.parse(read_json(CONFIG)["evaluator"])
    require(spec.model_id == manifest["model"]["model_id"], "Config model differs from the manifest")
    check = token_counts(output, rows)
    require(check["min_output_cap"] >= MIN_OUTPUT_TOKENS, "A prompt leaves too little room for output; not truncating")
    calls_path = output / "calls.jsonl"
    done = {c["item_id"] for c in load_jsonl(calls_path) if c["kind"] in {"result", "failure"}}
    adapter, lock = CommandAdapter(), threading.Lock()

    def log(entry):
        with lock, calls_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, sort_keys=True) + "\n")

    def one(r):
        request = copy.deepcopy(r["request"])
        cap = check["server_context_tokens"] - check["prompt_tokens"][r["item_id"]]
        request["limits"]["max_output_tokens"] = cap
        base = {"item_id": r["item_id"], "behavior": r["behavior"], "request_hash": digest(r["request"]),
                "max_output_tokens": cap}
        for attempt in range(1, 4):
            log(base | {"kind": "attempt", "attempt": attempt})
            try:
                response = adapter.generate(request, spec)
                break
            except TransportError as exc:
                log(base | {"kind": "transport_error", "attempt": attempt, "error": str(exc)})
                if attempt == 3:
                    log(base | {"kind": "failure", "stage": "transport", "error": str(exc)})
                    return "failure"
            except ValidationError as exc:
                log(base | {"kind": "failure", "stage": "adapter", "error": str(exc)})
                return "failure"
        try:
            annotation = validate_annotation(response["output"], request["payload"], CONTRACT)
        except ValidationError as exc:
            log(base | {"kind": "failure", "stage": "validation", "error": str(exc), "response": response})
            return "failure"
        log(base | {"kind": "result", "annotation": annotation, "response": response})
        return "result"

    # Interleave behaviors and shards so early results cover every stratum.
    todo = sorted((r for r in rows if r["item_id"] not in done), key=lambda r: (r["behavior"], r["call_id"]))
    todo = [r for k in range(4) for r in todo[k::4]]
    print(f"{len(rows)} items; {len(done)} terminal; {len(todo)} to send; max prompt tokens "
          f"{check['max_prompt_tokens']} (output cap >= {check['min_output_cap']})", flush=True)
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        counts = collections.Counter(pool.map(one, todo))
    print(dict(counts), flush=True)


def kappa_table(pairs):
    out = {"overall": metrics([p[1] for p in pairs], [p[2] for p in pairs])}
    for b in BEHAVIORS:
        group = [p for p in pairs if p[0] == b]
        out[b] = metrics([p[1] for p in group], [p[2] for p in group])
    return out


def compare(output, resamples=10000, seed=329):
    manifest = read_json(output / "manifest.json")
    rows = load_jsonl(output / "requests.jsonl")
    terminal = {}
    for c in load_jsonl(output / "calls.jsonl"):
        if c["kind"] in {"result", "failure"}:
            require(c["item_id"] not in terminal, "Duplicate terminal outcome")
            terminal[c["item_id"]] = c
    items = []
    for r in rows:
        c = terminal.get(r["item_id"])
        status = "complete" if c and c["kind"] == "result" else ("failed" if c else "not_run")
        items.append({k: r[k] for k in ("item_id", "shard", "block_id", "reporting_group", "pair_id", "phase",
                                        "condition", "blind_record_id", "behavior", "origin", "original_label")}
                     | {"second_status": status,
                        "second_label": label_text(c["annotation"]["label"]) if status == "complete" else "",
                        "failure": f"{c['stage']}: {c['error']}"[:300] if status == "failed" else ""})

    # Label agreement on decision points both evaluators scored (original evaluator as reference).
    both = [i for i in items if i["original_label"] and i["second_status"] == "complete"]
    agreement = kappa_table([(i["behavior"], i["original_label"], i["second_label"]) for i in both])
    by_phase = {p: kappa_table([(i["behavior"], i["original_label"], i["second_label"]) for i in both if i["phase"] == p])
                for p in ("pre", "post")}
    confusion = collections.Counter((i["behavior"], i["original_label"], i["second_label"]) for i in both)

    # Record percentages: a record counts only when all four behaviors are scored (as in the runner).
    record_labels = collections.defaultdict(dict)
    for i in items:
        record_labels[i["blind_record_id"]].setdefault("original", {})[i["behavior"]] = i["original_label"]
        if i["second_status"] == "complete":
            record_labels[i["blind_record_id"]].setdefault("second", {})[i["behavior"]] = i["second_label"]

    def pct(blind, which):
        labels = record_labels.get(blind, {}).get(which, {})
        if blind is None or set(labels) != set(BEHAVIORS) or "" in labels.values():
            return None
        return percentage([{"label": None if v == "N/A" else int(v)} for v in labels.values()])

    blocks = []
    for b in manifest["blocks"]:
        entry = {"pair": b["pair_id"], "group": b["reporting_group"], "block_id": b["block_id"]}
        for which in ("original", "second"):
            entry[which] = {c: pct(b["post_records"][c], which) for c in CONDITIONS} | {"pre": pct(b["pre_record"], which)}
        blocks.append(entry)

    def effect(block, which):
        full, none = block[which]["full"], block[which]["no_coaching"]
        return full - none if full is not None and none is not None else None

    contrasts = {}
    for g in ("all",) + GROUPS:
        subset = [b for b in blocks if g == "all" or b["group"] == g]
        common = [b for b in subset if effect(b, "original") is not None and effect(b, "second") is not None]
        res = {which: estimate(common, lambda x, w=which: effect(x, w), resamples, seed) for which in ("original", "second")}
        res["second_all_scored"] = estimate(subset, lambda x: effect(x, "second"), resamples, seed)
        o, s = res["original"]["mean"], res["second"]["mean"]
        # A zero mean has no sign: report it rather than counting it as a change.
        res["sign_changed"] = (None if o is None or s is None else "zero" if o == 0 or s == 0
                               else (o > 0) != (s > 0))
        same_sign = sum((effect(b, "original") > 0) == (effect(b, "second") > 0) for b in common
                        if effect(b, "original") != 0 and effect(b, "second") != 0)
        res["blocks_same_direction"] = f"{same_sign}/{sum(effect(b, 'original') != 0 and effect(b, 'second') != 0 for b in common)}"
        contrasts[g] = res

    pooled = ROOT / "outputs/rq2-main/pooled/analysis.json"
    main_run = read_json(pooled)["contrasts"] if pooled.exists() else {}
    for g in contrasts:
        contrasts[g]["main_run_144_blocks"] = main_run.get(f"{g}:full-no_coaching")

    failures = [i for i in items if i["second_status"] == "failed"]
    stages = collections.Counter(i["failure"].split(":")[0] for i in failures)
    report = {"items": len(items), "records": manifest["records"], "blocks": len(manifest["blocks"]),
              "coverage": {"second_complete": sum(i["second_status"] == "complete" for i in items),
                           "second_failed": len(failures), "not_run": sum(i["second_status"] == "not_run" for i in items),
                           "original_complete": sum(bool(i["original_label"]) for i in items), "both": len(both)},
              "failure_stages": dict(stages), "agreement": agreement, "agreement_by_phase": by_phase,
              "confusion": {f"{b}:{o}->{s}": n for (b, o, s), n in sorted(confusion.items())},
              "primary_contrast": contrasts, "blocks_detail": blocks}
    (output / "comparison.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with (output / "items.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(items[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(items)

    def f(x, d=3):
        return "n/a" if x is None else f"{x:.{d}f}"

    def krow(name, s):
        o = s["overall"]
        exact = "n/a" if o["n"] == 0 else f"{round(o['raw_agreement'] * o['n'])}/{o['n']} ({100 * o['raw_agreement']:.0f}%)"
        fm = "n/a" if o["false_missed_rate"] is None else f"{o['false_missed_count']}/{o['non_missed_reference_count']}"
        return f"| {name} | {exact} | {f(o['cohen_kappa'])} | " + " | ".join(f(s[b]["cohen_kappa"]) for b in BEHAVIORS) + f" | {fm} |"

    def ci(e):
        return "n/a" if e["mean"] is None else f"{e['mean']:+.2f} {e['ci95'] or ''} (n={e['n']})"

    cov = report["coverage"]
    lines = ["# RQ2 second-evaluator audit (Phi-4-reasoning-plus)", "",
             f"Sample: {len(manifest['blocks'])} of 144 primary-pair blocks (one per shard, drawn before rescoring), "
             f"{manifest['records']} records, {len(items)} decision points. Same requests as the main run (frozen v3 "
             "prompt, payload, seed); only the model, sampling (temperature 0.8, top-p 0.95, top-k 50) and output cap "
             "differ. The server template appends the evaluator prompt to Phi-4's reasoning-format system text.", "",
             f"Coverage: Phi-4 scored {cov['second_complete']}/{len(items)} (failed {cov['second_failed']}, "
             f"not run {cov['not_run']}); original scored {cov['original_complete']}; both {cov['both']}. "
             f"Failure stages: {dict(stages) or 'none'}.", "",
             "## Label agreement (original evaluator as reference)", "",
             "| Scope | exact | κ overall | κ B1 | κ B2 | κ B3 | κ B4 | false-missed |", "|---|---|---|---|---|---|---|---|",
             krow("all", agreement), krow("pre-task", by_phase["pre"]), krow("post-task", by_phase["post"]), "",
             "False-missed: Phi-4 gave 0 where the original gave 1, 2 or N/A.", "",
             "## Primary contrast, full − no coaching (pp), same blocks under both evaluators", "",
             "| Group | original evaluator | Phi-4 | sign changed | blocks in same direction | Phi-4, all scored blocks | main run, all blocks (original) |",
             "|---|---|---|---|---|---|---|"]
    for g, r in contrasts.items():
        lines.append(f"| {g} | {ci(r['original'])} | {ci(r['second'])} | {r['sign_changed']} | "
                     f"{r['blocks_same_direction']} | {ci(r['second_all_scored'])} | "
                     f"{ci(r['main_run_144_blocks']) if r.get('main_run_144_blocks') else 'n/a'} |")
    lines += ["", f"Pair-then-block percentile bootstrap, {resamples} resamples, seed {seed}. With 6 blocks per group "
              "cell the intervals are wide; the preregistered question is whether the sign of the primary contrast changes "
              "between evaluators on the same blocks. The sample was fixed before rescoring; its original-evaluator "
              "estimate can differ from the main run's because it is a quarter of the blocks.", ""]
    changed = [k for k, v in manifest["source_sha256"].items() if (ROOT / k).exists() and sha(ROOT / k) != v]
    lines += ["## Provenance", "",
              "Files whose SHA-256 differs from the manifest written at prepare time: "
              + (", ".join(f"`{k}`" for k in changed) or "none") + ". The server template gained the `<think>` "
              "generation prefill after attempt 1 (see the config's server note); requests were not changed "
              "(run checks every request hash against the manifest).", ""]
    if failures:
        lines += ["## Phi-4 failures", ""] + [f"- {i['item_id']}: {i['failure']}" for i in failures[:60]] + [""]
    (output / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("runs", type=Path)
    p.add_argument("--output", type=Path, required=True)
    r = sub.add_parser("run")
    r.add_argument("output", type=Path)
    r.add_argument("--workers", type=int, default=48)
    c = sub.add_parser("compare")
    c.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.command == "prepare":
        m = prepare(args.runs, args.output)
        print(f"prepared {m['items']} decision points, {m['records']} records, {len(m['blocks'])} blocks "
              f"{m['counts']} -> {args.output}")
    elif args.command == "run":
        run(args.output, args.workers)
    else:
        compare(args.output)


if __name__ == "__main__":
    main()
