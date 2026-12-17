# design.md — ElderCare

| Phiên bản | v2.4 | Ngày | 2026-12-17 | Trạng thái | DONE — đồng bộ theo code, chờ duyệt |
|-----------|------|------|------------|-----------|------------------------|

**v2.4 (2026-12-17 — sửa theo code):** bỏ màn **C02** và `TotpInput` (TOTP bỏ 2026-12-09) — Admin C01 → C09. Thêm màn **R03b**,
**R04**, **C15** (FSD §3). E03: khi có sự cố mở, `SosButton` đổi thành nút **"Tôi ổn"** màu `elderOk` `#1B5E20` (chữ trắng ≥ 7:1).
SpO2 bỏ chữ "tham khảo" (2026-12-14). Chip camera thêm **Chờ duyệt** (warning) / **Bị từ chối** (danger + lý do); vòng tay thêm
**Chờ kiểm tra** (cam, không tô đỏ dòng — đỏ chỉ dành cho sự cố). Việc thiết bị trên CMS (NCT không đeo vòng, Admin báo vòng chờ
kiểm tra) dùng thông báo nổi **không âm báo**. Âm sự cố mới ở CMS là tiếng "bíp" Web Audio **lặp mỗi 2 giây** (không dùng tệp
`incident_new.mp3`). F05 / F08 / F09 theo Giấy khám sức khỏe Mẫu số 03 (F05 6 thẻ đánh số, nút Lưu ghim đáy; F08 thẻ "Tiền sử bệnh"
+ thẻ từng lần khám, huyết áp đỏ khi ≥ 140/90; F09 4 mục I–IV, BMI tự tính). Biểu đồ nhịp tim app vẽ bằng `CustomPainter`.

**v2.3 (2026-12-07 — CR-05):** nguồn sự cố mới `WEARABLE_FALL` (biểu tượng `watch`, màu thống kê `#3F3F46`); dòng "SpO2 · tham
khảo" dưới số nhịp tim (F14, C04, C05); E04 thêm câu "Phát hiện ngã — đã báo trung tâm". Không thêm màn, không đổi màu cũ.

**v2.1.1 (2026-12-07):** *IncidentSummary* thêm `startedAt`, `familyRespondedAt` (dòng thời gian F19); *Subscription* thêm `payment: {provider, status}` (lịch sử đăng ký F15); C07 cho **Đóng — không cần xử lý** cả ở `NEW` (khớp FR-44); thêm **CFG-16** SĐT hỗ trợ (hằng số trong app / CMS, số mẫu `1900 0000`).

**v2.1 (2026-12-06 — swimlane "Incident Handling" mới, BP 1.2.2):** người thân nhận thông báo sự cố và chọn **"Tôi tự xử lý được"**
(đóng sự cố `FAMILY_HANDLED`, hủy nhiệm vụ nếu có) hoặc **"Cần trung tâm hỗ trợ"**; nhiệm vụ cứu hộ rút còn 3 bước
`ASSIGNED → HANDLING → COMPLETED`; gọi xe ngoài chỉ gửi thông báo hoàn tất (`INCIDENT_CLOSED`) — D-53..D-55.

**v2.0 (CR-03, D-39..D-52):** theo phạm vi RDS Google Docs. Thêm **Chế độ nhân viên hiện trường** (R01–R03), màn hồ sơ y tế,
TOTP; gói **Basic / Advanced** thay Free / Premium; bỏ màn "Tôi ổn", báo động toàn màn, liên hệ SOS, mời người thân, báo cáo
tuần, chăm sóc tại nhà, hàng chờ ca, ca trực, chuyên viên, danh mục, cấu hình, nhật ký. **Giữ nguyên** hệ màu, chữ, khoảng
cách của v1.0 (đã tính tương phản WCAG). Bản cũ ở `docs/_archive/cr02/design/design.md`. Figma dựng theo v1.0 — các màn mới
dựng theo wireframe §4; khi khác nhau, **file này là nguồn sự thật**.

Căn cứ: [SRS v2.0](../ba/SRS.md) · [FSD v2.0](../ba/FSD.md) (mã màn, element, hành vi, API). File này chốt **giao diện**:
token, luồng, bố cục, component.

## 1. Nguyên tắc thiết kế

