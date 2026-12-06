# LLD — ElderCare

| Phiên bản | v1.1 | Ngày | 2026-12-05 | Trạng thái | DONE — chờ duyệt CR-02 |
|-----------|------|------|------------|-----------|------------------------|

> **v1.0 so với v0.2:** CR-02 đổi phạm vi (D-19..D-38). **Bỏ** toàn bộ bệnh viện/bác sĩ/đặt lịch khám/bệnh án/nhắc thuốc/chỉ số nhập tay/cẩm nang và thiết bị đeo chuẩn của hãng (các collection `doctors`, `doctor_assignments`, `facilities`, `slots`, `appointments`, `external_appointments`, `visits`, `documents`, `vitals`, `thresholds`, `medication_schedules`, `doses`, `articles`, `profile_changes`, `wearables`, `hr_minutes`, `hr_hours`, `codes`, `sessions`, `admins` không còn). **Thêm:** một app Android hai chế độ (NCT không tài khoản / người thân), gắn máy NCT bằng QR hiện trên máy NCT (`pair_codes` + `pollToken`), gói Free/Premium theo hồ sơ NCT với thanh toán VNPay/MoMo qua IPN (`plans`, `subscriptions`, `payments`), vòng tay ElderCare BLE (`bands`, `vitals_minute`, `vitals_hour`), trung tâm theo dõi với ca sự cố/điều đội/ca trực (`incident_cases`, `dispatches`, `field_teams`, `duty_shifts`), CMS 3 vai trò (`cms_users`), phân công (`assignments`), báo cáo tuần (`weekly_reports`), chăm sóc tại nhà (`home_visits`), Socket.IO cho CMS. Enum đổi sang mã tiếng Anh theo hợp đồng CR-02 §6.
>
> Bản này đã áp các chốt **R-01..R-25** (hợp đồng CR-02 §14): vòng nRF52840 với GATT `activity`/`config` (§2.5), `vitals_minute.active`, mã ghép 8 ký tự, TOTP cả 3 vai trò, namespace `/admin` + `/family`, `REPORT_AUTOPUBLISH` (14 job type), `quotaSlot`/`sessionKey` cho lượt chăm sóc, mã lỗi R-18.

> **v1.1 (2026-12-05):** §2 viết lại cho backend **Express 5 + JavaScript chia theo lớp** (HLD ADR-19): cây thư mục, quy tắc gọi
> nhau, Guard → middleware, validate bằng `express-validator`, chống spam bằng `express-rate-limit`. Data model, sequence,
> mã lỗi không đổi.

Căn cứ: Hợp đồng phạm vi CR-02 · [SRS v1.0](../ba/SRS.md) · [HLD v1.0](HLD.md) · [FSD v1.0](../ba/FSD.md) · [techstack](techstack.md) (T-02 đổi sang Express ở v1.1).
**Tên collection / trường / enum ở đây là nguồn sự thật** cho code (Mongoose model, luật validate), [api-spec.md](api-spec.md) và FSD.

## 0. Quy ước

| Hạng mục | Quy ước |
|----------|---------|
| Tên | Collection `snake_case` số nhiều tiếng Anh; trường `camelCase`; giá trị enum **mã tiếng Anh viết hoa** theo hợp đồng CR-02 §6 (`COUNTDOWN`, `WAITING`, `PAID`…) |
| Khóa | `_id: ObjectId` (API trả dạng chuỗi 24 hex, tên trường `id`). Tham chiếu: `<thucThe>Id: ObjectId` |
| Thời gian | Lưu `Date` (UTC). API trao đổi ISO 8601 có múi giờ `+07:00`. Ngày thuần `"YYYY-MM-DD"`, tháng `"YYYY-MM"` — **theo giờ Việt Nam** (`Asia/Ho_Chi_Minh`) khi tính tuần, tháng, hạn mức |
| Tiền | Số nguyên **VND** (không thập phân). VNPay gửi `vnp_Amount = amount × 100` — chỉ quy đổi ở adapter |
| Dấu vết | Mọi collection có `createdAt`, `updatedAt` (Mongoose `timestamps`) — không liệt kê lại trong bảng |
| 🔒 Mã hóa | Trường 🔒 lưu dạng chuỗi `v1:<iv>:<tag>:<ciphertext>` (AES-256-GCM, IV 12 byte ngẫu nhiên mỗi lần ghi), mã hóa/giải mã trong getter/setter Mongoose (`EncryptedString`, `EncryptedJson`). Không truy vấn/đánh chỉ mục được trên trường 🔒 |
| PII | Trường PII (không 🔒) được che khi trả cho người không có quyền xem đầy đủ: SĐT `09x****123` |
| Bí mật | `*Hash` = SHA-256 (token/mã ngẫu nhiên ≥ 128 bit) hoặc argon2id (mật khẩu, PIN). Không bao giờ trả ra API |
| Xóa | Không xóa cứng dữ liệu nghiệp vụ trừ job `PURGE` (FR-07, CFG-07, CFG-17, CFG-24, CFG-26) và TTL index |
| Ký hiệu actor | `{type, id}` với `type` = `USER` (người thân) \| `CMS` (nhân sự CMS) \| `ELDER_DEVICE` \| `SYSTEM` |

## 1. Data model

35 collection, chia theo module của hợp đồng CR-02 §9.

### 1.1 ERD

```mermaid
erDiagram
  users ||--o{ elder_links : "≤10 ACTIVE"
  elders ||--o{ elder_links : "người thân ngang quyền (≤10)"
  elders ||--o| elder_devices : "1 máy ACTIVE"
  elders ||--o{ sos_contacts : "1..5"
  elders ||--o{ invite_codes : ""
  pair_codes }o--o| elders : "gắn khi quét QR"
  elders ||--o{ cameras : "≤4"
  cameras ||--o{ live_sessions : ""
  elders ||--o{ events : ""
  events ||--o{ alarm_deliveries : ""
  events }o--o| incident_cases : "Premium: HANDED_OVER"
  incident_cases ||--o{ dispatches : ""
  field_teams ||--o{ dispatches : ""
  field_teams ||--o{ home_visits : "người đi"
  cms_users ||--o{ incident_cases : "handler / consult"
  cms_users ||--o{ duty_shifts : "STAFF"
  elders ||--o| assignments : "1 ACTIVE"
  cms_users ||--o{ assignments : "staff / specialist"
  elders ||--o| bands : "≤1 ASSIGNED/PAIRED"
  elders ||--o{ vitals_minute : "time-series"
  elders ||--o{ vitals_hour : ""
  plans ||--o{ payments : "SUBSCRIPTION"
  elders ||--o{ payments : ""
  elders ||--o{ subscriptions : "1 ACTIVE"
  subscriptions ||--o{ payments : "paymentIds"
  elders ||--o| health_profiles : ""
  elders ||--o{ weekly_reports : "1 / tuần"
  elders ||--o{ home_visits : ""
  payments ||--o| home_visits : "EXTRA_VISIT"
  catalog_items ||--o{ home_visits : "CARE_SERVICE"
  events ||--o{ files : "ảnh/clip"
```

### 1.2 Tài khoản (module `auth`)

**`users`** — NguoiDung (người thân; JWT claim `role = FAMILY`)

| Trường | Kiểu | Null | Chỉ mục / ràng buộc | Mặc định | Nhạy cảm | Ghi chú |
|--------|------|:----:|---------------------|----------|:--------:|---------|
| phone | string(10) | N | **unique** | | PII | V-PHONE, chuẩn hóa `+84`→`0` |
| fullName | string(100) | N | text idx (CMS tìm) | | PII | V-NAME |
| status | enum | N | idx | `ACTIVE` | | `ACTIVE` \| `LOCKED` \| `PENDING_DELETE` \| `DELETED` |
| passwordHash | string | N | | | Bí mật | argon2id |
| mustChangePassword | bool | N | | false | | true sau khi Admin đặt lại (FR-03) |
| failedLoginCount | int | N | | 0 | | CFG-22 |
| tempLockedUntil | Date | Y | | | | CFG-23 |
| lockReason | string(500) | Y | | | | Admin khóa (FR-81) |
| deleteRequestedAt | Date | Y | | | | FR-07; PURGE sau CFG-24 |
| lastLoginAt | Date | Y | | | | |

**`cms_users`** — NhanSuCMS (FR-80; 1 tài khoản = 1 vai trò, D-31)

| Trường | Kiểu | Null | Chỉ mục / ràng buộc | Mặc định | Nhạy cảm | Ghi chú |
|--------|------|:----:|---------------------|----------|:--------:|---------|
| email | string(100) | N | **unique** (lowercase) | | PII | Tên đăng nhập |
| fullName | string(100) | N | | | PII | |
| phone | string(10) | N | | | PII | Hiện cho người thân khi là "nhân viên phụ trách" (F09) |
| role | enum | N | idx (role, status) | | | `ADMIN` \| `STAFF` \| `SPECIALIST` — **không đổi sau khi tạo** |
| onDuty | bool | N | idx (role, onDuty) | false | | Chỉ ý nghĩa với `STAFF` (FR-50) |
| onDutySince | Date | Y | | | | |
| status | enum | N | | `ACTIVE` | | `ACTIVE` \| `LOCKED` |
| passwordHash | string | N | | | Bí mật | argon2id |
| mustChangePassword | bool | N | | true | | Tạo / đặt lại → mật khẩu tạm |
| totpSecret | 🔒 string | N | | | 🔒 | TOTP 6 số cho **cả 3 vai trò** (R-06) |
| failedLoginCount / tempLockedUntil | int / Date | N / Y | | 0 | | CFG-22/23 |
| lastActiveAt | Date | Y | | | | Phiên CMS hết hạn sau 30 phút không thao tác |
| createdBy | ObjectId | Y | | | | null = tài khoản Admin đầu tiên tạo bằng CLI |

Luôn còn ≥ 1 `ADMIN` `ACTIVE` (`LAST_ADMIN`), không tự khóa chính mình. Khóa `STAFF`/`SPECIALIST` đang có phân công ACTIVE → `VALIDATION_ERROR` "Hãy chuyển phân công trước khi khóa" (`details.elders[]`); khóa `STAFF` đang giữ ca chưa đóng (`handlerId = me`, `isOpen`) → `STAFF_HAS_OPEN_CASES` (R-17; không có chuyển ca ở v1.0).

**`refresh_tokens`** — phiên đăng nhập (thay `sessions`)

| Trường | Kiểu | Null | Chỉ mục | Ghi chú |
|--------|------|:----:|---------|---------|
| ownerType | enum | N | idx (ownerType, ownerId) | `USER` \| `CMS` |
| ownerId | ObjectId | N | | users._id / cms_users._id |
| tokenHash | string | N | **unique** | SHA-256 của refresh token (256 bit, chỉ client giữ) |
| deviceName | string(100) | Y | | |
| lastUsedAt | Date | N | | USER: hết hạn sau 30 ngày không dùng · CMS: 30 phút |
| expiresAt | Date | N | **TTL** | Gia hạn mỗi lần refresh |
| revokedAt | Date | Y | | Đăng xuất / khóa / đặt lại mật khẩu → thu hồi mọi phiên |
| replacedById | ObjectId | Y | | Xoay vòng: dùng lại token đã thay → thu hồi cả chuỗi |

Tối đa 3 phiên hợp lệ / người thân (tạo phiên thứ 4 → thu hồi phiên cũ nhất). JWT access 15 phút mang `sid` = `refresh_tokens._id`.

**`consents`** — DongY

| Trường | Kiểu | Null | Ghi chú |
|--------|------|:----:|---------|
| subjectType / subjectId | enum / ObjectId | N | `USER` \| `ELDER`; idx (subjectType, subjectId, type) |
| type | enum | N | `TERMS` \| `PRIVACY_SENSITIVE` \| `DISCLAIMER` (FR-01) · `GUARDIAN_CONFIRM` (tạo hồ sơ hộ, FR-04) · `ELDER_CONSENT` (E02, FR-04) · `PREMIUM_CENTER_ACCESS` (người thân đồng ý trung tâm xem hồ sơ sức khỏe, chỉ số và **camera trực tiếp khi có ca mở** — D-36; bắt buộc trước lần mua Premium đầu tiên) |
| accepted | bool | N | `ELDER_CONSENT` có thể `false` |
| termsVersion | string(20) | N | Phiên bản điều khoản lúc đồng ý |
| actorUserId | ObjectId | Y | Người thân bấm (thao tác hộ NCT / đồng ý Premium) |
| at | Date | N | |

### 1.3 Hồ sơ NCT & liên kết (module `elders`)

**`elders`** — HoSoNCT

| Trường | Kiểu | Null | Chỉ mục / ràng buộc | Mặc định | Nhạy cảm | Ghi chú |
|--------|------|:----:|---------------------|----------|:--------:|---------|
| fullName | string(100) | N | text idx (CMS tìm) | | PII | V-NAME |
| dateOfBirth | string `YYYY-MM-DD` | N | | | PII | |
| gender | enum | N | | | | `MALE` \| `FEMALE` \| `OTHER` |
| phone | string(10) | Y | | | PII | SĐT máy NCT (nhân viên gọi khi có ca) |
| address | string(255) | N | | | PII | Địa chỉ nhà — đội hiện trường / chăm sóc tới |
| areaId | ObjectId | Y | idx | | | → catalog_items (`AREA`) — gợi ý đội hiện trường cùng khu vực |
| geo | `{lat, lng}` | Y | | | PII | Tùy chọn, người thân ghim trên bản đồ |
| status | enum | N | idx | `CHO_GHEP` | | `CHO_GHEP` \| `CHO_DONG_Y` \| `ACTIVE` \| `PENDING_DELETE` \| `DELETED` (bảng trạng thái SRS FR-04): gắn máy **không** đổi trạng thái; NCT đồng ý → `ACTIVE`, từ chối → `CHO_DONG_Y`; gỡ máy → `CHO_GHEP`; xóa khi còn ca mở → `ELDER_HAS_OPEN_CASE` |
| plan | enum | N | idx (plan, premiumUntil) | `FREE` | | `FREE` \| `PREMIUM` (D-22) |
| premiumUntil | Date | Y | | | | Hết hạn Premium; cộng dồn khi gia hạn (§3) |
| assignedStaffId | ObjectId | Y | idx | | | Sao chép từ `assignments` ACTIVE (đọc nhanh cho C02, "của tôi") |
| assignedSpecialistId | ObjectId | Y | idx | | | như trên |
| liveViewAllowed | bool | N | | false | | Người thân xem camera bất kỳ lúc nào (FR-16); tắt → chỉ khi có sự kiện/ca mở |
| settingsPinHash | string | N | | | Bí mật | argon2id PIN 4 số Cài đặt E06; đồng bộ xuống máy để kiểm tra offline |
| settingsPinVersion | int | N | | 1 | | Tăng khi đổi PIN |
| syncVersion | int | N | | 1 | | Tăng khi bất kỳ dữ liệu trong `GET /elder/me` đổi → máy NCT tải lại |
| deleteRequestedAt / statusBeforeDelete | Date / enum | Y | | | | FR-07, khôi phục |

**`elder_devices`** — MayNCT (máy đã gắn làm máy NCT)

| Trường | Kiểu | Null | Chỉ mục | Ghi chú |
|--------|------|:----:|---------|---------|
| elderId | ObjectId | N | idx; **unique partial** `{status:'ACTIVE'}` | 1 máy ACTIVE / hồ sơ |
| deviceKeyHash | string | N | **unique** | SHA-256 khóa thiết bị 256 bit (`X-Device-Key`) |
| model / appVersion / androidVersion | string | Y | | |
| status | enum | N | | `ACTIVE` \| `REVOKED` |
| boundAt / boundByUserId | Date / ObjectId | N | | Người thân quét QR |
| revokedAt / revokedBy | Date / `{type,id}` | Y | | Người thân gỡ / Admin gỡ / thay máy |
| lastSeenAt | Date | Y | | Cập nhật mỗi request (gộp ghi 1 lần/phút) |
| permissions | object | Y | | `{notification, fullScreen, batteryOpt, dnd, call, location, bluetooth, activity}: bool` (FR-08) |
| fallServiceRunning | bool | Y | | Dịch vụ nền gia tốc kế đang chạy (FR-12) |

**`elder_links`** — LienKet

| Trường | Kiểu | Null | Chỉ mục | Ghi chú |
|--------|------|:----:|---------|---------|
| elderId | ObjectId | N | idx (elderId, status) | |
| userId | ObjectId | N | idx (userId, status); **unique partial** (elderId, userId) `{status:'ACTIVE'}` | |
| status | enum | N | | `ACTIVE` \| `REVOKED` |
| joinedVia | enum | N | | `CREATOR` \| `INVITE` |
| revokedAt / revokedBy | Date / `{type,id}` | Y | | |

≤ 10 link ACTIVE / user (`LINK_LIMIT_RELATIVE`), ≤ 10 / elder (`LINK_LIMIT_ELDER`) — đếm trong transaction. Mọi link ACTIVE ngang quyền (D-16); người thân là link ACTIVE duy nhất không tự rời được (`LAST_RELATIVE`).

**`invite_codes`** — MaMoi (FR-05)

| Trường | Kiểu | Null | Chỉ mục | Ghi chú |
|--------|------|:----:|---------|---------|
| codeHash | string | N | **unique** | SHA-256 của mã 6 số |
| elderId | ObjectId | N | idx | |
| createdBy | ObjectId | N | | |
| expiresAt | Date | N | | now + CFG-21 |
| usedAt / usedBy | Date / ObjectId | Y | | Dùng 1 lần |
| purgeAt | Date | N | **TTL** | createdAt + 24 giờ |

