# HLD — ElderCare

| Phiên bản | v1.1 | Ngày | 2026-12-05 | Trạng thái | DONE — chờ duyệt CR-02 |
|-----------|------|------|------------|-----------|------------------------|

> **v1.0 so với v0.x:** CR-02 (D-19..D-38) đổi định vị sản phẩm sang **theo dõi sức khỏe NCT theo thời gian thực, cảnh
> báo và chịu trách nhiệm xử lý sự cố**, chia gói **Free / Premium** theo từng hồ sơ NCT. Bỏ hẳn phần bác sĩ / App Bác sĩ,
> cơ sở y tế, đặt lịch khám, bệnh án, nhắc thuốc và thiết bị đeo chuẩn Heart Rate của hãng (module `medications`,
> `appointments`, `records`, `wearables`; ADR-06 hết hiệu lực). Thay 3 app bằng **1 app hai chế độ**; thêm phát hiện ngã
> bằng **gia tốc kế điện thoại**, **vòng tay ElderCare** tự chế (nRF52840) qua BLE, **trung tâm theo dõi** (ca sự cố, hàng chờ, nhận
> ca nguyên tử, leo thang, điều đội hiện trường) với **Socket.IO**, **thanh toán VNPay/MoMo** qua IPN, **hồ sơ sức khỏe**,
> **báo cáo tuần**, **chăm sóc tại nhà**; CMS có **3 vai trò** ADMIN / STAFF / SPECIALIST. Kiểu kiến trúc và T-01..T-08 giữ nguyên.
> Bản này đã áp các chốt **R-01..R-25** (hợp đồng CR-02 §14) sau vòng viết đầu; mã NFR trỏ NFR-01..24 của SRS v1.0.
>
> **v1.1 (2026-12-05):** backend đổi NestJS → **Express 5 + JavaScript chia theo lớp** (ADR-19, techstack T-02). Phân quyền là
> middleware Express (§7.1); Socket.IO ở `socket/`. Luồng nghiệp vụ, dữ liệu, API không đổi.

Căn cứ: [BRD v1.0](../ba/BRD.md) · [SRS v1.0](../ba/SRS.md) · [techstack v1.0](techstack.md).
Sơ đồ "dễ nhìn" đi kèm: [architecture.html](architecture.html). File này là nguồn sự thật; mâu thuẫn → HLD.md thắng.

## 1. Quyết định kiểu kiến trúc

| Câu hỏi quyết định | Trả lời (trích BRD/SRS) | Nghiêng Monolith / Modular | Nghiêng Microservices |
|--------------------|-------------------------|----------------------------|-----------------------|
| Quy mô người dùng | Demo đồ án: ~50 người dùng đồng thời (NFR-12), ≤ 4 camera (NFR-05), vài nhân viên trực; không có kế hoạch tăng trưởng (D-07) | ✔ Nhỏ, tải ổn định | |
| Số miền nghiệp vụ & mức độc lập | 10 nhóm chức năng (M1–M10), 15 module backend nhưng **gắn chặt quanh hồ sơ NCT và gói của nó**: sự kiện → ca sự cố → hồ sơ sức khỏe → báo cáo → chăm sóc tại nhà đều đọc chung `Elder.plan`, liên kết người thân và phân công phụ trách để phân quyền (NFR-18, §8 BRD) | ✔ Ít ranh giới độc lập thật | |
| Nhu cầu triển khai / mở rộng độc lập | **Chỉ phần phát hiện ngã bằng camera** khác hẳn: Python, GPU, đọc RTSP liên tục (NFR-05). Ngã điện thoại / vòng tay xử lý **trên máy NCT**. Phần còn lại là CRUD + hẹn giờ + realtime nhẹ | ✔ Phần nghiệp vụ trọn gói | ✔ Riêng dịch vụ AI |
| Số đội & tần suất release | 1 người phát triển, release theo mốc đồ án | ✔ | |
| Năng lực vận hành | 1 PC, Docker Compose, không có CI/CD phân tán, không hạ tầng giám sát | ✔ Hạn chế | |

**Kết luận:** **Modular monolith + 1 dịch vụ AI tách riêng** (T-01, giữ nguyên qua CR-02).
- **Backend** là 1 ứng dụng Express, chia theo lớp (route → middleware → controller → service → model), 15 nhóm nghiệp vụ là tên file trong các lớp, dùng chung 1 MongoDB; model của nhóm nào chỉ service của nhóm đó dùng, nhóm khác gọi qua service. Realtime (Socket.IO) là **một file `socket/index.js` trong backend**, không phải dịch vụ riêng.
- **Dịch vụ AI** tách tiến trình Python riêng (khác ngôn ngữ, cần GPU, tải khác hẳn), **không có CSDL**, nói chuyện với backend qua REST nội bộ.
- **Logic thời gian thực sát người dùng nằm ở biên:** phát hiện ngã điện thoại, nhận dữ liệu vòng tay và đánh giá ngưỡng chỉ số chạy trong **dịch vụ nền của app trên máy NCT** (ADR-15, ADR-16); server giữ đếm ngược, ca sự cố và mọi quyết định có trách nhiệm.

## 2. Tổng quan kiến trúc

```mermaid
flowchart TB
  BAND["Vòng tay ElderCare<br/>nRF52840 · MAX30102 · MPU6050"] -- "BLE GATT" --> ELDERM

  subgraph Client["Kênh / Client"]
    subgraph APP["App ElderCare · Flutter · 1 APK"]
      ELDERM["Chế độ NCT<br/>E01–E07 + dịch vụ nền"]
      FAMM["Chế độ người thân<br/>F01–F29"]
    end
    CMSWEB["Web CMS · React + Vite<br/>ADMIN · STAFF · SPECIALIST"]
  end

  subgraph PC["PC RTX 5060 Ti · Docker Compose"]
    FUNNEL["Tailscale Funnel<br/>HTTPS *.ts.net"]
    subgraph BE["backend · Express (monolith)"]
      direction LR
      AUTH[auth] --- ELD[elders] --- CAMM[cameras] --- EVT[events] --- INC[incidents]
      BND[bands] --- BIL[billing] --- HLT[health] --- HC[homecare] --- ADM[admin]
      CFG[config] --- AUD[audit] --- JOBS[jobs] --- NOTI["notifications<br/>FCM + Socket.IO"] --- FILES[files]
    end
    AI["ai · Python<br/>YOLO26-pose + quy tắc"]
    MTX["mediamtx<br/>RTSP → HLS"]
    DB[("mongo 8.0<br/>replica set rs0")]
    VOL[("volume /data/files<br/>AES-256-GCM")]
  end
  CAM["Camera IP<br/>RTSP · LAN"]
  FCM["Firebase Cloud Messaging"]
  PAY["VNPay sandbox · MoMo test"]

  ELDERM & FAMM -- "HTTPS REST" --> FUNNEL
  FAMM -- "Socket.IO /family (tiến trình ca)" --> FUNNEL
  CMSWEB -- "HTTPS REST + Socket.IO /admin" --> FUNNEL
  FUNNEL --> BE
  FAMM & CMSWEB -- HLS --> FUNNEL --> MTX
  BE --> DB
  FILES --> VOL
  AI -- "REST nội bộ" --> BE
  CAM -- RTSP --> AI
  CAM -- RTSP --> MTX
  MTX -- "hook xác thực phiên xem" --> BE
  NOTI --> FCM -- push --> ELDERM & FAMM
  BIL -- "tạo đơn / payUrl" --> PAY
  FAMM -- "trang thanh toán (Custom Tabs)" --> PAY
  PAY -- "IPN qua Funnel" --> FUNNEL
  ELDERM -. "gọi điện SIM (SOS)" .-> PHONE["Người liên hệ ưu tiên (Free)<br/>Tổng đài trực CFG-19 (Premium)"]
```

**Phân lớp backend:** `route` (URL) → `middleware` (xác thực, phân quyền §7.1, validate) → `controller` (đọc request, trả
response) → `service` (nghiệp vụ, trạng thái) → `model` (Mongoose). Socket.IO ở `socket/`. Cây thư mục ở LLD §2.
Service phát sự kiện nội bộ qua service `notifications` (`notify.toFamily(...)`, `realtime.emit(room, event, payload)`) —
không module nào tự gọi FCM hay Socket.IO.

## 3. Thành phần chính

