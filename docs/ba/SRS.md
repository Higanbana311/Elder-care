# SRS — ElderCare: Theo dõi sức khỏe, cảnh báo & xử lý sự cố cho người cao tuổi

| Phiên bản | v2.4.1 | Ngày | 2026-12-25 | Người viết | BA | Trạng thái | DONE — đồng bộ theo code, chờ duyệt |
|-----------|------|------|------------|------------|----|-----------|------------------------|

Tài liệu gốc: [BRD v2.0](BRD.md). SRS đặc tả **cái gì** hệ thống phải làm, đủ để dev code và tester viết test case.
Công nghệ do SA chốt ở `techstack.md` / `HLD.md`.

> **v2.4.1 (2026-12-25 — D-67):** **NFR-13** chỉ còn yêu cầu mã hóa địa chỉ RTSP camera; CCCD, tiền sử bệnh, kết quả khám, lịch thuốc lưu chữ thường.
> Sửa theo: §2 dữ liệu nhạy cảm, FR-10, FR-11, bảng dữ liệu.

> **v2.4 (2026-12-17 — rà code nhánh `dev`, sửa tài liệu theo code):** (1) **Bỏ FR-03 TOTP** — code bỏ 2026-12-09, Admin
> đăng nhập chỉ bằng SĐT + mật khẩu; bỏ V-TOTP, `AUTH_TOTP_INVALID`, màn C02. (2) **QT-13:** mật khẩu tạm **không còn chặn API**
> (2026-12-15) — app (F03) và CMS (C03) chỉ nhắc nên đổi, form đổi mật khẩu mở sẵn (chủ dự án chốt 2026-12-17). (3) **FR-32:** NCT bấm **"Tôi ổn"** ở E03 khi đang có
> sự cố mở → đóng sự cố `ELDER_OK`, hủy nhiệm vụ đang chạy (QT-08, QT-09). (4) **FR-10, FR-11** theo **Giấy khám sức khỏe Mẫu số
> 03**: hồ sơ NCT thêm CCCD, 21 bệnh tiền sử bản thân + bệnh khác, tiền sử gia đình, đang điều trị; hồ sơ y tế = **một lần khám**
> (I. thể lực · II. lâm sàng · III. cận lâm sàng · IV. kết luận + phân loại sức khỏe I–V). (5) **FR-13:** thêm **camera Imou**
> (quét tem dưới đáy, gắn qua cloud Imou, không cần RTSP), số serial bắt buộc, **Admin duyệt camera** trước khi giám sát
> (`CAMERA_NOT_APPROVED`). (6) **FR-52:** hoàn tất nhiệm vụ **bắt buộc ảnh bằng chứng**; FR-53 thêm màn chi tiết R03b. (7) **FR-62:**
> lịch sử sửa gói, danh sách NCT đang dùng gói. (8) **FR-63:** nhập vòng từ Excel, sửa model, chi tiết + nhật ký, giám sát đeo vòng,
> báo nhân viên trực; **FR-66 mới** — NV theo dõi / NV hiện trường kiểm tra vòng "Chờ kiểm tra" (CMS "Thiết bị cần xử lý", app R04).
> (9) §3.4 thêm 6 loại thông báo; CFG-18, CFG-19.
>
> **v2.3.1 (2026-12-13 — chủ dự án chốt):** **NFR-16** có một ngoại lệ — Admin xem được **biểu đồ nhịp tim 24 giờ** của NCT đang dùng
> vòng ở CMS **Thiết bị → Vòng tay → Đang dùng** (2026-12-14: bỏ cột nhịp tim lần đo cuối); ngoài chỗ này Admin vẫn không
> xem dữ liệu sức khỏe. Bảng quyền §2.2 thêm dòng "Vòng tay đang dùng": NCT tháo vòng quá 12 giờ → **hệ thống tự cảnh báo Admin**
> trên CMS, chưa đeo thì cứ 12 giờ cảnh báo lại; không gửi người thân / máy NCT / NV theo dõi, không ghi liên lạc thủ công
> (chủ dự án chốt 2026-12-14: chỉ làm phần của Admin). Vòng tay có **5 trạng thái**: Trong kho · Đang dùng · **Chờ kiểm tra** · Hỏng ·
> Mất (bỏ Đã thanh lý). Vòng đang dùng quá 24 giờ không tín hiệu → hệ thống tự chuyển Chờ kiểm tra (vẫn gắn NCT). Admin **báo nhân
> viên trực** = NV theo dõi được phân công cho NCT (FR-64); nhân viên cập nhật: đã khắc phục / hỏng / mất. Mỗi lần đổi trạng thái
> lưu lịch sử (từ, sang, lý do, ai làm / hệ thống, lúc nào).
> **Phần NV theo dõi / NV hiện trường (2026-12-14):** CMS NV theo dõi có trang **"Thiết bị cần xử lý"** (số đỏ trên menu, thông báo
> nổi khi Admin báo, không âm báo) — **Tiếp nhận** → **Điều NV hiện trường** (đổi người / huỷ điều) → **Cập nhật kết quả**; NV theo
> dõi tự cập nhật được, không cần cử người (vd gọi người thân, chỉ hết pin). C04 cột Vòng tay có nhãn cam "Chờ kiểm tra", **không
> tô đỏ dòng** (đỏ dành cho sự cố). Việc kiểm tra vòng **không dùng bảng sự cố / nhiệm vụ cứu hộ** (mỗi NCT chỉ 1 sự cố mở — cú
> ngã thật sẽ bị gộp) và **không chuyển NV hiện trường sang Bận** (cứu hộ luôn ưu tiên). App NV hiện trường: R01 có mục "Kiểm tra
> vòng tay", màn **R04** nhập kết quả + lý do. Kết quả cập nhật trạng thái vòng → Admin + NV theo dõi tự thấy, người thân nhận
> thông báo. Chưa có: ảnh minh chứng khi kiểm tra vòng.
>
> **v2.3 (2026-12-07 — CR-05, D-56..D-58):** vòng tay gửi thêm **SpO2** (FR-31, chỉ hiển thị — FR-42); **nút SOS trên vòng**
> (FR-32); **FR-34 phát hiện ngã qua vòng tay** → sự cố nguồn mới `WEARABLE_FALL`; CFG-17 ngưỡng ngã (hằng số firmware);
> §7 thêm 3 đặc tính BLE.
>
> **v2.1.1 (2026-12-07 — chốt 4 điểm treo):** *IncidentSummary* thêm `startedAt`, `familyRespondedAt` (dòng thời gian F19); *Subscription* thêm `payment: {provider, status}` (lịch sử đăng ký F15); C07 cho **Đóng — không cần xử lý** cả ở `NEW` (khớp FR-44); thêm **CFG-16** SĐT hỗ trợ (hằng số trong app / CMS, số mẫu `1900 0000`).
>
> **v2.1 (2026-12-06 — swimlane "Incident Handling" mới, BP 1.2.2):** người thân nhận thông báo sự cố và chọn **"Tôi tự xử lý được"**
> (đóng sự cố `FAMILY_HANDLED`, hủy nhiệm vụ nếu có) hoặc **"Cần trung tâm hỗ trợ"**; nhiệm vụ cứu hộ rút còn 3 bước
> `ASSIGNED → HANDLING → COMPLETED`; gọi xe ngoài chỉ gửi thông báo hoàn tất (`INCIDENT_CLOSED`) — D-53..D-55.
>
> **v2.0 (CR-03 — đồng bộ RDS Google Docs của nhóm, D-39..D-52):** phạm vi = 6 sơ đồ UC theo actor + Context Diagram
> + 2 Business Process + ERD mới nhất. App có **3 chế độ** (NCT / người thân / nhân viên hiện trường); CMS **2 vai trò**
> (Admin / Nhân viên theo dõi). Gói **Basic / Advanced đều trả phí**. Bỏ "Tôi ổn", ngã qua điện thoại, chuông lặp, chuyên
> viên, báo cáo tuần, chăm sóc tại nhà, ca trực, leo thang, danh mục, cấu hình, nhật ký truy cập. Thêm hồ sơ y tế, TOTP
> Admin, nhân viên hiện trường, Cloudinary. **Không OTP.** FR, QT, CFG, NFR, mã màn hình **đánh số lại**. Bản CR-02 lưu ở
> `docs/_archive/cr02/`.

---

## 1. Giới thiệu

### 1.1 Mục đích
Đặc tả yêu cầu cho:
- **App ElderCare** (Android, một app, 3 chế độ): **Chế độ NCT** (không đăng nhập: quét QR gắn máy, SOS, chuyển dữ liệu
  vòng tay), **Chế độ người thân** và **Chế độ nhân viên hiện trường** (đăng nhập).
- **Vòng tay ElderCare** (gói Advanced) — chỉ đặc tả **giao tiếp BLE** (§7); firmware ở LLD.
- **Dịch vụ AI** — đọc luồng camera IP (RTSP), phát hiện ngã.
- **Backend** — API, sự cố, nhiệm vụ cứu hộ, thanh toán, push, realtime.
- **Web CMS** — vai trò **Admin** và **Nhân viên theo dõi**.

### 1.2 Phạm vi
Toàn bộ BR-01..BR-28 của BRD v2.1. Ngoài phạm vi: BRD §3.

### 1.3 Thuật ngữ

| Thuật ngữ | Nghĩa |
|-----------|-------|
| NCT | Người cao tuổi — **không có tài khoản**; dùng app ở Chế độ NCT trên điện thoại đã gắn |
| Người thân | Tài khoản `FAMILY` tự đăng ký; **quản lý** NCT do mình tạo (1 người thân – N NCT; mỗi NCT 1 người thân) |
| Nhân viên theo dõi | Tài khoản `MONITOR` trên CMS do Admin tạo; theo dõi & xử lý sự cố của NCT **được giao** |
| Nhân viên hiện trường | Tài khoản `RESPONDER` trên app do Admin tạo; nhận **nhiệm vụ cứu hộ** |
| Admin | Tài khoản `ADMIN` trên CMS; đăng nhập bằng SĐT + mật khẩu như nhân viên khác (TOTP bỏ 2026-12-09) |
| Máy NCT | Điện thoại Android đã **gắn** vào hồ sơ NCT (FR-12); xác thực bằng **khóa thiết bị** (`X-Device-Key`) |
| Gói | Bản ghi `service_packages`: tên, loại **BASIC / ADVANCED**, thời hạn (ngày), giá |
| Đăng ký gói | Bản ghi `subscriptions` của 1 NCT; **còn hiệu lực** khi đã thanh toán và `startDate ≤ bây giờ < endDate` (QT-03) |
| Sự cố | Bản ghi `incidents` do AI (camera), vòng tay (nhịp tim, ngã), SOS hoặc nhân viên tạo; trạng thái `NEW → IN_PROGRESS → CLOSED` |
| Nhiệm vụ cứu hộ | Bản ghi `rescue_missions` giao 1 nhân viên hiện trường cho 1 sự cố; 1 sự cố có thể có nhiều nhiệm vụ theo thời gian (hủy, điều lại) |
| Media | Ảnh / clip của sự cố, tệp hồ sơ y tế — lưu trên **Cloudinary** |

## 2. Mô tả tổng quan

### 2.1 Bối cảnh hệ thống (theo Context Diagram 1.1 của RDS)

```mermaid
flowchart LR
    NCT["NCT (Chế độ NCT)"] -->|SOS + GPS, gắn máy| S
    W["Vòng tay"] -->|nhịp tim, SpO2, đeo, pin, ngã, nút SOS (BLE qua máy NCT)| S
    CAM["Camera IP (RTSP)"] -->|luồng RTSP| AI["Dịch vụ AI"] -->|kết quả phát hiện| S
    IM["Camera Imou (Wi-Fi)"] -->|HLS qua Imou Open Platform| AI
    S <-->|gắn / gỡ camera, trạng thái, link HLS| IMC["Imou Open Platform"]
    G["Khách"] -->|đăng ký, đăng nhập| S
    FM["Người thân"] <-->|hồ sơ, camera, gói, sự cố, thông báo| S
    MS["Nhân viên theo dõi"] <-->|danh sách NCT, cảnh báo, xử lý| S
    RS["Nhân viên hiện trường"] <-->|nhiệm vụ, trạng thái| S
    AD["Admin"] <-->|tài khoản, gói, thiết bị, phân công, báo cáo| S
    S(("ElderCare")) <-->|yêu cầu / kết quả thanh toán| PG["VNPay / MoMo"]
    S <-->|tệp media / URL| CL["Cloudinary"]
    S -->|push| FCM["FCM"]
```

### 2.2 Ma trận chức năng × vai trò × gói

| Chức năng | NCT | Người thân | NV theo dõi | NV hiện trường | Admin | Gói cần |
|-----------|:---:|:---:|:---:|:---:|:---:|---|
| Đăng ký / đăng nhập | — | ✓ | ✓ | ✓ | ✓ | — |
| Hồ sơ NCT, hồ sơ y tế, gắn máy, camera | (quét QR) | ✓ | xem | — | duyệt camera (không xem hình) | — |
| Ghép vòng tay | — | ✓ | — | — | kho | Advanced |
| Mua gói | — | ✓ | — | — | định nghĩa gói | — |
| Phát hiện ngã camera | — | — | — | — | — | Basic / Advanced còn hiệu lực |
| Phát hiện ngã vòng tay | — | nhận thông báo | nhận cảnh báo | — | — | Advanced còn hiệu lực |
| Nhịp tim & bất thường, SpO2 (chỉ hiển thị) | — | xem | xem | — | biểu đồ ở Thiết bị → Vòng tay → Đang dùng (NFR-16) | Advanced còn hiệu lực |
| Vòng tay đang dùng (tháo quá 12 giờ → hệ thống tự cảnh báo) | — | — | — | — | xem + nhận cảnh báo (Thiết bị → Vòng tay) | Advanced |
| Vòng tay chờ kiểm tra (quá CFG-19 không tín hiệu — FR-66) | — | nhận thông báo kết quả | nhận báo, tiếp nhận, điều người, cập nhật ("Thiết bị cần xử lý") | cập nhật (R04) | báo nhân viên trực | — |
| SOS (nút trên app hoặc trên vòng); "Tôi ổn" hủy sự cố đang mở | ✓ | nhận thông báo | nhận cảnh báo | — | — | Còn hiệu lực (không có → chỉ báo người thân) |
| Xem camera trực tiếp | — | ✓ | ✓ (NCT được giao) | — | — | — |
| Trả lời sự cố (tự xử lý / cần hỗ trợ) | — | ✓ | xem | — | — | — |
| Xử lý sự cố, điều người | — | — | ✓ | — | — | — |
| Nhiệm vụ cứu hộ | — | — | — | ✓ | — | — |
| Lịch sử sự cố | — | ✓ | ✓ | — | thống kê | — |
| Quản trị (tài khoản, gói, thiết bị, phân công, thống kê) | — | — | — | — | ✓ | — |