**`pair_codes`** — MaGhep (FR-04, D-21: máy NCT xin mã, người thân quét)

| Trường | Kiểu | Null | Chỉ mục | Nhạy cảm | Ghi chú |
|--------|------|:----:|---------|:--------:|---------|
| codeHash | string | N | **unique** | | SHA-256 của `pairCode` **8 ký tự** chữ in hoa + số (bỏ `0 O 1 I`), cùng mã cho QR `eldercare://bind?c=<pairCode>` và nhập tay F07 (R-22); E01 hiện dạng `XXXX-XXXX`, server bỏ `-`/khoảng trắng và viết hoa trước khi băm. Sinh lại khi trùng |
| pollTokenHash | string | N | **unique** | | SHA-256 của `pollToken` (32 byte) chỉ máy NCT giữ |
| device | object | N | | | `{model, appVersion, androidVersion}` máy xin mã |
| status | enum | N | | | `PENDING` \| `BOUND` \| `EXPIRED` (EXPIRED suy ra khi `expiresAt < now`, không cần ghi) |
| expiresAt | Date | N | | | now + CFG-21 |
| elderId / boundByUserId / boundAt | ObjectId / ObjectId / Date | Y | | | Ghi khi người thân quét |
| deviceId | ObjectId | Y | | | → elder_devices vừa tạo |
| deviceKeyOnce | 🔒 string | Y | | 🔒 | Khóa thiết bị chờ giao cho máy NCT qua lần poll; **xóa** khi máy gọi thành công request `ELDER` đầu tiên |
| ipHash | string | N | idx | | Rate-limit xin mã: ≤ 10 / IP / 10 phút |
| purgeAt | Date | N | **TTL** | | createdAt + 24 giờ |

**`sos_contacts`** — LienHeSOS (FR-06)

| Trường | Kiểu | Null | Chỉ mục | Nhạy cảm | Ghi chú |
|--------|------|:----:|---------|:--------:|---------|
| elderId | ObjectId | N | **unique** (elderId, order) | | |
| order | int 1..5 | N | | | Thứ tự gọi khi SOS gói Free |
| userId | ObjectId | Y | | | Có = người thân trong app (tên/SĐT lấy từ `users`, cập nhật khi user đổi) |
| name | string(100) | N | | PII | |
| phone | string(10) | N | | PII | Không trùng trong cùng hồ sơ |
| relation | string(30) | Y | | | |

Thay toàn bộ danh sách trong 1 transaction (xóa rồi chèn). Gỡ người thân → xóa dòng có `userId` đó và dồn thứ tự; danh sách rỗng → người tạo hồ sơ thành liên hệ số 1 nếu còn link, ngược lại người thân ACTIVE lâu nhất.

### 1.4 Camera & sự kiện (module `cameras`, `events`)

**`cameras`**

| Trường | Kiểu | Null | Chỉ mục / ràng buộc | Mặc định | Nhạy cảm | Ghi chú |
|--------|------|:----:|---------------------|----------|:--------:|---------|
| elderId | ObjectId | N | idx; **unique** (elderId, name) | | | ≤ 4 / elder (`CAM_LIMIT`) |
| name | string(50) | N | | | | Tên vị trí |
| rtspUrl | 🔒 string(255) | N | | | 🔒 | Không chứa mật khẩu |
| rtspKey | string(64) | N | **unique** | | | SHA-256(host:port/path) — `CAM_DUPLICATE` |
| username / password | 🔒 string | Y | | | 🔒 | Không bao giờ trả ra API công khai |
| status | enum | N | idx | `ONLINE` | | `ONLINE` \| `OFFLINE` \| `PAUSED` \| `DISABLED` |
| statusChangedAt | Date | N | | | | FR-14: 1 NOTI / lần chuyển |
| offlineReason | enum | Y | | | | `STREAM` \| `AI_DOWN` |
| lastFrameAt | Date | Y | | | | Từ `POST /internal/camera-status` |
| pausedUntil / pausedBy | Date / ObjectId | Y | | | | FR-15; `PAUSED` + `pausedUntil = null` = đến khi bật lại |
| disabledReason | string(500) | Y | | | | Admin (FR-84) |
| noBathroomConfirmed | bool | N | | | | Bắt buộc true khi lưu |

**`live_sessions`** — PhienXemTrucTiep (FR-16)

| Trường | Kiểu | Null | Chỉ mục | Ghi chú |
|--------|------|:----:|---------|---------|
| cameraId / elderId | ObjectId | N | idx elderId | |
| viewerType / viewerId | enum / ObjectId | N | | `USER` (người thân) \| `CMS` (nhân viên) |
| reason | enum | N | | `SETTING` (`liveViewAllowed`) \| `EVENT` (sự kiện/ca mở — người thân) \| `CASE` (nhân viên xử lý ca, D-36) |
| caseId | ObjectId | Y | | Bắt buộc khi `CASE`; `POST /internal/live-auth` kiểm tra ca **vẫn mở** ở mỗi lần xác thực |
| tokenHash | string | N | **unique** | Token xem trong URL HLS `?t=` |
| expiresAt | Date | N | **TTL** | now + 5 phút (client xin phiên mới để xem tiếp) |

**`events`** — SuKien

| Trường | Kiểu | Null | Chỉ mục / ràng buộc | Mặc định | Nhạy cảm | Ghi chú |
|--------|------|:----:|---------------------|----------|:--------:|---------|
| elderId | ObjectId | N | idx (elderId, detectedAt desc); idx (elderId, type, status) | | | |
| type | enum | N | | | | `FALL` \| `VITALS` \| `SOS` |
| source | enum | N | | | | Nguồn đầu tiên: `CAMERA` \| `PHONE` \| `BAND` \| `BUTTON` |
| sources | array | N | | | | `[{source, at, cameraId?, confidence?, peakG?}]` — gộp mọi nguồn ngã trong CFG-05 (§13 hợp đồng) |
| planAtDetect | enum | N | | | | `FREE` \| `PREMIUM` — quyết định luồng; giữ cho thống kê |
| status | enum | N | idx (status, countdownEndsAt) | | | `COUNTDOWN` \| `CANCELLED_BY_ELDER` \| `ALERTING` \| `ACKNOWLEDGED` \| `RESOLVED` \| `HANDED_OVER` |
| detectedAt | Date | N | | | | Thời điểm thật (gửi bù: lúc phát hiện trên máy, kẹp [now − 24 h, now]) |
| countdownEndsAt | Date | Y | | | | detectedAt + CFG-01 (SOS: không đếm ngược) |
| alertingAt | Date | Y | | | | Hết đếm ngược / SOS |
| cancelledAt | Date | Y | | | | "Tôi ổn" / hủy SOS trong CFG-08 |
| elderOkLateAt | Date | Y | | | | Bấm "Tôi ổn" sau khi đã báo động — ghi nhận, không hủy |
| repeatCount | int | N | | 0 | | Số vòng chuông đã lặp (FR-21) |
| ackAt / ackByUserId | Date / ObjectId | Y | | | | Free: chuyển `ACKNOWLEDGED`. Premium leo thang: người thân xác nhận → dừng chuông, status giữ `HANDED_OVER` |
| resolvedAt / resolvedByUserId | Date / ObjectId | Y | | | | Free (FR-22) |
| outcome | enum | Y | idx | | | Dùng chung enum kết quả ca: `FALSE_ALARM` \| `SUPPORTED_REMOTE` \| `SUPPORTED_ON_SITE` \| `HOSPITAL_TRANSFER` \| `CALLED_115` \| `OTHER` (Premium: chép từ ca khi đóng) |
| resolveNote | 🔒 string(500) | Y | | | 🔒 | Bắt buộc khi `OTHER` |
| caseId | ObjectId | Y | idx | | | Premium: ca sự cố nhận sự kiện |
| noRecipients | bool | N | | false | | Không có thiết bị người thân nào nhận được |
| clientEventId | string(36) | Y | **unique partial** (elderId, clientEventId) | | | UUID máy NCT sinh — chống tạo trùng khi gửi bù |
| media | array | N | | [] | | `[{fileId, kind:'IMAGE'\|'CLIP', cameraId}]` (camera) |
| detail | 🔒 JSON | Y | | | 🔒 | `VITALS`: `{metric:'HR'\|'SPO2', value, direction:'LOW'\|'HIGH', series10m:[{t,v}]}` · `FALL` phone/band: `{peakG, stillSec}` |
| sos | object | Y | | | PII | `{callTarget:'CONTACT'\|'CENTER', calledPhone, location:{lat,lng,accuracyM,at}?, locationUnavailable}` |

**`alarm_deliveries`** — LuotBaoDong

| Trường | Kiểu | Null | Chỉ mục | Ghi chú |
|--------|------|:----:|---------|---------|
| eventId | ObjectId | N | idx | |
| caseId | ObjectId | Y | | Chuông lặp do leo thang (D-29) |
| round | int | N | | 0 = lần đầu, 1.. = lặp |
| recipientType / recipientId | enum / ObjectId | N | | `USER` \| `ELDER_DEVICE` |
| fcmToken | string | N | | |
| status | enum | N | | `SENT` \| `FAILED` |
| error | string(200) | Y | | Mã lỗi FCM |
| purgeAt | Date | N | **TTL** | createdAt + 12 tháng |

Ảnh/clip sự kiện dùng collection `files` (§1.9).

### 1.5 Trung tâm theo dõi (module `incidents`)

**`incident_cases`** — CaSuCo (chỉ NCT Premium, D-28)

| Trường | Kiểu | Null | Chỉ mục / ràng buộc | Nhạy cảm | Ghi chú |
|--------|------|:----:|---------------------|:--------:|---------|
| elderId | ObjectId | N | idx (elderId, createdAt desc); **unique partial** (elderId) `{isOpen:true}` | | ≤ 1 ca mở / NCT — sự kiện mới khi đang có ca mở thì **gắn vào ca đó** |
| isOpen | bool | N | | | true tới khi `CLOSED` |
| eventIds | [ObjectId] | N | | | Sự kiện đầu tiên + sự kiện gắn thêm |
| type | enum | N | | | Loại sự kiện đầu tiên `FALL` \| `VITALS` \| `SOS` |
| sources | [enum] | N | | | Hợp các nguồn (hiển thị hàng chờ) |
| status | enum | N | idx (status, createdAt) | | `WAITING` \| `ESCALATED` \| `IN_PROGRESS` \| `DISPATCHED` \| `ON_SITE` \| `CLOSED` |
| escalatedAt | Date | Y | | | createdAt + CFG-18 nếu chưa ai nhận (FR-55) |
| handlerId | ObjectId | Y | idx (handlerId, isOpen) | | Nhân viên nhận ca (người trước thắng) |
| takenAt | Date | Y | | | |
| consultSpecialistId | ObjectId | Y | idx (consultSpecialistId, isOpen) | | Chuyên viên được nhờ (FR-54); mặc định chuyên viên phụ trách |
| consultRequestedAt | Date | Y | | | |
| familyAck | `{userId, at}` | Y | | | Người thân xác nhận khi leo thang |
| timeline | array | N | | 🔒 (text) | `[{at, kind, by:{type,id,name}, text🔒?, visibleToFamily:bool, refId?}]` — `kind`: `CREATED` \| `EVENT_ATTACHED` \| `ESCALATED` \| `FAMILY_ACK` \| `TAKEN` \| `CALL` \| `NOTE` \| `CONSULT_REQUESTED` \| `ADVICE` \| `DISPATCH` \| `LIVE_VIEW` \| `ELDER_CANCELLED` \| `CLOSED`. `ADVICE` và `LIVE_VIEW` có `visibleToFamily=false` cho phần text (người thân chỉ thấy "Chuyên viên đã tư vấn", "Nhân viên đã xem camera") |
| outcome | enum | Y | idx | | Như `events.outcome` |
| outcomeDetailId | ObjectId | Y | | | → catalog_items (`CASE_OUTCOME`) — lý do chi tiết tùy chọn |
| closeNote | 🔒 string(1000) | Y | 🔒 | | Bắt buộc khi `OTHER` |
| closedAt / closedBy | Date / `{type,id}` | Y | | | `SYSTEM` khi NCT hủy SOS lúc ca còn `WAITING` |
| location | object | Y | PII | | Sao chép từ SOS (cập nhật theo `POST /elder/sos/{id}/location`) |

Giới hạn `timeline` ≤ 200 mục (đủ cho 1 ca); vượt → `VALIDATION_ERROR`.

**`dispatches`** — DieuDoi (FR-53)

| Trường | Kiểu | Null | Chỉ mục | Ghi chú |
|--------|------|:----:|---------|---------|
| caseId | ObjectId | N | idx | |
| elderId | ObjectId | N | | |
| fieldTeamId | ObjectId | N | idx | → field_teams (`RESPONSE` hoặc `CARE`) |
| team | object | N | | Ảnh chụp `{name, phone, type}` lúc điều (đội đổi tên/SĐT sau không ảnh hưởng lịch sử) |
| status | enum | N | | `CALLED` \| `EN_ROUTE` \| `ARRIVED` \| `DONE` \| `CANCELLED` |
| calledAt / enRouteAt / arrivedAt / doneAt / cancelledAt | Date | Y | | Mốc thời gian (báo cáo thời gian tới hiện trường) |
| etaMinutes | int | Y | | Nhân viên ghi theo điện thoại với đội |
| note | string(500) | Y | | |
| createdBy | ObjectId | N | | Nhân viên |

**`field_teams`** — DoiHienTruong (D-32, ngoài hệ thống — không đăng nhập)

| Trường | Kiểu | Null | Ràng buộc | Ghi chú |
|--------|------|:----:|-----------|---------|
| name | string(100) | N | **unique** (collation vi) | |
| phone | string(11) | N | | V-PHONE hoặc số cố định |
| type | enum | N | idx (type, active) | `RESPONSE` \| `CARE` |
| areaIds | [ObjectId] | N | | → catalog_items (`AREA`); rỗng = mọi khu vực |
| note | string(500) | Y | | |
| active | bool | N | | Ẩn khỏi danh sách chọn khi false |

**`duty_shifts`** — CaTruc (FR-50)

| Trường | Kiểu | Null | Chỉ mục | Ghi chú |
|--------|------|:----:|---------|---------|
| cmsUserId | ObjectId | N | idx (cmsUserId, startedAt desc); **unique partial** (cmsUserId) `{endedAt:null}` | 1 ca trực đang mở / nhân viên |
| startedAt | Date | N | | |
| endedAt | Date | Y | | |
| endedReason | enum | Y | | `MANUAL` \| `LOGOUT` \| `LOCKED` \| `SESSION_EXPIRED` |
| casesTaken | int | N | | Đếm khi nhận ca (báo cáo FR-88) |

### 1.6 Vòng tay & chỉ số (module `bands`)

**`bands`** — VongTay (D-26)

| Trường | Kiểu | Null | Chỉ mục / ràng buộc | Mặc định | Ghi chú |
|--------|------|:----:|---------------------|----------|---------|
| code | string(20) | N | **unique** | | Mã thiết bị in trên vòng, khớp đặc tính GATT `deviceCode` (vd `ECB-0007`) |
| status | enum | N | idx | `IN_STOCK` | `IN_STOCK` \| `ASSIGNED` \| `PAIRED` \| `RECOVERED` \| `BROKEN` |
| elderId | ObjectId | Y | **unique partial** `{elderId:{$type:'objectId'}}` | | Có khi `ASSIGNED`/`PAIRED`; null khi thu hồi |
| bleAddress | string(17) | Y | | | MAC BLE ghi khi ghép |
| firmware | string(20) | Y | | | |
| assignedAt / pairedAt / recoveredAt | Date | Y | | | |
| recoverDue | bool | N | | false | Bật khi Premium hết hạn — Admin cần thu hồi (C10 lọc) |
| connection | object | N | | `{state:'DISCONNECTED'}` | `{state:'CONNECTED'\|'DISCONNECTED'\|'NOT_WORN', since, battery, lastDataAt}` — do máy NCT báo; `LOW_BATTERY` là **trạng thái hiển thị suy ra** (§3) |
| alertState | object | N | | {} | `{disconnectedNotifiedAt, notWornNotifiedAt, lowBatteryNotifiedOn:'YYYY-MM-DD'}` — chống NOTI lặp (FR-43) |
| liveWatchUntil | Date | Y | | | Có người đang xem chỉ số realtime → máy NCT gửi `latest` mỗi 5 s |
| history | array | N | | [] | `[{at, action:'ASSIGN'\|'PAIR'\|'RECOVER'\|'BROKEN'\|'RESTOCK', elderId?, by:{type,id}}]` |
| note | string(500) | Y | | | |

**`vitals_minute`** — ChiSoPhut, **time-series collection** (`timeField: t`, `metaField: elderId`, `granularity: minutes`, `expireAfterSeconds` = CFG-17 × 86400 — đổi CFG-17 thì backend chạy `collMod`)

| Trường | Kiểu | Ghi chú |
|--------|------|---------|
| t | Date | Đầu phút |
| elderId | ObjectId | meta |
| hrAvg / hrMin / hrMax | int \| null | Nhịp tim lần/phút (chỉ mẫu hợp lệ, có tiếp xúc da) |
| spo2Avg / spo2Min | int \| null | % |
| worn | float 0–1 | Tỷ lệ mẫu có tiếp xúc da trong phút |
| battery | int 0–100 | |
| active | bool \| null | Phút có vận động (vòng tính từ MPU6050, đặc tính `activity` — R-02); null khi không nhận được |

