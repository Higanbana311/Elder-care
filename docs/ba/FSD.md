# FSD — Đặc tả chức năng theo màn hình — ElderCare

| Phiên bản | v2.3 | Ngày | 2026-12-07 | Trạng thái | DONE — chờ duyệt CR-05 |
|-----------|------|------|------------|-----------|------------------------|

> **v2.3 (2026-12-07 — CR-05):** E03/E04 nhận SOS từ **nút trên vòng** và **ngã vòng tay** (FR-34); F14 / C04 / C05 hiện
> **SpO2 tham khảo**; nguồn sự cố mới **Ngã (vòng tay)** ở F18 / F19 / C06 / C07 / C13 / C14. Không thêm màn.
>
> **v2.1.1 (2026-12-07 — chốt 4 điểm treo):** *IncidentSummary* thêm `startedAt`, `familyRespondedAt` (dòng thời gian F19); *Subscription* thêm `payment: {provider, status}` (lịch sử đăng ký F15); C07 cho **Đóng — không cần xử lý** cả ở `NEW` (khớp FR-44); thêm **CFG-16** SĐT hỗ trợ (hằng số trong app / CMS, số mẫu `1900 0000`).
>
> **v2.1 (2026-12-06 — swimlane "Incident Handling" mới, BP 1.2.2):** người thân nhận thông báo sự cố và chọn **"Tôi tự xử lý được"**
> (đóng sự cố `FAMILY_HANDLED`, hủy nhiệm vụ nếu có) hoặc **"Cần trung tâm hỗ trợ"**; nhiệm vụ cứu hộ rút còn 3 bước
> `ASSIGNED → HANDLING → COMPLETED`; gọi xe ngoài chỉ gửi thông báo hoàn tất (`INCIDENT_CLOSED`) — D-53..D-55.
>
> **v2.0 (CR-03 — đồng bộ RDS Google Docs, D-39..D-52):** app **3 chế độ** (NCT E01–E04 · người thân F01–F20 · nhân viên
> hiện trường R01–R03), CMS **2 vai trò** (C01–C14). Tổng **41 màn**. Bỏ mọi màn của "Tôi ổn", chuông báo động, liên hệ SOS,
> mời người thân, báo cáo tuần, chăm sóc tại nhà, hàng chờ ca, chuyên viên, danh mục, cấu hình, nhật ký. Mã màn **đánh số lại**.
> Bản CR-02 ở `docs/_archive/cr02/ba/FSD.md`.

## 1. Giới thiệu

- **Mục đích:** đặc tả **hành vi trên màn hình** để dev mobile / CMS code được, tester bấm theo được.
- **Căn cứ:** [SRS v2.0](SRS.md) (nguồn sự thật: quy tắc, validate, luồng) · [api-spec v2.0](../sa/api-spec.md) ·
  [LLD v2.0](../sa/LLD.md) · [design.md v2.0](../design/design.md). Mâu thuẫn → **SRS thắng**.
- **Ranh giới:** FSD không chép lại quy tắc / validate — chỉ ghi `bám FR-xx`, `QT-xx`. Endpoint viết tắt, bỏ tiền tố `/api/v1`,
  kèm số thứ tự `#n` của api-spec.

## 2. Quy ước UI chung *(áp dụng mọi màn — không lặp lại ở từng màn)*

### 2.1 Bốn trạng thái UI

| Trạng thái | App (người thân, hiện trường) | Chế độ NCT | CMS |
|------------|------------------------------|------------|-----|
| Loading | Skeleton theo bố cục; nút đang gửi hiện spinner và **khóa** | Giữ màn + vòng xoay lớn | Skeleton bảng; nút spinner + khóa |
| Empty | 1 câu + nút hành động chính (ghi ở từng màn) | — | "Không có dữ liệu" |
| Lỗi mạng / 5xx | "Không có kết nối mạng. Vui lòng thử lại." + nút **Thử lại**; form giữ dữ liệu (trừ mật khẩu) | SOS tự gửi lại (FR-32); dải nhỏ "Đang chờ mạng" | Toast lỗi + nút Thử lại |
| Thành công | Toast xanh 3 giây rồi điều hướng | Câu xác nhận to + giọng nói | Toast xanh, bảng làm mới |

### 2.2 Hiển thị lỗi theo `error.code`

UI hiển thị nguyên `error.message` (đã là câu SRS §3.6). Bảng dưới chỉ quy định **chỗ hiển thị & hành động tiếp**:

| error.code | Hiển thị | Hành động UI |
|------------|----------|--------------|
| `VALIDATION_ERROR` | Lỗi dưới từng ô theo `details[].field` | Giữ dữ liệu |
| `AUTH_TOKEN_INVALID` | Toast | Xóa phiên → F01 / C01 |
| `PASSWORD_CHANGE_REQUIRED` | — | Mở phần đổi mật khẩu của F03 / C03, không quay lại được |
| `DEVICE_KEY_INVALID` (Chế độ NCT) | — | Xóa khóa thiết bị, dừng dịch vụ nền → E01 |
| `FORBIDDEN`, `NOT_FOUND` | Khối lỗi toàn màn + nút "Về trang chủ" | — |
| `PLAN_REQUIRED` | Dialog + nút chính **"Xem gói dịch vụ"** | → F15 của NCT đó |
| `RATE_LIMITED` | Toast | Khóa nút 30 giây |
| Mã nghiệp vụ khác | Dialog 1 nút "Đã hiểu" (hoặc ghi ở từng màn) | Tải lại màn |

### 2.3 Thành phần dùng chung
- **Hộp xác nhận:** tiêu đề + câu SRS + "Hủy" (trái) + nút chính (phải, đỏ nếu xóa / gỡ / hủy).
- **Nhãn gói** (F04, F06, F15, C04, C13): chip xám "Chưa có gói" · chip teal **"Basic · đến dd/MM/yyyy"** · chip tím
  **"Advanced · đến dd/MM/yyyy"** · còn ≤ 7 ngày → chip vàng "… còn {n} ngày".
- **Mục cần Advanced** (nhịp tim F14, vòng tay F13) trên NCT không có Advanced: hiện **mờ + ổ khóa + "Advanced"**; chạm →
  bottom sheet "Cần gói Advanced để dùng vòng tay đo nhịp tim" + nút "Xem gói dịch vụ" (không gọi API).
- **Nút gọi điện:** app mở trình gọi điện; CMS hiện số chữ to + link `tel:`.
- **Thời gian** `dd/MM/yyyy HH:mm`; **tiền** `1.290.000 ₫`.
- **Chặn chụp màn hình** (FLAG_SECURE): F08, F09, F12, F14, F19.

