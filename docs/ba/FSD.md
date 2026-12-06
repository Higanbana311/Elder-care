# FSD — Đặc tả chức năng theo màn hình — ElderCare

| Phiên bản | v1.0 | Ngày | 2026-12-03 | Trạng thái | DONE — chờ duyệt CR-02 |
|-----------|------|------|------------|-----------|------------------------|

> **v1.0 so với v0.2 (CR-02 — đổi phạm vi sản phẩm, D-19..D-38):** sản phẩm tập trung **theo dõi realtime + cảnh báo +
> chịu trách nhiệm xử lý sự cố**. **Bỏ hẳn** App Bác sĩ (D01–D10), màn thuốc / nhắc thuốc, lịch khám, cơ sở y tế, bệnh án,
> tài liệu y tế, chỉ số nhập tay, cẩm nang, thiết bị đeo Bluetooth Heart Rate của hãng (D-19). **Một app Android duy nhất**
> với 2 chế độ: **Chế độ NCT** (không đăng nhập) và **Chế độ người thân** (D-20). Gắn máy NCT **đảo chiều**: máy NCT hiện
> QR, người thân quét (D-21). Thêm **2 gói Free / Premium** theo từng NCT, mua trong app qua **VNPay / MoMo** (D-22..D-25),
> **vòng tay ElderCare** cấp kèm gói (D-26, D-27), **trung tâm theo dõi** với hàng chờ ca sự cố, leo thang, điều đội hiện
> trường (D-28..D-33, D-36), **báo cáo sức khỏe tuần** (D-34), **chăm sóc tại nhà** (D-35, D-38). Web CMS có **3 vai trò**
> Admin / Nhân viên theo dõi / Chuyên viên y tế (D-31). Toàn bộ mã màn hình, FR, CFG được **đánh số lại**: 52 màn
> (E01–E07, F01–F29, C01–C16), FR-01..FR-89 (54 FR), CFG-01..CFG-31.

## 1. Giới thiệu

- **Mục đích:** đặc tả **hành vi trên màn hình** của app Android ElderCare (Chế độ NCT, Chế độ người thân) và Web CMS (3 vai
  trò) để dev mobile/frontend code được, tester bấm theo được.
- **Căn cứ:** [SRS v1.0](SRS.md) (nguồn sự thật về yêu cầu, quy tắc, validate) · [api-spec v1.0](../sa/api-spec.md)
  (endpoint) · [LLD v1.0](../sa/LLD.md) (dữ liệu, enum, mã lỗi) · [design.md v1.0](../design/design.md) (token, wireframe,
  component). Bốn tài liệu này đang được viết lại song song theo **hợp đồng phạm vi CR-02**; mọi mã màn hình, FR, CFG, trạng
  thái, mã lỗi và đường dẫn endpoint trong FSD lấy đúng theo hợp đồng đó.
- **Ranh giới:** FSD **không chép lại** quy tắc, validate, luồng nghiệp vụ — chỉ ghi `bám FR-xx`. Mâu thuẫn → SRS thắng.
- **Phạm vi:** 54 FR (FR-01..FR-89 theo danh mục SRS v1.0). Endpoint viết tắt, bỏ tiền tố `/api/v1`.
- **Thuật ngữ:** NCT — người cao tuổi (không tài khoản) · **Máy NCT** — điện thoại đã gắn vào hồ sơ NCT (`X-Device-Key`) ·
  **Ca sự cố** — `IncidentCase` của NCT Premium, xử lý bởi trung tâm · **NV** — Nhân viên theo dõi (`STAFF`) · **CV** —
  Chuyên viên y tế (`SPECIALIST`) · **Đội hiện trường** — người ngoài hệ thống do Admin khai báo (`RESPONSE` / `CARE`).

## 2. Quy ước UI chung *(áp dụng mọi màn hình — không lặp lại ở từng màn)*

### 2.1 Bốn trạng thái UI chuẩn
| Trạng thái | Chế độ người thân | Chế độ NCT | CMS |
|------------|-------------------|------------|-----|
| Loading | Skeleton theo bố cục màn; nút đang gửi hiện spinner và **khóa** tới khi có phản hồi | Không skeleton: giữ màn cũ + vòng xoay lớn giữa màn | Skeleton bảng 5 dòng; nút spinner + khóa |
| Empty | Minh họa + 1 câu + nút hành động chính (ghi ở từng màn) | — (không có danh sách) | Bảng "Không có dữ liệu" + gợi ý đổi bộ lọc |
| Lỗi mạng / 5xx | Khối lỗi "Không có kết nối mạng. Vui lòng thử lại." + nút **"Thử lại"**; form giữ dữ liệu đã nhập (trừ mật khẩu) | Thao tác ghi vào **hàng đợi offline** (outbox), màn hình vẫn phản hồi như thành công; dải nhỏ "Đang chờ mạng" ở chân màn | Toast đỏ + nút "Thử lại" |
| Thành công | Toast xanh 3 giây (nội dung ghi ở từng màn) rồi điều hướng | Câu xác nhận to + đọc giọng nói | Toast xanh, bảng làm mới |

### 2.2 Hiển thị lỗi theo `error.code`
UI hiển thị nguyên `error.message` từ API (đã là câu SRS). Bảng dưới chỉ quy định **chỗ hiển thị và hành động tiếp theo**:

| error.code | Hiển thị | Hành động UI |
|------------|----------|--------------|
| `VALIDATION_ERROR` | Lỗi dưới **từng ô** theo `details[].field`; cuộn tới ô lỗi đầu tiên | Giữ dữ liệu |
| `UNAUTHENTICATED` | — | App: tự gọi `POST /auth/refresh` 1 lần; CMS: `POST /admin/auth/refresh`. Thất bại → về SCR-F01 / SCR-C01 kèm toast "Phiên đăng nhập đã hết hạn…" |
| `PASSWORD_CHANGE_REQUIRED` | — | Chuyển SCR-F03 (app) / hộp đổi mật khẩu của SCR-C01 (CMS); không quay lại được |
| `FORBIDDEN`, `NOT_FOUND` | Khối lỗi toàn màn với message + nút "Về trang chủ" | Xóa dữ liệu đệm của NCT đó nếu còn |
| `RATE_LIMITED` | Toast | Khóa nút 30 giây |
| `DEVICE_REVOKED` (Chế độ NCT) | Màn "Điện thoại này không còn được gắn với hồ sơ người cao tuổi" | Xóa `deviceKey`, dừng dịch vụ nền → SCR-E01 |
| **`PREMIUM_REQUIRED`** | Dialog "Tính năng dành cho gói Premium" (message API) + nút phụ "Để sau", nút chính **"Xem gói Premium"** | → SCR-F19 của NCT đó (§2.4). CMS: khối thông báo "NCT không dùng gói Premium" |
| `EVENT_ALREADY_ACK`, `EVENT_CLOSED` | Dialog thông tin (1 nút "Đã hiểu") | Tải lại SCR-F16 |
| `CASE_TAKEN`, `CASE_CLOSED`, `NOT_ON_DUTY` | Xem SCR-C03 / SCR-C04 | |
| `LIVE_VIEW_NO_OPEN_CASE` | Toast cảnh báo (CMS) | Ẩn nút "Xem camera" của ca, tải lại SCR-C04 |
| `PAYMENT_EXPIRED` | Dialog | Về bước 1 SCR-F20, giữ lựa chọn thời hạn & cổng |
| `PAIR_CODE_EXPIRED`, `DEVICE_ALREADY_BOUND` | Xem SCR-F07 (và SCR-E01) | |
| `BAND_NOT_ASSIGNED`, `BAND_CODE_MISMATCH`, `BAND_NOT_IN_STOCK`, `BAND_ALREADY_ASSIGNED` | Xem SCR-E07 / SCR-C10 | |
| `VISIT_QUOTA_EXCEEDED`, `VISIT_LEAD_TIME`, `VISIT_CANCEL_TOO_LATE`, `VISIT_SESSION_DUPLICATE` | Xem SCR-F26 / SCR-F27 / SCR-C07 | |
| `ELDER_HAS_OPEN_CASE` (R-18) | Dialog "NCT đang có ca sự cố chưa đóng…" (message API) | Xem SCR-F28 / SCR-C08 |
| `STAFF_HAS_OPEN_CASES` (R-17, R-18) | Dialog (message API kèm số ca) | Xem SCR-C01 / SCR-C12 |
| `LAST_RELATIVE`, `LAST_ADMIN`, `REPORT_ALREADY_PUBLISHED` | Dialog (ghi ở từng màn) | |
| Mã nghiệp vụ khác (`AUTH_*`, `LINK_*`, `CAM_*`, `SOS_*`, `CONFIG_*`, `CATALOG_*`…) | Dialog hoặc lỗi dưới ô (ghi ở từng màn) | |
| `PAYMENT_INVALID_SIGNATURE`, `PAYMENT_AMOUNT_MISMATCH`, `PAYMENT_ALREADY_PROCESSED` | **Không hiện trên UI** — chỉ trả cho cổng thanh toán (IPN). Người dùng chỉ thấy `Payment.status` ở SCR-F20 / F21 | |
| `INTERNAL_ERROR` | Toast "Có lỗi xảy ra. Vui lòng thử lại." | |

### 2.3 Thành phần dùng chung
- **Hộp xác nhận** (thao tác có hậu quả): tiêu đề + câu SRS + nút phụ "Hủy" bên trái, nút chính bên phải (đỏ nếu xóa/gỡ/hủy).
- **SĐT che** theo LLD; nơi cần gọi (liên hệ SOS, SĐT NCT, người thân trong ca sự cố, người đi chăm sóc, đội hiện trường,
  tổng đài) hiện đủ + biểu tượng gọi (app: mở trình gọi điện; CMS: link `tel:` + số chữ to để gọi bằng máy bàn).
- **Bộ chọn NCT** (Chế độ người thân, theo dõi > 1 NCT): thanh trên cùng các màn thuộc NCT, đổi NCT giữ nguyên màn.
- **Thời gian** `dd/MM/yyyy HH:mm`; **tiền** `1.290.000 ₫` (số nguyên, dấu chấm phân nghìn).
- **FLAG_SECURE** (chặn chụp màn hình): SCR-F14, F16 (phần ảnh/clip), F22, F23, F24, F25.
- **Ghi nhật ký truy cập** (FR-89): do server ghi khi gọi API — UI không làm gì thêm. Riêng CMS, nơi mở dữ liệu sức khỏe /
  camera có dòng chú thích xám "Lượt xem này được ghi nhật ký".

### 2.4 Nhãn gói & khóa tính năng Premium *(bám FR-30, FR-32; ma trận gói SRS)*
- **Nhãn gói** trên thẻ NCT (F05), đầu SCR-F09, SCR-F19: chip xám **"Free"** hoặc chip teal **"Premium · đến dd/MM/yyyy"**;
  còn ≤ 7 ngày → chip vàng "Premium · còn {n} ngày". CMS (C02, C08, C12): cột "Gói".
- **Mục bị khóa trên NCT Free** (F09 lưới mục, F12 không khóa): Chỉ số & vòng tay (F22), Hồ sơ sức khỏe (F23), Thẻ y tế (F24),
  Báo cáo tuần (F25), Chăm sóc tại nhà (F26/F27) — hiển thị **mờ + ổ khóa + nhãn "Premium"**; chạm → **không gọi API**, mở
  bottom sheet "Mở khóa với gói Premium" (1 câu lợi ích của mục đó + nút **"Xem gói Premium"** → SCR-F19).
- **Đã từng Premium, nay hết hạn:** mục bị khóa như trên, bottom sheet ghi thêm "Dữ liệu của bạn vẫn được giữ, gia hạn để xem
  lại." (bám FR-32). Mục đang mở mà API trả `PREMIUM_REQUIRED` (gói hết hạn giữa chừng) → dialog §2.2 → F19; xóa dữ liệu
  đệm của mục đó (trừ thẻ y tế — giữ bản đệm nhưng không hiển thị khi đang khóa).
- **Chế độ NCT:** không hiện chữ "Free/Premium"; chỉ khác hành vi (trạng thái vòng tay trên E04, nội dung SOS & E05, mục E07).

### 2.5 Cập nhật realtime *(Socket.IO — module `notifications`)*
| Nơi dùng | Kết nối | Sự kiện nhận | Hành vi UI |
|----------|---------|--------------|------------|
| Web CMS (mọi màn sau đăng nhập) | Socket.IO đường dẫn `/admin/ws`, **namespace `/admin`** (R-07), xác thực bằng access token CMS; tự kết nối lại (backoff 1→30 giây). C02/C05 gửi `elders.subscribe`, C04 gửi `case.subscribe` | `case.created`, `case.updated`, `vitals.tick`, `band.status`, `elder.status` | Cập nhật tại chỗ, không tải lại trang. Chấm trạng thái ở đầu trang: xanh "Realtime" / vàng "Đang kết nối lại…". Kết nối lại thành công → refetch dữ liệu màn đang mở (bù sự kiện bị lỡ). Mất > 30 giây → chuyển sang refetch 10 giây/lần cho C02, C03, C04 (bám FR-50) |
| Chế độ người thân — **SCR-F16** (ca Premium đang mở) | Cùng đường dẫn `/admin/ws`, **namespace `/family`** (access token người thân), gửi `case.subscribe {caseId}` (R-07 — Đã chốt, Q-02) | `case.updated` (*CaseProgress*) | Thêm mốc vào dòng thời gian, đổi bước trạng thái, rung nhẹ. Rời màn / app xuống nền → `case.unsubscribe` + ngắt. Không kết nối được / rớt → `GET /cases/{id}` mỗi **10 giây** |
| `case.created` trên CMS | — | — | NV đang trực (C02, C03): âm báo + thông báo trình duyệt (Notification API, xin quyền ở lần đăng nhập đầu) + nhấp nháy tiêu đề tab; Admin chỉ nhận âm báo khi `case.updated` có `status = ESCALATED` |

### 2.6 Kênh push → màn hình *(hợp đồng push api-spec §5; mọi message có `audience` = `ELDER` | `FAMILY`)*
| Push `kind` | `audience` | Hành vi app |
|-------------|-----------|-------------|
| `ALARM` | FAMILY | Mở **SCR-F15** toàn màn hình + chuông, lặp CFG-02 — **chỉ** sự kiện NCT Free và ca Premium **đã leo thang** (`escalated = "1"`, R-20) |
| `COUNTDOWN` | ELDER | Mở SCR-E05 "Tôi ổn" (sự kiện từ camera; sự kiện phát hiện tại máy thì máy tự hiện) — kể cả khi khóa máy, kể cả khi máy đang ở Chế độ người thân (D-20) |
| `STATUS` | ELDER | Gọi `GET /elder/status` → đổi chữ E04/E05 ("Trung tâm đang xử lý", "Người hỗ trợ đang đến") |
| `SYNC` | ELDER | Gọi `GET /elder/me` ngầm theo `scope` (`ALL`/`SOS`/`PIN`/`PLAN`/`BAND`/`CONFIG`) |
| `LIVE_VIEW` | ELDER | Hiện / ẩn dòng "Đang có người xem camera" trên SCR-E04 (`active`, `by`) |
| `DEVICE_REVOKED` | ELDER | Xóa `deviceKey` → SCR-E01 |
| `NOTI` | FAMILY | Thông báo trong khay (`category`, `title`, `body`, `elderId?`, `refId?`); `CASE_*` ưu tiên cao (heads-up, âm 1 lần, **không** lặp); chạm → màn theo bảng dưới |

**`NOTI.category` → màn đích** (chạm thông báo):

| `category` | Người nhận | Mở màn |
|------------|------------|--------|
| `CASE_OPENED`, `CASE_TAKEN`, `CASE_UPDATE`, `CASE_CLOSED`, `LIVE_VIEW_BY_CENTER` | Người thân NCT Premium | **F16** tiến trình ca (`refId` = `caseId`) — không qua F15 (R-20) |
| `CASE_ESCALATED` | Người thân NCT Premium (đi kèm `ALARM escalated=1`) | F15 chế độ LEO THANG |
| `EVENT_ACKED`, `EVENT_RESOLVED`, `ELDER_OK` | Người thân | F16 |
| `CAMERA_OFFLINE`, `CAMERA_ONLINE`, `CAMERA_DISABLED`, `PAUSE_ENDED` | Người thân | F12 |
| `BAND_ASSIGNED`, `BAND_DISCONNECTED`, `BAND_NOT_WORN`, `BAND_LOW_BATTERY` | Người thân NCT Premium | F22 |
| `PERMISSION_MISSING` | Người thân | F28 (mục kiểm tra quyền) |
| `DEVICE_BOUND`, `ELDER_CONSENT_DECLINED`, `ASSIGNMENT_CHANGED`, `HEALTH_PROFILE_UPDATED` | Người thân | F09 (`HEALTH_PROFILE_UPDATED` → F23) |
| `PAYMENT_SUCCESS`, `PAYMENT_FAILED` | Người thân đã tạo đơn | F20 bước 3 (nếu đang mở) / F21 |
| `PREMIUM_REMIND` (`body` có số ngày còn lại), `PREMIUM_EXPIRED` | Người thân | F19 |
| `WEEKLY_REPORT` | Người thân NCT Premium | F25 chi tiết báo cáo |
| `VISIT_SCHEDULED`, `VISIT_COMPLETED`, `VISIT_CANCELLED` | Người thân NCT Premium | F26 chi tiết lượt |
| `MEMBER_JOINED`, `MEMBER_REMOVED` | Người thân | F10 / F05 |

---

## 3. Bản đồ màn hình

