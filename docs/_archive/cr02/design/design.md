# design.md — ElderCare

| Phiên bản | v1.0 | Ngày | 2026-12-03 | Trạng thái | DONE — chờ duyệt CR-02 |
|-----------|------|------|------------|-----------|------------------------|

**v1.0 so với v0.2:** CR-02 đổi phạm vi sản phẩm (D-19..D-38). Bỏ toàn bộ phần bác sĩ / cơ sở y tế / đặt lịch khám / bệnh án / nhắc thuốc / cẩm nang và các màn tương ứng (App Bác sĩ D01–D10, E06–E07 nhắc thuốc–lịch khám cũ, F19–F27 thuốc–lịch khám–bệnh án cũ) — lịch sử v0.1 (bản đầu), v0.2 (CR-01 gộp actor) chỉ còn ghi ở đây. Ba app gộp thành **một app Android hai chế độ** (Chế độ NCT không đăng nhập · Chế độ người thân); gắn máy NCT bằng **QR hiện trên máy NCT**; thêm **gói Free / Premium** (thanh toán VNPay / MoMo), **vòng tay ElderCare**, **trung tâm theo dõi** (ca sự cố, leo thang, điều đội), **báo cáo sức khỏe tuần**, **chăm sóc tại nhà**; Web CMS có **3 vai trò** (Admin, Nhân viên theo dõi, Chuyên viên y tế). Toàn bộ mã màn hình đánh số lại: **52 màn** E01–E07, F01–F29, C01–C16. Token màu/chữ/khoảng cách cũ giữ nguyên; thêm token Premium, thông tin, trạng thái, nguồn phát hiện, biểu đồ an toàn cho người mù màu, âm báo CMS.

Căn cứ: BRD v1.0 · SRS v1.0 · [FSD v1.0](../ba/FSD.md) (mã màn, element, hành vi, API — viết lại song song theo cùng hợp đồng phạm vi CR-02). File này chốt **giao diện**: token, luồng, bố cục, component, trạng thái. Hành vi chi tiết và API của từng màn nằm ở FSD — không lặp lại ở đây.