### 2.4 Realtime (Socket.IO, chỉ CMS)
- CMS kết nối namespace `/cms` bằng token CMS ngay sau đăng nhập; tự nối lại.
- Sự kiện: `incident.new` (âm báo + thông báo nổi — FR-43), `incident.updated`, `elder.updated`. Mọi sự kiện chỉ để
  **làm mới** truy vấn REST tương ứng (REST là nguồn sự thật).
- App **không** dùng socket: R02 / F19 tải lại khi nhận push hoặc mỗi 10 giây khi đang mở.

### 2.5 Push (FCM) → màn hình *(api-spec §5)*

| `type` | Người nhận | Chạm / hành vi |
|--------|-----------|----------------|
| `INCIDENT_NEW` | Người thân | F19 (`incidentId`) — kênh ưu tiên cao; F19 hiện 2 nút phản hồi (FR-46) |
| `INCIDENT_DISPATCHED`, `INCIDENT_CLOSED` | Người thân | F19 (`incidentId`) |
| `INCIDENT_DISPATCHED` | Máy NCT | App đang mở → chuyển E04 "Người hỗ trợ đang đến" + giọng nói; app ở nền → thông báo hệ thống, chạm → E04 |
| `INCIDENT_CLOSED` | Máy NCT | App đang mở → về E03 |
| `SOS_NO_PLAN` | Người thân | F06 (`elderId`) |
| `MISSION_ASSIGNED` | Nhân viên hiện trường | R02 (`missionId`) — kênh thông báo ưu tiên cao, âm thanh riêng |
| `MISSION_CANCELLED` | Nhân viên hiện trường | R01 |
| `SUBSCRIPTION_ACTIVE` | Người thân | F15 |
| `DEVICE_OFFLINE`, `WEARABLE_LOW_BATTERY` | Người thân | F06 |


