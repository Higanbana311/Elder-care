# SRS — ElderCare: Theo dõi sức khỏe người cao tuổi theo thời gian thực, cảnh báo & xử lý sự cố

| Phiên bản | v1.0 | Ngày | 2026-12-03 | Người viết | BA | Trạng thái | DONE — chờ duyệt CR-02 |
|-----------|------|------|------------|------------|----|-----------|------------------------|

Tài liệu gốc: [BRD v1.0](BRD.md). SRS đặc tả **cái gì** hệ thống phải làm, đến mức dev code và tester viết test
case được. Công nghệ cụ thể do SA chốt ở `techstack.md` / `HLD.md`.

> **v1.0 so với v0.4 (CR-02 — sau góp ý giáo viên hướng dẫn):** sản phẩm định vị lại thành **theo dõi sức khỏe NCT
> theo thời gian thực, cảnh báo và xử lý sự cố**, trọng tâm là **chịu trách nhiệm thay người nhà** ở gói Premium.
> **D-19** bỏ hẳn bác sĩ / App Bác sĩ, cơ sở y tế, đặt lịch khám, bệnh án, tài liệu y tế, nhắc thuốc, nhắc lịch khám,
> chỉ số nhập tay, cẩm nang BE-FAST, thiết bị đeo chuẩn Heart Rate của hãng. **D-20** một app Android duy nhất, hai chế
> độ (Chế độ NCT không đăng nhập / Chế độ người thân). **D-21** gắn máy NCT bằng **QR hiện trên máy NCT**. **D-22..D-25**
> hai gói **Free / Premium** theo từng NCT; Free = ngã qua điện thoại + camera + SOS, chuông lặp tới mọi người thân;
> Premium mua trong app qua **VNPay / MoMo** (1/6/12 tháng, chỉ mở khóa khi có IPN hợp lệ, cộng dồn hạn, nhắc 7 và
> 1 ngày). **D-24, D-26, D-27** vòng tay **ElderCare tự chế** (nhịp tim, SpO2, ngã) do công ty cấp, gửi BLE qua máy NCT.
> **D-28..D-30, D-33, D-36** trung tâm theo dõi: **ca sự cố** vào hàng chờ chung, nhân viên đang trực nhận ca, gọi NCT,
> xem hồ sơ/camera, nhờ chuyên viên, **điều đội hiện trường**, đóng ca; **leo thang** sau CFG-18; SOS Premium gọi
> **tổng đài trực**. **D-31** Web CMS **3 vai trò** Admin / Nhân viên theo dõi / Chuyên viên y tế. **D-32** đội hiện
> trường nằm ngoài hệ thống. **D-34** báo cáo sức khỏe tuần + nhận xét chuyên viên. **D-35, D-38** chăm sóc tại nhà
> (CFG-27 lượt miễn phí/tháng, mua thêm; hoàn tiền thủ công). **D-37** ngưỡng chỉ số là cấu hình chung.
> Phạm vi cũ của v0.1–v0.4 (3 app, bác sĩ, đặt lịch khám, nhắc thuốc…) **không còn hiệu lực**; toàn bộ FR, QT, CFG,
> NFR, mã màn hình **đánh số lại** theo hợp đồng phạm vi CR-02.

---

## 1. Giới thiệu

### 1.1 Mục đích
Đặc tả yêu cầu cho:
- **App ElderCare** (Android, một app) gồm **Chế độ NCT** (không đăng nhập, chạy trên máy đã gắn cho NCT: SOS, "Tôi
  ổn", phát hiện ngã bằng điện thoại, thu dữ liệu vòng tay) và **Chế độ người thân** (đăng nhập: quản lý hồ sơ, camera,
  báo động, gói Premium, sức khỏe, chăm sóc tại nhà).
- **Vòng tay ElderCare** (Premium) — chỉ đặc tả **giao tiếp BLE** và hành vi phát hiện (§7, FR-40..43); firmware chi tiết ở LLD.
- **Dịch vụ AI phát hiện ngã** — đọc luồng camera IP (RTSP), phát hiện ngã.
- **Backend** — API, đếm ngược, báo động, ca sự cố, leo thang, thanh toán, báo cáo tuần, các job hẹn giờ, realtime.
- **Web CMS** — 3 vai trò: **Admin**, **Nhân viên theo dõi**, **Chuyên viên y tế**.

### 1.2 Phạm vi
Toàn bộ BR-01..BR-39 của BRD v1.0. Ngoài phạm vi: BRD §3 — mọi chức năng của phạm vi cũ đã bỏ theo D-19 (xem đoạn
lịch sử phiên bản ở đầu tài liệu), chỉ số nhập tay; chẩn đoán đột quỵ/bệnh; tự gọi 115; SMS; iOS. "Nghi đột quỵ" chỉ
là cách gọi các sự cố cấp tính phát hiện được (ngã, chỉ số bất thường, SOS).

### 1.3 Thuật ngữ

| Thuật ngữ | Nghĩa |
|-----------|-------|
| NCT | Người cao tuổi — chủ hồ sơ; **không có tài khoản**, dùng app ở Chế độ NCT trên máy đã gắn |
| Người thân | Tài khoản app (SĐT + mật khẩu, tự đăng ký) đã **liên kết** ACTIVE với NCT; mọi người thân **ngang quyền** (QT-04) |
| Chế độ NCT | Chế độ của app khi **không đăng nhập**. Máy chưa gắn → màn E01 hiện mã QR; máy đã gắn → màn chính E04 (nút SOS) + **dịch vụ nền** (phát hiện ngã điện thoại, vòng tay, ngưỡng chỉ số) |
| Chế độ người thân | Chế độ của app sau khi người thân **đăng nhập** (nút "Đăng nhập người thân"); đăng xuất → về Chế độ NCT |
| Máy NCT | Điện thoại Android của NCT đã **gắn** vào hồ sơ NCT (FR-04); xác thực bằng **khóa thiết bị** (`X-Device-Key`) |
| Gói | **Free** hoặc **Premium**, gắn **theo từng hồ sơ NCT** (`Elder.plan`, `premiumUntil`) |
| Sự kiện | Một lần **NGÃ** (`FALL` — nguồn `CAMERA` / `PHONE` / `BAND`), **CHỈ SỐ** bất thường (`VITALS` — nhịp tim/SpO2) hoặc **SOS** (`SOS` — nguồn `BUTTON`) |
| "Tôi ổn" | Màn E05 trên máy NCT, đếm ngược CFG-01 giây để NCT tự hủy cảnh báo |
| Ca sự cố | (Premium) Bản ghi `IncidentCase` sinh từ sự kiện đã hết "Tôi ổn" hoặc SOS; trung tâm chịu trách nhiệm xử lý tới khi **đóng ca** với kết quả |
| Hàng chờ | Danh sách ca `WAITING` / `ESCALATED` chung cho **mọi nhân viên đang trực** (C03) |
| Nhận ca | Nhân viên đang trực bấm "Nhận ca"; **người nhận trước thắng** (QT-27) |
| Leo thang | Ca quá **CFG-18** phút chưa ai nhận → chuông lặp tới người thân như Free **và** báo Admin (FR-55) |
| Điều đội | Nhân viên gọi điện (ngoài hệ thống) cho **đội hiện trường** rồi ghi trạng thái lượt điều đội (`Dispatch`) trên CMS |
| Đội hiện trường | Đội/người xử lý tại nhà NCT (`RESPONSE` — xử lý sự cố; `CARE` — chăm sóc tại nhà); **không đăng nhập** hệ thống, Admin khai báo (FR-85) |
| Nhân viên theo dõi (NV) | Tài khoản CMS vai trò `STAFF`: ca trực, bảng theo dõi, nhận & xử lý ca, điều đội, xếp lịch chăm sóc |
| Đang trực | Cờ `onDuty` của NV (FR-50); chỉ NV đang trực nhận được ca |
| Chuyên viên y tế (CV) | Tài khoản CMS vai trò `SPECIALIST`: nhận xét báo cáo tuần, tư vấn khi được nhờ trong ca, quản lý hồ sơ sức khỏe cùng người thân |
| Phụ trách | Quan hệ Admin gán cho mỗi NCT Premium: **1 NV phụ trách + 1 CV phụ trách** (FR-82) |
| Admin | Tài khoản CMS vai trò `ADMIN`: nhân sự, người dùng, gói cước & giao dịch, kho vòng tay, đội hiện trường, phân công, danh mục, cấu hình, báo cáo, nhật ký |
| Vòng tay | **Vòng tay ElderCare** tự chế (**nRF52840 SuperMini** + MAX30102 + MPU6050 + pin LiPo — R-01) do công ty cấp kèm Premium; mỗi vòng có **mã thiết bị** (`deviceCode`) |
| Chỉ số | Nhịp tim (lần/phút) và SpO2 (%) đo bằng vòng tay |
| Tổng đài trực | Số điện thoại của trung tâm (CFG-19); máy NCT Premium gọi số này khi SOS |
| Liên hệ ưu tiên | Liên hệ SOS **số 1** (FR-06); máy NCT Free gọi số này khi SOS |
| ALARM | Thông báo **đổ chuông toàn màn hình như cuộc gọi đến**, vượt im lặng/Không làm phiền, lặp theo CFG-02 |
| PRIORITY | Thông báo **ưu tiên cao**: hiện nổi (heads-up) + âm báo **một lần**, không toàn màn hình, **không lặp** |
| NOTI | Push notification thông thường |
| Cảnh báo CMS | Sự kiện realtime (Socket.IO) trên CMS kèm âm thanh và thông báo trình duyệt |
| Lượt chăm sóc | Một lần đội `CARE` tới nhà NCT (`HomeVisit`); **miễn phí** trong hạn mức CFG-27/tháng hoặc **trả phí** |
| Báo cáo tuần | Báo cáo sức khỏe tự sinh mỗi tuần (FR-62), chuyên viên phụ trách nhận xét rồi phát hành (FR-63) |
| Đơn thanh toán | Bản ghi `Payment` tạo khi người thân bấm thanh toán; hiệu lực CFG-31 phút |
| IPN | Thông báo kết quả thanh toán **server-to-server** từ VNPay/MoMo tới backend — căn cứ duy nhất để ghi nhận thanh toán |
| CFG-xx | Tham số cấu hình do Admin chỉnh (§3.3) |
| QT-xx | Quy tắc nghiệp vụ dùng chung (§3.5) |

## 2. Mô tả tổng quan

### 2.1 Bối cảnh hệ thống

```mermaid
flowchart LR
    CAM["Camera IP (RTSP)"] --> AI["Dịch vụ AI phát hiện ngã"] -->|"REST nội bộ"| BE["Backend<br/>(API · jobs · Socket.IO)"]
    CAM --> MTX["Máy chủ xem trực tiếp<br/>(MediaMTX)"]
    BAND["Vòng tay ElderCare<br/>(nRF52840 SuperMini · MAX30102 · MPU6050)"] -- "BLE GATT" --> ELD["App ElderCare — Chế độ NCT<br/>(máy NCT, dịch vụ nền)"]
    ELD <-->|"HTTPS"| BE
    FAM["App ElderCare — Chế độ người thân"] <-->|"HTTPS + Socket.IO"| BE
    CMS["Web CMS<br/>Admin · Nhân viên theo dõi · Chuyên viên y tế"] <-->|"HTTPS + Socket.IO"| BE
    BE --> FCM["FCM (push)"] --> ELD & FAM
    FAM -- "chuyển hướng thanh toán" --> PAY["VNPay / MoMo (sandbox)"]
    PAY -- "IPN server-to-server" --> BE
    MTX --> FAM & CMS
    ELD -- "SOS: gọi điện bằng SIM" --> TEL["Liên hệ ưu tiên (Free)<br/>Tổng đài trực CFG-19 (Premium)"]
    CMS -. "gọi điện ngoài hệ thống" .-> TEAM["Đội hiện trường · 115"]
```

### 2.2 Ma trận chức năng × vai trò × gói

| Chức năng | Chế độ NCT | Người thân | NV theo dõi | CV y tế | Admin | Gói |
|-----------|:---:|:---:|:---:|:---:|:---:|:---:|
| Tài khoản | Không — gắn máy bằng QR (FR-04) | Tự đăng ký (FR-01) | Admin tạo (FR-80) | Admin tạo | Admin tạo; Admin đầu tiên tạo bằng CLI | — |
| Tạo hồ sơ NCT, gắn máy NCT | Hiện QR, NCT đồng ý | ✔ quét QR | — | — | Xem, gỡ máy | Cả hai |
| Mời / gỡ người thân, liên hệ SOS, xóa hồ sơ | — | ✔ ngang quyền (QT-04) | — | — | Hỗ trợ gỡ liên kết | Cả hai |
| Camera: thêm/sửa/xóa, tạm dừng | — | ✔ | Xem trạng thái (C02) | — | Xem, vô hiệu hóa | Cả hai |
| Phát hiện ngã điện thoại, "Tôi ổn", SOS | ✔ | Thử báo động trên máy NCT | — | — | — | Cả hai |
| SOS gọi điện tới | Free: liên hệ ưu tiên · Premium: tổng đài CFG-19 | — | — | — | — | Cả hai |
| Nhận ALARM chuông lặp | — | Free: luôn · Premium: chỉ khi leo thang | — | — | — | Cả hai |
| Xác nhận & đóng sự kiện | — | ✔ (Free) · xác nhận dừng chuông khi leo thang (Premium) | — | — | — | Cả hai |
| Nhận ca, xử lý, điều đội, đóng ca | — | Theo dõi tiến trình (FR-56) | ✔ (đang trực) | Tư vấn khi được nhờ (FR-54) | Xem hàng chờ, nhận cảnh báo leo thang | Premium |
| Xem camera trực tiếp | Thấy dòng "Đang có người xem camera" | ✔ khi bật cho phép hoặc có sự kiện/ca mở | Chỉ khi đang xử lý ca mở (QT-30) | ✘ | ✘ | Cả hai (CMS: Premium) |
| Vòng tay | Ghép trong Cài đặt có PIN (E07) | Xem trạng thái, chỉ số | Trạng thái; chỉ số theo QT-29 | Chỉ số theo QT-29 | Kho, gán, thu hồi — **không** xem chỉ số | Premium |
| Hồ sơ sức khỏe, thẻ y tế | — | Sửa / xem | Xem (QT-29) | Sửa / xem (QT-29) | ✘ chỉ metadata | Premium |
| Báo cáo sức khỏe tuần | — | Xem bản đã phát hành | Xem (QT-29) | Nhận xét, phát hành (phụ trách) | ✘ chỉ số lượng | Premium |
| Chăm sóc tại nhà | — | Đặt, hủy, mua lượt, xem kết quả | Xếp lịch, chọn người đi, ghi kết quả, tạo lượt khi sự cố | Tạo lượt khi báo cáo bất thường | Danh mục dịch vụ, đánh dấu đã hoàn tiền | Premium |
| Gói & thanh toán | — | Mua / gia hạn, lịch sử giao dịch | — | — | Giá gói, giao dịch, đánh dấu hoàn | — |
| Lịch sử & thống kê sự cố | — | ✔ | NCT Premium (QT-29) | NCT Premium (QT-29) | Metadata; báo cáo tổng hợp | Cả hai |
| Ca trực, bảng theo dõi realtime | — | — | ✔ | — | Xem | Premium |
| Nhân sự, phân công, kho vòng, đội hiện trường, danh mục, cấu hình, báo cáo, nhật ký | — | Xem "Ai đã xem hồ sơ" (FR-89) | — | — | ✔ | — |

> **QT-29 (quyền dữ liệu sức khỏe trên CMS — thay QT-PRIV cũ):** NV/CV chỉ xem dữ liệu sức khỏe (hồ sơ sức khỏe, thẻ
> y tế, giá trị chỉ số, báo cáo tuần, ảnh/clip sự kiện) của NCT **Premium** mà mình **phụ trách** (FR-82) **hoặc** đang
> **xử lý** (NV đã nhận) / **được nhờ tư vấn** (CV) trong **ca đang mở**. Admin chỉ thấy **metadata** (không giá trị chỉ
> số, không hồ sơ sức khỏe, không ảnh/clip). NCT **Free**: CMS chỉ thấy metadata. Mọi lần xem ghi nhật ký (FR-89).

### 2.3 Ràng buộc
- Chỉ **Android** (D-04), **một app** hai chế độ (D-20); phiên bản Android tối thiểu chốt ở techstack. Camera IP **RTSP**
  (D-01). Vòng tay: chỉ **Vòng tay ElderCare** (BLE GATT §7) — không hỗ trợ thiết bị đeo của hãng khác.
- Không SMS (D-05), không tự gọi 115 (D-02), server không gọi thoại. Cuộc gọi thật: SOS bằng SIM máy NCT; NV gọi NCT,
  người thân, đội hiện trường, 115 bằng điện thoại **ngoài hệ thống**.
- Thanh toán chỉ qua **VNPay** và **MoMo** (redirect + IPN), bản demo dùng **sandbox**; hệ thống **không** lưu thông tin
  thẻ/ví; khóa bí mật cổng chỉ nằm ở backend.
- Dữ liệu nhạy cảm theo Luật BVDLCN 2025, NĐ 13/2023. Lập trình an toàn: `ST.TIM.ITC.16` (web/backend),
  `TC.CNVTQĐ.CNTT.19` (Android).
- **Chế độ NCT:** không có ô nhập liệu cho NCT; tối đa 7 màn E01–E07 (FR-09); tiếng Việt, có giọng nói.
- Sản phẩm **không chẩn đoán** bệnh/đột quỵ và **không thay thế 115**; tuyên bố miễn trừ khi đăng ký và mua Premium.
- Đội hiện trường và 115 **nằm ngoài hệ thống** (D-32): không đăng nhập, không nhận push.

### 2.4 Giả định & phụ thuộc
*(Đối chiếu BRD v1.0 §6; lệch số thứ tự thì BRD thắng.)*
- **A-01:** Chưa có baseline thực tế; target đo bằng kịch bản demo (D-07).
- **A-02:** Nhà NCT có Wi-Fi, nguồn điện cho camera; PC chạy backend + AI cùng mạng LAN với camera (T-06).
- **A-03:** Mỗi NCT có ≥ 1 người thân dùng Android cài app.
- **A-04:** NCT có điện thoại Android có SIM, cảm biến gia tốc, Bluetooth LE, và **mang điện thoại theo người** (túi
  áo/quần, túi đeo) khi ở nhà lẫn khi ra ngoài — điều kiện để FR-12 phát hiện ngã và để vòng tay (Premium) luôn trong tầm
  BLE (~10 m) của máy NCT.
- **A-05:** Vòng tay là **thiết bị tự chế** của dự án (mẫu thử, **không** phải thiết bị y tế được chứng nhận): số đo chỉ
  để tham khảo, cảnh báo; không dùng chẩn đoán.
- **A-06:** Thanh toán chạy trên **môi trường sandbox** VNPay / MoMo, không phát sinh tiền thật; tài khoản merchant test
  do nhóm đăng ký; IPN URL công khai qua Tailscale Funnel (T-06).
- **A-07:** Nhân viên, chuyên viên, đội hiện trường, tổng đài trực trong demo do người đóng vai; mọi dữ liệu giả lập;
  không dùng hình ảnh NCT thật để huấn luyện mô hình.
- **A-08:** Thiết bị có Google Play Services (FCM); người dùng cấp đủ quyền thiết bị (FR-08 kiểm tra).

## 3. Yêu cầu chức năng (FR)

### 3.1 Danh mục FR

| ID | Tên | Kênh | Gói | Ưu tiên | Truy vết BRD |
|----|-----|------|-----|---------|--------------|
| **M1 — Ứng dụng, tài khoản & liên kết** ||||||
| FR-01 | Đăng ký tài khoản người thân | App (người thân) | Cả hai | Cao | BR-02 |
| FR-02 | Đăng nhập / đăng xuất người thân, chuyển chế độ | App | Cả hai | Cao | BR-01, BR-02 |
| FR-03 | Quên / đổi mật khẩu (quên → Admin đặt lại, không OTP) | App, CMS | Cả hai | Cao | BR-02, BR-31, BR-32 |
| FR-04 | Tạo hồ sơ NCT & gắn máy NCT bằng QR | App (2 chế độ) | Cả hai | Cao | BR-01, BR-03 |
| FR-05 | Mời & quản lý người thân (ngang quyền) | App | Cả hai | Cao | BR-04 |
| FR-06 | Danh sách liên hệ SOS | App | Cả hai | Cao | BR-04, BR-14 |
| FR-07 | Xóa tài khoản / hồ sơ & dữ liệu | App | Cả hai | Cao | BR-02, BR-03 (pháp lý) |
| FR-08 | Kiểm tra sẵn sàng & thử báo động | App | Cả hai | Cao | BR-05, BR-09 |
| FR-09 | Chế độ NCT: giao diện, Cài đặt có PIN | App (NCT) | Cả hai | Cao | BR-01, BR-05 |
| **M2 — Phát hiện sự cố** ||||||
| FR-10 | Quản lý camera | App | Cả hai | Cao | BR-06 |
| FR-11 | Phát hiện ngã bằng camera (AI) | Hệ thống | Cả hai | Cao | BR-06 |
| FR-12 | Phát hiện ngã bằng điện thoại NCT | App (NCT) | Cả hai | Cao | BR-07 |
| FR-13 | Cảnh báo "Tôi ổn" & đếm ngược | App (NCT) | Cả hai | Cao | BR-08 |
| FR-14 | Cảnh báo camera mất kết nối | App | Cả hai | Cao | BR-12 |
| FR-15 | Tạm dừng giám sát | App | Cả hai | Cao | BR-13 |
| FR-16 | Xem camera trực tiếp | App, CMS | Cả hai (CMS: Premium, khi ca mở) | TB | BR-13, BR-23 |
| **M3 — SOS** ||||||
| FR-20 | Kích hoạt SOS | App (NCT) | Cả hai | Cao | BR-14 |
| **M4 — Báo động & sự kiện** ||||||
| FR-21 | Phát báo động người thân & lặp chuông | App | Free; Premium khi leo thang | Cao | BR-09, BR-25 |
| FR-22 | Xác nhận & đóng sự kiện (Free) | App | Free | Cao | BR-10 |
| FR-23 | Lịch sử sự kiện | App, CMS | Cả hai | TB | BR-11 |
| FR-24 | Thống kê sự cố (biểu đồ) | App | Cả hai | TB | BR-11 |
| **M5 — Gói Premium & thanh toán** ||||||
| FR-30 | Xem & so sánh gói | App | — | Cao | BR-15 |
| FR-31 | Thanh toán qua VNPay / MoMo | App, Hệ thống | — | Cao | BR-16 |
| FR-32 | Kích hoạt, gia hạn & hết hạn Premium | Hệ thống | — | Cao | BR-15, BR-17 |
| FR-33 | Lịch sử giao dịch | App, CMS | — | TB | BR-16, BR-34 |
| **M6 — Vòng tay & chỉ số** ||||||
| FR-40 | Cấp & ghép vòng tay | CMS, App (NCT) | Premium | Cao | BR-18, BR-35 |
| FR-41 | Thu thập & xem nhịp tim, SpO2 | App, CMS | Premium | Cao | BR-19 |
| FR-42 | Phát hiện chỉ số bất thường & ngã từ vòng tay | App (NCT), Hệ thống | Premium | Cao | BR-20 |
| FR-43 | Cảnh báo vòng tay mất kết nối / không đeo / pin yếu | App, CMS | Premium | Cao | BR-21 |
| **M7 — Trung tâm theo dõi & xử lý sự cố** ||||||
| FR-50 | Ca trực & bảng theo dõi realtime | CMS (Nhân viên) | Premium | Cao | BR-22 |
| FR-51 | Hàng chờ & nhận ca sự cố | CMS (Nhân viên) | Premium | Cao | BR-22 |
| FR-52 | Xử lý ca sự cố (gọi, xem hồ sơ/camera, ghi tiến trình, đóng ca) | CMS (Nhân viên) | Premium | Cao | BR-23 |
| FR-53 | Điều đội hiện trường | CMS (Nhân viên) | Premium | Cao | BR-23, BR-36 |
| FR-54 | Hỗ trợ của chuyên viên y tế trong ca sự cố | CMS (Chuyên viên) | Premium | TB | BR-24 |
| FR-55 | Leo thang khi không ai nhận ca | Hệ thống | Premium | Cao | BR-25 |
| FR-56 | Người thân theo dõi tiến trình ca sự cố | App | Premium | Cao | BR-26 |
| **M8 — Sức khỏe** ||||||
| FR-60 | Hồ sơ sức khỏe | App, CMS (Chuyên viên) | Premium | Cao | BR-27 |
| FR-61 | Thẻ y tế khẩn cấp | App, CMS | Premium | Cao | BR-27 |
| FR-62 | Báo cáo sức khỏe tuần tự động | Hệ thống, App, CMS | Premium | TB | BR-28 |
| FR-63 | Nhận xét & phát hành báo cáo của chuyên viên | CMS (Chuyên viên) | Premium | TB | BR-28 |
| **M9 — Chăm sóc tại nhà** ||||||
| FR-70 | Đặt lịch chăm sóc tại nhà | App | Premium | TB | BR-29 |
| FR-71 | Xếp lịch & phân công người đi | CMS (Nhân viên) | Premium | TB | BR-29, BR-36 |
| FR-72 | Thực hiện, hoàn tất & hủy lượt chăm sóc | App, CMS | Premium | TB | BR-29 |
| FR-73 | Hạn mức lượt miễn phí & lượt trả phí | App, Hệ thống | Premium | TB | BR-30, BR-16 |
| **M10 — Web CMS quản trị** ||||||
| FR-80 | Đăng nhập CMS & quản lý tài khoản nhân sự (3 vai trò) | CMS (Admin) | — | Cao | BR-31 |
| FR-81 | Quản lý người dùng & hồ sơ NCT | CMS (Admin) | — | Cao | BR-32 |
| FR-82 | Phân công nhân viên & chuyên viên phụ trách | CMS (Admin) | Premium | Cao | BR-33 |
| FR-83 | Quản lý gói cước & giao dịch | CMS (Admin) | — | Cao | BR-34 |
| FR-84 | Kho vòng tay & giám sát thiết bị (camera, vòng) | CMS (Admin) | — | Cao | BR-35, BR-12 |
| FR-85 | Quản lý đội hiện trường | CMS (Admin) | — | Cao | BR-36 |
| FR-86 | Danh mục (dịch vụ chăm sóc, kết quả ca, khu vực) | CMS (Admin) | — | TB | BR-37 |
| FR-87 | Cấu hình tham số | CMS (Admin) | — | TB | BR-37 |
| FR-88 | Báo cáo thống kê | CMS (Admin) | — | TB | BR-38 |
| FR-89 | Nhật ký truy cập dữ liệu | CMS (Admin), App | — | Cao | BR-39, BR-13 |

Tổng: **54 FR** trong 10 module.

### 3.2 Quy ước chung

| Mã | Trường | Quy tắc | Thông báo lỗi |
|----|--------|---------|---------------|
| V-PHONE | Số điện thoại | 10 chữ số, regex `^0(3\|5\|7\|8\|9)[0-9]{8}$`; bỏ khoảng trắng; `+84` → `0` | "Số điện thoại không hợp lệ" |
| V-PASS | Mật khẩu | 8–32 ký tự, ít nhất 1 chữ và 1 số (CMS: tối thiểu 10 ký tự) | "Mật khẩu từ 8–32 ký tự, gồm cả chữ và số" |
| V-NAME | Họ tên | 2–100 ký tự; chữ cái tiếng Việt, khoảng trắng; trim | "Họ tên từ 2–100 ký tự, không chứa số hoặc ký tự đặc biệt" |
| V-IMG | Ảnh | JPG/PNG ≤ 5 MB | "Ảnh phải là JPG/PNG và không quá 5 MB" |
| V-PIN | PIN Cài đặt Chế độ NCT | 4 chữ số | "PIN gồm 4 chữ số" |
| V-EMAIL | Email đăng nhập CMS | Định dạng email chuẩn, ≤ 100 ký tự, không phân biệt hoa thường | "Email không hợp lệ" |
| V-MONEY | Số tiền (VND) | Số nguyên 1.000–100.000.000 | "Số tiền từ 1.000 đến 100.000.000 đ" |

- SĐT người khác hiển thị dạng `09x****123`, trừ nơi cần gọi: liên hệ SOS, SĐT NCT, SĐT người thân trên màn xử lý ca
  (C04), SĐT đội hiện trường (CMS), số tổng đài.
