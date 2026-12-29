# To-Do List Sửa Bài ISSTA: Stealth Has a Price

> **Mục tiêu:** Giải quyết triệt để các lỗi Priority-0 (P0), đồng bộ số liệu/bảng biểu và hiệu chỉnh lại các tuyên bố (claims) để bài báo sẵn sàng nộp ISSTA.

---

## Giai đoạn 1: Kiểm tra Log, Số liệu & Môi trường (Làm trước khi sửa LaTeX)

- [x] **P0-2 · Kiểm tra lỗi làm tròn `100.0 ± 0.1`**
  - **File đã kiểm tra:** `outputs/rq2/rq2_vba_vs_alpha.csv`, `outputs/rq3/rq3_adaptive.csv`, `outputs/rq3_ext/rq3_ccmix_ext.csv`.
  - **Kết quả:** `CC-Mix-8` trên `LQR, cosh` có mean chính xác `0.999667`, std `0.000577`. Đã sửa `pm()` trong `export_paper_data.py` để khi `m < 1.0 - 1e-12` hiển thị **`99.9 ± 0.1`** thay vì `100.0 ± 0.1`.
- [x] **P0-4 · Tách kết quả `SafetyPointGoal1-v0` theo seed hợp lệ `{0, 2}`**
  - **File đã kiểm tra:** `outputs/rq6/rq6_safety_gym.csv`.
  - **Kết quả:** Đã cập nhật `tables_rq6` trong `export_paper_data.py` tách trực tiếp `SafetyPointGoal1-v0` trên 2 seed hợp lệ `{0, 2}` (`min_V_unsafe >= 1.0`; `Ratio-Emp`: `2.0 ± 1.4` FA / `2.1 ± 0.0` Trig.; `BehaviorGuard`: `3.2 ± 1.8` FA / `30.9 ± 22.6` Trig.) và thêm dòng chẩn đoán `Seed 1‡ (V_U=0.47, RE/BG)` ngay dưới khối đó.
- [x] **Kiểm tra số liệu bị cắt ở Bảng 6 (`BehaviorGuard`, `Trig.`)**
  - **Kết quả:** Xác nhận toàn bộ 3 seeds là `32.7 ± 16.3`, còn tập seed hợp lệ `{0, 2}` là `30.9 ± 22.6` (CarGoal `74.9 ± 13.7`), hiển thị đầy đủ trên PDF đã biên dịch.
- [x] **Xác nhận phiên bản môi trường thực thi**
  - **Kết quả:** Đã đối chiếu `requirements-rq6.txt` (`Python 3.10`, `torch>=2.1`, `gymnasium==0.28.1`, `stable-baselines3>=2.2`) với log/provenance chạy thực tế trên GPU (`Python 3.10.22 / PyTorch 2.14.1 CUDA / MuJoCo EGL`) và cập nhật rõ vào Table 6 + Data Availability.
- [x] **(Khuyến nghị - Option A) Tính thêm effect sizes / CI từ CSV có sẵn**
  - **Kết quả:** Đã tính Cliff's $\delta$ gộp nhị phân (`0.703` vs `DAB`, `0.689` vs `Direct` trên `Nav-2D starve-DAB`), MWU theo seed (`U=9`, one-sided $p=0.05$) và CI 95% Clopper–Pearson từng seed (`67.5%`, `71.9%`, `71.5%`), bổ sung vào `§9.1 Conclusion Validity`.

---

## Giai đoạn 2: Sửa Lỗi Lý Thuyết, Bảng Biểu & Trình Bày (LaTeX)

- [x] **P0-1 · Khôi phục công thức bị cắt cụt ở Theorem 6.10(c) (tr. 8)**
  - **Kết quả:** Đã kiểm tra trực quan trang 8 PDF: công thức $\mathbb{Q}(\tau \le T, \tau < \infty \mid \mathcal{F}_{\nu-1}) \le 4\kappa^2(\log A + \tfrac{1}{2})/(m\mu^2)$ hiển thị đầy đủ, không cắt ký tự hay tràn lề.