| Mã | Màn hình | FR | Vai trò / gói |
|----|----------|----|---------------|
| **Chế độ NCT** (máy không đăng nhập) ||||
| SCR-E01 | Chờ gắn máy (mã QR) | FR-04, FR-02 | Máy chưa gắn |
| SCR-E02 | NCT đồng ý | FR-04 | NCT |
| SCR-E03 | Kiểm tra quyền trên máy NCT | FR-08 | Người thân thao tác hộ |
| SCR-E04 | Màn hình chính | FR-09, FR-20, FR-41, FR-43, FR-56, FR-16, FR-02 | NCT · cả hai gói |
| SCR-E05 | Cảnh báo "Tôi ổn" / SOS / Trung tâm đang xử lý | FR-12, FR-13, FR-20, FR-42, FR-56 | NCT · cả hai gói |
| SCR-E06 | Cài đặt (có PIN) | FR-08, FR-09 | Người thân thao tác hộ |
| SCR-E07 | Kết nối vòng tay | FR-40 | Người thân thao tác hộ · Premium |
| **Chế độ người thân** ||||
| SCR-F01 | Đăng nhập | FR-02, FR-03 | Khách |
| SCR-F02 | Đăng ký | FR-01 | Khách |
| SCR-F03 | Đổi mật khẩu | FR-03 | Người thân |
| SCR-F04 | Kiểm tra sẵn sàng | FR-08 | Người thân |
| SCR-F05 | Trang chủ (danh sách NCT, nhãn gói) | FR-04, FR-08, FR-14, FR-21 | Người thân |
| SCR-F06 | Thêm NCT | FR-04 | Người thân |
| SCR-F07 | Quét QR máy NCT | FR-04 | Người thân |
| SCR-F08 | Nhập mã mời | FR-05 | Người thân |
| SCR-F09 | Trang NCT | FR-07, FR-14, FR-41, FR-82, FR-30 | Người thân (Premium: chỉ số realtime, phụ trách) |
| SCR-F10 | Người thân của NCT | FR-05 | Người thân |
| SCR-F11 | Liên hệ SOS | FR-06 | Người thân |
| SCR-F12 | Camera | FR-10, FR-14, FR-15 | Người thân |
| SCR-F13 | Thêm / sửa camera | FR-10 | Người thân |
| SCR-F14 | Xem trực tiếp | FR-16 | Người thân |
| SCR-F15 | Báo động toàn màn hình | FR-21, FR-55 | Người thân · Free; Premium khi leo thang |
| SCR-F16 | Chi tiết sự kiện & tiến trình ca | FR-22, FR-23, FR-56 | Người thân |
| SCR-F17 | Lịch sử sự kiện | FR-23 | Người thân |
| SCR-F18 | Thống kê sự cố | FR-24 | Người thân |
| SCR-F19 | Gói dịch vụ | FR-30, FR-32 | Người thân |
| SCR-F20 | Thanh toán | FR-31, FR-73 | Người thân |
| SCR-F21 | Lịch sử giao dịch | FR-33 | Người thân |
| SCR-F22 | Chỉ số & vòng tay | FR-40, FR-41, FR-43 | Người thân · Premium |
| SCR-F23 | Hồ sơ sức khỏe | FR-60 | Người thân · Premium |
| SCR-F24 | Thẻ y tế khẩn cấp | FR-61 | Người thân · Premium |
| SCR-F25 | Báo cáo sức khỏe tuần | FR-62 | Người thân · Premium |
| SCR-F26 | Lịch chăm sóc tại nhà | FR-72, FR-73 | Người thân · Premium |
| SCR-F27 | Đặt lịch chăm sóc | FR-70, FR-73 | Người thân · Premium |
| SCR-F28 | Cài đặt NCT | FR-04, FR-07, FR-08, FR-09, FR-16, FR-89 | Người thân |
| SCR-F29 | Tài khoản | FR-02, FR-03, FR-07 | Người thân |
| **Web CMS** ||||
| SCR-C01 | Đăng nhập CMS | FR-80, FR-03 | ADMIN, STAFF, SPECIALIST |
| SCR-C02 | Bảng theo dõi realtime | FR-50, FR-41, FR-43 | STAFF |
| SCR-C03 | Hàng chờ ca sự cố | FR-51, FR-55, FR-23 | STAFF (Admin xem; CV xem ca nhờ tư vấn) |
| SCR-C04 | Xử lý ca sự cố | FR-52, FR-53, FR-54, FR-16, FR-61, FR-72 | STAFF (CV chế độ tư vấn; Admin chỉ xem metadata) |
| SCR-C05 | Hồ sơ NCT Premium | FR-60, FR-41, FR-23, FR-62, FR-72 | STAFF, SPECIALIST |
| SCR-C06 | Báo cáo tuần chờ nhận xét | FR-62, FR-63 | SPECIALIST |
| SCR-C07 | Lịch chăm sóc tại nhà | FR-71, FR-72 | STAFF |
| SCR-C08 | Người dùng & hồ sơ NCT | FR-81, FR-03 | ADMIN |
| SCR-C09 | Gói cước & giao dịch | FR-83, FR-33, FR-32 | ADMIN |
| SCR-C10 | Kho vòng tay & thiết bị | FR-84, FR-40 | ADMIN |
| SCR-C11 | Đội hiện trường | FR-85 | ADMIN |
| SCR-C12 | Nhân sự CMS & phân công | FR-80, FR-82, FR-03 | ADMIN |
| SCR-C13 | Danh mục | FR-86 | ADMIN |
| SCR-C14 | Cấu hình tham số | FR-87 | ADMIN |
| SCR-C15 | Báo cáo thống kê | FR-88 | ADMIN |
| SCR-C16 | Nhật ký truy cập | FR-89 | ADMIN |

### 3.0 Khởi động app & chuyển chế độ *(bám FR-02, D-20)*
| Điều kiện lúc mở app | Vào màn | Ghi chú |
|----------------------|---------|---------|
| Có phiên người thân (refresh token trong secure storage) | **SCR-F05** — Chế độ người thân | App **nhớ chế độ người thân** tới khi đăng xuất. Nếu máy đồng thời là máy NCT (`deviceKey` có) → dịch vụ nền Chế độ NCT vẫn chạy; ALARM cho NCT vẫn bật SCR-E05 đè lên |
| Không có phiên, có `deviceKey`, NCT đã đồng ý | **SCR-E04** | |
| Không có phiên, có `deviceKey`, NCT chưa đồng ý | SCR-E02 | |
| Không có phiên, không có `deviceKey` | **SCR-E01** | |

- **Vào Chế độ người thân:** nút **"Đăng nhập người thân"** trên E01 (nút viền dưới QR) hoặc E04 (nút nhỏ góc dưới — không cần
  PIN) → SCR-F01. Back hệ thống / nút "‹ Quay lại" trên F01, F02 → về màn đã gọi (E01 / E04).
- **Về Chế độ NCT:** "Đăng xuất" ở SCR-F29 → `POST /auth/logout` → xóa phiên → về **E04** nếu máy có `deviceKey`, ngược lại **E01**.
- Phiên hết hạn không refresh được (§2.2) → SCR-F01 (từ đó "‹ Quay lại" về E01/E04).

### 3.1 Điều hướng — Chế độ NCT
```mermaid
flowchart LR
  START((Mở app)) -- "chưa gắn" --> E01[E01 Chờ gắn máy - QR]
  START -- "đã gắn" --> E04
  E01 -- "người thân quét QR → nhận deviceKey" --> E02[E02 Đồng ý] --> E03[E03 Kiểm tra quyền] --> E04[E04 Màn hình chính]
  E04 -- "giữ SOS 3s" --> E05[E05 Cảnh báo / SOS / Trung tâm xử lý]
  PUSH((COUNTDOWN)) --> E05
  SENSOR((Ngã điện thoại / vòng tay / chỉ số)) --> E05
  E05 -- "Tôi ổn / sự kiện đóng / Về màn chính" --> E04
  E04 -- "giữ bánh răng 3s + PIN" --> E06[E06 Cài đặt] --> E07[E07 Kết nối vòng tay]
  E06 --> E03
  E01 & E04 -- "Đăng nhập người thân" --> F01[[F01 Đăng nhập — Chế độ người thân]]
  F29[[F29 Tài khoản]] -- "Đăng xuất" --> E01 & E04
  REV((DEVICE_REVOKED)) --> E01
```

### 3.2 Điều hướng — Chế độ người thân
```mermaid
flowchart LR
  F01[F01 Đăng nhập] --> F04[F04 Sẵn sàng] --> F05[F05 Trang chủ]
  F01 --> F02[F02 Đăng ký] --> F04
  F01 -- "mustChangePassword" --> F03[F03 Đổi mật khẩu]
  F05 --> F06[F06 Thêm NCT] --> F07[F07 Quét QR máy NCT] --> F09
  F05 --> F08[F08 Nhập mã mời] --> F09
  F05 --> F09[F09 Trang NCT]
  F05 --> F29[F29 Tài khoản] --> F03
  F09 --> F16[F16 Sự kiện / ca] & F17[F17 Lịch sử] & F18[F18 Thống kê] & F12[F12 Camera] & F19[F19 Gói dịch vụ] & F28[F28 Cài đặt NCT]
  F09 -- "Premium" --> F22[F22 Chỉ số & vòng] & F23[F23 Hồ sơ SK] & F24[F24 Thẻ y tế] & F25[F25 Báo cáo tuần] & F26[F26 Chăm sóc tại nhà]
  F09 -. "Free: mục khóa" .-> F19
  F19 --> F20[F20 Thanh toán] & F21[F21 Giao dịch]
  F26 --> F27[F27 Đặt lịch] -- "vượt hạn mức" --> F20
  F28 --> F10[F10 Người thân] & F11[F11 Liên hệ SOS] & F07
  F12 --> F13[F13 Thêm camera] & F14[F14 Xem trực tiếp]
  F17 --> F16
  PUSH((ALARM: Free / leo thang)) --> F15[F15 Báo động] --> F16
  PUSH2((NOTI CASE_*)) --> F16
  F29 -- "Đăng xuất" --> NCT[[E01 / E04 Chế độ NCT]]
```

### 3.3 Điều hướng — Web CMS theo vai trò
Menu trái **khác nhau theo `role`** (1 tài khoản = 1 vai trò). Mục không thuộc vai trò **không hiện**; gõ URL trực tiếp → trang
403 "Bạn không có quyền truy cập mục này".

| Vai trò | Trang mặc định | Menu |
|---------|----------------|------|
| `STAFF` | C02 | Bảng theo dõi (C02) · Hàng chờ ca sự cố (C03) · Lịch chăm sóc tại nhà (C07) — C04 mở từ C02/C03, C05 mở từ C02 |
| `SPECIALIST` | C06 | Báo cáo tuần (C06, gồm tab "NCT phụ trách" → C05 — R-19) · Ca nhờ tư vấn (C03 chế độ tư vấn → C04) |
| `ADMIN` | C03 | Hàng chờ ca sự cố — chỉ xem (C03) · Người dùng & NCT (C08) · Gói cước & giao dịch (C09) · Kho vòng tay & thiết bị (C10) · Đội hiện trường (C11) · Nhân sự & phân công (C12) · Danh mục (C13) · Cấu hình (C14) · Báo cáo (C15) · Nhật ký truy cập (C16) |

```mermaid
flowchart LR
  C01[C01 Đăng nhập] -- STAFF --> C02[C02 Bảng theo dõi]
  C01 -- SPECIALIST --> C06[C06 Báo cáo tuần]
  C01 -- ADMIN --> C03A[C03 Hàng chờ - chỉ xem]
  subgraph STAFF
    C02 --> C05[C05 Hồ sơ NCT]
    C02 -- "badge ca" --> C04[C04 Xử lý ca]
    C03[C03 Hàng chờ] -- "Nhận ca" --> C04
    C07[C07 Lịch chăm sóc]
    C04 --> C05
  end
  subgraph SPECIALIST
    C06 --> C05S[C05 Hồ sơ NCT]
    C03T[C03 Ca nhờ tư vấn] --> C04T[C04 chế độ tư vấn]
  end
  subgraph ADMIN
    C03A --> C04M[C04 metadata]
    C08[C08 Người dùng & NCT] --> C12[C12 Nhân sự & phân công]
    C09[C09 Gói & giao dịch]
    C10[C10 Kho vòng tay] 
    C11[C11 Đội hiện trường]
    C13[C13 Danh mục] 
    C14[C14 Cấu hình]
    C15[C15 Báo cáo]
    C16[C16 Nhật ký]
  end
  WS((Socket.IO case.created)) --> C03
```

---

## 4. Đặc tả màn hình — Chế độ NCT

> Quy ước riêng: chữ ≥ 24sp, nút chính ≥ 96dp, tương phản ≥ 7:1, mọi câu hiển thị được **đọc bằng giọng nói tiếng Việt**.
> **Không có ô nhập liệu** cho NCT (PIN ở E06 do người thân nhập). Nút Back hệ thống bị vô hiệu ở E04, E05. Mọi API của chế
> độ này gửi header `X-Device-Key` (trừ E01). Dịch vụ nền (foreground service) chạy từ khi qua E03: phát hiện ngã bằng điện
> thoại (FR-12), BLE vòng tay (Premium — FR-41..43), outbox.

### SCR-E01 — Chờ gắn máy *(FR-04, FR-02)*
- **Tiền điều kiện:** máy chưa có `deviceKey` (lần đầu, bị gỡ, hoặc `DEVICE_REVOKED`) và không có phiên người thân (§3.0).
- **Element:**
  | # | Element | Loại | Hành vi / điều kiện | Nguồn / API |
  |---|---------|------|---------------------|-------------|
  | 1 | Tiêu đề "Gắn điện thoại này cho người cao tuổi" | text | Đọc giọng nói khi vào màn | — |
  | 2 | **Mã QR** lớn (≥ 60% chiều ngang) | QR | Nội dung `qrPayload` (`eldercare://bind?c={pairCode}`); độ sáng màn hình tự tăng tối đa khi ở màn này | `POST /elder/pair-codes` |
  | 3 | **Mã chữ 8 ký tự** dưới QR, chia 2 nhóm (ví dụ `K7Q2-9XMB`) (R-22) | text | Để người thân gõ ở F07 "Nhập mã thủ công" khi không quét được | như trên |
  | 4 | Đồng hồ "Mã đổi sau mm:ss" | text | Đếm tới `expiresAt` (CFG-21) | như trên |
  | 5 | Hướng dẫn 3 bước | text | "1. Trên điện thoại của bạn, mở ElderCare và đăng nhập người thân. 2. Thêm người cao tuổi (hoặc Cài đặt NCT → Gắn lại điện thoại). 3. Quét mã này." + dòng phụ "Dùng một điện thoại khác để quét." | — |
  | 6 | Nút viền **"Đăng nhập người thân"** | button | → SCR-F01 (Chế độ người thân); dừng polling khi rời màn | — |
- **Luồng UI** (bám FR-04):
  | # | Thao tác / sự kiện | Phản hồi | API | Điều hướng |
  |---|--------------------|----------|-----|------------|
  | 1 | Vào màn | Vòng xoay lớn → hiện QR (2)(3)(4) | `POST /elder/pair-codes {model, appVersion, androidVersion}` → `{pairCode, qrPayload, pollToken, expiresAt}` | — |
  | 2 | Chờ (màn đang mở, app foreground) | **Polling mỗi 3 giây** | `GET /elder/pair-codes/{pollToken}` → `status: PENDING` | — |
  | 3 | Người thân quét thành công (F07) | Lần poll kế tiếp trả `status: BOUND, deviceKey, elder {id, fullName}, termsVersion` → rung + "Đã gắn với hồ sơ {elder.fullName}" (đọc giọng nói) | như trên | Lưu `deviceKey` (secure storage) → `PUT /elder/push-token` → SCR-E02 |
  | 4 | Hết `expiresAt` (hoặc poll trả `status: EXPIRED`) | QR mờ 1 giây → tự xin mã mới, QR mới, đồng hồ chạy lại (không cần thao tác) | `POST /elder/pair-codes` | — |
  | 5 | App xuống nền / màn tắt | Dừng polling; trở lại foreground → poll ngay 1 lần, hết hạn thì xin mã mới | — | — |
- **Ngoại lệ:** 1a. Mất mạng → thay QR bằng khối "Không có kết nối mạng. Hãy bật Wi-Fi hoặc dữ liệu di động." + nút "Thử lại"
  (gắn máy bắt buộc online, không vào outbox). 2a. Poll lỗi mạng tạm thời → im lặng, poll lại chu kỳ sau; lỗi liên tiếp 5 lần →
  khối mất mạng như 1a. 2b. `RATE_LIMITED` → giãn chu kỳ poll lên 10 giây.

### SCR-E02 — NCT đồng ý *(FR-04)*
- **Element:** (1) Lời chào "Chào {tên NCT}" + câu đồng ý SRS FR-04 (tên lấy từ `elder.fullName`), tự đọc khi vào màn; nút loa
  "Nghe lại". (2) Nút xanh **"TÔI ĐỒNG Ý"** (≥ 1/3 màn). (3) Nút viền "Không đồng ý".
- **Luồng UI:** (2) → `POST /elder/consent {accepted:true}` → SCR-E03. (3) → `{accepted:false}` → màn "Bạn có thể đổi ý bất cứ
  lúc nào" + nút "TÔI ĐỒNG Ý" (lặp lại bước 1). Chưa đồng ý: không vào E04, không chạy dịch vụ nền.
- **Ngoại lệ:** mất mạng → giữ màn, đọc "Chưa gửi được, hãy thử lại", nút giữ nguyên.

### SCR-E03 — Kiểm tra quyền trên máy NCT *(FR-08)*
- **Tiền điều kiện:** sau E02; hoặc từ E06; hoặc tự mở mỗi ngày 1 lần nếu còn mục chưa đạt (chỉ hiện banner trên E04, không chặn NCT).
- **Element:** danh sách mục FR-08 cột "Máy NCT" — mỗi dòng: tên mục, ✔/✘, nút "Cấp quyền" (dialog hệ thống / trang cài đặt
  tương ứng, kèm hướng dẫn theo hãng). Các mục: hiển thị toàn màn hình khi khóa máy · gọi điện · vị trí · chạy nền & bỏ tối ưu
  pin · cảm biến chuyển động · thông báo · **Bluetooth (chỉ hiện khi NCT Premium)**. Nút **"Thử báo động"** (enable khi mục
  toàn màn hình ✔). Nút "Xong" (luôn enable).
- **Luồng UI:** mỗi lần quay lại màn → đọc lại quyền → `PUT /elder/permissions`. "Thử báo động" → hẹn 5 giây hiện SCR-E05 chế
  độ THỬ (cục bộ, không gọi API). "Xong" → SCR-E04, khởi động dịch vụ nền.
- **Ngoại lệ:** máy không có giọng đọc tiếng Việt → dòng phụ "Cài giọng đọc tiếng Việt" + nút mở cài đặt TTS.

### SCR-E04 — Màn hình chính *(FR-09, FR-20, FR-41, FR-43, FR-56, FR-16)*
- **Tiền điều kiện:** đã gắn máy, NCT đồng ý. Vào màn → `GET /elder/me` (hồ sơ, `plan`, cấu hình, liên hệ SOS, số tổng đài
  CFG-19, vòng tay được gán) — lưu đệm để chạy offline; `GET /elder/status` khi vào màn, khi app trở lại foreground, khi nhận
  push `STATUS`, và mỗi 30 giây khi có sự kiện/ca đang mở.
- **Element:**
  | # | Element | Loại | Hành vi / điều kiện | Nguồn |
  |---|---------|------|---------------------|-------|
  | 1 | Giờ, thứ, ngày | text | Cập nhật mỗi phút | đồng hồ máy |
  | 2 | Nút **SOS** đỏ tròn | button (giữ) | ≥ 1/2 màn; giữ → vòng tiến trình 3 giây + rung mỗi giây; thả trước 3 giây → không làm gì | — |
  | 3 | **Thẻ trạng thái hỗ trợ** (xanh lá, chữ to) | card | Chỉ hiện khi có sự kiện/ca đang mở **và** E05 đã được đóng về E04. Free: "Đã báo người thân" → "{tên} đã biết và đang đến" (khi ACKNOWLEDGED). Premium: "Trung tâm ElderCare đang xử lý" (`WAITING`/`ESCALATED`/`IN_PROGRESS`) → **"Người hỗ trợ đang đến"** (`DISPATCHED`, dispatch `CALLED`/`EN_ROUTE`) → "Người hỗ trợ đã đến" (`ON_SITE`). Chạm → mở lại E05. Đọc giọng nói mỗi lần đổi chữ | `GET /elder/status` |
  | 4 | Trạng thái vòng tay | icon + chữ | **Chỉ Premium có vòng `PAIRED`**: xanh "Vòng tay đang đo" · cam "Vòng tay chưa đeo" (`NOT_WORN`) · cam "Vòng tay sắp hết pin — hãy sạc" (`LOW_BATTERY`) · đỏ "Mất kết nối vòng tay" (`DISCONNECTED`). Premium có vòng `ASSIGNED` chưa ghép → chữ nhỏ "Chưa ghép vòng tay". Free → ẩn | dịch vụ nền BLE |
  | 5 | "Đang có người xem camera" | text | Hiện khi nhận push `LIVE_VIEW active=1`, ẩn khi `active=0` (người thân hoặc nhân viên trung tâm — D-36) | push |
  | 6 | Banner "Điện thoại chưa đủ quyền" | banner nhỏ | Khi E03 còn mục ✘ — chạm không làm gì | cục bộ |
  | 7 | Bánh răng | icon nhỏ góc trên phải | Giữ 3 giây → hộp nhập PIN | — |
  | 8 | Nút nhỏ **"Đăng nhập người thân"** | text button góc dưới | Chữ ≥ 16sp, màu xám, không cần PIN → SCR-F01 | — |
  | 9 | Dải "Đang chờ mạng" | text nhỏ | Khi outbox có mục | outbox |
