# Quy ước chung cho 21 màn mới

> Đây là **hợp đồng** giữa 5 phần. Tên collection, trường, API, mã lỗi, tên file ghi ở đây là tên chính thức: làm đúng, không tự đổi.
> Thấy sai hoặc thiếu thì báo cả nhóm, sửa file này trước rồi mới sửa code.
> Chia việc: `docs/chia-viec-5-phan.html`. Prompt từng người: `docs/prompts/PHAN-1.md` … `PHAN-5.md`.

## 1. Luật chung

1. **Không thêm thư viện mới**, không đổi cấu trúc thư mục, không viết lại code đang chạy. Chỉ thêm phần của mình.
2. **Đơn giản trước hết.** Người viết phải tự giải thích được từng dòng. Hàm thường, `async/await`, không class / decorator / lớp trừu tượng mới.
3. **Chỉ sửa file của phần khác ở đúng chỗ ghi trong mục 6.** Cần sửa thêm thì hỏi người phụ trách.
4. Comment và chữ trên màn hình viết tiếng Việt. Đầu mỗi file ghi: mã màn, API số mấy, luồng chính theo bước (xem `f04_family_home.dart`, `C08HistoryPage.jsx`).
5. Mỗi chức năng một nhánh tách từ `dev`. Không push thẳng `dev`, không force push.
6. Commit tiếng Anh ngắn như lịch sử repo (`backend: …`, `app: …`, `cms: …`). **Không** thêm dòng `Co-Authored-By`.
7. Không commit `.env`, khóa Firebase, chuỗi kết nối MongoDB.

## 2. Database khi code

Mỗi người dùng **database riêng** trên Atlas để không phá dữ liệu demo của nhóm. Trong `backend/.env`, sửa tên database trước dấu `?` của `MONGO_URI`:

| Phần | Tên database |
|---|---|
| 1 | `eldercare_p1` |
| 2 | `eldercare_p2` |
| 3 | `eldercare_p3` |
| 4 | `eldercare_p4` |
| 5 | `eldercare_p5` |

Sau đó chạy `npm run seed` một lần. `eldercare` là database demo chung: **cấm** chạy `npm run seed:reset` khi `MONGO_URI` đang trỏ vào đó.
Không sửa `scripts/seed.js`.

Tài khoản mẫu, mật khẩu `Demo12345`: `0900000001` Admin · `0900000002` nhân viên theo dõi · `0900000003` nhân viên hiện trường · `0900000004` người thân.

## 3. Khuôn code

**Backend** (mẫu: `incidents.routes.js` → `incidents.controller.js` → `incidents.service.js`)

- Route: chỉ nối đường dẫn với controller, trên mỗi route có `// #số Tên` và chú thích `#swagger`.
- Controller: `const { user } = await authService.checkLogin(req);` → gọi service → `res.json({ data })`. Tạo mới trả 201, không có dữ liệu trả 204. Không `try/catch`.
- Máy người già: `const elder = await deviceService.checkDevice(req);`
- API Admin: khai trong `admin.controller.js` bằng hàm `handle()` có sẵn.
- Service: kiểm vai trò → kiểm dữ liệu bằng `check.throwIfInvalid({...})` → làm việc → trả object đã đổi `_id` thành `id` (chuỗi). Sai thì `throw new AppError('MÃ_LỖI')`.
- Quyền theo người già: luôn qua `canAccessElder(user, elderId)`; theo sự cố: `canAccessIncident(user, incidentId)` (`utils/access.js`).
- Danh sách dài: `check.readPage(query)`, trả `{ items, page, size, total }`, mới nhất trước. Trong bảng API dưới đây ghi là **[P]**.
- Đổi trạng thái: `findOneAndUpdate({ _id, status: 'cũ' }, …)` để hai người bấm cùng lúc chỉ một người được.
- Giá trị enum lấy từ `utils/enums.js`, số cố định lấy từ `config/constants.js`.
- `notify()` gọi **sau khi** đã lưu dữ liệu.

**App** (mẫu: `f04_family_home.dart`, `f08_medical_records_screen.dart`)

