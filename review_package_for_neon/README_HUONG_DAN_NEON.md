# Hướng dẫn gửi bài cho AI Neon trên Web để Review (ISSTA 2027)

Thư mục `review_package_for_neon/` đã được chuẩn bị sẵn, sạch dữ liệu ẩn danh (double-blind safe) và khớp 100% với bản PDF mới nhất (`main.pdf`, 15 trang).

## Chat 1 — Kiểm toán Toán học & Nhất quán Số liệu (PDF-Only)
1. Mở một đoạn chat mới trên **AI Neon (web)**.
2. Đính kèm **1 file**:
   - `main.pdf`
3. Dán toàn bộ nội dung file **`01_PROMPT_MATH_AUDIT.md`** vào khung chat và gửi (nếu Neon có Code Interpreter / Python, nó sẽ tự kiểm tra thêm các phép tính).

## Chat 2 — Full Pre-Submission PC Review (PDF + Artifacts)
1. Mở một đoạn chat mới khác trên **AI Neon (web)**.
2. Đính kèm **2 file**:
   - `main.pdf`
   - `supplementary_artifacts.zip` (chứa toàn bộ CSV thật `outputs/rq1..rq6`, `run_record.json`, bảng/CSV export, code `src/stealth_emonitor/`, tests, và log RQ6 đã làm sạch đường dẫn).
3. Dán toàn bộ nội dung file **`02_PROMPT_FULL_REVIEW.md`** (đã điền sẵn phần *Author-Provided Context*) vào khung chat và gửi.

> **Lưu ý:** Nếu bạn muốn Neon xuất bản tiếng Anh thuần thay vì song ngữ Anh + Việt ở phần tóm tắt, đổi dòng `Output language` trong `02_PROMPT_FULL_REVIEW.md` về `English`.