| Hạng mục | Chốt |
|----------|------|
| Màu thương hiệu | **Teal đậm** (tin cậy); **đỏ** chỉ cho khẩn cấp (SOS, sự cố mới) và xóa / lỗi; **xanh lá** cho "xong / an toàn"; **tím** cho gói Advanced |
| Giọng điệu | Tiếng Việt, câu ngắn, xưng "bạn" với người thân và nhân viên; với NCT gọi "ông/bà", một ý một câu |
| Thiết bị | 1 app Android dọc 5,5–6,7 inch. CMS: Chrome/Edge ≥ 1366 px (tối ưu 1920 × 1080 cho màn trực) |
| Chế độ màu | Chỉ sáng |
| 4 phong cách | **NCT (E) — "Lớn & ít":** một việc một màn, không nhập liệu, chữ rất to, giọng nói. **Người thân (F) — "Trấn an & rõ ràng":** ai đang xử lý, đang ở bước nào. **Hiện trường (R) — "Một tay, ngoài trời":** nút bước to ở đáy, chỉ đường một chạm, tương phản cao. **CMS (C) — "Dày thông tin, không bỏ sót":** bảng, âm báo, sự cố mới luôn nổi lên đầu |
| Khẩn cấp luôn thắng | Sự cố mới trên CMS: thông báo nổi + âm báo ở **mọi màn**; dòng có sự cố đứng đầu bảng |
| Không chỉ dựa vào màu | Mọi trạng thái = màu + biểu tượng + chữ |

## 2. Design token

Khai một lần: Flutter `apps/mobile/lib/shared/theme/tokens.dart`; CMS `cms/src/theme.ts` (Ant Design `ConfigProvider`).

### 2.1 Màu (giữ v1.0, đã kiểm WCAG)

| Token | Giá trị | Dùng cho | Tương phản |
|-------|---------|----------|-----------|
| `color.primary` | `#0B6E79` | Nút chính, link, tab chọn; chip **Basic** đặc | chữ trắng 5.96 |
| `color.primaryStrong` | `#08545C` | Nút chính Chế độ NCT, pressed | chữ trắng 8.63 |
| `color.primarySoft` | `#E6F2F3` | Nền chip Basic, dòng được chọn | chữ `primaryStrong` 7.55 |
| `color.danger` | `#B3261E` | Xóa, hủy, lỗi, vạch ngưỡng | 6.54 |
| `color.emergency` | `#A8201A` | Nút **SOS**, chip "Mới", thông báo nổi sự cố | chữ trắng 7.28 |
| `color.emergencySoft` / `emergencyText` | `#FDECEA` / `#9A1C16` | Dòng có sự cố mở, chip mất kết nối, thất bại | 7.20 |
| `color.success` / `successSoft` / `successText` | `#1B7F3B` / `#E7F4EA` / `#14652E` | Xong, Rảnh, ONLINE, PAID, COMPLETED | 5.07 / 6.32 |
| `color.warningSoft` / `warningText` | `#FFF4DB` / `#7A4F00` | Chờ, PENDING, sắp hết hạn | 6.52 |
| `color.orangeSoft` / `orangeText` | `#FFEDD5` / `#9A3412` | Nhịp tim ngoài ngưỡng, pin yếu, hỏng | 6.38 |
| `color.info` / `infoSoft` / `infoText` | `#1E56B0` / `#E5EEFB` / `#1A3F86` | "Người hỗ trợ đang đến", nhiệm vụ đang chạy | chữ trắng 6.97 / 8.55 |
| `color.advanced` / `advancedSoft` / `advancedText` | `#5B2D90` / `#F1EBFA` / `#4B2380` | Gói **Advanced** (đổi tên từ `premium` v1.0) | 9.45 / 9.73 |
| `color.neutralSoft` / `neutralText` | `#EEF1F3` / `#3F4A54` | Đã đóng, hủy, hết hạn, trong kho, Bận | 7.98 |
| `color.text` / `textElder` / `textMuted` | `#1A1F24` / `#000000` / `#5B6570` | Chữ | 16.6 / 21 / 5.93 |
| `color.surface` / `surfaceAlt` / `border` | `#FFFFFF` / `#F5F7F8` / `#D5DBDF` | Nền, viền | — |

**Chế độ NCT chỉ dùng** cặp ≥ 7:1: `textElder`/`surface`, trắng/`primaryStrong`, trắng/`emergency`, trắng/`info` (6.97 → chỉ
dùng cho chữ ≥ 32sp in đậm — đạt mức chữ lớn AAA 4.5).

### 2.2 Trạng thái (enum → token · biểu tượng · nhãn)

**Sự cố — `incidents.status` / `result`**

