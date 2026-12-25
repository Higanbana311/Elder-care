# Techstack — ElderCare

| Phiên bản | v2.4.1 | Ngày | 2026-12-25 | Người viết | SA | Trạng thái | DONE — đồng bộ theo code, chờ duyệt |
|-----------|------|------|------------|------------|----|-----------|------------------|

> **v2.4.1 (2026-12-25 — D-67):** mã hóa từng trường chỉ còn dùng cho `rtspUrl`.

> **v2.4 (2026-12-17 — đối chiếu `package.json`, `pubspec.yaml`, `requirements.txt` và cách chạy thật):** **bỏ** `otplib` /
> `qrcode` (TOTP bỏ 2026-12-09), `pino` (log bằng `console`), `flutter_riverpod`, `go_router`, `fl_chart` (biểu đồ vẽ tay bằng
> `CustomPainter`), `flutter_local_notifications` (kênh thông báo tạo trong `MainActivity.kt`), TanStack Query, Vitest (chưa có test
> CMS), ESLint/Prettier (CMS dùng `oxlint`). **Thêm:** Imou Open Platform (camera Wi-Fi qua cloud — ADR-30), `exceljs` (CMS nhập
> vòng từ Excel), `jest` + `mongodb-memory-server`, `firebase_core`. **T-06:** không có Docker Compose — backend + CMS chạy tiến
> trình Node trên PC nhóm, MediaMTX container riêng, AI venv. Mã ứng dụng Android thật `vn.eldercare.eldercare`.

Căn cứ: [BRD v2.0](../ba/BRD.md) · [SRS v2.0](../ba/SRS.md) (CR-03, D-39..D-52). Kiến trúc ở [HLD v2.0](HLD.md).

> **v2.3 (CR-05, 2026-12-07):** vòng tay **lắp lại MPU6050** (chỉ gia tốc kế, phát hiện ngã) và thêm **1 nút bấm** (SOS); MAX30102
> tính thêm **SpO2** (cùng thuật toán SparkFun `spo2_algorithm`). GATT thêm `spo2`, `sosButton`, `fallAlert`. Đổi: T-09, §3.5,
> RT-13, RT-14, thêm RT-20.
>
> **v2.2 (CR-04, 2026-12-07):** CSDL chuyển từ container `mongo` trên PC sang **MongoDB Atlas M0** (miễn phí,
> MongoDB 8.0, replica set có sẵn). Code không đổi: transaction, time-series + TTL chạy được trên M0 (đã thử). PC còn 3 container.
> Đổi: T-03, T-06, §3.1 CSDL, §3.6, §4 bí mật (`MONGO_URI`), RT-03, thêm RT-19.
>
> **v2.0 (CR-03):** phạm vi theo RDS Google Docs của nhóm. **Thêm:** Cloudinary (lưu ảnh/clip sự cố, tệp hồ sơ y tế — actor
> trong RDS), `otplib` (TOTP cho Admin), `multer` (nhận tệp), chế độ **nhân viên hiện trường** trong app. **Bỏ:** bộ hẹn giờ
> `jobs` + `node-cron` (không còn đếm ngược, leo thang, báo cáo tuần — hạn gói tính khi đọc), Socket.IO trong app (chỉ CMS
> dùng), phát hiện ngã bằng điện thoại (`sensors_plus`), bộ đệm SQLite mã hóa, chuông báo động toàn màn, MPU6050 trên vòng tay.
> **Không OTP** (D-46). **Giữ FCM** với code tối giản (D-50). Các dòng khác giữ nguyên v1.1 (Express 5 + JavaScript chia
> theo lớp, MongoDB 8, Flutter, React + Vite, Python AI, MediaMTX, VNPay/MoMo). Dòng mới / đổi đánh dấu ⏳.

## 1. Quyết định đã chốt với chủ dự án

