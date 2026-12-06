# Techstack — ElderCare

| Phiên bản | v1.1 | Ngày | 2026-12-05 | Người viết | SA | Trạng thái | DONE — chờ duyệt CR-02 |
|-----------|------|------|------------|------------|----|-----------|------------------------|

Căn cứ: [BRD v1.0](../ba/BRD.md) · [SRS v1.0](../ba/SRS.md) (CR-02, quyết định D-19..D-38). Kiểu kiến trúc mô tả chi
tiết ở [`HLD.md` v1.0](HLD.md); techstack này **khớp** các quyết định dưới đây.

> **v1.0 so với v0.x:** CR-02 đổi định vị sản phẩm sang **theo dõi realtime + cảnh báo + chịu trách nhiệm xử lý sự cố**
> (gói **Free / Premium**). Bỏ hẳn phần bác sĩ, cơ sở y tế, đặt lịch khám, bệnh án, nhắc thuốc và thiết bị đeo chuẩn
> Heart Rate của hãng (cùng các module `medications`, `appointments`, `records`, `wearables`, `doctors` và App Bác sĩ).
> Giữ nguyên T-01..T-08 (riêng T-04 đổi từ 3 app sang **1 app hai chế độ**). Thêm: phát hiện ngã bằng gia tốc kế điện
> thoại, **vòng tay ElderCare tự chế** (nRF52840 SuperMini + MAX30102 + MPU6050, firmware Arduino — R-01), **Socket.IO** cho realtime CMS,
> **VNPay + MoMo** (sandbox) cho thanh toán Premium. Các dòng mới đánh dấu ⏳ — chờ chủ dự án xác nhận cùng CR-02.
>
> **v1.1 (2026-12-05):** chủ dự án đổi **T-02**: backend **Express 5 + JavaScript** chia theo lớp (route / middleware / controller /
> service / model) thay NestJS + TypeScript — nhóm sinh viên phải tự giải thích code trước hội đồng, cần cấu trúc quen thuộc,
> ít khái niệm nhất. Giữ **Swagger tự sinh** (`swagger-autogen`). Kiểu kiến trúc (1 backend + 1 dịch vụ AI) không đổi (ADR-19 ở HLD).

## 1. Quyết định đã chốt với chủ dự án

| # | Hạng mục | Quyết định |
|---|----------|-----------|
| T-01 | Kiểu kiến trúc | **Monolith** (1 backend, nghiệp vụ tách theo file trong các lớp route/controller/service/model) + **1 dịch vụ AI phát hiện ngã** tách riêng (Python, cần GPU, chạy gần camera). Không microservices: quy mô demo ~50 người dùng, nhóm nhỏ |
| T-02 | Backend | **Node.js + Express 5** (JavaScript), chia theo lớp; tài liệu API **Swagger tự sinh** — đổi ở v1.1 (2026-12-05), trước: NestJS + TypeScript |
| T-03 | CSDL | **MongoDB** (replica set 1 node để có transaction) |
| T-04 | Mobile | **Flutter** — **1 app Android** `apps/mobile`, hai chế độ: **Chế độ NCT** (không đăng nhập) / **Chế độ người thân** (đăng nhập) — CR-02, D-20 (trước: 3 app + gói core) |
| T-05 | Web CMS | **React + Vite** (SPA) + Ant Design; 3 vai trò `ADMIN` / `STAFF` / `SPECIALIST` (D-31) |
| T-06 | Nơi chạy demo | **Toàn bộ trên PC RTX 5060 Ti 16GB** (cùng mạng LAN với camera), Docker Compose; ra Internet qua **Tailscale Funnel** (kể cả IPN của cổng thanh toán) |
| T-07 | OTP | **Bỏ OTP SMS ở bản demo**; quên mật khẩu → Admin đặt lại (FR-03) |
| T-08 | Version | Bảng §3 dòng ✅ đã được chủ dự án xác nhận (2026-12-02); dòng ⏳ chờ xác nhận cùng CR-02 |
| T-09 | Vòng tay ElderCare | **Tự chế**: **nRF52840 SuperMini** (BLE tiết kiệm pin, có sẵn mạch sạc LiPo) + MAX30102 + MPU6050 + pin LiPo; firmware **Arduino — lõi Adafruit nRF52 (thư viện Bluefruit)**; gửi dữ liệu **BLE GATT tới điện thoại NCT** (D-24, D-27). Đã chốt R-01 |
| T-10 ⏳ | Realtime | **Socket.IO** (gateway trong backend; namespace `/admin` cho CMS, `/family` cho màn F16 — R-07) cho CMS và màn tiến trình ca trong app; **FCM** vẫn là kênh push của app |
| T-11 ⏳ | Thanh toán | **VNPay** (redirect + IPN, chữ ký HMAC-SHA512) và **MoMo** (captureWallet + IPN, chữ ký HMAC-SHA256), môi trường **sandbox/test**; gọi trực tiếp, không qua cổng trung gian, không SDK |