| Giá trị | Token | Biểu tượng | Nhãn |
|---------|-------|-----------|------|
| `NEW` | emergency | `notification_important` | Mới |
| `IN_PROGRESS` | primary | `support_agent` | Đang xử lý · {NV} |
| `CLOSED` + `NO_ACTION` | neutral | `do_not_disturb_on` | Không cần xử lý |
| `CLOSED` + `RESCUED` | success | `task_alt` | Đã cứu hộ |
| `CLOSED` + `FAMILY_HANDLED` | neutral | `family_restroom` | Người thân tự xử lý |
| `CLOSED` + `EXTERNAL` | info | `local_hospital` | Gọi xe ngoài · {đơn vị} |

**Nguồn sự cố — `incidents.source`:** `CAMERA` `videocam` "Camera {phòng}" · `HEART_RATE` `monitor_heart` "Nhịp tim {bpm}" ·
`SOS` `sos` "SOS" · `WEARABLE_FALL` `watch` "Ngã (vòng tay)" · `MANUAL` `person_alert` "Nhân viên tạo". Gộp nhiều nguồn → dãy biểu tượng.

**SpO2 (D-56):** chữ `body` màu `textMuted` ngay dưới số nhịp tim: "SpO2 97 %" (bỏ "· tham khảo" 2026-12-14); **không** tô đỏ / cam, không biểu đồ;
ẩn khi không có giá trị.

**Nhiệm vụ — `rescue_missions.status`:** `ASSIGNED` warning `assignment_ind` "Đã giao" · `HANDLING` info `directions_run`
"Đang xử lý" · `COMPLETED` success `task_alt` "Hoàn tất" · `CANCELLED` neutral `block` "Đã hủy".

**Phản hồi người thân — `incidents.familyResponse`:** `null` warning `hourglass_top` "Người thân chưa trả lời" · `NEED_HELP`
emergency `front_hand` "Người thân cần hỗ trợ" · `SELF_HANDLE` → hiển thị theo kết quả `FAMILY_HANDLED`.

**Nhân viên hiện trường — `availability`:** `AVAILABLE` success `radio_button_checked` "Rảnh" · `BUSY` neutral
`radio_button_unchecked` "Bận".

**Thiết bị:** camera `ONLINE` success `videocam` "Hoạt động" · `OFFLINE` emergency `videocam_off` "Mất kết nối" · `DISABLED`
neutral `pause_circle` "Tắt giám sát". Vòng tay kết nối: success `bluetooth_connected` "Đang đeo · pin n %" · warning
`back_hand` "Chưa đeo" · orange `battery_alert` "Pin yếu n %" · emergency `bluetooth_disabled` "Mất kết nối". Vòng tay kho:
`IN_STOCK` neutral `inventory_2` "Trong kho" · `ASSIGNED` info `link` "Đang dùng" · `BROKEN` orange `build` "Hỏng".

**Gói & thanh toán:** chip **Basic** (`primarySoft`/`primaryStrong`, `verified_user`) · **Advanced** (`advancedSoft`/`advancedText`,
`workspace_premium`) · "Chưa có gói" neutral · sắp hết hạn warning. Thanh toán: `PENDING` warning "Đang chờ" · `PAID` success
"Đã thanh toán" · `FAILED` emergency "Thất bại" · hết hạn neutral "Hết hạn".

**Tài khoản:** `ACTIVE` success "Hoạt động" · `LOCKED` emergency `lock` "Đã khóa".

### 2.3 Chữ, khoảng cách, bo góc (giữ v1.0)

Font **Be Vietnam Pro** (đóng gói trong app, CMS tự host).

| Token | NCT (E) | Người thân / hiện trường (F, R) | CMS (C) |
|-------|---------|------------------|---------|
| `type.display` | 48 / 700 | 40 / 700 (nhịp tim) | 32 / 700 |
| `type.title` | 32 / 700 | 22 / 600 | 20 / 600 |
| `type.body` | **26 / 500** (≥ 24) | 16 / 400 (≥ 14) | 14 / 400 |
| `type.button` | 30 / 700 IN HOA | 16 / 600 (R: nút bước **20 / 700**) | 14 / 500 |
| `type.caption` | — | 13 / 400 | 12 / 400 |

`space` bội 4 (4 / 8 / 16 / 24 / 32 / 48) · `size.touch` 48 dp · `size.touchElder` **96 dp** · `size.sos` ≥ 50 % chiều cao màn ·
`size.stepButton` (R02) 72 dp, rộng toàn màn · `radius` 8 / 12 / 20 / 999 · `motion` 200 ms ease-out, tắt khi "Giảm chuyển động".

