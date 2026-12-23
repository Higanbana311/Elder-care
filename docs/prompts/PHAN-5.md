# Phần 5: SOS, cứu hộ & đánh giá

Màn mới: F33 chấm sao, R05 đánh giá của tôi, C19 tổng hợp đánh giá. Chức năng này làm sau cùng và được phép bỏ nếu nhóm thiếu thời gian; hãy học kỹ các màn cũ trước (prompt cuối).

**Trước khi dán prompt:** làm mục "Chuẩn bị một lần" trong [README](README.md). Mỗi prompt mở **một phiên Claude Code mới** tại thư mục gốc của repo.

## Prompt 1: làm đánh giá sau sự cố

```text
Bạn giúp tôi làm chức năng "Đánh giá sau sự cố" của dự án ElderCare. Tôi phụ trách PHẦN 5. Tôi mới học code và phải tự giải thích code này trước giảng viên, nên hãy viết đơn giản nhất có thể.

ĐỌC TRƯỚC, CHƯA VIẾT CODE:
- CLAUDE.md
- docs/prompts/QUY-UOC-CHUNG.md, đọc hết. Đây là hợp đồng với 4 bạn khác: tên collection, trường, API, mã lỗi, tên file, chỗ chèn code phải đúng từng chữ.
- Các file mẫu được nêu ở mục 3 của file đó, và các file đang có mà chức năng này phải chèn vào (mục 6).

CHUẨN BỊ:
- Chạy git status. Có thay đổi chưa commit thì dừng lại hỏi tôi.
- git fetch, rồi tạo nhánh feature/reviews từ origin/dev.
- Xem tên database trong MONGO_URI của backend/.env có phải eldercare_p5 không. Chỉ nói tên database, đừng in cả chuỗi kết nối. Không đúng thì dừng lại báo tôi.

MÀN CẦN LÀM: F33 chấm sao (app người thân); R05 đánh giá của tôi (app nhân viên hiện trường); C19 tổng hợp đánh giá (CMS, Admin). API #121–#124.

NGHIỆP VỤ:
- Chỉ đánh giá được sự cố đã đóng với kết quả "Đã cứu hộ" (CLOSED + RESCUED). Mỗi sự cố 1 lần, gửi rồi không sửa. Chỉ người thân của người già đó được đánh giá.
- F19 có thêm một khối: chưa đánh giá thì nút "Đánh giá" mở F33, đã đánh giá thì hiện số sao và nhận xét. Lấy bằng #122. Hỏi #122 lỗi thì ẩn khối này, F19 vẫn dùng được.
- F33: chọn 1–5 sao (bắt buộc), nhận xét không bắt buộc, gửi xong quay về F19.
- missionId và responderId do backend tự lấy từ nhiệm vụ COMPLETED của sự cố, app không gửi.
- Trùng đánh giá được chặn bằng index unique ở database: bắt lỗi 11000 rồi trả REVIEW_EXISTS.
- Có đánh giá mới → gửi nhân viên hiện trường REVIEW_RECEIVED. R05 hiện điểm trung bình, số lượt, danh sách nhận xét, không có tên người thân.
- C19: Admin lọc theo nhân viên, số sao, khoảng ngày; phía trên là điểm trung bình của từng nhân viên.

LÀM LẦN LƯỢT TỪNG BƯỚC. Xong mỗi bước thì chạy kiểm tra của bước đó, commit, giải thích ngắn cho tôi đã thêm gì ở file nào, rồi DỪNG chờ tôi nói "tiếp":
1. Backend: model, mã lỗi, reviews.service.js, #121–#124, thông báo REVIEW_RECEIVED. Viết test, gồm: sự cố chưa đóng, đóng nhưng không phải cứu hộ, người thân khác, đánh giá lần hai, số sao sai, điểm trung bình. Chạy npm --prefix backend test và npm --prefix backend run swagger.
2. App: F33, khối ở F19, R05 mở từ R03 và từ push. F19 của phần 4 nên chỉ thêm khối này. Chạy flutter analyze, flutter test.
3. CMS: C19. Chạy lint và build.
4. Tài liệu: viết docs/LUONG-DANH-GIA.md theo kiểu docs/LUONG-DANG-KY-DANG-NHAP.md. Mỗi nút một bảng: màn hình → callApi → route → controller → service → collection và trường nào được ghi → màn hình hiện gì. Có cả đường lỗi.
5. Kiểm tra tổng: chạy đủ mục "Kiểm trước khi báo xong" trong hợp đồng, so lại từng API và từng trường với hợp đồng, liệt kê chỗ lệch (nếu có).

THỬ TAY (bước cuối, làm cùng tôi, ghi kết quả thật):
1. Chạy trọn một ca: người già bấm SOS → nhân viên theo dõi điều người → nhân viên hiện trường hoàn tất kèm ảnh → người thân mở F19 bấm "Đánh giá".
2. Nhân viên hiện trường thấy thông báo, mở đúng R05, điểm trung bình đúng.
3. Mở lại F19: thấy số sao, không còn nút "Đánh giá".
4. Một sự cố "Người thân tự xử lý": F19 không có nút "Đánh giá".

QUY TẮC:
- Chỉ sửa file của phần khác ở đúng chỗ mục 6 cho phép. Cần sửa thêm thì hỏi tôi trước.
- Hợp đồng khác với code thật, hoặc thiếu thông tin: dừng lại, nói rõ chỗ lệch và cách bạn đề xuất. Không tự đổi tên.
- Không thêm thư viện. Không làm thêm tính năng ngoài danh sách.
- Test nào chưa chạy được, màn nào chưa mở thử thì nói thẳng.

Bắt đầu: đọc các file trên, tóm tắt kế hoạch cho tôi trong khoảng 15 dòng, nêu các file sẽ tạo và sẽ sửa, rồi chờ tôi đồng ý.
```