| Component | Trách nhiệm | Công nghệ | Dữ liệu sở hữu | Phụ thuộc |
|-----------|-------------|-----------|----------------|-----------|
| **App ElderCare — Chế độ NCT** (`apps/mobile`, khi không có phiên người thân) | E01–E07: chờ gắn máy (hiện QR), đồng ý, kiểm tra quyền, màn chính (SOS, trạng thái vòng tay, "người hỗ trợ đang đến"), "Tôi ổn"/SOS/"Trung tâm đang xử lý", Cài đặt có PIN, kết nối vòng tay. Gọi SOS bằng SIM | Flutter, flutter_tts, qr_flutter | Khóa thiết bị (`flutter_secure_storage`) | backend, FCM |
| **Dịch vụ nền Chế độ NCT** (foreground service, trong cùng app) | Chạy khi máy đã gắn, **độc lập với chế độ giao diện** (D-20): (1) phát hiện ngã bằng gia tốc kế (FR-12); (2) giữ BLE vòng tay, gom chỉ số theo phút (FR-41); (3) đánh giá ngưỡng CFG-11..13 cục bộ (FR-42); (4) hàng đợi offline 24 giờ | flutter_foreground_task, sensors_plus, flutter_blue_plus, sqflite_sqlcipher | Bộ đệm mã hóa: lô chỉ số chưa gửi, sự kiện/SOS chờ gửi, bản sao CFG | backend, vòng tay |
| **App ElderCare — Chế độ người thân** (sau "Đăng nhập người thân") | F01–F29: tài khoản, hồ sơ NCT, quét QR gắn máy, người thân, liên hệ SOS, camera, báo động, sự kiện + tiến trình ca, thống kê, gói & thanh toán, chỉ số & vòng tay, hồ sơ sức khỏe, thẻ y tế, báo cáo tuần, chăm sóc tại nhà | Flutter, mobile_scanner, fl_chart, video_player, socket_io_client, url_launcher | Access/refresh token | backend, FCM, MediaMTX, VNPay/MoMo (trang thanh toán) |
| **Vòng tay ElderCare** | Đo nhịp tim/SpO2 (MAX30102), phát hiện tiếp xúc da (`wornState`), tự phát hiện ngã (MPU6050: > CFG-09 rồi nằm yên CFG-10 → `fallAlert`), tính phút có vận động (`activity`, R-02), nhận CFG-09/10 qua `config` (R-03), báo pin; phát qua GATT §5.3 | nRF52840 SuperMini (sạc LiPo trên board), firmware Arduino — lõi Adafruit nRF52 + Bluefruit (R-01) | Không (chỉ RAM; CFG-09/10 nhận lại mỗi lần kết nối) | App máy NCT (BLE) |
| **Web CMS** | C01–C16 theo vai trò: STAFF (ca trực, bảng theo dõi, hàng chờ, xử lý ca, điều đội, xếp lịch chăm sóc); SPECIALIST (tư vấn ca, hồ sơ sức khỏe, nhận xét & phát hành báo cáo tuần); ADMIN (nhân sự, người dùng, phân công, gói cước & giao dịch, kho vòng tay, đội hiện trường, danh mục, cấu hình, báo cáo, nhật ký) | React 19, Vite 8, Ant Design 5, TanStack Query, socket.io-client | — | backend (`/api/v1/admin/*`, Socket.IO namespace `/admin`), MediaMTX |
| **backend** | REST API cho app, CMS, `ai`, cổng thanh toán; Socket.IO gateway; nghiệp vụ, phân quyền, hẹn giờ, push, lưu tệp; phục vụ file tĩnh CMS | Express 5, Mongoose 8, socket.io 4 | Toàn bộ collection (§3.1) + tệp mã hóa | MongoDB, FCM, VNPay, MoMo, volume |
| **ai** | Đọc RTSP từng camera ≥ 5 fps, pose + quy tắc (CFG-03, CFG-04), bộ đệm vòng 10 giây trong RAM, cắt ảnh + clip khi ngã, heartbeat | Python 3.12, PyTorch cu128, YOLO26-pose, OpenCV | **Không có** | backend (REST nội bộ), camera |
| **mediamtx** | RTSP → HLS theo yêu cầu khi người thân xem (FR-16) hoặc nhân viên **đang xử lý ca mở** xem (D-36; chuyên viên không xem — R-15) | MediaMTX 1.x | — | camera, backend (hook xác thực) |
| **mongo** | CSDL vận hành, replica set 1 node `rs0` (transaction) | MongoDB 8.0 | — | — |

### 3.1 Module backend & dữ liệu sở hữu

*"Module" = một nhóm nghiệp vụ, ở code là các file cùng tên trong `routes/`, `controllers/`, `services/`, `models/`
(ví dụ `billing` → `billing.routes.js`, `billing.controller.js`, `payment.service.js`, `payment.model.js`…). Collection của
nhóm nào thì chỉ service của nhóm đó đọc/ghi.*

| Module | FR | Collection sở hữu (tên VN · tên Mongo; chi tiết ở LLD) |
|--------|----|-----------------------------------------------------------|
| `auth` | FR-01..03, FR-80 | NguoiDung `users`, NhanSuCMS `cms_users`, DongY `consents`, RefreshToken `refresh_tokens` |
| `elders` | FR-04..09 | HoSoNCT `elders` (gồm `plan`, `premiumUntil`), MayNCT `elder_devices`, LienKet `elder_links`, MaMoi `invite_codes`, MaGhep `pair_codes`, LienHeSOS `sos_contacts` |
| `cameras` | FR-10, FR-14..16 | Camera `cameras`, PhienXemTrucTiep `live_sessions` |
| `events` | FR-11..13, FR-20..24, FR-42 (tạo sự kiện) | SuKien `events`, TepSuKien (qua `files`), LuotBaoDong `alarm_deliveries` |
| `incidents` | FR-50..56 | CaSuCo `incident_cases`, DieuDoi `dispatches`, DoiHienTruong `field_teams`, CaTruc `duty_shifts` |
| `bands` | FR-40..43 | VongTay `bands`, ChiSoPhut `vitals_minute` *(time-series)*, ChiSoGio `vitals_hour` |
| `billing` | FR-30..33, FR-83 | GoiCuoc `plans`, DangKyGoi `subscriptions`, GiaoDich `payments` |
| `health` | FR-60..63 | HoSoSucKhoe `health_profiles`, BaoCaoTuan `weekly_reports` |
| `homecare` | FR-70..73 | LichChamSoc `home_visits` |
| `admin` | FR-81, FR-82, FR-84..86, FR-88 | DanhMuc `catalog_items`, PhanCong `assignments` (đọc module khác qua service) |
| `config` | FR-87 | CauHinh `configs`, `config_history` |
| `audit` | FR-89 | NhatKyTruyCap `access_logs` |
| `jobs` | — | Job `jobs` (§4.9) |
| `notifications` | — | ThietBiNhanPush `push_tokens` + **Socket.IO gateway** (§5.2) |
| `files` | — | `files` (metadata; nội dung mã hóa trên volume `/data/files`) |

### 3.2 App một APK, hai chế độ

```mermaid
flowchart LR
  START(["Mở app"]) --> K{"Có khóa thiết bị<br/>(máy đã gắn)?"}
  K -- không --> E01["E01 Chờ gắn máy<br/>hiện QR"]
  K -- có --> SVC["Bật dịch vụ nền<br/>(ngã · BLE · ngưỡng · offline)"]
  SVC --> J{"Có phiên<br/>người thân?"}
  E01 --> J
  J -- không --> E04["Chế độ NCT<br/>E04 màn chính"]
  J -- có --> F05["Chế độ người thân<br/>F05 trang chủ"]
  E04 -- "nút Đăng nhập người thân" --> F01["F01 Đăng nhập"] --> F05
  F05 -- "Đăng xuất" --> E04
```

- Khóa thiết bị (máy NCT) và token người thân **lưu tách nhau**; đăng nhập/đăng xuất người thân **không** đụng tới khóa thiết bị hay dịch vụ nền. Sự kiện "Tôi ổn"/SOS đến khi đang ở Chế độ người thân vẫn bật màn E05 toàn màn hình.
- Một máy chỉ có **1 FCM token**: `push_tokens` ghi token kèm loại chủ (`ELDER_DEVICE` / `USER`); payload push mang `audience` + `elderId` để app chuyển đúng màn.
- **Người thân đăng nhập trên máy NCT** (R-23): tự đăng xuất sau 10 phút không thao tác hoặc khi đóng app; **không** đăng ký FCM token `USER` (không nhận báo động người thân trên máy đó).

## 4. Luồng dữ liệu chính

### 4.1 Gắn máy NCT bằng QR (FR-04, D-21)

```mermaid
sequenceDiagram
  autonumber
  participant E as Máy NCT (chưa gắn)
  participant BE as backend (elders)
  participant R as App người thân
  E->>BE: POST /elder/pair-codes
  BE-->>E: pairCode + pollToken (TTL CFG-21)
  E->>E: E01 hiện QR(pairCode) + mã chữ 8 ký tự dưới QR (R-22)
  loop mỗi 3 giây tới khi hết hạn
    E->>BE: GET /elder/pair-codes/{pollToken}
  end
  R->>BE: POST /elders (F06, nếu chưa có hồ sơ)
  R->>BE: POST /elders/{id}/bind-device {pairCode} (F07 quét QR hoặc nhập mã thủ công)
  BE->>BE: mã còn hạn? (PAIR_CODE_EXPIRED) · NCT chưa có máy? (DEVICE_ALREADY_BOUND)
  BE->>BE: sinh deviceKey 256 bit, lưu băm ở elder_devices, gắn vào pair code
  E->>BE: GET /elder/pair-codes/{pollToken}
  BE-->>E: deviceKey (trả đúng 1 lần, xóa bản rõ)
  E->>E: lưu secure storage → E02 đồng ý
  E->>BE: POST /elder/consent (đồng ý → elders ACTIVE; không → CHO_DONG_Y)
  E->>BE: PUT /elder/permissions (E03) · PUT /elder/push-token
  E->>E: bật dịch vụ nền → E04
```

Gỡ máy (`DELETE /elders/{id}/device`) thu hồi khóa → mọi request `X-Device-Key` cũ nhận 401 `DEVICE_REVOKED`, app về E01, hồ sơ về `CHO_GHEP`. Trạng thái hồ sơ (`CHO_GHEP` → `ACTIVE` | `CHO_DONG_Y`) theo SRS FR-04; gắn máy chưa đổi trạng thái, chỉ NCT đồng ý mới `ACTIVE`.

### 4.2 Phát hiện ngã 3 nguồn → "Tôi ổn" → Free / Premium (FR-11..13, FR-21..22, FR-42) — luồng quan trọng nhất

