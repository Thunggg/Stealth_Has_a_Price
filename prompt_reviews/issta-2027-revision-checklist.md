# TODO — Lộ trình sửa bài ISSTA 2027 (`stealth-emonitor`)

Tài liệu theo dõi các đầu việc cần hoàn thành dựa trên báo cáo tiền kiểm duyệt ISSTA 2027. **Mục tiêu:** Khắc phục toàn bộ lỗi `C1–C3` và `M3` để thoát ngưỡng *Weak Reject (2.5)*, đồng thời hoàn thành `M1–M2`, `M4`, `m2` để đẩy bài vào vùng *Accept*.

---

## 1. BẮT BUỘC SỬA TRƯỚC KHI NỘP (Must-Fix — Chặn Reject)

### \[C1\] Sửa 4 lỗi triển khai nghiêm trọng trong RQ6

* \[x\] **Sửa `UL(horizon)` $\to$ `UL(km)`:** Trong `src/stealth_emonitor/experiments/run_rq6.py` (dòng \~262, `build_rq6_monitors`), truyền `km = cert["kappa_minus_p99"]` làm `B_loss` thay vì `horizon=500`.
* \[x\] **Sửa `BehaviorGuard`:** Trong `run_rq6.py` (dòng \~302–315, `run_attacks_and_monitors`), tính `ref_act = policy_fn(obs_true)` trên trạng thái sạch thay vì `ref_act = act.copy()` sau khi đã nhiễu `obs_in`. Hiệu chỉnh `BehaviorGuard.fit` khớp với hành động tham chiếu (hoặc cài đặt đúng KDE-BDS của Yu et al. \[48\] trong `src/stealth_emonitor/baselines/behavior_guard.py`).
* \[x\] **Sửa rò rỉ `obs_in` trong `CUSUM-TD`:** Đảm bảo `val` và `nval` đều được tính trên trạng thái cảm biến tin cậy (`obs_true`, `nobs`) thay vì trộn `obs_in` bị nhiễu với `nobs` sạch (hoặc tách rõ nếu định nghĩa lại mô hình đe dọa).
* \[x\] **Sửa điều kiện cảnh báo sớm chặt ($T < \tau$):** Trong `run_rq6.py` (dòng \~346), đổi `al <= tau_arr` thành kiểm tra chặt `al < tau_arr` (ghi nhận báo động trước bước vi phạm `cost > 0`).
* \[x\] Chạy lại RQ6 và cập nhật lại toàn bộ **Table 6** và **§8.6**.

### \[C2\] Khắc phục chứng chỉ neural & hiệu chỉnh PAC trong RQ6

* \[x\] **Ép điều kiện biên $V(x) \ge 1$ trên vùng nguy hiểm $\mathcal{U}$:** Trong `run_rq6.py` (`fit_certificate`, dòng \~176–247), phạt mất mát unsafe trên `nobs` (trạng thái sau bước vi phạm `cost > 0`) thay vì `obs`, kết hợp cân bằng mẫu unsafe hoặc dịch biên kiến trúc để đạt `min_V_unsafe >= 1.0` (hiện tại là `0.0015–0.0118`).
* \[x\] **Sửa `PACCalibrator`:** Trong `src/stealth_emonitor/methods/pac_calibrator.py`, hiệu chỉnh $\eta_{\text{PAC}}$ dựa trên **kỳ vọng có điều kiện của drift** $\hat{\mathbb{E}}[V(x_{t+1}) \mid x_t] - V(x_t)$ (qua multi-sample rollout hoặc hồi quy/binning) thay vì phân vị 99% của nhiễu đơn bước $V(x_{t+1}) - V(x_t)$.
* \[x\] Xác minh `Ratio-PAC` và `Ratio-CUSUM` không còn bị ép về `0.0%` catch do lỗi hiệu chỉnh.

### \[C3\] Thay thế tấn công nhiễu Gaussian vô hại trong RQ6

* \[x\] Trong `src/stealth_emonitor/attacks/rl_attacks.py` (dòng \~27–74), thay nhiễu Gaussian trung bình 0 ở `trigger_action_attack`, `starvation_action_attack` và `illusory_kl_attack` bằng tấn công có định hướng vào vùng nguy hiểm (ví dụ: gradient ascent theo cost critic / khoảng cách tới hazard / $V_\phi$, hoặc backdoor policy).
* \[x\] Xác minh các tấn công mới làm tăng rõ rệt tỷ lệ vi phạm so với mức danh định (ví dụ $\ge 2\times$ nominal) trước khi đánh giá tỷ lệ bắt sớm của monitor.

