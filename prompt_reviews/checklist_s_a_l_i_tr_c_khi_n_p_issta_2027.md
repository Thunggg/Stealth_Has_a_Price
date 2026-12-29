# Checklist Sửa Lỗi Trước Khi Nộp — `stealth-emonitor` (ISSTA 2027)

> **Mục tiêu:** Xử lý dứt điểm các lỗi chặn **Desk-Reject / Reject** (`C1`, `C2`, `M1`, `M2`, `M4`) để đưa bài từ mức *Weak Reject (2.5)* lên *Borderline / Accept (3.5–4.0)*.

---

## 1. MUST-FIX (Bắt buộc sửa trước khi nộp)

### [C1] Template & Giới hạn số trang (Nguy cơ Desk-Reject)
- [x] Kiểm tra lại CFP chính thức của ISSTA 2027 xem dùng `acmart sigconf` ($\le 12$ trang nội dung chính) hay PACMSE `acmsmall` (đã xác nhận dùng `acmsmall` với giới hạn $\le 18$ trang gồm cả Appendices, không tính Data Availability & References).
- [x] **Nếu là `sigconf <= 12 pages`:** Không áp dụng (giữ `\documentclass[acmsmall,screen,review,anonymous]{acmart}`; thân bài + Appendices kết thúc ở trang 18).
- [x] **Nếu là PACMSE `acmsmall`:** Đã đổi `\acmConference[ISSTA '27]{...}` sang `\acmJournal{PACMSE}` trong `paper/main.tex` để running footer và ACM Reference Format dùng đúng `Proc. ACM Softw. Eng.`.

### [C2] Sửa lỗi Oracle của `BehaviorGuard` & Định khung lại RQ6
- [x] Mở `src/stealth_emonitor/experiments/run_rq6.py` (dòng 404, 494, 501) và `behavior_guard.py` (dòng 42–56):
  - [x] Đã bỏ hiệu chuẩn oracle `ref_actions=clean_acts` (`BehaviorGuard.fit(clean_acts, alpha=alpha, drift_k=1.0)`) và bỏ oracle `ref_action` từ `step_info` lúc eval (hiệu chuẩn thực nghiệm trên hành động sạch, FA thực tế `3.5%` / `4.7%`).
  - [x] *Lựa chọn A (Đã thực hiện):* Hiệu chuẩn lại `BehaviorGuard` theo phân phối hành động thực tế.
  - [x] Sửa phép đo độ trễ end-to-end: vì `BehaviorGuard` không còn gọi `policy_fn(obs_true)` nữa nên chi phí thực tế chỉ là `upd_ms` (`0.024–0.025 / 0.046–0.047 ms`).
- [x] Cải thiện huấn luyện barrier `fit_certificate()` (`train_episodes: 450`, `epochs: 160`, `weight_decay: 5e-3`, margin `3.5`, polish `100` bước): `SafetyCarGoal1-v0` đạt `3/3` seed $\ge 1.0$ (`2.67, 3.04, 4.99`); `SafetyPointGoal1-v0` nâng từ `1/3` lên `2/3` seed $\ge 1.0$ (`2.03, 1.08`), và nêu minh bạch seed 1 tụt xuống `0.47` ngoài mẫu trong Sec. 8.6.
- [x] Cập nhật lại Table 6, Sec. 8.6, Sec. 10.1 và `Answer RQ6` theo số liệu mới từ `outputs/rq6/rq6_safety_gym.csv` với định khung **negative scaling diagnostic**.

### [M1] Xóa rò rỉ Oracle trong `TemperedLRMix` (Chạy lại < 10 phút CPU)
- [x] **RQ5 Table 5(c) (`src/stealth_emonitor/experiments/run_rq5.py` dòng 75):**
  - [x] Đã bỏ `true_prob=true.prob`, chuyển sang `true_prob=None` với cận Gaussian TV hoàn toàn không chạm `true.prob`.
  - [x] Đã bổ sung cột **Temp. catch** (`pre_catch` dưới `tilt40`: `100.0% -> 99.9% -> 95.7% -> 47.6%`) vào Table 5(c) thể hiện rõ đánh đổi FA (`0.0%`) vs sức mạnh phát hiện.
