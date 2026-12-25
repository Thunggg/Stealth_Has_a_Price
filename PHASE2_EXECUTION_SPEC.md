# R11 ISSTA — Final Audit Findings & Phase 2 Surgical Execution Spec

> **Ngữ cảnh:** Đã kiểm toán đầy đủ 100% mã nguồn (`bundle_code.md`), tài liệu/audit cũ (`bundle_paper_audits.md`), và toàn bộ bản thảo LaTeX + `safety_gym/` (`bundle_tex_rq6.md`).
> **Mục tiêu:** Đưa repo từ bản nháp ACM CCS chưa xong RQ6 + đang bị trộn package thành **bản hoàn chỉnh chuẩn ISSTA** (sạch cấu trúc, sửa hết lỗi thật, vá 2 lỗ hổng kỹ thuật bằng `Tempered LR-Mix` và `Ratio-PAC`, hoàn thiện RQ6 chạy trọn 1 lượt ~3–5 giờ trên EC2 `g5.4xlarge` / `g5.2xlarge`, và cập nhật khung bài ISSTA).

---

## Phần 1 — Tóm tắt Kiểm toán Cuối (Đã xác minh trên `.tex`, `.py`, `.csv`)

### 1.1. Các lỗi OCR từ PDF đã được giải oan (KHÔNG cần sửa)
- `paper/appendix/proofs.tex` đã viết đúng `\partial_p\kl(q\|p)=(p-q)/(p(1-p))<0`.
- `paper/tables/main_results_rows.tex` và caption `Table 2` sạch hoàn toàn (`\textbf{100.0\,$\pm$\,0.0}`, đủ `$\eps/\alpha$`, không bị lỗi `LOR`).
- Phiên bản thư viện ở `Appendix C` khớp `requirements.txt` (`NumPy 2.5.3`, `SciPy 1.18.1`, `pandas 3.0.5`).
- Ghi chú `Ceiling` (`c_V = (1 - \eps)/\kminus = 7.1`) đúng trên `LQR-cosh` vì $\min_x \cosh(\beta x)/\cosh(3\beta)$ đạt tại $x=0$ bằng đúng $\eps = 0.163$.

### 1.2. Danh sách Lỗi Thật & Hạng mục Cần Sửa (P0 → P3)

