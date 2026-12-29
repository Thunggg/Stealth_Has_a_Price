# ISSTA Revision Execution Checklist: Stealth Has a Price

Danh sách kiểm tra theo thứ tự phụ thuộc (Dependency-Ordered) để hoàn thiện bản thảo *Stealth Has a Price: Certificate-Calibrated e-Monitors against Adaptive Attackers* cho ISSTA.

---

## Phase 1 · Kiểm tra Log, Chứng minh & Hiệu chuẩn cục bộ (Trước khi sửa văn bản)

- [x] **Xác minh số liệu `LQR-cosh starve-DAB`** (`outputs/rq3/rq3_adaptive.csv`)
  - *Kết quả:* `CC-Mix-8 = 0.3 ± 0.3%`, `U-L = 5.6 ± 1.0%`, `T-L = 2.1 ± 0.7%`, `DAB = 0.0 ± 0.0%`, `Direct = 0.0 ± 0.0%`. Đã sửa lỗi trích dẫn nhầm `≤ 5.6%` trong `§7.4`.
- [x] **Tách tập 2 seed hợp lệ của `PointGoal`** (`outputs/rq6/rq6_safety_gym.csv`)
  - *Kết quả:* Trên seeds `{0, 2}` (`min_V_unsafe ∈ {2.03, 1.08}`), `Ratio-Emp`: `2.0 ± 1.4%` FA / `2.1%` Trig.; `BehaviorGuard`: `3.2 ± 1.8%` FA / `30.9 ± 22.6%` Trig.; `Direct`/`CC-Mix-8` vẫn `100%` FA.
- [x] **Xác minh định nghĩa sự kiện `Det.` trong Table 4** (`src/stealth_emonitor/metrics/metrics.py`, `outputs/rq4/`)
  - *Kết quả:* `Det. = P_Q(T >= nu)` tính trên toàn bộ $B$ chạy (bao gồm báo động tại/sau $\tau$), còn `Pre = Q(T < tau | tau < inf)` chỉ tính vi phạm bị chặn trước nghiêm ngặt. Trên Nav-2D $\theta=16$, `Direct` đạt ngưỡng $1/\alpha$ trước hoặc tại $\tau$ trên mọi lần vi phạm (`Det. = viol_rate = 38.4%`, `Pre = 68.0%`).
- [x] **Kiểm tra edge case `V(x_{t-1}) == 0`** (`src/stealth_emonitor/methods/monitors.py`, `envs/chains.py`)
  - *Kết quả:* Trên toàn bộ trạng thái không hấp thụ an toàn của Nav-2D ($\min V = 3.65\times 10^{-27}$), Nav-3D ($\min V = 7.36\times 10^{-15}$), LQR ($\min V = 5.58\times 10^{-3}$) và mạng neural `softplus`, chưa từng xảy ra $V(x_{t-1})=0 \land D>0$. Đã vá cả code `CCMix.update` lẫn `Algorithm 2` để trả `ALARM` ngay khi $V(x_{t-1})=0 \land D>0$.
- [x] **Xác nhận thông số phần cứng & phạm vi đo latency** (`run_rq6.py`, Table 6, Table 7, `Data Availability`)
  - *Kết quả:* Bảng Table 6 đo thuần `monitor.update()`; `end-to-end` (`0.024–0.241 / 0.046–0.341 ms`) cộng thêm forward pass của $V_\phi(x_t)$ (hoặc critic cho `CUSUM-TD`, `+0` cho `BehaviorGuard`). Đã bổ sung CPU `8-core AMD Ryzen 7 6800H / 16 GB RAM` và `Python 3.10.22 + PyTorch 2.14.1 CUDA / MuJoCo EGL`.

---

## Phase 2 · Vá Thuật toán, Tính chặt chẽ (Soundness) & Nội dung

- [x] **Vá Algorithm 2, dòng 6–9** (`paper/sections/method.tex`, `src/stealth_emonitor/methods/monitors.py`, `tests/test_methods.py`)
  - *Kết quả:* Khi $V(x_{t-1}) = 0 \land D > 0$ trả về `ALARM` ngay; chỉ gán `r <- 0` khi $V(x_{t-1}) = 0 \land D = 0$.