```mermaid
flowchart TD
  SC["Camera → ai<br/>POST /internal/fall-events<br/>source CAMERA"] --> M
  SP["Điện thoại NCT: đỉnh > CFG-09<br/>rồi bất động CFG-10<br/>POST /elder/events source PHONE"] --> M
  SB["Vòng tay fallAlert → máy NCT<br/>POST /elder/events source BAND"] --> M
  M{"NCT có sự kiện FALL<br/>đang mở trong CFG-05?"}
  M -- có --> ADD["Thêm nguồn vào sự kiện cũ<br/>(không tạo mới)"]
  M -- không --> CD["SuKien FALL · COUNTDOWN<br/>job COUNTDOWN_EXPIRE = now + CFG-01"]
  CD --> OK{"NCT bấm 'Tôi ổn'<br/>trong CFG-01?"}
  OK -- có --> CAN["CANCELLED_BY_ELDER<br/>hủy job"]
  OK -- "hết giờ (kể cả máy NCT tắt)" --> P{"Elder.plan<br/>lúc hết giờ"}
  P -- FREE --> AL["ALERTING<br/>chuông toàn màn hình mọi người thân<br/>job ALARM_REPEAT mỗi CFG-02"]
  AL --> ACK["Người thân xác nhận → ACKNOWLEDGED<br/>→ đóng → RESOLVED (FR-22)"]
  P -- PREMIUM --> HO["SuKien HANDED_OVER + CaSuCo WAITING<br/>(transaction) → §4.3"]
```

- **"Tôi ổn" hiện ngay trên máy NCT:** nguồn PHONE/BAND do chính máy phát hiện nên mở E05 tức thì rồi mới gửi; nguồn CAMERA đến máy NCT qua FCM ưu tiên cao. **Đếm ngược chuẩn chạy ở server** (job) — máy NCT tắt/mất mạng vẫn báo động (ADR-04).
- **Mất mạng khi phát hiện (PHONE/BAND):** máy đếm ngược cục bộ CFG-01; không bấm → xếp hàng gửi khi có mạng kèm `localCountdownDone=true` và thời điểm phát hiện thật → server bỏ qua COUNTDOWN, đi thẳng nhánh Free/Premium. Hạn chế đã biết: báo động chỉ đi khi có mạng lại (Free vẫn gọi được SOS bằng SIM).
- **Gộp nguồn (CFG-05)** chạy ở server trong 1 cập nhật có điều kiện trên sự kiện FALL mở gần nhất của NCT; danh sách nguồn lưu trong sự kiện (FR-23 hiển thị).
- **Free — hai người thân cùng xác nhận:** `findOneAndUpdate({_id, status:'ALERTING'}, {status:'ACKNOWLEDGED', ackBy})` — người tới trước thắng, người sau nhận 409 kèm tên người xử lý; hủy `ALARM_REPEAT`; NOTI người thân khác + máy NCT "{Tên} đang đến".
- **Ngân sách độ trễ NFR-01 / NFR-02 / NFR-03:** `ai` → backend ≤ 2 s; tạo sự kiện + push ≤ 1 s; FCM ưu tiên cao ≤ 5 s; job quét mỗi 2 s nên hết giờ lệch tối đa 2 s; Socket.IO `case.created` ≤ 1 s sau khi hết giờ (ca hiện ở C03 ≤ 5 s).

### 4.3 Ca sự cố Premium: hàng chờ → nhận ca → xử lý → leo thang (FR-50..56, D-28, D-29, D-33)

```mermaid
sequenceDiagram
  autonumber
  participant J as jobs
  participant BE as backend (events, incidents)
  participant WS as Socket.IO
  participant F as FCM
  participant S as Nhân viên trực (CMS)
  participant R as Người thân
  participant E as Máy NCT
  J->>BE: COUNTDOWN_EXPIRE (NCT PREMIUM) hoặc SOS Premium
  BE->>BE: transaction: NCT đã có ca mở? → gắn sự kiện vào ca đó (R-13)<br/>không → SuKien HANDED_OVER (caseId) + CaSuCo WAITING + job CASE_ESCALATE = now + CFG-18
  BE->>WS: case.created → phòng staff (cờ "của tôi" cho NV phụ trách) + admin
  BE->>F: NOTI ưu tiên cao tới mọi người thân (không lặp chuông)
  BE->>F: data STATUS → máy NCT hiện "Trung tâm đang xử lý"
  alt nhân viên nhận trong CFG-18
    S->>BE: POST /admin/cases/{id}/take
    BE->>BE: onDuty? (NOT_ON_DUTY) · findOneAndUpdate status WAITING hoặc ESCALATED → IN_PROGRESS, staffId
    BE-->>S: 200 — người sau nhận 409 CASE_TAKEN
    BE->>J: hủy CASE_ESCALATE · ca đã ESCALATED → hủy ALARM_REPEAT, dừng chuông người thân (R-11)
    BE->>WS: case.updated (IN_PROGRESS, tên nhân viên)
  else quá CFG-18 chưa ai nhận
    J->>BE: CASE_ESCALATE (điều kiện status = WAITING)
    BE->>BE: WAITING → ESCALATED
    BE->>F: ALARM chuông toàn màn hình mọi người thân + job ALARM_REPEAT (như Free)
    BE->>WS: case.updated → admin (cảnh báo leo thang)
    R->>BE: POST /events/{id}/ack → dừng chuông, ghi người xác nhận vào ca
    Note over BE: ca vẫn ESCALATED, chờ nhân viên nhận và đóng
  end
  S->>BE: GET /admin/elders/{id}/overview (hồ sơ, thẻ y tế, chỉ số — CMS-H)
  S->>BE: POST /admin/cases/{id}/live-sessions (camera — chỉ người xử lý, khi ca mở)
  S->>BE: POST /admin/cases/{id}/notes · /consult (nhờ chuyên viên) · /dispatches
  BE->>WS: case.updated → phòng case:{id} (CMS + app người thân F16)
  BE->>F: data STATUS → máy NCT "người hỗ trợ đang đến" (khi điều đội)
  S->>BE: PATCH /admin/dispatches/{id} CALLED → EN_ROUTE → ARRIVED → DONE
  S->>BE: POST /admin/cases/{id}/close {outcome}
  BE->>F: NOTI người thân kết quả · máy NCT về E04
```

- **Trạng thái ca:** `WAITING` → (`ESCALATED`) → `IN_PROGRESS` → `DISPATCHED` (có điều đội đầu tiên) → `ON_SITE` (điều đội `ARRIVED`) → `CLOSED` + `outcome`. Ca đóng rồi → `CASE_CLOSED` cho mọi thao tác ghi.
- **Nhận ca nguyên tử** (ADR-17): một `findOneAndUpdate` có điều kiện trạng thái — không khóa, không hàng đợi; hai nhân viên bấm cùng lúc chỉ một người thắng.
- **Hàng chờ chung:** mọi STAFF `onDuty` thấy mọi ca; ca của NCT mình phụ trách gắn cờ "của tôi" (D-33). Ca mở quá CFG-25 tô đỏ (CMS tự tính từ `createdAt`, không cần job).
- **Mỗi NCT tối đa 1 ca mở** (R-13): unique partial index; sự kiện mới khi đang có ca mở được gắn vào ca (dòng thời gian `EVENT_ATTACHED`).
- **Không chuyển ca giữa nhân viên ở v1.0** (R-17): nhân viên còn ca `IN_PROGRESS`/`DISPATCHED`/`ON_SITE` không tắt được "Đang trực" và Admin không khóa được tài khoản đó → `STAFF_HAS_OPEN_CASES`.
- **Chuyên viên tư vấn** (FR-54): `consult` thêm chuyên viên vào ca (mặc định chuyên viên phụ trách) → Socket.IO tới chuyên viên đó; chuyên viên ghi `advice`; quyền xem dữ liệu sức khỏe mở theo ca (§7.1) nhưng **không xem camera trực tiếp** (R-15).
- **Đội hiện trường ngoài hệ thống** (D-32): nhân viên gọi điện rồi tự cập nhật `dispatches`; trạng thái ca `DISPATCHED`/`ON_SITE` suy ra từ điều đội.
- **Gói hết hạn khi ca đang mở:** ca vẫn xử lý tới khi đóng (BRD §4).

### 4.4 SOS (FR-20, D-30)

1. NCT giữ nút SOS 3 giây → máy NCT **song song**: (a) gọi SIM (Intent `ACTION_CALL`, không qua server) — **Free:** người liên hệ ưu tiên số 1; **Premium:** số tổng đài trực CFG-19 (lấy từ `GET /elder/me`, lưu sẵn trên máy); (b) lấy GPS ≤ 10 s; (c) `POST /elder/sos`.
2. Backend tạo SuKien `SOS` / `BUTTON` **không qua COUNTDOWN**: Free → `ALERTING` + ALARM mọi người thân + `ALARM_REPEAT`; Premium → `HANDED_OVER` + CaSuCo `WAITING` như §4.3 (kèm `CASE_ESCALATE`).
3. Có vị trí → `POST /elder/sos/{id}/location` (cập nhật sự kiện, đẩy `case.updated` nếu có ca).
4. "Hủy SOS" trong CFG-08 → `POST /elder/sos/{id}/cancel` → `CANCELLED_BY_ELDER`, dừng chuông, NOTI người nhận. Premium: ca còn `WAITING`/`ESCALATED` → tự đóng `outcome = FALSE_ALARM` (R-12); ca đã có người nhận → giữ nguyên, báo nhân viên (nhân viên tự đóng).
5. Mất mạng → yêu cầu (c) vào hàng đợi offline kèm **thời điểm kích hoạt thật**; cuộc gọi SIM vẫn đi.

### 4.5 Chỉ số vòng tay → server, ngưỡng cục bộ (FR-41..43, D-27, D-37)

