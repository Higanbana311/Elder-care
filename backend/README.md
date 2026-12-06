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

   **Dùng MongoDB Atlas của nhóm thay cho bước 1:** xin chuỗi kết nối (gửi riêng, không dán vào nhóm chat), dán vào `MONGO_URI`
   trong `.env`, nhớ có `/eldercare` trước dấu `?`. Nhờ chủ project Atlas thêm IP máy mình ở **Network Access**
   (xem IP tại https://api.ipify.org). `npm test` vẫn dùng MongoDB local vì test xóa sạch database mỗi lần chạy.

3. Chạy:

   ```
   npm run dev      # tự khởi động lại khi sửa code
   npm start        # chạy bình thường
   npm test         # chạy test (cần MongoDB đang chạy, dùng database riêng eldercare_test)
   npm run seed     # tạo tài khoản mẫu: Admin, NV theo dõi, NV hiện trường (xem scripts/seed.js)
   npm run reset-totp -- 0900000001   # Admin mất điện thoại xác thực → xóa TOTP
   ```

4. Kiểm tra: mở http://localhost:3000/health → `{"data":{"status":"ok","db":"up"}}`

## Cấu trúc thư mục

```
src/
  server.js        # điểm khởi động: kết nối MongoDB rồi mở cổng
  app.js           # tạo Express app, gắn routes và middleware lỗi
  config/          # env.js (biến môi trường), db.js (kết nối MongoDB), constants.js (hằng số CFG-xx)
  routes/          # khai báo URL → middleware → controller
  middlewares/     # auth.js (kiểm token), validate.js (kiểm dữ liệu), rateLimit.js, error.js
  controllers/     # đọc req, gọi service, trả { data }
  services/        # nghiệp vụ, gọi model
  models/          # schema Mongoose, mỗi collection 1 file
  utils/           # errors.js (mã lỗi), enums.js, crypto.js (mã hóa AES)
scripts/           # seed.js, reset-totp.js
tests/             # test Jest
```

Luồng một request: **route → middleware → controller → service → model**. Controller không gọi model trực tiếp.

Ví dụ đọc theo nhóm `auth` (đã làm xong, dùng làm mẫu):
`routes/auth.routes.js` → `middlewares/validate.js` → `controllers/auth.controller.js` → `services/auth.service.js` → `models/User.model.js`.

## Quy ước khi viết code

- Trả thành công: `res.json({ data: ... })` (tạo mới dùng `res.status(201)`).
- Báo lỗi nghiệp vụ: `throw new AppError('NOT_FOUND')`, mã lấy trong `src/utils/errors.js`. Không cần `try/catch` trong controller: Express 5 tự chuyển lỗi tới `middlewares/error.js`.
- Biến môi trường chỉ đọc qua `src/config/env.js`. Hằng số nghiệp vụ để ở `src/config/constants.js`.
- Kiểm dữ liệu gửi lên: `validate([...])` trên route, luật dùng chung trong `rules` (`middlewares/validate.js`).
- Bắt đăng nhập: `requireUser()` (mọi vai trò) hoặc `requireUser('FAMILY')` (chỉ vai trò đó). Trong controller dùng `req.user`.
- Thêm một nhóm API mới (ví dụ `auth`):
  1. `models/User.model.js`
  2. `services/auth.service.js`
  3. `controllers/auth.controller.js`
  4. `routes/auth.routes.js`
  5. Gắn vào `app.js`: `app.use('/api/v1/auth', require('./routes/auth.routes'))`