Ghi bằng `insertMany(ordered:false)`; phút đã có `(elderId, t)` bị bỏ qua (kiểm tra trước khi chèn — time-series không có unique index).

**`vitals_hour`** — ChiSoGio: `elderId`, `hour` (Date đầu giờ), `hrAvg` (trung bình có trọng số theo số phút có dữ liệu), `hrMin`, `hrMax`, `spo2Avg`, `spo2Min`, `wornMinutes`, `activeMinutes` (số phút `active = true`), `minutes` (số phút có dữ liệu), `hrHighMin`, `hrLowMin`, `spo2LowMin` (số phút vượt ngưỡng CFG-12/13). **unique** (elderId, hour). Do job `VITALS_ROLLUP` ghi bằng `$merge` (§4.6). Giữ tới khi xóa hồ sơ.

> Giá trị chỉ số lưu dạng số để vẽ biểu đồ/aggregation — bảo vệ bằng phân quyền (FAM / CMS-H) + mã hóa ổ đĩa (rủi ro đã chấp nhận ở GATE-2). Giá trị chỉ số **trong sự kiện** (`events.detail`) vẫn 🔒.

### 1.7 Gói & thanh toán (module `billing`)

**`plans`** — GoiCuoc (FR-83; giá do Admin đặt — không phải CFG)

| Trường | Kiểu | Null | Ràng buộc | Ghi chú |
|--------|------|:----:|-----------|---------|
| name | string(50) | N | | vd "Premium 6 tháng" |
| months | int | N | ∈ {1, 6, 12}; **unique partial** (months) `{active:true}` | ≤ 1 gói đang bán mỗi thời hạn |
| price | int | N | 1.000–100.000.000 | VND |
| active | bool | N | | Ẩn khỏi app khi false (giao dịch cũ giữ ảnh chụp giá) |
| description | string(500) | Y | | |
| sort | int | N | | |

**`subscriptions`** — DangKyGoi (1 bản ghi / giai đoạn Premium liên tục)

| Trường | Kiểu | Null | Chỉ mục | Ghi chú |
|--------|------|:----:|---------|---------|
| elderId | ObjectId | N | idx; **unique partial** (elderId) `{status:'ACTIVE'}` | |
| status | enum | N | | `ACTIVE` \| `EXPIRED` |
| startAt | Date | N | | Lần kích hoạt đầu của giai đoạn |
| endAt | Date | N | | = `elders.premiumUntil` (cập nhật cùng transaction) |
| paymentIds | [ObjectId] | N | | Mọi lần mua/gia hạn của giai đoạn |
| lastPlanId | ObjectId | N | | |
| expiredAt | Date | Y | | |

**`payments`** — GiaoDich

| Trường | Kiểu | Null | Chỉ mục / ràng buộc | Nhạy cảm | Ghi chú |
|--------|------|:----:|---------------------|:--------:|---------|
| orderCode | string(20) | N | **unique** | | `EC` + `yyMMddHHmmss` + 4 chữ số ngẫu nhiên — `vnp_TxnRef` / MoMo `orderId` + `requestId` |
| elderId | ObjectId | N | idx (elderId, createdAt desc) | | |
| payerUserId | ObjectId | N | idx | | Người thân bấm thanh toán |
| purpose | enum | N | | | `SUBSCRIPTION` \| `EXTRA_VISIT` |
| planId / plan | ObjectId / object | Y | | | `SUBSCRIPTION`: ảnh chụp `{name, months, price}` lúc tạo đơn |
| visitDraft | object | Y | | | `EXTRA_VISIT`: `{serviceId, serviceName, scheduledDate, slot, note🔒}` — lượt chỉ được tạo khi `PAID` |
| visitId | ObjectId | Y | | | Lượt chăm sóc tạo ra sau khi `PAID` |
| provider | enum | N | | | `VNPAY` \| `MOMO` |
| amount | int | N | | | VND — server tính từ `plans.price` / `catalog_items.extra.price`, **không** nhận từ client |
| status | enum | N | idx (status, expiresAt) | | `PENDING` \| `PAID` \| `FAILED` \| `EXPIRED` |
| expiresAt | Date | N | | | now + CFG-31 (truyền cho cổng: `vnp_ExpireDate`, MoMo `orderExpireTime`) |
| payUrl | string(2000) | Y | | | Mở lại khi còn `PENDING` |
| providerTxnId | string(50) | Y | **unique partial** (provider, providerTxnId) | | `vnp_TransactionNo` / MoMo `transId` |
| paidAt | Date | Y | | | |
| failureCode | string(50) | Y | | | Mã cổng (`vnp_ResponseCode`, MoMo `resultCode`) hoặc `PAYMENT_AMOUNT_MISMATCH` / `PAYMENT_EXPIRED` |
| rawIpn | object | Y | | | **Tối thiểu**: `{at, provider, responseCode, transactionStatus, bankCode, payType, amount, lateIpn:bool}` — không lưu chữ ký, không lưu dữ liệu thẻ |
| clientIp | string(45) | N | | | `vnp_IpAddr` |
| refundStatus | enum | N | | | `NONE` \| `REFUNDED_MANUAL` (D-38) |
| refundDue | bool | N | | | true khi hủy lượt trả phí đủ sớm — Admin lọc "cần hoàn" |
| refundMarkedBy / refundMarkedAt / refundNote | ObjectId / Date / string(500) | Y | | | |

### 1.8 Sức khỏe & chăm sóc tại nhà (module `health`, `homecare`)

**`health_profiles`** — HoSoSucKhoe (Premium, FR-60), 1–1 với elders

| Trường | Kiểu | Null | Chỉ mục | Nhạy cảm | Ghi chú |
|--------|------|:----:|---------|:--------:|---------|
| elderId | ObjectId | N | **unique** | | |
| medical | 🔒 JSON | Y | | 🔒 | `{bloodType, heightCm, weightKg, chronicDiseases:[string], allergies:[string], noKnownAllergy, medicationsNote, history, mobility:'INDEPENDENT'\|'ASSISTED'\|'BEDRIDDEN', emergencyNote}` — mã hóa nguyên khối. `medicationsNote` = "thuốc đang dùng" dạng chữ tự do cho thẻ y tế (R-24), **không** có lịch nhắc |
| isComplete | bool | N | | | Đủ `bloodType`, `chronicDiseases` (có thể rỗng), dị ứng (`allergies` hoặc `noKnownAllergy`) — để báo cáo không cần giải mã |
| version | int | N | | | Tăng mỗi lần lưu; `PUT` gửi kèm `version` → sai lệch = `VALIDATION_ERROR` "Hồ sơ vừa được người khác cập nhật" (người thân và chuyên viên cùng sửa) |
| updatedBy | `{type, id}` | N | | | `USER` \| `CMS` (chuyên viên) |

**`weekly_reports`** — BaoCaoTuan (FR-62, FR-63)

| Trường | Kiểu | Null | Chỉ mục / ràng buộc | Nhạy cảm | Ghi chú |
|--------|------|:----:|---------------------|:--------:|---------|
| elderId | ObjectId | N | **unique** (elderId, weekStart) | | Job chạy lại không tạo trùng |
| weekStart / weekEnd | string `YYYY-MM-DD` | N | | | Thứ Hai → Chủ nhật (giờ VN) |
| status | enum | N | idx (status, specialistId) | | `DRAFT` \| `PUBLISHED` \| `CANCELLED` (NCT hết Premium khi còn `DRAFT` — R-16, QT-22) |
| specialistId | ObjectId | Y | | | Chuyên viên phụ trách lúc sinh báo cáo (đổi phân công → chuyển sang người mới nếu còn `DRAFT`) |
| metrics | object | N | | | Số liệu tự tổng hợp (§3.4): `{hr:{avg,min,max}, spo2:{avg,min}, wornHoursPerDay, wornPct, activeMinutesPerDay, activeMinutesByDay:[7], coveragePct, incidents:{FALL,SOS,VITALS,falseAlarm}, breaches:{HR_HIGH,HR_LOW,SPO2_LOW}, outOfRangeMinutes, prev:{hrAvg, spo2Avg, wornHoursPerDay, activeMinutesPerDay}}` |
| flags | [enum] | N | | | `NO_DATA` \| `LOW_WEAR` \| `HR_TREND_UP` \| `SPO2_LOW_TREND` \| `MANY_INCIDENTS` \| `LOW_ACTIVITY` — gợi ý cho chuyên viên |
| comment | 🔒 string(2000) | Y | | 🔒 | Nhận xét chuyên viên — bắt buộc khi chuyên viên phát hành; tự phát hành thì để trống |
| recommendations | 🔒 [string(300)] ≤ 10 | Y | | 🔒 | Khuyến nghị |
| commentedAt / commentedBy | Date / ObjectId | Y | | | |
| publishedAt / publishedBy | Date / ObjectId | Y | | | Sau khi phát hành: khóa sửa (`REPORT_ALREADY_PUBLISHED`); `publishedBy = null` khi hệ thống tự phát hành |
| autoPublished | bool | N | | | `REPORT_AUTOPUBLISH` phát hành sau 72 giờ (R-16) — app/CMS hiện dòng "Chưa có nhận xét của chuyên viên" |
| cancelledAt | Date | Y | | | Hủy do hết Premium (`PREMIUM_EXPIRE`) |
| generatedAt | Date | N | | | |

**`home_visits`** — LichChamSoc (FR-70..73)

| Trường | Kiểu | Null | Chỉ mục / ràng buộc | Nhạy cảm | Ghi chú |
|--------|------|:----:|---------------------|:--------:|---------|
| elderId | ObjectId | N | idx (elderId, scheduledDate desc); idx (elderId, monthKey, origin, paid) | | |
| origin | enum | N | | | `FAMILY` (người thân đặt) \| `CENTER` (nhân viên/chuyên viên tạo — không trừ lượt) |
| centerReason | enum | Y | | | `INCIDENT` \| `REPORT` \| `OTHER` (khi `CENTER`) |
| caseId / reportId | ObjectId | Y | | | Nguồn gốc khi `CENTER` |
| serviceId | ObjectId | N | | | → catalog_items (`CARE_SERVICE`) |
| scheduledDate | string `YYYY-MM-DD` | N | idx (status, scheduledDate) | | Ngày người thân chọn |
| slot | enum | N | | | `MORNING` (08:00–12:00) \| `AFTERNOON` (13:00–17:00) |
| sessionKey | string | Y | **unique partial** (elderId, sessionKey) `{sessionKey:{$exists:true}}` | | `<scheduledDate>:<slot>`; ghi khi tạo, **`$unset` khi `CANCELLED`** → trùng ngày + buổi với lượt chưa hủy = `VISIT_SESSION_DUPLICATE` (R-18) |
| quotaSlot | int 1..CFG-27 | Y | **unique partial** (elderId, monthKey, quotaSlot) `{quotaSlot:{$exists:true}}` | | Chỉ lượt `FAMILY` miễn phí: số thứ tự lượt trong tháng (số nhỏ nhất còn trống). Hủy hoàn lượt → `$unset`; hủy muộn (`quotaForfeited`) → giữ. Index chặn 2 người thân đặt cùng lúc vượt hạn mức |
| monthKey | string `YYYY-MM` | N | | | Tháng của `scheduledDate` — tính hạn mức |
| scheduledAt | Date | Y | | | Giờ cụ thể nhân viên chốt khi xếp lịch |
| fieldTeamId | ObjectId | Y | idx | | Đội `CARE` đi (nhân viên chọn) |
| scheduledBy | ObjectId | Y | | | Nhân viên xếp lịch |
| status | enum | N | | | `REQUESTED` \| `SCHEDULED` \| `IN_PROGRESS` \| `COMPLETED` \| `CANCELLED` |
| paid | bool | N | | false | Lượt trả phí (vượt CFG-27) |
| paymentId | ObjectId | Y | **unique partial** (khác null) | | 1 giao dịch → 1 lượt (IPN idempotent) |
| address | string(255) | N | | PII | Địa chỉ của lượt (mặc định `elders.address`, người thân sửa được cho từng lượt — SRS FR-70) |
| note | 🔒 string(500) | Y | | 🔒 | Ghi chú người thân |
| result | 🔒 JSON | Y | | 🔒 | `{summary, observations, followUp}` — nhân viên ghi khi `COMPLETED` |
| startedAt / completedAt | Date | Y | | | |
| cancelledAt / cancelledBy / cancelCategory / cancelReason | Date / `{type,id}` / enum `FAMILY` \| `CENTER` \| `FAMILY_SIDE` \| `PREMIUM_EXPIRED` \| `ELDER_DELETED` / string(500) | Y | | | |
| quotaForfeited | bool | N | | | Mặc định false. Người thân hủy muộn hơn CFG-29 với `acceptForfeit: true` (R-04) → lượt miễn phí vẫn bị tính (giữ `quotaSlot`) |
| createdBy | `{type, id}` | N | | | |

### 1.9 Quản trị & nền tảng (module `admin`, `config`, `audit`, `jobs`, `notifications`, `files`)

**`assignments`** — PhanCong (D-33, FR-82)

| Trường | Kiểu | Null | Chỉ mục | Ghi chú |
|--------|------|:----:|---------|---------|
| elderId | ObjectId | N | **unique partial** `{status:'ACTIVE'}` | Chỉ NCT `PREMIUM` |
| staffId | ObjectId | N | idx (staffId, status) | `cms_users` role `STAFF`, ACTIVE |
| specialistId | ObjectId | N | idx (specialistId, status) | `cms_users` role `SPECIALIST`, ACTIVE |
| status | enum | N | | `ACTIVE` \| `ENDED` |
| assignedAt / assignedBy | Date / ObjectId | N | | |
| endedAt / endedReason | Date / enum | Y | | `REPLACED` \| `PREMIUM_EXPIRED` \| `ELDER_DELETED` |

Đổi phân công = kết thúc bản ACTIVE (`REPLACED`) + tạo bản mới + cập nhật `elders.assigned*` trong 1 transaction.

**`catalog_items`** — DanhMuc (FR-86)

| Trường | Kiểu | Null | Ràng buộc | Ghi chú |
|--------|------|:----:|-----------|---------|
| kind | enum | N | **unique** (kind, name) collation vi | `CARE_SERVICE` \| `CASE_OUTCOME` \| `AREA` \| `CHRONIC_DISEASE` |
| name | string(100) | N | | |
| extra | object | Y | | `CARE_SERVICE`: `{price (VND / lượt trả thêm), durationMin, description}` · `CASE_OUTCOME`: `{outcome}` (lý do chi tiết thuộc 1 giá trị enum kết quả) · `AREA`: `{district, province}` |
| hidden | bool | N | | Ẩn khỏi danh sách chọn |
| sort | int | N | | |

**`configs`** — CauHinh: `key` (`CFG-01`..`CFG-31`, **unique**), `value` (number; mảng `[min,max]` cho CFG-12; mảng ngày cho CFG-20; chuỗi cho CFG-19; `{weekday, time}` cho CFG-30), `updatedBy`, `updatedAt`. Miền giá trị & mặc định trong mã (`config.defaults.ts`) theo hợp đồng CR-02 §7. Cache RAM, đổi → `elders.syncVersion` không đổi nhưng gửi `SYNC scope=CONFIG` tới mọi máy NCT nếu key thuộc nhóm máy NCT dùng (CFG-01, 08..13, 15, 16, 19).
**`config_history`**: `key`, `oldValue`, `newValue`, `reason` string(500), `byCmsUserId`, `at`.

**`access_logs`** — NhatKyTruyCap (FR-89; chỉ chèn, không có API sửa/xóa)

| Trường | Kiểu | Ghi chú |
|--------|------|---------|
| at | Date | idx (elderId, at desc); idx (actor.id, at desc) |
| actor | `{type:'USER'\|'CMS'\|'ELDER_DEVICE', id, role}` | `role`: `FAMILY` \| `ADMIN` \| `STAFF` \| `SPECIALIST`; `id` = null khi đã ẩn danh (FR-07) |
| action | enum | Xem dữ liệu: `VIEW_HEALTH_PROFILE`, `EDIT_HEALTH_PROFILE`, `VIEW_EMERGENCY_CARD`, `VIEW_VITALS`, `VIEW_EVENT_MEDIA`, `VIEW_WEEKLY_REPORT`, `LIVE_VIEW`, `CASE_VIEW`, `EXPORT_REPORT` · Quản trị: `ADMIN_CMS_USER_CREATE`, `ADMIN_CMS_USER_UPDATE`, `ADMIN_RESET_PASSWORD`, `ADMIN_LOCK_USER`, `ADMIN_UNLOCK_USER`, `ADMIN_REVOKE_LINK`, `ADMIN_REVOKE_DEVICE`, `ADMIN_ASSIGN`, `ADMIN_PLAN_UPDATE`, `ADMIN_REFUND_MARK`, `ADMIN_BAND_ASSIGN`, `ADMIN_BAND_RECOVER`, `ADMIN_DISABLE_CAMERA`, `ADMIN_UPDATE_CONFIG` |
| elderId | ObjectId? | |
| target | `{dataType, id}` | |
| caseId | ObjectId? | Lý do truy cập của NV/CV khi theo ca (§6) |
| channel | enum | `APP` \| `CMS` |
| ip | string | |
| purgeAt | Date | **TTL** = at + CFG-26 tháng |

Gộp xem lặp: cùng actor + action + target trong 5 phút → 1 bản ghi (tránh ghi theo mỗi lần poll chỉ số).

**`jobs`** — hẹn giờ bền vững (ADR-03)