| # | Hạng mục | Quyết định |
|---|----------|-----------|
| T-01 | Kiểu kiến trúc | **Monolith** (1 backend chia theo lớp) + **1 dịch vụ AI** tách riêng (Python, GPU). Không microservices |
| T-02 | Backend | **Node.js + Express 5** (JavaScript), chia lớp route / controller / service / model (không thư mục middleware — kiểm tra nằm trong service); **Swagger tự sinh** |
| T-03 | CSDL | **MongoDB Atlas M0** (cloud, miễn phí; replica set có sẵn nên có transaction) — CR-04 |
| T-04 ⏳ | Mobile | **Flutter** — **1 app Android**, **3 chế độ**: NCT (không đăng nhập) / người thân / nhân viên hiện trường (theo vai trò tài khoản) — CR-03, D-45 |
| T-05 ⏳ | Web CMS | **React + Vite** + Ant Design; 2 vai trò `ADMIN` / `MONITOR` |
| T-06 | Nơi chạy demo | **PC nhóm (Windows, RTX 5060 Ti 16GB)**: backend `npm start`, CMS `vite preview`, MediaMTX container Docker, AI venv (một máy); ra Internet qua **Tailscale Funnel**. CSDL trên **MongoDB Atlas** (CR-04). *Kế hoạch Docker Compose ban đầu chưa làm — repo không có file compose* |
| T-07 | OTP / 2FA | **Không OTP** khi đăng ký / quên mật khẩu (D-46). ~~TOTP cho Admin bằng `otplib` (D-47)~~ — **bỏ 2026-12-09**, Admin đăng nhập bằng mật khẩu |
| T-08 | Version | Bảng §3: ✅ đã xác nhận trước; ⏳ chờ xác nhận cùng CR-03 |
| T-09 ⏳ | Vòng tay ElderCare | **nRF52840 SuperMini + MAX30102 + MPU6050 + 1 nút bấm** + pin LiPo; firmware Arduino (lõi Adafruit nRF52, Bluefruit) ở `firmware/band/`; BLE GATT tới điện thoại NCT. MPU6050 lắp lại ở CR-05 để **phát hiện ngã** (chỉ gia tốc kế) |
| T-10 ⏳ | Realtime | **Socket.IO** chỉ cho **CMS** (namespace `/cms`); app dùng **FCM** + tải lại khi mở màn |
| T-11 | Thanh toán | **VNPay** (HMAC-SHA512) + **MoMo** (HMAC-SHA256), sandbox, gọi trực tiếp không SDK |
| T-12 ⏳ | Lưu media | **Cloudinary** (gói miễn phí), chế độ `authenticated`, URL có chữ ký hạn 1 giờ |
| T-13 ⏳ | Push | **FCM** qua `firebase-admin`; **một hàm** `utils/push.js` (D-50) |

## 2. Nguyên tắc lựa chọn
Ưu tiên: đáp ứng NFR > **nhóm tự giải thích được** (NFR-20) > ít thành phần nhất > không phát sinh chi phí > độ trưởng thành.
Thành phần không cần cho demo ghi **Không áp dụng** kèm lý do.

## 3. Bảng công nghệ

### 3.1 Backend (monolith Express)