- **Chế độ NCT:** chữ ≥ 24sp, nút chính ≥ 96dp, tương phản ≥ 7:1, mọi thông báo **đọc bằng giọng nói tiếng Việt**.
- Thời gian hiển thị giờ Việt Nam (UTC+7), định dạng `dd/MM/yyyy HH:mm`; tiền hiển thị `100.000 đ`.
- Trường văn bản tự do: trim; chuỗi chỉ có khoảng trắng coi là rỗng.

### 3.3 Tham số cấu hình (CFG)

| Mã | Ý nghĩa | Mặc định | Miền |
|----|---------|----------|------|
| CFG-01 | Đếm ngược "Tôi ổn" | 30 giây | 10–120 giây |
| CFG-02 | Chu kỳ lặp chuông báo động | 5 phút | 1–30 phút |
| CFG-03 | Ngưỡng tin cậy ngã (camera AI) | 0,70 | 0,50–0,95 |
| CFG-04 | Thời gian nằm trên sàn để xác nhận ngã (camera) | 5 giây | 0–30 giây |
| CFG-05 | Cửa sổ gộp sự kiện ngã (mọi nguồn) | 2 phút | 1–10 phút |
| CFG-06 | Mất luồng để báo camera offline | 5 phút | 1–60 phút |
| CFG-07 | Thời gian lưu ảnh/clip sự kiện | 30 ngày | 7–90 ngày |
| CFG-08 | Thời gian NCT được hủy SOS | 30 giây | 10–60 giây |
| CFG-09 | Ngưỡng va đập ngã trên điện thoại / vòng tay | 2,5 g | 1,5–4 g |
| CFG-10 | Thời gian nằm yên sau va đập để xác nhận ngã (điện thoại / vòng) | 10 giây | 5–30 giây |
| CFG-11 | Thời gian chỉ số ngoài ngưỡng liên tục | 2 phút | 1–10 phút |
| CFG-12 | Ngưỡng nhịp tim | < 45 hoặc > 130 lần/phút | min 30–60, max 100–200 |
| CFG-13 | Ngưỡng SpO2 thấp | < 90 % | 85–94 % |
| CFG-14 | Chờ trước khi tạo lại sự kiện chỉ số cho cùng NCT | 10 phút | 5–60 phút |
| CFG-15 | Vòng tay mất kết nối / không đeo quá X thì báo | 10 phút | 5–60 phút |
| CFG-16 | Ngưỡng pin yếu vòng tay | 20 % | 10–40 % |
| CFG-17 | Lưu chỉ số theo phút | 90 ngày | 30–365 ngày |
| CFG-18 | Thời gian chờ nhân viên nhận ca trước khi leo thang | 2 phút | 1–10 phút |
| CFG-19 | Số tổng đài trực (SOS Premium) | (chuỗi SĐT) | V-PHONE hoặc số 1900/1800 |
| CFG-20 | Mốc nhắc gia hạn Premium | 7 ngày; 1 ngày | 1–30 ngày, ≤ 3 mốc |
| CFG-21 | Hiệu lực mã mời / QR gắn máy | 10 phút | 5–60 phút |
| CFG-22 | Số lần đăng nhập sai trước khi khóa tạm | 5 | 3–10 |
| CFG-23 | Thời gian khóa tạm | 15 phút | 5–60 phút |
| CFG-24 | Chờ trước khi xóa vĩnh viễn | 30 ngày | 7–30 ngày |
| CFG-25 | Ca sự cố mở quá X phút chưa đóng → tô đỏ CMS | 15 phút | 5–60 phút |
| CFG-26 | Lưu nhật ký truy cập | 12 tháng | 6–60 tháng |
| CFG-27 | Lượt chăm sóc tại nhà miễn phí / tháng / NCT | 2 | 0–10 |
| CFG-28 | Đặt lịch chăm sóc trước tối thiểu | 24 giờ | 2–72 giờ |
| CFG-29 | Người thân hủy lịch chăm sóc trước tối thiểu (hoàn lượt miễn phí) | 12 giờ | 0–48 giờ |
| CFG-30 | Thời điểm sinh báo cáo tuần | Thứ Hai 07:00 | ngày trong tuần + giờ |
| CFG-31 | Hiệu lực đơn thanh toán | 15 phút | 5–60 phút |

Giá gói 1/6/12 tháng và giá một lượt chăm sóc thêm **không phải CFG**: lưu ở gói cước (FR-83) và danh mục dịch vụ
chăm sóc (FR-86).

### 3.4 Loại thông báo

| Loại | Kênh | Hành vi | Dùng cho |
|------|------|---------|----------|
| ALARM | FCM ưu tiên cao → màn toàn phần | Chuông + rung tới khi mở hoặc 60 giây; vượt im lặng/Không làm phiền (QT-14); lặp mỗi CFG-02 | Báo động Free (FR-21), leo thang Premium (FR-55); "Tôi ổn" trên máy NCT (FR-13) |
| PRIORITY | FCM ưu tiên cao, kênh thông báo riêng | Heads-up + âm báo **1 lần**; không toàn màn hình, không lặp; chạm → **mở thẳng F16** (không qua F15 — R-20) | Premium: ca sự cố được tạo, đổi trạng thái ca, đội đang đến (FR-13, FR-20, FR-56) |
| NOTI | FCM thường | Thông báo trong khay | Camera/vòng mất kết nối, gói sắp hết hạn, báo cáo tuần, lịch chăm sóc… |
| Cảnh báo CMS | Socket.IO (đường dẫn kết nối `/admin/ws`), namespace **`/admin`** cho CMS; app dùng namespace **`/family`** cho màn F16 (R-07) | Cập nhật bảng ≤ 5 giây + âm thanh + thông báo trình duyệt | Ca mới, leo thang, nhờ tư vấn, chỉ số, trạng thái vòng/máy NCT |

F15 (báo động toàn màn hình) **chỉ** dùng cho ALARM: sự kiện Free và ca Premium **đã leo thang** (R-20).

### 3.5 Quy tắc nghiệp vụ dùng chung (QT)

| Mã | Quy tắc | FR |
|----|---------|----|
| QT-01 | 1 SĐT = 1 tài khoản người thân. Tài khoản CMS định danh bằng email, tách biệt tài khoản người thân | FR-01, FR-80 |
| QT-02 | Mật khẩu băm một chiều có salt, không trả về client; mật khẩu tạm hiển thị **một lần** và bắt buộc đổi ở lần đăng nhập kế tiếp | FR-01, FR-03, FR-80 |
| QT-03 | Phiên người thân hết hạn sau **30 ngày** không hoạt động, tối đa **3 thiết bị**/tài khoản (thiết bị thứ 4 đăng xuất thiết bị cũ nhất). Trên **máy NCT đã gắn**, phiên người thân tự đăng xuất sau **10 phút** không thao tác hoặc khi đóng app. Phiên CMS hết hạn sau **30 phút** không thao tác, trừ NV **đang trực** (giữ phiên suốt ca trực, tối đa 12 giờ) | FR-02, FR-80 |
| QT-04 | Mọi người thân ACTIVE của một NCT **ngang quyền** (D-16): mời/gỡ người thân khác, tự rời, sửa hồ sơ, liên hệ SOS, camera, bật xem trực tiếp, mua/gia hạn Premium, đặt/hủy lịch chăm sóc, xóa hồ sơ NCT | M1, FR-16, FR-31, FR-70 |
| QT-05 | Người thân **duy nhất còn lại** của một hồ sơ NCT không tự rời, không bị gỡ, không xóa tài khoản được (`LAST_RELATIVE`) — chỉ có thể xóa hồ sơ NCT | FR-05, FR-07, FR-81 |
| QT-06 | Một hồ sơ NCT gắn **tối đa 1 máy NCT**; một máy NCT gắn **1 hồ sơ**. Gắn máy mới thay máy cũ phải xác nhận; máy cũ bị thu hồi khóa thiết bị | FR-04 |
| QT-07 | Dịch vụ nền Chế độ NCT chạy **độc lập** với giao diện: vẫn chạy khi người thân đăng nhập trên máy NCT (D-20). Màn E05 ("Tôi ổn" / SOS) luôn **chiếm ưu tiên hiển thị** trên mọi màn khác của app | FR-02, FR-09, FR-12, FR-13 |
| QT-08 | **Gộp ngã:** trong CFG-05 phút kể từ lúc tạo một sự kiện `FALL` **đang mở** (chưa `CANCELLED_BY_ELDER` / `RESOLVED`, ca chưa `CLOSED`) của cùng NCT, mọi phát hiện ngã mới — **bất kỳ nguồn** CAMERA / PHONE / BAND — được đính vào sự kiện đó (thêm nguồn vào danh sách, thêm ảnh), **không** tạo sự kiện mới, **không** đặt lại đếm ngược | FR-11, FR-12, FR-42 |
| QT-09 | Không lưu video liên tục; chỉ bộ đệm vòng ≤ 10 giây trong RAM; ảnh/clip sự kiện tự xóa sau CFG-07 | FR-11 |
| QT-10 | **An toàn mặc định:** đếm ngược "Tôi ổn" chạy ở **server**; máy NCT mất mạng/tắt máy thì hết giờ vẫn báo động (Free) / tạo ca (Premium) | FR-13 |
| QT-11 | **Phân nhánh theo gói** tại thời điểm sự kiện rời `COUNTDOWN` (hoặc lúc tạo SOS): NCT **Free** → `ALERTING`, ALARM lặp tới mọi người thân; NCT **Premium** → sự kiện `HANDED_OVER`, tạo/gắn **ca sự cố** vào hàng chờ + PRIORITY tới người thân (không chuông lặp) | FR-13, FR-20, FR-42 |
| QT-12 | Mỗi NCT có **tối đa 1 ca sự cố chưa `CLOSED`** (R-13). Sự kiện mới đã qua "Tôi ổn" (hoặc SOS) của NCT đang có ca mở được **gắn vào ca đó** (thêm dòng tiến trình, PRIORITY tới người thân, cảnh báo CMS) thay vì tạo ca mới | FR-13, FR-20, FR-51 |
| QT-13 | Người nhận ALARM = **mọi người thân ACTIVE** của NCT, trên mọi thiết bị đang đăng nhập (trừ máy NCT). Liên hệ SOS ngoài app chỉ nhận cuộc gọi SOS, không nhận báo động. Người bị gỡ liên kết / bị khóa trong lúc báo động bị loại khỏi lần lặp kế tiếp | FR-21, FR-55 |
| QT-14 | ALARM phát âm thanh kể cả khi im lặng/Không làm phiền (nếu đã cấp quyền — FR-08); lặp mỗi **CFG-02 phút**, **không giới hạn** số lần, tới khi có người xác nhận | FR-21, FR-55 |
| QT-15 | Xác nhận báo động: người có yêu cầu **tới server trước** là người xác nhận; chuông dừng với mọi người nhận; người sau nhận `EVENT_ALREADY_ACK` | FR-22, FR-55 |
| QT-16 | SOS gọi điện bằng SIM máy NCT, không qua server: **Free** → liên hệ SOS số 1 (liên hệ ưu tiên); **Premium** → **tổng đài trực CFG-19**. Danh sách số gọi được đồng bộ sẵn xuống máy NCT để gọi được khi mất mạng dữ liệu | FR-06, FR-20 |
| QT-17 | Gói gắn **theo hồ sơ NCT**. Gọi chức năng Premium cho NCT Free → `PREMIUM_REQUIRED` (403); app hiện khóa 🔒 và dẫn tới F19. Dữ liệu Premium **giữ nguyên** khi về Free và hiện lại khi gia hạn | M5–M9 |
| QT-18 | Chỉ ghi nhận thanh toán / mở khóa khi nhận **IPN hợp lệ**: đúng chữ ký, đơn tồn tại, **số tiền khớp** đơn, cổng báo **thành công**. Trang return (trình duyệt quay về) **chỉ hiển thị**, không bao giờ đổi trạng thái đơn | FR-31 |
| QT-19 | **IPN idempotent:** mỗi đơn chỉ chuyển trạng thái **một lần** (khóa theo mã đơn, cập nhật có điều kiện `status = PENDING`); IPN lặp → `PAYMENT_ALREADY_PROCESSED`, trả "đã xử lý" cho cổng, **không** tác dụng phụ (không cộng hạn lần 2, không tạo lượt chăm sóc lần 2) | FR-31, FR-32, FR-73 |
| QT-20 | Số tiền đơn = **giá tại lúc tạo đơn** (chụp giá); Admin đổi giá không ảnh hưởng đơn đã tạo. Mỗi NCT có tối đa **1 đơn `PENDING` cho mỗi mục đích**; tạo đơn mới cùng mục đích → đơn `PENDING` cũ chuyển `EXPIRED` | FR-31, FR-83 |
| QT-21 | **Cộng dồn hạn:** `premiumUntil` mới = max(thời điểm ghi nhận thanh toán, `premiumUntil` hiện tại) + số tháng của gói (cộng theo tháng dương lịch; ngày không tồn tại → ngày cuối tháng) | FR-32 |
| QT-22 | **Hết hạn Premium → về Free ngay:** dừng nhận dữ liệu vòng tay; khóa mục Premium (giữ dữ liệu); gỡ phân công NV/CV; đưa vòng tay vào danh sách "cần thu hồi"; hủy lượt chăm sóc chưa thực hiện; ca sự cố đang mở **vẫn xử lý tới khi đóng**; sự kiện mới đi luồng Free | FR-32 |
| QT-23 | Ngưỡng chỉ số là **cấu hình chung** CFG-12 / CFG-13 cho mọi NCT (D-37), không chỉnh theo từng NCT; đánh giá **trên máy NCT** để vẫn cảnh báo khi mạng chậm (D-27) | FR-42 |
| QT-24 | **Chỉ số bất thường** khi, trong cửa sổ trượt **CFG-11 phút** gần nhất: (1) có mẫu hợp lệ (đang đeo) phủ **≥ 80 %** thời gian cửa sổ, không khoảng trống > 15 giây; **và** (2) **≥ 90 %** mẫu nhịp tim hợp lệ cùng **< min** hoặc cùng **> max** CFG-12, **hoặc ≥ 90 %** mẫu SpO2 hợp lệ **< CFG-13** | FR-42 |
| QT-25 | Không tạo sự kiện `VITALS` mới cho NCT khi đang có sự kiện `VITALS` mở hoặc chưa qua **CFG-14 phút** kể từ lúc tạo sự kiện `VITALS` trước | FR-42 |
| QT-26 | Mỗi NCT Premium có **tối đa 1 vòng** ở trạng thái `ASSIGNED`/`PAIRED`; mỗi vòng gán **1 NCT**. Máy NCT chỉ ghép vòng có `deviceCode` **khớp** mã Admin đã gán | FR-40 |
| QT-27 | **Nhận ca:** chỉ NV (`STAFF`) **đang trực**; ca phải ở `WAITING` hoặc `ESCALATED`; cập nhật nguyên tử — **người nhận trước thắng**, người sau nhận `CASE_TAKEN` | FR-51 |
| QT-28 | **Leo thang:** ca còn `WAITING` sau **CFG-18 phút** kể từ lúc tạo → `ESCALATED`; mỗi ca leo thang **tối đa 1 lần**; ca đã nhận trước mốc thì không leo thang | FR-55 |
| QT-29 | Quyền xem dữ liệu sức khỏe trên CMS — xem §2.2 | FR-16, FR-23, FR-41, FR-52, FR-54, FR-60..63 |
| QT-30 | NV chỉ xem **camera trực tiếp** của NCT khi **đang xử lý** (đã nhận) **ca mở** của NCT đó (D-36); phiên xem kết thúc khi ca `CLOSED`; mỗi lần xem ghi nhật ký. **CV và Admin không xem camera trực tiếp** (R-15). Người thân đồng ý điều này khi mua Premium (FR-31) | FR-16, FR-52 |
| QT-31 | Mỗi NCT Premium có **đúng 1 NV phụ trách + 1 CV phụ trách** (D-33). Phụ trách chỉ để đánh dấu "của tôi", quyền dữ liệu (QT-29) và báo cáo tuần — **không** giới hạn ai được nhận ca. Hết hạn Premium → gỡ phân công | FR-82 |
| QT-32 | **Hạn mức lượt chăm sóc:** mỗi NCT có **CFG-27 lượt miễn phí / tháng dương lịch**, tính theo **tháng của ngày hẹn**. Lượt tính vào hạn mức = lượt `origin FAMILY`, `paid = false`, trạng thái ≠ `CANCELLED` **hoặc** `CANCELLED` có cờ tính lượt (`quotaForfeited` — hủy muộn R-04, hoặc trung tâm hủy do người thân/NCT). Lượt `origin CENTER` và lượt trả phí **không** tính. Còn lại = max(0, CFG-27 − đã dùng) | FR-70, FR-72, FR-73 |
| QT-33 | Lượt **trả phí** chỉ được tạo (`REQUESTED`, `paid = true`) **sau khi** đơn `EXTRA_VISIT` `PAID`. Hủy lượt trả phí (đúng hạn hoặc do trung tâm) → Admin **hoàn tiền ngoài hệ thống** và đánh dấu `REFUNDED_MANUAL` (D-38) | FR-72, FR-73, FR-83 |
| QT-34 | Báo cáo tuần chỉ **CV phụ trách** của NCT được nhận xét và phát hành; bản `PUBLISHED` **không sửa** (`REPORT_ALREADY_PUBLISHED`); người thân chỉ thấy bản `PUBLISHED`. Bản `DRAFT` quá **72 giờ** chưa phát hành → **tự phát hành** kèm ghi chú "Chưa có nhận xét của chuyên viên"; NCT hết Premium → bản `DRAFT` bị **hủy** (R-16) | FR-62, FR-63 |
| QT-35 | Nhật ký truy cập ghi **tự động**, không ai sửa/xóa được; lưu CFG-26 tháng; ẩn danh hóa khi xóa tài khoản | FR-89 |
| QT-36 | 1 tài khoản CMS = **1 vai trò**, không đổi vai trò (cần vai trò khác → tạo tài khoản mới). Luôn còn ≥ 1 Admin `ACTIVE` (`LAST_ADMIN`); không tự khóa chính mình. v1.0 **không có chuyển ca** giữa NV: NV còn ca đang xử lý thì không tự tắt "Đang trực" và không bị khóa (`STAFF_HAS_OPEN_CASES` — R-17) | FR-50, FR-80 |

### 3.6 Mã lỗi nghiệp vụ

Envelope lỗi, HTTP status chi tiết ở api-spec. Thông báo hiển thị = câu trong ngoặc kép ở FR tương ứng.

| Nhóm | Mã (HTTP) |
|------|-----------|
| Chung | `VALIDATION_ERROR` (400) · `UNAUTHENTICATED` (401) · `PASSWORD_CHANGE_REQUIRED` (403) · `FORBIDDEN` (403) · `NOT_FOUND` (404) · `RATE_LIMITED` (429) · `INTERNAL_ERROR` (500) |
| Tài khoản | `AUTH_PHONE_EXISTS` (409) · `AUTH_INVALID` (401) · `AUTH_TEMP_LOCKED` (423) · `AUTH_LOCKED` (403) · `AUTH_PENDING_DELETE` (409) · `AUTH_TOTP_INVALID` (401) · `AUTH_WRONG_PASSWORD` (400) |
| NCT & liên kết | `PAIR_CODE_EXPIRED` · `DEVICE_ALREADY_BOUND` (409) · `DEVICE_REVOKED` (401) · `ELDER_NOT_ACTIVE` (409) · `ELDER_HAS_OPEN_CASE` (409) · `LINK_CODE_INVALID` (400) · `LINK_EXISTS` (409) · `LINK_LIMIT_ELDER` (409) · `LINK_LIMIT_RELATIVE` (409) · `LAST_RELATIVE` (409) · `SOS_CONTACT_INVALID` (400) |
| Camera | `CAM_CONNECT_FAIL` (400) · `CAM_LIMIT` (409) · `CAM_DUPLICATE` (409) · `LIVE_NOT_ALLOWED` (403) · `LIVE_VIEW_NO_OPEN_CASE` (403) · `FILE_EXPIRED` (410) |
| Sự kiện | `EVENT_ALREADY_ACK` (409) · `EVENT_CLOSED` (409) · `SOS_CANCEL_EXPIRED` (409) |
| Gói & thanh toán | `PREMIUM_REQUIRED` (403) · `PAYMENT_INVALID_SIGNATURE` · `PAYMENT_AMOUNT_MISMATCH` · `PAYMENT_EXPIRED` (409) · `PAYMENT_ALREADY_PROCESSED` (idempotent, trả 200 cho cổng) |
| Vòng tay | `BAND_NOT_ASSIGNED` · `BAND_CODE_MISMATCH` · `BAND_NOT_IN_STOCK` (409) · `BAND_ALREADY_ASSIGNED` (409) |
| Ca sự cố | `CASE_TAKEN` (409) · `CASE_CLOSED` (409) · `NOT_ON_DUTY` (409) · `STAFF_HAS_OPEN_CASES` (409) |
| Chăm sóc tại nhà | `VISIT_QUOTA_EXCEEDED` (409, kèm giá lượt thêm) · `VISIT_LEAD_TIME` · `VISIT_CANCEL_TOO_LATE` (409, gửi lại với `acceptForfeit: true` để vẫn hủy) · `VISIT_SESSION_DUPLICATE` (409) |
| CMS | `LAST_ADMIN` (409) · `CONFIG_OUT_OF_RANGE` (400) · `CATALOG_EXISTS` (409) · `REPORT_ALREADY_PUBLISHED` (409) |

Mã lỗi của phạm vi cũ (D-19) và `AUTH_WRONG_APP`, `PAIR_CODE_INVALID` **không còn dùng**. Bốn mã `ELDER_HAS_OPEN_CASE`,
`STAFF_HAS_OPEN_CASES`, `BAND_ALREADY_ASSIGNED`, `VISIT_SESSION_DUPLICATE` bổ sung theo R-18.

---

## 4. Đặc tả chi tiết FR

Mỗi FR ghi: **tác nhân / tiền điều kiện / hậu điều kiện**, màn hình (mã FSD), luồng chính, ngoại lệ (đánh số theo bước),
validate, quy tắc, tiêu chí chấp nhận (**AC**, Given–When–Then). Cột "Dữ liệu" ghi collection (C = tạo, R = đọc, U = sửa).

### M1 — Ứng dụng, tài khoản & liên kết

#### FR-01 — Đăng ký tài khoản người thân
- **Tác nhân / Tiền / Hậu:** Khách trên app (Chế độ NCT → "Đăng nhập người thân" → "Đăng ký") / có mạng / *Thành công:*
  `users` ACTIVE, có bản ghi đồng ý, tự đăng nhập; *Thất bại:* không tạo dữ liệu. **Màn hình:** F01 → F02.
- **Luồng chính:**

  | # | Người dùng | Hệ thống | Dữ liệu |
  |---|-----------|----------|---------|
  | 1 | Ở F01 chọn "Đăng ký" | Hiển thị F02 | — |
  | 2 | Nhập họ tên, SĐT, mật khẩu, nhập lại mật khẩu | Validate từng trường khi rời ô | — |
  | 3 | Tick **Điều khoản sử dụng**, **Chính sách xử lý dữ liệu cá nhân nhạy cảm**, **Tuyên bố miễn trừ** ("ElderCare không chẩn đoán bệnh và không thay thế dịch vụ cấp cứu 115") | Bật nút "Đăng ký" khi đủ 3 tick | — |
  | 4 | Bấm "Đăng ký" | Kiểm tra SĐT chưa tồn tại; tạo tài khoản; lưu đồng ý (thời điểm, phiên bản điều khoản); đăng nhập (FR-02) → F04 (FR-08) → F05 trống với 2 nút "Thêm người cao tuổi" (FR-04) và "Nhập mã mời" (FR-05) | C: users, consents |

- **Ngoại lệ:** 4a. SĐT đã tồn tại → `AUTH_PHONE_EXISTS` "Số điện thoại đã được đăng ký. Vui lòng đăng nhập." · 4b. Quá
  5 lần đăng ký / IP / giờ → `RATE_LIMITED` "Bạn thao tác quá nhanh. Vui lòng thử lại sau." · \*. Mất mạng → "Không có kết
  nối mạng. Vui lòng thử lại.", giữ dữ liệu đã nhập (trừ mật khẩu).
- **Validate:**

  | Trường | Bắt buộc | Quy tắc | Thông báo lỗi |
  |--------|:-------:|---------|---------------|
  | Họ tên | Có | V-NAME | V-NAME |
  | SĐT | Có | V-PHONE; duy nhất trong `users` | V-PHONE / 4a |
  | Mật khẩu | Có | V-PASS | V-PASS |
  | Nhập lại mật khẩu | Có | Trùng mật khẩu | "Mật khẩu nhập lại không khớp" |
  | 3 ô đồng ý | Có | Đủ 3 tick | (khóa nút Đăng ký) |

- **Quy tắc:** QT-01, QT-02. **Giới hạn đã biết (bản demo):** không xác thực quyền sở hữu SĐT (bỏ OTP — T-07).
- **AC:** Given SĐT `0912000001` chưa đăng ký — When đăng ký hợp lệ — Then tài khoản ACTIVE, có 3 bản ghi đồng ý, app ở
  F04. Given SĐT đã có tài khoản — Then `AUTH_PHONE_EXISTS`, không tạo bản ghi nào.

#### FR-02 — Đăng nhập / đăng xuất người thân, chuyển chế độ
- **Tác nhân / Tiền / Hậu:** Người thân / có tài khoản / *Thành công:* phiên mới, app ở **Chế độ người thân** (F05), đăng
  ký push token. **Màn hình:** E01/E04 → F01 → F05; F29 (đăng xuất).
- **Chọn chế độ khi mở app:**

  | Tình trạng máy | Có phiên người thân hợp lệ | Màn mở đầu |
  |----------------|:---:|-----------|
  | Chưa gắn làm máy NCT | Có | F05 (Chế độ người thân) |
  | Chưa gắn làm máy NCT | Không | E01 (mã QR + nút "Đăng nhập người thân") |
  | Đã gắn làm máy NCT | — (phiên không được nhớ — QT-03) | E04 (Chế độ NCT) |

- **Luồng chính (đăng nhập):** bấm "Đăng nhập người thân" (E01 hoặc nút nhỏ góc E04) → F01 nhập SĐT + mật khẩu → đúng,
  `ACTIVE` → tạo phiên, đăng ký push token (`PUT /me/push-token`) → F05. Tài khoản có cờ **bắt buộc đổi mật khẩu** →
  F03 trước (FR-03). F01 có nút "Quay lại chế độ người cao tuổi".
- **Đăng xuất (F29):** xác nhận → hủy phiên, gỡ push token của thiết bị → về Chế độ NCT (E01 nếu máy chưa gắn, E04 nếu đã gắn).
- **Ngoại lệ:**
  - Sai SĐT/mật khẩu → `AUTH_INVALID` "Số điện thoại hoặc mật khẩu không đúng".
  - Sai liên tiếp CFG-22 lần → khóa CFG-23 phút: `AUTH_TEMP_LOCKED` "Bạn đã nhập sai quá nhiều lần. Vui lòng thử lại sau {n} phút."
  - Bị Admin khóa → `AUTH_LOCKED` "Tài khoản đã bị khóa. Vui lòng liên hệ quản trị viên."
  - Tài khoản đang chờ xóa (FR-07) → `AUTH_PENDING_DELETE` → hỏi "Tài khoản đang chờ xóa. Bạn có muốn khôi phục?" → Có → khôi phục, đăng nhập.
  - Đăng nhập **trên máy NCT đã gắn**: được phép (vd để xem hồ sơ); dịch vụ nền Chế độ NCT **vẫn chạy** (QT-07); thiết
    bị **không** đăng ký nhận ALARM người thân (tránh chuông người thân trên máy NCT); có sự kiện → E05 hiện đè lên mọi
    màn; phiên tự đăng xuất sau 10 phút không thao tác hoặc khi đóng app (QT-03).
- **Quy tắc:** QT-03, QT-07.
- **AC:** Given sai mật khẩu 5 lần — Then khóa 15 phút, lần nhập đúng trong 15 phút vẫn bị `AUTH_TEMP_LOCKED`. Given người
  thân đăng nhập trên máy NCT và không thao tác 10 phút — Then app về E04, dịch vụ nền không bị gián đoạn. Given máy chưa
  gắn, người thân đăng xuất — Then app hiện E01 có mã QR.

#### FR-03 — Quên / đổi mật khẩu
- **Quên (không OTP — T-07):** F01 có "Quên mật khẩu" → hiển thị "Vui lòng liên hệ quản trị viên để đặt lại mật khẩu" +
  SĐT/email hỗ trợ (cấu hình hệ thống). Admin đặt lại ở CMS — người thân (FR-81), nhân sự CMS (FR-80) — sau khi xác minh
  người yêu cầu qua điện thoại → **mật khẩu tạm 12 ký tự** hiển thị một lần, cờ bắt buộc đổi, đăng xuất mọi phiên.