## 2. Nguyên tắc lựa chọn
Ưu tiên: đáp ứng NFR > **ít thành phần nhất** (1 người làm, 1 máy chạy) > không phát sinh chi phí > độ trưởng thành.
Thành phần nào không cần cho quy mô demo thì ghi **Không áp dụng** kèm lý do.

## 3. Bảng công nghệ

### 3.1 Backend (monolith Express)

| Lớp | Lựa chọn | Version | Lý do | Phương án đã cân nhắc | NFR / FR | Xác nhận |
|-----|----------|---------|-------|-----------------------|-----|:--------:|
| Runtime | Node.js | **24.x LTS** | LTS, hỗ trợ tới 04/2028; được thư viện kiểm thử rộng nhất hiện nay | Node 26 LTS (mới vào LTS 10/2026); Java 25 + Spring Boot 4.1 (chủ dự án chọn Node) | NFR-12 | ✅ |
| Ngôn ngữ | JavaScript (CommonJS) | theo Node 24 | Ít khái niệm nhất, nhóm đọc và giải thích được ngay; enum khai một chỗ (`utils/enums.js`) + `enum` trong Mongoose schema bù cho việc thiếu kiểu tĩnh (RT-18) | TypeScript 5.9 (bản v1.0 — thêm bước biên dịch và cú pháp kiểu) | — | ✅ 2026-12-05 |
| Framework API | Express | **5.x** | Phổ biến nhất, nhóm đã quen; luồng request đọc được trực tiếp trong code: route → middleware → controller → service → model; Express 5 tự chuyển lỗi của hàm `async` tới middleware lỗi (không cần try/catch ở controller) | NestJS 11 (bản v1.0 — decorator, dependency injection khó giải thích trước hội đồng); Fastify 5 | NFR-12, NFR-18 | ✅ 2026-12-05 |
| CSDL vận hành | MongoDB | **8.0.x** | Chủ dự án chọn. **Replica set 1 node** để có transaction (thanh toán → kích hoạt Premium, tạo ca sự cố, xóa hồ sơ); **time-series collection** cho chỉ số theo phút (`vitals_minute`); **TTL index** tự xóa dữ liệu hết hạn (CFG-07, CFG-17, CFG-21); cập nhật nguyên tử `findOneAndUpdate` cho nhận ca (người nhận trước thắng) và xử lý IPN idempotent | PostgreSQL 18 (ràng buộc quan hệ chặt hơn); MongoDB 9.0 (mới ra 09/2026) | NFR-12, NFR-14, NFR-20 | ✅ |
| ODM | Mongoose | **8.x** | Schema + validate + hook; mỗi collection một file `models/<tên>.model.js` | MongoDB Node driver thuần (phải tự viết schema/validate) | — | ✅ |
| Xác thực | JWT (`jsonwebtoken`) + băm mật khẩu **argon2id** (`argon2`) | bản mới nhất, khóa trong `package-lock.json` | Access token 15 phút + refresh token xoay vòng 30 ngày cho người thân và nhân sự CMS; máy NCT dùng **khóa thiết bị** (`X-Device-Key`) cấp khi gắn máy bằng QR. Kiểm tra trong `middlewares/auth.js` | Session cookie (không hợp app mobile); bcrypt (argon2id mạnh hơn) | NFR-16, NFR-17 | ⏳ |
| Hẹn giờ bền vững | Collection `jobs` trong MongoDB + `setInterval` quét mỗi **2 giây** (`jobs/runner.js`); job định kỳ (báo cáo tuần, dọn dữ liệu…) bằng `node-cron` | `node-cron` bản mới nhất, khóa trong `package-lock.json` | Job lưu bền → backend khởi động lại không mất đếm ngược "Tôi ổn", lặp chuông, leo thang ca (CFG-18), hết hạn đơn thanh toán/Premium, báo cáo tuần; không thêm hạ tầng | Agenda (ít được bảo trì), BullMQ (cần Redis) | NFR-03, NFR-13 | ⏳ |
| Push | Firebase Cloud Messaging HTTP v1 qua `firebase-admin` | **13.x** | Kênh push ổn định duy nhất cho Android khi app đóng; ưu tiên cao cho chuông báo động; miễn phí | Tự giữ kết nối nền (hao pin, bị hệ điều hành dừng) | NFR-01, NFR-02, NFR-08 | ✅ |
| Realtime (CMS + tiến trình ca) ⏳ | **Socket.IO** (`socket.io` gắn vào HTTP server của Express, code ở `socket/index.js`) | **4.8.x** | Hàng chờ ca phải hiện **ngay** cho mọi nhân viên đang trực (CFG-18 = 2 phút mới leo thang); bảng theo dõi realtime; người thân xem tiến trình ca. Tự nối lại, phòng (room) theo ca/NCT, tự lùi về long-polling nếu WebSocket bị chặn. 1 instance → **không cần Redis adapter** | HTTP polling (trễ, nhiều request khi nhiều màn hình mở); SSE (một chiều, tự làm phòng/nối lại); WebSocket thuần `ws` (tự làm nối lại, phòng) | NFR-02, NFR-12, FR-50, FR-51, FR-56 | ⏳ |
| Thanh toán ⏳ | Gọi trực tiếp **VNPay** (API `vnp_Version` **2.1.0**, sandbox `sandbox.vnpayment.vn`) và **MoMo** (API **v2** `/v2/gateway/api/create`, `requestType=captureWallet`, môi trường `test-payment.momo.vn`); ký/kiểm chữ ký bằng `node:crypto` (HMAC-SHA512 / HMAC-SHA256) | — | Hai ví/cổng phổ biến nhất ở Việt Nam; sandbox miễn phí; chỉ cần vài hàm ký + 2 endpoint IPN, không cần SDK; mở khóa Premium **chỉ khi IPN hợp lệ** (D-25) | Cổng trung gian (PayOS, Stripe…: thêm bên thứ ba, phí, Stripe không hỗ trợ ví VN); SDK cộng đồng (không chính thức, ít bảo trì) | FR-31, FR-32, NFR-10, NFR-11 | ⏳ |
| Validate input ⏳ | `express-validator` | **7.x** | Khai luật ngay trên route, đọc như bảng validate của SRS; `matchedData()` chỉ lấy trường đã khai (chặn trường lạ) | Joi, Zod (thêm cú pháp schema riêng) | NFR-18 | ⏳ |
| Tài liệu API (Swagger) | `swagger-autogen` (sinh `swagger.json` từ các file `routes/`) + `swagger-ui-express` (trang `/api/docs`) | **2.x / 5.x** | **Tự sinh** danh sách endpoint từ route, không viết YAML tay; endpoint có body thì thêm vài dòng chú thích `#swagger` ngay trong route; dùng để đối chiếu api-spec ở GATE-4 và demo trước hội đồng. Bật bằng `SWAGGER_ENABLED` trong `.env` | `swagger-jsdoc` (phải viết YAML trong chú thích cho cả ~150 endpoint); viết tay `openapi.yaml` | — | ✅ 2026-12-05 |
| Chống spam ⏳ | `express-rate-limit` | bản mới nhất, khóa trong `package-lock.json` | Giới hạn theo NFR-19 (theo user, IP, thiết bị) — gắn như middleware trên route | Tự đếm trong Mongo | NFR-19 | ⏳ |
| Lưu tệp (ảnh/clip sự kiện) | Ổ đĩa PC (Docker volume) + **mã hóa AES-256-GCM** ở tầng ứng dụng | — | Không cần dịch vụ lưu trữ riêng cho quy mô demo | MinIO (thêm 1 dịch vụ, giấy phép AGPL); đám mây (phí, dữ liệu nhạy cảm ra ngoài) | NFR-17, NFR-20 | ✅ |
| Cache | **Không áp dụng** | — | 50 người dùng, P95 < 500 ms đạt được không cần cache; cấu hình CFG giữ trong RAM của backend | Redis | NFR-12 | ✅ |
| Hàng đợi / streaming | **Không áp dụng** | — | Dịch vụ AI gọi thẳng REST nội bộ; chỉ số gửi theo lô 1 phút; sự kiện realtime đẩy thẳng từ service qua Socket.IO | RabbitMQ, Kafka (thừa cho demo) | NFR-01 | ✅ |
| Xem chỉ số trực tiếp trên app | **HTTP polling 5 giây** khi màn hình đang mở (`GET /elders/{id}/vitals/live`); máy NCT gửi lô theo phút **luôn luôn** + **giá trị mới nhất mỗi 5 giây khi có người đang xem** F22/C02/C05 (R-10) | — | Đạt ≤ 10 giây (NFR-04); app vốn không giữ socket ở màn này | Socket.IO cho cả app (giữ cho màn tiến trình ca — nơi cần tức thời) | NFR-04 | ✅ |