```mermaid
sequenceDiagram
  autonumber
  participant B as Vòng tay
  participant E as Máy NCT (dịch vụ nền)
  participant BE as backend (bands, events)
  participant WS as Socket.IO
  participant FAM as App người thân
  E->>B: kết nối → ghi config {CFG-09, CFG-10} (R-03)
  B-->>E: notify 0x2A37 nhịp tim (~1 s), 0x2A5F SpO2, wornState, pin 0x2A19, activity (mỗi phút — R-02)
  E->>E: bỏ mẫu khi NOT_WORN hoặc đang cử động, gom theo phút (kèm active = có vận động)
  E->>E: đánh giá CFG-12/CFG-13 liên tục CFG-11 (cục bộ)
  E->>BE: mỗi phút POST /elder/vitals (lô, offline đệm 24 giờ rồi gửi bù)<br/>có người xem: thêm latest mỗi 5 s (R-10)
  BE->>BE: NCT PREMIUM? (PREMIUM_REQUIRED) → lưu vitals_minute (TTL CFG-17)
  BE->>WS: vitals.tick → phòng elder:{id} (NV/CV có quyền §7.1)
  FAM->>BE: GET /elders/{id}/vitals/live (poll 5 s khi F09/F22 mở)
  Note over E: ngoài ngưỡng liên tục CFG-11
  E->>E: E05 "Tôi ổn" ngay trên máy (≤ 5 s)
  alt có mạng
    E->>BE: POST /elder/events {VITALS, BAND, detail HR/SPO2, LOW/HIGH}
    BE->>BE: chặn trùng CFG-14 → SuKien COUNTDOWN, tiếp như §4.2
  else mất mạng
    E->>E: đếm ngược cục bộ CFG-01, không bấm → xếp hàng kèm localCountdownDone
  end
  B-->>E: fallAlert → POST /elder/events {FALL, BAND} như §4.2
  E->>BE: PUT /elder/band-status khi CONNECTED / DISCONNECTED / NOT_WORN / LOW_BATTERY đổi
```

- **Xem trực tiếp ≤ 10 s (NFR-04, R-10):** khi có người xem (app poll `vitals/live` ở F22, hoặc CMS vào phòng `elder:{id}` ở C02/C05), backend đặt `bands.liveWatchUntil` cho NCT (60 s, gia hạn mỗi lần poll/còn người trong phòng) và gửi push dữ liệu im lặng `LIVE_WATCH` tới máy NCT; máy gửi **giá trị mới nhất mỗi 5 s** (cùng `POST /elder/vitals`, trường `latest`) tới khi hết hạn. Lô theo phút **luôn** gửi. Không ai xem → chỉ lô 1 phút (tiết kiệm pin — NFR-09).
- **Ngưỡng là cấu hình chung** CFG-11..14 (D-37), máy NCT nhận qua `GET /elder/me` và làm mới khi có push `SYNC scope=CONFIG`; CFG-09/10 được máy NCT ghi xuống vòng qua đặc tính `config` mỗi lần kết nối (R-03).
- **Mất kết nối / không đeo / pin yếu (FR-43):** máy báo `PUT /elder/band-status`; job `BAND_CHECK` (mỗi phút) thấy không có lô mới hoặc `NOT_WORN` quá CFG-15, hoặc pin < CFG-16 → NOTI người thân + Socket.IO `band.status` (CMS).
- **Cấp & ghép vòng (FR-40, D-26):** Admin `POST /admin/bands/{id}/assign` (vòng phải `IN_STOCK` → `BAND_NOT_IN_STOCK`; NCT đã có vòng → `BAND_ALREADY_ASSIGNED`) → `ASSIGNED`; người thân vào E06 (PIN) → E07 quét BLE, đọc `deviceCode` → `POST /elder/band/pair` → khớp mã gán? (`BAND_NOT_ASSIGNED`, `BAND_CODE_MISMATCH`) → `PAIRED`. Hết gói → Admin `recover` → `RECOVERED`.
- **Tổng hợp giờ:** job `VITALS_ROLLUP` mỗi giờ gộp `vitals_minute` → `vitals_hour` (min/avg/max, phút đeo, **phút vận động** `activeMinutes`, số phút vượt ngưỡng) — nguồn cho biểu đồ dài hạn và báo cáo tuần.

### 4.6 Thanh toán → IPN → kích hoạt; hết hạn (FR-30..33, D-25)

```mermaid
sequenceDiagram
  autonumber
  participant FAM as App người thân
  participant BE as backend (billing)
  participant G as VNPay / MoMo (sandbox)
  participant J as jobs
  FAM->>BE: POST /payments {elderId, purpose, planId hoặc visit (nháp: ngày, buổi, dịch vụ, ghi chú), provider}
  BE->>BE: giá lấy từ plans / catalog (không tin client) → Payment PENDING, hết hạn now + CFG-31
  BE->>J: job PAYMENT_EXPIRE
  alt VNPAY
    BE->>BE: dựng URL vnp_* (vnp_ExpireDate = hạn đơn), ký vnp_SecureHash HMAC-SHA512
  else MOMO
    BE->>G: POST /v2/gateway/api/create (captureWallet, signature HMAC-SHA256)
    G-->>BE: payUrl
  end
  BE-->>FAM: payUrl
  FAM->>G: mở Custom Tabs, người dùng thanh toán
  G->>BE: IPN qua Funnel (VNPay GET /payments/vnpay/ipn · MoMo POST /payments/momo/ipn)
  BE->>BE: kiểm chữ ký (PAYMENT_INVALID_SIGNATURE) → tìm đơn → đối chiếu số tiền (PAYMENT_AMOUNT_MISMATCH)<br/>đơn đã EXPIRED mà IPN thành công hợp lệ → vẫn PAID, cờ lateIpn (R-09)
  BE->>BE: transaction: Payment PENDING/EXPIRED → PAID (có điều kiện) + SUBSCRIPTION: subscriptions ACTIVE + Elder PREMIUM, premiumUntil = max(now, premiumUntil) + n tháng + đặt lại PREMIUM_REMIND, PREMIUM_EXPIRE · EXTRA_VISIT: tạo HomeVisit từ visit nháp
  BE-->>G: phản hồi đúng chuẩn cổng (VNPay RspCode 00 · MoMo HTTP 204)
  Note over BE,G: IPN lặp với đơn đã PAID → PAYMENT_ALREADY_PROCESSED, vẫn trả thành công cho cổng
  G->>FAM: redirect returnUrl (/payments/vnpay/return hoặc redirectUrl MoMo) → quay lại app
  FAM->>BE: GET /payments/{id} tới khi PAID / FAILED / EXPIRED
  BE->>BE: NOTI người thân khác · Socket.IO admin "NCT mới Premium: gán vòng, phân công"
```

- **IPN là nguồn sự thật duy nhất** (ADR-13): return URL chỉ hiển thị kết quả, không kích hoạt gì. Kết quả lỗi từ cổng (VNPay `vnp_ResponseCode` ≠ `00`, MoMo `resultCode` ≠ 0) → `FAILED`.
- **Idempotent:** xử lý IPN gói trong 1 transaction, bước đầu là `Payment.findOneAndUpdate({_id, status:{$in:['PENDING','EXPIRED']}}, {status:'PAID', providerTxnId, paidAt})`; không khớp → đơn đã xử lý → trả thành công cho cổng, không cộng hạn lần hai. Lưu nguyên văn IPN (đã kiểm chữ ký) để đối soát (FR-33, FR-83).
- **Cộng dồn** (D-25): mua khi còn hạn → cộng vào `premiumUntil` hiện tại; hủy job PREMIUM_REMIND/PREMIUM_EXPIRE cũ, tạo mới.
- **Mua lượt chăm sóc thêm** (`purpose = EXTRA_VISIT`): xem §4.8.
- **Hết hạn:** `PREMIUM_REMIND` tại `premiumUntil` − mỗi mốc CFG-20 (7 ngày, 1 ngày) → NOTI người thân. `PREMIUM_EXPIRE` tại `premiumUntil` (kiểm tra lại `premiumUntil ≤ now` để bỏ qua nếu đã gia hạn) → transaction: Elder `FREE`, subscription `EXPIRED`, gỡ `assignments`; từ đó `POST /elder/vitals` trả `PREMIUM_REQUIRED` (máy NCT dừng gửi); Socket.IO admin "cần thu hồi vòng"; **giữ nguyên dữ liệu**; ca đang mở vẫn xử lý.
- **Đơn quá hạn (R-09):** `PAYMENT_EXPIRE` (hạn CFG-31 + 2 phút) **hỏi trạng thái ở cổng trước** (VNPay `querydr` / MoMo `query`): đã trả → xử lý như IPN; chưa → `PENDING` → `EXPIRED`. IPN thành công hợp lệ tới sau khi đơn `EXPIRED` → vẫn ghi `PAID` + `lateIpn` và kích hoạt bình thường (tiền đã thu). `PAYMENT_EXPIRED` chỉ hiện qua `failureCode` của đơn / tham số trang return.

### 4.7 Báo cáo sức khỏe tuần (FR-62, FR-63, D-34)

```mermaid
sequenceDiagram
  autonumber
  participant J as jobs
  participant BE as backend (health)
  participant WS as Socket.IO
  participant CV as Chuyên viên (CMS)
  participant F as FCM
  participant R as Người thân
  J->>BE: WEEKLY_REPORT (CFG-30, mặc định Thứ Hai 07:00)
  BE->>BE: mỗi NCT PREMIUM: tổng hợp tuần trước từ vitals_hour, events, trạng thái vòng
  BE->>BE: weekly_reports DRAFT (unique elderId + tuần → chạy lại không sinh trùng)<br/>+ job REPORT_AUTOPUBLISH = generatedAt + 72 giờ (R-16)
  BE->>WS: thông báo chuyên viên phụ trách (C06)
  BE->>J: tự lên lịch lần chạy tuần sau
  CV->>BE: PUT /admin/weekly-reports/{id}/comment (nhận xét + khuyến nghị)
  CV->>BE: POST /admin/weekly-reports/{id}/publish
  BE->>BE: DRAFT → PUBLISHED có điều kiện (REPORT_ALREADY_PUBLISHED)
  BE->>F: NOTI người thân → F25
  opt thấy bất thường
    CV->>BE: POST /admin/elders/{id}/home-visits (origin CENTER, không trừ lượt)
  end
  opt quá 72 giờ vẫn DRAFT
    J->>BE: REPORT_AUTOPUBLISH (điều kiện status = DRAFT)
    BE->>BE: PUBLISHED, autoPublished = true, ghi chú "Chưa có nhận xét của chuyên viên"
    BE->>F: NOTI người thân → F25
  end
```