- **Luồng UI — SOS** (bám FR-20): giữ đủ 3 giây → **ngay lập tức**: (a) mở cuộc gọi: **Free** → liên hệ SOS số 1; **Premium** →
  **số tổng đài trực CFG-19** (đều lấy từ bản đệm `GET /elder/me`, gọi được khi mất mạng); (b) lấy GPS; (c) `POST /elder/sos`
  (outbox nếu offline) → SCR-E05 chế độ SOS. Có tọa độ sau → `POST /elder/sos/{id}/location`.
- **Luồng UI — PIN:** giữ (7) 3 giây → hộp 4 ô số (bàn phím số to) → so với hash PIN trong bản đệm (offline được) → đúng: SCR-E06;
  sai: "PIN không đúng" (5 lần sai → khóa 15 phút, đếm cục bộ — FR-09).
- **Ngoại lệ:** SOS không có quyền gọi / không SIM → E05 hiện câu SRS FR-20 tương ứng. Đã có SOS đang mở → vẫn gọi và gửi API.
  Premium nhưng bản đệm chưa có số tổng đài → gọi liên hệ SOS số 1 (dự phòng — bám FR-20).

### SCR-E05 — Cảnh báo "Tôi ổn" / SOS / Trung tâm đang xử lý *(FR-12, FR-13, FR-20, FR-42, FR-56)*
Một màn hình, nhiều chế độ. Vào màn từ: push `COUNTDOWN` cho máy NCT (ngã camera), dịch vụ nền phát hiện **ngã điện thoại**
(FR-12), **ngã vòng tay** (`fallAlert`) hoặc **chỉ số bất thường** (FR-42 — đánh giá cục bộ CFG-11..13), hoặc SOS từ E04.

| Chế độ | Vào khi | Nội dung | Nút |
|--------|---------|----------|-----|
| **TÔI ỔN?** | Sự kiện ở `COUNTDOWN` | Câu SRS FR-13 theo loại ("Bạn có bị ngã không?" / "Nhịp tim của bạn bất thường" / "Nồng độ oxy trong máu thấp"), đọc lặp mỗi 10 giây; số đếm ngược lớn tới `countdownEndsAt` (CFG-01); chuông to + rung | **"TÔI ỔN"** xanh rất lớn |
| **ĐÃ BÁO** *(Free)* | Hết đếm ngược, gói Free | "Đã báo cho người thân. Hãy cố gắng giữ bình tĩnh." | "VỀ MÀN HÌNH CHÍNH" (viền) |
| **ĐANG ĐẾN** *(Free)* | Push `STATUS` → `GET /elder/status` có `helperComing = true` | "{Tên người thân} đã biết và đang đến giúp bạn." (đọc 2 lần) | "VỀ MÀN HÌNH CHÍNH" |
| **TRUNG TÂM ĐANG XỬ LÝ** *(Premium)* | Hết đếm ngược hoặc SOS, gói Premium → ca sự cố | Theo `case.status` từ `GET /elder/status` (gọi khi nhận push `STATUS`): `WAITING`/`ESCALATED` → "Đã báo trung tâm ElderCare và người thân. Nhân viên sẽ gọi cho bạn ngay." · `IN_PROGRESS` → "Nhân viên trung tâm đang hỗ trợ bạn. Hãy nghe điện thoại." · `DISPATCHED` → **"Người hỗ trợ đang đến."** · `ON_SITE` → "Người hỗ trợ đã đến." Mỗi lần đổi → đọc giọng nói + rung | "VỀ MÀN HÌNH CHÍNH" |
| **SOS** | Từ E04 | Free: "Đã gửi SOS. Đang gọi {tên liên hệ số 1}." · Premium: "Đã gửi SOS. Đang gọi tổng đài ElderCare." Sau khi cuộc gọi kết thúc → chuyển ĐÃ BÁO (Free) / TRUNG TÂM ĐANG XỬ LÝ (Premium) | Free: "Gọi người tiếp theo" (liên hệ kế tiếp, vòng lại từ đầu) · Premium: "Gọi lại tổng đài" · cả hai: "Hủy SOS (bấm nhầm)" — chỉ hiện trong CFG-08 giây |
| *(THỬ)* | E03 / E06 / push `test=1` | Như TÔI ỔN?, nhãn "THỬ" | "TÔI ỔN" (chỉ đóng màn) |

