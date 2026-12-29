# TODO: Sửa bài báo cho ISSTA (_Stealth Has a Price_)

Tài liệu theo dõi tiến độ sửa lỗi dựa trên `issta_revision_guide.md`. Hoàn thành theo đúng thứ tự **Phase 1 → Phase 2 → Phase 3**.

---

## Phase 1: Kiểm tra Log, Chứng minh & Chạy bổ sung (Làm trước khi sửa văn bản)

### 1.1. Kiểm tra tính nhất quán toán học & code

- [x] **Definition 4.3 (p. 4):** Đối chiếu điều kiện thắng của attacker (`T >= \tau` cho non-pre-empted vs. `T > \tau` cho silent) với toàn bộ chứng minh ở Appendix A và code trong `stealth_emonitor`. _(Verified against `simulation.py::premax_tau` checking strict `< tau` and Appendix A proofs.)_
- [x] **Algorithm 2 & Theorem 6.6 (pp. 5, 7, 13):** Kiểm tra trong code `CC-Mix` cách xử lý khi `1 + \lambda_j D <= 0` hoặc `1 + \rho r <= 0` (tránh `NaN` khi `log(0)`). Xác nhận lưới `G` dùng trong Table 2 và Table 5(a) có giống hệt nhau không. _(Verified `_TINY=1e-300` clamp before `np.log` in `monitors.py`; Table 2 uses `|G|=8` (`j=0..4`, `R={1, 1/2, 1/4}`), matching `|G|=8` in Table 5(a) while `|G|=1` in Table 5(a) uses `\lambda_0=1/\kappa_-`.)_

### 1.2. Xuất lại số liệu từ Log (Không cần chạy lại mô phỏng)

- [x] **Table 4 (p. 12 — RQ4 Triggers):** Kiểm tra `scripts/export_tables.py` (`src/stealth_emonitor/experiments/export_paper_data.py::tables_rq4`) và `outputs/rq4/rq4_trigger_delay.csv`:
  - [x] Xác nhận mẫu số chính xác của cột `Det.` và cột `Pre`.
  - [x] Xuất thêm `mean ± std` (qua 3 seeds) cho `FA`, `Det.`, `Pre`.
  - [x] Xuất thêm `median [IQR]` và số lượng mẫu phát hiện `n` cho cột `delay` (đánh dấu `*` nếu `n < 20`, ví dụ `e-SR` ở mức `0.4%`, `DAB`/`CC-Mix` ở Nav-2D).

### 1.3. Chạy bổ sung nhẹ (Khuyến nghị — Option A)

- [x] **Table 6 (p. 14 — RQ6 Safety-Gymnasium):** _(Áp dụng **Option B** — không chạy lại GPU: giữ nguyên số liệu `rq6_safety_gym.csv`, giải thích rõ trong §7.6 rằng `ccmix_line2_frac <= 0.010` và drift dương $\eta_{\mathrm{PAC}} \gg \hat{\varepsilon}$ khiến `CC-Mix-clip` vẫn chịu `100%` FA.)_

### 1.4. Kiểm tra tài liệu tham khảo

- [x] **References (pp. 19–21):** Xác minh lại toàn bộ các mã arXiv năm 2026 (`2610.27726`, `2610.19701`, `2602.23526`, `2607.27933`, `2610.18948`, `2610.23746`, `2605.05545`) và thông tin hội nghị/xuất bản (`references_verified.bib`, 0 missing / 0 uncited).

---

## Phase 2: Vá lỗi kỹ thuật, Bảng biểu & Văn bản (LaTeX)

### 2.1. Vá lỗi P0 (Bắt buộc)

- [x] **P0-1 — Sửa Definition 4.3 (p. 4):** Đổi `T > \tau` thành `T \ge \tau` trong điều kiện thắng của attacker; phân biệt rõ 3 trường hợp: pre-empted ($T < \tau$), caught-at-violation ($T = \tau$), và silent ($T > \tau$).
- [x] **P0-2 — Sửa Algorithm 2 (p. 5):** Thêm nhánh `else -\infty` khi `1 + \lambda_j D <= 0` (line 4) và `1 + \rho r <= 0` (line 6), kèm chú thích `logmeanexp` coi $e^{-\infty} = 0$.
- [x] **P0-3 — Bổ sung định nghĩa ở Section 5.2 (p. 5–6):**
  - [x] Thêm đoạn mô tả ngắn về `BehaviorGuard` [47] (cách khớp phân phối hành động chuẩn và ngưỡng $1-\alpha$).
  - [x] Thêm đoạn mô tả ngắn về `CC-Mix-clip` (cắt increment tại $\max(D_t, -\kappa_-)$).