### 3.2 Dịch vụ AI phát hiện ngã (giữ nguyên)

| Lớp | Lựa chọn | Version | Lý do | Phương án đã cân nhắc | NFR / FR | Xác nhận |
|-----|----------|---------|-------|-----------------------|-----|:--------:|
| Ngôn ngữ | Python | **3.12** | Hệ sinh thái AI; tương thích PyTorch mới và Ultralytics | Python 3.13/3.14 (một số gói CV chưa đủ wheel) | NFR-05 | ✅ |
| Deep learning | PyTorch, bản **CUDA 12.8** (`cu128`) | **2.9+** | RTX 5060 Ti (Blackwell, sm_120) cần CUDA ≥ 12.8 và PyTorch ≥ 2.7 | Bản CUDA cũ hơn (không chạy trên RTX 50xx) | NFR-05 | ✅ |
| Mô hình | **YOLO26-pose** (Ultralytics) + **quy tắc tư thế & thời gian** (đứng → nằm/ngồi bệt nhanh, nằm ≥ CFG-04, độ tin cậy ≥ CFG-03) | YOLO26 | Pose nhanh, nhiều người trong khung; quy tắc thời gian giảm báo nhầm. **AGPL-3.0** — dùng được cho đồ án phi thương mại | MediaPipe Pose (kém khi nhiều người/góc cao); RTMPose (cài đặt phức tạp hơn) | NFR-05, NFR-06 | ✅ |
| Đọc luồng RTSP | OpenCV (`opencv-python`, có FFmpeg) | **4.x** | Đọc RTSP + bộ đệm vòng 10 giây trong RAM để cắt clip | PyAV (API thấp hơn) | NFR-05 | ✅ |
| Xem camera trực tiếp | **MediaMTX** (RTSP → HLS) | **1.x** | Người thân xem (FR-16); nhân viên đang xử lý ca xem **chỉ khi ca mở** (D-36; chuyên viên không xem — R-15) — mỗi phiên xem được backend xác thực qua hook | go2rtc (tương đương); đưa RTSP ra Internet (không an toàn) | FR-16 | ✅ |

