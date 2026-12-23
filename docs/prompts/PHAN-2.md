# Phần 2: Hồ sơ & nhắc uống thuốc

Màn mới: F24 danh sách thuốc, F25 thêm / sửa thuốc, F26 lịch sử uống thuốc, E05 thuốc hôm nay, C21 tình hình uống thuốc. Có thêm một phần chạy ngầm mỗi 60 giây.

**Trước khi dán prompt:** làm mục "Chuẩn bị một lần" trong [README](README.md). Mỗi prompt mở **một phiên Claude Code mới** tại thư mục gốc của repo.

## Prompt 1: làm nhắc uống thuốc

```text
Bạn giúp tôi làm chức năng "Nhắc uống thuốc" của dự án ElderCare. Tôi phụ trách PHẦN 2. Tôi mới học code và phải tự giải thích code này trước giảng viên, nên hãy viết đơn giản nhất có thể.

ĐỌC TRƯỚC, CHƯA VIẾT CODE:
- CLAUDE.md
- docs/prompts/QUY-UOC-CHUNG.md, đọc hết. Đây là hợp đồng với 4 bạn khác: tên collection, trường, API, mã lỗi, tên file, chỗ chèn code phải đúng từng chữ.
- Các file mẫu được nêu ở mục 3 của file đó, và các file đang có mà chức năng này phải chèn vào (mục 6).

CHUẨN BỊ:
- Chạy git status. Có thay đổi chưa commit thì dừng lại hỏi tôi.
- git fetch, rồi tạo nhánh feature/medication-reminder từ origin/dev.
- Xem tên database trong MONGO_URI của backend/.env có phải eldercare_p2 không. Chỉ nói tên database, đừng in cả chuỗi kết nối. Không đúng thì dừng lại báo tôi.

MÀN CẦN LÀM: F24, F25, F26 (app người thân); E05 (máy người già); C21 (CMS, nhân viên theo dõi). API #94–#101. Job backend/src/jobs/medicationReminder.js.

NGHIỆP VỤ:
- Người thân thêm thuốc ở F25: tên, liều, 1–6 giờ uống, từ ngày, đến ngày (để trống = uống lâu dài), ghi chú. "Ngừng thuốc" không xóa thuốc, chỉ đặt active = false và xóa các liều đang chờ.
- Job chạy mỗi 60 giây, viết thành hàm runOnce(now = new Date()) để test truyền giờ giả. Giờ uống tính theo giờ Việt Nam (+07:00).
- Job việc 1, đến giờ: với thuốc đang dùng, còn trong ngày uống, của người già ACTIVE, giờ uống nằm trong 30 phút vừa qua (MEDICATION_MISSED_MINUTES) và không sớm hơn updatedAt của thuốc → tạo medication_logs PENDING. Đã có dòng đó (lỗi 11000) thì bỏ qua. Mỗi người già có liều mới thì gửi 1 push MEDICATION_DUE bằng notifyDevice(), dù có nhiều thuốc cùng giờ.
- Job việc 2, quá giờ: liều PENDING quá 30 phút → MISSED bằng updateOne có điều kiện status PENDING, rồi gửi người thân 1 thông báo MEDICATION_MISSED cho mỗi người già, medicine = tên các thuốc nối bằng dấu phẩy.
- E05: danh sách thuốc hôm nay theo giờ, liều đang chờ có nút lớn "Đã uống", đọc câu nhắc bằng flutter_tts như E04. Có biến static isOpen như HelpScreen để không mở chồng.
- E03: có nút "Thuốc hôm nay". Mỗi lần load() (60 giây hoặc có push) thì hỏi #99; có liều PENDING chưa nhắc lần nào thì tự mở E05. Vì vậy nhắc được cả khi máy không nhận được push. Đang có sự cố mở hoặc E04 đang mở thì KHÔNG tự mở E05: SOS luôn ưu tiên. Hỏi #99 lỗi thì bỏ qua, không ảnh hưởng nút SOS.
- Tên thuốc, liều, ghi chú mã hóa bằng encrypt() trong utils/crypto.js. Câu push không có tên thuốc.
- Ô "Đang điều trị" ở F05 giữ nguyên: đó là chữ tự do cho nhân viên cứu hộ đọc, còn medications có giờ để máy nhắc.

LÀM LẦN LƯỢT TỪNG BƯỚC. Xong mỗi bước thì chạy kiểm tra của bước đó, commit, giải thích ngắn cho tôi đã thêm gì ở file nào, rồi DỪNG chờ tôi nói "tiếp":
1. Backend: 2 model, hằng số, mã lỗi, validator cho giờ "HH:mm" và ngày, service + route + controller cho #94–#98. Viết test. Chạy npm --prefix backend test.
2. Backend: job medicationReminder và #99–#101. Test với giờ giả: đến giờ tạo đúng 1 liều, chạy lại không tạo trùng, quá 30 phút thành MISSED và báo người thân 1 lần, thuốc đã ngừng / hết ngày không nhắc, thuốc thêm lúc 8:10 không nhắc giờ 8:00. Chạy npm --prefix backend run swagger.
3. App người thân: F24, F25, F26, nối từ F06 và push. Chạy flutter analyze, flutter test.
4. App máy người già: E05, nối từ E03 và push. Chỉ thêm vào E03, không đổi phần SOS. Chạy lại flutter analyze, flutter test.
5. CMS: C21, lọc theo ngày, trạng thái, người già; số điện thoại bấm gọi được. Chạy lint và build.
6. Tài liệu: viết docs/LUONG-NHAC-UONG-THUOC.md theo kiểu docs/LUONG-DANG-KY-DANG-NHAP.md. Mỗi nút một bảng: màn hình → callApi → route → controller → service → collection và trường nào được ghi → màn hình hiện gì. Có cả đường lỗi.
7. Kiểm tra tổng: chạy đủ mục "Kiểm trước khi báo xong" trong hợp đồng, so lại từng API và từng trường với hợp đồng, liệt kê chỗ lệch (nếu có).

THỬ TAY (bước cuối, làm cùng tôi, ghi kết quả thật):
1. Người thân 0900000004 thêm thuốc có giờ uống sau hiện tại 2 phút. Máy người già đã gắn QR để ở E03: tới giờ tự mở E05 và đọc câu nhắc.
2. Bấm "Đã uống", F26 của người thân hiện "Đã uống" kèm giờ.
3. Thêm một thuốc nữa rồi không bấm gì. Để khỏi chờ 30 phút, tạm đổi MEDICATION_MISSED_MINUTES thành 2 trên máy, thử xong đổi lại 30 và kiểm bằng git diff. F20 của người thân có thông báo, C21 có dòng "Bỏ liều".
4. Khi đang có SOS mở: E05 không tự bật lên.

QUY TẮC:
- Chỉ sửa file của phần khác ở đúng chỗ mục 6 cho phép. Cần sửa thêm thì hỏi tôi trước.
- Hợp đồng khác với code thật, hoặc thiếu thông tin: dừng lại, nói rõ chỗ lệch và cách bạn đề xuất. Không tự đổi tên.
- Không thêm thư viện. Không làm thêm tính năng ngoài danh sách.
- Test nào chưa chạy được, màn nào chưa mở thử thì nói thẳng.

Bắt đầu: đọc các file trên, tóm tắt kế hoạch cho tôi trong khoảng 15 dòng, nêu các file sẽ tạo và sẽ sửa, rồi chờ tôi đồng ý.
```

