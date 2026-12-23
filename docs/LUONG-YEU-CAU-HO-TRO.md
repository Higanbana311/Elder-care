# Luồng yêu cầu hỗ trợ — bấm nút nào, code chạy ở đâu

> Phần 4. Màn hình: app người thân **F30** (danh sách), **F31** (tạo), **F32** (trao đổi) · CMS nhân viên theo dõi **C20**.
> API #102–#107. Collection `support_tickets`, thêm `notifications` khi báo cho người thân.
>
> Cách ghi: `tên-file:số-dòng tênHàm()`. Số dòng đúng lúc viết tài liệu; code đổi thì tìm theo tên hàm.

## 1. Tìm file ở đâu

| Lớp | Thư mục | File |
|-----|---------|------|
| App | `apps/mobile/lib/family_mode/` | `f30_support_tickets_screen.dart` · `f31_support_form_screen.dart` · `f32_support_ticket_screen.dart` |
| App, chỗ mở màn | `apps/mobile/lib/shared/` | `f03_account_screen.dart` (mục "Tiện ích") · `f20_notifications_screen.dart` · `push.dart` |
| CMS | `cms/src/` | `pages/monitor/C20SupportPage.jsx` · `App.jsx` (đường dẫn, menu, số đếm) · `labels.js` · `socket.js` |
| Backend, đường dẫn | `backend/src/routes/` | `supportTickets.routes.js`, gắn vào `/api/v1/support-tickets` ở `app.js:62` |
| Backend, nhận yêu cầu | `backend/src/controllers/` | `supportTickets.controller.js`: kiểm đăng nhập, gọi service, trả `{ data }` |
| Backend, nghiệp vụ | `backend/src/services/` | `supportTickets.service.js` · `notifications.service.js` |
| Backend, dữ liệu | `backend/src/models/` | `SupportTicket.model.js` |
| Backend, báo CMS | `backend/src/socket/` | `index.js` |

**Một lần bấm nút luôn đi theo một đường:**
màn hình → `callApi()` → `app.js` → route → controller (`checkLogin()` kiểm token) → service (kiểm quyền, kiểm dữ liệu, ghi) →
model (MongoDB) → trả `{ data }` → màn hình vẽ lại. Sai ở đâu thì service `throw new AppError('MÃ_LỖI')`, hàm xử lý lỗi cuối
`app.js` trả `{ error: { code, message, details } }`.

## 2. Dữ liệu và trạng thái

Một yêu cầu là **một document** trong `support_tickets`. Tin nhắn nằm luôn trong mảng `messages`, không có collection tin nhắn riêng.

```
           NV theo dõi bấm "Nhận xử lý"          một trong hai bên bấm "Đóng"
   NEW  ─────────────────────────────►  IN_PROGRESS  ─────────────────────►  CLOSED
    └───────────────── người thân tự đóng khi chưa ai nhận ──────────────────►┘
```

| Trường | Ghi lúc nào |
|--------|-------------|
| `familyId`, `elderId`, `category`, `title` | Lúc tạo, sau đó không đổi |
| `status` | `NEW` lúc tạo → `IN_PROGRESS` lúc nhận → `CLOSED` lúc đóng |
| `handledBy` | Lúc nhân viên nhận. Trống = chưa ai nhận |
| `messages` `[{ senderId, senderRole, content, at }]` | Tin đầu là nội dung lúc tạo, mỗi lần nhắn thêm một phần tử |
| `lastMessageAt` | Lúc tạo và mỗi lần nhắn, dùng để xếp danh sách |
| `closedAt`, `closedBy` | Lúc đóng |

**Ai được làm gì**

| | Người thân chủ yêu cầu | NV theo dõi, chưa ai nhận | NV đã nhận | Người khác |
|---|---|---|---|---|
| Xem | Có | Có | Có | `FORBIDDEN` |
| Nhắn, đóng | Có | `FORBIDDEN` (phải nhận trước) | Có | `FORBIDDEN` |
| Nhận xử lý | `FORBIDDEN` | Có | Bấm lại không lỗi | NV khác: `TICKET_TAKEN` |

Quyền xem ở `supportTickets.service.js:82 findForView()`, quyền nhắn và đóng ở `supportTickets.service.js:90 findForReply()`.