### 2.4 Biểu đồ
- Nhịp tim: đường `#2563C9` 2 dp, **dải ngưỡng** CFG-02 nền `orangeSoft` + vạch `danger` nét đứt có nhãn "45" / "130"; điểm
  ngoài ngưỡng tam giác ▲ `orangeText`.
- Thống kê (C14): màu cố định theo nguồn — Camera `#2563C9`, Nhịp tim `#0E8A6E`, SOS `#B03A8C`, Nhân viên `#C75A0A` (bảng
  đã qua kiểm mù màu v1.0), Ngã vòng tay `#3F3F46` (CR-05: khoảng cách màu nhỏ nhất ΔE ≈ 26 với 4 màu cũ khi mô phỏng mù đỏ / lục); cột chồng có khe 2 px và chú giải kèm biểu tượng.

### 2.5 Biểu tượng & âm thanh
- Material Symbols Rounded (app), Ant Design Icons (CMS); luôn kèm chữ ở E và mọi nút hành động.

| Âm | Nơi | Đặc tả |
|----|-----|--------|
| Tiếng "bíp" Web Audio (không tệp — `IncidentAlert.jsx`) | CMS — sự cố mới / gộp | **lặp mỗi 2 s** tới khi `IN_PROGRESS` hoặc mở C07; trình duyệt chỉ phát sau lần bấm đầu tiên trên trang |
| `res/raw/mission_alert` | App hiện trường — kênh `mission` (`MISSION_ASSIGNED`) | Kênh Android ưu tiên cao, âm riêng |
| Âm báo thức hệ thống | App người thân — kênh `sos` (`INCIDENT_NEW`, `SOS_NO_PLAN`) | Chuông như báo thức, rung, hiện trên màn khóa, tiêu đề "🚨 SOS KHẨN CẤP" |
| `notify.ogg` | App người thân — mọi thông báo | 1 lần |
| Giọng nói | E04 | Đọc câu trạng thái mỗi khi đổi; nút "Nghe lại" |

## 3. User flow

### 3.1 Người thân: tạo hồ sơ NCT → gắn máy → mua gói (BP 1.2.1 RDS)
```
F04 ─[+]→ F05 (nhập, Lưu) ─→ F06 ─[Gắn máy]→ F07 (QR + đếm ngược)
                                             │  máy NCT: E01 quét ─→ E02 quyền ─→ E03
                                             ├─ QR hết hạn → [Tạo mã mới] → F07
                                             └─ paired ─→ F06 (toast "Đã gắn máy")
F06 ─[Gói dịch vụ]→ F15 ─[Chọn]→ F16 (tick 2 ô, chọn cổng) ─→ trang VNPay/MoMo ─→ F17
     F17: PAID → "Đăng ký thành công" → F06 │ FAILED → [Thử lại] → F16 │ 60 s chưa có → "Sẽ thông báo"
```

### 3.2 Sự cố từ phát hiện tới đóng (BP 1.2.2 RDS)
```
AI / nhịp tim / SOS(E03 giữ 3s → E04) / NV tạo (C05)
   ├─→ Người thân: push INCIDENT_NEW → F19 thẻ phản hồi
   │        ├─[Tôi tự xử lý được] → xác nhận → CLOSED FAMILY_HANDLED (hủy nhiệm vụ nếu có) → C07 cập nhật
   │        └─[Cần trung tâm hỗ trợ] → C06/C07 nhãn "Người thân cần hỗ trợ"
   └─→ CMS NV được giao: thông báo nổi + âm báo ─[Mở]→ C07 ─[Xử lý]→ IN_PROGRESS   (không phải chờ người thân)
         ├─[Đóng — không cần xử lý]→ CLOSED NO_ACTION → push hoàn tất
         ├─[Điều NV hiện trường] → hộp danh sách Rảnh ─ chọn ─→ ASSIGNED
         │        └─ app R: push → R02 ─[Bắt đầu xử lý]→[Hoàn tất] → CLOSED RESCUED → push hoàn tất, E04→E03
         │        └─ danh sách rỗng → [Ghi nhận gọi xe bên ngoài]
         └─[Ghi nhận gọi xe bên ngoài] → CLOSED EXTERNAL → push hoàn tất
   Người thân: push hoàn tất → F19 (dòng thời gian cập nhật)
```