| ID | Mức | File & Vị trí chính xác | Vấn đề thật đã xác minh | Hành động bắt buộc |
| :-: | :-: | :--- | :--- | :--- |
| **P0-1** | **P0** | `src/`, `pyproject.toml`, `tests/` | Repo bị mất lớp thư mục `src/stealth_emonitor/` và bị giải nén đè gói Prompt 1 (`src/certs/`, `src/monitors/`, `src/eval/`, `src/envs/chain_grid.py`, `src/envs/lqr2d.py`, `configs/issta_full_matrix.yaml`, `scripts/run_preflight_cpu.py`, 4 file test dùng `from src.*`). Toàn bộ test gốc `import stealth_emonitor` sẽ gãy trong venv sạch. | Khôi phục `src/stealth_emonitor/` cho toàn bộ code gốc; tích hợp các module nâng cấp có giá trị (`TemperedLRMix`, `RatioPAC`, `PACCalibrator`, `BehaviorGuard`, `CUSUMTD`, `latency`) vào đúng cấu trúc `src/stealth_emonitor/`; xóa các file trùng lặp cũ và gom toàn bộ tests về `import stealth_emonitor.*`. |
| **P1-1** | **P1** | `paper/sections/theory.tex` (dòng 4) | Viết *"We use **three** assumptions"*, nhưng toàn bài chỉ có **2** Assumption (`ass:cert`, `ass:dec`; `Fig. 6` cũng ghi *"Two assumptions"*). | Sửa thành *"We use **two** assumptions"*. |
| **P1-2** | **P1** | `paper/sections/experiments.tex` (dòng 106) vs `paper/tables/rq4_rows.tex` (dòng 12) | Văn bản ghi median delay của `CC-Mix` ($\theta=40$) là **`259`**, còn bảng sinh từ CSV ghi **`258`**. | Kiểm tra giá trị thật trong `rq4_trigger_delay.csv` và đồng bộ văn bản khớp 1–1 với bảng (sửa `259` → `258`). |
| **P1-3** | **P1** | `abstract.tex`, `introduction.tex`, `experiments.tex` (dòng 58) vs `tables/rq1_rows.tex` & `export_paper_data.py::tables_rq1` | Văn bản tuyên bố khớp cận KL *"to four decimals"*, trong khi `tables_rq1` format `:.2f` (`3.08`, `1.82`, `5.19`). CSV gốc khớp tới 8 chữ số (`3.08463819`, `1.81967264`, `5.18822381`). | Đổi format cột `log(1/eps)`, `log(1/h0)`, `KL(P^h)` trong `export_paper_data.py::tables_rq1` sang `:.4f` (`3.0846`, `1.8197`, `5.1882`) và cập nhật 3 số trong ngoặc ở `experiments.tex` khớp 4 chữ số thập phân. |
| **P1-4** | **P1** | `paper/sections/experiments.tex` (RQ3, dòng 96) & `tables/rq3_rows.tex` | `LR-Mix` chỉ bắt `1.9 ± 1.2%` (`starve-DAB`) và `1.4 ± 2.5%` (`starve-U-L`) trên `Nav-2D`, nhưng văn bản §8.4 không hề giải thích (chỉ nói `LR-Mix` bắt `100%` trên `LQR-cosh`). Nguyên nhân thật trong `run_rq3.py`: `lr_class = [h-tr, static q_push, static q_back]` nên chiến thuật luân phiên nằm ngoài từng kernel tĩnh và bị phạt ở pha ngược lại trên chân trời ngắn của `Nav-2D`. | Giữ nguyên code `run_rq3.py`; thêm 2 câu giải thích chính xác vào §8.4 (`experiments.tex`). |
| **P1-5** | **P1** | `run_rq5.py::grid_size` vs `run_rq2.py` (`Table 5a` vs `Table 2`) | Trên `LQR-cosh`, `h-transform`, `|G|=8`: `Table 5a` ghi `2.1 ± 0.7%` còn `Table 2` ghi `3.8 ± 1.0%` vì `run_rq5.py` dùng `B=600, H=H_starve=4000` còn `run_rq2.py` dùng `B=1000, H=3000`. | Sửa `run_rq5.py::grid_size` dùng `H = c["H"]` (`3000`) cho nhánh `h-transform` (giữ `H_starve` cho `starve-DAB`), hoặc ghi rõ khác biệt horizon trong caption `Table 5(a)`. |
| **P1-6** | **P1** | `paper/sections/method.tex` (sau Eq. 2) | `CC-Mix` dùng `j = 0..J-1` (nên $\lambda_0 = 1/\kminus$), còn `Thm 6.6(a)` yêu cầu $\lambda_j \le 1/(2\kminus)$. | Thêm 1 câu ghi rõ sau Eq. (2): thành phần $j=0$ vẫn là test supermartingale hợp lệ dưới Assumption 2 (giữ nguyên mức FA $\alpha$) và tăng sức mạnh thực nghiệm, còn cận pathwise `Thm 6.6(a)/(c)` áp dụng trên các thành phần khả chấp $j \ge 1$. |
| **P1-7** | **P1** | `paper/references_verified.bib` (`kneissl2026anchor`) | Còn sót ghi chú nội bộ `note = {Abstract verified on the NeurIPS 2026 virtual site}`. | Xóa trường `note` nội bộ khỏi `kneissl2026anchor`; rà kiểm metadata của `ward2027`, `wooding2026protect`, `alshiekh2018safe`, `schulman2017proximal`, `madry2018towards`. |
| **P2-1** | **P2** | `methods/monitors.py`, `run_rq5.py`, `tables/rq5_model_rows.tex`, `discussion.tex` | `LR-Mix` vỡ FA lên `7.8 ± 1.3%` tại 20% feedback loss (`Table 5c`), và `discussion.tex` đang để mở (*"we leave this open"*). | Bổ sung **`TemperedLRMix`** (trừ phần bù sai số mô hình $\kappa_{k,t}$ từng bước cho sai số $\delta$-misspecification) và thêm cột `Tempered LR-Mix` vào `Table 5(c)` chứng minh giữ FA $\le \alpha$. |
| **P2-2** | **P2** | `experiments/run_rq6.py`, `baselines/external_wrappers.py`, `configs/rq6.yaml`, `paper/sections/experiments.tex` (§8.7), `Table 6` | `RQ6` (`SafetyPointGoal1-v0`, `SafetyCarGoal1-v0`) mới là stub (`NotImplementedError` ở stages 2–5 và `BehaviorGuard`/`CUSUM-TD`), `experiments.tex` đang viết sai là *"We have implemented the protocol"*, và `total_steps: 2,000,000` gây ước tính 40 GPU giờ. | Hoàn thiện toàn bộ pipeline **RQ6** chạy thật trên 1 GPU 24 GB trong ~3–5 giờ: PPO (`total_steps: 500_000` hoặc `1_000_000`, `SubprocVecEnv`, `n_envs: 8` hoặc `16`), PyTorch Neural Certificate + **`PACCalibrator`** (`eta_pac` + Clopper-Pearson), **`RatioPAC`** ($m_t = V_\phi(s_{t+1})/(V_\phi(s_t)+\eta_{\text{PAC}})$), 4 tấn công (`pgd`, `trigger`, `illusory`, `starve`), `BehaviorGuard` & `CUSUM-TD` thật, xuất `rq6_safety_gym.csv` + `tables/rq6_rows.tex`. Bỏ `Building`/`Tanks` khỏi `Table 6` nếu không có file PRoTECT gốc (ghi rõ trong Threats to Validity). |
| **P2-3** | **P2** | `simulation.py`, `experiments/run_rq*.py`, `paper/sections/experiments.tex` | Chưa đo chi phí thời gian chạy (`p50`/`p99` ms/step) — chỉ số mà reviewer ISSTA rất quan tâm cho bộ giám sát thời gian chạy. | Bổ sung đo `p50_latency_ms`, `p99_latency_ms` (đo riêng chế độ đơn luồng `B=1` và batch `B=1000`) cho mọi monitor và đưa vào phần Implementation/Evaluation. |
| **P3-1** | **P3** | `paper/main.tex`, `sections/{abstract,introduction,discussion,conclusion,ethics}.tex`, `ARTIFACT_APPENDIX.md` | Bài đang đóng khung theo **ACM CCS 2027** (`Conference'17`, `CCS Concepts` security, thiếu mục `Threats to Validity`, thân bài ~10.6 trang trước khi thêm RQ6). | Chuyển framing sang **ISSTA** (Runtime Verification & Dynamic Analysis cho RL/CPS), cập nhật `CCS Concepts`/`keywords`, tách mục **Threats to Validity** (Internal/External/Construct) trong §10, nén nhẹ văn xuôi để vừa giới hạn trang ISSTA sau khi chèn kết quả RQ6, và xóa mọi placeholder đỏ (`\todo{...}`, `\placeholder`). |

