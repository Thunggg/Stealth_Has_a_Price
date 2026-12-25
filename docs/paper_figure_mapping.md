# Paper tables and data figures

Run each command, then `make export` (or `scripts/export_for_paper.py --paper-dir <copy>`) to write the files the LaTeX reads.

| Paper object | Command | Raw output | File read by the paper |
|---|---|---|---|
| Table 1 (RQ1) | `make reproduce-rq1` | rq1_kl_vs_violation.csv | tables/rq1_rows.tex |
| Fig. 4 (a)-(c) | `make reproduce-rq1` | rq1_bound_curves.csv, rq1_kl_vs_violation.csv | code/results/rq1_bound_<env>_<cert>.csv, rq1_pts_<env>_<cert>_{tilt,htr}.csv |
| Fig. 4 (d) budget map | `make reproduce-rq1` | rq1_budget_map_nav2d.csv | code/results/rq1_map_h.csv |
| Table 2 (main results) | `make reproduce-rq2` | rq2_vba_vs_alpha.csv | tables/main_results_rows.tex |
| Fig. 5 (a) | `make reproduce-rq2` | rq2_vba_vs_alpha.csv | code/results/plot_rq2_<env>-<cert>_<monitor>.csv |
| Fig. 5 (b) | `make reproduce-rq2b` | rq2b_qv_vs_catch.csv | code/results/rq2b_caught.csv, rq2b_missed.csv, rq2b_theta.csv |
| Table 3 (RQ3) | `make reproduce-rq3` | rq3_adaptive.csv | tables/rq3_rows.tex |
| Table 4 (RQ4) | `make reproduce-rq4` | rq4_trigger_delay.csv | tables/rq4_rows.tex |
| Table 5 (a) | `make reproduce-rq5` | rq5_ablations.csv | tables/rq5_grid_rows.tex, code/results/plot_rq5_grid.csv |
| Table 5 (b) | `make reproduce-rq5` | rq5_ablations.csv | tables/rq5_gamma_rows.tex |
| Table 5 (c) | `make reproduce-rq5` | rq5_ablations.csv | tables/rq5_model_rows.tex |
| Table 6 (planned) | RQ6 and PRoTECT adapters | none yet | placeholder in the draft |
| Fig. 1, 2, 3, 6, 7 | TikZ diagrams | none | not data figures |
