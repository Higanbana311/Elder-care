# API Specification — ElderCare backend

| Phiên bản | v2.4.1 | Ngày | 2026-12-25 | Trạng thái | DONE — đồng bộ theo code, chờ duyệt |
|-----------|------|------|------------|-----------|------------------------|

> **v2.4.1 (2026-12-25 — D-67):** #11, #18–#21 không còn mã hóa khi lưu; request / response **không đổi**.

> **v2.4 (2026-12-17 — rà code, sửa tài liệu theo code `dev` 52a1970):** **97 endpoint** dưới `/api/v1` (+ `/health`, `/live/*`).
> **Bỏ TOTP** (#3, #4 — code bỏ 2026-12-09, Admin đăng nhập chỉ bằng mật khẩu); `mustChangePassword` chỉ để nhắc, API **không**
> còn trả `PASSWORD_CHANGE_REQUIRED` (2026-12-15). `/internal/*` nằm chung cổng 3000 dưới `/api/v1/internal` (không có listener
> 3001). Thêm: NCT tự hủy SOS **#93** `POST /device/incident/ok` (kết quả `ELDER_OK`); hồ sơ NCT theo **Giấy khám sức khỏe
> Mẫu số 03** (#11 thêm `idNumber`, 21 mã bệnh, `otherCondition`, `familyHistory`, `treatment`); hồ sơ y tế = **một lần khám**
> (#18–#21 đổi trường); camera **Imou** + số `serial` + **Admin duyệt camera** (#72b, lỗi `CAMERA_NOT_APPROVED`); lịch sử /
> NCT đang dùng gói (#66b, #68b); vòng tay: nhập Excel (#70b), sửa model (#71b), chi tiết + nhật ký (#71c), giám sát đeo vòng
> (#84, #85), báo nhân viên trực (#82, #83), NV theo dõi / NV hiện trường kiểm tra vòng "Chờ kiểm tra" (#86–#92); #50 bắt buộc
> ảnh bằng chứng khi hoàn tất. Socket thêm phòng `admins` + 3 sự kiện `wearable.*`; push thêm 6 loại. Số `#` mới do tài liệu
> đặt; comment trong code đã sửa theo (#93).
>
> **v2.3 (CR-05, 2026-12-07):** #45 thêm `cause` (`SOS` / `FALL`); #46 bản ghi thêm `spo2`; #30, #51 trả thêm `spo2`; nguồn sự cố
> thêm `WEARABLE_FALL`. Không thêm endpoint, vẫn tương thích ngược (trường mới đều tùy chọn).
>
> **v2.1.1 (2026-12-07 — chốt 4 điểm treo):** *IncidentSummary* thêm `startedAt`, `familyRespondedAt` (dòng thời gian F19); *Subscription* thêm `payment: {provider, status}` (lịch sử đăng ký F15); C07 cho **Đóng — không cần xử lý** cả ở `NEW` (khớp FR-44); thêm **CFG-16** SĐT hỗ trợ (hằng số trong app / CMS, số mẫu `1900 0000`).
>
> **v2.1 (2026-12-06 — swimlane "Incident Handling" mới):** người thân phản hồi sự cố (`familyResponse`, kết quả
> `FAMILY_HANDLED`, endpoint #81), nhiệm vụ `ASSIGNED → HANDLING → COMPLETED`, bỏ push `INCIDENT_EXTERNAL`,
> `INCIDENT_NEW` gửi thêm người thân khi tạo sự cố.
>
> **v2.0 (CR-03):** viết lại toàn bộ theo SRS v2.0 — **80 endpoint** (v1.1 có 151). Một kiểu token cho người dùng mọi vai
> trò (không refresh token), không OTP, TOTP cho Admin, thêm nhân viên hiện trường / nhiệm vụ cứu hộ / hồ sơ y tế / vòng tay
> theo kho, bỏ các endpoint sự kiện–ca–đội–báo cáo tuần–chăm sóc tại nhà–liên kết người thân. Bản CR-02: `docs/_archive/cr02/sa/api-spec.md`.

Căn cứ: [SRS v2.0](../ba/SRS.md) · [LLD v2.0](LLD.md) · [FSD v2.0](../ba/FSD.md). File này là **hợp đồng API**: dev code
theo, tester viết case theo. Swagger sinh từ code (`swagger-autogen`, `/api/docs`) chỉ để đối chiếu; mâu thuẫn → file này thắng.

## 1. Quy ước chung

### 1.1 Địa chỉ & định dạng
- **Base URL:** dev `http://localhost:3000/api/v1` · demo `https://eldercare.<tailnet>.ts.net/api/v1` (Tailscale Funnel trên PC
  nhóm). `/internal/*` dùng **chung cổng 3000** (`/api/v1/internal/*`), chỉ được bảo vệ bằng `X-Service-Token` (không có
  listener riêng). Ngoài `/api/v1`: `GET /health` (Docker / kiểm tra sống, `{data:{status, db}}`), `GET /api/docs` (Swagger),
  `GET /live/*` (xem trực tiếp — #26).
- JSON UTF-8. Thời điểm ISO 8601 `+07:00`; ngày `YYYY-MM-DD`; tiền số nguyên VND; `id` chuỗi 24 hex. Tên trường / enum khớp LLD.

### 1.2 Xác thực

| Kiểu | Header | Dùng cho |
|------|--------|----------|
| `USER` | `Authorization: Bearer <token>` — JWT `{sub, role, tv, ch}`; app 30 ngày, CMS 12 giờ (CFG-13) | App (người thân, NV hiện trường), CMS (Admin, NV theo dõi) |
| `DEVICE` | `X-Device-Key: <deviceKey>` | Máy NCT (`/device/*` trừ `pair`) |
| `SERVICE` | `X-Service-Token: <token>` (= `AI_SERVICE_TOKEN`) | `ai` (`/internal/*` trừ #80); #80 MediaMTX gọi không có header, chỉ kiểm vé xem |
| `GATEWAY` | Chữ ký trong tham số | IPN VNPay / MoMo |

Cột **Quyền** ở §2: `PUB` công khai · `FAM` người thân (NCT của mình) · `MON` NV theo dõi (NCT được giao hoặc chưa phân công)
· `RES` NV hiện trường (nhiệm vụ của mình) · `ADM` Admin · `DEV` máy NCT · `SVC` nội bộ · `GW` cổng. Kiểm quan hệ dữ liệu theo
QT-02 (LLD §2.2). Ký hiệu **Ⓐ** = cần gói **Advanced** còn hiệu lực (khác → `PLAN_REQUIRED`).

### 1.3 Envelope
- **Thành công:** 200 / 201, body `{ "data": … }`; không nội dung → 204.
- **Lỗi:** `{ "error": { "code": "RESPONDER_NOT_AVAILABLE", "message": "Nhân viên hiện trường không còn rảnh…", "details": … } }`.
  `code` + HTTP + `message` theo **SRS §3.6**. `VALIDATION_ERROR` có `details: [{ "field": "phone", "message": "Số điện thoại không hợp lệ" }]`.
- **Không dùng envelope:** #35 (VNPay `{RspCode, Message}`), #36 (MoMo 204), #37 (HTML), #80 (200/401 rỗng).
- **Lỗi chung mọi endpoint** (không lặp lại): `VALIDATION_ERROR`, `AUTH_TOKEN_INVALID`, `AUTH_LOCKED`,
  `FORBIDDEN`, `NOT_FOUND`, `RATE_LIMITED`, `INTERNAL_ERROR`; với `DEVICE`: `DEVICE_KEY_INVALID`. (`PASSWORD_CHANGE_REQUIRED`
  còn trong `utils/errors.js` nhưng từ 2026-12-15 không API nào trả — mật khẩu tạm không chặn API.)
- **Rate limit** (`app.js`): mọi `/api/v1` 300 lần / IP / phút · `/auth/register` 5 / IP / giờ · `/auth/login` 10 / IP / phút ·
  `/device/pair` 10 / IP / phút.

### 1.4 Phân trang
Danh sách có phân trang nhận `page` (≥ 1), `size` (mặc định 20, ≤ 100) → `data: { items, page, size, total }`. Ghi **[P]** ở §2.

### 1.5 Đối tượng dùng chung

| Đối tượng | Trường |
|-----------|--------|
| *Me* | `id, phone, role, status, mustChangePassword, fullName, dob, availability?` |
| *Plan* | `{ tier: "BASIC"\|"ADVANCED", endDate, daysLeft }` \| `null` (LLD §3) |
| *ElderSummary* | `id, fullName, age, gender, plan: Plan, devicePaired: bool, openIncident: {id, status, source, createdAt, mission: {responderName, status}\|null}\|null, assigned: bool` (`mission`: nhiệm vụ mới nhất — dòng nhiệm vụ trên thẻ sự cố F06) |
| *History* | Tiền sử bệnh theo Giấy khám sức khỏe Mẫu số 03 (giải mã khi đọc): `conditions: string[]` (21 mã — LLD §1.4), `otherCondition\|null`, `familyHistory\|null`, `treatment\|null` |
| *Elder* | *ElderSummary* + `dob, address, phone, note, idNumber\|null, bloodType\|null` + *History* + `device: {pairedAt, lastSeenAt, state: "ONLINE"\|"OFFLINE"}\|null, wearable: Wearable\|null, cameras: [{id, serial, name, state, approval}]` |
| *MedicalRecord* | Một lần khám theo Mẫu số 03: `id, elderId, recordDate, place`; I. thể lực `height, weight, pulse, bpSys, bpDia, bmi` (`bmi` tính sẵn); II. lâm sàng `circulatory, respiratory, digestive, urogenital, endocrine, musculoskeletal, neuro, mental, surgery, skin, eye, ent, dental`; III. cận lâm sàng `bloodCount, glucose, urea, creatinine, got, gpt, urine, xray, otherTests`; IV. `conclusion, healthClass` (`I`…`V`); `file: {url, format, bytes, originalName}\|null, createdAt`. Ô bỏ trống = `null`; `url` ký CFG-15 |
| *Camera* | `id, elderId, provider: "RTSP"\|"IMOU", serial\|null, name, roomLocation, enabled, state: "ONLINE"\|"OFFLINE"\|"DISABLED", approval: "PENDING"\|"APPROVED"\|"REJECTED", rejectReason\|null, lastSeenAt` (không có `rtspUrl`; camera cũ không có `approval` coi như `APPROVED`) |
| *Wearable* | `id, code, model, status, battery, worn, lastSeenAt, state: "ONLINE"\|"OFFLINE"\|"NEVER"` |
| *Package* | `id, name, tier, durationDays, price, description, active` |
| *Subscription* | `id, elderId, packageId, packageName, tier, durationDays, amount, status, startDate, endDate, createdAt, payment: {provider, status}` (`payment.status` như *Payment*, gồm `EXPIRED`) |
| *Payment* | `id, subscriptionId, provider, orderId, amount, status: "PENDING"\|"PAID"\|"FAILED"\|"EXPIRED", paidAt` (+ `planEndDate` ở #34 khi `PAID` — F17 "hiệu lực đến") |
| *IncidentSummary* | `id, elderId, elderName, source, sources: [source], status, result, familyResponse, handledBy: {id, fullName}\|null, familyRespondedAt, createdAt, startedAt, closedAt, mission: {responderName, status}\|null` (nhiệm vụ mới nhất — cột "Nhiệm vụ" C06). `result`: `NO_ACTION` · `RESCUED` · `EXTERNAL` · `FAMILY_HANDLED` · `ELDER_OK` (NCT tự báo ổn — #93) |
| *Incident* | *IncidentSummary* + `elder: {id, fullName, age, address, phone, bloodType}` + *History*, `location`, `heartRateSeries`, `heartRateLimits: {low, high}` (CFG-02), `externalCall`, `media: [{id, type, status, url\|null}]` (gồm ảnh bằng chứng NV hiện trường chụp khi hoàn tất — `media.source = RESPONDER`), `missions: [Mission]`, `timeline: [{at, actor: {fullName}\|null, action, detail}]`, `note`, `family: {fullName, phone}` + `medicalRecords: [MedicalRecord]` (chỉ `MON` — C07 gọi người thân) — người thân **không** nhận `note`, `timeline`, `medicalRecords`; với người thân `missions[]` chỉ có `id, status, responder: {id, fullName}`, các mốc giờ, `cancelledBy` và `externalCall` chỉ có `unit, unitName, vehicleInfo` (FR-45: không lộ ghi chú nội bộ, người điều phối, SĐT nhân viên) |
| *Mission* | `id, incidentId, status, responder: {id, fullName, phone}, assignedBy: {fullName, phone}, assignedAt, handlingAt, completedAt, cancelledAt, cancelledBy: "MONITOR"\|"FAMILY"\|"ELDER"\|null, cancelReason, note` |
| *MissionDetail* | *Mission* + `elder: {fullName, age, gender, address, phone, bloodType}` + *History* (R02 hiện nhóm máu, bệnh, thuốc đang dùng), `location`, `incidentSource`, `photoUrl\|null` (ảnh bằng chứng của chính NV này — R03b) |
| *Notification* | `id, type, refId, title, content, readAt, createdAt` |
| *AdminUser* | `id, phone, role, status, lockReason, fullName, dob, createdAt, assignedCount? (MON), availability? (RES), elders?: [{id, fullName, plan}] (FAMILY, chỉ ở #65)` |

## 2. Danh mục endpoint

Đối chiếu 1–1 với `backend/src/app.js` + `routes/*.routes.js` (2026-12-17): **97 endpoint**. #3, #4 (TOTP) **đã bỏ** — số giữ trống,
không dùng lại.

### 2.1 Tài khoản (`auth`, `me`)

| # | Method & path | Quyền | FR |
|---|---------------|-------|----|
| 1 | `POST /auth/register` | PUB | FR-01 |
| 2 | `POST /auth/login` | PUB | FR-02 |
| ~~3~~ | ~~`POST /auth/totp/setup`~~ — bỏ 2026-12-09 | — | ~~FR-03~~ |
| ~~4~~ | ~~`POST /auth/totp/verify`~~ — bỏ 2026-12-09 | — | ~~FR-03~~ |
| 5 | `POST /auth/logout` | USER | FR-02 |
| 6 | `GET /me` | USER | FR-05 |
| 7 | `PUT /me/profile` | USER | FR-05 |
| 8 | `PUT /me/password` | USER | FR-04 |
| 9 | `PUT /me/push-token` | FAM, RES | FR-02 |

### 2.2 Hồ sơ NCT, y tế, thiết bị (app người thân)

| # | Method & path | Quyền | FR |
|---|---------------|-------|----|
| 10 | `GET /elders` | FAM | FR-10 |
| 11 | `POST /elders` | FAM | FR-10 |
| 12 | `GET /elders/:id` | FAM, MON | FR-10, FR-40 |
| 13 | `PUT /elders/:id` | FAM | FR-10 |
| 14 | `DELETE /elders/:id` | FAM | FR-10 |
| 15 | `POST /elders/:id/pair-code` | FAM | FR-12 |
| 16 | `GET /elders/:id/pair-status` | FAM | FR-12 |
| 17 | `DELETE /elders/:id/device` | FAM | FR-12 |
| 18 | `GET /elders/:id/medical-records` | FAM, MON | FR-11, FR-42 |
| 19 | `POST /elders/:id/medical-records` | FAM | FR-11 |
| 20 | `PUT /medical-records/:id` | FAM | FR-11 |
| 21 | `DELETE /medical-records/:id` | FAM | FR-11 |
| 22 | `GET /elders/:id/cameras` | FAM, MON | FR-13 |
| 23 | `POST /elders/:id/cameras` | FAM | FR-13 |
| 24 | `PUT /cameras/:id` | FAM | FR-13 |
| 25 | `DELETE /cameras/:id` | FAM | FR-13 |
| 26 | `POST /cameras/:id/live` | FAM, MON | FR-41 |
| 27 | `POST /elders/:id/wearable` | FAM Ⓐ | FR-14 |
| 28 | `DELETE /elders/:id/wearable` | FAM | FR-14 |
| 29 | `GET /elders/:id/heart-rate` | FAM, MON Ⓐ | FR-42 |
| 30 | `GET /elders/:id/heart-rate/latest` | FAM, MON Ⓐ | FR-42 |

### 2.3 Gói & thanh toán

| # | Method & path | Quyền | FR |
|---|---------------|-------|----|
| 31 | `GET /packages` | FAM | FR-20 |
| 32 | `GET /elders/:id/subscriptions` | FAM | FR-20 |
| 33 | `POST /elders/:id/subscriptions` | FAM | FR-21 |
| 34 | `GET /payments/:id` | FAM | FR-21 |
| 35 | `GET /payments/vnpay/ipn` | GW | FR-22 |
| 36 | `POST /payments/momo/ipn` | GW | FR-22 |
| 37 | `GET /payments/return` | PUB | FR-21 |

### 2.4 Sự cố & thông báo (app)

| # | Method & path | Quyền | FR |
|---|---------------|-------|----|
| 38 | `GET /incidents` | FAM, MON | FR-43, FR-45 |
| 39 | `GET /incidents/:id` | FAM, MON | FR-44, FR-45 |
| 40 | `GET /notifications` | FAM, RES | FR-55 |
| 41 | `PUT /notifications/:id/read` | FAM, RES | FR-55 |
| 81 | `POST /incidents/:id/family-response` | FAM | FR-46 |

### 2.5 Máy NCT (`device`)

| # | Method & path | Quyền | FR |
|---|---------------|-------|----|
| 42 | `POST /device/pair` | PUB | FR-12 |
| 43 | `GET /device/me` | DEV | FR-12, FR-14, FR-33 |
| 44 | `PUT /device/push-token` | DEV | FR-12 |
| 45 | `POST /device/sos` | DEV (`cause=FALL`: Ⓐ) | FR-32, FR-34 |
| 46 | `POST /device/heart-rate` | DEV Ⓐ | FR-31 |
| 93 | `POST /device/incident/ok` | DEV | FR-32 |

### 2.6 Nhân viên hiện trường

| # | Method & path | Quyền | FR |
|---|---------------|-------|----|
| 47 | `PUT /responder/availability` | RES | FR-50 |
| 48 | `GET /responder/missions` | RES | FR-51, FR-53 |
| 49 | `GET /missions/:id` | RES, MON | FR-51, FR-53 |
| 50 | `PUT /missions/:id/status` | RES | FR-52 |

### 2.7 CMS — Nhân viên theo dõi

| # | Method & path | Quyền | FR |
|---|---------------|-------|----|
| 51 | `GET /monitor/elders` | MON | FR-40 |
| 52 | `POST /incidents` | MON | FR-44 |
| 53 | `POST /incidents/:id/start` | MON | FR-44 |
| 54 | `GET /responders/available` | MON | FR-44 |
| 55 | `POST /incidents/:id/missions` | MON | FR-44 |
| 56 | `POST /missions/:id/cancel` | MON | FR-44 |
| 57 | `POST /incidents/:id/external-call` | MON | FR-44 |
| 58 | `POST /incidents/:id/close` | MON | FR-44 |

### 2.8 Kiểm tra vòng tay "Chờ kiểm tra" (NV theo dõi, NV hiện trường)

| # | Method & path | Quyền | FR |
|---|---------------|-------|----|
| 86 | `GET /wearable-checks` | MON, RES | FR-66 |
| 87 | `GET /wearable-checks/history` [P] | MON, RES | FR-66 |
| 88 | `GET /wearable-checks/responders` | MON | FR-66 |
| 89 | `POST /wearable-checks/:wearableId/accept` | MON | FR-66 |
| 90 | `POST /wearable-checks/:wearableId/dispatch` | MON | FR-66 |
| 91 | `POST /wearable-checks/:wearableId/cancel-dispatch` | MON | FR-66 |
| 92 | `PUT /wearable-checks/:wearableId` | MON, RES | FR-66 |

### 2.9 CMS — Admin

| # | Method & path | Quyền | FR |
|---|---------------|-------|----|
| 59 | `GET /admin/users` [P] | ADM | FR-60, FR-61 |
| 60 | `POST /admin/users` | ADM | FR-61 |
| 61 | `PUT /admin/users/:id` | ADM | FR-61 |
| 62 | `POST /admin/users/:id/lock` | ADM | FR-60, FR-61 |
| 63 | `POST /admin/users/:id/unlock` | ADM | FR-60, FR-61 |
| 64 | `POST /admin/users/:id/reset-password` | ADM | FR-04, FR-60, FR-61 |
| 65 | `GET /admin/users/:id` | ADM | FR-60, FR-61 |
| 66 | `GET /admin/packages` | ADM | FR-62 |
| 66b | `GET /admin/packages/:id/subscribers` | ADM | FR-62 |
| 67 | `POST /admin/packages` | ADM | FR-62 |
| 68 | `PUT /admin/packages/:id` | ADM | FR-62 |
| 68b | `GET /admin/packages/:id/history` | ADM | FR-62 |
| 69 | `GET /admin/wearables` [P] | ADM | FR-63 |
| 70 | `POST /admin/wearables` | ADM | FR-63 |
| 70b | `POST /admin/wearables/import` | ADM | FR-63 |
| 71 | `PUT /admin/wearables/:id` | ADM | FR-63 |
| 71b | `PATCH /admin/wearables/:id` | ADM | FR-63 |
| 71c | `GET /admin/wearables/:id` | ADM | FR-63 |
| 82 | `POST /admin/wearables/:id/report` | ADM | FR-63, FR-66 |
| 83 | `GET /admin/wearable-reports` | ADM | FR-63 |
| 84 | `GET /admin/not-worn` | ADM | FR-63, FR-33 |
| 85 | `GET /admin/not-worn/:elderId/heart-rate` | ADM | FR-63 (ngoại lệ NFR-16) |
| 72 | `GET /admin/cameras` [P] | ADM | FR-63 |
| 72b | `POST /admin/cameras/:id/review` | ADM | FR-13, FR-63 |
| 73 | `GET /admin/elders` [P] | ADM | FR-64 |
| 74 | `PUT /admin/elders/assign` | ADM | FR-64 |
| 75 | `GET /admin/stats` | ADM | FR-65 |
| 76 | `GET /admin/stats/export` | ADM | FR-65 |

### 2.10 Nội bộ (cùng cổng 3000, `X-Service-Token`)

| # | Method & path | Quyền | FR |
|---|---------------|-------|----|
| 77 | `GET /internal/cameras` | SVC | FR-30 |
| 78 | `POST /internal/detections` | SVC | FR-30 |
| 79 | `PUT /internal/cameras/:id/status` | SVC | FR-33 |
| 80 | `POST /internal/live-auth` | MediaMTX (không header) | FR-41 |

### 2.11 Ngoài `/api/v1`

| Method & path | Quyền | Ghi chú |
|---------------|-------|---------|
| `GET /health` | PUB | `200 {data:{status:"ok", db:"up"}}` / `503` khi mất CSDL |
| `GET /api/docs` | PUB | Swagger UI (sinh lại bằng `npm run swagger`) |
| `GET /live/imou/:cam/index.m3u8`, `GET /live/imou/:cam/seg?u=` | vé xem #26 | Camera Imou: backend chuyển tiếp HLS của cloud Imou (§3.4) |
| `GET /live/*` | vé xem #26 (MediaMTX kiểm qua #80) | Camera RTSP: chuyển tiếp tới HLS MediaMTX (`MEDIAMTX_HLS`); trống → 503 |

## 3. Đặc tả endpoint

### 3.1 Tài khoản
- **#1 `POST /auth/register`** `{ fullName (V-NAME), dob? (V-DOB), phone (V-PHONE), password (V-PASS), acceptTerms: true }` →
  `201 { token, me: Me }`. Lỗi: `AUTH_PHONE_EXISTS` · `RATE_LIMITED` (5 / IP / giờ). Nhập lại mật khẩu chỉ kiểm ở client.
- **#2 `POST /auth/login`** `{ phone, password, channel: "APP"|"CMS" }` → `{ token, me: Me }` cho **mọi vai trò** (Admin
  không còn bước TOTP — bỏ 2026-12-09). Đúng mật khẩu → `failedLogins = 0`.
  Lỗi: `AUTH_INVALID` · `AUTH_TEMP_LOCKED` (`details: {retryAfterMinutes}`) · `AUTH_LOCKED` · `RATE_LIMITED` (10 / IP / phút) · `FORBIDDEN` (sai kênh; message
  "Tài khoản này dùng trên Web CMS" / "… trên ứng dụng di động").
- ~~**#3, #4** TOTP~~ — đã bỏ cùng `users.totpSecret`, màn C02 và mã lỗi `AUTH_TOTP_INVALID`.
- **#5 `POST /auth/logout`** `{ fcmToken? }` → 204. Gỡ `fcmToken`, thu hồi mọi phiên (`tokenVersion++`), NV hiện trường → `BUSY`.
- **#6 `GET /me`** → *Me*. **#7 `PUT /me/profile`** `{ fullName, dob? }` → *Me*.
- **#8 `PUT /me/password`** `{ currentPassword, newPassword (V-PASS, ≠ cũ) }` → `{ token }` (token mới; phiên khác hết hiệu
  lực), `mustChangePassword = false`. Lỗi: `AUTH_WRONG_PASSWORD` (tính vào CFG-10) · `VALIDATION_ERROR` ô `newPassword` (trùng mật khẩu cũ).
  `Me.mustChangePassword = true` (mật khẩu tạm — QT-13) **không** chặn API nào; app (F03) và CMS (C03) chỉ nhắc.
- **#9 `PUT /me/push-token`** `{ fcmToken }` → 204.

### 3.2 Hồ sơ NCT
- **#10 `GET /elders`** → *ElderSummary[]* (có sự cố mở trước, rồi theo tên).
- **#11 `POST /elders`** `{ fullName, dob, gender?, address (≤ 300), phone?, note?, idNumber? (CCCD / hộ chiếu, 6–20 chữ hoặc số, bỏ khoảng trắng), bloodType? ("A"|"B"|"AB"|"O"), conditions? (mảng mã, không trùng — 21 mã LLD §1.4), otherCondition?, familyHistory?, treatment? (V-TEXT) }` → `201 Elder`.
  Ô không bắt buộc gửi `""` = bỏ trống.
- **#12 `GET /elders/:id`** → *Elder* (`MON` thấy cả `note` — ghi chú người thân để lại cho trung tâm).
- **#13 `PUT /elders/:id`** — các trường của #11 → *Elder*.
- **#14 `DELETE /elders/:id`** → 204 (QT-12). Lỗi: `ELDER_HAS_ACTIVE_SUBSCRIPTION`.
- **#15 `POST /elders/:id/pair-code`** → `201 { code, qrText: "eldercare://pair?code=<code>", expiresAt }`. Gọi lại → mã cũ mất hiệu lực.
- **#16 `GET /elders/:id/pair-status?since=<ISO>`** → `{ paired: bool, pairedAt }` (F07 gọi mỗi 2 s).
- **#17 `DELETE /elders/:id/device`** → 204; máy cũ nhận `DEVICE_KEY_INVALID` ở lần gọi kế.

### 3.3 Hồ sơ y tế
- **#18 `GET /elders/:id/medical-records`** → *MedicalRecord[]* (`recordDate` mới trước). Mỗi bản ghi = một lần khám (Mẫu số 03).
- **#19 `POST /elders/:id/medical-records`** `multipart/form-data`: `recordDate?` (bỏ trống = hôm nay, không ở tương lai), `place?`,
  các ô số `height` 50–250 · `weight` 20–250 · `pulse` 20–250 · `bpSys` 50–300 · `bpDia` 30–200 (nhận `52,5`), các ô chữ của
  *MedicalRecord* (V-TEXT, không bắt buộc), `healthClass?` (`I`…`V`), `file?` (V-FILE, trường `file`) → `201 MedicalRecord`.
  Phải có **ít nhất một kết quả** hoặc tệp (lỗi ô `exam`). Kết quả lưu trong object `exam`.
- **#20 `PUT /medical-records/:id`** multipart như #19; `removeFile=true` để bỏ tệp → *MedicalRecord*. **#21 `DELETE`** → 204 (xóa cả tệp Cloudinary).

### 3.4 Camera
- **#22 `GET /elders/:id/cameras`** → *Camera[]*.
- **#23 `POST /elders/:id/cameras`** `{ provider: "RTSP"|"IMOU" (mặc định RTSP), serial (6–32, chữ hoa / số / gạch ngang, không trùng
  toàn hệ thống), name (2–50, không trùng trong NCT), roomLocation (≤ 50), rtspUrl (V-RTSP — chỉ RTSP), deviceCode (Safety Code —
  chỉ IMOU, **không lưu**), enabled = true }` → `201 Camera` với `approval = "PENDING"` (chờ Admin duyệt #72b; chưa duyệt thì
  AI không phân tích, không xem trực tiếp). **IMOU:** backend gắn camera vào tài khoản ElderCare trên Imou Open Platform
  (`imou.service`), hỏi luôn online. Lỗi: `CAMERA_LIMIT` · `VALIDATION_ERROR` theo ô: `name` trùng · `serial` trùng / sai mẫu /
  "Không tìm thấy camera Imou…" / "Camera đang thuộc tài khoản Imou Life khác…" · `deviceCode` thiếu / sai · `provider`
  "Máy chủ chưa cấu hình camera Imou" (thiếu `IMOU_*`). RTSP không kiểm kết nối khi lưu — `ai` báo trạng thái ≤ 60 s.
- **#24 `PUT /cameras/:id`** — như #23; không đổi được `provider`; IMOU không đổi được `serial`; RTSP `rtspUrl` bỏ trống = giữ,
  `enabled` bỏ trống = giữ → *Camera*. Camera **bị từ chối**, hoặc camera **đã duyệt** đổi nguồn hình (`rtspUrl` / `serial`) →
  quay về `PENDING`. **#25 `DELETE /cameras/:id`** → 204 (IMOU: gỡ khỏi tài khoản ElderCare để người nhà gắn lại vào Imou Life).
- **#26 `POST /cameras/:id/live`** → `201 { hlsUrl, token, expiresAt }` (CFG-11; hết hạn thì gọi lại; trình phát gửi `token` ở
  header `Authorization: Bearer` cho mọi yêu cầu HLS). Lỗi: `CAMERA_NOT_APPROVED` · `LIVE_NOT_AVAILABLE` (tắt giám sát / không
  ONLINE / thiếu `MEDIAMTX_HLS` với RTSP).
  `ADM` → `FORBIDDEN`. (2026-12-16) Camera **Imou**: `hlsUrl` = `<PUBLIC_URL>/live/imou/cam_<id>/index.m3u8?token=` — backend
  chuyển tiếp thẳng HLS của cloud Imou, **không cần MediaMTX**; đoạn video `…/seg?u=&token=` (chỉ tới máy chủ Imou).
  Camera RTSP: `<PUBLIC_URL>/live/cam_<id>/index.m3u8?token=` qua MediaMTX như cũ.

### 3.5 Vòng tay & nhịp tim
- **#27 `POST /elders/:id/wearable`** Ⓐ `{ wearableCode }` → `201 Wearable`. Lỗi: `WEARABLE_NOT_AVAILABLE` (sai mã / đã gán /
  `BROKEN` / NCT đã có vòng).
- **#28 `DELETE /elders/:id/wearable`** → 204 (vòng → `IN_STOCK`).
- **#29 `GET /elders/:id/heart-rate?range=1h|24h|7d`** Ⓐ → `{ points: [{time, avg, min, max}], outOfRangeCount, low: 45, high: 130 }`
  (gộp theo phút / 10 phút / giờ — LLD §1.8).
- **#30 `GET /elders/:id/heart-rate/latest`** Ⓐ → `{ bpm, spo2: int|null, time, abnormal: bool, wearable: Wearable }` hoặc `{ bpm: null }`.
  `spo2` chỉ để hiển thị "tham khảo", không ảnh hưởng `abnormal` (D-56).

### 3.6 Gói & thanh toán
- **#31 `GET /packages`** → *Package[]* (`active = true`, theo `tier`, `price`).
- **#32 `GET /elders/:id/subscriptions`** → `{ plan: Plan, nextStartDate, items: Subscription[] }` (`nextStartDate` = ngày bắt đầu
  dự kiến nếu mua cùng loại — QT-04).
- **#33 `POST /elders/:id/subscriptions`** `{ packageId, provider: "VNPAY"|"MOMO", acceptTerms: true, acceptCamera: true }` →
  `201 { subscriptionId, paymentId, payUrl, startDate }`. Lỗi: `PACKAGE_INACTIVE` · `SUBSCRIPTION_TIER_CONFLICT` · `PAYMENT_GATEWAY_ERROR`.
- **#34 `GET /payments/:id`** → *Payment* (F17 hỏi mỗi 2 s ≤ 60 s).
- **#35 `GET /payments/vnpay/ipn?vnp_*`** → `{ RspCode, Message }`: `00` xác nhận · `01` không thấy đơn · `02` đã xác nhận ·
  `04` sai số tiền · `97` sai chữ ký · `99` lỗi khác (LLD §4.5).
- **#36 `POST /payments/momo/ipn`** body chuẩn MoMo → 204 (đã xử lý hoặc trùng) · 400 (sai chữ ký / số tiền).
- **#37 `GET /payments/return`** → trang HTML "Quay lại ứng dụng" với link `eldercare://payment-result?paymentId=…`. **Không** đổi dữ liệu.

### 3.7 Sự cố & thông báo
- **#38 `GET /incidents`** [P] — query `elderId?`, `status?` (`NEW`|`IN_PROGRESS`|`CLOSED`|`open`), `source?`, `result?`, `from?`, `to?`
  → *IncidentSummary*, mới trước. `FAM`: NCT của mình. `MON`: `handledBy = mình`, sự cố chưa phân công, và sự cố cũ của NCT
  đang giao cho mình (FR-45). C06 dùng `status=open`.
- **#39 `GET /incidents/:id`** → *Incident* (lọc trường theo vai trò như §1.5).
- **#81 `POST /incidents/:id/family-response`** `{ response: "SELF_HANDLE"|"NEED_HELP" }` → *Incident*. `SELF_HANDLE` đóng sự cố
  `FAMILY_HANDLED` và hủy nhiệm vụ đang chạy (QT-17); gửi `NEED_HELP` khi đã trả lời → trả bản hiện tại (không lỗi). Lỗi: `INCIDENT_CLOSED`.
- **#40 `GET /notifications`** [P] → *Notification*, mới trước; kèm `unreadCount`. **#41 `PUT /notifications/:id/read`** → 204 (`id = all` đánh dấu tất cả).

### 3.8 Máy NCT
- **#42 `POST /device/pair`** `{ code }` → `201 { deviceKey, elder: {id, fullName} }`. Lỗi: `PAIR_CODE_INVALID`. Rate limit 10 / IP / phút.
- **#43 `GET /device/me`** → `{ elder: {id, fullName}, plan: Plan, wearableCode: string|null, wearable: Wearable|null, openIncident: {id, status, mission: {status}|null}|null }`.
  Dịch vụ nền gọi mỗi 60 s (cập nhật `lastSeenAt`).
- **#44 `PUT /device/push-token`** `{ fcmToken }` → 204.
- **#45 `POST /device/sos`** `{ location: {lat, lng, accuracyM, at}|null, cause?: "SOS"|"FALL" }` → `201 { incidentId|null, noPlan: bool }`.
  `noPlan = true` → E04 đọc "Đã báo người thân". `cause` mặc định `SOS` (nút trên E03 hoặc trên vòng). `FALL` (vòng tay phát hiện
  ngã — FR-34) → nguồn `WEARABLE_FALL`; cần Advanced còn hiệu lực, không có → `PLAN_REQUIRED` (máy NCT bỏ, không mở E04).
- **#46 `POST /device/heart-rate`** Ⓐ `{ readings: [{bpm (20–250 \| `null` = vòng chưa đo được; chỉ lưu bản ghi đang đeo có bpm), spo2 (70–100)|null, worn: bool, battery (0–100), time}] }` (≤ 1200, `time` trong
  1 giờ qua) → `{ accepted: n }`. Lỗi: `WEARABLE_NOT_AVAILABLE` (không có vòng đã ghép). Máy NCT gặp `PLAN_REQUIRED` → bỏ đệm, ngừng gửi tới lần `GET /device/me` kế.
  Máy NCT gửi mỗi CFG-04 (1 s), mỗi lần tối đa 300 bản cũ nhất trong đệm (đệm ≤ 3600 bản — body `express.json()` giới hạn 100 KB).
- **#93 `POST /device/incident/ok`** → 204 — NCT bấm **"Tôi ổn"** ở E03 khi đang có sự cố mở: đóng sự cố đang mở của chính NCT
  (`CLOSED`, kết quả `ELDER_OK`, dòng thời gian `ELDER_OK`) và hủy nhiệm vụ đang chạy (`cancelledBy: "ELDER"`, lý do "NCT tự báo đã
  ổn", NV hiện trường về Rảnh + `MISSION_CANCELLED`); push `INCIDENT_CLOSED` cho người thân; socket `incident.updated`. Áp dụng
  cho **mọi nguồn** sự cố đang mở (code dùng `openOf`). Lỗi: `INCIDENT_CLOSED` (không có sự cố mở).

### 3.9 Nhân viên hiện trường
- **#47 `PUT /responder/availability`** `{ availability: "AVAILABLE"|"BUSY" }` → *Me*. Lỗi: `RESPONDER_HAS_ACTIVE_MISSION` (sang `AVAILABLE` khi còn nhiệm vụ).
- **#48 `GET /responder/missions?status=active|history`** [P với `history`] → `active`: *MissionDetail[]* (0–1 phần tử) · `history`: *Mission* + `elder: {fullName, address}`.
- **#49 `GET /missions/:id`** → *MissionDetail* (R02; R03b xem lại một mục lịch sử, chỉ đọc).
- **#50 `PUT /missions/:id/status`** `HANDLING`: JSON `{ status }` · `COMPLETED`: `multipart/form-data` `{ status, note?, photo }` —
  **ảnh bằng chứng bắt buộc** (JPG/PNG ≤ 5 MB; thiếu → `VALIDATION_ERROR` ô `photo`), tải lên Cloudinary
  **xong** rồi mới ghi `COMPLETED` + `media` `source = RESPONDER` → *MissionDetail*. Lỗi:
  `MEDIA_UPLOAD_FAILED` (nhiệm vụ vẫn `HANDLING`, gửi lại được) ·
  `MISSION_INVALID_TRANSITION` (`details: {current}` — `CANCELLED` thì app hiện "Nhiệm vụ đã bị hủy").

### 3.10 CMS — Nhân viên theo dõi
- **#51 `GET /monitor/elders`** → `[ ElderSummary + { latestHeartRate: {bpm, spo2, time, abnormal}|null, deviceState, wearableState,
  wearableStatus: "ASSIGNED"|"PENDING_CHECK"|null, cameraStates: [{id, serial, name, state, approval}], assigned: bool } ]` — NCT giao cho mình + NCT có gói chưa phân công; có sự cố mở lên đầu.
- **#52 `POST /incidents`** `{ elderId, note (V-TEXT, bắt buộc) }` → `201 Incident` (`MANUAL`, `IN_PROGRESS`). Lỗi: `VALIDATION_ERROR`
  "NCT đang có sự cố mở" (`details.incidentId`).
- **#53 `POST /incidents/:id/start`** → *Incident*. Lỗi: `INCIDENT_CLOSED` · `FORBIDDEN` (người khác đã nhận).
- **#54 `GET /responders/available`** → `[{ id, fullName, phone }]`.
- **#55 `POST /incidents/:id/missions`** `{ responderId }` → `201 Mission`. Lỗi: `RESPONDER_NOT_AVAILABLE` · `INCIDENT_HAS_ACTIVE_MISSION` · `INCIDENT_CLOSED`.
- **#56 `POST /missions/:id/cancel`** `{ reason (1–500) }` → *Mission*. Lỗi: `MISSION_INVALID_TRANSITION` (đã xong / đã hủy).
- **#57 `POST /incidents/:id/external-call`** `{ unit: "AMBULANCE_115"|"HOSPITAL"|"OTHER", unitName (bắt buộc khi OTHER, ≤ 100), vehicleInfo? (≤ 100), note? }` →
  *Incident* (`CLOSED`, `EXTERNAL`). Lỗi: `INCIDENT_HAS_ACTIVE_MISSION` · `INCIDENT_CLOSED`.
- **#58 `POST /incidents/:id/close`** `{ note? }` → *Incident* (`CLOSED`, `NO_ACTION`). Lỗi: như #57.

### 3.10b Kiểm tra vòng tay "Chờ kiểm tra" (FR-66)
Lần báo (*Report*, collection `wearable_reports`) do Admin tạo ở #82: `status` `OPEN` (Admin vừa báo) → `ACCEPTED` (NV theo dõi
tiếp nhận) → `DISPATCHED` (đã điều NV hiện trường, `responder`) → `RESOLVED`. Mỗi vòng tối đa 1 lần báo chưa xong (index
`wearableId_active_unique`). Điều đi **không** đổi Rảnh / Bận của NV hiện trường và không dùng bảng sự cố / nhiệm vụ cứu hộ.
- **#86 `GET /wearable-checks`** → vòng `PENDING_CHECK` mình được xử lý (MONITOR: NCT được phân công cho mình, cũ nhất trước, kể cả
  chưa được Admin báo — `report: null`; RESPONDER: chỉ vòng đang được điều cho mình) + `elder {id, fullName, address, phone}`,
  `family {id, fullName, phone}`, `report {id, message, status, createdAt, acceptedAt, dispatchedAt, responder}`.
- **#87 `GET /wearable-checks/history?result=&from=&to=&page=&size=`** [P] → tab "Đã xử lý": lần báo `RESOLVED`, mới xong trước.
  MONITOR: NCT mình phụ trách hoặc lần mình đã nhận; RESPONDER: lần mình đã cập nhật vòng. Mỗi dòng = *Report* + `wearable {id,
  code}`, `elder {id, fullName}`, `reason`, `note`. `result`: `ASSIGNED` | `BROKEN` | `LOST` | `REMOVED` (vòng bị gỡ khỏi NCT trước
  khi xong — `resolution` trống); `from` / `to` lọc theo `resolvedAt`. FAMILY / ADMIN → `FORBIDDEN`.
- **#88 `GET /wearable-checks/responders`** (MONITOR) → `[{ id, fullName, phone, availability, activeChecks }]` (Rảnh trước).
- **#89 `POST /wearable-checks/:wearableId/accept`** (MONITOR phụ trách) → *Report* `ACCEPTED`. Lỗi `VALIDATION_ERROR` ô `report`:
  Admin chưa báo / đã tiếp nhận.
- **#90 `POST /wearable-checks/:wearableId/dispatch`** `{ responderId }` (MONITOR phụ trách) → *Report* `DISPATCHED` — điều hoặc
  đổi người (chưa tiếp nhận thì tự tiếp nhận). Push `WEARABLE_CHECK_ASSIGNED` (refId = lần báo) cho người mới,
  `WEARABLE_CHECK_CANCELLED` cho người cũ.
- **#91 `POST /wearable-checks/:wearableId/cancel-dispatch`** (MONITOR phụ trách) → *Report* `ACCEPTED`; push `WEARABLE_CHECK_CANCELLED`.
- **#92 `PUT /wearable-checks/:wearableId`** `{ status: "ASSIGNED"|"BROKEN"|"LOST", reason (≤ 200, bắt buộc), note? (≤ 500) }` →
  *Wearable* — chỉ từ `PENDING_CHECK`; MONITOR phụ trách luôn được (tự xử lý, vd gọi người thân, chỉ hết pin); RESPONDER chỉ khi
  đang được điều vòng đó (khác → `FORBIDDEN`). `ASSIGNED` = đã khắc phục (vẫn gắn NCT); `BROKEN` / `LOST` gỡ khỏi NCT. Nhật ký
  `CHECK_FIXED` / `CHECK_BROKEN` / `CHECK_LOST`; lần báo → `RESOLVED` (lưu `resolution`, `reason`, `note`); push
  `WEARABLE_CHECK_DONE` cho người thân (refId = NCT); NV theo dõi tự đóng khi đã điều người → `WEARABLE_CHECK_CANCELLED` cho NV hiện
  trường. Người thân gỡ vòng giữa chừng → lần báo `RESOLVED` không có `resolution` (`REMOVED`).
- Socket `/cms` `wearable.updated` gửi Admin **và** NV theo dõi phụ trách NCT mỗi khi vòng / lần báo đổi.

### 3.11 CMS — Admin
- **#59 `GET /admin/users?role=&q=&status=`** [P] → *AdminUser*.
- **#60 `POST /admin/users`** `{ role: "MONITOR"|"RESPONDER"|"ADMIN", fullName, phone }` → `201 { user: AdminUser, tempPassword }`
  (12 ký tự, hiện 1 lần — QT-13). Lỗi: `AUTH_PHONE_EXISTS`.
- **#61 `PUT /admin/users/:id`** `{ fullName }` → *AdminUser*.
- **#62 `POST /admin/users/:id/lock`** `{ reason (1–200) }` → *AdminUser*. Lỗi: `FORBIDDEN` (tự khóa mình / Admin `ACTIVE` cuối cùng).
  NV hiện trường đang có nhiệm vụ → vẫn khóa; nhiệm vụ giữ nguyên để NV theo dõi hủy.
- **#63 `POST /admin/users/:id/unlock`** → *AdminUser*.
- **#64 `POST /admin/users/:id/reset-password`** → `{ tempPassword }`.
- **#65 `GET /admin/users/:id`** → *AdminUser* (người thân kèm `elders`).
- **#66 `GET /admin/packages`** → *Package[]* + `activeCount` (số NCT đang dùng gói) — cả gói ngừng bán.
  **#66b `GET /admin/packages/:id/subscribers`** → `[{ elder: {id, fullName, phone, deleted}, buyer: {fullName, phone}, startDate, endDate, … }]`
  — NCT đang dùng gói (bấm "N NCT" ở C11), sắp hết hạn trước.
  **#67 `POST`** `{ name, tier, durationDays (1–365), price (V-MONEY), description?, active }` → `201 Package`.
  **#68 `PUT /admin/packages/:id`** — như #67, trừ `tier` (khóa sau khi tạo) → *Package*. Đơn cũ giữ số tiền riêng.
  **#68b `GET /admin/packages/:id/history`** → `[{ id, action: "CREATE"|"UPDATE", at, by: {id, fullName}, changes: [{field, from, to}] }]`
  (mới trước; collection `package_histories`; sửa mà không đổi gì → không ghi).
- **#69 `GET /admin/wearables?status=&q=`** [P] → *Wearable* + `elder: {id, fullName}|null`, `monitor: {id, fullName}|null` (NV theo
  dõi phụ trách NCT), `openReport: {id, createdAt, status, monitor, responder}|null`; kèm `counts` theo trạng thái.
- **#70 `POST /admin/wearables`** `{ code (viết hoa, 3–20 chữ / số / gạch ngang — ≤ 20 byte tên BLE), model }` → `201 Wearable` (`IN_STOCK`,
  nhật ký `CREATE`). Lỗi: `VALIDATION_ERROR` (trùng mã).
- **#70b `POST /admin/wearables/import`** `{ items: [{ row?, code, model }] (1–500), dryRun? }` → `{ items: [{row, code, model, ok,
  created, error}], valid, invalid, created }` — CMS đọc file Excel (`exceljs`) rồi gửi; `dryRun = true` chỉ kiểm (xem trước). Dòng
  lỗi (sai mẫu, thiếu model, trùng trong file, đã có trong kho) bỏ qua, dòng hợp lệ vẫn nhập.
- **#71 `PUT /admin/wearables/:id`** `{ action, note? }` → *Wearable*. `action`: `RECALL` (`ASSIGNED` → `IN_STOCK`) · `MARK_BROKEN` /
  `MARK_LOST` (`IN_STOCK`|`ASSIGNED` → `BROKEN` / `LOST`, **`note` = lý do bắt buộc**) · `RESTOCK` (`BROKEN` → `IN_STOCK`) · `FOUND`
  (`LOST` → `IN_STOCK`). Thu hồi / hỏng / mất đều gỡ khỏi NCT. Vòng `PENDING_CHECK` không có thao tác ở đây → `VALIDATION_ERROR` ô
  `action` (Admin chỉ "Báo nhân viên trực" #82).
- **#71b `PATCH /admin/wearables/:id`** `{ model }` → *Wearable* — chỉ sửa model (nhập sai lúc nhập kho); mã vòng không đổi (nhật ký `EDIT_MODEL`).
- **#71c `GET /admin/wearables/:id`** → *Wearable* + `elder`, `monitor`, `openReport`, `createdAt`, `issue: {type, at, reason, elder,
  by}|null` (lần báo hỏng / mất / chuyển chờ kiểm tra gần nhất khi vòng đang ở trạng thái đó), `history: [{action, fromStatus,
  toStatus, reason, note, elder, by: {id, fullName}|null (null = hệ thống), at}]` (mới trước — `wearable_events`).
- **#82 `POST /admin/wearables/:id/report`** → `201` *Report* — **báo nhân viên trực** cho vòng `PENDING_CHECK`; người nhận =
  `Elder.assignedTo` (chưa phân công → `VALIDATION_ERROR` ô `monitor`; đã có lần báo chưa xong → ô `wearableId`). `message` tự
  dựng: mã vòng, tên NCT, lần cuối có tín hiệu. Socket `wearable.report` tới NV đó, `wearable.updated` tới Admin.
- **#83 `GET /admin/wearable-reports?wearableId=`** → các lần báo nhân viên của một vòng (mới trước).
- **#84 `GET /admin/not-worn`** → `{ alertHours: 12, pendingCheckHours: 24, overdueCount, pendingCheckCount, badge, items }` — mọi
  NCT `ACTIVE` đang có vòng gắn (`ASSIGNED` / `PENDING_CHECK`). Mỗi dòng: `elder {id, fullName, age, gender, phone, address,
  assigned, plan, device}`, `family {fullName, phone}`, `monitor`, `wearable` (+ `pairedAt`), `wear: "WORN"|"NOT_WORN"|"UNKNOWN"`,
  `notWornSince`, `notWornHours`, `overdue` (tháo ≥ `NOT_WORN_ALERT_HOURS`), `alertedAt`, `alertCount`. Xếp: tháo quá hạn →
  chờ kiểm tra → đang tháo → tên. `badge` = số đỏ ở menu "Thiết bị".
- **#85 `GET /admin/not-worn/:elderId/heart-rate`** → như #29 + `from, to, beforeRemoval` — biểu đồ 24 giờ kết thúc lúc tháo vòng
  / lần cuối có dữ liệu / bây giờ (ngoại lệ NFR-16). NCT chưa có vòng → `VALIDATION_ERROR` ô `elderId`.
- **#72 `GET /admin/cameras?q=&state=&approval=`** [P] → `[{ id, provider, serial, name, roomLocation, state, lastSeenAt, approval,
  rejectReason, reviewedAt, createdAt, elder: {id, fullName}, family: {id, fullName, phone} }]` + `counts: { PENDING }` — `q` tìm
  theo tên NCT / tên camera / serial; **chờ duyệt lên đầu**; không có luồng xem (QT-02).
- **#72b `POST /admin/cameras/:id/review`** `{ action: "APPROVE"|"REJECT", reason? }` → *Camera* — chỉ camera `PENDING`; từ
  chối cần lý do ≤ 200 ký tự (người thân thấy ở F10). Duyệt → khai đường MediaMTX (RTSP), AI phân tích từ lượt hỏi kế. Push
  `CAMERA_APPROVED` / `CAMERA_REJECTED` cho người thân (refId = NCT); socket `elder.updated`.
- **#73 `GET /admin/elders?assigned=false|true&monitorId=`** [P] → `[{ id, fullName, age, plan, assignedTo: {id, fullName, status}|null, needsReassign: bool, hasOpenIncident: bool, activatedAt: date\|null }]`
  (`assigned=false` = LLD §3 "Người cần phân công lại"; `hasOpenIncident` để C13 hỏi xác nhận trước khi chuyển sự cố đang mở).
- **#74 `PUT /admin/elders/assign`** `{ elderIds: [id] (1–100), monitorId }` → `{ updated: n }`. Lỗi: `VALIDATION_ERROR`
  (người nhận không phải `MONITOR` `ACTIVE`).
- **#75 `GET /admin/stats?from=&to=`** (mặc định 30 ngày) → `{ families, elders, activePlans: {BASIC, ADVANCED}, revenue: {total,
  byDay: [{date, amount}], byTier, byProvider}, incidents: {bySource, byResult, noActionRate}, timeToStart: {avgSec, p90Sec},
  timeToClose: {avgSec, p90Sec}, missions: {count, completed, cancelled, avgCompleteSec} }` (`byResult` gồm `FAMILY_HANDLED`).
- **#76 `GET /admin/stats/export?from=&to=&type=payments|incidents|missions`** → `text/csv; charset=utf-8` (có BOM cho Excel).

### 3.12 Nội bộ
- **#77 `GET /internal/cameras`** → `[{ id, elderId, serial, rtspUrl }]` — camera `enabled`, **đã duyệt**, của NCT có gói còn hiệu
  lực (QT-11). `rtspUrl` = địa chỉ đọc hình: RTSP đã giải mã, hoặc link HLS của cloud Imou (lấy mới mỗi lượt; OpenCV đọc được như
  RTSP); không lấy được link → bỏ camera ở lượt này. AI gọi mỗi 60 s.
- **#78 `POST /internal/detections`** multipart `cameraId`, `detectedAt`, `confidence`, `image` (JPG ≤ 2 MB), `clip` (MP4 ≤ 20 MB) → `201 { incidentId|null }`
  (`null` khi NCT hết gói).
- **#79 `PUT /internal/cameras/:id/status`** `{ status: "ONLINE"|"OFFLINE" }` → 204.
- **#80 `POST /internal/live-auth`** — MediaMTX gửi `{ user, password, ip, action, path, protocol, id, query }` → 200 / 401 (LLD §4.7).

## 4. Socket.IO (chỉ CMS)

| Mục | Giá trị |
|-----|---------|
| URL | `wss://<funnel>/socket.io`, namespace **`/cms`** |
| Xác thực | `io('/cms', { auth: { token } })` — token CMS; sai → `connect_error` `AUTH_TOKEN_INVALID` |
| Phòng | `user:<id>` (mọi người); `monitors` (mọi NV theo dõi); `admins` (mọi Admin) — server tự gán |

| Sự kiện (server → CMS) | Payload | CMS làm gì |
|------------------------|---------|-----------|
| `incident.new` | `{ incidentId, elderId }` | Âm báo + thông báo nổi; tải lại C04 / C06 (FR-43) |
| `incident.updated` | `{ incidentId, elderId }` | Tải lại C06 / C07 nếu đang mở (đổi trạng thái, nhiệm vụ, **phản hồi người thân**) |
| `elder.updated` | `{ elderId }` | Tải lại dòng C04 / C13 (đổi phân công, trạng thái camera, duyệt camera, gói kích hoạt) |
| `wearable.notWorn` | `{ elderId }` → phòng `admins` | Thông báo nổi "NCT không đeo vòng" (tháo quá 12 giờ, nhắc lại mỗi 12 giờ) — `WearableAlert.jsx`, không âm báo |
| `wearable.report` | `{ reportId, wearableId, message }` → `user:<NV theo dõi phụ trách>` | Thông báo nổi + nút "Xem" mở "Thiết bị cần xử lý" — `WearableReportAlert.jsx`, không âm báo |
| `wearable.updated` | `{ wearableId }` → `admins` + `user:<NV theo dõi phụ trách NCT>` | Tải lại C12 (kho, Đang dùng, chi tiết), C04, "Thiết bị cần xử lý" |

Phòng cho sự kiện sự cố / NCT: `user:<handledBy hoặc assignedTo>`, chưa có người thì `monitors`. CMS không gửi sự kiện lên server.
Mất kết nối → tự nối lại; C06, "Thiết bị cần xử lý" và số đếm menu tải lại mỗi 30 s (dự phòng).

## 5. Push FCM

Kênh Android (`android.notification.channelId`, kênh tạo trong app `MainActivity.kt`): `INCIDENT_NEW`, `SOS_NO_PLAN` → `sos` (báo động: chuông báo thức, rung, hiện trên màn khóa; tiêu đề "🚨 SOS KHẨN CẤP") · `MISSION_ASSIGNED` → `mission` (ưu tiên cao, âm riêng) · còn lại → `general`.

Một hàm gửi (`utils/push.js`, D-50). Mọi tin:

```json
{
  "notification": { "title": "ElderCare", "body": "Có cập nhật về sự cố. Mở ứng dụng để xem." },
  "data": { "type": "INCIDENT_DISPATCHED", "id": "675a1c…" },
  "android": { "priority": "high" }
}
```

| `type` | `data.id` | Người nhận | Câu `body` (chung, không PII) |
|--------|-----------|-----------|-------------------------------|
| `INCIDENT_NEW` | incidentId | Người thân (chỉ khi tạo sự cố) | "Có sự cố cần bạn xác nhận. Mở ứng dụng để xem." |
| `INCIDENT_DISPATCHED` | incidentId | Người thân, máy NCT | "Nhân viên hỗ trợ đang đến." |
| `INCIDENT_CLOSED` | incidentId | Người thân, máy NCT | "Sự cố đã được xử lý xong." |
| `SOS_NO_PLAN` | elderId | Người thân | "Người thân của bạn vừa bấm SOS." |
| `MISSION_ASSIGNED` | missionId | NV hiện trường | "Bạn có nhiệm vụ cứu hộ mới." |
| `MISSION_CANCELLED` | missionId | NV hiện trường | "Nhiệm vụ đã bị hủy." |
| `SUBSCRIPTION_ACTIVE` | elderId | Người thân | "Gói dịch vụ đã được kích hoạt." |
| `DEVICE_OFFLINE` | elderId | Người thân | "Một thiết bị đã mất kết nối." |
| `WEARABLE_LOW_BATTERY` | elderId | Người thân | "Vòng tay sắp hết pin." |
| `WEARABLE_CHECK_ASSIGNED` | reportId | NV hiện trường | "Bạn có vòng tay cần kiểm tra." (→ R04) |
| `WEARABLE_CHECK_CANCELLED` | reportId | NV hiện trường | "Việc kiểm tra vòng tay đã được huỷ." |
| `WEARABLE_CHECK_DONE` | elderId | Người thân | "Vòng tay đã được kiểm tra." (bản ghi ghi rõ kết quả: khắc phục / hỏng / mất) |
| `CAMERA_APPROVED` | elderId | Người thân | "Camera đã được duyệt." (→ F10) |
| `CAMERA_REJECTED` | elderId | Người thân | "Camera chưa được duyệt." (bản ghi kèm lý do; → F10) |
| `WEARABLE_CHANGED` | elderId | **Chỉ máy NCT**, không lưu | "Vòng tay vừa được cập nhật." — E03 hỏi lại #43 ngay để nối vòng mới ghép / ngắt vòng vừa gỡ |

`INCIDENT_CLOSED` cũng gửi người thân khi NCT tự bấm "Tôi ổn" (#93); máy NCT chỉ nhận `INCIDENT_DISPATCHED`, `INCIDENT_CLOSED`,
`WEARABLE_CHANGED` (`notifyDevice`, không lưu bản ghi).

Bản ghi lưu cho #40 (`content`, chỉ xem được sau khi đăng nhập) **ghi rõ NCT và thiết bị**, ví dụ "Vòng tay của Trần Thị Bình đã mất kết nối.", "Camera \"Phòng khách\" của … đã mất kết nối.", "Vòng tay của … sắp hết pin (còn 15%)." — câu ở `notifications.service.js` (CONTENTS). Push vẫn dùng câu chung ở bảng trên (hiện trên màn khóa, đi qua máy chủ Google).

Điều hướng khi chạm: FSD §2.5.

---

## ✅ Checklist trước GATE-3 (duyệt lại theo CR-03)
- [x] 97 endpoint (v2.4, khớp `routes/` 1–1); mỗi endpoint có quyền + FR; mọi FR có endpoint (LLD §7).
- [x] Mã lỗi chỉ lấy từ SRS §3.6.
- [x] Hợp đồng Socket.IO (CMS) và FCM (app) tách riêng §4, §5; push không PII.
- [x] Không OTP; không TOTP (bỏ 2026-12-09); IPN là nơi duy nhất kích hoạt gói.
- [ ] Chủ dự án duyệt CR-03.
