#!/bin/bash
# Second-evaluator audit of the RQ2 main run: Phi-4-reasoning-plus, one vLLM server with four data-parallel
# replicas. Prepare first (scripts/rq2_second_evaluator.py prepare), then:
#
#   mkdir -p outputs/logs && sbatch --account=nlp --partition=jag-hi --gres=gpu:rtx6000ada:4 \
#       --export=ALL,SCRATCH_DIR=/nlp/scr/yuantian,MODEL_HUB=/nlp/scr/yuantian/hf/hub \
#       scripts/rq2_second_evaluator.sbatch outputs/rq2-main/second-evaluator-phi4
#
# Rerunning resumes (items with a terminal outcome are skipped).
#SBATCH --job-name=rq2-second-evaluator
#SBATCH --nodes=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=128G
#SBATCH --time=08:00:00
#SBATCH --output=outputs/logs/%x-%j.out
set -euo pipefail
umask 077

OUT=${1:?usage: sbatch $0 <prepared dir>}
[ -f "$OUT/manifest.json" ] || { echo "$OUT/manifest.json missing; run prepare first"; exit 1; }
CONFIG=configs/rq2-main/second-evaluator.phi4.json
ROOT=$(pwd)
PY="$ROOT/.venv/bin/python"
SCRATCH=${SCRATCH_DIR:-/scratch/users/$USER}
MODEL_HUB=${MODEL_HUB:-$SCRATCH/hf/hub}
GPUS=${GPUS:-4}
mkdir -p "$ROOT/outputs/logs"

export HF_HOME="${HF_HOME:-$HOME/.cache/huggingface}" HF_HUB_OFFLINE=1 VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1
export XDG_CACHE_HOME="$SCRATCH/cache" VLLM_CACHE_ROOT="$SCRATCH/cache/vllm" \
       TRITON_CACHE_DIR="$SCRATCH/cache/triton" PIP_CACHE_DIR="$SCRATCH/cache/pip"
export VLLM_USE_FLASHINFER_SAMPLER=0
echo "host=$(hostname) job=${SLURM_JOB_ID:-none} out=$OUT gpus=$GPUS commit=$(git rev-parse HEAD 2>/dev/null || echo none)"

ID=$("$PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))["evaluator"]["model_id"])' "$CONFIG")
TEMPLATE=$("$PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))["server"]["chat_template"])' "$CONFIG")
LEN=$("$PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))["server"]["max_model_len"])' "$CONFIG")

# The replacement template must keep the model's own reasoning-format system text byte for byte.
REPO=${ID%@*}
SNAP="$MODEL_HUB/models--${REPO//\//--}/snapshots/${ID#*@}"
"$PY" - "$SNAP/tokenizer_config.json" "$TEMPLATE" <<'EOF'
import json, sys
original = json.load(open(sys.argv[1]))["chat_template"]
ours = open(sys.argv[2]).read()
head = original.split("<|im_end|>", 1)[0]
assert ours.startswith(head), "replacement template does not start with the model's system text"
print("template check: model system text preserved (%d chars)" % len(head))
EOF

PORT=$("$PY" -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')
HF_HUB_CACHE="$MODEL_HUB" "$ROOT/.venv/bin/vllm" serve "${ID%@*}" --revision "${ID#*@}" \
    --served-model-name "$ID" --host 127.0.0.1 --port "$PORT" --seed 0 --max-model-len "$LEN" \
    --chat-template "$ROOT/$TEMPLATE" --reasoning-parser deepseek_r1 \
    --data-parallel-size "$GPUS" --gpu-memory-utilization 0.92 --max-num-seqs 16 \
    > "$ROOT/outputs/logs/vllm-second-evaluator-${SLURM_JOB_ID:-local}.log" 2>&1 &
SERVER=$!
trap 'kill $SERVER 2>/dev/null || true; wait $SERVER 2>/dev/null || true' EXIT
export TUTOR_EVALUATOR_LOCAL_URL="http://127.0.0.1:$PORT/v1/chat/completions"

for _ in $(seq 360); do
    curl -sf "http://127.0.0.1:$PORT/health" >/dev/null && break
    kill -0 $SERVER 2>/dev/null || { echo "server exited during startup"; tail -50 "$ROOT/outputs/logs/vllm-second-evaluator-${SLURM_JOB_ID:-local}.log"; exit 1; }
    sleep 10
done
curl -sf "http://127.0.0.1:$PORT/health" >/dev/null || { echo "server not healthy"; exit 1; }
echo "server ready $(date)"

TUTOR_EVALUATOR_TRACE_LOG="$OUT/trace-evaluator.jsonl" "$PY" scripts/rq2_second_evaluator.py run "$OUT" --workers $((GPUS * 12))
"$PY" scripts/rq2_second_evaluator.py compare "$OUT"
echo "done $(date)"