### 2.3 Ràng buộc
- Chỉ Android (minSdk ở techstack). Camera IP hỗ trợ RTSP (cùng mạng máy chủ) hoặc camera Wi-Fi **Imou** qua cloud của hãng (mạng nào cũng được). Vòng tay BLE qua máy NCT.
- **Không OTP, không SMS, server không gọi thoại** (D-05, D-46). Push qua **FCM**, code tối giản (D-50).
- Thanh toán VNPay / MoMo **sandbox**; chỉ kích hoạt từ IPN hợp lệ.
- Dữ liệu nhạy cảm (hồ sơ y tế, nhịp tim, hình ảnh): đồng ý của người thân, phân quyền theo phân công (không mã hóa từng trường — D-67).

### 2.4 Giả định & phụ thuộc
- PC dự án chạy backend, CSDL, dịch vụ AI, máy chủ xem trực tiếp; ra Internet qua tunnel HTTPS (techstack).
- Cloudinary, FCM, VNPay/MoMo sandbox, Imou Open Platform là dịch vụ ngoài; mất kết nối tới chúng không được làm mất sự cố (sự cố vẫn tạo, media/push gửi lại sau — FR-30, FR-55).

## 3. Yêu cầu chức năng (FR)

### 3.1 Danh mục FR

Cột **UC RDS** là tên use case trong sơ đồ của RDS (bản Google Docs).

| ID | Tên | Kênh | Gói | Ưu tiên | UC RDS | BRD |
|----|-----|------|-----|---------|--------|-----|
| **M1 — Tài khoản** |||||||
| FR-01 | Đăng ký tài khoản người thân | App | — | Cao | Register (Guest) | BR-01 |
| FR-02 | Đăng nhập / đăng xuất | App, CMS | — | Cao | Log In; Log In to CMS | BR-02 |
| ~~FR-03~~ | ~~Xác thực TOTP cho Admin~~ — **bỏ** 2026-12-09 (code), số giữ trống | — | — | — | (Verify TOTP Code — không làm) | BR-02 |
| FR-04 | Quên / đổi mật khẩu | App, CMS | — | Cao | (mô tả actor Guest) | BR-02, BR-22, BR-23 |
| FR-05 | Hồ sơ cá nhân | App, CMS | — | TB | (ERD: Profile) | BR-03 |
| **M2 — Hồ sơ NCT & thiết bị** |||||||
| FR-10 | Quản lý hồ sơ NCT | App (người thân) | — | Cao | Manage Elderly Profile; View Elderly Profile List | BR-04 |
| FR-11 | Quản lý hồ sơ y tế | App (người thân) | — | Cao | (ERD: Medical_record) | BR-05 |
| FR-12 | Gắn điện thoại NCT bằng QR | App (2 chế độ) | — | Cao | Pair Elderly Phone; Generate Pairing QR Code; Scan Pairing QR Code | BR-06 |
| FR-13 | Quản lý camera | App (người thân) | — | Cao | Manage Cameras; View Camera List | BR-07 |
| FR-14 | Ghép vòng tay | App (người thân) | Advanced | Cao | Pair Wearable Device | BR-08 |
| **M3 — Gói & thanh toán** |||||||
| FR-20 | Xem danh sách gói | App | — | Cao | View Service Package List | BR-09 |
| FR-21 | Đăng ký gói & thanh toán | App, Hệ thống | — | Cao | Subscribe Service Package; Accept Terms & Camera Consent; Make Payment | BR-09 |
| FR-22 | Kích hoạt gói qua IPN & hiệu lực gói | Hệ thống | — | Cao | (Payment Gateway) | BR-10 |
| **M4 — Phát hiện sự cố** |||||||
| FR-30 | Phát hiện ngã qua camera (AI) | Hệ thống | Còn hiệu lực | Cao | (AI Detection Service) | BR-11 |
| FR-31 | Thu nhịp tim & phát hiện nhịp tim bất thường | App (NCT), Hệ thống | Advanced | Cao | (Wearable Device) | BR-12 |
| FR-32 | Gửi SOS kèm GPS | App (NCT) | Còn hiệu lực | Cao | Send SOS Alert; Share GPS Location | BR-13 |
| FR-33 | Trạng thái thiết bị (camera, vòng tay, máy NCT) | Hệ thống, App, CMS | — | TB | (IP Camera, Wearable Device) | BR-14 |
| FR-34 | Phát hiện ngã qua vòng tay | Vòng tay, App (NCT), Hệ thống | Advanced | Cao | (Wearable Device) | BR-29 |
| **M5 — Theo dõi & xử lý sự cố** |||||||
| FR-40 | Danh sách NCT được giao (realtime) | CMS (NV theo dõi) | — | Cao | View Assigned Elderly List | BR-15 |
| FR-41 | Xem camera trực tiếp | App, CMS | — | Cao | View Live Camera (Family, Monitoring Staff) | BR-15 |
| FR-42 | Xem dữ liệu sức khỏe | App, CMS | Nhịp tim: Advanced | Cao | View Health Data (Family, Monitoring Staff) | BR-15 |
| FR-43 | Nhận cảnh báo sự cố | CMS (NV theo dõi) | — | Cao | Receive Incident Alert | BR-16 |
| FR-44 | Xử lý sự cố | CMS (NV theo dõi) | — | Cao | Handle Incident Alert; View Incident Details; Dispatch Response Staff; View Available Response Staff List; Record External Vehicle Call; Close Alert (No Action Needed) | BR-17 |
| FR-45 | Lịch sử sự cố | App, CMS | — | TB | View Incident History; View Incident Details | BR-18 |
| FR-46 | Người thân phản hồi sự cố | App (người thân) | — | Cao | Receive Incident Notification; Cancel Assignment (swimlane 1.2.2) | BR-28 |
| **M6 — Nhân viên hiện trường** |||||||
| FR-50 | Cập nhật trạng thái sẵn sàng | App (NV hiện trường) | — | Cao | Update Availability Status | BR-19 |
| FR-51 | Nhận & xem nhiệm vụ cứu hộ | App (NV hiện trường) | — | Cao | View Assigned Rescue Request | BR-20 |
| FR-52 | Cập nhật trạng thái cứu hộ | App (NV hiện trường) | — | Cao | Update Rescue Status | BR-20 |
| FR-53 | Lịch sử cứu hộ | App (NV hiện trường) | — | TB | View Rescue History | BR-20 |
| **M7 — Thông báo** |||||||
| FR-55 | Thông báo (push + danh sách) | App, Hệ thống | — | Cao | View Notifications (Firebase Cloud Messaging) | BR-21 |
| **M8 — Quản trị (Admin)** |||||||
| FR-60 | Quản lý tài khoản người thân | CMS | — | Cao | Manage User Accounts; View User Account List; Lock User Account | BR-22 |
| FR-61 | Quản lý tài khoản nhân viên | CMS | — | Cao | Manage Staff Accounts; View Staff Account List | BR-23 |
| FR-62 | Quản lý gói dịch vụ | CMS | — | Cao | Manage Service Packages; View Service Package List | BR-24 |
| FR-63 | Quản lý thiết bị | CMS | — | Cao | Manage Devices; View Device List | BR-25 |
| FR-64 | Phân công NCT cho nhân viên theo dõi | CMS | — | Cao | Assign Elderly to Monitoring Staff; View Unassigned Elderly List | BR-26 |
| FR-65 | Báo cáo thống kê | CMS | — | TB | View Statistical Reports | BR-27 |
| FR-66 | Kiểm tra vòng tay "Chờ kiểm tra" | CMS (NV theo dõi), App (NV hiện trường) | — | TB | (bổ sung ngoài RDS, 2026-12-14) | BR-25 |

Tổng: **35 FR** trong 8 module (bỏ FR-03, thêm FR-66). Mọi use case trong 6 sơ đồ RDS đều có FR, trừ `VerifyOTP` (D-46) và
`Verify TOTP Code` (bỏ 2026-12-09 — nhóm cần sửa sơ đồ UC Admin trên RDS).

### 3.2 Quy ước chung

| Mã | Trường | Quy tắc | Thông báo lỗi |
|----|--------|---------|---------------|
| V-PHONE | Số điện thoại | 10 chữ số, regex `^0(3\|5\|7\|8\|9)[0-9]{8}$`; bỏ khoảng trắng; `+84` → `0` | "Số điện thoại không hợp lệ" |
| V-PASS | Mật khẩu | 8–32 ký tự, ít nhất 1 chữ và 1 số | "Mật khẩu từ 8–32 ký tự, gồm cả chữ và số" |
| V-NAME | Họ tên | 2–100 ký tự; chữ cái tiếng Việt, khoảng trắng; trim | "Họ tên từ 2–100 ký tự, không chứa số hoặc ký tự đặc biệt" |
| V-DOB | Ngày sinh | Ngày hợp lệ, không ở tương lai; NCT: tuổi 50–120 | "Ngày sinh không hợp lệ" |
| V-TEXT | Văn bản tự do | ≤ 1000 ký tự; trim; chỉ khoảng trắng coi là rỗng | "Tối đa 1000 ký tự" |
| V-FILE | Tệp hồ sơ y tế | JPG/PNG/PDF ≤ 5 MB | "Tệp phải là JPG, PNG hoặc PDF và không quá 5 MB" |
| V-RTSP | Địa chỉ camera | Bắt đầu `rtsp://`, ≤ 300 ký tự | "Địa chỉ RTSP không hợp lệ" |
| V-MONEY | Số tiền (VND) | Số nguyên 1.000–100.000.000 | "Số tiền từ 1.000 đến 100.000.000 đ" |
| V-SERIAL | Số serial camera | Bỏ khoảng trắng, viết hoa; 6–32 ký tự `A-Z 0-9 -`; không trùng toàn hệ thống | "Số serial 6–32 ký tự, chỉ gồm chữ, số và dấu -" / "Số serial đã gắn với camera khác" |
| V-IDNUMBER | Số CCCD / hộ chiếu NCT | Bỏ khoảng trắng; 6–20 chữ / số; không bắt buộc | "Số CCCD / hộ chiếu không hợp lệ" |

- **Đăng nhập bằng SĐT** cho mọi vai trò (nhân viên, Admin cũng dùng SĐT) — một kiểu định danh duy nhất.
- Thời gian hiển thị giờ Việt Nam, `dd/MM/yyyy HH:mm`; tiền `100.000 đ`.
- **Chế độ NCT:** chữ ≥ 24sp, nút chính ≥ 96dp, tương phản ≥ 7:1, thông báo đọc bằng giọng nói tiếng Việt.

### 3.3 Hằng số (CFG)

Không có màn hình cấu hình (D-41): các giá trị dưới đây là **hằng số trong** `backend/src/config/constants.js` (và
tương ứng trong app / dịch vụ AI); đổi bằng cách sửa file và khởi động lại.

| Mã | Ý nghĩa | Giá trị | Dùng ở |
|----|---------|---------|--------|
| CFG-01 | Hạn mã QR gắn máy | 5 phút | FR-12 |
| CFG-02 | Ngưỡng nhịp tim thấp / cao | < 45 / > 130 lần/phút | FR-31 |
| CFG-03 | Thời gian ngoài ngưỡng liên tục để cảnh báo | 2 phút | FR-31 |
| CFG-04 | Chu kỳ máy NCT gửi nhịp tim (và F06, F14, C05 hỏi lại nhịp tim mới nhất) | 1 giây | FR-31, FR-42 |
| CFG-05 | Coi vòng tay / máy NCT mất kết nối sau | 2 phút không có dữ liệu | FR-33 |
| CFG-06 | Pin vòng tay yếu | < 20 % | FR-33 |
| CFG-07 | AI: độ tin cậy ngã tối thiểu / thời gian nằm tối thiểu | 0,6 / 10 giây | FR-30 |
| CFG-08 | Giữ dữ liệu nhịp tim | 30 ngày (TTL) | FR-31 |
| CFG-09 | Hạn đơn thanh toán chờ IPN | 15 phút | FR-21 |
| CFG-10 | Sai mật khẩu liên tiếp / thời gian khóa tạm | 5 lần / 15 phút | FR-02 |
| CFG-11 | Phiên xem trực tiếp tối đa | 5 phút | FR-41 |
| CFG-12 | Thời gian giữ nút SOS | 3 giây | FR-32 |
| CFG-13 | Hạn phiên đăng nhập | App: 30 ngày · CMS: 12 giờ | FR-02 |
| CFG-14 | Số camera tối đa / NCT | 4 | FR-13 |
| CFG-15 | Hạn URL media có chữ ký | 1 giờ | FR-30, FR-11 |
| CFG-16 | SĐT hỗ trợ (dialog "Quên mật khẩu" F01 / C01) — hằng số trong app và CMS, không có ở backend | `1900 0000` (số mẫu bản demo) | FR-04 |
| CFG-17 | Ngưỡng ngã vòng tay — hằng số trong firmware, đổi phải nạp lại vòng | rơi tự do < 0,4 g → va chạm > 2,5 g trong 1 s → nằm yên 2 s (lệch 1 g < 0,3 g); chỉ khi đang đeo hoặc vừa thấy da trong 10 s (`FALL_WORN_GRACE`, D-60) | FR-34 |
| CFG-18 | NCT tháo vòng liên tục quá bao lâu thì hệ thống tự cảnh báo Admin (và nhắc lại mỗi chừng ấy) — `NOT_WORN_ALERT_HOURS` | 12 giờ | FR-63 |
| CFG-19 | Vòng đang dùng không có tín hiệu quá bao lâu thì tự chuyển "Chờ kiểm tra" — `PENDING_CHECK_AFTER_HOURS` | 24 giờ | FR-63, FR-66 |