## 3. App người thân

### 3.1. Mở F30 — xem danh sách (#103)

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `f03_account_screen.dart:249` | Tài khoản → "Tiện ích" → "Yêu cầu hỗ trợ". Mục này chỉ hiện khi `me['role'] == 'FAMILY'` |
| 2 | `f30_support_tickets_screen.dart:57 load()` | `callApi('GET', '/support-tickets?size=50')` |
| 3 | `supportTickets.routes.js:16` → `supportTickets.controller.js:10 list()` | Kiểm token |
| 4 | `supportTickets.service.js:129 list()` | Lọc `familyId` = mình, xếp `lastMessageAt` mới nhất trước |
| 5 | Đọc `support_tickets`, `profiles` (họ tên), `elders` (tên người cao tuổi) | Không ghi gì |
| 6 | `f30_support_tickets_screen.dart:100 buildBody()` | Vẽ thẻ; trống thì hiện "Chưa có yêu cầu nào" |

- **Lỗi:** mất mạng → "Không có kết nối mạng. Vui lòng thử lại." và nút "Thử lại".
- **Tải lại khi:** quay về từ F32, kéo xuống, có push.

### 3.2. Nút "Tạo yêu cầu" (F30) và "Gửi yêu cầu" (F31) (#102)

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `f30_support_tickets_screen.dart:74 createTicket()` | Mở F31 và chờ F31 trả về id |
| 2 | `f31_support_form_screen.dart:51 load()` | `GET /elders` để có danh sách người cao tuổi của mình |
| 3 | `f31_support_form_screen.dart:61 send()` | `callApi('POST', '/support-tickets', { elderId, category, title, content })`, khóa nút trong lúc gửi |
| 4 | `supportTickets.routes.js:8` → `supportTickets.controller.js:5 create()` | Kiểm token, trả mã 201 |
| 5 | `supportTickets.service.js:105 create()` | Phải là `FAMILY` → kiểm từng ô → `canAccessElder()` nếu có chọn người cao tuổi |
| 6 | **Ghi** `support_tickets` | Document mới: `familyId, elderId, category, title, status = NEW, messages` (1 tin), `lastMessageAt` |
| 7 | `index.js:83 emitTicketUpdated()` | Gửi `ticket.updated` tới mọi NV theo dõi đang mở CMS |
| 8 | F31 đóng, trả id → `f30_support_tickets_screen.dart:80 openTicket()` | Hiện "Đã gửi yêu cầu", mở F32 |

**Đường lỗi**

| Tình huống | Mã lỗi | Màn hình hiện |
|---|---|---|
| Chưa chọn loại, tiêu đề ngoài 5–100 ký tự, nội dung trống hoặc quá 1000 ký tự | `VALIDATION_ERROR` 400 | Chữ đỏ dưới đúng ô (`e.fieldError(...)`), nội dung đã gõ còn nguyên |
| Gửi `elderId` của người khác (gọi thẳng API, app không cho chọn) | `FORBIDDEN` 403 | Thông báo nhỏ. Không lưu gì |

### 3.3. Mở F32 — xem trao đổi (#104)

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | Chạm thẻ ở F30, hoặc chạm thông báo (mục 5) | Mở F32 với `ticketId` |
| 2 | `f32_support_ticket_screen.dart:53 load()` | `callApi('GET', '/support-tickets/:id')` |
| 3 | `supportTickets.routes.js:19` → `supportTickets.controller.js:15 get()` → `supportTickets.service.js:155 get()` | Kiểm quyền bằng `findForView()` |
| 4 | Đọc `support_tickets`, `users` (số điện thoại), `profiles`, `elders` | Không ghi gì |
| 5 | `f32_support_ticket_screen.dart:67 showTicket()` | Vẽ tin nhắn, cuộn xuống tin cuối. Đã đóng thì không có ô nhập |

- **Lỗi:** yêu cầu của người khác → `FORBIDDEN`, id không có → `NOT_FOUND`: hiện câu lỗi và nút "Về trang chủ".
- Đây không phải chat tức thời: F32 tải lại khi có push, kéo xuống, hoặc vừa gửi tin.

