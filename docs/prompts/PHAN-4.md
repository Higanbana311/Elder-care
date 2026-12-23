# Phần 4: Giám sát & hỗ trợ

Màn mới: F30 danh sách yêu cầu, F31 tạo yêu cầu, F32 trao đổi, C20 xử lý yêu cầu.

**Trước khi dán prompt:** làm mục "Chuẩn bị một lần" trong [README](README.md). Mỗi prompt mở **một phiên Claude Code mới** tại thư mục gốc của repo.

## Prompt 1: làm yêu cầu hỗ trợ

```text
Bạn giúp tôi làm chức năng "Yêu cầu hỗ trợ" của dự án ElderCare. Tôi phụ trách PHẦN 4. Tôi mới học code và phải tự giải thích code này trước giảng viên, nên hãy viết đơn giản nhất có thể.

ĐỌC TRƯỚC, CHƯA VIẾT CODE:
- CLAUDE.md
- docs/prompts/QUY-UOC-CHUNG.md, đọc hết. Đây là hợp đồng với 4 bạn khác: tên collection, trường, API, mã lỗi, tên file, chỗ chèn code phải đúng từng chữ.
- Các file mẫu được nêu ở mục 3 của file đó, và các file đang có mà chức năng này phải chèn vào (mục 6).

CHUẨN BỊ:
- Chạy git status. Có thay đổi chưa commit thì dừng lại hỏi tôi.
- git fetch, rồi tạo nhánh feature/support-tickets từ origin/dev.
- Xem tên database trong MONGO_URI của backend/.env có phải eldercare_p4 không. Chỉ nói tên database, đừng in cả chuỗi kết nối. Không đúng thì dừng lại báo tôi.

MÀN CẦN LÀM: F30 danh sách yêu cầu, F31 tạo yêu cầu, F32 trao đổi yêu cầu (app người thân); C20 xử lý yêu cầu (CMS, nhân viên theo dõi). API #102–#107.

NGHIỆP VỤ:
- Người thân tạo yêu cầu ở F31: loại (Kỹ thuật, Dịch vụ, Thanh toán, Khác), người già liên quan (không bắt buộc, chỉ người của mình), tiêu đề, nội dung. Xong thì mở F32.
- Nhân viên theo dõi ở C20 thấy yêu cầu chưa ai nhận và yêu cầu mình đã nhận. Bấm "Nhận xử lý" → IN_PROGRESS. Hai người bấm cùng lúc thì chỉ một người được, người kia thấy câu TICKET_TAKEN.
- Chỉ nhân viên đã nhận mới trả lời và đóng được. Người thân gửi thêm tin được cả khi chưa có ai nhận. Đã đóng thì không nhắn thêm, muốn hỏi tiếp thì tạo yêu cầu mới.
- Nhân viên trả lời hoặc đóng → gửi người thân SUPPORT_REPLIED / SUPPORT_CLOSED. Người thân tự đóng thì không gửi.
- Người thân tạo, nhắn thêm hoặc đóng → CMS nhận sự kiện socket ticket.updated để tải lại. Đây không phải chat tức thời: F32 tải lại khi có push, kéo xuống, hoặc vừa gửi tin.
- Tin nhắn lưu thẳng trong mảng messages của yêu cầu, thêm bằng $push. Chỉ có chữ, không gửi ảnh.
- C20 là một trang: bảng có lọc trạng thái, chạm dòng mở Drawer có nội dung trao đổi, ô trả lời, nút Nhận xử lý và nút Đóng.

LÀM LẦN LƯỢT TỪNG BƯỚC. Xong mỗi bước thì chạy kiểm tra của bước đó, commit, giải thích ngắn cho tôi đã thêm gì ở file nào, rồi DỪNG chờ tôi nói "tiếp":
1. Backend: model, enum, mã lỗi, service, route, controller cho #102–#107. Viết test, gồm: người thân khác không xem được, chưa nhận mà trả lời thì bị chặn, hai nhân viên nhận cùng lúc, đã đóng thì không nhắn được, chọn người già của người khác thì bị chặn. Chạy npm --prefix backend test.
2. Backend: thông báo SUPPORT_REPLIED, SUPPORT_CLOSED và emitTicketUpdated(). Thêm test cho thông báo. Chạy npm --prefix backend run swagger.
3. App: F30, F31, F32, nối từ F03 (mục "Tiện ích" theo mục 6 của hợp đồng) và push. Chạy flutter analyze, flutter test.
4. CMS: C20, menu có số đếm yêu cầu mới, nghe ticket.updated bằng useSocketEvent. Chạy lint và build.
5. Tài liệu: viết docs/LUONG-YEU-CAU-HO-TRO.md theo kiểu docs/LUONG-DANG-KY-DANG-NHAP.md. Mỗi nút một bảng: màn hình → callApi → route → controller → service → collection và trường nào được ghi → màn hình hiện gì. Có cả đường lỗi.
6. Kiểm tra tổng: chạy đủ mục "Kiểm trước khi báo xong" trong hợp đồng, so lại từng API và từng trường với hợp đồng, liệt kê chỗ lệch (nếu có).

THỬ TAY (bước cuối, làm cùng tôi, ghi kết quả thật):
1. Người thân 0900000004 tạo yêu cầu. CMS 0900000002 thấy ngay không cần tải lại trang, menu tăng số đếm.
2. Nhân viên bấm "Nhận xử lý", trả lời. App có thông báo ở F20, chạm vào mở đúng F32.
3. Đăng nhập CMS bằng 0900000005: không thấy yêu cầu đã có người nhận.
4. Nhân viên đóng yêu cầu: F32 không còn ô nhập tin.

QUY TẮC:
- Chỉ sửa file của phần khác ở đúng chỗ mục 6 cho phép. Cần sửa thêm thì hỏi tôi trước.
- Hợp đồng khác với code thật, hoặc thiếu thông tin: dừng lại, nói rõ chỗ lệch và cách bạn đề xuất. Không tự đổi tên.
- Không thêm thư viện. Không làm thêm tính năng ngoài danh sách.
- Test nào chưa chạy được, màn nào chưa mở thử thì nói thẳng.

Bắt đầu: đọc các file trên, tóm tắt kế hoạch cho tôi trong khoảng 15 dòng, nêu các file sẽ tạo và sẽ sửa, rồi chờ tôi đồng ý.
```

