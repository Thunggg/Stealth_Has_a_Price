# TODO — Lộ Trình Hoàn Thiện Bài Báo ISSTA 2027 (`stealth-emonitor`)

**Bài báo:** *Stealth Has a Price: Certificate-Calibrated e-Monitors against Adaptive Attackers*  
**Mục tiêu:** Xử lý dứt điểm 1 lỗi Critical (`C1`), 4 lỗi Major (`M1`–`M4`) và 4 lỗi Minor (`m1`–`m4`) để loại bỏ nguy cơ Desk-Reject và kéo điểm từ Weak Reject (`2.5`) lên Borderline/Accept (`3.5–4.0+`).

---

## 1. MUST-FIX (Bắt Buộc Sửa Trước Khi Nộp)

### [C1] Kiểm tra CFP & chuẩn hóa định dạng `acmart sigconf <= 12 pages` (Khẩn cấp — Chống Desk-Reject)
- [x] **Xác minh CFP chính thức của ISSTA 2027:** Kiểm tra xem ISSTA 2027 dùng `acmart sigconf` ($\le 12$ trang, 2 cột) hay `acmsmall` (PACMSE, 1 cột). *(Đã xác minh từ CFP chính thức ISSTA 2027 / PACMSE: bắt buộc dùng `\documentclass[acmsmall,screen,review,anonymous]{acmart}` với giới hạn tối đa **18 trang** bao gồm cả Appendices, không tính `Data Availability` và `References`. Hiện tại: Thân bài + Appendices dừng ở trang 18, `Data Availability` & `References` ở trang 19–21.)*
- [x] **Nếu là `sigconf <= 12`:** Không áp dụng vì ISSTA 2027 dùng `acmsmall <= 18`. Đã giữ nguyên `\documentclass[acmsmall,screen,review,anonymous]{acmart}` và nén nhẹ bố cục (`fig:overview`, `fig:threat`, `Table 5`, `pgfplots_results.tex`) để toàn bộ thân bài + Appendices vừa khít $\le 18$ trang.

### [M2] Sửa tuyên bố quá mức *"cannot be starved"* cho khớp với `starve-CCMix` & LQR-cosh (~20 phút)
- [x] **Sửa Abstract (trang 1), Introduction (Mục 1) và Conclusion (Mục 11):** Đã thay *"cannot be starved"* bằng diễn đạt chính xác: các mức cược đơn lẻ cố định theo $V$ không thể bị ép về $0$ bởi lịch sử $D_{1:t}$ (`Proposition 6.11`), nhưng kẻ tấn công white-box vẫn có thể né hỗn hợp model-free thông qua dao động QV cao (`0.0%` catch trên Nav-2D `starve-CCMix`; `12.1%` / `55.1%` trên LQR-$\cosh$ cho `CC-Mix-8` / `CC-Mix-w` theo `outputs/rq3_ext/rq3_ccmix_ext.csv`).
- [x] **Cập nhật Bảng 3 (trang 12):** Đã cập nhật `export_paper_data.py` hợp nhất `outputs/rq3_ext/rq3_ccmix_ext.csv` vào `paper/tables/rq3_rows.tex` (4 cột tấn công gồm `starve-CCMix`, bổ sung hàng `CC-Mix-w`).
- [x] **Cập nhật Mục 10.1 (Threats to Validity):** Đã ghi nhận rõ giới hạn né tránh white-box qua QV cao của `starve-CCMix` và dẫn chiếu `\Cref{tab:rq3}`.

### [M4] Bổ sung tỷ lệ vi phạm thực tế (%) của từng cuộc tấn công vào Bảng 6 (~15 phút)
- [x] Trích xuất tỷ lệ vi phạm thực tế (%) cho từng cột tấn công (`PGD 0.05`, `PGD 0.1`, `Illus. 0.1`, `Illus. 0.3`, `Trig.`, `Starve`) từ `outputs/rq6/rq6_safety_gym.csv`.
- [x] **Sửa Bảng 6 (trang 14):** Đã cập nhật `tables_rq6` thêm hàng tiêu đề phụ `viol. (%)` cho từng cột tấn công trong `paper/tables/rq6_rows.tex`.
- [x] **Sửa Mục 8.6 & Mục 10.1:** Đã nêu rõ `Trig.`/`Starve` không làm tăng tỷ lệ vi phạm đáng kể vượt mức nominal trên PPO có cost-shaping (`16.7–26.2%` vs nominal `14.0–22.0%`), nên tỷ lệ catch ở hai cột đó phản ánh báo động trên các ca vi phạm nominal.