| Lớp | Lựa chọn | Version | Lý do | Phương án đã cân nhắc | NFR / FR | Xác nhận |
|-----|----------|---------|-------|-----------------------|-----|:--------:|
| Runtime | Node.js | **24.x LTS** | LTS tới 04/2028 | Node 26 LTS; Java + Spring Boot | NFR-08 | ✅ |
| Ngôn ngữ | JavaScript (CommonJS) | theo Node 24 | Ít khái niệm nhất; enum khai một chỗ `utils/enums.js` + `enum` trong Mongoose | TypeScript | NFR-20 | ✅ |
| Framework API | Express | **5.x** | Phổ biến, luồng đọc được: route → controller → service → model; lỗi `async` tự tới hàm xử lý lỗi cuối `app.js` | NestJS 11; Fastify 5 | NFR-08, NFR-20 | ✅ |
| CSDL | **MongoDB Atlas M0** | **8.0.x** | Cả nhóm dùng chung một CSDL không cần PC bật; replica set có sẵn → **transaction** (IPN → kích hoạt gói); **time-series** cho nhịp tim + **TTL** 30 ngày; `findOneAndUpdate` có điều kiện cho điều nhân viên hiện trường | PostgreSQL 18; container MongoDB trên PC (trước CR-04) | NFR-07, NFR-09 | ✅ |
| ODM | Mongoose | **8.x** | Mỗi collection một file `models/<tên>.model.js` | Driver thuần | — | ✅ |
| Xác thực | `jsonwebtoken` + **argon2id** (`argon2`) | mới nhất (khóa `package-lock.json`) | **Một access token** (app 30 ngày, CMS 12 giờ — CFG-13), thu hồi bằng `tokenVersion` trong user → không cần refresh token / bảng phiên. Máy NCT dùng **khóa thiết bị** (`X-Device-Key`, lưu băm SHA-256) | Access + refresh xoay vòng (v1.x — thêm 1 collection và 1 luồng); session cookie | NFR-12 | ⏳ |
| Push ⏳ | FCM HTTP v1 qua `firebase-admin` | **13.x** | Android chỉ đánh thức app đã tắt qua FCM; miễn phí. **Toàn bộ code push = 1 file `utils/push.js`, 1 hàm `sendPush(tokens, {type, id, title, body})`**: message có `notification` (tiêu đề chung, không PII) + `data` {type, id}; token hỏng → xóa | Tự giữ kết nối nền (hao pin, bị hệ điều hành dừng) | FR-55, NFR-02 | ✅ (rút gọn ⏳) |
| Realtime CMS ⏳ | **Socket.IO** (`socket/index.js`) | **4.8.x** | Cảnh báo sự cố phải hiện **ngay** trên CMS; phòng `user:<id>` và `monitors`; sự kiện chỉ để CMS làm mới REST. 1 instance → không cần Redis adapter | Polling 5 s (dùng làm dự phòng 30 s ở C06) | FR-43, NFR-01 | ✅ |
| Lưu media ⏳ | **Cloudinary** SDK `cloudinary` | **2.x** | Actor trong RDS; miễn phí 25 credit/tháng đủ demo; `upload_stream` từ buffer, `type: 'authenticated'` + `cloudinary.url(publicId, {sign_url, type:'authenticated', expires_at})` → URL có chữ ký 1 giờ (QT-16). Code gói trong `utils/media.js` (3 hàm: upload, signedUrl, destroy) | Ổ đĩa PC + AES (v1.x — phải tự phục vụ file và phân quyền tải); MinIO | FR-11, FR-30, NFR-13 | ⏳ |
| Nhận tệp ⏳ | `multer` (memoryStorage, giới hạn 5 MB ảnh/PDF; 20 MB clip từ AI) | **2.x** | Chuẩn của Express cho multipart; không ghi đĩa tạm | busboy thuần | FR-11, FR-30 | ⏳ |
| Mã hóa trường | `node:crypto` AES-256-GCM, khóa trong `.env` | — | 2 hàm `encrypt/decrypt` trong `utils/crypto.js`, chỉ dùng cho `rtspUrl` (D-67) | Mongo CSFLE (cần Enterprise / Atlas) | NFR-13 | ✅ |
| Thanh toán | **VNPay** API 2.1.0 (sandbox) + **MoMo** API v2 `captureWallet` (test); ký bằng `node:crypto` | — | Không SDK; 2 endpoint IPN; kích hoạt **chỉ khi IPN hợp lệ** | PayOS, Stripe | FR-21, FR-22, NFR-07 | ✅ |
| Kiểm thiết bị offline ⏳ | **Một `setInterval` 60 giây** trong `jobs/deviceMonitor.js` | — | Chỉ việc duy nhất cần định kỳ: phát hiện vòng tay / máy NCT chuyển sang mất kết nối để gửi `DEVICE_OFFLINE` (QT-10). Hạn gói, hạn đơn, hạn QR **tính khi đọc** — không cần job | Collection `jobs` + `node-cron` (v1.x — bỏ) | FR-33 | ⏳ |
| Validate input | Tự viết `utils/validators.js` (không thư viện) | — | Gọi ở đầu hàm service, sai → `throw AppError('VALIDATION_ERROR')`; service chỉ lấy trường cần dùng nên trường lạ bị bỏ | `express-validator` 7 (bỏ 2026-12-07 cho dễ đọc), Joi, Zod | NFR-15 | ✅ |
| Tài liệu API | `swagger-autogen` + `swagger-ui-express` (`/api/docs`) | **2.x / 5.x** | Tự sinh từ `routes/` | `swagger-jsdoc` | — | ✅ |
| Chống spam | `express-rate-limit` | **8.x** | Đăng nhập, đăng ký, gắn máy, API chung | — | NFR-15 | ✅ |
| Log | `console` (không thư viện) | — | Không log mật khẩu / RTSP / hồ sơ y tế; `pino` dự kiến ban đầu **chưa dùng** | `pino` | NFR-19 | ✅ |
| Camera Wi-Fi ⏳ | **Imou Open Platform** (REST, `fetch` thuần, không SDK) | — | Gắn camera vào tài khoản ElderCare bằng serial + Safety Code, hỏi online, lấy link HLS; backend chuyển tiếp HLS (`imouLive.service`) — không cần MediaMTX (ADR-30). Khóa `IMOU_APP_ID`, `IMOU_APP_SECRET`, `IMOU_DATACENTER` | Chỉ RTSP | FR-13, FR-41 | ✅ |
| Cache / hàng đợi | **Không áp dụng** | — | 30 người dùng; AI gọi thẳng REST | Redis, RabbitMQ | — | ✅ |

