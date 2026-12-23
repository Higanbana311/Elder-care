# Phần 1: Tài khoản & quản trị

Màn mới: F21 quên mật khẩu, F22 cài đặt thông báo, F23 lịch sử đăng nhập, C16 cấp lại mật khẩu.

**Trước khi dán prompt:** làm mục "Chuẩn bị một lần" trong [README](README.md). Mỗi prompt mở **một phiên Claude Code mới** tại thư mục gốc của repo.

## Prompt 1: làm tài khoản mở rộng

```text
Bạn giúp tôi làm chức năng "Tài khoản mở rộng" của dự án ElderCare. Tôi phụ trách PHẦN 1. Tôi mới học code và phải tự giải thích code này trước giảng viên, nên hãy viết đơn giản nhất có thể.

ĐỌC TRƯỚC, CHƯA VIẾT CODE:
- CLAUDE.md
- docs/prompts/QUY-UOC-CHUNG.md, đọc hết. Đây là hợp đồng với 4 bạn khác: tên collection, trường, API, mã lỗi, tên file, chỗ chèn code phải đúng từng chữ.
- Các file mẫu được nêu ở mục 3 của file đó, và các file đang có mà chức năng này phải chèn vào (mục 6).

CHUẨN BỊ:
- Chạy git status. Có thay đổi chưa commit thì dừng lại hỏi tôi.
- git fetch, rồi tạo nhánh feature/account-extras từ origin/dev.
- Xem tên database trong MONGO_URI của backend/.env có phải eldercare_p1 không. Chỉ nói tên database, đừng in cả chuỗi kết nối. Không đúng thì dừng lại báo tôi.

MÀN CẦN LÀM: F21 quên mật khẩu, F22 cài đặt thông báo, F23 lịch sử đăng nhập (app); C16 cấp lại mật khẩu (CMS, Admin). API #108–#114.

NGHIỆP VỤ:
- Quên mật khẩu: người dùng nhập số điện thoại ở F21 → tạo yêu cầu chờ. Màn hình luôn hiện cùng một câu "Nếu số này có tài khoản, trung tâm sẽ gọi lại để xác minh", không để lộ số nào có tài khoản. Vẫn giữ nút gọi trung tâm.
- Admin ở C16 gọi điện xác minh, bấm "Cấp mật khẩu tạm" → mật khẩu hiện đúng 1 lần bằng showTempPassword() có sẵn, đọc cho người dùng. Hoặc bấm "Từ chối" kèm lý do. Hai Admin bấm cùng lúc thì chỉ một người được.
- Đăng nhập: mỗi lần đăng nhập đúng hoặc sai mật khẩu của một tài khoản có thật (cả app và CMS) ghi 1 dòng login_histories. Ghi lịch sử bị lỗi thì vẫn đăng nhập được. Số không có tài khoản thì không ghi.
- Cài đặt thông báo: tắt một nhóm chỉ ngừng push, thông báo vẫn lưu và thấy ở F20. Sự cố, SOS, nhiệm vụ không có công tắc, F22 ghi rõ điều này.
- F22 và F23 dùng cho cả người thân và nhân viên hiện trường.

LÀM LẦN LƯỢT TỪNG BƯỚC. Xong mỗi bước thì chạy kiểm tra của bước đó, commit, giải thích ngắn cho tôi đã thêm gì ở file nào, rồi DỪNG chờ tôi nói "tiếp":
1. Backend: model, hằng số, mã lỗi, service, route, controller cho #108–#111 (quên mật khẩu). Để dùng lại setTempPassword() trong admin.service.js thì export hàm đó, không chép lại. Viết test. Chạy npm --prefix backend test.
2. Backend: lịch sử đăng nhập (#114). login() nhận thêm ip từ controller (req.ip). Thêm test, chạy lại test cũ của auth.
3. Backend: cài đặt thông báo (#112, #113) và sửa notify() để bỏ qua push với người đã tắt nhóm. Test: đã tắt thì không gửi push nhưng vẫn có bản ghi; sự cố thì luôn gửi. Chạy npm --prefix backend run swagger.
4. App: F21, F22, F23, nối từ F01 và F03 (mục "Tiện ích" theo mục 6 của hợp đồng). Chạy flutter analyze, flutter test.
5. CMS: C16, menu có số đếm yêu cầu chờ. Chạy lint và build.
6. Tài liệu: viết docs/LUONG-TAI-KHOAN-MO-RONG.md theo kiểu docs/LUONG-DANG-KY-DANG-NHAP.md. Mỗi nút một bảng: màn hình → callApi → route → controller → service → collection và trường nào được ghi → màn hình hiện gì. Có cả đường lỗi.
7. Kiểm tra tổng: chạy đủ mục "Kiểm trước khi báo xong" trong hợp đồng, so lại từng API và từng trường với hợp đồng, liệt kê chỗ lệch (nếu có).

THỬ TAY (bước cuối, làm cùng tôi, ghi kết quả thật):
1. App: ở F01 bấm "Quên mật khẩu", nhập 0900000004. CMS: đăng nhập 0900000001, menu "Cấp lại mật khẩu" có số 1, cấp mật khẩu tạm, đăng nhập app bằng mật khẩu đó.
2. Nhập một số không có tài khoản: app hiện đúng câu như trên, CMS không có yêu cầu mới.
3. Đăng nhập sai 1 lần rồi đúng 1 lần, mở F23 thấy đủ 2 dòng.
4. Tắt nhóm "Thiết bị" ở F22, thoát app mở lại vẫn thấy tắt.

QUY TẮC:
- Chỉ sửa file của phần khác ở đúng chỗ mục 6 cho phép. Cần sửa thêm thì hỏi tôi trước.
- Hợp đồng khác với code thật, hoặc thiếu thông tin: dừng lại, nói rõ chỗ lệch và cách bạn đề xuất. Không tự đổi tên.
- Không thêm thư viện. Không làm thêm tính năng ngoài danh sách.
- Test nào chưa chạy được, màn nào chưa mở thử thì nói thẳng.

Bắt đầu: đọc các file trên, tóm tắt kế hoạch cho tôi trong khoảng 15 dòng, nêu các file sẽ tạo và sẽ sửa, rồi chờ tôi đồng ý.
```

