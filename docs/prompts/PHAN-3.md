# Phần 3: Gói & thanh toán

Màn mới: F27 lịch sử giao dịch, F28 chi tiết giao dịch, C17 giao dịch, F29 chọn mã giảm giá, C18 mã giảm giá. Làm **lịch sử giao dịch trước**, gộp xong mới làm mã giảm giá.

**Trước khi dán prompt:** làm mục "Chuẩn bị một lần" trong [README](README.md). Mỗi prompt mở **một phiên Claude Code mới** tại thư mục gốc của repo.

## Prompt 1: làm lịch sử giao dịch

```text
Bạn giúp tôi làm chức năng "Lịch sử giao dịch" của dự án ElderCare. Tôi phụ trách PHẦN 3. Tôi mới học code và phải tự giải thích code này trước giảng viên, nên hãy viết đơn giản nhất có thể.

ĐỌC TRƯỚC, CHƯA VIẾT CODE:
- CLAUDE.md
- docs/prompts/QUY-UOC-CHUNG.md, đọc hết. Đây là hợp đồng với 4 bạn khác: tên collection, trường, API, mã lỗi, tên file, chỗ chèn code phải đúng từng chữ.
- Các file mẫu được nêu ở mục 3 của file đó, và các file đang có mà chức năng này phải chèn vào (mục 6).

CHUẨN BỊ:
- Chạy git status. Có thay đổi chưa commit thì dừng lại hỏi tôi.
- git fetch, rồi tạo nhánh feature/payments-history từ origin/dev.
- Xem tên database trong MONGO_URI của backend/.env có phải eldercare_p3 không. Chỉ nói tên database, đừng in cả chuỗi kết nối. Không đúng thì dừng lại báo tôi.

MÀN CẦN LÀM: F27 lịch sử giao dịch, F28 chi tiết giao dịch (app người thân); C17 giao dịch (CMS, Admin). API #115, #116, và mở rộng #34.

NGHIỆP VỤ:
- Không có collection mới. Đọc payments, subscriptions, service_packages, elders đã có.
- Người thân chỉ thấy đơn của mình (userId). Đơn chờ quá 15 phút hiện "Hết hạn", phải dùng paymentStatus() có sẵn; lọc theo trạng thái cũng phải khớp cách tính đó.
- F27: danh sách theo thời gian, lọc trạng thái, tải thêm khi cuộn tới cuối. Chạm → F28.
- F28: mã đơn, gói, người già, cổng thanh toán, giá gốc, giảm, số phải trả, trạng thái, thời gian. Dùng #34. F17 đang hỏi #34 mỗi 2 giây nên không được bỏ hay đổi nghĩa trường cũ.
- C17: Admin tìm theo mã đơn / SĐT / tên người mua, lọc trạng thái, cổng, khoảng ngày, thấy tổng tiền đã thu theo bộ lọc. Không có thông tin sức khỏe.
- Thêm luôn 4 trường mới vào Payment.model.js. Lúc này discount = 0, voucherCode = null; đơn cũ thiếu originalAmount thì trả bằng amount.

LÀM LẦN LƯỢT TỪNG BƯỚC. Xong mỗi bước thì chạy kiểm tra của bước đó, commit, giải thích ngắn cho tôi đã thêm gì ở file nào, rồi DỪNG chờ tôi nói "tiếp":
1. Backend: #115, #116, mở rộng #34, thêm trường vào Payment. Viết test, gồm: không xem được đơn của người khác, đơn quá 15 phút là EXPIRED và lọc đúng, đơn cũ không có originalAmount. Chạy npm --prefix backend test và npm --prefix backend run swagger.
2. App: F27, F28, nối từ F03 (mục "Tiện ích" theo mục 6 của hợp đồng). Chạy flutter analyze, flutter test.
3. CMS: C17. Chạy lint và build.
4. Tài liệu: viết docs/LUONG-GIAO-DICH.md theo kiểu docs/LUONG-DANG-KY-DANG-NHAP.md. Mỗi nút một bảng: màn hình → callApi → route → controller → service → collection và trường nào được ghi → màn hình hiện gì. Có cả đường lỗi.
5. Kiểm tra tổng: chạy đủ mục "Kiểm trước khi báo xong" trong hợp đồng, so lại từng API và từng trường với hợp đồng, liệt kê chỗ lệch (nếu có).

THỬ TAY (bước cuối, làm cùng tôi, ghi kết quả thật):
1. Người thân 0900000004 mở F27 thấy các đơn mẫu. Mua thử một gói, trả tiền giả bằng npm --prefix backend run fake-ipn <orderId>, F27 hiện "Đã thanh toán".
2. Mua một gói rồi bỏ dở: hiện "Chờ thanh toán", sau 15 phút hiện "Hết hạn".
3. Admin 0900000001 mở C17, tìm theo mã đơn vừa tạo, so tổng tiền với các dòng "Đã thanh toán".

QUY TẮC:
- Chỉ sửa file của phần khác ở đúng chỗ mục 6 cho phép. Cần sửa thêm thì hỏi tôi trước.
- Hợp đồng khác với code thật, hoặc thiếu thông tin: dừng lại, nói rõ chỗ lệch và cách bạn đề xuất. Không tự đổi tên.
- Không thêm thư viện. Không làm thêm tính năng ngoài danh sách.
- Test nào chưa chạy được, màn nào chưa mở thử thì nói thẳng.

Bắt đầu: đọc các file trên, tóm tắt kế hoạch cho tôi trong khoảng 15 dòng, nêu các file sẽ tạo và sẽ sửa, rồi chờ tôi đồng ý.
```