### 3.4 Loại thông báo

| Mã | Người nhận | Khi nào | Push (FCM) | Lưu ở `notifications` |
|----|-----------|---------|:---:|:---:|
| `INCIDENT_NEW` | NV theo dõi được giao (CMS); **người thân** | CMS: sự cố mới / phát hiện mới gộp vào. Người thân: chỉ khi **tạo** sự cố | CMS: Socket.IO + âm báo · người thân: ✓ | ✓ (người thân) |
| `INCIDENT_DISPATCHED` | Người thân; máy NCT | Điều nhân viên hiện trường | ✓ | ✓ (người thân) |
| `INCIDENT_CLOSED` | Người thân; máy NCT | Sự cố đóng — mọi kết quả, kể cả gọi xe ngoài (D-55); trừ khi chính người thân bấm "Tự xử lý được" (chỉ gửi máy NCT) | ✓ | ✓ (người thân) |
| `SOS_NO_PLAN` | Người thân | NCT bấm SOS khi không có gói còn hiệu lực | ✓ | ✓ |
| `MISSION_ASSIGNED` | NV hiện trường | Được giao nhiệm vụ | ✓ | ✓ |
| `MISSION_CANCELLED` | NV hiện trường | Nhiệm vụ bị hủy — do NV theo dõi hủy, hoặc người thân chọn "Tôi tự xử lý được" kể cả khi NV đang xử lý (lý do "Người thân tự xử lý") | ✓ | ✓ |
| `SUBSCRIPTION_ACTIVE` | Người thân | Gói kích hoạt | ✓ | ✓ |
| `DEVICE_OFFLINE` | Người thân | Camera / vòng tay / máy NCT mất kết nối | ✓ | ✓ |
| `WEARABLE_LOW_BATTERY` | Người thân | Pin vòng tay < CFG-06 | ✓ | ✓ |
| `WEARABLE_CHECK_ASSIGNED` | NV hiện trường | Được điều đi kiểm tra vòng "Chờ kiểm tra" (FR-66) | ✓ | ✓ |
| `WEARABLE_CHECK_CANCELLED` | NV hiện trường | Bị hủy điều / đổi người / vòng đã được xử lý | ✓ | ✓ |
| `WEARABLE_CHECK_DONE` | Người thân | Vòng đã được kiểm tra (đã khắc phục / hỏng / mất) | ✓ | ✓ |
| `CAMERA_APPROVED` | Người thân | Admin duyệt camera (FR-13) | ✓ | ✓ |
| `CAMERA_REJECTED` | Người thân | Admin từ chối camera (kèm lý do) | ✓ | ✓ |
| `WEARABLE_CHANGED` | Máy NCT | Vòng vừa được ghép / gỡ → máy NCT nối / ngắt vòng ngay | ✓ | — |

`INCIDENT_CLOSED` cũng gửi người thân khi NCT tự bấm "Tôi ổn" (FR-32). Nội dung **lưu** ở `notifications` (chỉ xem sau khi đăng nhập)
ghi rõ tên NCT và thiết bị; push dùng câu chung không PII.

Push **chỉ chứa** `type` + mã bản ghi (`incidentId` / `missionId` / `elderId`); app gọi API để lấy chi tiết (QT-15).

### 3.5 Quy tắc nghiệp vụ dùng chung (QT)

| Mã | Quy tắc |
|----|---------|
| QT-01 | **1 SĐT – 1 tài khoản – 1 vai trò** (`FAMILY`, `MONITOR`, `RESPONDER`, `ADMIN`). Vai trò không đổi sau khi tạo. Người thân tự đăng ký; các vai trò khác do Admin tạo (Admin đầu tiên tạo bằng script khởi tạo) |
| QT-02 | **Phân quyền dữ liệu ở server:** `FAMILY` chỉ NCT có `familyId` = mình; `MONITOR` chỉ NCT có `assignedTo` = mình **hoặc chưa phân công**; `RESPONDER` chỉ nhiệm vụ của mình (và thông tin NCT của nhiệm vụ đang chạy, vòng đang được điều đi kiểm tra); `ADMIN` quản trị tài khoản / gói / thiết bị / phân công / thống kê, **không** xem camera, nhịp tim, hồ sơ y tế (ngoại lệ NFR-16). Máy NCT chỉ dữ liệu của NCT mình |
| QT-03 | **Gói còn hiệu lực** của NCT = bản ghi `subscriptions` có `status = ACTIVE` và `startDate ≤ bây giờ < endDate`. **Loại gói hiện tại** = loại của gói đó. Không lưu "số ngày còn lại" — tính khi đọc |
| QT-04 | **Cộng dồn:** mua khi đang còn hiệu lực → chỉ được mua **cùng loại** (`SUBSCRIPTION_TIER_CONFLICT`); bản mới có `startDate` = `endDate` của bản đang/sắp hiệu lực muộn nhất |
| QT-05 | **Gộp sự cố:** NCT đang có sự cố `NEW` / `IN_PROGRESS` → phát hiện mới (bất kỳ nguồn) **gắn vào sự cố đó** (thêm media, cập nhật vị trí, ghi nguồn bổ sung), không tạo sự cố mới; vẫn bắn `INCIDENT_NEW` để nhân viên chú ý |
| QT-06 | **Người xử lý sự cố** = `elders.assignedTo` lúc tạo (có thể rỗng nếu chưa phân công). Admin đổi phân công (FR-64) → sự cố đang mở của NCT đó chuyển sang người mới |
| QT-07 | **Điều nhân viên hiện trường:** chỉ người `ACTIVE` và `AVAILABLE`; chuyển `AVAILABLE → BUSY` bằng **một lệnh cập nhật có điều kiện** (hai người điều cùng lúc → chỉ 1 thành công, người kia nhận `RESPONDER_NOT_AVAILABLE`). Mỗi sự cố có tối đa **1 nhiệm vụ đang chạy** (`ASSIGNED`/`HANDLING`) |
| QT-08 | **Trạng thái nhiệm vụ** (swimlane: Receive → Handle → Complete assignment): `ASSIGNED → HANDLING → COMPLETED` (chỉ nhân viên hiện trường của nhiệm vụ, đi đúng thứ tự); `ASSIGNED`/`HANDLING → CANCELLED` (nhân viên theo dõi hủy, người thân chọn "Tôi tự xử lý được" — QT-17, hoặc NCT bấm "Tôi ổn" — FR-32; `cancelledBy` = `MONITOR` / `FAMILY` / `ELDER`). `COMPLETED` hoặc `CANCELLED` → nhân viên hiện trường về `AVAILABLE`. `COMPLETED` → sự cố `CLOSED` kết quả `RESCUED` |
| QT-09 | **Trạng thái sự cố:** `NEW → IN_PROGRESS` (nhân viên bấm "Xử lý") `→ CLOSED`. Kết quả đóng: `NO_ACTION` (không cần xử lý), `RESCUED` (nhiệm vụ hoàn tất), `EXTERNAL` (đã gọi xe bên ngoài), `FAMILY_HANDLED` (người thân tự xử lý — QT-17), `ELDER_OK` (NCT tự báo ổn — FR-32). Đóng `NO_ACTION`/`EXTERNAL` khi còn nhiệm vụ đang chạy → `INCIDENT_HAS_ACTIVE_MISSION`. Sự cố `CLOSED` không sửa được |
| QT-10 | **Mất kết nối:** camera theo trạng thái dịch vụ AI báo; vòng tay / máy NCT `OFFLINE` khi `lastSeenAt` cũ hơn CFG-05 (tính khi đọc, không cần job); chuyển ONLINE → OFFLINE lần đầu thì bắn `DEVICE_OFFLINE` (backend kiểm tra mỗi phút — HLD) |
| QT-11 | **Không có gói còn hiệu lực:** AI không phân tích camera của NCT; SOS chỉ gửi `SOS_NO_PLAN` cho người thân (không tạo sự cố); nhịp tim không nhận. Nhịp tim, SpO2 và **ngã vòng tay** cần **Advanced** (không có → `PLAN_REQUIRED`, máy NCT bỏ) |
| QT-12 | **Xóa hồ sơ NCT:** chỉ khi không có gói còn hiệu lực và không có sự cố mở; gỡ máy NCT, trả vòng tay về kho, xóa camera và hồ sơ y tế; hồ sơ chuyển `DELETED` (giữ cho lịch sử sự cố, thanh toán, thống kê) |
| QT-13 | **Mật khẩu tạm:** Admin tạo nhân viên / đặt lại → mật khẩu tạm 12 ký tự hiện **một lần**, cờ `mustChangePassword`. Từ 2026-12-15 cờ **chỉ để nhắc**: API **không** chặn (không trả `PASSWORD_CHANGE_REQUIRED`); app vào trang chủ bình thường, F03 (app) và C03 (CMS) hiện lời nhắc "nên đổi (không bắt buộc)" và mở sẵn form đổi mật khẩu (chủ dự án chốt 2026-12-17). Đổi mật khẩu → cờ tắt |
| QT-14 | **Khóa tài khoản / đổi mật khẩu** → mọi phiên cũ hết hiệu lực ngay (tăng `tokenVersion`). Khóa nhân viên theo dõi đang được giao NCT → NCT đó hiện ở "cần phân công lại" (FR-64) |
| QT-15 | **Push không chứa dữ liệu sức khỏe / PII**, chỉ `type` + mã; nội dung lấy qua API có phân quyền |
| QT-16 | **Media** (ảnh/clip sự cố, tệp hồ sơ y tế) lưu Cloudinary chế độ **authenticated**; API chỉ trả **URL có chữ ký** hạn CFG-15 cho người có quyền |
| QT-17 | **Phản hồi của người thân:** sự cố mới → push `INCIDENT_NEW` tới người thân. Khi sự cố chưa đóng, người thân chọn một lần **"Tôi tự xử lý được"** (`SELF_HANDLE`) hoặc **"Cần trung tâm hỗ trợ"** (`NEED_HELP`); có thể đổi từ `NEED_HELP` sang `SELF_HANDLE`, không đổi ngược. `SELF_HANDLE` → nhiệm vụ đang chạy `CANCELLED` (`MISSION_CANCELLED` tới NV hiện trường, NV về Rảnh) và sự cố `CLOSED` `FAMILY_HANDLED`. NV theo dõi thấy phản hồi realtime nhưng **không phải chờ** để điều người (D-53) |

### 3.6 Mã lỗi nghiệp vụ

Định dạng lỗi `{ error: { code, message, details } }` (api-spec §1.3). `message` là câu tiếng Việt hiển thị cho người dùng.

| Mã | HTTP | Thông báo |
|----|:---:|-----------|
| `VALIDATION_ERROR` | 400 | Theo từng trường (§3.2) |
| `AUTH_INVALID` | 401 | "Số điện thoại hoặc mật khẩu không đúng" |
| `AUTH_TOKEN_INVALID` | 401 | "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại." |
| `DEVICE_KEY_INVALID` | 401 | (Chế độ NCT về màn gắn máy E01) |
| `AUTH_TEMP_LOCKED` | 423 | "Bạn đã nhập sai quá nhiều lần. Vui lòng thử lại sau {n} phút." |
| `AUTH_LOCKED` | 423 | "Tài khoản đã bị khóa. Vui lòng liên hệ quản trị viên." |
| `PASSWORD_CHANGE_REQUIRED` | 403 | "Bạn cần đổi mật khẩu trước khi tiếp tục" — còn trong code, **không API nào trả** (QT-13) |
| `AUTH_WRONG_PASSWORD` | 400 | "Mật khẩu hiện tại không đúng" |
| `FORBIDDEN` | 403 | "Bạn không có quyền thực hiện thao tác này" |
| `NOT_FOUND` | 404 | "Không tìm thấy dữ liệu" |
| `AUTH_PHONE_EXISTS` | 409 | "Số điện thoại đã được đăng ký" |
| `PAIR_CODE_INVALID` | 400 | "Mã QR đã hết hạn hoặc đã được dùng. Vui lòng tạo mã mới." |
| `CAMERA_LIMIT` | 409 | "Mỗi người cao tuổi tối đa 4 camera" |
| `WEARABLE_NOT_AVAILABLE` | 409 | "Mã vòng tay không đúng hoặc vòng đã được dùng" |
| `PLAN_REQUIRED` | 403 | "Tính năng cần gói {Advanced / còn hiệu lực}" |
| `PACKAGE_INACTIVE` | 409 | "Gói này đã ngừng bán" |
| `SUBSCRIPTION_TIER_CONFLICT` | 409 | "Gói hiện tại còn hạn. Chỉ gia hạn được cùng loại gói." |
| `ELDER_HAS_ACTIVE_SUBSCRIPTION` | 409 | "Không thể xóa khi còn gói hiệu lực hoặc sự cố đang mở" |
| `RESPONDER_NOT_AVAILABLE` | 409 | "Nhân viên hiện trường không còn rảnh. Vui lòng chọn người khác." |
| `INCIDENT_CLOSED` | 409 | "Sự cố đã đóng" |
| `INCIDENT_HAS_ACTIVE_MISSION` | 409 | "Sự cố còn nhiệm vụ cứu hộ đang chạy. Hãy hủy nhiệm vụ trước." |
| `MISSION_INVALID_TRANSITION` | 409 | "Không thể chuyển sang trạng thái này" |
| `RESPONDER_HAS_ACTIVE_MISSION` | 409 | "Bạn đang có nhiệm vụ chưa hoàn tất" |
| `LIVE_NOT_AVAILABLE` | 409 | "Camera đang mất kết nối" |
| `CAMERA_NOT_APPROVED` | 409 | "Camera chưa được Admin duyệt" |
| `RATE_LIMITED` | 429 | "Bạn thao tác quá nhanh. Vui lòng thử lại sau." |
| `PAYMENT_GATEWAY_ERROR` | 502 | "Cổng thanh toán đang lỗi. Vui lòng thử lại." |
| `MEDIA_UPLOAD_FAILED` | 502 | "Chưa tải được ảnh lên. Vui lòng thử lại." |
| `INTERNAL_ERROR` | 500 | "Hệ thống đang gặp sự cố. Vui lòng thử lại sau." |

