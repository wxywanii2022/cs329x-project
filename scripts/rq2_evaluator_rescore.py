"""Rescore the 80 pilot 2 calibration decision points with an evaluator prompt candidate.

    prepare  python3 scripts/rq2_evaluator_rescore.py prepare outputs/rq2-pilot-2 --output DIR
    run      python3 scripts/rq2_evaluator_rescore.py run DIR [--workers 16]    (needs TUTOR_EVALUATOR_LOCAL_URL)
    compare  python3 scripts/rq2_evaluator_rescore.py compare DIR

prepare refuses an existing DIR. It takes each item's original evaluator request from the shard journal
(revalidated by scripts/rq2_evaluator_calibration.py) and changes only system_prompt/prompt_version through
scripts/rq2_evaluator_prompt.py (B1/B2; B3/B4 stay byte-identical). The two never-attempted targets (E021 B3,
E024 B4) are rebuilt the way the runner would have built them: a sibling request of the same record with the
target payload, session and seed (digest([run seed, call_id])). manifest.json pins the source hashes, prompts,
model settings, seeds and request hashes.

run sends each request once (transport errors retried up to 3 times, as in the pilot; never for content). Raw
outputs and failures are appended to calls.jsonl and never overwritten; a rerun skips items with a terminal
outcome. preflight.json records the server-side prompt token count of every request before any generation;
a request whose prompt plus output cap exceeds the server context stops the run (no truncation).

compare reports the candidate against the baseline on the items both scored (the baseline's 78), coverage on
all 80, kappa overall and by behavior, false-missed rate and quote failures. The 80 items are development
calibration material: a pass here is not independent validation.
"""

import argparse
import collections
import concurrent.futures
import copy
import csv
import hashlib
import json
import os
import sys
import threading
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from adaptive_tutor.adapters.command import CommandAdapter, TransportError  # noqa: E402
from adaptive_tutor.evaluation import evaluator_payload  # noqa: E402
from adaptive_tutor.rq1.core import validate_annotation  # noqa: E402
from adaptive_tutor.rq1.metrics import metrics  # noqa: E402
from adaptive_tutor.schema import BEHAVIORS, ExperimentConfig, ValidationError, require  # noqa: E402
from adaptive_tutor.storage import canonical, digest, read_json  # noqa: E402
import rq2_evaluator_calibration as calib  # noqa: E402
import rq2_evaluator_prompt as cand  # noqa: E402

CONTRACT = "decision-point-v2"
REFERENCE = "outputs/rq2-pilot-2/review/evaluator/reference-v2/labels_adjudicated.csv"
BASELINE = "outputs/rq2-pilot-2/review/evaluator/calibration-v3/predictions.csv"
SERVER_CONTEXT = 65536  # --max-model-len of the evaluator server in scripts/rq2_pilot.sbatch


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rel(path):
    path = Path(path).resolve()
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def evaluator_requests(events_path):
    """call_id -> first recorded request (retries are checked identical by the collector)."""
    found = {}
    for line in events_path.read_text(encoding="utf-8").splitlines():
        event = json.loads(line)
        if event.get("actor") == "evaluator" and event["kind"] == "call_attempt":
            found.setdefault(event["call_id"], event["request"])
    return found


def rebuild(sibling, payload, call_id, seed):
    """The request Gateway.call would have sent for an unattempted behavior of the same record."""
    behavior = payload["behavior"]
    request = copy.deepcopy(sibling)
    request["payload"] = payload
    request["session_id"] = sibling["session_id"].rsplit("/", 1)[0] + "/" + behavior
    request["sample_seed"] = int(digest([seed, call_id])[:8], 16)
    return request


def replicate_seed(seed, call_id, replicate):
    """Replicate 0 is the recorded seed; replicate k > 0 is a fixed, pre-declared alternative seed."""
    key = [seed, call_id] if replicate == 0 else [seed, call_id, "replicate", replicate]
    return int(digest(key)[:8], 16)