Nội dung báo cáo: nhịp tim, SpO2 (min/avg/max theo ngày), thời gian đeo, **phút vận động trung bình/ngày** (từ `vitals_minute.active` — R-02), số sự cố theo loại, số lần vượt ngưỡng. NCT hết Premium → báo cáo `DRAFT` bị hủy (xóa bản nháp, hủy job `REPORT_AUTOPUBLISH` — R-16); báo cáo đã `PUBLISHED` giữ nguyên.

### 4.8 Chăm sóc tại nhà + hạn mức (FR-70..73, D-35, D-38)

```mermaid
flowchart TD
  A["Người thân F27<br/>POST /elders/{id}/home-visits<br/>1 lượt: ngày, buổi Sáng/Chiều, dịch vụ, ghi chú"] --> L{"Trước ≥ CFG-28<br/>và ≤ 60 ngày?"}
  L -- không --> LE["VISIT_LEAD_TIME"]
  L -- có --> D{"Trùng ngày + buổi<br/>với lượt chưa hủy?"}
  D -- có --> DE["409 VISIT_SESSION_DUPLICATE"]
  D -- không --> Q{"Lượt miễn phí tháng đó<br/>đã dùng < CFG-27?"}
  Q -- có --> RQ["HomeVisit REQUESTED<br/>origin FAMILY, paid = false"]
  Q -- không --> QE["409 VISIT_QUOTA_EXCEEDED<br/>kèm giá lượt thêm"]
  QE --> PAY["POST /payments purpose EXTRA_VISIT<br/>visit nháp (§4.6)"] --> IPN["IPN PAID →<br/>HomeVisit REQUESTED, paid = true"]
  C["NV/CV: POST /admin/elders/{id}/home-visits<br/>origin CENTER (không trừ lượt)"] --> RQ2["REQUESTED"]
  RQ & IPN & RQ2 --> SCH["NV PATCH /admin/home-visits/{id}<br/>SCHEDULED (giờ, người đi — đội CARE)"]
  SCH --> IP["IN_PROGRESS"] --> DONE["COMPLETED + kết quả"]
  SCH -. "hủy" .-> CAN["CANCELLED"]
  RQ -. "hủy" .-> CAN
```

- **Đặt từng lượt, không có lịch lặp** (R-05): ngày + buổi **Sáng (08:00–12:00) / Chiều (13:00–17:00)** + dịch vụ + ghi chú; buổi bắt đầu ≥ now + CFG-28 và ≤ hôm nay + 60 ngày (`VISIT_LEAD_TIME`); trùng ngày + buổi với lượt chưa hủy → `VISIT_SESSION_DUPLICATE` (R-18).
- **Hạn mức** = số lượt miễn phí `origin FAMILY` đang giữ ô hạn mức trong **tháng của ngày hẹn** (`GET /elders/{id}/home-visit-quota`). Chống hai người thân đặt cùng lúc vượt hạn mức: mỗi lượt miễn phí giữ một `quotaSlot` (1..CFG-27) dưới **unique index** `(elderId, monthKey, quotaSlot)` — trùng khóa ⇒ thử ô kế tiếp ⇒ hết ô ⇒ `VISIT_QUOTA_EXCEEDED` (chi tiết LLD §1.8).
- **Lượt trả phí chỉ tạo sau khi `PAID`** (R-08): `POST /payments` gửi **`visit` nháp** (ngày, buổi, dịch vụ, ghi chú — không có `visitId`), lưu ở `payments.visitDraft`; IPN hợp lệ tạo `HomeVisit` (`paid = true`, `paymentId` unique) và ghi `payments.visitId`; `GET /payments/{id}` trả `visitId` sau khi `PAID`.
- **Hủy:** người thân hủy trước ≥ CFG-29 → lượt miễn phí được hoàn (giải phóng `quotaSlot`), lượt trả phí `refundDue`. **Hủy muộn** (R-04): thiếu cờ → `VISIT_CANCEL_TOO_LATE`; người thân xác nhận mất lượt và gọi lại với `acceptForfeit: true` → `CANCELLED` + `quotaForfeited` (lượt miễn phí vẫn tính đã dùng — giữ `quotaSlot`; lượt trả phí không hoàn tiền). Lượt trả phí hủy đủ sớm → Admin hoàn tiền **ngoài hệ thống** rồi `POST /admin/payments/{id}/refund-mark` → `REFUNDED_MANUAL` (D-38). Hết Premium → lượt chưa thực hiện tự `CANCELLED`, không tính lượt (QT-22).

### 4.9 Hẹn giờ bền vững (`jobs`)

| Job | Tạo khi | Làm gì (handler kiểm tra trạng thái trước — idempotent) |
|-----|---------|--------|
| `COUNTDOWN_EXPIRE` | SuKien vào `COUNTDOWN` | Vẫn `COUNTDOWN` → Free: `ALERTING` + ALARM; Premium: tạo ca (§4.3) |
| `ALARM_REPEAT` | SuKien Free vào `ALERTING`; ca Premium `ESCALATED` | Gửi lại ALARM tới người thân chưa xác nhận, tự lên lịch lần sau (CFG-02); dừng khi xác nhận |
| `CASE_ESCALATE` | Tạo CaSuCo `WAITING` | Ca vẫn `WAITING` sau CFG-18 → `ESCALATED`, chuông người thân, báo Admin |
| `CAMERA_CHECK` | Định kỳ 1 phút | Camera mất luồng ≥ CFG-06 → OFFLINE, NOTI người thân (FR-14) |
| `BAND_CHECK` | Định kỳ 1 phút | Vòng mất kết nối / không đeo quá CFG-15, pin < CFG-16 → NOTI + `band.status` (FR-43) |
| `AI_HEARTBEAT_CHECK` | Định kỳ 1 phút | `ai` im > 2 phút → camera coi là không được giám sát, NOTI người thân (NFR-13) |
| `PREMIUM_REMIND` | Kích hoạt / gia hạn Premium | Nhắc gia hạn theo mốc CFG-20 |
| `PREMIUM_EXPIRE` | Kích hoạt / gia hạn Premium | Về Free (§4.6): gỡ phân công, đánh dấu cần thu hồi vòng, hủy lượt chăm sóc chưa thực hiện, hủy báo cáo `DRAFT` |
| `PAYMENT_EXPIRE` | Tạo Payment | Vẫn `PENDING` sau CFG-31 + 2 phút → hỏi cổng; chưa trả → `EXPIRED` (R-09) |
| `WEEKLY_REPORT` | Định kỳ theo CFG-30 | Sinh báo cáo DRAFT (§4.7), tự lên lịch tuần sau |
| `REPORT_AUTOPUBLISH` | Sinh báo cáo DRAFT | Sau 72 giờ vẫn `DRAFT` → tự phát hành kèm "Chưa có nhận xét của chuyên viên" (R-16) |
| `VITALS_ROLLUP` | Định kỳ 1 giờ | `vitals_minute` → `vitals_hour` |
| `PAUSE_RESUME` | Tạm dừng giám sát camera (FR-15) | Bật lại giám sát khi hết thời gian tạm dừng |
| `PURGE` | Định kỳ hằng ngày | Xóa vĩnh viễn hồ sơ chờ xóa quá CFG-24, ảnh/clip quá CFG-07, nhật ký quá CFG-26 |

Cơ chế (giữ nguyên v0.x): collection `jobs {type, runAt, payload, status, lockedAt, attempts}`; `setInterval` trong `jobs/runner.js` quét
mỗi 2 s, nhận việc bằng `findOneAndUpdate({status:'PENDING', runAt:{$lte:now}}, {status:'RUNNING', lockedAt:now})`;
job RUNNING quá 60 s (backend chết giữa chừng) được nhận lại. Hủy job = cập nhật `CANCELLED`. Job tạo **trong cùng
transaction** với thay đổi trạng thái sinh ra nó (ví dụ CaSuCo + `CASE_ESCALATE`). Dữ liệu có hạn lưu theo thời gian
(`vitals_minute`, `pair_codes`, `invite_codes`) dùng **TTL index** thay vì job.

## 5. Tích hợp ngoài

| Hệ thống | Giao thức | Chiều | Xác thực | Ghi chú |
|----------|-----------|-------|----------|---------|
| Camera IP | RTSP (TCP) trong LAN | ai, mediamtx → camera | User/mật khẩu camera lưu **mã hóa**; backend giải mã, chỉ trả cho `ai` qua API nội bộ | Camera không mở cổng ra Internet |
| Firebase Cloud Messaging | HTTPS (FCM HTTP v1) | backend → Google → app | Service account JSON (ngoài repo) | **Payload không chứa dữ liệu sức khỏe** (chỉ mã sự kiện/ca, loại, `target`); ALARM `priority: high` |
| **VNPay** (sandbox) | HTTPS redirect (`vnp_Version` 2.1.0) + IPN `GET` | app → VNPay; VNPay → backend | `vnp_TmnCode` + `vnp_HashSecret`; chữ ký `vnp_SecureHash` = HMAC-SHA512 trên chuỗi tham số `vnp_*` sắp theo tên | IPN URL khai ở cổng merchant sandbox: `https://<máy>.ts.net/api/v1/payments/vnpay/ipn`; phản hồi JSON `{RspCode, Message}` (00 thành công · 01 không thấy đơn · 02 đã xử lý · 04 sai số tiền · 97 sai chữ ký) |
| **MoMo** (test) | HTTPS JSON API v2 `/v2/gateway/api/create` (`captureWallet`) + IPN `POST` | backend → MoMo (tạo đơn); MoMo → backend (IPN) | `partnerCode`, `accessKey`, `secretKey`; chữ ký HMAC-SHA256 trên chuỗi `key=value` sắp theo tên | `ipnUrl`, `redirectUrl` gửi theo từng đơn; backend trả HTTP 204 khi đã nhận IPN |
| Vòng tay ElderCare | BLE GATT (§5.3) | vòng → máy NCT | Ghép BLE + khớp `deviceCode` do Admin gán | Không có Wi-Fi/Internet trên vòng (D-27) |
| Trình gọi điện Android | Intent `ACTION_CALL` | máy NCT → SIM | Quyền `CALL_PHONE` | SOS không qua server |
| GPS, bản đồ | `geolocator`; link `geo:`/Google Maps | App | Quyền vị trí | Không nhúng API bản đồ trả phí |
| TTS tiếng Việt | Engine có sẵn của Android | Máy NCT | — | FR-08 kiểm tra có giọng tiếng Việt |
| Tailscale Funnel | HTTPS 443 (TLS do Tailscale cấp) | Internet → PC | — | `/` → backend:3000 (REST, Socket.IO, CMS tĩnh, IPN); `/hls/` → mediamtx:8888 |
| Đội hiện trường, 115 | Điện thoại | Nhân viên → đội | — | **Ngoài hệ thống** (D-32); trạng thái điều đội do nhân viên tự cập nhật |