## Prompt 2: làm mã giảm giá

Chỉ bắt đầu khi `feature/payments-history` đã gộp vào `dev`. Chức năng này được phép bỏ nếu nhóm thiếu thời gian.

```text
Bạn giúp tôi làm chức năng "Mã giảm giá" của dự án ElderCare. Tôi phụ trách PHẦN 3. Tôi mới học code và phải tự giải thích code này trước giảng viên, nên hãy viết đơn giản nhất có thể.

ĐỌC TRƯỚC, CHƯA VIẾT CODE:
- CLAUDE.md
- docs/prompts/QUY-UOC-CHUNG.md, đọc hết. Đây là hợp đồng với 4 bạn khác: tên collection, trường, API, mã lỗi, tên file, chỗ chèn code phải đúng từng chữ.
- Các file mẫu được nêu ở mục 3 của file đó, và các file đang có mà chức năng này phải chèn vào (mục 6).

CHUẨN BỊ:
- Chạy git status. Có thay đổi chưa commit thì dừng lại hỏi tôi.
- git fetch, rồi tạo nhánh feature/vouchers từ origin/dev (đã có feature/payments-history).
- Xem tên database trong MONGO_URI của backend/.env có phải eldercare_p3 không. Chỉ nói tên database, đừng in cả chuỗi kết nối. Không đúng thì dừng lại báo tôi.

MÀN CẦN LÀM: F29 chọn mã giảm giá (app người thân); C18 mã giảm giá (CMS, Admin). API #117–#120, và mở rộng #33.

NGHIỆP VỤ:
- Admin tạo mã ở C18: giảm theo % hoặc theo số tiền, giá gói tối thiểu, ngày bắt đầu, ngày kết thúc, số lượt. Mã tạo xong không sửa chữ, chỉ sửa điều kiện hoặc tắt.
- F16 có dòng "Chọn mã giảm giá" → mở F29 → chọn một mã → quay về F16 bằng Navigator.pop, hiện giá gốc, số giảm, số phải trả. Bỏ chọn được.
- Số tiền luôn do backend tính lại lúc tạo đơn (#33). App chỉ gửi voucherCode, không gửi số tiền.
- Payment.amount và Subscription.amount là số phải trả sau khi giảm, đúng số gửi cổng. Vì vậy applyIpn() vẫn so sánh như cũ.
- usedCount tăng 1 trong cùng transaction với lúc đơn thành PAID ở applyIpn(). IPN gửi lại không tăng lần hai. Đơn bỏ dở hoặc thất bại không tốn lượt.
- Giới hạn chấp nhận: nhiều người cùng tạo đơn khi còn 1 lượt thì đơn nào trả tiền cũng được hưởng, usedCount có thể vượt nhẹ. Ghi rõ điều này trong tài liệu luồng để trả lời thầy.
- vouchers.service.js không require billing.service.js, để tránh hai file gọi vòng nhau.

LÀM LẦN LƯỢT TỪNG BƯỚC. Xong mỗi bước thì chạy kiểm tra của bước đó, commit, giải thích ngắn cho tôi đã thêm gì ở file nào, rồi DỪNG chờ tôi nói "tiếp":
1. Backend: model, hằng số, mã lỗi, vouchers.service.js, #117–#120. Hàm tính tiền giảm viết riêng một chỗ, #117 và #33 cùng dùng. Viết test.
2. Backend: nối vào subscribe() (#33) và applyIpn(). Test: giảm %, giảm tiền, không thấp hơn MIN_PAY_AMOUNT, hết hạn, hết lượt, dùng lần hai, IPN trùng không tăng lượt, IPN đúng số tiền sau giảm. Chạy toàn bộ npm --prefix backend test vì đây là phần tiền, rồi npm --prefix backend run swagger.
3. App: F29 và F16. Chạy flutter analyze, flutter test.
4. CMS: C18. Chạy lint và build.
5. Tài liệu: viết docs/LUONG-MA-GIAM-GIA.md theo kiểu docs/LUONG-DANG-KY-DANG-NHAP.md. Mỗi nút một bảng: màn hình → callApi → route → controller → service → collection và trường nào được ghi → màn hình hiện gì. Có cả đường lỗi.
6. Kiểm tra tổng: chạy đủ mục "Kiểm trước khi báo xong" trong hợp đồng, so lại từng API và từng trường với hợp đồng, liệt kê chỗ lệch (nếu có).

THỬ TAY (bước cuối, làm cùng tôi, ghi kết quả thật):
1. Admin tạo mã GIAM10 giảm 10%, 1 lượt. Người thân mua gói với mã này, số tiền trên trang cổng đúng bằng số ở F16.
2. Chạy fake-ipn cho đơn đó: gói kích hoạt, C18 hiện đã dùng 1 / 1, F29 không còn mã này.
3. F28 và C17 hiện đúng giá gốc, số giảm, số phải trả.

QUY TẮC:
- Chỉ sửa file của phần khác ở đúng chỗ mục 6 cho phép. Cần sửa thêm thì hỏi tôi trước.
- Hợp đồng khác với code thật, hoặc thiếu thông tin: dừng lại, nói rõ chỗ lệch và cách bạn đề xuất. Không tự đổi tên.
- Không thêm thư viện. Không làm thêm tính năng ngoài danh sách.
- Test nào chưa chạy được, màn nào chưa mở thử thì nói thẳng.

Bắt đầu: đọc các file trên, tóm tắt kế hoạch cho tôi trong khoảng 15 dòng, nêu các file sẽ tạo và sẽ sửa, rồi chờ tôi đồng ý.
```