def prepare(runs, output, reference, variant="candidate", replicate=0, notes_dir=cand.NOTES, version=cand.VERSION,
            review=None, baseline_path=ROOT / BASELINE):
    require(not output.exists(), "Output already exists; refusing to overwrite")
    require(variant in {"candidate", "baseline"} and replicate >= 0, "Bad variant or replicate")
    require(not (variant == "baseline" and replicate == 0), "Baseline replicate 0 is the original pilot run")
    review = review or runs / "review/evaluator"
    keys = calib.unique_rows(review / "key.private.csv")
    refs = calib.unique_rows(reference)
    items = {r["item_id"]: r for r in map(json.loads, (review / "items.jsonl").read_text(encoding="utf-8").splitlines())}
    # Without a baseline file (e.g. a new validation sample) the baseline is the recorded journal outcome.
    baseline = calib.unique_rows(baseline_path) if baseline_path else None
    require(keys.keys() == refs.keys() == items.keys() and (baseline is None or baseline.keys() == keys.keys()),
            "Item sets differ")
    outcomes, requests, rows, sources = {}, {}, [], {}
    for item_id, key in keys.items():
        run = (runs / "shards" / key["shard"]).resolve()
        require(run.parent == (runs / "shards").resolve(), "Invalid shard path")
        if run not in outcomes:
            outcomes[run] = calib.load_evaluator_outcomes(run)  # audit + revalidation of every call
            requests[run] = evaluator_requests(run / "events.jsonl")
            sources[rel(run / "events.jsonl")] = sha(run / "events.jsonl")
            sources[rel(run / "config.json")] = sha(run / "config.json")
        config = read_json(run / "config.json")
        behavior, blind = key["behavior"], key["blind_record_id"]
        call_id = f"score/{blind}/{behavior}"
        payload = evaluator_payload(read_json(run / "blinded" / (blind + ".json")), behavior)
        require(all(items[item_id][k] == v for k, v in payload.items() if k != "rubric_version"),
                "Sampled excerpt differs from the recorded prefix")
        outcome = calib.decision_outcome(outcomes[run], blind, behavior)
        journal_label = calib.label_text(outcome["annotation"]) if outcome["status"] == "complete" else ""
        if baseline is not None:
            require(outcome["status"] == baseline[item_id]["status"], "Baseline status differs from journal")
            baseline_label = baseline[item_id]["label"]
        else:
            baseline_label = journal_label
        if call_id in requests[run]:
            original, origin = requests[run][call_id], "journal"
            require(original["payload"] == payload and digest(original) == outcome["request_hash"],
                    "Journal request differs from the sampled decision point")
        else:
            require(outcome["status"] == "not_attempted", "Missing request for an attempted call")
            siblings = [requests[run][f"score/{blind}/{b}"] for b in BEHAVIORS if f"score/{blind}/{b}" in requests[run]]
            require(siblings, "No sibling request to rebuild from")
            original, origin = rebuild(siblings[0], payload, call_id, config["seed"]), "rebuilt_unattempted"
        require(original["sample_seed"] == int(digest([config["seed"], call_id])[:8], 16), "Seed formula mismatch")
        new = cand.candidate_request(original, notes_dir, version) if variant == "candidate" else copy.deepcopy(original)
        new["sample_seed"] = replicate_seed(config["seed"], call_id, replicate)
        changed = {k for k in new if new[k] != original[k]}
        expected = ({"system_prompt", "prompt_version"} if variant == "candidate" and behavior in {"B1", "B2"} else set())
        require(changed - {"sample_seed"} == expected and (("sample_seed" in changed) == (replicate > 0)),
                "Request changed more than the declared prompt/seed")
        rows.append({"item_id": item_id, "behavior": behavior, "shard": key["shard"], "call_id": call_id,
                     "origin": origin, "baseline_status": outcome["status"],
                     "baseline_label": baseline_label, "reference_label": refs[item_id]["label"],
                     "original_request_hash": digest(original), "request_hash": digest(new),
                     "context_bytes": len(canonical(new).encode("utf-8")), "request": new})
    budget = read_json(ROOT / "configs/rq2-pilot/pilot.json")["budget"]["max_context_bytes"]
    require(all(r["context_bytes"] <= budget for r in rows), "Context byte budget exceeded")
    model = rows[0]["request"]["model"]
    require(all(r["request"]["model"] == model and r["request"]["limits"] == rows[0]["request"]["limits"]
                for r in rows), "Model settings differ across requests")
    sent = {r["behavior"]: (r["request"]["system_prompt"], r["request"]["prompt_version"]) for r in rows}
    prompts = {b: cand.candidate_prompt(b, notes_dir, version) if variant == "candidate" else (cand.rubric_prompt("v0.2", CONTRACT), CONTRACT + "/v0.2")
               for b in BEHAVIORS}
    require(all(sent[b] == prompts[b] for b in sent), "Sent prompts differ from the declared variant")
    for path in (reference, review / "key.private.csv", review / "items.jsonl", *([baseline_path] if baseline_path else []),
                 ROOT / "configs/rq2-pilot/pilot.json", notes_dir / "b1.txt", notes_dir / "b2.txt", Path(__file__), Path(cand.__file__),
                 Path(calib.__file__), ROOT / "src/adaptive_tutor/rq1/core.py",
                 ROOT / "src/adaptive_tutor/adapters/local_chat.py",
                 ROOT / "src/adaptive_tutor/rq1/rubrics/specification_verification_v02.md"):
        sources[rel(path)] = sha(path)
    manifest = {
        "candidate_version": version if variant == "candidate" else "baseline (frozen v0.2 prompt)",
        "variant": variant, "replicate": replicate, "contract": CONTRACT, "status": "prepared",
        "reference": rel(reference), "baseline": rel(baseline_path) if baseline_path else "journal outcomes (original evaluator)",
        "model": model, "model_spec": read_json(runs / "shards" / rows[0]["shard"] / "config.json")["models"]["evaluator"],
        "limits": rows[0]["request"]["limits"], "server_context_tokens": SERVER_CONTEXT,
        "prompts": {b: {"prompt_version": v, "sha256": hashlib.sha256(t.encode()).hexdigest()} for b, (t, v) in prompts.items()},
        "items": {r["item_id"]: {k: r[k] for k in ("behavior", "call_id", "origin", "baseline_status", "original_request_hash",
                                                   "request_hash", "context_bytes")} | {"sample_seed": r["request"]["sample_seed"]}
                  for r in rows},
        "counts": dict(collections.Counter(r["origin"] for r in rows)),
        "source_sha256": sources}
    output.mkdir(parents=True)
    with (output / "requests.jsonl").open("w", encoding="utf-8") as handle:
        for r in rows:
            handle.write(json.dumps(r, sort_keys=True) + "\n")
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def load_jsonl(path):
    return [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def preflight(output, rows, model):
    """Server-side prompt token counts (same chat template); stop before any generation if over context."""
    path = output / "preflight.json"
    if path.exists():
        return read_json(path)
    url = os.environ["TUTOR_EVALUATOR_LOCAL_URL"].replace("/v1/chat/completions", "/tokenize")
    result = {}
    for r in rows:
        req = r["request"]
        body = {"model": req["model"]["model_id"], "add_generation_prompt": True,
                "messages": [{"role": "system", "content": req["system_prompt"]},
                             {"role": "user", "content": canonical(req["payload"])}]}
        http = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(http, timeout=120) as response:
            count = json.load(response)["count"]
        result[r["item_id"]] = count
    limit = rows[0]["request"]["limits"]["max_output_tokens"]
    report = {"server_context_tokens": SERVER_CONTEXT, "max_output_tokens": limit,
              "max_prompt_tokens": max(result.values()), "prompt_tokens": result,
              "all_fit": all(c + limit <= SERVER_CONTEXT for c in result.values()),
              "note": "Counted with the server's chat template without reasoning_effort; the effort header adds a few tokens."}
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def run(output, workers):
    manifest = read_json(output / "manifest.json")
    rows = load_jsonl(output / "requests.jsonl")
    for r in rows:
        require(digest(r["request"]) == r["request_hash"] == manifest["items"][r["item_id"]]["request_hash"],
                "requests.jsonl differs from the manifest")
    model_spec = ExperimentConfig.parse(read_json(ROOT / "configs/rq2-pilot/pilot.json")).models["evaluator"]
    require(model_spec.model_id == manifest["model"]["model_id"], "Config model differs from the manifest")
    check = preflight(output, rows, model_spec)
    require(check["all_fit"], "A request does not fit the server context; not truncating")
    calls_path = output / "calls.jsonl"
    done = {c["item_id"] for c in load_jsonl(calls_path) if c["kind"] in {"result", "failure"}}
    adapter, lock = CommandAdapter(), threading.Lock()

    def log(entry):
        with lock, calls_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, sort_keys=True) + "\n")

    def one(r):
        request = r["request"]
        base = {"item_id": r["item_id"], "behavior": r["behavior"], "request_hash": r["request_hash"]}
        for attempt in range(1, 4):
            log(base | {"kind": "attempt", "attempt": attempt})
            try:
                response = adapter.generate(request, model_spec)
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

    todo = [r for r in rows if r["item_id"] not in done]
    print(f"{len(rows)} items; {len(done)} terminal; {len(todo)} to send; max prompt tokens {check['max_prompt_tokens']}", flush=True)
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        counts = collections.Counter(pool.map(one, todo))
    print(dict(counts), flush=True)