| Trường | Kiểu | Null | Chỉ mục | Ghi chú |
|--------|------|:----:|---------|---------|
| type | enum | N | | `COUNTDOWN_EXPIRE`, `ALARM_REPEAT`, `CASE_ESCALATE`, `CAMERA_CHECK`, `BAND_CHECK`, `AI_HEARTBEAT_CHECK`, `PREMIUM_REMIND`, `PREMIUM_EXPIRE`, `PAYMENT_EXPIRE`, `WEEKLY_REPORT`, `REPORT_AUTOPUBLISH`, `VITALS_ROLLUP`, `PAUSE_RESUME`, `PURGE` (14 loại) |
| runAt | Date | N | idx (status, runAt) | |
| payload | object | N | | Xem bảng dưới |
| dedupeKey | string | Y | **unique partial** `{status:'PENDING'}` | Hủy/thay theo khóa |
| status | enum | N | | `PENDING` \| `RUNNING` \| `DONE` \| `CANCELLED` \| `FAILED` |
| lockedAt | Date | Y | | |
| attempts | int | N | | Tối đa 5; lỗi → runAt += 30 s × attempts |
| lastError | string(500) | Y | | |
| purgeAt | Date | Y | **TTL** | DONE/CANCELLED/FAILED + 7 ngày |

| Job | Tạo bởi | `dedupeKey` / lịch | Payload | Việc làm (handler luôn kiểm tra điều kiện trước — idempotent) |
|-----|---------|--------------------|---------|------------------------|
| `COUNTDOWN_EXPIRE` | sự kiện mới `COUNTDOWN` | `COUNTDOWN:<eventId>` | `{eventId}` | §4.2 |
| `ALARM_REPEAT` | báo động Free / leo thang | `ALARM:<eventId>` | `{eventId, caseId?}` | Gửi lại ALARM nếu chưa ai xác nhận; hẹn lại sau CFG-02 |
| `CASE_ESCALATE` | mở ca | `ESCALATE:<caseId>` | `{caseId}` | §4.4 |
| `CAMERA_CHECK` | cron 1 phút | — | — | `lastFrameAt` cũ hơn CFG-06 → `OFFLINE` + NOTI (FR-14); có lại → `ONLINE` |
| `BAND_CHECK` | cron 1 phút | — | — | FR-43: mất kết nối / không đeo quá CFG-15, pin < CFG-16 (≤ 1 NOTI/ngày) → NOTI người thân + socket `band.status` |
| `AI_HEARTBEAT_CHECK` | cron 1 phút | — | — | Không có `POST /internal/heartbeat` quá 2 phút → mọi camera đang `ONLINE` → `OFFLINE` (`offlineReason = AI_DOWN`), đi tiếp đường NOTI FR-14 |
| `PREMIUM_REMIND` | gia hạn thành công | `PREMIUM_REMIND:<elderId>:<ngày>` | `{elderId, daysBefore}` | Mỗi mốc CFG-20 còn ở tương lai; NOTI `PREMIUM_REMIND` người thân nếu `premiumUntil` chưa đổi |
| `PREMIUM_EXPIRE` | gia hạn thành công | `PREMIUM_EXPIRE:<elderId>` (thay khi gia hạn) | `{elderId}` | §4.9 |
| `PAYMENT_EXPIRE` | tạo đơn | `PAYMENT_EXPIRE:<paymentId>` | `{paymentId}` | Tại `expiresAt` + 2 phút: còn `PENDING` → truy vấn trạng thái ở cổng (`querydr` / MoMo `query`) **trước** (R-09); đã trả → xử lý như IPN; ngược lại → `EXPIRED` (`failureCode PAYMENT_EXPIRED`) |
| `WEEKLY_REPORT` | cron theo CFG-30 | `WEEKLY_REPORT:<elderId>:<weekStart>` (con) | `{weekStart, elderId?}` | Bản cha tạo 1 job con / NCT Premium; con sinh báo cáo §4.8 và hẹn `REPORT_AUTOPUBLISH` |
| `REPORT_AUTOPUBLISH` | sinh báo cáo `DRAFT` | `REPORT_AUTOPUBLISH:<reportId>` | `{reportId}` | Sau 72 giờ: còn `DRAFT` → `PUBLISHED`, `autoPublished = true` + NOTI người thân + cảnh báo Admin (R-16, §4.8); hủy khi chuyên viên phát hành hoặc báo cáo bị hủy |
| `VITALS_ROLLUP` | cron mỗi giờ phút :05 | — | — | §4.6 |
| `PAUSE_RESUME` | tạm dừng có hạn | `PAUSE:<cameraId>` | `{cameraId}` | Hết `pausedUntil` → bật lại + NOTI |
| `PURGE` | cron 03:00 | — | — | Xóa ảnh/clip quá CFG-07, hồ sơ/tài khoản quá CFG-24 (ẩn danh `access_logs`) |

Job định kỳ (cron) do `node-cron` sinh bản ghi `jobs` lúc tới giờ, không lưu chuỗi lặp.

**`push_tokens`** — ThietBiNhanPush

| Trường | Kiểu | Null | Chỉ mục | Ghi chú |
|--------|------|:----:|---------|---------|
| fcmToken | string | N | **unique** (fcmToken, ownerType) | Một app duy nhất (D-20): **cùng một token** có thể vừa thuộc máy NCT vừa thuộc người thân đăng nhập trên máy đó → 2 bản ghi khác `ownerType` |
| ownerType | enum | N | idx (ownerType, ownerId) | `USER` \| `ELDER_DEVICE` |
| ownerId | ObjectId | N | | users._id / elder_devices._id |
| refreshTokenId | ObjectId | Y | | Đăng xuất / thu hồi phiên → xóa token `USER` của phiên |

Mọi push mang `audience` (`ELDER` \| `FAMILY`) để app định tuyến về đúng chế độ (api-spec §5).

**`files`**

| Trường | Kiểu | Null | Ghi chú |
|--------|------|:----:|---------|
| kind | enum | N | `EVENT_IMAGE` \| `EVENT_CLIP` |
| elderId | ObjectId | N | Kiểm tra quyền NCT khi tải (§6) |
| eventId | ObjectId | Y | |
| mime | string | N | Kiểm tra bằng magic bytes |
| sizeBytes | int | N | |
| storagePath | string | N | `/data/files/<yyyy>/<mm>/<uuid>.bin` — nội dung mã hóa AES-256-GCM (IV + tag ở đầu tệp) |
| purgeAt | Date | N | idx — createdAt + CFG-07; job `PURGE` xóa tệp rồi xóa bản ghi |
| uploadedBy | `{type, id}` | N | `SYSTEM` (dịch vụ AI) |

## 2. Phân rã module / class

Backend chia **theo lớp** (ADR-19). Mỗi nhóm nghiệp vụ (cột "Module" ở bảng dưới) là các file cùng tên trong từng lớp.

```
backend/src/
├── app.js · server.js   # tạo app Express, gắn routes, Socket.IO, bật job runner, phục vụ file tĩnh CMS
├── config/              # db.js (kết nối Mongo), env.js (đọc .env), swagger.js (chạy swagger-autogen)
├── routes/              # <nhóm>.routes.js: URL → middleware → controller; admin-<nhóm>.routes.js cho /admin/*;
│                        # internal.routes.js cho /internal/*; index.js gom tất cả dưới /api/v1
├── middlewares/         # auth.js, elderAccess.js, premium.js, healthAccess.js, onDuty.js,
│                        # validate.js, rateLimit.js, errorHandler.js  (§2.2)
├── controllers/         # <nhóm>.controller.js: đọc req, gọi service, trả res — không gọi model
├── services/            # <tên>.service.js: nghiệp vụ (bảng §2.1); payment-gateways/vnpay.js, momo.js
├── models/              # <tên>.model.js: 1 file / collection (35 file, tên theo §1)
├── jobs/                # runner.js (quét 2 s) + handlers/<JOB_TYPE>.js (14 loại, §1.9)
├── socket/              # index.js: Socket.IO namespace /admin, /family (§2.3)
└── utils/               # crypto.js (AES-256-GCM, EncryptedString), time.js (giờ VN), enums.js, AppError.js
```

**Quy tắc** (nhóm giải thích được trong một câu: *request → route → middleware → controller → service → model*):
1. **Chỉ service gọi model.** Controller không `require` model.
2. **Model của nhóm nào chỉ service của nhóm đó dùng** (theo HLD §3.1); nhóm khác gọi qua service — cột "Phụ thuộc" ở §2.1.
3. `require` service dạng `const paymentService = require('../services/payment.service')` rồi gọi `paymentService.create(...)`,
   **không destructure** — để hai service gọi qua lại (ví dụ `event` ↔ `incident`) vẫn chạy.
4. Lỗi nghiệp vụ: service `throw new AppError('CASE_TAKEN', 409)`; Express 5 tự chuyển lỗi của hàm `async` tới
   `errorHandler.js` → envelope `{error:{code,message,details}}`. Không try/catch ở controller. Riêng IPN trả định dạng của cổng.
5. Không có lớp repository: model Mongoose đã đủ (`find`, `create`, `findOneAndUpdate`, session cho transaction).
6. **Swagger:** `npm run swagger` chạy `config/swagger.js` → `swagger-autogen` đọc `routes/` sinh `swagger.json`; `swagger-ui-express`
   phục vụ ở `/api/docs` khi `SWAGGER_ENABLED=true`. Endpoint có body/response quan trọng thêm chú thích `// #swagger.parameters`
   / `// #swagger.responses` ngay trong route. Mâu thuẫn với api-spec → api-spec thắng.

Tên trong bảng §2.1 như `PaymentsService.create` = hàm `create` export từ `services/payment.service.js`.

### 2.1 Service theo module

| Module | Service chính — method public | Phụ thuộc | FR |
|--------|-------------------------------|-----------|----|
| `auth` | `AuthService`: `register(dto, ip)`, `login(phone, pw, device)`, `refresh(token)`, `logout(sid)`, `changePassword(userId, cur, new)`, `revokeAll(ownerType, ownerId)`, `adminResetPassword(userId)` → mật khẩu tạm · `CmsAuthService`: `login(email, pw, totp)`, `refresh`, `logout`, `changePassword` · `DeviceAuthService`: `issueKey()`, `verify(key)` → elder_device · `ConsentsService`: `record(subject, type, accepted, actor)`, `has(subject, type)` | config, audit | FR-01..03, FR-80 |
| `elders` | `EldersService`: `create(userId, dto)`, `update`, `requestDelete` (còn ca mở → `ELDER_HAS_OPEN_CASE`), `restore`, `getForFamily`, `elderSnapshot(elderId)` (dữ liệu `GET /elder/me`), `bumpSync(elderId, scope)` · `PairingService`: `requestCode(deviceInfo, ip)` → `{pairCode, pollToken}`, `poll(pollToken)`, `bind(userId, elderId, pairCode, replace)`, `submitElderConsent`, `revokeDevice(elderId, by)` · `LinksService`: `createInvite`, `joinByCode`, `remove(elderId, userId, by)`, `getAccess(userId, elderId)` → `FAM \| null`, `familyUserIds(elderId)` · `SosContactsService`: `replace(elderId, list)`, `list` · `ElderStatusService`: `current(elderId)` (E04/E05) | auth, notifications, audit | FR-04..09 |
| `cameras` | `CamerasService`: `testConnection(dto)` (ffprobe 15 s → ảnh xem trước), `create/update/remove`, `pause(id, until)`, `resume`, `adminSetDisabled`, `applyStatus(list)`, `listForAi()`, `onCheck()` · `LiveViewService`: `startForFamily(userId, cameraId)`, `startForCase(cmsUser, caseId, cameraId)`, `authorize(token, path)` (MediaMTX) | elders, events, incidents, notifications, audit | FR-10, FR-14..16, FR-84 |
| `events` | `EventsService`: `createFromDevice(device, dto)` (FALL phone/band, VITALS), `createFall(aiDto, files)`, `createSos(device, dto)`, `imOk(eventId)`, `cancelSos`, `updateSosLocation`, `onCountdownExpire(eventId)`, `acknowledge(eventId, userId)`, `resolve(eventId, userId, outcome, note)`, `list`, `get`, `stats(elderId, from, to, groupBy)` · `AlarmService`: `start(event, caseId?)`, `onRepeat(eventId)`, `stop(eventId)` · `MergeService`: `findMergeTarget(elderId, type, at)` (CFG-05) | elders, incidents, jobs, notifications, files, config | FR-11..13, FR-20..24, FR-42 |
| `incidents` | `CasesService`: `openOrAttach(event, session)`, `escalate(caseId)`, `take(cmsUser, caseId)`, `addNote`, `requestConsult(caseId, specialistId?)`, `addAdvice`, `close(cmsUser, caseId, dto)`, `closeBySystem(caseId, reason)`, `listQueue(cmsUser, filter)`, `getForCms(cmsUser, caseId)`, `getForFamily(userId, caseId)` · `DispatchService`: `create(cmsUser, caseId, dto)`, `update(cmsUser, dispatchId, dto)` · `DutyService`: `setOnDuty(cmsUser, on)` (tắt khi còn ca chưa đóng → `STAFF_HAS_OPEN_CASES`, R-17), `endForUser(id, reason)` · `FieldTeamsService`: CRUD, `listActive(type, areaId?)` · `MonitorService`: `board(cmsUser, scope)` (`mine=true` cho SPC — R-19) | events, elders, bands, notifications, audit | FR-50..56, FR-85 |
| `bands` | `BandsService`: `create`, `update`, `assign(bandId, elderId)` (NCT đã có vòng → `BAND_ALREADY_ASSIGNED`), `recover(bandId)`, `pairFromDevice(device, dto)`, `applyStatus(device, dto)`, `onCheck()`, `getForElder` · `VitalsService`: `ingest(device, batch)`, `live(elderId, watcher)`, `series(elderId, metric, from, to, res)`, `rollup()` | elders, notifications, config | FR-40..43, FR-84 |
| `billing` | `PlansService`: `listActive`, CRUD · `PaymentsService`: `create(userId, dto, ip)`, `get`, `listForElder`, `handleVnpayIpn(query)`, `handleMomoIpn(body)`, `handleVnpayReturn(query)`, `applyPaid(payment, gatewayData)`, `expire(paymentId)`, `markRefunded(adminId, paymentId, note)` · `SubscriptionsService`: `extend(elderId, months, paymentId, session)`, `expire(elderId)`, `remind(elderId, days)`, `current(elderId)` · `PaymentGateway` (interface) → `VnpayGateway`, `MomoGateway`: `createPayUrl(payment)`, `verifyIpn(input)` → `{valid, orderCode, amount, success, txnId, code}`, `query(payment)` | elders, homecare, bands, admin (assignments), jobs, notifications | FR-30..33, FR-73, FR-83 |
| `health` | `HealthProfileService`: `get(elderId, viewer)`, `update(elderId, dto, actor)` · `CardService`: `get(elderId)` · `WeeklyReportsService`: `scheduleAll(weekStart)`, `generate(elderId, weekStart)`, `listForFamily`, `listForCms(cmsUser, filter)`, `comment(specialist, id, dto)`, `publish(specialist, id)`, `autoPublish(reportId)`, `cancelDrafts(elderId)` · `HealthAccessService`: `level(cmsUser, elderId)` → `ASSIGNED \| CASE_HANDLER \| CASE_CONSULT \| null` | elders, bands, events, incidents, notifications, audit | FR-60..63 |
| `homecare` | `HomeVisitsService`: `quota(elderId, monthKey)`, `requestByFamily(userId, elderId, dto)`, `createFromPayment(payment, session)`, `createByCenter(cmsUser, elderId, dto)`, `updateByStaff(cmsUser, id, dto)`, `cancelByFamily(userId, id, {reason, acceptForfeit})`, `cancelForElder(elderId, reason)`, `listForElder`, `listForCms(filter)`, `services()` | elders, billing (giá), catalog, notifications | FR-70..73 |
| `admin` | `CmsUsersService` (CRUD, khóa, đặt lại mật khẩu) · `AdminUsersService` · `AdminEldersService` (chỉ metadata) · `AssignmentsService`: `assign(elderId, staffId, specialistId, by)`, `endForElder(elderId, reason)` · `CatalogService` · `ReportsService` (FR-88, CSV) | mọi module (qua service) | FR-81, 82, 84..86, 88 |
| `config` | `ConfigService`: `get(key)`, `getAll()`, `updateMany(items, reason, by)` — cache RAM | — | FR-87 |
| `audit` | `AuditService`: `log(actor, action, target, ctx)`, `search(filter)`, `forElder(elderId, days)` | — | FR-89 |
| `jobs` | `JobsService`: `schedule(type, runAt, payload, dedupeKey?)`, `cancel(dedupeKey)`, `reschedule` · `jobs/runner.js` (quét 2 s, `setInterval`) · `JobHandlers` registry `type → handler` | — | — |
| `notifications` | `PushService`: `alarm(recipients, data)`, `noti(recipients, category, data)`, `toElder(deviceId, kind, data)` (`kind` theo api-spec §5, gồm `LIVE_WATCH`), `registerToken`, `removeToken` · `socket/index.js` export `emitToCms(room, event, payload)` (`/admin`), `emitToFamily(caseId, payload)` (`/family`) | firebase-admin, socket.io | FR-21, FR-56 |
| `files` | `FilesService`: `save(stream, meta)` (mã hóa), `openDecrypted(fileId, viewer)`, `delete` | — | FR-11, FR-23 |

### 2.2 Middleware phân quyền (`middlewares/`)

Gắn theo thứ tự trên route, ví dụ:
`router.get('/elders/:id/vitals', requireUser, requireElderAccess, requirePremium, vitalsController.series)`.

