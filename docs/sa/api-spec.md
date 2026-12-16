# API Specification — ElderCare backend

| Phiên bản | v2.3 | Ngày | 2026-12-07 | Trạng thái | DONE — chờ duyệt CR-05 |
|-----------|------|------|------------|-----------|------------------------|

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
- **Base URL:** dev `http://localhost:3000/api/v1` · demo `https://<may>.<tailnet>.ts.net/api/v1`. `/internal/*` chỉ trên mạng
  Docker ở `http://backend:3001` (listener riêng), **không** có tiền tố `/api/v1`, không qua Funnel.
- JSON UTF-8. Thời điểm ISO 8601 `+07:00`; ngày `YYYY-MM-DD`; tiền số nguyên VND; `id` chuỗi 24 hex. Tên trường / enum khớp LLD.

### 1.2 Xác thực

| Kiểu | Header | Dùng cho |
|------|--------|----------|
| `USER` | `Authorization: Bearer <token>` — JWT `{sub, role, tv, ch}`; app 30 ngày, CMS 12 giờ (CFG-13) | App (người thân, NV hiện trường), CMS (Admin, NV theo dõi) |
| `DEVICE` | `X-Device-Key: <deviceKey>` | Máy NCT (`/device/*` trừ `pair`) |
| `SERVICE` | `X-Service-Token: <token>` | `ai`, MediaMTX (`/internal/*`) |
| `GATEWAY` | Chữ ký trong tham số | IPN VNPay / MoMo |

Cột **Quyền** ở §2: `PUB` công khai · `FAM` người thân (NCT của mình) · `MON` NV theo dõi (NCT được giao hoặc chưa phân công)
· `RES` NV hiện trường (nhiệm vụ của mình) · `ADM` Admin · `DEV` máy NCT · `SVC` nội bộ · `GW` cổng. Kiểm quan hệ dữ liệu theo
QT-02 (LLD §2.2). Ký hiệu **Ⓐ** = cần gói **Advanced** còn hiệu lực (khác → `PLAN_REQUIRED`).

### 1.3 Envelope
- **Thành công:** 200 / 201, body `{ "data": … }`; không nội dung → 204.
- **Lỗi:** `{ "error": { "code": "RESPONDER_NOT_AVAILABLE", "message": "Nhân viên hiện trường không còn rảnh…", "details": … } }`.
  `code` + HTTP + `message` theo **SRS §3.6**. `VALIDATION_ERROR` có `details: [{ "field": "phone", "message": "Số điện thoại không hợp lệ" }]`.
- **Không dùng envelope:** #35 (VNPay `{RspCode, Message}`), #36 (MoMo 204), #37 (HTML), #80 (200/401 rỗng).
- **Lỗi chung mọi endpoint** (không lặp lại): `VALIDATION_ERROR`, `AUTH_TOKEN_INVALID`, `AUTH_LOCKED`, `PASSWORD_CHANGE_REQUIRED`,
  `FORBIDDEN`, `NOT_FOUND`, `RATE_LIMITED`, `INTERNAL_ERROR`; với `DEVICE`: `DEVICE_KEY_INVALID`.

### 1.4 Phân trang
Danh sách có phân trang nhận `page` (≥ 1), `size` (mặc định 20, ≤ 100) → `data: { items, page, size, total }`. Ghi **[P]** ở §2.

### 1.5 Đối tượng dùng chung