## Prompt 2: gộp feature/account-extras vào dev

Dùng khi chức năng này đã xong hết các bước.

```text
Giúp tôi gộp nhánh feature/account-extras với code mới nhất của nhóm.

1. Đọc CLAUDE.md và mục 6, mục 8 trong docs/prompts/QUY-UOC-CHUNG.md.
2. git status phải sạch. git fetch, rồi merge origin/dev vào nhánh feature/account-extras (không rebase, không force push).
3. Xung đột ở file dùng chung (enums.js, constants.js, errors.js, notifications.service.js, app.js, push.dart, f03, f20, App.jsx, labels.js, admin.controller.js, admin.routes.js): giữ code của CẢ HAI bên, xếp theo thứ tự trong mục 6. Không xóa dòng của bạn khác. Không chắc thì hỏi tôi.
4. swagger.json và docs/hoc-luong-code/index.html: không gộp tay, chạy lại lệnh sinh file.
5. Chạy lại toàn bộ mục "Kiểm trước khi báo xong", gồm test của các bạn khác. Test nào hỏng thì tìm nguyên nhân, đừng sửa test cho qua.
6. Báo tôi: đã giữ gì ở mỗi chỗ xung đột, kết quả test. Chờ tôi đồng ý rồi mới push nhánh và tạo Pull Request vào dev (dùng gh nếu có, không có thì đưa tôi link tạo PR). Không tự bấm merge.
```

## Prompt 3: học code để trả lời thầy

Dùng bất cứ lúc nào, nên học màn cũ ngay từ bây giờ.

```text
Tôi phụ trách PHẦN 1 của ElderCare. Màn mới: F21, F22, F23, C16. Màn cũ: F01, F02, F03, F20, C01, C03, C09, C10, C12, C13. Thầy sẽ hỏi kiểu "bấm nút này thì code chạy ở file nào, dữ liệu đi thế nào, lưu vào đâu". Giúp tôi học từng màn một. Không sửa code.

Với mỗi màn, đọc code thật rồi:
1. Nói màn này để làm gì, mở từ đâu, file nào.
2. Kể từng nút. Mỗi nút đi theo đường: hàm trong màn hình → callApi → route → controller → service → collection và trường được đọc / ghi → màn hình đổi thế nào. Bước nào cũng ghi file và số dòng.
3. Kể 1–2 đường lỗi hay gặp.
4. Hỏi tôi 5 câu như giảng viên, từng câu một. Chờ tôi trả lời rồi mới chấm, chỉ chỗ sai và cho xem dòng code đúng.
5. Tôi trả lời ổn thì sang màn tiếp theo.

Giải thích bằng tiếng Việt đời thường, từ chuyên môn thì giải nghĩa. Không đoán: chưa đọc file thì phải mở ra đọc.
Bắt đầu bằng việc liệt kê các màn của tôi và hỏi tôi muốn học màn nào trước.
```
