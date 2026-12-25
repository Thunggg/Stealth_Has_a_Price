"""stealth_emonitor: code for "Stealth Has a Price: Certificate-Calibrated
e-Monitors against Adaptive Attackers" (anonymous ACM CCS 2027 submission).

Subpackages
-----------
envs        closed-loop Markov chains (Nav-2D, Nav-3D, LQR), ChainEnv/Grid2DEnv, LQR2DEnv, and Gymnasium wrapper
methods     certificates, stealth budget map (Alg. 1), e-monitors (CC-Mix Alg. 2, LR-Mix, e-detectors)
certs       exact hitting probability solver and PAC / Clopper-Pearson calibrator
monitors    vectorized runtime monitors (BaseMonitor, baselines, RatioPAC, LocalT3, TemperedT2, RatioCUSUM, GridSR)
eval        19-column CSV schema, atomic writer, bootstrap CI, paired Wilcoxon
attacks     attack kernels (h-transform, tilts) and adaptive attackers (starvation, trigger)
baselines   Direct and DAB (Cao et al.), U-L/T-L (Giacobbe et al.), external wrappers, dummies
metrics     pre-violation catch rate, VBA, false alarms, delay, seed statistics
theory      closed forms of the paper's bounds (T1-T5, corollaries)
simulation  vectorised simulator of monitors under attack
experiments runners for RQ1-RQ6, ablations and sensitivity studies, exporters
"""
__version__ = "0.1.0"