### 3.3 Nhân viên hiện trường
```
F01 → R01 [Rảnh] ─ push MISSION_ASSIGNED ─→ R02 ─[Chỉ đường]→ Google Maps
R02 ─ bước ─→ COMPLETED → R01 (tự về Rảnh) │ MISSION_CANCELLED → dialog → R01
```

### 3.4 Admin
```
C01 → C09 (không còn bước TOTP)
Gói vừa kích hoạt → C13 tab "Chưa phân công" (số đỏ) → chọn → [Giao cho…] → NV theo dõi
C10 [Thêm nhân viên] → hộp mật khẩu tạm (1 lần) ; C12 [Nhập vòng tay / Nhập từ Excel] ; C14 [Xuất CSV]
C12 Camera "Chờ duyệt" (số đỏ menu Thiết bị) → [Duyệt] / [Từ chối + lý do] → push người thân
C12 Vòng tay "Chờ kiểm tra" → [Báo nhân viên trực] → C15 của NV theo dõi → [Tiếp nhận] → [Điều NV hiện trường] → R04 → [Cập nhật]
```

## 4. Wireframe

### 4.1 Chế độ NCT
```
E01 Gắn máy                    E03 Màn hình chính              E04 Trạng thái trợ giúp
┌──────────────────────┐      ┌──────────────────────┐        ┌──────────────────────┐
│ QUÉT MÃ QR TRÊN      │      │ Bà Lan    09:41      │        │                      │
│ ĐIỆN THOẠI NGƯỜI THÂN│      │ Thứ Bảy, 06/12       │        │   [icon xe 96dp]     │
│ ┌──────────────────┐ │      │                      │        │                      │
│ │                  │ │      │     ╭──────────╮     │        │  NGƯỜI HỖ TRỢ        │
│ │   [camera quét]  │ │      │    │   SOS    │     │        │  ĐANG ĐẾN            │
│ │                  │ │      │    │ GIỮ 3 GIÂY│    │        │  (nền info, chữ 40)  │
│ └──────────────────┘ │      │     ╰──────────╯     │        │                      │
│ Người thân mở app →  │      │ ● Vòng tay đang đo   │        │ [ NGHE LẠI ]  64dp   │
│ Người cao tuổi →     │      │                      │        │ [ VỀ MÀN HÌNH CHÍNH ]│
│ Gắn máy              │      │                      │        │                      │
│            Đăng nhập │      │                      │        │                      │
└──────────────────────┘      └──────────────────────┘        └──────────────────────┘
```
E02: 4 dòng chữ 26sp, mỗi dòng biểu tượng + tên quyền + ✔ hoặc nút `ElderButton outline` "CHO PHÉP"; nút "XONG" đáy màn.

### 4.2 Chế độ người thân
```
F04 Trang chủ                  F06 Trang NCT                   F07 Gắn máy NCT
┌──────────────────────┐      ┌──────────────────────┐        ┌──────────────────────┐
│ Người cao tuổi       │      │ ← Bà Lan, 78   [Sửa] │        │ ← Gắn máy            │
│ ┌──────────────────┐ │      │ [Advanced·đến 31/12] │        │                      │
│ │Bà Lan, 78        │ │      │ ┌ SỰ CỐ ĐANG XỬ LÝ ──┐│        │    ┌────────────┐    │
│ │[Advanced·31/12]  │ │      │ │🎥 Camera P.khách   ││        │    │  QR 240dp  │    │
│ │Máy NCT: đã gắn   │ │      │ │Đang xử lý · Tuấn ▸ ││        │    └────────────┘    │
│ │● Có sự cố đang XL│ │      │ └────────────────────┘│        │   Còn 04:12          │
│ └──────────────────┘ │      │ Máy NCT: đã gắn · 1' │        │ Trên điện thoại người│
│ ┌──────────────────┐ │      │ ┌────┐┌────┐┌────┐   │        │ cao tuổi: mở         │
│ │Ông Hùng, 81      │ │      │ │Hồ sơ││Cam ││Vòng│   │        │ ElderCare và đưa     │
│ │[Chưa có gói]     │ │      │ │y tế ││2/2 ││tay │   │        │ camera vào mã này    │
│ └──────────────────┘ │      │ ├────┤├────┤├────┤   │        │                      │
│                 (+)  │      │ │Nhịp││Gói ││Lịch│   │        │ [ Tạo mã mới ]       │
│ [NCT] [Th.báo] [TK]  │      │ │ tim││    ││ sử │   │        │   (khi hết hạn)      │
└──────────────────────┘      └──────────────────────┘        └──────────────────────┘

F16 Đăng ký gói                F19 Chi tiết sự cố               F14 Nhịp tim
┌──────────────────────┐      ┌──────────────────────┐        ┌──────────────────────┐
│ ← Đăng ký gói        │      │ ← Sự cố 06/12 09:12  │        │ ← Nhịp tim · Bà Lan  │
│ Bà Lan               │      │ 🎥 Camera Phòng khách │        │      82 lần/phút     │
│ Advanced 30 ngày     │      │ [ảnh] [▶ clip]       │        │   đo lúc 09:41:20    │
│ 06/12 → 05/01/2027   │      │ Bạn tự xử lý được?   │        │ [1 giờ][24 giờ][7 ng]│
│ 299.000 ₫            │      │ [Tôi tự xử lý được]  │        │ ┌──────────────────┐ │
│ ☐ Đồng ý điều khoản  │      │ [CẦN TRUNG TÂM       │        │ │~~~~/\~~~~ 130----│ │
│ ☐ Cho phép trung tâm │      │  HỖ TRỢ ]            │        │ │~~~~~~~~~~  45----│ │
│   xem camera & sức   │      │ ● 09:12 Phát hiện ngã│        │ └──────────────────┘ │
│   khỏe của Bà Lan    │      │ ● 09:13 NV Mai xử lý │        │ Ngoài ngưỡng: 2 lần  │
│ (•) VNPay ( ) MoMo   │      │ ◉ 09:14 Điều Tuấn    │        │                      │
│ [THANH TOÁN 299.000₫]│      │ ○ Hoàn tất           │        │                      │
└──────────────────────┘      └──────────────────────┘        └──────────────────────┘
```
Mẫu dùng chung cho F08, F10, F15, F18, F20 (danh sách): thanh tiêu đề + danh sách thẻ + nút nổi "+" (nếu thêm được) +
EmptyState. Mẫu cho F05, F09, F11, F02, F03 (form): ô nhập dọc, nút chính dính đáy.