### 3.2 Dịch vụ AI phát hiện ngã (giữ nguyên)

| Lớp | Lựa chọn | Version | Lý do | NFR / FR | Xác nhận |
|-----|----------|---------|-------|-----|:--------:|
| Ngôn ngữ | Python | **3.12** | Hệ sinh thái AI | NFR-04 | ✅ |
| Deep learning | PyTorch CUDA 12.8 (`cu128`) | **2.9+** | RTX 5060 Ti (Blackwell) cần CUDA ≥ 12.8 | NFR-04 | ✅ |
| Mô hình | **YOLO26-pose** (Ultralytics) + quy tắc tư thế & thời gian (CFG-07) | YOLO26 | Pose nhanh, nhiều người; AGPL-3.0 dùng được cho đồ án | NFR-04, NFR-05 | ✅ |
| Đọc RTSP | OpenCV (`opencv-python`) | **4.x** | Bộ đệm vòng 10 s để cắt clip | NFR-04 | ✅ |
| Gửi kết quả ⏳ | `requests` multipart tới `POST /internal/detections` | — | AI **không** giữ khóa Cloudinary — backend tải lên (một nơi giữ bí mật) | FR-30 | ⏳ |
| Xem trực tiếp | **MediaMTX** (RTSP → HLS) + hook xác thực về backend | **1.x** | Người thân và nhân viên theo dõi xem (FR-41) | FR-41 | ✅ |

### 3.3 Mobile — 1 app Android, 3 chế độ