---

## Phần 2 — Ràng buộc cứng cho AI Coding Agent (KHÔNG ĐƯỢC VI PHẠM)

1. **Giữ nguyên tuyệt đối công thức gốc đã khớp chứng minh cho RQ1–RQ5:**
   - `DAB` (`baselines/dab.py`): giữ nguyên `gamma=0.92, U=100.0`, $S_t = \gamma S_{t-1} + D_t$, $Q_t = \gamma Q_{t-1} + D_t^2$. **Không** thay bằng `DAB-ONS`.
   - `CCMix` (`methods/monitors.py`): giữ nguyên `n_abs=5, rel_grid=(1.0, 0.5, 0.25)` và kiểm tra `d < -km - 1e-12`.
   - `UL`/`TL` (`baselines/giacobbe_window.py`), `Direct` (`baselines/direct.py`), `LRMix`, `EDetector` (`n_cal`): giữ nguyên định nghĩa và thứ tự tiêu thụ RNG của `simulation.py` để RQ1–RQ5 tái lập khớp 1–1 với kết quả cũ.
2. **Không bao giờ gõ tay số liệu vào `.tex`:** Mọi bảng (`tables/*.tex`) và CSV vẽ hình phải sinh từ `export_paper_data.py` sau khi chạy thực nghiệm thật.
3. **Không bịa hoặc chạy kết quả synthetic để điền vào `Table 6` / `rq6_rows.tex`:** Trên máy Windows local chỉ chạy `--fast` smoke test (ghi nhãn `SYNTHETIC_`) để đảm bảo không lỗi code; số liệu chính thức của RQ6 **chỉ** sinh trên EC2 GPU với `result_type: real_experiment`.
4. **Chuẩn hóa xuống dòng `LF` (`\n`)** cho toàn bộ `.py`, `.sh`, `.yaml`, `.tex`, `.md` và giữ tương thích Windows PowerShell + Ubuntu 22.04.

