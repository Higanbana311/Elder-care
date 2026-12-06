# ElderCare — Web CMS

React 19 + Vite 8 + Ant Design 5. Trang theo mã FSD: `src/pages/auth/C01…C03`, `src/pages/monitor/C04…`, `src/pages/admin/C09…`.
Mọi lời gọi API đi qua `src/api.js` → `callApi()`.

```bash
npm install
npm run dev      # http://localhost:5173 — /api tự chuyển sang backend cổng 3000 (vite.config.js)
npm run build    # ra thư mục dist/
```

Luồng đăng nhập / TOTP / tài khoản: xem `docs/LUONG-DANG-KY-DANG-NHAP.md`.