| Lớp | Lựa chọn | Version | Lý do | NFR / FR | Xác nhận |
|-----|----------|---------|-------|-----|:--------:|
| Framework | Flutter | **3.50.x** | 1 app `apps/mobile`; chế độ chọn lúc chạy (FSD §3.1) | NFR-17 | ✅ |
| Nền tảng | Android **minSdk 26 · targetSdk 36** | — | Phủ máy giá rẻ | NFR-18 | ✅ |
| Dịch vụ nền (máy NCT) | `flutter_foreground_task` | **11.x** | Giữ tiến trình (BLE vòng tay + gửi nhịp tim mỗi CFG-04 = 1 s) khi màn hình tắt | NFR-06, NFR-10 | ✅ |
| Bluetooth | `flutter_blue_plus` | **2.3.16** (ghim) | Heart Rate `0x180D`, Battery `0x180F`, dịch vụ riêng (LLD §2.8) | FR-31 | ✅ |
| Push | `firebase_core` + `firebase_messaging`; kênh `sos` / `mission` / `general` tạo trong `MainActivity.kt` (không dùng `flutter_local_notifications`) | **5.x / 17.x** | Cấu hình Firebase qua `--dart-define-from-file=firebase.json`; message có `notification` → Android tự hiện khi app ở nền; app đang mở → `onMessage` làm mới màn | FR-55 | ✅ |
| QR | `mobile_scanner` (quét — E01, F13, F11 tem camera Imou), `qr_flutter` (hiện — F07) | **7.x / 4.x** | — | FR-12, FR-13, FR-14 | ✅ |
| Khác | `geolocator` (SOS), `permission_handler`, `flutter_secure_storage` (token, khóa thiết bị), `dio`, `video_player` (HLS), `url_launcher` (thanh toán, chỉ đường, gọi điện, mở tệp hồ sơ y tế), `flutter_tts`, `image_picker` (F09, ảnh bằng chứng R02) + `file_picker` (F09). Điều hướng bằng `Navigator` có sẵn; biểu đồ nhịp tim vẽ bằng `CustomPainter` (không `riverpod` / `go_router` / `fl_chart`) | theo `pubspec.yaml` (Dart SDK ^3.13.3) | Mỗi gói thay một khối mã tự viết | — | ✅ |
| **Bỏ ở v2.0** | `sensors_plus`, `sqflite_sqlcipher`, `socket_io_client`, full-screen intent báo động | — | Không còn trong phạm vi (D-41); bộ đệm nhịp tim offline giữ trong RAM ≤ 1 giờ | — | ⏳ |

### 3.4 Web CMS

| Lớp | Lựa chọn | Version | Lý do | Xác nhận |
|-----|----------|---------|-------|:--------:|
| UI | React | **19.x** | Phổ biến | ✅ |
| Build | Vite | **8.x** | Dev 5173 (proxy `/api`, `/live`, `/socket.io` → 3000); demo `vite build` + `vite preview` cổng 80 (`allowedHosts`: `eldercare`, `*.ts.net`) — backend **không** phục vụ file tĩnh | ✅ |
| Bộ giao diện | Ant Design | **5.x** | Bảng, form, `notification` | ✅ |
| Điều hướng / API | React Router 7; gọi API qua `src/api.js` → `callApi()` (`fetch`), không TanStack Query | — | Socket.IO chỉ báo tải lại | ✅ |
| Excel ⏳ | `exceljs` (tải động khi mở hộp "Nhập từ Excel") | **4.x** | C12 nhập vòng tay từ `.xlsx`, tải file kết quả | ✅ |
| Lint | `oxlint` | **1.x** | `npm run lint` | ✅ |
| Realtime | `socket.io-client` | **4.8.x** | Namespace `/cms` | ✅ |
| Phát HLS ⏳ | `hls.js` | **1.x** | Chrome/Edge không phát HLS gốc | ⏳ |
| Ngôn ngữ ⏳ | **JavaScript** (JSX) | — | Đồng bộ với backend (NFR-20) — v1.x ghi TypeScript | ⏳ |

### 3.5 Vòng tay ElderCare (R-01)