**Figma:** [ElderCare design](https://www.figma.com/design/S80tvTVFzi1bY9yicRLTkY/Untitled) — đã cập nhật theo v1.0 (2026-12-03): biến màu/kích thước §2 (premium, info, trạng thái ca/vòng tay/gói, biểu đồ series1–4), component §5 (PremiumBadge, FeatureLock, IncidentCaseCard, TimelineStep, VitalTile, PlanCard, PaymentProviderRadio, DutyToggle, RealtimeIndicator, SourceChip, CaseQueueRow, khung CMS); trang 📱 Screens có **16 khung**: E01, E04, E05 (A Tôi ổn · B SOS · C Trung tâm đang xử lý), F05, F09 (Free · Premium), F15, F16, F20, F22, C02, C03, C04, C06.
> Các màn còn lại trong §4 chưa có khung Figma riêng — dựng theo wireframe và "Mẫu bố cục dùng chung" ở §4; khi Figma và file này khác nhau, file này là nguồn sự thật.

## 1. Nguyên tắc thiết kế

| Hạng mục | Chốt |
|----------|------|
| Thương hiệu | Chưa có nhận diện → bộ màu riêng: **xanh mòng két (teal) đậm** — tin cậy, dịu; **đỏ** chỉ cho khẩn cấp (SOS, báo động, ca leo thang) và lỗi/xóa; **xanh lá** cho "an toàn / TÔI ỔN / đã xong"; **tím đậm** chỉ cho **Premium** (nhãn gói, khóa tính năng, bảng giá). Không dùng đỏ/xanh lá/tím để trang trí |
| Giọng điệu | Tiếng Việt, câu ngắn, xưng "bạn" với người thân; với NCT gọi theo danh xưng trong hồ sơ ("ông", "bà"), câu mệnh lệnh nhẹ, một ý một câu ("Nếu ông ổn, hãy bấm nút Tôi ổn") — vì mọi câu được đọc bằng giọng nói. CMS: câu nghiệp vụ, động từ đầu ("Nhận ca", "Điều đội") |
| Thiết bị | **1 app Android**, màn 5,5–6,7 inch, chiều dọc (riêng thẻ y tế khẩn cấp F24 cho xoay ngang). CMS: Chrome/Edge, rộng ≥ 1280 px (tối ưu 1440 × 900, màn trực ca thường 1920 × 1080) |
| Chế độ màu | Chỉ **sáng** (light). Không làm dark mode ở bản demo |
| 3 phong cách | **Chế độ NCT (E) — "Lớn & ít":** mỗi màn một việc, một nút chính, chữ rất to, không nhập liệu, không biểu tượng đứng một mình, không vuốt; **không hiện mục bị khóa** (NCT Free chỉ không thấy vòng tay). **Chế độ người thân (F) — "Rõ & nhanh":** Material 3, thẻ, trạng thái khẩn cấp ở đầu màn; mục Premium trên NCT Free **hiện nhưng khóa** (huy hiệu 🔒 + lý do + đường tới F19), không ẩn. **CMS (C) — "Dày & trực ca":** Ant Design, bảng/hàng chờ là trung tâm, realtime, âm báo, dùng liên tục 8–12 giờ |
| Khẩn cấp luôn thắng | E05 và F15 chiếm toàn màn, đè mọi thứ — **kể cả khi người thân đang đăng nhập trên máy đã gắn làm máy NCT** (E05 vẫn bật lên trên màn F). Thẻ sự cố/ca đang mở luôn ở **đầu** F05, F09; ca chờ nhận/leo thang luôn ở **đầu** C03 và gắn ở thanh trên mọi trang CMS của Nhân viên |
| Premium "chịu trách nhiệm thay" | Ở Premium, giao diện người thân ưu tiên **trấn an + minh bạch**: ai đang xử lý, đang ở bước nào, lúc mấy giờ (F16 dòng thời gian). Chuông báo động toàn màn chỉ khi **leo thang** — không làm người thân hoảng khi trung tâm đã nhận |
| Không chỉ dựa vào màu | Mọi trạng thái = **màu + biểu tượng + chữ**; mọi nguồn phát hiện = biểu tượng + chữ; mọi đường biểu đồ = màu + nhãn trực tiếp / kiểu nét |

## 2. Design token

Token khai một lần, dùng chung: Flutter (`app/lib/theme/tokens.dart` → `ThemeData`), CMS (`cms/src/theme.ts` → Ant Design `ConfigProvider.theme.token`). Tương phản tính theo công thức WCAG 2.x (độ chói tương đối), không ước lượng.

### 2.1 Màu nền tảng
| Token | Giá trị | Dùng cho | Tương phản đã kiểm (WCAG) |
|-------|---------|----------|---------------------------|
| `color.primary` | `#0B6E79` | Nút chính, link, tab đang chọn (Chế độ người thân, CMS) | chữ trắng trên nền: **5.96** |
| `color.primaryStrong` | `#08545C` | Nút chính **Chế độ NCT**; nền E05 "Trung tâm đang xử lý"; hover/pressed của `primary` | chữ trắng: **8.63** |
| `color.primarySoft` | `#E6F2F3` | Nền chip/thẻ được chọn, dòng "của tôi" | chữ `primaryStrong`: **7.55** |
| `color.danger` | `#B3261E` | Nút xóa/hủy, chữ lỗi, viền ô lỗi, vạch ngưỡng biểu đồ | chữ trắng: **6.54**; chữ đỏ trên trắng: **6.54** |
| `color.emergency` | `#A8201A` | **Nền màn báo động** F15, E05 (Tôi ổn / SOS), nút **SOS**, vạch trái dòng ca leo thang | chữ trắng: **7.28** |
| `color.emergencySoft` / `color.emergencyText` | `#FDECEA` / `#9A1C16` | Nền thẻ sự cố đang mở, chip đỏ (ALERTING, ESCALATED, mất kết nối, FAILED) | **7.20** |
| `color.success` | `#1B7F3B` | Toast thành công, chấm "đang kết nối" | chữ trắng: **5.07** |
| `color.safe` | `#14652E` | Nút **"TÔI ỔN"**, nền E05 "người thân đã biết" | chữ trắng: **7.17** |
| `color.successSoft` / `color.successText` | `#E7F4EA` / `#14652E` | Chip xanh lá (ONLINE, CONNECTED, PAID, COMPLETED, PUBLISHED) | **6.32** |
| `color.warningSoft` / `color.warningText` | `#FFF4DB` / `#7A4F00` | Banner vàng, chip chờ (WAITING, PENDING, REQUESTED, DRAFT), nhắc gia hạn | **6.52** |
| `color.orangeSoft` / `color.orangeText` | `#FFEDD5` / `#9A3412` | Chip/giá trị chỉ số vượt ngưỡng, pin yếu, vòng hỏng | **6.38** |
| `color.neutralSoft` / `color.neutralText` | `#EEF1F3` / `#3F4A54` | Chip xám (PAUSED, CLOSED, EXPIRED, CANCELLED, FREE, trong kho) | **7.98** |
| **`color.premium`** *(mới)* | `#5B2D90` | Nền nút "Nâng cấp Premium", huy hiệu PREMIUM đặc, viền thẻ gói được đề xuất | chữ trắng: **9.45**; chữ tím trên trắng: **9.45** |
| **`color.premiumSoft` / `color.premiumText`** *(mới)* | `#F1EBFA` / `#4B2380` | Nền chip PREMIUM, khối "Mở khóa với Premium", bảng giá | **9.73** |
| **`color.info`** *(mới)* | `#1E56B0` | Nền banner/dải "đội hỗ trợ đang đến" (người thân), link thông tin trong CMS | chữ trắng: **6.97** |
| **`color.infoSoft` / `color.infoText`** *(mới)* | `#E5EEFB` / `#1A3F86` | Chip DISPATCHED, ASSIGNED, IN_PROGRESS (lượt chăm sóc) | **8.55** |
| `color.text` | `#1A1F24` | Chữ chính (Chế độ người thân, CMS) | trên trắng: **16.6** |
| `color.textElder` | `#000000` | Chữ Chế độ NCT | **21.0** |
| `color.textMuted` | `#5B6570` | Chữ phụ, nhãn, thời gian | trên trắng **5.93**, trên `surfaceAlt` **5.52** |
| `color.surface` | `#FFFFFF` | Nền thẻ, nền Chế độ NCT | — |
| `color.surfaceAlt` | `#F5F7F8` | Nền trang Chế độ người thân, nền CMS | — |
| `color.border` | `#D5DBDF` | Viền ô nhập, đường chia | (không phải chữ) |
| `color.disabledBg` / `color.disabledText` | `#E3E7EA` / `#7A8691` | Nút/ô bị khóa | WCAG không yêu cầu với thành phần vô hiệu; luôn kèm lý do bằng chữ |

**Chế độ NCT chỉ dùng** các cặp đạt ≥ 7:1: `textElder`/`surface`, trắng/`primaryStrong` (8.63), trắng/`emergency` (7.28), trắng/`safe` (7.17), `emergencyText`/`emergencySoft` (7.20), trắng/`premium` (9.45 — dự phòng, hiện Chế độ NCT không hiện nhãn gói), `textElder`/`warningSoft` (19.2), `textElder`/`successSoft` (18.5). Cặp `warningText`/`warningSoft` (6.52), `successText`/`successSoft` (6.32), `orangeText` (6.38), `info` (6.97) **không** dùng ở Chế độ NCT — chip ở E dùng chữ đen trên nền `*Soft`.

**Tím Premium tách biệt với đỏ/xanh lá:** khác tông (H ≈ 270° so với 3° đỏ, 140° xanh lá); dưới mô phỏng mù màu đỏ–lục, đỏ chuyển nâu sẫm còn tím chuyển xanh dương — vẫn phân biệt; huy hiệu luôn có chữ "PREMIUM" + biểu tượng vương miện.

### 2.2 Màu trạng thái (enum → token · biểu tượng · nhãn)

Chip trạng thái = nền `*Soft` + chữ `*Text` + biểu tượng Material Symbols bên trái + nhãn tiếng Việt. Mã enum chỉ hiện ở CMS (tooltip), không hiện cho người thân/NCT.

**Ca sự cố — `IncidentCase.status` (Premium)**
| Trạng thái | Token | Biểu tượng | Nhãn (CMS / người thân) | Ghi chú |
|-----------|-------|-----------|--------------------------|---------|
| `WAITING` | warning | `hourglass_top` | Chờ nhận / "Đang chuyển tới trung tâm" | CMS: đồng hồ chờ mm:ss chạy |
| `ESCALATED` | emergency | `priority_high` (đậm) | Leo thang — chưa ai nhận / "Trung tâm chưa nhận — hãy liên lạc với ông/bà" | Dòng CMS: nền `emergencySoft` + vạch trái 4 px `emergency` |
| `IN_PROGRESS` | primary (`primarySoft`/`primaryStrong`) | `support_agent` | Đang xử lý · {NV} | |
| `DISPATCHED` | info | `directions_car` | Đã điều đội · đang đến | |
| `ON_SITE` | success | `home_health` | Đội đã tới | |
| `CLOSED` | neutral | `task_alt` | Đã đóng · {kết quả} | Kết quả: FALSE_ALARM "Báo nhầm", SUPPORTED_REMOTE "Hỗ trợ từ xa", SUPPORTED_ON_SITE "Hỗ trợ tại nhà", HOSPITAL_TRANSFER "Chuyển viện", CALLED_115 "Đã gọi 115", OTHER "Khác" |
| *Quá CFG-25 chưa đóng* | emergency (viền) | `timer` | "Mở quá 15 phút" | Lớp phủ thêm, không phải trạng thái: viền đỏ ô thời gian |

**Sự kiện — `Event.status`**
| Trạng thái | Token | Biểu tượng | Nhãn |
|-----------|-------|-----------|------|
| `COUNTDOWN` | warning | `timer` | Đang chờ "Tôi ổn" |
| `CANCELLED_BY_ELDER` | success | `check_circle` | Ông/bà bấm Tôi ổn |
| `ALERTING` | emergency | `notifications_active` | Đang báo động · lần n |
| `ACKNOWLEDGED` | warning | `person_check` | {Tên} đang xử lý |
| `RESOLVED` | neutral | `task_alt` | Đã đóng |
| `HANDED_OVER` | primary | `support_agent` | Trung tâm tiếp nhận (mở F16 tiến trình ca) |

**Điều đội — `Dispatch.status`:** `CALLED` warning `call` "Đã gọi đội" · `EN_ROUTE` info `directions_car` "Đang đến" · `ARRIVED` success `home_health` "Đã tới" · `DONE` neutral `task_alt` "Xong" · `CANCELLED` neutral `block` "Đã hủy".

**Vòng tay — kết nối** (E04, F09, F22, C02)
| Trạng thái | Token | Biểu tượng | Nhãn |
|-----------|-------|-----------|------|
| `CONNECTED` | success | `bluetooth_connected` | Đang đeo · pin n % |
| `DISCONNECTED` | emergency | `bluetooth_disabled` | Mất kết nối từ hh:mm |
| `NOT_WORN` | warning | `back_hand` | Không đeo từ hh:mm |
| `LOW_BATTERY` | orange | `battery_alert` | Pin yếu n % — hãy sạc |

**Vòng tay — vòng đời** (C10): `IN_STOCK` neutral `inventory_2` "Trong kho" · `ASSIGNED` info `assignment_ind` "Đã gán · chờ ghép" · `PAIRED` success `link` "Đã ghép" · `RECOVERED` neutral `undo` "Đã thu hồi" · `BROKEN` orange `build` "Hỏng".

**Gói & thanh toán:** `FREE` neutral (chữ "FREE", không biểu tượng) · `PREMIUM` premium `workspace_premium` "PREMIUM" (+ "đến dd/mm/yyyy") · Subscription `EXPIRED` neutral "Đã hết hạn" · Payment `PENDING` warning `schedule` "Đang chờ thanh toán" · `PAID` success `check_circle` "Đã thanh toán" · `FAILED` emergency `error` "Thất bại" · `EXPIRED` neutral `timer_off` "Đơn hết hạn" · `refundStatus=REFUNDED_MANUAL` neutral `currency_exchange` "Đã hoàn (ngoài hệ thống)".

**Chăm sóc tại nhà — `HomeVisit.status`:** `REQUESTED` warning `pending` "Chờ xếp lịch" · `SCHEDULED` primary `event_available` "Đã xếp · {giờ} · {người đi}" · `IN_PROGRESS` info `directions_walk` "Đang thực hiện" · `COMPLETED` success `task_alt` "Hoàn tất" · `CANCELLED` neutral `event_busy` "Đã hủy". Phụ: `paid=true` → chip nhỏ premium "Lượt trả phí"; `origin=CENTER` → chip neutral "Trung tâm tạo".

**Báo cáo tuần:** `DRAFT` warning `edit_note` "Chờ nhận xét" (người thân không thấy) · `PUBLISHED` success `verified` "Đã phát hành" (tự phát hành sau 72 giờ thêm chip neutral `schedule` "Tự phát hành" — R-16) · `CANCELLED` neutral `block` "Đã hủy" (NCT hết Premium, chỉ CMS thấy).

**Camera:** ONLINE success `videocam` "Hoạt động" · OFFLINE emergency `videocam_off` "Mất kết nối" · PAUSED neutral `pause_circle` "Tạm dừng đến hh:mm" · vô hiệu hóa (Admin) neutral `block` "Đã vô hiệu".

**CMS user:** `onDuty=true` success `radio_button_checked` "Đang trực" · `onDuty=false` neutral `radio_button_unchecked` "Nghỉ" · `LOCKED` emergency `lock` "Đã khóa".

### 2.3 Nguồn phát hiện (`Event.source`) & loại sự kiện

| Nguồn | Biểu tượng (app / CMS) | Nhãn ngắn | Nhãn đầy đủ |
|-------|------------------------|-----------|-------------|
| `CAMERA` | `videocam` / `VideoCameraOutlined` | Camera | Camera {tên vị trí} |
| `PHONE` | `smartphone` / `MobileOutlined` | Điện thoại | Điện thoại của ông/bà |
| `BAND` | `watch` / (SVG vòng tay) | Vòng tay | Vòng tay ElderCare |
| `BUTTON` | `sos` / (SVG chữ SOS) | SOS | Ông/bà bấm SOS |

Sự kiện gộp nhiều nguồn (CFG-05) hiện **dãy biểu tượng** theo thứ tự phát hiện + chữ "Camera + Điện thoại". Loại sự kiện: `FALL` "NGÃ" (`personal_injury`) · `VITALS` "CHỈ SỐ BẤT THƯỜNG" (`monitor_heart`) + chi tiết "Nhịp tim 142 (cao)" / "SpO2 86 % (thấp)" · `SOS` "SOS" (`sos`). Biểu tượng nguồn dùng chữ `textMuted`/`text`, **không** tô màu biểu đồ (màu biểu đồ chỉ dùng trong F18/C15).

### 2.4 Biểu đồ (an toàn cho người mù màu)

Bảng màu phân loại đã chạy bộ kiểm `validate_palette.js` (OKLab, mô phỏng protan/deutan/tritan, nền `#FFFFFF`): **PASS** dải sáng, độ bão hòa, tách màu mù màu cặp kề (ΔE xấu nhất 10.9 ≥ 8), tách màu thường (ΔE xấu nhất 19.0 ≥ 15), tương phản mọi màu ≥ 3:1 với nền.

| Token | Giá trị | Tương phản với trắng | Dùng |
|-------|---------|---------------------|------|
| `chart.series1` | `#2563C9` (xanh dương) | 5.67 | Nguồn **Camera**; loại NGÃ; đường đơn (nhịp tim, SpO2) |
| `chart.series2` | `#0E8A6E` (lục lam) | 4.30 | Nguồn **Điện thoại**; loại CHỈ SỐ |
| `chart.series3` | `#C75A0A` (cam) | 4.29 | Nguồn **Vòng tay**; loại SOS |
| `chart.series4` | `#B03A8C` (tím hồng) | 5.48 | Nguồn **SOS (nút bấm)** |
| `chart.threshold` | `color.danger` nét đứt 6-4, 1.5 px | 6.54 | Vạch ngưỡng CFG-12/13 + nhãn chữ "Ngưỡng 130" ở đầu vạch |
| `chart.band` | `#2563C9` alpha 12 % | — | Dải min–max (7/30 ngày) |
| `chart.outOfRange` | điểm tam giác ▲ 8 px `orangeText` `#9A3412` | 7.4 | Phút vượt ngưỡng (hình dạng khác, không chỉ màu) |
| `chart.grid` / `chart.axis` | `#E3E7EA` / chữ `textMuted` 12 | — | Lưới mờ, trục |

Quy tắc: thứ tự màu **cố định theo thực thể** (Camera luôn xanh dương dù bộ lọc bỏ bớt nguồn), không xoay vòng; **≥ 2 chuỗi luôn có chú giải** kèm biểu tượng nguồn §2.3, cột chồng có **khe 2 px** màu nền giữa các đoạn; đường đơn không cần chú giải (tiêu đề gọi tên); một trục Y duy nhất — nhịp tim và SpO2 là **hai biểu đồ riêng**, không trục kép; mỗi biểu đồ có nút **"Xem dạng bảng"**; tooltip khi chạm/rê chuột. Không dùng `emergency`/`safe`/`premium` làm màu chuỗi (đã dành cho trạng thái).

### 2.5 Chữ
Font **Be Vietnam Pro** (Google Fonts, OFL, đủ dấu tiếng Việt) — đóng gói trong app, CMS tự host. Đơn vị `sp` (Android) / `px` (CMS). Chế độ người thân co giãn theo cỡ chữ hệ thống tới 130 %; Chế độ NCT **không** thu nhỏ dưới token. Số đo dùng `fontFeatures: tabular-nums` (số không nhảy khi cập nhật realtime).

| Token | Chế độ NCT (E) | Chế độ người thân (F) | CMS (C) |
|-------|----------------|-----------------------|---------|
| `type.display` | 48 / 700 (đếm ngược, giờ) | 40 / 700 (nhịp tim, SpO2 trực tiếp) | 32 / 700 (số tổng báo cáo, chỉ số ở C04) |
| `type.title` | 32 / 700 | 22 / 600 | 20 / 600 |
| `type.body` | **26 / 500** (tối thiểu 24) | 16 / 400 (tối thiểu 14) | 14 / 400 |
| `type.label` | 24 / 600 | 14 / 500 | 13 / 500 |
| `type.button` | 30 / 700, IN HOA | 16 / 600 | 14 / 500 |
| `type.caption` | — (không dùng) | 13 / 400, `textMuted` | 12 / 400 |
| `type.mono` | — | — | 14 / 500 `JetBrains Mono` (mã ca, mã vòng tay, mã giao dịch) |
| Chiều cao dòng | 1.35 | 1.4 | 1.5 |

### 2.6 Khoảng cách, kích thước, bo góc, bóng, chuyển động
| Token | Giá trị | Ghi chú |
|-------|---------|---------|
| `space.unit` | 4 | Bội của 4: `xs 4` · `sm 8` · `md 16` · `lg 24` · `xl 32` · `2xl 48` |
| `size.touch` | 48 dp | Vùng chạm tối thiểu Chế độ người thân |
| `size.touchElder` | **96 dp** | Cao tối thiểu nút chính Chế độ NCT; nút phụ 64 dp; khoảng cách giữa 2 nút ≥ 24 dp |
| `size.okButton` | ≥ 160 dp | Nút TÔI ỔN ở E05 |
| `size.sos` | ≥ 50 % chiều cao màn, tròn, đường kính tối thiểu 260 dp | E04 |
| `size.qr` | 240 dp (E01), mô-đun ≥ 4 px, vùng lặng 16 dp trắng | E01 |
| `size.input` | 52 dp (app) / 40 px (CMS) | |
| `size.cmsRow` | 48 px (hàng chờ C03), 40 px (bảng thường) | |
| `radius.sm / md / lg / full` | 8 / 12 / 20 / 999 | Ô nhập `sm`; thẻ `md`; bottom sheet, nút lớn Chế độ NCT `lg`; chip, SOS `full` |
| `elevation.card` | `0 1 3 rgba(16,24,32,.08)` | Thẻ |
| `elevation.sheet` | `0 -4 16 rgba(16,24,32,.16)` | Bottom sheet, dialog, modal |
| `motion` | 200 ms ease-out; **tắt** khi bật "Giảm chuyển động" | Chế độ NCT chỉ có: vòng tiến trình SOS, nhấp nháy viền báo động 1 Hz. CMS: dòng ca mới trượt vào 200 ms + nền nháy 1 lần (không lặp) |

### 2.7 Biểu tượng & âm thanh
- **Biểu tượng:** Material Symbols Rounded (app), Ant Design Icons (CMS). **Luôn đi kèm chữ** ở Chế độ NCT và ở mọi nút hành động; nút chỉ có biểu tượng (bảng CMS) phải có `aria-label` + tooltip.
- **Premium:** `workspace_premium` (vương miện/huy hiệu) cho nhãn gói; `lock` cho mục bị khóa; vòng tay `watch`; trung tâm `support_agent`; chuyên viên `stethoscope`; đội hiện trường `directions_car` (RESPONSE) / `home_health` (CARE).

| Âm / rung | Nơi phát | Đặc tả |
|-----------|----------|--------|
| `alarm.ogg` | F15 (Free; Premium khi leo thang) | Chuông to, kênh Android `ALARM` (vượt chế độ im lặng nếu được cấp quyền), lặp tới khi xác nhận; báo lại theo chu kỳ CFG-02. Rung `[0, 800, 400]` lặp |
| `priority.ogg` | Thông báo Premium cho người thân khi tạo ca | Một lần, ~2 s, kênh `INCIDENT_PRIORITY` (ưu tiên cao, heads-up) — **không lặp** (D-28) |
| `elder_prompt` | E05 đếm ngược | Giọng nói tiếng Việt đọc câu hỏi mỗi 10 s + tiếng bíp ngắn mỗi giây trong 10 s cuối |
| `success.ogg` | Xác nhận ngắn (Tôi ổn, thanh toán thành công, ghép vòng xong) | ~0,5 s |
| **`case_new.mp3`** *(CMS)* | C03/thanh trên khi `case.created`, chỉ khi **Đang trực** | 2 nốt đi lên, ~1 s; lặp mỗi 30 s khi còn ca `WAITING` chưa ai nhận |
| **`case_escalated.mp3`** *(CMS)* | Khi ca chuyển `ESCALATED` (NV đang trực + Admin) | 3 nốt cao, ~1,5 s; lặp mỗi 15 s tới khi có người nhận |
| **`case_ping.mp3`** *(CMS)* | Ca "của tôi" có cập nhật, CV được nhờ tư vấn, lời tư vấn tới | 1 nốt nhẹ, không lặp |

## 3. User flow

Ký hiệu mermaid: hình chữ nhật = màn (mã khớp §7), hình thoi = điều kiện, nét đứt `-.->` = **nhánh lỗi / ngoại lệ** (lớp `err` tô đỏ nhạt). Tên mã lỗi khớp FSD.

**UF-01 — Lần đầu mở app & chuyển chế độ** *(FR-02, FR-04, FR-08, FR-09)*
```mermaid
flowchart TD
  A([Mở app]) --> B{Máy đã gắn làm máy NCT?}
  B -- Chưa --> E01["E01 Chờ gắn máy: QR + Đăng nhập người thân"]
  B -- Rồi --> C{NCT đã đồng ý?}
  C -- Chưa --> E02[E02 NCT đồng ý] --> E03[E03 Kiểm tra quyền] --> E04[E04 Màn hình chính]
  C -- Rồi --> E04
  E01 -- Đăng nhập người thân --> F01[F01 Đăng nhập]
  E04 -- nút nhỏ Đăng nhập người thân --> F01
  F01 -- Chưa có tài khoản --> F02[F02 Đăng ký] --> F04
  F01 -- Đúng SĐT + mật khẩu --> D{Lần đầu trên máy này?}
  D -- Có --> F04[F04 Kiểm tra sẵn sàng] --> F05[F05 Trang chủ]
  D -- Không --> F05
  F05 -- F29 Tài khoản: Đăng xuất --> X{Máy là máy NCT?}
  X -- Có --> E04
  X -- Không --> E01
  F01 -.->|sai mật khẩu| F01e["F01 lỗi dưới ô - sai 5 lần: khóa 15 phút, hiện giờ mở"]
  F01 -.->|Quên mật khẩu| F01q["Dialog: liên hệ Admin đặt lại, kèm SĐT tổng đài"]
  F02 -.->|SĐT đã đăng ký| F02e[F02 lỗi dưới ô SĐT + link Đăng nhập]
  F04 -.->|thiếu quyền thông báo/báo động| F04e["F04 dòng ✘ + nút Mở cài đặt - vẫn cho qua, F05 hiện banner"]
  E04 -.->|có báo động khi người thân đang ở màn F| E05[E05 đè lên mọi màn F]
  classDef err fill:#FDECEA,stroke:#B3261E,color:#9A1C16
  class F01e,F01q,F02e,F04e,E05 err
```

**UF-02 — Gắn máy NCT bằng QR** *(FR-04, FR-08)*
```mermaid
flowchart TD
  subgraph May_NCT[Máy NCT]
    E01["E01 hiện QR + mã chữ 8 ký tự, hiệu lực 10 phút, tự hỏi kết quả"]
    E02[E02 NCT đồng ý] --> E03[E03 Kiểm tra quyền] --> E04[E04 Màn hình chính]
  end
  subgraph May_nguoi_than[Máy người thân]
    F05[F05 Trang chủ] -- Thêm người cao tuổi --> F06[F06 Thêm NCT: họ tên, ngày sinh, giới tính, SĐT, địa chỉ, khu vực, PIN cài đặt] --> F07[F07 Quét QR máy NCT hoặc Nhập mã thủ công]
    F07 -- quét thành công --> F07ok["F07 Đã gắn máy của ông/bà"] --> F09[F09 Trang NCT]
  end
  F07ok -. máy NCT nhận deviceKey .-> E02
  E02 -.->|KHÔNG ĐỒNG Ý| E02n["E02 Ông/bà có thể đổi ý bất cứ lúc nào - F09 hiện chip Chưa đồng ý"]
  E01 -.->|hết 10 phút| E01r[E01 tự tạo mã mới, đọc câu Mã đã đổi]
  E01 -.->|mất mạng| E01o["E01 thay QR bằng Cần kết nối mạng + dải Đang chờ mạng"]
  F07 -.->|PAIR_CODE_EXPIRED| F07x["F07 Mã đã hết hạn — máy ông/bà đã có mã mới, quét lại"]
  F07 -.->|DEVICE_ALREADY_BOUND| F07b["Dialog Ông/bà đang dùng máy model, gắn lúc … Thay bằng máy này? → gửi lại replace=true, máy cũ về E01"]
  F07 -.->|không phải QR ElderCare| F07q[F07 Mã không hợp lệ]
  F07 -.->|không quét được| F07m[F07 Nhập mã thủ công: gõ 8 ký tự dưới QR ở E01 - R-22]
  F07 -.->|từ chối quyền camera| F07c[F07 hướng dẫn + Mở cài đặt]
  E03 -.->|thiếu quyền| E03w["E03 dòng ✘ + NHỜ NGƯỜI THÂN BẬT - vẫn vào E04, E04 hiện banner"]
  classDef err fill:#FDECEA,stroke:#B3261E,color:#9A1C16
  class E02n,E01r,E01o,F07x,F07b,F07q,F07c,E03w err
```
Gắn lại / đổi máy: F28 → "Gỡ máy NCT" → máy cũ về E01 → quét QR máy mới ở F07.

**UF-03 — Ngã / chỉ số bất thường → "Tôi ổn" → Free / Premium** *(FR-11..13, FR-21, FR-22, FR-42, FR-50..56)*
```mermaid
flowchart TD
  S["Phát hiện: ngã camera AI / điện thoại / vòng tay - chỉ số ngoài ngưỡng 2 phút - Premium"] --> G[Gộp nguồn trong CFG-05]
  G --> E05a[E05 TÔI ỔN? đếm ngược 30 giây]
  E05a -- bấm TÔI ỔN --> OK["E05 Đã hủy cảnh báo, 3 giây"] --> E04[E04]
  E05a -- hết giờ --> P{Gói của NCT?}
  P -- Free --> E05f[E05 ĐÃ BÁO NGƯỜI THÂN]
  P -- Free --> F15[F15 Báo động toàn màn — mọi người thân]
  F15 -- TÔI ĐANG XỬ LÝ --> F16a[F16 ACKNOWLEDGED] -- Đóng sự kiện + ghi chú --> F16r[F16 RESOLVED]
  F16a -. sự kiện ACK .-> E05g["E05 {Tên} đã biết và đang đến - nền xanh"]
  P -- Premium --> CW[Ca WAITING vào hàng chờ C03]
  CW --> N["Thông báo ưu tiên → F16 tiến trình ca"]
  CW --> E05c[E05 Trung tâm đang xử lý]
  CW -- NV nhận trong 2 phút --> IP[IN_PROGRESS → DISPATCHED → ON_SITE → CLOSED]
  IP --> N
  F15 -.->|không ai xác nhận| F15r["F15 báo lại mỗi 5 phút, Lần báo n"]
  F15 -.->|người khác xác nhận trước| F15d["Dialog {Tên} đã nhận xử lý → F16"]
  CW -.->|quá CFG-18 = 2 phút chưa ai nhận| ESC["ESCALATED: F15 biến thể leo thang tới mọi người thân + báo Admin + C03 dòng đỏ"]
  ESC -- người thân TÔI ĐÃ BIẾT --> ESC2[Dừng chuông - F16 vẫn Chờ trung tâm nhận]
  ESC -- NV nhận --> IP
  E05a -.->|mất mạng| L["E05 đếm cục bộ - hết giờ: ĐÃ BÁO + dải Đang chờ mạng, gửi khi có mạng"]
  E05f -.->|NCT bấm TÔI ỔN sau khi đã báo| E05late["E05 Người thân sẽ biết ông/bà đã bấm Tôi ổn - sự kiện vẫn mở"]
  classDef err fill:#FDECEA,stroke:#B3261E,color:#9A1C16
  class F15r,F15d,ESC,L,E05late err
```

**UF-04 — SOS Free / Premium** *(FR-20, FR-21, FR-51)*
```mermaid
flowchart TD
  E04[E04] -- giữ SOS 3 giây --> P{Gói?}
  E04 -.->|thả trước 3 giây| E04b[E04 vòng chạy ngược, không có gì xảy ra]
  P -- Free --> C1["Gọi điện liên hệ ưu tiên 1 + E05 SOS Đang gọi An"]
  C1 --> F15[F15 SOS tới mọi người thân + vị trí]
  C1 -- GỌI NGƯỜI TIẾP THEO --> C2[Gọi liên hệ ưu tiên 2]
  P -- Premium --> T["Gọi số tổng đài CFG-19 + E05 SOS Đang gọi tổng đài"]
  T --> CW[Ca WAITING → luồng UF-03 Premium]
  C1 -- HỦY SOS trong 30 giây --> H["Dialog to: Ông/bà bấm nhầm? ĐÚNG / KHÔNG"] -- ĐÚNG --> E04
  T -- HỦY SOS trong 30 giây --> H
  C1 -.->|không SIM / không quyền gọi| NS["E05 Không gọi được. Đã báo người thân / trung tâm"]
  T -.->|không SIM / không quyền gọi| NS
  C1 -.->|mất mạng| OF["E05 SOS + dải Đang chờ mạng - cuộc gọi vẫn đi"]
  C1 -.->|chưa có liên hệ SOS| NC["Gọi người thân đầu tiên trong danh sách - F09 cảnh báo thiếu liên hệ"]
  F15 -.->|không có vị trí| F15n[F15 hiện địa chỉ nhà trong hồ sơ]
  classDef err fill:#FDECEA,stroke:#B3261E,color:#9A1C16
  class E04b,NS,OF,NC,F15n err
```

**UF-05 — Nâng cấp / gia hạn Premium qua VNPay / MoMo** *(FR-30..33)*
```mermaid
flowchart TD
  A["F09 khối Nâng cấp / banner gia hạn / mục bị khóa"] --> F19[F19 Gói dịch vụ: so sánh + 1/6/12 tháng]
  F19 -- chọn thời hạn --> F20[F20 Thanh toán: tóm tắt, hạn mới, chọn VNPay/MoMo, tick đồng ý]
  F20 -- THANH TOÁN --> GW["Trang cổng thanh toán - Custom Tab"]
  GW -- quay lại app --> W["F20 Đang xác nhận thanh toán… - chờ IPN, hỏi lại mỗi 3 giây"]
  W -- PAID từ IPN hợp lệ --> OK["F20 Thành công: Premium đến dd/mm/yyyy"] --> F09p[F09 Premium + Trung tâm sẽ liên hệ giao vòng tay]
  W -.->|FAILED| FX["F20 Thanh toán không thành công + THỬ LẠI / đổi cổng"]
  W -.->|quá 60 giây chưa có IPN| PD["F20 Chưa nhận được xác nhận — sẽ báo khi có kết quả - F21 hiện PENDING"]
  PD -.->|quá CFG-31 = 15 phút| EX["F21 Đơn hết hạn + push - Tạo đơn mới"]
  GW -.->|người dùng đóng trang| PD
  F20 -.->|chưa tick đồng ý| F20e[Nút THANH TOÁN khóa + dòng lý do]
  F20 -.->|PAYMENT_EXPIRED khi quay lại| EX
  F19 -.->|đang Premium| R["F19 Gia hạn: hạn mới = hạn cũ + thời hạn - cộng dồn"]
  classDef err fill:#FDECEA,stroke:#B3261E,color:#9A1C16
  class FX,PD,EX,F20e err
```
Sai chữ ký / sai số tiền (`PAYMENT_INVALID_SIGNATURE`, `PAYMENT_AMOUNT_MISMATCH`) không mở khóa; người dùng chỉ thấy trạng thái chờ → hết hạn (C09 Admin thấy lý do).

**UF-06 — Cấp & ghép vòng tay** *(FR-40, FR-41, FR-43)*
```mermaid
flowchart TD
  C10[C10 Admin: chọn vòng IN_STOCK → Gán cho NCT] --> AS[Vòng ASSIGNED, giao tận tay]
  AS --> E04[E04 máy NCT: giữ ⚙ 3 giây] --> PIN[Nhập PIN cài đặt] --> E06[E06 Cài đặt] -- KẾT NỐI VÒNG TAY --> E07[E07 Tìm vòng tay Bluetooth]
  E07 -- chọn ElderCare-xxxx --> V{deviceCode khớp mã được gán?}
  V -- Khớp --> OK["E07 Đã kết nối + success.ogg"] --> E04b["E04 Vòng tay: Đang đeo · pin n phần trăm"]
  OK --> F22[F22 người thân thấy chỉ số đầu tiên]
  C10 -.->|BAND_NOT_IN_STOCK| C10e[Modal lỗi, tải lại kho]
  E07 -.->|BAND_NOT_ASSIGNED| E07a["E07 Chưa có vòng tay được cấp cho ông/bà"]
  V -.->|BAND_CODE_MISMATCH| E07m["E07 Đây không phải vòng được cấp. Mã đúng: EC-0123"]
  E07 -.->|Bluetooth tắt| E07bt[E07 BẬT BLUETOOTH]
  E07 -.->|không thấy vòng sau 20 giây| E07nf["E07 hướng dẫn bật vòng + TÌM LẠI"]
  PIN -.->|PIN sai| PINe[Rung + PIN không đúng]
  E04b -.->|mất kết nối / không đeo quá CFG-15, pin dưới 20 phần trăm| AL["Chip E04 + push người thân + C02"]
  classDef err fill:#FDECEA,stroke:#B3261E,color:#9A1C16
  class C10e,E07a,E07m,E07bt,E07nf,PINe,AL err
```

**UF-07 — Nhân viên nhận & xử lý ca** *(FR-50..55, FR-16)*
```mermaid
flowchart TD
  C01[C01 Đăng nhập] --> C02[C02 Bảng theo dõi]
  C02 -- bật công tắc Đang trực --> ON[Mở âm báo, nhận ca]
  ON -- case.created --> C03["C03 dòng ca mới + case_new.mp3 + thông báo màn hình"]
  C03 -- NHẬN CA --> C04[C04 Xử lý ca IN_PROGRESS]
  C04 -- Gọi NCT / người thân, ghi tiến trình --> C04
  C04 -- Nhờ chuyên viên --> CV[CV nhận case_ping, mở C04 chế độ tư vấn, gửi lời khuyên]
  CV --> C04
  C04 -- Điều đội: chọn đội, gọi điện --> D1[DISPATCHED: CALLED → EN_ROUTE]
  D1 -- cập nhật Đã tới --> D2[ON_SITE]
  D2 -- Đóng ca: chọn kết quả + tóm tắt --> CL[CLOSED, F16 người thân thấy kết quả]
  C04 -- Đóng ca không điều đội, ví dụ báo nhầm --> CL
  C03 -.->|CASE_TAKEN 409| T["Toast Ca đã được {NV} nhận - dòng chuyển sang Đang xử lý"]
  C03 -.->|NOT_ON_DUTY| ND["Banner Bật Đang trực để nhận ca - nút NHẬN CA khóa"]
  C03 -.->|quá CFG-18 chưa ai nhận| ES["Dòng ESCALATED đỏ lên đầu + case_escalated.mp3 - Admin cũng thấy"]
  C04 -.->|LIVE_VIEW_NO_OPEN_CASE| LV[Khung camera: Chỉ xem khi ca đang mở]
  C04 -.->|CASE_CLOSED 409| CC[Modal Ca đã đóng bởi người khác, chuyển chỉ đọc]
  C04 -.->|mở quá CFG-25| OV[Ô thời gian viền đỏ, Mở quá 15 phút]
  ON -.->|tắt Đang trực khi còn ca IN_PROGRESS của mình| OFF[Dialog: còn n ca đang xử lý, đóng hoặc chuyển trước]
  classDef err fill:#FDECEA,stroke:#B3261E,color:#9A1C16
  class T,ND,ES,LV,CC,OV,OFF err
```

**UF-08 — Chuyên viên nhận xét & phát hành báo cáo tuần** *(FR-62, FR-63, FR-72)*
```mermaid
flowchart TD
  J[Job thứ Hai 07:00 sinh báo cáo DRAFT] --> C06[C06 Báo cáo chờ nhận xét — lọc Của tôi]
  C06 -- mở báo cáo --> R[C06 chi tiết: ô số, biểu đồ 7 ngày, sự cố]
  R -- viết Nhận xét + Khuyến nghị --> S[Lưu nháp tự động mỗi 10 giây]
  S -- PHÁT HÀNH --> M[Modal xác nhận: sau khi phát hành không sửa được] -- Phát hành --> P[PUBLISHED]
  P --> F25[Người thân nhận push → F25 Báo cáo tuần]
  J -. quá 72 giờ chưa phát hành - R-16 .-> AP[Hệ thống tự phát hành, chip Tự phát hành + dòng Chưa có nhận xét của chuyên viên] --> F25
  R -- thấy bất thường: Tạo lượt chăm sóc --> HV[Modal lượt chăm sóc origin CENTER, không trừ lượt] --> C07[C07 hàng xếp lịch]
  R -- xem thêm --> C05[C05 Hồ sơ NCT]
  S -.->|ô Nhận xét trống| E1[Nút PHÁT HÀNH khóa + Cần nhập nhận xét]
  M -.->|REPORT_ALREADY_PUBLISHED| E2[Toast Báo cáo đã được phát hành - tải lại chỉ đọc]
  C06 -.->|NCT hết Premium| E3[Báo cáo DRAFT bị hủy, rời tab Chờ nhận xét; đang mở → dialog Báo cáo đã bị hủy - R-16]
  classDef err fill:#FDECEA,stroke:#B3261E,color:#9A1C16
  class E1,E2,E3 err
```

**UF-09 — Đặt lịch chăm sóc tại nhà** *(FR-70..73, FR-31)*
```mermaid
flowchart TD
  F26["F26 Lịch chăm sóc: Còn 1/2 lượt miễn phí tháng 12"] -- Đặt lịch --> F27[F27 đặt từng lượt: dịch vụ, ngày ≤ 60 ngày, buổi Sáng/Chiều, địa chỉ, ghi chú]
  F27 --> Q{Còn lượt miễn phí?}
  Q -- Còn --> B1[ĐẶT LỊCH] --> RQ[REQUESTED, F26 Chờ xếp lịch]
  Q -- Hết --> B2["F27 Lượt trả phí 200.000 đ → TIẾP TỤC THANH TOÁN"] --> PAY[Luồng thanh toán UF-05, purpose EXTRA_VISIT, gửi lượt nháp - R-08] -- PAID: server tạo lượt --> RQ
  RQ --> C07[C07 NV xếp lịch + chọn người đi] --> SC[SCHEDULED + push] --> IPV[IN_PROGRESS] --> DONE[COMPLETED + kết quả ở F26]
  F27 -.->|VISIT_LEAD_TIME, dưới 24 giờ hoặc quá 60 ngày| E1[Ngày ngoài khoảng bị mờ + dòng lý do]
  F27 -.->|VISIT_SESSION_DUPLICATE| E5[Lỗi dưới ô buổi: NCT đã có lịch chăm sóc buổi này]
  F27 -.->|VISIT_QUOTA_EXCEEDED - người khác vừa đặt| E2["Dialog Đã hết lượt miễn phí, lượt này 200.000 đ → Thanh toán"]
  PAY -.->|FAILED / EXPIRED| E3[Không tạo lịch - F27 giữ nguyên lựa chọn + THỬ LẠI]
  SC -- người thân Hủy --> K{Còn ≥ 12 giờ?}
  K -- Có --> K1["CANCELLED - hoàn lượt miễn phí / lượt trả phí: Admin hoàn tiền ngoài hệ thống"]
  K -.->|VISIT_CANCEL_TOO_LATE| E4["Dialog Hủy lúc này sẽ không được hoàn lượt/tiền. Vẫn hủy? — Vẫn hủy / Giữ lịch"]
  E4 -- Vẫn hủy: acceptForfeit=true - R-04 --> K2[CANCELLED, chip Đã tính lượt]
  classDef err fill:#FDECEA,stroke:#B3261E,color:#9A1C16
  class E1,E2,E3,E4,E5 err
```

## 4. Wireframe

Khung chuẩn 360 × 780 dp (app), 1440 × 900 px (CMS). `[ NÚT ]` = nút; `( )` = radio; `[x]` = ô tick; `▸` = điều hướng; `🔒` = khóa Premium; `👑` = huy hiệu Premium.

### 4.1 Chế độ NCT (E)

**E01 — Chờ gắn máy**
```
+------------------------------------+
|  ElderCare                         |
|  MÁY NÀY CHƯA ĐƯỢC GẮN             |  type.title 32
|  Nhờ người thân quét mã            |  type.body 26
|  dưới đây.                         |
|     +------------------------+     |
|     |  ▓▓ ▓  ▓▓▓  ▓ ▓▓       |     |  QR 240dp, vùng lặng trắng 16dp
|     |  ▓  ▓▓ ▓  ▓▓▓  ▓       |     |
|     |  ▓▓▓ ▓▓  ▓ ▓▓ ▓▓       |     |
|     +------------------------+     |
|  Mã:  K7Q2-9XMB                    |  type.title 32 mono, 2 nhóm 4 ký tự (R-22)
|  Mã đổi sau 9 phút                 |  type.label 24; tự tạo mã mới khi hết
| [      🔊  NGHE HƯỚNG DẪN      ]   |  ElderButton outline, 96dp
|                                    |
|  Đăng nhập người thân           ▸  |  link 24sp, vùng chạm 64dp
+------------------------------------+
  Mất mạng: QR thay bằng khối "Cần kết nối mạng để tạo mã" + OfflineStrip đáy.
```

**E04 — Màn hình chính** (Premium; Free bỏ dòng vòng tay)
```
+------------------------------------+
|  09:41                        ⚙    |  ⚙ = giữ 3 giây → PIN → E06 (vùng chạm 64dp)
|  Thứ Tư, 03/12/2026                |  type.title
|  [!] Điện thoại chưa đủ quyền      |  banner warningSoft chữ đen — chỉ khi thiếu quyền
| +--------------------------------+ |
| | 🚗 Người hỗ trợ đang đến       | |  dải primaryStrong chữ trắng — chỉ khi ca
| |    nhà ông. Ông cứ ngồi yên.   | |  DISPATCHED ("đã tới" khi ON_SITE)
| +--------------------------------+ |
|            .----------.            |
|          /              \          |
|         |      SOS       |         |  SosButton color.emergency, chữ trắng 56sp
|         |   GIỮ 3 GIÂY   |         |  ≥ 50% chiều cao; giữ: vòng tiến trình trắng
|          \              /          |
|            '----------'            |
|  ⌚ Vòng tay: Đang đeo · Pin 80%   |  chip chữ đen trên successSoft/warningSoft/
|                                    |  emergencySoft; chỉ Premium
|  Đăng nhập người thân           ▸  |  link 24sp, vùng chạm 64dp
+------------------------------------+
  Dòng phụ (dưới ngày, chỉ khi có): "Đang có người xem camera" · "Tạm dừng giám sát camera đến 15:00".
```

**E05 — ba biến thể** (đè mọi màn, kể cả màn F trên máy đã gắn; viền nhấp nháy 1 Hz ở A và B)
```
A. TÔI ỔN? (nền emergency)          B. SOS (nền emergency)              C. TRUNG TÂM ĐANG XỬ LÝ (nền primaryStrong)
+------------------------------+    +------------------------------+    +------------------------------+
| CÓ PHẢI ÔNG VỪA BỊ NGÃ?      |    | ĐÃ GỬI SOS                   |    | TRUNG TÂM ĐÃ NHẬN            |
|                              |    | Đang gọi:                    |    | Chị Trần Lan đang lo         |
|            25                |    | Nguyễn Văn An                |    | cho ông.                     |
|          (giây)              |    |  (Premium: "Tổng đài         |    |                              |
|                              |    |   ElderCare")                |    | ✔ Đã báo trung tâm           |
| Nếu ông ổn, hãy bấm          |    |                              |    | ✔ Đã có người nhận           |
| nút Tôi ổn.                  |    | [ GỌI NGƯỜI TIẾP THEO ]      |    | ● Người hỗ trợ đang đến      |
|                              |    |   nền trắng chữ emergency,   |    | ○ Người hỗ trợ đã tới        |
| .--------------------------. |    |   96dp — chỉ Free            |    |                              |
| |                          | |    |                              |    | Ông giữ điện thoại bên       |
| |         TÔI ỔN           | |    | [ HỦY SOS (BẤM NHẦM) ]       |    | người.                       |
| |                          | |    |   viền trắng, 96dp,          |    |                              |
| '--------------------------' |    |   chỉ trong 30 giây          |    | (không nút)                  |
+------------------------------+    +------------------------------+    +------------------------------+
 Nút TÔI ỔN color.safe ≥160dp,       Không SIM: "Không gọi được.         Khi ca WAITING/ESCALATED: tiêu đề
 rộng toàn màn trừ lề 16dp.          Đã báo người thân/trung tâm."       "ĐANG BÁO TRUNG TÂM", bước 1 ●.
 VITALS: "NHỊP TIM CỦA ÔNG           Premium không có nút gọi            NCT không thấy chữ "leo thang".
 ĐANG CAO" / "ÔXY MÁU THẤP".         người tiếp theo.                    Ca đóng → tự về E04.
```
Biến thể phụ (Free, sau hết giờ): **"ĐÃ BÁO NGƯỜI THÂN"** nền `emergency` không nút → khi ACK: nền `safe`, "Chị Bình đã biết và đang đến giúp ông." Xác nhận "Đã hủy cảnh báo" sau khi bấm TÔI ỔN: nền `safe` 3 giây.

**E02 / E03 / E06 / E07** — mẫu **"Danh sách cỡ NCT"**: tiêu đề `type.title` · khung nội dung (E02 câu đồng ý đọc to · E03 danh sách quyền ✔/✘ mỗi dòng 72dp · E06 các mục cài đặt 96dp: KẾT NỐI VÒNG TAY (Premium), NGHE THỬ GIỌNG NÓI, KIỂM TRA QUYỀN, THOÁT · E07 danh sách vòng tìm thấy "ElderCare-0123", mỗi dòng 96dp + trạng thái tìm "Đang tìm…") · một nút chính 96dp ở đáy. E02 có 2 nút: `[ TÔI ĐỒNG Ý ]` (`safe`) trên, `[ Không đồng ý ]` (viền) dưới, cách 32dp.

### 4.2 Chế độ người thân (F)

**F05 — Trang chủ**
```
+------------------------------------+
| ElderCare                   (👤)   |  👤 → F29 Tài khoản (không có thanh dưới)
| ⚠ Bạn có thể không nhận được báo   |  Banner emergencySoft — khi thiếu quyền
|   động. Bấm để khắc phục.        ▸ |
| +--------------------------------+ |
| |▌🔴 NGÃ · Ông Cụ · 09:40         | |  CaseCard Free: emergencySoft, vạch trái emergency
| |▌ 📷📱 Đang báo động · lần 2   ▸ | |
| +--------------------------------+ |
| |▌🧑‍💼 NGÃ · Bà Mẫu · 09:38        | |  CaseCard Premium: primarySoft, vạch trái primary
| |▌ [Đang xử lý · NV Lan]        ▸ | |  (ESCALATED → đổi sang emergency)
| +--------------------------------+ |
| Người cao tuổi                     |
| +--------------------------------+ |
| | (ảnh) Nguyễn Văn Cụ, 78 [FREE] | |  chip neutral
| |  📷 2/2  📱 Máy NCT ●          ▸| |
| +--------------------------------+ |
| | (ảnh) Trần Thị Mẫu, 81         | |
| |  [👑 PREMIUM · đến 03/03/2027] | |  chip premiumSoft
| |  ⌚ Đang đeo  ♥ 72  O₂ 97%      ▸| |
| +--------------------------------+ |
| | (ảnh) Lê Văn Tư, 85 [FREE]     | |
| |  Chưa gắn máy NCT ▸ Quét QR    ▸| |  chip warningSoft → F07
| +--------------------------------+ |
| [ + Thêm người cao tuổi ] [Nhập mã mời] |
+------------------------------------+
  Máy này đã gắn làm máy NCT → dải neutral đầu trang: "Máy này là máy của ông Cụ — giám sát vẫn chạy".
```

**F09 — Trang NCT: Free (trái) vs Premium (phải)**
```
+--------------------------------+   +--------------------------------+
| ‹ Nguyễn Văn Cụ ▾      [FREE]  |   | ‹ Trần Thị Mẫu ▾  [👑 PREMIUM] |
| (ảnh) 78 · Máy NCT ● đã gắn    |   | (ảnh) 81 · Hạn 03/03/2027      |
| [ 📞 Gọi ông ]                 |   | ⚠ Premium hết hạn sau 5 ngày ▸ |  warningSoft, chỉ khi ≤ 7 ngày
| +------------+ +-------------+ |   | [ 📞 Gọi bà ] [ 🩺 Thẻ y tế ]  |
| | 📷 Camera  | | 📊 Sự cố    | |   | +------------+ +-------------+ |
| | 2/2 hđộng  | | 30 ngày: 3  | |   | | ♥ Nhịp tim | | O₂ SpO2     | |  VitalTile realtime
| +------------+ +-------------+ |   | | 72 lần/ph  | | 97 %        | |  type.display 40
| +----------------------------+ |   | | Bình thường| | Bình thường | |  chip trạng thái
| |👑 NÂNG CẤP PREMIUM         | |   | +------------+ +-------------+ |
| | • Vòng tay đo nhịp tim,    | |   | ⌚ Vòng tay: Đang đeo · 80% ▸  |  → F22
| |   SpO2, phát hiện ngã      | |   | 🧑‍💼 Phụ trách: NV Trần Lan     |
| | • Trung tâm xử lý sự cố    | |   |    🩺 CV Lê Hòa                 |
| |   thay bạn 24/7            | |   | 📷 2/2  📊 Sự cố 30 ngày: 1    |
| | [    XEM CÁC GÓI     ]     | |   +--------------------------------+
| +----------------------------+ |   | Lịch sử sự kiện              ▸ |
| Lịch sử sự kiện              ▸ |   | Thống kê sự cố               ▸ |
| Thống kê sự cố               ▸ |   | Hồ sơ sức khỏe               ▸ |
| 🔒 Chỉ số & vòng tay  PREMIUM▸ |   | Báo cáo tuần          (Mới)  ▸ |
| 🔒 Hồ sơ sức khỏe     PREMIUM▸ |   | Chăm sóc tại nhà  còn 1/2    ▸ |
| 🔒 Báo cáo tuần       PREMIUM▸ |   | Gói dịch vụ                  ▸ |
| 🔒 Chăm sóc tại nhà   PREMIUM▸ |   | Người thân · Liên hệ SOS     ▸ |
| Người thân · Liên hệ SOS     ▸ |   | Camera                       ▸ |
| Camera                       ▸ |   | Cài đặt                      ▸ |
| Cài đặt                      ▸ |   +--------------------------------+
+--------------------------------+
  Khối NÂNG CẤP: premiumSoft, viền trái 4 premium, nút ButtonPremium. Mục 🔒 chạm → F19 (không báo lỗi).
  Thẻ sự cố đang mở luôn chen lên trên ô chỉ số (CaseCard). Hết Premium: các ô chỉ số thành 🔒, dữ liệu cũ vẫn giữ.
```

**F15 — Báo động toàn màn** (nền `emergency`, chữ trắng) — Free, và Premium khi **leo thang**
```
+------------------------------------+   Biến thể LEO THANG (Premium):
|  NGÃ                    Lần báo 2  |   - Dòng đầu: "TRUNG TÂM CHƯA NHẬN CA"
|  Nguyễn Văn Cụ · 09:40             |     + "Hãy liên lạc với bà ngay"
|  📷 Camera phòng khách + 📱 Đ.thoại|   - Nút chính: [ TÔI ĐÃ BIẾT ] (dừng chuông,
| +--------------------------------+ |     ca vẫn chờ nhân viên) → F16
| |      [ảnh khoảnh khắc ngã]     | |   - Thêm [📞 Gọi tổng đài]
| +--------------------------------+ |
| [      TÔI ĐANG XỬ LÝ          ]   |   nền trắng, chữ emergency, 64dp
| [📞 Gọi ông] [📞 115] [▶ Camera]    |   nút viền trắng 48dp
| [🖼 Xem ảnh/clip]                   |
+------------------------------------+
  VITALS: thay ảnh bằng "142 lần/phút (cao)" + biểu đồ 10 phút nét trắng.  SOS: "📍 Mở bản đồ" hoặc địa chỉ nhà.
  Biến thể THỬ (FR-08): dải chéo góc "THỬ" vàng.
```

**F16 — Chi tiết sự kiện & tiến trình ca** (Premium; Free dùng cùng khung, thay dòng thời gian bằng khối người xác nhận + nút `[ ĐÓNG SỰ KIỆN ]`)
```
+------------------------------------+
| ‹  Sự cố · Trần Thị Mẫu            |
| [🧑‍💼 Đang xử lý · NV Trần Lan]      |  chip trạng thái ca (§2.2)
| NGÃ · 09:40 · Ca C-0142            |
| 📷 Camera phòng khách + ⌚ Vòng tay |  SourceChip
| +--------------------------------+ |
| |        [ảnh khoảnh khắc ngã]   | |  chạm → xem lớn / clip
| +--------------------------------+ |
| Tiến trình        ● trực tiếp      |  chấm success + chữ khi socket kết nối
| ● 09:40:12 Phát hiện ngã           |  CaseTimeline
| │          (camera, vòng tay)      |
| ● 09:40:42 Bà chưa bấm Tôi ổn      |
| ● 09:40:43 Đã chuyển trung tâm     |
| ● 09:41:05 NV Trần Lan nhận ca     |
| ● 09:41:30 Đã gọi bà: bà nói đau   |  ghi chú NV hiện nguyên văn
| │          hông, tỉnh táo          |
| ◉ 09:43:00 Đã điều đội hỗ trợ Q.3  |  bước hiện tại: chấm to, chữ đậm
| │          · đang đến              |
| ○ Đội tới nơi                      |  bước chưa tới: vòng rỗng, textMuted
| ○ Đóng ca                          |
| [📞 Gọi bà] [📞 Tổng đài] [▶ Camera]|  sticky đáy
+------------------------------------+
  Đóng ca: chip CLOSED + khối kết quả ("Hỗ trợ tại nhà — bà bị bầm hông, đã sơ cứu") ở đầu.
  Mất kết nối realtime: dải neutral "Đang kết nối lại… cập nhật lúc 09:43" (không ẩn dữ liệu cũ).
```

**F19 — Gói dịch vụ** / **F20 — Thanh toán**
```
F19                                          F20
+------------------------------------+       +------------------------------------+
| ‹  Gói dịch vụ · Ông Cụ            |       | ‹  Thanh toán                      |
| Gói hiện tại: [FREE]               |       | Ông Cụ · 👑 Premium 6 tháng        |
|                 Free   👑 Premium  |       | Hạn mới: 03/06/2027                |
| Ngã (điện thoại, camera) ✔   ✔     |       |  (đang Premium: "03/03 + 6 tháng   |
| Vòng tay nhịp tim, SpO2  —   ✔     |       |   = 03/09/2027")                   |
| Trung tâm xử lý sự cố    —   ✔     |       | Số tiền            1.500.000 đ     |  type.title
| SOS gọi            Người thân Tổng đài|    | Chọn cổng thanh toán               |
| Hồ sơ sức khỏe, thẻ y tế —   ✔     |       | ( ) [VNPAY]  Thẻ ATM / QR          |  radio 56dp, logo + chữ
| Báo cáo tuần + chuyên viên — ✔     |       | ( ) [MoMo]   Ví MoMo               |
| Chăm sóc tại nhà   —   2 lượt/tháng|       | [x] Tôi đồng ý: nhân viên trung tâm|
| Chọn thời hạn                      |       |     được xem camera khi có sự cố   |
| +--------+ +--------+ +--------+   |       |     đang mở; mỗi lần xem được ghi  |
| |1 tháng | |6 tháng | |12 tháng|   |       |     lại. Điều khoản ▸              |
| |300.000đ| |1.500k  | |2.700k  |   |       | Đơn có hiệu lực 15 phút.           |
| |        | |ĐỀ XUẤT | |        |   |       | [         THANH TOÁN          ]   |  ButtonPremium, khóa tới khi
| +--------+ +--------+ +--------+   |       +------------------------------------+  chọn cổng + tick
| [   TIẾP TỤC · 6 THÁNG         ]   |       Kết quả (cùng màn, thay nội dung):
+------------------------------------+       ⏳ Đang xác nhận thanh toán… (spinner, "Đừng đóng app")
 PlanCard chọn: viền 2 premium,              ✔ Thành công — Premium đến 03/06/2027 [ VỀ TRANG NCT ]
 nền premiumSoft. Giá từ CMS (FR-83).        ✘ Không thành công — {lý do cổng} [ THỬ LẠI ] [Đổi cổng]
                                             ⌛ Đơn đã hết hạn [ TẠO ĐƠN MỚI ]
```

**F22 — Chỉ số & vòng tay** (Premium)
```
+------------------------------------+
| ‹  Chỉ số · Trần Thị Mẫu           |
| +--------------+ +---------------+ |
| | ♥ NHỊP TIM   | | O₂ SpO2       | |  VitalTile lớn, type.display
| |  72 lần/phút | |  97 %         | |
| | Bình thường  | | Bình thường   | |
| | 09:41:05     | | 09:41:05      | |
| +--------------+ +---------------+ |
| [ Nhịp tim | SpO2 ]                |  SegmentedControl — mỗi lần một biểu đồ
| [ 24 giờ | 7 ngày | 30 ngày ]      |
|  140┤- - - - - - - Ngưỡng 130 - -  |  vạch danger nét đứt + nhãn chữ
|     │      ▲                       |  ▲ = phút vượt ngưỡng
|   80┤~~~~~/\~~~~~~~~~~~~~~~        |  đường series1 2px
|   40┤- - - - - - - Ngưỡng 45  - -  |
|     └───────────────────────────   |
|  [ Xem dạng bảng ]                 |
| +--------------------------------+ |
| | ⌚ Vòng tay EC-0123             | |  thẻ thiết bị
| | [Đang đeo] Pin 80% · đồng bộ   | |
| | 09:41 · Kết nối qua máy của bà | |
| +--------------------------------+ |
+------------------------------------+
  Chưa ghép vòng: EmptyState "Vòng tay chưa được ghép" + hướng dẫn 3 bước trên máy NCT (giữ ⚙ → PIN → Kết nối vòng tay).
  Vòng đang ASSIGNED chưa giao: "Trung tâm đang chuẩn bị vòng tay cho bà".
```

**F27 — Đặt lịch chăm sóc**
```
+------------------------------------+
| ‹  Đặt lịch chăm sóc · Bà Mẫu      |
| +--------------------------------+ |
| | Tháng 12: còn 1/2 lượt miễn phí| |  QuotaMeter: 2 ô, ô đã dùng tô primary
| | [■][□]                         | |
| +--------------------------------+ |
| Ngày *    [ 05/12/2026        📅 ] |  ngày < 24 giờ tới hoặc > 60 ngày bị khóa + lý do
| Buổi *    ( ) Sáng   ( ) Chiều     |
| Dịch vụ * [ Kiểm tra sức khỏe   ▾] |  danh mục CMS (FR-86)
| Địa chỉ * [ 12 Ngõ Demo, Q.3     ] |  điền sẵn địa chỉ NCT, sửa cho lượt này
| Ghi chú   [______________________] |  0/500
| +--------------------------------+ |
| | Bà Mẫu · Thứ Sáu 05/12 · Sáng  | |  tóm tắt primarySoft
| | Lượt miễn phí (còn 0 sau lượt  | |  hết lượt: "Lượt trả phí · 200.000 đ"
| | này)                           | |  + chip premium "Lượt trả phí"
| +--------------------------------+ |
| [          ĐẶT LỊCH            ]   |  hết lượt: [ TIẾP TỤC THANH TOÁN 200.000 đ ]
+------------------------------------+    sticky đáy; dưới nút: "Hủy trước 12 giờ để được hoàn lượt"
```

**Mẫu bố cục dùng chung** cho các màn F còn lại:
- **Danh sách** (F10, F11, F12, F17, F21, F26): thanh tiêu đề (‹, tên, hành động phải) · bộ lọc chip ngang (F17: loại, nguồn, thời gian) · thẻ (dòng 1 `title`, dòng 2 `caption`, chip trạng thái phải, ▸) · nút nổi `+` khi có thêm mới. F26 có QuotaMeter ở đầu; chạm lượt → BottomSheet chi tiết + `[ Hủy lịch ]`. F11 kéo-thả thứ tự có nút ↑↓ thay thế.
- **Form** (F01, F02, F03, F06, F08, F13, F23, F28): nhãn trên ô, `*` bắt buộc, lỗi đỏ dưới ô kèm ⓘ, nút chính sticky đáy. F13 giữ khung v0.2 (Kiểm tra kết nối → ảnh xem trước → tick "không đặt trong phòng tắm" → LƯU). F23 nhóm thông tin có tiêu đề nhóm (bệnh nền, dị ứng, nhóm máu, liên hệ khẩn cấp). F28: nhóm Máy NCT (gỡ máy, đổi PIN), Giám sát (tạm dừng, cho phép xem camera), Thử báo động, Nhật ký truy cập ▸, Xóa hồ sơ (ButtonDanger cuối).
- **Chi tiết** (F14, F24, F25, F29): khối đầu (tên + trạng thái), nhóm thông tin, hành động ở đáy. F14: video 16:9 + "Còn 4:12" + `[ Xem tiếp ]`. F24: nền trắng chữ đen cỡ lớn, nút xoay ngang "Hiển thị cho nhân viên cấp cứu". F25: ô số tuần (§4.3 C06 phần trái, vận động tính **phút/ngày**) + khối "Nhận xét của chuyên viên Lê Hòa" `primarySoft` + khuyến nghị dạng danh sách; báo cáo tự phát hành (R-16): khối nhận xét thay bằng dòng "Chưa có nhận xét của chuyên viên" + chip "Tự phát hành".
- **Đặc biệt:** F04 danh sách kiểm tra ✔/✘ + `[ Thử báo động ]`; F07 khung camera quét vuông + câu hướng dẫn + trạng thái + link "Nhập mã thủ công" (ô 8 ký tự + `[ Gắn ]` — R-22); F18 bộ chọn khoảng thời gian + cột chồng theo **nguồn** (series1..4, §2.4) + bảng tổng theo loại + `[ Xem dạng bảng ]`.

### 4.3 Web CMS (C)

**Khung chung** (menu theo vai trò; thanh trên của Nhân viên có công tắc trực + chuông)
```
+--------------+-------------------------------------------------------------------------+
| ElderCare    | Hàng chờ ca sự cố     [● ĐANG TRỰC ⏻] [🔊] (🔔 2 chờ nhận)  Lan (NV) ▾ |
| CMS          +-------------------------------------------------------------------------+
| NHÂN VIÊN    | ...nội dung...                                                          |
| ▸ Bảng theo  |                                                                         |
|   dõi   C02  |                                                                         |
| ▸ Hàng chờ   |                                                                         |
|   ca (2) C03 |  badge số ca chờ, đỏ khi có ESCALATED                                   |
| ▸ Lịch chăm  |                                                                         |
|   sóc   C07  |                                                                         |
+--------------+-------------------------------------------------------------------------+
  CHUYÊN VIÊN: ▸ Báo cáo tuần chờ nhận xét (C06) · chuông "Yêu cầu tư vấn (n)" trên thanh trên → C04 chế độ tư vấn.
  ADMIN: ▸ Hàng chờ ca (C03, chỉ xem) · Người dùng & NCT (C08) · Gói cước & giao dịch (C09) · Kho vòng tay &
  thiết bị (C10) · Đội hiện trường (C11) · Nhân sự & phân công (C12) · Danh mục (C13) · Cấu hình (C14) ·
  Báo cáo (C15) · Nhật ký (C16).  C05 mở từ liên kết tên NCT (không có mục menu).
```

**C02 — Bảng theo dõi realtime** (Nhân viên)
```
+-------------------------------------------------------------------------------------+
| Bảng theo dõi   [Của tôi (12)] [Tất cả Premium (48)]  🔍 Tìm NCT   Sắp xếp: Mức độ ▾ |
| Lưới ô ▦ | Bảng ☰                             ● trực tiếp · cập nhật 09:41:32        |
| +-------------------+ +-------------------+ +-------------------+ +---------------+ |
| |▌🔴 Trần Thị Mẫu ★ | |▌🟠 Lê Văn Tư      | |  Phạm Thị Hoa ★   | |  Đỗ Văn Ba    | |
| |▌[Ca C-0142 · Đang | |▌♥ 138 ▲ cao      | |  ♥ 72   O₂ 97 %   | |  ♥ —   O₂ —   | |
| |▌ xử lý · Lan]     | |▌O₂ 95 %          | |  [⌚ Đang đeo 80%] | | [⌚ Mất kết nối| |
| |  ♥ 96  O₂ 94 %    | |  [⌚ Đang đeo 60%]| |  📷 2/2           | |   từ 09:12]   | |
| |  [⌚ Đang đeo]     | |  📷 1/1          | |                   | |  📷 1/1       | |
| +-------------------+ +-------------------+ +-------------------+ +---------------+ |
|  thứ tự: có ca mở > chỉ số vượt ngưỡng > mất kết nối/không đeo/pin yếu > bình thường|
+-------------------------------------------------------------------------------------+
  Ô 240 × 140 px; ★ = NCT mình phụ trách; vạch trái màu theo mức + biểu tượng chữ (🔴 "Có ca", 🟠 "Vượt ngưỡng").
  Số đo tabular-nums, ▲▼ = xu hướng + chữ "cao/thấp". Chạm ô → C05. Không nhấp nháy ô khi giá trị đổi.
```

**C03 — Hàng chờ ca sự cố** (Nhân viên; Admin xem không có nút NHẬN)
```
+-------------------------------------------------------------------------------------+
| Hàng chờ ca sự cố   [Chờ nhận (3)] [Đang xử lý (5)] [Đã đóng hôm nay (14)]  [Của tôi ☐]|
| +---------------------------------------------------------------------------------+ |
| | Chờ    | NCT            | Sự cố          | Trạng thái          | Phụ trách | ⚙   | |
| |▌02:47  |▌Lê Văn Tư ★    |▌NGÃ ⌚📱       |▌[‼ Leo thang]        |▌NV Lan   |[NHẬN CA]|  ESCALATED: emergencySoft
| |▌       |▌Q.3 · 85 tuổi  |▌               |▌                     |▌         |     | |  + vạch trái 4px, đứng đầu
| | 00:38  | Phạm Thị Hoa   | SOS 🆘          | [⏳ Chờ nhận]         | NV Minh   |[NHẬN CA]|
| | 00:05  | Đỗ Văn Ba      | CHỈ SỐ ⌚ SpO2 86%| [⏳ Chờ nhận]       | NV Lan    |[NHẬN CA]|  dòng mới: trượt vào + nháy 1 lần
| +---------------------------------------------------------------------------------+ |
| 🔊 Âm báo bật · lặp mỗi 30 giây khi còn ca chờ           [Tắt tiếng 5 phút]         |
+-------------------------------------------------------------------------------------+
  Sắp xếp cố định: ESCALATED trước, rồi thời gian chờ giảm dần. Cột "Chờ" đếm mm:ss; ≥ CFG-18 chữ emergencyText đậm.
  Chưa bật Đang trực: banner warningSoft "Bạn đang nghỉ — bật Đang trực để nhận ca" + nút NHẬN CA khóa (tooltip lý do).
  Tab Đang xử lý: cột "Mở được" viền đỏ khi > CFG-25; cột Trạng thái hiện DISPATCHED/ON_SITE.
```

**C04 — Xử lý ca sự cố** (Nhân viên; Chuyên viên = chế độ tư vấn)
```
+-------------------------------------------------------------------------------------------+
| ‹ Ca C-0142 · Trần Thị Mẫu ★   [🧑‍💼 Đang xử lý · Lan]  Mở 06:12   [Nhờ chuyên viên] [ĐÓNG CA]|
+---------------------------+-------------------------------------+-------------------------+
| NCT                       | Camera phòng khách   ● TRỰC TIẾP    | Tiến trình              |
| 81 · Nữ · Q.3             | +---------------------------------+ | ● 09:40 Phát hiện ngã   |
| 📍 12 Ngõ Demo [Sao chép] | |          [video live]           | | ● 09:41 Lan nhận ca     |
| 📞 Máy NCT  0912 000 001  | +---------------------------------+ | ● 09:41 Gọi bà: đau hông|
|      [Gọi] [Sao chép]     | "Lượt xem được ghi nhật ký"         | ● 09:42 CV Hòa: không   |
| Người thân                | Ảnh sự kiện [▣][▣][▣]               |   cho bà tự đứng dậy    |
|  Bình (con) 0912… [Gọi]   | ♥ 96   O₂ 94 %   30 phút gần nhất   | ◉ 09:43 Điều đội Q.3    |
|  An (cháu)  0913… [Gọi]   | ~~~~~~~/\~~~~~ (biểu đồ nhỏ)        |   [Đã gọi ▸ Đang đến ▸  |
| Thẻ y tế khẩn cấp         |                                     |    Đã tới ▸ Xong]       |
|  Nhóm máu O+ · Dị ứng:    |                                     | +---------------------+ |
|  Penicillin · Bệnh nền:   |                                     | | Ghi tiến trình…     | |
|  Tăng huyết áp            |                                     | | (người thân thấy)   | |
| Hồ sơ sức khỏe đầy đủ ▸   |                                     | +---------------------+ |
| [ Điều đội hiện trường ]  |                                     | [ Ghi ]                 |
+---------------------------+-------------------------------------+-------------------------+
  Modal ĐIỀU ĐỘI: lọc đội RESPONSE theo khu vực NCT, mỗi đội: tên, SĐT [Gọi], trạng thái bận/rảnh → [Xác nhận đã gọi đội].
  Modal ĐÓNG CA: kết quả (radio 6 outcome, bắt buộc) + tóm tắt cho người thân (bắt buộc, 0/500) + [x] Tạo lượt chăm sóc theo dõi.
  Chế độ tư vấn (CV): ẩn ĐÓNG CA/Điều đội/Nhận và **khung camera trực tiếp** (chỉ ảnh sự kiện — R-15); khung ghi đổi thành "Gửi lời khuyên cho nhân viên"; dải primarySoft
  "Bạn đang tư vấn — nhân viên Lan xử lý ca". Ca đóng: toàn trang chỉ đọc + chip CLOSED.
  Không có ca mở: khung camera = "Chỉ xem camera khi ca đang mở" (không hiện nút).
```

**C06 — Báo cáo tuần chờ nhận xét** (Chuyên viên)
```
+---------------------------------+---------------------------------------------------------+
| [Chờ nhận xét (6)][Đã phát hành]| Trần Thị Mẫu · Tuần 24/11–30/11/2026      [DRAFT: Chờ   |
| [NCT phụ trách]  (R-19 → C05)   | Tự phát hành lúc 04/12 07:00 (còn 21 giờ)    nhận xét] |
| ☐ Chỉ của tôi                   | +--------+ +--------+ +--------+ +--------+ +--------+  |
| +-----------------------------+ | |♥ TB 74 | |O₂ TB 96| |Đeo 92% | |Sự cố 1 | |Vượt    |  |
| |▌Trần Thị Mẫu ★  24–30/11    | | |min 52  | |min 89 ▲| |        | |        | |ngưỡng 3|  |
| |▌3 lần vượt ngưỡng          | | |max 128 | |        | |        | |        | |        |  |
| | Lê Văn Tư ★     24–30/11    | | +--------+ +--------+ +--------+ +--------+ +--------+  |
| | Phạm Thị Hoa    24–30/11    | | Vận động: 46 phút/ngày · Sự cố: NGÃ 28/11 (Hỗ trợ từ xa)|
| +-----------------------------+ | [Nhịp tim | SpO2]  biểu đồ 7 ngày dải min–max + ngưỡng   |
|                                 | Nhận xét *                                              |
|                                 | [______________________________________________] 0/2000 |
|                                 | Khuyến nghị                                             |
|                                 | [______________________________________________]        |
|                                 | Đã lưu nháp 09:41                                       |
|                                 | [Tạo lượt chăm sóc]  [Hồ sơ NCT ▸]   [Lưu nháp] [PHÁT HÀNH] |
+---------------------------------+---------------------------------------------------------+
```
  Cột danh sách có "Hạn tự phát hành" (sinh lúc + 72 giờ; chữ `emergencyText` khi còn < 24 giờ). Tab NCT phụ trách = bảng từ `GET /admin/monitor/elders?mine=true`, chạm dòng → C05.

**Mẫu bố cục dùng chung** cho các màn CMS còn lại:
- **Trang danh sách** (C07, C08, C09, C10, C11, C12, C13, C16): thanh công cụ (ô tìm · bộ lọc · nút chính phải) → bảng → phân trang. Hành động theo dòng ở cột cuối (tối đa 2 nút + menu ⋯). C07 có thêm chế độ **lịch tuần** (cột = ngày, ô = lượt, màu chip theo §2.2) bên cạnh bảng; xếp lịch trong Drawer (giờ, người đi từ đội CARE, trạng thái, kết quả). C09 hai tab Gói cước / Giao dịch (cột cổng, purpose, trạng thái, nút "Đánh dấu đã hoàn"). C10 hai tab Vòng tay / Camera. C12 hai tab Nhân sự / Phân công (bảng NCT Premium × chọn NV + CV).
- **Trang chi tiết** (C05): `Descriptions` 2 cột + `Tabs` (Hồ sơ sức khỏe · Chỉ số · Sự cố · Báo cáo tuần · Chăm sóc tại nhà); Admin/NCT Free chỉ thấy tab metadata với dòng "Không có quyền xem dữ liệu sức khỏe".
- **C14 Cấu hình:** bảng CFG (mã, ý nghĩa, giá trị, miền), sửa trong Modal có ô "Lý do thay đổi" bắt buộc + lịch sử.
- **C15 Báo cáo:** hàng ô số `Statistic` (NCT Premium, ca/tuần, thời gian nhận ca trung vị, % leo thang, doanh thu, lượt chăm sóc) · biểu đồ cột chồng sự cố theo nguồn (series1..4) · đường thời gian nhận ca · bảng · nút "Xuất CSV".
- **C01:** form giữa trang (email, mật khẩu), lỗi dưới form, khóa tạm CFG-22/23 hiện giờ mở.
- **Modal** cho mọi thao tác cần lý do / xác nhận / hiện bí mật 1 lần (mật khẩu tạm).

## 5. Component & trạng thái

Mọi component có trạng thái **focus** (viền 2 dp `primary`, lệch 2 dp) cho bàn phím/TalkBack. Cột "Đặc biệt" gồm loading, error, empty, biến thể.

| Component | Default | Pressed / hover | Disabled | Đặc biệt | Dùng ở |
|-----------|---------|-----------------|----------|----------|--------|
| `ButtonPrimary` | nền `primary`, chữ trắng, cao 48 | nền `primaryStrong` | `disabledBg`/`disabledText` + dòng lý do dưới nút | loading: spinner thay chữ, khóa | Mỗi màn ≤ 1 nút chính |
| `ButtonSecondary` | viền `primary` 1.5, chữ `primary` | nền `primarySoft` | viền + chữ `disabledText` | — | |
| `ButtonDanger` | nền `danger`, chữ trắng | nền `#8E1E17` | như trên | — | Xóa, gỡ máy, khóa tài khoản |
| **`ButtonPremium`** | nền `premium`, chữ trắng, biểu tượng 👑 | nền `#4A2580` (11.2:1) | như trên | loading khi tạo đơn | F09, F19, F20 |
| `ElderButton` | cao ≥ 96, `radius.lg`, `type.button` IN HOA; biến thể `safe` / `primaryStrong` / `outline` / `onEmergency` (nền trắng chữ `emergency`) | thu nhỏ 98 % + rung 30 ms | **không dùng** — ẩn thay vì vô hiệu | — | E01–E07 |
| `SosButton` | tròn `emergency`, "SOS" + "GIỮ 3 GIÂY" | giữ: vòng tiến trình trắng 3 s, rung mỗi giây | — | thả sớm: vòng chạy ngược 300 ms | E04 |
| `AlarmScreen` | nền `emergency`, viền nhấp nháy 1 Hz | — | — | biến thể `test` (dải "THỬ"), `escalated` (dòng "TRUNG TÂM CHƯA NHẬN CA"), `center` (nền `primaryStrong`, không nhấp nháy) | E05, F15 |
| `QrPairCode` | QR 240 dp + mã chữ 8 ký tự `XXXX-XXXX` (R-22) + "Mã đổi sau n phút" | — | — | hết hạn: mờ 300 ms rồi mã mới; mất mạng: thay bằng khối chữ | E01 |
| `TextField` | viền `border`, nhãn trên | focus: viền `primary` 2 | nền `surfaceAlt`, chữ `disabledText` | lỗi: viền `danger` 2 + chữ lỗi + ⓘ | |
| `PinInput` | 4 ô 64 (E) / 52 (F) | ô đang nhập viền `primary` | — | rung + "PIN không đúng" | E06, F06, F28 |
| `Chip` trạng thái | nền `*Soft` + chữ `*Text` + biểu tượng | — | — | ở E: chữ đen | Bảng §2.2 |
| **`SourceChip`** | biểu tượng nguồn §2.3 + nhãn ngắn, chữ `text` | — | — | nhiều nguồn: dãy biểu tượng + "Camera + Vòng tay" | F05, F15–F17, C03, C04 |
| **`PremiumBadge`** | chip `premiumSoft` + 👑 + "PREMIUM" (+ "đến dd/mm") | — | — | biến thể `solid` (nền `premium` chữ trắng) ở F19; `FREE` neutral không biểu tượng | F05, F09, F19, C08 |
| **`FeatureLock`** | dòng danh sách: 🔒 + tên mục + PremiumBadge nhỏ + ▸ | pressed nền `surfaceAlt` → F19 | — | biến thể khối (thay nội dung màn): minh họa + 2 lợi ích + `ButtonPremium` "Xem các gói"; hết hạn: "Dữ liệu của bạn vẫn được giữ — gia hạn để xem" | F09, F22–F27 khi NCT Free |
| **`IncidentCaseCard`** | thẻ: loại (đậm) + NCT + giờ + SourceChip + chip trạng thái ca + NV phụ trách + ▸ | pressed nền tối 4 % | — | Free ALERTING: nền `emergencySoft`, vạch trái `emergency`; Premium WAITING/IN_PROGRESS/…: nền `primarySoft`, vạch `primary`; ESCALATED: như Free + "‼"; CLOSED: không còn ở F05 | F05, F09 |
| **`CaseTimeline`** | dọc; mỗi mốc: chấm 12 dp + giờ hh:mm:ss (tabular) + câu | — | — | mốc hiện tại: chấm 16 dp `primary` + chữ đậm; mốc tương lai: vòng rỗng `textMuted`; mốc lỗi (leo thang): chấm `emergency` + "‼"; realtime: mốc mới chèn với nền `primarySoft` mờ dần 2 s; mất socket: dải "Đang kết nối lại" | F16, C04 |
| **`DispatchStepper`** | ngang: Đã gọi ▸ Đang đến ▸ Đã tới ▸ Xong; bước đã qua `primary` | hover bước kế: nền `primarySoft` | bước không kế tiếp: khóa | Hủy điều đội: menu ⋯ → Modal lý do | C04 |
| **`PlanCard`** (bảng giá) | thẻ 1/6/12 tháng: thời hạn, giá (`type.title`), giá/tháng (`caption`) | chọn: viền 2 `premium`, nền `premiumSoft`, ✔ góc | gói bị Admin tắt: không hiện | nhãn "ĐỀ XUẤT" (do Admin đánh dấu); đang Premium: dòng "Hạn mới dd/mm" | F19 |
| **`PlanCompareTable`** | 3 cột: tính năng · Free · Premium; ✔ / — kèm chữ cho trình đọc ("Có", "Không") | — | — | cột gói hiện tại có tiêu đề "Gói hiện tại" | F19 |
| **`PaymentProviderRadio`** | logo + tên cổng + mô tả ngắn, 56 dp | chọn: viền `primary` 2 | cổng bảo trì: mờ + "Tạm không dùng được" | — | F20, F27 |
| **`PaymentResult`** | khối giữa màn: biểu tượng 64 dp + tiêu đề + mô tả + nút | — | — | 4 biến thể: đang xác nhận (spinner), thành công (`success`), thất bại (`danger`), hết hạn (neutral) | F20 |
| **`VitalTile`** (realtime) | nhãn + biểu tượng · giá trị `type.display` tabular + đơn vị · chip trạng thái · giờ đo | pressed → F22 | — | vượt ngưỡng: giá trị `orangeText` + chip orange "Cao"/"Thấp" + ▲▼; mất kết nối: giá trị "—" + chip emergency "Mất kết nối từ 09:12" (giữ giá trị cuối mờ ở dòng phụ); không đeo: "—" + chip warning; cập nhật: **không** nhấp nháy (chỉ đổi số) | F09, F22, C02, C04 |
| **`BandStatusChip`** | Chip §2.2 vòng tay + % pin | — | — | ở E: chữ đen cỡ 24 | E04, F09, F22, C02 |
| **`QuotaMeter`** | "Còn n/m lượt miễn phí tháng X" + m ô vuông (đã dùng: `primary`, còn: viền) | — | — | hết lượt: chữ `warningText` "Đã hết lượt miễn phí — lượt thêm 200.000 đ" | F26, F27 |
| **`DutyToggle`** | công tắc + chữ: tắt = neutral "Nghỉ"; bật = nền `success` chữ trắng "● ĐANG TRỰC" | hover viền `primary` | khi tài khoản không phải STAFF: ẩn | bật lần đầu trong phiên = mở khóa âm thanh trình duyệt + xin quyền thông báo màn hình; tắt khi còn ca của mình: Dialog chặn | Thanh trên CMS (NV) |
| **`CaseQueue`** (hàng chờ có âm thanh) | bảng 48 px/dòng, cột Chờ đếm mm:ss, nút NHẬN CA mỗi dòng | hover dòng `surfaceAlt` | NHẬN CA khóa khi Nghỉ (tooltip) hoặc vai trò Admin (ẩn) | dòng mới: trượt + nháy 1 lần + `case_new`; ESCALATED: nền `emergencySoft` + vạch trái + "‼" + `case_escalated`; người khác nhận: dòng mờ 1 s rồi chuyển tab + toast; tab ẩn: tiêu đề trang "(2) Ca chờ — ElderCare" + thông báo màn hình; `[🔊]` trên thanh: bật / tắt tiếng 5 phút (biểu tượng loa gạch + đếm ngược, tự bật lại) | C03, badge menu |
| `Card` | `surface`, `radius.md`, `elevation.card`, đệm 16 | pressed nền `surfaceAlt` | — | biến thể khẩn cấp (nền `emergencySoft`, vạch trái `emergency`) | |
| `Banner` | `warningSoft` / `emergencySoft` / `premiumSoft` / `neutralSoft` + biểu tượng + chữ + ▸ | pressed tối 4 % | — | — | E04, F05, F09, C03 |
| `Toast` | đáy màn, 3 s; thành công `success`, lỗi `danger`, chữ trắng | — | — | lỗi có "Thử lại" | |
| `Dialog` / `Modal` | `radius.lg`, tiêu đề + nội dung + 2 nút (phụ trái, chính phải) | — | — | nút chính `ButtonDanger` cho hủy/xóa; Modal CMS có ô "Lý do" khi cần | |
| `BottomSheet` | `radius.lg` trên, tay nắm, `elevation.sheet` | — | — | — | Chi tiết lượt chăm sóc, tạm dừng camera |
| `Skeleton` | khối `#E9EDF0` nhấp nháy 1,2 s | — | — | tắt nhấp nháy khi "Giảm chuyển động" | |
| `EmptyState` | minh họa nét đơn `primary` 120 dp + câu + nút | — | — | — | |
| `ErrorState` | biểu tượng mây gạch + câu + `[ Thử lại ]` | — | — | — | |
| `OfflineStrip` | dải `neutralSoft` "Đang chờ mạng" 32 dp (E: 56 dp, chữ 24) ở đáy | — | — | — | E01, E04, E05 |
| `RealtimeIndicator` | chấm `success` + "trực tiếp" + "cập nhật hh:mm:ss" | — | — | mất kết nối: chấm neutral + "Đang kết nối lại…" | F16, F22, C02, C03 |
| `LineChart` | đường `chart.series1` 2 dp, dải min–max, vạch ngưỡng nét đứt có nhãn, trục `textMuted` 12 | chạm/rê: con trỏ dọc + tooltip giá trị + giờ | — | không dữ liệu: "Không có dữ liệu trong khoảng này"; điểm vượt ngưỡng ▲ | F22, C04, C05, C06 — `fl_chart` / `@ant-design/charts` |
| `StackedBarChart` | cột chồng theo nguồn, màu `series1..4` cố định, khe 2 px, chú giải có biểu tượng | rê: tooltip từng đoạn + tổng | — | bộ lọc bỏ nguồn: màu các nguồn còn lại **không đổi** | F18, C15 |
| `AppTable` (CMS) | Ant `Table` size middle, sọc nhẹ | hover dòng `surfaceAlt` | — | dòng nhấn mạnh: nền `emergencySoft` + vạch trái; dòng "của tôi": ★ + nền `primarySoft` | |
| `SecretRevealModal` (CMS) | giá trị mono 20 + "Sao chép" + "Chỉ hiển thị một lần" | — | — | — | Mật khẩu tạm |

## 6. Accessibility

Đáp ứng **NFR-21** (khả dụng) của SRS v1.0; các ngưỡng dưới đây là bản chi tiết của NFR-21.

| Yêu cầu | Chế độ NCT (E) | Chế độ người thân (F) | CMS (C) |
|---------|----------------|-----------------------|---------|
| Tương phản chữ | **≥ 7:1** — chỉ dùng cặp §2.1 đã liệt kê | ≥ 4.5:1 (mọi cặp §2.1 đạt) | ≥ 4.5:1; thành phần phi văn bản (chấm, đường biểu đồ, viền ô chọn) ≥ 3:1 |
| Cỡ chữ tối thiểu | **24sp** | 14sp | 12px chú thích, 14px nội dung; cho phép zoom trình duyệt 200 % không vỡ bố cục chính |
| Vùng chạm | **96dp** nút chính, 64dp nút phụ, ≥ 24dp giữa hai nút | 48dp | 32px (chuột); nút NHẬN CA 32 × 96 px |
| Không chỉ dùng màu | Mọi trạng thái có chữ ("Đang đeo / Mất kết nối"), SOS có chữ, nút có chữ IN HOA | Chip = màu + biểu tượng + chữ; mục khóa có 🔒 + chữ "PREMIUM"; biểu đồ có chú giải, nhãn ngưỡng, điểm vượt ngưỡng bằng hình ▲ | Dòng đỏ luôn có cột trạng thái bằng chữ + "‼"; ★ "của tôi" có tooltip; màu biểu đồ đã kiểm mù màu (§2.4) + chú giải + bảng |
| Giọng nói / âm | Mọi câu đọc bằng TTS tiếng Việt; nút "Nghe lại"; E05 đọc câu hỏi mỗi 10 s | Báo động `alarm.ogg` kèm rung; Premium `priority.ogg` một lần | **Âm báo ca mới luôn đi cùng tín hiệu thị giác** (dòng mới, badge số, tiêu đề tab, thông báo màn hình) — người khiếm thính/tắt loa vẫn thấy; âm báo khác nhau theo mức (mới / leo thang / cập nhật); chỉ tắt tiếng tạm 5 phút, tự bật lại; Admin không có âm ca mới trừ leo thang |
| TalkBack / trình đọc màn hình | Nhãn cho mọi nút; SOS đọc "Nút khẩn cấp, giữ 3 giây"; QR đọc "Mã gắn máy, nhờ người thân quét" | Nhãn biểu tượng, ô nhập có `label`; dòng thời gian F16 là danh sách có thứ tự; mốc mới thông báo qua live region lịch sự | `aria-label` nút chỉ biểu tượng; vùng hàng chờ `aria-live="assertive"` khi có ca mới / leo thang, `polite` cho cập nhật khác; bảng có tiêu đề cột thật |
| Lỗi | Câu nói + chữ to, không mã lỗi | Chữ dưới ô + ⓘ, cuộn tới ô lỗi đầu | Chữ dưới ô (Ant `Form.Item` help); xung đột (CASE_TAKEN, CASE_CLOSED) báo bằng chữ nêu **ai** đã làm |
| Thao tác | Chỉ chạm và giữ; không vuốt, không chạm đúp, không kéo, không nhập liệu | Kéo-thả (F11) có nút ↑↓ thay thế | Dùng được hoàn toàn bằng bàn phím: Tab theo thứ tự đọc; `Enter` trên dòng = mở; NHẬN CA là nút thật (Space/Enter); không có phím tắt một chữ cho thao tác nhận/đóng ca (tránh bấm nhầm) |
| Chuyển động | Chỉ vòng SOS + viền báo động 1 Hz; tôn trọng "Giảm chuyển động" (viền đổi thành viền tĩnh dày 8 dp) | như trên | Dòng mới nháy **1 lần**, không lặp; không ô nhấp nháy theo dữ liệu realtime (tránh mỏi mắt và ngưỡng 3 lần/giây) |
| **Dùng lâu trong ca trực** (CMS) | — | — | Nền `surfaceAlt` thay trắng toàn trang (giảm chói); chữ 14 tối thiểu, độ dày dòng 1.5; mật độ "Vừa" mặc định, cho phép "Gọn" (lưu theo tài khoản); vùng khẩn cấp cố định ở thanh trên (không phải cuộn để thấy ca chờ); số liệu tabular không nhảy; giờ luôn hh:mm:ss tuyệt đối + thời gian chờ tương đối; không modal tự bật đè khi đang gõ ghi chú (ca mới chỉ hiện ở badge + âm) |
| Quyền riêng tư hiển thị | — | — | Admin / NCT Free: các ô sức khỏe hiện "Không có quyền xem" (không để trống gây hiểu nhầm là 0); camera C04 ghi rõ "Lượt xem được ghi nhật ký" |

## 7. Truy vết màn hình → FR

52 màn, khớp hợp đồng CR-02 và FSD v1.0 §3 — không có màn ngoài danh sách. "Wireframe" = có khung ASCII riêng ở §4; còn lại dùng mẫu bố cục.

| Mã | Màn hình | FR | Gói | Thiết kế |
|----|----------|----|-----|----------|
| E01 | Chờ gắn máy | FR-04, FR-02, FR-09 | Cả hai | §4.1 wireframe |
| E02 | NCT đồng ý | FR-04 | Cả hai | §4.1 mẫu Danh sách cỡ NCT |
| E03 | Kiểm tra quyền trên máy NCT | FR-04, FR-08 | Cả hai | §4.1 mẫu Danh sách cỡ NCT |
| E04 | Màn hình chính | FR-09, FR-20, FR-43, FR-53, FR-15, FR-02 | Cả hai (vòng tay: Premium) | §4.1 wireframe |
| E05 | Cảnh báo "Tôi ổn" / SOS / Trung tâm đang xử lý | FR-12, FR-13, FR-20, FR-42, FR-52, FR-53 | Cả hai | §4.1 wireframe (3 biến thể) |
| E06 | Cài đặt có PIN | FR-09, FR-40 | Cả hai | §4.1 mẫu Danh sách cỡ NCT |
| E07 | Kết nối vòng tay | FR-40 | Premium | §4.1 mẫu Danh sách cỡ NCT |
| F01 | Đăng nhập | FR-02, FR-03 | Cả hai | §4.2 mẫu Form |
| F02 | Đăng ký | FR-01 | Cả hai | §4.2 mẫu Form |
| F03 | Đổi mật khẩu | FR-03 | Cả hai | §4.2 mẫu Form |
| F04 | Kiểm tra sẵn sàng | FR-08 | Cả hai | §4.2 mẫu Đặc biệt |
| F05 | Trang chủ (danh sách NCT, nhãn gói) | FR-04, FR-05, FR-08, FR-21, FR-32, FR-56 | Cả hai | §4.2 wireframe |
| F06 | Thêm NCT | FR-04 | Cả hai | §4.2 mẫu Form |
| F07 | Quét QR máy NCT | FR-04 | Cả hai | §4.2 mẫu Đặc biệt |
| F08 | Nhập mã mời | FR-05 | Cả hai | §4.2 mẫu Form |
| F09 | Trang NCT | FR-04, FR-30, FR-32, FR-41, FR-43, FR-56, FR-82 | Cả hai | §4.2 wireframe (Free vs Premium) |
| F10 | Người thân của NCT | FR-05 | Cả hai | §4.2 mẫu Danh sách |
| F11 | Liên hệ SOS | FR-06 | Cả hai | §4.2 mẫu Danh sách |
| F12 | Camera | FR-10, FR-14, FR-15 | Cả hai | §4.2 mẫu Danh sách |
| F13 | Thêm/sửa camera | FR-10 | Cả hai | §4.2 mẫu Form |
| F14 | Xem trực tiếp | FR-16 | Cả hai | §4.2 mẫu Chi tiết |
| F15 | Báo động toàn màn hình | FR-21, FR-22, FR-55, FR-08 | Free; Premium khi leo thang | §4.2 wireframe |
| F16 | Chi tiết sự kiện & tiến trình ca | FR-11, FR-22, FR-23, FR-56 | Cả hai (tiến trình: Premium) | §4.2 wireframe |
| F17 | Lịch sử sự kiện | FR-23 | Cả hai | §4.2 mẫu Danh sách |
| F18 | Thống kê sự cố | FR-24 | Cả hai | §4.2 mẫu Đặc biệt + §2.4 |
| F19 | Gói dịch vụ | FR-30, FR-32 | — | §4.2 wireframe |
| F20 | Thanh toán | FR-31, FR-32 | — | §4.2 wireframe |
| F21 | Lịch sử giao dịch | FR-33 | — | §4.2 mẫu Danh sách |
| F22 | Chỉ số & vòng tay | FR-40, FR-41, FR-43 | Premium | §4.2 wireframe |
| F23 | Hồ sơ sức khỏe | FR-60 | Premium | §4.2 mẫu Form |
| F24 | Thẻ y tế khẩn cấp | FR-61 | Premium | §4.2 mẫu Chi tiết |
| F25 | Báo cáo sức khỏe tuần | FR-62, FR-63 | Premium | §4.2 mẫu Chi tiết |
| F26 | Lịch chăm sóc tại nhà | FR-70, FR-72, FR-73 | Premium | §4.2 mẫu Danh sách |
| F27 | Đặt lịch chăm sóc | FR-70, FR-73, FR-31 | Premium | §4.2 wireframe |
| F28 | Cài đặt NCT | FR-04, FR-07, FR-08, FR-09, FR-15, FR-16, FR-89 | Cả hai | §4.2 mẫu Form |
| F29 | Tài khoản | FR-02, FR-03, FR-07 | Cả hai | §4.2 mẫu Chi tiết |
| C01 | Đăng nhập (3 vai trò) | FR-80, FR-03 | — | §4.3 mẫu C01 |
| C02 | Bảng theo dõi realtime | FR-50, FR-41, FR-43 | Premium | §4.3 wireframe |
| C03 | Hàng chờ ca sự cố | FR-51, FR-55, FR-50 | Premium | §4.3 wireframe |
| C04 | Xử lý ca sự cố | FR-52, FR-53, FR-54, FR-16, FR-61 | Premium | §4.3 wireframe |
| C05 | Hồ sơ NCT Premium | FR-60, FR-61, FR-41, FR-23, FR-62, FR-72 | Premium | §4.3 mẫu Chi tiết |
| C06 | Báo cáo tuần chờ nhận xét | FR-62, FR-63, FR-72 | Premium | §4.3 wireframe |
| C07 | Lịch chăm sóc tại nhà | FR-71, FR-72 | Premium | §4.3 mẫu Danh sách (+ lịch tuần) |
| C08 | Người dùng & hồ sơ NCT | FR-81, FR-03 | — | §4.3 mẫu Danh sách |
| C09 | Gói cước & giao dịch | FR-83, FR-33 | — | §4.3 mẫu Danh sách |
| C10 | Kho vòng tay & thiết bị | FR-84, FR-40 | — | §4.3 mẫu Danh sách |
| C11 | Đội hiện trường | FR-85 | — | §4.3 mẫu Danh sách |
| C12 | Nhân sự CMS & phân công | FR-80, FR-82 | — | §4.3 mẫu Danh sách |
| C13 | Danh mục | FR-86 | — | §4.3 mẫu Danh sách |
| C14 | Cấu hình tham số | FR-87 | — | §4.3 mẫu C14 |
| C15 | Báo cáo thống kê | FR-88 | — | §4.3 mẫu C15 |
| C16 | Nhật ký truy cập | FR-89 | — | §4.3 mẫu Danh sách |

FR chạy nền không có màn riêng, kết quả hiện ở: FR-11 (ảnh/nguồn camera — F16, F17), FR-12 (nguồn điện thoại — E05, F16), FR-32 (hạn gói, nhắc gia hạn — F09, F19, push), FR-42 (E05 biến thể chỉ số), FR-55 (F15 leo thang, C03). Mọi FR-01..FR-89 trong hợp đồng đều có ít nhất một màn.

## 8. Quyết định thiết kế tự chốt & câu hỏi mở

**Tự chốt (cần PO xác nhận khi duyệt CR-02):**
1. Premium = **tím `#5B2D90`**; thêm nhóm **info `#1E56B0`** cho trạng thái "đang đến / đã điều đội".
2. Premium (không leo thang): thông báo ưu tiên mở thẳng **F16**, không qua F15; F15 chỉ cho Free và leo thang (nút "TÔI ĐÃ BIẾT") — **Đã chốt R-20**.
3. E05 biến thể C dùng nền **`primaryStrong`** (không đỏ) để trấn an; NCT không thấy chữ "leo thang".
4. Người thân thấy **nguyên văn ghi chú tiến trình** của nhân viên; lời tư vấn của chuyên viên chỉ hiện "Chuyên viên y tế đã tham gia tư vấn" (nội dung chỉ trong CMS) — vì ghi chú dành cho nhân viên.
5. F05 bỏ thanh điều hướng dưới (chỉ 2 đích: Trang chủ, Tài khoản).
6. Âm báo CMS: 3 âm theo mức; lặp 30 s (ca chờ) / 15 s (leo thang); chỉ cho tắt tiếng tạm 5 phút; công tắc "Đang trực" đồng thời mở khóa âm thanh trình duyệt.
7. Tắt "Đang trực" (hoặc Admin khóa nhân viên) khi còn ca chưa đóng của mình bị chặn: server trả `STAFF_HAS_OPEN_CASES`, CMS hiện Dialog "Bạn còn {n} ca đang xử lý…" — **Đã chốt R-17**.
8. Bảng màu biểu đồ 4 nguồn đã kiểm mù màu (§2.4), gắn cố định với nguồn.

**Câu hỏi mở (đã đóng):**
1. E01 mã dự phòng dưới QR — **Đã chốt R-22**: E01 hiện mã chữ 8 ký tự `XXXX-XXXX`, F07 có "Nhập mã thủ công" (đã vẽ).
2. Lối vào C05 của chuyên viên — **Đã chốt R-19**: tab "NCT phụ trách" trong C06 (`?mine=true`).
3. `VISIT_CANCEL_TOO_LATE` — **Đã chốt R-04**: cho hủy khi người thân bấm "Vẫn hủy" (`acceptForfeit`), lượt vẫn tính / không hoàn tiền.
4. "Vận động" — **Đã chốt R-02**: số phút có vận động (đặc tính `activity` của vòng), hiển thị "phút/ngày".
5. Báo cáo DRAFT khi NCT hết Premium — **Đã chốt R-16**: báo cáo bị hủy; DRAFT quá 72 giờ tự phát hành.
6. Mã NFR khả năng tiếp cận — **Đã chốt R-25**: NFR-21 (khả dụng) của SRS v1.0.

---

## ✅ Checklist
- [x] Bảng phiên bản v1.0 + đoạn "v1.0 so với v0.2"; link Figma cũ kèm ghi chú chưa cập nhật.
- [x] Nguyên tắc thiết kế + design token với giá trị cụ thể (mã màu, sp/dp/px) — tương phản đã tính, không ước lượng; Chế độ NCT ≥ 7:1, còn lại ≥ 4.5:1.
- [x] Token mới: Premium, info, trạng thái ca / sự kiện / điều đội / vòng tay / thanh toán / chăm sóc / báo cáo, nguồn phát hiện, biểu đồ (đã chạy kiểm mù màu), âm báo CMS.
- [x] User flow mermaid cho 9 luồng chính, có nhánh lỗi (mã lỗi khớp hợp đồng).
- [x] Wireframe cho E01, E04, E05 (3 biến thể), F05, F09 (Free vs Premium), F15, F16, F19/F20, F22, F27, C02, C03, C04, C06 + mẫu bố cục cho các màn còn lại.
- [x] Component đủ trạng thái (default / pressed / disabled / đặc biệt / focus), gồm thẻ ca, dòng thời gian, bảng giá, thẻ chỉ số realtime, huy hiệu Premium / khóa tính năng, hàng chờ có âm thanh, công tắc Đang trực.
- [x] Accessibility: bổ sung dùng lâu trong ca trực, âm báo ca mới luôn kèm tín hiệu thị giác, không chỉ dựa vào màu.
- [x] 52 màn truy vết về FR; không có màn thừa; mọi FR có ít nhất một màn.
- [x] Đã xóa khối hướng dẫn / ví dụ của template.
- [x] Áp R-01..R-25: mã chữ E01 + nhập tay F07 (R-22), hủy muộn có xác nhận (R-04), đặt từng lượt ≤ 60 ngày (R-05), tự phát hành / hủy báo cáo (R-16), vận động phút/ngày (R-02), CV không xem camera (R-15), tab NCT phụ trách (R-19); NFR-21 theo SRS v1.0.
- [x] Câu hỏi mở 1–6 đã đóng bằng R-22, R-19, R-04, R-02, R-16, R-25.
