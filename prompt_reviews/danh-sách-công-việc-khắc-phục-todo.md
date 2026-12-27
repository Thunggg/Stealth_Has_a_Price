# TODO: Khắc phục các vấn đề từ Báo cáo Kiểm toán Toán học & Tính nhất quán (ISSTA 2027)

Danh sách công việc dưới đây được sắp xếp theo mức độ ưu tiên (`FAIL-MATH` $\rightarrow$ `AMBIGUOUS-DEF` $\rightarrow$ `WARN-SPARSE`) dựa trên báo cáo kiểm toán bài báo *Stealth Has a Price: Certificate-Calibrated e-Monitors against Adaptive Attackers*.

---

## 1. Ưu tiên Cao — Lỗi Toán học & Sai lệch Số liệu (`FAIL-MATH`)

* \[x\] **\[F1\] Sửa chứng minh bất đẳng thức Markov trong Theorem 6.10(c)**

  * **Vị trí:** Appendix A.9 (trang 14, dòng 1554–1557).
  * **Vấn đề:** Áp dụng bất đẳng thức Markov cho biến ngẫu nhiên $(T \wedge \tau) - \nu + 1$, vốn có thể nhận giá trị âm nếu báo động giả xảy ra trước thời điểm kích hoạt ($T < \nu - 1$).
  * **Hành động:** Thay $(T \wedge \tau) - \nu + 1$ bằng biến không âm $\sigma' - \nu + 1$ (hoặc $((T \wedge \tau) - \nu + 1)_+$) trước khi áp dụng bất đẳng thức Markov, tận dụng bất đẳng thức $T \wedge \tau \le \sigma'$ đã chứng minh ở phần (b).

* \[x\] **\[F2\] Bổ sung giả thiết liên tục tuyệt đối cục bộ ($\mathbb{Q} \ll_{\mathrm{loc}} \mathbb{P}$) cho Theorem 6.6(b) và Corollary 6.7**

  * **Vị trí:** Theorem 6.6(b) (trang 5), Corollary 6.7 (trang 6), và Appendix A.6–A.7 (trang 13–14).
  * **Vấn đề:** Chứng minh có sử dụng $\mathbb{Q} \ll_{\mathrm{loc}} \mathbb{P}$ nhưng giả thiết này không nằm trong Assumption 1 hay Assumption 2; nếu thiếu, cả hai mệnh đề đều có phản ví dụ 1 bước.
  * **Hành động:** Thêm rõ ràng điều kiện $\mathbb{Q} \ll_{\mathrm{loc}} \mathbb{P}$ vào phát biểu của Theorem 6.6 và Corollary 6.7 (hoặc đặt làm giả thiết chung ngay đầu Section 6).

* \[x\] **\[F3\] Đối chiếu và xử lý mâu thuẫn tỷ lệ bắt `h-transform` của `CC-Mix` (`|G|=8`) trên `LQR, V=cosh`**

  * **Vị trí:** Table 2 (trang 9: `0.0 ± 0.0%`) vs. Table 5(a) (trang 10: `2.5 ± 0.8%`).
  * **Vấn đề:** Cả hai bảng đều dùng `|G|=8`, $\alpha=0.05$, cùng benchmark `LQR, V=cosh` và đều chứa thành phần $\lambda_0 = 1/\kappa_-$ với trọng số $1/8$, nên kết quả không thể lệch từ `2.5%` xuống `0.0%`.
  * **Hành động:**
    * Kiểm tra và so sánh file CSV trong `code/results/` giữa `rq2` và `rq5`.
    * Xác minh xem Table 2 và Table 5(a) có dùng khác horizon, khác định nghĩa $\lambda_0$ (ví dụ $1/(2\kappa_-)$ vs. $1/\kappa_-$), hay bị ánh xạ nhầm ô bảng khi xuất LaTeX (`make_tables.py`).
    * Cập nhật lại số liệu đồng nhất cho cả hai bảng.