| Middleware | Áp dụng | Logic | Lỗi |
|-------------------|---------|-------|-----|
| `requireUser` | Kiểu `USER` | JWT access hợp lệ, `role = FAMILY`, `users.status = ACTIVE`; `mustChangePassword` → chỉ cho change-password/logout/`GET /me` | `UNAUTHENTICATED`, `PASSWORD_CHANGE_REQUIRED` |
| `requireCms` | `/admin/*` (trừ login/refresh) | JWT `scope = cms`, claim `role`; `cms_users.status = ACTIVE`; `lastActiveAt` ≤ 30 phút (gia hạn mỗi request, gộp ghi 1 lần/phút) | `UNAUTHENTICATED`, `PASSWORD_CHANGE_REQUIRED` |
| `requireCmsRole('STAFF', …)` | endpoint CMS | claim `role` thuộc danh sách | `FORBIDDEN` |
| `requireDevice` | `/elder/*` (trừ pair-codes) | `X-Device-Key` → SHA-256 → `elder_devices` `ACTIVE`; gắn `req.device`, `req.elderId`; lần đầu thành công → xóa `pair_codes.deviceKeyOnce` | `DEVICE_REVOKED` (401) |
| `requireServiceToken` | `/internal/*` | `X-Service-Token` so sánh hằng thời gian | `UNAUTHENTICATED` |
| `requireElderAccess` | quyền `FAM` | `LinksService.getAccess(userId, elderId)` (cache 30 s); id lấy từ `:id` hoặc tra từ tài nguyên con (camera, event, case, payment, report, visit) | `NOT_FOUND` (không lộ sự tồn tại) |
| `requirePremium` | endpoint chỉ Premium (vòng tay, chỉ số, hồ sơ sức khỏe, thẻ y tế, báo cáo, chăm sóc tại nhà, mọi `/elder/vitals`, `/elder/band*`) | `elders.plan = PREMIUM`. Về Free: khóa cả **đọc** mục Premium, dữ liệu giữ nguyên, mở lại khi gia hạn (hợp đồng §4). **Không** áp dụng cho `GET /cases/{id}`, sự kiện, gói & giao dịch (ca mở vẫn xử lý tới khi đóng; người thân phải mua được gói) | `PREMIUM_REQUIRED` (403, `details.elderId`) |
| `requireHealthAccess` | quyền `CMS-H` | `HealthAccessService.level(cmsUser, elderId) ≠ null` (§6); gắn `req.healthAccess` để ghi `access_logs` (kèm `caseId` khi theo ca). Không cache phần theo ca (ca đóng → mất quyền ngay) | `NOT_FOUND` |
| `requireOnDuty` | `POST /admin/cases/{id}/take` | `cms_users.onDuty = true` | `NOT_ON_DUTY` (409) |
| *(không có middleware)* | 2 endpoint IPN | Xác minh chữ ký trong `PaymentsService` vì mỗi cổng cần **định dạng trả lời riêng** (api-spec §3.6) — middleware chung sẽ trả envelope sai | — |

### 2.3 Realtime gateway (Socket.IO)

`socket/index.js` (`socket.io` gắn vào HTTP server của Express), engine path `/api/v1/admin/ws`. Hai namespace (R-07): `/admin` cho CMS (JWT CMS trong `auth.token` lúc handshake) và `/family` cho màn tiến trình ca F16 (JWT người thân); namespace gốc `/` từ chối kết nối. Mất socket → app poll `GET /cases/{id}`. Phòng (room) và sự kiện: api-spec §4. Socket không giữ trạng thái nghiệp vụ; client nối lại → gọi REST lấy lại danh sách (sự kiện socket không phát lại).

### 2.4 Dịch vụ `ai` (Python) và app Flutter

**`ai`** — `main.py` (vòng đời), `config_sync.py` (`GET /internal/cameras` mỗi 30 s), `camera_worker.py` (1 luồng/camera: RTSP → 5 fps, ring buffer 10 s), `detector.py` (YOLO26-pose batch GPU), `fall_rules.py` (đứng/ngồi → ngã: tốc độ hạ tâm thân + trục thân gần ngang + nằm ≥ CFG-04 s; độ tin cậy ≥ CFG-03), `clip_writer.py` (5 s trước + 5 s sau → MP4 H.264), `reporter.py` (`POST /internal/fall-events`, `POST /internal/camera-status` mỗi 30 s, `POST /internal/heartbeat` mỗi 30 s, retry). Có `test_fall_rules.py` chạy trên keypoints ghi sẵn.

**App Flutter (1 app, D-20)** — `lib/elder_mode/` (E01–E07) và `lib/family_mode/` (F01–F29) dùng chung `lib/core/` (API client, push router theo `audience`). Chế độ NCT chạy **foreground service** khi máy đã gắn: `FallDetector` (gia tốc kế: đỉnh > CFG-09 rồi bất động CFG-10), `BandLink` (BLE GATT §12 hợp đồng: Heart Rate `0x180D`, Pulse Oximeter `0x1822`, Battery `0x180F`, dịch vụ riêng: `deviceCode`, `wornState`, `fallAlert`, `activity`, `config` — §2.5; mỗi lần kết nối ghi `config` CFG-09/10 trước khi bật notify), `VitalsAggregator` (gộp theo phút + đánh giá ngưỡng CFG-11..13 cục bộ), `Outbox` (hàng đợi offline). Lưu trữ: `flutter_secure_storage` cho `deviceKey`, `pollToken`, refresh token người thân; SQLite mã hóa `sqflite_sqlcipher` (khóa trong secure storage) cho `elderSnapshot` (`GET /elder/me`), `outbox` (sự kiện, SOS, "Tôi ổn", lô chỉ số ≤ 24 giờ, trạng thái vòng), `vitalsBuffer`. Người thân đăng nhập trên máy NCT: dịch vụ nền Chế độ NCT vẫn chạy; **không** đăng ký push token `USER`; tự đăng xuất sau 10 phút không thao tác hoặc khi đóng app → về Chế độ NCT (D-20, R-23).

### 2.5 GATT vòng tay ElderCare — UUID & định dạng (R-01..R-03)

Firmware nRF52840 (Adafruit nRF52 core + Bluefruit). Dịch vụ chuẩn theo Bluetooth SIG: Heart Rate `0x180D`/`0x2A37` (cờ tiếp xúc da), Pulse Oximeter `0x1822`/`0x2A5F`, Battery `0x180F`/`0x2A19`. Dịch vụ riêng, số nguyên **little-endian**:

| Đặc tính | UUID 128-bit | Thuộc tính | Định dạng |
|----------|--------------|-----------|-----------|
| (dịch vụ ElderCare) | `4ec10001-1a2b-4c3d-9e8f-0c1d2e3f4a5b` | — | Quảng bá trong gói advertising để app lọc khi quét (E07) |
| `deviceCode` | `4ec10002-1a2b-4c3d-9e8f-0c1d2e3f4a5b` | read | UTF-8 ≤ 20 byte, vd `ECB-0007` = `bands.code` |
| `wornState` | `4ec10003-1a2b-4c3d-9e8f-0c1d2e3f4a5b` | read, notify | `uint8`: 0 không đeo · 1 đang đeo (MAX30102 phát hiện tiếp xúc da) |
| `fallAlert` | `4ec10004-1a2b-4c3d-9e8f-0c1d2e3f4a5b` | notify | `uint16 peakCentiG` + `uint8 stillSec` (gửi 1 lần khi xác nhận ngã) |
| `activity` | `4ec10005-1a2b-4c3d-9e8f-0c1d2e3f4a5b` | notify (mỗi phút) | `uint8`: 1 phút vừa qua có vận động · 0 không (R-02) → `vitals_minute.active` |
| `config` | `4ec10006-1a2b-4c3d-9e8f-0c1d2e3f4a5b` | write (có phản hồi) | `uint16 fallCentiG` (CFG-09 × 100, 150–400) + `uint8 stillSec` (CFG-10, 5–30); máy NCT ghi **mỗi lần kết nối** và khi nhận `SYNC scope=CONFIG` (R-03). Vòng lưu RAM; mất nguồn → dùng mặc định 2,5 g / 10 s tới lần ghi kế tiếp |

Vòng chỉ gửi mẫu/phút qua notify, không lưu lịch sử; máy NCT gộp theo phút (`VitalsAggregator`) và đệm offline 24 giờ.

## 3. Ánh xạ màn hình ↔ dữ liệu (các phép tính dùng chung)

Chi tiết từng màn hình nằm ở FSD; LLD chốt **nguồn dữ liệu** và **giá trị tính** để app/CMS ra cùng kết quả.

### 3.1 Màn hình → API → collection

| Màn hình | API chính (số thứ tự ở api-spec §2) | Collection |
|----------|-------------------------------------|-----------|
| E01 Chờ gắn máy | #45 xin mã, #46 poll 3 s/lần, xin mã mới khi hết CFG-21 | pair_codes |
| E02 NCT đồng ý · E03 Kiểm tra quyền | #48, #49 | consents, elder_devices |
| E04 Màn hình chính · E05 Cảnh báo | #47 (khi mở + push `SYNC`), #59 (khi mở + push `STATUS`), #51–#55 | elders, sos_contacts, events, incident_cases, dispatches, bands |
| E06 Cài đặt có PIN · E07 Kết nối vòng tay | PIN kiểm tra offline bằng `settingsPinHash`; #58, #57 | elders, bands |
| F01–F03, F29 | #2–#9 | users, refresh_tokens, consents |
| F04 Kiểm tra sẵn sàng | #11, #22, #14 (`device.permissions`) | elder_devices |
| F05 Trang chủ · F06 Thêm NCT | #12, #13 | elders, elder_links |
| F07 Quét QR · F08 Nhập mã mời | #18, #25 | pair_codes, elder_devices, invite_codes |
| F09 Trang NCT | #14, #61, #68, #69 (Premium), #43 khi có ca mở | elders, bands, vitals_minute, assignments, cms_users |
| F10 Người thân · F11 Liên hệ SOS | #23, #24, #26, #27, #28 | elder_links, sos_contacts |
| F12–F14 Camera, xem trực tiếp | #30–#37 | cameras, live_sessions |
| F15 Báo động · F16 Chi tiết & tiến trình ca | #39–#41, #43, #44, socket `/family` | events, incident_cases, dispatches, files |
| F17 Lịch sử · F18 Thống kê | #38, #42 | events |
| F19–F21 Gói, thanh toán, giao dịch | #60–#64 | plans, subscriptions, payments |
| F22 Chỉ số & vòng tay | #68–#70 | bands, vitals_minute, vitals_hour |
| F23 Hồ sơ sức khỏe · F24 Thẻ y tế | #71–#73 | health_profiles, sos_contacts |
| F25 Báo cáo tuần | #74, #75 | weekly_reports |
| F26 Lịch chăm sóc · F27 Đặt lịch | #76–#80, #62 (lượt trả thêm) | home_visits, catalog_items, payments |
| F28 Cài đặt NCT | #15, #19–#21, #16, #17 | elders, elder_devices |
| C01 Đăng nhập | #81–#85 | cms_users, refresh_tokens |
| C02 Bảng theo dõi | #86, #88, socket `vitals.tick`, `band.status`, `elder.status` | elders, bands, vitals_minute, incident_cases, duty_shifts |
| C03 Hàng chờ · C04 Xử lý ca | #89–#99, socket `case.*` | incident_cases, dispatches, field_teams, live_sessions |
| C05 Hồ sơ NCT Premium | #99–#102, #104, #107 | health_profiles, vitals_*, events, weekly_reports, home_visits |
| C06 Báo cáo chờ nhận xét | #103–#106 | weekly_reports |
| C07 Lịch chăm sóc | #107–#109, #135 | home_visits, field_teams |
| C08 Người dùng & hồ sơ NCT | #114–#121 | users, elders, elder_links, elder_devices, assignments |
| C09 Gói cước & giao dịch | #122–#127 | plans, payments, subscriptions |
| C10 Kho vòng & thiết bị | #128–#134 | bands, cameras |
| C11 Đội hiện trường · C13 Danh mục | #135–#140 | field_teams, catalog_items |
| C12 Nhân sự & phân công | #110–#113, #121 | cms_users, assignments |
| C14 Cấu hình · C15 Báo cáo · C16 Nhật ký | #141–#146 | configs, config_history, access_logs, mọi collection (đọc) |

### 3.2 Giá trị tính dùng chung

| Giá trị | Công thức / nguồn | Nơi dùng |
|---------|-------------------|----------|
| Tuổi | năm hiện tại − năm `dateOfBirth`, trừ 1 nếu chưa tới sinh nhật | F05, F24, C02, C05 |
| SĐT che | `phone[0..2] + '****' + phone[7..9]` | F10, C08 |
| Nhãn gói (`ElderSummary.plan`) | `plan`; `premiumDaysLeft = ceil((premiumUntil − now) / 1 ngày)` khi `PREMIUM`; `renewSoon = premiumDaysLeft ≤ max(CFG-20)` | F05, F09, F19 |
| `premiumUntil` sau khi trả tiền | `base = max(now, premiumUntil ?? now)`; `newUntil = addMonths(base, plan.months)` theo lịch giờ VN (ngày 31 → ngày cuối tháng đích). Mua khi còn hạn = **cộng dồn** (D-25) | FR-32, §4.5 |
| Hạn mức lượt chăm sóc tháng | `used(m) = count(home_visits {elderId, monthKey:m, quotaSlot:{$exists:true}})` (= lượt `FAMILY` miễn phí chưa hủy hoặc hủy muộn `quotaForfeited` — QT-32); `remaining = max(0, CFG-27 − used)`. Đặt lượt miễn phí: chọn `quotaSlot` nhỏ nhất còn trống ≤ CFG-27, chèn; trùng khóa → thử số kế tiếp, hết số → `VISIT_QUOTA_EXCEEDED`. Lượt `CENTER` và lượt trả phí không có `quotaSlot` | F26, F27, FR-73 |
| Hạn đặt / hạn hủy lượt | `slotStart = scheduledDate + (MORNING 08:00 \| AFTERNOON 13:00)`; đặt được khi `slotStart − now ≥ CFG-28`, `scheduledDate ≤ hôm nay + 60 ngày` (R-05) và `slotStart < premiumUntil`; trùng ngày + buổi → `VISIT_SESSION_DUPLICATE`; hủy giữ lượt khi `slotStart − now ≥ CFG-29` | FR-70, FR-72 |
| Giá lượt trả thêm | `catalog_items(CARE_SERVICE).extra.price` của dịch vụ chọn | F27, `VISIT_QUOTA_EXCEEDED.details.price` |
| Trạng thái vòng hiển thị | `PAIRED` & `connection.state = CONNECTED` & `battery < CFG-16` → `LOW_BATTERY`; ngược lại `connection.state`; vòng chưa `PAIRED` → `NOT_PAIRED` (chỉ hiển thị) | F22, E04, C02, C10 |
| Thời gian phản hồi | Free: `ackAt − alertingAt` · Premium: `case.takenAt − case.createdAt` (giây) | F18, C15 |
| Thời gian xử lý ca | `closedAt − takenAt`; thời gian tới hiện trường `dispatch.arrivedAt − dispatch.calledAt` | C15 |
| Tỷ lệ báo nhầm | `count(outcome = FALSE_ALARM) / count(event đã kết thúc: RESOLVED, CANCELLED_BY_ELDER, HANDED_OVER có ca CLOSED)`; `CANCELLED_BY_ELDER` tính là báo nhầm | F18, C15 |
| Tỷ lệ leo thang | `count(case.escalatedAt ≠ null) / count(case)` | C15 |
| Thống kê sự cố (F18) | `$match {elderId, detectedAt ∈ [from,to]}` → `$group` theo `groupBy` (`day`\|`week`\|`month`, giờ VN) × `type`; kèm `byHour[24]` (giờ VN), `bySource` (đếm theo từng phần tử `sources`), `byOutcome`, `falseAlarmRate`, `avgResponseSec` | FR-24 |
| Ca quá hạn (tô đỏ) | `status ≠ CLOSED` và `now − createdAt > CFG-25` — tính khi đọc, không job | C02, C03 |
| "Của tôi" | Ca: `elder.assignedStaffId = me` hoặc `handlerId = me` · Báo cáo: `specialistId = me` | C03, C06 |
| Cửa sổ gộp ngã | Sự kiện `FALL` cùng NCT, `status ∈ {COUNTDOWN, ALERTING, ACKNOWLEDGED, HANDED_OVER}`, `detectedAt ≥ now − CFG-05` → nối `sources[]`, không tạo sự kiện mới | FR-11, FR-12, FR-42 |
| Chặn lặp sự kiện chỉ số | Có `VITALS` chưa kết thúc **hoặc** `VITALS` gần nhất tạo < CFG-14 → bỏ qua (`suppressed`) | FR-42 |
| Báo cáo tuần — chỉ số | Từ `vitals_hour` trong tuần: `hr.avg = Σ(hrAvg × minutes) / Σ minutes`, `hr.min/max` = min/max; `wornHoursPerDay = Σ wornMinutes / 60 / 7`; `wornPct = Σ wornMinutes / 10080`; `activeMinutesPerDay = Σ activeMinutes / số ngày có dữ liệu` (R-02, SRS FR-62), `activeMinutesByDay` = Σ theo từng ngày; `coveragePct = Σ minutes / 10080`; `outOfRangeMinutes = Σ(hrHighMin + hrLowMin + spo2LowMin)` | FR-62 |
| Báo cáo tuần — sự cố & vượt ngưỡng | `incidents` = đếm `events` theo `type` có `detectedAt` trong tuần (trừ `CANCELLED_BY_ELDER`, đếm riêng vào `falseAlarm` cùng `FALSE_ALARM`); `breaches` = đếm sự kiện `VITALS` theo `metric+direction` (mỗi lần = 1 đợt đã qua CFG-11/CFG-14) | FR-62 |
| Báo cáo tuần — cờ gợi ý | `NO_DATA`: coverage < 5 % · `LOW_WEAR`: wornPct < 50 % · `HR_TREND_UP`: hr.avg tăng ≥ 10 % so tuần trước · `SPO2_LOW_TREND`: spo2.avg < 94 · `MANY_INCIDENTS`: tổng sự cố ≥ 2 · `LOW_ACTIVITY`: activeMinutesPerDay giảm ≥ 30 % so tuần trước | C06 |
| Dữ liệu `GET /elder/me` | `{elder:{id, fullName, status, plan, premiumUntil}, settingsPin:{hash, version}, sosContacts, centerHotline (CFG-19, chỉ Premium), band:{code, status}\|null, config:{CFG-01, 08, 09, 10, 11, 12, 13, 15, 16}, syncVersion}` | E01–E07 |

