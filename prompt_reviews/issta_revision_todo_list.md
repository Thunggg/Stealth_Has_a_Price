# TODO: Chỉnh sửa bản thảo ISSTA — *Stealth Has a Price*

> **Mục tiêu:** Giải quyết toàn bộ các lỗi chặn quyết định (P0), đồng bộ số liệu từ log, chuẩn hóa định nghĩa toán học/thống kê và hoàn thiện các mục bắt buộc của ISSTA trước khi nộp bài.

---

## Giai đoạn 1: Kiểm tra Log, Chứng minh & Anonymity (Làm trước khi sửa bài)

- [ ] **Kiểm tra lại độ trễ trung vị (median delay) của `CC-Mix` trên LQR-cosh `θ=40`**
  - *Vị trí:* Abstract (tr. 1), §7.4 (tr. 12), Table 4 (tr. 12).
  - *Hành động:* Chạy script kiểm tra `outputs/rq4/*.csv` để chốt giá trị chính xác (`258` hay `258.5`) và đồng bộ độ chính xác ở cả 3 vị trí.
- [ ] **Kiểm tra lỗi hiển thị LaTeX của Theorem 6.10(c)**
  - *Vị trí:* §6.5 (tr. 8, dòng 378) so với Appendix A.9 (tr. 18).
  - *Hành động:* Đối chiếu mã nguồn LaTeX, đảm bảo bất đẳng thức $\mathbb{Q}(\tau \le T, \tau < \infty \mid \mathcal{F}_{\nu-1}) \le 4\kappa^2(\log A + \frac{1}{2})/(m\mu^2)$ hiển thị đầy đủ, không bị cắt chữ.
- [ ] **Tính bổ sung kiểm định thống kê & khoảng tin cậy từ log có sẵn**
  - *Vị trí:* Tables 2, 3, 4, 6 và §9.1.
  - *Hành động:* Chạy script trên `outputs/rq2..rq6/*.csv` để tính:
    - Khoảng tin cậy 95% Clopper-Pearson gộp (pooled 95% CI) cho các tỷ lệ phát hiện (catch rate) và báo động giả (FA) chính.
    - Kiểm định Fisher's exact test (có hiệu chỉnh Holm-Bonferroni) giữa `CC-Mix` vs. `DAB` và `Direct` ở RQ3 (`starve-DAB`).
- [ ] **Kiểm tra ẩn danh tuyệt đối (Double-Blind Scrub)**
  - *Hành động:* Chạy `pdfinfo main.pdf` và kiểm tra file nén artifact (`unzip -l`) để đảm bảo không sót tên tác giả, đường dẫn máy cá nhân hoặc tên đơn vị.

---

## Giai đoạn 2: Sửa các lỗi P0 (Lý thuyết, Định nghĩa & Bảng biểu)

- [ ] **P0-1: Tái định khung RQ6 thành *Scaling & Failure-Mode Diagnostic***
  - *Vị trí:* Abstract (tr. 1), §1 (tr. 2), §7.6 & Table 6 (tr. 14).
  - *Hành động:*
    - Thêm dòng `Δviol. (pp)` (chênh lệch tỷ lệ vi phạm so với nominal) vào ngay dưới dòng `viol. (%)` trong Table 6 để minh bạch rằng `PGD`/`Illus.` gần như không làm tăng vi phạm ($\le 2.0$ pp).
    - Thêm chú thích (footnote) trong Table 6 ghi nhận PointGoal seed 1 vi phạm Assumption 1 ngoài mẫu ($V = 0.47 < 1.0$).
    - Cập nhật đoạn mô tả §7.6 nhấn mạnh RQ6 là chẩn đoán nguyên nhân thất bại của neural certificate ($\eta_{\text{cal}} \gg \hat{\epsilon}$) và độ trễ cập nhật $< 0.1\text{ ms}$.
- [ ] **P0-2: Tách bạch PAC hình thức và hiệu chuẩn thực nghiệm k-NN**
  - *Vị trí:* §5.2 (tr. 6), Remark 1 (tr. 9), §7.6 & Table 6 (tr. 14).
  - *Hành động:*
    - Đổi tên `Ratio-PAC` thành `Ratio-Emp` (hoặc `Ratio-Cal`) trong toàn bộ bài viết và bảng biểu.
    - Tách Remark 1 làm hai phần rõ ràng: (a) *Uniform PAC Certificates* (đảm bảo mức $\alpha+\beta$ hình thức) và (b) *Empirical Trajectory Calibration* (sử dụng k-NN + Clopper-Pearson trong §7.6, không đảm bảo đồng đều trên mọi trạng thái đối kháng).