- **Đổi (App F03, CMS "Tài khoản"):** mật khẩu hiện tại + mới + nhập lại.
- **Ngoại lệ / validate:** sai mật khẩu hiện tại → `AUTH_WRONG_PASSWORD` "Mật khẩu hiện tại không đúng" (tính vào CFG-22) ·
  mới trùng cũ → "Mật khẩu mới phải khác mật khẩu hiện tại" · mới theo V-PASS · nhập lại không khớp → "Mật khẩu nhập lại
  không khớp". Đổi thành công → đăng xuất các phiên khác, giữ phiên hiện tại.
- **AC:** Given Admin đặt lại mật khẩu cho người thân A — When A đăng nhập bằng mật khẩu tạm — Then mọi API trừ đổi mật
  khẩu trả `PASSWORD_CHANGE_REQUIRED` cho tới khi A đổi.

#### FR-04 — Tạo hồ sơ NCT & gắn máy NCT bằng QR
- **Tác nhân / Tiền / Hậu:** Người thân (máy của mình, đã đăng nhập); NCT (máy NCT, Chế độ NCT, chưa gắn) / có mạng ở cả
  hai máy / *Thành công:* `elders` ACTIVE, gói `FREE`, người tạo có liên kết ACTIVE, máy NCT có khóa thiết bị,
  NCT đã đồng ý. **Màn hình:** F06, F09, F07 (người thân); E01, E02, E03, E04 (máy NCT).
- **Phần A — Tạo hồ sơ:**

  | # | Ai | Hành động / Hệ thống | Dữ liệu |
  |---|----|----------------------|---------|
  | A1 | Người thân | F05 → "Thêm người cao tuổi" → F06: họ tên, ngày sinh, giới tính, SĐT của NCT, địa chỉ nhà, khu vực, ảnh (tùy chọn) | — |
  | A2 | Người thân | Tick xác nhận: "Tôi là người giám hộ hoặc đã được người cao tuổi đồng ý cho ElderCare xử lý dữ liệu sức khỏe, hình ảnh camera, dữ liệu cảm biến của họ" | — |
  | A3 | Người thân | Đặt **PIN 4 số** cho Cài đặt Chế độ NCT (nhập 2 lần) | — |
  | A4 | Hệ thống | Tạo hồ sơ `CHO_GHEP`, gói `FREE`; liên kết người tạo ACTIVE; thêm người tạo làm liên hệ SOS số 1; lưu đồng ý; → F09 với thẻ "Gắn điện thoại người cao tuổi" | C: elders, elder_links, sos_contacts, consents |

- **Phần B — Gắn máy NCT (D-21: QR hiện trên máy NCT, người thân quét):**

  | # | Ai | Hành động / Hệ thống | Dữ liệu |
  |---|----|----------------------|---------|
  | B1 | NCT (người thân thao tác hộ) | Cài app trên máy NCT, mở lần đầu (không đăng nhập) | — |
  | B2 | Máy NCT | `POST /elder/pair-codes` → nhận `pairCode` (dùng 1 lần, hiệu lực CFG-21 phút) + `pollToken`; **E01** hiện **mã QR** (mã hóa `pairCode`), mã dạng chữ 8 ký tự để nhập tay, đồng hồ còn hiệu lực, hướng dẫn bằng chữ to + giọng nói "Hãy nhờ người thân quét mã này" | C: pair_codes |
  | B3 | Máy NCT | Mỗi 3 giây hỏi `GET /elder/pair-codes/{pollToken}`; mã hết hạn → tự xin mã mới, QR đổi | — |
  | B4 | Người thân | Trên máy mình: F09 → "Gắn điện thoại người cao tuổi" → **F07** quét QR (hoặc **"Nhập mã thủ công"** — mã chữ 8 ký tự hiện dưới QR ở E01, R-22) | — |
  | B5 | Hệ thống | `POST /elders/{id}/bind-device {code}` (cùng endpoint cho QR và mã nhập tay): kiểm tra quyền FAM, mã hợp lệ, hồ sơ chưa có máy (QT-06) → tạo `elder_devices` (khóa thiết bị), đánh dấu mã đã dùng; F07 hiện "Đã gắn. Hãy đưa máy cho {tên} để xác nhận." | C: elder_devices; U: pair_codes |
  | B6 | Máy NCT | Lần hỏi kế tiếp nhận `deviceKey` → lưu trong kho bảo mật → **E02** | — |
  | B7 | NCT | E02 (chữ to + giọng nói): "Xin chào {tên}. Gia đình đã cài ElderCare để giúp bạn khi bị ngã hoặc cần trợ giúp: điện thoại và camera phát hiện khi bạn ngã, nút SOS gọi người thân. Bạn có đồng ý không?" → bấm **"TÔI ĐỒNG Ý"** | `POST /elder/consent` → C: consents (NCT) |
  | B8 | Hệ thống | Hồ sơ → `ACTIVE`; máy NCT chạy **E03** kiểm tra quyền (FR-08) → **E04**; bật dịch vụ nền; NOTI mọi người thân "Đã gắn điện thoại của {tên}" | U: elders |

- **Ngoại lệ:**
  - B2a. Máy NCT không có mạng → E01: "Cần kết nối Internet để gắn máy" + nút "Thử lại"; không hiện QR.
  - B5a. Mã sai / hết hạn / đã dùng → `PAIR_CODE_EXPIRED` → F07: "Mã đã hết hạn hoặc không đúng. Mã trên điện thoại người
    cao tuổi tự đổi — hãy quét lại."
  - B5b. Hồ sơ đã có máy NCT khác → `DEVICE_ALREADY_BOUND` → F07 hỏi "{tên} đang dùng máy {model}, gắn lúc {thời điểm}.
    Thay bằng máy này?" → Đồng ý → gửi lại với `replace = true`: máy cũ bị thu hồi khóa thiết bị (lần gọi kế tiếp nhận
    `DEVICE_REVOKED`, máy cũ về E01 với dòng "Điện thoại này không còn được gắn"), máy mới được gắn; NOTI mọi người thân.
  - B5c. Người quét không có liên kết ACTIVE với hồ sơ → `FORBIDDEN`.
  - B7a. NCT bấm "Không đồng ý" → hồ sơ `CHO_DONG_Y`: không giám sát (camera, điện thoại, vòng), SOS không hoạt động;
    E02 giữ nút "TÔI ĐỒNG Ý" và dòng "Bạn có thể đổi ý bất cứ lúc nào"; NOTI mọi người thân "{tên} chưa đồng ý sử dụng ElderCare".
  - A1a. Người thân đã theo dõi 10 NCT → `LINK_LIMIT_RELATIVE` "Bạn đã theo dõi tối đa 10 người cao tuổi."
  - Gỡ máy (F28 hoặc Admin — FR-81): xác nhận "Sau khi gỡ, {tên} không được giám sát cho tới khi gắn máy mới." →
    thu hồi khóa thiết bị, hồ sơ về `CHO_GHEP` (dừng mọi giám sát), máy về E01; NOTI mọi người thân.
- **Validate:**

  | Trường | Bắt buộc | Quy tắc | Thông báo lỗi |
  |--------|:-------:|---------|---------------|
  | Họ tên NCT | Có | V-NAME | V-NAME |
  | Ngày sinh | Có | 01/01/1900 – hôm nay | "Ngày sinh không hợp lệ" |
  | Giới tính | Có | Nam / Nữ / Khác | "Vui lòng chọn giới tính" |
  | SĐT của NCT | Có | V-PHONE (không cần duy nhất) — dùng cho nút "Gọi {NCT}" | V-PHONE |
  | Địa chỉ nhà | Có | 5–255 ký tự | "Địa chỉ từ 5–255 ký tự" |
  | Khu vực | Có | Mục danh mục Khu vực đang hiển thị (FR-86) | "Vui lòng chọn khu vực" |
  | Ảnh | Không | V-IMG | V-IMG |
  | Xác nhận giám hộ (A2) | Có | Tick | (khóa nút Tiếp tục) |
  | PIN / nhập lại PIN | Có | V-PIN; 2 lần trùng | V-PIN / "PIN nhập lại không khớp" |
  | Mã nhập tay (F07) | Có | 8 ký tự chữ in hoa + số | "Mã gồm 8 ký tự" |

- **Trạng thái `elders.status`:**

  | Nguồn | Sự kiện | Điều kiện | Đích |
  |-------|---------|-----------|------|
  | — | Tạo hồ sơ | — | CHO_GHEP |
  | CHO_GHEP | Gắn máy + NCT đồng ý | — | ACTIVE |
  | CHO_GHEP | Gắn máy + NCT không đồng ý | — | CHO_DONG_Y |
  | CHO_DONG_Y | NCT bấm "TÔI ĐỒNG Ý" | — | ACTIVE |
  | ACTIVE / CHO_DONG_Y | Gỡ máy | — | CHO_GHEP |
  | ACTIVE / CHO_GHEP / CHO_DONG_Y | Xóa hồ sơ (FR-07) | Không có ca mở | PENDING_DELETE |
  | PENDING_DELETE | Khôi phục / hết CFG-24 | — | trạng thái trước / DELETED |

- **Quy tắc:** QT-06, QT-07. Giám sát (camera, điện thoại, vòng, SOS) chỉ chạy khi hồ sơ **ACTIVE**.
- **AC:** Given máy NCT hiện QR tạo lúc 10:00, CFG-21 = 10 — When người thân quét ảnh chụp QR đó lúc 10:11 — Then
  `PAIR_CODE_EXPIRED`, còn E01 đã tự đổi sang mã mới. Given quét hợp lệ — Then ≤ 5 giây máy NCT chuyển E02. Given NCT
  đồng ý — Then hồ sơ ACTIVE, E04 hiện nút SOS, mọi người thân nhận NOTI. Given hồ sơ đã có máy A — When gắn máy B và
  xác nhận thay — Then máy A về E01, API của máy A trả `DEVICE_REVOKED`.

#### FR-05 — Mời & quản lý người thân (ngang quyền)
- **Tác nhân:** mọi người thân ACTIVE (QT-04). **Màn hình:** F10, F08.
- **Mời:** F10 → "Mời người thân" → mã 6 số + QR (hiệu lực CFG-21 phút, dùng 1 lần) để gửi qua kênh ngoài (Zalo, gọi
  điện) → người được mời (đã có tài khoản) mở F08 nhập/quét mã → **liên kết ngay** (ACTIVE; người mời đã đồng ý thay
  NCT) → thêm vào **cuối** danh sách liên hệ SOS (nếu chưa đủ 5) → NOTI các người thân khác "{tên} đã tham gia theo dõi
  {NCT}". Người mới nhận báo động / PRIORITY của NCT ngay từ sự kiện kế tiếp.
- **Ngoại lệ:** mã sai/hết hạn → `LINK_CODE_INVALID` "Mã mời không đúng hoặc đã hết hạn" · đã liên kết → `LINK_EXISTS`
  "Bạn đã theo dõi {NCT}" · NCT đủ 10 người thân → `LINK_LIMIT_ELDER` "Mỗi người cao tuổi tối đa 10 người thân" · người
  được mời đã theo dõi 10 NCT → `LINK_LIMIT_RELATIVE`.
- **Danh sách (F10):** tên, SĐT che, ngày liên kết; nhãn "Bạn".
- **Gỡ / rời:** xác nhận "Sau khi gỡ, {tên} không còn xem hồ sơ và không nhận báo động của {NCT}." → `REVOKED`, gỡ khỏi
  liên hệ SOS và người nhận báo động **ngay** (QT-13); NOTI người bị gỡ và các người thân còn lại.
- **Quy tắc:** QT-04, QT-05.
- **AC:** Given sự kiện Free đang ALERTING — When người thân B bị gỡ — Then B không nhận lần lặp chuông kế tiếp. Given A
  là người thân duy nhất — When A chọn "Rời" — Then `LAST_RELATIVE` "Bạn là người thân duy nhất của {NCT}. Chỉ có thể xóa hồ sơ."

#### FR-06 — Danh sách liên hệ SOS
- **Tác nhân:** người thân. **Màn hình:** F11. Danh sách **có thứ tự, 1–5 liên hệ**: (a) người thân đã liên kết, hoặc
  (b) liên hệ ngoài app (họ tên V-NAME, SĐT V-PHONE, quan hệ ≤ 30 ký tự).
- **Liên hệ số 1 = liên hệ ưu tiên:** máy NCT **Free** gọi điện thật số này khi SOS (QT-16). Với NCT **Premium**, SOS gọi
  tổng đài CFG-19; danh sách vẫn dùng cho nút "Gọi người tiếp theo" (FR-20) và hiển thị trên thẻ y tế, màn xử lý ca.
- Kéo-thả đổi thứ tự (`PUT /elders/{id}/sos-contacts` gửi cả danh sách); đồng bộ xuống máy NCT ≤ 1 phút (push dữ liệu
  im lặng + `GET /elder/me`), lưu cục bộ để gọi được khi mất mạng dữ liệu.
- **Validate:** trùng SĐT → `SOS_CONTACT_INVALID` "Số điện thoại này đã có trong danh sách" · xóa liên hệ cuối →
  `SOS_CONTACT_INVALID` "Cần ít nhất 1 liên hệ khẩn cấp" · quá 5 → "Tối đa 5 liên hệ khẩn cấp".
- **AC:** Given NCT Free, danh sách [A, B] — When đổi thành [B, A] — Then lần SOS kế tiếp máy NCT gọi B, kể cả khi máy NCT
  mất mạng dữ liệu (đã đồng bộ trước đó).

#### FR-07 — Xóa tài khoản / hồ sơ & dữ liệu
- **Người thân xóa tài khoản (F29):** nhập mật khẩu → `PENDING_DELETE` CFG-24 ngày (đăng nhập lại để khôi phục — FR-02)
  → xóa vĩnh viễn. Là người thân duy nhất của hồ sơ nào → bắt buộc xóa hồ sơ đó trước (`LAST_RELATIVE`); còn người thân
  khác → chỉ liên kết của mình bị gỡ.
- **Xóa hồ sơ NCT (F28, mọi người thân ACTIVE — QT-04):** nhập mật khẩu + gõ đúng tên NCT. NCT Premium → cảnh báo thêm
  "Gói Premium còn đến {ngày} sẽ **không được hoàn tiền**; vòng tay cần trả lại trung tâm." → hồ sơ `PENDING_DELETE`:
  dừng giám sát camera, ngắt vòng tay, thu hồi máy NCT, hủy lượt chăm sóc chưa thực hiện (lượt trả phí → danh sách chờ
  hoàn tiền của Admin — QT-33), gỡ phân công, vòng tay vào danh sách "cần thu hồi"; NOTI mọi người thân và NV/CV phụ trách.
  Hết CFG-24 ngày → xóa vĩnh viễn hồ sơ, hồ sơ sức khỏe, báo cáo tuần, sự kiện, ảnh/clip, chỉ số, lịch chăm sóc. Trong
  thời gian chờ, người đã yêu cầu xóa khôi phục được (liên kết người thân khác **không** tự khôi phục; gói Premium vẫn
  tính hạn trong thời gian chờ).
- **Ngoại lệ:** hồ sơ đang có **ca sự cố chưa đóng** → từ chối "Đang có sự cố chưa xử lý xong. Vui lòng thử lại sau khi
  ca được đóng." (`ELDER_HAS_OPEN_CASE` — R-18) · sai mật khẩu → `AUTH_WRONG_PASSWORD` · tên gõ không khớp → "Tên không khớp".
- Giao dịch thanh toán **giữ lại** ở dạng ẩn danh (phục vụ đối soát); nhật ký truy cập ẩn danh (QT-35).
- **AC:** Given hồ sơ Premium có lượt chăm sóc trả phí ngày mai — When xóa hồ sơ — Then lượt chuyển `CANCELLED`, giao
  dịch xuất hiện trong danh sách chờ hoàn tiền ở C09.

#### FR-08 — Kiểm tra sẵn sàng & thử báo động
- **Khi nào:** lần đầu vào mỗi chế độ trên thiết bị; mỗi lần mở app nếu còn mục chưa đạt (banner đỏ). **Máy NCT:** khi
  gắn máy (E03) và **mỗi ngày 1 lần** (dịch vụ nền tự kiểm, gửi `PUT /elder/permissions`); mục chưa đạt → NOTI mọi người
  thân "Điện thoại của {NCT} chưa cấp quyền {mục}" và hiện trên C02 (NCT Premium). **Màn hình:** E03, F04.

  | Mục | Máy NCT (E03) | Người thân (F04) |
  |-----|:---:|:---:|
  | Thông báo + thông báo toàn màn hình / trên màn hình khóa | ✔ | ✔ |
  | Bỏ tối ưu pin cho app (hướng dẫn theo hãng phổ biến) | ✔ | ✔ |
  | Phát âm thanh khi Không làm phiền | ✔ | ✔ |
  | Gọi điện | ✔ | — |
  | Vị trí | ✔ | — |
  | Cảm biến chuyển động / chạy dịch vụ nền liên tục (foreground service) | ✔ | — |
  | Bluetooth (quét & kết nối thiết bị lân cận) | ✔ (Premium) | — |
  | Giọng nói tiếng Việt (TTS) có sẵn | ✔ | — |