### 3.4. Nút gửi tin (F32) (#105)

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `f32_support_ticket_screen.dart:79 sendMessage()` | `callApi('POST', '/support-tickets/:id/messages', { content })` |
| 2 | `supportTickets.routes.js:22` → `supportTickets.controller.js:20 addMessage()` | Kiểm token |
| 3 | `supportTickets.service.js:160 addMessage()` | `findForReply()` kiểm quyền → kiểm nội dung 1–1000 ký tự |
| 4 | **Ghi** `support_tickets` | `$push` một tin vào `messages`, `$set lastMessageAt`. Chỉ ghi khi `status` khác `CLOSED` |
| 5 | `supportTickets.service.js:97 tellOtherSide()` | Người thân nhắn → gửi `ticket.updated` cho CMS |
| 6 | `showTicket()` | API trả luôn yêu cầu mới nhất → vẽ lại, xóa trắng ô nhập |

**Đường lỗi:** nội dung trống → `VALIDATION_ERROR`, chữ đỏ dưới ô nhập · trung tâm vừa đóng → `TICKET_CLOSED`, hiện "Yêu cầu đã
đóng" rồi tải lại, ô nhập biến mất.

### 3.5. Nút "Đóng" (F32) (#107)

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `f32_support_ticket_screen.dart:99 closeTicket()` | Hỏi lại. Chọn "Hủy" thì dừng, không gọi API |
| 2 | `callApi('POST', '/support-tickets/:id/close')` → `supportTickets.routes.js:33` → `supportTickets.controller.js:30 close()` | Kiểm token |
| 3 | `supportTickets.service.js:203 close()` | `findForReply()` kiểm quyền |
| 4 | **Ghi** `support_tickets` | `status = CLOSED`, `closedAt`, `closedBy`. Chỉ ghi khi chưa đóng |
| 5 | `tellOtherSide()` | Người thân tự đóng → chỉ báo CMS, **không** tạo thông báo |
| 6 | `f32_support_ticket_screen.dart:233 closedNote()` | Ô nhập được thay bằng "Yêu cầu đã đóng. Muốn hỏi tiếp, bạn tạo yêu cầu mới." |

**Đường lỗi:** đã đóng từ trước → `TICKET_CLOSED`, hiện câu lỗi rồi tải lại.

## 4. CMS — trang C20 của nhân viên theo dõi

### 4.1. Mở trang, lọc trạng thái, chuyển trang (#103)

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | Menu "Yêu cầu hỗ trợ" → `App.jsx:42` | Mở `/support` |
| 2 | `C20SupportPage.jsx:40 loadList()` | `GET /support-tickets?page=&size=20&status=`. Đổi bộ lọc hoặc trang thì chạy lại |
| 3 | `supportTickets.service.js:129 list()` | Với `MONITOR`: `handledBy` trống **hoặc** là mình. Xếp đang xử lý → mới → đã đóng (`STATUS_PRIORITY`), cùng trạng thái thì tin mới nhất trước |
| 4 | Bảng | Đọc `support_tickets`, `profiles`, `elders`. Không ghi gì. Nền dòng theo `ROW_COLORS`: đang xử lý xanh nhạt, mới đỏ nhạt, đã đóng không tô |

Số đỏ trên menu: `App.jsx:90` gọi `/support-tickets?status=NEW&size=1` rồi lấy `total`.

### 4.2. Chạm một dòng (#104)

`C20SupportPage.jsx:80 openTicket()` → `C20SupportPage.jsx:51 loadTicket()` → `supportTickets.service.js:155 get()` → Drawer hiện
thông tin (`C20SupportPage.jsx:160 content()`) và nút theo trạng thái (`C20SupportPage.jsx:190 footer()`).
**Lỗi:** người khác vừa nhận → `FORBIDDEN` → báo "Yêu cầu đã có nhân viên khác nhận", đóng Drawer.