### \[M3\] Đồng bộ 6 sai lệch số liệu & văn bản giữa bài viết và artifact

* \[x\] **RQ2b `|G|=8` (`74/74` vs `81`):** Chạy thật `CC-Mix-8` trong `src/stealth_emonitor/experiments/run_rq2b.py` và cập nhật lại con số chính xác ở **Introduction (trang 2)**.
* \[x\] **Khoảng `eta_pac` (§8.6, trang 14):** Sửa lại khoảng thực tế theo từng seed (`[0.0597, 0.0855]`) thay vì trộn trung bình theo môi trường (`[0.072, 0.079]`) với `mean(V0)` theo từng seed.
* \[x\] **Giới hạn $\alpha < \epsilon$ (§8.3, trang 10):** Bổ sung cụm *"on tight certificates"* cho câu `highest when \alpha < \epsilon: LR-Mix 11.7% vs. 62% bound` (và nêu rõ trường hợp `LQR-cosh` nếu cần).
* \[x\] **Số vi phạm `starve-U-L` (Table 3 caption & §8.4, trang 12–13):** Sửa `16–28` $\to$ `16–27` (khớp CSV: `16, 27, 23`).
* \[x\] **Đường dẫn & số dòng code (§7, trang 9):** Sửa `code/` (\~900 dòng) $\to$ `src/stealth_emonitor/` (ghi rõ số dòng core vs. toàn bộ package \~3.6k non-blank LOC).
* \[x\] **Kiểm tra `simulation.py`:** Xác nhận RQ1–RQ5 dùng điều kiện cảnh báo sớm chặt $T < \tau$.

### \[m1 / m5\] Vệ sinh format & tài liệu tham khảo (Tránh Desk-Reject)

* \[x\] **Trang 1 (ACM Reference Format):** Sửa lỗi lặp `"In Proceedings of Proceedings of the ACM SIGSOFT..."` và kiểm tra lại header/metadata theo mẫu chính thức `acmsmall` của ISSTA 2027 (PACMSE).
* \[x\] **Rà soát toàn bộ 51 tài liệu tham khảo (pp. 19–21):** Kiểm tra chính xác tiêu đề, tác giả, năm, venue, DOI/arXiv ID; đặc biệt xử lý Ref **\[3\]** (bài ẩn danh đang under-review ICLR 2027) và sửa năm Ref **\[46\]** (`2026` $\to$ `2025` cho ICTAC 2025).

---

## 2. NÊN SỬA ĐỂ ĐẨY LÊN ACCEPT (Should-Fix)

### \[M1\] Mở rộng tính khái quát (External & Conclusion Validity)

* \[x\] Kích hoạt và đưa vào bài ít nhất 1 benchmark liên tục có chứng chỉ hợp lệ (kiểm tra `src/stealth_emonitor/envs/lqr2d.py` + `calibrate_lqr_cert` đã có sẵn trong repo).
* \[x\] Tăng số seed (từ 3 lên 5–10 seed cho RQ2–RQ5) hoặc bổ sung khoảng tin cậy Clopper-Pearson/bootstrap và kiểm định thống kê (Mann-Whitney U / $\hat{A}_{12}$).
* \[x\] Bổ sung mục **Conclusion validity** vào **§10.1 Threats to Validity**.

### \[M2\] Củng cố đánh giá `CC-Mix` trước đối thủ thích nghi

* \[x\] Thêm một **attacker thích nghi nhắm trực tiếp vào `CC-Mix`** trong RQ3 (ví dụ: tối đa hóa quadratic variation $QV$ hoặc tối thiểu hóa log-wealth của `CC-Mix` khi đi vào $\mathcal{U}$) để đánh giá white-box đối xứng.
* \[x\] Thử nghiệm **trọng số hỗn hợp không đều** cho `CC-Mix` (ví dụ đặt trọng số $0.5$ cho thành phần `Direct` $\rho=1$) để giảm phạt $\log |G|$ trên tấn công tĩnh (`Nav-2D`) mà vẫn giữ khả năng chống starvation.
* \[x\] Hiệu chỉnh lại câu chữ ở **Abstract** và **Introduction** để không phóng đại phạm vi thắng của `CC-Mix`.

### \[M4\] Bổ sung định nghĩa toán học & giải thích mô hình đe dọa