| Đối tượng | Trường |
|-----------|--------|
| *Me* | `id, phone, role, status, mustChangePassword, fullName, dob, availability?` |
| *Plan* | `{ tier: "BASIC"\|"ADVANCED", endDate, daysLeft }` \| `null` (LLD §3) |
| *ElderSummary* | `id, fullName, age, gender, plan: Plan, devicePaired: bool, openIncident: {id, status, source, createdAt, mission: {responderName, status}\|null}\|null, assigned: bool` (`mission`: nhiệm vụ mới nhất — dòng nhiệm vụ trên thẻ sự cố F06) |
| *Elder* | *ElderSummary* + `dob, address, phone, note, bloodType\|null, conditions: string[], device: {pairedAt, lastSeenAt, state: "ONLINE"\|"OFFLINE"}\|null, wearable: Wearable\|null, cameras: [{id, name, state}]` |
| *MedicalRecord* | `id, elderId, type, medicalHistory, recordDate, file: {url, format, bytes, originalName}\|null, createdAt` (`url` ký CFG-15) |
| *Camera* | `id, elderId, name, roomLocation, enabled, state: "ONLINE"\|"OFFLINE"\|"DISABLED", lastSeenAt` (không có `rtspUrl`) |
| *Wearable* | `id, code, model, status, battery, worn, lastSeenAt, state: "ONLINE"\|"OFFLINE"\|"NEVER"` |
| *Package* | `id, name, tier, durationDays, price, description, active` |
| *Subscription* | `id, elderId, packageId, packageName, tier, durationDays, amount, status, startDate, endDate, createdAt, payment: {provider, status}` (`payment.status` như *Payment*, gồm `EXPIRED`) |
| *Payment* | `id, subscriptionId, provider, orderId, amount, status: "PENDING"\|"PAID"\|"FAILED"\|"EXPIRED", paidAt` (+ `planEndDate` ở #34 khi `PAID` — F17 "hiệu lực đến") |
| *IncidentSummary* | `id, elderId, elderName, source, sources: [source], status, result, familyResponse, handledBy: {id, fullName}\|null, familyRespondedAt, createdAt, startedAt, closedAt, mission: {responderName, status}\|null` (nhiệm vụ mới nhất — cột "Nhiệm vụ" C06) |
| *Incident* | *IncidentSummary* + `elder: {id, fullName, age, address, phone, bloodType, conditions}`, `location`, `heartRateSeries`, `heartRateLimits: {low, high}` (CFG-02), `externalCall`, `media: [{id, type, status, url\|null}]`, `missions: [Mission]`, `timeline: [{at, actor: {fullName}\|null, action, detail}]`, `note`, `family: {fullName, phone}` + `medicalRecords: [MedicalRecord]` (chỉ `MON` — C07 gọi người thân) — người thân **không** nhận `note`, `timeline`, `medicalRecords`; với người thân `missions[]` chỉ có `id, status, responder: {id, fullName}`, các mốc giờ, `cancelledBy` và `externalCall` chỉ có `unit, unitName, vehicleInfo` (FR-45: không lộ ghi chú nội bộ, người điều phối, SĐT nhân viên) |
| *Mission* | `id, incidentId, status, responder: {id, fullName, phone}, assignedBy: {fullName, phone}, assignedAt, handlingAt, completedAt, cancelledAt, cancelledBy, cancelReason, note` |
| *MissionDetail* | *Mission* + `elder: {fullName, age, gender, address, phone, bloodType, conditions}`, `location`, `incidentSource`, `medicalNotes: [{type, medicalHistory}]` (chỉ `ALLERGY`, `CHRONIC`) |
| *Notification* | `id, type, refId, title, content, readAt, createdAt` |
| *AdminUser* | `id, phone, role, status, lockReason, fullName, dob, createdAt, assignedCount? (MON), availability? (RES), elders?: [{id, fullName, plan}] (FAMILY, chỉ ở #65)` |

## 2. Danh mục endpoint

### 2.1 Tài khoản (`auth`, `me`)

| # | Method & path | Quyền | FR |
|---|---------------|-------|----|
| 1 | `POST /auth/register` | PUB | FR-01 |
| 2 | `POST /auth/login` | PUB | FR-02 |
| 3 | `POST /auth/totp/setup` | tạm TOTP | FR-03 |
| 4 | `POST /auth/totp/verify` | tạm TOTP | FR-03 |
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

### 2.6 Nhân viên hiện trường

| # | Method & path | Quyền | FR |
|---|---------------|-------|----|
| 47 | `PUT /responder/availability` | RES | FR-50 |
| 48 | `GET /responder/missions` | RES | FR-51, FR-53 |
| 49 | `GET /missions/:id` | RES, MON | FR-51 |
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

### 2.8 CMS — Admin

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
| 67 | `POST /admin/packages` | ADM | FR-62 |
| 68 | `PUT /admin/packages/:id` | ADM | FR-62 |
| 69 | `GET /admin/wearables` [P] | ADM | FR-63 |
| 70 | `POST /admin/wearables` | ADM | FR-63 |
| 71 | `PUT /admin/wearables/:id` | ADM | FR-63 |
| 72 | `GET /admin/cameras` [P] | ADM | FR-63 |
| 73 | `GET /admin/elders` [P] | ADM | FR-64 |
| 74 | `PUT /admin/elders/assign` | ADM | FR-64 |
| 75 | `GET /admin/stats` | ADM | FR-65 |
| 76 | `GET /admin/stats/export` | ADM | FR-65 |

### 2.9 Nội bộ (không qua Funnel)

| # | Method & path | Quyền | FR |
|---|---------------|-------|----|
| 77 | `GET /internal/cameras` | SVC | FR-30 |
| 78 | `POST /internal/detections` | SVC | FR-30 |
| 79 | `PUT /internal/cameras/:id/status` | SVC | FR-33 |
| 80 | `POST /internal/live-auth` | MediaMTX (mạng Docker) | FR-41 |

## 3. Đặc tả endpoint

### 3.1 Tài khoản
- **#1 `POST /auth/register`** `{ fullName (V-NAME), dob? (V-DOB), phone (V-PHONE), password (V-PASS), acceptTerms: true }` →
  `201 { token, me: Me }`. Lỗi: `AUTH_PHONE_EXISTS` · `RATE_LIMITED` (5 / IP / giờ). Nhập lại mật khẩu chỉ kiểm ở client.
- **#2 `POST /auth/login`** `{ phone, password, channel: "APP"|"CMS" }` →
  - thường: `{ token, me: Me }`;
  - `ADMIN` (CMS): `{ totpRequired: true, totpSetup: bool, tempToken }`.
  Lỗi: `AUTH_INVALID` · `AUTH_TEMP_LOCKED` (`details: {retryAfterMinutes}`) · `AUTH_LOCKED` · `RATE_LIMITED` (10 / IP / phút, cả #4) · `FORBIDDEN` (sai kênh; message
  "Tài khoản này dùng trên Web CMS" / "… trên ứng dụng di động").
- **#3 `POST /auth/totp/setup`** header `Authorization: Bearer <tempToken>` → `{ otpauthUrl, qrDataUrl, secret }`. Chỉ khi
  `totpSetup = true`; ngược lại `FORBIDDEN`.
- **#4 `POST /auth/totp/verify`** (tempToken) `{ code (V-TOTP) }` → `{ token, me }`. Lỗi: `AUTH_TOTP_INVALID` · `AUTH_TEMP_LOCKED`
  · `AUTH_TOKEN_INVALID` (mã tạm hết hạn → về C01).
- **#5 `POST /auth/logout`** `{ fcmToken? }` → 204. Gỡ `fcmToken`, thu hồi mọi phiên (`tokenVersion++`), NV hiện trường → `BUSY`.
- **#6 `GET /me`** → *Me*. **#7 `PUT /me/profile`** `{ fullName, dob? }` → *Me*.
- **#8 `PUT /me/password`** `{ currentPassword, newPassword (V-PASS, ≠ cũ) }` → `{ token }` (token mới; phiên khác hết hiệu
  lực). Lỗi: `AUTH_WRONG_PASSWORD` (tính vào CFG-10).