## 4. Sequence luồng chính

Luồng tổng quan ở HLD §4. Dưới đây là các luồng có rẽ nhánh / đồng thời / tiền tệ cần chốt ở mức code.

### 4.1 Gắn máy NCT bằng QR (FR-04, D-21)

```mermaid
sequenceDiagram
  participant E as App — Chế độ NCT (máy chưa gắn)
  participant BE as backend
  participant F as App — Chế độ người thân
  E->>BE: POST /elder/pair-codes {model, appVersion, androidVersion}
  BE->>BE: tạo pair_codes {codeHash, pollTokenHash, expiresAt = now + CFG-21}
  BE-->>E: {pairCode, qrPayload, pollToken, expiresAt}
  E->>E: E01 hiện QR (eldercare://bind?c=pairCode), lưu pollToken (secure storage)
  loop mỗi 3 s tới khi BOUND hoặc hết hạn (hết hạn → xin mã mới)
    E->>BE: GET /elder/pair-codes/{pollToken}
    BE-->>E: {status: PENDING, expiresAt}
  end
  F->>BE: POST /elders/{id}/bind-device {pairCode, replace?} (quét QR hoặc nhập tay — R-22)
  BE->>BE: FAM? hồ sơ không PENDING_DELETE?
  BE->>BE: transaction: pair_codes PENDING & chưa hết hạn? (không → PAIR_CODE_EXPIRED)<br/>máy ACTIVE cũ? replace=false → 409 DEVICE_ALREADY_BOUND · replace=true → REVOKED (+ push DEVICE_REVOKED)<br/>deviceKey = random 256 bit → elder_devices {deviceKeyHash}<br/>pair_codes → BOUND, elderId, deviceKeyOnce🔒 = deviceKey<br/>elders.status giữ nguyên (CHO_GHEP) tới khi NCT trả lời E02
  BE-->>F: 200 {device, elderStatus: CHO_GHEP}
  E->>BE: GET /elder/pair-codes/{pollToken}
  BE-->>E: {status: BOUND, deviceKey, elder:{id, fullName}, termsVersion}
  E->>BE: GET /elder/me (X-Device-Key) — lần đầu thành công → xóa deviceKeyOnce
  E->>BE: POST /elder/consent {accepted} (E02)
  BE->>BE: consents ELDER_CONSENT · accepted → elders.status ACTIVE · từ chối → CHO_DONG_Y
  BE->>F: NOTI DEVICE_BOUND / ELDER_CONSENT_DECLINED
```
Mã sai / đã dùng / hết hạn đều trả `PAIR_CODE_EXPIRED` (không lộ lý do). `pollToken` không hợp lệ hoặc quá 24 giờ → `NOT_FOUND`. Gắn lại máy đã gắn hồ sơ khác: máy chỉ xin mã khi không có `deviceKey` hợp lệ (bị gỡ → push `DEVICE_REVOKED` → app xóa khóa, về E01).

### 4.2 Sự kiện → đếm ngược → báo động (Free) hoặc ca sự cố (Premium)

```
createFromDevice / createFall / createSos:
  target = MergeService.findMergeTarget(elderId, type, detectedAt)        // chỉ FALL
  target ≠ null → events.$push sources (+ media); nếu target.caseId → case timeline EVENT_ATTACHED; return {merged:true}
  VITALS bị chặn (§3.2) → return {suppressed:true}
  Free + source BAND hoặc type VITALS → PREMIUM_REQUIRED
  SOS: status = ALERTING ngay (không đếm ngược); localCountdownDone = true: như hết đếm ngược
  khác: status = COUNTDOWN, countdownEndsAt = detectedAt + CFG-01; jobs.schedule COUNTDOWN_EXPIRE; push COUNTDOWN → máy NCT (E05)

onCountdownExpire(eventId) / SOS / localCountdownDone:
  ev = events.findOneAndUpdate({_id, status:'COUNTDOWN'}, {$set:{status:'ALERTING', alertingAt:now}})   // "Tôi ổn" đến cùng lúc → chỉ 1 bên thắng
  ev = null → return
  elder.plan = PREMIUM hoặc NCT đang có ca mở:
     transaction: case = CasesService.openOrAttach(ev)   // unique partial {isOpen:true} chặn 2 ca song song
                  events.status = HANDED_OVER, caseId
     ca mới: jobs.schedule CASE_ESCALATE(now + CFG-18); socket case.created → staff:onduty, admin
             NOTI CASE_OPENED (ưu tiên cao, KHÔNG chuông) → mọi người thân; push STATUS → máy NCT ("Trung tâm đang xử lý")
  ngược lại (Free):
     AlarmService.start(ev): ALARM round 0 → mọi thiết bị người thân ACTIVE (+ máy NCT hiện "Đang báo người thân")
     không có token nào → noRecipients = true; jobs.schedule ALARM_REPEAT(now + CFG-02)
```
`imOk`: `findOneAndUpdate({_id, status:'COUNTDOWN'} → CANCELLED_BY_ELDER)`; không khớp (đã báo động) → ghi `elderOkLateAt`, thêm timeline ca nếu có, trả `noted`. Hủy SOS trong CFG-08: Free → `CANCELLED_BY_ELDER` + dừng chuông + NOTI `ELDER_OK`; Premium → `CANCELLED_BY_ELDER`, ca chỉ gồm sự kiện này và còn `WAITING`/`ESCALATED` → `closeBySystem(outcome FALSE_ALARM)`, ca đã nhận → chỉ thêm timeline `ELDER_CANCELLED` (nhân viên tự đóng).

### 4.3 Nhận ca đồng thời (FR-51 — người nhận trước thắng)

```mermaid
sequenceDiagram
  participant A as NV A (C03)
  participant B as NV B (C03)
  participant BE as backend
  participant DB as MongoDB
  par cùng lúc
    A->>BE: POST /admin/cases/{id}/take
  and
    B->>BE: POST /admin/cases/{id}/take
  end
  BE->>BE: requireOnDuty (onDuty=false → 409 NOT_ON_DUTY)
  BE->>DB: findOneAndUpdate({_id, status:{$in:['WAITING','ESCALATED']}},<br/>{$set:{status:'IN_PROGRESS', handlerId:A, takenAt:now},<br/>$push:{timeline:TAKEN}}, {new:true})
  DB-->>BE: case (A thắng)
  BE->>BE: jobs.cancel(ESCALATE:id) · jobs.cancel(ALARM:{eventIds}) (nếu đang leo thang — trung tâm đã nhận thì dừng chuông)<br/>duty_shifts.casesTaken += 1
  BE-->>A: 200 IncidentCase
  BE->>BE: socket case.updated → staff:onduty, admin, case:id · NOTI CASE_TAKEN → người thân · push STATUS → máy NCT · socket /family case.updated
  BE->>DB: findOneAndUpdate(... B ...)
  DB-->>BE: null
  BE->>DB: đọc case
  BE-->>B: 409 CASE_TAKEN {handlerName: A, takenAt} (CLOSED → 409 CASE_CLOSED)
```

### 4.4 Leo thang `CASE_ESCALATE` (FR-55, D-29)

```
handler CASE_ESCALATE({caseId}) tại createdAt + CFG-18:
  c = incident_cases.findOneAndUpdate({_id, status:'WAITING'}, {$set:{status:'ESCALATED', escalatedAt:now}, $push:{timeline:ESCALATED}})
  c = null → return                                   // đã có người nhận / đã đóng
  for ev in c.eventIds where ackAt = null: AlarmService.start(ev, caseId)   // chuông lặp CFG-02 như Free, tới người thân
  socket case.updated {status:ESCALATED} → staff:onduty, admin (C03 nổi đỏ + âm báo); NOTI CASE_ESCALATED kèm ALARM (escalated=true)
người thân bấm xác nhận: POST /events/{id}/ack
  events.findOneAndUpdate({_id, status:'HANDED_OVER', ackAt:null}, {$set:{ackAt, ackByUserId}}) → jobs.cancel(ALARM:id)
  case.familyAck, timeline FAMILY_ACK; ca VẪN ESCALATED tới khi nhân viên nhận và đóng
ALARM_REPEAT handler: dừng nếu event.ackAt ≠ null hoặc case.status ∉ {WAITING, ESCALATED} hoặc event Free ≠ ALERTING
```

### 4.5 Thanh toán VNPay / MoMo và IPN (FR-31, FR-32, D-25)

```mermaid
sequenceDiagram
  participant F as App người thân
  participant BE as backend
  participant G as Cổng (VNPay / MoMo sandbox)
  participant DB as MongoDB
  F->>BE: POST /payments {elderId, purpose, planId | visit, provider, consentCenterAccess?}
  BE->>BE: FAM? plan active? (SUBSCRIPTION lần đầu: consentCenterAccess=true → consents PREMIUM_CENTER_ACCESS)<br/>amount = giá server · orderCode · expiresAt = now + CFG-31
  alt VNPAY
    BE->>BE: payUrl = ký HMAC-SHA512 (vnp_TxnRef=orderCode, vnp_Amount=amount×100, vnp_ExpireDate, vnp_ReturnUrl=/payments/vnpay/return)
  else MOMO
    BE->>G: POST /v2/gateway/api/create (signature HMAC-SHA256, ipnUrl=/payments/momo/ipn, orderExpireTime) timeout 10 s
    G-->>BE: payUrl
  end
  BE->>DB: payments PENDING · jobs PAYMENT_EXPIRE(expiresAt + 2 phút)
  BE-->>F: 201 {paymentId, payUrl, expiresAt}
  F->>G: mở payUrl (Custom Tab / app MoMo), người dùng trả tiền
  G->>BE: IPN (VNPay: GET /payments/vnpay/ipn?vnp_... · MoMo: POST /payments/momo/ipn)
  BE->>BE: 1. xác minh chữ ký (sai → VNPay {RspCode:"97"} · MoMo 400)
  BE->>DB: 2. tìm payment theo orderCode (không có → VNPay "01")
  BE->>BE: 3. đối chiếu số tiền (lệch → FAILED failureCode PAYMENT_AMOUNT_MISMATCH · VNPay "04" · MoMo 204)
  BE->>DB: 4. transaction: findOneAndUpdate({_id, status:{$in:['PENDING','EXPIRED']}}, → PAID | FAILED)
  Note over BE,DB: null = đã xử lý → PAYMENT_ALREADY_PROCESSED (VNPay "02" · MoMo 204)
  BE->>DB: 5. PAID & SUBSCRIPTION (cùng transaction): elders.plan=PREMIUM, premiumUntil=addMonths(max(now, premiumUntil), months)<br/>subscriptions ACTIVE: tạo hoặc endAt=premiumUntil, $push paymentIds
  BE->>DB: 5'. PAID & EXTRA_VISIT (cùng transaction): home_visits {paid:true, paymentId (unique), status REQUESTED} → payments.visitId
  BE->>BE: 6. sau commit: jobs PREMIUM_EXPIRE (thay theo dedupeKey), PREMIUM_REMIND mỗi mốc CFG-20 còn ở tương lai<br/>lần đầu Premium: báo Admin (C08/C10 "chờ cấp vòng & phân công") · bumpSync(elder, PLAN) → push SYNC máy NCT<br/>NOTI PAYMENT_SUCCESS / PAYMENT_FAILED → người thân
  BE-->>G: VNPay 200 {RspCode:"00", Message:"Confirm Success"} · MoMo 204
  G-->>F: chuyển hướng (VNPay → GET /payments/vnpay/return → 302 eldercare://payment-result?paymentId=…)
  F->>BE: GET /payments/{id} (poll 2 s, tối đa tới expiresAt) → PAID / FAILED / EXPIRED
```
Trang `return` **chỉ hiển thị**, không đổi trạng thái (IPN là nguồn sự thật). IPN thành công tới khi đơn đã `EXPIRED` (cổng đã trừ tiền) → vẫn ghi `PAID` (`rawIpn.lateIpn = true`) để không mất tiền của khách. `PAYMENT_EXPIRE` gọi API truy vấn của cổng trước khi đặt `EXPIRED` (bù IPN thất lạc).

### 4.6 Gửi chỉ số theo lô từ máy NCT + gửi bù offline (FR-41, FR-42, D-27)

```mermaid
sequenceDiagram
  participant V as Vòng tay (BLE)
  participant E as Máy NCT (foreground service)
  participant BE as backend
  participant C as CMS / app người thân
  E->>V: write config {fallG: CFG-09, stillSec: CFG-10} (mỗi lần kết nối — R-03)
  V-->>E: notify HR, SpO2, wornState, battery, fallAlert, activity (mỗi phút)
  E->>E: VitalsAggregator: gộp theo phút · đánh giá CFG-11..13 cục bộ
  alt chỉ số ngoài ngưỡng liên tục CFG-11
    E->>BE: POST /elder/events {type:VITALS, source:BAND, detail, clientEventId}
    Note over E,BE: mất mạng → E tự đếm ngược "Tôi ổn" (E05), đẩy vào outbox với localCountdownDone=true
  end
  C->>BE: GET /elders/{id}/vitals/live (F22) · vào phòng elder:ID (C02/C05)
  BE->>BE: bands.liveWatchUntil = now + 60 s (gia hạn mỗi lần poll / còn người trong phòng)
  BE->>E: push dữ liệu LIVE_WATCH {until} (chỉ khi trước đó hết hạn — R-10)
  loop mỗi phút (có người xem: kèm latest mỗi 5 s tới liveWatchUntil)
    E->>BE: POST /elder/vitals {minutes:[…], latest?}
    BE->>BE: requirePremium · kẹp t ∈ [now − 24 h, now] · bỏ phút đã có (elderId, t) · insertMany(ordered:false)
    BE->>BE: bands.connection.lastDataAt, battery · socket vitals.tick → phòng elder:ID (CMS-H)
    BE-->>E: {accepted, duplicates, liveWatch}
  end
  Note over E: offline: outbox giữ ≤ 24 h (≤ 1440 phút) · có mạng → gửi theo thứ tự createdAt, lô ≤ 1440 phút
  E->>BE: POST /elder/vitals {minutes: 1440 phút dồn}
  BE-->>E: {accepted:1380, duplicates:60}
  Note over BE: VITALS_ROLLUP mỗi giờ :05 — aggregate vitals_minute 25 giờ gần nhất → $merge vitals_hour (on: elderId+hour, whenMatched: replace) — tự bao phủ dữ liệu gửi bù
```
Idempotency: sự kiện / SOS / "Tôi ổn" mang `clientEventId` (unique) → gửi lại trả bản đã tạo (200); lô chỉ số bỏ phút trùng; `band-status` lấy bản có `at` mới nhất. Server dùng thời điểm client nhưng kẹp trong [now − 24 h, now].

### 4.7 Nhân viên xem camera trực tiếp (FR-16, D-36)

```mermaid
sequenceDiagram
  participant S as NV (C04)
  participant BE as backend
  participant M as MediaMTX
  participant E as Máy NCT
  S->>BE: POST /admin/cases/{caseId}/live-sessions {cameraId}
  BE->>BE: CmsRoles STAFF · case.isOpen? (không → 403 LIVE_VIEW_NO_OPEN_CASE)<br/>case.handlerId = me? (không → FORBIDDEN) · camera thuộc case.elderId, ONLINE?<br/>consents PREMIUM_CENTER_ACCESS của NCT?
  BE->>BE: live_sessions {viewerType:CMS, reason:CASE, caseId, tokenHash, 5 phút}<br/>access_logs LIVE_VIEW (caseId) · case timeline LIVE_VIEW
  BE->>E: push LIVE_VIEW {active:1, by:CENTER} · NOTI LIVE_VIEW_BY_CENTER → người thân
  BE-->>S: 201 {hlsUrl …/hls/cam_ID/index.m3u8?t=TOKEN, expiresAt}
  S->>M: GET hlsUrl
  M->>BE: POST /internal/live-auth {path, query, action:'read'}
  BE->>BE: token hợp lệ & chưa hết hạn & đúng camera & (reason=CASE → case vẫn isOpen)
  BE-->>M: 200 (ngược lại 401)
  M-->>S: luồng HLS (runOnDemand từ RTSP)
```
Đóng ca → lần xác thực kế tiếp của MediaMTX bị từ chối; phiên tự hết sau 5 phút.

### 4.8 Sinh báo cáo tuần (FR-62, FR-63, D-34)