## 4. Đặc tả chi tiết FR

Mỗi FR ghi: **tác nhân / tiền điều kiện / hậu điều kiện**, màn hình (mã FSD), luồng chính, ngoại lệ, validate, quy tắc,
tiêu chí chấp nhận (**AC**, Given–When–Then). Cột dữ liệu: collection (C = tạo, R = đọc, U = sửa, D = xóa).

### M1 — Tài khoản

#### FR-01 — Đăng ký tài khoản người thân
- **Tác nhân / Tiền / Hậu:** Khách trên app (E01 → "Đăng nhập" → F01 → "Đăng ký") / có mạng / *Thành công:* `users`
  `FAMILY` `ACTIVE` + `profiles`, đã đăng nhập; *Thất bại:* không tạo dữ liệu. **Màn hình:** F02.
- **Luồng chính:**

  | # | Người dùng | Hệ thống | Dữ liệu |
  |---|-----------|----------|---------|
  | 1 | Nhập họ tên, ngày sinh, SĐT, mật khẩu, nhập lại mật khẩu | Validate khi rời ô | — |
  | 2 | Tick "Tôi đồng ý Điều khoản sử dụng và Chính sách dữ liệu cá nhân" (có link xem) | Bật nút "Đăng ký" | — |
  | 3 | Bấm "Đăng ký" | Kiểm tra SĐT chưa có; tạo tài khoản (lưu thời điểm + phiên bản điều khoản) và hồ sơ cá nhân; đăng nhập (FR-02) → F04 trống với nút "Thêm người cao tuổi" | C: users, profiles |

- **Ngoại lệ:** 3a. SĐT đã có → `AUTH_PHONE_EXISTS`. 3b. Quá 5 lần đăng ký / IP / giờ → `RATE_LIMITED`. \*. Mất mạng →
  "Không có kết nối mạng", giữ dữ liệu đã nhập (trừ mật khẩu).
- **Validate:** Họ tên V-NAME · Ngày sinh V-DOB (không bắt buộc) · SĐT V-PHONE, duy nhất · Mật khẩu V-PASS · Nhập lại trùng
  mật khẩu ("Mật khẩu nhập lại không khớp") · ô đồng ý bắt buộc.
- **Quy tắc:** QT-01. **Không OTP** (D-46) — không xác minh quyền sở hữu SĐT (rủi ro R-07 của BRD).
- **AC:** Given SĐT `0912000001` chưa đăng ký — When đăng ký hợp lệ — Then tài khoản `FAMILY` `ACTIVE`, có hồ sơ cá nhân,
  app ở F04. Given SĐT đã có — Then `AUTH_PHONE_EXISTS`, không tạo bản ghi nào.

#### FR-02 — Đăng nhập / đăng xuất
- **Tác nhân:** Người thân, nhân viên hiện trường (app F01); Admin, nhân viên theo dõi (CMS C01). **Hậu:** phiên mới
  (hạn CFG-13); app đăng ký push token.
- **Luồng chính (app):** F01 nhập SĐT + mật khẩu → đúng, `ACTIVE` → theo vai trò: `FAMILY` → F04 (Chế độ người thân),
  `RESPONDER` → R01 (Chế độ nhân viên hiện trường). `MONITOR`/`ADMIN` đăng nhập trên app → `FORBIDDEN` "Tài khoản này dùng
  trên Web CMS". Gửi push token (`PUT /me/push-token`).
- **Luồng chính (CMS):** C01 nhập SĐT + mật khẩu → `MONITOR` → C04; `ADMIN` → C09 (không còn bước TOTP). `FAMILY`/`RESPONDER` → `FORBIDDEN`
  "Tài khoản này dùng trên ứng dụng di động".
- **Có cờ mật khẩu tạm** (QT-13): app và CMS vào trang chủ bình thường; F03 / C03 hiện lời nhắc nên đổi.
- **Đăng xuất:** xác nhận → hủy phiên, gỡ push token thiết bị → app về E01 (máy chưa gắn) hoặc E03 (máy là máy NCT), CMS về C01.
- **Chọn chế độ khi mở app:** máy đã gắn làm máy NCT → **E03** (Chế độ NCT, không nhớ phiên đăng nhập); máy chưa gắn + có
  phiên → F04 hoặc R01 theo vai trò; chưa có phiên → E01.
- **Ngoại lệ:** sai → `AUTH_INVALID`; sai liên tiếp CFG-10 → `AUTH_TEMP_LOCKED`; bị khóa → `AUTH_LOCKED`.
- **AC:** Given sai mật khẩu 5 lần — Then khóa 15 phút, nhập đúng trong thời gian khóa vẫn `AUTH_TEMP_LOCKED`. Given tài
  khoản `RESPONDER` đăng nhập app — Then vào R01. Given `MONITOR` đăng nhập app — Then `FORBIDDEN`.

#### ~~FR-03 — Xác thực TOTP cho Admin~~ (bỏ)
- **Đã bỏ trong code ngày 2026-12-09** (commit `f69722c` "remove admin TOTP, admin logs in with password only"): không còn
  `/auth/totp/*`, màn C02, trường `users.totpSecret` / `totpEnabled`, script `reset-totp`, mã lỗi `AUTH_TOTP_INVALID`. Admin đăng
  nhập như nhân viên khác (FR-02); vẫn có khóa tạm CFG-10 và giới hạn 10 lần đăng nhập / IP / phút (NFR-15).
- **Việc của nhóm:** RDS (sơ đồ UC Admin "Verify TOTP Code"), bộ Word SWP391 còn ghi TOTP — sửa khi cập nhật bộ nộp.

#### FR-04 — Quên / đổi mật khẩu
- **Quên:** F01 / C01 có "Quên mật khẩu" → hiện "Vui lòng liên hệ trung tâm ElderCare để đặt lại mật khẩu" + SĐT hỗ trợ (CFG-16, nút gọi)
  (hằng số). Admin đặt lại ở FR-60 / FR-61 sau khi gọi xác minh → QT-13.
- **Đổi** (F03, C03): mật khẩu hiện tại + mới + nhập lại → đổi → các phiên khác hết hiệu lực (QT-14), giữ phiên hiện tại.
- **Ngoại lệ / validate:** sai mật khẩu hiện tại → `AUTH_WRONG_PASSWORD` (tính vào CFG-10) · mới trùng cũ → "Mật khẩu mới phải
  khác mật khẩu hiện tại" · mới theo V-PASS · nhập lại không khớp.
- **AC:** Given Admin đặt lại mật khẩu cho A — When A đăng nhập bằng mật khẩu tạm — Then đăng nhập được, `me.mustChangePassword = true`
  (app vào trang chủ bình thường; F03 / C03 hiện lời nhắc nên đổi); đổi xong → cờ `false`, phiên khác hết hiệu lực.

#### FR-05 — Hồ sơ cá nhân
- Mỗi tài khoản có 1 hồ sơ (`profiles`: họ tên, ngày sinh — theo ERD `User 1 — Has — 1 Profile`). Xem / sửa ở F03 (app),
  C03 (CMS). SĐT và vai trò chỉ xem. Validate V-NAME, V-DOB.
- **AC:** Given người thân sửa họ tên — Then tên mới hiện ở F03 và ở danh sách người dùng C09.

### M2 — Hồ sơ NCT & thiết bị

#### FR-10 — Quản lý hồ sơ NCT
- **Tác nhân / Hậu:** Người thân / `elders` `ACTIVE`, `familyId` = người tạo. **Màn hình:** F04 (danh sách), F05 (thêm/sửa), F06 (trang NCT).
- **Danh sách (F04):** thẻ mỗi NCT: tên, tuổi, **gói hiện tại + hạn** (hoặc "Chưa có gói"), máy NCT đã gắn chưa, sự cố đang mở.
- **Thêm / sửa (F05)** — các ô theo **Giấy khám sức khỏe Mẫu số 03** (phần hành chính + "Tiền sử bệnh"), 6 thẻ:
  1. **Thông tin cá nhân:** họ tên (V-NAME, bắt buộc), giới tính, ngày sinh (V-DOB, bắt buộc), **số CCCD / hộ chiếu** (V-IDNUMBER,
     không bắt buộc), **nhóm máu** (A / B / AB / O, không bắt buộc — chưa có Rh).
  2. **Nơi ở và liên lạc:** **địa chỉ** (bắt buộc, ≤ 300 ký tự — dùng cho cứu hộ), SĐT NCT (V-PHONE, không bắt buộc).
  3. **Tiền sử bản thân:** tick nhiều trong **đủ 21 bệnh, tật** của Mẫu số 03 (đúng thứ tự trên giấy, hiển thị theo 7 nhóm) +
     ô "Bệnh khác (ghi rõ)" (mục 22, V-TEXT).
  4. **Tiền sử gia đình** (câu hỏi Có / Không + ô chữ, V-TEXT). 5. **Đang điều trị** — bệnh, thuốc, liều (Có / Không + ô chữ).
  6. **Ghi chú cho trung tâm** (V-TEXT). Lưu → F06 (thêm) / màn trước (sửa).
  Tiền sử bệnh hiện ở F06 (tóm tắt), F08, C05, C07 và R02 (nhân viên hiện trường — nhóm máu,
  bệnh, thuốc đang dùng). Dữ liệu cũ dùng mã gộp (`NEURO_MENTAL`, `SENSORY`) tự đổi sang mã mới khi đọc.
- **Xóa:** theo QT-12; vi phạm → `ELDER_HAS_ACTIVE_SUBSCRIPTION`. Hỏi xác nhận "Xóa hồ sơ {tên}? Máy NCT sẽ bị gỡ, camera và
  hồ sơ y tế bị xóa."
- **Quy tắc:** QT-02, QT-12.
- **AC:** Given người thân A — Then không xem / sửa được NCT của người thân B (`FORBIDDEN`). Given NCT có gói còn hạn —
  When xóa — Then `ELDER_HAS_ACTIVE_SUBSCRIPTION`.

#### FR-11 — Quản lý hồ sơ y tế
- **Tác nhân:** Người thân (thêm / sửa / xóa); nhân viên theo dõi được giao (xem — FR-42). **Màn hình:** F08, F09; CMS C05, C07.
- **Bản ghi** (`medical_records`, nhiều bản ghi / NCT — ERD `Elderly 1 — Has — N Medical_record`) = **một lần khám sức khỏe**
  theo Giấy khám sức khỏe Mẫu số 03: **ngày khám** (bỏ trống = hôm nay, không ở tương lai), **nơi khám**;
  **I. Khám thể lực** — chiều cao 50–250 cm, cân nặng 20–250 kg, mạch 20–250, huyết áp tâm thu 50–300 / tâm trương 30–200 mmHg
  (nhận dấu phẩy thập phân), **BMI** tự tính; **II. Khám lâm sàng** — tuần hoàn, hô hấp, tiêu hóa, thận - tiết niệu - sinh dục,
  nội tiết, cơ - xương - khớp, thần kinh, tâm thần, ngoại khoa, da liễu, mắt, tai - mũi - họng, răng - hàm - mặt; **III. Cận lâm
  sàng** — huyết học, đường máu, urê, creatinin, GOT, GPT, nước tiểu, X-quang tim phổi, khác; **IV. Kết luận** + **phân loại sức
  khỏe** I–V (Bộ Y tế). Mọi ô kết quả không bắt buộc (V-TEXT với ô chữ) nhưng phải có **ít nhất một kết quả hoặc ảnh giấy khám**
  ("Nhập ít nhất một kết quả khám hoặc đính kèm ảnh giấy khám"). **Tệp** (V-FILE, tùy chọn, Cloudinary — QT-16). Bản ghi
  cũ (một đoạn chữ) đã chuyển sang ô Kết luận.
- **F08:** thẻ **Tiền sử bệnh** (từ hồ sơ NCT — FR-10, nút Sửa → F05) rồi danh sách lần khám, mới nhất trước (ngày, nơi khám,
  nhãn phân loại, huyết áp — đỏ khi ≥ 140/90, mạch, BMI, đường máu, kết luận, 📎). F09 thêm/sửa theo 4 mục; xóa có xác nhận
  (xóa luôn tệp trên Cloudinary).
- **AC:** Given người thân thêm lần khám có kết luận "Tăng huyết áp" — Then nhân viên theo dõi được giao thấy ở C05 và C07 của
  sự cố NCT đó; nhân viên khác không thấy. Given không nhập kết quả nào và không có tệp — Then `VALIDATION_ERROR` ô `exam`.

#### FR-12 — Gắn điện thoại NCT bằng QR (theo BP 1.2.1 của RDS)
- **Tác nhân / Tiền / Hậu:** Người thân (máy mình, F07); NCT (máy NCT ở E01) / NCT đã có hồ sơ / *Thành công:* `elders.device`
  có khóa thiết bị (băm), push token máy NCT; máy NCT vào E02 → E03.
- **Luồng chính:**

  | # | Người thân (F07) | Máy NCT (E01) | Hệ thống | Dữ liệu |
  |---|-----------------|---------------|----------|---------|
  | 1 | Ở F06 bấm "Gắn máy người cao tuổi" | — | Tạo **mã gắn máy** ngẫu nhiên 1 lần, hạn CFG-01; F07 hiện QR `eldercare://pair?code=<mã>` + đồng hồ đếm ngược | U: elders.pairCode |
  | 2 | — | Mở app (chưa gắn) → E01 bật camera quét QR | — | — |
  | 3 | — | Quét QR | Kiểm tra mã còn hạn, chưa dùng → cấp **khóa thiết bị** (trả 1 lần), xóa mã; máy cũ (nếu có) mất hiệu lực | U: elders.device |
  | 4 | F07 tự chuyển "Đã gắn máy" (hỏi trạng thái mỗi 2 giây) → F06 | E02 kiểm tra quyền → E03 | — | — |