- **#9 `PUT /me/push-token`** `{ fcmToken }` → 204.

### 3.2 Hồ sơ NCT
- **#10 `GET /elders`** → *ElderSummary[]* (có sự cố mở trước, rồi theo tên).
- **#11 `POST /elders`** `{ fullName, dob, gender?, address (≤ 300), phone?, note?, bloodType? ("A"|"B"|"AB"|"O"), conditions? (mảng, không trùng — LLD §1.4) }` → `201 Elder`.
- **#12 `GET /elders/:id`** → *Elder* (`MON` thấy cả `note` — ghi chú người thân để lại cho trung tâm).
- **#13 `PUT /elders/:id`** — các trường của #11 → *Elder*.
- **#14 `DELETE /elders/:id`** → 204 (QT-12). Lỗi: `ELDER_HAS_ACTIVE_SUBSCRIPTION`.
- **#15 `POST /elders/:id/pair-code`** → `201 { code, qrText: "eldercare://pair?code=<code>", expiresAt }`. Gọi lại → mã cũ mất hiệu lực.
- **#16 `GET /elders/:id/pair-status?since=<ISO>`** → `{ paired: bool, pairedAt }` (F07 gọi mỗi 2 s).
- **#17 `DELETE /elders/:id/device`** → 204; máy cũ nhận `DEVICE_KEY_INVALID` ở lần gọi kế.

