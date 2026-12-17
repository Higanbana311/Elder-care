# HLD — ElderCare

| Phiên bản | v2.3 | Ngày | 2026-12-07 | Người viết | SA | Trạng thái | DONE — chờ duyệt CR-05 |
|-----------|------|------|------------|------------|----|-----------|------------------|

Căn cứ: [SRS v2.0](../ba/SRS.md) · [techstack v2.0](techstack.md). Chi tiết dữ liệu / API ở [LLD v2.0](LLD.md),
[api-spec v2.0](api-spec.md). Sơ đồ trực quan: [architecture.html](architecture.html).

> **v2.3 (CR-05, 2026-12-07):** vòng tay thêm SpO2, nút SOS, phát hiện ngã (ADR-29). Sửa §3 bảng thành phần, §3.2 dịch vụ nền,
> §4.2 nguồn `WEARABLE_FALL`, §4.3 SpO2. Không thêm module, không thêm endpoint.
>
> **v2.2 (CR-04, 2026-12-07):** CSDL ra khỏi PC, dùng **MongoDB Atlas M0** (ADR-28). Sửa §2 sơ đồ, §3 bảng thành phần, §5, §6.
>
> **v2.1.1 (2026-12-07 — chốt 4 điểm treo):** *IncidentSummary* thêm `startedAt`, `familyRespondedAt` (dòng thời gian F19); *Subscription* thêm `payment: {provider, status}` (lịch sử đăng ký F15); C07 cho **Đóng — không cần xử lý** cả ở `NEW` (khớp FR-44); thêm **CFG-16** SĐT hỗ trợ (hằng số trong app / CMS, số mẫu `1900 0000`).
>
> **v2.1 (2026-12-06 — swimlane "Incident Handling" mới):** người thân phản hồi sự cố (`familyResponse`, kết quả
> `FAMILY_HANDLED`, endpoint #81), nhiệm vụ `ASSIGNED → HANDLING → COMPLETED`, bỏ push `INCIDENT_EXTERNAL`,
> `INCIDENT_NEW` gửi thêm người thân khi tạo sự cố.
>
> **v2.0 (CR-03):** phạm vi theo RDS Google Docs. Kiến trúc giữ **monolith Express + dịch vụ AI** (ADR-01, ADR-19). Thay đổi:
> app 3 chế độ (thêm nhân viên hiện trường), CMS 2 vai trò, **sự cố định tuyến theo phân công** (không hàng chờ chung, không
> leo thang), **nhiệm vụ cứu hộ** là thực thể mới, media trên **Cloudinary**, **bỏ bộ hẹn giờ `jobs`** (chỉ còn 1 vòng kiểm
> thiết bị 60 s), **quy tắc nhịp tim ở backend**, Socket.IO chỉ cho CMS, TOTP cho Admin, không OTP. Bản CR-02 ở `docs/_archive/cr02/sa/HLD.md`.

## 1. Quyết định kiểu kiến trúc

| Tiêu chí | Đánh giá |
|----------|----------|
| Quy mô | Demo ~30 người dùng, 20 NCT, 4 camera |
| Độ phức tạp nghiệp vụ | 14 collection gắn quanh hồ sơ NCT; luồng chính: phát hiện → sự cố → điều người → đóng |
| Đội | Nhóm sinh viên tự giải thích code (NFR-20) |
| Hạ tầng | 1 PC có GPU |

→ **Monolith Express chia theo lớp** + **1 dịch vụ AI Python** (cần GPU, đọc RTSP trong LAN). Không microservices, không hàng
đợi, không cache.

## 2. Tổng quan kiến trúc

```mermaid
flowchart LR
  subgraph Home["Nhà NCT"]
    CAM["Camera IP (RTSP)"]
    BAND["Vòng tay nRF52840"] -- BLE --> EPH["Máy NCT<br/>(app — Chế độ NCT)"]
  end
  subgraph PC["PC dự án — Docker Compose"]
    BE["backend<br/>Express 5 + Socket.IO<br/>+ file tĩnh CMS"]
    AI["ai<br/>Python + YOLO26-pose"]
    MTX["mediamtx<br/>RTSP → HLS"]
    AI -- REST nội bộ --> BE
    MTX -- hook xác thực --> BE
  end
  CAM -- RTSP (LAN) --> AI
  CAM -- RTSP (LAN) --> MTX
  EPH -- HTTPS --> F
  FAM["App — người thân"] -- HTTPS --> F
  RES["App — nhân viên hiện trường"] -- HTTPS --> F
  CMS["Web CMS<br/>(Admin, NV theo dõi)"] -- HTTPS + WSS --> F
  F["Tailscale Funnel<br/>*.ts.net"] --> BE
  F --> MTX
  BE -- push --> FCM["FCM"] -.-> EPH & FAM & RES
  BE -- TLS (IP được cho phép) --> DB[("MongoDB Atlas M0<br/>MongoDB 8")]
  BE <-- tệp / URL ký --> CLD["Cloudinary"]
  BE <-- tạo GD / IPN --> PG["VNPay / MoMo"]
  PG -- IPN --> F
```

## 3. Thành phần chính

| Thành phần | Trách nhiệm | Công nghệ |
|-----------|-------------|-----------|
| `backend` | Mọi API, phân quyền, sự cố, nhiệm vụ, thanh toán, push, Socket.IO CMS, phục vụ file tĩnh CMS, vòng kiểm thiết bị 60 s | Express 5, Mongoose 8 |
| MongoDB Atlas (ngoài PC — CR-04) | Dữ liệu (14 collection — LLD §1) | Atlas M0, MongoDB 8, replica set có sẵn |
| `ai` | Lấy danh sách camera cần phân tích mỗi 60 s, đọc RTSP, phát hiện ngã, gửi ảnh + clip; báo trạng thái camera | Python 3.12, YOLO26-pose, OpenCV |
| `mediamtx` | Chuyển RTSP → HLS cho xem trực tiếp; hỏi backend mỗi lần mở luồng | MediaMTX 1.x |
| App Android | 3 chế độ; dịch vụ nền máy NCT (BLE + gửi nhịp tim) | Flutter |
| Web CMS | 2 vai trò; realtime qua Socket.IO | React + Vite + Ant Design |
| Vòng tay | Đo nhịp tim, SpO2, đeo, pin; phát hiện ngã; nút SOS; BLE GATT | nRF52840 + MAX30102 + MPU6050 |

### 3.1 Nhóm nghiệp vụ backend & dữ liệu sở hữu

Nhóm nghiệp vụ là **tên file** trong các lớp (`routes/x.routes.js`, `controllers/x.controller.js`, `services/x.service.js`) —
không phải thư mục (ADR-19). Model chỉ được service cùng nhóm ghi; nhóm khác cần thì gọi service đó.

| Nhóm | Việc | Collection ghi | FR |
|------|------|----------------|----|
| `auth` | Đăng ký, đăng nhập, TOTP, đổi mật khẩu, hồ sơ cá nhân, push token | `users`, `profiles` | FR-01..05 |
| `elders` | Hồ sơ NCT, mã gắn máy, gỡ máy, danh sách theo dõi (C04) | `elders` | FR-10, FR-12, FR-40 |
| `medicalRecords` | Hồ sơ y tế + tệp | `medical_records` | FR-11 |
| `cameras` | Camera, phiên xem trực tiếp, trạng thái từ AI | `cameras` | FR-13, FR-41, FR-33 |
| `wearables` | Ghép / gỡ vòng, kho vòng (Admin) | `wearables` | FR-14, FR-63 |
| `heartRate` | Nhận nhịp tim từ máy NCT, quy tắc bất thường, truy vấn biểu đồ | `heart_rate_readings` | FR-31, FR-42 |
| `device` | API cho máy NCT: gắn máy, `me`, SOS, nhịp tim (gọi `heartRate`, `incidents`) | `elders.device` (qua `elders`) | FR-12, FR-32 |
| `billing` | Gói (Admin), đăng ký gói, đơn, IPN VNPay/MoMo | `service_packages`, `subscriptions`, `payments` | FR-20..22, FR-62 |
| `incidents` | Tạo / gộp sự cố từ mọi nguồn, xử lý, đóng, lịch sử, media | `incidents`, `media` | FR-30, FR-43..45 |
| `missions` | Điều / hủy nhiệm vụ, trạng thái hiện trường, Rảnh/Bận | `rescue_missions`, `users.availability` (qua `users` service) | FR-44, FR-50..53 |
| `notifications` | Lưu thông báo + gọi `utils/push.js` + phát Socket.IO | `notifications` | FR-55, FR-43 |
| `admin` | Tài khoản người thân / nhân viên, phân công, thống kê | `users`, `elders.assignedTo` (qua service) | FR-60, FR-61, FR-64, FR-65 |
| `internal` | API cho `ai` và `mediamtx` | — (gọi service khác) | FR-30, FR-33, FR-41 |

### 3.2 App một APK, ba chế độ
- **Chọn chế độ khi mở** (FSD §3.1): có khóa thiết bị → Chế độ NCT; có phiên → theo vai trò `FAMILY` / `RESPONDER`; không → E01.
- **Dịch vụ nền** (`flutter_foreground_task`) **chỉ chạy trên máy NCT**: kết nối vòng tay có tên `EC-<mã vòng>` (mã lấy từ
  `GET /device/me` mỗi 60 s), gửi `POST /device/heart-rate` mỗi CFG-04 (lô ≤ 300 bản ghi chưa gửi cũ nhất, đệm RAM ≤ 1 giờ).
  Nhận notify `sosButton` / `fallAlert` từ vòng → lấy GPS → `POST /device/sos` với `cause` `SOS` / `FALL` → mở E04 (CR-05).
- Máy người thân / hiện trường **không** có dịch vụ nền; nhận việc qua FCM.

## 4. Luồng dữ liệu chính

### 4.1 Gắn máy NCT bằng QR (FR-12, BP 1.2.1)
```mermaid
sequenceDiagram
  participant F as App người thân (F07)
  participant B as backend
  participant E as Máy NCT (E01)
  F->>B: POST /elders/:id/pair-code
  B-->>F: {code, expiresAt} (code lưu dạng băm, hạn CFG-01)
  F->>F: hiện QR eldercare://pair?code=...
  E->>B: POST /device/pair {code}
  B->>B: tìm elder theo băm(code), còn hạn → sinh deviceKey, lưu băm, xóa code
  B-->>E: {elderId, deviceKey}
  loop mỗi 2 s
    F->>B: GET /elders/:id/pair-status
  end
  B-->>F: {paired: true}
```

### 4.2 Phát hiện → sự cố → cảnh báo CMS (FR-30, FR-31, FR-32, FR-34, FR-43) — luồng quan trọng nhất
```mermaid
sequenceDiagram
  participant S as Nguồn (ai / máy NCT / NV)
  participant B as backend (incidents.service)
  participant C as Cloudinary
  participant K as CMS (Socket.IO)
  S->>B: phát hiện {elderId, source, ...}
  B->>B: NCT có gói còn hiệu lực? (QT-11) — không: SOS → push SOS_NO_PLAN, dừng
  B->>B: có sự cố NEW/IN_PROGRESS? → gộp (QT-05) : tạo mới, handledBy = elder.assignedTo (QT-06)
  B-->>S: 201 (trả ngay, không chờ Cloudinary)
  par tải media (camera)
    B->>C: upload ảnh + clip (authenticated), thử lại 3 lần
    B->>B: lưu media {publicId}
  and cảnh báo
    B->>K: incident.new → room user:<handledBy> (hoặc room monitors nếu chưa phân công)
    B->>B: chỉ khi TẠO mới: push INCIDENT_NEW → người thân (FR-46)
  end
```
- `ai`: `POST /internal/detections` (multipart). Máy NCT: `POST /device/sos` — nút trên app / nút trên vòng (`cause=SOS` → nguồn
  `SOS`) hoặc vòng báo ngã (`cause=FALL` → nguồn `WEARABLE_FALL`, cần Advanced như nhịp tim); nhịp tim: §4.3. NV: `POST /incidents`.
- Tạo / gộp sự cố chạy trong **một hàm** `incidents.service.raise(elderId, source, payload)` — mọi nguồn đi qua đây.
- Chống tạo trùng khi hai nguồn tới cùng lúc: **unique index một phần** `{elderId}` với `status ∈ {NEW, IN_PROGRESS}` → insert
  thứ hai lỗi trùng khóa → chuyển sang gộp.

### 4.3 Nhịp tim (FR-31, FR-42)
1. Vòng tay notify nhịp tim và SpO2 mỗi 1 s → máy NCT lấy giá trị mới nhất mỗi CFG-04 (1 s) kèm `spo2`, `worn`, `battery`.
   SpO2 chỉ lưu và hiển thị, không vào quy tắc bất thường (D-56).
2. `POST /device/heart-rate {readings[]}` → `heartRate.service`: kiểm gói **Advanced** còn hiệu lực (QT-11) → `insertMany` vào
   time-series → cập nhật `wearables.lastSeenAt`, `battery`, `worn`.
3. **Quy tắc bất thường** (hàm thuần `isAbnormal(readings, cfg)` — có unit test): lấy bản ghi `worn=true` trong CFG-03 gần nhất;
   đủ ≥ 6 bản ghi và **tất cả** < 45 hoặc **tất cả** > 130 → `incidents.raise(elderId, 'HEART_RATE', {series})`.
4. CMS C04 / C05 và app F14 hỏi `GET /elders/:id/heart-rate/latest` mỗi 10 s khi đang mở (không socket cho nhịp tim).

### 4.4 Xử lý sự cố & nhiệm vụ cứu hộ (FR-44, FR-50..52, BP 1.2.2)
```mermaid
sequenceDiagram
  participant M as CMS NV theo dõi (C07)
  participant B as backend
  participant R as App NV hiện trường (R02)
  participant P as FCM
  M->>B: POST /incidents/:id/start → IN_PROGRESS
  M->>B: GET /responders/available
  M->>B: POST /incidents/:id/missions {responderId}
  B->>B: transaction: users.findOneAndUpdate({_id, role:RESPONDER, availability:AVAILABLE, status:ACTIVE} → BUSY)<br/>null → RESPONDER_NOT_AVAILABLE<br/>kiểm không có nhiệm vụ đang chạy → insert rescue_missions ASSIGNED
  B->>P: MISSION_ASSIGNED → NV hiện trường; INCIDENT_DISPATCHED → người thân + máy NCT
  B-->>M: 201 + socket incident.updated
  R->>B: PUT /missions/:id/status HANDLING → COMPLETED (đúng thứ tự, QT-08)
  B->>B: COMPLETED: transaction {mission COMPLETED, user AVAILABLE, incident CLOSED RESCUED}
  B->>P: INCIDENT_CLOSED → người thân + máy NCT
  B-->>M: socket incident.updated
```
- **Gọi xe ngoài / đóng không cần xử lý:** cập nhật có điều kiện `status: IN_PROGRESS` (hoặc `NEW` với đóng) và không có nhiệm vụ
  đang chạy → `CLOSED` + push `INCIDENT_CLOSED` (thông báo hoàn tất — swimlane 1.2.2).
- **Người thân phản hồi** (FR-46, `POST /incidents/:id/family-response`): `NEED_HELP` → lưu + socket `incident.updated`;
  `SELF_HANDLE` → transaction {nhiệm vụ đang chạy → `CANCELLED`, NV hiện trường → `AVAILABLE`, sự cố → `CLOSED`
  `FAMILY_HANDLED`} → push `MISSION_CANCELLED` (NV hiện trường), `INCIDENT_CLOSED` (máy NCT), socket. NV theo dõi **không bị chặn**
  chờ phản hồi (D-53) — swimlane vẽ "Can handle? No → Dispatch" nhưng không có thời hạn chờ, nên phản hồi chỉ là thông tin.
- **Đổi phân công** (FR-64): `updateMany` sự cố mở của NCT sang `handledBy` mới → socket `incident.new` tới người mới, `incident.updated` tới người cũ.

### 4.5 Thanh toán → IPN → kích hoạt (FR-21, FR-22)
```mermaid
sequenceDiagram
  participant F as App (F16/F17)
  participant B as backend (billing)
  participant G as VNPay / MoMo
  F->>B: POST /elders/:id/subscriptions {packageId, provider, acceptTerms, acceptCamera}
  B->>B: kiểm gói ACTIVE, QT-04 → insert subscription PENDING + payment PENDING (orderId ngẫu nhiên, amount = giá)
  B->>G: tạo giao dịch (ký HMAC)
  G-->>B: payUrl
  B-->>F: {paymentId, payUrl}
  F->>G: mở payUrl (Custom Tabs), người dùng trả tiền
  G->>B: IPN (qua Funnel)
  B->>B: kiểm chữ ký → tìm đơn → so amount → transaction:<br/>payments.updateOne({orderId, status:PENDING} → PAID)<br/>nếu modified=1: tính start/end (QT-04), subscription ACTIVE
  B-->>G: mã phản hồi theo chuẩn cổng
  B->>F: push SUBSCRIPTION_ACTIVE
  loop F17 mỗi 2 s ≤ 60 s
    F->>B: GET /payments/:id
  end
```

### 4.6 Xem camera trực tiếp (FR-41)
1. App / CMS `POST /cameras/:id/live` → kiểm quyền (QT-02) và camera `ONLINE` → tạo **token phiên xem** (JWT ngắn hạn CFG-11, chứa
   `cameraId`) → trả `hlsUrl = https://<funnel>/live/cam_<id>/index.m3u8?token=…`.
2. MediaMTX đọc RTSP theo path `cam_<id>` mà backend khai qua **API điều khiển MediaMTX** khi thêm / sửa / xóa camera và lúc
   khởi động (`source` = `rtspUrl` đã giải mã, `sourceOnDemand: yes` — chỉ kéo luồng khi có người xem; LLD §2.4) và gọi hook
   `POST /internal/live-auth {path, query}` mỗi lần có người mở luồng → backend kiểm token → 200 / 401.

### 4.7 Đăng nhập Admin có TOTP (FR-02, FR-03)
`POST /auth/login` đúng mật khẩu + vai trò `ADMIN` → trả `{totpRequired, totpSetup, tempToken}` (JWT 5 phút, `purpose: totp`)
→ C02 → lần đầu `POST /auth/totp/setup` (sinh secret, lưu tạm mã hóa, trả `otpauthUrl` + ảnh QR) → `POST /auth/totp/verify
{code}` (`otplib.authenticator.verify`, cửa sổ ±1) → lưu `totpEnabled=true` → trả token CMS.

### 4.8 Vòng kiểm thiết bị (FR-33)
`jobs/deviceMonitor.js`: `setInterval(check, 60_000)` khởi động cùng backend. Mỗi lần: tìm vòng tay `ASSIGNED` có `lastSeenAt <
now − CFG-05` và `offlineNotified=false` → push `DEVICE_OFFLINE` người thân, đặt `offlineNotified=true` (có dữ liệu mới thì
đặt lại `false`); tương tự máy NCT (`elders.device.lastSeenAt`). Camera: `ai` báo trạng thái khi đổi → `cameras.service` push ngay.
Đây là **việc định kỳ duy nhất** của hệ thống (ADR-22).

## 5. Tích hợp ngoài

| Tích hợp | Hướng | Giao thức / xác thực | Ghi chú |
|----------|-------|----------------------|---------|
| `ai` → backend | `GET /internal/cameras`, `POST /internal/detections`, `PUT /internal/cameras/:id/status` | REST trong mạng Docker, **cổng 3001** (Funnel không map), header `X-Service-Token` | Không qua Funnel; `ai` thử lại 3 lần, giữ phát hiện trong RAM ≤ 5 phút |
| `mediamtx` → backend | `POST /internal/live-auth` | HTTP hook (`authMethod: http`) | §4.6 |
| Socket.IO | backend → CMS | namespace `/cms`, xác thực token CMS khi `connection`; room `user:<id>`, `monitors` | Sự kiện: `incident.new`, `incident.updated`, `elder.updated` (api-spec §4) |
| FCM | backend → app | `firebase-admin` service account | `utils/push.js` — 1 hàm (D-50) |
| Cloudinary | backend ↔ Cloudinary | `CLOUDINARY_URL` | `utils/media.js` — upload / signedUrl / destroy; thư mục `eldercare/incidents/<id>`, `eldercare/medical/<elderId>` |
| VNPay / MoMo | 2 chiều | HMAC-SHA512 / HMAC-SHA256 | IPN qua Funnel; return URL chỉ hiện trang "Quay lại ứng dụng" |
| Vòng tay | BLE GATT → máy NCT | Just Works | techstack §3.5, LLD §2.5 |
| MongoDB Atlas | backend → Atlas | `MONGO_URI` (`mongodb+srv`, TLS, user `eldercare_app` quyền readWrite) | Network Access chỉ cho IP máy nhóm + PC demo (ADR-28) |

## 6. Hạ tầng & môi trường

| Hạng mục | Giá trị |
|----------|---------|
| Container | `backend` (3000 ra Funnel; 3001 chỉ `/internal/*` trong mạng Docker), `ai` (GPU, không mở cổng), `mediamtx` (8888 HLS, 8554 RTSP nội bộ) |
| Ra ngoài | Tailscale Funnel: `https://<máy>.ts.net/` → backend 3000 (API, CMS, Socket.IO); `/live/` → mediamtx 8888 |
| Môi trường | Chỉ 1 môi trường demo (= UAT); dữ liệu seed giả; khóa sandbox |
| Khởi động | `docker compose up -d`; `restart: unless-stopped`; script seed tạo Admin đầu tiên + gói mẫu + vòng tay mẫu |
| CSDL | MongoDB Atlas M0, database `eldercare`. Test tự động chạy trên Mongo local (`eldercare_test`) |
| Sao lưu | `mongodump --uri <Atlas>` hằng ngày về PC (Task Scheduler) giữ 7 bản — M0 không có sao lưu tự động |

## 7. Xuyên suốt (cross-cutting)

### 7.1 Xác thực & phân quyền
- **Không dùng middleware riêng** — kiểm tra nằm trong service, dòng đầu controller gọi: `authService.checkLogin(req)` — kiểm JWT,
  `tokenVersion`, `status`, `mustChangePassword`; vai trò do từng service kiểm (`FORBIDDEN`); `deviceService.checkDevice(req)` — kiểm
  `X-Device-Key` (băm SHA-256 so với `elders.device.keyHash`); `authService.checkServiceToken(req)` — `X-Service-Token`.
- **Quan hệ dữ liệu** (QT-02) kiểm trong **service** bằng 3 hàm dùng chung `utils/access.js`: `canAccessElder(user, elder)`,
  `canAccessIncident(user, incident)`, `canAccessMission(user, mission)` — sai → `FORBIDDEN`.
- CMS và app dùng cùng `POST /auth/login`, phân biệt bằng `channel` (CMS chỉ nhận `ADMIN`/`MONITOR`; app chỉ `FAMILY`/`RESPONDER`).

### 7.2 Bảo vệ dữ liệu
- AES-256-GCM (`utils/crypto.js`) cho `cameras.rtspUrl`, `medical_records.medicalHistory`, `users.totpSecret`.
- Media Cloudinary `authenticated`, API chỉ trả URL có chữ ký 1 giờ (QT-16).
- Push không PII (QT-15). Log không PII (`pino` redact `phone`, `password`, `rtspUrl`, `medicalHistory`).
- TTL 30 ngày cho `heart_rate_readings`.

### 7.3 Log, giám sát, lỗi
- Hàm xử lý lỗi duy nhất (cuối `app.js`) chuyển `AppError(code, httpStatus, message)` thành envelope lỗi (api-spec §1.3).
- Healthcheck `GET /health` (backend + Mongo) cho Docker.

### 7.4 Cấu hình
- Hằng số nghiệp vụ CFG-01..15 trong `config/constants.js` (CFG-16 SĐT hỗ trợ là hằng số của app / CMS) (không có màn cấu hình — D-41); bí mật trong `.env`.

## 8. Quyết định kiến trúc (ADR ngắn)

**Giữ:** ADR-01 (monolith + AI riêng), ADR-02 (Mongo replica set — từ CR-04 do Atlas cung cấp), ADR-05 (AI ↔ backend REST nội bộ), ADR-07 (xem trực
tiếp MediaMTX + hook — mở rộng: nhân viên theo dõi xem camera NCT được giao, D-44), ADR-08 (1 PC + Tailscale Funnel), ADR-10 (push
chỉ mang mã), ADR-13 (VNPay/MoMo trực tiếp, chỉ IPN kích hoạt), ADR-14 (vòng tay tự chế qua BLE máy NCT — rút gọn GATT),
ADR-19 (Express 5 + JavaScript chia lớp).

**Hết hiệu lực ở v2.0:** ADR-03 (jobs), ADR-04 ("Tôi ổn" ở server), ADR-06, ADR-09 (thay bằng ADR-25), ADR-11 (thay bằng ADR-20),
ADR-12 (thay bằng ADR-24), ADR-15, ADR-16 (bỏ ngưỡng trên máy NCT và ngã điện thoại), ADR-17 (thay bằng ADR-21), ADR-18 (thay bằng ADR-23).

**Mới ở v2.0 (CR-03):**
- **ADR-20 — Một app, ba chế độ theo vai trò.** Bối cảnh: D-45 nhân viên hiện trường có tài khoản, dùng điện thoại. → Thêm
  thư mục `responder_mode/`, chọn chế độ theo `user.role`; không thêm APK. → Một bản build, chia sẻ đăng nhập / push.
- **ADR-21 — Sự cố định tuyến theo phân công; nhiệm vụ cứu hộ là thực thể riêng.** Bối cảnh: RDS — Admin giao NCT cho NV theo
  dõi, NV điều 1 NV hiện trường rảnh; ERD `Incident 1–N Rescue_Mission`. → `incidents.handledBy` lấy từ `elders.assignedTo`;
  NCT chưa phân công → room `monitors`. Điều người = 1 `findOneAndUpdate` có điều kiện `availability: AVAILABLE` (người trước
  thắng). Một sự cố nhiều nhiệm vụ theo thời gian, tối đa 1 đang chạy. → Không có leo thang tự động (R-02 của BRD).
- **ADR-22 — Bỏ bộ hẹn giờ; trạng thái theo thời gian tính khi đọc.** Bối cảnh: không còn đếm ngược, lặp chuông, leo thang,
  báo cáo tuần. → Hạn gói (QT-03), hạn đơn (CFG-09), hạn QR (CFG-01) so với `now` lúc đọc; chỉ còn `deviceMonitor` 60 s.
  → Bớt 1 collection, 14 loại job, `node-cron`; nhóm không phải giải thích bộ chạy job.
- **ADR-23 — Quyền dữ liệu theo phân công.** Bối cảnh: D-44, QT-02. → `utils/access.js` 3 hàm; Admin không xem dữ liệu sức khỏe.
- **ADR-24 — Socket.IO chỉ cho CMS; app dùng FCM + tải lại.** Bối cảnh: app không còn màn cần cập nhật tức thì (bỏ chuông, tiến
  trình ca realtime); D-50 muốn push đơn giản. → 1 namespace `/cms`; R02 / F19 tải lại khi có push hoặc mỗi 10 s.
- **ADR-25 — Không OTP; TOTP cho Admin.** Bối cảnh: D-46, D-47. → `otplib`; khôi phục TOTP bằng script máy chủ. → Rủi ro mạo
  danh SĐT (RT-09) chấp nhận ở demo.
- **ADR-26 — Media trên Cloudinary, backend là nơi duy nhất giữ khóa.** Bối cảnh: Cloudinary là actor trong RDS. → `ai` gửi tệp
  cho backend, backend tải lên; tạo sự cố không chờ tải lên xong (§4.2). → Ảnh trong nhà ra khỏi PC (RT-10), giảm bằng
  `authenticated` + URL ký.
- **ADR-28 — CSDL trên MongoDB Atlas M0 (CR-04, 2026-12-07).** Bối cảnh: cả nhóm cần dùng chung một CSDL khi lập trình, không
  phụ thuộc PC demo bật. → Backend nối Atlas qua `MONGO_URI`; Compose bỏ container `mongo`. Code không đổi (transaction,
  time-series + TTL đã thử trên M0). → Dữ liệu sức khỏe ra cloud, giới hạn 512 MB, tự sao lưu bằng `mongodump` (techstack RT-19).
- **ADR-29 — Ngã bằng vòng tay phát hiện ở firmware, đi chung đường SOS (CR-05, 2026-12-07).** Bối cảnh: chủ dự án muốn vòng
  phát hiện ngã và có nút SOS; BLE không gửi được chuỗi gia tốc 50 Hz lên server mà vẫn tiết kiệm pin. → Ngưỡng CFG-17 chạy
  trên vòng, chỉ gửi 1 notify `fallAlert`; máy NCT gọi lại `POST /device/sos` thêm trường `cause`, backend đi qua
  `incidents.raise` như mọi nguồn. → Không thêm endpoint / module; đổi ngưỡng phải nạp lại firmware (chấp nhận cho demo).
- **ADR-27 — Quy tắc nhịp tim ở backend.** Bối cảnh: RDS ghi "AI Detection Service" nhận nhịp tim; dịch vụ AI là Python GPU
  cho camera. → Hàm thuần `isAbnormal` trong `heartRate.service`, có unit test; máy NCT chỉ chuyển dữ liệu. → Cảnh báo phụ
  thuộc mạng máy NCT (chấp nhận; đệm 1 giờ gửi bù).

## 9. Điểm SA tự quyết & câu hỏi mở

| # | Nội dung | Trạng thái |
|---|----------|-----------|
| SA-01 | Một access token / lần đăng nhập, thu hồi bằng `tokenVersion` (bỏ refresh token) | Tự quyết — chờ xác nhận cùng CR-03 |
| SA-02 | Unique index một phần chống 2 sự cố mở cùng NCT (§4.2) | Tự quyết |
| SA-03 | NV theo dõi bấm "Xử lý" sự cố của NCT chưa phân công → trở thành `handledBy` (cập nhật có điều kiện `handledBy: null`) | Tự quyết |
| SA-04 | Mã gắn máy lưu băm, máy NCT nhận khóa thiết bị 1 lần | Tự quyết |
| OQ-01 | RDS ghi AI nhận nhịp tim — hiện thực theo ADR-27 | Chờ chủ dự án |

---

## ✅ Checklist trước GATE-2 (duyệt lại theo CR-03)
- [x] Kiểu kiến trúc khớp techstack T-01, T-02.
- [x] Sơ đồ có đủ 12 actor của Context Diagram RDS (NCT/máy NCT, người thân, NV theo dõi, NV hiện trường, Admin, khách qua app, AI, vòng tay, cổng thanh toán, Cloudinary, camera, FCM).
- [x] Luồng chính: gắn máy QR, phát hiện → sự cố, nhịp tim, điều người → hoàn tất, thanh toán → IPN, xem trực tiếp, TOTP, kiểm thiết bị.
- [x] ADR giữ / hết hiệu lực / mới (ADR-20..27) ghi rõ.
- [x] Chủ dự án duyệt CR-03 (GATE-CR-2, 2026-12-07).
- [x] CR-04 MongoDB Atlas (ADR-28) duyệt 2026-12-07.
- [x] CR-05 vòng tay (ADR-29): chủ dự án chọn chức năng 2026-12-07.