- [x] **P0-5 · Sửa lỗi định dạng cột và dấu ngoặc ở Bảng 4 (tr. 12) và Bảng 6 (tr. 14)**
  - **Kết quả:** Đã tăng `\tabcolsep` lên `2.0pt` ở Bảng 4 (`12 [12,12]` và tên monitor gọn đẹp); Bảng 6 hiển thị đầy đủ `30.9 ± 22.6` / `74.9 ± 13.7`, tách rõ valid seeds `{0, 2}` và dòng diagnostic `Seed 1‡`.
- [x] **Cập nhật chú thích Bảng 2, Bảng 5(a), Bảng 7 và Hình 4(b)**
  - **Kết quả:** Bảng 2 bổ sung giải thích LQR `$H=3,000$` (`37%` chạy $P^h$ tới horizon không vi phạm nên đạt `63%` viol. / `3.62` nats thay vì `5.19` nats); Bảng 5(a) và Hình 4(b) phân biệt rõ `|G|=1 (\lambda_0 = 1/\kappa_-)` vs `|G|=1 (\lambda_1 = 1/(2\kappa_-), Theorem 6.6 valid)`; Bảng 7 bổ sung cột `Invalid Cert.` và `Timeout (Nom./h-tr.)`.

---

## Giai đoạn 3: Hiệu chỉnh Văn bản & Chính sách ISSTA

- [x] **P0-3 · Viết lại Abstract (tr. 1) và Contributions trong Section 1 (tr. 2)**
  - **Kết quả:** Đã đồng bộ Abstract, `§1 Contributions`, `§7.4` và `§10 Conclusion` theo đúng Claim-Calibration (nêu rõ `0.3%` LQR-cosh `starve-DAB`, `0.0%` Nav-2D `starve-CCMix`, `99.9%` LQR-cosh static push, `<= 2.8%` valid-seed `Ratio-Emp` / lên tới `100%` FA barrier chưa hiệu chuẩn trên Safety-Gymnasium, và `30.9–74.9%` `BehaviorGuard` trigger catch).
- [x] **Bổ sung nhỏ cho Section 9.1 Threats to Validity (tr. 15)**
  - **Kết quả:** Đã thêm lưu ý giả định độc lập theo quỹ đạo của Fisher exact test gộp kèm CI + Cliff's $\delta$ ở *Internal*/*Conclusion*, và giải thích `starve-CCMix` (`0.0%` Nav-2D) thể hiện độ chặt cận QV của `Theorem 6.6` ở *Construct*.
- [x] **Hoàn thiện mục Data Availability (tr. 18–19)**
  - **Kết quả:** Đã bổ sung lệnh chạy nhanh thực tế (`python scripts/run_synthetic_demo.py`, `< 2 phút`, `+ pytest tests/`, `< 20s`) bên cạnh `bash scripts/run_all_ec2.sh`.

---

## Giai đoạn 4: Kiểm tra Cuối Cùng Trước Khi Nộp

- [x] **Kiểm tra giới hạn trang:** Tổng **21 trang** (`486 x 720 pts`); thân bài + Ethics + Appendices A–C nằm gọn trong **18 trang** (đáp ứng chuẩn nghiêm ngặt $\le 18$ trang của ISSTA 2027, `References` ở trang 19–21).
- [x] **Kiểm tra ẩn danh (Double-Blind):** `pdfinfo main.pdf` không còn `Author`, `Creator`, `Producer`, `Subject`, `Keywords` hay `Metadata Stream`; toàn văn sạch dấu vết tác giả.
- [x] **Đọc soát toàn bộ PDF sau khi biên dịch lần cuối:** `0` lỗi, `0` undefined references/citations (`??`), `0` `Overfull \hbox`, đã đồng bộ `review_package_for_neon/` và vượt qua `pytest`.
