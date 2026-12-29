# TODO: Chỉnh sửa bài báo cho ISSTA '27 (Stealth Has a Price)

Danh sách các đầu việc cần thực hiện theo thứ tự ưu tiên từ bản hướng dẫn `issta_revision_guide.md` (áp dụng cho định dạng `acmsmall`, tuân thủ nghiêm ngặt giới hạn $\le 18$ trang thân + phụ lục không tính `Data Availability` và `References` trong `ISSTA_2027_Submission_Checklist.md`).

---

## Giai đoạn 1: Kiểm toán Log & Vá Lỗi Toán Học / Lý Thuyết (Làm trước khi sửa văn bản)

- [x] **P0-1 · Khôi phục công thức bị cắt cụt ở Theorem 6.10(c)** (§6.5, tr. 8)
  - [x] Đã xác nhận bất đẳng thức $\mathbb{Q}(\tau \le T, \tau < \infty \mid \mathcal{F}_{\nu-1}) \le 4\kappa^2(\log A + \frac{1}{2})/(m\mu^2)$ hiển thị đầy đủ ở trang 8, khớp Appendix A.9.
- [x] **P0-2 · Kiểm toán ô số liệu `3.1 ± 18.4%` trong Table 6** (§7.6, tr. 14)
  - [x] Đã đối chiếu `outputs/rq6/rq6_safety_gym.csv` trên `DAB`, `Illus. 0.1`, `SafetyPointGoal1-v0` seeds `{0, 2}`: seed 0 = `10.14%`, seed 2 = `36.11%` $\implies$ mean = `23.13%`, std = `18.36%` (`23.1 ± 18.4%` trong PDF là hợp lệ toán học với $n=2$).
- [x] **Kiểm tra phiên bản phần mềm trong Artifact** (Table 6 tr. 14 & Data Availability tr. 19)
  - [x] Đã đối chiếu `requirements-rq6.txt` (`torch>=2.1`, `gymnasium==0.28.1`) với provenance node GPU (`Python 3.10.22 / PyTorch 2.14.1 CUDA / MuJoCo EGL`).
- [ ] **(Tùy chọn) Chạy thêm 2 seed cho Nav-2D `starve-DAB`** *(Giữ $n=3$ seed để bảo toàn bảng số liệu và thực hiện P0-4 trong Giai đoạn 2).*

---

## Giai đoạn 2: Cập Nhật Văn Bản, Bảng Biểu & Hình Vẽ

- [x] **P0-3 · Bổ sung độ trễ End-to-End song song với độ trễ Update** (Abstract tr. 1, §1 tr. 2, Table 6 tr. 14, §10 tr. 16)
  - [x] Đã ghi rõ cả 4 nơi: `< 0.1 ms` $p_{50}$ `monitor.update()` đi kèm `0.024–0.241 ms` $p_{50}$ (`0.046–0.341 ms` $p_{99}$) end-to-end.
- [x] **P0-2 · Làm rõ phạm vi chẩn đoán của `SafetyPointGoal1-v0` vs. `SafetyCarGoal1-v0`** (§7.6 tr. 14, §9.1 tr. 15)
  - [x] Đã nêu rõ trong Table 6, §7.6 và §9.1 rằng trên `PointGoal` `{0, 2}`, `Trig.`/`Starve` làm giảm nhẹ vi phạm (`-3.3/-3.0 pp`), còn `CarGoal` (`+22.7/+8.2 pp`) là bài kiểm tra tấn công chủ động chính.
- [x] **P0-4 · Làm rõ ý nghĩa thống kê của MWU $U=9$ ($n=3$ seed)** (§9.1, tr. 15)
  - [x] Đã sửa thành *"complete 3-seed separation from DAB (MWU $U=9$, exact two-sided $p=0.10$ for $n=3$ seeds), with significance anchored on pooled Fisher tests ($p_{\mathrm{Holm}} < 10^{-170}$)"*.
- [x] **Figure 4(a) (tr. 11):** Đã cập nhật chú thích legend thành `LR-Mix, Nav-2D (oracle class, model)` khớp Table 2.

---

## Giai đoạn 3: Hoàn Thiện Artifact & Kiểm Tra Quy Chuẩn ISSTA (Pre-Submission Gate)

- [x] **P0-5 · Bổ sung liên kết Artifact ẩn danh** (Data Availability, tr. 19)
  - [x] Đã ghi rõ *"submitted as anonymized supplementary material (archival Zenodo DOI upon acceptance)"* và quét toàn bộ repo (`scripts/`, `configs/`, `src/`, `outputs/`, `paper/*.tex`) đảm bảo sạch dấu vết tác giả/EC2/đường dẫn cá nhân.
- [x] **Kiểm tra giới hạn số trang & ẩn danh PDF**
  - [x] Thân bài + Ethics + Appendices A–C nằm gọn trong **18 trang** ($\le 18$ trang chuẩn ISSTA 2027), `Data Availability` + `References` ở trang 19–21; `0` lỗi LaTeX, `0` undefined refs, `0` `Overfull \hbox`.
  - [x] Đã xóa sạch `Author`, `Creator`, `Producer`, `Subject`, `Keywords`, `Metadata Stream` qua `pdfinfo`.