- **Ngoại lệ:** 3a. Mã hết hạn / đã dùng / sai → máy NCT báo `PAIR_CODE_INVALID` (đọc bằng giọng nói); F07 có nút "Tạo mã
  mới" (BP: *Expired? Yes → Request new QR code*). 1a. Hết hạn khi đang hiện → F07 tự đổi sang nút "Tạo mã mới".
- **Gỡ máy:** F06 → "Gỡ máy người cao tuổi" → khóa thiết bị hết hiệu lực; máy NCT nhận `DEVICE_KEY_INVALID` → về E01.
- **AC:** Given QR tạo lúc 10:00 — When quét lúc 10:06 — Then `PAIR_CODE_INVALID`. Given gắn máy mới cho NCT đã có máy —
  Then máy cũ gọi API bị `DEVICE_KEY_INVALID`.

#### FR-13 — Quản lý camera
- **Tác nhân:** Người thân. **Màn hình:** F10 (danh sách), F11 (thêm/sửa).
- **Hai loại** (chọn lúc thêm, không đổi được khi sửa):
  - **Camera Imou (Wi-Fi)** — người nhà **không cần biết RTSP**: quét mã dưới đáy camera (điền **số serial** + **mã thiết bị /
    Safety Code**) → hệ thống gắn camera vào tài khoản ElderCare trên **Imou Open Platform**; camera ở mạng nào cũng được.
    Safety Code chỉ dùng để gắn, **không lưu**; serial không đổi được khi sửa. Lỗi theo ô: không tìm thấy serial · camera còn
    thuộc tài khoản Imou Life khác · sai mã thiết bị / camera chưa có Internet · máy chủ chưa cấu hình Imou. Xóa → gỡ khỏi tài
    khoản ElderCare (người nhà gắn lại được vào Imou Life). Trạng thái ONLINE / OFFLINE hỏi cloud mỗi 60 giây.
  - **Camera khác (RTSP)** — **địa chỉ RTSP** (V-RTSP; tài khoản camera nằm trong địa chỉ — lưu **mã hóa**); camera phải cùng
    mạng với máy chủ. Sửa: bỏ trống địa chỉ = giữ.
- **Trường chung:** **số serial** (V-SERIAL, bắt buộc, không trùng toàn hệ thống — mã quản lý in trên tem), tên (2–50 ký tự, không
  trùng trong cùng NCT), **vị trí phòng** (`roomLocation`, bắt buộc, ≤ 50), bật/tắt giám sát.
- **Duyệt camera (2026-12-15):** camera mới thêm ở trạng thái **Chờ duyệt**; Admin duyệt / từ chối (lý do ≤ 200 ký tự) ở C12
  (FR-63) → `CAMERA_APPROVED` / `CAMERA_REJECTED` tới người thân. Chưa duyệt / bị từ chối → AI không phân tích, không xem trực
  tiếp (`CAMERA_NOT_APPROVED`). Sửa camera bị từ chối, hoặc đổi nguồn hình (RTSP / serial) của camera đã duyệt → **chờ duyệt lại**.
  Camera tạo trước khi có bước duyệt coi như đã duyệt.
- **F10:** mỗi camera: tên, phòng, chip trạng thái (Đang hoạt động / Mất kết nối / Đã tắt giám sát / **Chờ duyệt** / **Bị từ
  chối** + lý do), lần hoạt động cuối, nút "Xem trực tiếp" (FR-41, chỉ khi đã duyệt và đang hoạt động).
- Thêm / sửa → dịch vụ AI nhận danh sách camera (đã duyệt) mới trong ≤ 60 giây (HLD). Tối đa CFG-14 camera (`CAMERA_LIMIT`).
- **AC:** Given NCT có 4 camera — When thêm camera thứ 5 — Then `CAMERA_LIMIT`. Given camera tắt giám sát hoặc chưa duyệt — Then
  AI không phân tích. Given serial đã gắn với camera của NCT khác — Then lỗi ô serial.

#### FR-14 — Ghép vòng tay (Advanced)
- **Tác nhân / Tiền:** Người thân / NCT có gói **Advanced** còn hiệu lực (khác → `PLAN_REQUIRED`); vòng tay do trung tâm
  gửi kèm gói, có **mã vòng** in QR trên hộp. **Màn hình:** F13.
- **Luồng chính:** F13 → "Ghép vòng tay" → quét QR mã vòng (hoặc nhập tay) → hệ thống kiểm tra vòng có trong kho, trạng
  thái `IN_STOCK` → gán vòng cho NCT (`ASSIGNED`, `elderId`) → máy NCT nhận mã vòng (lần gọi `GET /device/me` kế tiếp) và
  **tự kết nối BLE** với vòng có tên quảng bá chứa mã đó → F13 hiện trạng thái "Đã kết nối", pin, đang đeo. Ghép / gỡ xong
  hệ thống push `WEARABLE_CHANGED` tới máy NCT để nối / ngắt ngay (không chờ lượt hỏi 60 giây); F13 tự hỏi lại mỗi 5 giây.
- **Gỡ vòng:** F13 "Gỡ vòng tay" → vòng về `IN_STOCK` (Admin thu hồi vật lý ngoài hệ thống).
- **Ngoại lệ:** mã sai / vòng đã gán / hỏng → `WEARABLE_NOT_AVAILABLE`. Mỗi NCT 1 vòng (ERD `Elderly 1 — Wears — 1 Wearable`).
- **AC:** Given NCT gói Basic — When ghép vòng — Then `PLAN_REQUIRED`. Given vòng đã gán cho NCT khác — Then `WEARABLE_NOT_AVAILABLE`.

### M3 — Gói & thanh toán

#### FR-20 — Xem danh sách gói
- **Màn hình:** F15. Hiện các gói `ACTIVE` (đang bán) do Admin định nghĩa: tên, loại (**Basic** / **Advanced**), thời hạn
  (ngày), giá, bảng so sánh hai loại (BRD §1). Phần trên cùng: **gói hiện tại** của NCT đang chọn, ngày hết hạn, số ngày
  còn lại (tính — QT-03), lịch sử đăng ký gói.

#### FR-21 — Đăng ký gói & thanh toán
- **Tác nhân / Tiền / Hậu:** Người thân / NCT của mình / *Thành công:* `subscriptions` `PENDING` + `payments` `PENDING`, mở
  trang thanh toán; kích hoạt ở FR-22. **Màn hình:** F15 → F16 → (trình duyệt cổng) → F17.
- **Luồng chính:**

  | # | Người thân | Hệ thống | Dữ liệu |
  |---|-----------|----------|---------|
  | 1 | Ở F15 chọn gói → F16 | Hiện tóm tắt: NCT, gói, thời hạn, **ngày bắt đầu dự kiến** (QT-04), số tiền | — |
  | 2 | Tick **"Đồng ý Điều khoản dịch vụ"** và **"Cho phép nhân viên trung tâm xem camera và dữ liệu sức khỏe của {tên NCT}"** (bắt buộc cả hai) | Bật chọn cổng | — |
  | 3 | Chọn **VNPay** hoặc **MoMo** → "Thanh toán" | Kiểm tra gói `ACTIVE`, QT-04; tạo đăng ký + đơn (mã đơn ngẫu nhiên, số tiền = giá gói, lưu đồng ý); gọi cổng lấy `payUrl` | C: subscriptions, payments |
  | 4 | Thanh toán trên trang cổng (trình duyệt) | Cổng gửi IPN → FR-22 | — |
  | 5 | Quay lại app | F17 hỏi trạng thái đơn mỗi 2 giây tối đa 60 giây: `PAID` → "Đăng ký thành công"; `FAILED`/hết CFG-09 → "Thanh toán chưa thành công" + nút thử lại | R: payments |

- **Ngoại lệ:** 3a. Gói ngừng bán → `PACKAGE_INACTIVE`. 3b. Khác loại gói đang hiệu lực → `SUBSCRIPTION_TIER_CONFLICT`. 3c.
  Cổng lỗi → `PAYMENT_GATEWAY_ERROR`, đơn `FAILED`.
- **Quy tắc:** QT-03, QT-04. Trang trả về (return URL) **không** kích hoạt gì.
- **AC:** Given NCT đang Basic còn hạn đến 31/12 — When mua Basic 30 ngày — Then ngày bắt đầu 31/12. When mua Advanced — Then `SUBSCRIPTION_TIER_CONFLICT`.

#### FR-22 — Kích hoạt gói qua IPN & hiệu lực gói
- **Tác nhân:** Cổng thanh toán (IPN), hệ thống.
- **Xử lý IPN:** kiểm **chữ ký** (VNPay HMAC-SHA512 / MoMo HMAC-SHA256) → tìm đơn theo mã → so **số tiền** → nếu đơn
  `PENDING`: trong **một transaction** cập nhật đơn `PAID` (có điều kiện `status: PENDING` — idempotent) và đăng ký `ACTIVE`
  (tính `startDate`, `endDate = startDate + durationDays`) → push `SUBSCRIPTION_ACTIVE` → nếu NCT chưa được phân công thì hiện
  ở danh sách "Chưa phân công" của Admin (FR-64). Kết quả thất bại từ cổng → đơn `FAILED`.
- **Đơn quá hạn:** đơn `PENDING` quá CFG-09 hiển thị là **hết hạn** (tính khi đọc); IPN hợp lệ tới muộn **vẫn kích hoạt**.
- **Hiệu lực:** QT-03; hết `endDate` → NCT tự ngừng được theo dõi (QT-11) — không cần job.
- **Ngoại lệ:** sai chữ ký / sai số tiền → trả mã lỗi theo chuẩn cổng, **không** đổi dữ liệu, ghi log cảnh báo.
- **AC:** Given IPN hợp lệ gửi 2 lần — Then gói chỉ kích hoạt 1 lần. Given IPN sai số tiền — Then đơn vẫn `PENDING`.

### M4 — Phát hiện sự cố

#### FR-30 — Phát hiện ngã qua camera (AI)
- **Tác nhân:** Dịch vụ AI, Camera IP, Cloudinary. **Tiền:** camera bật giám sát; NCT có gói còn hiệu lực (QT-11).
- **Luồng:** AI lấy danh sách camera cần phân tích từ backend mỗi 60 giây → đọc RTSP, giữ bộ đệm 10 giây → phát hiện tư thế
  ngã (độ tin cậy ≥ CFG-07, nằm ≥ CFG-07) → gửi backend **ảnh + clip 10 giây** + mã camera + thời điểm → backend tải lên
  **Cloudinary** → tạo sự cố nguồn `CAMERA` (hoặc gộp — QT-05) với người xử lý theo QT-06 → `INCIDENT_NEW` tới CMS (FR-43).
- **Ngoại lệ:** Cloudinary lỗi → vẫn tạo sự cố, đánh dấu media "đang tải", thử lại 3 lần (HLD). AI mất luồng camera → báo
  `OFFLINE` (FR-33).
- **AC:** Given ngã dựng cảnh trước camera của NCT có gói — Then sự cố có ảnh + clip hiện ở C06 của nhân viên được giao ≤ 15 giây.

#### FR-31 — Thu nhịp tim & phát hiện nhịp tim bất thường (Advanced)
- **Tác nhân:** Vòng tay → máy NCT (dịch vụ nền) → backend.
- **Thu:** máy NCT nhận nhịp tim (BLE Heart Rate), **SpO2**, trạng thái đeo, pin (§7) → mỗi CFG-04 gửi 1 bản ghi `{bpm, spo2,
  worn, battery, time}` (`spo2` rỗng khi vòng chưa đo được); mất mạng → giữ trong bộ nhớ tối đa 1 giờ, gửi bù kèm thời điểm thật. Chỉ lưu khi đang đeo.
- **Phát hiện (ở backend):** mỗi lần nhận, nếu **mọi** bản ghi đang đeo trong CFG-03 gần nhất (≥ 6 bản ghi) đều < hoặc > ngưỡng
  CFG-02 → tạo sự cố nguồn `HEART_RATE` (hoặc gộp — QT-05), lưu chuỗi nhịp tim trong khoảng đó vào sự cố.
- **SpO2 (D-56):** chỉ lưu và hiển thị (FR-42); **không** có ngưỡng, **không** tạo sự cố.
- **Ghi chú với RDS:** RDS mô tả "AI Detection Service" nhận cả nhịp tim; bản hiện thực dùng **quy tắc ngưỡng ở backend**
  (đơn giản, giải thích được), dịch vụ AI chỉ xử lý camera.
- **AC:** Given giả lập nhịp tim 140 liên tục 2 phút — Then 1 sự cố `HEART_RATE`. Given 135 nhưng có 1 bản ghi 120 trong 2 phút — Then không có sự cố.

#### FR-32 — Gửi SOS kèm GPS
- **Tác nhân:** NCT (E03 hoặc **nút trên vòng tay** — D-57). **Nút trên vòng:** giữ CFG-12 → vòng báo `sosButton` (§7) → máy NCT
  chạy tiếp luồng dưới từ bước lấy GPS và mở E04 (cần dịch vụ nền đang chạy, vòng đang kết nối).
- **Luồng:** giữ nút SOS **CFG-12** (vòng tiến trình + rung) → lấy vị trí GPS (chờ tối đa 10 giây,
  không có thì gửi không vị trí) → gửi → E04 "Đã gửi yêu cầu trợ giúp" (giọng nói). Có gói còn hiệu lực → sự cố nguồn `SOS`
  có vị trí (hoặc gộp, cập nhật vị trí — QT-05); không có → `SOS_NO_PLAN` tới người thân (QT-11), E04 đọc "Đã báo người thân".