- [x] **P0-4 — Cập nhật Table 4 (p. 12):** Thay điểm ước lượng bằng `mean ± std`, ghi rõ mẫu số của `FA`, `Det.`, `Pre` trong caption, và đánh dấu `*` cho các ô `delay` có `< 20` lần phát hiện.

### 2.2. Sửa các Bảng & Hình khác

- [x] **Table 2 (p. 11):** Thêm đường kẻ ngang tách nhóm model-free (`Direct`, `DAB`, `U-L`, `T-L`, `CC-Mix`) với nhóm model-based (`LR-Mix`); ghi chú trong caption rằng `LR-Mix` dùng $K=3$ kernel chứa sẵn các luật tấn công đánh giá.
- [x] **Table 5(a) (p. 13):** Đổi nhãn `|G|=1` thành `|G|=1 (\lambda_0 = 1/\kappa_-)` để phân biệt với Figure 4(b).
- [x] **Table 6 (p. 14):** Thay các ô catch ở các dòng có `FA = 100%` (`Direct†`, `CC-Mix-8†`) bằng `---` kèm chú thích _"vacuous catch omitted (---) where nominal FA = 100% violates \alpha = 0.05"_.
- [x] **Figure 4 (p. 10):**
  - [x] Fig. 4(a): Thêm đường đứt nét dọc tại $\epsilon/\alpha = 1$.
  - [x] Fig. 4(b): Ghi rõ trong caption `\lambda = 1/(2\kappa_-), |G|=1, \Theta = 0.050`.
- [x] **Table 7 / Appendix B (p. 18):** Bổ sung các dòng thông số cho `LQR2D` và `Safety-Gymnasium PPO` (số chiều trạng thái, số seeds × episodes, horizon $H$, $\hat{\epsilon}/\eta_{\mathrm{PAC}}$).

### 2.3. Tinh chỉnh văn bản & Chính sách ISSTA

- [x] **Abstract & §1 Contributions (pp. 1–2):** Cập nhật gắn kết quả catch với tỷ lệ FA ($\alpha=5\%$) và độ trễ trung vị (`258.5`), rút gọn phần Data.
- [x] **§7.4 (p. 12):** Sửa câu mô tả `Direct` trên Nav-2D để tách bạch `Det.` (`20.0%`–`38.4%`) và `Pre` (`33.6%`–`68.0%`).
- [x] **§9.1 Threats to Validity (p. 15):** Thay bằng bản nâng cấp 4 mục (Internal, External, Construct, Conclusion Validity) đã bổ sung ý về oracle-kernel của `LR-Mix` và giới hạn 3 seeds.
- [x] **Data and Artifact Availability (p. 19):** Bổ sung thông tin môi trường (`Python >= 3.11` / `pyproject.toml`, `Python 3.10 + CUDA/MuJoCo EGL` / `requirements-rq6.txt`, thời gian chạy) và placeholder Zenodo DOI.
- [x] **Dọn sạch tên file/tham số code khỏi phần thân bài:**
  - [x] Xóa `rq3_ccmix_ext.csv` ở caption Table 3 (p. 12) → chuyển xuống Appendix C.
  - [x] Xóa `outputs/lqr2d/` ở §7.6 (p. 13) → chuyển xuống Appendix C.
  - [x] Thay `true_prob=None` ở Table 5 & §7.5 (p. 13) bằng _"oracle-free TV-ball tempering"_ → chuyển tên tham số xuống Appendix C.

---

## Phase 3: Kiểm tra cuối cùng trước khi nộp

- [x] **Kiểm tra số trang:** Thân bài + Ethics + Appendices A–C nằm gọn trong **18 trang** (đáp ứng giới hạn nghiêm ngặt $\le 18$ trang của ISSTA 2027 trong `ISSTA_2027_Submission_Checklist.md`, `Data Availability` và `References` ở trang 19–21).
- [x] **Kiểm tra biên dịch LaTeX:** 0 lỗi biên dịch, 0 lỗi `??` (undefined reference/citation), 0 cảnh báo `Overfull \hbox`, running header không đè chữ.
- [x] **Kiểm tra ẩn danh (Double-Blind):** Đã rà soát PDF, metadata PDF và gói artifact `review_package_for_neon/supplementary_artifacts.zip` (224 files) — không lộ tên tác giả, trường/viện, URL GitHub cá nhân hay thông tin EC2.