### 3.3 Mobile — 1 app Android hai chế độ

| Lớp | Lựa chọn | Version | Lý do | Phương án đã cân nhắc | NFR / FR | Xác nhận |
|-----|----------|---------|-------|-----------------------|-----|:--------:|
| Framework | Flutter (Dart đi kèm) | **3.50.x stable** | **1 app** `apps/mobile`; chế độ chọn lúc chạy: có phiên người thân → Chế độ người thân, không → Chế độ NCT (D-20). Bỏ Dart pub workspaces và gói `core` (chỉ còn 1 app) | 2 app riêng (NCT / người thân) — chủ dự án chọn 1 app; Kotlin native (giao diện lâu hơn) | NFR-21, NFR-22 | ✅ (đổi cấu trúc ⏳) |
| Nền tảng đích | Android | **minSdk 26** (Android 8.0) · **targetSdk 36** | Phủ hầu hết máy giá rẻ của NCT | minSdk 29 (loại bớt máy cũ) | NFR-22 | ✅ |
| Dịch vụ nền Chế độ NCT | `flutter_foreground_task` | bản mới nhất, khóa trong `pubspec.lock` | Foreground service có thông báo cố định, chạy **độc lập với chế độ giao diện** (vẫn chạy khi người thân đăng nhập trên máy NCT — D-20): phát hiện ngã điện thoại, giữ BLE vòng tay, đánh giá ngưỡng, hàng đợi offline | Tự viết foreground service Kotlin (dự phòng — RT-12) | NFR-09, NFR-13 | ✅ |
| Gia tốc kế (ngã điện thoại) ⏳ | `sensors_plus` | như trên | Đọc gia tốc ~50 Hz trong dịch vụ nền; luật: đỉnh tổng gia tốc > CFG-09 rồi gần bất động CFG-10 (FR-12). Gói chính thức của Flutter Community | `SensorManager` Kotlin qua platform channel (dự phòng nếu gói không chạy trong isolate nền — RT-12) | FR-12, NFR-07, NFR-09 | ⏳ |
| Bluetooth (vòng tay) | `flutter_blue_plus` | như trên | BLE GATT đầy đủ: Heart Rate `0x180D`, Pulse Oximeter `0x1822`, Battery `0x180F` + dịch vụ riêng ElderCare (read `deviceCode`; notify `wornState`, `fallAlert`, `activity`; write `config` — R-02, R-03) | `flutter_reactive_ble` (dự phòng giấy phép — RT-02) | FR-40..43 | ✅ |
| Realtime tiến trình ca ⏳ | `socket_io_client` (Dart) | **3.x** (tương thích server Socket.IO 4) | Màn F16 vào namespace `/family` nhận `case.updated` tức thời (R-07); mất kết nối → lùi về `GET /cases/{id}` | Polling 5 giây (dùng làm dự phòng) | FR-56 | ⏳ |
| Chuông / toàn màn hình | `flutter_local_notifications` (full-screen intent, kênh báo động) + `firebase_messaging` | như trên | Chuông người thân như cuộc gọi đến (Free; Premium khi leo thang); "Tôi ổn" toàn màn hình trên máy NCT | `android_alarm_manager_plus` | NFR-01, NFR-02 | ✅ |
| Bộ đệm offline mã hóa ⏳ | `sqflite_sqlcipher` (SQLite mã hóa; khóa trong `flutter_secure_storage`) | như trên | Hàng đợi 24 giờ: lô chỉ số theo phút, sự kiện/SOS chờ gửi kèm thời điểm thật | Hive (không còn được bảo trì tích cực); file JSON mã hóa tự viết | NFR-04, NFR-17 | ⏳ |
| Thanh toán trên app ⏳ | Mở `payUrl` bằng `url_launcher` (Custom Tabs); quay lại app → `GET /payments/{id}` | như trên | Không cần SDK cổng thanh toán; trang thanh toán chạy trên trình duyệt (an toàn hơn WebView nhúng) | WebView nhúng (lộ thông tin thẻ trong app); SDK MoMo (chỉ cho native) | FR-31 | ⏳ |
| Gói khác | `flutter_tts` (giọng nói), `mobile_scanner` (quét QR), `qr_flutter` (hiện QR trên máy NCT) ⏳, `geolocator` (GPS SOS), `permission_handler` ⏳ (FR-08), `flutter_secure_storage` (token, khóa thiết bị), `dio`, `flutter_riverpod`, `go_router`, `fl_chart` (biểu đồ chỉ số, thống kê sự cố), `video_player` (HLS). Gọi SOS trực tiếp: Intent `ACTION_CALL` qua platform channel Kotlin vài dòng | như trên | Mỗi gói thay một khối mã tự viết; đều là gói phổ biến nhất trong nhóm | — | NFR-08, NFR-17, NFR-21 | ✅ / ⏳ |