### 4.3 Chế độ nhân viên hiện trường
```
R01 Nhiệm vụ                   R02 Chi tiết nhiệm vụ
┌──────────────────────┐      ┌──────────────────────┐
│ Xin chào, Tuấn    🔔 │      │ ← Nhiệm vụ           │
│ ┌──────────────────┐ │      │ Bà Lan, 78 · Nữ      │
│ │ ● RẢNH      [▮▮] │ │      │ 🎥 Ngã · giao 09:14   │
│ └──────────────────┘ │      │ 12 Lý Thường Kiệt,   │
│ NHIỆM VỤ ĐANG CHẠY   │      │ Hoàn Kiếm, Hà Nội    │
│ ┌──────────────────┐ │      │ [ 🧭 CHỈ ĐƯỜNG ]      │
│ │Bà Lan · Đã giao  │ │      │ [📞 Gọi NCT][📞 Gọi NV]│
│ │12 Lý Thường Kiệt▸│ │      │ ⚠ Dị ứng penicillin   │
│ └──────────────────┘ │      │ ● 09:14 Đã giao       │
│                      │      │ ○ Đang xử lý          │
│                      │      │┌────────────────────┐│
│ [Nhiệm vụ][Lịch sử]  │      ││ BẮT ĐẦU XỬ LÝ 72dp ││
│ [Tài khoản]          │      │└────────────────────┘│
└──────────────────────┘      └──────────────────────┘
```