- Mỗi màn là `StatefulWidget`, dữ liệu trong `State`, gọi API bằng `callApi()`, bắt `on ApiError catch (e)`, sau `await` kiểm `if (mounted)`.
- Đủ 4 trạng thái: đang tải, lỗi + "Thử lại", trống, có dữ liệu. Lỗi từng ô lấy từ `e.fieldError('tênTrường')`.
- Danh sách tải lại khi quay về từ màn khác, khi kéo xuống và khi có push (`with RefreshOnPush`).
- Màu, `formatDate`, `formatDateTime`, `formatMoney`, `showToast` lấy từ `shared/theme.dart`.
- Màn cho máy người già (E05): bọc `Theme(data: elderTheme, …)`, chữ từ 24 trở lên, nút cao ít nhất 72.

**CMS** (mẫu: `C08HistoryPage.jsx` cho bảng có lọc, `C10StaffPage.jsx` cho bảng có form)

- Ant Design, `callApi()` từ `api.js`, `App.useApp()` để hiện thông báo, nhãn tiếng Việt đặt trong `labels.js`.

**Kiểm trước khi báo xong** (chạy ở gốc repo):

- `npm --prefix backend test`
- `npm --prefix backend run swagger`
- `npm --prefix cms run lint` và `npm --prefix cms run build` (lint đang có sẵn vài cảnh báo ở trang cũ, không phải do bạn; chỉ cần không thêm lỗi mới)
- Trong `apps/mobile`: `flutter analyze` và `flutter test`

Mỗi chức năng có một file test backend riêng: ít nhất 1 luồng đúng, 1 lỗi dữ liệu, 1 lỗi quyền (người thân khác không xem được), và mọi lần đổi trạng thái.

## 4. Collection mới

Kiểu viết: `*` = bắt buộc. Mọi model có `{ timestamps: true }` và khai rõ tên `collection`.

### Phần 1

**`password_reset_requests`** — `PasswordRequest.model.js`

| Trường | Kiểu | Ghi chú |
|---|---|---|
| userId* | ObjectId → User | |
| status* | `PASSWORD_REQUEST_STATUS` | mặc định `PENDING` |
| handledBy, handledAt | ObjectId, Date | Admin xử lý |
| rejectReason | String | có khi `REJECTED` |

Index: `{ userId: 1 }` unique khi `status = 'PENDING'` (mỗi người tối đa 1 yêu cầu chờ); `{ status: 1, createdAt: -1 }`. **Không bao giờ lưu mật khẩu tạm.**

**`login_histories`** — `LoginHistory.model.js`: userId*, channel* (`APP` | `CMS`), success* (Boolean), ip (String). Index `{ userId: 1, createdAt: -1 }`; tự xóa sau `LOGIN_HISTORY_DAYS` (TTL trên `createdAt`).

**`users`** thêm trường: `mutedNotifications: { type: [String], default: [] }` — các nhóm thông báo người dùng đã tắt.

### Phần 2

**`medications`** — `Medication.model.js`

| Trường | Kiểu | Ghi chú |
|---|---|---|
| elderId* | ObjectId → Elder | |
| nameEnc*, doseEnc* | String | tên thuốc, liều; mã hóa bằng `encrypt()` như hồ sơ y tế (NFR-13) |
| noteEnc | String | ghi chú, mã hóa |
| times* | [String] | giờ uống `"HH:mm"` giờ Việt Nam, 1–6 giờ, không trùng, xếp tăng |
| startDate* | String | `"YYYY-MM-DD"` |
| endDate | String \| null | null = uống lâu dài |
| active* | Boolean | mặc định true; bấm "Ngừng thuốc" → false |
| createdBy* | ObjectId → User | |

Index `{ elderId: 1, active: 1 }`.

**`medication_logs`** — `MedicationLog.model.js`: mỗi liều một dòng, do job tạo khi đến giờ.

| Trường | Kiểu | Ghi chú |
|---|---|---|
| medicationId*, elderId* | ObjectId | |
| nameEnc*, doseEnc* | String | chép từ thuốc lúc tạo, sửa thuốc sau đó không đổi lịch sử |
| scheduledAt* | Date | thời điểm phải uống |
| status* | `MEDICATION_LOG_STATUS` | mặc định `PENDING` |
| takenAt | Date | có khi `TAKEN` |