### 3.4 Web CMS

| Lớp | Lựa chọn | Version | Lý do | Phương án đã cân nhắc | NFR / FR | Xác nhận |
|-----|----------|---------|-------|-----------------------|-----|:--------:|
| UI | React + TypeScript | **19.x** | Phổ biến, nhiều thư viện quản trị | Angular 21, Next.js 16 (thừa SSR cho trang nội bộ) | NFR-22 | ✅ |
| Build | Vite | **8.x** | Build ra file tĩnh — backend Express phục vụ luôn (`express.static`) | Webpack | — | ✅ |
| Bộ giao diện | Ant Design | **5.x** | Bảng, form, lọc, phân trang, `notification` cho ca mới — phần lớn màn CMS là bảng + form | MUI (ít component quản trị dựng sẵn hơn) | — | ✅ |
| Điều hướng / gọi API | React Router + TanStack Query | **7.x / 5.x** | Chuẩn phổ biến; sự kiện Socket.IO chỉ **làm mới** (invalidate) truy vấn REST tương ứng → REST luôn là nguồn sự thật | Tự viết `fetch` | FR-50, FR-51 | ✅ |
| Realtime ⏳ | `socket.io-client` | **4.8.x** | Khớp server; namespace `/admin` (R-07) — hàng chờ ca (C03), bảng theo dõi (C02), xử lý ca (C04) | Polling TanStack Query (để làm dự phòng khi mất socket) | FR-50, FR-51, NFR-12 | ⏳ |

### 3.5 Vòng tay ElderCare — phần cứng & firmware (R-01)

| Lớp | Lựa chọn | Version | Lý do | Phương án đã cân nhắc | NFR / FR | Xác nhận |
|-----|----------|---------|-------|-----------------------|-----|:--------:|
| Vi điều khiển | **nRF52840 SuperMini** (bản clone nice!nano: BLE 5.0, USB-C, **mạch sạc LiPo tích hợp**, chân B+/B−) | — | Đã chốt R-01: BLE tiết kiệm pin (ước lượng 3–5 ngày với pin 250 mAh, so với ~1 ngày của board Wi-Fi/BLE đã cân nhắc trước đó); sạc pin qua cổng USB-C của board, không cần module sạc rời; nạp code bằng Arduino IDE | Board Wi-Fi/BLE giá rẻ (pin ~1 ngày, nhiều bản không có mạch sạc — phương án bản đầu v1.0, bỏ theo R-01); nice!nano gốc / Seeed XIAO nRF52840 (dòng chờ ~20 µA nhưng đắt hơn) | FR-40..43, NFR-09 | ✅ R-01 |
| Cảm biến | **MAX30102** (nhịp tim, SpO2, phát hiện tiếp xúc da qua mức IR) + **MPU6050 / GY-521** (gia tốc ±8 g, tắt gyro) — **chung bus I2C** (0x57, 0x68): SDA P0.17, SCL P0.20, nguồn 3.3 V từ board (chân P0.13 bật nguồn VCC nếu board cần) | — | Rẻ, phổ biến, có thư viện/ví dụ; MPU6050 cho phép vòng tự phát hiện ngã và tính **phút vận động** (R-02) | MAXM86161 (đo cổ tay tốt hơn nhưng khó mua) | FR-41, FR-42, NFR-07 | ⏳ |
| Nguồn | Pin LiPo 3.7 V **250–300 mAh (502030) có mạch bảo vệ PCM**, nối B+/B− của board; đọc điện áp pin qua ADC của board để báo % | — | Đủ ước lượng 3–5 ngày (NFR-09 ≥ 3 ngày); báo pin yếu < CFG-16 (FR-43). Hệ số chia áp / bảng % pin hiệu chỉnh khi có board thật | Pin lớn hơn (dày hơn); thêm TP4056 (không cần — board có sạc) | FR-43, NFR-09 | ⏳ |
| Công cụ | **Arduino IDE 2.3.x** / **arduino-cli 1.x** + lõi **Adafruit nRF52** (bootloader UF2 tương thích nice!nano) | bản mới nhất, khóa trong `firmware/band/README` | Một người làm, ví dụ Arduino nhiều; lõi Adafruit kèm sẵn thư viện BLE Bluefruit và quản lý nguồn (ngủ chờ sự kiện) | Zephyr / nRF Connect SDK (mạnh hơn nhưng tốn thời gian); CircuitPython (tốn pin, BLE GATT hạn chế) | — | ⏳ |
| BLE | **Bluefruit** (`bluefruit.h`, đi kèm lõi Adafruit nRF52) | theo lõi | Dựng GATT §12 hợp đồng: `0x180D`/`0x2A37`, `0x1822`/`0x2A5F`, `0x180F`/`0x2A19` (`BLEBas`) + dịch vụ riêng ElderCare (UUID 128-bit ở LLD §2.5): `deviceCode` (read), `wornState` (notify), `fallAlert` (notify), `activity` (notify mỗi phút — R-02), `config` (write CFG-09/CFG-10 mỗi lần kết nối — R-03) | ArduinoBLE (không hỗ trợ lõi nRF52 của Adafruit) | FR-40..43 | ⏳ |
| Thư viện cảm biến | **SparkFun MAX3010x Sensor Library 1.1.x** (`heartRate`, `spo2_algorithm` của Maxim); MPU6050 đọc thanh ghi trực tiếp bằng `Wire` (không thư viện) | 1.1.x | Thư viện MAX3010x phổ biến nhất; MPU6050 chỉ cần đánh thức + đặt dải ±8 g + đọc 6 byte gia tốc | Adafruit MPU6050 (kéo thêm 2 thư viện phụ thuộc) | FR-41, FR-42 | ⏳ |
| Cập nhật firmware từ xa (OTA) | **Không áp dụng** | — | Vòng do công ty cấp và thu hồi (D-26); nạp lại qua USB-C (UF2) khi cần | OTA DFU qua BLE (phức tạp, rủi ro hỏng vòng) | — | ⏳ |
| Kiểm tra GATT | **nRF Connect** (Android) + Serial Monitor | — | Xác nhận dịch vụ/đặc tính trước khi app nối | — | FR-40 | ⏳ |