## Prompt 3: gộp feature/payments-history vào dev

Dùng khi chức năng này đã xong hết các bước.

```text
Giúp tôi gộp nhánh feature/payments-history với code mới nhất của nhóm.

1. Đọc CLAUDE.md và mục 6, mục 8 trong docs/prompts/QUY-UOC-CHUNG.md.
2. git status phải sạch. git fetch, rồi merge origin/dev vào nhánh feature/payments-history (không rebase, không force push).
3. Xung đột ở file dùng chung (enums.js, constants.js, errors.js, notifications.service.js, app.js, push.dart, f03, f20, App.jsx, labels.js, admin.controller.js, admin.routes.js): giữ code của CẢ HAI bên, xếp theo thứ tự trong mục 6. Không xóa dòng của bạn khác. Không chắc thì hỏi tôi.
4. swagger.json và docs/hoc-luong-code/index.html: không gộp tay, chạy lại lệnh sinh file.
5. Chạy lại toàn bộ mục "Kiểm trước khi báo xong", gồm test của các bạn khác. Test nào hỏng thì tìm nguyên nhân, đừng sửa test cho qua.
6. Báo tôi: đã giữ gì ở mỗi chỗ xung đột, kết quả test. Chờ tôi đồng ý rồi mới push nhánh và tạo Pull Request vào dev (dùng gh nếu có, không có thì đưa tôi link tạo PR). Không tự bấm merge.
```

