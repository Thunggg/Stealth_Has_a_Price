# TODO: Chỉnh sửa bản thảo ISSTA — *Stealth Has a Price*

> **Mục tiêu:** Giải quyết toàn bộ các lỗi chặn quyết định (P0), đồng bộ số liệu từ log, chuẩn hóa định nghĩa toán học/thống kê và hoàn thiện các mục bắt buộc của ISSTA trước khi nộp bài.

---

## Giai đoạn 1: Kiểm tra Log, Chứng minh & Anonymity (Làm trước khi sửa bài)

- [x] **Kiểm tra lại độ trễ trung vị (median delay) của `CC-Mix` trên LQR-cosh `θ=40`**
  - *Vị trí:* Abstract (tr. 1), §7.4 (tr. 12), Table 4 (tr. 12).
  - *Kết quả:* Trên `outputs/rq4/rq4_trigger_delay.csv`, 3 seeds có `delay_median = [258.0, 261.0, 256.5]` (trung vị qua seeds = `258`, hiển thị bảng `258 [257,260]`). Đã đồng bộ giá trị **`258`** ở cả Abstract, §7.4 và Table 4.
- [x] **Kiểm tra lỗi hiển thị LaTeX của Theorem 6.10(c)**
  - *Vị trí:* §6.5 (tr. 8) so với Appendix A.9 (tr. 18).
  - *Kết quả:* Bất đẳng thức $\mathbb{Q}(\tau \le T, \tau < \infty \mid \mathcal{F}_{\nu-1}) \le 4\kappa^2(\log A + \frac{1}{2})/(m\mu^2)$ hiển thị đầy đủ trên trang 8 và khớp chứng minh ở Appendix A.9.
- [x] **Tính bổ sung kiểm định thống kê & khoảng tin cậy từ log có sẵn**
  - *Vị trí:* Tables 2, 3, 4, 6 và §9.1.
  - *Kết quả:* Đã tính từ `outputs/`: 95% Clopper–Pearson CI gộp (`Nav-2D` `starve-DAB` `CC-Mix`: `445/633 = 70.3%`, `[66.6%, 73.8%]`; `LQR2D` `Ratio-Emp`: `1,513/2,056 = 73.6%`, `[71.6%, 75.5%]`) và Fisher's exact test + hiệu chỉnh Holm–Bonferroni trên `Nav-2D starve-DAB` (`CC-Mix` thắng `DAB` $p_{\mathrm{Holm}} = 1.47\times 10^{-188}$ và `Direct` $p_{\mathrm{Holm}} = 1.95\times 10^{-171}$).
- [x] **Kiểm tra ẩn danh tuyệt đối (Double-Blind Scrub)**
  - *Kết quả:* Đã kiểm tra `pdfinfo main.pdf`, toàn văn PDF và toàn bộ `supplementary_artifacts.zip` (224 files) — không có tên tác giả, đơn vị, đường dẫn cá nhân hay thông tin EC2.

---

## Giai đoạn 2: Sửa các lỗi P0 (Lý thuyết, Định nghĩa & Bảng biểu)

- [x] **P0-1: Tái định khung RQ6 thành *Scaling & Failure-Mode Diagnostic***
  - Đã thêm dòng `$\Delta$viol. (pp)` ngay dưới `viol. (%)` trong Table 6 (`PGD`/`Illus.` $\le 2.0$\,pp vs.\ nominal), chú thích `$^\ddagger$` ghi nhận `SafetyPointGoal1-v0` seed 1 vi phạm Assumption 1 ngoài mẫu ($\min_{x\in\mathcal{U}} V_\phi(x) = 0.47 < 1.0$), và cập nhật Abstract/§1/§7.6 nhấn mạnh chẩn đoán $\eta_{\mathrm{cal}} \gg \hat{\varepsilon}$ cùng độ trễ $< 0.1$\,ms.
- [x] **P0-2: Tách bạch PAC hình thức và hiệu chuẩn thực nghiệm k-NN**
  - Đã đổi nhãn hiển thị thành `Ratio-Emp` (và $\eta_{\mathrm{cal}}$) trong toàn bộ §5.2, §7.6, §9.1, Hình 1 (`fig_experimental_setup.tex`), Table 6 (`export_paper_data.py::tables_rq6`), Table 7; tách Remark 1 thành `(a) Uniform PAC certificates` và `(b) Empirical trajectory calibration`.