- **Luồng UI:**
  | # | Thao tác / sự kiện | Phản hồi | API |
  |---|--------------------|----------|-----|
  | 1 | Phát hiện trên máy (ngã điện thoại / vòng tay / chỉ số) | Mở chế độ TÔI ỔN? **ngay** với đếm ngược cục bộ CFG-01 | `POST /elder/events {clientEventId, type, source, detectedAt, detail \| fall}` → `{eventId, status, countdownEndsAt}` (căn lại đồng hồ theo server); offline → outbox |
  | 2 | Push `COUNTDOWN` (ngã camera) | Mở chế độ TÔI ỔN? | dữ liệu push `eventId`, `countdownEndsAt` (hoặc `GET /elder/status`) |
  | 3 | Bấm "TÔI ỔN" | Tắt chuông; "Đã hủy cảnh báo." → về E04 sau 3 giây | `POST /elder/events/{id}/ok` |
  | 3' | Bấm "TÔI ỔN" khi sự kiện còn trong outbox (offline) | Xóa mục khỏi outbox, "Đã hủy cảnh báo." | — |
  | 4 | Không bấm tới hết giờ | Free → ĐÃ BÁO; Premium → TRUNG TÂM ĐANG XỬ LÝ. Offline: mục outbox được đánh dấu `localCountdownDone=true`, gửi ngay khi có mạng | — (server: job `COUNTDOWN_EXPIRE`) |
  | 5 | Bấm "Hủy SOS" | Hộp xác nhận to "Bạn bấm nhầm?" → "ĐÚNG, HỦY" (Premium: ca chưa có NV nhận → ca đóng `FALSE_ALARM` — R-12) | `POST /elder/sos/{id}/cancel` |
  | 6 | Đang ở ĐÃ BÁO / ĐANG ĐẾN / TRUNG TÂM ĐANG XỬ LÝ | Cập nhật chữ theo push; kiểm tra mỗi 30 giây; sự kiện `RESOLVED`/`CANCELLED_BY_ELDER` hoặc ca `CLOSED` → "Sự cố đã được xử lý xong." → E04 | `GET /elder/status` |
  | 7 | Bấm "VỀ MÀN HÌNH CHÍNH" | Về E04; thẻ trạng thái hỗ trợ (E04 #3) tiếp tục hiển thị | — |
- **Ngoại lệ:** 3a. Phản hồi `{status:"ALERTING", noted:true}` (bấm muộn, server đã chuyển) → Free: ĐÃ BÁO + đọc "Người thân
  sẽ biết bạn đã bấm Tôi ổn."; Premium: TRUNG TÂM ĐANG XỬ LÝ + "Trung tâm sẽ biết bạn đã bấm Tôi ổn." 5a. `SOS_CANCEL_EXPIRED` →
  ẩn nút hủy. 4a. Free chưa có người thân nhận (`noRecipients`) → câu SRS FR-21 + nút "GỌI 115". 1a. Sự kiện mới trong cửa
  sổ gộp CFG-05 (server trả `merged: true`) → giữ màn hiện tại, không mở chế độ mới. 1b. Chỉ số bị chặn CFG-14 (`suppressed:
  true`) → đóng E05 về E04.
- **Ưu tiên:** E05 đè mọi màn (kể cả Chế độ người thân trên cùng máy — D-20); khi đang ở E05 không hiện F15 của cùng sự kiện.

### SCR-E06 — Cài đặt (có PIN) *(FR-08, FR-09)*
- **Element:** "Kiểm tra quyền" → E03 · **"Kết nối vòng tay"** → E07 (chỉ hiện khi NCT Premium — Free: ẩn mục này, theo FR-09) ·
  "Thử báo động" (như E03) · Phiên bản app · nút "Đóng" → E04. Tự đóng sau 2 phút không thao tác.
- Không có: đăng xuất, gỡ máy, xem hồ sơ (FR-09). Gỡ máy chỉ làm từ SCR-F28 hoặc CMS.

### SCR-E07 — Kết nối vòng tay *(FR-40)* — Premium
- **Tiền điều kiện:** NCT Premium; vòng tay đã được Admin gán (`GET /elder/me` → `band {code, status}`). Không có vòng
  được gán → khối "Chưa có vòng tay được cấp cho {tên}. Trung tâm sẽ gửi vòng tay sau khi kích hoạt Premium." (không có nút quét).
- **Element:**
  | # | Element | Hành vi / điều kiện |
  |---|---------|---------------------|
  | 1 | Khối "Vòng tay được cấp": mã thiết bị `band.code` (chữ to), trạng thái `ASSIGNED` "Chưa ghép" / `PAIRED` "Đã ghép" | từ `GET /elder/me` |
  | 2 | Khối trực tiếp (khi đã ghép & kết nối): nhịp tim, SpO2, pin, trạng thái đeo | dịch vụ nền BLE |
  | 3 | Nút **"Tìm vòng tay"** (hiện khi `ASSIGNED`, hoặc "Ghép lại" khi `PAIRED` — đổi điện thoại / mất ghép) | |
  | 4 | Danh sách vòng tìm thấy: tên quảng bá + cột sóng; vòng có mã trùng (1) đứng đầu, nhãn "Vòng của {tên}" | chỉ thiết bị có **dịch vụ GATT riêng ElderCare** |
- **Luồng UI** (bám FR-40):
  | # | Thao tác | Phản hồi | API |
  |---|----------|----------|-----|
  | 1 | "Tìm vòng tay" | Bật Bluetooth nếu tắt (dialog hệ thống); quét 30 giây, lọc theo UUID dịch vụ ElderCare | — |
  | 2 | Chọn vòng | "Đang kết nối…" (≤ 20 giây) → **đọc đặc tính `deviceCode`** | BLE |
  | 3 | `deviceCode` đọc được **khác** mã được gán (1) | Dừng, ngắt kết nối; khối đỏ "Vòng tay này không phải vòng được cấp cho {tên}. Mã trên vòng: {X} — mã được cấp: {Y}." + "Tìm lại" | — (kiểm tra cục bộ, không gửi) |
  | 4 | `deviceCode` khớp | **Ghi đặc tính `config`** (CFG-09/10 từ bản đệm `GET /elder/me` — R-03, làm lại ở **mỗi lần kết nối**); đăng ký notify Heart Rate `0x180D`, Pulse Oximeter `0x1822`, Battery `0x180F`, `wornState`, `fallAlert`, **`activity`** (R-02); chờ số đo đầu (≤ 30 giây) | `POST /elder/band/pair {deviceCode, bleAddress, firmware}` |
  | 5 | Server xác nhận | "Đã kết nối — nhịp tim {bpm}, SpO2 {%}" (đọc giọng nói); E04 hiện trạng thái vòng; bắt đầu gửi lô `POST /elder/vitals` mỗi phút (kèm `latest` mỗi 5 giây khi server trả `liveWatch = true` — R-10) và `PUT /elder/band-status` khi đổi trạng thái | — |
- **Ngoại lệ:** 1a. Không tìm thấy vòng nào → "Không tìm thấy vòng tay. Hãy bật vòng (giữ nút 3 giây) và để gần điện thoại." +
  "Tìm lại". 2a. Kết nối quá 20 giây → "Không kết nối được" + "Tìm lại". 4a. `BAND_CODE_MISMATCH` (server từ chối — Admin vừa
  đổi vòng gán) → như bước 3, tải lại `GET /elder/me`. 4b. `BAND_NOT_ASSIGNED` → khối "Chưa có vòng tay được cấp…" như tiền
  điều kiện. 4c. `PREMIUM_REQUIRED` → "Gói Premium của {tên} đã hết hạn, không thể ghép vòng tay." (không có nút mở F19 — Chế độ
  NCT). Mất mạng ở bước 4 → giữ kết nối BLE, đệm số đo; gửi `POST /elder/band/pair` khi có mạng (dải "Đang chờ mạng").

---

## 5. Đặc tả màn hình — Chế độ người thân

### SCR-F01 — Đăng nhập *(FR-02, FR-03)*
- **Element:** nút "‹ Quay lại" (về E01/E04 — §3.0) · SĐT (bàn phím số) · Mật khẩu (ẩn/hiện) · nút "Đăng nhập" (enable khi 2 ô
  không rỗng) · "Quên mật khẩu" · "Đăng ký".
- **Luồng UI:** "Đăng nhập" → `POST /auth/login {phone, password, deviceName}` → lưu token (app **nhớ chế độ người thân**) →
  `PUT /me/push-token` → `mustChangePassword` ? SCR-F03 : (lần đầu trên máy ? SCR-F04 : SCR-F05). "Quên mật khẩu" → hộp: câu
  SRS FR-03 (liên hệ quản trị viên để đặt lại) + SĐT/email hỗ trợ + nút gọi.
- **Ngoại lệ:** `AUTH_INVALID` → lỗi dưới ô mật khẩu, xóa ô mật khẩu. `AUTH_TEMP_LOCKED` → dialog với số phút (CFG-23).
  `AUTH_LOCKED` → dialog. `AUTH_PENDING_DELETE` → hộp "Khôi phục tài khoản?" → đồng ý gửi lại với `restore:true`.

### SCR-F02 — Đăng ký *(FR-01)*
- **Element:** Họ tên · SĐT · Mật khẩu · Nhập lại mật khẩu · 3 ô tick (Điều khoản, Chính sách dữ liệu nhạy cảm, Tuyên bố miễn
  trừ "ElderCare không chẩn đoán bệnh và không thay thế 115" — mỗi ô có link mở nội dung) · nút "Đăng ký" (enable khi đủ 3 tick).
- **Validate trên UI:** khi rời ô, theo bảng validate FR-01.
- **Luồng UI:** `POST /auth/register` → SCR-F04 → SCR-F05 trạng thái empty.
- **Ngoại lệ:** `AUTH_PHONE_EXISTS` → lỗi dưới ô SĐT + link "Đăng nhập" (điền sẵn SĐT). `RATE_LIMITED` theo §2.2.

### SCR-F03 — Đổi mật khẩu *(FR-03)*
- **Element:** Mật khẩu hiện tại (khi bắt buộc đổi: mật khẩu tạm Admin cấp) · Mật khẩu mới · Nhập lại · nút "Lưu".
- **Luồng UI:** `POST /auth/change-password` → toast "Đã đổi mật khẩu" → vào từ bắt buộc: SCR-F04; ngược lại quay lại.
- **Ngoại lệ:** `AUTH_WRONG_PASSWORD` dưới ô hiện tại; mật khẩu mới trùng cũ → lỗi dưới ô mới. Vào từ bắt buộc: không có Back,
  có "Đăng xuất" (→ §3.0).

### SCR-F04 — Kiểm tra sẵn sàng *(FR-08)*
- **Element:** 3 mục FR-08 cột "Người thân" (thông báo toàn màn hình · bỏ tối ưu pin · vượt Không làm phiền) — ✔/✘ +
  "Khắc phục" kèm hướng dẫn theo hãng · nút "Thử báo động" (`POST /me/test-alarm` → sau 5 giây SCR-F15 chế độ THỬ) · "Tiếp tục".
- Mục ✘ còn lại → banner đỏ trên F05 "Bạn có thể không nhận được báo động. Bấm để khắc phục." → mở lại màn này.

### SCR-F05 — Trang chủ *(FR-04, FR-08, FR-14, FR-21)*
- **Element:**
  | # | Element | Hành vi / điều kiện | Nguồn / API |
  |---|---------|---------------------|-------------|
  | 1 | Banner đỏ sẵn sàng | Khi F04 còn mục ✘ | cục bộ |
  | 2 | Thẻ "Đang có sự cố" | Mỗi NCT có sự kiện/ca mở: 1 thẻ đỏ (NCT, loại, thời điểm; Free: trạng thái sự kiện; Premium: bước ca "Trung tâm đang xử lý" / "Người hỗ trợ đang đến") → SCR-F16; luôn ở **đầu** trang | `GET /elders` (tóm tắt `badges.openEventId` / `badges.openCaseId` — R-21) → `GET /events/{id}` / `GET /cases/{id}` |
  | 3 | Danh sách NCT | Thẻ: tên, tuổi, **nhãn gói** (§2.4), biểu tượng đỏ camera mất kết nối / vòng tay có cảnh báo (Premium), trạng thái hồ sơ (`CHO_GHEP` → "Chưa gắn điện thoại", `CHO_DONG_Y` → "Chưa đồng ý", `PENDING_DELETE` → "Đang chờ xóa") → SCR-F09 | `GET /elders` |
  | 4 | Nút "Thêm người cao tuổi" | → SCR-F06 | — |
  | 5 | Nút "Nhập mã mời" | → SCR-F08 | — |
  | 6 | Thanh dưới | Trang chủ · Tài khoản (F29) | — |
- **Trạng thái:** Empty: minh họa + "Bạn chưa theo dõi người cao tuổi nào" + nút (4), (5). Kéo xuống để làm mới; tự làm mới khi
  app trở lại foreground và khi nhận push `ALARM` hoặc `NOTI` nhóm sự cố (`CASE_*`, `EVENT_*`, `ELDER_OK`).

### SCR-F06 — Thêm NCT *(FR-04)*
- **Element:** Họ tên · Ngày sinh (bộ chọn ngày) · Giới tính · SĐT NCT · Địa chỉ (dùng cho đội hiện trường / chăm sóc tại nhà) ·
  ô tick xác nhận giám hộ (câu FR-04) · PIN Cài đặt 4 số + nhập lại · nút "Tạo hồ sơ" (enable khi đã tick).
- **Luồng UI:** `POST /elders` → toast "Đã tạo hồ sơ (gói Free)" → SCR-F07 (có nút "Để sau" → F09 với banner "Chưa gắn điện thoại").
- **Ngoại lệ:** `LINK_LIMIT_RELATIVE` → dialog; PIN nhập lại không khớp → lỗi dưới ô.

### SCR-F07 — Quét QR máy NCT *(FR-04)*
- **Tiền điều kiện:** mở từ F06 (NCT vừa tạo), F09 banner "Chưa gắn điện thoại", hoặc F28 "Gắn lại điện thoại" — luôn mang `elderId`.
- **Element:** khung camera quét QR (xin quyền camera khi vào màn; từ chối → nút "Cấp quyền camera") · hướng dẫn "Trên điện thoại
  của người cao tuổi, mở ElderCare — mã QR hiện ngay trên màn hình" · link **"Nhập mã thủ công"** → ô nhập mã chữ (E01 #3) + "Gắn".
- **Luồng UI** (bám FR-04):
  | # | Thao tác | Phản hồi | API | Điều hướng |
  |---|----------|----------|-----|------------|
  | 1 | Đưa camera vào QR `eldercare://bind?c=…` (hoặc gõ mã chữ ở "Nhập mã thủ công" — R-22) | Rung nhẹ, dừng quét; hộp "Gắn điện thoại này cho {tên NCT}?" | — | — |
  | 2 | Bấm "Gắn" | Spinner | `POST /elders/{id}/bind-device {code}` | — |
  | 3 | Thành công | Màn kết quả ✔ "Đã gắn điện thoại của {tên}. Hãy đưa máy cho {tên} bấm **Tôi đồng ý**, sau đó kiểm tra quyền trên máy." + nút "Xong" | — | SCR-F09 |
- **Ngoại lệ:** 1a. QR không đúng định dạng `eldercare://bind` → toast "Đây không phải mã ElderCare", tiếp tục quét.
  2a. `PAIR_CODE_EXPIRED` → dialog "Mã đã hết hạn. Mã trên máy người cao tuổi tự đổi — hãy quét lại." → quét tiếp.
  2b. `DEVICE_ALREADY_BOUND` (hồ sơ đã có máy NCT) → hộp "Điện thoại cũ của {tên} sẽ bị gỡ. Tiếp tục?" — "Tiếp tục" → gửi lại
  `{code, replace: true}` (máy cũ nhận `DEVICE_REVOKED`); "Hủy" → quay lại. 2c. `ELDER_NOT_ACTIVE` → dialog (hồ sơ đang chờ
  xóa). 2d. Mất mạng → §2.1, giữ mã đã quét, nút "Thử lại".

### SCR-F08 — Nhập mã mời *(FR-05)*
- **Element:** 6 ô số · nút "Quét QR" (đọc mã mời) · nút "Tham gia".
- **Luồng UI:** `POST /links/join {code}` → toast "Đã liên kết với {tên NCT}" → SCR-F09.
- **Ngoại lệ:** `LINK_CODE_INVALID` dưới ô; `LINK_EXISTS`, `LINK_LIMIT_*` → dialog.

### SCR-F09 — Trang NCT *(FR-07, FR-14, FR-41, FR-82, FR-30)*
- **Tiền điều kiện:** liên kết ACTIVE. Có bộ chọn NCT (§2.3).
- **Element:**
  | # | Element | Hành vi / điều kiện | Nguồn / API |
  |---|---------|---------------------|-------------|
  | 1 | Đầu trang: tên, tuổi, **nhãn gói**, nút **"Gọi {NCT}"**, nút **"Thẻ y tế"** → F24 (Premium; Free: ẩn) | | `GET /elders/{id}` |
  | 2 | Thẻ sự kiện / ca đang mở (nếu có) → F16 | Luôn ở đầu | `GET /elders/{id}/events?status=open` |
  | 3 | Banner trạng thái hồ sơ | `CHO_GHEP` → "Chưa gắn điện thoại người cao tuổi" + nút → F07; `CHO_DONG_Y` → câu FR-04; `PENDING_DELETE` → "Hồ sơ sẽ bị xóa vĩnh viễn ngày {dd/MM}" + nút "Khôi phục" | `POST /elders/{id}/restore` |
  | 4 | Banner gia hạn (Premium còn ≤ 7 ngày, hoặc đã hết hạn) | "Gói Premium hết hạn ngày {dd/MM}" + nút "Gia hạn" → F19 | `GET /elders/{id}` (`plan`, `premiumUntil`) |
  | 5 | **Khối chỉ số realtime** *(Premium)* | Nhịp tim, SpO2 (số to, tô cam khi ngoài ngưỡng CFG-12/13), "Đo lúc hh:mm:ss", trạng thái vòng → F22. Làm mới **mỗi 5 giây** khi màn đang mở (dừng khi rời màn / app nền). Vòng chưa ghép → "Vòng tay chưa ghép — ghép trên máy người cao tuổi (Cài đặt → Kết nối vòng tay)" | `GET /elders/{id}/vitals/live` |
  | 6 | **Khối "Trung tâm phụ trách"** *(Premium)* | "Nhân viên phụ trách: {tên}" · "Chuyên viên y tế: {tên}" · nút "Gọi tổng đài trung tâm" (CFG-19). Chưa phân công → "Trung tâm đang phân công người phụ trách" | `GET /elders/{id}` (`assignedStaff`, `assignedSpecialist`) |
  | 7 | Ô tóm tắt | Camera (số ONLINE / tổng, đỏ nếu có OFFLINE/PAUSED) → F12 · Sự cố 30 ngày (số) → F18 · *(Premium)* Báo cáo tuần mới nhất (tuần, "Mới" nếu chưa xem) → F25 · *(Premium)* Lượt chăm sóc tiếp theo + "còn {x} lượt miễn phí" → F26 | `GET /elders/{id}/cameras`, `GET /elders/{id}/event-stats`, `GET /elders/{id}/weekly-reports`, `GET /elders/{id}/home-visit-quota` |
  | 8 | Lưới mục | Lịch sử sự kiện (F17) · Thống kê sự cố (F18) · Camera (F12) · Chỉ số & vòng tay (F22) 🔒 · Hồ sơ sức khỏe (F23) 🔒 · Thẻ y tế (F24) 🔒 · Báo cáo tuần (F25) 🔒 · Chăm sóc tại nhà (F26) 🔒 · Gói dịch vụ (F19) · Cài đặt (F28). 🔒 = khóa trên NCT Free (§2.4) | — |
- **Trạng thái:** mỗi khối tự xử lý loading/lỗi riêng (một khối lỗi không chặn khối khác). NCT Free: không gọi API khối (5)(6),
  khối (7) bỏ 2 ô Premium; thay bằng thẻ "Nâng cấp Premium — vòng tay đo nhịp tim, trung tâm 24/7 xử lý sự cố" → F19.

### SCR-F10 — Người thân của NCT *(FR-05)*
- **Element:** danh sách thành viên (tên, SĐT che, ngày liên kết) · menu ⋮ mỗi dòng: "Gỡ" (không hiện ở dòng của mình) · nút
  "Mời người thân" · nút "Rời khỏi". Là người thân duy nhất → "Rời khỏi" disable + dòng phụ "Bạn là người thân duy nhất — chỉ có
  thể xóa hồ sơ ở Cài đặt" (link F28).
- **Luồng UI:** "Mời" → `POST /elders/{id}/invites` → hộp mã 6 số lớn + QR + đếm ngược (CFG-21) + "Chia sẻ" (share sheet, chỉ gửi
  mã). "Gỡ" → hộp → `DELETE /elders/{id}/members/{userId}`. "Rời khỏi" → hộp → cùng API với `userId` của mình → F05.
  Danh sách: `GET /elders/{id}/members`.
- **Ngoại lệ:** `LAST_RELATIVE` → dialog câu SRS + nút "Xóa hồ sơ" → F28.

### SCR-F11 — Liên hệ SOS *(FR-06)*
- **Element:** danh sách có thứ tự, kéo-thả; dòng số 1 nhãn "Được gọi khi bấm SOS" (Premium: nhãn đổi thành "Được gọi khi không
  gọi được tổng đài" + banner xanh "Gói Premium: nút SOS gọi tổng đài trực ElderCare") · mỗi dòng: tên, SĐT đầy đủ, quan hệ,
  nhãn "Trong app"/"Ngoài app", nút xóa · "Thêm liên hệ" (ẩn khi đủ 5) → chọn người thân trong app hoặc "Liên hệ khác" (Họ tên,
  SĐT, Quan hệ) · "Lưu" (enable khi có thay đổi).
- **Luồng UI:** `GET /elders/{id}/sos-contacts`; "Lưu" → `PUT /elders/{id}/sos-contacts` (cả danh sách theo thứ tự) → toast
  "Đã lưu. Điện thoại người cao tuổi sẽ cập nhật trong giây lát." (server gửi `SYNC`).
- **Ngoại lệ:** `SOS_CONTACT_INVALID` → dialog; còn 1 dòng → nút xóa disable (tooltip câu FR-06).

### SCR-F12 — Camera *(FR-10, FR-14, FR-15)*
- **Element:** danh sách camera (tên, trạng thái màu: ONLINE xanh / OFFLINE đỏ "Mất kết nối từ hh:mm" / PAUSED xám "Tạm dừng
  đến hh:mm" hoặc "Tạm dừng" / DISABLED xám "Bị vô hiệu hóa bởi quản trị viên") · nút "Xem" mỗi dòng → F14 (ẩn khi
  OFFLINE/DISABLED) · menu ⋮: Sửa (F13), Xóa · nút "Tạm dừng giám sát" · "Thêm camera" (ẩn khi đủ giới hạn FR-10).
- **Luồng UI:** `GET /elders/{id}/cameras`. "Tạm dừng" → bottom sheet: chọn camera / "Tất cả" + thời lượng (30 phút, 1, 2, 4 giờ,
  "Đến khi bật lại") → `POST /cameras/{id}/pause` (chọn "Tất cả" → gọi cho từng camera, báo lỗi riêng camera nào thất bại).
  Camera PAUSED có nút "Bật lại" → `POST /cameras/{id}/resume`. "Xóa" → hộp xác nhận → `DELETE /cameras/{id}`.
- **Trạng thái:** Empty: "Chưa có camera" + "Thêm camera" + dòng nhắc "Không đặt camera trong phòng tắm/nhà vệ sinh". Dòng phụ
  dưới tiêu đề: "Ngã còn được phát hiện qua điện thoại của người cao tuổi{, và vòng tay — Premium}".

### SCR-F13 — Thêm / sửa camera *(FR-10)*
- **Element:** Tên vị trí · chuyển "Nhập địa chỉ RTSP" / "Nhập IP" · Cổng (mặc định 554) · Tên đăng nhập · Mật khẩu (khi sửa:
  trống = giữ nguyên) · link "Cách lấy địa chỉ RTSP" · nút **"Kiểm tra kết nối"** · ảnh xem trước · ô tick "Camera không đặt
  trong phòng tắm/nhà vệ sinh" · "Lưu".
- **Điều kiện enable "Lưu":** kiểm tra thành công **sau lần sửa thông tin kết nối cuối** VÀ đã tick.
- **Luồng UI:** "Kiểm tra" → spinner ≤ 15 giây → `POST /cameras/test` → ảnh. "Lưu" → `POST /elders/{id}/cameras` hoặc
  `PATCH /cameras/{id}` → toast "Đã lưu camera" → F12.
- **Ngoại lệ:** `CAM_CONNECT_FAIL` → khối lỗi đỏ dưới nút kiểm tra. `CAM_LIMIT`, `CAM_DUPLICATE` → dialog. Tên trùng → dưới ô tên.

### SCR-F14 — Xem trực tiếp *(FR-16)*
- **Element:** trình phát toàn chiều ngang · tên camera · đồng hồ còn lại (5:00 đếm ngược) · "Đóng".
- **Luồng UI:** vào màn → `POST /cameras/{id}/live-sessions` → phát URL trả về. Hết giờ → dừng, "Đã hết 5 phút xem" + "Xem tiếp".
- **Ngoại lệ:** `LIVE_NOT_ALLOWED` → khối câu SRS + nút "Bật cho phép xem" → F28. Trình phát lỗi 10 giây → "Không phát được hình
  ảnh. Thử lại?".

### SCR-F15 — Báo động toàn màn hình *(FR-21, FR-55)*
- **Vào khi:** **chỉ** push `ALARM` (R-20): NCT **Free** (`escalated = "0"`) hoặc ca NCT **Premium** đã leo thang
  (`escalated = "1"`, `caseId`, kèm NOTI `CASE_ESCALATED` — ca quá CFG-18 chưa ai nhận) — full-screen intent, kể cả khóa máy /
  Không làm phiền nếu đã cấp quyền. Server gửi lại mỗi CFG-02 tới khi có người thân xác nhận **hoặc** (leo thang) NV nhận ca
  (R-11). Push Premium chưa leo thang **không** mở màn này — mở thẳng F16 (§2.6).
- **Element:**
  | # | Element | Hành vi |
  |---|---------|---------|
  | 1 | Nền đỏ, loại lớn: **"NGÃ"** (kèm nguồn: Camera {tên} / Điện thoại / Vòng tay) / **"SOS"** / **"CHỈ SỐ BẤT THƯỜNG"** (chỉ có ở leo thang Premium); nhãn "THỬ" nếu `test` | |
  | 2 | Tên NCT, thời điểm, "Lần báo thứ {round+1}" (round ≥ 1) | |
  | 3 | **Chế độ LEO THANG** (Premium): dải vàng trên cùng "Trung tâm chưa có nhân viên nhận ca sau {CFG-18} phút — đã báo quản trị viên. Hãy kiểm tra {tên} ngay." | chỉ khi `escalated = "1"` |
  | 4 | Vị trí: tên camera / "Mở bản đồ" (SOS có tọa độ) / địa chỉ nhà | |
  | 5 | Ảnh (ngã camera) / giá trị chỉ số (VITALS) | tải sau khi mở |
  | 6 | Nút lớn **"TÔI ĐANG XỬ LÝ"** (Free) / **"TÔI ĐÃ BIẾT"** (leo thang) | |
  | 7 | "Gọi {NCT}" · "Gọi 115" · "Xem trực tiếp" (có camera ONLINE, → F14) · Premium: "Thẻ y tế" (F24), "Gọi tổng đài" | |
- **Luồng UI:** chuông kêu tới khi chạm màn hoặc 60 giây (mỗi lượt). Mở màn → `GET /events/{id}` (điền 2, 4, 5). Bấm (6) →
  `POST /events/{id}/ack` → dừng chuông lặp cho mọi người thân → SCR-F16. Leo thang: "TÔI ĐÃ BIẾT" cũng gọi `POST /events/{id}/ack`
  (R-20) → dừng chuông, F16 hiện tiến trình ca (ca vẫn chờ nhân viên — bám FR-55); NV nhận ca trong lúc màn đang kêu → push
  `NOTI CASE_TAKEN` → dừng chuông, đóng màn, mở F16 (R-11). Chế độ THỬ: (6) chỉ đóng màn.
- **Ngoại lệ:** `EVENT_ALREADY_ACK` → dialog "{Tên} đã nhận xử lý lúc hh:mm" → F16. `EVENT_CLOSED` → dialog "Sự kiện đã kết
  thúc." → F16. `GET` thất bại → vẫn hiện (1)(2)(3) từ dữ liệu push + nút (6)(7); "Thẻ y tế" dùng bản đệm.

### SCR-F16 — Chi tiết sự kiện & tiến trình ca *(FR-22, FR-23, FR-56)*
- **Vào từ:** F15, F05/F09 thẻ đang mở, F17, chạm NOTI nhóm sự cố (`CASE_OPENED`, `CASE_TAKEN`, `CASE_UPDATE`, `CASE_CLOSED`,
  `EVENT_ACKED`, `EVENT_RESOLVED`, `ELDER_OK`, `LIVE_VIEW_BY_CENTER` — Premium chưa leo thang mở **thẳng** màn này, R-20). API:
  `GET /events/{id}`; nếu sự kiện có `caseId` (Premium, `HANDED_OVER`) hoặc push mang `caseId` → thêm `GET /cases/{id}` + realtime (§2.5).
- **Phần chung (mọi gói):** đầu trang (loại, nguồn — nhiều nguồn khi đã gộp, NCT, trạng thái, thời điểm) · ảnh/clip (ngã camera;
  `GET /files/{fileId}`; `FILE_EXPIRED` → khung xám "Ảnh/clip đã hết hạn lưu trữ") · chỉ số lúc sự kiện (VITALS) · vị trí + "Mở bản
  đồ" (SOS) · ghi chú "NCT bấm Tôi ổn lúc hh:mm:ss" (khi bấm muộn) · nút "Gọi {NCT}", "Xem trực tiếp" (sự kiện đang mở, có camera
  ONLINE).
- **Bố cục Free** (bám FR-22):
  | # | Element | Điều kiện |
  |---|---------|-----------|
  | 1 | Người xác nhận + thời điểm; dòng thời gian sự kiện (phát hiện → đếm ngược → báo động lượt n → xác nhận → đóng) | |
  | 2 | Nút "TÔI ĐANG XỬ LÝ" → `POST /events/{id}/ack` | `ALERTING` |
  | 3 | Nút **"Đóng sự kiện"** → bottom sheet: kết quả (radio theo FR-22) + Ghi chú (bắt buộc khi "Khác") → `POST /events/{id}/resolve` → toast "Đã đóng sự kiện" | `ALERTING` / `ACKNOWLEDGED` |
- **Bố cục Premium — tiến trình ca** (bám FR-56; người thân **chỉ xem**, không đóng ca):
  | # | Element | Hành vi |
  |---|---------|---------|
  | 1 | **Thanh bước** ngang: Đã tiếp nhận (`WAITING`) → Nhân viên xử lý (`IN_PROGRESS`) → Đã điều đội (`DISPATCHED`) → Đội đã tới (`ON_SITE`) → Đã đóng (`CLOSED`); bước hiện tại tô teal, kèm thời điểm | `case.status` |
  | 2 | Dải đỏ **"Leo thang"** khi `ESCALATED`: "Chưa có nhân viên nhận ca — đã báo quản trị viên" + nút "TÔI ĐÃ BIẾT" (nếu chưa ai xác nhận → `POST /events/{id}/ack`) | |
  | 3 | Thẻ nhân viên xử lý: tên, "Nhận ca lúc hh:mm"; nút "Gọi tổng đài" (CFG-19) | sau `IN_PROGRESS` |
  | 4 | Thẻ điều đội (mỗi lượt): loại đội, trạng thái `CALLED` "Đã gọi đội" / `EN_ROUTE` "Đang đến" / `ARRIVED` "Đã đến" / `DONE` / `CANCELLED`, thời điểm | `case.dispatches` |
  | 5 | **Dòng thời gian realtime** (mới nhất ở trên): mốc hệ thống + **ghi chú nhân viên có cờ hiển thị cho người thân** + dòng "Chuyên viên đã tư vấn" (không nội dung); mốc mới có hiệu ứng nổi 2 giây | Socket.IO `case.updated` (namespace `/family`) / fallback `GET /cases/{id}` 10 giây |
  | 6 | Kết quả khi đóng: `outcome` (nhãn tiếng Việt: Báo nhầm / Hỗ trợ từ xa / Hỗ trợ tại chỗ / Chuyển viện / Đã gọi 115 / Khác) + tóm tắt | `CLOSED` |
  | 7 | Gợi ý "Đặt lịch chăm sóc theo dõi" → F27 | `CLOSED` và chưa có lượt chăm sóc nguồn CENTER cho ca |
- **Ngoại lệ:** theo §2.2. Ca đóng trong lúc đang xem → toast "Trung tâm đã đóng ca" + hiện (6). Gói hết hạn trong khi ca mở →
  vẫn xem được tiến trình tới khi đóng (bám FR-32).

### SCR-F17 — Lịch sử sự kiện *(FR-23)*
- **Element:** bộ lọc loại (Ngã / Chỉ số / SOS — "Chỉ số" chỉ hiện khi NCT từng Premium) · trạng thái ("Đang mở" = `status=open`
  — R-21) · kết quả · khoảng ngày · danh
  sách (loại, nguồn, thời điểm, trạng thái/kết quả, người xác nhận hoặc "Trung tâm xử lý", thời gian phản hồi) → F16 · tải thêm khi
  cuộn (trang 20) · link "Xem thống kê" → F18.
- **API:** `GET /elders/{id}/events?type&status&outcome&from&to&page`. **Empty:** "Chưa có sự kiện nào trong khoảng thời gian này."

### SCR-F18 — Thống kê sự cố *(FR-24)* — cả hai gói
- **Element:**
  | # | Element | Hành vi | API |
  |---|---------|---------|-----|
  | 1 | Chọn khoảng **7 / 30 / 90 ngày** (mặc định 30) hoặc "Tùy chọn" (≤ 365 ngày) + chọn nhóm **Ngày / Tuần / Tháng** | Đổi → tải lại | `GET /elders/{id}/event-stats?from&to&groupBy=day\|week\|month` |
  | 2 | 4 thẻ số trong khoảng: Tổng sự cố · NCT tự hủy ("Tôi ổn") · Báo nhầm (%) · Thời gian phản hồi trung bình (Free: tới khi người thân xác nhận; Premium: tới khi nhân viên nhận ca) | Công thức theo FR-24 | như trên |
  | 3 | **Biểu đồ cột chồng theo loại** (Ngã / Chỉ số / SOS) theo từng tuần/tháng; chạm cột → tooltip số từng loại | Free: không có chuỗi "Chỉ số" | như trên |
  | 4 | **Biểu đồ tròn sự kiện ngã theo nguồn** (Camera / Điện thoại / Vòng tay) + chú thích số & % (`bySource`) | Free: không có "Vòng tay" (trừ dữ liệu cũ khi từng Premium) | như trên |
  | 5 | **Biểu đồ cột theo giờ trong ngày** (0–23 giờ) | | như trên |
  | 6 | Link "Xem danh sách" → F17 với cùng khoảng ngày | | — |
- **Trạng thái:** Empty: "Chưa có sự cố nào trong khoảng này — tốt lắm!" (biểu đồ trục rỗng, không ẩn). Biểu đồ dùng màu theo
  design.md (đỏ chỉ cho SOS).

### SCR-F19 — Gói dịch vụ *(FR-30, FR-32)*
- **Element:**
  | # | Element | Hành vi / điều kiện | API |
  |---|---------|---------------------|-----|
  | 1 | Thẻ gói hiện tại: Free / Premium, "Hiệu lực đến dd/MM/yyyy", "còn {n} ngày" (vàng khi ≤ 7), lần gia hạn gần nhất | Free từng Premium: "Premium đã hết hạn ngày … — dữ liệu được giữ" | `GET /elders/{id}/subscription` |
  | 2 | **Bảng so sánh Free ↔ Premium** (các dòng của ma trận gói SRS: nguồn phát hiện ngã, vòng tay & chỉ số, SOS gọi ai, cách báo người thân, trung tâm xử lý & điều đội, hồ sơ & thẻ y tế, báo cáo tuần, chăm sóc tại nhà {CFG-27} lượt/tháng) | ✔ / — | tĩnh + CFG-27 từ `GET /plans` |
  | 3 | Danh sách gói đang mở bán: 1 / 6 / 12 tháng — giá, giá quy đổi/tháng, nhãn "Tiết kiệm {x}%" | | `GET /plans` |
  | 4 | Nút chính **"Nâng cấp Premium"** (Free) / **"Gia hạn"** (Premium) → F20 | | — |
  | 5 | Link "Lịch sử giao dịch" → F21 | | — |
  | 6 | Dòng phụ "Thanh toán qua VNPay hoặc MoMo. Giá tính cho 1 người cao tuổi." | | — |
- **Ngoại lệ:** không có gói mở bán → khối "Hiện chưa mở bán gói Premium" và ẩn (4).

### SCR-F20 — Thanh toán *(FR-31, FR-73)*
- **Mục đích:** 1 màn 3 bước cho 2 mục đích: `SUBSCRIPTION` (từ F19) và `EXTRA_VISIT` (từ F27 — bỏ bước 1).
- **Bước 1 — Chọn thời hạn** (`SUBSCRIPTION`): radio 1 / 6 / 12 tháng (giá từ `GET /plans`) · dòng tính trước "Hiệu lực mới: đến
  dd/MM/yyyy" (đang Premium → cộng dồn từ `premiumUntil`; Free → từ hôm nay) · **lần đầu nâng cấp:** ô tick bắt buộc "Tôi đồng ý
  để nhân viên trung tâm ElderCare xem camera trực tiếp của {tên} **chỉ khi có ca sự cố đang mở**; mọi lượt xem được ghi nhật ký"
  (D-36) + ô tick "Tôi đã đọc điều khoản gói Premium".
- **Bước 2 — Chọn cổng:** 2 thẻ lớn **VNPay** / **MoMo** (logo, mô tả ngắn) · tóm tắt (NCT, gói/lượt, số tiền) · nút **"Thanh toán
  {số tiền}"** (enable khi đã chọn cổng và đủ tick).
- **Bước 3 — Kết quả.**
- **Luồng UI** (bám FR-31):
  | # | Thao tác / sự kiện | Phản hồi | API |
  |---|--------------------|----------|-----|
  | 1 | Bấm "Thanh toán" | Spinner, khóa nút | `POST /payments {elderId, purpose, planId \| visit, provider, consentCenterAccess?}` (`visit` = lượt nháp `{serviceId, scheduledDate, slot, note?}` từ F27, chưa có `visitId` — R-08; `consentCenterAccess` khi mua Premium lần đầu) → `{paymentId, orderCode, amount, payUrl, expiresAt}` |
  | 2 | — | Mở `payUrl` bằng **Custom Tabs** (trình duyệt hệ thống) hoặc **app MoMo**; F20 hiện "Đang thanh toán qua {cổng} · còn mm:ss" (đếm tới `expiresAt`, CFG-31) | — |
  | 3 | Cổng chuyển về deep link `eldercare://payment-result?paymentId=…&status=…&code=…` (VNPay qua `/payments/vnpay/return`; MoMo `redirectUrl`) | App mở lại F20 → Bước 3. **Không** dùng `status` trên deep link để kết luận | — |
  | 3' | Người dùng quay lại app mà không có deep link | Hộp "Bạn đã thanh toán xong chưa?" → "Đã thanh toán" (→ Bước 3) / "Hủy thanh toán" (→ Bước 2, đơn tự hết hạn) | — |
  | 4 | Bước 3 mở | Biểu tượng chờ + **"Đang chờ xác nhận từ {cổng}…"**; **polling mỗi 2 giây, tối đa 60 giây** (bám FR-31) | `GET /payments/{id}` |
  | 5a | `status = PAID` | ✔ `SUBSCRIPTION`: "Đã kích hoạt Premium cho {tên} đến dd/MM/yyyy" + khối "Bước tiếp theo: trung tâm sẽ gửi vòng tay; khi nhận vòng, ghép trên máy người cao tuổi (Cài đặt → Kết nối vòng tay)" + nút "Về trang người cao tuổi" (F09). `EXTRA_VISIT`: "Đã thanh toán lượt chăm sóc ngày {…}" → F26 chi tiết lượt `visitId` (R-08) | — |
  | 5b | `status = FAILED` | ✘ "Thanh toán không thành công" (lý do từ cổng nếu có) + "Thử lại" (→ Bước 2, tạo đơn mới) | — |
  | 5c | `status = EXPIRED` (`failureCode = PAYMENT_EXPIRED`) hoặc deep link `code=PAYMENT_EXPIRED` (R-09) | "Đơn thanh toán đã hết hạn. Vui lòng tạo đơn mới." + "Tạo đơn mới" (→ Bước 2, giữ lựa chọn). IPN thành công tới muộn → server vẫn ghi `PAID` (`lateIpn`) → NOTI `PAYMENT_SUCCESS`, F21 hiện "Thành công" | — |
  | 5d | Vẫn `PENDING` sau 60 giây | Khối vàng "Chưa nhận được xác nhận từ cổng thanh toán. Hệ thống sẽ tự cập nhật và gửi thông báo cho bạn." + "Kiểm tra lại" + "Về trang chủ" | — |
  | 6 | Nhận push `PAYMENT_SUCCESS` / `PAYMENT_FAILED` khi đang ở Bước 3 | Polling ngay 1 lần | `GET /payments/{id}` |
- **Ngoại lệ:** 1a. `VALIDATION_ERROR` (gói ngừng bán) → dialog, về F19. 1b. `PREMIUM_REQUIRED` (mua lượt thêm khi gói vừa hết hạn)
  → §2.2. 1c. `VISIT_LEAD_TIME` (lượt nháp không còn đủ thời gian báo trước) → dialog, về F27. 2a. Không mở được trang cổng →
  "Không mở được trang thanh toán" + "Thử lại" (mở lại cùng `payUrl` nếu chưa hết hạn). 2b. Máy không có app MoMo → mở trang
  MoMo bằng Custom Tabs.
- **Ghi chú:** Premium **chỉ được mở khóa khi server nhận IPN hợp lệ** (D-25) — Bước 3 luôn đọc trạng thái từ server.

### SCR-F21 — Lịch sử giao dịch *(FR-33)*
- **Element:** danh sách giao dịch của NCT (mới nhất trên cùng): thời điểm, mục đích ("Gói Premium {n} tháng" / "Lượt chăm sóc
  thêm {ngày}"), số tiền, cổng (VNPay/MoMo), trạng thái (`PENDING` "Đang chờ" / `PAID` "Thành công" / `FAILED` "Thất bại" /
  `EXPIRED` "Hết hạn"), chip "Đã hoàn tiền" khi `refundStatus = REFUNDED_MANUAL`, người thanh toán · chạm → bottom sheet chi tiết
  (mã giao dịch hệ thống, mã giao dịch cổng, thời điểm xác nhận). Đơn `PENDING` còn hạn → nút "Kiểm tra trạng thái" (→ F20 Bước 3).
- **API:** `GET /elders/{id}/payments`, `GET /payments/{id}`. **Empty:** "Chưa có giao dịch nào."

### SCR-F22 — Chỉ số & vòng tay *(FR-40, FR-41, FR-43)* — Premium
- **Element:**
  | # | Element | Hành vi | API |
  |---|---------|---------|-----|
  | 1 | **Khối trực tiếp:** nhịp tim (bpm) & SpO2 (%) số lớn, "Đo lúc hh:mm:ss", tô cam khi ngoài ngưỡng | Làm mới **mỗi 5 giây** khi màn mở | `GET /elders/{id}/vitals/live` |
  | 2 | Trạng thái vòng: `CONNECTED` "Đang đo" / `NOT_WORN` "Chưa đeo từ hh:mm" / `LOW_BATTERY` "Pin yếu {x}%" / `DISCONNECTED` "Mất kết nối từ hh:mm"; pin | | như trên |
  | 3 | **Biểu đồ:** chọn chỉ số Nhịp tim / SpO2 · tab 24 giờ (theo phút) / 7 ngày / 30 ngày (theo giờ: TB, min, max) · vạch ngưỡng chung (CFG-12/13, chỉ hiển thị — không chỉnh ở app) · điểm sự kiện VITALS đánh dấu đỏ (chạm → F16) | Đổi tab → tải lại | `GET /elders/{id}/vitals?metric=HR|SPO2&from&to&res=minute|hour` |
  | 4 | **Khối vòng tay:** mã thiết bị, trạng thái cấp phát (`ASSIGNED` "Đã cấp — chưa ghép" + hướng dẫn "Trên máy người cao tuổi: giữ bánh răng 3 giây → nhập PIN → Kết nối vòng tay"; `PAIRED` "Đã ghép lúc…"), lần nhận dữ liệu cuối, thời gian đeo hôm nay | Chưa được cấp vòng → "Trung tâm đang chuẩn bị vòng tay cho {tên}" | `GET /elders/{id}/band` |
- **Không có** nút gỡ / đổi vòng (Admin thu hồi — FR-40). **Empty:** chưa có dữ liệu trong khoảng → biểu đồ trống "Không có dữ liệu".

### SCR-F23 — Hồ sơ sức khỏe *(FR-60)* — Premium
- **Element:** nhóm **Cá nhân** (từ `GET /elders/{id}`): họ tên, ngày sinh, giới tính, SĐT, địa chỉ · nhóm **Y tế** (từ
  `GET /elders/{id}/health-profile`): nhóm máu, bệnh nền (chip, gõ tự do hoặc chọn nhanh từ `options.chronicDiseases`), tiền sử,
  dị ứng (chip đỏ + công tắc "Không có dị ứng đã biết"), thuốc đang dùng (`medicationsNote` — chữ tự do ≤ 500, chỉ để tham khảo
  khi cấp cứu — R-24), số thẻ BHYT, khả năng vận động (`mobility`), ghi chú khẩn cấp (`emergencyNote`) · nhãn "Hồ sơ chưa đủ mục bắt buộc" khi `isComplete=false` · dòng "Cập nhật lần cuối bởi {tên} ({Người thân /
  Chuyên viên y tế}) lúc …" · nút "Sửa" mỗi nhóm.