### 4.3. Nút "Nhận xử lý" (#106)

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `C20SupportPage.jsx:87 act()` | `callApi('POST', '/support-tickets/:id/accept')`, khóa nút |
| 2 | `supportTickets.routes.js:30` → `supportTickets.controller.js:25 accept()` | Kiểm token |
| 3 | `supportTickets.service.js:180 accept()` | Phải là `MONITOR` |
| 4 | **Ghi** `support_tickets` | `status = IN_PROGRESS`, `handledBy = mình`. Chỉ ghi khi `status` còn là `NEW` |
| 5 | `index.js:83 emitTicketUpdated()` với `justAccepted = true` | Gửi mọi NV theo dõi, để yêu cầu biến mất khỏi danh sách của người khác |
| 6 | Drawer | Nút "Nhận xử lý" đổi thành ô trả lời và nút "Đóng yêu cầu" |

**Hai người bấm cùng lúc:** cả hai cùng chạy `findOneAndUpdate({ _id, status: 'NEW' }, …)`. MongoDB làm lần lượt từng lệnh trên một
document: lệnh đầu đổi `status`, lệnh sau không còn thấy `NEW` nên trả về rỗng. Service đọc lại, thấy `handledBy` là người khác →
`TICKET_TAKEN` → màn hình báo "Yêu cầu đã có nhân viên khác nhận" và đóng Drawer.

**Đường lỗi khác:** người thân vừa tự đóng → `TICKET_CLOSED`, báo "Yêu cầu đã đóng" rồi tải lại Drawer.

### 4.4. Nút "Gửi trả lời" (#105)

Cùng API và hàm `addMessage()` như mục 3.4. Khác hai chỗ:

| | Người thân nhắn | Nhân viên trả lời |
|---|---|---|
| Điều kiện | Chủ yêu cầu, chưa đóng | Đã nhận yêu cầu, chưa đóng. Chưa nhận → `FORBIDDEN` |
| `tellOtherSide()` làm gì | Socket `ticket.updated` cho CMS | **Ghi** `notifications` loại `SUPPORT_REPLIED`, rồi push tới máy người thân |

Màn hình: `C20SupportPage.jsx:87 act()` vẽ lại Drawer, xóa ô trả lời, hiện "Đã gửi trả lời". Ô trống thì nút bị khóa.

### 4.5. Nút "Đóng yêu cầu" (#107)

`C20SupportPage.jsx:102 confirmClose()` hỏi lại → `act('close')` → `supportTickets.service.js:203 close()`.
**Ghi** `support_tickets`: `status, closedAt, closedBy`; **ghi** `notifications` loại `SUPPORT_CLOSED` và push cho người thân.
Drawer chỉ còn "Đã đóng lúc …". **Lỗi:** người thân đóng trước → `TICKET_CLOSED`, báo lỗi rồi tải lại Drawer.

## 5. Hai cách báo cho bên còn lại

### 5.1. Nhân viên làm → người thân nhận thông báo

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `notifications.service.js:72 notify()` | **Ghi** `notifications`: `userId, type, refId = id yêu cầu, title, content`. Rồi gửi push tới các máy trong `users.fcmTokens` |
| 2 | F30, F32 đang mở | `RefreshOnPush` tự gọi `load()` |
| 3 | Chạm push, hoặc chạm dòng ở F20 (`f20_notifications_screen.dart:53 open()`) | `push.dart:141 openFromPush()` → `push.dart:165` mở F32 với đúng `ticketId` |

Gửi push lỗi chỉ ghi log, không làm hỏng việc trả lời. App build không kèm khóa Firebase thì không có push, nhưng thông báo vẫn có ở F20.

### 5.2. Người thân làm → CMS tự tải lại

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `index.js:83 emitTicketUpdated()` | Gửi `ticket.updated { ticketId }`: đã có người nhận → chỉ người đó; chưa ai nhận → mọi NV theo dõi |
| 2 | `C20SupportPage.jsx:76` | Tải lại bảng, và tải lại Drawer nếu đúng yêu cầu đang mở |
| 3 | `App.jsx:147` | Đếm lại số đỏ trên menu |

Socket chỉ mang `ticketId`, không mang nội dung. CMS gọi lại API để lấy dữ liệu, nên quyền xem vẫn được kiểm như bình thường.

## 6. Câu hỏi hay gặp

- **Vì sao để tin nhắn trong mảng, không tách collection?** Lúc nào cũng đọc cả yêu cầu cùng tin nhắn, chỉ có chữ và mỗi yêu cầu ít
  tin. Một lần đọc là đủ, thêm tin chỉ cần `$push`.