```mermaid
sequenceDiagram
  participant J as JobRunner
  participant BE as WeeklyReportsService
  participant DB as MongoDB
  participant SP as Chuyên viên (C06)
  participant F as App người thân
  J->>BE: WEEKLY_REPORT (cha) theo CFG-30 (mặc định Thứ Hai 07:00)
  BE->>DB: elders {plan:PREMIUM, status:ACTIVE}
  BE->>J: mỗi NCT: job con WEEKLY_REPORT:{elderId}:{weekStart}
  J->>BE: generate(elderId, weekStart)
  BE->>DB: vitals_hour tuần này + tuần trước · events trong tuần (§3.2)
  BE->>DB: upsert weekly_reports {elderId, weekStart} $setOnInsert {status:DRAFT, metrics, flags, specialistId = assignments.specialistId}
  BE->>J: REPORT_AUTOPUBLISH:{reportId} (generatedAt + 72 giờ)
  BE-->>SP: (C06 hiện "chờ nhận xét", lọc mine)
  SP->>BE: PUT /admin/weekly-reports/{id}/comment {comment, recommendations}
  SP->>BE: POST /admin/weekly-reports/{id}/publish
  BE->>DB: findOneAndUpdate({_id, status:'DRAFT', comment ≠ null}, {status:PUBLISHED, publishedAt, publishedBy})
  Note over BE: null & đã PUBLISHED → 409 REPORT_ALREADY_PUBLISHED · chưa có comment → VALIDATION_ERROR
  BE->>J: hủy REPORT_AUTOPUBLISH:{reportId}
  BE->>F: NOTI WEEKLY_REPORT → mọi người thân
  opt không ai phát hành sau 72 giờ (R-16)
    J->>BE: REPORT_AUTOPUBLISH → findOneAndUpdate({_id, status:'DRAFT'}, {status:PUBLISHED, autoPublished:true, publishedAt, publishedBy:null})
    BE->>F: NOTI WEEKLY_REPORT ("Chưa có nhận xét của chuyên viên") · cảnh báo CMS → admin
  end
```
Người thân chỉ thấy báo cáo `PUBLISHED`. Chuyên viên thấy `flags` để quyết định tạo lượt chăm sóc `origin CENTER` (`centerReason REPORT`).

### 4.9 Hết hạn Premium (`PREMIUM_EXPIRE`)

```
handler PREMIUM_EXPIRE({elderId}):
  e = elders.findOneAndUpdate({_id, plan:'PREMIUM', premiumUntil:{$lte:now}}, {$set:{plan:'FREE'}, $inc:{syncVersion:1}})
  e = null → return                                   // đã gia hạn
  transaction: subscriptions ACTIVE → EXPIRED; AssignmentsService.endForElder(PREMIUM_EXPIRED) → elders.assigned* = null
               bands của NCT: recoverDue = true (Admin thu hồi — FR-40)
  push SYNC scope=PLAN → máy NCT (dừng BLE, SOS gọi lại liên hệ ưu tiên); NOTI PREMIUM_EXPIRED → người thân
               weekly_reports DRAFT → CANCELLED (+ hủy REPORT_AUTOPUBLISH) — R-16
               home_visits REQUESTED/SCHEDULED → CANCELLED "Hết hạn Premium", $unset quotaSlot, sessionKey; lượt trả phí → payments.refundDue = true (QT-22, QT-33)
  ca đang mở: giữ nguyên tới khi đóng; sự kiện mới đi luồng Free
```

### 4.10 Đặt lượt chăm sóc vượt hạn mức → thanh toán → tạo lượt (FR-70, FR-73)

```mermaid
sequenceDiagram
  participant F as App người thân (F27)
  participant BE as backend
  participant G as Cổng thanh toán
  F->>BE: GET /elders/{id}/home-visit-quota?month=2026-12
  BE-->>F: {freePerMonth:2, used:2, remaining:0}
  F->>BE: POST /elders/{id}/home-visits {serviceId, scheduledDate, slot, note}
  BE->>BE: requirePremium · lead time CFG-28, ≤ 60 ngày, slotStart < premiumUntil (VISIT_LEAD_TIME) · trùng sessionKey → VISIT_SESSION_DUPLICATE
  BE->>BE: chọn quotaSlot trống ≤ CFG-27 → không còn
  BE-->>F: 409 VISIT_QUOTA_EXCEEDED {price, serviceName, month}
  F->>F: hỏi "Trả thêm 300.000 đ cho lượt này?"
  F->>BE: POST /payments {elderId, purpose:EXTRA_VISIT, visit:{serviceId, scheduledDate, slot, note}, provider}
  BE->>BE: kiểm tra lại lead time, 60 ngày, trùng buổi + dịch vụ · amount = service.price · payments.visitDraft (R-08)
  BE-->>F: 201 {paymentId, payUrl}
  F->>G: trả tiền
  G->>BE: IPN hợp lệ (§4.5)
  BE->>BE: transaction: payment PAID + home_visits {origin:FAMILY, paid:true, paymentId, sessionKey, status:REQUESTED} → payments.visitId<br/>(trùng buổi lúc IPN — hiếm → không tạo lượt, refundDue = true, NOTI)
  BE-->>F: NOTI PAYMENT_SUCCESS · GET /payments/{id} → {status:PAID, visitId}
```
Còn lượt miễn phí → `POST /elders/{id}/home-visits` tạo ngay `paid:false` với `quotaSlot` (unique index (elderId, monthKey, quotaSlot) bảo đảm 2 người thân bấm cùng lúc không vượt hạn mức — đếm trong transaction không đủ chặn write skew). Hủy: ≥ CFG-29 trước giờ → `CANCELLED`, `$unset sessionKey, quotaSlot` (lượt miễn phí được hoàn; lượt trả phí → `payments.refundDue = true`, Admin hoàn ngoài hệ thống rồi `refund-mark`, D-38); < CFG-29 → `VISIT_CANCEL_TOO_LATE` trừ khi gửi `acceptForfeit: true` (R-04: `CANCELLED`, `quotaForfeited = true`, giữ `quotaSlot`; lượt trả phí không hoàn tiền).

### 4.11 Bộ chạy job

```
mỗi 2 s, lặp tới khi không còn việc (tối đa 50 job/lượt):
  job = jobs.findOneAndUpdate(
          {status:'PENDING', runAt:{$lte:now}} OR {status:'RUNNING', lockedAt:{$lt: now-60s}},
          {$set:{status:'RUNNING', lockedAt:now}, $inc:{attempts:1}}, {sort:{runAt:1}})
  try handler[job.type](job.payload) → status DONE
  catch → attempts < 5 ? status PENDING, runAt = now + 30s×attempts : status FAILED (log error)
```

## 5. Xử lý lỗi & trạng thái

### 5.1 Mã lỗi
Envelope lỗi và HTTP status quy ước ở api-spec §1.3. Thông báo dùng **đúng câu SRS v1.0** khi có; dưới đây là câu mặc định.

| Mã | HTTP | Ý nghĩa | Thông báo (vi) |
|----|:----:|---------|----------------|
| `VALIDATION_ERROR` | 400 | Sai bảng validate; `details[]` = `{field, message}` | (theo trường) |
| `UNAUTHENTICATED` | 401 | Thiếu/sai/hết hạn token | "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại." |
| `PASSWORD_CHANGE_REQUIRED` | 403 | `mustChangePassword` | "Vui lòng đổi mật khẩu để tiếp tục." |
| `FORBIDDEN` | 403 | Sai vai trò / không phải người xử lý ca | "Bạn không có quyền thực hiện thao tác này." |
| `NOT_FOUND` | 404 | Không tồn tại **hoặc** không có quyền biết là tồn tại | "Không tìm thấy dữ liệu." |
| `RATE_LIMITED` | 429 | Quá tần suất | "Bạn thao tác quá nhanh. Vui lòng thử lại sau." |
| `INTERNAL_ERROR` | 500 | | "Có lỗi xảy ra. Vui lòng thử lại." |
| `AUTH_PHONE_EXISTS` | 409 | FR-01 | "Số điện thoại đã được đăng ký. Vui lòng đăng nhập." |
| `AUTH_INVALID` | 401 | FR-02, FR-80 | "Số điện thoại/email hoặc mật khẩu không đúng." |
| `AUTH_TEMP_LOCKED` | 423 | CFG-22/23 (`details.minutes`) | "Bạn đã nhập sai quá nhiều lần. Vui lòng thử lại sau {n} phút." |
| `AUTH_LOCKED` | 403 | Tài khoản bị Admin khóa | "Tài khoản đã bị khóa. Vui lòng liên hệ quản trị viên." |
| `AUTH_PENDING_DELETE` | 409 | FR-02 — client hỏi khôi phục | "Tài khoản đang chờ xóa. Bạn có muốn khôi phục?" |
| `AUTH_TOTP_INVALID` | 401 | FR-80 | "Mã xác thực không đúng." |
| `AUTH_WRONG_PASSWORD` | 400 | Đổi mật khẩu, xóa tài khoản/hồ sơ | "Mật khẩu hiện tại không đúng." |
| `PAIR_CODE_EXPIRED` | 400 | FR-04 — mã QR / mã nhập tay sai, hết hạn hoặc đã dùng | "Mã QR đã hết hạn. Hãy làm mới mã trên máy người cao tuổi." |
| `DEVICE_ALREADY_BOUND` | 409 | FR-04 — hồ sơ đã có máy NCT (`details: {model, lastSeenAt}`) | "Hồ sơ đã gắn với một máy khác. Thay bằng máy này?" |
| `DEVICE_REVOKED` | 401 | Máy NCT bị gỡ | "Điện thoại này không còn được gắn với hồ sơ." |
| `ELDER_NOT_ACTIVE` | 409 | Thao tác cần hồ sơ ACTIVE | "Hồ sơ chưa hoạt động." |
| `LINK_CODE_INVALID` · `LINK_EXISTS` · `LINK_LIMIT_ELDER` · `LINK_LIMIT_RELATIVE` | 400/409 | FR-05 | theo SRS |
| `LAST_RELATIVE` | 409 | Người thân duy nhất tự rời / xóa tài khoản | "Bạn là người thân duy nhất của {NCT}. Chỉ có thể xóa hồ sơ." |
| `SOS_CONTACT_INVALID` | 400 | FR-06 trùng SĐT / danh sách rỗng | theo SRS |
| `CAM_CONNECT_FAIL` · `CAM_LIMIT` · `CAM_DUPLICATE` | 400/409 | FR-10 | theo SRS |
| `CAM_PAUSED` | 409 | `ai` gửi sự kiện cho camera vừa tạm dừng / vô hiệu hóa (nội bộ) | — |
| `LIVE_NOT_ALLOWED` | 403 | Người thân: chưa bật cho phép và không có sự kiện/ca mở | "Chưa bật cho phép xem trực tiếp." |
| `LIVE_VIEW_NO_OPEN_CASE` | 403 | Nhân viên xem camera khi ca không mở (D-36) | "Chỉ xem được camera khi có ca sự cố đang mở." |
| `FILE_EXPIRED` | 410 | Ảnh/clip quá CFG-07 | "Ảnh/clip đã hết hạn lưu trữ." |
| `EVENT_ALREADY_ACK` | 409 | Người thân khác đã xác nhận (`details: {ackByName, ackAt}`) | "{Tên} đã nhận xử lý lúc hh:mm." |
| `EVENT_CLOSED` | 409 | Thao tác trên sự kiện đã kết thúc | "Sự kiện đã kết thúc." |
| `SOS_CANCEL_EXPIRED` | 409 | Hủy SOS quá CFG-08 | "Đã quá thời gian hủy SOS." |
| `PREMIUM_REQUIRED` | 403 | Tính năng Premium trên NCT Free (`details.elderId`) | "Tính năng này thuộc gói Premium." |
| `CASE_TAKEN` | 409 | Ca đã có người nhận (`details: {handlerName, takenAt}`) | "{Tên} đã nhận ca lúc hh:mm." |
| `CASE_CLOSED` | 409 | Thao tác trên ca đã đóng | "Ca sự cố đã đóng." |
| `NOT_ON_DUTY` | 409 | Nhân viên chưa bật "Đang trực" | "Bạn cần bật trạng thái đang trực để nhận ca." |
| `PAYMENT_INVALID_SIGNATURE` | 400 | IPN/return sai chữ ký (VNPay → `RspCode 97`) | — (trả cho cổng) |
| `PAYMENT_AMOUNT_MISMATCH` | 400 | Số tiền IPN ≠ đơn (VNPay → `RspCode 04`; MoMo → 204, đơn `FAILED`) | — (trả cho cổng) |
| `PAYMENT_EXPIRED` | 409 | Đơn quá CFG-31 — lý do trong `failureCode` và tham số chuyển hướng của trang return | "Đơn thanh toán đã hết hạn. Vui lòng tạo đơn mới." |
| `PAYMENT_ALREADY_PROCESSED` | 200 | IPN lặp — idempotent (VNPay → `RspCode 02`; MoMo → 204) | — (trả cho cổng) |
| `BAND_NOT_ASSIGNED` | 409 | Ghép vòng khi NCT chưa được cấp vòng | "Chưa có vòng tay được cấp cho hồ sơ này." |
| `BAND_CODE_MISMATCH` | 409 | Mã đọc từ vòng ≠ mã Admin gán | "Vòng tay không đúng với vòng đã cấp ({code})." |
| `BAND_NOT_IN_STOCK` | 409 | Gán vòng không ở `IN_STOCK` | "Vòng tay không còn trong kho." |
| `BAND_ALREADY_ASSIGNED` | 409 | NCT đã có vòng `ASSIGNED`/`PAIRED` (R-18) | "Người cao tuổi này đã có vòng tay." |
| `VISIT_QUOTA_EXCEEDED` | 409 | Hết lượt miễn phí tháng (`details: {price, serviceName, month}`) | "Đã hết lượt miễn phí tháng {m}. Lượt thêm: {giá}." |
| `VISIT_LEAD_TIME` | 400 | Đặt muộn hơn CFG-28 (`details.minHours`) / xa hơn 60 ngày (`details.maxDays`) / sau `premiumUntil` | "Vui lòng đặt trước ít nhất {n} giờ." · "Chỉ đặt trước tối đa 60 ngày." |
| `VISIT_SESSION_DUPLICATE` | 409 | NCT đã có lượt chưa hủy cùng ngày + buổi (R-18) | "{NCT} đã có lịch chăm sóc buổi này." |
| `VISIT_CANCEL_TOO_LATE` | 409 | Hủy muộn hơn CFG-29 mà không `acceptForfeit` | "Hủy lúc này sẽ không được hoàn lượt/tiền. Vẫn hủy?" |
| `REPORT_ALREADY_PUBLISHED` | 409 | Sửa / phát hành lại báo cáo đã phát hành | "Báo cáo đã được phát hành." |
| `LAST_ADMIN` | 409 | Khóa admin ACTIVE cuối cùng | "Phải còn ít nhất 1 quản trị viên đang hoạt động." |
| `STAFF_HAS_OPEN_CASES` | 409 | Tắt "Đang trực" / khóa nhân viên còn ca chưa đóng (R-17, `details.caseIds`) | "Bạn còn ca đang xử lý. Hãy đóng ca trước." |
| `ELDER_HAS_OPEN_CASE` | 409 | Xóa hồ sơ NCT khi còn ca mở (R-18) | "Hồ sơ đang có ca sự cố chưa đóng." |
| `CATALOG_EXISTS` | 409 | Trùng (kind, name) | "Mục này đã tồn tại." |
| `CONFIG_OUT_OF_RANGE` | 400 | FR-87 (`details: {key, min, max}`) | "Giá trị phải trong khoảng {min}–{max}." |

Trùng email nhân sự CMS / tên đội / gói cùng thời hạn → `VALIDATION_ERROR` với câu theo trường (không thêm mã riêng).

### 5.2 Retry, timeout, idempotency

| Điểm | Chính sách |
|------|-----------|
| FCM | Timeout 5 s; lỗi tạm (`UNAVAILABLE`, `INTERNAL`) thử lại 2 lần (0,5 s, 2 s); `UNREGISTERED` → xóa `push_tokens`. ALARM thất bại không chặn luồng — vòng lặp kế tiếp gửi lại |
| Socket.IO | Không đảm bảo giao — mất kết nối thì client gọi lại REST (C02/C03 làm mới toàn bộ khi `connect`, và mỗi 60 s làm lưới an toàn) |
| `ai` → backend | Timeout 10 s; thử lại 3 lần (1, 3, 9 s); vẫn lỗi → giữ trong RAM ≤ 5 phút (ADR-05) |
| Kiểm tra camera | `ffprobe` timeout 15 s |
| Máy NCT → backend | Timeout 15 s. Mọi ghi có tác dụng phụ mang `clientEventId` (§4.6) → gửi lại an toàn |
| MoMo create | Timeout 10 s; lỗi mạng → thử lại 1 lần **cùng `requestId`** (MoMo chống trùng theo requestId); vẫn lỗi → `payments.FAILED` + `INTERNAL_ERROR` |
| IPN | Idempotent theo `orderCode` + cập nhật có điều kiện `status ∈ {PENDING, EXPIRED}`; `home_visits.paymentId` unique chặn tạo 2 lượt; cổng gửi lại bao nhiêu lần cũng chỉ áp dụng 1 lần. Trả lời trong ≤ 5 s (việc phụ — push, job — làm sau commit) |
| Truy vấn cổng (`PAYMENT_EXPIRE`) | Timeout 10 s; lỗi → job thử lại theo cơ chế chung (5 lần) trước khi `EXPIRED` |
| Transaction | Gắn máy, mời/gỡ/tự rời, xóa hồ sơ, mở/gắn ca, nhận IPN (cộng `premiumUntil` / tạo lượt), đặt lượt chăm sóc (đếm hạn mức), phân công: `session.withTransaction()` (tự thử lại `TransientTransactionError`) |
| Client app/CMS | Nút gửi khóa tới khi có phản hồi; nhận ca / xác nhận báo động / phát hành báo cáo dựa trên cập nhật có điều kiện nên bấm lặp vô hại |