## Prompt 2: gộp feature/reviews vào dev

Dùng khi chức năng này đã xong hết các bước.

```text
Giúp tôi gộp nhánh feature/reviews với code mới nhất của nhóm.

1. Đọc CLAUDE.md và mục 6, mục 8 trong docs/prompts/QUY-UOC-CHUNG.md.
2. git status phải sạch. git fetch, rồi merge origin/dev vào nhánh feature/reviews (không rebase, không force push).
3. Xung đột ở file dùng chung (enums.js, constants.js, errors.js, notifications.service.js, app.js, push.dart, f03, f20, App.jsx, labels.js, admin.controller.js, admin.routes.js): giữ code của CẢ HAI bên, xếp theo thứ tự trong mục 6. Không xóa dòng của bạn khác. Không chắc thì hỏi tôi.
4. swagger.json và docs/hoc-luong-code/index.html: không gộp tay, chạy lại lệnh sinh file.
5. Chạy lại toàn bộ mục "Kiểm trước khi báo xong", gồm test của các bạn khác. Test nào hỏng thì tìm nguyên nhân, đừng sửa test cho qua.
6. Báo tôi: đã giữ gì ở mỗi chỗ xung đột, kết quả test. Chờ tôi đồng ý rồi mới push nhánh và tạo Pull Request vào dev (dùng gh nếu có, không có thì đưa tôi link tạo PR). Không tự bấm merge.
```

## Prompt 3: học code để trả lời thầy

Dùng bất cứ lúc nào, nên học màn cũ ngay từ bây giờ.

```text
Tôi phụ trách PHẦN 5 của ElderCare. Màn mới: F33, R05, C19. Màn cũ: E03, E04, R01, R02, R03, R03b, C07, C08. Thầy sẽ hỏi kiểu "bấm nút này thì code chạy ở file nào, dữ liệu đi thế nào, lưu vào đâu". Giúp tôi học từng màn một. Không sửa code.

Với mỗi màn, đọc code thật rồi:
1. Nói màn này để làm gì, mở từ đâu, file nào.
2. Kể từng nút. Mỗi nút đi theo đường: hàm trong màn hình → callApi → route → controller → service → collection và trường được đọc / ghi → màn hình đổi thế nào. Bước nào cũng ghi file và số dòng.
3. Kể 1–2 đường lỗi hay gặp.
4. Hỏi tôi 5 câu như giảng viên, từng câu một. Chờ tôi trả lời rồi mới chấm, chỉ chỗ sai và cho xem dòng code đúng.
5. Tôi trả lời ổn thì sang màn tiếp theo.

Giải thích bằng tiếng Việt đời thường, từ chuyên môn thì giải nghĩa. Không đoán: chưa đọc file thì phải mở ra đọc.
Bắt đầu bằng việc liệt kê các màn của tôi và hỏi tôi muốn học màn nào trước.
```
