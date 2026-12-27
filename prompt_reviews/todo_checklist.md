# TODO: Khắc phục các vấn đề từ Math & Formal-Methods Audit

**Bài báo:** *Stealth Has a Price: Certificate-Calibrated e-Monitors against Adaptive Attackers* (ISSTA 2027)

---

## 🔴 Ưu tiên cao (`FAIL-MATH`)

- [x] **[F1] Sửa giả thiết và thời điểm dừng trong Theorem 6.10 & Appendix A.9**
  - **Vị trí:** Section 6.5 (Theorem 6.10(b)–(c), trang 6) và Appendix A.9 (trang 14).
  - **Vấn đề:** Các trạng thái hấp thụ an toàn ($\mathcal{G} \not\subseteq \mathcal{U}$) có $D_t \equiv 0$, làm vi phạm giả thiết $\mathbb{E}_{\mathbb{Q}}[D_t \mid \mathcal{F}_{t-1}] \ge \mu > 0$ trên $\{x_{t-1} \notin \mathcal{U}\}$ và khiến $(T \wedge \tau) - \nu + 1 = \infty$.
  - **Cần làm:**
    - Thu hẹp điều kiện drift sang tập trạng thái **không hấp thụ** $\{x_{t-1} \notin \mathcal{U} \cup \mathcal{G}\}$.
    - Thay $\tau$ bằng thời điểm hấp thụ $\tau_{\text{abs}} = \inf\{t : x_t \in \mathcal{U} \cup \mathcal{G}\}$ trong phần (b) và điều kiện hóa trên $\{x_{\nu-1} \notin \mathcal{U} \cup \mathcal{G}\}$.
    - Cập nhật lại các bước tương ứng trong chứng minh Appendix A.9 (lưu ý phần (c) vẫn đúng vì $\{\tau \le T\} \subseteq \{\tau_{\text{abs}} \le T\}$).

---

## 🟡 Ưu tiên trung bình (`AMBIGUOUS-DEF`)

- [x] **[F2] Xử lý biên $D_t = -\kappa_-$ cho $\lambda_0 = 1/\kappa_-$ trong Algorithm 2 & code**
  - **Vị trí:** Algorithm 2 (dòng 2 & 4, trang 4) và `code/stealth_monitors/monitors.py`.
  - **Vấn đề:** Khi $D_t = -\kappa_-$ (hợp lệ theo Assumption 2), thành phần $j=0$ tính $\log(1 + \lambda_0 D_t) = \log(0) = -\infty$ (hoặc `NaN` nếu sai số dấu phẩy động làm giá trị hơi âm).
  - **Cần làm:**
    - Kiểm tra trong `monitors.py` xem `1 + lambda_0 * D` có được clamp/xử lý an toàn trước khi gọi `log` và `logmeanexp` không.
    - Thêm một ghi chú ngắn trong Algorithm 2 về quy ước $\log(0) = -\infty$ trong `logmeanexp`.

- [x] **[F3] Bổ sung điều kiện khả thi cho tham số $a$ trong Proposition 6.11**
  - **Vị trí:** Section 6.5 (Proposition 6.11, trang 6) và Appendix A.10 (trang 14).
  - **Vấn đề:** Chuỗi $D_{2i-1} = -\gamma a, D_{2i} = a$ với mọi $a > 0$ có thể làm $V(x_1) < 0$ hoặc $D_1 < -\kappa_-$.
  - **Cần làm:**
    - Bổ sung điều kiện $0 < a \le V(x_0)/\gamma$ (và $a \le \kappa_-/\gamma$ khi áp dụng Assumption 2) vào phát biểu Proposition 6.11.

- [x] **[F4] Làm rõ horizon $n = H + \nu$ cho thí nghiệm trigger trong Appendix B**
  - **Vị trí:** Section 8.5 (trang 8), Appendix B (trang 14), Appendix C (trang 15).
  - **Vấn đề:** Section 8.5 dùng $n = H + \nu = 3{,}300$ trên LQR, nhưng Appendix B chỉ ghi horizon tấn công LQR là $3{,}000$ và không nói rõ horizon tổng của Nav-2D trigger là $400$ hay $420$.
  - **Cần làm:**
    - Ghi rõ tổng horizon $n = H + \nu$ cho cả LQR ($3{,}300$) và Nav-2D ($420$ hoặc $400$ tùy code thực tế) trong Appendix B.

---

## 🟢 Ưu tiên thấp (`WARN-SPARSE`)

- [x] **[F5] Bổ sung lưu ý phương sai lớn cho `CUSUM-TD` trên `SafetyPointGoal1-v0`**
  - **Vị trí:** Section 8.7 (trang 9) và chú thích Table 6 (trang 15).
  - **Vấn đề:** Kết quả `CUSUM-TD` trên `SafetyPointGoal1-v0` (`Trig.` $4.2 \pm 5.8\%$, `Starve` $5.7 \pm 5.9\%$) cũng có $\text{std} > \text{mean}$ qua 3 seeds (chứa $0\%$), tương tự `SafetyCarGoal1-v0`.
  - **Cần làm:**
    - Mở rộng câu lưu ý về phương sai cao / khoảng tin cậy chồng lấn $0\%$ trong Section 8.7 và caption của Table 6 để bao gồm cả `SafetyPointGoal1-v0`.