## Prompt 2: gộp feature/medication-reminder vào dev

Dùng khi chức năng này đã xong hết các bước.

```text
Giúp tôi gộp nhánh feature/medication-reminder với code mới nhất của nhóm.

1. Đọc CLAUDE.md và mục 6, mục 8 trong docs/prompts/QUY-UOC-CHUNG.md.
2. git status phải sạch. git fetch, rồi merge origin/dev vào nhánh feature/medication-reminder (không rebase, không force push).
3. Xung đột ở file dùng chung (enums.js, constants.js, errors.js, notifications.service.js, app.js, push.dart, f03, f20, App.jsx, labels.js, admin.controller.js, admin.routes.js): giữ code của CẢ HAI bên, xếp theo thứ tự trong mục 6. Không xóa dòng của bạn khác. Không chắc thì hỏi tôi.
4. swagger.json và docs/hoc-luong-code/index.html: không gộp tay, chạy lại lệnh sinh file.
5. Chạy lại toàn bộ mục "Kiểm trước khi báo xong", gồm test của các bạn khác. Test nào hỏng thì tìm nguyên nhân, đừng sửa test cho qua.
6. Báo tôi: đã giữ gì ở mỗi chỗ xung đột, kết quả test. Chờ tôi đồng ý rồi mới push nhánh và tạo Pull Request vào dev (dùng gh nếu có, không có thì đưa tôi link tạo PR). Không tự bấm merge.
```

## Prompt 3: học code để trả lời thầy

Dùng bất cứ lúc nào, nên học màn cũ ngay từ bây giờ.

```text
Tôi phụ trách PHẦN 2 của ElderCare. Màn mới: F24, F25, F26, E05, C21. Màn cũ: E01, E02, F04, F05, F06, F07, F08, F09, F13, F14. Thầy sẽ hỏi kiểu "bấm nút này thì code chạy ở file nào, dữ liệu đi thế nào, lưu vào đâu". Giúp tôi học từng màn một. Không sửa code.

Với mỗi màn, đọc code thật rồi:
1. Nói màn này để làm gì, mở từ đâu, file nào.
2. Kể từng nút. Mỗi nút đi theo đường: hàm trong màn hình → callApi → route → controller → service → collection và trường được đọc / ghi → màn hình đổi thế nào. Bước nào cũng ghi file và số dòng.
3. Kể 1–2 đường lỗi hay gặp.
4. Hỏi tôi 5 câu như giảng viên, từng câu một. Chờ tôi trả lời rồi mới chấm, chỉ chỗ sai và cho xem dòng code đúng.
5. Tôi trả lời ổn thì sang màn tiếp theo.

Giải thích bằng tiếng Việt đời thường, từ chuyên môn thì giải nghĩa. Không đoán: chưa đọc file thì phải mở ra đọc.
Bắt đầu bằng việc liệt kê các màn của tôi và hỏi tôi muốn học màn nào trước.
```