- [x] **Bổ sung giới hạn tính hợp lệ cho `CC-Mix-clip`** (`§5.2`, `§7.6`, `§9.1 Internal Validity`)
  - *Kết quả:* Đã nêu rõ one-sided clipping ($\max(D_t, -\kappa_-)$) là nới lỏng thực nghiệm và không kế thừa trực tiếp mức $\alpha$ của Theorem 6.6 nếu không trừ tail-expectation offset $\delta_{\mathrm{tail}} := \mathbb{E}_{\mathbb{P}}[(\kappa_- + D_t)^- \mid \mathcal{F}_{t-1}] > 0$.
- [x] **Sửa lỗi số liệu `≤ 5.6%` → `0.3 ± 0.3%` trong `§7.4`** (`paper/sections/experiments.tex`)
  - *Kết quả:* Văn bản ghi chính xác `to 0.3 ± 0.3% on LQR-cosh starve-DAB (all model-free monitors <= 5.6%)`.
- [x] **Chuẩn hóa cách diễn đạt cho các tấn công quan sát (PGD/Illus.) trong RQ6** (`§7.6`, Table 6, `§9.1 Construct Validity`)
  - *Kết quả:* Nêu rõ `PGD 0.05/0.1` và `Illus. 0.1/0.3` chỉ dịch chuyển tỷ lệ vi phạm $\Delta\mathrm{viol.} \le 2.0\text{ pp}$ (tác động yếu lên chính sách PPO), nên catch thấp phản ánh mức độ tác động yếu thay vì lỗi của monitor trên tấn công nguy hiểm.
- [x] **Cập nhật chú thích (caption) của Table 3, Table 4 và Table 6** (`paper/sections/experiments.tex`)
  - *Kết quả:* Table 3 ghi rõ Fisher exact Holm-corrected trên $n=3{,}000$ quỹ đạo gộp + 95% CP CI; Table 4 ghi rõ biểu thức sự kiện `Det.` và `Pre`; Table 6 tách kết quả valid 2-seed `{0, 2}` của `PointGoal` và ghi rõ phạm vi đo `monitor.update()` vs.\ `end-to-end` + cấu hình GPU.
- [x] **Bổ sung 2 ý vào `§9.1 Threats to Validity`** (`paper/sections/discussion.tex`)
  - *Kết quả:* Bổ sung tác động yếu của `PGD`/`Illus.` vào *Construct*, và lưu ý `CC-Mix-clip` (bỏ $\delta_{\mathrm{tail}}$) + tách `PointGoal` seed 1 vào *Internal*.
- [x] **Cập nhật thông số phần cứng vào mục `Data Availability`** (`paper/sections/data_availability.tex`)
  - *Kết quả:* Đầy đủ cấu hình CPU/RAM và node GPU CUDA (`Python 3.10.22 / PyTorch 2.14.1`).

---

## Phase 3 · Tùy chọn nâng cao (Không bắt buộc — Giữ nguyên dữ liệu 3-seed / LQR2D đã kiểm chứng)

- [ ] **Tăng số seed cho các chuỗi Markov chính xác (RQ2–RQ4)** *(Tùy chọn bỏ qua để giữ nguyên toàn bộ bảng số liệu 3-seed đã đối khớp và kiểm định Fisher/CP CI)*
- [ ] **Chạy lại `CC-Mix-clip` trên LQR2D có trừ $\delta_{\mathrm{tail}}$** *(Tùy chọn bỏ qua vì đã ghi rõ giới hạn lý thuyết $\delta_{\mathrm{tail}}$ theo Phase 2 mà vẫn giữ nguyên `lqr2d_results.csv`)*

---

## Phase 4 · Kiểm tra cuối trước khi nộp bài

- [x] **Xóa sạch metadata của file PDF** (`pdfinfo paper/main.pdf`)
  - *Kết quả:* Đã xóa trắng `Author`, `Creator`, `Producer`, `Subject`, `Keywords` và XMP `Metadata Stream` (`Metadata Stream: no`).
- [x] **Kiểm tra giới hạn số trang ISSTA**
  - *Kết quả:* Tổng **21 trang** (`486 x 720 pts` chuẩn `acmsmall`); phần chính + Ethics + Appendices A–C kết thúc gọn trong **trang 18** ($\le 18$ trang chuẩn ISSTA 2027), `References` ở trang 19–21.
- [x] **Biên dịch lại LaTeX, đồng bộ gói nộp và chạy test**
  - *Kết quả:* `0` lỗi biên dịch, `0` undefined references/citations, `0` `Overfull \hbox`; đã đồng bộ `review_package_for_neon/` và chạy `pytest` thành công.