### 4.4 Web CMS
```
C04 Bảng theo dõi NCT (NV theo dõi)
┌────────┬──────────────────────────────────────────────────────────────────────────────┐
│ElderCare│ Bảng theo dõi          [Tìm tên…]                    🔔 2   Mai ▾          │
│▸Theo dõi├──────────────────────────────────────────────────────────────────────────────┤
│ Cảnh báo│ Tên        Tuổi Gói        Nhịp tim  Camera  Vòng tay   Máy NCT  Sự cố mở    │
│  (2)    │▌Bà Lan     78  Advanced   ▲138     2/2     ● 64%      1'       🎥 09:12 [Xử lý]│
│ Lịch sử │ Ông Hùng   81  Basic       —       1/1     —          3'       —            │
│ Tài khoản│ Bà Cúc    85  Advanced    76      ✖0/1    ● 80%      1'  Chưa phân công  │
└────────┴──────────────────────────────────────────────────────────────────────────────┘
 ▌ = vạch trái emergency + nền emergencySoft (có sự cố mở)

C07 Xử lý sự cố
┌──────────────────┬────────────────────────────────────┬──────────────────────────────┐
│ BÀ LAN, 78       │ 🎥 Camera Phòng khách · 09:12:05    │ Trạng thái: [Đang xử lý·Mai] │
│ 12 Lý Thường Kiệt│ ┌────────────┐ ┌────────────┐       │ Nhiệm vụ: Tuấn · Đang xử lý  │
│ 📞 0912 xxx 123  │ │   ảnh      │ │ ▶ clip 10s │       │  0987 654 321  09:15         │
│ Người thân: Hà   │ └────────────┘ └────────────┘       │ [ Hủy nhiệm vụ ]             │
│ 📞 0903 xxx 456  │ Camera trực tiếp [Phòng khách ▾]    │ ──────────────────────────── │
│ HỒ SƠ Y TẾ       │ ┌──────────────────────────────┐    │ (khi không có nhiệm vụ:)     │
│ Bệnh nền: THA    │ │        video HLS             │    │ [Điều NV hiện trường]        │
│ Dị ứng: penicillin│ └──────────────────────────────┘    │ [Ghi nhận gọi xe bên ngoài]  │
│ Thuốc: amlodipin │ Nhịp tim quanh thời điểm (nếu có)   │ [Đóng — không cần xử lý]     │
│                  │                                    │ (khi NEW: [Xử lý] [Đóng…])    │
│                  │                                    │ LỊCH SỬ THAO TÁC              │
│                  │                                    │ 09:12 AI phát hiện ngã        │
│                  │                                    │ 09:13 Mai bắt đầu xử lý       │
└──────────────────┴────────────────────────────────────┴──────────────────────────────┘
```
Thông báo nổi sự cố mới (mọi màn CMS): góc trên phải, nền `emergency` chữ trắng, "SỰ CỐ MỚI · Bà Lan · Camera · 09:12" + nút
"Mở", không tự đóng tới khi bấm.

Mẫu dùng chung cho C06, C08, C09–C13, C15: tiêu đề + thanh lọc + `AppTable` + ngăn kéo chi tiết bên phải / modal form. C14: hàng
thẻ số + 2 biểu đồ + bảng thời gian (mỗi biểu đồ có chế độ "Bảng" để đọc số).

## 5. Component & trạng thái

Mọi component có trạng thái focus (viền 2 `primary`). Giữ nguyên các component cơ bản v1.0 (`ButtonPrimary/Secondary/Danger`,
`TextField`, `Chip`, `Card`, `Banner`, `Toast`, `Dialog`, `BottomSheet`, `Skeleton`, `EmptyState`, `ErrorState`, `LineChart`,
`StackedBarChart`, `AppTable`, `SecretRevealModal`). Thay đổi / mới ở v2.0:

| Component | Mô tả | Trạng thái đặc biệt | Dùng ở |
|-----------|-------|---------------------|--------|
| `ElderButton` | Cao ≥ 96, `radius.lg`, chữ 30 IN HOA; biến thể `primaryStrong` / `outline` | — | E02, E04 |
| `SosButton` | Tròn `emergency`, "SOS" + "GIỮ 3 GIÂY" | giữ: vòng tiến trình trắng 3 s + rung; thả sớm: vòng chạy ngược; **có sự cố mở → nút "Tôi ổn"** `elderOk` (chạm 1 lần) | E03 |
| `QrPairCode` *(đổi chiều)* | QR 240 dp + đồng hồ đếm ngược trên **app người thân** | hết hạn: QR mờ + nút "Tạo mã mới" | F07 |
| `QrScanner` | Khung camera bo góc + vạch quét | chưa cấp quyền: nút "Cho phép dùng camera" | E01, F13, F11 (tem camera Imou) |
| `PlanBadge` | Chip Basic / Advanced / Chưa có gói (+ hạn) | sắp hết hạn: warning | F04, F06, F15, C04, C13 |
| `FeatureLock` | 🔒 + tên mục + "Advanced" | chạm → bottom sheet | F06 (Vòng tay, Nhịp tim) |
| `IncidentTimeline` | Dọc; mốc: chấm + giờ + câu | mốc hiện tại đậm `primary`; tương lai vòng rỗng | F19, C07, R02 |
| `MissionStepButton` | Nút rộng 72 dp, chữ đổi theo bước | "Hoàn tất" màu `success` + hộp xác nhận | R02 |
| `AvailabilityToggle` | Công tắc lớn Rảnh (success) / Bận (neutral) | khóa khi có nhiệm vụ, kèm chú thích | R01 |
| `IncidentToast` (CMS) | Thông báo nổi `emergency`, không tự đóng | nhiều sự cố → xếp chồng tối đa 3 + "và n sự cố khác" | mọi màn CMS |
| `ResponderPicker` (CMS) | Modal danh sách NV hiện trường Rảnh (tên, SĐT) | rỗng: câu FR-44 + nút "Ghi nhận gọi xe bên ngoài" | C07 |
| `HeartRateTile` | Số `type.display` + đơn vị + giờ đo | ngoài ngưỡng: `orangeText` + ▲; mất kết nối: "—" xám | F14, C04, C05 |
| `DeviceStatusChip` | Chip camera / vòng tay theo §2.2 | camera Chờ duyệt / Bị từ chối; vòng Chờ kiểm tra (cam) | F06, F10, F13, C04, C12 |
| `ExamCard` / `ExamList` | Một lần khám: ngày, nơi, nhãn phân loại I–V, huyết áp (đỏ ≥ 140/90), mạch, BMI, đường máu, kết luận, 📎 | — | F08, C05, C07 |
| `EvidencePhoto` | Ô chụp ảnh bằng chứng trong hộp "Hoàn tất" | thiếu ảnh: nút xác nhận khóa | R02 |
| `WearableToast` (CMS) | Thông báo nổi thiết bị (không âm báo, không tô đỏ) | — | mọi màn Admin (`WearableAlert`), mọi màn NV theo dõi (`WearableReportAlert`) |

