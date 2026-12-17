# Luồng đăng ký / đăng nhập — đọc code theo từng bước

> Phạm vi: FR-01 đăng ký · FR-02 đăng nhập / đăng xuất · FR-04 đổi mật khẩu · FR-05 hồ sơ.
> Màn hình theo FSD: app **E01, F01, F02, F03, F04, R01** · CMS **C01, C03**.
>
> **Cập nhật 2026-12-17 theo code:** TOTP của Admin (FR-03, màn C02) **đã bỏ ngày 2026-12-09** — Admin đăng nhập bằng SĐT + mật khẩu
> như nhân viên khác. Mật khẩu tạm **không còn chặn API** (2026-12-15): app (F03) và CMS (C03) chỉ nhắc nên đổi.

## 1. Tìm file ở đâu

Tên file mở đầu bằng **mã màn hình trong FSD**, nên biết mã màn là tìm ra file.

| Lớp | Thư mục | File chính |
|-----|---------|-----------|
| App Android (Flutter) | `apps/mobile/lib/` | `main.dart` (chọn màn mở đầu) · `shared/f01_login_screen.dart` · `shared/f02_register_screen.dart` · `shared/f03_account_screen.dart` · `shared/open_home.dart` (vào trang chủ theo vai trò) · `elder_mode/e01_pair_screen.dart` · `family_mode/f04_family_home.dart` · `responder_mode/r01_responder_home.dart` |
| App — gọi API | `apps/mobile/lib/shared/` | `api_client.dart` (hàm `callApi`) · `session.dart` (lưu token) |
| Web CMS (React) | `cms/src/` | `App.jsx` (bản đồ trang + menu) · `pages/auth/C01LoginPage.jsx` · `pages/auth/C03AccountPage.jsx` |
| CMS — gọi API | `cms/src/` | `api.js` (hàm `callApi`, lưu phiên) |
| Backend — đường dẫn API | `backend/src/routes/` | `auth.routes.js` (#1, #2, #5) · `me.routes.js` (#6–#9) |
| Backend — chống spam, lỗi | `backend/src/` | `app.js` (rate limit · hàm xử lý lỗi duy nhất) |
| Backend — nghiệp vụ | `backend/src/services/` | `auth.service.js` (mỗi API một hàm; `checkLogin()` kiểm token; đầu mỗi hàm kiểm dữ liệu) |
| Backend — luật kiểm dữ liệu | `backend/src/utils/` | `validators.js` (V-PHONE, V-PASS, V-NAME, V-DOB…) |
| Backend — dữ liệu | `backend/src/models/` | `User.model.js` · `Profile.model.js` |

**Một request luôn đi theo một đường:**
màn hình → `callApi()` → `app.js` (chống spam) → `routes/*.routes.js` → `controllers/auth.controller.js` →
`services/auth.service.js` (kiểm token, kiểm dữ liệu, nghiệp vụ) → `models/` (MongoDB). Sai ở bất cứ bước nào → service `throw new AppError(...)` → hàm xử lý lỗi trong `app.js` trả
`{ error: { code, message, details } }` → màn hình hiện `message`.

## 2. Đăng ký (FR-01) — app

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `f02_register_screen.dart` → `register()` | Kiểm "nhập lại mật khẩu" ngay trên app |
| 2 | `api_client.dart` → `callApi('POST', '/auth/register')` | Gửi họ tên, ngày sinh, SĐT, mật khẩu, `acceptTerms` |
| 3 | `app.js` → `auth.routes.js` → `POST /register` | Chống spam 5 lần / giờ / IP → `controller.register` |
| 4 | `auth.service.js` → `register()` | Đầu hàm: `check.throwIfInvalid({...})` kiểm từng ô (V-NAME, V-DOB, V-PHONE, V-PASS) → sai: `VALIDATION_ERROR`. SĐT đã có → `AUTH_PHONE_EXISTS`. Băm mật khẩu (argon2) → tạo `users` + `profiles` trong 1 transaction → ký token |
| 5 | `f02_register_screen.dart` | `session.save(token)` → `openHome()` → F04 (danh sách NCT trống) |

## 3. Đăng nhập (FR-02)

**App** (`f01_login_screen.dart` → `login()`):

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `callApi('POST', '/auth/login', { phone, password, channel: 'APP' })` | |
| 2 | `auth.service.js` → `login()` | Tìm user theo SĐT → đang khóa tạm? → so mật khẩu (sai 5 lần → khóa 15 phút, `recordFailure()`) → bị khóa? → đúng kênh? (Admin / NV theo dõi trên app → `FORBIDDEN`) → ký token |
| 3 | `session.save()` → `open_home.dart` → `openHome()` | `FAMILY` → F04 · `RESPONDER` → R01 (mật khẩu tạm không chặn — F03 nhắc đổi) |

**CMS** (`C01LoginPage.jsx` → `login()`): như trên với `channel: 'CMS'`.
- **NV theo dõi**: nhận token → `saveSession()` → `/monitor` (C04).
- **Admin**: nhận token như NV theo dõi → `/admin/users` (C09). Không còn bước TOTP.
- Tài khoản đang dùng **mật khẩu tạm** (`me.mustChangePassword = true`): CMS vào trang bình thường, C03 có lời nhắc "nên đổi
  (không bắt buộc)"; app (`open_home.dart`) cũng vào trang chủ như thường, F03 có lời nhắc tương tự và form đổi mật khẩu mở sẵn.

**Mở lại app** (`main.dart` → `start()`): có token trên máy → `GET /me` → còn hiệu lực thì vào trang chủ theo vai trò,
hết hiệu lực thì xóa token → E01.

## 4. ~~Xác thực TOTP của Admin (FR-03)~~ — đã bỏ

Code bỏ ngày 2026-12-09 (commit `f69722c`): không còn `C02TotpPage.jsx`, `/auth/totp/setup`, `/auth/totp/verify`,
`users.totpSecret`, script `reset-totp`. Admin đăng nhập như mục 3.

## 5. Tài khoản: hồ sơ, đổi mật khẩu, đăng xuất (FR-05, FR-04, FR-02)

App `f03_account_screen.dart`, CMS `C03AccountPage.jsx` — cùng các hàm:

| Hàm trên màn | API | Hàm backend | Ghi chú |
|--------------|-----|-------------|---------|
| `loadMe()` / `useEffect` | `GET /me` | `getMe()` | |
| `saveProfile()` | `PUT /me/profile` | `updateProfile()` | SĐT, vai trò chỉ xem |
| `changePassword()` | `PUT /me/password` | `changePassword()` | Sai mật khẩu hiện tại → `AUTH_WRONG_PASSWORD`. Thành công: `mustChangePassword = false`, `tokenVersion + 1` (mọi phiên khác hết hiệu lực), trả **token mới** → màn lưu lại token mới |
| `logout()` | `POST /auth/logout` | `logout()` | `tokenVersion + 1` → mọi token cũ hết hiệu lực. App về E01, CMS về C01 |

**Vì sao đổi mật khẩu / đăng xuất làm token cũ hết hiệu lực?** Token mang số `tv` (tokenVersion).
`auth.service.js` → `checkLogin()` so `tv` trong token với `users.tokenVersion`; khác nhau → `AUTH_TOKEN_INVALID`.

## 6. Chạy thử

```bash
# 1. Backend (cổng 3000) — cần backend/.env (xem backend/README.md)
cd backend && npm run dev
# 2. CMS (http://localhost:5173, tự chuyển /api sang cổng 3000)
cd cms && npm install && npm run dev
# 3. App: mở emulator Android rồi
cd apps/mobile && flutter run
```

Thử API không cần app / CMS: mở **Swagger** http://localhost:3000/api/docs (cách dùng: `backend/README.md`).

Tài khoản mẫu (`npm run seed` trong `backend/`), mật khẩu `Demo12345`:
`0900000001` Admin (CMS) · `0900000002` NV theo dõi (CMS) · `0900000003` NV hiện trường (app) · `0900000004` người thân mẫu
(app, có NCT demo kèm dữ liệu sức khỏe). Người thân khác tự đăng ký trên app.

## 7. Đã thử (07/12/2026, backend nối MongoDB Atlas)

| # | Trường hợp | Kết quả |
|---|-----------|---------|
| 1 | App: đăng ký, "nhập lại mật khẩu" không khớp | Lỗi dưới ô, không gửi API |
| 2 | App: đăng ký hợp lệ | Vào F04 "Chưa có người cao tuổi nào", toast "Đăng ký thành công" |
| 3 | App: tắt hẳn app rồi mở lại | Vào thẳng F04 (giữ phiên) |
| 4 | App: đổi mật khẩu, sai mật khẩu hiện tại → rồi đúng | "Mật khẩu hiện tại không đúng" dưới ô → "Đã đổi mật khẩu" |
| 5 | App: đăng xuất | Hỏi xác nhận → E01 |
| 6 | App: đăng nhập bằng mật khẩu cũ → mật khẩu mới | "Số điện thoại hoặc mật khẩu không đúng" → F04 |
| 7 | App: tài khoản NV theo dõi | Hộp thoại "Tài khoản này dùng trên Web CMS" |
| 8 | App: tài khoản NV hiện trường | R01 |
| 9 | App: đăng ký trùng SĐT | "Số điện thoại đã được đăng ký" dưới ô SĐT + nút Đăng nhập, ô mật khẩu bị xóa |
| 10 | CMS: NV theo dõi sai mật khẩu → đúng | Dòng lỗi đỏ → C04 |
| 11 | CMS: sửa họ tên có số → hợp lệ | Lỗi dưới ô "Họ tên" → "Đã lưu hồ sơ" |
| 12 | CMS: đăng xuất | Về C01, xóa token |
| 13 | ~~CMS: Admin lần đầu → mã sai → mã đúng~~ (TOTP đã bỏ 2026-12-09) | ~~C02 hiện QR + secret → C09~~ — nay Admin đăng nhập thẳng vào C09 |
| 14 | CMS: tài khoản người thân | "Tài khoản này dùng trên ứng dụng di động" |

Mật khẩu tạm (QT-13) và khóa tạm sau 5 lần sai có test Jest ở backend (`tests/auth.test.js`, `tests/admin.test.js`).

## 8. Đã làm thêm sau bản đầu

- Push token (`PUT /me/push-token`, #9) và push FCM — app gửi token sau khi đăng nhập (cần build kèm `firebase.json`).
- E01 quét QR gắn máy NCT, F04 danh sách NCT, R01 nhiệm vụ — đã làm (FSD v2.4).
- Còn lại: font Be Vietnam Pro, nội dung Điều khoản chính thức.
