# To-Do List: Khắc phục các lỗi từ Math Audit (ISSTA 2027)

## 🔴 Ưu tiên cao (FAIL-MATH — Bắt buộc sửa)

- [x] **[F1] Bổ sung giả thiết chặn dưới trước thời điểm trigger trong Theorem 6.10**
  - **Vị trí:** Trang 6 (Theorem 6.10, dòng 639–656) và Trang 14 (Proof A.9(a), dòng 1554–1564).
  - **Vấn đề:** Chứng minh A.9(a) cần $f_t = 1 + \lambda D_t \ge 0$ cho $t < \nu$ để áp dụng bất đẳng thức Ville, nhưng phát biểu định lý chỉ giả thiết $|D_t| \le \kappa$ cho $t \ge \nu$.
  - **Hành động:** Bổ sung giả thiết $D_t \ge -2\kappa^2/\mu$ (hoặc $|D_t| \le \kappa$) cho **mọi** $t \ge 1$ ngay trong phát biểu của Theorem 6.10.

## 🟡 Ưu tiên trung bình (AMBIGUOUS-DEF — Cần làm rõ / Đối chiếu)

- [x] **[F2] Đồng bộ phạm vi $\mathcal{H}_0(V)$ giữa Theorem 6.6, Algorithm 2 và Proof A.6**
  - **Vị trí:** Trang 3 (Def. 4.1–4.2), Trang 4 (Alg. 2, dòng 2), Trang 5 (Thm. 6.6), Trang 14 (Proof A.6).
  - **Vấn đề:** Alg. 2 (dòng 2) báo động ngay lập tức khi $D_t < -\kappa_-$, nên mức $\alpha$ chỉ đúng với các luật trong $\mathcal{H}_0(V)$ thỏa mãn Assumption 2.
  - **Hành động:** Định nghĩa rõ $\mathcal{H}_0(V, \kappa_-)$ hoặc nêu trực tiếp trong Theorem 6.6 rằng đảm bảo level-$\alpha$ áp dụng cho các luật thuộc $\mathcal{H}_0(V)$ thỏa mãn Assumption 2.

- [x] **[F3] Kiểm tra chéo số liệu trong bảng và văn bản (CSV / LaTeX / PDF)**
  - **Vị trí:**
    - Table 3 (Trang 9) vs. Mục 8.4 (Trang 8, dòng 872): `CC-Mix` trên Nav-2D `starve-U-L` (`14.7 ± 14.0` hay `44.7 ± 14.0`).
    - Table 6 (Trang 16): `U-L` trên `SafetyCarGoal1-v0` `PGD 0.05` (`1.0 ± 0.0` hay `0.0 ± 0.0`).
  - **Hành động:** Mở file gốc `code/results/*.csv` và file PDF đã biên dịch để kiểm tra xem đây là lỗi gõ nhầm hay chỉ là lỗi hiển thị/OCR, sau đó đồng bộ hóa Table 3 và Mục 8.4.

- [x] **[F4] Ghi chú rõ KL hữu hạn (finite-horizon) trong chú thích của Table 2**
  - **Vị trí:** Table 2 (Trang 9) so với Table 1 (Trang 7).
  - **Vấn đề:** Giá trị KL của $h$-transform ở Table 2 (`3.05`, `1.81`, `3.62`) thấp hơn giá trị chính xác ở Table 1 (`3.0846`, `1.8197`, `5.1882`) do bị cắt theo horizon $H$ và ước lượng Monte Carlo.
  - **Hành động:** Thêm cụm từ *"empirical finite-horizon KL cost"* vào caption của Table 2 để người đọc không hiểu nhầm là sai số tính toán.

## 🟢 Ưu tiên thấp (WARN-SPARSE — Giới hạn phạm vi tuyên bố)

- [x] **[F5] Làm rõ phạm vi kết quả của RQ6 trong Abstract và Conclusion**
  - **Vị trí:** Abstract (Trang 1), Conclusion (Trang 11), Mục 8.7 (Trang 9–10), Table 6 (Trang 16).
  - **Vấn đề:** Trên bài toán RL liên tục (RQ6), các monitor đề xuất hoặc vi phạm mức false-alarm $\alpha$ (`CC-Mix-8`), hoặc có tỷ lệ phát hiện 0% (`Ratio-PAC`, `Ratio-CUSUM`).
  - **Hành động:** Rà soát lại câu chữ ở Abstract và Conclusion để đảm bảo không vô tình khẳng định các monitor mới hoạt động tốt trên RL liên tục; nhấn mạnh RQ6 là kết quả chẩn đoán (diagnostic result) chỉ ra nút thắt của neural-certificate drift.