### 5.1 API nội bộ cho `ai` và MediaMTX
Chỉ mạng Docker nội bộ, **không** đi qua Funnel; header `X-Service-Token`.
- `GET /internal/cameras` — camera đang giám sát (không tạm dừng/vô hiệu), RTSP URL đã giải mã, CFG-03/04; `ai` đọc lại mỗi 30 s.
- `POST /internal/camera-status` — trạng thái luồng từng camera (FR-14).
- `POST /internal/heartbeat` — `ai` còn sống, mỗi 30 s (NFR-13).
- `POST /internal/fall-events` — multipart: `cameraId`, thời điểm, độ tin cậy, ghi chú nhiều người, ảnh JPEG, clip MP4 10 s.
- `POST /internal/live-auth` — hook `authHTTPAddress` của MediaMTX; backend kiểm tra token xem còn hạn và **điều kiện còn đúng** (người thân: liên kết ACTIVE + NCT cho phép xem hoặc có sự kiện/ca mở; nhân viên: là người xử lý và ca của NCT vẫn mở — chuyên viên không có phiên xem, R-15).

### 5.2 Socket.IO gateway (module `notifications`)

Một engine Socket.IO, **đường dẫn kết nối `/api/v1/admin/ws`** (khớp api-spec §4), hai namespace (R-07):

| Namespace | Ai kết nối | Xác thực | Phòng (join có kiểm quyền) | Sự kiện |
|-----------|-----------|----------|------|---------|
| `/admin` | Web CMS | JWT CMS ở `handshake.auth.token` | `cms` · `admin` · `staff:onduty` (STAFF đang `onDuty`) · `user:{cmsUserId}` · `case:{id}` (CMS có quyền xem ca) · `elder:{id}` (NV/CV có quyền dữ liệu sức khỏe — §7.1) | `case.created`, `case.updated`, `vitals.tick`, `band.status`, `elder.status` |
| `/family` | App — Chế độ người thân (F16; E04/E05 không dùng socket — nhận push `STATUS` + `GET /elder/status`) | JWT người thân | `case:{id}` (liên kết ACTIVE với NCT của ca) | `case.updated` |

- Mất socket → client poll REST (`GET /cases/{id}` ở F16; refetch C02/C03/C04).
- Sự kiện socket chỉ là **tín hiệu làm mới**: mang id + metadata (và giá trị chỉ số chỉ trong phòng `elder:{id}` đã kiểm quyền). Client nhận xong làm mới truy vấn REST tương ứng; **nối lại → tải lại danh sách qua REST** nên không mất ca khi rớt mạng (ADR-12).
- 1 instance backend → adapter bộ nhớ mặc định, không Redis. Token hết hạn → client tự nối lại bằng token mới.

### 5.3 GATT vòng tay (hợp đồng §12 + R-02, R-03; UUID 128-bit ở LLD §2.5)

| Dịch vụ | Đặc tính | Thuộc tính | Dùng cho |
|---------|----------|-----------|----------|
| Heart Rate `0x180D` | Heart Rate Measurement `0x2A37` | notify (~1 s; cờ tiếp xúc da) | FR-41 |
| Pulse Oximeter `0x1822` | PLX Continuous Measurement `0x2A5F` | notify | FR-41 |
| Battery `0x180F` | Battery Level `0x2A19` | read, notify | FR-43 |
| ElderCare (UUID 128-bit — chốt ở LLD) | `deviceCode` | read | FR-40 (khớp mã Admin gán) |
| | `wornState` | notify | FR-43 |
| | `fallAlert` | notify | FR-42 (vòng tự phát hiện: > CFG-09 rồi nằm yên CFG-10) |
| | `activity` | notify (mỗi phút) | FR-62 — phút đó có vận động hay không (MPU6050) → `vitals_minute.active` (R-02) |
| | `config` | write | Máy NCT ghi CFG-09/CFG-10 xuống vòng mỗi lần kết nối (R-03) |

## 6. Hạ tầng & môi trường

```mermaid
flowchart LR
  NET((Internet)) -- "HTTPS 443" --> TS["Tailscale (Windows host)<br/>Funnel *.ts.net"]
  PAYGW["VNPay · MoMo<br/>(IPN)"] -- "HTTPS 443" --> TS
  subgraph HOST["PC Windows · RTX 5060 Ti 16GB · Docker Desktop (WSL2 + NVIDIA)"]
    TS -- ":3000 (REST · Socket.IO · CMS · IPN)" --> BEC["backend<br/>Express + CMS tĩnh"]
    TS -- "/hls → :8888" --> MTXC["mediamtx"]
    BEC --> MDB[("mongo:8.0<br/>--replSet rs0<br/>volume mongo-data")]
    BEC --> FV[("volume files")]
    AIC["ai (GPU)"] -- "http://backend:3000/internal" --> BEC
    MTXC -- "auth hook" --> BEC
  end
  CAMS["Camera IP (LAN)"] -- RTSP --> AIC
  CAMS -- RTSP --> MTXC
  BEC -- "HTTPS ra ngoài" --> OUT["FCM · MoMo create API"]
```

| Môi trường | Mô tả |
|------------|-------|
| **Dev** | Laptop: `docker compose up mongo` + `npm run start:dev` (backend), Vite dev server (CMS), Flutter trên máy thật (cần gia tốc kế + BLE thật). `ai` chạy video mẫu. Vòng tay (nRF52840) nạp qua USB-C, kiểm tra bằng nRF Connect. IPN thử bằng Funnel của máy dev hoặc công cụ giả IPN ký bằng secret test |
| **Demo (= Prod của đồ án)** | PC RTX 5060 Ti: `deploy/docker-compose.yml` 4 service, `restart: unless-stopped`, healthcheck 1 phút (NFR-13); `.env` chỉ trên PC (khóa **sandbox/test** VNPay, MoMo); `mongodump` hằng ngày giữ 7 bản (NFR-23); BitLocker |
| **Prod thật (định hướng, ngoài phạm vi)** | Tách `ai` ra máy GPU tại nhà, backend + Mongo lên cloud (nhiều instance → thêm Redis adapter cho Socket.IO); khóa VNPay/MoMo thật; OTP; vòng tay thương mại hóa (chứng nhận hợp quy) |

Cổng mở ra ngoài: **chỉ 443 qua Funnel**. Mongo, `/internal/*`, API điều khiển MediaMTX không lộ ra Internet. Endpoint
IPN công khai nhưng **chỉ tin chữ ký** (không cần đăng nhập).

## 7. Xuyên suốt (cross-cutting)

### 7.1 Xác thực & phân quyền

| Chủ thể | Cơ chế |
|---------|--------|
| Người thân | SĐT + mật khẩu (argon2id) → JWT access 15 phút + refresh xoay vòng 30 ngày (lưu băm, thu hồi được); khóa tạm CFG-22/23; quên mật khẩu → Admin đặt lại |
| Máy NCT | **Khóa thiết bị** 256 bit cấp khi gắn QR (§4.1), lưu băm ở `elder_devices`, header `X-Device-Key`; thu hồi khi gỡ máy (NFR-16). PIN Cài đặt kiểm tra trên máy + đồng bộ băm |
| Nhân sự CMS | Email + mật khẩu + **mã TOTP 6 số** (RFC 6238) cho **cả 3 vai trò** (R-06; TOTP secret mã hóa — NFR-17) → JWT CMS (secret/`aud` riêng, không dùng lẫn với JWT người thân) mang `role` `ADMIN` / `STAFF` / `SPECIALIST`; nhàn rỗi 30 phút → hết phiên; 1 tài khoản = 1 vai trò; `LOCKED` → từ chối; ADMIN cuối cùng không khóa/xóa được (`LAST_ADMIN`); STAFF còn ca đang xử lý không khóa được (`STAFF_HAS_OPEN_CASES`, R-17) |
| Dịch vụ `ai`, MediaMTX | Token dịch vụ tĩnh, chỉ trên mạng nội bộ |
| Cổng thanh toán (`GW`) | Không token; **chữ ký HMAC** + đối chiếu đơn/số tiền là cơ chế xác thực duy nhất |
| Phiên xem HLS | Token xem 5 phút: người thân (liên kết + NCT cho phép, hoặc có sự kiện/ca mở) hoặc **nhân viên xử lý ca đang mở** (`LIVE_VIEW_NO_OPEN_CASE`; chuyên viên không xem — R-15); MediaMTX hỏi `/internal/live-auth`; mỗi lần xem ghi `access_logs` |