- **Vì sao không đọc `status` ra kiểm rồi mới ghi?** Giữa lúc đọc và lúc ghi, người khác có thể đã đổi. Đặt điều kiện ngay trong
  `findOneAndUpdate` thì MongoDB kiểm và ghi trong một lần.
- **Vì sao nhân viên chưa nhận vẫn xem được?** Phải đọc nội dung mới biết có nên nhận hay không.
- **Người thân đóng khi chưa ai nhận thì ai thấy?** `handledBy` vẫn trống nên mọi NV theo dõi thấy ở bộ lọc "Đã đóng".
- **Admin có xem được không?** Không, `list()` và `findForView()` chỉ cho `FAMILY` và `MONITOR`.

## 7. Chạy thử

Chạy backend, CMS, app như mục 6 của [LUONG-DANG-KY-DANG-NHAP.md](LUONG-DANG-KY-DANG-NHAP.md). Tài khoản, mật khẩu `Demo12345`:
`0900000004` người thân (app) · `0900000002` và `0900000005` nhân viên theo dõi (CMS).

Test tự động: `backend/tests/supportTickets.test.js` (API, quyền, thông báo, socket) ·
`apps/mobile/test/support_tickets_test.dart` (F30, F31, F32 với máy chủ giả).

## 8. Đã thử

**CMS C20, 23/12/2026** — backend và socket thật, MongoDB tạm. Người thân và nhân viên thứ hai được giả bằng cách gọi thẳng API.

| # | Trường hợp | Kết quả |
|---|-----------|---------|
| 1 | Người thân tạo 2 yêu cầu khi C20 đang mở | Bảng tự hiện 2 dòng, menu hiện số 2 |
| 2 | Bấm "Nhận xử lý" | "Đang xử lý", menu còn 1 |
| 3 | Người thân nhắn thêm khi Drawer đang mở | Tin mới tự hiện |
| 4 | Trả lời rồi đóng | Có đủ thông báo `SUPPORT_REPLIED`, `SUPPORT_CLOSED`; ô trả lời biến mất |
| 5 | `0900000005` xem và cố nhận yêu cầu đã có người nhận | Không thấy trong danh sách; `TICKET_TAKEN` |
| 6 | `0900000005` nhận yêu cầu đang mở trên màn của `0900000002` | Drawer đóng, báo "Yêu cầu đã có nhân viên khác nhận" |

**App và CMS cùng chạy, 23/12/2026** — app trên máy ảo Pixel 7, backend thật, database `eldercare_p4`.

| # | Trường hợp | Kết quả |
|---|-----------|---------|
| 1 | `0900000004` tạo yêu cầu ở F31 khi `0900000002` đang mở C20 | CMS không tải lại trang mà bảng có dòng mới, menu từ 1 lên 2 |
| 2 | Để trống F31 rồi bấm "Gửi yêu cầu" | Báo lỗi dưới Loại, Tiêu đề, Nội dung |
| 3 | `0900000002` nhận rồi trả lời | F20 có "Trung tâm vừa trả lời yêu cầu của bạn.", chạm vào mở đúng F32, có câu trả lời |
| 4 | Đăng nhập CMS bằng `0900000005` | Chỉ thấy yêu cầu chưa ai nhận |
| 5 | `0900000002` đóng yêu cầu | F20 có "Yêu cầu hỗ trợ đã được đóng."; F32 hết ô nhập và nút Đóng |
| 6 | Lọc C20 theo "Mới", rồi "Đã đóng" | Mỗi lần chỉ hiện đúng yêu cầu có trạng thái đó |
| 7 | C20 có đủ ba trạng thái | Đang xử lý (nền xanh) → mới (nền đỏ) → đã đóng (nền trắng) |

**Push không gửi được trong lần thử này:** máy thiếu `backend/secrets/firebase-service-account.json`. Thông báo vẫn lưu ở F20, nhưng màn đang mở không tự cập nhật, phải kéo xuống để tải lại hoặc mở lại.

**Chưa thử:** push Firebase thật (kể cả chạm push để mở F32) · phân trang C20 khi có hơn một trang.
