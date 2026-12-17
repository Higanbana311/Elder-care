# ElderCare — Web CMS

React 19 + Vite 8 + Ant Design 5 + React Router 7. Trang theo mã FSD: `src/pages/auth/` (C01, C03 — không còn C02 TOTP),
`src/pages/monitor/` (C04–C08, `WearableChecksPage` = C15 "Thiết bị cần xử lý"), `src/pages/admin/` (C09–C14 + thành phần của C12:
`WearableDetail`, `WearableImport`, `WearablesInUse`, `WearableAlert`). Bản đồ trang + menu + số đỏ: `src/App.jsx`.
Mọi lời gọi API đi qua `src/api.js` → `callApi()`; realtime qua `src/socket.js` (namespace `/cms`).

```bash
npm install
npm run dev      # http://localhost:5173 — /api, /live, /socket.io tự chuyển sang backend cổng 3000 (vite.config.js)
npm run build    # ra thư mục dist/
npm run preview -- --host --port 80   # cách bản demo chạy trên PC nhóm (mở bằng http://eldercare hoặc *.ts.net)
npm run lint     # oxlint
```

Luồng đăng nhập / tài khoản: xem `docs/LUONG-DANG-KY-DANG-NHAP.md`.