**Phân quyền ở server (NFR-18)** — middleware Express gắn theo thứ tự trên từng route (`middlewares/`, chi tiết LLD §2.2):
1. Xác thực + vai trò — `requireUser` (FAMILY), `requireDevice` (ELDER_DEVICE), `requireCms` + `requireCmsRole(...)` (ADMIN, STAFF, SPECIALIST), `requireServiceToken` (SERVICE) (khớp mã quyền `PUB/FAM/FAMILY/ELD/STF/SPC/ADM/SVC/GW` của api-spec).
2. `requireElderAccess` (FAM) — route có `:elderId` của app: người thân phải có **LienKet ACTIVE** (mọi người thân ngang quyền — D-16).
3. `requirePremium` — route chức năng Premium: `Elder.plan = PREMIUM` → không thì `PREMIUM_REQUIRED` (403). Ngoại lệ: thao tác trên ca đã mở trước khi hết hạn.
4. `requireHealthAccess` (CMS-H, thay QT-PRIV cũ — ADR-18) — dữ liệu sức khỏe, chỉ số, ảnh/clip của NCT trên CMS chỉ mở cho STAFF/SPECIALIST khi NCT **Premium** (hoặc có ca mở) **và** người đó là **phụ trách** (`assignments.staffId` / `specialistId`) **hoặc** đang **xử lý / được nhờ tư vấn trong ca đang mở** của NCT. Camera trực tiếp chỉ cho người xử lý ca (R-15). ADMIN và NCT Free: controller trả **DTO metadata** (không giá trị chỉ số, không hồ sơ sức khỏe, không ảnh/clip). **Mọi lần xem** ghi `access_logs` (FR-89), người thân xem được qua `GET /elders/{id}/access-logs`.
- Cùng quy tắc áp cho việc **join phòng Socket.IO** `elder:{id}` / `case:{id}`.
- Danh sách NCT phụ trách: STAFF và SPECIALIST dùng `GET /admin/monitor/elders?mine=true` (CV mở từ tab "NCT phụ trách" trong C06 — R-19); STAFF đọc `GET /admin/field-teams` (chỉ đọc) để điều đội / xếp lịch.

### 7.2 Bảo vệ dữ liệu (NFR-17, NFR-20)
- **Mã hóa trường nhạy cảm** AES-256-GCM tầng ứng dụng (plugin Mongoose cho trường đánh dấu): mật khẩu camera, hồ sơ sức khỏe, thẻ y tế, ghi chú ca/tư vấn, nhận xét báo cáo tuần. Khóa chính từ biến môi trường, IV riêng mỗi bản ghi.
- **Tệp** ảnh/clip sự kiện mã hóa trước khi ghi volume; tải qua `GET /files/{fileId}` có kiểm tra quyền (người thân: liên kết; CMS: `requireHealthAccess`) + ghi `access_logs`. Không URL tĩnh công khai.
- **Chỉ số** `vitals_minute`/`vitals_hour` lưu dạng số (để truy vấn biểu đồ, báo cáo) — "mã hóa khi lưu" của NFR-17 đạt bằng **mã hóa ổ đĩa (BitLocker)** + phân quyền, không mã hóa tầng ứng dụng (RT-03). TTL CFG-17 (NFR-20).
- **Thanh toán:** hệ thống **không** chạm thông tin thẻ/ví (nhập trên trang cổng); chỉ lưu mã đơn, số tiền, mã giao dịch cổng, nguyên văn IPN. Secret cổng chỉ ở `.env`.
- Push không chứa dữ liệu sức khỏe; log không PII (pino redact: SĐT, tên, token, chữ ký).
- Trên máy NCT: `flutter_secure_storage` cho khóa thiết bị; hàng đợi offline SQLCipher. Dữ liệu BLE vòng tay không mang danh tính.

### 7.3 Log, giám sát, lỗi
- `pino` log JSON có `requestId`; giữ 30 ngày (NFR-24). IPN log: mã đơn, số tiền, mã kết quả, kết quả kiểm chữ ký (không log secret/chữ ký). `ai` log stdout, Docker gom.
- Envelope lỗi `{code, message, details?}` với mã nghiệp vụ của SRS + R-18 (`PREMIUM_REQUIRED`, `CASE_TAKEN`, `CASE_CLOSED`, `NOT_ON_DUTY`, `STAFF_HAS_OPEN_CASES`, `ELDER_HAS_OPEN_CASE`, `LIVE_VIEW_NO_OPEN_CASE`, `PAYMENT_*`, `BAND_*` (gồm `BAND_ALREADY_ASSIGNED`), `VISIT_*` (gồm `VISIT_SESSION_DUPLICATE`), `PAIR_CODE_EXPIRED`, `DEVICE_ALREADY_BOUND`, `LAST_RELATIVE`, `LAST_ADMIN`, `REPORT_ALREADY_PUBLISHED`…); chi tiết ở api-spec. Riêng IPN trả **định dạng của cổng**, không dùng envelope.
- Healthcheck: `GET /health` (backend + Mongo); `AI_HEARTBEAT_CHECK`; Socket.IO số kết nối hiển thị ở CMS (Admin).
- Chống spam: `express-rate-limit` theo NFR-19; IPN giới hạn theo IP riêng; lô chỉ số giới hạn theo thiết bị (nới khi `liveWatch`).

### 7.4 Cấu hình
- Tham số nghiệp vụ **CFG-01..31** trong `configs` (sửa qua CMS FR-87, có `config_history`), backend cache RAM, làm mới khi Admin lưu.
- Phân phối: `ai` nhận CFG-03/04 qua `GET /internal/cameras`; máy NCT nhận CFG-01, 05, 08..16 và số CFG-19 qua `GET /elder/me`, làm mới khi push `SYNC scope=CONFIG`; vòng tay nhận CFG-09/10 qua đặc tính GATT `config` mỗi lần kết nối (R-03; firmware giữ mặc định 2,5 g / 10 s khi chưa nhận).
- **Giá** gói 1/6/12 tháng ở `plans`, giá lượt chăm sóc thêm ở `catalog_items` — **không phải CFG**.
- Bí mật (JWT secret ×2, khóa AES, service account FCM, token dịch vụ, secret VNPay/MoMo) chỉ trong `.env` trên PC.

## 8. Quyết định kiến trúc (ADR ngắn)

**Giữ từ v0.x (cập nhật bối cảnh CR-02):**
- **ADR-01 — Modular monolith + dịch vụ AI riêng.** ~50 người dùng, 15 module gắn chặt quanh hồ sơ NCT và gói, 1 người làm, 1 PC; riêng phát hiện ngã camera cần Python + GPU. → 1 backend (Express từ v1.1 — ADR-19) + 1 tiến trình Python. → Triển khai 1 lệnh compose, transaction trong 1 CSDL; nhóm nghiệp vụ giữ ranh giới (chỉ gọi qua service).
- **ADR-02 — MongoDB replica set 1 node.** → `--replSet rs0` để có transaction (IPN → kích hoạt Premium, tạo ca + job, xóa hồ sơ); chống trùng bằng cập nhật có điều kiện + unique index thay khóa ngoại. → Tự kiểm tra toàn vẹn tham chiếu trong service.
- **ADR-03 — Hẹn giờ bằng collection `jobs`, không Redis/BullMQ.** → 14 loại job bền qua khởi động lại. → Chính xác ±2 s; 1 instance backend (nhiều instance thì khóa `findOneAndUpdate` vẫn đúng).
- **ADR-04 — Đếm ngược "Tôi ổn" ở server** cho mọi nguồn (camera, điện thoại, vòng tay, chỉ số) để máy NCT tắt/mất mạng vẫn báo động. Phần "luật nhịp tim chạy trên máy NCT" của ADR-04 cũ **được thay bởi ADR-15**.
- **ADR-05 — `ai` giao tiếp backend bằng REST nội bộ, không hàng đợi.** ≤ 4 camera, sự kiện hiếm. → `ai` không trạng thái; backend chết thì `ai` thử lại 3 lần rồi giữ sự kiện trong RAM tối đa 5 phút. → Mất sự kiện nếu cả hai cùng chết (chấp nhận cho demo).
- **ADR-06 — *(hết hiệu lực từ v1.0: phạm vi của ADR này bị bỏ theo D-19, xem đoạn "v1.0 so với v0.2")*.**
- **ADR-07 — Xem trực tiếp qua MediaMTX HLS + xác thực bằng hook.** Mở rộng v1.0: nhân viên xử lý ca xem **chỉ khi ca mở** (D-36; chuyên viên không xem — R-15), hook kiểm lại điều kiện mỗi lần. → Không đưa RTSP ra Internet. → HLS trễ ~3–6 s (chấp nhận, không dùng để phát hiện).
- **ADR-08 — Chạy toàn bộ trên 1 PC, ra Internet qua Tailscale Funnel.** Thêm vai trò mới: Funnel là đích **IPN** của VNPay/MoMo (tên miền `*.ts.net` cố định). → PC tắt = hệ thống dừng, IPN được cổng gửi lại (RT-05).
- **ADR-09 — Bỏ OTP ở bản demo** (T-07). → Không xác thực quyền sở hữu SĐT (RT-09).
- **ADR-10 — Push chỉ mang mã sự kiện/ca.** → Dữ liệu sức khỏe không qua Google; app gọi API có xác thực để lấy chi tiết.

