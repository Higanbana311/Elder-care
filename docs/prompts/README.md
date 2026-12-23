# Cách dùng prompt với Claude Code

Mỗi người chỉ mở file của mình, làm theo thứ tự từ trên xuống.

| Phần | File | Chức năng mới |
|---|---|---|
| 1. Tài khoản & quản trị | [PHAN-1.md](PHAN-1.md) | Quên mật khẩu, cài đặt thông báo, lịch sử đăng nhập |
| 2. Hồ sơ & nhắc uống thuốc | [PHAN-2.md](PHAN-2.md) | Nhắc uống thuốc |
| 3. Gói & thanh toán | [PHAN-3.md](PHAN-3.md) | Lịch sử giao dịch, mã giảm giá |
| 4. Giám sát & hỗ trợ | [PHAN-4.md](PHAN-4.md) | Yêu cầu hỗ trợ |
| 5. SOS, cứu hộ & đánh giá | [PHAN-5.md](PHAN-5.md) | Đánh giá sau sự cố |

**Vì sao code của 5 người khớp nhau:** mọi prompt đều bắt Claude Code đọc [QUY-UOC-CHUNG.md](QUY-UOC-CHUNG.md) trước. File đó chốt sẵn tên API, tên trường, mã lỗi, tên file và chỗ chèn code. Đừng bảo Claude đổi những tên này.

## Chuẩn bị một lần

1. Kéo code mới: mở terminal ở thư mục repo, chạy `git checkout dev` rồi `git pull`.
2. Mở `backend/.env`, sửa tên database trong `MONGO_URI` thành `eldercare_p` + số phần của bạn. Ví dụ phần 2: `…mongodb.net/eldercare_p2?…`. Chưa có `.env` thì xin nhóm trưởng qua tin nhắn riêng.
3. Tạo dữ liệu mẫu cho database của bạn: `npm --prefix backend install`, rồi `npm --prefix backend run seed`.
4. Cài CMS: `npm --prefix cms install`. Cài app: vào `apps/mobile`, chạy `flutter pub get`.

## Cách làm mỗi chức năng

1. Mở Claude Code ở **thư mục gốc của repo**, tạo phiên mới.
2. Chép nguyên khối prompt, dán vào, gửi.
3. Claude tóm tắt kế hoạch. Đọc, thấy ổn thì trả lời `đồng ý`.
4. Xong mỗi bước Claude dừng lại. Hỏi chỗ chưa hiểu **ngay lúc đó**, hiểu rồi mới gõ `tiếp`.
5. Bước cuối phải tự tay bấm thử trên app và CMS.
6. Dùng prompt gộp nhánh. Mỗi lần chỉ một người gộp, nhắn nhóm trước khi gộp.

## Khi gặp chuyện

| Tình huống | Gõ cho Claude |
|---|---|
| Phiên dài quá hoặc phải mở lại hôm sau | `Đọc CLAUDE.md và docs/prompts/QUY-UOC-CHUNG.md. Xem git log và git diff so với origin/dev của nhánh này, cho tôi biết đang làm tới bước nào trong docs/prompts/PHAN-<số>.md rồi làm tiếp từ đó.` |
| App hoặc CMS báo lỗi | `Tôi bấm <nút> ở màn <mã màn> thì thấy <chép câu lỗi>. Tìm nguyên nhân trước, giải thích cho tôi, rồi mới sửa.` |
| Không hiểu một đoạn code | `Giải thích file <tên file> dòng <số> cho người mới học. Đoạn này được gọi từ đâu và ghi gì vào database?` |
| Claude muốn đổi tên API, trường hoặc sửa file của bạn khác | `Dừng. Làm đúng QUY-UOC-CHUNG.md. Nếu hợp đồng sai thì chỉ rõ chỗ sai để tôi hỏi nhóm.` |