- **"Thử báo động":** F04/F29 "Thử trên máy tôi" (`POST /me/test-alarm`) → sau 5 giây máy nhận ALARM nhãn **"THỬ"**.
  F28 "Thử trên máy người cao tuổi" (`POST /elders/{id}/test-alarm`) → máy NCT hiện E05 thử (chuông, giọng nói, nút "TÔI
  ỔN", nhãn "THỬ") — **không** tạo sự kiện, không gửi báo động tới ai, không tạo ca. E06 có "Thử báo động" tương tự.
- **AC:** Given người thân chưa bỏ tối ưu pin — Then F05 hiện banner "Bạn có thể không nhận được báo động. Bấm để khắc
  phục." Given máy NCT thu hồi quyền Vị trí — Then trong ≤ 24 giờ mọi người thân nhận NOTI.

#### FR-09 — Chế độ NCT: giao diện, Cài đặt có PIN
- **Màn hình (chỉ 7 màn, không ô nhập liệu cho NCT):**

  | Mã | Màn hình | Nội dung |
  |----|----------|----------|
  | E01 | Chờ gắn máy | Mã QR + mã 8 ký tự + nút "Đăng nhập người thân" (FR-04) |
  | E02 | NCT đồng ý | Lời giới thiệu (chữ to + giọng nói), nút "TÔI ĐỒNG Ý" / "Không đồng ý" |
  | E03 | Kiểm tra quyền | Danh sách quyền FR-08, mỗi mục 1 nút "Cấp quyền" (người thân thao tác hộ) |
  | E04 | Màn hình chính | Nút **SOS** đỏ chiếm ≥ 1/2 màn hình; giờ, ngày; tên NCT; dòng trạng thái giám sát; (Premium) biểu tượng vòng tay xanh/đỏ + pin; dòng **"Người hỗ trợ đang đến"** (Free: "{Tên} đã biết và đang đến giúp bạn"; Premium: "Nhân viên ElderCare đang xử lý" / "Người hỗ trợ đang đến" / "Người hỗ trợ đã tới"); dòng "Đang có người xem camera" khi có phiên xem; nút nhỏ góc "Đăng nhập người thân"; bánh răng góc |
  | E05 | Cảnh báo | Biến thể: "Tôi ổn?" đếm ngược (FR-13) · "Đã gửi SOS — đang gọi {tên / tổng đài}" (FR-20) · "Đã báo cho người thân" (Free) · "Trung tâm ElderCare đang xử lý" (Premium) |
  | E06 | Cài đặt có PIN | Kiểm tra quyền (E03), Kết nối vòng tay (E07 — chỉ Premium), Thử báo động, Thông tin máy (phiên bản app, tên NCT, ngày gắn) |
  | E07 | Kết nối vòng tay | FR-40 phần B |

- **Cài đặt:** giữ bánh răng **3 giây** → nhập PIN (V-PIN, so với PIN băm đồng bộ từ server — chạy được khi mất mạng).
  Sai 5 lần → khóa 15 phút "Nhập sai quá nhiều lần. Thử lại sau 15 phút." Người thân đổi PIN ở F28
  (`PUT /elders/{id}/settings-pin`), đồng bộ xuống máy NCT ≤ 1 phút.
- Chế độ NCT **không** có: xem hồ sơ, lịch sử, chỉ số chi tiết, nhập liệu. Nút Back ở E04 không thoát app. Máy khởi
  động lại → dịch vụ nền tự chạy lại, mở E04.
- **Quy tắc:** QT-07. Mọi thông báo trên E04/E05 đều đọc bằng giọng nói tiếng Việt.
- **AC:** Given máy NCT ở E04 — Then không có ô nhập liệu; mọi thao tác của NCT ≤ 1 lần chạm (SOS: giữ 3 giây). Given
  NCT Free — Then E06 không có mục "Kết nối vòng tay".

### M2 — Phát hiện sự cố

#### FR-10 — Quản lý camera
- **Tác nhân / Tiền / Hậu:** Người thân / hồ sơ ACTIVE / *Thành công:* `cameras` ONLINE, bắt đầu giám sát. **Màn hình:** F12, F13.
- **Luồng (thêm):** F12 → "Thêm camera" (kèm hướng dẫn lấy địa chỉ RTSP theo hãng) → F13 nhập thông tin → **"Kiểm tra
  kết nối"** (`POST /cameras/test`, ≤ 15 giây, trả ảnh xem trước) → tick "Camera không đặt trong phòng tắm/nhà vệ sinh"
  → "Lưu" (mật khẩu camera mã hóa) → dịch vụ AI nhận danh sách mới ≤ 1 phút → NOTI người thân khác.
- **Ngoại lệ:** không kết nối được / sai đăng nhập / quá 15 giây → `CAM_CONNECT_FAIL` "Không kết nối được camera. Kiểm tra
  camera đã bật, cùng mạng và thông tin đăng nhập." (khóa nút Lưu) · đủ 4 camera → `CAM_LIMIT` "Mỗi người cao tuổi tối đa
  4 camera." · trùng địa chỉ luồng → `CAM_DUPLICATE` "Camera này đã được thêm."
- **Validate:**

  | Trường | Bắt buộc | Quy tắc | Thông báo lỗi |
  |--------|:-------:|---------|---------------|
  | Tên vị trí | Có | 1–50 ký tự, không trùng camera khác của NCT | "Tên vị trí từ 1–50 ký tự và không trùng camera khác" |
  | Địa chỉ RTSP | Có (nếu không nhập IP) | Bắt đầu `rtsp://`, ≤ 255 ký tự, không chứa mật khẩu | "Địa chỉ RTSP không hợp lệ" |
  | IP | Có (nếu không nhập RTSP) | IPv4 hoặc tên miền ≤ 100 | "Địa chỉ IP không hợp lệ" |
  | Cổng | Không | 1–65535, mặc định 554 | "Cổng từ 1–65535" |
  | Tên đăng nhập / mật khẩu camera | Không | ≤ 50 / ≤ 64; mật khẩu lưu mã hóa, không hiển thị lại | — |
  | Xác nhận không đặt phòng tắm/WC | Có | Tick | (khóa nút Lưu) |

- **Sửa:** đổi địa chỉ/đăng nhập → phải kiểm tra lại. **Xóa:** dừng đọc luồng ngay; ảnh/clip cũ giữ tới hết CFG-07.
- **AC:** Given 4 camera — When thêm camera thứ 5 — Then `CAM_LIMIT`. Given lưu camera hợp lệ — Then ≤ 1 phút trạng
  thái ONLINE trên F12.

#### FR-11 — Phát hiện ngã bằng camera (AI)
- **Tiền điều kiện:** camera ONLINE, không PAUSED/DISABLED, hồ sơ ACTIVE.
- **Hành vi:** phân tích ≥ 5 khung hình/giây; **cú ngã** = độ tin cậy ≥ CFG-03 **và** người vẫn nằm/ngồi bệt trên sàn
  ≥ CFG-04 giây → `POST /internal/fall-events` kèm camera, thời điểm, độ tin cậy, **1 ảnh**, **clip 10 giây** (5 trước +
  5 sau) → backend tạo `events` `FALL` / nguồn `CAMERA`, `COUNTDOWN` → FR-13.
- **Gộp (QT-08):** đã có `FALL` đang mở của NCT trong CFG-05 phút → đính thêm nguồn CAMERA + ảnh vào sự kiện đó. Nếu sự
  kiện đã giao cho ca (Premium) → thêm dòng tiến trình "Camera {tên} phát hiện ngã lúc hh:mm:ss" + ảnh vào ca.
- Nhiều người trong khung hình → vẫn tạo, ghi chú "Có nhiều người trong khung hình". Không lưu video liên tục (QT-09).
- Dịch vụ AI gửi nhịp tim (`POST /internal/heartbeat`) mỗi 30 giây; job `AI_HEARTBEAT_CHECK`: quá 2 phút không có → mọi
  camera coi là OFFLINE (FR-14) và cảnh báo Admin (FR-84).
- **AC:** Given video người ngã và nằm 10 giây — Then ≤ 10 giây sau có sự kiện `COUNTDOWN` kèm ảnh + clip. Given người
  ngồi xuống ghế — Then không tạo sự kiện. Given điện thoại NCT đã tạo `FALL/PHONE` lúc 10:00:05 — When camera phát hiện
  ngã lúc 10:00:12 — Then vẫn 1 sự kiện, danh sách nguồn [PHONE, CAMERA].

#### FR-12 — Phát hiện ngã bằng điện thoại NCT
- **Tác nhân / Tiền / Hậu:** Dịch vụ nền trên máy NCT / máy đã gắn, hồ sơ ACTIVE, đã cấp quyền cảm biến & foreground
  service (FR-08), NCT mang máy theo người (A-04) / *Thành công:* sự kiện `FALL` / nguồn `PHONE` ở `COUNTDOWN` (hoặc gộp).
  Áp dụng **cả Free và Premium**.
- **Thuật toán (chạy trên máy, đọc gia tốc kế ≥ 25 Hz liên tục, kể cả màn hình tắt):**
  1. **Va đập:** độ lớn gia tốc tổng `|a| = √(ax² + ay² + az²)` vượt **CFG-09** (mặc định 2,5 g).
  2. **Bỏ qua 2 giây** ngay sau đỉnh (máy nảy, lăn).
  3. **Nằm yên:** trong **CFG-10 giây** tiếp theo, máy **gần như bất động**: ≥ 90 % mẫu có `||a| − 1 g| ≤ 0,15 g`.
  4. Đạt cả 1 và 3 → **ngã**. Bất kỳ chuyển động lớn trong cửa sổ 3 (nhặt máy, đứng dậy đi) → hủy, không tạo gì.
  - Hằng số 25 Hz, 2 giây, 0,15 g, 90 % là **mặc định hiệu chỉnh được** ở LLD (hiệu chỉnh bằng thử nghiệm NFR-07);
    CFG-09, CFG-10 lấy từ cấu hình đồng bộ xuống máy (`GET /elder/me`) và được máy NCT ghi xuống vòng tay (R-03).
- **Luồng chính:**

  | # | Máy NCT | Server | Dữ liệu |
  |---|---------|--------|---------|
  | 1 | Phát hiện ngã → **ngay lập tức** hiện E05 "Tôi ổn?" cục bộ (chuông + rung + giọng nói), bắt đầu đếm cục bộ | — | — |
  | 2 | `POST /elder/events {clientEventId, type: FALL, source: PHONE, detectedAt, fall: {peakG, stillSec}}` | Có `FALL` đang mở trong CFG-05 → gộp (QT-08), trả sự kiện cũ (`merged = true`); không → tạo `COUNTDOWN`, hẹn job `COUNTDOWN_EXPIRE` tại `detectedAt + CFG-01` | C/U: events |
  | 3 | Đồng bộ đồng hồ E05 theo `countdownEndsAt` server trả về | → FR-13 | — |

- **Ngoại lệ:**
  - 2a. **Máy NCT mất mạng:** E05 vẫn chạy cục bộ. NCT bấm "TÔI ỔN" → hủy cục bộ, ghi bản ghi `CANCELLED_BY_ELDER` vào hàng
    đợi, gửi bù khi có mạng (để thống kê). Không bấm → E05 chuyển "Chưa gửi được báo động — hãy giữ nút SOS để gọi" (SOS
    gọi bằng SIM vẫn chạy — FR-20); sự kiện xếp hàng, gửi **ngay khi có mạng** với `detectedAt` thật và
    `localCountdownDone = true`, server xử lý như hết
    giờ (Free → ALERTING, Premium → ca). Đây là **giới hạn đã biết** (OQ-03).
  - 2b. Hồ sơ không ACTIVE / đang có phiên "Thử báo động" → không tạo sự kiện.
  - 2c. Đang có cuộc gọi SOS do máy NCT thực hiện → vẫn phát hiện, gộp theo QT-08.
- **Quy tắc:** QT-07, QT-08, QT-10, QT-11.
- **AC:** Given người thử nghiệm để máy trong túi quần, mô phỏng ngã xuống nệm và nằm yên 10 giây — Then ≤ 2 giây sau
  mốc nằm yên, E05 hiện và server có sự kiện `FALL/PHONE COUNTDOWN`. Given máy rơi xuống sàn rồi được nhặt lên trong 5
  giây — Then không tạo sự kiện. Given đi bộ, ngồi mạnh xuống ghế, đặt máy lên bàn — Then không tạo sự kiện. Given
  camera đã tạo `FALL` 30 giây trước — Then điện thoại gộp vào sự kiện đó, không tạo đếm ngược mới.

#### FR-13 — Cảnh báo "Tôi ổn" & đếm ngược
- **Áp dụng:** sự kiện `FALL` (mọi nguồn) và `VITALS` (FR-42). **Không** áp dụng cho SOS (SOS có nút hủy riêng — FR-20).
  Đếm ngược **chạy ở server** (QT-10), CFG-01 giây tính từ lúc tạo sự kiện.
- **Tác nhân / Tiền / Hậu:** NCT / sự kiện `COUNTDOWN` / *Hủy:* `CANCELLED_BY_ELDER`; *Hết giờ:* Free `ALERTING`,
  Premium `HANDED_OVER` + ca sự cố. **Màn hình:** E05 (máy NCT).
- **Luồng chính:**

  | # | NCT | Hệ thống | Dữ liệu |
  |---|-----|----------|---------|
  | 1 | — | Sự kiện do server tạo (camera) → ALARM tới máy NCT; sự kiện do máy NCT tạo → E05 đã hiện (FR-12, FR-42). E05: toàn màn hình, chuông to + rung, giọng nói — NGÃ: "Có phải bạn vừa bị ngã? Nếu bạn ổn, hãy bấm nút Tôi ổn." / CHỈ SỐ: "Nhịp tim của bạn đang {cao/thấp}" hoặc "Nồng độ oxy trong máu của bạn đang thấp. Nếu bạn ổn, hãy bấm nút Tôi ổn." Đếm ngược + nút xanh rất lớn **"TÔI ỔN"** | — |
  | 2 | Bấm "TÔI ỔN" trong thời gian | `POST /elder/events/{id}/ok` → nếu còn `COUNTDOWN` → `CANCELLED_BY_ELDER`, hủy job; E05: "Đã hủy cảnh báo." Không báo ai (sự kiện vẫn có trong lịch sử FR-23) | U: events |
  | 3 | Không bấm | Hết CFG-01 (job `COUNTDOWN_EXPIRE`) → phân nhánh theo gói **tại thời điểm này** (QT-11): | U: events |
  | 3F | — | **Free:** `ALERTING` → FR-21 (ALARM mọi người thân, lặp CFG-02). E05: "Đã báo cho người thân. Hãy cố gắng giữ bình tĩnh." | C: alarm_deliveries |
  | 3P | — | **Premium:** sự kiện `HANDED_OVER`; NCT chưa có ca mở → tạo `incident_cases` `WAITING` (gắn `caseId`), vào hàng chờ (FR-51), hẹn job `CASE_ESCALATE` tại +CFG-18; đã có ca mở → gắn vào ca đó (QT-12). **PRIORITY** tới mọi người thân "{NCT} có thể bị ngã lúc hh:mm. Trung tâm ElderCare đang xử lý." (mở F16), **không** chuông lặp. E05: "Trung tâm ElderCare đã nhận thông tin và đang xử lý. Hãy giữ bình tĩnh, nhân viên sẽ gọi cho bạn." | C/U: incident_cases |

- **Ngoại lệ:**
  - 1a. Máy NCT mất mạng / tắt máy → server vẫn chạy nhánh 3 khi hết giờ (**an toàn mặc định**).
  - 2a. "TÔI ỔN" tới server sau khi đã rời `COUNTDOWN` → không hủy; trả 200 kèm trạng thái hiện tại và `noted = true`
    (ghi `elderOkLateAt`); Free: ghi chú "NCT bấm Tôi ổn
    lúc hh:mm:ss" hiển thị cho người nhận báo động; Premium: thêm dòng tiến trình "NCT báo Tôi ổn lúc hh:mm:ss" vào ca —
    NV vẫn phải gọi xác minh và đóng ca (có thể đóng với `FALSE_ALARM`).
  - 2b. Trong lúc `COUNTDOWN` có nguồn mới gộp vào (QT-08) → **không** đặt lại đồng hồ.
  - 3a. Gói đổi trong lúc đếm (vừa hết hạn / vừa kích hoạt) → theo gói lúc hết giờ.
- **Bảng trạng thái `events`:**

  | Nguồn | Sự kiện | Điều kiện | Đích |
  |-------|---------|-----------|------|
  | — | Phát hiện ngã (FR-11, FR-12, FR-42) | Không có `FALL` mở trong CFG-05 (QT-08) | COUNTDOWN |
  | — | Chỉ số bất thường (FR-42) | QT-25 | COUNTDOWN |
  | — | SOS (FR-20) | NCT Free | ALERTING |
  | — | SOS (FR-20) | NCT Premium | HANDED_OVER |
  | COUNTDOWN | NCT bấm "TÔI ỔN" | Trong CFG-01 | CANCELLED_BY_ELDER |
  | COUNTDOWN | Hết CFG-01 | NCT Free | ALERTING |
  | COUNTDOWN | Hết CFG-01 | NCT Premium | HANDED_OVER (gắn `caseId`) |
  | ALERTING | Hết chu kỳ CFG-02 | Chưa xác nhận | ALERTING (`repeatCount + 1`) |
  | ALERTING / HANDED_OVER | NCT hủy SOS | Loại SOS, trong CFG-08 | CANCELLED_BY_ELDER |
  | ALERTING | "TÔI ĐANG XỬ LÝ" (FR-22) | — | ACKNOWLEDGED |
  | ALERTING / ACKNOWLEDGED | Đóng sự kiện (FR-22) | Có kết quả | RESOLVED |

  Sự kiện `HANDED_OVER` không đổi trạng thái nữa; vòng đời tiếp theo nằm ở ca sự cố (FR-52).
- **AC:** Given sự kiện ngã — When NCT bấm "TÔI ỔN" ở giây 12 — Then không ai nhận báo động/thông báo. Given NCT **Free**,
  máy NCT tắt — Then sau CFG-01 giây mọi người thân đổ chuông, lặp mỗi CFG-02. Given NCT **Premium**, không bấm — Then
  sau CFG-01 giây ca `WAITING` hiện ở C03 ≤ 5 giây, người thân nhận PRIORITY (không có chuông lặp), E05 hiện "Trung tâm
  ElderCare đang xử lý".

#### FR-14 — Cảnh báo camera mất kết nối
- Mất luồng ≥ CFG-06 phút (`POST /internal/camera-status`, job `CAMERA_CHECK`) → `OFFLINE`, **NOTI** mọi người thân:
  "Camera {tên} ở nhà {NCT} mất kết nối từ hh:mm. {NCT} hiện **không được giám sát bằng camera** ở khu vực này." Có lại
  luồng → `ONLINE` + NOTI "Camera {tên} đã hoạt động lại." Một NOTI cho mỗi lần chuyển trạng thái. F05/F12 hiện biểu
  tượng đỏ. NCT Premium: C02 hiện cảnh báo cho NV (FR-50); Admin thấy ở C10.
- **AC:** Given CFG-06 = 5 — When rút điện camera lúc 10:00 — Then NOTI trong khoảng 10:05–10:06, chỉ 1 lần.

#### FR-15 — Tạm dừng giám sát
- **Tác nhân:** người thân (F12). Chọn camera / "Tất cả camera" + thời lượng 30 phút / 1 / 2 / 4 giờ / "Đến khi bật lại"
  (`POST /cameras/{id}/pause`) → `PAUSED`: không đọc luồng, không phát hiện. NOTI mọi người thân "{Tên} đã tạm dừng giám
  sát {camera} đến hh:mm." Hết giờ tự bật lại (job `PAUSE_RESUME`) + NOTI; "Đến khi bật lại" quá 24 giờ → nhắc người thân
  mỗi 24 giờ. Bật lại thủ công: `POST /cameras/{id}/resume`.
- Tạm dừng **chỉ áp dụng camera**; SOS, phát hiện ngã điện thoại, vòng tay vẫn hoạt động (đề xuất tạm dừng điện thoại: OQ-04).
- NCT Premium: C02 hiện "Camera tạm dừng đến hh:mm".
- **AC:** Given tạm dừng 30 phút lúc 10:00 — Then 10:30 camera tự ONLINE, người thân nhận NOTI; trong 10:00–10:30 ngã
  trước camera không tạo sự kiện nhưng ngã phát hiện bằng điện thoại vẫn tạo.

#### FR-16 — Xem camera trực tiếp
- **Người thân (F14):** mọi người thân bật/tắt "Cho phép người thân xem trực tiếp" (`PATCH /elders/{id}/live-view`, mặc
  định **TẮT**). Bật → xem tối đa **5 phút/phiên** (`POST /cameras/{id}/live-sessions`). Khi NCT có **sự kiện hoặc ca sự
  cố đang mở**, người thân xem được **bất kể cài đặt**.
- **Nhân viên (CMS, C04):** chỉ NV **đang xử lý** ca mở của NCT đó (`POST /admin/cases/{id}/live-sessions`) — QT-30;
  phiên tối đa 5 phút, mở lại được nhiều lần trong khi ca mở; ca `CLOSED` → phiên đang xem bị cắt. **CV và Admin không
  xem trực tiếp** (R-15), kể cả CV đang được nhờ tư vấn.
- Máy NCT E04 hiện dòng "Đang có người xem camera" (người thân) / "Trung tâm ElderCare đang xem camera" (nhân viên) khi
  có phiên. Máy chủ xem trực tiếp xác thực **từng phiên** với backend (`POST /internal/live-auth`). Mỗi phiên ghi nhật ký (FR-89).
- **Ngoại lệ:** người thân, cài đặt TẮT, không có sự kiện/ca mở → `LIVE_NOT_ALLOWED` "Chưa bật cho phép xem trực tiếp." ·
  NV không có ca mở của NCT / không phải người xử lý / ca đã đóng → `LIVE_VIEW_NO_OPEN_CASE` "Chỉ xem được camera khi đang
  xử lý sự cố của người cao tuổi này." · camera OFFLINE/PAUSED → "Camera hiện không hoạt động."
- **AC:** Given ca của NCT X đã `CLOSED` — When NV bấm xem camera X — Then `LIVE_VIEW_NO_OPEN_CASE`. Given NV đang xem
  và ca được đóng — Then phiên bị cắt ≤ 10 giây và có bản ghi nhật ký cho phiên.

### M3 — SOS

#### FR-20 — Kích hoạt SOS
- **Tác nhân / Tiền / Hậu:** NCT / máy đã gắn, hồ sơ ACTIVE / *Thành công:* cuộc gọi điện thật + sự kiện `SOS` (Free
  `ALERTING`; Premium `HANDED_OVER` + ca). **Màn hình:** E04 → E05.
- **Luồng chính:**

  | # | NCT | Hệ thống | Dữ liệu |
  |---|-----|----------|---------|
  | 1 | **Giữ** nút SOS | Vòng tiến trình 3 giây + rung; thả trước 3 giây → không làm gì | — |
  | 2 | Giữ đủ 3 giây | **Song song:** (a) **gọi điện** bằng SIM (QT-16): Free → liên hệ SOS số 1; Premium → tổng đài CFG-19; (b) lấy GPS (chờ ≤ 10 giây); (c) `POST /elder/sos` → sự kiện `SOS` / nguồn `BUTTON` | C: events |
  | 3F | — | **Free:** `ALERTING` → FR-21 (ALARM mọi người thân) | C: alarm_deliveries |
  | 3P | — | **Premium:** `HANDED_OVER` + tạo ca `WAITING` (hoặc gắn vào ca mở — QT-12), ca gắn nhãn **SOS**; PRIORITY tới mọi người thân "{NCT} vừa bấm SOS lúc hh:mm. Trung tâm ElderCare đang xử lý."; hẹn `CASE_ESCALATE` | C: incident_cases |
  | 4 | — | E05: "Đã gửi SOS. Đang gọi {tên liên hệ / Tổng đài ElderCare}." + nút **"Gọi người tiếp theo"** + nút **"Hủy SOS (bấm nhầm)"** trong CFG-08 giây | — |
  | 5 | — | Có vị trí → `POST /elder/sos/{id}/location` (link mở bản đồ); hiện cho người thân (F15/F16) và NV (C04) | U: events |

- **Ngoại lệ:**
  - 1a. Đang có SOS chưa kết thúc → giữ SOS lại: gọi lại số ở bước 2a; Free: gửi lặp ALARM ngay; Premium: thêm dòng tiến
    trình "NCT bấm SOS lần nữa", PRIORITY + cảnh báo CMS; **không** tạo sự kiện mới.
  - 2a. Không có quyền gọi / không SIM / chế độ máy bay → E05 "Không thể gọi điện. Đã gửi báo động." (vẫn tạo sự kiện).
  - 2b. Không có GPS trong 10 giây → gửi kèm "Chưa xác định vị trí" + địa chỉ nhà; thử thêm 60 giây.
  - 2c. Không có mạng dữ liệu → vẫn gọi điện; sự kiện xếp hàng, tự gửi khi có mạng (ghi thời điểm kích hoạt thật).
  - 2d. Premium nhưng CFG-19 chưa cấu hình → gọi liên hệ SOS số 1 (dự phòng) và ghi cảnh báo cho Admin.
  - 4a. "Gọi người tiếp theo": Free → liên hệ kế tiếp trong danh sách FR-06 (hết danh sách → quay lại số 1); Premium →
    lần lượt liên hệ SOS số 1, 2…
  - 4b. **"Hủy SOS"** trong CFG-08 (`POST /elder/sos/{id}/cancel`) → sự kiện `CANCELLED_BY_ELDER`. Free: dừng chuông,
    NOTI "{NCT} đã hủy SOS (bấm nhầm)". Premium: ca chỉ gồm SOS này và còn `WAITING`/`ESCALATED` → **tự đóng** với
    `FALSE_ALARM` (người đóng = hệ thống — R-12) + NOTI người thân; ca đã có NV nhận → chỉ thêm dòng "NCT hủy SOS (bấm nhầm)", NV
    đóng ca. Quá CFG-08 → `SOS_CANCEL_EXPIRED`, nút ẩn.
- **AC:** Given NCT Free, liên hệ số 1 là A — When giữ SOS 3 giây — Then ≤ 5 giây máy NCT gọi A; ≤ 15 giây mọi người thân
  đổ chuông kèm vị trí. Given NCT **Premium** — When giữ SOS 3 giây — Then ≤ 5 giây máy NCT gọi số CFG-19; ≤ 10 giây ca
  hiện ở C03 với nhãn SOS; người thân nhận PRIORITY, không chuông. Given giữ 2 giây rồi thả — Then không cuộc gọi, không sự kiện.

### M4 — Báo động & sự kiện

#### FR-21 — Phát báo động người thân & lặp chuông
- **Áp dụng:** sự kiện **Free** chuyển `ALERTING` (FR-13 3F, FR-20 3F); ca **Premium** chuyển `ESCALATED` (FR-55 dùng
  cùng cơ chế). **Người nhận:** QT-13. Gửi **đồng thời**, không theo thứ tự.
- **Luồng chính:**

  | # | Hệ thống | Dữ liệu |
  |---|----------|---------|
  | 1 | Xác định người nhận (liên kết ACTIVE, tài khoản ACTIVE, thiết bị có push token, trừ máy NCT) | R: elder_links, push_tokens |
  | 2 | Gửi **ALARM** tới mọi thiết bị: loại (NGÃ / CHỈ SỐ / SOS), tên NCT, thời điểm, nguồn + vị trí (tên camera / "Điện thoại" / "Vòng tay" / GPS / địa chỉ nhà), ảnh (camera); mở **F15** với nút **"TÔI ĐANG XỬ LÝ"**, **"Gọi {NCT}"**, **"Gọi 115"**, **"Xem clip"** (camera), **"Xem trực tiếp"** (nếu có camera); Premium leo thang thêm **"Thẻ y tế"**, **"Gọi trung tâm"** và dòng "Trung tâm chưa tiếp nhận — vui lòng kiểm tra {NCT}" | C: alarm_deliveries |
  | 3 | Chuông kêu tới khi người nhận mở F15 hoặc 60 giây | — |
  | 4 | Mỗi **CFG-02 phút** (job `ALARM_REPEAT`), nếu còn chưa xác nhận → gửi lại ALARM tới **tất cả** người nhận; `repeatCount + 1`; **không giới hạn** (QT-14) | U: events; C: alarm_deliveries |

- **Ngoại lệ:** 1a. **Không có người nhận** → vẫn ALERTING; máy NCT E05 "Chưa có người thân nào để báo. Hãy gọi 115 nếu
  cần." + nút gọi 115; Admin thấy cảnh báo "KHÔNG CÓ NGƯỜI NHẬN" ở C03. 2a. Push thất bại tới một thiết bị → ghi lỗi,
  thử lại ở chu kỳ kế tiếp. 4a. Người nhận bị gỡ liên kết / bị khóa khi đang báo động → loại khỏi lần lặp kế tiếp.
- **Quy tắc:** QT-13, QT-14.
- **AC:** Given NCT Free có 2 người thân — When sự kiện chuyển ALERTING — Then cả 2 máy đổ chuông ≤ 10 giây (P95). Given
  không ai xác nhận, CFG-02 = 5 — Then lặp ở phút 5, 10, 15… Given NCT Premium, ca chưa leo thang — Then **không** máy
  người thân nào đổ chuông.

#### FR-22 — Xác nhận & đóng sự kiện (Free)
- **Tác nhân:** người thân (người nhận báo động). **Màn hình:** F15, F16.
- **Luồng chính:** bấm **"TÔI ĐANG XỬ LÝ"** (`POST /events/{id}/ack`) → nếu còn `ALERTING` → `ACKNOWLEDGED`, dừng lặp;
  NOTI người nhận khác "{Tên} đang xử lý sự cố của {NCT}"; máy NCT E04/E05 hiện + đọc "{Tên} đã biết và đang đến giúp
  bạn." → sau xử lý bấm **"Đóng sự kiện"** (`POST /events/{id}/resolve`) chọn kết quả + ghi chú → `RESOLVED`; NOTI người
  nhận khác "Sự cố của {NCT} đã được đóng: {kết quả}".
- **Ngoại lệ:** 1a. Hai người bấm gần cùng lúc → người tới server trước là người xác nhận (QT-15); người sau nhận
  `EVENT_ALREADY_ACK` "{Tên} đã nhận xử lý lúc hh:mm". 2a. Người nhận khác cũng đóng được. 2b. Đóng thẳng từ `ALERTING`
  được (dừng lặp). 2c. Đóng sự kiện đã đóng → `EVENT_CLOSED` "Sự kiện đã kết thúc."
- **Validate:**

  | Trường | Bắt buộc | Quy tắc | Thông báo lỗi |
  |--------|:-------:|---------|---------------|
  | Kết quả | Có | Một trong 6 mã `outcome` dùng chung với ca sự cố (R-14): `FALSE_ALARM` (báo nhầm) · `SUPPORTED_REMOTE` (hỗ trợ từ xa) · `SUPPORTED_ON_SITE` (có người tới hỗ trợ) · `HOSPITAL_TRANSFER` (đưa đi viện) · `CALLED_115` · `OTHER` | "Vui lòng chọn kết quả" |
  | Ghi chú | Có nếu `OTHER` | ≤ 500 ký tự | "Vui lòng ghi chú (tối đa 500 ký tự)" |

- **Quy tắc:** QT-15. Sự kiện Premium (`HANDED_OVER`) **không** đóng ở app — NV đóng ca (FR-52).
- **AC:** Given ALERTING có 3 người nhận — When A bấm "TÔI ĐANG XỬ LÝ" — Then không ai nhận lần lặp kế tiếp; B, C nhận
  NOTI; máy NCT đọc "A đã biết và đang đến giúp bạn".

#### FR-23 — Lịch sử sự kiện
- **App (F17, F16):** người thân xem danh sách sự kiện của NCT (mới nhất trước, 20/trang), lọc loại (NGÃ / CHỈ SỐ / SOS),
  trạng thái (có `status=open` = sự kiện/ca đang mở — R-21), kết quả, khoảng ngày. `GET /elders` trả kèm tóm tắt sự
  kiện/ca đang mở của từng NCT cho F05 (R-21). Chi tiết: dòng thời gian (phát hiện → nguồn gộp → "Tôi ổn" → báo động → các lần
  lặp → xác nhận → đóng; Premium: → ca sự cố + tiến trình FR-56), người xác nhận, **thời gian phản hồi**, ảnh/clip (hết
  CFG-07 → `FILE_EXPIRED` "Ảnh/clip đã hết hạn lưu trữ"), giá trị chỉ số lúc sự kiện (VITALS). Mở ảnh/clip ghi nhật ký.
- **CMS:** NV/CV xem lịch sử sự kiện và ca của NCT trong C05 theo QT-29; Admin xem danh sách metadata (thời điểm, loại,
  nguồn, trạng thái, kết quả — không ảnh/clip, không giá trị chỉ số) ở C08.
- **Thời gian phản hồi:** Free = xác nhận − bắt đầu ALERTING; Premium = nhận ca − tạo ca.
- **AC:** Given ảnh sự kiện tạo cách đây 31 ngày, CFG-07 = 30 — When mở ảnh — Then `FILE_EXPIRED`.

#### FR-24 — Thống kê sự cố (biểu đồ)
- **Tác nhân:** người thân (F18), mọi gói. `GET /elders/{id}/event-stats?from&to&groupBy`. Khoảng: 7 / 30 / 90 ngày
  (mặc định 30) hoặc tùy chọn ≤ 365 ngày; `groupBy` = ngày / tuần / tháng.
- **Biểu đồ & chỉ số:**
  - Cột chồng: số sự kiện theo loại (NGÃ / CHỈ SỐ / SOS) theo kỳ.
  - Tròn: sự kiện ngã theo nguồn (CAMERA / PHONE / BAND; sự kiện gộp đếm cho mọi nguồn có trong danh sách).
  - Cột: phân bố theo **khung giờ trong ngày** (0–23 giờ).
  - **Tỷ lệ báo nhầm** = (`CANCELLED_BY_ELDER` + kết quả `FALSE_ALARM`) / tổng sự kiện đã kết thúc × 100, làm tròn 1 chữ số.
  - **Thời gian phản hồi** trung bình và lớn nhất (định nghĩa FR-23).
  - Không có dữ liệu → "Chưa có sự cố nào trong khoảng thời gian này".
- **AC:** Given 10 sự kiện đã kết thúc: 3 `CANCELLED_BY_ELDER`, 1 `FALSE_ALARM`, 6 khác — Then tỷ lệ báo nhầm 40,0 %.

### M5 — Gói Premium & thanh toán

#### FR-30 — Xem & so sánh gói
- **Tác nhân:** người thân. **Màn hình:** F19 (mở từ F09, F28 hoặc khi chạm mục có khóa 🔒).
- **Nội dung:** bảng so sánh Free / Premium (theo ma trận gói §2.2); **gói hiện tại** của NCT, `premiumUntil` và số ngày
  còn lại (Premium); danh sách gói đang bán (`GET /plans`): thời hạn **1 / 6 / 12 tháng**, giá, giá quy đổi/tháng; nút
  **"Nâng cấp Premium"** (Free) / **"Gia hạn"** (Premium) → F20.
- Mọi người thân ACTIVE xem và mua được (QT-04). Trang NCT (F09), danh sách NCT (F05) hiện nhãn **FREE / PREMIUM**.
- **AC:** Given NCT Premium hết hạn 10/12 — When mở F19 ngày 03/12 — Then hiện "Premium đến 10/12/2026 (còn 7 ngày)" và nút "Gia hạn".

#### FR-31 — Thanh toán qua VNPay / MoMo
- **Tác nhân / Tiền / Hậu:** Người thân (liên kết ACTIVE); cổng VNPay/MoMo; backend / hồ sơ không `PENDING_DELETE` /
  *Thành công:* `payments` `PAID` + tác dụng theo mục đích (FR-32 hoặc FR-73) **chỉ sau IPN hợp lệ** (QT-18); *Thất bại:*
  `FAILED` / `EXPIRED`, không thay đổi gói. **Màn hình:** F19 → F20.
- **Mục đích (`purpose`):** `SUBSCRIPTION` (mua/gia hạn Premium — từ F19) · `EXTRA_VISIT` (mua lượt chăm sóc thêm — từ F27, FR-73).
- **Luồng chính:**

  | # | Ai | Hành động / Hệ thống | Dữ liệu |
  |---|----|----------------------|---------|
  | 1 | Người thân | F20: chọn gói (1/6/12 tháng) — `SUBSCRIPTION`; hoặc xác nhận lượt thêm — `EXTRA_VISIT`. Hiển thị: NCT, nội dung, **số tiền**, hạn mới dự kiến (QT-21) | R: plans / catalog_items |
  | 2 | Người thân | (Chỉ `SUBSCRIPTION`, lần đầu của NCT) tick **Điều khoản Premium**: nhân viên/chuyên viên trung tâm được xem dữ liệu sức khỏe của NCT để theo dõi & xử lý sự cố; **nhân viên được xem camera trực tiếp khi có ca sự cố đang mở** (D-36); vòng tay là tài sản công ty, **phải trả lại khi hết gói** (D-26); ElderCare không thay 115 | C: consents |
  | 3 | Người thân | Chọn cổng **VNPay** hoặc **MoMo** → "Thanh toán" | — |
  | 4 | Backend | `POST /payments {elderId, purpose, planId \| visit, provider, consentCenterAccess}` (`visit` = lượt **nháp** `{serviceId, scheduledDate, slot, note}`, chưa có `visitId` — R-08) → kiểm tra quyền FAM, gói đang bán / dịch vụ đang hiển thị; tạo đơn `PENDING`: mã đơn duy nhất, **số tiền chụp giá** (QT-20), `expiresAt = now + CFG-31`; đơn `PENDING` cũ cùng NCT + mục đích → `EXPIRED`; dựng `payUrl` có chữ ký (VNPay: tham số `vnp_*`, `vnp_ExpireDate = expiresAt`, `vnp_SecureHash` HMAC-SHA512; MoMo: `captureWallet`, `signature` HMAC-SHA256) → trả `{paymentId, payUrl, expiresAt}` | C: payments |
  | 5 | App | Mở `payUrl` bằng trình duyệt hệ thống (Custom Tabs) / ứng dụng MoMo; người thân thanh toán trên trang cổng (sandbox) | — |
  | 6 | Cổng → Backend | **IPN** server-to-server: VNPay `GET /payments/vnpay/ipn`, MoMo `POST /payments/momo/ipn` → xử lý theo **bảng IPN** dưới đây | U: payments |
  | 7 | Cổng → App | Trình duyệt quay về **return URL** (`GET /payments/vnpay/return` / redirect MoMo): backend **chỉ hiển thị** kết quả (QT-18) rồi mở lại app (deep link) | — |
  | 8 | App | F20 hỏi `GET /payments/{id}` mỗi 2 giây, tối đa 60 giây: `PAID` → "Thanh toán thành công. Premium của {NCT} có hiệu lực đến dd/MM/yyyy." (hoặc "Đã đặt lượt chăm sóc ngày …"); `FAILED` → "Thanh toán không thành công. Bạn chưa bị trừ tiền cho đơn này."; vẫn `PENDING` → "Đang chờ cổng thanh toán xác nhận. Chúng tôi sẽ báo khi có kết quả." | R: payments |
  | 9 | Backend | Khi `PAID`: NOTI mọi người thân của NCT "{Tên} đã thanh toán {nội dung} cho {NCT}." | — |

- **Bảng xử lý IPN (thứ tự kiểm tra — mọi bước ghi log IPN thô, không lưu khóa bí mật):**

  | # | Kiểm tra | Không đạt → | Phản hồi cổng |
  |---|----------|-------------|---------------|
  | I1 | Chữ ký hợp lệ (tính lại HMAC bằng khóa bí mật của merchant trên đúng tập tham số cổng gửi) | `PAYMENT_INVALID_SIGNATURE`; **không** đổi trạng thái đơn; ghi cảnh báo bảo mật | VNPay `RspCode 97` · MoMo: từ chối theo đặc tả |
  | I2 | Tìm thấy đơn theo mã đơn | Không đổi gì | VNPay `01` |
  | I3 | Đơn còn `PENDING` (hoặc `EXPIRED` — xem I6) | Đơn đã `PAID` / `FAILED` → `PAYMENT_ALREADY_PROCESSED`, **không tác dụng phụ** (QT-19) | VNPay `02` · MoMo HTTP 2xx |
  | I4 | **Số tiền khớp** (VNPay `vnp_Amount` = số tiền × 100; MoMo `amount` = số tiền) | `PAYMENT_AMOUNT_MISMATCH`; đơn → `FAILED` (lý do "Sai số tiền"); cảnh báo Admin (C09); **không** kích hoạt | VNPay `04` |
  | I5 | Cổng báo **thành công** (VNPay `vnp_ResponseCode = 00` và `vnp_TransactionStatus = 00`; MoMo `resultCode = 0`) | Đơn → `FAILED` (lưu mã lỗi cổng) | VNPay `00` (đã ghi nhận) · MoMo HTTP 2xx |
  | I6 | Đạt hết → trong **một transaction**: đơn `PENDING`/`EXPIRED` → `PAID` (cập nhật có điều kiện, lưu mã giao dịch cổng, `paidAt`); `SUBSCRIPTION` → FR-32; `EXTRA_VISIT` → tạo lượt chăm sóc từ lượt nháp (FR-73), `GET /payments/{id}` từ đây trả `visitId` (R-08). Đơn đang `EXPIRED` mà IPN thành công hợp lệ → **vẫn ghi nhận** `PAID` (tiền đã trừ thật), gắn cờ **`lateIpn`**, kích hoạt / tạo lượt **bình thường**; Admin thấy cờ để đối soát (R-09) | — | VNPay `00` · MoMo HTTP 2xx |

- **Hết hạn đơn:** job `PAYMENT_EXPIRE` tại `expiresAt`: đơn còn `PENDING` → **hỏi trạng thái giao dịch ở cổng** trước;
  cổng báo đã thanh toán → xử lý như IPN thành công; chưa → `EXPIRED` (R-09). `PAYMENT_EXPIRED` đến người dùng qua
  `failureCode` của đơn hoặc tham số `code` của trang trả về → F20: "Đơn thanh toán đã hết hạn. Vui lòng tạo đơn mới."
  Trong hạn, F20 hiện "Bạn có đơn đang chờ thanh toán" + nút "Tiếp tục" (dùng lại `payUrl`).
- **Ngoại lệ khác:** 4a. NCT không thuộc người thân → `FORBIDDEN` · 4b. Gói ngừng bán / dịch vụ bị ẩn → "Gói không còn
  được bán. Vui lòng chọn gói khác." · 4c. Hồ sơ `PENDING_DELETE` → `ELDER_NOT_ACTIVE` · 5a. Người thân đóng trang cổng →
  đơn giữ `PENDING` tới `expiresAt` · 8a. App bị tắt trước khi có kết quả → kết quả báo bằng NOTI ở bước 9.
- **Validate:**

  | Trường | Bắt buộc | Quy tắc | Thông báo lỗi |
  |--------|:-------:|---------|---------------|
  | elderId | Có | NCT có liên kết ACTIVE với người gọi | `FORBIDDEN` |
  | purpose | Có | `SUBSCRIPTION` \| `EXTRA_VISIT` | `VALIDATION_ERROR` |
  | planId | Có nếu `SUBSCRIPTION` | Gói đang bán | "Vui lòng chọn gói" |
  | `visit` (lượt nháp) | Có nếu `EXTRA_VISIT` | Như FR-70 (ngày, buổi, dịch vụ, ghi chú); lưu kèm đơn, **chưa** tạo lượt (QT-33, R-08) | theo FR-70 |
  | provider | Có | `VNPAY` \| `MOMO` | "Vui lòng chọn cổng thanh toán" |
  | Điều khoản Premium | Có (lần đầu) | Tick | (khóa nút Thanh toán) |

- **Quy tắc:** QT-18, QT-19, QT-20. Khóa bí mật cổng chỉ ở backend (NFR-11); app không bao giờ tự kết luận thanh toán thành công.
- **AC:**
  - Given đơn `SUBSCRIPTION` 6 tháng, 500.000 đ, `PENDING` — When nhận IPN VNPay chữ ký đúng, `vnp_Amount = 50000000`,
    mã 00 — Then đơn `PAID`, `premiumUntil` cộng 6 tháng (QT-21), phản hồi `RspCode 00`.
  - Given cùng IPN đó gửi lại 3 lần (kể cả đồng thời) — Then chỉ **1** lần cộng hạn; các lần sau phản hồi `02`, nhật ký có
    `PAYMENT_ALREADY_PROCESSED`.
  - Given IPN có chữ ký sai — Then đơn vẫn `PENDING`, phản hồi `97`.
  - Given IPN chữ ký đúng nhưng `amount` = 1.000 đ cho đơn 500.000 đ — Then đơn `FAILED`, gói **không** đổi, phản hồi `04`.
  - Given trình duyệt quay về return URL báo thành công nhưng chưa có IPN — Then gói **chưa** mở khóa, F20 hiện "Đang chờ…".
  - Given đơn tạo 10:00, CFG-31 = 15, không có IPN, cổng báo chưa thanh toán — Then 10:15 đơn `EXPIRED`, F20 hiện "Đơn
    thanh toán đã hết hạn". Given IPN thành công hợp lệ tới lúc 10:20 cho đơn đó — Then đơn `PAID`, `lateIpn = true`,
    Premium được kích hoạt.

#### FR-32 — Kích hoạt, gia hạn & hết hạn Premium
- **Tác nhân:** hệ thống (sau IPN hợp lệ; jobs `PREMIUM_REMIND`, `PREMIUM_EXPIRE`).
- **Kích hoạt (Free → Premium):** tạo `subscriptions` `ACTIVE` (từ `paidAt` tới `paidAt + số tháng`); `elders.plan =
  PREMIUM`, `premiumUntil` = cuối kỳ; máy NCT nhận cấu hình mới (push dữ liệu im lặng + `GET /elder/me`) ≤ 1 phút: bật
  mục vòng tay ở E06, SOS chuyển sang gọi CFG-19. Tạo việc chờ cho Admin ở CMS: **"Cấp vòng tay"** (FR-40) và **"Phân
  công NV/CV"** (FR-82). NOTI mọi người thân "{NCT} đã được nâng cấp Premium đến dd/MM/yyyy. Trung tâm sẽ liên hệ giao vòng tay."
  Hồ sơ đã từng Premium (dữ liệu cũ còn) → dữ liệu hiện lại (QT-17).
- **Gia hạn khi còn hạn:** `premiumUntil` mới theo **QT-21** (cộng dồn từ hạn hiện tại); tạo `subscriptions` cho kỳ mới.
  Không gián đoạn dịch vụ, không đổi phân công, vòng tay.
- **Nhắc gia hạn:** job `PREMIUM_REMIND` tại mỗi mốc CFG-20 trước `premiumUntil` (mặc định 7 ngày, 1 ngày) → NOTI mọi
  người thân "Gói Premium của {NCT} hết hạn ngày dd/MM/yyyy. Gia hạn để trung tâm tiếp tục theo dõi." (mở F19). Mỗi mốc
  gửi **1 lần**; đã gia hạn qua mốc → bỏ. Mốc đã qua lúc kích hoạt → bỏ mốc đó.
- **Hết hạn:** job `PREMIUM_EXPIRE` tại `premiumUntil` (kiểm tra lại `premiumUntil` lúc chạy, vì có thể vừa gia hạn) →
  `plan = FREE`, `subscriptions` `EXPIRED` và áp dụng **QT-22**:
  - Máy NCT dừng thu & gửi chỉ số (server từ chối `POST /elder/vitals` bằng `PREMIUM_REQUIRED`); E04 ẩn trạng thái vòng; SOS về gọi liên hệ ưu tiên.
  - Mục Premium trên app hiện khóa 🔒 (hồ sơ sức khỏe, thẻ y tế, báo cáo, chỉ số, chăm sóc tại nhà); **dữ liệu giữ nguyên**.
  - Gỡ phân công NV/CV (lưu lịch sử); báo cáo tuần `DRAFT` chưa phát hành bị **hủy** (không phát hành, không tự phát
    hành sau 72 giờ — R-16); báo cáo đã `PUBLISHED` giữ nguyên.
  - Vòng tay chuyển vào danh sách **"Cần thu hồi"** ở C10 (Admin thu hồi — FR-40).
  - Lượt chăm sóc `REQUESTED`/`SCHEDULED` → `CANCELLED` lý do "Hết hạn Premium", **không** tính lượt; lượt trả phí → danh sách chờ hoàn tiền (QT-33).
  - Ca sự cố đang mở **tiếp tục** tới khi NV đóng; sự kiện mới đi **luồng Free** (chuông lặp tới người thân).
  - NOTI mọi người thân "Gói Premium của {NCT} đã hết hạn. {NCT} chuyển về gói Free."
- **AC:** Given `premiumUntil` = 10/12/2026 10:00 — When thanh toán gói 6 tháng ngày 03/12 — Then `premiumUntil` =
  10/06/2027 10:00. Given đã hết hạn 10/12 — When thanh toán gói 1 tháng lúc 15/12 09:00 — Then `premiumUntil` = 15/01/2027
  09:00. Given `premiumUntil` 31/01, mua 1 tháng khi còn hạn — Then hạn mới 28/02 (hoặc 29/02 năm nhuận). Given NCT hết
  hạn có ca `IN_PROGRESS` — Then ca vẫn xử lý và đóng được; sự kiện ngã mới sau đó báo chuông lặp tới người thân.

#### FR-33 — Lịch sử giao dịch
- **App (F21):** danh sách giao dịch của NCT (mọi người thân ACTIVE xem được — `GET /elders/{id}/payments`), mới nhất
  trước: thời điểm, mục đích (Gói Premium x tháng / Lượt chăm sóc ngày …), số tiền, cổng, trạng thái (`PENDING` / `PAID`
  / `FAILED` / `EXPIRED`), mã giao dịch cổng, người thanh toán, trạng thái hoàn tiền (`REFUNDED_MANUAL` → "Đã hoàn").
- **CMS:** Admin xem toàn bộ giao dịch ở C09 (FR-83).
- **AC:** Given lượt chăm sóc trả phí bị hủy và Admin đã đánh dấu hoàn — Then F21 hiện nhãn "Đã hoàn" cho giao dịch đó.

### M6 — Vòng tay & chỉ số

#### FR-40 — Cấp & ghép vòng tay
- **Tác nhân / Tiền / Hậu:** Admin (CMS C10); người thân thao tác trên **máy NCT** (E06 → E07) / NCT **Premium**, máy NCT
  đã gắn, Bluetooth bật / *Thành công:* vòng `PAIRED`, kết nối `CONNECTED`, máy NCT bắt đầu thu chỉ số.
- **Phần A — Cấp vòng (Admin, C10):**

  | # | Admin | Hệ thống | Dữ liệu |
  |---|-------|----------|---------|
  | A1 | Từ việc chờ "Cấp vòng tay" hoặc C10 → chọn vòng `IN_STOCK` → "Gán cho NCT" → chọn NCT Premium | `POST /admin/bands/{id}/assign {elderId}`: kiểm tra vòng `IN_STOCK`, NCT Premium, NCT chưa có vòng (QT-26) → `ASSIGNED` | U: bands |
  | A2 | Giao vòng cho gia đình (ngoài hệ thống) | NOTI mọi người thân "Vòng tay {mã} đã được cấp cho {NCT}. Hãy ghép vòng trên điện thoại của {NCT} (Cài đặt → Kết nối vòng tay)." | — |

  - Ngoại lệ: vòng không `IN_STOCK` → `BAND_NOT_IN_STOCK` "Vòng tay không còn trong kho." · NCT Free → `PREMIUM_REQUIRED`
    · NCT đã có vòng `ASSIGNED`/`PAIRED` → `BAND_ALREADY_ASSIGNED` "NCT đã có vòng tay {mã}. Hãy thu hồi vòng cũ trước." (R-18).
- **Phần B — Ghép trên máy NCT (E07):**

  | # | Người thân (trên máy NCT) | Hệ thống | Dữ liệu |
  |---|---------------------------|----------|---------|
  | B1 | Đeo vòng vào cổ tay NCT; E04 → giữ bánh răng 3 giây → PIN → "Kết nối vòng tay" | Quét BLE **30 giây** tìm thiết bị quảng bá dịch vụ ElderCare; đọc `deviceCode`; liệt kê mã + cường độ tín hiệu; vòng có mã khớp mã được gán đứng đầu, nhãn "Vòng của {NCT}" | — |
  | B2 | Chọn vòng | Kết nối GATT, đọc `deviceCode` → `POST /elder/band/pair {deviceCode}` | — |
  | B3 | — | Server: NCT có vòng `ASSIGNED`/`PAIRED` và mã khớp → `PAIRED` (lưu địa chỉ BLE, thời điểm ghép) | U: bands |
  | B4 | — | Ghi đặc tính `config` (CFG-09, CFG-10) xuống vòng — lặp lại **mỗi lần kết nối** (R-03); bật notify nhịp tim, SpO2, pin, `wornState`, `fallAlert`, `activity` (R-02); nhận số đo đầu tiên ≤ 30 giây → E07 "Đã kết nối — nhịp tim {x}, SpO2 {y}%"; NOTI người thân "Đã kết nối vòng tay cho {NCT}" | `PUT /elder/band-status` |

  - Ngoại lệ: B1a. Không tìm thấy trong 30 giây → "Không tìm thấy vòng tay. Hãy kiểm tra vòng đã bật, đã sạc và ở gần
    điện thoại." + "Quét lại" · B3a. NCT chưa được gán vòng → `BAND_NOT_ASSIGNED` "Người cao tuổi chưa được cấp vòng tay.
    Vui lòng liên hệ trung tâm." · B3b. Mã không khớp → `BAND_CODE_MISMATCH` "Vòng tay này không phải vòng được cấp cho
    {NCT} (mã đúng: {mã})." · B4a. `wornState` = chưa đeo → "Hãy đeo vòng sát cổ tay." · B4b. Không nhận số đo trong 30
    giây → "Không đọc được chỉ số. Hãy đeo sát cổ tay và thử lại." · NCT Free → E06 không có mục này; API trả `PREMIUM_REQUIRED`.
  - Đổi máy NCT (FR-04 B5b) → ghép lại vòng cũ trên máy mới (cùng mã), vòng giữ `PAIRED`.
- **Phần C — Thu hồi / hỏng (Admin):** vòng trong danh sách "Cần thu hồi" (hết hạn, xóa hồ sơ) hoặc đổi vòng → Admin
  nhận lại vòng (ngoài hệ thống) → `POST /admin/bands/{id}/recover` → `RECOVERED`, gỡ khỏi NCT, máy NCT ngắt kết nối (≤ 1
  phút). Kiểm tra, sạc xong → Admin chuyển `RECOVERED → IN_STOCK` (`PATCH /admin/bands/{id}`). Vòng hỏng → `BROKEN` (lý do bắt buộc).
- **Trạng thái `bands.status`:**

  | Nguồn | Sự kiện | Điều kiện | Đích |
  |-------|---------|-----------|------|
  | — | Admin nhập kho (FR-84) | Mã chưa tồn tại | IN_STOCK |
  | IN_STOCK | Gán cho NCT | NCT Premium, chưa có vòng | ASSIGNED |
  | ASSIGNED | Ghép thành công | Mã khớp | PAIRED |
  | ASSIGNED / PAIRED | Thu hồi | — | RECOVERED |
  | RECOVERED | Kiểm tra xong | — | IN_STOCK |
  | Mọi trạng thái trừ BROKEN | Báo hỏng | Có lý do | BROKEN |

- **AC:** Given vòng EC-000123 gán cho NCT X — When ghép vòng EC-000456 trên máy X — Then `BAND_CODE_MISMATCH`. Given vòng
  `ASSIGNED` cho X — When gán tiếp cho Y — Then `BAND_NOT_IN_STOCK`.

#### FR-41 — Thu thập & xem nhịp tim, SpO2
- **Thu thập (dịch vụ nền máy NCT, liên tục):** giữ kết nối BLE; mất kết nối → tự kết nối lại mỗi 30 giây. Mẫu hợp lệ:
  nhịp tim 30–220 lần/phút, SpO2 70–100 %, `wornState` = đang đeo; mẫu ngoài miền hoặc khi không đeo bị **bỏ qua**.
  Mỗi **1 phút** tổng hợp: nhịp tim trung bình/min/max, SpO2 trung bình/min, số mẫu, tỷ lệ thời gian đeo, pin, và
  **phút có vận động** (`active` — có/không, do vòng tính từ MPU6050 và gửi qua đặc tính `activity` mỗi phút — R-02).
- **Gửi lên server (R-10):** `POST /elder/vitals` **luôn** gửi lô theo phút với các bản ghi phút đã chốt. Khi **có người
  đang xem** chỉ số trực tiếp (F22, C02, C05 — server đặt cờ "đang xem" cho NCT, hết hạn 60 giây, gia hạn mỗi lần xem làm
  mới; phản hồi trả `liveWatch = true`), máy NCT gửi thêm **giá trị mới nhất mỗi 5 giây** (`latest`, cùng endpoint) cho
  tới khi cờ hết hạn → đạt trễ ≤ 10 giây (NFR-04). Mất mạng → đệm **24 giờ** (mã hóa), gửi bù khi có mạng.
- **Lưu trữ:** `vitals_minute` giữ CFG-17 ngày (job `PURGE`); job `VITALS_ROLLUP` mỗi giờ tổng hợp `vitals_hour`
  (trung bình, min, max) giữ tới khi xóa hồ sơ.
- **Xem — người thân (F22):** giá trị hiện tại nhịp tim + SpO2 (app hỏi `GET /elders/{id}/vitals/live` mỗi 5 giây khi
  màn đang mở), thời điểm đo cuối, trạng thái vòng (`CONNECTED` / `DISCONNECTED` / `NOT_WORN` / `LOW_BATTERY`), pin %;
  biểu đồ 24 giờ (theo phút), 7 / 30 ngày (theo giờ: trung bình + dải min–max), vạch ngưỡng CFG-12/13
  (`GET /elders/{id}/vitals?metric&from&to&res`).
- **Xem — CMS:** NV (C02, C04, C05), CV (C05) xem giá trị và biểu đồ theo **QT-29**; Admin chỉ thấy trạng thái kết nối,
  pin, lần nhận dữ liệu cuối (FR-84).
- NCT Free → F22 hiện khóa 🔒 → F19.
- **AC:** Given máy NCT mất mạng 2 giờ — When có mạng lại — Then biểu đồ người thân có đủ dữ liệu theo phút của 2 giờ đó.
  Given người thân mở F22 — Then giá trị hiện tại trễ ≤ 10 giây so với lúc vòng đo.

#### FR-42 — Phát hiện chỉ số bất thường & ngã từ vòng tay
- **Tác nhân / Tiền / Hậu:** dịch vụ nền máy NCT; backend / NCT Premium, vòng `PAIRED` / *Thành công:* sự kiện `VITALS`
  hoặc `FALL/BAND` ở `COUNTDOWN` → FR-13 → ca sự cố (Premium).
- **A. Chỉ số bất thường — đánh giá trên máy NCT** (QT-23, chạy cả khi mất mạng), mỗi 5 giây trên cửa sổ trượt:

  | Chỉ số | Điều kiện (QT-24) | `detail` |
  |--------|-------------------|----------|
  | Nhịp tim thấp | ≥ 90 % mẫu hợp lệ trong CFG-11 phút < min CFG-12 (mặc định 45) | `{metric: HR, value, direction: LOW}` |
  | Nhịp tim cao | ≥ 90 % mẫu hợp lệ trong CFG-11 phút > max CFG-12 (mặc định 130) | `{metric: HR, value, direction: HIGH}` |
  | SpO2 thấp | ≥ 90 % mẫu hợp lệ trong CFG-11 phút < CFG-13 (mặc định 90 %) | `{metric: SPO2, value, direction: LOW}` |

  Điều kiện chung: mẫu hợp lệ phủ ≥ 80 % cửa sổ, không khoảng trống > 15 giây. `value` = giá trị trung bình 30 giây cuối.
  - **Luồng:** đạt điều kiện → E05 "Tôi ổn" cục bộ ngay → `POST /elder/events {type: VITALS, source: BAND, detail,
    series10m}` → server kiểm tra **QT-25** → tạo `COUNTDOWN` → FR-13 (Premium: ca sự cố, nhãn CHỈ SỐ).
  - Nhịp tim và SpO2 cùng bất thường → **1 sự kiện**, `detail` theo chỉ số đạt điều kiện trước; chỉ số kia ghi vào ghi chú sự kiện.
  - Ngưỡng đổi trên CMS (FR-87) → máy NCT áp dụng ≤ 5 phút (đồng bộ `GET /elder/me`).
- **B. Ngã từ vòng tay:** vòng tự phát hiện va đập > CFG-09 + nằm yên CFG-10 → notify `fallAlert` → máy NCT `POST
  /elder/events {type: FALL, source: BAND}` → gộp theo **QT-08** với ngã điện thoại/camera → FR-13. CFG-09/10 trên vòng
  do máy NCT ghi qua đặc tính `config` mỗi lần kết nối (R-03); đổi CFG trên CMS → áp dụng ở lần đồng bộ/kết nối kế tiếp.
- **Ngoại lệ:**
  - A1. Đang có `VITALS` mở hoặc chưa qua CFG-14 → server không tạo mới, trả sự kiện hiện có; máy NCT đóng E05 cục bộ
    và không đánh giá lại tới hết CFG-14.
  - A2. Máy NCT mất mạng → E05 cục bộ; bấm "Tôi ổn" → hủy trước khi gửi (ghi lại để thống kê); không bấm → xử lý như
    FR-12 2a (giới hạn đã biết — OQ-03).
  - A3. NCT không còn Premium (vừa hết hạn) → server trả `PREMIUM_REQUIRED`, máy NCT dừng đánh giá khi đồng bộ cấu hình.
  - A4. Vòng `NOT_WORN` / mất kết nối → không đủ mẫu → không đánh giá (cảnh báo theo FR-43).
- **AC:** Given ngưỡng mặc định — When mô phỏng nhịp tim 140 liên tục 2 phút — Then E05 hiện ≤ 5 giây sau mốc 2 phút;
  không bấm → sau CFG-01 ca `WAITING` loại CHỈ SỐ xuất hiện ở C03. Given nhịp 140 trong 1 phút rồi về 90 — Then không tạo
  sự kiện. Given SpO2 88 % liên tục 2 phút — Then sự kiện `VITALS` `{SPO2, LOW}`. Given sự kiện `VITALS` tạo 10:00, ca
  đóng 10:03, bất thường lại lúc 10:05 (CFG-14 = 10) — Then không tạo sự kiện tới 10:10. Given vòng báo `fallAlert` 20
  giây sau khi điện thoại đã tạo `FALL/PHONE` — Then 1 sự kiện, nguồn [PHONE, BAND].

#### FR-43 — Cảnh báo vòng tay mất kết nối / không đeo / pin yếu
- Máy NCT báo mọi lần đổi trạng thái (`PUT /elder/band-status`); job `BAND_CHECK` phát hiện máy NCT ngừng gửi dữ liệu.

  | Trạng thái | Điều kiện | NOTI người thân |
  |-----------|-----------|-----------------|
  | `DISCONNECTED` | Mất kết nối BLE **hoặc** server không nhận dữ liệu từ máy NCT ≥ CFG-15 phút | "Vòng tay của {NCT} mất kết nối từ hh:mm (có thể ở xa điện thoại, hết pin hoặc điện thoại tắt)." |
  | `NOT_WORN` | `wornState` = không đeo ≥ CFG-15 phút | "{NCT} có thể đã tháo vòng tay từ hh:mm." |
  | `LOW_BATTERY` | Pin ≤ CFG-16 | "Vòng tay của {NCT} sắp hết pin ({x}%). Hãy sạc vòng." — tối đa 1 lần/ngày |
  | `CONNECTED` | Trở lại bình thường sau 1 trong 3 trạng thái trên | "Vòng tay của {NCT} đã hoạt động lại." |

- Một NOTI cho mỗi lần chuyển trạng thái. Đồng thời: socket `band.status` → C02 (NV phụ trách thấy cảnh báo), C10 (Admin);
  E04 biểu tượng vòng đổi đỏ. Không tạo sự kiện/ca (không phải sự cố).
- **AC:** Given CFG-15 = 10 — When tháo vòng lúc 10:00 — Then NOTI "có thể đã tháo vòng" trong khoảng 10:10–10:11, chỉ 1
  lần; đeo lại → NOTI "đã hoạt động lại".

### M7 — Trung tâm theo dõi & xử lý sự cố

#### FR-50 — Ca trực & bảng theo dõi realtime
- **Tác nhân:** NV (`STAFF`). **Màn hình:** C02 (Admin xem được, chỉ đọc).
- **Ca trực:** nút **"Bắt đầu trực"** / **"Kết thúc trực"** (`PUT /admin/me/duty`) → `onDuty` true/false, lưu
  `duty_shifts` (bắt đầu, kết thúc). Chỉ NV đang trực nhận **cảnh báo CMS** ca mới (âm thanh + thông báo trình duyệt) và
  được nhận ca (QT-27). Thanh trên cùng CMS hiện số NV đang trực.
  - Kết thúc trực khi còn ca mình đang xử lý (`IN_PROGRESS`/`DISPATCHED`/`ON_SITE`) → từ chối `STAFF_HAS_OPEN_CASES`
    "Bạn còn {n} ca đang xử lý. Hãy đóng ca trước khi kết thúc trực." v1.0 không có chuyển ca giữa NV (R-17).
  - Phiên CMS của NV đang trực không hết hạn do không thao tác (QT-03); đăng xuất / phiên hết hạn khi không còn ca đang
    xử lý → `onDuty = false` tự động.
  - Không có NV nào đang trực → C03 và màn Admin hiện banner đỏ "Không có nhân viên nào đang trực"; ca vẫn vào hàng chờ
    và leo thang theo FR-55.
- **Bảng theo dõi (C02 — `GET /admin/monitor/elders` + socket `vitals.tick`, `band.status`, `elder.status`, `case.*`):**
  danh sách NCT **Premium**; mặc định lọc **"NCT tôi phụ trách"** (`mine=true`), chuyển được sang "Tất cả NCT Premium".
  CV dùng cùng API (`GET /admin/monitor/elders?mine=true`) cho tab **"NCT phụ trách"** trong C06 (R-19). Mỗi dòng: tên,
  tuổi, khu vực; máy NCT (trực tuyến / lần hoạt động cuối, quyền thiếu); vòng tay (trạng thái, pin); **nhịp tim, SpO2 hiện
  tại** (chỉ hiện giá trị khi được phép theo QT-29, ngược lại "—"); camera (số online / tổng, tạm dừng); ca đang mở (trạng
  thái, thời gian). Sắp xếp: có ca mở → có cảnh báo (chỉ số gần ngưỡng/ngoài ngưỡng, vòng/camera mất kết nối) → theo tên.
  Cập nhật ≤ 10 giây không cần tải lại trang; mất socket → tự làm mới mỗi 10 giây.
- **AC:** Given NV A chưa bắt đầu trực — Then A không nhận âm báo ca mới và không nhận ca được. Given vòng của NCT do A
  phụ trách mất kết nối — Then ≤ 10 giây dòng NCT trên C02 của A chuyển cảnh báo đỏ.

#### FR-51 — Hàng chờ & nhận ca sự cố
- **Tác nhân / Tiền / Hậu:** NV đang trực / ca `WAITING` hoặc `ESCALATED` / *Thành công:* ca `IN_PROGRESS`, người xử lý =
  NV. **Màn hình:** C03 (Admin xem, không nhận).
- **Tạo ca (từ FR-13 3P, FR-20 3P, FR-42):** `incident_cases` `WAITING`: mã ca, NCT, sự kiện gốc, loại (NGÃ / CHỈ SỐ /
  SOS), nguồn, thời điểm tạo, NV/CV phụ trách → phát `case.created` tới mọi phiên CMS ≤ **5 giây**; NV đang trực: âm báo
  lặp mỗi 30 giây tới khi ca được nhận.
- **Hàng chờ (C03 — `GET /admin/cases?status&mine`):** nhóm 1 — ca `ESCALATED` rồi `WAITING`, **cũ nhất trước**; nhóm 2 —
  ca mình đang xử lý. Mỗi dòng: thời gian chờ (đồng hồ chạy), NCT, tuổi, loại, nguồn, khu vực, nhãn **"Của tôi"** (NV phụ
  trách = mình), trạng thái; ca mở quá CFG-25 phút chưa đóng → **tô đỏ**; `ESCALATED` → nhãn "ĐÃ LEO THANG".
- **Nhận ca:** bấm **"Nhận ca"** (`POST /admin/cases/{id}/take`) → kiểm tra (QT-27):

  | # | Kiểm tra | Không đạt |
  |---|----------|-----------|
  | 1 | Vai trò `STAFF` | `FORBIDDEN` |
  | 2 | `onDuty = true` | `NOT_ON_DUTY` "Bạn cần bắt đầu ca trực để nhận ca." |
  | 3 | Ca chưa `CLOSED` | `CASE_CLOSED` "Ca đã được đóng." |
  | 4 | Cập nhật có điều kiện `status ∈ {WAITING, ESCALATED}` → `IN_PROGRESS`, `handlerId`, `takenAt` | `CASE_TAKEN` "Ca đã được {tên} nhận lúc hh:mm:ss." |

  Thành công → hủy job `CASE_ESCALATE` (nếu chưa chạy); ca đang `ESCALATED` → **dừng chuông** ở người thân (hủy
  `ALARM_REPEAT`, F15 đang mở tự tắt chuông — R-11); phát
  `case.updated`; **PRIORITY** mọi người thân "Nhân viên {tên} đã tiếp nhận sự cố của {NCT}."; máy NCT E04/E05 "Nhân viên
  {tên} đang xử lý, sẽ gọi cho bạn."; mở C04.
- Một NV có thể xử lý nhiều ca cùng lúc. Bất kỳ NV đang trực nào cũng nhận được mọi ca (không ưu tiên NV phụ trách — QT-31).
- **AC:** Given 2 NV đang trực cùng bấm "Nhận ca" cho 1 ca — Then đúng 1 người thành công (`IN_PROGRESS`), người kia nhận
  `CASE_TAKEN`. Given hết "Tôi ổn" của NCT Premium — Then ca hiện ở C03 của mọi NV đang trực ≤ 5 giây.

#### FR-52 — Xử lý ca sự cố (gọi, xem hồ sơ/camera, ghi tiến trình, đóng ca)
- **Tác nhân / Tiền / Hậu:** NV **người xử lý** của ca / ca `IN_PROGRESS` / `DISPATCHED` / `ON_SITE` / *Thành công:* ca
  `CLOSED` có kết quả. Người khác (NV khác, Admin) xem C04 **chỉ đọc**; CV được nhờ xem ở chế độ tư vấn (FR-54). **Màn hình:** C04.
- **Nội dung C04 (`GET /admin/cases/{id}`):** đầu trang — NCT, tuổi, giới tính, địa chỉ + mở bản đồ, khu vực, gói, NV/CV
  phụ trách; **dòng tiến trình** (sự kiện, các nguồn, "Tôi ổn", leo thang, người thân xác nhận, ghi chú, tư vấn, điều đội);
  **Thẻ y tế** (FR-61); hồ sơ sức khỏe tóm tắt (FR-60); chỉ số 10 phút gần nhất + trực tiếp (nếu có vòng); ảnh/clip sự
  kiện; vị trí GPS (SOS); nút **"Xem camera trực tiếp"** (FR-16); **SĐT đầy đủ** NCT, người thân, liên hệ SOS (để gọi
  bằng điện thoại ngoài hệ thống; mỗi lần mở xem SĐT đầy đủ ghi nhật ký). Mở C04 = 1 lượt xem dữ liệu sức khỏe (FR-89).
- **Hành động của người xử lý:**

  | Hành động | API | Hiệu ứng |
  |-----------|-----|----------|
  | Ghi tiến trình | `POST /admin/cases/{id}/notes` | Thêm dòng tiến trình; mẫu nhanh: "Đã gọi NCT — không nghe máy", "Đã gọi NCT — NCT trả lời ổn", "Đã gọi người thân {tên}", "Đã gọi 115"; cờ **"Chỉ nội bộ"** (mặc định tắt — dòng hiện cho người thân, FR-56) |
  | Nhờ chuyên viên | `POST /admin/cases/{id}/consult` | FR-54 |
  | Điều đội | `POST /admin/cases/{id}/dispatches` | FR-53 |
  | Xem camera | `POST /admin/cases/{id}/live-sessions` | FR-16 (QT-30) |
  | Tạo lượt chăm sóc sau sự cố | `POST /admin/elders/{id}/home-visits` | FR-72 (`origin CENTER`, gắn `caseId`) |
  | Đóng ca | `POST /admin/cases/{id}/close` | Xem dưới |

- **Đóng ca:** chọn **kết quả** (6 mã `outcome`) + (tùy chọn) **lý do chi tiết** từ danh mục `CASE_OUTCOME` (FR-86 — chỉ
  là lý do phụ thuộc 1 mã `outcome`, R-14) + nhập **tóm tắt** (`closeNote`) → kiểm tra mọi lượt điều đội đã `DONE`/`CANCELLED` → `CLOSED`,
  `closedAt`, `outcome`; phát `case.updated`; NOTI (PRIORITY) mọi người thân "Sự cố của {NCT} đã được xử lý xong: {kết
  quả}."; máy NCT xóa dòng "người hỗ trợ"; hủy mọi job còn treo (leo thang, lặp chuông); phiên xem camera của NV bị cắt.
