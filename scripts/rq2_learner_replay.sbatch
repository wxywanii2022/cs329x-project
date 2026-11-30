#!/bin/bash
# Replay one profile's pilot learner turns with revised habits on one GPU (learner server only).
#
#   mkdir -p outputs/logs && sbatch scripts/rq2_learner_replay.sbatch [pilot dir] [output dir] [profile] [habits json]
#
# Defaults: outputs/rq2-pilot-2, outputs/rq2-learner-replay, novice_b, configs/rq2-pilot/novice_b_habits.json.
# Rerunning resumes (finished call IDs are skipped). Server flags match scripts/rq2_pilot.sbatch.
#SBATCH --job-name=rq2-learner-replay
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32000M
#SBATCH --time=01:00:00
#SBATCH --output=outputs/logs/%x-%j.out
set -euo pipefail
umask 077

PILOT=${1:-outputs/rq2-pilot-2}
OUT=${2:-outputs/rq2-learner-replay}
PROFILE=${3:-novice_b}
HABITS=${4:-configs/rq2-pilot/novice_b_habits.json}
CONFIG=configs/rq2-pilot/pilot.json
ROOT=$(pwd)
PY="$ROOT/.venv/bin/python"
SCRATCH=${SCRATCH_DIR:-/scratch/users/$USER}
MODEL_HUB=${MODEL_HUB:-$SCRATCH/hf/hub}
mkdir -p "$ROOT/outputs/logs" && mkdir -m 700 -p "$OUT"

export HF_HOME="${HF_HOME:-$HOME/.cache/huggingface}" HF_HUB_OFFLINE=1 VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1
export XDG_CACHE_HOME="$SCRATCH/cache" VLLM_CACHE_ROOT="$SCRATCH/cache/vllm" \
       TRITON_CACHE_DIR="$SCRATCH/cache/triton" PIP_CACHE_DIR="$SCRATCH/cache/pip"
export VLLM_USE_FLASHINFER_SAMPLER=0
echo "host=$(hostname) job=${SLURM_JOB_ID:-none} pilot=$PILOT out=$OUT profile=$PROFILE habits=$HABITS"

ID=$("$PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))["models"]["learner"]["model_id"])' "$CONFIG")
PORT=$("$PY" -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')
CUDA_VISIBLE_DEVICES=0 HF_HUB_CACHE="$MODEL_HUB" "$ROOT/.venv/bin/vllm" serve "${ID%@*}" --revision "${ID#*@}" \
    --served-model-name "$ID" --host 127.0.0.1 --port "$PORT" --seed 0 --max-model-len 32768 \
    --language-model-only --gpu-memory-utilization 0.90 --max-num-seqs 16 \
    > "$ROOT/outputs/logs/vllm-learner-replay-${SLURM_JOB_ID:-local}.log" 2>&1 &
SERVER=$!
trap 'kill $SERVER 2>/dev/null || true; wait $SERVER 2>/dev/null || true' EXIT
export TUTOR_LEARNER_LOCAL_URL="http://127.0.0.1:$PORT/v1/chat/completions" TUTOR_LEARNER_TRACE_LOG="$OUT/trace-learner.jsonl"

for _ in $(seq 180); do
    curl -sf "http://127.0.0.1:$PORT/health" >/dev/null && break
    kill -0 $SERVER 2>/dev/null || { echo "learner server exited during startup"; exit 1; }
    sleep 10
done
curl -sf "http://127.0.0.1:$PORT/health" >/dev/null || { echo "learner server not healthy"; exit 1; }
echo "learner server ready"

"$PY" scripts/rq2_learner_replay.py --pilot "$PILOT" --output "$OUT" --profile "$PROFILE" --habits "$HABITS" --config "$CONFIG"
