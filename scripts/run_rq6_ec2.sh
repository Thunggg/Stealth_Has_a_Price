#!/usr/bin/env bash
# Run RQ6 on an EC2 GPU instance (e.g., g5.2xlarge or g5.4xlarge).
# Resumable: PPO checkpoints in outputs/rq6/checkpoints/ are reused if present.
set -euo pipefail
cd "$(dirname "$0")/.."

export MUJOCO_GL=egl
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
ulimit -n 65536 || true

mkdir -p outputs/logs outputs/rq6/checkpoints

echo "[start] rq6 $(date -u +%FT%TZ)"
python -m stealth_emonitor run --config configs/rq6.yaml --out outputs --run-id rq6 \
  2>&1 | tee outputs/logs/rq6.log
echo "[done] rq6 $(date -u +%FT%TZ)"
