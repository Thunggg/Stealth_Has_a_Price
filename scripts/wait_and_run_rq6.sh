#!/usr/bin/env bash
# Queue runner for RQ6 on EC2 GPU: waits until any running GPU job / run_m2_m4.sh finishes,
# preserves existing PPO checkpoints in outputs/rq6/checkpoints/, and runs RQ6 Stage 2-4.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p outputs/logs

LOG="outputs/logs/rq6_queue.log"
exec > >(tee -a "$LOG") 2>&1

echo "[queue] waiting for ease_m2_m4 session and GPU compute apps to finish at $(date -u +%FT%TZ)"
idle_streak=0
while true; do
  has_m2m4=$(tmux has-session -t ease_m2_m4 2>/dev/null && echo 1 || true)
  gpu_apps=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null | tr -d ' ' | grep -c '[0-9]' || true)
  if [[ -z "$has_m2m4" && "$gpu_apps" -eq 0 ]]; then
    idle_streak=$((idle_streak + 1))
    echo "[queue] GPU idle check $idle_streak/2 at $(date -u +%FT%TZ)"
    if [[ "$idle_streak" -ge 2 ]]; then
      break
    fi
    sleep 20
  else
    idle_streak=0
    sleep 60
  fi
done

echo "[queue] GPU free! Backing up previous RQ6 CSVs (keeping PPO checkpoints)..."
mkdir -p ~/rq6_old_v1_backup
mv -f outputs/rq6/rq6_*.csv outputs/rq6/run_record.json ~/rq6_old_v1_backup/ 2>/dev/null || true

source .venv/bin/activate
export MUJOCO_GL=egl
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
ulimit -n 65536 || true

echo "[start] rq6_v2 at $(date -u +%FT%TZ)"
python -m stealth_emonitor run --config configs/rq6.yaml --out outputs --run-id rq6 \
  2>&1 | tee outputs/logs/rq6_v2_clean.log

echo "[verify] running pytest..."
python -m pytest -v tests/test_rq6_components.py tests/test_no_fake_results.py

echo "[DONE_RQ6_QUEUE] completed at $(date -u +%FT%TZ)"