| Lớp | Lựa chọn | Lý do | Xác nhận |
|-----|----------|-------|:--------:|
| Vi điều khiển | **nRF52840 SuperMini** (BLE 5, USB-C, sạc LiPo tích hợp) | BLE tiết kiệm pin, ước lượng 3–5 ngày với 250 mAh | ✅ |
| Cảm biến ⏳ | **MAX30102** (nhịp tim + **SpO2** tham khảo; phát hiện đeo qua mức IR) · **MPU6050** (GY-521, I2C `0x68`, chung dây với MAX30102 `0x57`; **tắt gyro**, gia tốc ±8 g, 50 Hz) · **nút bấm** P0.22 ↔ GND (kéo lên trong) | CR-05: SpO2, ngã, nút SOS trên vòng | ⏳ |
| Nguồn | LiPo 3.7 V 250–300 mAh có PCM | NFR-06 | ✅ |
| Công cụ | Arduino IDE 2.3.x + lõi Adafruit nRF52 + Bluefruit + SparkFun MAX3010x 1.1.x (MPU6050 đọc thẳng thanh ghi qua `Wire`, không thêm thư viện) | Một người làm, nhiều ví dụ | ✅ |
| GATT ⏳ | `0x180D`/`0x2A37` (HR, notify 1 s) · `0x180F`/`0x2A19` (pin) · dịch vụ riêng: `wearableCode` (read), `wornState` (notify), `spo2` (notify), `sosButton` (notify), `fallAlert` (notify). Tên quảng bá `EC-<mã vòng>` | CR-05 thêm lại SpO2 (đặc tính riêng `uint8`, không dùng Pulse Oximeter SIG cho gọn) và ngã; vẫn bỏ `activity`, `config` (ngưỡng ngã là hằng số firmware CFG-17) | ⏳ |
| OTA | **Không áp dụng** — nạp lại qua USB-C (UF2) | — | ✅ |

### 3.6 Hạ tầng, vận hành, kiểm thử

| Lớp | Lựa chọn | Lý do | Xác nhận |
|-----|----------|-------|:--------:|
| Máy chạy | PC Windows, RTX 5060 Ti, cùng LAN với camera | GPU; RTSP trong LAN | ✅ |
| Đóng gói | **Thực tế (2026-12-17):** không Compose. Backend `npm start` (Node 24) + CMS `vite preview` chạy tiến trình trên PC Windows; MediaMTX container Docker `bluenviron/mediamtx:1` (`--restart unless-stopped`); AI venv Python 3.12 + torch cu128 trên một máy GPU — CSDL ở Atlas (CR-04) | Đơn giản cho nhóm; đánh đổi: không tự chạy lại sau khi khởi động lại máy | ✅ |
| Ra Internet | **Tailscale Funnel** (HTTPS, tên cố định `eldercare.*.ts.net` cho IPN): `/` → CMS :80, `/api` `/live` `/socket.io` → backend :3000 | Miễn phí | ✅ |
| Dịch vụ ngoài | MongoDB Atlas M0 (CR-04), Cloudinary (free), Firebase project (chỉ FCM), VNPay/MoMo sandbox, **Imou Open Platform** (camera Wi-Fi) | — | ✅ |
| Sao lưu | `mongodump --uri <Atlas>` hằng ngày về PC, giữ 7 bản (M0 không có sao lưu tự động; media nằm trên Cloudinary) | NFR-19 | ✅ |
| Kiểm thử | Jest 30 + `mongodb-memory-server` (backend `tests/*.test.js` — auth, admin, billing, cameras, elders, imouLive, incidents, medicalRecords, missions, notifications, wearables, wearableChecks) · `flutter_test` (`apps/mobile/test`) · `ai/test_fall_rule.py` (chạy thẳng bằng Python). CMS **chưa có** test tự động | Mặc định framework | ✅ |

## 4. Chuẩn dự án

