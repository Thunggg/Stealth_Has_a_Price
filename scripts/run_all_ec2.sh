#!/usr/bin/env bash
# Run RQ1-RQ5 on an EC2 CPU instance (see docs/ec2_experiment_guide.md).
# Resumable: a stage whose outputs/<stage>/run_record.json lists it as
# completed is skipped. Stages run in parallel (one process each), logs go to
# outputs/logs/<stage>.log. RQ6 is not included (manual provisioning needed).
# Usage: bash scripts/run_all_ec2.sh [N_PARALLEL] [STAGES...]
set -euo pipefail
cd "$(dirname "$0")/.."
NPAR="${1:-3}"; shift || true
STAGES=("$@")
if [ ${#STAGES[@]} -eq 0 ]; then STAGES=(rq1 rq2 rq2b rq3 rq4 rq5); fi
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
mkdir -p outputs/logs
run_stage() {
  local s="$1"
  if [ -f "outputs/$s/run_record.json" ] && grep -q "\"$s\"" "outputs/$s/run_record.json" \
     && python -c "import json,sys; r=json.load(open('outputs/$s/run_record.json')); sys.exit(0 if '$s' in r['config'].get('completed_stages',[]) else 1)"; then
    echo "[skip] $s already completed"; return 0
  fi
  echo "[start] $s $(date -u +%FT%TZ)"
  python -m stealth_emonitor run --config "configs/$s.yaml" --out outputs --run-id "$s" \
      > "outputs/logs/$s.log" 2>&1 && echo "[done] $s $(date -u +%FT%TZ)" || echo "[FAIL] $s (see outputs/logs/$s.log)"
}
export -f run_stage
printf "%s\n" "${STAGES[@]}" | xargs -P "$NPAR" -I{} bash -c 'run_stage {}'
for s in "${STAGES[@]}"; do
  [ -d "outputs/$s" ] && python -m stealth_emonitor run --config "configs/$s.yaml" --stage evaluate --run-dir "outputs/$s" >> "outputs/logs/$s.log" 2>&1 || true
done
echo "Export with: python scripts/export_for_paper.py --input ${STAGES[*]/#/outputs/} --paper-dir <copy of paper folder>"