## 6. Accessibility (chi tiết NFR-17)

| Yêu cầu | Chế độ NCT (E) | Người thân / hiện trường (F, R) | CMS (C) |
|---------|----------------|-------------------|---------|
| Tương phản chữ | **≥ 7:1** (cặp §2.1) | ≥ 4.5:1 | ≥ 4.5:1; phi văn bản ≥ 3:1 |
| Cỡ chữ tối thiểu | **24sp** | 14sp (R02 nút bước 20sp) | 12px chú thích, 14px nội dung |
| Vùng chạm | **96dp** nút chính, 64dp nút phụ | 48dp; R02 nút bước 72dp | 32px |
| Không chỉ dùng màu | Mọi trạng thái có chữ | Chip = màu + biểu tượng + chữ | như F; dòng sự cố có vạch trái + chữ |
| Âm / giọng nói | TTS tiếng Việt mọi câu E04; nút "Nghe lại" | `mission_alert` + rung cho nhiệm vụ; kênh `sos` chuông báo thức | Âm sự cố mới lặp mỗi 2 s; thông báo trình duyệt khi tab ẩn |
| Trình đọc màn hình | SOS đọc "Nút khẩn cấp, giữ 3 giây" | Nhãn mọi biểu tượng | `aria-label` + tooltip nút biểu tượng; dùng được bằng bàn phím |
| Thao tác | Chỉ chạm và giữ; không nhập liệu, không vuốt | — | — |

## 7. Truy vết màn hình → FR
Xem bảng mã màn ↔ FR ở [FSD §3](../ba/FSD.md) (43 màn — v2.4) — wireframe §4 phủ các màn chính E01, E03, E04, F04, F06, F07, F14,
F16, F19, R01, R02, C04, C07; các màn còn lại theo "mẫu dùng chung" ở cuối mỗi mục §4.

## 8. Quyết định thiết kế tự chốt & câu hỏi mở

| # | Nội dung | Trạng thái |
|---|----------|-----------|
| DS-01 | Token `premium*` của v1.0 đổi tên thành `advanced*`, giữ giá trị màu | Tự chốt |
| DS-02 | Chế độ hiện trường dùng chung font/màu với F, nút bước to ở đáy để thao tác một tay | Tự chốt |
| DS-03 | Âm sự cố mới lặp (code: mỗi 2 s, Web Audio) — không có leo thang tự động nên âm phải đủ "dai" | Tự chốt — chờ chủ dự án xác nhận |
| DS-04 | Figma chưa có màn R01–R04, R03b, C15, F07 (chiều mới), F05 / F08–F09 (Mẫu số 03) | Dựng khi cần trình bày |

---

## ✅ Checklist
- [x] Token giữ nguyên tương phản đã kiểm; thêm trạng thái mới (nhiệm vụ, Rảnh/Bận, gói Basic/Advanced).
- [x] Luồng khớp 2 Business Process của RDS; wireframe cho màn chính của cả 4 kênh.
- [x] Component mới có đủ trạng thái; accessibility theo NFR-17.
- [ ] Chủ dự án duyệt CR-03.