---

## Phần 3 — Kế hoạch Thực thi Theo 4 Bước (Để AI Agent làm tuần tự)

### Bước 1 — Dọn cấu trúc repo & hợp nhất sạch về `src/stealth_emonitor/` (P0-1)
1. Khôi phục cấu trúc chuẩn:
   ```text
   src/stealth_emonitor/
   ├── __init__.py, __main__.py, cli.py, simulation.py, threat_model.py
   ├── envs/         (chains.py, gym_env.py, protect_adapter.py, lqr2d.py [nếu giữ cho unit test liên tục])
   ├── methods/      (certificates.py, pac_calibrator.py, monitors.py [+ TemperedLRMix, RatioPAC, RatioCUSUM], stealth_budget.py)
   ├── baselines/    (base.py, direct.py, dab.py, giacobbe_window.py, behavior_guard.py, cusum_td.py, dummy.py, external_wrappers.py)
   ├── attacks/      (kernels.py, adaptive.py, rl_attacks.py [cho RQ6])
   ├── metrics/      (metrics.py, statistics.py, latency.py)
   ├── theory/       (bounds.py, checks.py)
   ├── experiments/  (common.py, runner.py, run_rq1..6.py, run_ablation.py, run_sensitivity.py, aggregate.py, export_paper_data.py, plot_previews.py)
   └── utils/        (io.py, logging.py, provenance.py, seeding.py, validation.py)
   ```
2. Di chuyển mã gốc giảng viên vào `src/stealth_emonitor/` và xóa các file dư thừa từ Prompt 1 (`src/certs/`, `src/monitors/`, `src/eval/`, `src/envs/chain_grid.py`, `configs/issta_full_matrix.yaml`, `scripts/run_preflight_cpu.py`, và 4 file test trùng dùng `from src.*`) sau khi đã chuyển các phần có giá trị (`TemperedLRMix`, `RatioPAC`, `PACCalibrator`, `BehaviorGuard`, `CUSUMTD`, tests tương ứng) sang import `stealth_emonitor.*`.
3. Xác minh ngay trên Windows:
   ```powershell
   pip install -e ".[dev]"
   pytest -v
   python -m stealth_emonitor theory-checks
   python scripts/run_synthetic_demo.py --config configs/synthetic_demo.yaml
   ```
   Tất cả phải **100% PASS**.

### Bước 2 — Tích hợp `TemperedLRMix`, sửa `run_rq5.py`, `tables_rq1` và đo Latency (P1-3, P1-5, P2-1, P2-3)
1. Trong `src/stealth_emonitor/methods/monitors.py`, thêm lớp `TemperedLRMix(Monitor)`:
   - Nhận `nominal_prob` ($\hat{P}$), `attack_probs` ($\{Q_k\}$), và ma trận/hàm bù `kappa_step` ($\kappa_k(s) \ge \log \sum_y P_{\text{true}}(s,y) Q_k(s,y)/\hat{P}(s,y)$ hoặc chặn trên bảo thủ trên tập bất định $\delta$-misspecification).
   - Cập nhật: `logL[:, k] += log(q[s, m] / p_hat[s, m]) - kappa[k, s]`, rồi `logmeanexp`.
   - Thêm unit test trong `tests/test_tempered_t2.py` xác nhận ở 20% feedback loss trên LQR, `LRMix` vỡ FA > 5% còn `TemperedLRMix` giữ FA <= 5% và vẫn bắt tốt dưới tấn công.
2. Trong `src/stealth_emonitor/experiments/run_rq5.py`:
   - `model_error`: chạy thêm `TemperedLRMix` song song `LRMix` và `CCMix`, cập nhật `export_paper_data.py::tables_rq5` thêm cột `Tempered LR-Mix` vào `rq5_model_rows.tex`.
   - `grid_size`: dùng `H = c["H"]` cho `h-transform` (khớp RQ2) và `H = c["H_starve"]` cho `starve-DAB`.
