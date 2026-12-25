# HLD — ElderCare

| Phiên bản | v2.4.1 | Ngày | 2026-12-25 | Người viết | SA | Trạng thái | DONE — đồng bộ theo code, chờ duyệt |
|-----------|------|------|------------|------------|----|-----------|------------------|

> **v2.4.1 (2026-12-25 — D-67):** chỉ còn địa chỉ RTSP camera được mã hóa từng trường.

> **v2.4 (2026-12-17 — rà code `dev`, sửa theo cách hệ thống đang chạy):** **bỏ TOTP** (ADR-25 sửa — code bỏ 2026-12-09);
> **camera Imou qua cloud** + backend chuyển tiếp HLS (ADR-30); **Admin duyệt camera**; **kiểm tra vòng "Chờ kiểm tra"** tách
> khỏi sự cố (ADR-31); job 60 s làm thêm Imou / chờ kiểm tra / cảnh báo tháo vòng; NCT tự hủy sự cố ("Tôi ổn"). Hạ tầng §6 theo
> thực tế: **không có Docker Compose** trong repo — backend chạy Node trên PC nhóm (Windows), CMS build + `vite preview`, MediaMTX
> là container Docker riêng, AI chạy venv trên một máy; `/internal/*` chung cổng 3000.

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
    IMC["Camera Imou (Wi-Fi)"]
    BAND["Vòng tay nRF52840"] -- BLE --> EPH["Máy NCT<br/>(app — Chế độ NCT)"]
  end
  subgraph PC["PC nhóm (Windows)"]
    BE["backend :3000<br/>Express 5 + Socket.IO"]
    WEB["CMS (vite preview :80)"]
    AI["ai (venv)<br/>Python + YOLO26-pose"]
    MTX["mediamtx (Docker)<br/>RTSP → HLS, chỉ camera RTSP"]
    AI -- REST /api/v1/internal --> BE
    MTX -- hook xác thực --> BE
  end
  CAM -- RTSP (LAN) --> AI
  CAM -- RTSP (LAN) --> MTX
  IMC -- cloud hãng --> IMOU["Imou Open Platform"]
  BE <-- gắn / gỡ, online, link HLS --> IMOU
  AI -- HLS --> IMOU
  EPH -- HTTPS --> F
  FAM["App — người thân"] -- HTTPS --> F
  RES["App — nhân viên hiện trường"] -- HTTPS --> F
  CMS["Web CMS<br/>(Admin, NV theo dõi)"] -- HTTPS + WSS --> F
  F["Tailscale Funnel<br/>eldercare.*.ts.net"] -- "/api /live /socket.io" --> BE
  F -- "/" --> WEB
  BE -- "/live/cam_*" --> MTX
  BE -- push --> FCM["FCM"] -.-> EPH & FAM & RES
  BE -- TLS (IP được cho phép) --> DB[("MongoDB Atlas M0<br/>MongoDB 8")]
  BE <-- tệp / URL ký --> CLD["Cloudinary"]
  BE <-- tạo GD / IPN --> PG["VNPay / MoMo"]
  PG -- IPN --> F