- **Luồng UI:** sửa Cá nhân → `PATCH /elders/{id}`; sửa Y tế → `PUT /elders/{id}/health-profile {…, version}` → toast "Đã lưu
  hồ sơ". Validate theo bảng FR-60. Hồ sơ do người thân và chuyên viên phụ trách **cùng quản lý** — khi lưu trùng thời điểm,
  server trả `VALIDATION_ERROR` "Hồ sơ vừa được người khác cập nhật" (sai `version`) → dialog + tải lại (bám FR-60).

### SCR-F24 — Thẻ y tế khẩn cấp *(FR-61)* — Premium
- **Element:** nội dung FR-61 (dị ứng in đỏ đầu thẻ, nhóm máu, bệnh nền, thuốc đang dùng, khả năng vận động, ghi chú khẩn
  cấp, BHYT, địa chỉ, liên hệ khẩn cấp, số tổng đài ElderCare, NV phụ trách, nhịp tim + SpO2 gần nhất) · nút **"Hiển thị cho nhân viên cấp cứu"** → chế độ toàn màn chữ lớn, nền trắng, xoay ngang được.
- **Luồng UI:** `GET /elders/{id}/card`; thành công → ghi bản đệm mã hóa. Lỗi mạng → hiện bản đệm + "Cập nhật lúc {…}". Không có
  bản đệm → §2.1 lỗi. `PREMIUM_REQUIRED` → §2.4.

### SCR-F25 — Báo cáo sức khỏe tuần *(FR-62)* — Premium
- **Danh sách:** các tuần đã **phát hành** (`PUBLISHED`), mới nhất trên: "Tuần dd/MM – dd/MM", chuyên viên, chấm "Mới" nếu chưa
  mở · tuần hiện tại chưa phát hành → thẻ xám "Báo cáo tuần này đang chờ chuyên viên nhận xét" (CV không nhận xét trong 72 giờ →
  hệ thống tự phát hành — R-16). Có báo cáo mới → NOTI `WEEKLY_REPORT`. API: `GET /elders/{id}/weekly-reports`.
- **Chi tiết** (`GET /weekly-reports/{id}`):
  | # | Khối | Nội dung |
  |---|------|----------|
  | 1 | Thẻ số | Nhịp tim TB / thấp nhất / cao nhất · SpO2 TB / thấp nhất · Thời gian đeo (giờ/ngày, % tuần) · Vận động (phút/ngày) · Số sự cố · Số lần vượt ngưỡng — mỗi thẻ có mũi tên so với tuần trước |
  | 2 | Biểu đồ | Đường nhịp tim & SpO2 theo ngày (TB + dải min–max); cột thời gian đeo theo ngày |
  | 3 | Sự cố trong tuần | Danh sách rút gọn → F16 |
  | 4 | **Nhận xét của chuyên viên** | Tên chuyên viên, thời điểm phát hành, nhận xét, danh sách khuyến nghị. Báo cáo tự phát hành (R-16) → dòng "Chưa có nhận xét của chuyên viên" |
  | 5 | Nút "Đặt lịch chăm sóc tại nhà" → F27 | Hiện khi khuyến nghị có gợi ý chăm sóc |
- **Empty:** "Chưa có báo cáo nào. Báo cáo đầu tiên có sau tuần đầu đeo vòng tay."

### SCR-F26 — Lịch chăm sóc tại nhà *(FR-72, FR-73)* — Premium
- **Element:**
  | # | Element | Hành vi / điều kiện | API |
  |---|---------|---------------------|-----|
  | 1 | **Thẻ lượt còn lại:** "Tháng {MM}: còn **{x}/{CFG-27}** lượt miễn phí" + dòng phụ "Vượt hạn mức: {giá}/lượt" | x = 0 → thẻ vàng | `GET /elders/{id}/home-visit-quota` |
  | 2 | Tab Sắp tới / Đã qua | | `GET /elders/{id}/home-visits` |
  | 3 | Mỗi lượt: ngày, buổi, dịch vụ, trạng thái (`REQUESTED` "Chờ xếp lịch" / `SCHEDULED` "Đã xếp — {giờ}" / `IN_PROGRESS` "Đang thực hiện" / `COMPLETED` / `CANCELLED`), chip "Trả phí" (`paid`), chip "Trung tâm tạo" (`origin = CENTER`) | → bottom sheet chi tiết | |
  | 4 | Nút **"Đặt lịch chăm sóc"** → F27 | | — |
- **Chi tiết lượt (bottom sheet):** mọi trường lượt + người đi (tên, SĐT → gọi) khi `SCHEDULED` trở đi + kết quả / ghi chú khi
  `COMPLETED` + lý do khi `CANCELLED` · nút **"Hủy lịch"** (chỉ `REQUESTED`/`SCHEDULED`, `origin = FAMILY`):
  - Hộp xác nhận theo trường hợp: lượt miễn phí, trước giờ hẹn ≥ CFG-29 → "Lượt miễn phí sẽ được hoàn lại." · lượt trả phí →
    "Quản trị viên sẽ liên hệ hoàn tiền ngoài hệ thống (thường trong vài ngày làm việc)." (D-38).
  - → `POST /home-visits/{id}/cancel {reason}` → toast "Đã hủy lịch" → tải lại (1)(2).
- **Ngoại lệ:** `VISIT_CANCEL_TOO_LATE` (còn < CFG-29 giờ — R-04) → hộp "Hủy lúc này sẽ không được hoàn lượt/tiền. Vẫn hủy?"
  (nút đỏ "Vẫn hủy", nút phụ "Giữ lịch") → "Vẫn hủy" gửi lại `{reason, acceptForfeit: true}` → `CANCELLED` (lượt hiện chip
  "Đã tính lượt" khi `quotaForfeited`). Push `VISIT_SCHEDULED` / `VISIT_COMPLETED` / `VISIT_CANCELLED` khi đang mở → tải lại.
- **Empty:** "Chưa có lịch chăm sóc nào" + nút (4).

### SCR-F27 — Đặt lịch chăm sóc *(FR-70, FR-73)* — Premium
- **Element:**
  | # | Element | Hành vi | API / validate |
  |---|---------|---------|----------------|
  | 1 | Dịch vụ (thẻ chọn 1: tên, mô tả, thời lượng) | | `GET /home-visit-services` |
  | 2 | Ngày (bộ chọn ngày; ngày sớm nhất = bây giờ + CFG-28, xa nhất hôm nay + 60 ngày — R-05; ngày ngoài khoảng mờ). Đặt **từng lượt**, không lặp | | FR-70 Validate |
  | 3 | Buổi (Sáng / Chiều) | | FR-70 |
  | 4 | Địa chỉ (điền sẵn địa chỉ NCT, sửa được cho lượt này) | | FR-70 |
  | 5 | Ghi chú cho người đi chăm sóc (≤ 500) | | |
  | 6 | Dòng hạn mức: "Lượt này **miễn phí** (còn {x-1} lượt sau khi đặt)" hoặc "Đã hết lượt miễn phí tháng {MM} — lượt này **{giá}**" | | `GET /elders/{id}/home-visit-quota` (tháng của ngày chọn) |
  | 7 | Nút **"Đặt lịch"** (còn lượt) / **"Tiếp tục thanh toán {giá}"** (hết lượt) | Enable khi (1)(2)(3)(4) hợp lệ | `POST /elders/{id}/home-visits` |
- **Luồng UI:** (7) còn lượt → `201` → màn thành công "Đã gửi yêu cầu chăm sóc ngày {…}, buổi {…}. Trung tâm sẽ xếp người đi và
  báo cho bạn." → F26. (7) hết lượt (server trả `VISIT_QUOTA_EXCEEDED` kèm giá) → **SCR-F20** mục đích `EXTRA_VISIT` (bỏ Bước 1)
  mang **lượt nháp** `visit {serviceId, scheduledDate, slot, note}` — chưa có lượt, chưa có `visitId` (R-08) → `PAID` → server
  tạo lượt `REQUESTED` (`paid = true`), `GET /payments/{id}` trả `visitId` → F26 chi tiết lượt đó.
- **Ngoại lệ:** `VISIT_LEAD_TIME` → lỗi dưới ô ngày (câu SRS kèm CFG-28 / giới hạn 60 ngày). `VISIT_SESSION_DUPLICATE` → lỗi
  dưới ô buổi "{NCT} đã có lịch chăm sóc buổi này". `VISIT_QUOTA_EXCEEDED` (hạn mức vừa hết do người thân
  khác đặt) → dialog "Đã hết lượt miễn phí tháng này. Lượt thêm: {details.price}" + nút "Thanh toán {giá}" (→ như nhánh hết lượt)
  / "Để sau". `PREMIUM_REQUIRED` → §2.2.