- **Mất mạng:** thử lại mỗi 10 giây tới khi gửi được, E04 hiện "Đang gửi…". **Không** tự gọi điện (D-52).
- **"Tôi ổn" — NCT tự hủy (2026-12-17):** khi NCT đang có sự cố mở, nút SOS ở E03 đổi thành nút xanh **"Tôi ổn"** (chạm 1 lần) →
  sự cố đang mở của NCT (mọi nguồn) `CLOSED` kết quả `ELDER_OK`; nhiệm vụ đang chạy `CANCELLED` (`cancelledBy = ELDER`, lý do "NCT
  tự báo đã ổn"), NV hiện trường về Rảnh + `MISSION_CANCELLED`; người thân nhận `INCIDENT_CLOSED`; CMS cập nhật realtime. Không còn
  sự cố mở → `INCIDENT_CLOSED`.
- **AC:** Given NCT có gói giữ SOS 3 giây — Then C06 có sự cố `SOS` với vị trí ≤ 15 giây. Given thả tay ở giây thứ 2 — Then không gửi.
  Given giữ nút trên vòng 3 giây — Then như giữ nút trên E03. Given sự cố SOS đang có nhiệm vụ `ASSIGNED` — When NCT bấm "Tôi ổn" —
  Then sự cố `ELDER_OK`, nhiệm vụ `CANCELLED`, NV hiện trường Rảnh.

#### FR-33 — Trạng thái thiết bị
- **Camera:** AI báo `ONLINE`/`OFFLINE` khi đổi trạng thái. **Vòng tay:** pin, đang đeo, lần cuối có dữ liệu. **Máy NCT:**
  lần cuối gọi API. Mất kết nối theo QT-10 → `DEVICE_OFFLINE` tới người thân (1 lần mỗi lần chuyển trạng thái); pin < CFG-06
  → `WEARABLE_LOW_BATTERY` (1 lần / ngày).
- Hiển thị: F06, F10, F13 (người thân); C04, C05 (nhân viên theo dõi); C12 (Admin).
- **AC:** Given vòng tay tắt 3 phút — Then C04 hiện vòng tay "Mất kết nối" và người thân nhận 1 thông báo.

#### FR-34 — Phát hiện ngã qua vòng tay (Advanced)
- **Tác nhân:** Vòng tay → máy NCT (dịch vụ nền) → backend.
- **Phát hiện (ở vòng tay):** gia tốc kế MPU6050 theo CFG-17, **chỉ khi đang đeo hoặc vừa đeo trong 10 giây trước** (cảm biến nhịp tim thấy da; D-60, chủ dự án quyết định 2026-12-17, thay
  D-59) → vòng báo `fallAlert` (§7) một lần. Vòng không đeo bị rơi → không báo.
- **Luồng:** máy NCT nhận `fallAlert` → lấy GPS (như FR-32, tối đa 10 giây) → `POST /device/sos` với `cause = FALL` → backend tạo
  sự cố nguồn `WEARABLE_FALL` có vị trí (hoặc gộp — QT-05), bắn `INCIDENT_NEW` → E04 đọc "Phát hiện ngã — đã báo trung tâm".
- **Hủy (D-58, sửa 2026-12-17):** không đếm ngược trước khi gửi; sau khi gửi NCT có thể bấm **"Tôi ổn"** ở E03 (FR-32) để hủy
  sự cố. Báo nhầm mà NCT không bấm → nhân viên gọi lại và đóng `NO_ACTION`.
- **Ngoại lệ:** không có Advanced còn hiệu lực → `PLAN_REQUIRED`, máy NCT bỏ (QT-11). Mất mạng → thử lại như FR-32.
- **AC:** Given NCT Advanced đeo vòng, thả rơi vòng xuống đệm rồi để yên — Then C06 có sự cố `WEARABLE_FALL` ≤ 15 giây. Given vòng
  không đeo (đã tháo quá 10 giây) bị thả rơi — Then không có sự cố (D-60). Given NCT gói Basic — Then không có sự cố.

### M5 — Theo dõi & xử lý sự cố (theo BP 1.2.2 của RDS)

#### FR-40 — Danh sách NCT được giao (realtime)
- **Tác nhân:** Nhân viên theo dõi. **Màn hình:** C04.
- **Nội dung:** NCT có `assignedTo` = mình + NCT có gói còn hiệu lực **chưa phân công** (nhãn "Chưa phân công" — QT-02).
  Mỗi dòng: tên, tuổi, loại gói & hạn, **nhịp tim mới nhất** (Advanced, tô đỏ nếu ngoài ngưỡng), trạng thái camera / vòng
  tay / máy NCT, **sự cố đang mở** (nguồn, thời gian). Sắp xếp: có sự cố mở lên đầu.
- **Realtime:** cập nhật qua Socket.IO (sự cố, trạng thái thiết bị) và làm mới nhịp tim mỗi CFG-04.
- Bấm dòng → C05 (BP: *Open elderly detail*). Từ C05 nhân viên có thể **tạo sự cố** khi thấy dấu hiệu bất thường (FR-44).
- **AC:** Given NCT X giao cho A — Then nhân viên B không thấy X ở C04 và gọi API dữ liệu X bị `FORBIDDEN`.

#### FR-41 — Xem camera trực tiếp
- **Tác nhân:** Người thân (F12 — NCT của mình); nhân viên theo dõi (C05, C07 — NCT được giao, D-44).
- **Luồng:** bấm "Xem trực tiếp" → backend kiểm tra quyền (QT-02), camera `ONLINE` → cấp **phiên xem** (token 1 lần, hạn CFG-11)
  → luồng HLS từ máy chủ xem trực tiếp. Hết CFG-11 → dừng, nút "Xem tiếp".
- **Ngoại lệ:** camera mất kết nối → `LIVE_NOT_AVAILABLE`.
- **AC:** Given token phiên xem đã hết hạn — Then máy chủ xem trực tiếp từ chối luồng.

#### FR-42 — Xem dữ liệu sức khỏe
- **Tác nhân:** Người thân (F14, F08); nhân viên theo dõi (C05).
- **Nhịp tim (Advanced):** giá trị mới nhất (làm mới mỗi CFG-04), biểu đồ 1 giờ / 24 giờ / 7 ngày (trung bình theo phút /
  giờ), số lần ngoài ngưỡng; dữ liệu ≤ CFG-08. **SpO2** mới nhất hiện cạnh nhịp tim, chữ nhỏ (không biểu đồ, không tô đỏ; bỏ
  chữ "tham khảo" theo chủ dự án 2026-12-14). Không có Advanced → thẻ khóa "Cần gói Advanced" (`PLAN_REQUIRED`).
- **Hồ sơ y tế:** FR-11 (nhân viên chỉ xem).
- **AC:** Given nhịp tim mới nhất gửi lúc t — Then hiện ở F14 / C05 trước t + 15 giây.

#### FR-43 — Nhận cảnh báo sự cố
- **Tác nhân:** Nhân viên theo dõi. **Màn hình:** C06 (danh sách sự cố đang mở) + thông báo nổi + **âm báo** ở mọi màn CMS.
- **Luồng:** sự cố mới / phát hiện gộp → Socket.IO `incident.new` tới **người xử lý** (QT-06); sự cố NCT chưa phân công →
  tới **mọi** nhân viên theo dõi đang mở CMS. Thông báo nổi: tên NCT, nguồn (Camera / Nhịp tim / SOS / Nhân viên), thời gian,
  nút "Mở" → C07. Âm báo lặp tới khi nhân viên bấm "Xử lý" hoặc mở C07.
- **Mất socket:** CMS tự nối lại; C06 tự tải lại danh sách mỗi 30 giây (dự phòng).
- **AC:** Given 2 nhân viên A (được giao) và B — When có sự cố của NCT giao cho A — Then chỉ CMS của A kêu.

#### FR-44 — Xử lý sự cố
- **Tác nhân:** Nhân viên theo dõi (người xử lý của sự cố, hoặc bất kỳ nhân viên nếu NCT chưa phân công — người bấm "Xử lý"
  đầu tiên thành người xử lý). **Màn hình:** C07.
- **Xem chi tiết (include View Incident Details):** NCT (tên, tuổi, **địa chỉ**, SĐT để gọi lại), nguồn + thời gian, **ảnh/clip**
  (URL có chữ ký), **vị trí GPS** (SOS, mở bản đồ), chuỗi nhịp tim (nguồn nhịp tim), **hồ sơ y tế**, camera (xem trực tiếp —
  FR-41), **phản hồi của người thân** (chưa trả lời / cần hỗ trợ / tự xử lý — FR-46), nhiệm vụ cứu hộ, lịch sử thao tác.
- **Thứ tự theo swimlane 1.2.2:** Tạo / nhận sự cố → người thân trả lời → chọn **kiểu điều phối**: *nhân viên hiện trường*
  (có người rảnh → giao; không → gọi xe ngoài) hoặc *xe bên ngoài*. Nhân viên được điều người trước khi người thân trả lời (QT-17).
- **Hành động:**

  | Hành động | Điều kiện | Hệ thống | Dữ liệu |
  |-----------|-----------|----------|---------|
  | **Xử lý** | `NEW` | → `IN_PROGRESS`, ghi người & thời điểm; tắt âm báo | U: incidents |
  | **Đóng — không cần xử lý** (extend Close Alert) | `NEW`/`IN_PROGRESS`, không có nhiệm vụ đang chạy | Nhập ghi chú (tùy chọn) → `CLOSED` `NO_ACTION` → `INCIDENT_CLOSED` | U: incidents |
  | **Điều nhân viên hiện trường** (extend Dispatch, include View Available List) | `IN_PROGRESS`, không có nhiệm vụ đang chạy | Hiện danh sách nhân viên hiện trường `AVAILABLE` (tên, SĐT); chọn 1 → QT-07 → nhiệm vụ `ASSIGNED` → `MISSION_ASSIGNED` tới nhân viên hiện trường, `INCIDENT_DISPATCHED` tới người thân + máy NCT. Danh sách rỗng → "Không có nhân viên hiện trường rảnh — hãy gọi xe bên ngoài" | C: rescue_missions; U: users |
  | **Hủy nhiệm vụ** | Có nhiệm vụ đang chạy | Lý do (bắt buộc) → `CANCELLED` (QT-08) → `MISSION_CANCELLED` | U: rescue_missions, users |
  | **Ghi nhận gọi xe bên ngoài** (extend Record External Vehicle Call) | `IN_PROGRESS`, không có nhiệm vụ đang chạy | Nhập đơn vị (115 / bệnh viện / khác — bắt buộc), thông tin xe / biển số, ghi chú → `CLOSED` `EXTERNAL` → `INCIDENT_CLOSED` | U: incidents |
  | **Tạo sự cố** (BP: *Create incident*) | Từ C05, NCT không có sự cố mở | Ghi chú (bắt buộc) → sự cố nguồn `MANUAL`, `IN_PROGRESS`, người xử lý = mình | C: incidents |

- **Hoàn tất cứu hộ:** khi nhân viên hiện trường bấm "Hoàn tất" (FR-52) → sự cố tự `CLOSED` `RESCUED` → `INCIDENT_CLOSED`.
- **Ngoại lệ:** sự cố đã đóng → `INCIDENT_CLOSED`; người khác đã điều nhân viên hiện trường đó → `RESPONDER_NOT_AVAILABLE`
  (danh sách tải lại); còn nhiệm vụ đang chạy → `INCIDENT_HAS_ACTIVE_MISSION`.
- **Quy tắc:** QT-05..QT-09. Mọi hành động ghi vào lịch sử thao tác của sự cố (`incidents.timeline`).
- **AC:** Given 2 nhân viên điều cùng 1 nhân viên hiện trường đồng thời — Then 1 thành công, 1 `RESPONDER_NOT_AVAILABLE`.
  Given nhiệm vụ `HANDLING` — When đóng "không cần xử lý" — Then `INCIDENT_HAS_ACTIVE_MISSION`.

#### FR-45 — Lịch sử sự cố
- **Người thân** (F18 → F19): sự cố của NCT mình, lọc theo NCT / thời gian; chi tiết: nguồn, thời gian, ảnh/clip, kết quả,
  nhiệm vụ cứu hộ (tên nhân viên hiện trường, mốc trạng thái), **không** thấy ghi chú nội bộ.
- **Nhân viên theo dõi** (C08 → C07 chỉ đọc): sự cố của NCT được giao (kể cả do người khác xử lý trước khi đổi phân công),
  lọc theo NCT / nguồn / kết quả / thời gian.
- **AC:** Given sự cố đã đóng `EXTERNAL` — Then F19 hiện "Đã gọi xe bên ngoài: {đơn vị}". Given `FAMILY_HANDLED` — Then F19
  hiện "Người thân đã tự xử lý".

#### FR-46 — Người thân phản hồi sự cố (swimlane 1.2.2: *Receive incident → Can handle? → Cancel assignment*)
- **Tác nhân / Tiền:** Người thân / sự cố của NCT mình chưa `CLOSED`. **Màn hình:** F19 (mở từ push `INCIDENT_NEW` hoặc thẻ
  sự cố đang mở ở F04 / F06).
- **Luồng chính:** push `INCIDENT_NEW` (ưu tiên cao) → F19 hiện thẻ "Sự cố đang mở" với 2 nút:

  | Nút | Điều kiện | Hệ thống | Dữ liệu |
  |-----|-----------|----------|---------|
  | **Tôi tự xử lý được** | Chưa trả lời hoặc đã chọn "Cần hỗ trợ"; xác nhận "Trung tâm sẽ dừng hỗ trợ sự cố này. Tiếp tục?" | QT-17: hủy nhiệm vụ đang chạy (nếu có, lý do "Người thân tự xử lý") → `CLOSED` `FAMILY_HANDLED` → socket tới NV theo dõi, push `MISSION_CANCELLED` (NV hiện trường), `INCIDENT_CLOSED` (máy NCT) | U: incidents, rescue_missions, users |
  | **Cần trung tâm hỗ trợ** | Chưa trả lời | Lưu phản hồi → socket tới NV theo dõi (C06/C07 hiện nhãn "Người thân cần hỗ trợ") | U: incidents |

- **Ngoại lệ:** sự cố đã đóng → `INCIDENT_CLOSED` (F19 tải lại, hiện kết quả). Không trả lời → không chặn gì (QT-17).
- **AC:** Given nhiệm vụ đang `ASSIGNED` — When người thân bấm "Tôi tự xử lý được" — Then nhiệm vụ `CANCELLED`, NV hiện
  trường về Rảnh, sự cố `CLOSED` `FAMILY_HANDLED`, C07 cập nhật không cần tải lại. Given người thân chưa trả lời — Then NV theo
  dõi vẫn điều người được.

### M6 — Nhân viên hiện trường

#### FR-50 — Cập nhật trạng thái sẵn sàng
- R01 có công tắc **Rảnh / Bận**. Đang có nhiệm vụ chưa hoàn tất → không chuyển được sang Rảnh (`RESPONDER_HAS_ACTIVE_MISSION`);
  hệ thống tự chuyển Bận khi được giao, Rảnh khi nhiệm vụ hoàn tất / bị hủy (QT-08). Đăng xuất → tự chuyển Bận.
- **AC:** Given nhân viên hiện trường Bận — Then không có trong danh sách điều người ở C07.

#### FR-51 — Nhận & xem nhiệm vụ cứu hộ
- Push `MISSION_ASSIGNED` (chuông nổi bật) → mở R02: tên, tuổi NCT, **địa chỉ**, **vị trí GPS** (nếu có — nút mở Google Maps
  chỉ đường), SĐT NCT và SĐT nhân viên theo dõi (nút gọi), nguồn sự cố, lưu ý y tế (nhóm máu, bệnh tiền sử, thuốc đang dùng — FR-10).
  R01 luôn hiện nhiệm vụ đang chạy ở đầu.
- **AC:** Given được giao — Then push tới ≤ 10 giây và R02 hiện đủ địa chỉ + nút chỉ đường.

#### FR-52 — Cập nhật trạng thái cứu hộ
- R02 có **một nút theo bước** (swimlane: *Receive → Handle → Complete assignment*): "Bắt đầu xử lý" (`HANDLING`) →
  "Hoàn tất" (`COMPLETED`, ghi chú tùy chọn + **ảnh bằng chứng bắt buộc** — chụp tại chỗ, JPG/PNG ≤ 5 MB; lưu media nguồn
  `RESPONDER`, NV theo dõi xem ở C07, người thân ở F19). Mỗi bước cập nhật C07 realtime. Hoàn tất → QT-08 (sự cố `RESCUED`, nhân viên về Rảnh).
- **Ngoại lệ:** bỏ bước / nhiệm vụ đã hủy → `MISSION_INVALID_TRANSITION` ("Nhiệm vụ đã bị hủy" nếu `CANCELLED` — kể cả do
  người thân tự xử lý). Tải ảnh lên lỗi → `MEDIA_UPLOAD_FAILED`, nhiệm vụ **vẫn `HANDLING`**, sự cố chưa đóng; app giữ ảnh đã chụp để gửi lại.
- **AC:** Given nhiệm vụ `ASSIGNED` — When gửi `COMPLETED` — Then `MISSION_INVALID_TRANSITION`. Given `HANDLING` — When hoàn tất
  không kèm ảnh — Then `VALIDATION_ERROR` ô `photo`. Given `HANDLING` — When tải ảnh lên lỗi — Then `MEDIA_UPLOAD_FAILED`, nhiệm vụ vẫn `HANDLING`.

#### FR-53 — Lịch sử cứu hộ
- R03: nhiệm vụ đã `COMPLETED` / `CANCELLED` của mình, mới nhất trước: NCT, địa chỉ, thời gian giao / bắt đầu / hoàn tất, lý do hủy.
  Chạm → **R03b** chi tiết chỉ đọc (thông tin NCT, mốc trạng thái, ảnh bằng chứng của chính mình).

### M7 — Thông báo

#### FR-55 — Thông báo
- **Gửi:** theo §3.4 qua FCM (một hàm gửi duy nhất — D-50); token hỏng → xóa token. FCM lỗi → vẫn lưu bản ghi thông báo
  (người dùng xem ở F20 khi mở app).
- **Xem (F20):** người thân và nhân viên hiện trường xem danh sách thông báo, mới nhất trước, đánh dấu đã đọc; bấm → màn liên
  quan (F19 / R02 / R04 / F15 / F10 / F06). `INCIDENT_NEW` → F19 có 2 nút phản hồi (FR-46).
- **Máy NCT:** nhận `INCIDENT_DISPATCHED` → E04 "Người hỗ trợ đang đến" (giọng nói); `INCIDENT_CLOSED` → về E03;
  `WEARABLE_CHANGED` → nối / ngắt vòng ngay.
- **AC:** Given app người thân đang tắt — When có sự cố mới hoặc sự cố được điều người — Then điện thoại hiện thông báo; bấm → F19.

### M8 — Quản trị (Admin)

#### FR-60 — Quản lý tài khoản người thân
- **C09:** danh sách (tìm theo tên / SĐT, lọc trạng thái, kèm tên NCT đang quản lý), chi tiết: hồ sơ cá nhân, ngày đăng ký, mỗi
  NCT một thẻ — NV theo dõi phụ trách, gói đang chạy + 5 lần mua gần nhất, thiết bị (máy NCT, vòng tay, camera) — không dữ liệu sức khỏe. **Khóa / mở khóa** (extend Lock User Account — lý do bắt buộc; QT-14), **đặt lại mật
  khẩu** (QT-13).
- **AC:** Given khóa người thân A — Then mọi phiên của A hết hiệu lực ngay.

#### FR-61 — Quản lý tài khoản nhân viên
- **C10:** danh sách nhân viên theo dõi, nhân viên hiện trường và Admin; **tạo** (vai trò, họ tên, SĐT, mật khẩu tạm — QT-13),
  sửa họ tên, khóa / mở khóa, đặt lại mật khẩu. Cột thêm: số NCT được giao (theo dõi), trạng thái NV hiện trường **Rảnh /
  Đang làm nhiệm vụ / Chưa sẵn sàng** (mới tạo, chưa bật Rảnh hoặc đã đăng xuất).
- Không tự khóa chính mình; phải còn ≥ 1 Admin `ACTIVE`.
- **AC:** Given tạo nhân viên hiện trường — Then người đó đăng nhập app bằng mật khẩu tạm, vào R01 bình thường; F03 có lời nhắc nên đổi (QT-13).
  Nhân viên CMS cũng vậy (lời nhắc ở C03).

#### FR-62 — Quản lý gói dịch vụ
- **C11:** tạo / sửa gói: tên (2–50 ký tự), loại `BASIC`/`ADVANCED`, thời hạn (1–365 ngày), giá (V-MONEY), mô tả, **đang bán /
  ngừng bán**. Sửa giá **không** ảnh hưởng đơn đã tạo (đơn lưu số tiền riêng). Không xóa gói đã có người mua — chỉ ngừng bán;
  loại gói khóa sau khi tạo. Cột **Đang dùng** = số NCT đang dùng gói, bấm → danh sách NCT (sắp hết hạn trước). **Lịch sử** mỗi
  gói: tạo / sửa, ai, lúc nào, trường nào cũ → mới (`package_histories`).
- **AC:** Given gói ngừng bán — Then không hiện ở F15 và đơn mới bị `PACKAGE_INACTIVE`.

#### FR-63 — Quản lý thiết bị
- **Vòng tay — 5 trạng thái:** Trong kho `IN_STOCK` · Đang dùng `ASSIGNED` · **Chờ kiểm tra** `PENDING_CHECK` (đang dùng quá CFG-19
  không có tín hiệu — hệ thống tự chuyển, **vẫn gắn NCT**, kết nối lại vẫn giữ trạng thái này) · Hỏng `BROKEN` · Mất `LOST`.
  Mỗi lần đổi trạng thái ghi **nhật ký** (`wearable_events`: từ, sang, lý do, ghi chú, ai làm / hệ thống, lúc nào).
- **C12 → Vòng tay → Kho vòng tay:** lọc trạng thái (kèm số đếm), tìm mã; **nhập vòng** (mã viết hoa 3–20 ký tự chữ / số / `-`,
  model) hoặc **nhập từ Excel** (xem trước dòng hợp lệ / lỗi, nhập dòng hợp lệ, tải file kết quả); **sửa model**; menu **Xử lý**
  chỉ hiện thao tác hợp lệ: thu hồi (`ASSIGNED` → `IN_STOCK`) · báo hỏng / báo mất (lý do bắt buộc, gỡ khỏi NCT) · sửa xong
  (`BROKEN` → `IN_STOCK`) · tìm thấy (`LOST` → `IN_STOCK`); vòng **Chờ kiểm tra** chỉ có **"Báo nhân viên trực"** = NV theo dõi
  được phân công cho NCT (chưa phân công → khóa + đường tới C13; đã báo chưa xong → khóa) → FR-66. **Chi tiết** vòng: thông tin,
  lần báo hỏng / mất / chờ kiểm tra gần nhất, nhật ký, lịch sử báo nhân viên, hướng dẫn xử lý theo trạng thái.
- **C12 → Vòng tay → Đang dùng:** mọi NCT đang có vòng gắn — đang đeo / đang tháo / chưa có dữ liệu, NV phụ trách, người thân;
  tháo liên tục quá CFG-18 → **hệ thống tự cảnh báo Admin** (thông báo nổi, dòng tô đỏ lên đầu, số đỏ ở menu "Thiết bị"), chưa đeo
  thì cứ CFG-18 nhắc lại; không gửi người thân / máy NCT / NV theo dõi. Vòng Chờ kiểm tra cũng lên đầu và cộng vào số đỏ. Mở rộng
  dòng: thông tin NCT, thiết bị, **biểu đồ nhịp tim 24 giờ** trước lúc tháo / tới lần cuối có dữ liệu (ngoại lệ NFR-16).
- **C12 → Camera:** NCT, người thân (tên, SĐT), loại (RTSP / Imou), serial, tên, phòng, trạng thái, duyệt, lần hoạt động cuối —
  không xem hình (QT-02). Tìm theo tên NCT / tên camera / serial; lọc trạng thái, duyệt. **Chờ duyệt** lên đầu, số chờ duyệt ở nhãn
  tab và cộng vào số đỏ menu "Thiết bị"; **Duyệt / Từ chối** (lý do) — FR-13.
- **AC:** Given vòng `BROKEN` — Then người thân ghép bị `WEARABLE_NOT_AVAILABLE`. Given vòng `ASSIGNED` không gửi dữ liệu 24 giờ —
  Then vòng thành `PENDING_CHECK`, nhật ký ghi "hệ thống". Given file Excel có 2 dòng trùng mã — Then dòng sau báo lỗi, dòng đầu vẫn nhập.

#### FR-64 — Phân công NCT cho nhân viên theo dõi
- **C13:** tab "Chưa phân công" (NCT có gói còn hiệu lực, `assignedTo` rỗng **hoặc** người được giao đã bị khóa — QT-14);
  tab "Đã phân công" (lọc theo nhân viên). Chọn NCT (một hoặc nhiều) → chọn nhân viên theo dõi `ACTIVE` (hiện số NCT đang giao)
  → lưu. Đổi người → sự cố đang mở chuyển theo (QT-06), CMS của người mới nhận `incident.new`.
- **AC:** Given NCT X có sự cố `IN_PROGRESS` của A — When Admin giao X cho B — Then sự cố hiện ở C06 của B, biến mất ở A.

#### FR-65 — Báo cáo thống kê
- **C14**, lọc khoảng thời gian (mặc định 30 ngày): số người thân, số NCT, **gói đang hiệu lực** theo loại, **doanh thu** theo
  ngày / loại gói / cổng, **sự cố** theo nguồn và kết quả, **thời gian từ lúc tạo tới lúc "Xử lý"** và **tới lúc đóng**
  (trung bình, P90), **nhiệm vụ cứu hộ** (số lượng, thời gian giao → hoàn tất trung bình), tỷ lệ đóng `NO_ACTION` (báo nhầm), tỷ lệ `FAMILY_HANDLED`.
  Xuất CSV.
- **AC:** Given 3 đơn `PAID` trong kỳ — Then doanh thu bằng tổng số tiền 3 đơn.

#### FR-66 — Kiểm tra vòng tay "Chờ kiểm tra" (NV theo dõi, NV hiện trường — 2026-12-14)
- **Tác nhân / Tiền:** NV theo dõi phụ trách NCT (CMS **"Thiết bị cần xử lý"**), NV hiện trường (app **R04**) / vòng `PENDING_CHECK`
  (FR-63). **Hậu:** vòng được cập nhật Đã khắc phục (`ASSIGNED`) / Hỏng / Mất; lần báo `RESOLVED`.
- **Luồng chính:**

  | # | Ai | Việc | Hệ thống |
  |---|----|------|----------|
  | 1 | Admin | "Báo nhân viên trực" ở C12 | Tạo lần báo `OPEN` (mã vòng, tên NCT, lần cuối có tín hiệu) → thông báo nổi ở CMS NV theo dõi phụ trách (không âm báo), số đỏ ở menu "Thiết bị cần xử lý" |
  | 2 | NV theo dõi | **Tiếp nhận** | `ACCEPTED` |
  | 3 | NV theo dõi | **Điều NV hiện trường** (danh sách NV hiện trường đang hoạt động, Rảnh trước, kèm số vòng đang được điều) — đổi người / **hủy điều** được | `DISPATCHED`; push `WEARABLE_CHECK_ASSIGNED` / `WEARABLE_CHECK_CANCELLED`. **Không** đổi Rảnh / Bận (cứu hộ luôn ưu tiên) |
  | 4 | NV hiện trường (R04) hoặc NV theo dõi | **Cập nhật kết quả:** Đã khắc phục / Hỏng / Mất + **lý do** (bắt buộc ≤ 200) + ghi chú (≤ 500) | Đổi trạng thái vòng (Hỏng / Mất gỡ khỏi NCT), nhật ký `CHECK_*`, lần báo `RESOLVED`; push `WEARABLE_CHECK_DONE` tới người thân; Admin + NV theo dõi tự thấy |

- **NV theo dõi tự xử lý được** không cần cử người (vd gọi người thân, chỉ hết pin). NV theo dõi cũng thấy vòng Chờ kiểm tra của NCT
  mình phụ trách dù Admin chưa báo. C04 cột Vòng tay có nhãn cam "Chờ kiểm tra", **không tô đỏ dòng**.
- **Không dùng bảng sự cố / nhiệm vụ cứu hộ** (mỗi NCT chỉ 1 sự cố mở — cú ngã thật sẽ bị gộp vào việc thiết bị).
- **Tab "Đã xử lý" (2026-12-16):** các lần báo đã xong (NV theo dõi: NCT mình phụ trách / lần mình nhận; NV hiện trường: lần mình
  cập nhật), lọc kết quả (khắc phục / hỏng / mất / **vòng bị gỡ khỏi NCT trước khi xong**) + khoảng ngày; mở dòng xem các mốc Admin
  báo → tiếp nhận → điều → cập nhật kèm lý do / ghi chú.
- **Ngoại lệ:** Admin chưa báo / đã tiếp nhận → lỗi ô `report`; NV hiện trường không còn được điều vòng đó → `FORBIDDEN` (R04 báo
  "đã hủy hoặc đã được xử lý", về R01). Người thân gỡ vòng giữa chừng → lần báo `RESOLVED` không có kết quả.
- **Chưa có:** ảnh minh chứng khi kiểm tra vòng.
- **AC:** Given vòng Chờ kiểm tra đã được điều cho R1 — When NV theo dõi đổi sang R2 — Then R1 nhận `WEARABLE_CHECK_CANCELLED`, R2 nhận
  `WEARABLE_CHECK_ASSIGNED`. Given R2 cập nhật "Hỏng" — Then vòng `BROKEN`, gỡ khỏi NCT, người thân nhận `WEARABLE_CHECK_DONE`.

## 5. Yêu cầu phi chức năng (NFR)

Quy mô tham chiếu (demo — D-07): 20 NCT, 20 người thân, 3 nhân viên theo dõi, 3 nhân viên hiện trường, 2 Admin, 4 camera
đồng thời, 3 vòng tay.

| ID | Loại | Yêu cầu đo được | Truy vết |
|----|------|-----------------|----------|
| NFR-01 | Độ trễ cảnh báo | Phát hiện (ngã camera xong CFG-07 / ngã vòng tay xong CFG-17 / SOS gửi / nhịp tim đủ CFG-03) → cảnh báo hiện ở CMS ≤ **15 giây** (P95) | BR-11..13, BR-16 |
| NFR-02 | Độ trễ nhiệm vụ & thông báo | Điều người → push tới nhân viên hiện trường ≤ **10 giây**; cập nhật trạng thái → C07 ≤ **3 giây**; thông báo người thân ≤ **15 giây** | BR-17, BR-20, BR-21 |
| NFR-03 | Nhịp tim realtime | Vòng đo → hiện trên F14 / C04 / C05 ≤ **15 giây** | BR-12, BR-15 |
| NFR-04 | Năng lực AI | ≥ **5 khung hình/giây/camera**, **4 camera** đồng thời trên một máy | BR-11 |
| NFR-05 | Độ chính xác ngã camera | Recall ≥ **90 %** (dữ liệu công khai + ≥ 30 video dựng cảnh); báo nhầm ≤ **1 lần/camera/ngày** | BR-11 |
| NFR-06 | Pin | Máy NCT (BLE + gửi dữ liệu) ≤ **20 % pin / 24 giờ**; vòng tay ≥ **3 ngày / lần sạc** | BR-08, BR-12 |
| NFR-07 | Thanh toán | IPN phản hồi cổng ≤ **5 giây**; **idempotent** 100 %; 0 lần kích hoạt khi chưa có IPN hợp lệ; khóa bí mật cổng chỉ ở biến môi trường backend | BR-10 |
| NFR-08 | Hiệu năng | API P95 < **500 ms** với 30 người dùng đồng thời; sự kiện Socket.IO tới CMS ≤ **2 giây** | — |
| NFR-09 | Đồng thời | Điều nhân viên hiện trường và IPN đồng thời không tạo trùng (QT-07, FR-22) — kiểm thử 10 yêu cầu song song | BR-10, BR-17 |
| NFR-10 | Sẵn sàng | Backend, AI, máy chủ xem trực tiếp tự khởi động lại khi lỗi; dịch vụ nền máy NCT tự chạy lại sau khởi động máy | BR-11, BR-12 |
| NFR-11 | Bảo mật truyền tải | HTTPS (TLS ≥ 1.2) và WSS cho mọi kết nối ngoài; API không xác thực chỉ có: đăng ký, đăng nhập, gắn máy bằng mã QR, IPN (xác thực bằng chữ ký) | Ràng buộc |
| NFR-12 | Xác thực | Mật khẩu băm argon2id; JWT có hạn CFG-13, thu hồi bằng `tokenVersion`; máy NCT bằng khóa thiết bị (lưu băm); khóa tạm CFG-10 cho mọi vai trò (TOTP Admin bỏ 2026-12-09) | BR-02 |
| NFR-13 | Bảo mật lưu trữ | Mã hóa khi lưu: **địa chỉ RTSP camera** (AES-256-GCM). Kết quả khám, CCCD, tiền sử bệnh, lịch thuốc lưu chữ thường, bảo vệ bằng phân quyền theo từng NCT và ổ đĩa mã hóa sẵn của MongoDB Atlas (D-67); mật khẩu, mã QR, khóa máy lưu dạng băm; Safety Code camera Imou không lưu; media Cloudinary chế độ authenticated + URL có chữ ký (QT-16) | Ràng buộc |
| NFR-14 | Phân quyền | Mọi API kiểm tra vai trò **và** quan hệ dữ liệu ở server (QT-02); sai → `FORBIDDEN` | BR-15, BR-22 |
| NFR-15 | Lập trình an toàn | Checklist `ST.TIM.ITC.16`; không bí mật trong mã nguồn / APK; không log PII / dữ liệu sức khỏe; giới hạn tần suất đăng nhập, đăng ký, gắn máy | Ràng buộc |
| NFR-16 | Quyền riêng tư | Nhịp tim tự xóa sau CFG-08; nhân viên chỉ xem NCT được giao; Admin không xem dữ liệu sức khỏe, **trừ** biểu đồ nhịp tim 24 giờ của NCT đang dùng vòng ở Thiết bị → Vòng tay → Đang dùng (chủ dự án chốt 2026-12-13, bỏ cột lần đo cuối 2026-12-14); dữ liệu không dùng huấn luyện mô hình | BR-15 |
| NFR-17 | Khả dụng | Chế độ NCT: 4 màn, chữ ≥ 24sp, nút ≥ 96dp, tương phản ≥ 7:1, giọng nói tiếng Việt. App người thân / hiện trường: chữ ≥ 14sp, tương phản ≥ 4,5:1. CMS ≥ 1366 px | BR-13 |
| NFR-18 | Tương thích | Android minSdk ở techstack; thử Samsung, Xiaomi, Oppo; CMS trên Chrome/Edge mới nhất | — |
| NFR-19 | Sao lưu & log | Sao lưu CSDL hằng ngày giữ 7 bản; log kỹ thuật không chứa PII, giữ 30 ngày | — |
| NFR-20 | Dễ giải thích | Mỗi luồng nghiệp vụ đọc được theo thứ tự route → controller → service → model; không quá 1 lớp trừu tượng; phần FCM ≤ 1 file | D-50, memory "readability first" |

## 6. Ràng buộc dữ liệu

### 6.1 Thực thể chính (theo ERD mới nhất của RDS) & phân loại

| Thực thể ERD | Collection | Phân loại | Ghi chú |
|--------------|-----------|-----------|---------|
| User | `users` | PII | SĐT, mật khẩu băm, vai trò, trạng thái, Rảnh/Bận (hiện trường) |
| Profile | `profiles` | PII | Họ tên, ngày sinh (1–1 với User) |
| Elderly | `elders` | PII + **Nhạy cảm** | Họ tên, ngày sinh, địa chỉ, SĐT, CCCD, tiền sử bệnh; `familyId` (Manages), `assignedTo` (Assign_to), máy NCT |
| Medical_record | `medical_records` | **Nhạy cảm** | Một lần khám (Mẫu số 03); tệp trên Cloudinary |
| Camera | `cameras` | Nhạy cảm (RTSP có mật khẩu) | Thuộc NCT (Installed_for); loại RTSP / Imou, serial, trạng thái duyệt |
| Wearable | `wearables` | — | Mã vòng, model, 5 trạng thái, pin, mốc tháo vòng |
| *(ngoài ERD)* | `wearable_events` | — | Nhật ký đổi trạng thái vòng (FR-63) |
| *(ngoài ERD)* | `wearable_reports` | — | Lần Admin báo nhân viên trực + tiến độ kiểm tra (FR-66) |
| *(ngoài ERD)* | `package_histories` | — | Lịch sử tạo / sửa gói (FR-62) |
| Heart_Rate_Reading | `heart_rate_readings` | **Nhạy cảm** | Time-series, TTL CFG-08; có thêm SpO2 (CR-05) |
| Service_Package | `service_packages` | — | |
| Subscription | `subscriptions` | — | Đồng ý điều khoản & camera; "remainingDay" của ERD tính từ `endDate` |
| Payment | `payments` | Tài chính | Không lưu thông tin thẻ / ví |
| Incident | `incidents` | **Nhạy cảm** | Vị trí GPS, lịch sử thao tác |
| Media | `media` | **Nhạy cảm** | URL / publicId Cloudinary |
| Rescue_Mission | `rescue_missions` | — | Incident 1–N Rescue_Mission (Dispatchs) |
| Notifications | `notifications` | — | Chỉ tiêu đề / nội dung chung |

### 6.2 Quy tắc dữ liệu
- Xóa hồ sơ NCT: QT-12 (xóa mềm). Xóa tài khoản người thân: không có chức năng tự xóa ở bản này — Admin khóa (FR-60).
- Thời gian lưu: nhịp tim 30 ngày; còn lại giữ cho tới khi xóa hồ sơ.
- Không dùng dữ liệu thật trong demo; seed dữ liệu giả.

## 7. Giao diện ngoài

| Giao diện | Mô tả |
|-----------|-------|
| Vòng tay → máy NCT (BLE GATT) | Heart Rate Service `0x180D` (đặc tính `0x2A37`, notify), Battery `0x180F` (`0x2A19`), dịch vụ riêng ElderCare: `wearableCode` (read), `wornState` (notify), `spo2` (notify), `sosButton` (notify), `fallAlert` (notify). Tên quảng bá `EC-<mã vòng>`. UUID chi tiết ở LLD |
| Dịch vụ AI ↔ backend | REST nội bộ có token dịch vụ: lấy danh sách camera (đã duyệt; camera Imou kèm link HLS của cloud), gửi kết quả phát hiện (multipart ảnh + clip), báo trạng thái camera |
| Imou Open Platform | Backend gắn / gỡ camera vào tài khoản ElderCare (serial + Safety Code), hỏi online, lấy link HLS; xem trực tiếp qua backend (`/live/imou/…`), không cần MediaMTX. Khóa `IMOU_APP_ID` / `IMOU_APP_SECRET` / `IMOU_DATACENTER` |
| Máy chủ xem trực tiếp (MediaMTX, chỉ camera RTSP) ↔ backend | Hook xác thực phiên xem (FR-41) |
| VNPay / MoMo | Tạo giao dịch, IPN, return URL (sandbox) |
| Cloudinary | Tải lên / xóa / tạo URL có chữ ký cho media |
| FCM | Gửi data message tới token Android |

## 8. Truy vết

| BR | FR |
|----|----|
| BR-01 | FR-01 |
| BR-02 | FR-02, FR-04 (FR-03 đã bỏ) |
| BR-03 | FR-05 |
| BR-04..BR-08 | FR-10, FR-11, FR-12, FR-13, FR-14 |
| BR-09, BR-10 | FR-20, FR-21, FR-22 |
| BR-11..BR-14 | FR-30, FR-31, FR-32, FR-33 |
| BR-30 | FR-32 ("Tôi ổn") |
| BR-29 | FR-34 |
| BR-15..BR-18 | FR-40..FR-45 |
| BR-19, BR-20 | FR-50..FR-53 |
| BR-21 | FR-55 |
| BR-28 | FR-46 |
| BR-22..BR-27 | FR-60..FR-65, FR-66 (BR-25) |

Màn hình ↔ FR: FSD §5. API ↔ FR: api-spec. Collection ↔ FR: LLD §7.

## 9. Câu hỏi mở

| # | Câu hỏi | Đề xuất BA | Trạng thái |
|---|---------|-----------|-----------|
| OQ-01 | RDS ghi "AI Detection Service" nhận cả nhịp tim | Hiện thực bằng quy tắc ngưỡng ở backend (FR-31); RDS giữ nguyên chữ | Chờ chủ dự án xác nhận |
| OQ-02 | Quên mật khẩu không OTP | Admin đặt lại (FR-04); không có màn tự khôi phục | Theo D-46 |
| OQ-03 | Sơ đồ UC Guest còn `VerifyOTP`; ERD còn lỗi chính tả, thiếu khóa / thuộc tính | Nhóm sửa trên RDS; LLD đã bổ sung | Nhóm sửa RDS |

---

## ✅ Checklist SRS
- [x] Mọi use case trong 6 sơ đồ RDS có FR (cột UC RDS), trừ `VerifyOTP` (D-46) và `Verify TOTP Code` (bỏ 2026-12-09).
- [x] Mọi FR có luồng chính, ngoại lệ, validate, AC; mọi thông báo lỗi là câu tiếng Việt.
- [x] Thực thể khớp ERD mới nhất (§6.1); chỗ ERD thiếu ghi rõ cách bổ sung.
- [x] NFR đo được; quy tắc dùng chung QT-01..QT-17; hằng số CFG-01..CFG-19.
- [x] v2.4: đối chiếu code `dev` 2026-12-17 (route, model, enum, hằng số, màn hình).
- [ ] Chủ dự án duyệt CR-03 và duyệt lại GATE-2.
