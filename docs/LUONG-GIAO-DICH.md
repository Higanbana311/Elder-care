# Luồng lịch sử giao dịch — đọc code theo từng bước

> Màn: app **F27** lịch sử giao dịch, **F28** chi tiết giao dịch (người thân) · CMS **C17** giao dịch (Admin).
> API: **#115** `GET /payments`, **#34** `GET /payments/:id` (mở rộng), **#116** `GET /admin/payments`.
> Các màn này **chỉ đọc**, không ghi gì vào database. Đơn được tạo ở F16 (#33) và đổi trạng thái khi cổng gửi IPN (#35, #36).

## 1. Tìm file ở đâu

| Lớp | File |
|-----|------|
| App | `apps/mobile/lib/family_mode/f27_payments_screen.dart` · `f28_payment_detail_screen.dart` · chỗ mở: `shared/f03_account_screen.dart` |
| CMS | `cms/src/pages/admin/C17PaymentsPage.jsx` · menu và đường dẫn: `App.jsx` · nhãn: `labels.js` |
| Đường dẫn API | `backend/src/routes/payments.routes.js` (#34, #115) · `admin.routes.js` (#116) |
| Controller | `backend/src/controllers/billing.controller.js` · `admin.controller.js` |
| Nghiệp vụ | `backend/src/services/billing.service.js` |
| Dữ liệu | `backend/src/models/Payment.model.js` |
| Test | `backend/tests/payments.test.js` · `apps/mobile/test/payments_screens_test.dart` |

**Đường đi chung:** màn hình → `callApi()` → route → controller (`checkLogin` kiểm đăng nhập) → `billing.service.js` → MongoDB → trả về màn hình.

## 2. Bốn collection được đọc

| Collection | Lấy gì |
|---|---|
| `payments` | mã đơn, cổng, số tiền, trạng thái, giờ tạo, giờ trả |
| `subscriptions` | loại gói, số ngày (chép lúc mua) |
| `service_packages` | tên gói |
| `elders` | **chỉ** họ tên người cao tuổi |

C17 đọc thêm `users` (SĐT người mua) và `profiles` (tên người mua).

Trường mới của `payments`: `originalAmount` (giá gốc), `discount` (số giảm), `voucherId`, `voucherCode`. `amount` vẫn là **số phải trả thật**.
Đơn cũ chưa có `originalAmount` → API trả bằng `amount`.

## 3. Trạng thái "Hết hạn" ở đâu ra?

Trong database chỉ có `PENDING`, `PAID`, `FAILED`. **Không có** `EXPIRED`.

| Hàm trong `billing.service.js` | Làm gì |
|---|---|
| `paymentStatus(p)` | Lúc **hiện**: đơn `PENDING` tạo quá 15 phút (`PAYMENT_PENDING_MINUTES`) → trả ra `EXPIRED` |
| `statusFilter(status)` | Lúc **lọc**: `EXPIRED` → tìm `PENDING` + tạo quá 15 phút · `PENDING` → tìm `PENDING` + tạo trong 15 phút |

Hai hàm lấy cùng một mốc từ `pendingDeadline()`. Nếu dùng hai mốc khác nhau, bấm lọc "Chờ thanh toán" sẽ thấy lẫn đơn ghi "Hết hạn".

Không lưu `EXPIRED` vào database vì IPN tới muộn vẫn được kích hoạt gói (FR-22).

## 4. F27 — Lịch sử giao dịch

### Mở màn (F03 → "Tiện ích" → "Lịch sử giao dịch")

| Bước | Ở đâu | Làm gì |
|---|---|---|
| 1 | `f03_account_screen.dart` | Dòng này chỉ hiện khi vai trò là `FAMILY` → `Navigator.push` mở `PaymentsScreen` |
| 2 | `f27…dart` → `load()` → `fetchPage(1)` | `callApi('GET', '/payments?page=1&size=20')` |
| 3 | `payments.routes.js` → `controller.listPayments` | `checkLogin()` lấy người đang đăng nhập |
| 4 | `billing.service.js` → `listPayments()` | Kiểm vai trò `FAMILY` → kiểm bộ lọc → tìm `payments` có `userId` = **mình**, mới nhất trước |
| 5 | `populate(PAYMENT_DETAILS)` → `toPaymentItem()` | `populate`: đơn chỉ lưu id, nhờ MongoDB lấy luôn tên gói và tên người cao tuổi. `toPaymentItem`: chọn các trường trả về, tính trạng thái |
| 6 | F27 | Hiện mỗi đơn: tên gói, người cao tuổi, giờ tạo, số phải trả, trạng thái |

### Bấm một trạng thái ở hàng trên cùng

| Bước | Ở đâu | Làm gì |
|---|---|---|
| 1 | `changeStatus(value)` | Nhớ trạng thái, xóa danh sách cũ, gọi `load()` |
| 2 | `fetchPage(1)` | Thêm `&status=EXPIRED` vào đường dẫn |
| 3 | `listPayments()` → `statusFilter()` | Đổi trạng thái thành điều kiện tìm (mục 3) |
| 4 | F27 | Hiện danh sách mới; không có → "Không có giao dịch ở trạng thái này" |

### Cuộn tới cuối

| Bước | Ở đâu | Làm gì |
|---|---|---|
| 1 | `scroll.addListener` trong `initState()` | Còn cách cuối 200 điểm ảnh → `loadMore()` |
| 2 | `loadMore()` | Đang tải, hoặc đã đủ `total` đơn → thôi. Còn → gọi trang `page + 1` |
| 3 | F27 | **Nối** trang mới vào cuối danh sách |

### Chạm một đơn
`open(id)` → mở F28 → quay về thì `load()` lại từ trang 1.

## 5. F28 — Chi tiết giao dịch

| Bước | Ở đâu | Làm gì |
|---|---|---|
| 1 | `f28…dart` → `load()` | `callApi('GET', '/payments/' + paymentId)` |
| 2 | `payments.routes.js` → `controller.getPayment` | `checkLogin()` |
| 3 | `billing.service.js` → `getPayment()` | Không có đơn → `NOT_FOUND`. `payment.userId` khác mình → `FORBIDDEN` |
| 4 | `getPayment()` | Trả các trường cũ (F17 đang dùng) + các trường của F27 + `planEndDate` khi đã trả |
| 5 | F28 | Hiện trạng thái, số phải trả, gói, giá gốc, giảm, mã đơn, cổng, thời gian |

**#34 dùng chung cho 2 màn:** F17 hỏi mỗi 2 giây để biết đã trả tiền chưa, F28 gọi một lần để xem chi tiết. Vì vậy chỉ được **thêm** trường,
không được bỏ trường cũ.

**Vì sao kiểm theo người tạo đơn, không kiểm theo người cao tuổi?** `canAccessElder()` báo `NOT_FOUND` khi hồ sơ đã xóa. Nếu dùng nó thì đơn cũ vẫn hiện ở
F27 nhưng bấm vào F28 lại lỗi.

## 6. C17 — Giao dịch (Admin)

| Bước | Ở đâu | Làm gì |
|---|---|---|
| 1 | `C17PaymentsPage.jsx` → `useEffect` | Ghép bộ lọc thành đường dẫn → `callApi('GET', '/admin/payments?…')`. Chạy lại mỗi khi đổi bộ lọc hoặc đổi trang |
| 2 | `admin.routes.js` → `admin.controller.js` → `handle()` | `checkLogin()` rồi gọi service |
| 3 | `billing.service.js` → `adminListPayments()` | `requireAdmin()` → kiểm bộ lọc |
| 4 | `adminPaymentFilter()` — ô tìm kiếm `q` | Tìm trong mã đơn, **hoặc** SĐT (`users`), **hoặc** tên (`profiles`) của người mua |
| 5 | — các ô lọc khác | Mỗi ô thêm một điều kiện vào `conditions`; `$and` bắt đơn phải thỏa **tất cả** |
| 6 | `sumPaid()` | `Payment.aggregate`: cùng bộ lọc + `status: 'PAID'` → cộng `amount` |
| 7 | C17 | Hiện bảng và "Đã thu" |

- **"Đã thu"** tính trên **mọi trang** của kết quả lọc, không phải chỉ 20 dòng đang thấy.
- Khoảng ngày lọc theo **giờ tạo đơn**. C14 (Thống kê) tính doanh thu theo **giờ trả tiền**, nên hai số có thể khác nhau ở đơn tạo hôm nay, trả hôm sau.
- Đổi bộ lọc nhanh: kết quả của lần lọc cũ bị bỏ (biến `old`), để không đè lên kết quả mới.

## 7. Đường lỗi

| Tình huống | Backend trả | Màn hình |
|---|---|---|
| Chưa đăng nhập / phiên hết hạn | 401 `AUTH_TOKEN_INVALID` | Về màn đăng nhập |
| Xem đơn của người khác (#34) | 403 `FORBIDDEN` | F28: câu lỗi + "Về trang chủ" |
| Mã đơn không tồn tại (#34) | 404 `NOT_FOUND` | F28: câu lỗi + "Về trang chủ" |
| Người thân gọi #116 | 403 `FORBIDDEN` | (menu Giao dịch chỉ có ở Admin) |
| Bộ lọc sai (`status=ABC`) | 400 `VALIDATION_ERROR` | Màn chỉ cho chọn giá trị đúng; chặn khi gọi thẳng API |
| Mất mạng, chưa có dữ liệu | — | F27, F28: câu lỗi + "Thử lại" |
| Mất mạng, đang có dữ liệu | — | F27, F28: giữ nội dung cũ, hiện thông báo nhỏ |

## 8. Chạy thử

1. Chạy backend và CMS, đăng nhập app bằng `0900000004`. Tài khoản này **chưa có đơn mẫu**: mua một gói ở F15 → F16 trước.
2. Giả cổng báo đã trả tiền: `npm --prefix backend run fake-ipn <mã đơn>` → F27 hiện "Đã thanh toán".
3. Mua một gói rồi bỏ dở → "Chờ thanh toán"; sau 15 phút kéo xuống tải lại → "Hết hạn".
4. CMS, Admin `0900000001` → Giao dịch → tìm mã đơn vừa tạo.