### 3.3 Hồ sơ y tế
- **#18 `GET /elders/:id/medical-records?type=`** → *MedicalRecord[]* (theo loại, `recordDate` mới trước).
- **#19 `POST /elders/:id/medical-records`** `multipart/form-data`: `type`, `medicalHistory` (V-TEXT), `recordDate`, `file?` (V-FILE) → `201 MedicalRecord`.
- **#20 `PUT /medical-records/:id`** multipart như #19; `removeFile=true` để bỏ tệp → *MedicalRecord*. **#21 `DELETE`** → 204 (xóa cả tệp Cloudinary).

### 3.4 Camera
- **#22 `GET /elders/:id/cameras`** → *Camera[]*.
- **#23 `POST /elders/:id/cameras`** `{ name (2–50), roomLocation (≤ 50), rtspUrl (V-RTSP), enabled = true }` → `201 Camera`.
  Lỗi: `CAMERA_LIMIT` · `VALIDATION_ERROR` (trùng tên trong NCT). Không kiểm tra kết nối khi lưu — `ai` báo trạng thái ≤ 60 s.
- **#24 `PUT /cameras/:id`** — như #23 (`rtspUrl` bỏ trống = giữ) → *Camera*. **#25 `DELETE /cameras/:id`** → 204.
- **#26 `POST /cameras/:id/live`** → `201 { hlsUrl, expiresAt }` (CFG-11; hết hạn thì gọi lại). Lỗi: `LIVE_NOT_AVAILABLE`.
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
- **#43 `GET /device/me`** → `{ elder: {id, fullName}, plan: Plan, wearableCode: string|null, openIncident: {id, status, mission: {status}|null}|null }`.
  Dịch vụ nền gọi mỗi 60 s (cập nhật `lastSeenAt`).
- **#44 `PUT /device/push-token`** `{ fcmToken }` → 204.
- **#45 `POST /device/sos`** `{ location: {lat, lng, accuracyM, at}|null, cause?: "SOS"|"FALL" }` → `201 { incidentId|null, noPlan: bool }`.
  `noPlan = true` → E04 đọc "Đã báo người thân". `cause` mặc định `SOS` (nút trên E03 hoặc trên vòng). `FALL` (vòng tay phát hiện
  ngã — FR-34) → nguồn `WEARABLE_FALL`; cần Advanced còn hiệu lực, không có → `PLAN_REQUIRED` (máy NCT bỏ, không mở E04).
- **#46 `POST /device/heart-rate`** Ⓐ `{ readings: [{bpm (20–250 \| `null` = vòng chưa đo được; chỉ lưu bản ghi đang đeo có bpm), spo2 (70–100)|null, worn: bool, battery (0–100), time}] }` (≤ 1200, `time` trong
  1 giờ qua) → `{ accepted: n }`. Lỗi: `WEARABLE_NOT_AVAILABLE` (không có vòng đã ghép). Máy NCT gặp `PLAN_REQUIRED` → bỏ đệm, ngừng gửi tới lần `GET /device/me` kế.

### 3.9 Nhân viên hiện trường
- **#47 `PUT /responder/availability`** `{ availability: "AVAILABLE"|"BUSY" }` → *Me*. Lỗi: `RESPONDER_HAS_ACTIVE_MISSION` (sang `AVAILABLE` khi còn nhiệm vụ).
- **#48 `GET /responder/missions?status=active|history`** [P với `history`] → `active`: *MissionDetail[]* (0–1 phần tử) · `history`: *Mission* + `elder: {fullName, address}`.
- **#49 `GET /missions/:id`** → *MissionDetail*.
- **#50 `PUT /missions/:id/status`** `{ status: "HANDLING"|"COMPLETED", note? }` → *MissionDetail*. Lỗi:
  `MISSION_INVALID_TRANSITION` (`details: {current}` — `CANCELLED` thì app hiện "Nhiệm vụ đã bị hủy").