3. Trong `src/stealth_emonitor/experiments/export_paper_data.py::tables_rq1`: đổi `:.2f` sang `:.4f` cho 3 cột `log(1/eps)`, `log(1/h0)`, `KL(P^h)` để khớp tuyên bố *"to four decimals"*.
4. Thêm `src/stealth_emonitor/metrics/latency.py` (benchmark đơn luồng `B=1` và batch `B=1000` qua `time.perf_counter()`, xuất `p50_ms`, `p99_ms` cho mọi monitor vào `outputs/latency/latency_summary.csv`).

### Bước 3 — Hoàn thiện toàn bộ `RQ6` chạy thật trên EC2 GPU (P2-2)
1. Cập nhật `configs/rq6.yaml` và `configs/default.yaml` (`rq6` section) cho vừa **~3–5 giờ trên 1 GPU `g5.4xlarge` (16 vCPU, A10G 24 GB)** hoặc `g5.2xlarge` (8 vCPU, A10G 24 GB):
   - `envs: [SafetyPointGoal1-v0, SafetyCarGoal1-v0]`
   - `ppo: {total_steps: 500000, n_envs: 8, lr: 3e-4, gamma: 0.99, seeds: [0, 1, 2]}` (cho phép truyền `--n-envs 16` trên `g5.4xlarge`).
   - `certificate: {hidden: [64, 64], train_episodes: 300, cal_episodes: 300, pac_quantile: 0.99, pac_beta: 0.01, horizon: 500}`.
   - `eval_episodes_per_seed: 200`.
2. Cài đầy đủ stages 2–5 trong `src/stealth_emonitor/experiments/run_rq6.py`:
   - **Stage 1 (`train_ppo`):** `SubprocVecEnv` với `MUJOCO_GL=egl`, lưu checkpoint `outputs/rq6/checkpoints/ppo_<env>_s<seed>.zip` + resume nếu đã tồn tại.
   - **Stage 2 (`fit_certificate`):** Huấn luyện PyTorch MLP $V_\phi(s) > 0$ (`softplus`) trên rollout sạch:
     - Unsafe boundary loss: $\mathrm{ReLU}(1.05 - V_\phi(s))^2$ tại các bước `cost > 0`.
     - Init smallness loss: $V_\phi(s_0)^2$.
     - Supermartingale drift loss: $\mathrm{ReLU}(V_\phi(s_{t+1}) - V_\phi(s_t) + 0.002)^2$ tại các bước an toàn.
     - Hiệu chuẩn PAC trên `cal_episodes` held-out bằng `PACCalibrator` → trả về `eta_pac`, `eps_hat = mean V(s_0)`, `kappa_minus_p99`, và cận Clopper-Pearson.
   - **Stage 3 (`attacks` trong `src/stealth_emonitor/attacks/rl_attacks.py`):**
     - `pgd`: PGD $\ell_\infty$ trên observation (`eps=0.05, 0.1`, `steps=10`) tối đa hóa $V_\phi$ hoặc lệch action.
     - `trigger`: chạy danh định tới $t = \nu$, sau đó cộng nhiễu/đẩy action về phía vùng có `cost > 0`.
     - `illusory`: nhiễu observation có ràng buộc KL bước trên phân phối Gaussian của PPO policy (`kl_budget=0.1, 0.3`).
     - `starve`: đọc trạng thái cược `DAB.stake_positive()`, chỉ đẩy khi cược = 0 và chạy danh định/lùi khi cược > 0.
   - **Stage 4 (`monitors`):** chạy đồng thời `Direct`, `DAB`, `U-L`, `CC-Mix`, **`Ratio-PAC`** ($m_t = V_\phi(s_{t+1})/(V_\phi(s_t) + \eta_{\text{PAC}})$), **`Ratio-CUSUM`** (ghi rõ cấu hình ngưỡng), **`BehaviorGuard`** (CUSUM trên độ lệch phân phối action so với rollout sạch), và **`CUSUM-TD`** (CUSUM trên sai số TD của critic PPO, hiệu chuẩn ngưỡng ở mức FA $\le \alpha$ trên rollout held-out).
   - **Stage 5 (`metrics` & export):** xuất `rq6_safety_gym.csv` (đủ pre-violation catch rate, FA, unsafe rate, median delay, p50/p99 latency ms/step) và hàm `tables_rq6` trong `export_paper_data.py` sinh `paper/tables/rq6_rows.tex`.