## Prompt 4: gộp feature/vouchers vào dev

Dùng khi chức năng này đã xong hết các bước.

```text
Giúp tôi gộp nhánh feature/vouchers với code mới nhất của nhóm.

1. Đọc CLAUDE.md và mục 6, mục 8 trong docs/prompts/QUY-UOC-CHUNG.md.
2. git status phải sạch. git fetch, rồi merge origin/dev vào nhánh feature/vouchers (không rebase, không force push).
3. Xung đột ở file dùng chung (enums.js, constants.js, errors.js, notifications.service.js, app.js, push.dart, f03, f20, App.jsx, labels.js, admin.controller.js, admin.routes.js): giữ code của CẢ HAI bên, xếp theo thứ tự trong mục 6. Không xóa dòng của bạn khác. Không chắc thì hỏi tôi.
4. swagger.json và docs/hoc-luong-code/index.html: không gộp tay, chạy lại lệnh sinh file.
5. Chạy lại toàn bộ mục "Kiểm trước khi báo xong", gồm test của các bạn khác. Test nào hỏng thì tìm nguyên nhân, đừng sửa test cho qua.
6. Báo tôi: đã giữ gì ở mỗi chỗ xung đột, kết quả test. Chờ tôi đồng ý rồi mới push nhánh và tạo Pull Request vào dev (dùng gh nếu có, không có thì đưa tôi link tạo PR). Không tự bấm merge.
```

## Prompt 5: học code để trả lời thầy

Dùng bất cứ lúc nào, nên học màn cũ ngay từ bây giờ.

```text
Tôi phụ trách PHẦN 3 của ElderCare. Màn mới: F27, F28, F29, C17, C18. Màn cũ: F15, F16, F17, C11, C14. Thầy sẽ hỏi kiểu "bấm nút này thì code chạy ở file nào, dữ liệu đi thế nào, lưu vào đâu". Giúp tôi học từng màn một. Không sửa code.

Với mỗi màn, đọc code thật rồi:
1. Nói màn này để làm gì, mở từ đâu, file nào.
2. Kể từng nút. Mỗi nút đi theo đường: hàm trong màn hình → callApi → route → controller → service → collection và trường được đọc / ghi → màn hình đổi thế nào. Bước nào cũng ghi file và số dòng.
3. Kể 1–2 đường lỗi hay gặp.
4. Hỏi tôi 5 câu như giảng viên, từng câu một. Chờ tôi trả lời rồi mới chấm, chỉ chỗ sai và cho xem dòng code đúng.
5. Tôi trả lời ổn thì sang màn tiếp theo.

Giải thích bằng tiếng Việt đời thường, từ chuyên môn thì giải nghĩa. Không đoán: chưa đọc file thì phải mở ra đọc.
Bắt đầu bằng việc liệt kê các màn của tôi và hỏi tôi muốn học màn nào trước.
```
