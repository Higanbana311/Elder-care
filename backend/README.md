# ElderCare — Backend

Express 5 + JavaScript (CommonJS) + MongoDB 8 (Mongoose 8). Thiết kế: `docs/sa/LLD.md` §2, API: `docs/sa/api-spec.md`.

## Chạy ở máy mình

Cần: **Node.js 24** và **Docker Desktop** (để chạy MongoDB).

1. Chạy MongoDB (chỉ làm lần đầu). MongoDB phải chạy kiểu *replica set* thì mới dùng được transaction:

   ```
   docker run -d --name eldercare-mongo -p 27017:27017 mongo:8.0 --replSet rs0
   docker exec eldercare-mongo mongosh --eval "rs.initiate()"
   ```

   Từ lần sau chỉ cần: `docker start eldercare-mongo`

2. Cài thư viện và tạo file cấu hình:

   ```
   cd backend
   npm install
   cp .env.example .env
   ```

   Mở `.env`, thay `JWT_SECRET` và `FIELD_ENC_KEY` bằng chuỗi ngẫu nhiên (lệnh tạo có ghi trong file).

   **Push FCM (không bắt buộc):** đặt tệp khóa dịch vụ Firebase vào `backend/secrets/firebase-service-account.json`
   (thư mục này không commit; xin chủ project hoặc tạo ở Firebase → Project settings → Service accounts) và ghi
   `FIREBASE_SERVICE_ACCOUNT=secrets/firebase-service-account.json` trong `.env`. Bỏ trống thì không gửi push, thông báo vẫn lưu.

   **Dùng MongoDB Atlas của nhóm thay cho bước 1:** xin chuỗi kết nối (gửi riêng, không dán vào nhóm chat), dán vào `MONGO_URI`
   trong `.env`, nhớ có `/eldercare` trước dấu `?`. Nhờ chủ project Atlas thêm IP máy mình ở **Network Access**
   (xem IP tại https://api.ipify.org). `npm test` không đụng Atlas hay Mongo trên máy: test tự bật MongoDB tạm trong bộ nhớ.

3. Chạy:

   ```
   npm run dev      # tự khởi động lại khi sửa code
   npm start        # chạy bình thường
   npm test         # chạy test: tự bật MongoDB tạm (replica set) trong bộ nhớ, lần đầu tải mongod ~780 MB vào cache
   npm run seed     # tạo tài khoản mẫu: Admin, NV theo dõi, NV hiện trường (xem scripts/seed.js)
   npm run reset-totp -- 0900000001   # Admin mất điện thoại xác thực → xóa TOTP
   npm run swagger  # sinh lại tài liệu Swagger sau khi thêm / sửa route
   ```

4. Kiểm tra: mở http://localhost:3000/health → `{"data":{"status":"ok","db":"up"}}`

## Thử API bằng Swagger

Mở http://localhost:3000/api/docs (backend phải đang chạy).

1. Mở `POST /api/v1/auth/login` → **Try it out** → **Execute** (ô body có sẵn tài khoản NV theo dõi mẫu).
2. Chép `data.token` trong kết quả → bấm **Authorize** (góc trên) → dán vào → **Authorize** → **Close**.
3. Gọi các API còn lại, ví dụ `GET /api/v1/me/`. Token tự được gửi kèm.

Máy NCT (`/device/*`): gọi `POST /api/v1/device/pair` với `code` lấy từ `POST /api/v1/elders/{id}/pair-code` (đăng nhập người thân),
chép `data.deviceKey` → **Authorize** → ô **deviceKey (X-Device-Key)**.

Admin đăng nhập kênh CMS nhận `tempToken` (không phải `token`): dán `tempToken` vào Authorize để gọi `/auth/totp/setup`, `/auth/totp/verify`.

Thêm route mới: khai báo body mẫu bằng chú thích `#swagger.requestBody` ngay trong file routes (xem `routes/auth.routes.js`),
rồi chạy `npm run swagger` để cập nhật `src/config/swagger.json`.

## Cấu trúc thư mục

```
src/
  server.js        # điểm khởi động: kết nối MongoDB rồi mở cổng
  app.js           # tạo Express app: chống spam (rate limit), gắn routes, hàm xử lý lỗi duy nhất
  config/          # env.js (biến môi trường), db.js (kết nối MongoDB), constants.js (hằng số CFG-xx), swagger.json (tự sinh)
  routes/          # khai báo URL → controller (không có gì khác)
  controllers/     # kiểm đăng nhập (gọi service), gọi service, trả { data }
  services/        # nghiệp vụ: kiểm token, kiểm dữ liệu, kiểm quyền, gọi model; sai thì throw AppError
  models/          # schema Mongoose, mỗi collection 1 file
  utils/           # errors.js (mã lỗi), validators.js (luật kiểm dữ liệu), enums.js, crypto.js (mã hóa AES)
scripts/           # seed.js, reset-totp.js, swagger.js (sinh config/swagger.json)
tests/             # test Jest
```

Luồng một request: **route → controller → service → model**. Controller không gọi model trực tiếp.
Không có thư mục `middlewares/`: mọi kiểm tra (token, dữ liệu, vai trò) nằm trong service và báo lỗi bằng `throw new AppError(...)`.

Ví dụ đọc theo nhóm `auth` (đã làm xong, dùng làm mẫu):
`routes/auth.routes.js` → `controllers/auth.controller.js` → `services/auth.service.js` → `models/User.model.js`.

## Quy ước khi viết code

- Trả thành công: `res.json({ data: ... })` (tạo mới dùng `res.status(201)`).
- Báo lỗi nghiệp vụ: `throw new AppError('NOT_FOUND')`, mã lấy trong `src/utils/errors.js`. Không cần `try/catch` trong controller: Express 5 tự chuyển lỗi tới hàm xử lý lỗi cuối `app.js`.
- Biến môi trường chỉ đọc qua `src/config/env.js`. Hằng số nghiệp vụ để ở `src/config/constants.js`.
- Kiểm dữ liệu gửi lên: ở **đầu hàm service**, luật dùng chung trong `src/utils/validators.js`:
  ```js
  check.throwIfInvalid({ phone: check.phone(phone), password: check.password(password) }); // sai → VALIDATION_ERROR
  ```
- Bắt đăng nhập: dòng đầu controller gọi `const { user } = await authService.checkLogin(req);` rồi truyền `user` cho service.
  Chỉ cho vài vai trò: service tự kiểm, ví dụ `if (user.role !== 'FAMILY') throw new AppError('FORBIDDEN');`.
- API có `:id` của NCT: đầu service gọi `const elder = await canAccessElder(user, id);` (`utils/access.js`, QT-02) —
  không có / đã xóa → `NOT_FOUND`, không phải NCT của mình → `FORBIDDEN`.
- Máy NCT: dòng đầu controller gọi `const elder = await deviceService.checkDevice(req);` (header `X-Device-Key`).
- Thêm một nhóm API mới (ví dụ `auth`):
  1. `models/User.model.js`
  2. `services/auth.service.js`
  3. `controllers/auth.controller.js`
  4. `routes/auth.routes.js`
  5. Gắn vào `app.js`: `app.use('/api/v1/auth', require('./routes/auth.routes'))`
