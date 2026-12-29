# ISSTA Revision Execution Checklist: Stealth Has a Price

Danh sách kiểm tra theo thứ tự phụ thuộc (Dependency-Ordered) để hoàn thiện bản thảo *Stealth Has a Price: Certificate-Calibrated e-Monitors against Adaptive Attackers* cho ISSTA.

---

## Phase 1 · Kiểm tra Log, Chứng minh & Hiệu chuẩn cục bộ (Trước khi sửa văn bản)

- [ ] **Xác minh số liệu `LQR-cosh starve-DAB`** (`outputs/rq3/rq3_ccmix_ext.csv`)
  - *Tiêu chí nghiệm thu:* Xác nhận `CC-Mix = 0.3 ± 0.3%` và `U-L = 5.6 ± 1.0%` để sửa lỗi trích dẫn nhầm trong §7.4.
- [ ] **Tách tập 2 seed hợp lệ của `PointGoal`** (`outputs/rq6/rq6_safety_gym.csv`)
  - *Tiêu chí nghiệm thu:* Tính lại mean ± std trên seeds `{0, 2}`, tách riêng seed 1 ($\min_{x \in \mathcal{U}} V_\phi(x) = 0.47 < 1.0$) nhằm phân biệt lỗi tổng hợp certificate với lỗi monitor.
- [ ] **Xác minh định nghĩa sự kiện `Det.` trong Table 4** (`outputs/rq4/`)
  - *Tiêu chí nghiệm thu:* Xác nhận biểu thức logic chính xác cho `Det.` trên Nav-2D $\theta=16$ (`38.4%`) so với `Pre` (`68.0%`) và `viol.` (`38%`).
- [ ] **Kiểm tra edge case `V(x_{t-1}) == 0`** (`stealth_emonitor`)
  - *Tiêu chí nghiệm thu:* Kiểm tra xem trường hợp $V(x_{t-1}) = 0 \land D > 0$ có từng xảy ra trong các lần chạy RQ1–RQ6 hay không.
- [ ] **Xác nhận thông số phần cứng & phạm vi đo latency** (Table 6 & Table 7)
  - *Tiêu chí nghiệm thu:* Ghi rõ model CPU/GPU, RAM, OS/CUDA và xác nhận mục `end-to-end` latency đã bao gồm bước forward pass của $V_\phi(x_t)$ hay chưa.

---

## Phase 2 · Vá Thuật toán, Tính chặt chẽ (Soundness) & Nội dung

- [ ] **Vá Algorithm 2, dòng 6** (tr. 5)
  - *Tiêu chí nghiệm thu:* Khi $V(x_{t-1}) = 0 \land D > 0$ phải trả về `ALARM` ngay lập tức (thay vì gán `r <- 0`); chỉ gán `r <- 0` khi $V(x_{t-1}) = 0 \land D = 0$.
- [ ] **Bổ sung giới hạn tính hợp lệ cho `CC-Mix-clip`** (tr. 6 §5.2; tr. 13 §7.6; tr. 15 §9)
  - *Tiêu chí nghiệm thu:* Nêu rõ one-sided clipping ($\max(D_t, -\kappa_-)$) là một nới lỏng thực nghiệm (empirical relaxation) và không kế thừa trực tiếp cận trên level-$\alpha$ của Theorem 6.6 nếu không trừ tail-expectation offset $\delta_{\text{tail}}$ (hoặc chạy lại LQR2D trong ~18 giây trên CPU với $\tilde{D}_t - \delta_{\text{tail}}$).
- [ ] **Sửa lỗi số liệu `≤ 5.6%` → `0.3 ± 0.3%` trong §7.4** (tr. 12, dòng 569)
  - *Tiêu chí nghiệm thu:* Văn bản khớp hoàn toàn với Table 3 (`CC-Mix = 0.3 ± 0.3%`, tất cả model-free monitors `≤ 5.6%`).
- [ ] **Chuẩn hóa cách diễn đạt cho các tấn công quan sát (PGD/Illus.) trong RQ6** (tr. 14, §7.6 & Table 6)
  - *Tiêu chí nghiệm thu:* Ghi rõ `PGD 0.05/0.1` và `Illus. 0.1/0.3` chỉ làm thay đổi tỷ lệ vi phạm $\Delta\text{viol.} \le 2.0\text{ pp}$ (tác động thấp), tránh gây hiểu nhầm rằng tỷ lệ bắt thấp là do monitor thất bại trên tấn công nguy hiểm.
- [ ] **Cập nhật chú thích (caption) của Table 3, Table 4 và Table 6** (tr. 12, 14)
  - *Tiêu chí nghiệm thu:*
    - Table 3: Nêu rõ kiểm định Fisher exact (Holm-corrected) tính trên tổng số quỹ đạo ($n=3,000$), bổ sung CI 95% hoặc Mann-Whitney U / $\hat{A}_{12}$ nếu có.
    - Table 4: Ghi rõ công thức sự kiện của `Det.` và `Pre`.
    - Table 6: Tách/chú thích tập 2 seed hợp lệ của `PointGoal` và ghi rõ phạm vi đo `update` vs. `end-to-end` latency + phần cứng.
- [ ] **Bổ sung 2 ý vào §9.1 Threats to Validity** (tr. 15)
  - *Tiêu chí nghiệm thu:* Thêm giới hạn tác động của PGD/Illus. vào *Construct Validity*, và thêm lưu ý về `CC-Mix-clip` + `PointGoal` seed 1 vào *Internal Validity*.
- [ ] **Cập nhật thông số phần cứng vào mục Data Availability** (tr. 19)
  - *Tiêu chí nghiệm thu:* Đầy đủ cấu hình CPU/GPU/CUDA tương ứng với thời gian chạy trong Table 7.

---

## Phase 3 · Tùy chọn nâng cao (Không bắt buộc nhưng tăng điểm ISSTA)

- [ ] **Tăng số seed cho các chuỗi Markov chính xác (RQ2–RQ4)** (từ 3 lên 10 seeds, mất $<15$ phút trên CPU) và bổ sung kiểm định Mann-Whitney U + effect size $\hat{A}_{12}$.
- [ ] **Chạy lại `CC-Mix-clip` trên LQR2D có trừ $\delta_{\text{tail}}$** (mất ~18 giây trên CPU) để khôi phục bảo đảm lý thuyết.

---

## Phase 4 · Kiểm tra cuối trước khi nộp bài

- [ ] **Xóa sạch metadata của file PDF** (`pdfinfo main.pdf`)
  - *Tiêu chí nghiệm thu:* Không còn thông tin Author/Creator/Institution; đảm bảo ẩn danh 100% (double-blind).
- [ ] **Kiểm tra giới hạn số trang ISSTA**
  - *Tiêu chí nghiệm thu:* Tổng số trang phần chính (không tính References) $\le 20$ trang theo chuẩn `acmsmall`.
- [ ] **Biên dịch lại LaTeX và rà soát chéo**
  - *Tiêu chí nghiệm thu:* Không còn cảnh báo `??` (undefined references/citations), mọi số liệu giữa Abstract, Intro, Body và Tables đều khớp nhau.