- **Validate:**

  | Trường | Bắt buộc | Quy tắc | Thông báo lỗi |
  |--------|:-------:|---------|---------------|
  | Ghi chú tiến trình | Có | 1–1000 ký tự | "Nội dung từ 1–1000 ký tự" |
  | Kết quả (`outcome`) | Có | `FALSE_ALARM` · `SUPPORTED_REMOTE` · `SUPPORTED_ON_SITE` · `HOSPITAL_TRANSFER` · `CALLED_115` · `OTHER` | "Vui lòng chọn kết quả" |
  | Lý do chi tiết (`outcomeDetailId`) | Không | Mục `CASE_OUTCOME` đang hiển thị, thuộc đúng `outcome` đã chọn | "Lý do không thuộc kết quả đã chọn" |
  | Tóm tắt (`closeNote`) | Có | 10–1000 ký tự; `HOSPITAL_TRANSFER` → ghi rõ nơi chuyển đến trong tóm tắt | "Tóm tắt từ 10–1000 ký tự" |
  | Kết quả `SUPPORTED_ON_SITE` | — | Phải có ≥ 1 lượt điều đội từng `ARRIVED` | "Chưa có đội nào tới nơi" |
  | Lượt điều đội | — | Không còn lượt `CALLED`/`EN_ROUTE`/`ARRIVED` | "Còn {n} lượt điều đội chưa kết thúc" |