### 3.6 Hạ tầng, vận hành, kiểm thử

| Lớp | Lựa chọn | Version | Lý do | Phương án đã cân nhắc | NFR / FR | Xác nhận |
|-----|----------|---------|-------|-----------------------|-----|:--------:|
| Máy chạy | PC Windows, RTX 5060 Ti 16GB, cùng LAN với camera | — | Có GPU; đọc RTSP trong LAN không mở cổng camera ra Internet | VPS (tốn phí, không GPU, phải đưa RTSP ra ngoài) | NFR-05 | ✅ |
| Đóng gói | Docker Desktop (WSL2 + NVIDIA GPU) + **Docker Compose v2** | bản hiện hành | 4 container: `backend` (Express + Socket.IO + file tĩnh CMS), `mongo`, `ai` (GPU), `mediamtx`; khởi động lại tự động | Cài trực tiếp lên Windows (khó tái lập) | NFR-13 | ✅ |
| Ra Internet | **Tailscale Funnel** | bản hiện hành | Miễn phí, HTTPS sẵn, tên miền cố định `*.ts.net` → dùng làm **IPN URL / return URL** cho VNPay, MoMo; chuyển tiếp được WebSocket cho Socket.IO | Cloudflare Tunnel (cần tên miền riêng); ngrok (miền đổi mỗi lần, phải khai lại IPN) | NFR-15, FR-31 | ✅ |
| Log & giám sát | `pino` (log JSON, không PII, không dữ liệu sức khỏe) + Docker healthcheck + `restart: unless-stopped` | — | Đủ cho NFR-13, NFR-24 ở quy mô demo | Prometheus + Grafana (thừa) | NFR-13, NFR-24 | ✅ |
| Sao lưu | `mongodump` hằng ngày (Task Scheduler) giữ 7 bản + sao lưu thư mục tệp | MongoDB Database Tools tương ứng 8.0 | Giao dịch thanh toán và hồ sơ sức khỏe không được mất | MongoDB Atlas backup (đưa dữ liệu ra ngoài) | NFR-23 | ✅ |
| Kiểm thử | Jest (backend — có test ký/kiểm chữ ký VNPay/MoMo bằng vector mẫu trong tài liệu cổng) · `flutter_test` (gồm luật ngã/ngưỡng chỉ số dạng hàm thuần) · Vitest (CMS) · pytest (AI) · firmware: thử thủ công + nRF Connect | mặc định theo framework | Dùng công cụ mặc định của từng framework | — | GATE-4 | ✅ |

## 4. Chuẩn dự án

*(Mẫu có mục Maven/package Java — **không áp dụng** vì backend là Node.js. Thay bằng quy ước dưới đây.)*