## Prompt 2: gộp feature/support-tickets vào dev

Dùng khi chức năng này đã xong hết các bước.

```text
Giúp tôi gộp nhánh feature/support-tickets với code mới nhất của nhóm.

1. Đọc CLAUDE.md và mục 6, mục 8 trong docs/prompts/QUY-UOC-CHUNG.md.
2. git status phải sạch. git fetch, rồi merge origin/dev vào nhánh feature/support-tickets (không rebase, không force push).
3. Xung đột ở file dùng chung (enums.js, constants.js, errors.js, notifications.service.js, app.js, push.dart, f03, f20, App.jsx, labels.js, admin.controller.js, admin.routes.js): giữ code của CẢ HAI bên, xếp theo thứ tự trong mục 6. Không xóa dòng của bạn khác. Không chắc thì hỏi tôi.
4. swagger.json và docs/hoc-luong-code/index.html: không gộp tay, chạy lại lệnh sinh file.
5. Chạy lại toàn bộ mục "Kiểm trước khi báo xong", gồm test của các bạn khác. Test nào hỏng thì tìm nguyên nhân, đừng sửa test cho qua.
6. Báo tôi: đã giữ gì ở mỗi chỗ xung đột, kết quả test. Chờ tôi đồng ý rồi mới push nhánh và tạo Pull Request vào dev (dùng gh nếu có, không có thì đưa tôi link tạo PR). Không tự bấm merge.
```

## Prompt 3: học code để trả lời thầy

Dùng bất cứ lúc nào, nên học màn cũ ngay từ bây giờ.

```text
Tôi phụ trách PHẦN 4 của ElderCare. Màn mới: F30, F31, F32, C20. Màn cũ: F10, F11, F12, F18, F19, R04, C04, C05, C06, C15. Thầy sẽ hỏi kiểu "bấm nút này thì code chạy ở file nào, dữ liệu đi thế nào, lưu vào đâu". Giúp tôi học từng màn một. Không sửa code.

Với mỗi màn, đọc code thật rồi:
1. Nói màn này để làm gì, mở từ đâu, file nào.
2. Kể từng nút. Mỗi nút đi theo đường: hàm trong màn hình → callApi → route → controller → service → collection và trường được đọc / ghi → màn hình đổi thế nào. Bước nào cũng ghi file và số dòng.
3. Kể 1–2 đường lỗi hay gặp.
4. Hỏi tôi 5 câu như giảng viên, từng câu một. Chờ tôi trả lời rồi mới chấm, chỉ chỗ sai và cho xem dòng code đúng.
5. Tôi trả lời ổn thì sang màn tiếp theo.

Giải thích bằng tiếng Việt đời thường, từ chuyên môn thì giải nghĩa. Không đoán: chưa đọc file thì phải mở ra đọc.
Bắt đầu bằng việc liệt kê các màn của tôi và hỏi tôi muốn học màn nào trước.
```