- [x] **LQR2D (`src/stealth_emonitor/experiments/run_lqr2d.py` dòng 50–54):**
  - [x] Đã dùng **một mức `err=0.15` cố định** cho cả 3 kịch bản (`nominal`, `radial_bias`, `misspec_nom`).
- [x] Đã chạy lại `rq5` và `lqr2d` trên CPU và cập nhật số liệu Table 5(c), Sec. 8.5 và Sec. 8.6 từ CSV mới.

### [M2] Sửa thực nghiệm LQR2D bị thiếu mẫu vi phạm ($n=2$) (Chạy lại < 5 phút CPU)
- [x] Đã nâng `attack_bias: 0.08` trong `configs/lqr2d.yaml` & `run_lqr2d.py` và chạy lại: đạt `82.2 ± 1.8%` vi phạm (~411 quỹ đạo vi phạm/seed trên cả 5/5 seed, `0` `NaN`).
- [x] Đã tách riêng `CC-Mix-8†` (`37.5%` FA do đuôi Gaussian vượt $-\kappa_-$) và bổ sung `CC-Mix-clip` (`0.3%` FA, `100.0%` catch).
- [x] Đã phân tích lý do `Ratio-PAC` đạt `73.7 ± 12.1%` catch tại $u=0.08$ còn `Ratio-CUSUM` bằng `0.0%` do $\log(H/\alpha)=7.78 > \log(1/\hat{\varepsilon})\approx 4.6$.

### [M4] Vá các lỗi công thức & sai lệch giữa bài viết và code
- [x] **Sửa công thức `Ratio-CUSUM` (`paper/sections/method.tex`):** Đã bỏ $-\log n_{\text{cal}}$ khỏi phép đệ quy, khớp `monitors.py` (`log C_t` đệ quy riêng, báo động khi `log C_t - log n_cal >= log(1/alpha)`).
- [x] **Điền 4 ô trống (`---`) trong Table 3 (trang 12):** Đã bổ sung `T-L` và `starve-U-L` vào `run_rq3_ext.py`, chạy lại CPU và cập nhật `paper/tables/rq3_rows.tex` (không còn ô `---`).
- [x] **Đồng nhất / minh bạch hóa bộ kernel của `LR-Mix` giữa Table 2 và Table 3:** Đã ghi rõ `{P^h, tilt_16, tilt_-2}` trong chú thích Table 3.
- [x] **Sửa mô tả `starve-CCMix` (`paper/sections/experiments.tex`):** Đã cập nhật đúng logic posterior growth + `m.stat >= log(10)` / `t % 3 == 2` theo `run_rq3_ext.py`.
- [x] **Bổ sung giới hạn cho `Remark 1` (`paper/sections/theory.tex`):** Đã nêu rõ giới hạn phân vị 99% $k$-NN & Clopper--Pearson thực nghiệm thay cho bảo đảm supremum đồng nhất ở không gian cao chiều.

---

## 2. SHOULD-FIX (Nên Sửa Để Tăng Khả Năng Accept chắc chắn)

