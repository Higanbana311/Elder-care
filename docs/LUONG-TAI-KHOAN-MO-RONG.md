# Luồng tài khoản mở rộng — đọc code theo từng bước

> Phạm vi: **Phần 1** của 21 màn mới (`docs/prompts/QUY-UOC-CHUNG.md`) — quên mật khẩu, lịch sử đăng nhập, cài đặt thông báo.
> Màn hình: app **F21, F22, F23** (nối từ F01, F03) · CMS **C16**. API **#108–#114**.
> Số dòng ghi theo code trên nhánh `feature/account-extras` (2026-12-24). Sửa code thì số dòng có thể lệch vài dòng.

## 1. Tìm file ở đâu

| Lớp | File |
|-----|------|
| App — màn mới | `apps/mobile/lib/shared/f21_forgot_password_screen.dart` · `f22_notification_settings_screen.dart` · `f23_login_history_screen.dart` |
| App — màn cũ có chỗ mở | `shared/f01_login_screen.dart` (nút "Quên mật khẩu") · `shared/f03_account_screen.dart` (mục "Tiện ích") |
| CMS | `cms/src/pages/admin/C16PasswordRequestsPage.jsx` · `App.jsx` (route, menu, số đếm) · `labels.js` (`PASSWORD_REQUEST_LABELS`) |
| Backend — route | `routes/auth.routes.js` (#108) · `routes/admin.routes.js` (#109–#111) · `routes/me.routes.js` (#112–#114) |
| Backend — controller | `controllers/auth.controller.js` (#108, #112–#114) · `controllers/admin.controller.js` (#109–#111, hàm `handle()`) |
| Backend — service | `services/passwordRequests.service.js` (#108–#111) · `services/loginHistory.service.js` (#114) · `services/notifications.service.js` (#112, #113, `notify()`) · `services/auth.service.js` (`login()` ghi lịch sử) |
| Backend — model | `models/PasswordRequest.model.js` (`password_reset_requests`) · `models/LoginHistory.model.js` (`login_histories`) · `models/User.model.js` (thêm `mutedNotifications`) |
| Backend — hằng, mã lỗi | `utils/enums.js` (`PASSWORD_REQUEST_STATUS`, `NOTIFICATION_GROUPS`) · `config/constants.js` (`LOGIN_HISTORY_DAYS`) · `utils/errors.js` (`REQUEST_ALREADY_HANDLED`) |
| Test | `backend/tests/accountExtras.test.js` |

**Một request luôn đi một đường:** màn hình → `callApi()` → `app.js` (chống spam) → `routes/` → `controllers/` → `services/`
(kiểm vai trò, kiểm dữ liệu, làm việc) → `models/` (MongoDB). Sai ở đâu → service `throw new AppError('MÃ')` → `app.js` trả
`{ error: { code, message, details } }` → màn hình hiện `message` (lỗi từng ô lấy từ `details`).

## 2. Quên mật khẩu (#108–#111)

**Vì sao không gửi mã OTP / email?** BRD D-05, D-46: không SMS, không OTP (không tốn phí viễn thông); tài khoản chỉ có số điện thoại,
không có email. Nên người dùng gửi yêu cầu, Admin **gọi lại xác minh** rồi cấp mật khẩu tạm.

Trạng thái một yêu cầu: `PENDING` (chờ) → `DONE` (đã cấp mật khẩu tạm) **hoặc** `REJECTED` (từ chối, có lý do).

### 2.1 F01 bấm "Quên mật khẩu"

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `f01_login_screen.dart:120` nút → `openForgotPassword()` (dòng 78) | Mở F21 (`ForgotPasswordScreen`). Không gọi API |

### 2.2 F21 bấm "Gửi yêu cầu" (#108)

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `f21_forgot_password_screen.dart:42` `send()` | Khóa nút, xóa lỗi cũ |
| 2 | dòng 49 `callApi('POST', '/auth/forgot-password', { phone })` | Không gửi token (chưa đăng nhập) |
| 3 | `app.js:39` | Chống spam: 5 lần / giờ / IP, quá → `RATE_LIMITED` |
| 4 | `auth.routes.js:28` `POST /forgot-password` | → `controller.forgotPassword` |
| 5 | `auth.controller.js:25` `forgotPassword()` | Không kiểm đăng nhập → gọi service → trả **204** |
| 6 | `passwordRequests.service.js:78` `create()` | Chuẩn hóa SĐT + kiểm V-PHONE → sai: `VALIDATION_ERROR` |
| 7 | dòng 83 | Không có tài khoản, hoặc tài khoản CMS (NV theo dõi, Admin) → `return` (vẫn 204) |
| 8 | dòng 84 | Đang có yêu cầu `PENDING` → `return` (vẫn 204, không tạo trùng) |
| 9 | dòng 87 `PasswordRequest.create()` | **Ghi** `password_reset_requests`: `userId`, `status: 'PENDING'`, `createdAt` |
| 10 | `f21…dart:113` `sentView()` | Hiện câu cố định **"Nếu số này có tài khoản, trung tâm sẽ gọi lại để xác minh"** + nút "Về đăng nhập" |

**Đường lỗi:**

| Tình huống | Chạy tới đâu | Màn hiện gì |
|-----------|-------------|-------------|
| SĐT sai định dạng (vd `123`) | service dòng 79–80 `throwIfInvalid` → `VALIDATION_ERROR` | F21 dòng 53: chữ đỏ dưới ô "Số điện thoại" |
| Gửi lần thứ 6 trong 1 giờ | `app.js:39` → `RATE_LIMITED` (không vào service) | Dòng đỏ dưới nút "Bạn thao tác quá nhanh…" |
| Số không có tài khoản | service dòng 83 `return` | **Giống hệt** số có tài khoản (không để lộ số nào có tài khoản) |
| Bấm 2 lần thật nhanh | Cả 2 qua dòng 84; lần 2 bị index ở `PasswordRequest.model.js:24` chặn (mã `11000`) → dòng 90 bỏ qua | Vẫn chỉ 1 yêu cầu chờ |
| Mất mạng | `callApi` → `NETWORK` | Dòng đỏ "Không có kết nối mạng…" |

Nút **"Gọi trung tâm"** (`f21…dart:63` `callCenter()`): mở trình gọi điện với số `supportPhone` (`theme.dart`), không gọi API.

### 2.3 C16 mở trang (#109)

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `App.jsx:78` menu "Cấp lại mật khẩu" → route `App.jsx:48` | Mở `C16PasswordRequestsPage` |
| 2 | `C16PasswordRequestsPage.jsx:36` `load()` | `callApi('GET', '/admin/password-requests?status=PENDING&page=1&size=20')` |
| 3 | `admin.routes.js:132` → `admin.controller.js:71` `handle()` | Kiểm đăng nhập → `passwordRequestsService.list()` |
| 4 | `passwordRequests.service.js:95` `list()` | Không phải Admin → `FORBIDDEN`. `status` sai → `VALIDATION_ERROR`. **Đọc** `password_reset_requests` (mới nhất trước) |
| 5 | dòng 49 `toItems()` | **Đọc** `users` (SĐT, vai trò, trạng thái) + `profiles` (họ tên người gửi, họ tên Admin đã xử lý) — 2 truy vấn cho cả trang |
| 6 | C16 | Bảng: Gửi lúc · Họ tên · SĐT · Vai trò · Tài khoản · Trạng thái · nút xử lý |

**Số đỏ trên menu:** `App.jsx:95` (`COUNTED`) gọi `GET /admin/password-requests?status=PENDING&size=1`, lấy `total`. Đếm lại khi đổi
trang, mỗi 30 giây, và khi C16 phát sự kiện `menu-count-refresh` (`C16…jsx:51` `afterHandled()`).

### 2.4 C16 bấm "Cấp mật khẩu tạm" (#110)

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `C16…jsx:57` `approve()` | Hộp hỏi lại "Chỉ cấp khi đã gọi điện xác minh…" → bấm "Cấp mật khẩu tạm" |
| 2 | `callApi('POST', '/admin/password-requests/:id/approve')` | |
| 3 | `admin.routes.js:134` → `admin.controller.js:72` | → `passwordRequestsService.approve()` |
| 4 | `passwordRequests.service.js:110` `approve()` | Không phải Admin → `FORBIDDEN` |
| 5 | dòng 62 `handle()` → dòng 64 `findOneAndUpdate({ _id, status: 'PENDING' })` | **Ghi** `password_reset_requests`: `status: 'DONE'`, `handledBy` (Admin), `handledAt` |
| 6 | `admin.service.js:87` `setTempPassword()` (dùng lại, không chép) | Tạo mật khẩu tạm 12 ký tự → **ghi** `users`: `passwordHash` (bản băm argon2), `mustChangePassword: true`, `failedLogins: 0`, `tokenVersion + 1` (mọi máy đang đăng nhập bị đăng xuất) |
| 7 | trả `{ tempPassword }` → `C16…jsx:66` `showTempPassword()` | Hộp hiện mật khẩu **1 lần** + nút sao chép. Admin đọc cho người dùng qua điện thoại |
| 8 | `afterHandled()` | Tải lại bảng + số đỏ menu |

**Mật khẩu tạm không lưu ở đâu cả:** `password_reset_requests` không có trường mật khẩu; `users` chỉ có bản băm.

### 2.5 C16 bấm "Từ chối" (#111)

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | C16 nút "Từ chối" | Mở hộp nhập lý do (tối đa 200 ký tự; trống thì nút khóa) |
| 2 | `C16…jsx:76` `reject()` → `callApi('POST', '/admin/password-requests/:id/reject', { reason })` | |
| 3 | `admin.routes.js:136` → `admin.controller.js:73` | → `passwordRequestsService.reject()` |
| 4 | `passwordRequests.service.js:119` `reject()` | Kiểm lý do 1–200 ký tự → sai: `VALIDATION_ERROR` |
| 5 | `handle()` dòng 64 | **Ghi** `password_reset_requests`: `status: 'REJECTED'`, `rejectReason`, `handledBy`, `handledAt` |
| 6 | C16 | "Đã từ chối yêu cầu" → tải lại. Người dùng được gửi yêu cầu mới (không còn `PENDING`) |

**Đường lỗi chung của #110, #111:**

| Tình huống | Chạy tới đâu | Màn hiện gì |
|-----------|-------------|-------------|
| Hai Admin bấm cùng lúc | Người thứ hai: `findOneAndUpdate` dòng 64 không tìm thấy bản `PENDING` → dòng 70 `REQUEST_ALREADY_HANDLED` (409, `errors.js:33`) | "Yêu cầu này đã được xử lý" → tải lại bảng |
| id không có / sai dạng | `handle()` dòng 63, 71 → `NOT_FOUND` | "Không tìm thấy dữ liệu" |
| NV theo dõi gọi API | `requireAdmin()` dòng 22 → `FORBIDDEN` | (CMS không có menu này cho NV theo dõi) |

## 3. Lịch sử đăng nhập (#114)

### 3.1 Ghi lịch sử — mỗi lần bấm "Đăng nhập" ở F01 hoặc C01

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | F01 / C01 `login()` → `callApi('POST', '/auth/login', { phone, password, channel })` | Như `LUONG-DANG-KY-DANG-NHAP.md` mục 3 |
| 2 | `auth.controller.js:14` | Truyền thêm `req.ip` (IP máy đăng nhập; `app.js` có `trust proxy` nên lấy đúng IP thật) |
| 3 | `auth.service.js:134` `login(body, ip)` | Dòng 143: số không có tài khoản → `AUTH_INVALID`, **không ghi** |
| 4 | dòng 145 `checkTempLock()` | Đang khóa tạm (sai 5 lần) → `AUTH_TEMP_LOCKED`, **không ghi** (chưa kiểm mật khẩu) |
| 5 | dòng 146 kiểm mật khẩu → dòng 150 `allowed` | `allowed` = đúng mật khẩu **và** tài khoản không bị khóa **và** đúng kênh |
| 6 | dòng 151 → `loginHistory.service.js:10` `record()` | **Ghi** `login_histories`: `userId`, `channel` (`APP` / `CMS`), `success: allowed`, `ip`, `createdAt`. Có `try/catch`: ghi lỗi chỉ in log, **vẫn đăng nhập tiếp** |
| 7 | dòng 153–166 | Như cũ: sai mật khẩu → `AUTH_INVALID`; bị khóa → `AUTH_LOCKED`; sai kênh → `FORBIDDEN`; đúng → trả token |

| Tình huống | Có ghi? | `success` |
|-----------|---------|-----------|
| Đúng mật khẩu, vào được | Có | `true` |
| Sai mật khẩu | Có | `false` |
| Đúng mật khẩu nhưng tài khoản bị Admin khóa | Có | `false` |
| Đúng mật khẩu nhưng sai kênh (người thân vào CMS) | Có | `false` |
| Số không có tài khoản | Không | — |
| Đang khóa tạm 15 phút | Không | — |

**Tự xóa sau 90 ngày:** `LoginHistory.model.js:22` index TTL trên `createdAt`, số ngày lấy từ `constants.js:68` `LOGIN_HISTORY_DAYS`.
MongoDB tự xóa dòng cũ, không cần job.

### 3.2 F03 bấm "Lịch sử đăng nhập" → F23

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `f03_account_screen.dart:257` | Mở `LoginHistoryScreen` (F23) |
| 2 | `f23_login_history_screen.dart:47` `load()` | `callApi('GET', '/me/login-history?page=1&size=20')` |
| 3 | `me.routes.js:36` → `auth.controller.js:55` `loginHistory()` | Kiểm đăng nhập (`checkLogin`) → `loginHistoryService.list()` |
| 4 | `loginHistory.service.js:19` `list()` | **Đọc** `login_histories` theo `userId` **của chính mình**, mới nhất trước → `{ items: [{ id, channel, success, ip, createdAt }], page, size, total }` |
| 5 | F23 dòng 121 `historyTile()` | Mỗi dòng: ✅ xanh "Đăng nhập thành công" / ❌ đỏ "Đăng nhập không thành công" · thời gian · "Ứng dụng" / "Web CMS" · IP |
| 6 | Nút "Xem thêm" → dòng 64 `loadMore()` | Gọi `page + 1`, nối vào cuối danh sách. Hết dòng thì nút ẩn |

**Đường lỗi:** mất mạng / lỗi tải → khung lỗi + "Thử lại" (`ErrorView`). Chưa có dòng nào → "Chưa có lịch sử đăng nhập".
Token hết hạn → `AUTH_TOKEN_INVALID` → app về F01. **Không xem được của người khác** vì service luôn lọc `userId: user._id`.

## 4. Cài đặt thông báo (#112, #113)

**Nhóm thông báo** (`enums.js:106` `NOTIFICATION_GROUPS`): mỗi nhóm có `label`, `role` (ai thấy) và `types` (các loại thông báo).
Người thân: **Thiết bị**, **Nhắc uống thuốc**, **Gói dịch vụ**, **Yêu cầu hỗ trợ**. NV hiện trường: **Đánh giá**.
Sự cố, SOS, nhiệm vụ cứu hộ **không nằm trong nhóm nào** → không tắt được.

### 4.1 F03 bấm "Cài đặt thông báo" → F22 (#112)

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `f03_account_screen.dart:251` (mục "Tiện ích", dòng 243) | Mở `NotificationSettingsScreen` (F22) |
| 2 | `f22_notification_settings_screen.dart:40` `load()` | `callApi('GET', '/me/notification-settings')` |
| 3 | `me.routes.js:39` → `auth.controller.js:61` | Kiểm đăng nhập → `notificationsService.getSettings()` |
| 4 | `notifications.service.js:154` `getSettings()` | Không phải người thân / NV hiện trường → `FORBIDDEN` |
| 5 | dòng 22 `settingsOf()` | Lấy nhóm có `role` = vai trò mình; `enabled` = nhóm **không** nằm trong `users.mutedNotifications` → `{ groups: [{ key, label, enabled }] }` |
| 6 | F22 | Mỗi nhóm một công tắc + thẻ "Sự cố, SOS, nhiệm vụ cứu hộ — luôn được báo, không tắt được" |

### 4.2 F22 gạt công tắc (#113)

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `f22…dart:55` `toggle(key, enabled)` | Tính danh sách các nhóm đang **tắt** sau khi gạt (vd `['DEVICE']`), khóa công tắc |
| 2 | `callApi('PUT', '/me/notification-settings', { muted })` | |
| 3 | `me.routes.js:41` → `auth.controller.js:67` | → `notificationsService.updateSettings()` |
| 4 | `notifications.service.js:161` `updateSettings()` | Kiểm vai trò → dòng 164: `muted` phải là mảng, chỉ chứa nhóm **của vai trò mình**, không trùng → sai: `VALIDATION_ERROR` |
| 5 | dòng 166 `user.save()` | **Ghi** `users.mutedNotifications` (`User.model.js:28`) |
| 6 | F22 | Hiện lại công tắc theo kết quả backend + toast "Đã tắt / Đã bật thông báo". Lỗi → toast, công tắc giữ như cũ |

### 4.3 Khi hệ thống gửi thông báo — `notify()`

Các service khác (vòng tay, camera, gói…) gọi `notify(userIds, type, refId)` **sau khi** đã lưu dữ liệu.

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `notifications.service.js:88` `notify()` | |
| 2 | dòng 93 `Notification.insertMany()` | **Luôn ghi** `notifications` cho mọi người nhận → vẫn thấy ở F20 dù đã tắt nhóm |
| 3 | dòng 96 `groupOf(type)` (hàm dòng 16) | Tìm nhóm chứa loại này. `DEVICE_OFFLINE` → `'DEVICE'`; `INCIDENT_NEW` → `null` |
| 4 | dòng 98 | Có nhóm → chỉ lấy người có `mutedNotifications` **không chứa** nhóm đó (`$ne`). Không có nhóm → lấy hết |
| 5 | `push.send()` | Gửi push tới máy của những người còn lại |

Ví dụ: người thân tắt "Thiết bị". Vòng tay mất kết nối → có bản ghi ở F20, **không** có push. Có sự cố → vẫn push và kêu như cũ.

## 5. Thử nhanh

Tài khoản mẫu (`npm run seed`, database `eldercare_p1`), mật khẩu `Demo12345`: `0900000001` Admin · `0900000004` người thân.

1. App F01 → "Quên mật khẩu" → nhập `0900000004` → câu "Nếu số này có tài khoản…".
2. CMS đăng nhập `0900000001` → menu "Cấp lại mật khẩu" có số **1** → "Cấp mật khẩu tạm" → đăng nhập app bằng mật khẩu đó.
3. Nhập một số không có tài khoản ở F21 → cùng câu đó; C16 không có yêu cầu mới.
4. Đăng nhập sai 1 lần rồi đúng 1 lần → F03 → "Lịch sử đăng nhập" thấy 2 dòng.
5. F03 → "Cài đặt thông báo" → tắt "Thiết bị" → thoát app mở lại vẫn thấy tắt.

Test tự động: `npm --prefix backend test -- accountExtras` (quên mật khẩu, lịch sử đăng nhập, cài đặt thông báo, `notify()`).

## 6. Đã thử (24/12/2026, backend + CMS chạy trên máy, database `eldercare_p1`)

Máy lúc thử **không có Android / emulator**, nên phần app được thử bằng cách gửi **đúng request mà màn app gửi** (cùng đường dẫn,
cùng body, `channel: 'APP'`) thẳng tới backend. Phần CMS bấm thật trên trình duyệt. **Chưa mở F21, F22, F23 trên điện thoại thật.**

| # | Trường hợp | Cách thử | Kết quả |
|---|-----------|----------|---------|
| 1a | Gửi quên mật khẩu số `0900000004` | API như F21 `send()` | 204 |
| 1b | CMS Admin `0900000001` | Bấm trên CMS | Menu "Cấp lại mật khẩu" có số **1**; C16 có 1 dòng "Người thân mẫu · 0900000004 · Người thân · Hoạt động · Chờ xử lý" |
| 1c | Bấm "Cấp mật khẩu tạm" | Bấm trên CMS | Hộp hỏi lại → hộp "Mật khẩu tạm" 12 ký tự + nút sao chép; bảng chờ trống, số đỏ trên menu mất; lọc "Đã cấp mật khẩu tạm" thấy "Quản trị viên · 24/12/2026 01:16" |
| 1d | Đăng nhập app bằng mật khẩu cũ → mật khẩu tạm | API như F01 `login()` | Cũ: 401 `AUTH_INVALID` · Tạm: 200, `FAMILY`, `mustChangePassword = true` |
| 2 | Gửi quên mật khẩu số không có tài khoản `0987654321` | API như F21 | 204 (giống hệt số có tài khoản); C16 "Không có yêu cầu nào đang chờ", menu không có số |
| 3 | Đăng nhập sai 1 lần rồi đúng 1 lần, xem lịch sử | API như F01 rồi F23 `load()` | `total: 2`, mới nhất trước: "thành công · APP" (01:17:34), "không thành công · APP" (01:17:33). IP `::1` vì gọi từ chính máy (localhost) |
| 4 | Tắt nhóm "Thiết bị", đọc lại | API như F22 `toggle()` rồi `load()` | Trước: 4 nhóm bật · sau khi lưu và đọc lại: "Thiết bị: TẮT", 3 nhóm còn lại bật |

Lỗi tìm được khi thử và đã sửa: bảng C16 trên màn hẹp bị cắt cột "Xử lý" → thêm cuộn ngang (`scroll={{ x: 'max-content' }}`).
Thử xong đã trả tài khoản `0900000004` về mật khẩu `Demo12345` và bật lại mọi nhóm thông báo.