- **Ngoại lệ:** thao tác của người không phải người xử lý → `FORBIDDEN` · thao tác trên ca đã đóng → `CASE_CLOSED` · ca
  mở quá CFG-25 phút → C03, C04 tô đỏ, Admin thấy ở C03.
- **Bảng trạng thái `incident_cases.status`:**

  | Nguồn | Sự kiện | Điều kiện | Đích |
  |-------|---------|-----------|------|
  | — | Hết "Tôi ổn" / SOS (Premium) | NCT không có ca mở (QT-12) | WAITING |
  | WAITING | Quá CFG-18 chưa ai nhận (FR-55) | — | ESCALATED |
  | WAITING / ESCALATED | NV nhận ca (FR-51) | QT-27 | IN_PROGRESS |
  | WAITING / ESCALATED | NCT hủy SOS (FR-20 4b) | Ca chỉ gồm SOS đó | CLOSED (`FALSE_ALARM`, hệ thống) |
  | IN_PROGRESS | Tạo lượt điều đội đầu tiên (FR-53) | — | DISPATCHED |
  | DISPATCHED | Một lượt điều đội `ARRIVED` | — | ON_SITE |
  | DISPATCHED | Mọi lượt điều đội `CANCELLED` | — | IN_PROGRESS |
  | IN_PROGRESS / DISPATCHED / ON_SITE | Đóng ca | Validate đạt | CLOSED |

- **AC:** Given ca `IN_PROGRESS` — When NV ghi tiến trình không đánh dấu nội bộ — Then dòng xuất hiện trên F16 của người
  thân ≤ 5 giây. Given còn 1 lượt điều đội `EN_ROUTE` — When đóng ca — Then bị từ chối "Còn 1 lượt điều đội chưa kết
  thúc". Given NV B (không phải người xử lý) mở C04 — Then mọi nút hành động bị vô hiệu, API trả `FORBIDDEN`.

#### FR-53 — Điều đội hiện trường
- **Tác nhân:** NV người xử lý ca. **Màn hình:** C04 (khối "Điều đội").
- **Luồng chính:**

  | # | NV | Hệ thống | Dữ liệu |
  |---|----|----------|---------|
  | 1 | "Điều đội" | Danh sách đội hiện trường `ACTIVE` (FR-85; NV được **đọc** `GET /admin/field-teams` — R-19): đội `RESPONSE` cùng khu vực NCT đứng đầu, rồi `RESPONSE` khu vực khác, rồi `CARE`; mỗi đội: tên, loại, khu vực, SĐT, số lượt đang đi | R: field_teams |
  | 2 | Gọi điện cho đội (ngoài hệ thống), chọn đội, nhập giờ dự kiến tới, ghi chú | `POST /admin/cases/{id}/dispatches` → lượt `CALLED`; ca `IN_PROGRESS` → `DISPATCHED`; dòng tiến trình + PRIORITY người thân "Trung tâm đã điều {tên đội} tới nhà {NCT}, dự kiến hh:mm."; máy NCT E04/E05 "Người hỗ trợ đang đến" | C: dispatches; U: incident_cases |
  | 3 | Cập nhật theo điện thoại của đội: **Đang đến** → **Đã tới** → **Hoàn tất** | `PATCH /admin/dispatches/{id}`: `CALLED → EN_ROUTE → ARRIVED → DONE`; `ARRIVED` → ca `ON_SITE`, PRIORITY người thân "{tên đội} đã tới nhà {NCT} lúc hh:mm", máy NCT "Người hỗ trợ đã tới" | U: dispatches, incident_cases |
  | 3' | Hủy lượt (đội không đi được, không cần nữa) | `CALLED`/`EN_ROUTE`/`ARRIVED` → `CANCELLED` (lý do bắt buộc); mọi lượt đều hủy → ca về `IN_PROGRESS` | U: dispatches |

- **Validate:** đội bắt buộc, `ACTIVE` → "Vui lòng chọn đội" · giờ dự kiến tới (không bắt buộc) > hiện tại, ≤ hiện tại + 24
  giờ → "Giờ dự kiến không hợp lệ" · ghi chú ≤ 500 · lý do hủy 5–200 → "Lý do hủy từ 5–200 ký tự" · chuyển trạng thái chỉ
  đi tới (không lùi), sai → `VALIDATION_ERROR` "Không thể chuyển sang trạng thái này".
- Nhiều lượt điều đội cho một ca được phép (vd đội xử lý + đội chăm sóc). Gọi 115 **không** phải lượt điều đội — NV ghi
  tiến trình và có thể đóng ca với `CALLED_115`.
- **AC:** Given ca `IN_PROGRESS` — When tạo lượt điều đội — Then ca `DISPATCHED`, người thân nhận PRIORITY có tên đội và
  giờ dự kiến. Given lượt `EN_ROUTE` → `ARRIVED` — Then ca `ON_SITE`, máy NCT đọc "Người hỗ trợ đã tới".

#### FR-54 — Hỗ trợ của chuyên viên y tế trong ca sự cố
- **Tác nhân:** NV người xử lý (nhờ); CV (tư vấn). **Màn hình:** C04 (CV ở chế độ tư vấn).
- **Luồng:** NV bấm "Nhờ chuyên viên" (`POST /admin/cases/{id}/consult {specialistId, message}`) — mặc định CV phụ
  trách của NCT, chọn được CV `ACTIVE` khác; lời nhắn 5–500 ký tự bắt buộc → cảnh báo CMS tới CV "Ca {mã} — NV {tên} cần
  hỗ trợ: {lời nhắn}" (âm thanh, lặp mỗi 60 giây tới khi CV mở) → CV mở C04 ở **chế độ tư vấn**: xem mọi dữ liệu như NV
  (quyền tạm theo QT-29 trong khi ca mở), **không** nhận/đóng ca, **không** điều đội, **không** xem camera (R-15) → CV
  ghi **tư vấn** (`POST /admin/cases/{id}/advice`, 1–2000 ký tự) → dòng tiến trình + cảnh báo CMS tới NV người xử lý.
  Người thân **không** thấy nội dung tư vấn, chỉ thấy dòng "Chuyên viên đã tư vấn" trên F16; NV quyết định chuyển lời
  qua ghi tiến trình.
- Ca `CLOSED` → quyền tạm của CV hết (trừ khi CV là phụ trách). Nhờ nhiều CV / nhiều lần được phép.
- **Ngoại lệ:** CV không phải người được nhờ gọi `advice` → `FORBIDDEN` · ca đã đóng → `CASE_CLOSED`.
- **AC:** Given CV C không phụ trách NCT X, được nhờ trong ca của X — Then C xem được hồ sơ sức khỏe X trong lúc ca mở;
  sau khi ca đóng, `GET /admin/elders/{X}/health-profile` của C trả `FORBIDDEN`.

#### FR-55 — Leo thang khi không ai nhận ca
- **Tác nhân:** hệ thống (job `CASE_ESCALATE`); người thân; Admin.
- **Luồng chính:**

  | # | Hệ thống / Người dùng | Hành vi | Dữ liệu |
  |---|----------------------|---------|---------|
  | 1 | Hệ thống | Lúc tạo ca hẹn job tại `createdAt + CFG-18` (CFG-18 đọc **lúc tạo ca**) | C: jobs |
  | 2 | Hệ thống | Job chạy: ca còn `WAITING` → `ESCALATED`, `escalatedAt` (QT-28); ca đã nhận/đóng → bỏ qua | U: incident_cases |
  | 3 | Hệ thống | (a) **ALARM tới mọi người thân** như FR-21 (nội dung kèm "Trung tâm chưa tiếp nhận"), lặp mỗi CFG-02 phút; (b) **cảnh báo CMS tới mọi Admin** đang đăng nhập "Ca {mã} của {NCT} chưa có nhân viên nhận sau {CFG-18} phút" + tô đỏ ở C03; (c) âm báo tăng cường ở C03 của mọi NV đang trực; (d) dòng tiến trình "Đã leo thang" | C: alarm_deliveries |
  | 4 | Người thân | Bấm **"TÔI ĐÃ BIẾT"** trên F15 (`POST /events/{id}/ack`) → **dừng chuông với mọi người thân** (QT-15), NOTI người thân khác "{Tên} đã biết sự cố của {NCT}"; dòng tiến trình "Người thân {tên} đã xác nhận"; ca **vẫn `ESCALATED`** chờ NV nhận và đóng | U: incident_cases |
  | 5 | NV | Nhận ca (FR-51) → `IN_PROGRESS`; nếu chuông còn lặp → **dừng chuông** ở mọi người thân (R-11); PRIORITY người thân "Nhân viên {tên} đã tiếp nhận" | U: incident_cases |

- **Ngoại lệ:** 2a. Không có người thân ACTIVE → bỏ (a); cảnh báo Admin ghi thêm "KHÔNG CÓ NGƯỜI THÂN NHẬN". 4a. Hai
  người thân bấm gần cùng lúc → QT-15 (`EVENT_ALREADY_ACK`). 4b. Người thân xác nhận **không** làm ca ngừng chờ — Admin vẫn
  thấy ca leo thang tới khi có NV nhận. \*. Admin **không** nhận ca được; Admin gọi điện cho NV / người thân ngoài hệ thống.
- **AC:** Given CFG-18 = 2, ca tạo 10:00:00 — Then 10:02:00 ± 5 giây ca `ESCALATED`, mọi máy người thân đổ chuông, Admin
  thấy cảnh báo. When người thân A bấm "TÔI ĐÃ BIẾT" lúc 10:03 — Then chuông dừng ở mọi máy; 10:07 không có lần lặp; ca vẫn
  ở C03 nhãn "ĐÃ LEO THANG". When NV nhận lúc 10:08 — Then `IN_PROGRESS`. Given ca được nhận lúc 10:01:30 — Then không bao
  giờ leo thang, người thân không đổ chuông.

#### FR-56 — Người thân theo dõi tiến trình ca sự cố
- **Tác nhân:** người thân của NCT Premium. **Màn hình:** F16 (mở từ PRIORITY, F09, F17).
- **Nội dung (`GET /cases/{id}` + socket `case.updated`):** thanh bước **Đang chờ trung tâm → (Đã leo thang) → NV {tên}
  đang xử lý → Đã điều {đội} (dự kiến hh:mm) → Đội đã tới → Đã xử lý xong: {kết quả}**; dòng tiến trình gồm sự kiện, nguồn,
  ghi chú **không nội bộ** của NV, dòng "Chuyên viên đã tư vấn" (không có nội dung), lượt điều đội (tên đội, loại, giờ dự kiến, trạng thái — **không** hiện SĐT đội); ảnh
  /clip, vị trí GPS. Nút **"Gọi {NCT}"**, **"Gọi trung tâm"** (CFG-19), **"Gọi 115"**, **"Thẻ y tế"**, **"Xem trực tiếp"**
  (FR-16), **"Xem clip"**.
- **Realtime (R-07):** màn đang mở → kết nối Socket.IO namespace **`/family`** (cùng đường dẫn kết nối với CMS), vào
  phòng của ca, nhận `case.updated`, hiển thị ≤ 5 giây; mất socket → `GET /cases/{id}` mỗi 10 giây. Mỗi lần đổi trạng
  thái ca → PRIORITY, chạm mở thẳng F16 (không chuông lặp, trừ leo thang — FR-55, R-20).
- Người thân **không** đóng ca và không thao tác trên ca (trừ "TÔI ĐÃ BIẾT" khi leo thang).
- **AC:** Given NV đổi lượt điều đội sang `ARRIVED` — Then F16 đang mở hiện "Đội đã tới" ≤ 5 giây và người thân nhận
  PRIORITY. Given NV ghi chú "Chỉ nội bộ" — Then F16 không hiện dòng đó.

### M8 — Sức khỏe

#### FR-60 — Hồ sơ sức khỏe
- **Tác nhân:** người thân (sửa toàn bộ — F23), CV phụ trách (sửa — C05, `PUT /admin/elders/{id}/health-profile`), NV
  và CV đang tư vấn (chỉ xem, QT-29). Admin không xem. Chỉ NCT **Premium** (Free → `PREMIUM_REQUIRED`; dữ liệu cũ giữ nguyên).
- **Thông tin cá nhân** (họ tên, ngày sinh, giới tính, SĐT, địa chỉ, khu vực, ảnh) thuộc hồ sơ NCT (FR-04, sửa ở F28,
  mọi gói). **Hồ sơ sức khỏe** gồm:

  | Trường | Bắt buộc | Quy tắc | Thông báo lỗi |
  |--------|:-------:|---------|---------------|
  | Nhóm máu (`bloodType`) | Không | A+, A−, B+, B−, AB+, AB−, O+, O−, Chưa rõ (mặc định Chưa rõ) | — |
  | Bệnh nền (`chronicDiseases`) | Không | ≤ 20 mục × 2–100 ký tự, không trùng; gợi ý chọn nhanh từ danh mục bệnh nền (FR-86) | "Mỗi bệnh nền 2–100 ký tự, tối đa 20 mục" |
  | Tiền sử (`history`) | Không | ≤ 1000 ký tự | "Tối đa 1000 ký tự" |
  | Dị ứng (`allergies` / `noKnownAllergy`) | Không | ≤ 20 mục × 2–100 ký tự; hoặc chọn "Không có dị ứng đã biết" (loại trừ nhau) | "Mỗi dị ứng 2–100 ký tự, tối đa 20 mục" |
  | Thuốc đang dùng (`medicationsNote`) | Không | **Chữ tự do** ≤ 500 ký tự — chỉ để tham khảo khi cấp cứu (R-24) | "Tối đa 500 ký tự" |
  | Số thẻ BHYT | Không | 2 chữ in hoa + 13 chữ số (BR-27) | "Số thẻ BHYT gồm 2 chữ cái và 13 chữ số" |
  | Khả năng vận động (`mobility`) | Không | ≤ 500 ký tự (vd "Đi lại cần gậy") | "Tối đa 500 ký tự" |
  | Ghi chú khẩn cấp (`emergencyNote`) | Không | ≤ 500 ký tự — lưu ý cho người xử lý sự cố, đội hiện trường | "Tối đa 500 ký tự" |

- Lưu **lịch sử thay đổi** (ai — người thân/CV, khi nào, trường nào, giá trị cũ). Sửa đồng thời: kiểm tra `version` — người lưu
  sau với phiên bản cũ nhận `VALIDATION_ERROR` "Hồ sơ vừa được người khác cập nhật", tải lại rồi sửa tiếp. Mỗi lần CV/NV
  mở hồ sơ ghi nhật ký (FR-89).