| Hạng mục | Giá trị chốt |
|----------|--------------|
| Cấu trúc repo (monorepo) | `backend/` (Express) · `ai/` (Python) · `apps/mobile/` (Flutter — 1 app) · `cms/` (React + Vite) · `firmware/band/` (sketch Arduino vòng tay) · `deploy/` (docker-compose, cấu hình MediaMTX) · `docs/` |
| Cấu trúc `backend/src` (chia theo lớp — v1.1) | `config/` (kết nối DB, `.env`, Swagger) · `routes/` · `middlewares/` · `controllers/` · `services/` · `models/` (1 file/collection) · `jobs/` · `socket/` · `utils/` — chi tiết và quy tắc gọi nhau ở LLD §2. 15 nhóm nghiệp vụ của HLD §3.1 (`auth`, `elders`, `cameras`, `events`, `incidents`, `bands`, `billing`, `health`, `homecare`, `admin`, `config`, `audit`, `jobs`, `notifications`, `files`) thành **tên file** trong các lớp, không thành thư mục |
| Cấu trúc app `apps/mobile/lib` | `elder_mode/` (E01–E07) · `family_mode/` (F01–F29) · `background/` (dịch vụ nền: ngã điện thoại, BLE vòng tay, ngưỡng chỉ số, hàng đợi offline) · `shared/` (API client, model, theme, chuông) |
| Quản lý gói | `npm` (backend, CMS) · `pub` (Flutter) · `pip` + `requirements.txt` khóa version (AI) · Library Manager / `arduino-cli lib` khóa version trong `firmware/band/README` |
| Định dạng mã | ESLint + Prettier (TS) · `dart format` + `flutter_lints` · `ruff` (Python) · `clang-format` mặc định Arduino (firmware) |
| Mã định danh ứng dụng Android ⏳ | `vn.eldercare.app` (1 app) |
| Biến môi trường / bí mật | File `.env` chỉ trên PC, **không commit**: JWT secret, khóa AES, service account Firebase, token dịch vụ AI, `VNP_TMN_CODE`, `VNP_HASH_SECRET`, `MOMO_PARTNER_CODE`, `MOMO_ACCESS_KEY`, `MOMO_SECRET_KEY`. Bản demo **chỉ dùng khóa sandbox/test** |

**Vòng tay — bộ linh kiện:** tham khảo `vong-tay-linh-kien.html` ở gốc dự án (giá, nối dây I2C, kích thước ≈ 35 × 25 × 14 mm):
**nRF52840 SuperMini** + MAX30102 + MPU6050 (GY-521) + pin LiPo 502030 có PCM + breadboard/dây thử. Board có sẵn mạch sạc
LiPo nên **không** cần TP4056 (R-01).

## 5. Ràng buộc & rủi ro công nghệ