### 3.10 CMS — Nhân viên theo dõi
- **#51 `GET /monitor/elders`** → `[ ElderSummary + { latestHeartRate: {bpm, spo2, time, abnormal}|null, deviceState, wearableState,
  cameraStates: [{id, name, state}], assigned: bool } ]` — NCT giao cho mình + NCT có gói chưa phân công; có sự cố mở lên đầu.
- **#52 `POST /incidents`** `{ elderId, note (V-TEXT, bắt buộc) }` → `201 Incident` (`MANUAL`, `IN_PROGRESS`). Lỗi: `VALIDATION_ERROR`
  "NCT đang có sự cố mở" (`details.incidentId`).
- **#53 `POST /incidents/:id/start`** → *Incident*. Lỗi: `INCIDENT_CLOSED` · `FORBIDDEN` (người khác đã nhận).
- **#54 `GET /responders/available`** → `[{ id, fullName, phone }]`.
- **#55 `POST /incidents/:id/missions`** `{ responderId }` → `201 Mission`. Lỗi: `RESPONDER_NOT_AVAILABLE` · `INCIDENT_HAS_ACTIVE_MISSION` · `INCIDENT_CLOSED`.
- **#56 `POST /missions/:id/cancel`** `{ reason (1–500) }` → *Mission*. Lỗi: `MISSION_INVALID_TRANSITION` (đã xong / đã hủy).
- **#57 `POST /incidents/:id/external-call`** `{ unit: "AMBULANCE_115"|"HOSPITAL"|"OTHER", unitName (bắt buộc khi OTHER, ≤ 100), vehicleInfo? (≤ 100), note? }` →
  *Incident* (`CLOSED`, `EXTERNAL`). Lỗi: `INCIDENT_HAS_ACTIVE_MISSION` · `INCIDENT_CLOSED`.
- **#58 `POST /incidents/:id/close`** `{ note? }` → *Incident* (`CLOSED`, `NO_ACTION`). Lỗi: như #57.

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
- **#66 `GET /admin/packages`** → *Package[]* (cả ngừng bán). **#67 `POST`** `{ name, tier, durationDays, price, description?, active }` →
  `201 Package`. **#68 `PUT /admin/packages/:id`** — như #67, trừ `tier` (không đổi khi đã có người mua) → *Package*.
- **#69 `GET /admin/wearables?status=&q=`** [P] → *Wearable* + `elder: {id, fullName}|null`.
- **#70 `POST /admin/wearables`** `{ code, model }` → `201 Wearable`. Lỗi: `VALIDATION_ERROR` (trùng mã).
- **#71 `PUT /admin/wearables/:id`** `{ action: "MARK_BROKEN"|"MARK_LOST"|"RECALL"|"RESTOCK"|"FOUND", note? }` → *Wearable*
  (2026-12-14: `note` = lý do, bắt buộc với `MARK_BROKEN` / `MARK_LOST`; vòng `PENDING_CHECK` không đổi được ở đây → `VALIDATION_ERROR` ô `action`).
- **`POST /admin/wearables/:id/report`** → 201 *Report* — báo nhân viên trực cho vòng `PENDING_CHECK`; người nhận = `Elder.assignedTo`
  (chưa phân công → `VALIDATION_ERROR` ô `monitor`; đã báo chưa xử lý → ô `wearableId`). Nội dung: mã vòng, tên NCT, lần cuối có tín hiệu.
  `GET /admin/wearable-reports?wearableId=` → lịch sử báo. Socket `/cms`: `wearable.report` tới NV đó, `wearable.updated` tới Admin.
- **Kiểm tra vòng "Chờ kiểm tra" — NV theo dõi / NV hiện trường** (2026-12-14). Lần báo (*Report*) có `status`:
  `OPEN` (Admin vừa báo) → `ACCEPTED` (NV theo dõi tiếp nhận) → `DISPATCHED` (đã điều NV hiện trường, `responder`) → `RESOLVED`.
  Mỗi vòng tối đa 1 lần báo chưa xong (`OPEN` | `ACCEPTED` | `DISPATCHED`). Điều đi **không** đổi Rảnh / Bận của NV hiện trường.
  - **`GET /wearable-checks`** → vòng `PENDING_CHECK` mình được xử lý (MONITOR: NCT được phân công cho mình, kể cả chưa được Admin
    báo — `report: null`; RESPONDER: chỉ vòng đang được điều cho mình) + `elder {id, fullName, address, phone}`,
    `family {id, fullName, phone}`, `report {id, message, status, createdAt, acceptedAt, dispatchedAt, responder}`.
  - **`GET /wearable-checks/history?result=&from=&to=&page=&size=`** (2026-12-16) → `{ items, page, size, total }` — tab
    "Đã xử lý": lần báo `RESOLVED`, mới xong trước. MONITOR: NCT mình phụ trách hoặc lần mình đã nhận; RESPONDER: lần mình đã
    cập nhật vòng. Mỗi dòng = *Report* + `wearable {id, code}`, `elder {id, fullName}`, `reason`, `note` (lý do / ghi chú lúc
    cập nhật). `result`: `ASSIGNED` | `BROKEN` | `LOST` | `REMOVED` (vòng bị gỡ khỏi NCT trước khi xong — `resolution` trống);
    `from` / `to` lọc theo `resolvedAt`. FAMILY / ADMIN → `FORBIDDEN`.
  - **`GET /wearable-checks/responders`** (MONITOR) → `[{ id, fullName, phone, availability, activeChecks }]` (Rảnh trước).
  - **`POST /wearable-checks/:wearableId/accept`** (MONITOR phụ trách) → *Report* `ACCEPTED`. Lỗi `VALIDATION_ERROR` ô `report`:
    Admin chưa báo / đã tiếp nhận.
  - **`POST /wearable-checks/:wearableId/dispatch`** `{ responderId }` (MONITOR phụ trách) → *Report* `DISPATCHED` — điều hoặc
    đổi người (chưa tiếp nhận thì tự tiếp nhận). Push `WEARABLE_CHECK_ASSIGNED` cho người mới, `WEARABLE_CHECK_CANCELLED` cho người cũ.
  - **`POST /wearable-checks/:wearableId/cancel-dispatch`** (MONITOR phụ trách) → *Report* `ACCEPTED`; push `WEARABLE_CHECK_CANCELLED`.
  - **`PUT /wearable-checks/:wearableId`** `{ status: "ASSIGNED"|"BROKEN"|"LOST", reason, note? }` → *Wearable* — chỉ từ
    `PENDING_CHECK`; MONITOR phụ trách luôn được (tự xử lý, không cần cử người), RESPONDER chỉ khi đang được điều vòng đó
    (khác → `FORBIDDEN`). `BROKEN` / `LOST` gỡ khỏi NCT; lý do bắt buộc (≤ 200), ghi chú ≤ 500; lần báo → `RESOLVED`;
    push `WEARABLE_CHECK_DONE` cho người thân (refId = NCT); NV theo dõi tự đóng khi đã điều người → `WEARABLE_CHECK_CANCELLED`.
  - Socket `/cms` `wearable.updated` gửi Admin **và** NV theo dõi phụ trách NCT; người thân gỡ vòng → lần báo `RESOLVED`.
  Cũ: (`RECALL` gỡ khỏi NCT → `IN_STOCK`;
  `RESTOCK`: `BROKEN` → `IN_STOCK`).
- **#72 `GET /admin/cameras?q=&state=`** [P] → `[{ id, name, roomLocation, state, lastSeenAt, elder: {id, fullName} }]` — không có luồng xem.
- **#73 `GET /admin/elders?assigned=false|true&monitorId=`** [P] → `[{ id, fullName, age, plan, assignedTo: {id, fullName, status}|null, needsReassign: bool, hasOpenIncident: bool, activatedAt: date\|null }]`
  (`assigned=false` = LLD §3 "Người cần phân công lại"; `hasOpenIncident` để C13 hỏi xác nhận trước khi chuyển sự cố đang mở).
- **#74 `PUT /admin/elders/assign`** `{ elderIds: [id] (1–100), monitorId }` → `{ updated: n }`. Lỗi: `VALIDATION_ERROR`
  (người nhận không phải `MONITOR` `ACTIVE`).
- **#75 `GET /admin/stats?from=&to=`** (mặc định 30 ngày) → `{ families, elders, activePlans: {BASIC, ADVANCED}, revenue: {total,
  byDay: [{date, amount}], byTier, byProvider}, incidents: {bySource, byResult, noActionRate}, timeToStart: {avgSec, p90Sec},
  timeToClose: {avgSec, p90Sec}, missions: {count, completed, cancelled, avgCompleteSec} }` (`byResult` gồm `FAMILY_HANDLED`).
- **#76 `GET /admin/stats/export?from=&to=&type=payments|incidents|missions`** → `text/csv; charset=utf-8` (có BOM cho Excel).

### 3.12 Nội bộ
- **#77 `GET /internal/cameras`** → `[{ id, elderId, rtspUrl }]` — camera `enabled` của NCT có gói còn hiệu lực (QT-11).
- **#78 `POST /internal/detections`** multipart `cameraId`, `detectedAt`, `confidence`, `image` (JPG), `clip` (MP4) → `201 { incidentId|null }`
  (`null` khi NCT hết gói).
- **#79 `PUT /internal/cameras/:id/status`** `{ status: "ONLINE"|"OFFLINE" }` → 204.
- **#80 `POST /internal/live-auth`** — MediaMTX gửi `{ user, password, ip, action, path, protocol, id, query }` → 200 / 401 (LLD §4.7).

## 4. Socket.IO (chỉ CMS)

| Mục | Giá trị |
|-----|---------|
| URL | `wss://<funnel>/socket.io`, namespace **`/cms`** |
| Xác thực | `io('/cms', { auth: { token } })` — token CMS; sai → `connect_error` `AUTH_TOKEN_INVALID` |
| Phòng | `user:<id>` (mọi người); `monitors` (mọi NV theo dõi) — server tự gán |

