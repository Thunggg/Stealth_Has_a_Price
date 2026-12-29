# TODO: Sửa bài báo ISSTA — *Stealth Has a Price*

Danh sách công việc theo thứ tự ưu tiên để xử lý toàn bộ các lỗi P0 (chặn nhận bài), sửa bảng biểu/hình vẽ, và hoàn thiện artifact nộp ISSTA '27.

---

## Phase 1: Kiểm tra Log, Code & Chứng minh (Làm trước khi sửa LaTeX)

- [x] **P0-1 · Kiểm tra công thức `TemperedLRMix` trong code** (`pp. 5–6, 13, 18`)
  - Mở `stealth_emonitor` kiểm tra chính xác công thức tính offset mỗi bước trong `TemperedLRMix(true_prob=None)`. *(Đã xác minh `tv_tempering_kappa` phụ thuộc trạng thái $\kappa_{\text{TV}}^{(k)}(x)$ tại `monitors.py:149-165` và `lqr2d.py:72-96`)*
  - Kiểm chứng xem điều kiện supermartingale $\mathbb{E}_{P'}[e^{r_s^{(k)}} \mid \mathcal{F}_{s-1}] \le 1$ có đúng với mức nhiễu 5%–20% ở Table 5(c) và LQR2D không.
  - Nếu code đang dùng hằng số $\kappa_{\text{step}}$ theo KL/TV (sai toán học), cập nhật sang TV-ball normalizer phụ thuộc trạng thái $\kappa_{\text{step}}^{(k)}(x)$ và chạy lại Table 5(c) + LQR2D. *(Không cần chạy lại do code đã dùng $\kappa_{\text{TV}}^{(k)}(x)$)*
  - Ghi lại giá trị $\delta$ chính xác dùng trong Table 5(c). *(`0.00000, 0.002365, 0.004731, 0.009462` từ `outputs/rq5/rq5_ablations.csv`)*

- [x] **P0-2 · Đối chiếu `Algorithm 2`, `CC-Mix-w` và `Ratio-CUSUM` trong code** (`pp. 5–6, 12–13`)
  - Xác nhận code `CC-Mix` / `CC-Mix-w` đang tách biệt prior weights $\pi_g$ và log-wealth $\ell_g$ bằng `logsumexp(\log \pi_g + \ell_g)` (không dùng `logmeanexp`). *(Đã xác minh tại `monitors.py:31-37`)*
  - Xác nhận `Ratio-CUSUM` dùng episode horizon $H$ thay vì calibration size $n=400$ cho tham số $n_{\text{cal}}$. *(Đã xác minh `run_lqr2d.py:56` và `run_rq6.py:403`: `n_cal=H` = 120 / 500)*

- [x] **P0-3 · Tách lại metric `Det.` và `Pre-delay` từ log RQ4 (`Table 4`)** (`p. 12`)
  - Xác nhận `Det.` là $\mathbb{P}_{\mathbb{Q}}(\nu \le T \le H)$ (không phải $T \ge \nu$).
  - Tính riêng `Pre-delay` (median [IQR] của $T - \nu$ chỉ trên các run $\nu \le T < \tau$) để tách khỏi các alarm tầm thường tại $T = \tau$ của `Direct` trên Nav-2D. *(Đã thêm `pre_delay_median` & `n_pre` vào `metrics.py` và chạy lại CPU `configs/rq4.yaml`)*

- [x] **P0-4 · Tính lại 5-seed $t$-CI cho `LQR2D` và lấy Holm family size $m$ (`Table 3`)** (`pp. 12, 14–16`)
  - Lấy 5 giá trị catch rate theo từng seed của `Ratio-Emp` từ `outputs/lqr2d/lqr2d_results.csv`, tính lại 95% $t$-CI cấp seed (kiểm tra khoảng `[58.7%, 88.7%]`) thay cho pooled CP CI `[71.6%, 75.5%]`. *(Đã tính từ 5 seed: mean `73.7%`, sd `12.1%`, 95% $t$-CI `[58.7%, 88.7%]`)*
  - Ghi lại chính xác số phép kiểm định $m$ trong Holm-Bonferroni và mẫu số violation của từng monitor trong Table 3. *(Holm $m=10$, `n=633` Nav-2D, `n=1,874` LQR)*

- [x] **P0-5 · Đối soát toàn bộ số liệu `Table 6` (Safety-Gymnasium PPO)** (`pp. 14, 19`)
  - Kiểm tra lại `outputs/rq6/rq6_safety_gym.csv` để sửa lỗi làm tròn trên PointGoal (`26.8%` vs `26.7%` và `-0.0` ở `Illus. 0.3`; kiểm tra `Δviol.` của `PGD 0.1` và `Illus. 0.1`).
  - Trích xuất độ trễ **End-to-End (`E2E p50/p99`)** theo từng monitor (bao gồm forward pass của $V_\phi$ / critic) và số liệu FA của `CC-Mix-clip`.
  - Xác nhận tên GPU (`NVIDIA A10G`, `scripts/run_rq6_ec2.sh`) và kiểm tra lại chuỗi phiên bản ghi trong `outputs/rq6/run_record.json` (`python: "3.10.22"`, `torch: "2.14.1"`, `gymnasium: "0.28.1"`, `stable-baselines3: "2.3.2"` — khớp nguyên văn log thực nghiệm, không sửa CSV thô).

---

## Phase 2: Vá Lý thuyết, Chứng minh & Thuật toán (LaTeX)

- [x] **Sửa §5.2 và thêm chứng minh vào Appendix A.4 cho `TemperedLRMix`**
  - Thay câu mô tả sai về hằng số KL/TV bằng công thức TV-ball normalizer $\kappa_{\text{step}}^{(k)}(x)$ (hoặc điều kiện Rényi-$\infty$ nếu dùng hằng số).
  - Thêm chứng minh ngắn (6 dòng) trong `supplementary_proofs.tex` (Appendix A.4) rằng $\mathbb{E}_{P'}[e^{r_s^{(k)}} \mid \mathcal{F}_{s-1}] \le 1$.

- [x] **Sửa `Algorithm 2`, `Theorem 6.6(c)`, `Corollary 6.7` và `Appendix A.6–A.7`**
  - Viết lại `Algorithm 2` dùng biến trạng thái log-wealth $\ell_g$ (khởi tạo 0), prior weights $\pi_g$, và `logsumexp`.
  - Tổng quát hóa `Theorem 6.6(c)` và `Corollary 6.7` từ $-\log|G|$ sang $+\log \pi_g$ và $\Theta_j(\pi_j) = (\lambda_j(c-\varepsilon) - \log(1/(\pi_j\alpha)))/\lambda_j^2$.
  - Định nghĩa rõ $n_{\text{cal}} := H$ trong §5.2.

---

## Phase 3: Thiết kế lại Bảng biểu, Hình vẽ & Hiệu chỉnh Claim

- [x] **P0-6 · Sửa lỗi font siêu nhỏ ở `Tables 3, 4, 5, 7`** (`pp. 12–13, 18`)
  - Xếp dọc `Table 3` và `Table 4` thành 2 bảng full-width (`\footnotesize` / $\ge 8\text{ pt}$) thay vì đặt cạnh nhau (`5.5 pt`).
  - Tách `Table 7` thành 2 bảng con `Table 7(a)` (Environments, dynamics, and certificate parameters) và `Table 7(b)` (Horizons, budgets, nominal outcomes, attack suites, and runtimes) trong cùng float ở cỡ chữ `8 pt`.
  - Đảm bảo không còn bảng nào có cỡ chữ `< 7.5 pt`.

- [x] **Cập nhật nội dung `Table 4` và `Table 6`**
  - `Table 4`: sửa caption `Det.` thành $\mathbb{P}_{\mathbb{Q}}(\nu \le T \le H)$, thêm cột `Pre-delay`, thêm footnote giải thích `Direct` báo động tại $T=\tau$ trên Nav-2D.
  - `Table 6`: thêm dòng `CC-Mix-clip` (`100.0%` FA do `nom_ccmix_line2_frac=0.000`), thêm cột `Upd. p50/p99` & `E2E p50/p99 (ms)`, tách dòng `Seed 1` thành hàng full-width riêng, xóa `-0.0`, thêm tên GPU và giải thích cơ chế `Ratio-Emp` tụt về $\le 2.8\%$ do $\eta_{\text{cal}} \gg \hat{\varepsilon}$.

- [x] **Cập nhật `Abstract`, `§1 Contributions`, `§7.6`, `§9.1 Threats` và `§10 Conclusion`**
  - Áp dụng bản viết lại Abstract & Contributions đã hiệu chỉnh claim (nêu rõ cả update latency và E2E latency; định vị RQ6 là scaling & failure-mode diagnostic).
  - Thay §9.1 bằng bản Threats to Validity 4 phần (Construct, Internal, External, Conclusion) đã tách rõ thống kê fixed-chain vs. multi-seed neural RL.
  - Bỏ việc lặp lại 3 lần lý do thiếu benchmark `Building`/`Tanks` (chỉ nêu 1 lần gọn gàng ở §9.1 External Validity).

- [x] **Tinh chỉnh `Figures 1, 3, 4`**
  - `Fig. 1(b)`: thêm ghi chú về điều kiện $\mathrm{QV} \ge \Theta(\pi_j), \log\frac{1}{\pi_g}$.
  - `Fig. 3(d)`: thêm nhãn đơn vị `nats` cho color-bar và đánh dấu ô xuất phát $x_0=(0,0)$.
  - `Fig. 4(a)–(b)`: ghi rõ mốc $\kappa_{\mathcal{U}}$ (`0.048`, `0.515`) trên panel (a) và chú thích `907/907` / mốc $|G|=8$ ($\Theta_8=0.019$) trên panel (b).

---

## Phase 4: Kiểm tra Format ISSTA, Ẩn danh & Đóng gói Artifact

- [x] **Kiểm tra giới hạn trang ISSTA '27**
  - Xác nhận giới hạn trang `<= 18` trang (Main Body + Ethics + Appendices; không tính `Data Availability` và `References` per `ISSTA_2027_Submission_Checklist.md`).
  - Chuyển toàn bộ chứng minh chi tiết sang file Supplementary PDF ẩn danh (`paper/supplementary_proofs.pdf`, 3 trang), giữ lại proof sketches ở §6 — `main.pdf` hiện 20 trang tổng (Body + Ethics + Appendices A–B nằm gọn trong 18 trang, 0 error, 0 overfull).

- [x] **Xóa metadata & vệ sinh Artifact (Double-Blind)**
  - Thêm `\pdfinfoomitdate=1 \pdfsuppressptexinfo=-1 \pdftrailerid{}` vào preamble LaTeX và scrub metadata via `pypdf`.
  - Kiểm tra metadata `main.pdf` & `supplementary_proofs.pdf`: trống hoàn toàn (`Author`, `Creator`, `Producer`, `CreationDate`, `ModDate`).
  - Đổi `scripts/run_all_ec2.sh` $\to$ `scripts/run_all_markov.sh` (xóa `run_all_ec2.sh`) và cập nhật mục `Data Availability` (trang 18).
  - Xác nhận qua tìm kiếm web (`search_web`) rằng chưa có package/repo `stealth_emonitor` công khai trên GitHub/PyPI.
  - Chạy `python scripts/run_synthetic_demo.py` (pass, exit 0; đã xóa `outputs/synthetic_demo` sau test) và `python -m pytest -rs tests/` (`79 passed, 1 skipped` ở `test_rq6_components.py:259` do env local không cài `torch`).