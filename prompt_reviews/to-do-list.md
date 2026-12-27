# To-Do List: Sửa lỗi & Đối chiếu Báo cáo Kiểm định Toán học

**Bài báo:** *Stealth Has a Price: Certificate-Calibrated e-Monitors against Adaptive Attackers* (ISSTA '27)

---

## 1. Ưu tiên cao (`FAIL-MATH`) — Bắt buộc sửa trước khi nộp

* \[ \] **\[F1\] Sửa điều kiện trong Corollary 6.7 (Trang 6, Section 6.3)**

  * Giới hạn điều kiện cược tuyệt đối (absolute bets) từ *"for some $j$"* thành *"for some $j$ with $\lambda_j \le 1/(2\kappa_-)$"* (vì $j=0$ có $\lambda_0 = 1/\kappa_-$ làm phá vỡ bất đẳng thức $\log(1+u) \ge u - u^2$).
  * Bổ sung giả thiết $1 \in R$ vào điều kiện cược tương đối: *"if $1 \in R$ and $\kappa_{\mathcal{U}} \ge |G|\epsilon/\alpha$"*.

* \[ \] **\[F2\] Đồng bộ hóa tuyên bố về 907 đường đi LQR bước mịn (Trang 2, Intro; Trang 8, Fig. 5(b); Trang 14, App. B)**

  * Kiểm tra lại kết quả `rq2b` trong mã nguồn: ngưỡng $\Theta = 0.050$ và 907/907 đường đi thuộc về thành phần đơn fixed-$\lambda$ ($|G|=1$), không phải **CC-Mix** ($|G|=8$, nơi $\Theta \approx 0.0191$).
  * Cập nhật phần Introduction (Trang 2) để nêu rõ 907/907 là kết quả của thành phần fixed-$\lambda$ ($|G|=1$), **hoặc** tính và báo cáo thêm số đường đi thực tế có $\mathrm{QV}_{\sigma_c} \le 0.0191$ bị bắt bởi CC-Mix ($|G|=8$).

* \[ \] **\[F3\] Thêm điều kiện chặn chia cho 0 trong Algorithm 2 (Trang 4, Dòng 6) & `monitors.py`**

  * Sửa Dòng 6 của Algorithm 2 thành: `r \leftarrow 0 if V(x_{t-1}) = 0 else D / V(x_{t-1})` và cập nhật `w_\rho \leftarrow w_\rho + \log(1 + \rho r)` để khớp với quy ước trong Appendix A.6 và tránh lỗi `0/0 = NaN`.
  * Kiểm tra lại `stealth_monitors/monitors.py` để đảm bảo mã nguồn đã có guard xử lý trường hợp $V(x_{t-1}) = 0$.

* \[ \] **\[F6\] Đồng bộ hóa số liệu văn bản với Bảng 4 (Trang 8, Section 8.5)**

  * Sửa $\log(n/\alpha) = 11.1$ thành `11.0` (vì $\ln(3000/0.05) = 11.0021$), hoặc ghi rõ giá trị $n$ tương ứng nếu dùng horizon khác.
  * Sửa độ trễ của Direct trên Nav-2D từ `11–14 steps` thành `11–13 steps` (khớp với `11` và `13` trong Bảng 4).
  * Sửa tỷ lệ phát hiện của Direct từ `at most 38%` thành `38.4%` (hoặc `up to 38.4%`, khớp với Bảng 4).

---

## 2. Ưu tiên trung bình (`AMBIGUOUS-DEF`) — Làm rõ định nghĩa & cấu hình

* \[ \] **\[F4\] Bổ sung điều kiện sống sót trước trigger trong Theorem 6.10(b) (Trang 6 & App. A.9)**

  * Thêm điều kiện tường minh *"on $\{x_{\nu-1} \notin \mathcal{U}\}$"* (hoặc *"on $\{\tau \ge \nu\}$"*) vào phát biểu của Theorem 6.10(b) và phần chứng minh trong Appendix A.9 để đảm bảo $\sigma' \wedge m \ge \nu$.

* \[ \] **\[F5\] Giải thích sự chênh lệch của `LR-Mix` giữa Bảng 2 và Bảng 3 (Trang 9)**

  * Ghi rõ kích thước tập tấn công $K$ và danh sách kernel cụ thể của `LR-Mix` trong chú thích của cả Bảng 2 và Bảng 3 để giải thích tại sao `LR-Mix` giảm từ `94.2 ± 0.9%` (Bảng 2, $\theta=16$) xuống `92.7 ± 1.0%` (Bảng 3, `static push`).

---

## 3. Ưu tiên thấp (`WARN-SPARSE`) — Cải thiện độ rõ ràng thống kê

* \[ \] **\[F7\] Đánh dấu các cột ít sự kiện và các hàng FA cao trong Bảng 3 & Bảng 6 (Trang 9 & 15)**
  * Cân nhắc bổ sung khoảng tin cậy (Wilson/Clopper–Pearson CI) hoặc chú thích số lượng vi phạm thấp (\~20–28 lần/seed) cho các cột có độ lệch chuẩn lớn (`starve-U-L` ở Bảng 3; `Trig.`/`Starve` trên CarGoal ở Bảng 6).
  * Đánh dấu trực quan (ví dụ: làm mờ hoặc thêm chú thích `*`) các hàng có $\text{FA} > \alpha$ trong Bảng 6 (`Direct`, `DAB`, `CC-Mix-8`) để người đọc không nhầm lẫn tỷ lệ bắt cao với hiệu năng thực tế.