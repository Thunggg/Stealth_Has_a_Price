# Code for "Stealth Has a Price: Certificate-Calibrated e-Monitors against Adaptive Attackers"

Anonymous artifact. Python 3, numpy, scipy, pandas (no GPU needed for RQ1-RQ5).

## Layout
- `stealth_monitors/` library: `envs.py` (closed-loop chains: Nav-2D, Nav-3D, LQR), `certificates.py`
  (hitting probability h, dilated and cosh certificates, decrease bound, supermartingale check),
  `attacks.py` (Doob h-transform, exponential tilts, exact path KL), `monitors.py` (Direct, DAB,
  U-L/T-L, fixed-lambda, CC-Mix, LR-Mix, e-SR/e-CUSUM), `sim.py` (vectorised simulation, adaptive
  attackers, re-thresholding at several alpha).
- `configs/envs.json` all benchmark and attack parameters.
- `run_experiments.py --rq {rq1,rq2,rq2b,rq3,rq4,rq5}` writes `results/*.csv`.
- `make_tables.py` turns the CSVs into `../tables/*.tex` and the PGFPlots data files.
- `safety_gym/` RQ6 scaffolding (not run; protocol stubs marked NotImplementedError).

## Reproduce every number in the paper
```
python run_experiments.py --rq rq1            # ~35 s, exact
python run_experiments.py --rq rq2  --B 1000  # ~2 min
python run_experiments.py --rq rq2b --B 500   # ~3 min (fine-step LQR)
python run_experiments.py --rq rq3  --B 1000  # ~1 min
python run_experiments.py --rq rq4  --B 1000  # ~20 s
python run_experiments.py --rq rq5  --B 600   # ~2 min
python make_tables.py
cd .. && latexmk -pdf main.tex
```
Times measured on 2 CPU cores. Seeds 0, 1, 2.

## Expected run time on the target machine (RTX 5000 Ada 32 GB, 41 GB RAM)
- RQ1-RQ5: under 10 minutes total on CPU.
- RQ6: PPO training ~6 GPU-hours per env/seed at 2M steps (x2 envs x3 seeds ~ 36 h),
  certificate fitting ~1 h, attacks + monitors ~3 h. Total about 40 GPU hours.
- Building/Tanks (PRoTECT systems): add their dynamics to `envs.py` as gridded chains
  (same interface), then rerun rq1-rq3 with new config keys; under 30 minutes on CPU.