**Mới ở v1.0 (CR-02):**
- **ADR-11 — Một app Android hai chế độ** (thay T-04 cũ "3 app + gói `core`, Dart pub workspaces"). Bối cảnh: D-20, NCT không tài khoản, người thân hay dùng chính máy NCT. → 1 APK `apps/mobile`; chế độ chọn lúc chạy theo phiên người thân; **dịch vụ nền Chế độ NCT tách khỏi giao diện** nên vẫn chạy khi người thân đăng nhập trên máy đó. → Một bản build, một bộ mã; APK lớn hơn và người thân phải đăng xuất để trả máy về Chế độ NCT; phải kiểm soát chặt Cài đặt có PIN.
- **ADR-12 — Socket.IO cho realtime CMS và tiến trình ca** (thay lựa chọn "TanStack Query tự làm mới ≤ 10 s / polling" của v0.x cho CMS). Bối cảnh: ca phải tới mọi nhân viên trực ngay (CFG-18 = 2 phút mới leo thang), bảng theo dõi realtime, người thân xem tiến trình. → Gateway Socket.IO trong backend, phòng theo vai trò/ca/NCT, join có kiểm quyền; sự kiện chỉ là tín hiệu, **REST là nguồn sự thật**. → Không thêm dịch vụ; 1 instance không cần Redis; scale ngang sau này cần Redis adapter. App vẫn dùng FCM cho push và polling cho chỉ số trực tiếp.
- **ADR-13 — Tích hợp VNPay và MoMo trực tiếp, không qua trung gian.** Bối cảnh: D-25, sandbox miễn phí, chỉ cần ký HMAC + 2 endpoint IPN. → Ký/kiểm bằng `node:crypto`; **chỉ IPN hợp lệ (đúng chữ ký, đúng số tiền) mới mở khóa**; xử lý IPN idempotent trong transaction; giá luôn lấy ở server. → Không phí trung gian, không SDK; phải tự viết 2 adapter nhỏ và kiểm thử chữ ký bằng vector mẫu; phụ thuộc Funnel để nhận IPN.
- **ADR-14 — Vòng tay ElderCare tự chế, gửi dữ liệu BLE qua điện thoại NCT** (thay thiết bị đeo chuẩn Heart Rate của hãng ở v0.x). Bối cảnh: D-24, D-26, D-27; cần thêm SpO2, phát hiện ngã, mã thiết bị để cấp/thu hồi. → **nRF52840 SuperMini** (R-01: BLE tiết kiệm pin, có mạch sạc LiPo) + MAX30102 + MPU6050, GATT chuẩn (`0x180D`, `0x1822`, `0x180F`) + dịch vụ riêng (`deviceCode`, `wornState`, `fallAlert`, `activity`, `config`); không Wi-Fi trên vòng, máy NCT là gateway. → Vòng rẻ, pin ước lượng vài ngày (NFR-09 ≥ 3 ngày, đo thật ở B4 — RT-13), không cần cấu hình mạng cho NCT; vòng chỉ hoạt động khi ở gần máy NCT.
- **ADR-15 — Ngưỡng chỉ số đánh giá trên máy NCT, ngưỡng là cấu hình chung** (thay nửa sau ADR-04 và bỏ ngưỡng riêng theo từng NCT của v0.2). Bối cảnh: D-27, D-37; điều kiện "liên tục CFG-11" cần dữ liệu từng giây, mạng chậm vẫn phải cảnh báo. → Máy NCT đánh giá CFG-11..13, hiện "Tôi ổn" ngay, gửi sự kiện; server chỉ chặn trùng CFG-14 và chạy đếm ngược. → Cảnh báo ≤ 5 s kể cả mạng chậm; mất mạng thì báo động tới người thân trễ tới khi có mạng.
- **ADR-16 — Phát hiện ngã điện thoại chạy trên máy NCT** (foreground service, gia tốc kế). Bối cảnh: D-23, FR-12; gửi dữ liệu gia tốc thô lên server tốn pin/mạng. → Luật đỉnh > CFG-09 + bất động CFG-10 chạy cục bộ, chỉ gửi sự kiện; gộp với camera/vòng ở server theo CFG-05. → Ít dữ liệu, chạy cả khi mạng yếu; độ nhạy phụ thuộc NCT mang máy theo người (giả định BRD) và phải hiệu chỉnh trên máy thật (RT-12).
- **ADR-17 — Ca sự cố là thực thể riêng; nhận ca nguyên tử; leo thang bằng job.** Bối cảnh: D-28, D-29; sự kiện Free và ca Premium có vòng đời khác nhau. → Sự kiện chuyển `HANDED_OVER` + `caseId`; nhận ca = 1 `findOneAndUpdate` có điều kiện trạng thái (người trước thắng, sau `CASE_TAKEN`); `CASE_ESCALATE` tạo cùng transaction với ca. → Không cần khóa/hàng đợi; trạng thái sự kiện và ca tách bạch cho thống kê.
- **ADR-18 — Quyền dữ liệu sức khỏe trên CMS theo phân công hoặc ca đang mở** (thay QT-PRIV v0.x "CMS chỉ thấy metadata"). Bối cảnh: §8 BRD — nhân viên/chuyên viên phải xem hồ sơ, chỉ số, camera để chịu trách nhiệm xử lý. → `requireHealthAccess` + DTO metadata cho Admin/NCT Free; cùng luật cho phòng Socket.IO; ghi `access_logs` mọi lần xem. → Quyền thay đổi theo thời gian (mở/đóng ca) nên mọi kiểm tra làm ở server mỗi request, không cache trong token.

**Mới ở v1.1 (2026-12-05):**
- **ADR-19 — Express 5 + JavaScript, chia theo lớp** (thay NestJS 11 + TypeScript chia theo module). Bối cảnh: đồ án của nhóm
  sinh viên, phải tự giải thích code trước hội đồng mà không có người hỗ trợ; NestJS dựa vào decorator và dependency injection
  (framework tự gọi ngầm) nên khó trả lời "cái này ai gọi". → Cấu trúc quen thuộc `routes/ middlewares/ controllers/
  services/ models/`, luồng request nhìn thấy trực tiếp; Guard → middleware; Swagger vẫn tự sinh (`swagger-autogen`).
  → Mất ranh giới module do framework ép: thay bằng quy tắc "model chỉ do service cùng nhóm dùng" (LLD §2), kiểm khi review;
  mất kiểu tĩnh (RT-18).

## 9. Điểm SA tự quyết & câu hỏi mở

**SA tự quyết (đã đối chiếu với chốt R-xx của hợp đồng CR-02 §14):**
1. Socket.IO hai namespace `/admin` (CMS) và `/family` (app, F16) trên cùng đường dẫn `/api/v1/admin/ws` — **Đã chốt R-07**.
2. Nhân viên nhận ca đã `ESCALATED` → **dừng luôn chuông lặp** người thân — **Đã chốt R-11**.
3. Hủy SOS Premium trong CFG-08: ca chưa ai nhận → tự đóng `FALSE_ALARM`; ca đã nhận → nhân viên tự đóng — **Đã chốt R-12**.
4. IPN **thành công** tới khi đơn đã `EXPIRED`: vẫn ghi `PAID` (`lateIpn`) và kích hoạt; `PAYMENT_EXPIRE` hỏi cổng trước — **Đã chốt R-09**.
5. Lượt chăm sóc trả phí: `POST /payments` gửi `visit` nháp, lượt tạo khi `PAID`, `GET /payments/{id}` trả `visitId` — **Đã chốt R-08** (bỏ phương án `visitId` cấp trước).
6. Hạn mức lượt miễn phí tính theo **tháng của ngày hẹn**; chống vượt bằng `quotaSlot` + unique index (SA, chờ chủ dự án xác nhận cùng CR-02).
7. Một máy = 1 FCM token, `push_tokens` ghi loại chủ (`ELDER_DEVICE`/`USER`); người thân đăng nhập trên máy NCT không đăng ký token `USER` — **Đã chốt R-23**.
8. Báo cáo tuần tự phát hành bằng job riêng `REPORT_AUTOPUBLISH` (72 giờ sau khi sinh) — theo **R-16**; thêm 1 job type (14 loại).

**Câu hỏi mở (đã đóng):**
- **Q-01 — Board vòng tay:** Đã chốt R-01 — nRF52840 SuperMini (có sạc LiPo, pin vài ngày).
- **Q-02 — "Vận động" trong báo cáo tuần:** Đã chốt R-02 — đặc tính `activity`, `vitals_minute.active`, "phút vận động trung bình/ngày".
- **Q-03 — CFG-09/CFG-10 trên vòng tay:** Đã chốt R-03 — đặc tính `config` (write) mỗi lần kết nối.
- **Q-04 — TOTP cho CMS:** Đã chốt R-06 — TOTP cho cả 3 vai trò.
- **Q-05 — Mã NFR:** Đã chốt R-25 — mọi mã NFR trỏ NFR-01..24 của SRS v1.0 (thanh toán NFR-10/11, hàng chờ ca NFR-02, hẹn giờ NFR-03).

Không còn câu hỏi mở ở mức HLD.

---

## ✅ Checklist trước GATE-2 (duyệt lại theo CR-02)
- [x] Mục 1 quyết định kiểu kiến trúc theo quy mô & độ phức tạp, khớp techstack T-01 (giữ nguyên).
- [x] Sơ đồ component, 15 module backend và collection sở hữu đúng hợp đồng CR-02 §9; app một APK hai chế độ.
- [x] Luồng chính: gắn máy QR, ngã 3 nguồn → Free/Premium, ca sự cố + leo thang, SOS, chỉ số vòng tay, thanh toán → IPN → kích hoạt/hết hạn, báo cáo tuần (+ tự phát hành 72 giờ), chăm sóc tại nhà, 14 loại job.
- [x] Tích hợp ngoài (VNPay, MoMo, FCM, camera, vòng tay GATT) + API nội bộ + Socket.IO gateway.
- [x] Hạ tầng demo, cổng mở ra ngoài, IPN qua Funnel.
- [x] Xuyên suốt: xác thực 3 vai trò CMS, `requireHealthAccess` theo §8, bảo vệ dữ liệu, log, cấu hình CFG-01..31.
- [x] ADR-01..10 (ADR-06 hết hiệu lực, ADR-04 thay một phần) + ADR-11..18 mới.
- [x] Áp R-01..R-25: vòng tay nRF52840 + GATT `activity`/`config`, TOTP 3 vai trò, namespace `/admin` + `/family`, visit nháp, tự phát hành báo cáo 72 giờ, mã lỗi R-18; mã NFR theo SRS v1.0.
- [x] Câu hỏi mở Q-01..Q-05 đã đóng bằng R-01, R-02, R-03, R-06, R-25.