- Hồ sơ **"đủ mục"** = nhóm máu ≠ "Chưa rõ" **và** đã khai bệnh nền (hoặc "Không có") **và** đã khai dị ứng (hoặc "Không
  có dị ứng đã biết"). Chưa đủ → F09 hiện nhắc "Hoàn thiện hồ sơ sức khỏe để trung tâm xử lý sự cố tốt hơn".
- **AC:** Given CV không phụ trách NCT X, không có ca mở — When gọi `GET /admin/elders/{X}/health-profile` — Then
  `FORBIDDEN`. Given NV phụ trách X — When `PUT` hồ sơ — Then `FORBIDDEN` (NV chỉ xem).

#### FR-61 — Thẻ y tế khẩn cấp
- Chỉ đọc, tự tổng hợp (`GET /elders/{id}/card`); NCT **Premium**. Mở bằng **1 chạm** từ F15 (khi leo thang), F16, F09
  (F24) và C04. Nội dung: ảnh, họ tên, tuổi, giới tính, nhóm máu, bệnh nền, **dị ứng (chữ đỏ)**, thuốc đang dùng (chữ
  tự do — R-24), khả năng vận động, ghi chú khẩn cấp, BHYT, địa chỉ, SĐT NCT, liên hệ SOS, số tổng đài (CFG-19), NV phụ
  trách, nhịp tim + SpO2 gần nhất (thời điểm đo).
- App lưu đệm **mã hóa** trên máy người thân để mở khi mạng yếu (cập nhật mỗi khi hồ sơ đổi). Nút **"Hiển thị cho nhân
  viên cấp cứu"** — chữ lớn toàn màn hình (không gửi file ra ngoài). Chặn chụp màn hình (NFR-19).
- **AC:** Given F16 đang mở — When bấm "Thẻ y tế" — Then thẻ mở (tổng ≤ 2 thao tác từ thông báo) với đủ dị ứng, nhóm máu,
  bệnh nền; khi máy người thân mất mạng vẫn mở được bản đệm gần nhất.

#### FR-62 — Báo cáo sức khỏe tuần tự động
- **Tác nhân:** hệ thống (job `WEEKLY_REPORT` tại **CFG-30**, mặc định Thứ Hai 07:00). **Áp dụng:** mọi NCT có gói
  **Premium tại thời điểm chạy**. Kỳ báo cáo: tuần trước, Thứ Hai 00:00 → Chủ nhật 23:59:59 (UTC+7); NCT chỉ Premium một
  phần tuần → chỉ tính phần Premium, ghi "Dữ liệu từ dd/MM".
- **Nội dung & công thức** (từ `vitals_minute`, `events`, `incident_cases`):

  | Mục | Chỉ số | Cách tính |
  |-----|--------|-----------|
  | Nhịp tim | Trung bình, thấp nhất, cao nhất; trung bình theo ngày (biểu đồ) | Trên các phút có dữ liệu hợp lệ |
  | SpO2 | Trung bình, thấp nhất; % thời gian < CFG-13 | Số phút có trung bình < CFG-13 / số phút có dữ liệu × 100 |
  | Thời gian đeo | Giờ đeo / tuần, % so với thời gian Premium trong kỳ; theo ngày | Tổng tỷ lệ đeo (`worn`) của các phút × 1 phút |
  | Vận động | **Phút vận động trung bình / ngày** và theo ngày | Số phút `vitals_minute.active = true` (vòng tính từ MPU6050, đặc tính `activity` — R-02) / số ngày có dữ liệu |
  | Sự cố | Số sự kiện theo loại (NGÃ / CHỈ SỐ / SOS) và kết quả; số ca; số lần leo thang | Theo thời điểm tạo trong kỳ |
  | Số lần vượt ngưỡng | Số **đoạn** liên tục ≥ 1 phút có giá trị trung bình phút ngoài ngưỡng CFG-12/13 (kể cả chưa đủ CFG-11 để thành sự kiện) | Đếm theo từng chỉ số |
  | So sánh | Chênh lệch % so với tuần trước cho nhịp tim TB, SpO2 TB, giờ đeo | — |

  Thời gian đeo < 20 % → báo cáo gắn nhãn **"Dữ liệu không đủ để đánh giá"**.
- **Hậu điều kiện:** `weekly_reports` `DRAFT`, gán CV phụ trách hiện tại; cảnh báo CMS tới CV "Có {n} báo cáo tuần chờ
  nhận xét". NCT chưa có CV phụ trách → báo cáo vào nhóm "Chưa có chuyên viên" ở C06 và việc chờ "Phân công" của Admin.
  Người thân **chưa** thấy bản `DRAFT` (QT-34).
- **Xem:** người thân — F25 (`GET /elders/{id}/weekly-reports`, chỉ `PUBLISHED`, mới nhất trước); NV/CV — C05, C06 theo QT-29.
- **AC:** Given NCT Premium có dữ liệu cả tuần — Then Thứ Hai 07:00 ± 5 phút có báo cáo `DRAFT` với các chỉ số đúng công
  thức trên bộ dữ liệu mẫu. Given NCT Free lúc 07:00 — Then không sinh báo cáo. Given NCT đeo vòng 10 giờ cả tuần — Then
  nhãn "Dữ liệu không đủ để đánh giá".

#### FR-63 — Nhận xét & phát hành báo cáo của chuyên viên
- **Tác nhân / Tiền / Hậu:** CV phụ trách / báo cáo `DRAFT` / *Thành công:* `PUBLISHED`, người thân nhận NOTI. **Màn hình:** C06.
- **Luồng chính:**

  | # | CV | Hệ thống | Dữ liệu |
  |---|----|----------|---------|
  | 1 | Mở C06 (`GET /admin/weekly-reports?status=DRAFT&mine=true`) | Danh sách báo cáo chờ nhận xét của NCT mình phụ trách, cũ nhất trước | R: weekly_reports |
  | 2 | Mở báo cáo | Chỉ số, biểu đồ, danh sách sự cố trong tuần, liên kết C05 (hồ sơ sức khỏe, chỉ số chi tiết) | — |
  | 3 | Viết **Nhận xét** + **Khuyến nghị**; lưu nháp nhiều lần (`PUT /admin/weekly-reports/{id}/comment`) | Validate, lưu | U: weekly_reports |
  | 4 | (Tùy chọn) "Đề xuất chăm sóc tại nhà" | Mở form tạo lượt `origin CENTER` (FR-72) gắn `reportId` | C: home_visits |
  | 5 | "Phát hành" (`POST /admin/weekly-reports/{id}/publish`) | Kiểm tra có nhận xét → `PUBLISHED`, `publishedAt`, người phát hành; NOTI mọi người thân "Báo cáo sức khỏe tuần dd/MM–dd/MM của {NCT} đã có nhận xét của chuyên viên." (mở F25) | U: weekly_reports |

- **Validate:** Nhận xét bắt buộc 10–2000 ký tự → "Nhận xét từ 10–2000 ký tự" · Khuyến nghị ≤ 10 mục × ≤ 300 ký tự →
  "Mỗi khuyến nghị tối đa 300 ký tự, tối đa 10 mục".
- **Ngoại lệ:** CV không phải phụ trách → `FORBIDDEN` · sửa/phát hành bản đã `PUBLISHED` → `REPORT_ALREADY_PUBLISHED` "Báo
  cáo đã phát hành, không thể sửa." · đổi CV phụ trách → báo cáo `DRAFT` chuyển sang CV mới (giữ nháp nhận xét).
- **Tự phát hành (R-16):** báo cáo còn `DRAFT` sau **72 giờ** kể từ lúc sinh → hệ thống tự chuyển `PUBLISHED` với nhận xét
  "Chưa có nhận xét của chuyên viên" (người phát hành = hệ thống), NOTI người thân như bước 5; cảnh báo CMS tới Admin để
  nhắc CV. NCT hết Premium khi báo cáo còn `DRAFT` → báo cáo bị hủy (FR-32).
- **Danh sách NCT phụ trách của CV:** tab "NCT phụ trách" trong C06 (`GET /admin/monitor/elders?mine=true` — R-19) → mở C05.
- **Quy tắc:** QT-34.
- **AC:** Given báo cáo `PUBLISHED` — When CV gọi `PUT .../comment` — Then `REPORT_ALREADY_PUBLISHED`. Given phát hành —
  Then mọi người thân nhận NOTI và thấy báo cáo ở F25 cùng nhận xét, khuyến nghị. Given báo cáo sinh Thứ Hai 07:00 chưa
  được nhận xét — Then Thứ Năm 07:00 (± 5 phút) báo cáo `PUBLISHED` với dòng "Chưa có nhận xét của chuyên viên".

### M9 — Chăm sóc tại nhà

#### FR-70 — Đặt lịch chăm sóc tại nhà
- **Tác nhân / Tiền / Hậu:** người thân / NCT **Premium** ACTIVE / *Thành công:* `home_visits` `REQUESTED`, `origin
  FAMILY` (miễn phí: `paid = false`; hết hạn mức → mua lượt — FR-73). **Màn hình:** F26 → F27.
- **Luồng chính:**

  | # | Người thân | Hệ thống | Dữ liệu |
  |---|-----------|----------|---------|
  | 1 | F26 | Danh sách lượt (sắp tới / đã qua) + **hạn mức tháng này**: "Còn {x}/{CFG-27} lượt miễn phí tháng MM" (`GET /elders/{id}/home-visit-quota`) | R: home_visits |
  | 2 | "Đặt lịch" → F27: chọn ngày, buổi, dịch vụ (`GET /home-visit-services`), ghi chú, kiểm tra địa chỉ | Validate | R: catalog_items |
  | 3 | "Đặt lịch" (`POST /elders/{id}/home-visits`) | Còn lượt miễn phí trong **tháng của ngày hẹn** (QT-32) → tạo `REQUESTED`, `paid = false`; NOTI người thân khác; cảnh báo CMS tới NV phụ trách; F26 cập nhật hạn mức | C: home_visits |
  | 3' | — | Hết lượt → `VISIT_QUOTA_EXCEEDED` kèm giá lượt thêm của dịch vụ → F27: "Đã dùng hết {CFG-27} lượt miễn phí tháng MM. Lượt thêm: {giá} đ." + nút "Thanh toán" → FR-73 | — |

- **Validate:**

  | Trường | Bắt buộc | Quy tắc | Thông báo lỗi |
  |--------|:-------:|---------|---------------|
  | Ngày | Có | Giờ bắt đầu buổi ≥ hiện tại + CFG-28; ≤ hôm nay + 60 ngày | `VISIT_LEAD_TIME` "Vui lòng đặt trước ít nhất {CFG-28} giờ" / "Chỉ đặt trước tối đa 60 ngày" |
  | Buổi | Có | Sáng (08:00–12:00) \| Chiều (13:00–17:00) | "Vui lòng chọn buổi" |
  | Dịch vụ | Có | Mục danh mục dịch vụ chăm sóc đang hiển thị (FR-86) | "Vui lòng chọn dịch vụ" |
  | Ghi chú | Không | ≤ 500 ký tự | "Tối đa 500 ký tự" |
  | Địa chỉ | Có | 5–255 ký tự, mặc định địa chỉ hồ sơ NCT | "Địa chỉ từ 5–255 ký tự" |
  | Trùng buổi | — | NCT chưa có lượt chưa hủy cùng ngày + buổi | `VISIT_SESSION_DUPLICATE` "{NCT} đã có lịch chăm sóc buổi này" (R-18) |

- **Đặt từng lượt** (ngày + buổi Sáng/Chiều + dịch vụ + ghi chú), **không** có lịch lặp; xa nhất **60 ngày** (R-05).
- **AC:** Given CFG-27 = 2, NCT đã có 2 lượt miễn phí tháng 12 — When đặt lượt ngày 20/12 — Then `VISIT_QUOTA_EXCEEDED`
  kèm giá. When đặt lượt ngày 05/01 — Then thành công (tính hạn mức tháng 1). Given bây giờ 10:00 thứ Hai, CFG-28 = 24 —
  When đặt buổi Sáng thứ Ba (08:00) — Then `VISIT_LEAD_TIME`.

#### FR-71 — Xếp lịch & phân công người đi
- **Tác nhân:** NV (mọi NV, không cần đang trực). **Màn hình:** C07 (`GET /admin/home-visits?status&from&to`).
- **Luồng:** C07 hiện lượt `REQUESTED` (sớm nhất trước) và lịch theo ngày; lọc trạng thái, khoảng ngày, khu vực, "của tôi"
  (NCT mình phụ trách) → mở lượt → chọn **đội `CARE`** `ACTIVE` (cùng khu vực đứng đầu) + **giờ đến dự kiến** trong buổi →
  `PATCH /admin/home-visits/{id}` → `SCHEDULED` → NOTI mọi người thân "Lịch chăm sóc dd/MM ({buổi}): {tên đội} sẽ đến
  khoảng hh:mm." Đổi đội/giờ khi còn `SCHEDULED` được (NOTI lại).
- **Validate:** đội bắt buộc, `ACTIVE` · giờ dự kiến thuộc buổi đã đặt → "Giờ đến phải trong buổi {Sáng/Chiều}" · đội đã
  có lượt khác trùng ±1 giờ → **cảnh báo** "Đội {tên} đã có lịch lúc hh:mm" (vẫn cho lưu).
- **AC:** Given lượt `REQUESTED` buổi Chiều — When NV chọn giờ 09:00 — Then bị từ chối. Given xếp hợp lệ — Then người thân
  nhận NOTI có tên đội và giờ.

#### FR-72 — Thực hiện, hoàn tất & hủy lượt chăm sóc
- **Thực hiện (NV, C07):** `SCHEDULED → IN_PROGRESS` (đội báo đã tới) → `COMPLETED` với **kết quả** (10–2000 ký tự, bắt
  buộc: việc đã làm, tình trạng NCT, đề xuất) → NOTI người thân "Đã hoàn tất chăm sóc {NCT} ngày dd/MM." F26 hiện kết quả.
  Kết quả cho thấy bất thường → NV ghi tiến trình/đề xuất, có thể nhờ CV xem (ngoài luồng ca).
- **Người thân hủy (F26, `POST /home-visits/{id}/cancel`):** khi `REQUESTED`/`SCHEDULED` **và** còn ≥ CFG-29 giờ trước giờ
  bắt đầu buổi → `CANCELLED`, lý do ≤ 200 (không bắt buộc): lượt miễn phí **hoàn lại hạn mức**; lượt trả phí → danh sách
  chờ hoàn tiền của Admin (QT-33). **Hủy muộn** (còn < CFG-29 giờ — R-04): lần gọi đầu trả `VISIT_CANCEL_TOO_LATE` "Hủy
  lúc này sẽ không được hoàn lượt/tiền. Vẫn hủy?" → người thân xác nhận mất lượt → gọi lại với `acceptForfeit: true` →
  `CANCELLED`, `quotaForfeited = true`: lượt miễn phí **vẫn tính đã dùng**, lượt trả phí **không hoàn tiền**.
- **Trung tâm hủy (NV, C07):** bất kỳ lúc nào trước `COMPLETED`; chọn **loại lý do** + lý do 5–500 ký tự:

  | Loại lý do | Lượt miễn phí | Lượt trả phí |
  |-----------|---------------|--------------|
  | Trung tâm không sắp xếp được / sự cố từ trung tâm | Không tính lượt | Chờ hoàn tiền (QT-33) |
  | Người thân hủy muộn (qua điện thoại) / NCT vắng nhà | **Tính lượt** | Không hoàn tiền |

- **Lượt do trung tâm tạo (`POST /admin/elders/{id}/home-visits`, NV hoặc CV):** từ ca sự cố (FR-52) hoặc báo cáo tuần
  (FR-63): `origin CENTER`, `paid = false`, **không** tính hạn mức, **không** áp dụng CFG-28; gắn `caseId`/`reportId`; NV
  có thể xếp luôn (`SCHEDULED`); NOTI người thân "Trung tâm đã tạo lịch chăm sóc {NCT} ngày dd/MM (miễn phí)."
- **Trạng thái `home_visits.status`:**

  | Nguồn | Sự kiện | Điều kiện | Đích |
  |-------|---------|-----------|------|
  | — | Người thân đặt (FR-70) / IPN lượt trả phí (FR-73) / trung tâm tạo | — | REQUESTED |
  | REQUESTED | NV xếp đội + giờ | — | SCHEDULED |
  | SCHEDULED | Đội đã tới | — | IN_PROGRESS |
  | IN_PROGRESS | Ghi kết quả | Kết quả hợp lệ | COMPLETED |
  | REQUESTED / SCHEDULED | Người thân hủy | ≥ CFG-29 giờ trước buổi | CANCELLED |
  | REQUESTED / SCHEDULED | Người thân hủy muộn | < CFG-29 giờ, có `acceptForfeit: true` (R-04) | CANCELLED (`quotaForfeited`) |
  | REQUESTED / SCHEDULED / IN_PROGRESS | Trung tâm hủy | Có loại lý do | CANCELLED |
  | REQUESTED / SCHEDULED | Hết hạn Premium / xóa hồ sơ (QT-22) | — | CANCELLED (không tính lượt) |

- **AC:** Given lượt miễn phí Sáng 15/12 (08:00), CFG-29 = 12 — When người thân hủy lúc 19:00 ngày 14/12 — Then
  `CANCELLED`, hạn mức tháng 12 tăng lại 1. When hủy lúc 21:00 ngày 14/12 — Then `VISIT_CANCEL_TOO_LATE`; When gửi lại
  với `acceptForfeit: true` — Then `CANCELLED`, hạn mức tháng 12 **không** tăng lại.

#### FR-73 — Hạn mức lượt miễn phí & lượt trả phí
- **Hạn mức:** `GET /elders/{id}/home-visit-quota?month` trả `{month, freePerMonth (= CFG-27), used, remaining}` theo **QT-32**. CFG-27 đổi
  → áp dụng ngay cho tháng hiện tại và các tháng sau (còn lại không âm). NCT không Premium → hạn mức 0.
- **Mua lượt thêm:** từ 3' FR-70 → F20 với `purpose = EXTRA_VISIT`, số tiền = **giá lượt thêm của dịch vụ** đã chọn (chụp
  giá — QT-20); `POST /payments` gửi **lượt nháp** `visit {serviceId, scheduledDate, slot, note}` (không có `visitId`),
  lưu kèm đơn → FR-31 (R-08). IPN hợp lệ → trong cùng transaction tạo `home_visits` `REQUESTED`, `paid = true`, gắn
  `paymentId` (QT-33); `GET /payments/{id}` trả `visitId` của lượt vừa tạo → NOTI người thân "Đã đặt lượt chăm sóc ngày dd/MM (trả phí)". IPN lặp → không tạo
  lượt thứ hai (QT-19). Ngày đã đặt trở nên vi phạm CFG-28 trong lúc thanh toán → vẫn tạo lượt, NV liên hệ sắp xếp lại.
- **Hoàn tiền:** không tự động (D-38). Lượt trả phí bị hủy theo quy tắc hoàn tiền → giao dịch vào danh sách "Chờ hoàn
  tiền" ở C09 → Admin hoàn ngoài hệ thống rồi đánh dấu `REFUNDED_MANUAL` (FR-83); F21 hiện "Đã hoàn".
- **AC:** Given IPN `EXTRA_VISIT` hợp lệ gửi 2 lần — Then chỉ 1 lượt `paid = true` được tạo. Given lượt trả phí bị trung
  tâm hủy loại "không sắp xếp được" — Then giao dịch xuất hiện ở "Chờ hoàn tiền".

### M10 — Web CMS quản trị

#### FR-80 — Đăng nhập CMS & quản lý tài khoản nhân sự (3 vai trò)
- **Đăng nhập (C01, mọi vai trò):** **email** (V-EMAIL) + mật khẩu (V-PASS, tối thiểu 10 ký tự) + **mã TOTP 6 số** (bắt
  buộc cho **cả 3 vai trò** — R-06) → `POST /admin/auth/login`. Khóa tạm theo CFG-22/23. Phiên theo QT-03. Tài khoản có cờ bắt buộc đổi mật khẩu → đổi
  trước (FR-03). Sau đăng nhập: **Admin** → C03, **NV** → C02, **CV** → C06; menu chỉ hiện chức năng của vai trò.
- **Ngoại lệ:** sai email/mật khẩu → `AUTH_INVALID` "Email hoặc mật khẩu không đúng" · sai TOTP → `AUTH_TOTP_INVALID` "Mã
  xác thực không đúng." · bị khóa → `AUTH_LOCKED` · sai nhiều lần → `AUTH_TEMP_LOCKED`.
- **Quản lý nhân sự (Admin, C12 — `/admin/cms-users`):**

  | Trường | Bắt buộc | Quy tắc | Thông báo lỗi |
  |--------|:-------:|---------|---------------|
  | Họ tên | Có | V-NAME | V-NAME |
  | Email | Có | V-EMAIL, duy nhất trong `cms_users` | "Email đã được dùng cho tài khoản khác" |
  | SĐT | Có | V-PHONE (để liên lạc khi trực) | V-PHONE |
  | Vai trò | Có | `ADMIN` \| `STAFF` \| `SPECIALIST`; không sửa sau khi tạo (QT-36) | "Vui lòng chọn vai trò" |
  | Chuyên môn (chỉ CV) | Không | ≤ 100 ký tự (vd "Điều dưỡng", "Dinh dưỡng") | "Tối đa 100 ký tự" |

  Tạo → sinh **mật khẩu tạm 12 ký tự** + **mã thiết lập TOTP** hiển thị **một lần**, cờ bắt buộc đổi mật khẩu. **Sửa**
  họ tên, SĐT, chuyên môn. **Đặt lại mật khẩu** (`POST /admin/cms-users/{id}/reset-password`) → mật khẩu tạm mới + mã TOTP
  mới, đăng xuất mọi phiên. **Khóa / mở khóa** (lý do 5–500 khi khóa): đăng xuất mọi phiên, NV → `onDuty = false`.
- **Ngoại lệ quản lý:** khóa Admin cuối cùng → `LAST_ADMIN` "Phải còn ít nhất 1 admin đang hoạt động." · tự khóa mình →
  `FORBIDDEN` · khóa NV còn ca đang xử lý → `STAFF_HAS_OPEN_CASES` "Nhân viên còn {n} ca đang xử lý." (R-17) · khóa NV/CV đang phụ
  trách NCT → cảnh báo "{n} NCT cần phân công lại" + đưa vào việc chờ "Phân công" (vẫn cho khóa).
- Admin đầu tiên tạo bằng công cụ dòng lệnh khi cài đặt. Mọi thao tác ghi nhật ký (FR-89).
- **AC:** Given 2 NV cùng email — Then lần tạo thứ hai bị từ chối. Given tài khoản `SPECIALIST` — When gọi
  `POST /admin/cases/{id}/take` — Then `FORBIDDEN`.

#### FR-81 — Quản lý người dùng & hồ sơ NCT
- **Tab Người thân (C08, `/admin/users`):** họ tên, SĐT (che; tìm được theo SĐT đầy đủ), trạng thái, số NCT theo dõi,
  ngày tạo, đăng nhập cuối; lọc trạng thái. **Khóa** (lý do 5–500): đăng xuất mọi phiên, chặn đăng nhập, ngừng nhận báo
  động (QT-13). **Mở khóa.** **Đặt lại mật khẩu** (FR-03) sau khi xác minh qua điện thoại.
- **Tab Hồ sơ NCT (`/admin/elders`):** họ tên, tuổi, khu vực, trạng thái, **gói + `premiumUntil`**, số người thân, máy
  NCT (đã gắn / lần hoạt động cuối), số camera, mã vòng tay + trạng thái, NV/CV phụ trách — **không** dữ liệu sức khỏe
  (QT-29). Thao tác: **gỡ máy NCT** (vd mất điện thoại — FR-04), **gỡ liên kết người thân** (`LAST_RELATIVE` với người
  cuối), mở phân công (FR-82), gán/thu hồi vòng (FR-40).
- **Việc chờ xử lý** (đầu C08): NCT Premium chưa có vòng / chưa phân công; vòng cần thu hồi; sự kiện Free "KHÔNG CÓ NGƯỜI NHẬN"; giao dịch chờ hoàn tiền.
- **AC:** Given người thân bị khóa khi sự kiện Free của NCT đang ALERTING — Then người đó không nhận lần lặp kế tiếp.

#### FR-82 — Phân công nhân viên & chuyên viên phụ trách
- **Tác nhân:** Admin (C12 tab Phân công, hoặc từ C08). `PUT /admin/elders/{id}/assignment {staffId, specialistId}`.
- **Validate:** NCT **Premium** (`PREMIUM_REQUIRED`) · `staffId` là `STAFF` `ACTIVE` · `specialistId` là `SPECIALIST`
  `ACTIVE` · cả hai bắt buộc → "Vui lòng chọn nhân viên và chuyên viên phụ trách". Danh sách chọn hiện số NCT mỗi người
  đang phụ trách (không giới hạn cứng).
- **Hiệu lực ngay:** quyền dữ liệu (QT-29), nhãn "Của tôi", báo cáo tuần `DRAFT` chuyển cho CV mới; ca đang mở **giữ**
  người xử lý. Thay người → xác nhận "Thay {cũ} bằng {mới}?". Cảnh báo CMS tới người mới/cũ; NOTI người thân "Nhân viên
  phụ trách {NCT}: {tên}; chuyên viên: {tên}." (F09 hiện tên).
- Lịch sử phân công lưu trong `assignments` (từ ngày – đến ngày). Hết hạn Premium → tự gỡ (QT-22).
- **AC:** Given NCT Free — When phân công — Then `PREMIUM_REQUIRED`. Given đổi CV phụ trách từ A sang B — Then A mất quyền
  xem hồ sơ sức khỏe NCT (nếu không có ca tư vấn đang mở), B thấy báo cáo `DRAFT` ở C06.

#### FR-83 — Quản lý gói cước & giao dịch
- **Gói cước (C09, `/admin/plans`):**

  | Trường | Bắt buộc | Quy tắc | Thông báo lỗi |
  |--------|:-------:|---------|---------------|
  | Tên gói | Có | 2–100 ký tự | "Tên gói từ 2–100 ký tự" |
  | Thời hạn | Có | 1 \| 6 \| 12 tháng; mỗi thời hạn tối đa 1 gói đang bán | "Đã có gói đang bán cho thời hạn này" |
  | Giá | Có | V-MONEY | V-MONEY |
  | Mô tả | Không | ≤ 500 ký tự | "Tối đa 500 ký tự" |
  | Trạng thái | Có | Đang bán / Ngừng bán (không xóa gói đã có giao dịch) | — |

  Đổi giá chỉ áp dụng đơn tạo sau (QT-20).
- **Giao dịch (`/admin/payments`):** lọc khoảng ngày, trạng thái, cổng, mục đích; cột: thời điểm, mã đơn, NCT, người trả,
  mục đích, số tiền, cổng, trạng thái, mã giao dịch cổng, cờ "IPN trễ", cảnh báo sai số tiền, trạng thái hoàn. Chi tiết:
  nhật ký IPN (đã che khóa). **Không** có thao tác sửa trạng thái đơn.
- **Đánh dấu đã hoàn tiền** (`POST /admin/payments/{id}/refund-mark`): chỉ đơn `PAID` mục đích `EXTRA_VISIT` có lượt bị hủy
  thuộc diện hoàn (FR-72) → nhập mã/ghi chú hoàn tiền 5–200 ký tự → `refundStatus = REFUNDED_MANUAL`, người đánh dấu, thời
  điểm; NOTI người trả "Đã hoàn {số tiền} cho lượt chăm sóc ngày dd/MM." Đơn không đủ điều kiện → `VALIDATION_ERROR`
  "Giao dịch không thuộc diện hoàn tiền".
- **Đăng ký gói (`/admin/subscriptions`):** NCT, kỳ (từ – đến), trạng thái `ACTIVE`/`EXPIRED`, đơn liên quan.
- **AC:** Given đổi giá gói 1 tháng từ 99.000 đ lên 129.000 đ khi có đơn `PENDING` 99.000 đ — Then IPN 99.000 đ của đơn đó vẫn hợp lệ.

#### FR-84 — Kho vòng tay & giám sát thiết bị (camera, vòng)
- **Kho vòng tay (C10, `/admin/bands`):** thêm vòng: **mã thiết bị** (4–20 ký tự chữ in hoa/số/gạch ngang, duy nhất →
  "Mã thiết bị đã tồn tại"), phiên bản firmware (≤ 20), ghi chú (≤ 200) → `IN_STOCK`. Danh sách: mã, trạng thái
  (`IN_STOCK`/`ASSIGNED`/`PAIRED`/`RECOVERED`/`BROKEN`), NCT, kết nối (`CONNECTED`/`DISCONNECTED`/`NOT_WORN`/`LOW_BATTERY`),
  pin, lần nhận dữ liệu cuối — **không** giá trị chỉ số. Thao tác: gán (FR-40), thu hồi, `RECOVERED → IN_STOCK`, báo hỏng
  (lý do 5–200). Bộ lọc nhanh: "Cần thu hồi" (gán cho NCT Free / hồ sơ đang xóa), "Chưa gán cho NCT Premium mới".
- **Camera (`/admin/cameras`):** tên vị trí, NCT, trạng thái `ONLINE`/`OFFLINE`/`PAUSED`/`DISABLED`, lần nhận khung hình
  cuối, số sự kiện 30 ngày, tỷ lệ báo nhầm. **Không** hiển thị RTSP đầy đủ, mật khẩu, hình ảnh. **Vô hiệu hóa** (lý do bắt
  buộc 5–200) / kích hoạt lại (`PATCH /admin/cameras/{id}`); NOTI người thân.
- **Máy NCT:** lần hoạt động cuối, phiên bản app, quyền còn thiếu (FR-08); dịch vụ AI: lần heartbeat cuối (cảnh báo khi
  quá 2 phút — FR-11).
- **AC:** Given vòng `PAIRED` của NCT vừa hết hạn Premium — Then vòng xuất hiện trong bộ lọc "Cần thu hồi".

#### FR-85 — Quản lý đội hiện trường
- **Tác nhân:** Admin (C11, `/admin/field-teams`). Đội hiện trường **không** đăng nhập, không nhận push (D-32).

  | Trường | Bắt buộc | Quy tắc | Thông báo lỗi |
  |--------|:-------:|---------|---------------|
  | Tên đội / người | Có | 2–100 ký tự | "Tên từ 2–100 ký tự" |
  | SĐT | Có | V-PHONE | V-PHONE |
  | Loại | Có | `RESPONSE` (xử lý sự cố) \| `CARE` (chăm sóc tại nhà) | "Vui lòng chọn loại đội" |
  | Khu vực | Có | ≥ 1 mục danh mục Khu vực | "Chọn ít nhất 1 khu vực" |
  | Ghi chú | Không | ≤ 500 ký tự | "Tối đa 500 ký tự" |
  | Trạng thái | Có | Hoạt động / Ngừng (không xóa đội đã có lượt điều đội/chăm sóc) | — |

- Ngừng đội còn lượt chưa kết thúc → cảnh báo "Đội còn {n} lượt chưa kết thúc" (vẫn cho ngừng; lượt cũ giữ nguyên; đội
  không còn trong danh sách chọn mới).
- **AC:** Given đội ngừng hoạt động — Then không xuất hiện ở danh sách chọn của FR-53, FR-71.

#### FR-86 — Danh mục (dịch vụ chăm sóc, kết quả ca, khu vực)
- **Dịch vụ chăm sóc:** tên 2–100 (duy nhất), mô tả ≤ 500, **giá lượt thêm** (V-MONEY), thời lượng dự kiến 30–240 phút,
  trạng thái Hiển thị / Ẩn. Dùng ở FR-70, FR-73.
- **Kết quả ca (`CASE_OUTCOME`) — lý do chi tiết:** kết quả chính luôn là **6 mã `outcome` cố định** (`FALSE_ALARM`,
  `SUPPORTED_REMOTE`, `SUPPORTED_ON_SITE`, `HOSPITAL_TRANSFER`, `CALLED_115`, `OTHER`) dùng chung cho sự kiện Free và ca
  Premium; danh mục này **chỉ là lý do phụ** (R-14): mỗi mục có tên 2–50 và thuộc đúng 1 mã `outcome`; NV chọn (tùy chọn)
  khi đóng ca ở C04. Không thêm/xóa mã `outcome`.
- **Khu vực:** tên 2–100 (duy nhất; vd "Quận Cầu Giấy"), trạng thái. Dùng cho hồ sơ NCT, đội hiện trường, lọc C02/C03/C07.
- **Bệnh nền (`CHRONIC_DISEASE`):** tên 2–100 (duy nhất) — gợi ý chọn nhanh ở hồ sơ sức khỏe (FR-60, BR-37); hồ sơ vẫn
  nhập được bệnh nền ngoài danh mục.
- Chung: thêm / sửa / ẩn; **không xóa cứng** mục đã dùng; trùng tên → `CATALOG_EXISTS` "Đã tồn tại".
- **AC:** Given ẩn dịch vụ X — Then X không còn ở F27; lượt đã đặt với X giữ nguyên.

#### FR-87 — Cấu hình tham số
- **Tác nhân:** Admin (C14, `GET|PUT /admin/configs`). Danh sách CFG-01..31 (§3.3): giá trị hiện tại, mặc định, miền,
  người sửa cuối. Sửa → validate miền (`CONFIG_OUT_OF_RANGE` "Giá trị phải trong khoảng {min}–{max}"; CFG-19 theo
  V-PHONE hoặc `^(1900|1800)[0-9]{4,6}$`; CFG-20 1–3 mốc 1–30 ngày, không trùng; CFG-30 thứ + HH:mm) → **lý do bắt buộc**
  (5–200) → lưu, ghi `config_history` (`GET /admin/configs/history`). "Khôi phục mặc định" từng tham số.
- **Hiệu lực:** cho sự kiện/ca/đơn/lịch phát sinh **sau** thời điểm lưu (CFG-18 đọc lúc tạo ca; CFG-31 lúc tạo đơn); tham
  số dùng trên máy NCT (CFG-01, 08..13) đồng bộ ≤ 5 phút; CFG-30 áp dụng cho lần chạy kế tiếp.
- **AC:** Given CFG-18 đổi từ 2 sang 5 lúc 10:00 — Then ca tạo 09:59 leo thang lúc 10:01, ca tạo 10:01 leo thang lúc 10:06.

#### FR-88 — Báo cáo thống kê
- **Tác nhân:** Admin (C15, `GET /admin/reports?type&from&to`). Khoảng ngày mặc định 30, tối đa 365.

  | Nhóm | Chỉ số |
  |------|--------|
  | Người dùng | Người thân mới / đang hoạt động; NCT theo gói Free / Premium; số chuyển đổi Free → Premium; số máy NCT đã gắn; vòng đang hoạt động |
  | Doanh thu | Tổng tiền `PAID` theo cổng, mục đích, gói; số đơn `PAID` / `FAILED` / `EXPIRED`; số tiền đã hoàn thủ công |
  | Sự kiện | Theo loại, nguồn; **tỷ lệ báo nhầm** (công thức FR-24) theo nguồn |
  | Ca sự cố | Số ca; **thời gian chờ nhận** TB & P95 (= `takenAt − createdAt`); **tỷ lệ leo thang** (= ca từng `ESCALATED` / tổng ca); thời gian xử lý TB (= `closedAt − takenAt`); theo kết quả; theo NV (số ca nhận, thời gian chờ TB) |
  | Điều đội | Số lượt; thời gian tới nơi TB (= `ARRIVED − CALLED`); theo đội |
  | Chăm sóc tại nhà | Số lượt theo trạng thái, miễn phí / trả phí / trung tâm tạo; theo dịch vụ; tỷ lệ hủy |
  | Báo cáo tuần | Số sinh ra; % phát hành trong 2 ngày; thời gian phát hành TB (= `publishedAt − createdAt`) |
  | Thiết bị | Camera online %; vòng theo trạng thái |

- **Xuất CSV** (`GET /admin/reports/export`) — dữ liệu tổng hợp, không danh tính NCT/người thân (riêng thống kê theo NV
  có tên NV); mỗi lần xuất ghi nhật ký.
- **AC:** Given 4 ca trong kỳ, 1 ca từng `ESCALATED` — Then tỷ lệ leo thang 25,0 %.