### [M1] Định vị rõ RQ6 là nghiên cứu chẩn đoán giới hạn mở rộng (~20 phút)
- [x] **Sửa Abstract & Mục 1 (Introduction):** Đã định vị rõ RQ6 (Safety-Gymnasium PPO) là nghiên cứu chẩn đoán giới hạn mở rộng (*scaling diagnostic*) chỉ ra nút thắt là lỗi trôi dương của neural certificate ($\eta_{\mathrm{PAC}} \in [0.078, 0.118] \gg \hat{\epsilon}$).
- [x] **Sửa Mục 8.6 (LQR2D & Safety-Gymnasium):** Đã giải thích nguyên nhân `CC-Mix-8` vi phạm Assumption 2 trên LQR2D (`37.5%` FA do đuôi Gaussian không bị chặn, khắc phục được bằng clipping/barrier bị chặn) và điều kiện độ chặt $\eta_{\mathrm{PAC}} \ll \hat{\epsilon}$ cho `Ratio-PAC`.

---

## 2. SHOULD-FIX (Nên Sửa Để Tăng Khả Năng Accept)

- [x] **[M3] Làm rõ phạm vi benchmark (Mục 8.1 & Mục 10.1):** Đã giải thích rõ yêu cầu không gian rời rạc giải tuyến tính thưa cho $h$-transform chính xác, vai trò cầu nối của `LQR2D`, và việc thiếu file PRoTECT cho `Building`/`Tanks`.
- [x] **[m1] Cân bằng con số "70%" ở Abstract:** Đã nêu kèm sự đánh đổi $\log|G|$ trên tấn công tĩnh và giới hạn QV trên certificate mượt.
- [x] **[m2] Củng cố giả định *trusted sensor* (Mục 3 & Mục 10.1):** Đã gắn giả định kênh cảm biến tin cậy với kiến trúc giám sát an toàn cách ly phần cứng / động học dự phòng (ví dụ IMU/odometry độc lập với bus camera/LiDAR bị tấn công $o_t$).
- [x] **[m4] Sửa lỗi hiển thị & vị trí Data Availability:**
  - [x] Đã kiểm tra trực tiếp file PDF đã biên dịch (`qa8-08.png`): `Theorem 6.10(c)` hiển thị đầy đủ không bị cắt/tràn lề.
  - [x] Kiểm tra vị trí **Data Availability**: Theo đúng CFP ISSTA 2027 (PACMSE), mục `Data Availability` phải đặt **ngay trước `References`** (và không tính vào giới hạn 18 trang). Đã giữ đúng vị trí ngay trước `References` trên trang 19 (sau Appendices kết thúc ở trang 18).

---

## 3. NICE-TO-HAVE (Hoàn Thiện Chi Tiết)

- [x] **[m3] Kiểm tra tài liệu tham khảo 2026 (`references.bib`):** Đã rà soát và xác minh trực tuyến các mã arXiv/hội nghị 2026 (`giacobbe2026runtime`, `cao2026anytime`, `kong2026training`, `zhou2026optimal`, `rao2026geometry`, `singh2026limits`, `trakas2026anytime`, `kneissl2026anchor`, `yu2026behaviorguard`).
- [x] **Kiểm tra file log rỗng trong Artifact:** Đã xóa các file `.txt` log cũ/rỗng (`log_rq5.txt`, `log_all.txt`, `log_rq2.txt`–`log_rq4.txt`, `done_345.txt`) khỏi `paper/code/results/` và đóng gói lại `supplementary_artifacts.zip`.

---

## 4. KIỂM TRA CUỐI TRƯỚC KHI NỘP (Pre-Submission Gate)

- [x] Chạy `scripts/export_for_paper.py` để xác nhận 100% số liệu trong Bảng 1–6 khớp với các file CSV trong `outputs/rq*/`.
- [x] Biên dịch lại `main.pdf` và kiểm tra:
  - [x] Đúng template `acmsmall` và giới hạn $\le 18$ trang thân bài + Appendices của ISSTA 2027 (trang 1–18; không undefined ref/citation; chỉ 1 `Overfull \hbox` nhỏ `3.51pt < 5pt`).
  - [x] Theorem 6.10(c) hiển thị đầy đủ, không bị mất vế phải.
- [x] Chạy `pdfinfo main.pdf` kiểm tra trường `/Author` trống và đảm bảo không lộ thông tin cá nhân trong cả PDF lẫn `supplementary_artifacts.zip`.