### 5.3 Bảng trạng thái

| Đối tượng | Chuyển trạng thái | Kích hoạt |
|-----------|-------------------|-----------|
| **Event** | `COUNTDOWN` → `CANCELLED_BY_ELDER` | "Tôi ổn" (#52) trước `countdownEndsAt` |
| | `COUNTDOWN` → `ALERTING` | `COUNTDOWN_EXPIRE` / `localCountdownDone`; SOS tạo thẳng `ALERTING` |
| | `ALERTING` → `CANCELLED_BY_ELDER` | Hủy SOS trong CFG-08 |
| | `ALERTING` → `ACKNOWLEDGED` → `RESOLVED` | Free: #40, #41 (`RESOLVED` cũng được từ `ALERTING`) |
| | `ALERTING` → `HANDED_OVER` | Premium (hoặc NCT có ca mở): mở/gắn ca |
| **IncidentCase** | `WAITING` → `ESCALATED` | `CASE_ESCALATE` sau CFG-18 |
| | `WAITING`/`ESCALATED` → `IN_PROGRESS` | #91 take (người trước thắng) |
| | `IN_PROGRESS` → `DISPATCHED` | Tạo điều đội đầu tiên (#95) |
| | `DISPATCHED` → `ON_SITE` | Một điều đội `ARRIVED` (#96) |
| | `IN_PROGRESS`/`DISPATCHED`/`ON_SITE` → `CLOSED` | #97 (mọi điều đội đã `DONE`/`CANCELLED`); `WAITING`/`ESCALATED` → `CLOSED` chỉ bởi `SYSTEM` (NCT hủy SOS) |
| **Dispatch** | `CALLED` → `EN_ROUTE` → `ARRIVED` → `DONE`; `CALLED`/`EN_ROUTE` → `CANCELLED` | #96 (chỉ tiến, không lùi) |
| **Band** | `IN_STOCK` → `ASSIGNED` (#131) → `PAIRED` (#58) → `RECOVERED` (#132); `ASSIGNED` → `RECOVERED`; mọi trạng thái → `BROKEN`; `RECOVERED` → `IN_STOCK` (Admin kiểm tra lại, #130) | |
| **Payment** | `PENDING` → `PAID` \| `FAILED` (IPN); `PENDING` → `EXPIRED` (`PAYMENT_EXPIRE`); `EXPIRED` → `PAID` (IPN muộn hợp lệ); `refundStatus NONE` → `REFUNDED_MANUAL` (#126, chỉ khi `PAID`) | |
| **Subscription** | (tạo) `ACTIVE` → `EXPIRED` (`PREMIUM_EXPIRE`); gia hạn khi `ACTIVE` chỉ đổi `endAt` | |
| **Elder.plan** | `FREE` → `PREMIUM` (IPN `SUBSCRIPTION`); `PREMIUM` → `FREE` (`PREMIUM_EXPIRE`) | |
| **HomeVisit** | (tạo) `REQUESTED` → `SCHEDULED` → `IN_PROGRESS` → `COMPLETED`; `REQUESTED`/`SCHEDULED` → `CANCELLED` (người thân #79 — muộn cần `acceptForfeit`; nhân viên #109; `PREMIUM_EXPIRE` / xóa hồ sơ) | Lượt trả phí chỉ được tạo khi `PAID` |
| **WeeklyReport** | (job tạo) `DRAFT` → `PUBLISHED` (#106 hoặc `REPORT_AUTOPUBLISH` sau 72 giờ); `DRAFT` → `CANCELLED` (`PREMIUM_EXPIRE`) | R-16 |
| **CmsUser** | `ACTIVE` ↔ `LOCKED`; `onDuty` false ↔ true (#86; đăng xuất / khóa → false); tắt trực / khóa khi còn ca chưa đóng → `STAFF_HAS_OPEN_CASES` | R-17 |
| **elder_devices** | `ACTIVE` → `REVOKED` | #19, #120, thay máy |
| **refresh_tokens** | hợp lệ khi `revokedAt = null` và `expiresAt > now` | |
| **jobs** | §1.9 | |

## 6. Bảo mật ở mức thiết kế

| Hạng mục | Thiết kế |
|----------|----------|
| Kiểm soát input | `express-validator` trên từng route + `validate.js` (lỗi → `VALIDATION_ERROR`); controller chỉ dùng `matchedData(req)` (bỏ trường không khai); chặn toán tử Mongo trong input (`$`, `.` ở key); body JSON ≤ 1 MB (`/elder/vitals` ≤ 2 MB); tệp sự kiện kiểm tra MIME bằng magic bytes |
| Xác thực | 5 kiểu (api-spec §1.2): `USER` (JWT `role FAMILY`), `ELDER` (`X-Device-Key`), `CMS` (JWT `scope cms`, `role`, email + mật khẩu + TOTP cả 3 vai trò — R-06, nhàn rỗi 30 phút), `SERVICE` (`X-Service-Token`), `GATEWAY` (chữ ký cổng) |
| Phân quyền người thân | `requireElderAccess` (`FAM` = link ACTIVE, ngang quyền D-16) + `requirePremium`. Sai quyền trên tài nguyên con → `NOT_FOUND` |
| Phân quyền CMS (thay QT-PRIV) | `requireCmsRole` theo vai trò; dữ liệu sức khỏe (hồ sơ sức khỏe, thẻ y tế, giá trị chỉ số, `events.detail`, ảnh/clip, báo cáo tuần, camera trực tiếp) chỉ qua `requireHealthAccess`: `HealthAccessService.level()` = **ASSIGNED** (`elders.plan = PREMIUM` và `assignedStaffId`/`assignedSpecialistId = me`) **hoặc** **CASE_HANDLER** (ca `isOpen` của NCT có `handlerId = me`) **hoặc** **CASE_CONSULT** (ca `isOpen` có `consultSpecialistId = me`). `ADMIN` không bao giờ có level — DTO `/admin/*` cho Admin dùng serializer **metadata** (không trường 🔒, không giá trị chỉ số, không media). NCT Free: CMS chỉ metadata. Mọi lần xem ghi `access_logs` (kèm `caseId`) — người thân xem được ở #29 |
| Camera trực tiếp của nhân viên | Chỉ `handlerId` (STAFF) của ca **đang mở** — chuyên viên không xem (R-15), NCT đã có consent `PREMIUM_CENTER_ACCESS`; kiểm tra lại ở mỗi lần MediaMTX xác thực; push báo máy NCT + NOTI người thân; ghi nhật ký (D-36) |
| Thanh toán | **Không** nhận/lưu thông tin thẻ, tài khoản ngân hàng — người dùng nhập trên trang cổng. Secret (`VNP_TMN_CODE`, `VNP_HASH_SECRET`, `MOMO_PARTNER_CODE`, `MOMO_ACCESS_KEY`, `MOMO_SECRET_KEY`) chỉ ở `.env`, không log. **Xác minh chữ ký** mọi IPN/return (VNPay HMAC-SHA512 trên tham số `vnp_*` sắp xếp, bỏ `vnp_SecureHash*`; MoMo HMAC-SHA256 trên chuỗi tham số theo thứ tự tài liệu MoMo) bằng so sánh hằng thời gian. **Đối chiếu số tiền** với đơn trong CSDL. Số tiền luôn do server tính. Chỉ mở khóa Premium từ IPN, không từ trang return / client. **Whitelist IP cổng** tùy chọn (`PAYMENT_IPN_IP_ALLOWLIST` trong `.env`, đọc IP thật từ `X-Forwarded-For` do Tailscale Funnel gắn); bản demo sandbox để trống — chữ ký là chốt chặn chính. `rawIpn` lưu tối thiểu |
| Mã hóa | Trường 🔒 (§0); tệp mã hóa; `ENC_KEY` 32 byte trong `.env`, tiền tố `v1` cho phép xoay khóa |
| Bí mật khác | `.env`: JWT secret (USER và CMS tách riêng), `ENC_KEY`, `SERVICE_TOKEN`, FCM service account; APK không chứa bí mật. `deviceKey`, `pollToken`, refresh token chỉ lưu dạng hash trên server (trừ `deviceKeyOnce` 🔒 tạm thời) |
| Chống dò | `express-rate-limit` (`rateLimit.js`): 60 req/phút/user; đăng ký 5/IP/giờ; đăng nhập theo CFG-22/23 (theo SĐT/email); xin mã ghép 10/IP/10 phút; poll ghép 30/phút/pollToken; `bind-device` 10/user/10 phút; `/elder/vitals` lô đầy đủ ≤ 2/phút, lô chỉ `latest` ≤ 15/phút; `/payments` 10/user/giờ |
| Socket.IO | Namespace `/admin` (JWT CMS) và `/family` (JWT người thân) — R-07; xác thực JWT lúc handshake; vào phòng `elder:<id>` phải qua `HealthAccessService` (Admin không nhận `vitals.tick`); namespace `/family` chỉ vào `case:<id>` khi `FAM` |
| Ghi nhật ký | `AuditService.log` cho mọi action ở `access_logs`; log kỹ thuật `pino` với `redact: ['req.headers.authorization','req.headers["x-device-key"]','req.headers["x-service-token"]','*.phone','*.password','*.vnp_SecureHash','*.signature']` |
| App mobile | `FLAG_SECURE` ở màn hồ sơ sức khỏe, thẻ y tế, báo cáo, ảnh/clip, xem trực tiếp; token trong secure storage; Chế độ NCT không hiển thị dữ liệu người thân ngoài tên liên hệ SOS; Cài đặt có PIN |

## 7. Truy vết FR → module / collection / endpoint

Số endpoint theo api-spec §2.

| FR | Module | Collection | Endpoint # |
|----|--------|-----------|-----------|
| FR-01 Đăng ký | auth | users, consents, refresh_tokens | 2 |
| FR-02 Đăng nhập / chuyển chế độ | auth | users, refresh_tokens, push_tokens | 3–5, 7, 8, 10 |
| FR-03 Quên / đổi mật khẩu | auth, admin | users, cms_users | 6, 84, 113, 116 |
| FR-04 Tạo hồ sơ & gắn máy QR | elders | elders, pair_codes, elder_devices, consents | 12–14, 18, 19, 45, 46, 48 |
| FR-05 Mời & quản lý người thân | elders | elder_links, invite_codes | 23–26 |
| FR-06 Liên hệ SOS | elders | sos_contacts | 27, 28 |
| FR-07 Xóa tài khoản / hồ sơ | auth, elders, jobs | users, elders (+ PURGE) | 9, 16, 17 |
| FR-08 Kiểm tra sẵn sàng & thử báo động | elders, notifications | elder_devices | 11, 22, 49 |
| FR-09 Chế độ NCT, PIN | elders | elders, elder_devices | 20, 47, 50 |
| FR-10 Camera | cameras | cameras | 30–34 |
| FR-11 Ngã camera (AI) | events, files | events, files | 147, 148, 150 |
| FR-12 Ngã điện thoại | events | events | 51 |
| FR-13 "Tôi ổn" | events, jobs | events, jobs | 51, 52, 59 |
| FR-14 Camera mất kết nối | cameras, jobs | cameras | 149 |
| FR-15 Tạm dừng giám sát | cameras, jobs | cameras | 35, 36 |
| FR-16 Xem trực tiếp | cameras | live_sessions, access_logs | 21, 37, 98, 151 |
| FR-20 SOS | events | events, sos_contacts | 53–55 |
| FR-21 Báo động & lặp chuông | events, notifications | events, alarm_deliveries, push_tokens | 10, 50 |
| FR-22 Xác nhận & đóng (Free) | events | events | 39–41 |
| FR-23 Lịch sử sự kiện | events, files | events, files | 38, 39, 44, 99 |
| FR-24 Thống kê sự cố | events | events | 42 |
| FR-30 Xem gói | billing | plans | 60, 61 |
| FR-31 Thanh toán VNPay/MoMo | billing | payments, consents | 62, 63, 65–67 |
| FR-32 Kích hoạt / gia hạn / hết hạn | billing, jobs | subscriptions, elders, jobs | 61, 66, 67 |
| FR-33 Lịch sử giao dịch | billing | payments | 64, 125 |
| FR-40 Cấp & ghép vòng | bands | bands | 58, 68, 131, 132 |
| FR-41 Nhịp tim, SpO2 | bands | vitals_minute, vitals_hour | 56, 69, 70, 102 |
| FR-42 Chỉ số bất thường & ngã từ vòng | events, bands | events | 51 |
| FR-43 Vòng mất kết nối / không đeo / pin | bands, jobs | bands | 57, 68 |
| FR-50 Ca trực & bảng theo dõi | incidents | duty_shifts, elders, bands | 86, 87, 88 |
| FR-51 Hàng chờ & nhận ca | incidents | incident_cases | 89, 91 |
| FR-52 Xử lý ca | incidents, health | incident_cases | 90, 92, 97, 99 |
| FR-53 Điều đội | incidents | dispatches, field_teams | 95, 96, 135 |
| FR-54 Chuyên viên hỗ trợ | incidents | incident_cases | 93, 94 |
| FR-55 Leo thang | incidents, events, jobs | incident_cases, alarm_deliveries | (job `CASE_ESCALATE`), 40 |
| FR-56 Người thân theo dõi ca | incidents | incident_cases, dispatches | 43, 87 (`/family`) |
| FR-60 Hồ sơ sức khỏe | health | health_profiles | 71, 72, 100, 101 |
| FR-61 Thẻ y tế khẩn cấp | health | health_profiles, sos_contacts | 73, 99 |
| FR-62 Báo cáo tuần tự động | health, jobs | weekly_reports, vitals_hour, events | 74, 75, 103, 104 |
| FR-63 Nhận xét & phát hành | health | weekly_reports | 105, 106 |
| FR-70 Đặt lịch chăm sóc | homecare | home_visits, catalog_items | 76, 78, 80 |
| FR-71 Xếp lịch & phân công người đi | homecare | home_visits, field_teams | 107, 109 |
| FR-72 Thực hiện / hoàn tất / hủy | homecare | home_visits, payments | 79, 108, 109, 126 |
| FR-73 Hạn mức & lượt trả phí | homecare, billing | home_visits, payments | 77, 78, 62 |
| FR-80 Đăng nhập CMS & nhân sự | auth, admin | cms_users, refresh_tokens | 81–85, 110–113 |
| FR-81 Người dùng & hồ sơ NCT | admin | users, elders, elder_links, elder_devices | 114–120 |
| FR-82 Phân công | admin | assignments, elders | 121 |
| FR-83 Gói cước & giao dịch | billing, admin | plans, payments, subscriptions | 122–127 |
| FR-84 Kho vòng & thiết bị | bands, cameras | bands, cameras | 128–134 |
| FR-85 Đội hiện trường | incidents | field_teams | 135–137 |
| FR-86 Danh mục | admin | catalog_items | 138–140 |
| FR-87 Cấu hình | config | configs, config_history | 141–143 |
| FR-88 Báo cáo thống kê | admin | (đọc mọi collection) | 144, 145 |
| FR-89 Nhật ký truy cập | audit | access_logs | 29, 146 |

Module `notifications` (push_tokens, Socket.IO), `jobs`, `files`, dịch vụ `ai` phục vụ chéo các FR trên.

---

## ✅ Checklist trước GATE-3
- [x] Data model đủ 35 collection của hợp đồng CR-02 §9 (ERD + bảng trường), có chỉ mục, unique, TTL, trường 🔒.
- [x] Enum/trạng thái, job type (14, thêm `REPORT_AUTOPUBLISH`), mã lỗi khớp hợp đồng §6, §9, §11 + R-18.
- [x] Áp R-01..R-25: GATT `activity`/`config` (§2.5), `vitals_minute.active`, mã ghép 8 ký tự, gắn máy không đổi trạng thái, TOTP 3 vai trò, `/admin` + `/family`, visit nháp, `lateIpn`, tự phát hành/hủy báo cáo, `quotaSlot` + `sessionKey`, ca mở/STAFF_HAS_OPEN_CASES.
- [x] v1.1: cây thư mục Express chia theo lớp + quy tắc gọi nhau (§2); middleware thay Guard; Swagger tự sinh.
- [x] Phân rã nhóm/service/middleware khớp module §9; middleware CMS role, `requireHealthAccess` (§8 hợp đồng), `requirePremium`.
- [x] Ánh xạ màn hình ↔ API ↔ collection và giá trị tính dùng chung (hạn mức tháng, `premiumUntil` cộng dồn, thống kê sự cố, báo cáo tuần).
- [x] Sequence: gắn QR (pollToken), nhận ca đồng thời, leo thang, IPN VNPay/MoMo, chỉ số theo lô + gửi bù, xem trực tiếp của nhân viên, báo cáo tuần, lượt vượt hạn mức → thanh toán.
- [x] Retry/timeout/idempotency (IPN, `clientEventId`, cập nhật có điều kiện) + bảng trạng thái.
- [x] Bảo mật mức thiết kế (thanh toán, quyền dữ liệu sức khỏe CMS, camera của nhân viên).
- [x] Truy vết FR-01..FR-89 → module / collection / endpoint.