| Hạng mục | Giá trị chốt |
|----------|--------------|
| Cấu trúc repo | `backend/` · `ai/` · `apps/mobile/` · `cms/` · `firmware/band/` · `hardware/` (vỏ in 3D) · `mediamtx/` · `patches/` · `docs/` (không có `deploy/`) |
| `backend/src` | `config/` (DB, `.env`, `constants.js` = CFG, Swagger) · `routes/` · `controllers/` · `services/` · `models/` · `jobs/deviceMonitor.js` · `socket/index.js` · `utils/` (`push.js`, `media.js`, `crypto.js`, `access.js`, `mediamtx.js`, `payGateway.js`, `enums.js`, `errors.js`, `validators.js`) — chi tiết LLD §2 |
| `apps/mobile/lib` | `elder_mode/` (E01–E04, `sos.dart`, `band_service.dart`) · `family_mode/` (F04–F19) · `responder_mode/` (R01–R04, R03b) · `shared/` (F01–F03, F20, API client, theme, push) |
| `cms/src` | `pages/monitor/` (C04–C08, C15 `WearableChecksPage`) · `pages/admin/` (C09–C14 + thành phần C12) · `pages/auth/` (C01, C03) · `api.js` · `socket.js` · `labels.js` · `ExamList.jsx` |
| Định dạng mã | `oxlint` (CMS) · `dart format` + `flutter_lints` · backend chưa có linter |
| Mã ứng dụng Android | `vn.eldercare.eldercare` (minSdk 26, compileSdk 37, targetSdk theo Flutter) |
| Bí mật (`.env`, không commit) | `MONGO_URI` (chứa mật khẩu user Atlas), `JWT_SECRET`, `FIELD_ENC_KEY` (AES), `FIREBASE_SERVICE_ACCOUNT`, `CLOUDINARY_URL`, `AI_SERVICE_TOKEN`, `VNP_TMN_CODE`, `VNP_HASH_SECRET`, `MOMO_PARTNER_CODE`, `MOMO_ACCESS_KEY`, `MOMO_SECRET_KEY`, `IMOU_APP_ID`, `IMOU_APP_SECRET` (+ `IMOU_DATACENTER=sg`) — bản demo chỉ khóa sandbox/test. Không bí mật: `PORT`, `PUBLIC_URL`, `MEDIAMTX_API`, `MEDIAMTX_HLS` (mẫu ở `backend/.env.example`). `ai/.env`: `BACKEND_URL`, `AI_SERVICE_TOKEN`, `MODEL`, `FALL_CONFIDENCE`, `FALL_SECONDS`, `AI_DRAW`, `AI_SHOW` |

## 5. Ràng buộc & rủi ro công nghệ