| Sự kiện (server → CMS) | Payload | CMS làm gì |
|------------------------|---------|-----------|
| `incident.new` | `{ incidentId, elderId }` | Âm báo + thông báo nổi; tải lại C04 / C06 (FR-43) |
| `incident.updated` | `{ incidentId, elderId }` | Tải lại C06 / C07 nếu đang mở (đổi trạng thái, nhiệm vụ, **phản hồi người thân**) |
| `elder.updated` | `{ elderId }` | Tải lại dòng C04 / C13 |

CMS không gửi sự kiện lên server. Mất kết nối → tự nối lại; C06 tải lại mỗi 30 s (dự phòng).

## 5. Push FCM

Kênh Android (`android.notification.channelId`, kênh tạo trong app `MainActivity.kt`): `INCIDENT_NEW`, `SOS_NO_PLAN` → `sos` (báo động: chuông báo thức, rung, hiện trên màn khóa) · `MISSION_ASSIGNED` → `mission` (ưu tiên cao, âm riêng) · còn lại → `general`.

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

Bản ghi lưu cho #40 (`content`, chỉ xem được sau khi đăng nhập) **ghi rõ NCT và thiết bị**, ví dụ "Vòng tay của Trần Thị Bình đã mất kết nối.", "Camera \"Phòng khách\" của … đã mất kết nối.", "Vòng tay của … sắp hết pin (còn 15%)." — câu ở `notifications.service.js` (CONTENTS). Push vẫn dùng câu chung ở bảng trên (hiện trên màn khóa, đi qua máy chủ Google).

Điều hướng khi chạm: FSD §2.5.

---

## ✅ Checklist trước GATE-3 (duyệt lại theo CR-03)
- [x] 81 endpoint; mỗi endpoint có quyền + FR; mọi FR có endpoint (LLD §7).
- [x] Mã lỗi chỉ lấy từ SRS §3.6.
- [x] Hợp đồng Socket.IO (CMS) và FCM (app) tách riêng §4, §5; push không PII.
- [x] Không OTP; TOTP Admin qua #2–#4; IPN là nơi duy nhất kích hoạt gói.
- [ ] Chủ dự án duyệt CR-03.