- [ ] **P0-3: Bổ sung điều kiện không suy biến (Non-Vacuity) của thành phần `Direct` trong `CC-Mix`**
  - *Vị trí:* §5.2 (tr. 5), Corollary 6.7 (tr. 7), §7.3 (tr. 11), Table 3 (tr. 12).
  - *Hành động:*
    - Nêu rõ điều kiện $w_{\rho=1} \ge \epsilon / (\alpha \kappa_{\mathcal{U}})$.
    - Giải thích tại §7.3–7.4 rằng trên Nav-2D ($\epsilon/\alpha = 0.914$), cả `CC-Mix` ($w_1 = 1/8$) và `CC-Mix-w` ($w_1 = 0.5$) đều nhỏ hơn $0.914$ nên thành phần tương đối bị triệt tiêu toán học trên static push.
- [ ] **P0-4: Gắn nhãn rõ ràng cho `LR-Mix` là cận trên có tri thức (Oracle Class)**
  - *Vị trí:* Table 2 (tr. 11), Table 3 (tr. 12), §7.3.
  - *Hành động:* Đổi nhãn `LR-Mix (ours, model)` thành `LR-Mix (oracle class, model)` và giải thích ngắn gọn sự thay đổi số lượng kernel $K \in \{2, 3\}$ giữa các bảng.
- [ ] **P0-5: Cập nhật chỉ số thống kê vào các bảng kết quả**
  - *Vị trí:* Tables 2, 3, 4 (tr. 11–12).
  - *Hành động:* Thêm ký hiệu ý nghĩa thống kê (`*` cho $p < 0.01$ sau hiệu chỉnh Holm) vào Table 3, đánh dấu `†` cho các ô ít mẫu (`starve-U-L`: 16–27 vi phạm/seed), và ghi rõ mẫu số của `Det.` vs. `Pre` trong chú thích Table 4.

---

## Giai đoạn 3: Hoàn thiện văn phong, Hình ảnh & Mục bắt buộc của ISSTA

- [ ] **Cập nhật Abstract & Danh sách đóng góp (§1)**
  - *Hành động:* Thay thế bằng bản Abstract đã hiệu chỉnh (~205 từ), đồng bộ các con số (`70.3%` kèm 95% CI, `0.2%` FA, `258` steps) và giới hạn rõ phạm vi của RQ6.
- [ ] **Cập nhật Hình 4(a) (tr. 10)**
  - *Hành động:* Thêm chú thích ngắn giải thích tại sao đường `Direct, Nav-2D` chuyển pha sớm hơn đường $\epsilon/\alpha = 1$ (do $\kappa_{\mathcal{U}} < 1$).
- [ ] **Bổ sung Bảng Manifest đánh giá (Appendix B)**
  - *Hành động:* Thêm bảng tổng hợp số chiều trạng thái, số seed, số tập/seed, horizon $H$, tỷ lệ vi phạm nominal và phần cứng/thời gian chạy cho toàn bộ các bộ benchmark (Nav-2D, Nav-3D, LQR, LQR2D, Safety-Gym).
- [ ] **Thay thế mục Threats to Validity (§9.1, tr. 15–16)**
  - *Hành động:* Dán bản viết lại chia rõ 4 nhóm: *Construct Validity*, *Internal Validity*, *External Validity*, và *Conclusion Validity*.
- [ ] **Hoàn thiện mục Data and Artifact Availability (tr. 19)**
  - *Hành động:* Xác nhận thông tin môi trường Python/CUDA, thời gian tái lập và chèn placeholder Zenodo DOI sạch.

---

## Giai đoạn 4: Kiểm tra cuối cùng trước khi nộp (Submission Gate)

- [ ] Biên dịch lại toàn bộ LaTeX (`latexmk`), kiểm tra không có lỗi `undefined references`, `??` hoặc tràn lề (`overfull hbox`).
- [ ] Kiểm tra tổng số trang: Phần chính + Phụ lục $\le 20$ trang (không tính Tài liệu tham khảo) theo đúng chuẩn `acmsmall`/PACMSE của ISSTA.
- [ ] Đọc soát lần cuối sự khớp nhau của mọi con số giữa Abstract, §1, §7 và các Bảng 1–6.