```

## 3. Thành phần chính

| Thành phần | Trách nhiệm | Công nghệ |
|-----------|-------------|-----------|
| `backend` | Mọi API, phân quyền, sự cố, nhiệm vụ, thanh toán, push, Socket.IO CMS, chuyển tiếp `/live/*` (MediaMTX cho RTSP, cloud Imou cho Imou), gắn camera Imou, vòng kiểm thiết bị 60 s | Express 5, Mongoose 8 |
| MongoDB Atlas (ngoài PC — CR-04) | Dữ liệu (17 collection — LLD §1) | Atlas M0, MongoDB 8, replica set có sẵn |
| `ai` | Lấy danh sách camera (đã duyệt) mỗi 60 s, đọc RTSP / HLS Imou, phát hiện ngã, gửi ảnh + clip (vẽ bộ xương khi `AI_DRAW=1`); báo trạng thái camera | Python 3.12, YOLO26-pose, OpenCV, ffmpeg |
| `mediamtx` | Chuyển RTSP → HLS cho xem trực tiếp camera **RTSP**; hỏi backend mỗi lần mở luồng | MediaMTX 1.x |
| Imou Open Platform (ngoài) | Tài khoản ElderCare giữ camera Imou của người nhà; trạng thái online; link HLS | REST API hãng (`IMOU_*`) |
| App Android | 3 chế độ; dịch vụ nền máy NCT (BLE + gửi nhịp tim) | Flutter |
| Web CMS | 2 vai trò; realtime qua Socket.IO | React + Vite + Ant Design |
| Vòng tay | Đo nhịp tim, SpO2, đeo, pin; phát hiện ngã; nút SOS; BLE GATT | nRF52840 + MAX30102 + MPU6050 |

### 3.1 Nhóm nghiệp vụ backend & dữ liệu sở hữu

Nhóm nghiệp vụ là **tên file** trong các lớp (`routes/x.routes.js`, `controllers/x.controller.js`, `services/x.service.js`) —
không phải thư mục (ADR-19). Model chỉ được service cùng nhóm ghi; nhóm khác cần thì gọi service đó.

| Nhóm | Việc | Collection ghi | FR |
|------|------|----------------|----|
| `auth` | Đăng ký, đăng nhập, đổi mật khẩu, hồ sơ cá nhân, push token (không TOTP) | `users`, `profiles` | FR-01, FR-02, FR-04, FR-05 |
| `elders` | Hồ sơ NCT, mã gắn máy, gỡ máy, danh sách theo dõi (C04) | `elders` | FR-10, FR-12, FR-40 |
| `medicalRecords` | Hồ sơ y tế (lần khám Mẫu số 03) + tệp | `medical_records` | FR-11 |
| `cameras` (+ `imou`, `imouLive`) | Camera RTSP / Imou, duyệt camera (Admin), phiên xem trực tiếp, trạng thái từ AI / cloud | `cameras` | FR-13, FR-41, FR-33, FR-63 |
| `wearables` (+ `notWorn`) | Ghép / gỡ vòng, kho vòng (Admin, Excel, nhật ký), giám sát đeo vòng, báo nhân viên trực, kiểm tra vòng chờ kiểm tra (`wearable-checks`) | `wearables`, `wearable_events`, `wearable_reports` | FR-14, FR-63, FR-66 |
| `heartRate` | Nhận nhịp tim từ máy NCT, quy tắc bất thường, truy vấn biểu đồ | `heart_rate_readings` | FR-31, FR-42 |
| `device` | API cho máy NCT: gắn máy, `me`, SOS, nhịp tim (gọi `heartRate`, `incidents`) | `elders.device` (qua `elders`) | FR-12, FR-32 |
| `billing` | Gói (Admin, lịch sử sửa), đăng ký gói, đơn, IPN VNPay/MoMo | `service_packages`, `package_histories`, `subscriptions`, `payments` | FR-20..22, FR-62 |
| `incidents` | Tạo / gộp sự cố từ mọi nguồn, xử lý, đóng, lịch sử, media | `incidents`, `media` | FR-30, FR-43..45 |
| `missions` | Điều / hủy nhiệm vụ, trạng thái hiện trường, Rảnh/Bận | `rescue_missions`, `users.availability` (qua `users` service) | FR-44, FR-50..53 |
| `notifications` | Lưu thông báo + gọi `utils/push.js` + phát Socket.IO | `notifications` | FR-55, FR-43 |
| `admin` | Tài khoản người thân / nhân viên, phân công, thống kê | `users`, `elders.assignedTo` (qua service) | FR-60, FR-61, FR-64, FR-65 |
| `internal` | API cho `ai` và `mediamtx` (`/api/v1/internal/*`, cùng cổng 3000) | — (gọi service khác) | FR-30, FR-33, FR-41 |

### 3.2 App một APK, ba chế độ
- **Chọn chế độ khi mở** (FSD §3.1): có khóa thiết bị → Chế độ NCT; có phiên → theo vai trò `FAMILY` / `RESPONDER`; không → E01.
- **Dịch vụ nền** (`flutter_foreground_task`) **chỉ chạy trên máy NCT**: kết nối vòng tay có tên `EC-<mã vòng>` (mã lấy từ
  `GET /device/me` mỗi 60 s và ngay khi có push `WEARABLE_CHANGED`), gửi `POST /device/heart-rate` mỗi CFG-04 (1 s; lô ≤ 300 bản ghi chưa gửi cũ nhất, đệm RAM ≤ 1 giờ).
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
1. App / CMS `POST /cameras/:id/live` → kiểm quyền (QT-02), camera **đã duyệt**, bật và `ONLINE` → tạo **token phiên xem** (JWT
   ngắn hạn CFG-11, chứa `cameraId`) → trả `hlsUrl` + `token` (trình phát gửi ở header `Authorization`).
2. **Camera RTSP:** `hlsUrl = https://<funnel>/live/cam_<id>/index.m3u8?token=…`; backend chuyển tiếp `/live/*` sang HLS MediaMTX.
   MediaMTX đọc RTSP theo path `cam_<id>` mà backend khai qua **API điều khiển MediaMTX** cho camera bật + đã duyệt (khi thêm / sửa
   / xóa / duyệt và lúc khởi động; `sourceOnDemand: yes` — LLD §2.4) và gọi hook `POST /api/v1/internal/live-auth {path, query}`
   mỗi lần có người đọc luồng → backend kiểm token → 200 / 401.
3. **Camera Imou (ADR-30):** backend hỏi cloud camera có online, lấy link HLS của cloud (nhớ trong bộ nhớ) → `hlsUrl =
   https://<funnel>/live/imou/cam_<id>/index.m3u8?token=…`; backend tải playlist của cloud, đổi mỗi đoạn thành
   `…/seg?u=<base64url>&token=` và chuyển tiếp đoạn video (chỉ tới máy chủ Imou — chống SSRF). **Không cần MediaMTX.**

### 4.7 Đăng nhập (FR-02) — Admin không còn TOTP
`POST /auth/login {phone, password, channel}` → kiểm khóa tạm CFG-10, mật khẩu (argon2id), trạng thái, kênh ↔ vai trò → trả
`{token, me}` cho mọi vai trò. TOTP cho Admin (FR-03, ADR-25 cũ) **bỏ 2026-12-09**. Mật khẩu tạm (`mustChangePassword`) không chặn
API — app (F03) và CMS (C03) chỉ nhắc nên đổi (QT-13).

### 4.8 Vòng kiểm thiết bị (FR-33, FR-63, FR-13)
`jobs/deviceMonitor.js`: `setInterval(checkOnce, 60_000)` khởi động cùng backend. Mỗi lượt: (1) vòng tay `ASSIGNED` / máy NCT có
`lastSeenAt < now − CFG-05` chưa báo → đánh dấu `offlineNotified` trước rồi push `DEVICE_OFFLINE` người thân (có dữ liệu mới thì đặt
lại `false`); (2) hỏi cloud Imou trạng thái camera Imou → đổi ONLINE / OFFLINE (OFFLINE thì push); (3) vòng `ASSIGNED` không tín hiệu
quá CFG-19 (24 giờ) → `PENDING_CHECK`; (4) vòng tháo ≥ CFG-18 (12 giờ) → socket `wearable.notWorn` tới Admin, nhắc lại mỗi 12 giờ.
Camera RTSP: `ai` báo trạng thái khi đổi → `cameras.service` push ngay. Đây là **việc định kỳ duy nhất** của hệ thống (ADR-22).

### 4.9 Kiểm tra vòng "Chờ kiểm tra" (FR-66, ADR-31)
Admin "Báo nhân viên trực" (`wearable_reports` `OPEN`, socket `wearable.report` tới NV theo dõi phụ trách) → NV theo dõi tiếp nhận →
điều NV hiện trường (push `WEARABLE_CHECK_ASSIGNED`, không đổi Rảnh / Bận) → NV hiện trường (R04) hoặc NV theo dõi cập nhật kết
quả → vòng `ASSIGNED` / `BROKEN` / `LOST`, lần báo `RESOLVED`, push `WEARABLE_CHECK_DONE` người thân, socket `wearable.updated`
tới Admin + NV theo dõi.

## 5. Tích hợp ngoài

| Tích hợp | Hướng | Giao thức / xác thực | Ghi chú |
|----------|-------|----------------------|---------|
| `ai` → backend | `GET /api/v1/internal/cameras`, `POST …/detections`, `PUT …/cameras/:id/status` | REST tới `BACKEND_URL` (mặc định `http://localhost:3000/api/v1`), **cùng cổng 3000** với API, header `X-Service-Token` | `ai` thử lại 3 lần mỗi 5 s; chỉ một máy chạy AI |
| `mediamtx` → backend | `POST /api/v1/internal/live-auth` | HTTP hook (`authMethod: http`); MediaMTX nghe API 9997 + HLS 8888 chỉ trong máy | §4.6 |
| Imou Open Platform | backend ↔ cloud hãng; `ai` → HLS của cloud | `IMOU_APP_ID` / `IMOU_APP_SECRET` / `IMOU_DATACENTER=sg` (token API tự lấy) | `imou.service`: gắn / gỡ camera (serial + Safety Code), online, link HLS; `imouLive.service`: chuyển tiếp HLS |
| Socket.IO | backend → CMS | namespace `/cms`, xác thực token CMS khi `connection`; room `user:<id>`, `monitors`, `admins` | Sự kiện: `incident.new`, `incident.updated`, `elder.updated`, `wearable.notWorn`, `wearable.report`, `wearable.updated` (api-spec §4) |
| FCM | backend → app | `firebase-admin` service account (`FIREBASE_SERVICE_ACCOUNT`); app cần `--dart-define=FIREBASE_*` | `utils/push.js` — 1 hàm (D-50); kênh `sos` / `mission` / `general` |
| Cloudinary | backend ↔ Cloudinary | `CLOUDINARY_URL` | `utils/media.js` — upload / signedUrl / destroy; thư mục `eldercare/incidents/<id>`, `eldercare/medical/<elderId>` |
| VNPay / MoMo | 2 chiều | HMAC-SHA512 / HMAC-SHA256 | IPN qua Funnel; return URL chỉ hiện trang "Quay lại ứng dụng" |
| Vòng tay | BLE GATT → máy NCT | Just Works | techstack §3.5, LLD §2.8 |
| MongoDB Atlas | backend → Atlas | `MONGO_URI` (`mongodb+srv`, TLS, user `eldercare_app` quyền readWrite) | Network Access chỉ cho IP máy nhóm + PC demo (ADR-28) |

## 6. Hạ tầng & môi trường

| Hạng mục | Giá trị |
|----------|---------|
| Tiến trình (PC nhóm, Windows) | `backend` — `npm start` (Node 24, cổng 3000: API, Socket.IO, `/live/*`, `/api/v1/internal/*`); `cms` — `npm run build` + `vite preview` cổng 80; `mediamtx` — container Docker `--restart unless-stopped` (API 9997, HLS 8888 chỉ `127.0.0.1`; chỉ cần cho camera RTSP); `ai` — `python main.py` trong venv trên **một** máy có GPU (không mở cổng). **Repo không có Docker Compose** (kế hoạch ban đầu của techstack) |
| Ra ngoài | Tailscale Funnel `https://eldercare.<tailnet>.ts.net`: `/` → CMS :80; `/api`, `/live`, `/socket.io` → backend :3000. `PUBLIC_URL` và `API_URL` của APK bản phát hành dùng địa chỉ này |
| Dev | Backend `npm run dev` (`node --watch`); CMS `npm run dev` (Vite 5173, proxy `/api`, `/live`, `/socket.io` → 3000); app `flutter run --dart-define=API_URL=…` |
| Môi trường | Chỉ 1 môi trường demo (= UAT); dữ liệu seed giả; khóa sandbox |
| Khởi động | Script trên PC nhóm: `git pull` → `docker start mediamtx` → chạy backend + CMS preview (không tự chạy lại sau khi khởi động lại máy). `npm run seed` tạo Admin đầu tiên + gói mẫu + vòng tay mẫu + NCT demo |
| CSDL | MongoDB Atlas M0, database `eldercare`. Test tự động (Jest) chạy trên `mongodb-memory-server` (replica set trong bộ nhớ) — không đụng Atlas |
| Sao lưu | `mongodump --uri <Atlas>` hằng ngày về PC (Task Scheduler) giữ 7 bản — M0 không có sao lưu tự động |

## 7. Xuyên suốt (cross-cutting)

### 7.1 Xác thực & phân quyền
- **Không dùng middleware riêng** — kiểm tra nằm trong service, dòng đầu controller gọi: `authService.checkLogin(req)` — kiểm JWT,
  `tokenVersion`, `status` (không chặn `mustChangePassword`); vai trò do từng service kiểm (`FORBIDDEN`); `deviceService.checkDevice(req)` — kiểm
  `X-Device-Key` (băm SHA-256 so với `elders.device.keyHash`); `authService.checkServiceToken(req)` — `X-Service-Token`.
- **Quan hệ dữ liệu** (QT-02) kiểm trong **service** bằng 3 hàm dùng chung `utils/access.js`: `canAccessElder(user, elder)`,
  `canAccessIncident(user, incident)`, `canAccessMission(user, mission)` — sai → `FORBIDDEN`.
- CMS và app dùng cùng `POST /auth/login`, phân biệt bằng `channel` (CMS chỉ nhận `ADMIN`/`MONITOR`; app chỉ `FAMILY`/`RESPONDER`).

### 7.2 Bảo vệ dữ liệu
- AES-256-GCM (`utils/crypto.js`) chỉ cho `cameras.rtspUrl`. Hồ sơ y tế, CCCD, tiền sử bệnh, lịch thuốc lưu chữ thường, bảo vệ bằng phân quyền (D-67). Safety Code camera Imou không lưu.
- Media Cloudinary `authenticated`, API chỉ trả URL có chữ ký 1 giờ (QT-16).
- Push không PII (QT-15); nội dung có tên NCT chỉ nằm ở bản ghi `notifications` (xem sau đăng nhập). Log bằng `console` — code
  không log mật khẩu / RTSP / hồ sơ y tế (không có thư viện log riêng).
- TTL 30 ngày cho `heart_rate_readings`.

### 7.3 Log, giám sát, lỗi
- Hàm xử lý lỗi duy nhất (cuối `app.js`) chuyển `AppError(code, httpStatus, message)` thành envelope lỗi (api-spec §1.3).
- Healthcheck `GET /health` (backend + Mongo). Luồng HLS đứt giữa chừng chỉ đóng yêu cầu đó (`stream.pipeline`), camera dữ liệu hỏng
  không làm sập lúc khởi động.

### 7.4 Cấu hình
- Hằng số nghiệp vụ CFG-01..15, CFG-18, CFG-19 trong `config/constants.js` (CFG-16 SĐT hỗ trợ là hằng số của app / CMS) (không có màn cấu hình — D-41); bí mật trong `.env`.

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
- **ADR-23 — Quyền dữ liệu theo phân công.** Bối cảnh: D-44, QT-02. → `utils/access.js` 3 hàm; Admin không xem dữ liệu sức khỏe. (Ngoại lệ 2026-12-13, NFR-16: biểu đồ nhịp tim 24 giờ ở C12 → Vòng tay → Đang dùng, API riêng #85.)
- **ADR-24 — Socket.IO chỉ cho CMS; app dùng FCM + tải lại.** Bối cảnh: app không còn màn cần cập nhật tức thì (bỏ chuông, tiến
  trình ca realtime); D-50 muốn push đơn giản. → 1 namespace `/cms`; R02 / F19 tải lại khi có push hoặc mỗi 10 s.
- **ADR-25 — Không OTP; ~~TOTP cho Admin~~ (sửa 2026-12-09: bỏ TOTP, Admin chỉ dùng mật khẩu + khóa tạm CFG-10).** Bối cảnh: D-46, D-47. → ~~`otplib`; khôi phục TOTP bằng script máy chủ~~. → Rủi ro mạo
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
- **ADR-30 — Camera Wi-Fi Imou qua cloud hãng, backend chuyển tiếp HLS (2026-12-14 / 2026-12-16).** Bối cảnh: góp ý GV "người
  nhà chỉ cần quét QR và cho phép" — RTSP buộc camera cùng mạng máy chủ và người nhà phải biết địa chỉ / mật khẩu. → `Camera.provider
  = IMOU`: quét tem (serial + Safety Code) → backend gắn camera vào tài khoản ElderCare trên Imou Open Platform; trạng thái hỏi cloud
  trong job 60 s; AI đọc link HLS của cloud như RTSP; xem trực tiếp qua `/live/imou/…` (backend chuyển tiếp, chỉ tới máy chủ Imou)
  → **không cần MediaMTX** cho Imou. Đánh đổi: phụ thuộc cloud + khóa Imou Open Platform (demo — không commit); camera phải gỡ khỏi
  Imou Life trước khi thêm. RTSP giữ nguyên làm phương án "camera khác".
- **ADR-31 — Kiểm tra vòng tay "Chờ kiểm tra" là luồng riêng, không dùng sự cố / nhiệm vụ cứu hộ (2026-12-14).** Bối cảnh: mỗi NCT
  chỉ có 1 sự cố mở (QT-05) — nếu biến việc thiết bị thành sự cố, cú ngã thật sẽ bị gộp vào. → Collection `wearable_reports`
  (`OPEN → ACCEPTED → DISPATCHED → RESOLVED`, mỗi vòng ≤ 1 lần chưa xong), API `/wearable-checks`, điều NV hiện trường **không** đổi
  Rảnh / Bận (cứu hộ luôn ưu tiên), không âm báo / không tô đỏ ở CMS.
- **ADR-32 — Admin duyệt camera người thân thêm (2026-12-15).** → `cameras.approval`; chưa duyệt thì không khai MediaMTX, AI không
  phân tích, không xem trực tiếp; đổi nguồn hình → duyệt lại. Admin vẫn không xem hình (QT-02).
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
- [x] Luồng chính: gắn máy QR, phát hiện → sự cố, nhịp tim, điều người → hoàn tất, thanh toán → IPN, xem trực tiếp (RTSP + Imou), đăng nhập, kiểm thiết bị, kiểm tra vòng.
- [x] v2.4: đối chiếu code + cách chạy thật trên PC nhóm (2026-12-17); ADR-25 sửa, ADR-30..32 mới.
- [x] ADR giữ / hết hiệu lực / mới (ADR-20..27) ghi rõ.
- [x] Chủ dự án duyệt CR-03 (GATE-CR-2, 2026-12-07).
- [x] CR-04 MongoDB Atlas (ADR-28) duyệt 2026-12-07.
- [x] CR-05 vòng tay (ADR-29): chủ dự án chọn chức năng 2026-12-07.