* \[x\] **\[F5\] Đồng bộ khoảng độ trễ (latency) giữa văn bản Section 8.7 và Table 6**

  * **Vị trí:** Section 8.7 (trang 9, dòng 1013) vs. Table 6 (trang 15).
  * **Vấn đề:** Văn bản ghi $p_{50} = 0.008\text{–}0.072\text{ ms}$, $p_{99} = 0.015\text{–}0.096\text{ ms}$, trong khi giá trị min–max thực tế trong Table 6 là $p_{50} = 0.008\text{–}0.071\text{ ms}$ và $p_{99} = 0.016\text{–}0.094\text{ ms}$.
  * **Hành động:** Chỉnh sửa lại số liệu trong văn bản Section 8.7 thành `0.008–0.071 ms` và `0.016–0.094 ms`.

---

## 2. Ưu tiên Trung bình — Làm rõ Định nghĩa & Cấu hình (`AMBIGUOUS-DEF`)

* \[x\] **\[F4\] Ghi rõ benchmark, chứng chỉ (certificate) và giải thích FA danh định ở Table 5(c)**
  * **Vị trí:** Table 5(c) (trang 10, dòng `0%` gain loss) vs. Table 2 (trang 9).
  * **Vấn đề:** Ở mức `0%` gain loss, Table 5(c) báo cáo `LR-Mix = 4.3 ± 0.8%` và `CC-Mix = 0.0 ± 0.0%`, không khớp với cả `LQR, V=h` (`1.8%` / `0.7%`) lẫn `LQR, V=cosh` (`3.7%` / `3.8%`) trong Table 2.
  * **Hành động:**
    * Kiểm tra cấu hình thực nghiệm của `rq5` (Table 5c) trong mã nguồn.
    * Nêu rõ trong chú thích (caption) của Table 5(c) benchmark, chứng chỉ ($V=h$ hay $\cosh$), và horizon được sử dụng, đồng thời giải thích lý do chênh lệch FA của `CC-Mix` so với Table 2.

---

## 3. Ưu tiên Thấp — Cải thiện Trình bày & Độ chặt Thống kê (`WARN-SPARSE`)

* \[x\] **\[F6\] Đánh dấu trực quan các bộ giám sát vi phạm mức FA ($\text{FA} \gg \alpha$) trong Table 6**

  * **Vị trí:** Table 6 (trang 15) và Section 8.7 (trang 9).
  * **Vấn đề:** `Direct` (`FA = 86.0–98.3%`) và `DAB` (`FA = 84.7–95.2%`) có tỷ lệ bắt `81.6–100.0%`, làm mất ý nghĩa so sánh trực tiếp với các phương pháp hợp lệ như `CUSUM-TD` (`FA = 3.3–4.7%`).
  * **Hành động:** Làm mờ (gray out) hoặc thêm ghi chú rõ ràng ở các cột catch rate đối với những hàng có $\text{FA} > 5\%$ trong Table 6.

* \[x\] **\[F7\] Thận trọng khi xếp hạng ở các cột ít sự kiện / phương sai lớn (`std >= mean`)**

  * **Vị trí:** Table 3 (`Nav-2D, starve-U-L`), Table 6 (`SafetyCarGoal1-v0 Trig./Starve`, `Illus. 0.3`).
  * **Vấn đề:** Toàn bộ thực nghiệm chỉ chạy trên 3 seed; ở các kịch bản ít vi phạm, độ lệch chuẩn lớn hơn hoặc xấp xỉ giá trị trung bình (ví dụ `CC-Mix = 14.7 ± 14.0%`, `CUSUM-TD = 5.5 ± 7.0%`), khiến khoảng tin cậy chồng lấn mạnh.
  * **Hành động:** Tránh đưa ra kết luận xếp hạng hơn/kém ở các cột ít sự kiện này, hoặc chạy bổ sung số lượng quỹ đạo/seed nếu thời gian cho phép.