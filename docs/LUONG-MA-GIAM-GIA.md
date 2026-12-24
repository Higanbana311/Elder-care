# Luồng mã giảm giá — đọc code theo từng bước

> Màn: CMS **C18** mã giảm giá (Admin) · app **F29** chọn mã giảm giá, mở từ **F16** đăng ký gói (người thân).
> API: **#117** `GET /vouchers/available`, **#118–#120** `/admin/vouchers`, **#33** mua gói (thêm `voucherCode`), **#35 / #36** IPN (thêm bước tính lượt).

## 1. Tìm file ở đâu

| Lớp | File |
|-----|------|
| CMS | `cms/src/pages/admin/C18VouchersPage.jsx` · menu và đường dẫn: `App.jsx` · nhãn: `labels.js` |
| App | `apps/mobile/lib/family_mode/f29_vouchers_screen.dart` · `f16_subscribe_screen.dart` |
| Đường dẫn API | `backend/src/routes/vouchers.routes.js` (#117) · `admin.routes.js` (#118–#120) · `elders.routes.js` (#33) |
| Controller | `vouchers.controller.js` · `admin.controller.js` · `billing.controller.js` |
| Nghiệp vụ | `backend/src/services/vouchers.service.js` · `billing.service.js` (`subscribe()`, `applyIpn()`) |
| Dữ liệu | `backend/src/models/Voucher.model.js` (collection `vouchers`) · `Payment.model.js` |
| Hằng số, mã lỗi | `config/constants.js` (`MIN_PAY_AMOUNT`) · `utils/errors.js` (`VOUCHER_INVALID`, `VOUCHER_CODE_EXISTS`) |
| Test | `backend/tests/vouchers.test.js` · `apps/mobile/test/vouchers_screens_test.dart` |

`billing.service` gọi `vouchers.service`, **không có chiều ngược lại**, để hai file không gọi vòng nhau.

## 2. Tiền giảm tính ở đâu?

Chỉ một chỗ: `calcDiscount(voucher, price)` trong `vouchers.service.js`, trả về **số tiền được giảm**. Phải trả = giá gói − số đó. F29 (#117) và lúc mua (#33) cùng gọi hàm này nên hai số luôn cùng cách tính.

| Kiểu | Cách tính | Ví dụ gói 99.000 đ |
|---|---|---|
| `PERCENT` | giá × phần trăm, làm tròn **xuống** đồng | 10% → giảm 9.900, trả 89.100 |
| `AMOUNT` | trừ thẳng | 20.000 → trả 79.000 |
| Giảm quá tay | chỉ giảm tới khi còn 10.000 đ (`MIN_PAY_AMOUNT`) | 95.000 → giảm 89.000, trả 10.000 |
| Gói đã ≤ 10.000 đ | không dùng được mã | — |

**Một mã dùng được khi đủ cả 6 điều kiện:** đang bật · đã tới ngày bắt đầu · chưa quá ngày kết thúc · còn lượt · giá gói ≥ giá tối thiểu
(5 điều kiện này ở `isUsable()`, mỗi điều kiện một dòng `if`) · người này **chưa có đơn đã trả tiền** nào dùng mã đó (`usedVoucherIds()`).

## 3. C18 — Admin quản lý mã

### Mở trang

| Bước | Ở đâu | Làm gì |
|---|---|---|
| 1 | `C18VouchersPage.jsx` → `load()` | `callApi('GET', '/admin/vouchers?page=1&size=20')` |
| 2 | `admin.routes.js` → `admin.controller.js` → `handle()` | `checkLogin()` |
| 3 | `vouchers.service.js` → `adminList()` | `requireAdmin()` → đọc `vouchers`, mới nhất trước |
| 4 | C18 | Vẽ bảng; `statusTag()` tính nhãn: Đã tắt / Hết hạn / Hết lượt / Chưa tới ngày / Đang dùng được |

### Bấm "Thêm mã" → "Lưu"

| Bước | Ở đâu | Làm gì |
|---|---|---|
| 1 | `openCreateForm()` | Xóa form, điền giá trị mặc định, mở hộp thoại |
| 2 | `form.submit()` → `rules` từng ô | Sai → chữ đỏ dưới ô, **chưa gọi** backend |
| 3 | `save(values)` | Ngày bắt đầu → 0 giờ, ngày kết thúc → 23:59:59 → `callApi('POST', '/admin/vouchers', body)` |
| 4 | `vouchers.service.js` → `adminCreate()` | `requireAdmin()` → `readInput()` kiểm lại từng ô, viết hoa mã |
| 5 | `Voucher.create()` | **Ghi `vouchers`**: mọi trường trong form, `usedCount = 0`. Trùng mã → `VOUCHER_CODE_EXISTS` |
| 6 | C18 | "Đã lưu", đóng form, `load()` lại bảng |

### Bấm "Sửa" → "Lưu"
Giống trên, khác ba chỗ: ô Mã bị khóa · gọi `PUT /admin/vouchers/:id` → `adminUpdate()` · backend bỏ qua `code` và `usedCount` nếu có ai gửi lên.
Tắt mã = tắt công tắc "Đang bật". **Không có nút xóa** vì đơn cũ còn trỏ tới mã.

## 4. F16 → F29 → F16 — Người thân chọn mã

| Bước | Ở đâu | Làm gì |
|---|---|---|
| 1 | F16 `chooseVoucher()` | Mở `VouchersScreen(packageId)` và **chờ** kết quả |
| 2 | F29 `load()` | `callApi('GET', '/vouchers/available?packageId=…')` |
| 3 | `vouchers.routes.js` → `vouchers.controller.js` → `listAvailable()` | Kiểm vai trò → đọc `service_packages`, `vouchers`, `payments` → bỏ mã không dùng được → tính tiền bằng `calcDiscount()` |
| 4 | F29 | Hiện từng mã: số giảm, còn phải trả, hạn dùng. Giảm nhiều nhất ở trên |
| 5 | Chạm một mã | `Navigator.pop(context, v)`: đóng F29 và **đưa mã về F16** |
| 6 | F16 | Nhớ vào biến `voucher` → hiện Giá gốc, Giảm, Phải trả; nút ghi số tiền mới |

Bấm nút **X** cạnh mã → `voucher = null` → về giá gốc. Tới đây **chưa ghi gì** vào database.

## 5. F16 — Bấm "Thanh toán" khi có mã

| Bước | Ở đâu | Làm gì |
|---|---|---|
| 1 | F16 `pay()` | `POST /elders/:id/subscriptions`, thêm `voucherCode`. **Không gửi số tiền** |
| 2 | `billing.service.js` → `subscribe()` | Kiểm như cũ (đồng ý, gói còn bán, cùng loại gói) |
| 3 | → `vouchers.findUsable()` | Kiểm **lại** đủ 6 điều kiện, rồi `calcDiscount()` tính **lại** tiền. Không đạt → `VOUCHER_INVALID`, chưa tạo đơn nào |
| 4 | `Subscription.create()` | **Ghi `subscriptions`**: `amount` = số phải trả |
| 5 | `Payment.create()` | **Ghi `payments`**: `originalAmount`, `discount`, `voucherId`, `voucherCode`, `amount` = số phải trả |
| 6 | `gateway.vnpayPayUrl()` / `momoPayUrl()` | Link cổng mang `payment.amount` (số sau giảm) |
| 7 | F16 | Mở trang cổng → F17 |

**Vì sao backend phải tính lại?** App chạy trên máy người dùng, ai cũng sửa được số gửi lên. Nếu tin app thì có thể mua gói 99.000 đ với giá 1 đ.

## 6. Cổng báo đã trả tiền (IPN) → tính 1 lượt

| Bước | Ở đâu (`applyIpn()`) | Làm gì |
|---|---|---|
| 1 | So `amount` | IPN phải đúng bằng `payment.amount` (số **sau giảm**) |
| 2 | Mở transaction | Các bước 3–5 cùng thành công hoặc cùng hủy |
| 3 | `payments` | `PENDING` → `PAID`. Không đổi được dòng nào = IPN gửi lại → **dừng ở đây** |
| 4 | `vouchers.markUsed()` | Đơn có `voucherId` → **`vouchers.usedCount` + 1** |
| 5 | `subscriptions` | Kích hoạt gói |

- IPN gửi lại dừng ở bước 3 nên **không tính lượt lần hai**.
- Đơn thất bại hoặc bỏ dở không vào nhánh này nên **không tốn lượt**.

## 7. Đường lỗi

| Tình huống | Backend trả | Màn hình |
|---|---|---|
| Mã sai / tắt / hết hạn / hết lượt / đã dùng / gói chưa đủ giá | 409 `VOUCHER_INVALID` | F16: báo lỗi, bỏ mã, về giá gốc; bấm thanh toán lại được |
| Admin tạo trùng mã | 409 `VOUCHER_CODE_EXISTS` | C18: chữ đỏ dưới ô Mã |
| Ô nhập sai | 400 `VALIDATION_ERROR` | C18: chữ đỏ dưới từng ô |
| Người thân gọi API Admin | 403 `FORBIDDEN` | (menu chỉ có ở Admin) |
| Gói ngừng bán lúc mở F29 | 409 `PACKAGE_INACTIVE` | F29: câu lỗi |
| Không có mã nào | `[]` | F29: "Chưa có mã giảm giá nào dùng được cho gói này" |

## 8. Giới hạn đã chấp nhận (thầy có thể hỏi)

1. **`usedCount` có thể vượt nhẹ `usageLimit`.** Mã còn 1 lượt, hai người cùng tạo đơn: cả hai đều hợp lệ vì chưa ai trả tiền. Cả hai trả tiền thì cả hai được giảm,
   C18 hiện 2 / 1. Chọn cách này vì không thể từ chối người **đã trả tiền** đúng số cổng hiện.
2. **Một người tạo hai đơn cùng mã rồi trả cả hai** cũng được giảm cả hai, cùng lý do: "đã dùng" chỉ tính đơn đã trả tiền.
3. **Admin sửa mã khi người mua đang ở F16:** số trên F16 là số lúc chọn mã, số thật do backend tính lúc bấm Thanh toán. Người mua thấy số thật trên trang cổng trước khi trả.

Muốn chặt hơn thì phải "giữ chỗ" lượt lúc tạo đơn và trả lại khi đơn hết hạn, phức tạp hơn nhiều so với lợi ích của đồ án.

## 9. Chạy thử

1. CMS, Admin `0900000001` → Mã giảm giá → Thêm mã `GIAM10`, 10%, 1 lượt.
2. App, `0900000004` → mua gói Basic 1 tháng → Chọn mã giảm giá → `GIAM10` → Phải trả 89.100 đ, trang cổng cũng 89.100 đ.
3. `npm --prefix backend run fake-ipn <mã đơn>` → gói kích hoạt, C18 hiện `1 / 1`, F29 không còn mã này.
4. F28 và C17 hiện giá gốc 99.000, giảm 9.900, phải trả 89.100.
