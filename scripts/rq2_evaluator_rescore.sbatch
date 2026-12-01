#!/bin/bash
# Send a prepared evaluator rescore (scripts/rq2_evaluator_rescore.py prepare) on one GPU (evaluator server only).
#
#   mkdir -p outputs/logs && sbatch scripts/rq2_evaluator_rescore.sbatch <prepared dir> [more prepared dirs...]
#
# Several directories (e.g. replicate seeds) run one after another on the same server.
#
# Rerunning resumes (items with a terminal outcome are skipped). Server flags match the evaluator in
# scripts/rq2_pilot.sbatch (same model revision, --seed 0, --max-model-len 65536, reasoning parser).
#SBATCH --job-name=rq2-evaluator-rescore
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48000M
#SBATCH --time=02:00:00
#SBATCH --output=outputs/logs/%x-%j.out
set -euo pipefail
umask 077

[ $# -ge 1 ] || { echo "usage: sbatch $0 <prepared dir> [...]"; exit 1; }
for OUT in "$@"; do [ -f "$OUT/manifest.json" ] || { echo "$OUT/manifest.json missing; run prepare first"; exit 1; }; done
CONFIG=configs/rq2-pilot/pilot.json
ROOT=$(pwd)
PY="$ROOT/.venv/bin/python"
SCRATCH=${SCRATCH_DIR:-/scratch/users/$USER}
MODEL_HUB=${MODEL_HUB:-$SCRATCH/hf/hub}
mkdir -p "$ROOT/outputs/logs"

export HF_HOME="${HF_HOME:-$HOME/.cache/huggingface}" HF_HUB_OFFLINE=1 VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1
export XDG_CACHE_HOME="$SCRATCH/cache" VLLM_CACHE_ROOT="$SCRATCH/cache/vllm" \
       TRITON_CACHE_DIR="$SCRATCH/cache/triton" PIP_CACHE_DIR="$SCRATCH/cache/pip"
export VLLM_USE_FLASHINFER_SAMPLER=0
echo "host=$(hostname) job=${SLURM_JOB_ID:-none} dirs=$* commit=$(git rev-parse HEAD 2>/dev/null || echo none)"

ID=$("$PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))["models"]["evaluator"]["model_id"])' "$CONFIG")
PORT=$("$PY" -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')
CUDA_VISIBLE_DEVICES=0 HF_HUB_CACHE="$MODEL_HUB" "$ROOT/.venv/bin/vllm" serve "${ID%@*}" --revision "${ID#*@}" \
    --served-model-name "$ID" --host 127.0.0.1 --port "$PORT" --seed 0 --max-model-len 65536 \
    --reasoning-parser openai_gptoss --gpu-memory-utilization 0.90 --max-num-seqs 16 \
    > "$ROOT/outputs/logs/vllm-evaluator-rescore-${SLURM_JOB_ID:-local}.log" 2>&1 &
SERVER=$!
trap 'kill $SERVER 2>/dev/null || true; wait $SERVER 2>/dev/null || true' EXIT
export TUTOR_EVALUATOR_LOCAL_URL="http://127.0.0.1:$PORT/v1/chat/completions"

# Up to 60 min: loading the weights from /juice2 alone took 14 min on 2026-12-01.
for _ in $(seq 360); do
    curl -sf "http://127.0.0.1:$PORT/health" >/dev/null && break
    kill -0 $SERVER 2>/dev/null || { echo "evaluator server exited during startup"; exit 1; }
    sleep 10
done
curl -sf "http://127.0.0.1:$PORT/health" >/dev/null || { echo "evaluator server not healthy"; exit 1; }
echo "evaluator server ready"

for OUT in "$@"; do
    echo "== $OUT"
    TUTOR_EVALUATOR_TRACE_LOG="$OUT/trace-evaluator.jsonl" "$PY" scripts/rq2_evaluator_rescore.py run "$OUT"
    "$PY" scripts/rq2_evaluator_rescore.py compare "$OUT"
done