Mọi push có phần `notification` (tiêu đề chung, không PII — Android tự hiện khi app ở nền) + `data` {`type`, mã}. App đang
mở nhận qua `onMessage` → làm mới màn đang xem. Dịch vụ nền máy NCT tự gọi `GET /device/me` (#43) **mỗi 60 giây** để biết
vòng tay được ghép / gỡ (không cần push riêng).

## 3. Bản đồ màn hình

| Mã | Tên | Kênh / vai trò | FR |
|----|-----|----------------|----|
| E01 | Gắn máy (quét QR) | App — Chế độ NCT | FR-12, FR-02 |
| E02 | Kiểm tra quyền | App — Chế độ NCT | FR-12, FR-31, FR-32 |
| E03 | Màn hình chính (SOS) | App — Chế độ NCT | FR-32, FR-33, FR-34 |
| E04 | Trạng thái trợ giúp | App — Chế độ NCT | FR-32, FR-34, FR-55 |
| F01 | Đăng nhập | App — người thân, hiện trường | FR-02, FR-04 |
| F02 | Đăng ký | App — khách | FR-01 |
| F03 | Tài khoản | App — người thân, hiện trường | FR-04, FR-05, FR-02 |
| F04 | Trang chủ — danh sách NCT | Người thân | FR-10 |
| F05 | Thêm / sửa NCT | Người thân | FR-10 |
| F06 | Trang NCT | Người thân | FR-10, FR-12, FR-33 |
| F07 | Gắn máy NCT (hiện QR) | Người thân | FR-12 |
| F08 | Hồ sơ y tế | Người thân | FR-11 |
| F09 | Thêm / sửa hồ sơ y tế | Người thân | FR-11 |
| F10 | Camera | Người thân | FR-13, FR-33 |
| F11 | Thêm / sửa camera | Người thân | FR-13 |
| F12 | Xem trực tiếp | Người thân | FR-41 |
| F13 | Vòng tay | Người thân | FR-14, FR-33 |
| F14 | Nhịp tim | Người thân | FR-42 |
| F15 | Gói dịch vụ | Người thân | FR-20, FR-22 |
| F16 | Đăng ký gói | Người thân | FR-21 |
| F17 | Kết quả thanh toán | Người thân | FR-21, FR-22 |
| F18 | Lịch sử sự cố | Người thân | FR-45 |
| F19 | Chi tiết sự cố & phản hồi | Người thân | FR-45, FR-46 |
| F20 | Thông báo | Người thân, hiện trường | FR-55 |
| R01 | Nhiệm vụ (trang chủ hiện trường) | Nhân viên hiện trường | FR-50, FR-51 |
| R02 | Chi tiết nhiệm vụ | Nhân viên hiện trường | FR-51, FR-52 |
| R03 | Lịch sử cứu hộ | Nhân viên hiện trường | FR-53 |
| C01 | Đăng nhập CMS | CMS — mọi vai trò | FR-02, FR-04 |
| C02 | Xác thực TOTP | CMS — Admin | FR-03 |
| C03 | Tài khoản | CMS — mọi vai trò | FR-04, FR-05 |
| C04 | Bảng theo dõi NCT | CMS — NV theo dõi | FR-40, FR-33 |
| C05 | Chi tiết NCT | CMS — NV theo dõi | FR-40, FR-41, FR-42, FR-11, FR-44 |
| C06 | Cảnh báo đang mở | CMS — NV theo dõi | FR-43 |
| C07 | Xử lý sự cố | CMS — NV theo dõi | FR-44, FR-41 |
| C08 | Lịch sử sự cố | CMS — NV theo dõi | FR-45 |
| C09 | Người dùng | CMS — Admin | FR-60 |
| C10 | Nhân viên | CMS — Admin | FR-61 |
| C11 | Gói dịch vụ | CMS — Admin | FR-62 |
| C12 | Thiết bị | CMS — Admin | FR-63, FR-33 |
| C13 | Phân công NCT | CMS — Admin | FR-64 |
| C14 | Báo cáo thống kê | CMS — Admin | FR-65 |

### 3.1 Khởi động app & chọn chế độ *(bám FR-02)*

| Tình trạng máy | Phiên đăng nhập | Màn mở đầu |
|----------------|-----------------|-----------|
| Đã gắn làm máy NCT (có khóa thiết bị) | — (không nhớ phiên) | E03 |
| Chưa gắn | Có, vai trò `FAMILY` | F04 |
| Chưa gắn | Có, vai trò `RESPONDER` | R01 |
| Chưa gắn | Không | E01 |

### 3.2 Điều hướng
- **Chế độ NCT:** E01 → (quét QR) → E02 → E03 ⇄ E04. Không có menu.
- **Chế độ người thân:** thanh dưới 3 tab **Người cao tuổi (F04)** · **Thông báo (F20)** · **Tài khoản (F03)**. Từ F06 vào
  F07, F08, F10, F13, F14, F15, F18.
- **Chế độ hiện trường:** thanh dưới 3 tab **Nhiệm vụ (R01)** · **Lịch sử (R03)** · **Tài khoản (F03)**; F20 mở từ chuông góc trên.
- **CMS — NV theo dõi:** menu trái: Bảng theo dõi (C04) · Cảnh báo đang mở (C06, có số đếm đỏ) · Lịch sử sự cố (C08) ·
  Tài khoản (C03).
- **CMS — Admin:** menu trái: Người dùng (C09) · Nhân viên (C10) · Gói dịch vụ (C11) · Thiết bị (C12) · Phân công (C13,
  có số đếm "chưa phân công") · Thống kê (C14) · Tài khoản (C03).

## 4. Đặc tả màn hình — Chế độ NCT

### SCR-E01 — Gắn máy *(FR-12, FR-02)*
- **Vào khi:** máy chưa gắn và không có phiên.
- **Element:** (1) Tiêu đề lớn "Quét mã QR trên điện thoại người thân" · (2) Khung camera quét QR chiếm 2/3 màn · (3) Dòng
  hướng dẫn "Người thân mở ứng dụng ElderCare → Người cao tuổi → Gắn máy" · (4) Nút nhỏ **"Đăng nhập"** (→ F01).
- **Luồng:** quét được `eldercare://pair?code=…` → `POST /device/pair` (#42) → lưu `elderId` + `deviceKey` vào bộ nhớ an
  toàn → E02. Quét QR khác định dạng → bỏ qua.
- **Ngoại lệ:** `PAIR_CODE_INVALID` → câu lỗi to + giọng nói, tiếp tục quét. Chưa cấp quyền camera → nút "Cho phép dùng camera".

### SCR-E02 — Kiểm tra quyền *(FR-12, FR-31, FR-32)*
- **Vào khi:** vừa gắn máy; hoặc E03 phát hiện thiếu quyền.
- **Element:** danh sách 4 mục chữ to, mỗi mục ✔ / nút "Cho phép": **Vị trí** (SOS), **Thông báo**, **Bluetooth** (vòng tay),
  **Bỏ tối ưu pin / chạy nền**. Nút **"Xong"** (bật khi Vị trí + Thông báo đã ✔).
- **Luồng:** "Xong" → khởi động dịch vụ nền (BLE vòng tay, gửi nhịp tim — FR-31) → gửi push token (`PUT /device/push-token` #44) → E03.

### SCR-E03 — Màn hình chính *(FR-32, FR-33)*
- **Vào khi:** máy đã gắn. Gọi `GET /device/me` (#43) khi vào màn, khi trở lại foreground, khi nhận push.
- **Element:**

  | # | Element | Hành vi |
  |---|---------|---------|
  | 1 | Tên NCT, giờ, ngày | — |
  | 2 | Nút **SOS** đỏ tròn ≥ 1/2 màn | Giữ → vòng tiến trình CFG-12 + rung mỗi giây; thả sớm → không làm gì |
  | 3 | Trạng thái vòng tay (chỉ khi có vòng) | xanh "Vòng tay đang đo" · cam "Vòng tay chưa đeo" · cam "Vòng tay sắp hết pin — hãy sạc" · đỏ "Mất kết nối vòng tay" |
  | 4 | Dòng gói | Chỉ khi **không** có gói còn hiệu lực: "Chưa có gói dịch vụ — SOS sẽ báo người thân" |
  | 5 | Banner "Điện thoại chưa đủ quyền" | Khi thiếu quyền → chạm mở E02 |
- **Luồng SOS** (bám FR-32): giữ đủ → lấy GPS (≤ 10 giây) → `POST /device/sos` (#45) → E04. Mất mạng → E04 trạng thái "Đang gửi…", thử lại mỗi 10 giây.
- **Từ vòng tay** (dịch vụ nền, kể cả khi màn tắt — app tự mở E04 lên trên màn khóa): `sosButton` → như luồng SOS (`cause = SOS`);
  `fallAlert` → như luồng SOS với `cause = FALL` (FR-34); gặp `PLAN_REQUIRED` → không mở E04.

### SCR-E04 — Trạng thái trợ giúp *(FR-32, FR-55)*
- **Element:** chữ rất to theo trạng thái + giọng nói đọc mỗi khi đổi:
  - "Đang gửi yêu cầu trợ giúp…" (chưa gửi được)
  - "Đã gửi. Trung tâm ElderCare đang xem." (có gói, sự cố mới)
  - "**Phát hiện ngã — đã báo trung tâm.**" (sự cố do vòng tay phát hiện ngã — FR-34)
  - "Đã báo người thân." (`SOS_NO_PLAN`)
  - "**Người hỗ trợ đang đến**" (push `INCIDENT_DISPATCHED`)
  - Nút "Về màn hình chính" (→ E03; sự cố vẫn mở). Push `INCIDENT_CLOSED` → tự về E03.

## 5. Đặc tả màn hình — Chế độ người thân & dùng chung

### SCR-F01 — Đăng nhập *(FR-02, FR-04)*
- **Element:** SĐT, Mật khẩu (ẩn/hiện), nút **Đăng nhập**, link "Quên mật khẩu", link "Đăng ký" (→ F02), link "Quay lại" (→ E01).
- **Luồng:** `POST /auth/login` (#2, `channel=APP`) → lưu token → `PUT /me/push-token` (#9) → F04 hoặc R01 theo `user.role`.
- **Quên mật khẩu:** dialog câu FR-04 + số hỗ trợ CFG-16 (nút gọi).
- **Ngoại lệ:** `AUTH_INVALID`, `AUTH_TEMP_LOCKED`, `AUTH_LOCKED` → dòng đỏ dưới nút; `FORBIDDEN` (tài khoản CMS) → dialog.

### SCR-F02 — Đăng ký *(FR-01)*
- **Element:** Họ tên, Ngày sinh (chọn ngày), SĐT, Mật khẩu, Nhập lại mật khẩu, ô tick đồng ý (link mở trang Điều khoản),
  nút **Đăng ký** (bật khi đủ ô bắt buộc + tick).
- **Luồng:** `POST /auth/register` (#1) → token → F04 (empty: "Chưa có người cao tuổi nào" + nút **"Thêm người cao tuổi"**).
- **Ngoại lệ:** `AUTH_PHONE_EXISTS` → lỗi dưới ô SĐT + link "Đăng nhập".

### SCR-F03 — Tài khoản *(FR-04, FR-05, FR-02)*
- **Element:** **đầu trang** nền xanh đậm (chữ cái đầu tên, họ tên, SĐT, nhãn vai trò — chỉ xem) · thẻ **Thông tin cá nhân**
  (Họ tên, Ngày sinh — sửa được, nút **"Lưu thay đổi"** `PUT /me/profile` #7) · thẻ **Bảo mật**: dòng "Đổi mật khẩu" (chạm để
  mở form 3 ô ngay trong thẻ — `PUT /me/password` #8) · thẻ **"Đăng xuất"** chữ đỏ (xác nhận → `POST /auth/logout` #5; hiện
  trường: tự chuyển Bận) · dòng phiên bản app.
- **Bắt buộc đổi mật khẩu:** màn chỉ hiện form đổi mật khẩu, không có nút quay lại.

### SCR-F04 — Trang chủ — danh sách NCT *(FR-10)*
- **API:** `GET /elders` (#10). **Element:** dòng **tóm tắt** đầu danh sách (xanh "Bạn đang theo dõi {n} người. Hiện không có
  sự cố nào." / đỏ "{n} người đang có sự cố…") · nhóm **"Cần chú ý"** (NCT có sự cố mở, thẻ viền đỏ) rồi nhóm còn lại · thẻ mỗi
  NCT: vòng tròn chữ cái đầu tên (đỏ khi có sự cố), tên, tuổi, nhãn gói (§2.3), một dòng tình trạng có biểu tượng ("Đang có sự
  cố" đỏ / "Đã gắn máy · đang được theo dõi" xanh / "Chưa gắn máy người cao tuổi" cam); nút nổi **"Thêm"** → F05. Chạm thẻ → F06.
  Empty: biểu tượng + "Chưa có người cao tuổi nào" + câu giải thích + nút "Thêm người cao tuổi" (§F02).

### SCR-F05 — Thêm / sửa NCT *(FR-10)*
- **Element:** Họ tên*, Ngày sinh*, Giới tính, Địa chỉ*, SĐT NCT, Ghi chú, Nhóm máu (Chưa rõ / A / B / AB / O), Bệnh đang
  mắc hoặc đã mắc (các chip tick nhiều — danh sách ở FR-10). Nút **Lưu**. Chế độ sửa thêm nút đỏ **"Xóa hồ sơ"**.
- **API:** `POST /elders` (#11) / `PUT /elders/:id` (#13) → F06. Xóa: hộp xác nhận (câu FR-10) → `DELETE /elders/:id` (#14) → F04.
- **Ngoại lệ:** `ELDER_HAS_ACTIVE_SUBSCRIPTION` → dialog.

### SCR-F06 — Trang NCT *(FR-10, FR-12, FR-33)*
- **API:** `GET /elders/:id` (#12); có Advanced thì thêm `GET /elders/:id/heart-rate/latest` (#30) mỗi 10 giây. **Element:**

  | # | Element | Hành vi |
  |---|---------|---------|
  | 1 | **Đầu trang** nền xanh đậm: vòng tròn chữ cái đầu tên (tên cuối), tên, tuổi, địa chỉ, nhãn gói | Nút "Sửa" (app bar) → F05 |
  | 2 | **Dòng tình trạng chung** (khung màu, viền trái đậm): đỏ **"Có sự cố đang mở"** (nguồn · giờ, trạng thái, nhiệm vụ cứu hộ) · cam **"Cần kiểm tra"** (chưa gắn / mất kết nối máy NCT, vòng tay mất kết nối / pin < 20 %, camera mất kết nối — liệt kê từng dòng) · xanh **"Mọi thứ đang bình thường"** | Đỏ → F19 |
  | 3 | **Theo dõi** — lưới 2 × 2 ô (biểu tượng tròn màu, tên, giá trị chính tô màu theo trạng thái, dòng phụ): **Nhịp tim** (số trực tiếp / Đang đo / Chưa đeo vòng / Mất kết nối / Chưa ghép vòng — cùng cách tính F14) · **Vòng tay** (trạng thái + pin) · **Camera** (số camera + số mất kết nối) · **Máy người cao tuổi** (Đang hoạt động / Mất kết nối / Chưa gắn). Nhịp tim, Vòng tay không có Advanced → ô mờ + ổ khóa | Nhịp tim → F14 · Vòng tay → F13 · Camera → F10 · Máy NCT: chưa gắn → F07; đã gắn → bảng dưới (giờ gắn, hoạt động, **"Gắn máy khác"** → F07, **"Gỡ máy"** → xác nhận → `DELETE /elders/:id/device` #17) · ô khóa → bảng "Cần gói Advanced" |
  | 4 | **Khác** — một thẻ, các dòng có đường kẻ: **Hồ sơ y tế** (F08) · **Gói dịch vụ** (F15, dòng phụ "{gói} · còn {n} ngày") · **Lịch sử sự cố** (F18) | |

### SCR-F07 — Gắn máy NCT (hiện QR) *(FR-12)*
- **Vào:** `POST /elders/:id/pair-code` (#15). **Element:** QR lớn, đồng hồ đếm ngược CFG-01, hướng dẫn "Trên điện thoại
  người cao tuổi: mở ElderCare và đưa camera vào mã này", nút **"Tạo mã mới"** (hiện khi hết hạn).
- **Luồng:** hỏi `GET /elders/:id/pair-status` (#16) mỗi 2 giây → `paired=true` → toast "Đã gắn máy" → F06.

### SCR-F08 — Hồ sơ y tế *(FR-11)*
- **API:** `GET /elders/:id/medical-records` (#18). **Element:** nhóm theo loại (Bệnh nền · Tiền sử bệnh · Dị ứng · Thuốc đang
  dùng · Kết quả khám sức khỏe · Khác), mỗi mục: nội dung (2 dòng), ngày ghi nhận, biểu tượng tệp; nút "+" → F09. Chạm mục → F09 chế độ sửa.
  Empty: "Chưa có hồ sơ y tế. Thông tin này giúp trung tâm xử lý sự cố chính xác hơn." + nút "Thêm".

### SCR-F09 — Thêm / sửa hồ sơ y tế *(FR-11)*
- **Element:** Loại* (chọn), Nội dung* (nhiều dòng), Ngày ghi nhận, Tệp đính kèm (chụp ảnh / chọn tệp; xem tệp hiện có qua
  URL có chữ ký), nút **Lưu**, chế độ sửa thêm **Xóa**.
- **API:** `POST /elders/:id/medical-records` (#19, multipart) / `PUT /medical-records/:id` (#20) / `DELETE` (#21).

### SCR-F10 — Camera *(FR-13, FR-33)*
- **API:** `GET /elders/:id/cameras` (#22). **Element:** mỗi camera: tên, phòng, chip trạng thái (Đang hoạt động / Mất kết nối
  / Đã tắt giám sát), lần hoạt động cuối, nút **"Xem trực tiếp"** (→ F12, ẩn khi không ONLINE), chạm → F11. Nút "+" (ẩn khi đủ CFG-14).
  Empty: "Chưa có camera" + nút "Thêm camera".

### SCR-F11 — Thêm / sửa camera *(FR-13)*
- **Element:** Tên*, Vị trí phòng*, Địa chỉ RTSP* (gợi ý định dạng `rtsp://user:pass@192.168.1.10:554/stream1`; khi sửa hiện
  `rtsp://•••` và nút "Nhập lại"), công tắc "Giám sát", nút Lưu, chế độ sửa thêm Xóa.
- **API:** `POST /elders/:id/cameras` (#23) / `PUT /cameras/:id` (#24) / `DELETE /cameras/:id` (#25).
- **Ngoại lệ:** `CAMERA_LIMIT` → dialog.

### SCR-F12 — Xem trực tiếp *(FR-41)*
- **Vào:** `POST /cameras/:id/live` (#26) → phát `hlsUrl`. **Element:** khung video 16:9, tên camera, đồng hồ còn lại (CFG-11),
  nút "Xem tiếp" khi hết hạn, nút toàn màn hình.
- **Ngoại lệ:** `LIVE_NOT_AVAILABLE` → khối lỗi + "Thử lại".

### SCR-F13 — Vòng tay *(FR-14, FR-33)*
- **Chưa có vòng:** hướng dẫn "Quét mã QR trên hộp vòng tay" + nút **"Quét mã vòng"** (camera) + link "Nhập mã" → `POST
  /elders/:id/wearable` (#27). `WEARABLE_NOT_AVAILABLE` → dialog.
- **Đã có vòng:** mã vòng, model, trạng thái kết nối (từ máy NCT), đang đeo, pin %, lần cuối có dữ liệu; nút đỏ "Gỡ vòng tay"
  (xác nhận → `DELETE /elders/:id/wearable` #28).
- Không có Advanced → §2.3.

### SCR-F14 — Nhịp tim *(FR-42)*
- **API:** `GET /elders/:id/heart-rate/latest` (#30) mỗi 5 giây khi màn mở (máy NCT gửi mỗi CFG-04); `GET /elders/:id/heart-rate?range=` (#29), tải lại mỗi phút.
- **Phần số lớn theo trạng thái vòng** (không bao giờ hiện số cũ như số đang đo): **Trực tiếp** — chấm xanh "Trực tiếp · cập nhật {n}
  giây trước", tim đập theo nhịp, **{bpm} lần/phút** (đỏ nếu ngoài ngưỡng CFG-02), pin vòng; **Đang đo…** — đang đeo nhưng số mới
  nhất cũ hơn 30 giây so với lần cuối máy NCT gửi; **Chưa đeo vòng** — kèm "Lần đo gần nhất: {bpm} lúc …"; **Vòng mất kết nối** —
  kèm lần cuối có tín hiệu; **Chưa ghép vòng tay**. Dưới số lớn chữ nhỏ **"SpO2 {n} %"** (ẩn khi `spo2` rỗng, không tô đỏ — D-56; bỏ chữ "tham khảo" theo chủ dự án 2026-12-14); phần **Diễn biến**: tab **1 giờ / 24 giờ / 7 ngày** → 3 ô **Trung bình / Thấp nhất / Cao nhất** (đỏ khi ngoài ngưỡng) → biểu đồ (trục số mỗi 20, trục giờ theo thời gian thật, vùng bình thường xanh nhạt, vạch thấp–cao mỗi điểm, đường trung bình ngắt ở chỗ không đeo vòng, chấm đỏ ở số ngoài ngưỡng; chạm để xem giờ + số của điểm) → chú thích → khung kết luận "Có {n} lần đo ngoài khoảng bình thường" (đỏ) hoặc "Mọi lần đo đều trong khoảng bình thường" (xanh).

### SCR-F15 — Gói dịch vụ *(FR-20, FR-22)*
- **API:** `GET /packages` (#31), `GET /elders/:id/subscriptions` (#32).
- **Element:** (1) **Gói hiện tại**: loại, hạn, còn {n} ngày — hoặc "Chưa có gói"; (2) bảng so sánh Basic / Advanced; (3) danh
  sách gói đang bán (tên, thời hạn, giá, nút **"Chọn"**); gói khác loại với gói đang hiệu lực → nút mờ + chú thích "Gia hạn
  được khi gói hiện tại hết hạn"; (4) Lịch sử đăng ký: gói, thời gian, số tiền, cổng, trạng thái đơn.
- Chọn → F16.

### SCR-F16 — Đăng ký gói *(FR-21)*
- **Element:** tóm tắt (NCT, gói, thời hạn, **bắt đầu dd/MM/yyyy → kết thúc dd/MM/yyyy**, số tiền); 2 ô tick bắt buộc (câu
  FR-21 bước 2, có link xem điều khoản); chọn cổng **VNPay / MoMo** (logo); nút **"Thanh toán {số tiền}"**.
- **Luồng:** `POST /elders/:id/subscriptions` (#33) → mở `payUrl` bằng Custom Tabs → quay lại app → F17 (`paymentId`).
- **Ngoại lệ:** `PACKAGE_INACTIVE`, `SUBSCRIPTION_TIER_CONFLICT` → dialog → F15; `PAYMENT_GATEWAY_ERROR` → toast + thử lại.

### SCR-F17 — Kết quả thanh toán *(FR-21, FR-22)*
- **Luồng:** `GET /payments/:id` (#34) mỗi 2 giây tối đa 60 giây. **Element:** đang chờ "Đang xác nhận thanh toán…" (vòng
  xoay) → `PAID`: dấu ✔ "Đăng ký thành công — {gói} hiệu lực đến dd/MM/yyyy" + nút "Về trang NCT" → `FAILED` / hết hạn: "Thanh
  toán chưa thành công" + nút "Thử lại" (→ F16 giữ lựa chọn) → hết 60 giây vẫn `PENDING`: "Chưa nhận được kết quả. Chúng tôi
  sẽ thông báo khi có kết quả." + nút "Về trang NCT".

### SCR-F18 — Lịch sử sự cố *(FR-45)*
- **API:** `GET /incidents?elderId=&from=&to=` (#38). **Element:** bộ lọc NCT (nếu > 1) + khoảng thời gian; mỗi dòng: biểu
  tượng nguồn (Camera / Ngã vòng tay / Nhịp tim / SOS / Nhân viên), thời gian, kết quả (Đang xử lý / Không cần xử lý / Đã cứu hộ / Gọi xe
  ngoài / Người thân tự xử lý). Chạm → F19.

### SCR-F19 — Chi tiết sự cố & phản hồi *(FR-45, FR-46)*
- **API:** `GET /incidents/:id` (#39) — khi vào, khi nhận push của sự cố này, mỗi 10 giây khi còn mở; phản hồi
  `POST /incidents/:id/family-response` (#81).
- **Element:** nguồn + thời gian; ảnh / clip (camera); vị trí trên bản đồ (SOS, ngã vòng tay); nhịp tim lúc phát hiện (nguồn nhịp tim);
  **dòng thời gian**: Phát hiện → Người thân trả lời → Nhân viên bắt đầu xử lý → Đã điều {tên NV hiện trường} → Đang xử lý →
  Hoàn tất / Gọi xe ngoài {đơn vị} / Đóng — không cần xử lý / Người thân tự xử lý. Không hiện ghi chú nội bộ.
- **Thẻ phản hồi** (chỉ khi sự cố chưa đóng, ghim trên cùng, nền cảnh báo):
  - Chưa trả lời: câu "Bạn có tự xử lý được sự cố này không?" + **"Tôi tự xử lý được"** (nút viền) + **"Cần trung tâm hỗ trợ"**
    (nút chính). "Tôi tự xử lý được" hỏi xác nhận "Trung tâm sẽ dừng hỗ trợ sự cố này. Tiếp tục?".
  - Đã chọn cần hỗ trợ: "Trung tâm đang hỗ trợ" + nút phụ "Tôi tự xử lý được".
  - `INCIDENT_CLOSED` khi bấm → toast "Sự cố đã đóng", tải lại.

### SCR-F20 — Thông báo *(FR-55)*
- **API:** `GET /notifications` (#40), `PUT /notifications/:id/read` (#41). **Element:** nút **"Đọc hết"** (chỉ hiện khi còn
  thông báo chưa đọc) · dòng "Bạn có {unreadCount} thông báo chưa đọc" · danh sách mới nhất trước, chia nhóm **Hôm nay / Hôm qua /
  dd/MM/yyyy**; mỗi thông báo một thẻ: biểu tượng tròn màu theo loại (sự cố, SOS chưa có gói: đỏ · đã điều người, nhiệm vụ: xanh
  dương · sự cố đã đóng: xanh lá · gói kích hoạt: tím · mất kết nối, pin yếu: cam · hủy nhiệm vụ: xám), nội dung, "HH:mm · {n} phút
  trước"; chưa đọc: chữ đậm + nền xanh nhạt + chấm. Chạm → đánh dấu đã đọc + mở màn theo §2.5. Empty: biểu tượng chuông +
  "Chưa có thông báo nào" + câu giải thích.

## 6. Đặc tả màn hình — Chế độ nhân viên hiện trường

### SCR-R01 — Nhiệm vụ *(FR-50, FR-51)*
- **API:** `GET /responder/missions?status=active` (#48); công tắc → `PUT /responder/availability` (#47).
- **Element:** (1) Công tắc lớn **Rảnh / Bận** (xanh / xám); khóa ở Bận khi có nhiệm vụ đang chạy (chú thích "Hoàn tất nhiệm vụ
  để chuyển sang Rảnh"); (2) thẻ **Nhiệm vụ đang chạy** (nếu có): tên NCT, địa chỉ, trạng thái, thời điểm giao → R02;
  (3) empty: "Chưa có nhiệm vụ. Bật Rảnh để nhận nhiệm vụ."
- **Ngoại lệ:** `RESPONDER_HAS_ACTIVE_MISSION` → toast.

### SCR-R02 — Chi tiết nhiệm vụ *(FR-51, FR-52)*
- **API:** `GET /missions/:id` (#49) — khi vào, khi nhận push, mỗi 10 giây.
- **Element:**

  | # | Element | Hành vi |
  |---|---------|---------|
  | 1 | Tên, tuổi, giới tính NCT; nguồn sự cố; thời điểm giao | — |
  | 2 | **Địa chỉ** + nút **"Chỉ đường"** | Mở Google Maps tới tọa độ GPS (nếu có) hoặc địa chỉ |
  | 3 | Nút gọi: NCT · nhân viên theo dõi | Trình gọi điện |
  | 4 | **Lưu ý y tế**: dòng "Nhóm máu … · bệnh …" (in đậm) + ghi chú dị ứng, bệnh nền (tối đa 3 dòng) | — |
  | 5 | **Nút bước** lớn: "Bắt đầu xử lý" → "Hoàn tất" (swimlane: Receive → Handle → Complete assignment) | `PUT /missions/:id/status` (#50); "Hoàn tất" mở ô ghi chú tùy chọn + xác nhận |
  | 6 | Dòng thời gian trạng thái | — |
- **Nhiệm vụ bị hủy** (NV theo dõi hủy hoặc người thân tự xử lý): push `MISSION_CANCELLED` hoặc `MISSION_INVALID_TRANSITION` → dialog "Nhiệm vụ đã bị hủy: {lý do}" → R01.

### SCR-R03 — Lịch sử cứu hộ *(FR-53)*
- **API:** `GET /responder/missions?status=history` (#48). Mỗi dòng: NCT, địa chỉ, ngày, kết quả (Hoàn tất / Bị hủy), thời gian giao → hoàn tất.

## 7. Đặc tả màn hình — Web CMS

### SCR-C01 — Đăng nhập CMS *(FR-02, FR-04)*
- **Element:** SĐT, Mật khẩu, nút **Đăng nhập**, link "Quên mật khẩu" (dialog câu FR-04 + số hỗ trợ CFG-16).
- **Luồng:** `POST /auth/login` (#2, `channel=CMS`) → `MONITOR` → C04; `ADMIN` (`totpRequired`) → C02 kèm `tempToken`.

### SCR-C02 — Xác thực TOTP *(FR-03)* — ADMIN
- **Chưa bật TOTP** (`totpSetup=true`): `POST /auth/totp/setup` (#3) → hiện QR + chuỗi secret + hướng dẫn 3 bước (cài ứng dụng
  xác thực → quét → nhập mã). **Đã bật:** chỉ ô nhập 6 số (tự gửi khi đủ 6 số).
- **Luồng:** `POST /auth/totp/verify` (#4) → token → C09. `AUTH_TOTP_INVALID` → lỗi dưới ô, xóa ô; mã tạm hết hạn → C01.

### SCR-C03 — Tài khoản *(FR-04, FR-05)*
- Như F03 (hồ sơ cá nhân, đổi mật khẩu, đăng xuất) trên giao diện web.

### SCR-C04 — Bảng theo dõi NCT *(FR-40, FR-33)* — MONITOR
- **API:** `GET /monitor/elders` (#51); làm mới khi có `elder.updated` / `incident.*` và mỗi CFG-04 (cột nhịp tim).
- **Bảng:** Tên · Tuổi · Gói · **Nhịp tim** (đỏ nếu ngoài ngưỡng; "—" nếu Basic; SpO2 chữ nhỏ xám bên dưới) · Camera (số ONLINE / tổng, đỏ nếu có OFFLINE)
  · Vòng tay (biểu tượng đeo / pin / mất kết nối) · Máy NCT (hoạt động … trước) · **Sự cố đang mở** (nguồn, thời gian, nút
  "Xử lý" → C07) · nhãn "Chưa phân công". Dòng có sự cố mở nền đỏ nhạt, lên đầu. Tìm theo tên.
- Chạm dòng → C05.

### SCR-C05 — Chi tiết NCT *(FR-40, FR-41, FR-42, FR-11, FR-44)* — MONITOR
- **API:** `GET /elders/:id` (#12), `GET /elders/:id/medical-records` (#18), `GET /elders/:id/cameras` (#22), nhịp tim (#29, #30),
  `GET /incidents?elderId=` (#38).
- **Bố cục:** cột trái: thông tin NCT (địa chỉ, SĐT — nút gọi, nhóm máu, danh sách bệnh), người thân (tên, SĐT — nút gọi), gói, **hồ sơ y tế**; cột phải:
  **lưới camera** (mỗi camera nút "Xem trực tiếp" → phát trong khung, `POST /cameras/:id/live` #26), **nhịp tim** (số mới nhất +
  "SpO2 {n} %" + biểu đồ 1 giờ / 24 giờ), sự cố gần đây.
- **Nút "Tạo sự cố"** (BP: *Real emergency? → Create incident*): ẩn khi NCT đang có sự cố mở; mở hộp nhập ghi chú* →
  `POST /incidents` (#52) → C07.

### SCR-C06 — Cảnh báo đang mở *(FR-43)* — MONITOR
- **API:** `GET /incidents?status=open` (#38); làm mới theo `incident.new` / `incident.updated` và mỗi 30 giây.
- **Bảng:** thời gian · NCT · nguồn · trạng thái (Mới — chip đỏ nhấp nháy / Đang xử lý) · **người thân** (Chưa trả lời / Cần hỗ trợ) · nhiệm vụ (tên NV hiện trường + trạng
  thái) · nút "Mở" → C07.
- **Cảnh báo toàn cục** (mọi màn CMS khi nhận `incident.new`): thông báo nổi góc phải (tên NCT, nguồn, nút "Mở") + **âm báo
  lặp** tới khi sự cố chuyển `IN_PROGRESS` hoặc nhân viên mở C07; thông báo trình duyệt nếu tab ẩn.

### SCR-C07 — Xử lý sự cố *(FR-44, FR-41)* — MONITOR
- **API:** `GET /incidents/:id` (#39); làm mới theo `incident.updated`.
- **Bố cục 3 cột:**

  | Cột | Nội dung |
  |-----|----------|
  | Trái — Thông tin | NCT: tên, tuổi, **địa chỉ**, SĐT (gọi), nhóm máu, danh sách bệnh; người thân (gọi); **hồ sơ y tế** (thu gọn theo loại) |
  | Giữa — Bằng chứng | Nguồn + thời gian; ảnh / clip (camera); bản đồ vị trí (SOS, ngã vòng tay); biểu đồ nhịp tim quanh thời điểm (nhịp tim); **camera trực tiếp** (chọn camera → phát) |
  | Phải — Hành động | Trạng thái sự cố; **phản hồi người thân** (Chưa trả lời / Cần trung tâm hỗ trợ — cập nhật realtime); nhiệm vụ hiện tại (tên, SĐT, trạng thái, mốc giờ); các nút theo bảng FR-44; dòng thời gian thao tác |

- **Nút theo trạng thái** (bám FR-44, QT-07..09):

  | Trạng thái | Nút hiện |
  |-----------|----------|
  | `NEW` | **Xử lý** (`POST /incidents/:id/start` #53) · **Đóng — không cần xử lý** (báo nhầm, chưa cần nhận) |
  | `IN_PROGRESS`, không có nhiệm vụ đang chạy | **Điều nhân viên hiện trường** · **Ghi nhận gọi xe bên ngoài** · **Đóng — không cần xử lý** |
  | `IN_PROGRESS`, có nhiệm vụ đang chạy | **Hủy nhiệm vụ** (chỉ hiện trạng thái nhiệm vụ cập nhật realtime) |
  | `CLOSED` | Không có nút — chế độ chỉ đọc (người thân tự xử lý → banner "Người thân đã tự xử lý lúc {giờ}") |

- **Không chờ người thân:** các nút điều phối dùng được ngay cả khi người thân chưa trả lời (QT-17); thanh trên cùng nhắc
  "Người thân chưa trả lời" để nhân viên cân nhắc gọi điện cho người thân trước.

- **Hộp "Điều nhân viên hiện trường":** `GET /responders/available` (#54) → danh sách (tên, SĐT); chọn → `POST
  /incidents/:id/missions` (#55). Danh sách rỗng → câu FR-44 + nút "Ghi nhận gọi xe bên ngoài". `RESPONDER_NOT_AVAILABLE` →
  toast + tải lại danh sách.
- **Hộp "Ghi nhận gọi xe bên ngoài":** Đơn vị* (115 / Bệnh viện / Khác — ô chữ khi Khác), Thông tin xe / biển số, Ghi chú →
  `POST /incidents/:id/external-call` (#57).
- **Hộp "Đóng — không cần xử lý":** Ghi chú (tùy chọn) → `POST /incidents/:id/close` (#58).
- **Hộp "Hủy nhiệm vụ":** Lý do* → `POST /missions/:id/cancel` (#56).

### SCR-C08 — Lịch sử sự cố *(FR-45)* — MONITOR
- **API:** `GET /incidents?status=closed&elderId=&source=&result=&from=&to=` (#38). Bảng: thời gian, NCT, nguồn, kết quả, thời
  gian xử lý, người xử lý; chạm → C07 chỉ đọc.

### SCR-C09 — Người dùng *(FR-60)* — ADMIN
- **API:** `GET /admin/users?role=FAMILY&q=&status=` (#59), `GET /admin/users/:id` (#65).
- **Bảng:** họ tên, SĐT, ngày đăng ký, số NCT, trạng thái. Chi tiết (ngăn kéo phải): hồ sơ cá nhân, danh sách NCT (tên, gói).
  Nút **Khóa** (lý do* → #62) / **Mở khóa** (#63) / **Đặt lại mật khẩu** (xác nhận → #64 → hộp hiện mật khẩu tạm 1 lần + nút sao chép).

### SCR-C10 — Nhân viên *(FR-61)* — ADMIN
- **API:** `GET /admin/users?role=MONITOR,RESPONDER,ADMIN` (#59).
- **Bảng:** họ tên, SĐT, vai trò, trạng thái, **số NCT được giao** (theo dõi), **Rảnh/Bận** (hiện trường). Nút **"Thêm nhân
  viên"**: vai trò*, họ tên*, SĐT* → `POST /admin/users` (#60) → hộp mật khẩu tạm. Sửa họ tên (#61), khóa / mở khóa / đặt lại
  mật khẩu như C09. Khóa nhân viên theo dõi đang có NCT → hộp xác nhận "Nhân viên đang phụ trách {n} người cao tuổi. Sau khi
  khóa, hãy phân công lại ở mục Phân công."

### SCR-C11 — Gói dịch vụ *(FR-62)* — ADMIN
- **API:** #66, #67, #68. **Bảng:** tên, loại, thời hạn, giá, số đăng ký đang hiệu lực, đang bán. Form thêm / sửa: tên*, loại*
  (khóa khi sửa), thời hạn*, giá*, mô tả, công tắc đang bán.

### SCR-C12 — Thiết bị *(FR-63, FR-33)* — ADMIN
- **Tab Vòng tay** (`GET /admin/wearables` #69): mã vòng, model, trạng thái, NCT, pin, lần cuối có dữ liệu; nút **"Nhập vòng
  tay"** (mã*, model* → #70); hành động dòng: **Đánh dấu hỏng** / **Thu hồi** (xác nhận → `PUT /admin/wearables/:id` #71).
- **Tab Camera** (`GET /admin/cameras` #72): NCT, tên, phòng, trạng thái, lần hoạt động cuối — chỉ xem.

### SCR-C13 — Phân công NCT *(FR-64)* — ADMIN
- **API:** `GET /admin/elders?assigned=false` / `?assigned=true&monitorId=` (#73), `PUT /admin/elders/assign` (#74).
- **Tab "Chưa phân công"** (số đếm đỏ trên menu): NCT, gói, ngày kích hoạt, lý do ("Mới kích hoạt" / "Nhân viên đã bị khóa").
  **Tab "Đã phân công"**: lọc theo nhân viên. Chọn nhiều dòng → **"Giao cho…"** → chọn nhân viên theo dõi (hiện số NCT đang
  giao) → lưu. Có sự cố đang mở → hộp xác nhận "Sự cố đang mở của NCT này sẽ chuyển sang {tên}".

### SCR-C14 — Báo cáo thống kê *(FR-65)* — ADMIN
- **API:** `GET /admin/stats?from=&to=` (#75), `GET /admin/stats/export` (#76 — CSV).
- **Bố cục:** bộ chọn khoảng thời gian; hàng thẻ số (người thân, NCT, gói đang hiệu lực Basic / Advanced, doanh thu kỳ); biểu
  đồ doanh thu theo ngày (cột, tách loại gói); sự cố theo nguồn (cột chồng theo kết quả); bảng thời gian xử lý (trung bình /
  P90: tạo → xử lý, tạo → đóng, giao → hoàn tất); tỷ lệ đóng "không cần xử lý" và "người thân tự xử lý". Nút **"Xuất CSV"**.

## 8. Ma trận FR ↔ Màn hình ↔ API ↔ Dữ liệu

| FR | Màn hình | API (#) | Collection |
|----|---------|---------|-----------|
| FR-01 | F02 | 1 | users, profiles |
| FR-02 | F01, C01, F03, C03 | 2, 5, 9 | users |
| FR-03 | C02 | 3, 4 | users |
| FR-04 | F01, F03, C01, C03, C09, C10 | 8, 64 | users |
| FR-05 | F03, C03 | 6, 7 | profiles |
| FR-10 | F04, F05, F06 | 10–14 | elders |
| FR-11 | F08, F09, C05, C07 | 18–21 | medical_records |
| FR-12 | F06, F07, E01, E02 | 15–17, 42, 44 | elders |
| FR-13 | F10, F11 | 22–25 | cameras |
| FR-14 | F13 | 27, 28, 43 | wearables |
| FR-20 | F15 | 31, 32 | service_packages, subscriptions |
| FR-21 | F16, F17 | 33, 34, 37 | subscriptions, payments |
| FR-22 | F17 | 35, 36 | payments, subscriptions |
| FR-30 | C06, C07, F19 | 77, 78 | incidents, media, cameras |
| FR-31 | E02, F14, C04 | 46 | heart_rate_readings, wearables, incidents |
| FR-32 | E03, E04 | 45 | incidents |
| FR-34 | E03, E04, C06, C07, F19 | 45 | incidents |
| FR-33 | E03, F06, F10, F13, C04, C12 | 43, 46, 79 | cameras, wearables, elders |
| FR-40 | C04, C05 | 51, 12 | elders |
| FR-41 | F12, C05, C07 | 26, 80 | cameras |
| FR-42 | F14, C05 | 29, 30, 18 | heart_rate_readings, medical_records |
| FR-43 | C06 | 38 (+ socket) | incidents |
| FR-44 | C05, C07 | 39, 52–58 | incidents, rescue_missions, users |
| FR-45 | F18, F19, C08 | 38, 39 | incidents, media, rescue_missions |
| FR-46 | F19, C06, C07 | 39, 81 | incidents, rescue_missions, users |
| FR-50 | R01 | 47 | users |
| FR-51 | R01, R02 | 48, 49 | rescue_missions |
| FR-52 | R02 | 50 | rescue_missions, incidents |
| FR-53 | R03 | 48 | rescue_missions |
| FR-55 | F20, E04 | 40, 41 | notifications |
| FR-60 | C09 | 59, 62–65 | users |
| FR-61 | C10 | 59–64 | users, profiles |
| FR-62 | C11 | 66–68 | service_packages |
| FR-63 | C12 | 69–72 | wearables, cameras |
| FR-64 | C13 | 73, 74 | elders, incidents |
| FR-65 | C14 | 75, 76 | payments, subscriptions, incidents, rescue_missions |

Phủ **35 / 35 FR**; mọi endpoint FSD dùng đều có trong api-spec v2.0.

---

## ✅ Checklist FSD (trước GATE-3)
- [x] Mọi màn có mã, FR, API; không chép quy tắc SRS.
- [x] Mọi FR có ≥ 1 màn (§8); mọi màn ghi trạng thái lỗi / empty theo §2.
- [x] Luồng khớp 2 Business Process của RDS (gắn máy QR — F07/E01; xử lý sự cố — C04/C05/C07/R02).
- [ ] Chủ dự án duyệt CR-03.