Index `{ medicationId: 1, scheduledAt: 1 }` **unique** (job chạy lại không tạo trùng); `{ elderId: 1, scheduledAt: -1 }`; `{ status: 1, scheduledAt: 1 }`.

### Phần 3

**`vouchers`** — `Voucher.model.js`

| Trường | Kiểu | Ghi chú |
|---|---|---|
| code* | String unique | 4–20 ký tự A–Z, 0–9, viết hoa; tạo xong không sửa |
| description* | String | 1–200 |
| type* | `VOUCHER_TYPES` | `PERCENT` \| `AMOUNT` |
| value* | Number | PERCENT 1–90 · AMOUNT số tiền VND |
| minAmount | Number | giá gói tối thiểu, mặc định 0 |
| startDate*, endDate* | Date | |
| usageLimit* | Number ≥ 1 | tổng số lượt |
| usedCount | Number | mặc định 0; **tăng khi đơn được thanh toán**, không tăng lúc tạo đơn |
| active | Boolean | mặc định true |

**`payments`** thêm trường: `originalAmount` (Number), `discount` (Number, mặc định 0), `voucherId` (ObjectId), `voucherCode` (String). `amount` **vẫn là số tiền phải trả thật**, đúng số gửi cổng và số IPN so sánh. Đơn cũ không có `originalAmount` thì trả ra bằng `amount`.

### Phần 4

**`support_tickets`** — `SupportTicket.model.js`

| Trường | Kiểu | Ghi chú |
|---|---|---|
| familyId* | ObjectId → User | |
| elderId | ObjectId → Elder | không bắt buộc |
| category* | `TICKET_CATEGORIES` | |
| title* | String | 5–100 |
| status* | `TICKET_STATUS` | mặc định `NEW` |
| handledBy | ObjectId → User | nhân viên theo dõi đã nhận |
| messages* | [{ senderId, senderRole, content, at }] | tin đầu là nội dung lúc tạo; content 1–1000 |
| lastMessageAt* | Date | |
| closedAt, closedBy | Date, ObjectId | |

Index `{ familyId: 1, lastMessageAt: -1 }`, `{ status: 1, handledBy: 1, lastMessageAt: -1 }`.

### Phần 5

**`reviews`** — `Review.model.js`: incidentId* (**unique**, mỗi sự cố 1 đánh giá), missionId*, elderId*, familyId*, responderId*, rating* (số nguyên 1–5), comment (≤ 500). Index `{ responderId: 1, createdAt: -1 }`.

## 5. API mới

