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

3. Chạy:

   ```
   npm run dev      # tự khởi động lại khi sửa code
   npm start        # chạy bình thường
   npm test         # chạy test (không cần MongoDB)
   ```

4. Kiểm tra: mở http://localhost:3000/health → `{"data":{"status":"ok","db":"up"}}`

## Cấu trúc thư mục

```
src/
  server.js        # điểm khởi động: kết nối MongoDB rồi mở cổng
  app.js           # tạo Express app, gắn routes và middleware lỗi
  config/          # env.js (biến môi trường), db.js (kết nối MongoDB)
  routes/          # khai báo URL → controller          (chưa có)
  middlewares/     # error.js: đổi lỗi thành { error: {...} }
  controllers/     # đọc req, gọi service, trả { data }  (chưa có)
  services/        # nghiệp vụ, gọi model                (chưa có)
  models/          # schema Mongoose, mỗi collection 1 file (chưa có)
  utils/           # errors.js: bảng mã lỗi + AppError
tests/             # test Jest
```

Luồng một request: **route → middleware → controller → service → model**. Controller không gọi model trực tiếp.

## Quy ước khi viết code

- Trả thành công: `res.json({ data: ... })` (tạo mới dùng `res.status(201)`).
- Báo lỗi nghiệp vụ: `throw new AppError('NOT_FOUND')`, mã lấy trong `src/utils/errors.js`. Không cần `try/catch` trong controller: Express 5 tự chuyển lỗi tới `middlewares/error.js`.
- Biến môi trường chỉ đọc qua `src/config/env.js`.
- Thêm một nhóm API mới (ví dụ `auth`):
  1. `models/User.model.js`
  2. `services/auth.service.js`
  3. `controllers/auth.controller.js`
  4. `routes/auth.routes.js`
  5. Gắn vào `app.js`: `app.use('/api/v1/auth', require('./routes/auth.routes'))`
