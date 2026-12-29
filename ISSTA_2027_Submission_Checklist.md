# ISSTA 2027 – Submission Checklist

> **Phạm vi:** Research Papers – ISSTA 2027  
> **Cập nhật theo CFP chính thức:** 28/12/2026  
> **Lưu ý:** Đây là checklist hỗ trợ kiểm tra trước khi nộp bài, không thay thế CFP. Nếu ban tổ chức cập nhật hướng dẫn, hãy ưu tiên nội dung mới nhất trên website chính thức.

---

## 1. Mốc thời gian quan trọng

Theo trang Important Dates của ISSTA 2027 (múi giờ **AoE – Anywhere on Earth, UTC−12**):

| Mốc | Thời hạn |
|---|---:|
| Mandatory Abstract Submission | **08/01/2027** |
| Full Paper Submission | **11/01/2027** |
| Author Response Period | 22–25/03/2027 |
| Initial Notification (including Early Reject) | 20/04/2027 |
| Major Revision Submission (nếu được mời) | 20/05/2027 |
| Final Notification | 17/06/2027 |
| Camera-Ready | 22/07/2027 |
| Hội nghị | 07–10/09/2027, Singapore |

- [ ] Đã tạo submission trên [ISSTA 2027 HotCRP](https://issta2027.hotcrp.com/).
- [ ] Đã nộp abstract trước hạn bắt buộc.
- [ ] Đã nộp full paper trước hạn.
- [ ] Đã kiểm tra lại deadline theo múi giờ AoE (UTC−12), không nhầm với giờ Việt Nam.

---

## 2. LaTeX template và giới hạn số trang

### 2.1. Khai báo LaTeX

- [x] Sử dụng ACM `acmart` với đúng khai báo:

```latex
\documentclass[acmsmall,screen,review,anonymous]{acmart}
```

- [x] Dùng mẫu `sample-acmsmall-conf.tex` trong thư mục `samples` của gói `acmart` làm cơ sở.
- [x] Giữ bố cục **một cột (single-column)** theo yêu cầu.
- [x] Không tự ý thay đổi lề, font, cỡ chữ, giãn dòng hoặc các thông số định dạng để vượt qua giới hạn trang.
- [x] Kiểm tra bản PDF cuối cùng được tạo từ đúng cấu hình review/anonymous.

### 2.2. Page limit

- [x] Phần nội dung thuộc giới hạn không vượt quá **18 trang**.
- [x] Đã tính toàn bộ nội dung chính, hình, bảng, phụ lục (Appendix) và các phần khác nằm trước References.
- [x] Mục **Data Availability** được đặt trước References và **không tính** vào giới hạn 18 trang.
- [x] **References không giới hạn số trang** theo CFP.
- [x] Không dựa vào việc thu nhỏ font, chỉnh lề hoặc nén giãn dòng để xử lý tình trạng vượt trang.

> CFP nêu rõ giới hạn 18 trang là nghiêm ngặt; nội dung vượt giới hạn (ngoại trừ Data Availability và References) có thể bị desk-reject.

---

## 3. Các mục và nội dung bắt buộc

### 3.1. Data Availability

- [x] Có một section riêng tên chính xác là `Data Availability`.
- [x] Đặt section này **trước `References`** (khuyến nghị đặt ngay trước References để dễ kiểm tra).
- [x] Nêu rõ nơi truy cập dữ liệu và cơ chế tạo ra bằng chứng hỗ trợ các claim chính của bài báo.
- [x] Xem xét cung cấp code, scripts, configuration, datasets, logs hoặc các artifact cần thiết để kiểm chứng kết quả.
- [x] Nếu cung cấp artifact, bảo đảm liên kết hoặc file đính kèm không tiết lộ danh tính tác giả.
- [x] Nếu artifact không thể hoặc không phù hợp để chia sẻ, giải thích rõ lý do trong mục này.
- [x] Kiểm tra nội dung Data Availability không vô tình tiết lộ tên cá nhân, tổ chức, phòng lab, doanh nghiệp hoặc repository có thể nhận diện nhóm tác giả.

**Lưu ý quan trọng về artifact:** ISSTA yêu cầu tác giả cung cấp artifact cho Program Committee thông qua supplementary material đã ẩn danh hoặc repository riêng tư/công khai đã ẩn danh, **hoặc giải thích vì sao không thể/không nên cung cấp**. CFP nói rõ việc chia sẻ artifact không phải điều kiện bắt buộc để nộp hoặc được chấp nhận, nhưng có thể ảnh hưởng đến đánh giá của PC; ít nhất một reviewer có thể kiểm tra dữ liệu được cung cấp.

Các cách được CFP gợi ý:
- Anonymous/private repository kết hợp [anonymous.4open.science](https://anonymous.4open.science/).
- Supplementary Materials trên form nộp bài HotCRP.
- Sau khi bài được chấp nhận, cân nhắc lưu trữ artifact lâu dài trên [Zenodo](https://zenodo.org/), [Figshare](https://figshare.com/), [Software Heritage](https://www.softwareheritage.org/) hoặc [OSF](https://osf.io/).

### 3.2. Paper type và research area

- [ ] Chọn đúng Research Area trên hệ thống nộp bài.
- [ ] Chọn đúng Paper Type: Research Paper, Experience Paper hoặc Replicability Study.
- [ ] Nếu nộp Experience Paper, ghi rõ `(Experience Paper)` trong tiêu đề theo hướng dẫn.
- [ ] Nếu nộp Replicability Study, ghi rõ `(Replicability Study)` trong tiêu đề theo hướng dẫn.
- [ ] Nếu nộp Research Paper thông thường, không tự thêm nhãn Experience/Replicability.

---

## 4. Double-anonymous reviewing – Ẩn danh tác giả

ISSTA 2027 áp dụng **double-anonymous reviewing**. Bản nộp không được tiết lộ danh tính tác giả bằng bất kỳ cách nào.

### 4.1. Trong bản thảo

- [x] Không có tên tác giả.
- [x] Không có affiliation, tên trường, công ty, phòng lab hoặc đơn vị công tác.
- [x] Không có email, địa chỉ cá nhân hoặc thông tin liên hệ nhận diện.
- [x] Không để lời cảm ơn (Acknowledgments) làm lộ tác giả hoặc cộng tác viên.
- [x] Không để thông tin tài trợ/grant number làm lộ danh tính nhóm nghiên cứu.
- [x] Kiểm tra nội dung trong footnote, caption, appendix, supplementary note và phần mô tả thí nghiệm để loại bỏ thông tin nhận diện.

> CFP yêu cầu không tiết lộ danh tính tác giả và xóa tên/đơn vị. Acknowledgments và funding không được nêu thành một danh sách cấm riêng, nhưng cần bỏ hoặc ẩn danh trong bản review nếu chúng có thể nhận diện nhóm.

### 4.2. Tự trích dẫn

- [ ] Khi trích dẫn công trình trước đây của nhóm, viết ở ngôi thứ ba.
- [ ] Không dùng cách diễn đạt như `our previous work`, `our prior study` hoặc `in our previous paper` khi điều đó làm lộ danh tính.
- [ ] Có thể dùng cách diễn đạt trung tính như `the prior work of Nguyen et al. [X]` hoặc `Nguyen et al. [X] previously showed ...`.
- [ ] Không xóa hoặc làm sai lệch thông tin thư mục của công trình đã công bố; chỉ điều chỉnh cách diễn đạt trong nội dung để giữ ẩn danh.

### 4.3. PDF và metadata

- [x] Kiểm tra PDF Properties / Document Properties.
- [x] Loại bỏ Author, Creator, Company hoặc metadata khác có thể nhận diện tác giả.
- [x] Kiểm tra tên file PDF không chứa tên người dùng, tên nhóm hoặc tên tổ chức.
- [x] Kiểm tra tên thư mục, đường dẫn build, log hoặc thông tin máy tính không bị nhúng vào PDF.
- [x] Mở PDF đã xuất và kiểm tra thủ công toàn bộ trang, bao gồm header/footer, chú thích và phụ lục.

---

## 5. Artifact, source code và dữ liệu thực nghiệm

- [ ] Artifact có thể tái tạo hoặc kiểm tra các kết quả chính trong bài.
- [ ] Có README hướng dẫn cài đặt, dependency, cấu hình và cách chạy.
- [ ] Ghi rõ phiên bản phần mềm, thư viện, mô hình, môi trường và seed cần thiết (nếu có).
- [ ] Có script hoặc hướng dẫn tạo lại bảng, hình và số liệu chính.
- [ ] Kiểm tra các đường dẫn, URL, badge, commit, username và tên organization trong repository.
- [ ] Xóa hoặc thay thế username, email, tên trường, tên công ty, tên lab và thông tin cá nhân khỏi source code khi chúng có thể tiết lộ danh tính.
- [ ] Kiểm tra Git remote, commit metadata, AUTHORS, `CITATION.cff`, LICENSE, README, package metadata và file cấu hình.
- [ ] Kiểm tra notebook, log, CSV, JSON, YAML, cache và file kết quả không chứa thông tin nhận diện.
- [ ] Không đưa API key, token, password, private key hoặc dữ liệu nhạy cảm vào artifact.
- [ ] Kiểm tra artifact có thể truy cập bằng đúng quyền mà reviewer được cấp.
- [ ] Thử mở liên kết artifact trong cửa sổ ẩn danh hoặc bằng một tài khoản không có quyền của tác giả.
- [ ] Đảm bảo artifact không yêu cầu reviewer đăng nhập bằng tài khoản cá nhân của tác giả.

### Kiểm tra riêng đối với Git

Chạy trong repository artifact và kiểm tra các thông tin có thể nhận diện:

```bash
git remote -v
git log -n 10 --format='%h %an <%ae> %s'
git config --list
```

- [ ] Không để remote URL chứa username hoặc organization có thể nhận diện.
- [ ] Kiểm tra author/committer metadata trong lịch sử commit.
- [ ] Không tự ý viết lại lịch sử Git nếu chưa đánh giá ảnh hưởng đến tính toàn vẹn và khả năng kiểm tra artifact; tạo bản anonymous riêng khi cần.

---

## 6. Chính sách AI và tính toàn vẹn học thuật

ISSTA 2027 áp dụng [ACM Policy on Authorship](https://www.acm.org/publications/policies/new-acm-policy-on-authorship) và [ACM FAQ về sử dụng AI](https://www.acm.org/publications/policies/frequently-asked-questions).

### 6.1. Khi AI tham gia vào quá trình nghiên cứu

- [ ] Nếu AI được dùng trong các hoạt động nghiên cứu liên quan trực tiếp đến kết luận, mô tả cụ thể việc sử dụng trong **Methods**.
- [ ] Mô tả các hoạt động liên quan, ví dụ: thiết kế phương pháp, lựa chọn nguồn dữ liệu, thiết kế thí nghiệm, tạo/thu thập dữ liệu, viết code, triển khai model, chạy mô phỏng, phân tích dữ liệu, kiểm thử, xác thực kết quả hoặc triển khai phần mềm.
- [ ] Nêu công cụ/model được dùng, vai trò của nó và phần việc do AI thực hiện đủ chi tiết để người đọc hiểu được quy trình nghiên cứu.
- [ ] Kiểm chứng độc lập kết quả, code, số liệu, biểu đồ và kết luận do AI hỗ trợ tạo ra.

### 6.2. AI hỗ trợ viết bài

- [ ] Phân biệt AI hỗ trợ viết/chỉnh sửa câu chữ với AI tham gia trực tiếp vào quy trình nghiên cứu.
- [ ] Theo nội dung ACM được ISSTA 2027 trích dẫn, ACM hiện không yêu cầu khai báo riêng việc dùng AI chỉ để hỗ trợ viết submission.
- [ ] Dù sử dụng AI ở vai trò nào, tác giả vẫn chịu trách nhiệm về tính chính xác, nguyên gốc và hợp lệ của toàn bộ nội dung submission.

### 6.3. Các hành vi bị nghiêm cấm

- [ ] Không tạo hoặc sử dụng kết quả thực nghiệm giả.
- [ ] Không tạo hoặc sử dụng citations/references bịa đặt, hallucinated hoặc không thể kiểm chứng.
- [ ] Không tạo hoặc sử dụng dataset giả để củng cố claim.
- [ ] Không đạo văn hoặc đưa nội dung do AI tạo mà không ghi nhận/ghi nguồn theo quy định áp dụng.
- [ ] Không đưa tài liệu mật hoặc tài liệu không công khai vào công cụ AI khi chưa được phép.
- [ ] Không chèn hidden text, chữ trắng, chỉ dẫn ẩn hoặc nội dung đối kháng nhằm thao túng reviewer hay hệ thống AI hỗ trợ phản biện.
- [ ] Không dùng prompt injection hoặc bất kỳ kỹ thuật nào nhằm tác động không phù hợp đến quá trình đánh giá.

> CFP nêu rõ references giả/hallucinated đã được xác nhận có thể dẫn đến desk-reject mà không qua phản biện. Prompt injection hoặc hidden instructions có thể dẫn đến desk-reject và các biện pháp xử lý khác theo quyết định của Program Chairs.

---

## 7. References và trích dẫn

- [ ] Mỗi reference đều tồn tại và có thể kiểm chứng qua nguồn đáng tin cậy (publisher, DOI, trang hội nghị/tạp chí hoặc kho lưu trữ chính thức).
- [ ] Kiểm tra chính xác title, author list, venue, year, volume/pages và DOI/URL (nếu có).
- [ ] Đối chiếu từng citation trong nội dung với một mục tương ứng trong References.
- [ ] Đảm bảo không có reference trong danh mục nhưng không được trích dẫn, trừ khi định dạng hoặc nội dung thực sự yêu cầu.
- [ ] Kiểm tra các preprint/arXiv: không trình bày preprint như một bài đã được peer-review nếu chưa được xuất bản tại venue.
- [ ] Kiểm tra DOI và URL có dẫn đến đúng tài liệu.
- [ ] Kiểm tra các trích dẫn tự thân được viết ở ngôi thứ ba.
- [ ] Không sử dụng citation do AI đề xuất nếu chưa tự xác minh.
- [ ] Có thể dùng citation dạng numeric hoặc author-year theo CFP; giữ một kiểu nhất quán trong toàn bài.

---

## 8. Originality, simultaneous submission và đạo văn

- [ ] Bài báo trình bày kết quả nguyên gốc và chưa được xuất bản trước đó theo yêu cầu của CFP.
- [ ] Bài không đồng thời được gửi hoặc đang được xem xét tại venue khác trong thời gian ISSTA đánh giá.
- [ ] Kiểm tra mức độ trùng lặp với preprint, thesis, technical report, bài workshop hoặc công trình trước của nhóm.
- [ ] Trích dẫn và phân biệt rõ phần kế thừa từ công trình trước với đóng góp mới của bài hiện tại.
- [ ] Không tái sử dụng hình, bảng, văn bản hoặc dữ liệu của bên khác khi chưa có trích dẫn/giấy phép phù hợp.
- [ ] Kiểm tra tuân thủ ACM Policy and Procedures on Plagiarism và ACM Policy on Prior Publication and Simultaneous Submissions.

---

## 9. Chất lượng khoa học và khả năng kiểm chứng

### 9.1. Claims và phương pháp

- [ ] Mỗi claim chính đều có bằng chứng tương ứng trong bài.
- [ ] Phương pháp đủ chi tiết để người đọc hiểu cách tạo ra bằng chứng cho các claim.
- [ ] Nêu rõ assumptions, research questions/hypotheses (nếu có), variables, metrics và experimental setup.
- [ ] Giải thích baseline, đối chứng, cấu hình và lý do lựa chọn.
- [ ] Báo cáo số lần chạy, cách lấy mẫu, random seed hoặc quy trình lặp lại khi phù hợp.
- [ ] Phân tích độ bất định, độ biến thiên và ý nghĩa thống kê khi phương pháp yêu cầu.
- [ ] Có ablation hoặc phân tích bổ sung khi cần để hỗ trợ các kết luận quan trọng.
- [ ] Nêu Threats to Validity và giới hạn của nghiên cứu.
- [ ] Không đưa ra kết luận mạnh hơn mức bằng chứng thực nghiệm hỗ trợ.

### 9.2. Tables, figures và presentation

- [ ] Tất cả hình/bảng đều được nhắc đến và giải thích trong nội dung.
- [ ] Caption đủ rõ để hiểu hình/bảng mà không phải suy đoán.
- [ ] Chữ, trục, legend và ký hiệu trong hình đọc được ở kích thước PDF bình thường.
- [ ] Đơn vị đo, số chữ số thập phân và quy ước ký hiệu nhất quán.
- [ ] Các con số trong abstract, main text, tables và figures khớp nhau.
- [ ] Không có placeholder, TODO, comment nội bộ hoặc nội dung chưa hoàn thiện.
- [ ] Ngôn ngữ rõ ràng, không có lỗi ngữ pháp hoặc câu mơ hồ nghiêm trọng.

---

## 10. Kiểm tra cuối trước khi upload

### PDF

- [x] Biên dịch sạch, không có lỗi LaTeX.
- [x] Đúng template và option của ISSTA 2027.
- [x] Đúng single-column layout.
- [x] Phần nội dung tính trang không vượt quá 18 trang.
- [x] Data Availability đặt trước References.
- [x] PDF không chứa tên tác giả/đơn vị hoặc metadata nhận diện.
- [x] Không có hidden text, chữ trắng hoặc nội dung prompt injection.
- [x] Không có hình/bảng bị tràn, che khuất, cắt mất hoặc có độ phân giải quá thấp.

### Artifact và supplementary materials

- [ ] Artifact/supplementary materials đã được ẩn danh.
- [ ] URL/repository hoạt động và reviewer có thể truy cập.
- [ ] README hướng dẫn đầy đủ.
- [ ] Không chứa credentials, dữ liệu riêng tư hoặc thông tin tổ chức không được phép công khai.
- [ ] Data Availability mô tả đúng trạng thái artifact thực tế.

### HotCRP submission

- [ ] Đã chọn đúng track/category và Research Area.
- [ ] Tiêu đề trên HotCRP khớp với tiêu đề trong PDF.
- [ ] Abstract trên HotCRP khớp với bản thảo.
- [ ] Danh sách tác giả và thứ tự tác giả đã được xác nhận chính xác.
- [ ] Đã khai báo đầy đủ thông tin theo form submission.
- [ ] Đã upload đúng PDF và supplementary materials (nếu có).
- [ ] Đã mở lại file đã upload để kiểm tra, không chỉ kiểm tra file local.

> **Quan trọng:** CFP ISSTA 2027 nêu rằng tên/danh sách tác giả và tiêu đề trong camera-ready không thể thay đổi so với bản đã nộp. Hãy xác nhận chính xác các thông tin này trước khi submit.

---

## 11. Các đường dẫn chính thức

1. [ISSTA 2027 – Research Papers / Call for Papers](https://conf.researchr.org/track/issta-2027/issta-2027-research-papers)
2. [ISSTA 2027 – Important Dates](https://conf.researchr.org/dates/issta-2027)
3. [ISSTA 2027 – HotCRP Submission](https://issta2027.hotcrp.com/)
4. [ACM Policy on Authorship](https://www.acm.org/publications/policies/new-acm-policy-on-authorship)
5. [ACM FAQ về Authorship và Generative AI](https://www.acm.org/publications/policies/frequently-asked-questions)
6. [ACM `acmart` LaTeX class](https://www.acm.org/publications/proceedings-template)
7. [anonymous.4open.science](https://anonymous.4open.science/)

---

## 12. Nhật ký kiểm tra

| Ngày kiểm tra | Người kiểm tra | Phiên bản PDF/commit | Kết quả | Ghi chú |
|---|---|---|---|---|
| YYYY-MM-DD |  |  | Chưa kiểm tra / Đạt / Cần sửa |  |
| YYYY-MM-DD |  |  | Chưa kiểm tra / Đạt / Cần sửa |  |