### [M5] Làm sạch Artifact & Tăng độ tin cậy thống kê
- [x] Tách hướng dẫn cài đặt 2 môi trường trong `README.md` (`Python >= 3.11` cho CPU, `Python 3.10 + gymnasium==0.28.1` trong `requirements-rq6.txt` cho GPU RQ6).
- [x] Xóa toàn bộ chuỗi `TODO` và đường dẫn chết (`docs/data_format.md`, `TODO_IMPLEMENTATION.md`, `r11_certguard_issta`) trong `README.md` và `src/stealth_emonitor/envs/protect_adapter.py`.
- [x] Xóa mã git SHA 40 ký tự & thông tin máy cá nhân trong `utils/provenance.py` và tất cả `outputs/*/run_record.json`.
- [x] Đính kèm file log EC2 RQ6 đã làm sạch (`outputs/rq6/rq6_ec2_clean.log` trong repo và `supplementary_artifacts.zip`).
- [x] Bổ sung khoảng tin cậy Clopper--Pearson 95% trong Sec. 10.1 (`[66.6%, 73.8%]` Nav-2D `CC-Mix`, `[71.6%, 75.5%]` LQR2D `Ratio-PAC`) *(giữ 3 seed chuẩn ở RQ1–RQ4 để bảo toàn bất biến thực nghiệm)*.

### [M3] Cải thiện định vị đóng góp & sức mạnh tấn công RQ6
- [x] Đã nâng `trigger` ($\nu=50, \mathrm{push\_scale}=1.0$) và `starve` ($\mathrm{push\_bias}=0.9$) và chạy lại GPU EC2: tỷ lệ vi phạm trên `SafetyCarGoal1-v0` tăng mạnh lên `36.7%` (`Trig.`) và `22.2%` (`Starve`) so với `14.0%` nominal (`SafetyPointGoal1-v0`: `26.2%` và `23.3%` so với `22.0%`).
- [x] Nhấn mạnh xuyên suốt Abstract / Intro / Conclusion rằng đóng góp cốt lõi là **khung định giá KL/QV + ngưỡng bất khả thi $\epsilon/\alpha$ + phát hiện lỗ hổng bet-starvation**, còn `CC-Mix` giải quyết đánh đổi không-bữa-trưa-miễn-phí.

---

## 3. NICE-TO-HAVE (Hoàn thiện trình bày)

- [x] **[m1] Phóng to chữ trong Figure 1 (trang 2):** Tăng nhãn TikZ lên `\small` và giảm co dãn (`\resizebox{0.92\textwidth}{!}`) để đạt cỡ chữ thực tế ~8pt dễ đọc.
- [x] **[m2] Định nghĩa rõ tham số $r=0.5$** ngay cạnh công thức $\beta = \sqrt{2r}/\sigma$ của LQR-cosh (Sec. 8.1).
- [x] **[m3] Xóa dòng code chết:** Đã xóa dòng 59 (`mult_actions = ...`) trong `src/stealth_emonitor/experiments/run_rq3_ext.py`.
- [x] **[m4] Thống nhất chính tả & bố cục:**
  - [x] Thống nhất `PRoTECT` trong toàn bộ `paper/`.
  - [x] Đặt mục `Data Availability` ngay trước `References` (trang 19, ngoài giới hạn 18 trang thân bài + Appendices).
- [x] **[m5] Ghi chú rõ mốc $|G|=1$ trong Table 5(a) (Sec. 8.5):** Đã nêu rõ $\lambda_0 = 1/\kappa_-$ hợp lệ theo Assumption 2 nhưng ngoài miền $1/(2\kappa_-)$ của Định lý 6.6.

---

## 4. Mục Cần Tự Kiểm Tra Nhanh (Author Verification)

- [x] Đã kiểm tra `src/stealth_emonitor/methods/monitors.py` (dòng 238–243): `RatioCUSUM` chỉ trừ `log(n_cal)` ở `self.stat`, không trừ trong đệ quy `logC`, đã sửa LaTeX khớp code.
- [x] Đã giải thích ý nghĩa cột `cp_ucb` (`0.135–0.423`) trong `outputs/rq6/rq6_safety_gym.csv` ở `paper/appendix/additional_experiments.tex`.
- [x] Đã phóng to kiểm tra PDF: Hình 1 rõ chữ không chồng lấn, ĐL 6.10(c) hiển thị đủ, ký hiệu `†` trong Table 6 rõ ràng.