| # | Rủi ro | Ảnh hưởng | Giảm thiểu |
|---|--------|-----------|------------|
| RT-01 | **YOLO26 giấy phép AGPL-3.0** | Thương mại hóa phải mở mã nguồn hoặc mua giấy phép | Đồ án phi thương mại → chấp nhận; thương mại: chuyển MediaPipe/RTMPose |
| RT-02 | **Giấy phép `flutter_blue_plus`** (bản gần đây đổi điều khoản cho tổ chức thương mại) | Có thể không dùng được nếu thương mại hóa | Kiểm tra điều khoản khi scaffold; dự phòng `flutter_reactive_ble` |
| RT-03 | **MongoDB Community không mã hóa khi lưu** | NFR-17 | AES-256-GCM tầng ứng dụng cho trường nhạy cảm (mật khẩu camera, hồ sơ sức khỏe, thẻ y tế, nhận xét báo cáo, ảnh/clip) + **BitLocker** ổ đĩa PC (chỉ số theo phút/giờ chỉ được bảo vệ bằng BitLocker — HLD §7.2) |
| RT-04 | MongoDB thiếu khóa ngoại | Dữ liệu mồ côi, nhận ca trùng, kích hoạt Premium hai lần | Kiểm tra trong service; unique index; cập nhật có điều kiện (`status` cũ trong điều kiện) cho nhận ca, IPN, hạn mức chăm sóc; transaction cho thao tác nhiều collection |
| RT-05 | **Một PC chạy tất cả** | NFR-13; IPN tới lúc PC tắt bị mất | Chấp nhận cho demo; BIOS tự bật, Docker tự khởi động; VNPay/MoMo **gửi lại IPN** nhiều lần khi không nhận phản hồi đúng; đơn không có IPN quá CFG-31 → job `PAYMENT_EXPIRE` hỏi trạng thái ở cổng rồi mới `EXPIRED`; IPN hợp lệ tới muộn vẫn ghi `PAID` (`lateIpn`, R-09) |
| RT-06 | **Tailscale Funnel** giới hạn băng thông, chỉ cổng 443/8443/10000 | Xem camera trực tiếp nhiều người cùng lúc có thể chậm | Phiên xem tối đa 5 phút; Socket.IO tự lùi về long-polling nếu WebSocket lỗi; thay Cloudflare Tunnel nếu cần |
| RT-07 | GPU trong Docker trên Windows (WSL2) lỗi driver | Dịch vụ AI không chạy | Chốt driver NVIDIA + CUDA 12.8 khi scaffold; dự phòng chạy `ai/` bằng venv trên Windows |
| RT-08 | Hãng điện thoại dừng app chạy nền / chặn thông báo | Không đổ chuông, mất phát hiện ngã điện thoại, mất dữ liệu vòng tay | FR-08 kiểm tra quyền (bỏ tối ưu pin, tự khởi động, thông báo); foreground service; thử Samsung/Xiaomi/Oppo/Vivo (NFR-22) |
| RT-09 | **Không OTP** | Đăng ký mạo danh SĐT | Chấp nhận cho demo; rate-limit đăng ký; bổ sung OTP khi triển khai thật |
| RT-10 | Firebase (Google) là bên thứ ba | Nội dung push đi qua Google | Push **không chứa dữ liệu sức khỏe** — chỉ mã sự kiện/ca + loại; app gọi API lấy chi tiết |
| RT-11 | Node 24 vào giai đoạn bảo trì từ 10/2026 | Ít tính năng mới | Vá bảo mật tới 04/2028; nâng Node 26 LTS qua Change Request nếu cần |
| RT-12 ⏳ | `sensors_plus` / `flutter_blue_plus` chạy trong **isolate của foreground service**; Android 14+ bắt buộc khai `foregroundServiceType` (`connectedDevice`, `health` — cần quyền `ACTIVITY_RECOGNITION`/`HIGH_SAMPLING_RATE_SENSORS`) | Phát hiện ngã/BLE dừng khi màn hình tắt | **Spike đầu B4** trên máy thật; dự phòng phần cảm biến + BLE viết native Kotlin trong service, Flutter chỉ nhận kết quả qua channel |
| RT-13 ⏳ | **Thời lượng pin vòng tay** (NFR-09 ≥ 3 ngày) chỉ là **ước lượng** 3–5 ngày; bản clone SuperMini tốn ~1 mA khi chờ (bản gốc ~20 µA) | Vòng hết pin sớm hơn dự kiến → mất theo dõi Premium | Đo dòng thật bằng đồng hồ vạn năng khi có hàng (spike đầu B4); tắt gyro MPU6050; khoảng kết nối BLE dài (≈ 1 s), ngủ chờ sự kiện giữa các lần đọc; nếu < 3 ngày → giảm tần suất đo MAX30102 khi NCT nằm yên và không có người xem; báo pin yếu CFG-16 |
| RT-14 ⏳ | MAX30102 ở **cổ tay** kém chính xác hơn ở ngón tay, nhiễu khi cử động | Báo nhầm chỉ số bất thường | Bỏ mẫu khi MPU6050 thấy đang cử động; điều kiện liên tục CFG-11 (2 phút); chỉ là **chỉ số tham khảo**, không chẩn đoán (BRD §1) |
| RT-15 ⏳ | **Chữ ký / số tiền IPN** sai hoặc IPN giả mạo; IPN gửi lặp | Mở khóa Premium không thu tiền, kích hoạt hai lần | Kiểm chữ ký HMAC với secret trong `.env`; đối chiếu số tiền với đơn trong CSDL; cập nhật đơn có điều kiện `status: PENDING` trong transaction (idempotent); return URL **không** kích hoạt gì |
| RT-16 ⏳ | Sandbox VNPay/MoMo cần **đăng ký tài khoản merchant test** và khai IPN URL (VNPay khai qua cổng merchant sandbox) | Không demo được thanh toán | Đăng ký sớm ở B4; IPN URL cố định `https://<máy>.ts.net/api/v1/payments/...`; công cụ giả IPN nội bộ cho kiểm thử tự động (ký bằng secret test) |
| RT-18 | JavaScript **không có kiểu tĩnh** (bỏ TypeScript ở v1.1) | Sai tên trường / giá trị enum chỉ lộ ra khi chạy | Enum khai một chỗ `utils/enums.js`; Mongoose schema có `enum`, `required`; `express-validator` ở mọi route nhận dữ liệu; kiểm thử API theo api-spec |
| RT-17 ⏳ | BLE vòng tay ghép kiểu "Just Works" (vòng không có màn hình) | Có thể bị nghe lén ở cự ly gần | Chấp nhận cho demo; app chỉ nhận vòng có `deviceCode` khớp mã Admin gán (FR-40); dữ liệu BLE không chứa danh tính |

---

## ✅ Checklist trước GATE-2 (duyệt lại theo CR-02)
- [x] Mọi lựa chọn có lý do bám NFR/FR + ≥ 1 phương án thay thế.
- [x] Mọi dòng có version cụ thể; dòng cũ ✅ đã xác nhận (2026-12-02), dòng mới ⏳ **chờ chủ dự án xác nhận cùng CR-02**.
- [x] Chuẩn dự án (cấu trúc repo 1 app, module mới, định danh app, bí mật thanh toán) thay cho mục Maven/Java (không áp dụng).
- [x] Giữ nguyên T-01..T-08; T-04 đổi 3 app → 1 app hai chế độ; thêm T-09..T-11 (T-09 đã chốt R-01).
- [x] Khớp kiểu kiến trúc (monolith + AI worker) và nhóm nghiệp vụ ở HLD v1.1.
- [x] v1.1: T-02 đổi sang Express 5 + JavaScript chia theo lớp, Swagger tự sinh (`swagger-autogen`); thêm RT-18.
- [x] Ô không dùng ghi "Không áp dụng" + lý do (cache, hàng đợi, OTA vòng tay).
- [x] Ràng buộc & rủi ro: giấy phép, vendor, dữ liệu cá nhân, chạy nền Android, pin vòng tay (ước lượng, đo khi có hàng), an toàn thanh toán.
- [x] Cột NFR trỏ đúng NFR-01..24 của SRS v1.0 (R-25); `—` = không gắn NFR riêng.
- [x] Vòng tay = nRF52840 SuperMini + lõi Adafruit nRF52/Bluefruit, GATT thêm `activity`, `config` (R-01..R-03).