### SCR-F28 — Cài đặt NCT *(FR-04, FR-07, FR-08, FR-09, FR-16, FR-89)*
- **Element:**
  | # | Element | Hành vi / API |
  |---|---------|---------------|
  | 1 | Điện thoại người cao tuổi: model, hoạt động lần cuối, danh sách quyền ✔/✘ | `GET /elders/{id}` (`device`) |
  | 2 | "Gắn lại điện thoại" | → F07 |
  | 3 | "Gỡ điện thoại người cao tuổi" (chữ đỏ) | Hộp "Điện thoại sẽ trở về màn hình chờ gắn, giám sát trên máy dừng." → `DELETE /elders/{id}/device` |
  | 4 | "Thử trên máy người cao tuổi" | `POST /elders/{id}/test-alarm` → toast "Đã gửi thử" |
  | 5 | "Đổi PIN Cài đặt" | Hộp PIN 2 lần → `PUT /elders/{id}/settings-pin` |
  | 6 | Công tắc "Cho phép người thân xem trực tiếp camera" | `PATCH /elders/{id}/live-view` |
  | 7 | Dòng chỉ đọc *(Premium)*: "Nhân viên trung tâm được xem camera **chỉ khi có ca sự cố đang mở** (bạn đã đồng ý khi đăng ký Premium)" | — |
  | 8 | "Người thân" → F10 · "Liên hệ SOS" → F11 · "Gói dịch vụ" → F19 | — |
  | 9 | "Ai đã xem dữ liệu" → danh sách (thời điểm, người, vai trò: Người thân / Nhân viên / Chuyên viên / Quản trị viên, loại dữ liệu: hồ sơ, chỉ số, camera trực tiếp, ảnh/clip) | `GET /elders/{id}/access-logs` |
  | 10 | **"Xóa hồ sơ người cao tuổi"** (chữ đỏ) | Hộp: mật khẩu + gõ tên NCT (+ dòng "Gói Premium còn hạn sẽ không được hoàn tiền" nếu Premium) → `DELETE /elders/{id}` → F05. `ELDER_HAS_OPEN_CASE` → dialog "Đang có ca sự cố chưa đóng, chưa xóa được hồ sơ" (R-18) |

### SCR-F29 — Tài khoản *(FR-02, FR-03, FR-07)*
- **Element:** họ tên (sửa → `PATCH /me`), SĐT (`GET /me`) · "Đổi mật khẩu" → F03 · "Kiểm tra sẵn sàng" → F04 · **"Đăng xuất"** ·
  "Xóa tài khoản" (chữ đỏ) → hộp mật khẩu → `DELETE /me` → như Đăng xuất.
- **Trên máy NCT** (máy có `deviceKey`, R-23): phiên người thân **tự đăng xuất** sau 10 phút không thao tác hoặc khi đóng app
  (về E04); máy này **không** đăng ký nhận báo động người thân (không gửi push token người thân).