- [x] **P0-3: Bổ sung điều kiện không suy biến (Non-Vacuity) của thành phần `Direct` trong `CC-Mix`**
  - Đã bổ sung $w_{\rho=1} \ge \varepsilon / (\alpha \kappa_{\mathcal{U}})$ vào §5.2 và Corollary 6.7, đồng thời giải thích tại §7.3–§7.4 rằng trên Nav-2D ($\varepsilon/\alpha = 0.914$), cả `CC-Mix` ($w_1 = 1/8$) và `CC-Mix-w` ($w_1 = 0.5$) đều nhỏ hơn $0.914$ nên thành phần tương đối không thể đạt ngưỡng báo động $1/\alpha$ trên `static push`.
- [x] **P0-4: Gắn nhãn rõ ràng cho `LR-Mix` là cận trên có tri thức (Oracle Class)**
  - Đã đổi nhãn bảng thành `LR-Mix (oracle class, model)` trong `export_paper_data.py` (cập nhật Table 2 & Table 3) và giải thích sự khác biệt $K=3$ vs.\ $K=2$ giữa Tables 2–3 và Table 5(c).
- [x] **P0-5: Cập nhật chỉ số thống kê vào các bảng kết quả**
  - Đã gắn `$^\ast$` ($p_{\mathrm{Holm}} < 0.01$ vs.\ `DAB` và `Direct` trên `Nav-2D starve-DAB`) và `$^\dagger$` cho `starve-U-L` ít mẫu (`16–27`/seed) trong Table 3; giữ rõ mẫu số `Det.` (tổng $B$ chạy) và `Pre` (tổng vi phạm) trong caption Table 4.

---

## Giai đoạn 3: Hoàn thiện văn phong, Hình ảnh & Mục bắt buộc của ISSTA

- [x] **Cập nhật Abstract & Danh sách đóng góp (§1):** Đã đồng bộ số liệu (`70.3%` kèm 95% CI `[66.6%, 73.8%]`, `0.2%` FA, `258` bước trễ) và tái định khung RQ6.
- [x] **Cập nhật Hình 4(a) (tr. 11):** Đã bổ sung giải thích `Direct, Nav-2D` chuyển pha sớm hơn $\varepsilon/\alpha = 1$ do $\kappa_{\mathcal{U}} < 1$ (`Corollary 6.9(ii)`).
- [x] **Bổ sung Bảng Manifest đánh giá (Appendix B):** Đã nâng cấp Table 7 (`tab:params`) thành bảng manifest đầy đủ số chiều, `Seeds x B`, horizon $H$, tỷ lệ vi phạm nominal, tham số tấn công và phần cứng/thời gian chạy cho Nav-2D, Nav-3D, LQR, Fine LQR, LQR2D, và Safety-Gym.
- [x] **Thay thế mục Threats to Validity (§9.1, tr. 15–16):** Đã chuẩn hóa theo 4 nhóm *Construct Validity*, *Internal Validity*, *External Validity*, và *Conclusion Validity* kèm 95% CP CI và kiểm định Fisher Holm–Bonferroni.
- [x] **Hoàn thiện mục Data and Artifact Availability (tr. 19):** Đã ghi rõ môi trường Python CPU ($\ge 3.11$) / GPU (`Python 3.10 + CUDA/MuJoCo EGL`), thời gian chạy và placeholder `[Zenodo DOI upon acceptance]`.

---

## Giai đoạn 4: Kiểm tra cuối cùng trước khi nộp (Submission Gate)

- [x] Biên dịch lại toàn bộ LaTeX (`0` lỗi, `0` undefined references/citations, `0` `Overfull \hbox`).
- [x] Tổng số trang **21 trang**: Thân bài + Ethics + Appendices A–C nằm gọn trong **18 trang** (đáp ứng nghiêm ngặt giới hạn $\le 18$ trang của ISSTA 2027, `Data Availability` và `References` ở trang 19–21).
- [x] Đọc soát sự khớp nhau của toàn bộ số liệu giữa Abstract, §1, §7, Tables 1–7 và chạy `pytest` (`79 passed, 1 skipped` cục bộ do thiếu `torch`).