Mọi đường dẫn có tiền tố `/api/v1`. Số nối tiếp `docs/sa/api-spec.md` (đang dừng ở #93).

### Phần 1

| # | API | Ai | Gửi → Trả |
|---|---|---|---|
| 108 | `POST /auth/forgot-password` | không cần đăng nhập | `{ phone }` → 204. **Luôn 204** dù số có tồn tại hay không. Chỉ tạo yêu cầu cho `FAMILY`, `RESPONDER`; đang có yêu cầu chờ thì thôi. Giới hạn 5 lần / giờ / IP ở `app.js` |
| 109 | `GET /admin/password-requests?status=` [P] | Admin | *PasswordRequest* `{ id, status, createdAt, handledAt, handledByName, rejectReason, user: { id, fullName, phone, role, status } }` |
| 110 | `POST /admin/password-requests/:id/approve` | Admin | → `{ tempPassword }`, hiện một lần. Dùng lại `setTempPassword()` |
| 111 | `POST /admin/password-requests/:id/reject` | Admin | `{ reason }` (1–200) → *PasswordRequest* |
| 112 | `GET /me/notification-settings` | Người thân, nhân viên hiện trường | → `{ groups: [{ key, label, enabled }] }`, chỉ nhóm của vai trò mình |
| 113 | `PUT /me/notification-settings` | như trên | `{ muted: ['DEVICE'] }` → như #112 |
| 114 | `GET /me/login-history` [P] | mọi vai trò | `{ id, channel, success, ip, createdAt }` |

Tắt một nhóm chỉ **ngừng push**, thông báo vẫn lưu và vẫn thấy ở F20. Sự cố, SOS, nhiệm vụ không tắt được.

### Phần 2

| # | API | Ai | Gửi → Trả |
|---|---|---|---|
| 94 | `GET /elders/:id/medications` | Người thân, NV theo dõi | *Medication[]*, đang uống trước |
| 95 | `POST /elders/:id/medications` | Người thân | `{ name, dose, times, startDate, endDate?, note? }` → 201 *Medication* |
| 96 | `PUT /medications/:id` | Người thân | như #95 → *Medication*. Thuốc đã ngừng → `MEDICATION_STOPPED` |
| 97 | `POST /medications/:id/stop` | Người thân | → *Medication*; xóa các liều `PENDING` của thuốc này |
| 98 | `GET /elders/:id/medication-logs?date=YYYY-MM-DD` | Người thân, NV theo dõi | *MedicationLog[]* theo giờ tăng; `date` theo giờ Việt Nam, mặc định hôm nay |
| 99 | `GET /device/medications/today` | Máy người già | `[{ logId, medicationId, name, dose, note, time, status }]`; `status` thêm `UPCOMING` (chưa tới giờ, `logId` = null). Giờ đã qua mà không có liều (thuốc vừa thêm) thì không trả ra |
| 100 | `POST /device/medication-logs/:id/taken` | Máy người già | → *MedicationLog*. Đã `TAKEN` → trả bản hiện tại; đã `MISSED` → `MEDICATION_LOG_CLOSED` |
| 101 | `GET /monitor/medication-logs?date=&status=&elderId=` [P] | NV theo dõi | *MedicationLog* + `elderName, elderPhone, familyName, familyPhone`; người già được giao cho mình hoặc chưa giao cho ai |

*Medication* `{ id, elderId, name, dose, note, times, startDate, endDate, active, createdAt }` · *MedicationLog* `{ id, medicationId, elderId, name, dose, scheduledAt, status, takenAt }`. Không cần gói dịch vụ.

### Phần 3

| # | API | Ai | Gửi → Trả |
|---|---|---|---|
| 115 | `GET /payments?elderId=&status=` [P] | Người thân | *PaymentItem* của các đơn mình tạo |
| 34 | `GET /payments/:id` (đã có) | Người thân | giữ trường cũ, thêm các trường của *PaymentItem* |
| 116 | `GET /admin/payments?q=&status=&provider=&from=&to=` [P] | Admin | *PaymentItem* + `buyerName, buyerPhone`; thêm `paidTotal` (tổng tiền các đơn `PAID` theo bộ lọc) |
| 117 | `GET /vouchers/available?packageId=` | Người thân | `[{ code, description, discount, finalAmount, endDate }]`, chỉ mã dùng được cho gói đó |
| 33 | `POST /elders/:id/subscriptions` (đã có) | Người thân | thêm `voucherCode?`; mã sai / hết hạn / hết lượt / đã dùng → `VOUCHER_INVALID` |
| 118 | `GET /admin/vouchers` [P] | Admin | *Voucher* đủ trường |
| 119 | `POST /admin/vouchers` | Admin | mọi trường trừ `usedCount` → 201 *Voucher* |
| 120 | `PUT /admin/vouchers/:id` | Admin | như #119 trừ `code` → *Voucher* |

*PaymentItem* `{ id, orderId, elderId, elderName, packageName, tier, durationDays, provider, status, originalAmount, discount, amount, voucherCode, createdAt, paidAt }`; `status` lấy qua `paymentStatus()` (có `EXPIRED`; lọc `status=EXPIRED` / `PENDING` phải khớp cách tính này).
Tiền giảm: `PERCENT` làm tròn xuống đồng. Số phải trả không thấp hơn `MIN_PAY_AMOUNT`; giá gói đã thấp hơn mức này thì mã không dùng được. Mỗi người dùng một mã 1 lần (tính đơn `PAID`).

### Phần 4

| # | API | Ai | Gửi → Trả |
|---|---|---|---|
| 102 | `POST /support-tickets` | Người thân | `{ elderId?, category, title, content }` → 201 *Ticket* |
| 103 | `GET /support-tickets?status=` [P] | Người thân: của mình. NV theo dõi: chưa ai nhận + mình đã nhận | *TicketSummary* |
| 104 | `GET /support-tickets/:id` | như #103 | *Ticket* |
| 105 | `POST /support-tickets/:id/messages` | Người thân chủ yêu cầu, NV đã nhận | `{ content }` → *Ticket*. Đã đóng → `TICKET_CLOSED` |
| 106 | `POST /support-tickets/:id/accept` | NV theo dõi | `NEW` → `IN_PROGRESS`, `handledBy` = mình. Người khác đã nhận → `TICKET_TAKEN` |
| 107 | `POST /support-tickets/:id/close` | Người thân chủ yêu cầu, NV đã nhận | → *Ticket* `CLOSED` |

*TicketSummary* `{ id, category, title, status, elderName, familyName, handledByName, lastMessageAt, createdAt }` · *Ticket* = *TicketSummary* + `familyPhone, closedAt, messages: [{ senderName, senderRole, content, at }]`.
NV chưa nhận mà trả lời → `FORBIDDEN`.

### Phần 5

| # | API | Ai | Gửi → Trả |
|---|---|---|---|
| 121 | `POST /incidents/:id/review` | Người thân | `{ rating, comment? }` → 201 *Review*. Sự cố không phải `CLOSED` + `RESCUED` → `REVIEW_NOT_ALLOWED`; đã đánh giá → `REVIEW_EXISTS` |
| 122 | `GET /incidents/:id/review` | Người thân | → *Review* hoặc `null` |
| 123 | `GET /responder/reviews` [P] | NV hiện trường | *Review* + `average` (1 số lẻ, null nếu chưa có), `total` |
| 124 | `GET /admin/reviews?responderId=&rating=&from=&to=` [P] | Admin | *Review* + `summary: [{ responderId, responderName, average, count }]` |

*Review* `{ id, incidentId, rating, comment, elderName, responderName, createdAt }`. Không trả tên người thân cho NV hiện trường. `missionId`, `responderId` lấy từ nhiệm vụ `COMPLETED` của sự cố.

## 6. File dùng chung: ai chèn gì, vào đâu

Đây là chỗ dễ xung đột nhất. Mỗi người **chỉ thêm dòng của phần mình**, đặt đúng như dưới. Khi gộp nhánh bị xung đột ở các file này: **giữ cả hai bên**.

### `backend/src/utils/enums.js` (thêm hằng rồi thêm tên vào `module.exports`)

```js
// Phần 1
const PASSWORD_REQUEST_STATUS = ['PENDING', 'DONE', 'REJECTED'];
// Nhóm thông báo tắt được ở F22. Loại không nằm trong nhóm nào thì luôn gửi push.
const NOTIFICATION_GROUPS = {
  DEVICE: { label: 'Thiết bị', role: 'FAMILY', types: ['DEVICE_OFFLINE', 'WEARABLE_LOW_BATTERY', 'WEARABLE_CHECK_DONE', 'CAMERA_APPROVED', 'CAMERA_REJECTED'] },
  MEDICATION: { label: 'Nhắc uống thuốc', role: 'FAMILY', types: ['MEDICATION_MISSED'] },
  PACKAGE: { label: 'Gói dịch vụ', role: 'FAMILY', types: ['SUBSCRIPTION_ACTIVE'] },
  SUPPORT: { label: 'Yêu cầu hỗ trợ', role: 'FAMILY', types: ['SUPPORT_REPLIED', 'SUPPORT_CLOSED'] },
  REVIEW: { label: 'Đánh giá', role: 'RESPONDER', types: ['REVIEW_RECEIVED'] },
};
// Phần 2
const MEDICATION_LOG_STATUS = ['PENDING', 'TAKEN', 'MISSED'];
// Phần 3
const VOUCHER_TYPES = ['PERCENT', 'AMOUNT'];
// Phần 4
const TICKET_CATEGORIES = ['TECHNICAL', 'SERVICE', 'PAYMENT', 'OTHER'];
const TICKET_STATUS = ['NEW', 'IN_PROGRESS', 'CLOSED'];
```

Thêm vào cuối `NOTIFICATION_TYPES`: phần 2 `'MEDICATION_MISSED'` · phần 4 `'SUPPORT_REPLIED'`, `'SUPPORT_CLOSED'` · phần 5 `'REVIEW_RECEIVED'`.
`MEDICATION_DUE` chỉ gửi máy người già bằng `notifyDevice()`, không lưu, nên không thêm vào đây.

### `backend/src/config/constants.js`

Phần 1 `LOGIN_HISTORY_DAYS: 90` · phần 2 `MEDICATION_MISSED_MINUTES: 30`, `MEDICATION_MAX_TIMES: 6` · phần 3 `MIN_PAY_AMOUNT: 10000`.

### `backend/src/utils/errors.js`

| Phần | Mã | Status | Câu |
|---|---|---|---|
| 1 | `REQUEST_ALREADY_HANDLED` | 409 | Yêu cầu này đã được xử lý |
| 2 | `MEDICATION_STOPPED` | 409 | Thuốc này đã ngừng |
| 2 | `MEDICATION_LOG_CLOSED` | 409 | Đã quá giờ xác nhận liều này |
| 3 | `VOUCHER_INVALID` | 409 | Mã giảm giá không dùng được cho đơn này |
| 3 | `VOUCHER_CODE_EXISTS` | 409 | Mã giảm giá đã tồn tại |
| 4 | `TICKET_CLOSED` | 409 | Yêu cầu đã đóng |
| 4 | `TICKET_TAKEN` | 409 | Yêu cầu đã có nhân viên khác nhận |
| 5 | `REVIEW_NOT_ALLOWED` | 409 | Chỉ đánh giá được sự cố đã cứu hộ xong |
| 5 | `REVIEW_EXISTS` | 409 | Bạn đã đánh giá sự cố này |

### `backend/src/services/notifications.service.js`

`BODIES` (câu push, không có tên người hay tên thuốc):

| Phần | Loại | Câu | `refId` | Người nhận |
|---|---|---|---|---|
| 2 | `MEDICATION_DUE` | Đến giờ uống thuốc. | elderId | máy người già |
| 2 | `MEDICATION_MISSED` | Có liều thuốc chưa được uống. | elderId | người thân |
| 4 | `SUPPORT_REPLIED` | Trung tâm vừa trả lời yêu cầu của bạn. | ticketId | người thân |
| 4 | `SUPPORT_CLOSED` | Yêu cầu hỗ trợ đã được đóng. | ticketId | người thân |
| 5 | `REVIEW_RECEIVED` | Bạn vừa nhận được một đánh giá mới. | reviewId | NV hiện trường |

`CONTENTS`: chỉ phần 2 thêm ``MEDICATION_MISSED: (d) => `${d.name} chưa uống: ${d.medicine}.` ``. Phần 4 và 5 gọi `notify()` **không** truyền tham số thứ tư.
Hàm `notify()`: chỉ phần 1 được sửa, để bỏ qua push với người đã tắt nhóm.

### `backend/src/app.js` (thêm sau dòng `/api/v1/payments`)

Phần 2 `/api/v1/medications` · phần 3 `/api/v1/vouchers` · phần 4 `/api/v1/support-tickets`. Phần 1 thêm giới hạn cho `/api/v1/auth/forgot-password` cạnh dòng của `/auth/register`.

### `backend/src/server.js`: phần 2 thêm `medicationReminder.start();` ngay sau `deviceMonitor.start();`

### `backend/src/socket/index.js`: phần 4 thêm `emitTicketUpdated(ticket)`

Gửi sự kiện `ticket.updated` `{ ticketId }` tới `roomOf(ticket.handledBy)`. Khi vừa có người nhận thì gửi cả phòng `monitors`.

### `apps/mobile/lib/shared/push.dart` → `openFromPush()`

| Phần | Loại | Mở màn |
|---|---|---|
| 2 | `MEDICATION_DUE` (nhánh `session.deviceKey != null`) | E05 nếu `!MedicationsTodayScreen.isOpen` |
| 2 | `MEDICATION_MISSED` | F26, `elderId: id` |
| 4 | `SUPPORT_REPLIED`, `SUPPORT_CLOSED` | F32, `ticketId: id` |
| 5 | `REVIEW_RECEIVED` | R05 |

Cùng lúc thêm biểu tượng vào `_typeStyle` ở `f20_notifications_screen.dart`.

### Màn đang có: chỗ mở màn mới

| File | Phần chèn | Thêm gì |
|---|---|---|
| `shared/f01_login_screen.dart` | 1 | nút "Quên mật khẩu" mở F21 thay cho hộp thoại |
| `shared/f03_account_screen.dart` | 1, 3, 4 | mục "Tiện ích" đặt **giữa** "Bảo mật" và "Đăng xuất", các dòng theo thứ tự: Cài đặt thông báo (F22), Lịch sử đăng nhập (F23), Lịch sử giao dịch (F27), Yêu cầu hỗ trợ (F30). Hai dòng sau chỉ hiện khi `me!['role'] == 'FAMILY'`. Ai làm trước thì tạo mục này |
| `family_mode/f06_elder_screen.dart` → `otherList()` | 2 | dòng "Thuốc" (F24) ngay dưới "Hồ sơ y tế" |
| `family_mode/f16_subscribe_screen.dart` | 3 | dòng chọn mã giảm giá (F29), hiện giá gốc / giảm / phải trả |
| `family_mode/f19_incident_screen.dart` | 5 | nút "Đánh giá" hoặc số sao đã chấm, chỉ khi sự cố `CLOSED` và `RESCUED` (F33) |
| `elder_mode/e03_elder_home.dart` | 2 | nút "Thuốc hôm nay" (E05) dưới nút SOS; tự mở E05 khi có liều chờ uống |
| `responder_mode/r03_history_screen.dart` | 5 | nút "Đánh giá" trên thanh tiêu đề (R05) |

### `cms/src/App.jsx`: thêm `<Route>`, `MENU` và (nếu có) `COUNTED`

| Phần | Màn | Đường dẫn | Menu | Nhãn |
|---|---|---|---|---|
| 1 | C16 | `/admin/password-requests` | ADMIN | Cấp lại mật khẩu (đếm yêu cầu `PENDING`) |
| 2 | C21 | `/monitor/medications` | MONITOR | Uống thuốc |
| 3 | C17 | `/admin/payments` | ADMIN | Giao dịch |
| 3 | C18 | `/admin/vouchers` | ADMIN | Mã giảm giá |
| 4 | C20 | `/support` | MONITOR | Yêu cầu hỗ trợ (đếm yêu cầu `NEW`) |
| 5 | C19 | `/admin/reviews` | ADMIN | Đánh giá |

Dòng menu mới đặt trước "Tài khoản".

### File sinh tự động: không gộp tay

`backend/src/config/swagger.json` → chạy lại `npm --prefix backend run swagger`. `docs/hoc-luong-code/index.html` → chạy lại `node docs/hoc-luong-code/cap-nhat-dong-code.js`.

## 7. Tên file và tên lớp

| Phần | Màn | File (`apps/mobile/lib/` hoặc `cms/src/pages/`) | Lớp / hàm |
|---|---|---|---|
| 1 | F21 | `shared/f21_forgot_password_screen.dart` | `ForgotPasswordScreen()` |
| 1 | F22 | `shared/f22_notification_settings_screen.dart` | `NotificationSettingsScreen()` |
| 1 | F23 | `shared/f23_login_history_screen.dart` | `LoginHistoryScreen()` |
| 1 | C16 | `admin/C16PasswordRequestsPage.jsx` | `C16PasswordRequestsPage` |
| 2 | F24 | `family_mode/f24_medications_screen.dart` | `MedicationsScreen(elderId)` |
| 2 | F25 | `family_mode/f25_medication_form_screen.dart` | `MedicationFormScreen(elderId, medication?)` |
| 2 | F26 | `family_mode/f26_medication_logs_screen.dart` | `MedicationLogsScreen(elderId)` |
| 2 | E05 | `elder_mode/e05_medications_today_screen.dart` | `MedicationsTodayScreen()` |
| 2 | C21 | `monitor/C21MedicationsPage.jsx` | `C21MedicationsPage` |
| 3 | F27 | `family_mode/f27_payments_screen.dart` | `PaymentsScreen()` |
| 3 | F28 | `family_mode/f28_payment_detail_screen.dart` | `PaymentDetailScreen(paymentId)` |
| 3 | F29 | `family_mode/f29_vouchers_screen.dart` | `VouchersScreen(packageId)` |
| 3 | C17 | `admin/C17PaymentsPage.jsx` | `C17PaymentsPage` |
| 3 | C18 | `admin/C18VouchersPage.jsx` | `C18VouchersPage` |
| 4 | F30 | `family_mode/f30_support_tickets_screen.dart` | `SupportTicketsScreen()` |
| 4 | F31 | `family_mode/f31_support_form_screen.dart` | `SupportFormScreen()` |
| 4 | F32 | `family_mode/f32_support_ticket_screen.dart` | `SupportTicketScreen(ticketId)` |
| 4 | C20 | `monitor/C20SupportPage.jsx` | `C20SupportPage` |
| 5 | F33 | `family_mode/f33_review_screen.dart` | `ReviewScreen(incidentId)` |
| 5 | R05 | `responder_mode/r05_my_reviews_screen.dart` | `MyReviewsScreen()` |
| 5 | C19 | `admin/C19ReviewsPage.jsx` | `C19ReviewsPage` |

| Phần | Service | Controller, route | Test | Nhánh | Tài liệu luồng |
|---|---|---|---|---|---|
| 1 | `passwordRequests.service.js`, `loginHistory.service.js`; cài đặt thông báo ở `notifications.service.js` | thêm vào `auth`, `me`, `admin` | `accountExtras.test.js` | `feature/account-extras` | `docs/LUONG-TAI-KHOAN-MO-RONG.md` |
| 2 | `medications.service.js`; job `jobs/medicationReminder.js` | `medications.*`; route theo người già, máy, NV theo dõi thêm vào `elders`, `device`, `monitor` | `medications.test.js` | `feature/medication-reminder` | `docs/LUONG-NHAC-UONG-THUOC.md` |
| 3 | giao dịch ở `billing.service.js` | thêm vào `billing`, `payments`, `admin` | `payments.test.js` | `feature/payments-history` | `docs/LUONG-GIAO-DICH.md` |
| 3 | `vouchers.service.js` (không `require` ngược `billing.service`) | `vouchers.*`, `admin` | `vouchers.test.js` | `feature/vouchers` | `docs/LUONG-MA-GIAM-GIA.md` |
| 4 | `supportTickets.service.js` | `supportTickets.*` | `supportTickets.test.js` | `feature/support-tickets` | `docs/LUONG-YEU-CAU-HO-TRO.md` |
| 5 | `reviews.service.js` | `reviews.controller.js`; route thêm vào `incidents`, `responder`, `admin` | `reviews.test.js` | `feature/reviews` | `docs/LUONG-DANH-GIA.md` |

## 8. Thứ tự gộp vào `dev`

Các chức năng không chờ nhau, xong cái nào gộp cái đó. Nếu xong cùng lúc: nhắc thuốc → yêu cầu hỗ trợ → tài khoản → giao dịch → mã giảm giá → đánh giá. Mỗi lần chỉ **một** nhánh gộp; người gộp sau kéo `dev` mới về nhánh mình, chạy lại đủ mục "Kiểm trước khi báo xong" rồi mới gộp.

`feature/vouchers` tách từ `dev` **sau khi** `feature/payments-history` đã gộp, vì cùng sửa `billing.service.js`.

Không ai sửa `docs/ba/*`, `docs/sa/*`, RDS trong nhánh của mình. Chủ dự án cập nhật một lần sau khi gộp xong.