- **Luồng UI — Đăng xuất:** hộp "Đăng xuất khỏi chế độ người thân?" (trên máy NCT thêm dòng "Điện thoại vẫn tiếp tục bảo vệ
  {tên NCT}") → `POST /auth/logout` → xóa token → **về E04** (máy có `deviceKey`) hoặc **E01** (§3.0).
- **Ngoại lệ:** `LAST_RELATIVE` → dialog liệt kê NCT phải xóa hồ sơ trước (`details.elders`), mỗi NCT có link tới F28 (mục 10).

---

## 6. Đặc tả màn hình — Web CMS

> Quy ước riêng: bố cục Ant Design — menu trái theo vai trò (§3.3), đầu trang: tên + chip vai trò, **công tắc "Đang trực"**
> (chỉ `STAFF`), chấm realtime (§2.5), "Đổi mật khẩu", "Đăng xuất". Mọi bảng có ô tìm, bộ lọc, phân trang 20 dòng, sắp xếp cột.
> **Quyền dữ liệu (§8 hợp đồng / SRS):** NV/CV chỉ thấy giá trị chỉ số, hồ sơ sức khỏe, ảnh/clip, camera của NCT **Premium** mà
> mình **phụ trách** hoặc đang **xử lý / được nhờ tư vấn trong ca đang mở** (API `CMS-H`); ngoài phạm vi đó ô giá trị hiện "—"
> kèm tooltip "Không thuộc phạm vi phụ trách". **Admin chỉ thấy metadata** (không giá trị chỉ số, không hồ sơ, không ảnh/clip) —
> API cũng không trả. NCT Free: CMS chỉ có metadata. Không thao tác 30 phút → hộp "Phiên đã hết hạn" → C01. Màn ≥ 1280 px.

### SCR-C01 — Đăng nhập CMS *(FR-80, FR-03)*
- **Element:** Email · Mật khẩu · Mã xác thực 6 số (TOTP — bắt buộc cả 3 vai trò, R-06) · nút "Đăng nhập".
- **Luồng UI:** `POST /admin/auth/login {email, password, totp}` → `GET /admin/me` (role, `onDuty`) → trang mặc định theo vai trò (§3.3). Tài khoản mới /
  vừa được đặt lại (mật khẩu tạm) → hộp đổi mật khẩu bắt buộc → `POST /admin/auth/change-password`. `STAFF` vào lần đầu trong
  ngày → toast "Bạn đang **không trực**. Bật 'Đang trực' để nhận ca sự cố."
- **Ngoại lệ:** `AUTH_INVALID`, `AUTH_TOTP_INVALID` → thông báo dưới form (không chỉ rõ ô nào sai). `AUTH_TEMP_LOCKED`,
  `AUTH_LOCKED` → khối cảnh báo.
- **Công tắc "Đang trực"** (đầu trang, STAFF): bật/tắt → `PUT /admin/me/duty {onDuty}`; tắt khi còn ca mình đang xử lý
  (`IN_PROGRESS`/`DISPATCHED`/`ON_SITE`) → `STAFF_HAS_OPEN_CASES` → dialog "Bạn còn {n} ca đang xử lý. Hãy đóng ca trước khi
  kết thúc trực." — công tắc giữ "Đang trực" (không chuyển ca — R-17; bám FR-50).

### SCR-C02 — Bảng theo dõi realtime *(FR-50, FR-41, FR-43)* — STAFF
- **Element:**
  | # | Element | Hành vi / điều kiện | Nguồn / API |
  |---|---------|---------------------|-------------|
  | 1 | Dải đầu: số NCT Premium đang theo dõi · số ca đang chờ (đỏ nếu có `ESCALATED`) · số NCT có cảnh báo vòng tay · trạng thái trực của mình | Bấm "ca đang chờ" → C03 | `GET /admin/monitor/elders` + socket |
  | 2 | Bộ lọc nhanh: **Của tôi** (mặc định, `mine=true` — R-19) / Tất cả · Có cảnh báo (`alert`) · Khu vực | | query |
  | 3 | **Lưới thẻ NCT** (hoặc chuyển dạng bảng): tên, tuổi, khu vực, chip "Của tôi"; nhịp tim & SpO2 (số lớn, nhấp nháy khi `vitals.tick`, tô cam/đỏ khi ngoài ngưỡng); trạng thái vòng (`CONNECTED`/`NOT_WORN`/`LOW_BATTERY`/`DISCONNECTED` + thời điểm); máy NCT (online/lần cuối); camera (ONLINE/tổng); **badge ca mở** (trạng thái + đồng hồ chạy) | Sắp xếp: có ca mở → có cảnh báo → còn lại. NCT ngoài phạm vi quyền: ô chỉ số "—" | socket `vitals.tick`, `band.status`, `elder.status`, `case.*` |
  | 4 | Chạm thẻ → C05 · chạm badge ca → C04 | | — |
- **Luồng UI:** vào màn → `GET /admin/monitor/elders?mine=true` → `elders.subscribe {elderIds}` → cập nhật tại chỗ theo socket (§2.5); `case.created` → thẻ NCT đó đỏ + âm
  báo + toast "Ca mới: {NCT} — {loại}" kèm nút "Nhận ca" (gọi như C03). Không trực → banner vàng "Bạn đang không trực — sẽ không
  nhận âm báo ca mới".
- **Empty:** "Bạn chưa được phân công NCT nào" (bộ lọc Của tôi) / "Chưa có NCT Premium nào" (Tất cả).

### SCR-C03 — Hàng chờ ca sự cố *(FR-51, FR-55, FR-23)* — STAFF (Admin xem; CV chế độ tư vấn)
- **Element:**
  | # | Element | Hành vi / điều kiện |
  |---|---------|---------------------|
  | 1 | Tab **Đang chờ** (`WAITING`, `ESCALATED`) · **Đang xử lý** (`IN_PROGRESS`, `DISPATCHED`, `ON_SITE`) · **Đã đóng** (lọc ngày, outcome) · công tắc "Chỉ ca của tôi" (`mine`) | `GET /admin/cases?status&mine` |
  | 2 | Bảng: mã ca, NCT (+ chip **"Của tôi"** nếu mình phụ trách NCT), loại + nguồn, khu vực, tạo lúc, **đồng hồ chờ / đồng hồ mở** (chạy mỗi giây), trạng thái, nhân viên xử lý | Ca `ESCALATED` → chip đỏ **"Leo thang"**, luôn ở đầu tab Đang chờ |
  | 3 | **Tô đỏ dòng** khi ca mở quá **CFG-25** phút chưa đóng (cả 2 tab đang mở); tooltip "Ca mở quá {CFG-25} phút" | tính trên client từ `createdAt`, CFG-25 lấy từ `GET /admin/me` |
  | 4 | Nút **"Nhận ca"** (tab Đang chờ) | Chỉ `STAFF`; disable + tooltip khi không trực |
  | 5 | Nút "Mở" (tab Đang xử lý / Đã đóng) → C04 | Ca của người khác: C04 chỉ xem |
- **Luồng UI:**
  | # | Thao tác / sự kiện | Phản hồi | API |
  |---|--------------------|----------|-----|
  | 1 | Socket `case.created` | Thêm dòng trên cùng (hiệu ứng nổi), âm báo + thông báo trình duyệt (NV đang trực) | — |
  | 2 | Socket `case.updated` | Cập nhật dòng; ca được người khác nhận → dòng chuyển sang tab Đang xử lý, nút "Nhận ca" biến mất | — |
  | 3 | Bấm "Nhận ca" | Spinner trên nút | `POST /admin/cases/{id}/take` |
  | 4 | Thành công | Toast "Bạn đã nhận ca {mã}" | → **C04** |
- **Ngoại lệ:** 3a. **`CASE_TAKEN` (409)** → toast cam "Ca đã được {details.handlerName} nhận lúc {details.takenAt}" + cập nhật dòng (người nhận trước
  thắng). 3b. **`NOT_ON_DUTY` (409)** → modal "Bạn chưa bật Đang trực" + nút "Bật đang trực và nhận ca" (`PUT /admin/me/duty` rồi
  gọi lại take). 3c. `CASE_CLOSED` → toast, xóa dòng khỏi tab đang mở.
- **Phân quyền hiển thị:** `ADMIN` — chỉ xem (ẩn cột hành động "Nhận ca"), dòng `ESCALATED` có âm báo + banner đỏ đầu trang
  "{n} ca leo thang chưa có nhân viên nhận" (bám FR-55); "Mở" → C04 metadata. `SPECIALIST` — menu "Ca nhờ tư vấn": cùng màn,
  `mine=true` trả ca mình được nhờ tư vấn, không có tab Đang chờ, "Mở" → C04 chế độ tư vấn.
- **Empty:** "Không có ca nào đang chờ." (tab Đang chờ).

### SCR-C04 — Xử lý ca sự cố *(FR-52, FR-53, FR-54, FR-16, FR-61, FR-72)*
- **Tiền điều kiện:** `GET /admin/cases/{id}`. Bố cục 3 cột; đầu trang: mã ca, NCT, loại + nguồn, trạng thái (bước như F16),
  **đồng hồ mở ca** (đỏ khi > CFG-25), nhân viên xử lý, chip "Leo thang" nếu từng `ESCALATED`. Cập nhật realtime `case.updated`.
- **Cột trái — NCT & liên lạc:**
  | # | Element | Hành vi | API |
  |---|---------|---------|-----|
  | 1 | Tên, tuổi, địa chỉ + "Mở bản đồ", vị trí SOS (nếu có) | | `GET /admin/cases/{id}` (`elder`, `events[].sos`) |
  | 2 | **"Gọi NCT"**: SĐT NCT đầy đủ, chữ to, link `tel:` | Gọi xong → hộp ghi cuộc gọi (Nghe máy / Không nghe máy) → ghi chú `kind CALL` | `POST /admin/cases/{id}/notes {kind: CALL, text, callResult}` |
  | 3 | Người thân: tên, SĐT đầy đủ (gọi) | | `GET /admin/cases/{id}` (`familyContacts`) |
  | 4 | **Thẻ y tế khẩn cấp** (dị ứng đỏ đầu thẻ) + link "Hồ sơ sức khỏe đầy đủ" → C05 (tab mới) | CMS-H | `GET /admin/elders/{id}/overview` (`card`) |
- **Cột giữa — Sự cố:**
  | # | Element | Hành vi | API |
  |---|---------|---------|-----|
  | 5 | Thông tin sự kiện: nguồn (đã gộp), thời điểm phát hiện, hết đếm ngược, ảnh/clip ngã camera | Ảnh/clip có FLAG xem — ghi nhật ký | `GET /files/{fileId}` |
  | 6 | Chỉ số quanh sự cố: biểu đồ nhịp tim & SpO2 ±30 phút + giá trị hiện tại realtime (`vitals.tick`) | | `GET /admin/elders/{id}/vitals` |
  | 7 | **"Xem camera trực tiếp"** (chọn camera) | **Chỉ hiện khi ca chưa `CLOSED`** và NCT có camera ONLINE; trình phát trong modal + dòng "Lượt xem được ghi nhật ký; người cao tuổi thấy thông báo 'Đang có người xem camera'" | `POST /admin/cases/{id}/live-sessions` |
- **Cột phải — Tiến trình & hành động** (chỉ `STAFF` đang xử lý ca này):
  | # | Element | Hành vi | API |
  |---|---------|---------|-----|
  | 8 | **Dòng thời gian ca** (mốc hệ thống, ghi chú, tư vấn CV, điều đội); ghi chú có cờ "Người thân thấy" hiển thị biểu tượng 👁 | realtime | `GET /admin/cases/{id}` |
  | 9 | **Ô ghi chú** (1–1000) + ô tick **"Chỉ nội bộ"** (mặc định tắt = người thân thấy) + mẫu nhanh ("Đã gọi NCT — không nghe máy", "Đã gọi NCT — NCT trả lời ổn", "Đã gọi người thân {tên}", "Đã gọi 115") → "Thêm" | Ghi chú không nội bộ hiện cho người thân ở F16 #5 | `POST /admin/cases/{id}/notes {kind: NOTE, text, visibleToFamily}` |
  | 10 | **"Nhờ chuyên viên"** → modal: chuyên viên (mặc định CV phụ trách NCT; đổi được sang CV khác) + câu hỏi | CV nhận thông báo CMS; mốc "Đã nhờ {CV}" | `POST /admin/cases/{id}/consult` |
  | 11 | **"Điều đội hiện trường"** → modal: danh sách đội loại `RESPONSE` (lọc theo khu vực NCT đứng đầu; tên, SĐT gọi, khu vực) → NV **gọi điện cho đội** → chọn đội + ghi chú → "Xác nhận đã điều" | Ca → `DISPATCHED`; mốc "Đã điều đội {tên}"; người thân thấy "Người hỗ trợ đang đến" | `POST /admin/cases/{id}/dispatches` |
  | 12 | Thẻ mỗi lượt điều đội: nút đổi trạng thái `CALLED` → **"Đang đến"** (`EN_ROUTE`) → **"Đã đến"** (`ARRIVED`, ca → `ON_SITE`) → **"Xong"** (`DONE`) · "Hủy điều" (`CANCELLED`, bắt buộc lý do) | NV tự cập nhật sau khi gọi đội | `PATCH /admin/dispatches/{id}` |
  | 13 | **"Tạo lượt chăm sóc tại nhà"** → modal (dịch vụ, ngày, buổi, ghi chú) — không trừ lượt | `origin = CENTER`, `centerReason INCIDENT`, `caseId` | `POST /admin/elders/{id}/home-visits` |
  | 14 | **"Đóng ca"** (đỏ) → modal: **kết quả** (radio 6 giá trị: Báo nhầm `FALSE_ALARM` · Hỗ trợ từ xa `SUPPORTED_REMOTE` · Hỗ trợ tại chỗ `SUPPORTED_ON_SITE` · Chuyển viện `HOSPITAL_TRANSFER` · Đã gọi 115 `CALLED_115` · Khác `OTHER`) + **lý do chi tiết** (select tùy chọn, mục `CASE_OUTCOME` thuộc kết quả đã chọn — R-14) + **tóm tắt** `closeNote` (10–1000; chuyển viện → ghi nơi chuyển đến) + ô tick "Tạo lượt chăm sóc theo dõi" (mở form dịch vụ, ngày, buổi → `createHomeVisit`) | Còn lượt điều đội chưa `DONE`/`CANCELLED` → cảnh báo trong modal (bám FR-52) | `POST /admin/cases/{id}/close {outcome, outcomeDetailId?, closeNote, createHomeVisit?}` |
- **Ngoại lệ:** `CASE_CLOSED` → toast "Ca đã đóng", khóa toàn bộ hành động. `CASE_TAKEN` / `FORBIDDEN` (mở ca của người khác) → cột
  phải chỉ đọc + dòng "Ca do {tên} xử lý". `LIVE_VIEW_NO_OPEN_CASE` → §2.2. Mất socket → §2.5.
- **Chế độ tư vấn (`SPECIALIST`, ca mình được nhờ):** thấy cột trái, giữa (gồm chỉ số, ảnh/clip — CMS-H; **không** có #7), cột phải
  chỉ có dòng thời gian + ô **"Tư vấn"** (nội dung chuyên môn 1–2000, gửi → `POST /admin/cases/{id}/advice`; mốc "Tư vấn của {CV}"; người
  thân chỉ thấy dòng "Chuyên viên đã tư vấn", không nội dung — NV quyết định chuyển lời) + #13. CV **không** xem camera trực
  tiếp (R-15). Không có Nhận ca / Điều đội / Đóng ca.
- **Chế độ chỉ xem (`ADMIN`):** đầu trang + bước trạng thái + mốc thời gian + tên NV, đội đã điều + outcome; **không** có thông tin
  sức khỏe, chỉ số, ảnh/clip, camera, nội dung ghi chú (chỉ "NV đã thêm ghi chú lúc…").

### SCR-C05 — Hồ sơ NCT Premium *(FR-60, FR-41, FR-23, FR-62, FR-72)* — STAFF, SPECIALIST
- **Vào từ:** C02 (NV), C04 #4, tab "NCT phụ trách" của CV ở C06 (danh sách từ `GET /admin/monitor/elders?mine=true` — R-19).
- **Element:** đầu trang (tên, tuổi, gói & hạn, NV/CV phụ trách, nút "Gọi NCT") · tab:
  | Tab | Nội dung | API | Quyền |
  |-----|----------|-----|-------|
  | Tổng quan | Máy NCT (online, quyền), vòng tay (mã, trạng thái, pin), camera, người thân (SĐT đủ), ca đang mở → C04 | `GET /admin/elders/{id}/overview` | NV, CV |
  | Hồ sơ sức khỏe | Như F23; dòng "Cập nhật lần cuối bởi…"; nút "Sửa" nhóm Y tế **chỉ CV** | `GET|PUT /admin/elders/{id}/health-profile` | xem: NV, CV; sửa: CV |
  | Chỉ số | Như F22 #1–#3 (biểu đồ 24h/7/30 ngày) | `GET /admin/elders/{id}/vitals` | NV, CV |
  | Sự cố | 10 sự kiện gần nhất (loại, nguồn, outcome) + ca đang mở → C04 chỉ xem | `GET /admin/elders/{id}/overview` (`recentEvents`, `openCase`) | NV, CV |
  | Báo cáo tuần | 4 báo cáo gần nhất (trạng thái) → C06 chi tiết (CV) / chỉ xem (NV) | như trên (`reports`) | NV, CV |
  | Chăm sóc tại nhà | Lượt sắp tới & đã qua + nút **"Tạo lượt chăm sóc"** (modal như C04 #13) | `GET /admin/home-visits?elderId`, `POST /admin/elders/{id}/home-visits` | NV, CV |
- **Ngoại lệ:** `FORBIDDEN` (không phụ trách và không có ca mở) → khối "Bạn không phụ trách người cao tuổi này" + "Quay lại".
  `PREMIUM_REQUIRED` (NCT đã về Free) → khối "NCT không còn dùng gói Premium — chỉ xem được metadata ở mục Người dùng & NCT".
  `VALIDATION_ERROR` khi lưu hồ sơ trùng phiên bản → như F23.

### SCR-C06 — Báo cáo tuần chờ nhận xét *(FR-62, FR-63)* — SPECIALIST
- **Danh sách:** tab **Chờ nhận xét** (`DRAFT`, mặc định `mine=true`) · **Đã phát hành** · **NCT phụ trách** (R-19 —
  `GET /admin/monitor/elders?mine=true`, chạm dòng → C05) · bảng báo cáo: NCT, tuần, sinh lúc (CFG-30), **hạn tự phát hành**
  (sinh lúc + 72 giờ, đỏ khi còn < 24 giờ — R-16), số sự cố, số lần vượt ngưỡng, chip "Có bất thường" (sự cố > 0 hoặc vượt
  ngưỡng > 0 — đứng đầu), trạng thái; báo cáo tự phát hành có chip "Tự phát hành". API: `GET /admin/weekly-reports?status&mine`.
- **Chi tiết** (`GET /admin/weekly-reports/{id}`) — 2 cột:
  | # | Element | Hành vi | API |
  |---|---------|---------|-----|
  | 1 | Cột trái: số liệu tự động & biểu đồ như F25 #1–#3, so sánh tuần trước, link "Hồ sơ NCT" → C05 | chỉ đọc | — |
  | 2 | **Nhận xét** (bắt buộc, 10–2000 ký tự) · **Khuyến nghị** (danh sách dòng, thêm/xóa, ≤ 10 × ≤ 300 ký tự) | Tự lưu nháp 30 giây/lần và khi rời ô | `PUT /admin/weekly-reports/{id}/comment` |
  | 3 | Nút "Đề xuất chăm sóc tại nhà" → modal như C04 #13 (`origin = CENTER`, không trừ lượt) | khi thấy bất thường | `POST /admin/elders/{id}/home-visits` |
  | 4 | Nút **"Phát hành"** → hộp "Người thân của {NCT} sẽ nhận báo cáo và không sửa được nữa." | Thành công → toast, chuyển sang tab Đã phát hành; người thân nhận NOTI `WEEKLY_REPORT` | `POST /admin/weekly-reports/{id}/publish` |
- **Ngoại lệ:** `VALIDATION_ERROR` (thiếu nhận xét) → lỗi dưới ô. `REPORT_ALREADY_PUBLISHED` → dialog, tải lại ở chế độ chỉ đọc.
  `FORBIDDEN` (không còn phụ trách NCT) → §2.2. Báo cáo bị hủy do NCT hết Premium khi còn `DRAFT` (R-16) → biến khỏi tab Chờ
  nhận xét; đang mở → dialog "Báo cáo đã bị hủy vì gói Premium của {NCT} đã hết hạn".
- **Empty:** "Không có báo cáo nào chờ nhận xét."

### SCR-C07 — Lịch chăm sóc tại nhà *(FR-71, FR-72)* — STAFF
- **Element:** chuyển **Lịch tuần** (cột ngày × buổi, thẻ lượt màu theo trạng thái) / **Danh sách** · bộ lọc trạng thái, khoảng
  ngày, khu vực, nguồn (`FAMILY`/`CENTER`), trả phí · bảng: ngày, buổi, giờ hẹn, NCT, địa chỉ, dịch vụ, nguồn, chip "Trả phí", người
  đi, trạng thái · `REQUESTED` sắp tới < 24 giờ chưa xếp → tô vàng. API: `GET /admin/home-visits?status&from&to&elderId&mine`.
- **Hành động theo trạng thái** (`PATCH /admin/home-visits/{id}`):
  | Trạng thái | Nút | Modal / dữ liệu gửi |
  |------------|-----|---------------------|
  | `REQUESTED` | **"Xếp lịch"** | Giờ hẹn trong buổi · người đi: danh sách đội loại `CARE` (lọc khu vực; tên, SĐT gọi) — NV gọi xác nhận với người đi trước · ghi chú → `status: SCHEDULED` |
  | `SCHEDULED` | "Đổi người / giờ" · "Bắt đầu" | Đổi → như Xếp lịch; Bắt đầu → `IN_PROGRESS` |
  | `IN_PROGRESS` | **"Hoàn tất"** | Kết quả (bắt buộc), ghi chú tình trạng NCT, ô tick "Cần chuyên viên xem" → `COMPLETED` |
  | `REQUESTED` / `SCHEDULED` / `IN_PROGRESS` | "Hủy" | **Loại lý do** (Trung tâm không sắp xếp được / sự cố từ trung tâm → không tính lượt, lượt trả phí chờ hoàn tiền · Người thân hủy muộn qua điện thoại / NCT vắng nhà → tính lượt, không hoàn tiền — bám FR-72) + lý do 5–500; lượt trả phí được hoàn → dòng cảnh báo "Lượt đã thanh toán — Admin sẽ hoàn tiền ngoài hệ thống" → `status: CANCELLED, cancelReason` |
- Mỗi thay đổi → người thân nhận NOTI `VISIT_SCHEDULED` / `VISIT_COMPLETED` / `VISIT_CANCELLED`. **Empty:** "Không có lượt chăm sóc trong khoảng này."

### SCR-C08 — Người dùng & hồ sơ NCT *(FR-81, FR-03)* — ADMIN
- **Tab Người thân:** bảng (họ tên, SĐT che, trạng thái, số NCT theo dõi, ngày tạo, đăng nhập cuối) · tìm theo tên / SĐT đầy đủ ·
  hành động: "Khóa" / "Mở khóa" (modal lý do 5–500 → `PATCH /admin/users/{id}`) · "Đặt lại mật khẩu" (modal cảnh báo "Hãy gọi
  điện xác minh người yêu cầu trước khi đặt lại" + tick "Đã xác minh" → `POST /admin/users/{id}/reset-password` → modal hiện mật
  khẩu tạm 1 lần + "Sao chép"). API: `GET /admin/users`.
- **Tab Hồ sơ NCT:** bảng (họ tên, tuổi, trạng thái hồ sơ, **gói & hạn**, máy NCT — đã gắn/hoạt động cuối, vòng tay — mã/trạng thái,
  số camera, số người thân, NV/CV phụ trách) · lọc gói, trạng thái, "Premium chưa có vòng", "Premium chưa phân công". API:
  `GET /admin/elders`.
- **Chi tiết NCT** (`GET /admin/elders/{id}` — metadata):
  | Nút | API | Hộp xác nhận |
  |-----|-----|--------------|
  | "Gỡ điện thoại NCT" | `DELETE /admin/elders/{id}/device` | "Điện thoại của {NCT} sẽ về màn hình chờ gắn, người thân phải gắn lại." |
  | "Gỡ liên kết" (mỗi người thân) | `DELETE /admin/elders/{id}/members/{userId}` | lý do bắt buộc; `LAST_RELATIVE` → thông báo trong modal |
  | "Phân công" (Premium) | `PUT /admin/elders/{id}/assignment` | như C12 tab Phân công |
  | "Cấp vòng tay" (Premium chưa có vòng) | → C10 với bộ lọc NCT | — |

### SCR-C09 — Gói cước & giao dịch *(FR-83, FR-33, FR-32)* — ADMIN
- **Tab Gói cước:** bảng (tên, thời hạn 1/6/12 tháng, giá, trạng thái Mở bán/Ngừng bán, cập nhật lúc) · "Thêm gói" / "Sửa" → modal
  (tên, số tháng ∈ {1, 6, 12}, giá ₫, mô tả, trạng thái) → `POST /admin/plans` / `PATCH /admin/plans/{id}` · dòng chú thích "Đổi giá
  chỉ áp dụng cho đơn tạo sau khi lưu". Không có xóa. API: `GET /admin/plans`. Giá lượt chăm sóc thêm sửa ở C13 (dịch vụ chăm sóc).
- **Tab Giao dịch:** bộ lọc khoảng ngày, cổng (`VNPAY`/`MOMO`), mục đích (`SUBSCRIPTION`/`EXTRA_VISIT`), trạng thái, hoàn tiền ·
  bảng (mã GD, mã GD cổng, thời điểm tạo / xác nhận, NCT, người thanh toán, mục đích, số tiền, cổng, trạng thái, `refundStatus`) ·
  dòng tổng tiền `PAID` theo bộ lọc. API: `GET /admin/payments`.
  - Nút **"Đánh dấu đã hoàn"** — chỉ hiện ở giao dịch `PAID` mục đích `EXTRA_VISIT` mà lượt chăm sóc đã `CANCELLED` và
    `refundStatus = NONE` → modal: số tiền đã hoàn, kênh hoàn, ghi chú bắt buộc → `POST /admin/payments/{id}/refund-mark` → chip
    "Đã hoàn" (D-38).
- **Tab Đăng ký gói:** bảng (NCT, gói, từ — đến, `ACTIVE`/`EXPIRED`, số ngày còn lại, nguồn giao dịch) · lọc "Sắp hết hạn ≤ 7 ngày",
  "Đã hết hạn — chưa thu hồi vòng" (link → C10). API: `GET /admin/subscriptions`. **Không** có nút kích hoạt Premium thủ công
  (chỉ IPN hợp lệ mở khóa — D-25).

### SCR-C10 — Kho vòng tay & thiết bị *(FR-84, FR-40)* — ADMIN
- **Tab Kho vòng tay:** dải đếm theo trạng thái (`IN_STOCK`, `ASSIGNED`, `PAIRED`, `RECOVERED`, `BROKEN`) · bảng (mã thiết bị
  `deviceCode`, trạng thái, NCT được gán, ngày gán / ghép / thu hồi, kết nối cuối `CONNECTED`/`DISCONNECTED`/`NOT_WORN`/`LOW_BATTERY`,
  pin) · lọc trạng thái, "NCT Premium chưa có vòng". API: `GET /admin/bands`.
  | Nút | Điều kiện | Modal / API |
  |-----|-----------|-------------|
  | "Nhập vòng" | luôn | Mã thiết bị (1 mã hoặc dán nhiều dòng), ghi chú → `POST /admin/bands`; mã trùng → lỗi dòng |
  | **"Gán cho NCT"** | `IN_STOCK` | Ô tìm NCT (chỉ NCT Premium chưa có vòng) → `POST /admin/bands/{id}/assign {elderId}` → người thân nhận NOTI `BAND_ASSIGNED`, máy NCT nhận `SYNC scope=BAND` |
  | **"Thu hồi"** | `ASSIGNED` / `PAIRED` | Hộp "Vòng {mã} sẽ ngừng nhận dữ liệu của {NCT}" + ghi chú → `POST /admin/bands/{id}/recover {note}` → `RECOVERED` |
  | "Đưa lại vào kho" / "Báo hỏng" | `RECOVERED` | `PATCH /admin/bands/{id} {status: IN_STOCK \| BROKEN, note}` (báo hỏng: lý do bắt buộc) |
  - **Ngoại lệ:** `BAND_NOT_IN_STOCK` (409) → thông báo trong modal, tải lại dòng. `BAND_ALREADY_ASSIGNED` (409 — NCT đã có
    vòng, R-18) → thông báo trong modal. `PREMIUM_REQUIRED` (NCT vừa hết hạn) → thông
    báo trong modal.
- **Tab Camera:** bảng (tên vị trí, NCT, trạng thái, khung hình cuối, sự kiện 30 ngày, tỷ lệ báo nhầm) · "Vô hiệu hóa" (modal lý do
  bắt buộc) / "Kích hoạt lại" → `PATCH /admin/cameras/{id}`. API: `GET /admin/cameras`.
- Admin chỉ thấy metadata thiết bị (không giá trị chỉ số).

### SCR-C11 — Đội hiện trường *(FR-85)* — ADMIN
- **Element:** bảng (tên đội/người, SĐT, loại `RESPONSE` "Xử lý sự cố" / `CARE` "Chăm sóc tại nhà", khu vực, trạng thái Hoạt động/Ngừng,
  số lượt điều 30 ngày) · lọc loại, khu vực · "Thêm" / "Sửa" → modal (tên, SĐT — V-PHONE, loại, khu vực — chọn từ danh mục khu vực,
  ghi chú) → `POST /admin/field-teams` / `PATCH /admin/field-teams/{id}` · "Ngừng hoạt động" (không xóa — giữ lịch sử điều đội).
  API: `GET /admin/field-teams`.
- Dòng chú thích: "Đội hiện trường không đăng nhập hệ thống — nhân viên gọi điện và tự cập nhật trạng thái."

### SCR-C12 — Nhân sự CMS & phân công *(FR-80, FR-82, FR-03)* — ADMIN
- **Tab Nhân sự:** bảng (email, họ tên, **vai trò** `ADMIN`/`STAFF`/`SPECIALIST`, trạng thái `ACTIVE`/`LOCKED`, đang trực (STAFF),
  số NCT phụ trách, hoạt động cuối) · "Thêm nhân sự" → modal (email, họ tên, SĐT, vai trò) → `POST /admin/cms-users` → modal 1 lần:
  mật khẩu tạm + mã QR TOTP · "Sửa" (họ tên, SĐT; vai trò **không đổi** sau khi tạo) / "Khóa" / "Mở khóa" → `PATCH /admin/cms-users/{id}`
  (dòng của chính mình: Khóa disable) · "Đặt lại mật khẩu" → `POST /admin/cms-users/{id}/reset-password`. API: `GET /admin/cms-users`.
  - Khóa NV/CV đang phụ trách NCT → cảnh báo "{n} NCT sẽ cần phân công lại" + link sang tab Phân công (lọc theo người đó).
  - **Ngoại lệ:** `LAST_ADMIN` (409) → thông báo trong modal. `STAFF_HAS_OPEN_CASES` (409 — NV còn ca đang xử lý, không chuyển
    ca — R-17) → thông báo trong modal "Nhân viên còn {n} ca đang xử lý." Email trùng → lỗi dưới ô.
- **Tab Phân công** (bám FR-82): bảng NCT **Premium** (tên, khu vực, hạn gói, **NV phụ trách**, **CV phụ trách**) · lọc "Chưa phân
  công", theo NV/CV · cột NV/CV là ô chọn có tìm (chỉ tài khoản `ACTIVE` đúng vai trò, hiện số NCT người đó đang phụ trách) → đổi →
  hộp "Thay {cũ} bằng {mới}?" → `PUT /admin/elders/{id}/assignment {staffId, specialistId}` → người thân nhận `ASSIGNMENT_CHANGED`.
  Bảng phụ "Khối lượng": mỗi NV/CV — số NCT phụ trách.

### SCR-C13 — Danh mục *(FR-86)* — ADMIN
- **Element:** tab **Dịch vụ chăm sóc** (`CARE_SERVICE`: tên, mô tả, thời lượng, **giá 1 lượt thêm ₫**, hiện/ẩn) · **Kết quả ca**
  (`CASE_OUTCOME` — **lý do chi tiết**: tên 2–50 + chọn 1 trong 6 mã `outcome` cố định (`extra.outcome`); không thêm/xóa mã
  `outcome` — R-14) · **Khu vực** (tên, mô tả phạm vi) · **Bệnh nền** (`CHRONIC_DISEASE`: tên 2–100 — gợi ý ở F23/C05) · "Thêm" →
  modal theo loại · "Sửa", "Ẩn"/"Hiện" (không có xóa).
- **API:** `GET|POST /admin/catalog`, `PATCH /admin/catalog/{id}`. `CATALOG_EXISTS` → lỗi dưới ô tên.

### SCR-C14 — Cấu hình tham số *(FR-87)* — ADMIN
- **Element:** bảng **CFG-01..CFG-31** nhóm theo: Phát hiện & báo động (01–11, 14) · Ngưỡng chỉ số & vòng tay (12, 13, 15–17) ·
  Trung tâm (18, 19, 25) · Gói & thanh toán (20, 31) · Tài khoản & bảo mật (21–24, 26) · Chăm sóc & báo cáo (27–30); cột: mã, ý
  nghĩa, giá trị hiện tại, mặc định, miền, đơn vị, cập nhật lúc / bởi · "Sửa" → modal: ô giá trị (số; CFG-12 hai ô min/max; CFG-19
  ô SĐT; CFG-20 danh sách ≤ 3 mốc; CFG-30 chọn thứ + giờ) + **lý do bắt buộc** + dòng "Áp dụng cho sự kiện/lịch phát sinh sau khi
  lưu; máy NCT cập nhật trong giây lát" → `PUT /admin/configs` · "Khôi phục mặc định" (modal lý do, gửi giá trị mặc định qua cùng
  API) · tab **Lịch sử** (`GET /admin/configs/history`: thời điểm, người sửa, mã, cũ → mới, lý do).
- **API:** `GET /admin/configs`. **Ngoại lệ:** `CONFIG_OUT_OF_RANGE` dưới ô giá trị.

### SCR-C15 — Báo cáo thống kê *(FR-88)* — ADMIN
Xem §7.

### SCR-C16 — Nhật ký truy cập *(FR-89)* — ADMIN
- **Element:** bộ lọc NCT, người thực hiện, **vai trò** (Người thân / NV / CV / Admin), hành động (xem hồ sơ sức khỏe, xem chỉ số,
  xem ảnh/clip, **xem camera trực tiếp**, sửa hồ sơ, xuất báo cáo, đặt lại mật khẩu…), khoảng ngày · bảng (thời điểm, người thực
  hiện + vai trò, hành động, NCT, loại dữ liệu, **ca sự cố liên quan** (với lượt xem camera của NV — D-36), kênh App/CMS, IP).
  Chỉ xem — không sửa/xóa. Lưu CFG-26.
- **API:** `GET /admin/access-logs`.

---

## 7. Báo cáo / đầu ra — SCR-C15 *(FR-88)*

- **Bộ lọc:** khoảng ngày (mặc định 30 ngày gần nhất, tối đa 365 — chọn quá → "Khoảng thời gian tối đa 365 ngày") · chọn **loại báo
  cáo** (tab) · nút "Xuất CSV".
- **API:** `GET /admin/reports?type&from&to`; CSV: `GET /admin/reports/export?type&from&to` (tệp `eldercare-baocao-<type>-<from>-<to>.csv`,
  UTF-8 có BOM). Chỉ số **tổng hợp** — không có danh tính người dùng, không giá trị chỉ số cá nhân (Admin chỉ metadata).

| `type` (tab) | Chỉ số | Công thức / nguồn | Hiển thị |
|--------------|--------|-------------------|----------|
| `OVERVIEW` — Tổng quan & thiết bị | Người thân (mới / hoạt động) · hồ sơ NCT theo gói (Free / Premium) · chuyển đổi Free → Premium · máy NCT đã gắn · camera (ONLINE %) · **kho vòng theo trạng thái** · nhân sự CMS theo vai trò | `users`, `elders`, `elder_devices`, `cameras`, `bands`, `cms_users` | Thẻ số |
| `INCIDENTS` — Sự kiện | Số sự kiện theo loại × nguồn (cột chồng theo ngày) · phân bố `outcome` · tỷ lệ báo nhầm (công thức FR-24) · Free: thời gian người thân xác nhận TB · Premium: **thời gian nhận ca TB / P95**, thời gian xử lý TB, **tỷ lệ leo thang**, thời gian đội tới TB | `events`, `incident_cases`, `dispatches` | Biểu đồ + %, `m phút s giây` |
| `CENTER` — Trung tâm | Theo NV: số ca trực, giờ trực, số ca nhận, thời gian nhận/xử lý TB · theo CV: số báo cáo phát hành, độ trễ phát hành TB, số lượt tư vấn | `duty_shifts`, `incident_cases`, `weekly_reports` | Bảng theo người |
| `REVENUE` — Gói & doanh thu | Doanh thu `PAID` theo mục đích, cổng, gói · Premium mới / gia hạn / hết hạn · số tiền đã hoàn thủ công | `payments`, `subscriptions` | ₫, số |
| `HOMECARE` — Chăm sóc tại nhà | Lượt theo trạng thái · miễn phí vs trả phí · trung tâm tạo · tỷ lệ hủy · số lượt mất do hủy muộn (`forfeited`) | `home_visits` | Số, % |

Nhóm "Thiết bị" của FR-88 nằm trong `OVERVIEW`; nhóm "Báo cáo tuần" nằm trong `CENTER` (theo api-spec).

CSV: mỗi dòng một chỉ số (`loai_bao_cao, khoi, chi_so, gia_tri`). Mỗi lần xuất ghi nhật ký (`EXPORT_REPORT` — FR-89).

---

## 8. Ma trận FR ↔ Màn hình ↔ API ↔ Dữ liệu

| FR | Màn hình | API (api-spec v1.0) | Collection (LLD) | Push `category` / socket |
|----|----------|---------------------|------------------|--------------------------|
| FR-01 | F02 | `POST /auth/register` | users, consents, refresh_tokens | |
| FR-02 | F01, F29, E01, E04 (chuyển chế độ) | `POST /auth/login`, `/auth/refresh`, `/auth/logout`, `GET|PATCH /me`, `PUT /me/push-token` | users, refresh_tokens, push_tokens | |
| FR-03 | F01, F03, C01, C08, C12 | `POST /auth/change-password`, `POST /admin/users/{id}/reset-password`, `POST /admin/cms-users/{id}/reset-password`, `POST /admin/auth/change-password` | users, cms_users, refresh_tokens | |
| FR-04 | E01, E02, F06, F07, F05, F28 | `POST /elder/pair-codes`, `GET /elder/pair-codes/{pollToken}`, `POST /elder/consent`, `GET|POST /elders`, `GET|PATCH /elders/{id}`, `POST /elders/{id}/bind-device`, `DELETE /elders/{id}/device` | elders, elder_devices, pair_codes, elder_links, consents | `DEVICE_BOUND`, `ELDER_CONSENT_DECLINED` |
| FR-05 | F08, F10 | `POST /elders/{id}/invites`, `POST /links/join`, `GET /elders/{id}/members`, `DELETE /elders/{id}/members/{userId}` | elder_links, invite_codes | `MEMBER_JOINED`, `MEMBER_REMOVED` |
| FR-06 | F11, E04 | `GET|PUT /elders/{id}/sos-contacts`, `GET /elder/me` | sos_contacts | SYNC |
| FR-07 | F28, F29, F09 | `DELETE /me`, `DELETE /elders/{id}`, `POST /elders/{id}/restore` | users, elders, jobs (`PURGE`) | |
| FR-08 | E03, E06, F04, F28, F05 | `PUT /elder/permissions`, `POST /me/test-alarm`, `POST /elders/{id}/test-alarm` | elder_devices | `PERMISSION_MISSING` |
| FR-09 | E04, E06, F28 | `GET /elder/me`, `PUT /elder/push-token`, `PUT /elders/{id}/settings-pin` | elders, elder_devices | SYNC |
| FR-10 | F12, F13 | `GET|POST /elders/{id}/cameras`, `PATCH|DELETE /cameras/{id}`, `POST /cameras/test` | cameras | |
| FR-11 | (hệ thống), F16 | `GET /internal/cameras`, `POST /internal/fall-events`, `POST /internal/heartbeat`, `GET /files/{fileId}` | events, files, jobs (`AI_HEARTBEAT_CHECK`) | COUNTDOWN (máy NCT); ALARM / `CASE_OPENED` |
| FR-12 | E05 (dịch vụ nền) | `POST /elder/events` | events | |
| FR-13 | E05 | `POST /elder/events/{id}/ok`, `GET /elder/status` | events, jobs (`COUNTDOWN_EXPIRE`) | COUNTDOWN, STATUS (máy NCT); `ELDER_OK` |
| FR-14 | F12, F05, F09 | `POST /internal/camera-status`, `GET /elders/{id}/cameras` | cameras, jobs (`CAMERA_CHECK`) | `CAMERA_OFFLINE`, `CAMERA_ONLINE` |
| FR-15 | F12 | `POST /cameras/{id}/pause`, `POST /cameras/{id}/resume` | cameras, jobs (`PAUSE_RESUME`) | `PAUSE_ENDED` |
| FR-16 | F14, F28, F16, F15, C04, E04 | `POST /cameras/{id}/live-sessions`, `PATCH /elders/{id}/live-view`, `POST /admin/cases/{id}/live-sessions`, `POST /internal/live-auth` | live_sessions, access_logs | LIVE_VIEW; `LIVE_VIEW_BY_CENTER` |
| FR-20 | E04, E05, F15, F16 | `POST /elder/sos`, `POST /elder/sos/{id}/location`, `POST /elder/sos/{id}/cancel` | events, incident_cases (Premium) | ALARM (Free) / `CASE_OPENED` (Premium); STATUS |
| FR-21 | F15, F05, E05 | `GET /events/{id}`, `GET /elders` | events, alarm_deliveries, jobs (`ALARM_REPEAT`) | ALARM |
| FR-22 | F16, F15, E05 | `POST /events/{id}/ack`, `POST /events/{id}/resolve` | events | `EVENT_ACKED`, `EVENT_RESOLVED` |
| FR-23 | F17, F16, C03, C05 | `GET /elders/{id}/events`, `GET /events/{id}`, `GET /files/{fileId}`, `GET /admin/cases` | events, incident_cases, files, access_logs | |
| FR-24 | F18, F09 | `GET /elders/{id}/event-stats?from&to&groupBy` | events, incident_cases | |
| FR-30 | F19, F09 | `GET /plans`, `GET /elders/{id}/subscription` | plans, subscriptions | |
| FR-31 | F20 | `POST /payments`, `GET /payments/{id}`, `GET /payments/vnpay/return`, `GET /payments/vnpay/ipn`, `POST /payments/momo/ipn` | payments, jobs (`PAYMENT_EXPIRE`) | `PAYMENT_SUCCESS`, `PAYMENT_FAILED` |
| FR-32 | F19, F09, F20, C09 (hệ thống) | `GET /elders/{id}/subscription`, `GET /admin/subscriptions` | subscriptions, elders, assignments, jobs (`PREMIUM_REMIND`, `PREMIUM_EXPIRE`) | `PREMIUM_REMIND`, `PREMIUM_EXPIRED` |
| FR-33 | F21, C09 | `GET /elders/{id}/payments`, `GET /payments/{id}`, `GET /admin/payments` | payments | |
| FR-40 | C10, E07, F22 | `POST /admin/bands/{id}/assign`, `POST /admin/bands/{id}/recover`, `GET /elder/me`, `POST /elder/band/pair`, `GET /elders/{id}/band` | bands | `BAND_ASSIGNED`; SYNC (`BAND`) |
| FR-41 | F22, F09, C02, C05, C04, E04 | `POST /elder/vitals`, `GET /elders/{id}/vitals/live`, `GET /elders/{id}/vitals`, `GET /admin/monitor/elders`, `GET /admin/elders/{id}/vitals` | vitals_minute, vitals_hour, jobs (`VITALS_ROLLUP`) | socket `vitals.tick` |
| FR-42 | E05, F15, F16 | `POST /elder/events` (VITALS, FALL/BAND) | events | ALARM (máy NCT tự hiện E05) / `CASE_OPENED` |
| FR-43 | F22, E04, C02, C10 | `PUT /elder/band-status`, `GET /elders/{id}/band` | bands, jobs (`BAND_CHECK`) | `BAND_DISCONNECTED`, `BAND_NOT_WORN`, `BAND_LOW_BATTERY`; socket `band.status` |
| FR-50 | C02, C01 (công tắc trực) | `GET /admin/monitor/elders?mine=true`, `PUT /admin/me/duty`, `GET /admin/me`, WS `/admin/ws` (namespace `/admin`) | duty_shifts, cms_users, assignments | socket `elder.status`, `vitals.tick`, `band.status` |
| FR-51 | C03, C02 | `GET /admin/cases?status&mine`, `POST /admin/cases/{id}/take` | incident_cases | `CASE_TAKEN`; socket `case.created`, `case.updated` |
| FR-52 | C04 | `GET /admin/cases/{id}`, `POST /admin/cases/{id}/notes`, `POST /admin/cases/{id}/close`, `POST /admin/cases/{id}/live-sessions`, `GET /admin/elders/{id}/overview` | incident_cases, live_sessions, access_logs | `CASE_CLOSED`; STATUS; socket `case.updated` |
| FR-53 | C04, C11 | `POST /admin/cases/{id}/dispatches`, `PATCH /admin/dispatches/{id}`, `GET /admin/field-teams` | dispatches, field_teams, incident_cases | `CASE_UPDATE`; STATUS |
| FR-54 | C04 (tư vấn), C03 (ca nhờ tư vấn) | `POST /admin/cases/{id}/consult`, `POST /admin/cases/{id}/advice`, `GET /admin/cases?mine` | incident_cases | socket `case.updated` |
| FR-55 | F15 (LEO THANG), F16, C03 (Admin) | (job) — `POST /events/{id}/ack` | incident_cases, alarm_deliveries, jobs (`CASE_ESCALATE`, `ALARM_REPEAT`) | ALARM (`escalated=1`) + `CASE_ESCALATED`; socket `case.updated` |
| FR-56 | F16, E05, E04, F05 | `GET /cases/{id}`, `GET /elder/status` | incident_cases, dispatches | `CASE_*`; socket `case.updated` (namespace `/family`) |
| FR-60 | F23, C05 | `GET|PUT /elders/{id}/health-profile`, `GET|PUT /admin/elders/{id}/health-profile`, `PATCH /elders/{id}` | health_profiles, elders, access_logs | `HEALTH_PROFILE_UPDATED` |
| FR-61 | F24, F15, C04 | `GET /elders/{id}/card`, `GET /admin/elders/{id}/health-profile` | health_profiles, elders, sos_contacts | |
| FR-62 | F25, C06, C05 (hệ thống sinh) | `GET /elders/{id}/weekly-reports`, `GET /weekly-reports/{id}`, `GET /admin/weekly-reports`, `GET /admin/weekly-reports/{id}` | weekly_reports, vitals_hour, events, jobs (`WEEKLY_REPORT`) | |
| FR-63 | C06 | `PUT /admin/weekly-reports/{id}/comment`, `POST /admin/weekly-reports/{id}/publish` | weekly_reports | `WEEKLY_REPORT` |
| FR-70 | F27 | `GET /home-visit-services`, `POST /elders/{id}/home-visits` | home_visits, catalog_items | |
| FR-71 | C07 | `GET /admin/home-visits`, `PATCH /admin/home-visits/{id}`, `GET /admin/field-teams` | home_visits, field_teams | `VISIT_SCHEDULED`, `VISIT_COMPLETED`, `VISIT_CANCELLED` |
| FR-72 | F26, C07, C04, C05, C06 | `GET /elders/{id}/home-visits`, `POST /home-visits/{id}/cancel`, `PATCH /admin/home-visits/{id}`, `POST /admin/elders/{id}/home-visits` | home_visits | `VISIT_SCHEDULED`, `VISIT_COMPLETED`, `VISIT_CANCELLED` |
| FR-73 | F26, F27, F20 | `GET /elders/{id}/home-visit-quota`, `POST /elders/{id}/home-visits`, `POST /payments` (`EXTRA_VISIT`) | home_visits, payments | `PAYMENT_SUCCESS`, `PAYMENT_FAILED` |
| FR-80 | C01, C12 | `POST /admin/auth/login`, `/refresh`, `/logout`, `GET /admin/me`, `GET|POST /admin/cms-users`, `PATCH /admin/cms-users/{id}` | cms_users, refresh_tokens | |
| FR-81 | C08 | `GET /admin/users`, `PATCH /admin/users/{id}`, `GET /admin/elders`, `GET /admin/elders/{id}`, `DELETE /admin/elders/{id}/members/{userId}`, `DELETE /admin/elders/{id}/device` | users, elders, elder_links, elder_devices, access_logs | `MEMBER_REMOVED` |
| FR-82 | C12, C08, F09 | `PUT /admin/elders/{id}/assignment` | assignments | `ASSIGNMENT_CHANGED` |
| FR-83 | C09 | `GET|POST /admin/plans`, `PATCH /admin/plans/{id}`, `GET /admin/payments`, `POST /admin/payments/{id}/refund-mark`, `GET /admin/subscriptions` | plans, payments, subscriptions | |
| FR-84 | C10 | `GET|POST /admin/bands`, `PATCH /admin/bands/{id}`, `POST /admin/bands/{id}/assign`, `POST /admin/bands/{id}/recover`, `GET /admin/cameras`, `PATCH /admin/cameras/{id}` | bands, cameras | `BAND_ASSIGNED`, `CAMERA_DISABLED` |
| FR-85 | C11 | `GET|POST /admin/field-teams`, `PATCH /admin/field-teams/{id}` | field_teams | |
| FR-86 | C13 | `GET|POST /admin/catalog`, `PATCH /admin/catalog/{id}` | catalog_items (`CARE_SERVICE`, `CASE_OUTCOME`, khu vực, `CHRONIC_DISEASE`) | |
| FR-87 | C14 | `GET|PUT /admin/configs`, `GET /admin/configs/history` | configs, config_history | SYNC (tham số dùng ở máy NCT) |
| FR-88 | C15 | `GET /admin/reports?type&from&to`, `GET /admin/reports/export` | tổng hợp nhiều collection | |
| FR-89 | C16, F28 | `GET /admin/access-logs`, `GET /elders/{id}/access-logs` | access_logs | |

Phủ **54/54 FR**. `GET /health` (kiểm tra sống), `POST /internal/*` là endpoint hệ thống không gắn màn hình.

## 9. Truy vết & thay đổi

- Mọi màn hình truy vết về FR của SRS v1.0 (ma trận §8 phủ đủ 54 FR, không FR mồ côi). Endpoint dùng **đúng danh mục §10 hợp đồng
  CR-02**; không có màn/endpoint ngoài danh sách.
- **Chi tiết UI tự đặt** (quyết định trình bày, không đổi quy tắc nghiệp vụ): polling E01 mỗi 3 giây và tự xin mã mới khi hết hạn;
  nút "VỀ MÀN HÌNH CHÍNH" ở E05 và thẻ trạng thái hỗ trợ trên E04; polling `GET /elder/status` 30 giây; làm mới chỉ số 5 giây (F09,
  F22); mẫu ghi chú nhanh ở C04; CV dùng C03 ở chế độ "Ca nhờ tư vấn"; trang mặc định CMS theo vai trò; tự đóng E06 sau 2 phút.
  Các thông số đã lấy theo SRS/api-spec: polling kết quả thanh toán 2 giây tối đa 60 giây (FR-31); fallback realtime 10 giây
  (FR-50, FR-56); F18 khoảng 7/30/90 ngày + nhóm ngày/tuần/tháng (FR-24); buổi Sáng/Chiều (FR-70).
- **Câu hỏi mở — đã chốt** (CONTRACT CR-02 §14):
  - **Q-01** — Đã chốt R-21: `GET /elders` trả `badges.openEventId` / `openCaseId`; `GET /elders/{id}/events?status=open`.
  - **Q-02** — Đã chốt R-07: cùng đường dẫn `/admin/ws`, namespace `/admin` (CMS) và `/family` (F16); mất socket → poll `GET /cases/{id}`.
  - **Q-03** — Đã chốt R-08: `POST /payments` mang lượt nháp `visit` (không `visitId`); lượt tạo khi `PAID`, `GET /payments/{id}` trả `visitId`. Bỏ `payExtra`.
  - **Q-04** — Đã chốt theo api-spec: `consentCenterAccess` trong `POST /payments`; MoMo `redirectUrl` = deep link `eldercare://payment-result`.
  - **Q-05** — Đã chốt R-19: CV dùng `GET /admin/monitor/elders?mine=true` (tab "NCT phụ trách" ở C06); STF đọc `GET /admin/field-teams`;
    C05 lấy sự cố/báo cáo từ `overview`, lượt chăm sóc từ `GET /admin/home-visits?elderId`.
  - **Q-06** — Đã chốt R-14: 6 mã `outcome` cố định dùng chung; `CASE_OUTCOME` chỉ là lý do phụ (`outcomeDetailId`). Khu vực do Admin gán.
  - **Q-07** — Đã chốt R-06: TOTP bắt buộc cho cả 3 vai trò CMS.
  - **Q-08** — Đã chốt R-04: hủy muộn được phép khi gửi `acceptForfeit: true` (mất lượt / không hoàn tiền); không có cờ → `VISIT_CANCEL_TOO_LATE`.
  - **Q-09** — Đã chốt theo api-spec §5: §2.6 dùng đúng danh sách `kind` / `category` của api-spec.
- Thay đổi sau GATE-3 → Change Request theo `WORKFLOW.md`.

---

## ✅ Checklist FSD (trước GATE-3)
- [x] Mọi màn hình có mã (E01–E07, F01–F29, C01–C16 = **52 màn**, khớp hợp đồng CR-02); sơ đồ điều hướng Chế độ NCT, Chế độ người thân
  (gồm chuyển chế độ), Web CMS theo 3 vai trò.
- [x] Mỗi màn hình: element (kể cả ẩn/disable theo vai trò và theo gói Free/Premium), luồng UI → API (method + path), ngoại lệ theo `error.code`.
- [x] Mọi mã lỗi API dùng trên UI có cách hiển thị (§2.2 + từng màn), gồm toàn bộ mã mới CR-02.
- [x] 4 trạng thái UI (§2.1 chung + Empty riêng từng màn); quy ước khóa Premium (§2.4), realtime Socket.IO (§2.5), push → màn hình (§2.6).
- [x] Ma trận FR ↔ SCR ↔ API ↔ collection phủ **54/54 FR**.
- [x] Không chép lại quy tắc SRS (tham chiếu FR-ID); không PII thật; không còn màn/endpoint của phạm vi đã bỏ ở v1.0 (D-19).
- [x] Đã áp dụng CONTRACT CR-02 §14 (R-01..R-25); Q-01..Q-09 đã chốt.
- [x] Khớp `api-spec.md` v1.0 về endpoint, tên trường, mã lỗi, Socket.IO namespace `/admin` và `/family`, `kind` / `category` push.
- [x] Khớp `design.md` v1.0 (E01 mã chữ, F15/F16 theo R-20, C06 tab "NCT phụ trách").