#### FR-89 — Nhật ký truy cập dữ liệu
- **Ghi tự động, không sửa/xóa (QT-35)** khi: NV/CV xem hồ sơ sức khỏe, thẻ y tế, chỉ số, báo cáo tuần, ảnh/clip, C04,
  C05; CV được nhờ tư vấn; **xem camera trực tiếp** (người thân và NV — mỗi phiên); xem SĐT đầy đủ; xuất báo cáo; Admin
  khóa/mở, đặt lại mật khẩu, gỡ liên kết/máy NCT, phân công, gán/thu hồi vòng, đổi cấu hình, đổi giá gói, đánh dấu hoàn
  tiền, quản lý nhân sự; CV phát hành báo cáo.
- **Bản ghi:** thời điểm, người thực hiện (id, vai trò), hành động, đối tượng (NCT, loại dữ liệu, id), ngữ cảnh (mã ca nếu
  có), kênh (App / CMS), IP. Admin tra cứu ở C16 (`GET /admin/access-logs`, lọc người, NCT, hành động, ngày); lưu CFG-26 tháng.
- **Người thân** xem **"Ai đã xem hồ sơ của {NCT}"** (F28 → `GET /elders/{id}/access-logs`, 30 ngày gần nhất): tên + vai
  trò người xem (NV/CV/người thân), hành động, thời điểm.
- **AC:** Given NV mở C04 và xem camera của NCT X — Then F28 của người thân X hiện 2 dòng tương ứng với tên NV.

---

## 5. Yêu cầu phi chức năng (NFR)

Quy mô tham chiếu (demo — D-07): 20 hồ sơ NCT (≥ 10 Premium), 50 người thân, 4 NV, 2 CV, 2 Admin, 4 camera đồng thời,
5 vòng tay, 5 đội hiện trường.

| ID | Loại | Yêu cầu đo được | Truy vết |
|----|------|-----------------|----------|
| NFR-01 | Độ trễ báo động (Free) | Kết thúc cú ngã (+ CFG-04 camera / + CFG-10 điện thoại) → tạo sự kiện ≤ **10 giây**; ALERTING → máy người nhận đổ chuông ≤ **10 giây** (P95); **tổng từ lúc ngã tới chuông ≤ 60 giây** với CFG-01 = 30 | BR-06, BR-07, BR-09 |
| NFR-02 | Ca sự cố (Premium) | Hết "Tôi ổn" / SOS → ca hiện ở C03 của mọi NV đang trực ≤ **5 giây** (P95); PRIORITY tới người thân ≤ **10 giây**; cập nhật tiến trình tới F16 ≤ **5 giây** | BR-22, BR-26 |
| NFR-03 | Độ chính xác hẹn giờ | Leo thang đúng **CFG-18 ± 5 giây**; hết "Tôi ổn" đúng CFG-01 ± 2 giây; lặp chuông CFG-02 ± 10 giây; job còn treo khi backend khởi động lại được chạy bù ≤ 30 giây sau khi lên lại | BR-08, BR-09, BR-25 |
| NFR-04 | Chỉ số realtime | Vòng đo → giá trị hiện trên F22 / C02 trễ ≤ **10 giây** khi có người xem; đủ điều kiện QT-24 → E05 hiện ≤ **5 giây**; máy NCT đệm offline ≥ **24 giờ** và gửi bù đủ 100 % | BR-19, BR-20 |
| NFR-05 | Năng lực AI | ≥ **5 khung hình/giây/camera**, **4 camera** đồng thời trên một máy | BR-06 |
| NFR-06 | Độ chính xác ngã camera | Recall ≥ **90 %** (dữ liệu công khai + ≥ 30 video dựng cảnh); báo nhầm ≤ **1 lần/camera/ngày** chạy 24 giờ | BR-06 |
| NFR-07 | Độ chính xác ngã điện thoại / vòng | Recall ≥ **80 %** trên ≥ 20 lần ngã dựng cảnh (máy trong túi quần/áo); báo nhầm ≤ **1 lần/ngày** trong 8 giờ sinh hoạt bình thường (đi, ngồi, nằm, đặt máy) | BR-07, BR-20 |
| NFR-08 | SOS | Giữ đủ 3 giây → bắt đầu gọi ≤ **5 giây**; Free: người thân đổ chuông ≤ **15 giây**; Premium: ca ở C03 ≤ **10 giây** | BR-14 |
| NFR-09 | Pin | Máy NCT (dịch vụ nền gia tốc kế + BLE vòng tay) tiêu thụ ≤ **20 % pin / 24 giờ** trên máy tham chiếu; **vòng tay ≥ 3 ngày / lần sạc** khi đeo liên tục (board nRF52840 SuperMini BLE tiết kiệm pin — R-01) | BR-07, BR-18 |
| NFR-10 | Thanh toán — đúng đắn | IPN xử lý và phản hồi cổng ≤ **5 giây**; **idempotent** — 100 % lần IPN lặp/đồng thời không cộng hạn hoặc tạo lượt lần 2; 0 trường hợp mở khóa khi chưa có IPN hợp lệ (QT-18); trạng thái `PAID` hiện trên app ≤ **10 giây** sau IPN | BR-16, BR-17 |
| NFR-11 | Thanh toán — bảo mật | Khóa bí mật VNPay/MoMo chỉ ở biến môi trường backend (không trong APK, CMS, log, Git); kiểm chữ ký **mọi** IPN và return; so số tiền với đơn; mã đơn không đoán được; không lưu thông tin thẻ/ví; log IPN che trường nhạy cảm; IPN chỉ qua HTTPS | BR-16 |
| NFR-12 | Hiệu năng API & realtime | P95 < **500 ms** với 50 người dùng đồng thời; sự kiện Socket.IO tới CMS ≤ **2 giây** từ lúc phát sinh; mất socket tự kết nối lại ≤ 10 giây | — |
| NFR-13 | Sẵn sàng | Backend, dịch vụ AI, máy chủ xem trực tiếp tự khởi động lại khi lỗi; kiểm tra sức khỏe mỗi 1 phút; AI ngừng > 2 phút → camera OFFLINE + cảnh báo Admin; dịch vụ nền máy NCT tự chạy lại sau khởi động máy | BR-06, BR-12 |
| NFR-14 | Đồng thời | Nhận ca đồng thời không bao giờ có 2 người xử lý (QT-27); xác nhận báo động đồng thời chỉ 1 người thắng (QT-15); kiểm thử với 10 yêu cầu song song | BR-22, BR-10 |
| NFR-15 | Bảo mật truyền tải | HTTPS (TLS ≥ 1.2) và WSS cho mọi kết nối ngoài; không API nào không xác thực ngoài đăng ký, đăng nhập, xin mã QR gắn máy, IPN (xác thực bằng chữ ký) | Ràng buộc |
| NFR-16 | Xác thực máy NCT | Máy NCT xác thực bằng **khóa thiết bị** cấp khi gắn (FR-04), thu hồi được (thay máy, gỡ máy, Admin); `pollToken` chỉ dùng được bởi máy đã xin mã | BR-03 |
| NFR-17 | Bảo mật lưu trữ | Mật khẩu băm có salt; mật khẩu camera, hồ sơ sức khỏe, ảnh/clip, chỉ số **mã hóa khi lưu**; dữ liệu đệm trên máy (chỉ số, thẻ y tế) mã hóa; TOTP secret mã hóa | Ràng buộc |
| NFR-18 | Phân quyền | Mọi API kiểm tra vai trò **và** quan hệ ở server: liên kết người thân (FAM), khóa thiết bị (ELD), vai trò CMS, quyền dữ liệu QT-29 (CMS-H), người xử lý ca, gói (QT-17); sai → `FORBIDDEN` / `PREMIUM_REQUIRED` | BR-13, BR-39 |
| NFR-19 | Lập trình an toàn | Checklist `ST.TIM.ITC.16` (backend, CMS), `TC.CNVTQĐ.CNTT.19` (app): không bí mật trong mã nguồn/APK; **chặn chụp màn hình** ở thẻ y tế, hồ sơ sức khỏe, chỉ số, báo cáo tuần; không log dữ liệu sức khỏe/PII; chống dò: CFG-22/23, ≤ 5 đăng ký/IP/giờ, ≤ 10 lần xin mã QR/IP/giờ, 60 yêu cầu/phút/người dùng, ≤ 15 lô chỉ số/phút/máy NCT | Ràng buộc |
| NFR-20 | Quyền riêng tư | QT-09, QT-29, QT-30; ảnh/clip tự xóa sau CFG-07; chỉ số theo phút tự xóa sau CFG-17; nhật ký CFG-26; FR-07; ảnh/clip/chỉ số không dùng huấn luyện mô hình | BR-13 |
| NFR-21 | Khả dụng | Chế độ NCT: chữ ≥ 24sp, nút ≥ 96dp, tương phản ≥ 7:1, giọng nói tiếng Việt, ≤ 7 màn; NCT dùng được SOS sau ≤ 1 buổi hướng dẫn. Chế độ người thân: chữ ≥ 14sp, tương phản ≥ 4,5:1. CMS: màn hình ≥ 1366 px | BR-05 |
| NFR-22 | Tương thích | Android (bản tối thiểu chốt ở techstack); thử trên Samsung, Xiaomi, Oppo, Vivo; ≥ 2 vòng tay ElderCare; CMS trên Chrome/Edge mới nhất; thanh toán thử trên sandbox VNPay và MoMo | — |
| NFR-23 | Sao lưu | Sao lưu CSDL hàng ngày, giữ 7 bản; khôi phục thử thành công trước demo | — |
| NFR-24 | Ghi vết vận hành | Log kỹ thuật không chứa PII/dữ liệu sức khỏe/khóa bí mật; giữ 30 ngày | Ràng buộc |

## 6. Ràng buộc dữ liệu

### 6.1 Thực thể chính & phân loại

| Module | Thực thể (Mongo) | Nội dung chính | Phân loại | Vòng đời |
|--------|------------------|----------------|-----------|----------|
| auth | NguoiDung `users` | Người thân: SĐT, họ tên, mật khẩu băm, trạng thái | PII | Tới khi xóa tài khoản |
| auth | NhanSuCMS `cms_users` | Email, họ tên, SĐT, vai trò, `onDuty`, TOTP secret 🔒, trạng thái | PII | Khóa, không xóa cứng |
| auth | DongY `consents` | Ai đồng ý, loại (điều khoản, dữ liệu nhạy cảm, miễn trừ, NCT, Premium), phiên bản, thời điểm | PII | Tới khi xóa |
| auth | RefreshToken `refresh_tokens` | Phiên đăng nhập (băm) | Nội bộ | Hết hạn tự xóa |
| elders | HoSoNCT `elders` | Thông tin cá nhân, địa chỉ, khu vực, `status`, `plan`, `premiumUntil` | PII | Tới khi xóa hồ sơ |
| elders | MayNCT `elder_devices` | Khóa thiết bị (băm), PIN (băm), model, lần hoạt động cuối, quyền | Nội bộ | Tới khi gỡ |
| elders | LienKet `elder_links` | Quan hệ NCT – người thân (ngang quyền), trạng thái | PII | Giữ lịch sử |
| elders | MaMoi `invite_codes`, MaGhep `pair_codes` | Mã mời, mã QR gắn máy | Nội bộ | Xóa sau 24 giờ |
| elders | LienHeSOS `sos_contacts` | FR-06 | PII | Tới khi xóa hồ sơ |
| cameras | Camera `cameras` | FR-10 (thông tin đăng nhập 🔒) | **Nhạy cảm** | Tới khi xóa |
| cameras | PhienXemTrucTiep `live_sessions` | Ai xem, camera, ca, thời gian | Nội bộ | 12 tháng |
| events | SuKien `events` | Loại, nguồn, trạng thái, `detail` chỉ số, vị trí, `caseId`, kết quả | **Nhạy cảm** | Tới khi xóa hồ sơ |
| events / files | TepSuKien `files` | Ảnh/clip sự kiện 🔒 | **Nhạy cảm** | CFG-07 |
| events | LuotBaoDong `alarm_deliveries` | Lượt gửi ALARM, kết quả push | Nội bộ | 12 tháng |
| incidents | CaSuCo `incident_cases` | Trạng thái, người xử lý, tiến trình, tư vấn, kết quả | **Nhạy cảm** | Tới khi xóa hồ sơ |
| incidents | DieuDoi `dispatches` | Đội, trạng thái, thời điểm | Nội bộ | Theo ca |
| incidents | DoiHienTruong `field_teams` | Tên, SĐT, loại, khu vực | PII | Ngừng, không xóa cứng |
| incidents | CaTruc `duty_shifts` | NV, bắt đầu, kết thúc | Nội bộ | 12 tháng |
| bands | VongTay `bands` | Mã thiết bị, trạng thái, NCT, kết nối, pin | Nội bộ | Không xóa |
| bands | ChiSoPhut `vitals_minute` *(time-series)* | Nhịp tim, SpO2, tỷ lệ đeo, pin theo phút 🔒 | **Nhạy cảm** | CFG-17 |
| bands | ChiSoGio `vitals_hour` | Tổng hợp theo giờ 🔒 | **Nhạy cảm** | Tới khi xóa hồ sơ |
| billing | GoiCuoc `plans` | Tên, thời hạn, giá | Công khai | Ngừng bán, không xóa |
| billing | DangKyGoi `subscriptions` | NCT, kỳ, trạng thái, đơn | Nội bộ | Giữ khi xóa hồ sơ (ẩn danh) |
| billing | GiaoDich `payments` | Mã đơn, số tiền, cổng, mục đích, trạng thái, mã giao dịch cổng, log IPN (che khóa), hoàn tiền — **không** thông tin thẻ/ví | Nội bộ (tài chính) | Giữ khi xóa hồ sơ (ẩn danh) phục vụ đối soát |
| health | HoSoSucKhoe `health_profiles` | FR-60 + lịch sử thay đổi 🔒 | **Nhạy cảm** | Tới khi xóa hồ sơ |
| health | BaoCaoTuan `weekly_reports` | Chỉ số tổng hợp, nhận xét, khuyến nghị | **Nhạy cảm** | Tới khi xóa hồ sơ |
| homecare | LichChamSoc `home_visits` | Ngày, buổi, dịch vụ, địa chỉ, đội, kết quả, `origin`, `paid` | **Nhạy cảm** (kết quả) | Tới khi xóa hồ sơ |
| admin | DanhMuc `catalog_items` | Dịch vụ chăm sóc (giá), kết quả ca, khu vực | Công khai | Ẩn, không xóa cứng |
| admin | PhanCong `assignments` | NCT – NV – CV, từ – đến | Nội bộ | Giữ lịch sử |
| config | CauHinh `configs`, `config_history` | CFG-01..31, lịch sử | Nội bộ | Giữ lịch sử |
| audit | NhatKyTruyCap `access_logs` | FR-89 | Nội bộ | CFG-26; ẩn danh khi xóa tài khoản |
| jobs | Job `jobs` | Loại job, thời điểm chạy, trạng thái | Nội bộ | Xóa 7 ngày sau khi chạy |
| notifications | ThietBiNhanPush `push_tokens` | Token FCM theo thiết bị | Nội bộ | Tới khi đăng xuất |

### 6.2 Quy tắc dữ liệu
- Không dữ liệu thật trong tài liệu, test, demo; NCT, người thân, nhân sự, đội hiện trường, giao dịch sandbox đều giả lập (A-07).
- Ảnh/clip, chỉ số **không** dùng huấn luyện mô hình; chỉ dùng nhãn kết quả để thống kê.
- Hết Premium: dữ liệu Premium **giữ nguyên**, chỉ khóa truy cập (QT-17, QT-22).
- **Vòng đời trạng thái:** `elders` (FR-04), `elder_links` (`ACTIVE → REVOKED`), `events` (FR-13), `incident_cases` (FR-52),
  `dispatches` (`CALLED → EN_ROUTE → ARRIVED → DONE`, `→ CANCELLED`), `bands` (FR-40) + kết nối (`CONNECTED ⇄
  DISCONNECTED / NOT_WORN / LOW_BATTERY`), `payments` (`PENDING → PAID | FAILED | EXPIRED`; `EXPIRED → PAID` chỉ khi IPN
  trễ hợp lệ; `refundStatus NONE → REFUNDED_MANUAL`), `subscriptions` (`ACTIVE → EXPIRED`), `home_visits` (FR-72),
  `weekly_reports` (`DRAFT → PUBLISHED`; `DRAFT → CANCELLED` khi hết Premium — R-16), `cameras` (`ONLINE ⇄ OFFLINE`, `→ PAUSED → ONLINE`, `→ DISABLED → ONLINE`),
  `cms_users` / `users` (`ACTIVE ⇄ LOCKED`; `users`: `ACTIVE → PENDING_DELETE → DELETED | ACTIVE`).

## 7. Giao diện ngoài

| Giao tiếp | Mục đích | Ràng buộc |
|-----------|----------|-----------|
| **VNPay** (API 2.1.0, sandbox) | Thanh toán gói / lượt | Redirect `payUrl` có `vnp_SecureHash` (HMAC-SHA512, tham số sắp xếp); `vnp_Amount` = số tiền × 100; `vnp_ExpireDate` = hạn đơn (CFG-31); **IPN** `GET /payments/vnpay/ipn` phản hồi JSON `RspCode` (`00` thành công, `01` không có đơn, `02` đã xử lý, `04` sai số tiền, `97` sai chữ ký, `99` lỗi khác); **Return** `GET /payments/vnpay/return` chỉ hiển thị |
| **MoMo** (API v2 `captureWallet`, môi trường test) | Thanh toán gói / lượt | Tạo đơn server-to-server, `signature` HMAC-SHA256; `redirectUrl` (hiển thị) và `ipnUrl` `POST /payments/momo/ipn` (JSON, `resultCode = 0` là thành công); kiểm chữ ký + số tiền như VNPay; phản hồi theo đặc tả MoMo |
| **FCM** | ALARM, PRIORITY, NOTI, push dữ liệu im lặng (đồng bộ cấu hình xuống máy NCT) | Google Play Services; ALARM/PRIORITY dùng ưu tiên cao; ALARM mở màn toàn phần (full-screen intent) |
| **Socket.IO** (đường dẫn kết nối `/admin/ws`) | Namespace **`/admin`**: realtime CMS (`case.created`, `case.updated`, `vitals.tick`, `band.status`, `elder.status`). Namespace **`/family`**: màn tiến trình ca F16 trong app (`case.updated`) — R-07 | Xác thực bằng token phiên; phòng theo vai trò/NCT/ca; REST vẫn là nguồn sự thật, socket chỉ báo làm mới; mất socket → poll REST (`GET /cases/{id}` ở app) |
| **BLE GATT — Vòng tay ElderCare** | Nhịp tim, SpO2, pin, trạng thái đeo, ngã | Kết nối từ máy NCT; xem bảng dưới |
| Camera IP **RTSP** | Đọc luồng cho AI và xem trực tiếp | Máy AI tới được camera trong LAN; mật khẩu camera mã hóa; xem trực tiếp qua máy chủ trung gian xác thực từng phiên (`POST /internal/live-auth`) — không đưa RTSP ra Internet |
| **Trình gọi điện Android** | SOS (gọi thẳng bằng SIM), nút "Gọi" | Không qua server |
| **GPS** Android | Vị trí SOS | Mở bản đồ bằng link tọa độ |
| **Bản đồ** (mở link) | Địa chỉ NCT trên C04, F16 | Mở ứng dụng/trang bản đồ bằng link, không nhúng API trả phí |
| **Chuyển văn bản thành giọng nói** tiếng Việt | Đọc cảnh báo ở Chế độ NCT | Engine có sẵn trên máy; thiếu tiếng Việt → FR-08 hướng dẫn cài |
| **Quét QR** (camera điện thoại) | Gắn máy NCT (F07), nhập mã mời (F08) | — |
| **TOTP** (RFC 6238) | Xác thực 2 lớp CMS | 6 số, 30 giây |

**Vòng tay ElderCare — dịch vụ GATT:**

| Dịch vụ | UUID | Đặc tính | Thuộc tính | Dữ liệu |
|---------|------|----------|-----------|---------|
| Heart Rate | `0x180D` | Heart Rate Measurement `0x2A37` | Notify | Nhịp tim (lần/phút) |
| Pulse Oximeter | `0x1822` | PLX Continuous Measurement `0x2A5F` | Notify | SpO2 (%), nhịp mạch |
| Battery | `0x180F` | Battery Level `0x2A19` | Read, Notify | Pin (%) |
| ElderCare (UUID 128-bit — chốt ở LLD) | — | `deviceCode` | Read | Mã thiết bị (khớp mã Admin gán — QT-26) |
| | | `wornState` | Notify | Đang đeo / không (cảm biến tiếp xúc da MAX30102) |
| | | `fallAlert` | Notify | Vòng tự phát hiện va đập > CFG-09 + nằm yên CFG-10 |
| | | `activity` | Notify (mỗi phút) | Phút vừa qua **có / không vận động** (MPU6050) — R-02 |
| | | `config` | Write | Máy NCT ghi CFG-09, CFG-10 xuống vòng **mỗi lần kết nối** — R-03 |

Phần cứng (R-01): **nRF52840 SuperMini** (BLE tiết kiệm pin, có mạch sạc LiPo) + MAX30102 + MPU6050 chung I2C + pin
LiPo; firmware Arduino core nRF52 (Adafruit Bluefruit) hoặc tương đương. Máy NCT tổng hợp theo phút, đánh giá ngưỡng
CFG-11..13 cục bộ, gửi `POST /elder/vitals` (lô phút luôn luôn + giá trị mới nhất mỗi 5 giây khi có người xem — R-10;
offline đệm 24 giờ). Linh kiện tham khảo `vong-tay-linh-kien.html` ở gốc dự án.

## 8. Truy vết

| BR | FR | BR | FR | BR | FR |
|----|----|----|----|----|----|
| BR-01 | 02, 04, 09 | BR-14 | 20, 06; NFR-08 | BR-27 | 60, 61 |
| BR-02 | 01, 02, 03, 07 | BR-15 | 30, 32 | BR-28 | 62, 63 |
| BR-03 | 04, 07; NFR-16 | BR-16 | 31, 33, 73; NFR-10, 11 | BR-29 | 70, 71, 72 |
| BR-04 | 05, 06 | BR-17 | 32; NFR-10 | BR-30 | 73 |
| BR-05 | 08, 09; NFR-21 | BR-18 | 40; NFR-09 | BR-31 | 80, 03 |
| BR-06 | 10, 11; NFR-01, 05, 06 | BR-19 | 41; NFR-04 | BR-32 | 81, 03 |
| BR-07 | 12; NFR-01, 07, 09 | BR-20 | 42; NFR-04, 07 | BR-33 | 82 |
| BR-08 | 13; NFR-03 | BR-21 | 43 | BR-34 | 83, 33 |
| BR-09 | 21, 08; NFR-01, 03 | BR-22 | 50, 51; NFR-02, 14 | BR-35 | 84, 40 |
| BR-10 | 22; NFR-14 | BR-23 | 52, 53, 16 | BR-36 | 85, 53, 71 |
| BR-11 | 23, 24 | BR-24 | 54 | BR-37 | 86, 87 |
| BR-12 | 14, 84; NFR-13 | BR-25 | 55, 21; NFR-03 | BR-38 | 88 |
| BR-13 | 15, 16, 89; NFR-18, 20 | BR-26 | 56; NFR-02 | BR-39 | 89; NFR-18 |

Mọi FR-01..FR-89 (54 FR) đều xuất hiện ít nhất một lần trong bảng trên; mọi BR-01..BR-39 có ≥ 1 FR.

## 9. Câu hỏi mở (không chặn GATE-2; chốt cùng duyệt CR-02 / ở techstack, HLD, LLD)

| # | Câu hỏi | Đề xuất BA |
|---|---------|-----------|
| OQ-01 | Pin vòng tay ≥ 3 ngày (NFR-09) | **Đã chốt R-01:** bo nRF52840 SuperMini, giữ NFR-09 ≥ 3 ngày |
| OQ-02 | Vòng tay nhận CFG-09/10 | **Đã chốt R-03:** máy NCT ghi đặc tính GATT `config` (CFG-09/10) mỗi lần kết nối; hằng số thuật toán ngã điện thoại giữ ở LLD, hiệu chỉnh bằng thử nghiệm NFR-07 |
| OQ-03 | Máy NCT **mất mạng** khi ngã/chỉ số bất thường và NCT không bấm "Tôi ổn": hiện chỉ báo khi có mạng lại (giới hạn đã biết) | Đề xuất CR sau: máy NCT tự gọi liên hệ ưu tiên (Free) / tổng đài (Premium) bằng SIM khi hết đếm ngược mà không gửi được |
| OQ-04 | Tạm dừng **phát hiện ngã bằng điện thoại** (vd NCT tập thể dục) — hợp đồng chỉ có tạm dừng camera | Chưa làm ở v1.0; NCT bấm "Tôi ổn" khi báo nhầm |
| OQ-05 | Mã lỗi còn thiếu | **Đã chốt R-18:** `ELDER_HAS_OPEN_CASE`, `STAFF_HAS_OPEN_CASES`, `BAND_ALREADY_ASSIGNED`, `VISIT_SESSION_DUPLICATE` (§3.6) |
| OQ-06 | CV xem camera trực tiếp | **Đã chốt R-15:** không — chỉ NV người xử lý ca |
| OQ-07 | Nguồn số liệu "vận động" | **Đã chốt R-02:** đặc tính GATT `activity` → `vitals_minute.active`; báo cáo tuần ghi "phút vận động TB/ngày" |
| OQ-08 | Đơn `EXTRA_VISIT` khi lượt chưa tồn tại | **Đã chốt R-08:** `POST /payments` mang `visit` nháp (không `visitId`); `GET /payments/{id}` trả `visitId` sau PAID |
| OQ-09 | Kết quả đóng sự kiện Free | **Đã chốt R-14:** dùng chung 6 mã `outcome` |
| OQ-10 | Danh mục "kết quả ca" (FR-86) | **Đã chốt R-14:** 6 mã cố định; danh mục `CASE_OUTCOME` chỉ là lý do phụ (`outcomeDetailId`) |
| OQ-11 | Báo cáo tuần CV không phát hành | **Đã chốt R-16:** sau 72 giờ tự phát hành với "Chưa có nhận xét của chuyên viên"; Premium hết hạn → hủy bản nháp |
| OQ-12 | Chuyển ca giữa NV | **Đã chốt R-17:** không chuyển ca ở v1.0; kết thúc trực / khóa NV khi còn ca → `STAFF_HAS_OPEN_CASES` |
| OQ-13 | Đặt lịch định kỳ | **Đã chốt R-05:** đặt từng lượt, buổi Sáng/Chiều, tối đa 60 ngày tới |
| OQ-14 | Chỉ số mỗi phút vs realtime ≤ 10 giây | **Đã chốt R-10:** luôn gửi lô phút + `latest` mỗi 5 giây khi có người đang xem |
| OQ-15 | Hết hạn Premium: lượt chăm sóc chưa thực hiện | SRS chọn tự hủy, không tính lượt, lượt trả phí chờ hoàn tiền (QT-22) — chủ dự án xác nhận |
| OQ-16 | IPN thành công hợp lệ tới sau khi đơn đã `EXPIRED` | **Đã chốt R-09:** vẫn ghi `PAID` + cờ `lateIpn` và kích hoạt; job hết hạn hỏi cổng trước khi đặt `EXPIRED` |

---

## ✅ Checklist SRS
- [x] 54 FR (FR-01..FR-89 theo hợp đồng CR-02), NFR-01..24 có ID, truy vết BR-01..BR-39 của BRD v1.0 (§3.1, §8).
- [x] FR quan trọng có luồng chính + ngoại lệ đánh số theo bước, bảng validate trường, tiêu chí Given–When–Then
      (đặc biệt FR-04, 12, 13, 20, 21, 22, 31, 32, 42, 51–53, 55, 56, 62, 63, 70–73, 80, 82, 89).
- [x] Quy tắc QT-01..36, CFG-01..31 đúng hợp đồng, mã lỗi, bảng trạng thái (elders, events, incident_cases, bands,
      home_visits; dispatches, payments, weekly_reports ở §6.2).
- [x] NFR đo được (báo động ≤ 60 s, ca ở CMS ≤ 5 s, leo thang CFG-18 ± 5 s, chỉ số ≤ 10 s, IPN idempotent, pin);
      phân loại dữ liệu nhạy cảm theo collection; không dữ liệu thật.
- [x] Đã áp dụng CONTRACT CR-02 §14 (R-01..R-25); OQ đã chốt ghi "Đã chốt R-xx".
- [ ] Chủ dự án duyệt **CR-02** (SRS v1.0 cùng BRD v1.0, techstack, HLD) và trả lời OQ-03, OQ-04, OQ-15.