* \[x\] Thêm công thức định nghĩa ngắn gọn và điều kiện hợp lệ của `TemperedLRMix`, `Ratio-PAC`, `Ratio-CUSUM`, và `CUSUM-TD` vào **§5 / Appendix B**.
* \[x\] Giải thích rõ kiến trúc **trusted sensor** (§3, Fig. 2): tại sao monitor thấy $x_t$ sạch trong khi policy $\pi$ nhận $o_t$ bị nhiễu (ví dụ: bộ quan sát an toàn độc lập tần số thấp / kiến trúc Simplex, và trọng tâm chính là kênh actuation/backdoor).
* \[x\] Nêu rõ giới hạn $\mathbb{Q} \ll_{\text{loc}} \mathbb{P}$ trên policy xác định (deterministic PPO/MuJoCo) trong **§3** và **§10.1**.

### \[m2\] Tối ưu bố cục trang để đưa Table 6 lên phần chính (§8.6)

* \[x\] Thực hiện co gọn \~1.0 trang (để vẫn giữ tổng cộng $\le 18$ trang gồm phụ lục):
  * \[x\] Gộp Hình 2 và Hình 3 (trang 4) thành một hình song song gọn hơn (\~0.35 trang).
  * \[x\] Thu gọn khoảng trắng/comment của Algorithm 1 & 2 (\~0.25 trang).
  * \[x\] Rút gọn Proof Sketches ở §6 vì chứng minh đầy đủ đã có ở Appendix A (\~0.30 trang).
  * \[x\] Chuyển đoạn tham số ở Appendix B thành bảng 4 dòng (\~0.15 trang).
* \[x\] Chuyển **Table 6** từ Appendix B lên **§8.6**.
* \[x\] Thêm hộp tóm tắt **`Answer RQ5:`** và **`Answer RQ6:`** cho đồng bộ với §8.2–8.4.

---

## 3. HOÀN THIỆN & ARTIFACT EVALUATION (Nice-to-Have)

* \[x\] **\[m3\] Giải thích cơ chế `starve-DAB` (§8.4):** Thêm 2–3 câu giải thích tại sao `Direct` tụt từ `94.7%` xuống `1.4%` trong khi `CC-Mix` (nhờ các cược tỷ lệ $\rho < 1$ không bị triệt tiêu theo chu kỳ lên-xuống) đạt `70.3%`.
* \[x\] **\[m4\] Độ trễ end-to-end & log sạch:**
  * \[x\] Đo thêm độ trễ **end-to-end** bao gồm forward pass của neural certificate $V_\phi(x_t)$ (và critic cho `CUSUM-TD`), không chỉ thời gian cập nhật Python.
  * \[x\] Sửa lỗi rò rỉ file descriptor (`OSError: [Errno 24] Too many open files`) trong `run_rq6.py` / `SubprocVecEnv`.
  * \[x\] Ghi rõ thời gian chạy (\~22 giờ) và cấu hình GPU/CPU yêu cầu cho RQ6 trong `README.md` và mục **Data Availability**.
* \[x\] **Viết regression unit tests:** Bổ sung test trong `tests/` kiểm tra: `UL` nhận `km`, `BehaviorGuard` báo động trên PGD giả lập, `CUSUM-TD` không đọc `obs_in`, `al < tau` chặt, và `min_V_unsafe >= 1.0`.
* \[x\] **Tinh chỉnh trình bày:** Tăng độ tương phản cho các ô làm mờ trong Table 6 (`black!60` + in nghiêng thay vì `black!45`), thống nhất cách gọi `Appendix A` thay vì `Section A`, và ghi chú trong §8.1 rằng biến thể không gian `S-L` của Giacobbe et al. \[13\] không được đánh giá.

---

## 4. KIỂM TRA LẦN CUỐI TRƯỚC KHI NỘP (Final Pre-Submission QA)

* \[x\] Chạy toàn bộ `pytest` và `test_no_fake_results.py` đều PASS 100%.
* \[x\] Chạy lại script xuất bảng tự động (`export_paper_data.py`) và đối chiếu lại toàn bộ số liệu trong Abstract, Intro, Tables 1–6 với CSV gốc.
* \[x\] Kiểm tra lại giới hạn trang PDF (`acmsmall`, $\le 18$ trang gồm phụ lục, không tính Data Availability & References), không có `??`, không tràn lề.
* \[x\] Quét lại ẩn danh (PDF metadata + toàn bộ file trong `supplementary_artifacts.zip`) đảm bảo không lọt tên tác giả, đường dẫn cá nhân hay URL định danh.