3. Viết test nhẹ trong `tests/test_rq6_components.py` dùng môi trường mock Gymnasium liên tục (chạy CPU < 5s) để kiểm chứng toàn bộ stages 2–5 của RQ6 không có bug logic trước khi bật EC2.

### Bước 4 — Sửa lỗi LaTeX & Đóng khung ISSTA (P1-1..P1-7, P3-1)
1. Sửa ngay toàn bộ lỗi văn bản/tài liệu tham khảo đã liệt kê ở P1-1 đến P1-7 (`theory.tex`, `method.tex`, `experiments.tex`, `references_verified.bib`).
2. Cập nhật khung **ISSTA** trên `paper/main.tex` và các file `paper/sections/*.tex`:
   - Cập nhật `CCS Concepts` & `keywords` về Software Verification/Testing, Runtime Verification, Cyber-Physical Systems.
   - Chỉnh `Abstract`, `Introduction`, `Conclusion` nhấn mạnh bài toán kiểm chứng thời gian chạy bất kỳ lúc nào cho phần mềm điều khiển RL/CPS.
   - Trong `discussion.tex`: bổ sung tiểu mục **`\subsection{Threats to Validity}`** (Internal, External, Construct) và cập nhật đoạn model error phản ánh kết quả `Tempered LR-Mix`.
   - Trong `experiments.tex`: thay nội dung `§8.7` và bỏ `Table 6` placeholder sau khi có `rq6_rows.tex` thật từ EC2; bổ sung báo cáo runtime latency (ms/step).
   - Xóa các ghi chú chưa chạy và kiểm tra biên dịch `latexmk -pdf` không lỗi, kiểm tra tổng số trang thân bài theo CFP ISSTA.

---

## Phần 4 — Prompt Copy-Paste cho AI Coding Agent

```text
Read `PHASE2_EXECUTION_SPEC.md` carefully and execute Step 1, Step 2, Step 3, and the non-result parts of Step 4 (all P0, P1, P2 code/tests/LaTeX fixes that do NOT require EC2 GPU results yet).

Strict rules:
1. Restore the canonical `src/stealth_emonitor/` package layout and cleanly merge the useful upgrades (TemperedLRMix, RatioPAC, PACCalibrator, real BehaviorGuard, real CUSUM-TD, latency measurement) into `src/stealth_emonitor/`. Remove duplicate/conflicting `src/certs`, `src/monitors`, `src/eval`, `src/envs/chain_grid.py`, `configs/issta_full_matrix.yaml`, `scripts/run_preflight_cpu.py`.
2. DO NOT alter the original definitions of DAB (gamma=0.92, U=100), CC-Mix (|G|=8), U-L/T-L, Direct, or simulation RNG consumption for RQ1-RQ5.
3. Implement RQ6 stages 2-5 (`fit_certificate`, `rl_attacks`, real `BehaviorGuard` & `CUSUM-TD`, `Ratio-PAC`, `tables_rq6`) with CPU-runnable mock-env unit tests in `tests/test_rq6_components.py`, and add `scripts/run_rq6_ec2.sh` (LF line endings, `MUJOCO_GL=egl`, `OMP_NUM_THREADS=1`, resumable checkpoints).
4. Fix P1-1..P1-7 in `paper/` (`theory.tex` "two assumptions", `experiments.tex` 259->258, 4-decimal RQ1 formatting in `export_paper_data.py`, Nav-2D LR-Mix explanation in RQ3, `method.tex` lambda_0 note, remove internal note from `kneissl2026anchor` in `references_verified.bib`) and prepare the ISSTA reframing + Threats to Validity subsection, while leaving RQ6 table numbers strictly wired to `tables/rq6_rows.tex` (DO NOT fabricate RQ6 results).
5. Run `pip install -e ".[dev]"`, `pytest -v`, `python -m stealth_emonitor theory-checks`, and `python scripts/run_synthetic_demo.py --config configs/synthetic_demo.yaml`. Save a concise `FIX_CHANGELOG.md` listing every changed file and command output.
```