| # | Rủi ro | Ảnh hưởng | Giảm thiểu |
|---|--------|-----------|------------|
| RT-01 | YOLO26 giấy phép AGPL-3.0 | Thương mại phải mở mã | Đồ án phi thương mại → chấp nhận |
| RT-02 | Giấy phép `flutter_blue_plus` cho tổ chức thương mại | — | Dự phòng `flutter_reactive_ble` |
| RT-03 | Mã hóa khi lưu | NFR-13 | Atlas mã hóa ổ đĩa sẵn; AES-GCM tầng ứng dụng chỉ cho địa chỉ RTSP camera (D-67) |
| RT-04 | MongoDB thiếu khóa ngoại | Dữ liệu mồ côi, điều trùng người | Kiểm tra trong service; unique index; cập nhật có điều kiện; transaction cho IPN |
| RT-05 | Một PC chạy tất cả; IPN tới lúc PC tắt | Mất IPN | Cổng gửi lại IPN; IPN hợp lệ tới muộn vẫn kích hoạt |
| RT-06 | Tailscale Funnel giới hạn băng thông | Xem trực tiếp chậm | Phiên xem ≤ 5 phút |
| RT-07 | GPU trong Docker trên Windows | AI không chạy | Dự phòng chạy `ai/` bằng venv |
| RT-08 | Hãng điện thoại dừng app chạy nền | Mất dữ liệu vòng tay | Foreground service + E02 kiểm tra quyền; CMS hiện mất kết nối |
| RT-09 | **Không OTP** | Đăng ký mạo danh SĐT | Chấp nhận cho demo; rate-limit đăng ký |
| RT-10 ⏳ | **Cloudinary, Firebase là bên thứ ba** | Ảnh trong nhà, tệp y tế ra ngoài PC | Chế độ `authenticated` + URL có chữ ký 1 giờ; push không chứa PII; nêu trong điều khoản; tài khoản Cloudinary riêng của dự án, bật 2FA |
| RT-11 ⏳ | Gói miễn phí Cloudinary (25 credit/tháng) | Hết hạn mức nếu nhiều clip | Clip 10 s nén H.264 ~1–2 MB; demo < 100 sự cố/tháng |
| RT-12 | Isolate của foreground service với BLE trên Android 14+ (`foregroundServiceType=connectedDevice`) | BLE dừng khi tắt màn | Spike đầu B4; dự phòng BLE native Kotlin |
| RT-13 | Pin vòng tay là ước lượng; MPU6050 lấy mẫu liên tục 50 Hz tốn thêm dòng (CR-05) | Mất theo dõi; có thể dưới NFR-06 (3 ngày) | Đo dòng thật; tắt gyro; báo pin yếu CFG-06 |
| RT-14 | MAX30102 ở cổ tay nhiễu khi cử động; SpO2 phản xạ ở cổ tay kém chính xác | Báo nhầm nhịp tim; SpO2 sai | Điều kiện liên tục 2 phút; SpO2 **chỉ hiển thị** "tham khảo", không cảnh báo (D-56) |
| RT-20 | **Ngã bằng vòng tay (CR-05):** ngưỡng gia tốc đơn giản (CFG-17) báo nhầm khi đập tay mạnh / tháo vòng ném xuống, bỏ sót ngã chậm (trượt ngồi xuống) | Sự cố giả; sót ngã | Chỉ xét khi đang đeo; cần nằm yên 2 s sau va chạm; nhân viên đóng "Không cần xử lý"; thử ≥ 20 lần dựng cảnh rồi chỉnh hằng số |
| RT-15 | IPN giả / lặp / lệch tiền | Kích hoạt không thu tiền | Kiểm chữ ký, đối chiếu số tiền, cập nhật có điều kiện trong transaction |
| RT-16 | Sandbox VNPay/MoMo cần đăng ký merchant test | Không demo được | Đăng ký sớm B4; công cụ giả IPN cho test |
| RT-17 | BLE "Just Works" | Nghe lén cự ly gần | Chỉ nhận vòng có mã khớp; dữ liệu BLE không chứa danh tính |
| RT-18 | JavaScript không kiểu tĩnh | Sai tên trường chỉ lộ khi chạy | `utils/enums.js`; Mongoose `enum`/`required`; `utils/validators.js` |
| RT-19 | **Atlas M0 (CR-04):** dữ liệu sức khỏe NCT ra cloud; giới hạn 512 MB, CPU dùng chung, không sao lưu tự động; chỉ IP trong Network Access mới kết nối được | Lộ dữ liệu; đầy dung lượng; mất dữ liệu; máy mới không chạy được | User riêng `eldercare_app` quyền readWrite, mật khẩu chỉ ở `.env`; Network Access chỉ IP máy nhóm + PC demo; TLS bắt buộc; nhịp tim TTL 30 ngày, demo vài NCT; `mongodump` hằng ngày; `npm test` dùng Mongo local (test xóa CSDL) |

---

## ✅ Checklist (duyệt lại theo CR-03)
- [x] Mọi lựa chọn có lý do + phương án thay thế; dòng đổi ở v2.0 đánh dấu ⏳.
- [x] Mỗi actor ngoài của RDS có công nghệ tương ứng: Cloudinary (T-12), FCM (T-13), VNPay/MoMo (T-11), Camera IP + AI (§3.2), Vòng tay (§3.5).
- [x] Bỏ thành phần không còn trong phạm vi (jobs, node-cron, sensors_plus, sqlcipher, socket trong app, MPU6050).
- [x] FCM gói trong 1 hàm (D-50); không TOTP (bỏ 2026-12-09).
- [x] v2.4: đối chiếu `backend/package.json`, `cms/package.json`, `apps/mobile/pubspec.yaml`, `ai/requirements.txt` (2026-12-17).
- [x] Chủ dự án xác nhận các dòng ⏳ cùng CR-03 (GATE-CR-2, 2026-12-07).
- [x] CR-04 MongoDB Atlas: T-03, T-06, §3.1, §3.6, §4, RT-03, RT-19 (duyệt 2026-12-07).
- [x] CR-05 vòng tay: T-09, §3.5, RT-13, RT-14, RT-20 (chủ dự án chọn chức năng 2026-12-07).
