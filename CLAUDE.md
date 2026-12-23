# ElderCare — hướng dẫn cho Claude Code

Đồ án SWP391 của nhóm 5 sinh viên. App Android (Flutter) + Web CMS (React) + backend (Express, MongoDB). Mỗi người phải tự giải thích
được code phần mình trước giảng viên: nút này ở file nào, gọi API nào, lưu vào collection nào. Vì vậy **code đơn giản, dễ đọc quan
trọng hơn code hay**.

## Đọc trước khi làm

- Làm một trong 21 màn mới (F21–F33, R05, E05, C16–C21): đọc **hết** `docs/prompts/QUY-UOC-CHUNG.md`. Tên API, trường, mã lỗi, tên file
  ở đó là hợp đồng giữa 5 người, không tự đổi. Thấy mâu thuẫn với code thật thì dừng lại và hỏi.
- Ai làm màn nào: `docs/chia-viec-5-phan.html`.
- API đang có: `docs/sa/api-spec.md`. Database: `docs/sa/LLD.md`.

## Luật

- Không thêm thư viện, không đổi cấu trúc thư mục, không viết lại code đang chạy ngoài phạm vi được giao.
- Bắt chước file cùng loại đang có. Tên file màn hình mở đầu bằng mã màn. Comment tiếng Việt.
- Làm trên nhánh riêng tách từ `dev`. Không push thẳng `dev`, không force push. Commit không có dòng `Co-Authored-By`.
- Không chạy `npm run seed:reset` khi `MONGO_URI` trỏ vào database `eldercare` (dữ liệu demo chung).
- Không commit `.env` và các khóa bí mật.
- Báo kết quả đúng thực tế: test nào chưa chạy, màn nào chưa mở thử thì nói rõ.
- Người dùng có thể mới học code: giải thích bằng tiếng Việt đời thường, chỉ rõ file và dòng.

## Kiểm tra (chạy ở gốc repo)

- Backend: `npm --prefix backend test` (tự bật MongoDB tạm, không đụng Atlas)
- CMS: `npm --prefix cms run lint`, `npm --prefix cms run build`
- App: trong `apps/mobile` chạy `flutter analyze`, `flutter test`