def label(annotation):
    return "N/A" if annotation["label"] is None else str(annotation["label"])


def summary(pairs):
    """pairs: list of (behavior, reference, predicted)."""
    out = {"overall": metrics([p[1] for p in pairs], [p[2] for p in pairs])}
    for b in BEHAVIORS:
        group = [p for p in pairs if p[0] == b]
        out[b] = metrics([p[1] for p in group], [p[2] for p in group])
    return out


def gate(s):
    k = s["overall"]["cohen_kappa"]
    return {"overall_kappa_ge_0_60": k is not None and k >= .60,
            "every_behavior_kappa_ge_0_40": all(s[b]["cohen_kappa"] is not None and s[b]["cohen_kappa"] >= .40 for b in BEHAVIORS),
            "false_missed_rate_le_0_10": s["overall"]["false_missed_rate"] is not None and s["overall"]["false_missed_rate"] <= .10}


def compare(output):
    rows = {r["item_id"]: r for r in load_jsonl(output / "requests.jsonl")}
    terminal = {}
    for c in load_jsonl(output / "calls.jsonl"):
        if c["kind"] in {"result", "failure"}:
            require(c["item_id"] not in terminal, "Duplicate terminal outcome")
            terminal[c["item_id"]] = c
    items = []
    for item_id, r in sorted(rows.items()):
        c = terminal.get(item_id)
        status = "complete" if c and c["kind"] == "result" else ("failed" if c else "not_run")
        items.append({"item_id": item_id, "behavior": r["behavior"], "origin": r["origin"],
                      "reference_label": r["reference_label"], "baseline_status": r["baseline_status"],
                      "baseline_label": r["baseline_label"], "candidate_status": status,
                      "candidate_label": label(c["annotation"]) if status == "complete" else "",
                      "failure": "" if status != "failed" else f"{c['stage']}: {c['error']}"[:300]})
    common = [i for i in items if i["baseline_status"] == "complete" and i["candidate_status"] == "complete"]
    cand_all = [i for i in items if i["candidate_status"] == "complete"]
    base = summary([(i["behavior"], i["reference_label"], i["baseline_label"]) for i in common])
    new = summary([(i["behavior"], i["reference_label"], i["candidate_label"]) for i in common])
    new_all = summary([(i["behavior"], i["reference_label"], i["candidate_label"]) for i in cand_all])
    failures = [i for i in items if i["candidate_status"] == "failed"]
    quote = [i for i in failures if "quote" in i["failure"].lower()]
    unchanged = [i for i in common if i["behavior"] in {"B3", "B4"}]
    report = {"common_n": len(common), "baseline_common": base, "candidate_common": new,
              "candidate_all": new_all, "coverage": {"candidate": len(cand_all), "baseline": sum(i["baseline_status"] == "complete" for i in items), "total": len(items)},
              "failures": {i["item_id"]: i["failure"] for i in failures}, "quote_failures": len(quote),
              "b3_b4_replay_same_label": f"{sum(i['baseline_label'] == i['candidate_label'] for i in unchanged)}/{len(unchanged)}",
              "gate_candidate_common": gate(new), "gate_candidate_all": gate(new_all), "gate_baseline_common": gate(base)}
    (output / "comparison.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with (output / "items.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(items[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(items)

    def fmt(x, pct=False):
        return "n/a" if x is None else (f"{100 * x:.1f}%" if pct else f"{x:.3f}")

    def row(name, s):
        o = s["overall"]
        return (f"| {name} | {o['n']} | {round(o['raw_agreement'] * o['n'])} | {fmt(o['cohen_kappa'])} | "
                + " | ".join(fmt(s[b]["cohen_kappa"]) for b in BEHAVIORS)
                + f" | {o['false_missed_count']}/{o['non_missed_reference_count']} ({fmt(o['false_missed_rate'], True)}) |")
    lines = ["# Evaluator candidate rescore vs baseline", "",
             f"Candidate `{read_json(output / 'manifest.json')['candidate_version']}` (B1/B2 prompt notes; B3/B4 prompts unchanged), "
             f"same 80 decision points, requests, model, settings and seeds. Reference: `{REFERENCE}`.", "",
             f"Coverage: candidate {len(cand_all)}/80, baseline {report['coverage']['baseline']}/80. "
             f"Candidate failures: {len(failures)} (quote failures: {len(quote)}).", "",
             "| Run | n | exact | κ overall | κ B1 | κ B2 | κ B3 | κ B4 | false-missed |",
             "|---|---|---|---|---|---|---|---|---|",
             row("baseline, common items", base), row("candidate, common items", new), row("candidate, all scored", new_all), "",
             f"B3/B4 (unchanged prompt, same seed): {report['b3_b4_replay_same_label']} labels equal the baseline; "
             "differences there are sampling/serving variation, not the candidate.", "",
             "Gate on common items: candidate **" + ("PASS" if all(report["gate_candidate_common"].values()) else "FAIL")
             + "**, " + ", ".join(f"{k} {v}" for k, v in report["gate_candidate_common"].items()) + ".", "",
             "These 80 items informed the candidate (development calibration). A pass here must be confirmed on a separate, "
             "independently blind-labeled sample with the candidate frozen.", ""]
    if failures:
        lines += ["## Candidate failures", ""] + [f"- {i['item_id']} ({i['behavior']}): {i['failure']}" for i in failures] + [""]
    (output / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


def run_labels(output):
    """item -> label for scored items of one prepared/run directory, plus reference and behavior."""
    rows = {r["item_id"]: r for r in load_jsonl(output / "requests.jsonl")}
    labels = {}
    for c in load_jsonl(output / "calls.jsonl"):
        if c["kind"] == "result":
            require(c["item_id"] not in labels, "Duplicate result")
            labels[c["item_id"]] = label(c["annotation"])
    meta = {i: (r["behavior"], r["reference_label"]) for i, r in rows.items()}
    return labels, meta


def replicates(output, baseline_dirs, candidate_dirs):
    """Variance across replicate seeds. Baseline replicate 0 is the original pilot run (calibration-v3)."""
    require(not output.exists(), "Output already exists; refusing to overwrite")
    original = {r["item_id"]: r["label"] for r in csv.DictReader((ROOT / BASELINE).open(encoding="utf-8"))
                if r["status"] == "complete"}
    runs, meta = {"baseline r0 (pilot)": original}, None
    for variant, dirs in (("baseline", baseline_dirs), ("candidate", candidate_dirs)):
        for d in dirs:
            labels, m = run_labels(d)
            require(meta is None or m == meta, "Runs cover different items")
            meta = m
            manifest = read_json(d / "manifest.json")
            name = f"{variant} r{manifest.get('replicate', 0)}"
            require(manifest.get("variant", "candidate") == variant and name not in runs, "Unexpected run directory")
            runs[name] = labels
    common = sorted(set(meta).intersection(*[set(v) for v in runs.values()]))

    def stats(labels, ids):
        return summary([(meta[i][0], meta[i][1], labels[i]) for i in ids])
    per_run = {n: {"coverage": len(v), "common": stats(v, common), "all": stats(v, sorted(v))} for n, v in runs.items()}
    stability = {}
    for variant in ("baseline", "candidate"):
        group = [v for n, v in runs.items() if n.startswith(variant)]
        stability[variant] = {}
        for b in ["overall", *BEHAVIORS]:
            ids = [i for i in common if b == "overall" or meta[i][0] == b]
            unstable = sum(len({g[i] for g in group}) > 1 for i in ids)
            pairs = [(x, y) for k, x in enumerate(group) for y in group[k + 1:]]
            agree = sum(x[i] == y[i] for x, y in pairs for i in ids) / (len(pairs) * len(ids))
            stability[variant][b] = {"items": len(ids), "unstable_items": unstable, "pairwise_agreement": agree}
    names_b = [n for n in runs if n.startswith("baseline")]
    names_c = [n for n in runs if n.startswith("candidate")]
    wins = {}
    for key in ["overall", *BEHAVIORS]:
        k = lambda n: per_run[n]["common"][key]["cohen_kappa"]
        wins[key] = f"{sum(k(c) > k(b) for c in names_c for b in names_b)}/{len(names_c) * len(names_b)}"
    fm = lambda n: per_run[n]["common"]["overall"]["false_missed_rate"]
    wins["false_missed_lower"] = f"{sum(fm(c) < fm(b) for c in names_c for b in names_b)}/{len(names_c) * len(names_b)}"
    report = {"common_n": len(common), "runs": per_run, "stability": stability, "candidate_beats_baseline": wins}
    output.mkdir(parents=True)
    (output / "replicates.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    def fmt(x):
        return "n/a" if x is None else f"{x:.3f}"
    lines = ["# Evaluator replicate runs: baseline vs candidate", "",
             f"Same 80 decision points, requests and model settings; only the sample seed differs between replicates "
             f"(r0 = recorded seed, r1-r3 = pre-declared alternative seeds). Every run is reported. Common items: {len(common)}.", "",
             "| Run | coverage | κ overall | κ B1 | κ B2 | κ B3 | κ B4 | false-missed |", "|---|---|---|---|---|---|---|---|"]
    for n in runs:
        s = per_run[n]["common"]
        o = s["overall"]
        lines.append(f"| {n} | {per_run[n]['coverage']}/80 | {fmt(o['cohen_kappa'])} | "
                     + " | ".join(fmt(s[b]["cohen_kappa"]) for b in BEHAVIORS)
                     + f" | {o['false_missed_count']}/{o['non_missed_reference_count']} ({100 * o['false_missed_rate']:.1f}%) |")
    lines += ["", "## Label stability across replicates (common items)", "",
              "| Prompt | scope | items with differing labels | mean pairwise agreement |", "|---|---|---|---|"]
    for variant, d in stability.items():
        for b, v in d.items():
            lines.append(f"| {variant} | {b} | {v['unstable_items']}/{v['items']} | {v['pairwise_agreement']:.3f} |")
    lines += ["", "## Candidate vs baseline over all run pairings (common items)", "",
              "Count of (candidate run, baseline run) pairs in which the candidate is better: "
              + ", ".join(f"{k} {v}" for k, v in wins.items()) + ".", "",
              "Development calibration only: these 80 items informed the candidate.", ""]
    (output / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("runs", type=Path)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--reference", type=Path, default=ROOT / REFERENCE)
    p.add_argument("--variant", choices=("candidate", "baseline"), default="candidate")
    p.add_argument("--replicate", type=int, default=0, help="0 = recorded seeds; k > 0 = alternative seed set k")
    p.add_argument("--notes", type=Path, default=cand.NOTES, help="candidate notes directory (b1.txt, b2.txt)")
    p.add_argument("--version", default=cand.VERSION, help="candidate version name")
    p.add_argument("--review", type=Path, help="review folder with key.private.csv and items.jsonl (default <runs>/review/evaluator)")
    p.add_argument("--journal-baseline", action="store_true",
                   help="use the recorded journal labels as the baseline instead of the calibration-v3 predictions")
    v = sub.add_parser("replicates")
    v.add_argument("--output", type=Path, required=True)
    v.add_argument("--baseline", type=Path, nargs="+", required=True)
    v.add_argument("--candidate", type=Path, nargs="+", required=True)
    r = sub.add_parser("run")
    r.add_argument("output", type=Path)
    r.add_argument("--workers", type=int, default=16)
    c = sub.add_parser("compare")
    c.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.command == "prepare":
        if args.output.exists():
            parser.error("Output already exists; refusing to overwrite")
        m = prepare(args.runs, args.output, args.reference, args.variant, args.replicate, args.notes.resolve(), args.version,
                    args.review, None if args.journal_baseline else ROOT / BASELINE)
        print(f"prepared {len(m['items'])} requests {m['counts']} -> {args.output}")
    elif args.command == "run":
        run(args.output, args.workers)
    elif args.command == "replicates":
        replicates(args.output, args.baseline, args.candidate)
    else:
        compare(args.output)


if __name__ == "__main__":
    main()
