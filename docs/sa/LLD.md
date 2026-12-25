# LLD — ElderCare

| Phiên bản | v2.4.1 | Ngày | 2026-12-25 | Trạng thái | DONE — đồng bộ theo code, chờ duyệt |
|-----------|------|------|------------|-----------|------------------------|

> **v2.4.1 (2026-12-25 — D-67):** bỏ mã hóa ở `elders` (`idNumberEnc` → `idNumber`, `conditions` thành mảng), `medical_records.exam` (thành object),
> `medications`, `medication_logs`. Chỉ còn `cameras.rtspUrl` 🔒.

> **v2.4 (2026-12-17 — rà code `dev`, sửa theo code):** **17 collection** (thêm `package_histories`, `wearable_events`,
> `wearable_reports`). `users` bỏ `totpSecret` / `totpEnabled` (TOTP bỏ 2026-12-09); `mustChangePassword` không chặn API.
> `elders` thêm `idNumberEnc`, `otherCondition`, `familyHistory`, `treatment`, `conditions` 21 mã (Mẫu số 03). `medical_records`
> = một lần khám (`exam` JSON mã hóa). `cameras` thêm `provider` (RTSP / IMOU), `serial`, duyệt (`approval`…). `wearables` 5 trạng
> thái + mốc tháo vòng. Kết quả sự cố `ELDER_OK`, `cancelledBy: ELDER`, `media.source`. Cấu trúc code §2 theo file thật
> (`utils/payGateway.js`, `imou*.service.js`, `notWorn.service.js`); `/internal/*` chung cổng 3000; job `deviceMonitor` làm thêm
> việc Imou / chờ kiểm tra / cảnh báo tháo vòng.

> **v2.3 (CR-05, 2026-12-07):** `heart_rate_readings.spo2`; `incidents.source` thêm `WEARABLE_FALL`; `device.sos` nhận `cause`;
> dịch vụ nền nghe `spo2`, `sosButton`, `fallAlert`; §2.8 GATT thêm 3 đặc tính + firmware `firmware/band/band.ino`.
>
> **v2.1.1 (2026-12-07 — chốt 4 điểm treo):** *IncidentSummary* thêm `startedAt`, `familyRespondedAt` (dòng thời gian F19); *Subscription* thêm `payment: {provider, status}` (lịch sử đăng ký F15); C07 cho **Đóng — không cần xử lý** cả ở `NEW` (khớp FR-44); thêm **CFG-16** SĐT hỗ trợ (hằng số trong app / CMS, số mẫu `1900 0000`).
>
> **v2.1 (2026-12-06 — swimlane "Incident Handling" mới):** người thân phản hồi sự cố (`familyResponse`, kết quả
> `FAMILY_HANDLED`, endpoint #81), nhiệm vụ `ASSIGNED → HANDLING → COMPLETED`, bỏ push `INCIDENT_EXTERNAL`,
> `INCIDENT_NEW` gửi thêm người thân khi tạo sự cố.
>
> **v2.0 (CR-03):** viết lại theo ERD mới nhất của RDS (Google Docs). **14 collection** (v1.1 có 35). Bỏ toàn bộ
> `pair_codes`, `links`, `sos_contacts`, `events`, `incident_cases`, `dispatches`, `field_teams`, `duty_shifts`, `cms_users`,
> `assignments`, `plans`, `bands`, `vitals_minute`, `vitals_hour`, `weekly_reports`, `home_visits`, `jobs`, `audit_logs`,
> `files`, `configs`… Thêm `profiles`, `medical_records`, `wearables`, `heart_rate_readings`, `service_packages`, `media`,
> `rescue_missions`. Nhân sự CMS và nhân viên hiện trường nằm chung `users` (QT-01). Bản CR-02: `docs/_archive/cr02/sa/LLD.md`.

Căn cứ: [SRS v2.0](../ba/SRS.md) · [HLD v2.0](HLD.md) · [FSD v2.0](../ba/FSD.md) · [techstack v2.0](techstack.md).
**Tên collection / trường / enum ở đây là nguồn sự thật** cho code (Mongoose model) và [api-spec.md](api-spec.md).

## 0. Quy ước

| Hạng mục | Quy ước |
|----------|---------|
| Tên | Collection `snake_case` số nhiều; trường `camelCase`; enum **mã tiếng Anh viết hoa**, khai một lần ở `utils/enums.js` |
| Khóa | `_id: ObjectId` (API trả `id` chuỗi 24 hex). Tham chiếu `<thucThe>Id` |
| Thời gian | `Date` UTC; API ISO 8601 `+07:00`; ngày thuần `YYYY-MM-DD` theo giờ Việt Nam |
| Tiền | Số nguyên VND. VNPay `vnp_Amount = amount × 100` — chỉ đổi trong `utils/payment/vnpay.js` |
| Dấu vết | Mọi collection có `createdAt`, `updatedAt` (Mongoose `timestamps`) — trừ `heart_rate_readings` |
| 🔒 Mã hóa | Chuỗi `v1:<iv>:<tag>:<ciphertext>` (AES-256-GCM, IV 12 byte mới mỗi lần ghi) — `utils/crypto.js` `encrypt()`/`decrypt()` gọi trong **service** (không dùng getter Mongoose cho dễ đọc). Không truy vấn được trên trường 🔒 |
| Bí mật | `*Hash` = SHA-256 hex (mã / khóa ngẫu nhiên ≥ 128 bit) hoặc argon2id (mật khẩu). Không bao giờ trả ra API |
| Xóa | Không xóa cứng dữ liệu nghiệp vụ trừ hồ sơ y tế, camera (QT-12) và TTL nhịp tim |

## 1. Data model

### 1.1 ERD (đã chuẩn hóa)

```mermaid
erDiagram
  users ||--|| profiles : "Has"
  users ||--o{ elders : "Manages (familyId)"
  users |o--o{ elders : "Assign_to (assignedTo)"
  elders ||--o{ medical_records : "Has"
  elders ||--o{ cameras : "Installed_for"
  elders |o--o| wearables : "Wears"
  wearables ||--o{ heart_rate_readings : "Records"
  elders ||--o{ subscriptions : "Subscribes"
  service_packages ||--o{ subscriptions : "of"
  subscriptions ||--|| payments : "Paid_by"
  elders ||--o{ incidents : "Has"
  incidents ||--o{ media : "Has"
  incidents ||--o{ rescue_missions : "Dispatchs"
  users ||--o{ rescue_missions : "Performs (responderId)"
  users ||--o{ incidents : "Handles (handledBy)"
  users ||--o{ notifications : "Receives"
  service_packages ||--o{ package_histories : "History"
  wearables ||--o{ wearable_events : "Logs"
  wearables ||--o{ wearable_reports : "Reported"
  users ||--o{ wearable_reports : "Handles (monitorId / responderId)"
```

**Chỗ LLD sửa so với ảnh ERD của RDS** (ghi lại để nhóm cập nhật RDS sau):

| # | ERD RDS | LLD | Lý do |
|---|---------|-----|-------|
| E-1 | `Subscription.remainingDay` | Không lưu — tính từ `endDate` (QT-03) | Giá trị đổi mỗi ngày; lưu thì cần job |
| E-2 | `Service_Package` thiếu loại, thời hạn | Thêm `tier`, `durationDays`, `active` | FR-20, FR-62 |
| E-3 | `Rescue_Mission` thiếu trạng thái / mốc giờ | Thêm `status`, `assignedAt`…`completedAt`, `cancelReason` | FR-52, QT-08 |
| E-4 | `Incident` chỉ có vài thuộc tính | Thêm `sources`, `status`, `result`, `familyResponse`, `location`, `heartRateSeries`, `externalCall`, `timeline` | FR-44..FR-46 |
| E-5 | Quan hệ `Assign_to`, `Manages` vẽ như thực thể nối | Trường `elders.assignedTo`, `elders.familyId` | 1–N đơn giản, không cần collection |
| E-6 | Rescue_Mission ↔ Notifications | Bỏ quan hệ trực tiếp; thông báo lưu `refId` | Thông báo tham chiếu nhiều loại bản ghi |
| E-7 | Thiếu khóa / kiểu ở vài thực thể; 2 quan hệ "Has" trùng tên | Mọi collection có `_id`; tên quan hệ chỉ để đọc | — |
| E-8 | Tệp hồ sơ y tế | Nằm trong `medical_records.file`, không vào `media` | ERD: Media chỉ nối Incident |

### 1.2 `users` — tài khoản mọi vai trò (nhóm `auth`, `admin`)

| Trường | Kiểu | Bắt buộc | Ràng buộc / ghi chú |
|--------|------|:---:|---------------------|
| phone | string | Y | **unique**, V-PHONE, đã chuẩn hóa `0…` |
| passwordHash | string | Y | argon2id |
| role | enum | Y | `FAMILY` · `MONITOR` · `RESPONDER` · `ADMIN` — không đổi sau khi tạo (QT-01) |
| status | enum | Y | `ACTIVE` · `LOCKED` |
| lockReason | string | N | Bắt buộc khi khóa |
| tokenVersion | int | Y | Mặc định 0; tăng khi khóa / đổi mật khẩu / đặt lại / đăng xuất (QT-14) |
| mustChangePassword | bool | Y | QT-13 — chỉ để nhắc (không chặn API từ 2026-12-15); tắt khi đổi mật khẩu |
| failedLogins | int | Y | Đặt 0 khi đăng nhập đúng |
| lockedUntil | Date | N | Khóa tạm CFG-10 |
| availability | enum | N | Chỉ `RESPONDER`: `AVAILABLE` · `BUSY` (mặc định `BUSY`) |
| fcmTokens | string[] | Y | ≤ 5, mới nhất cuối; token FCM báo hỏng → `$pull` |
| termsAcceptedAt / termsVersion | Date / string | N | Chỉ `FAMILY` (FR-01) |

Chỉ mục: `{phone:1}` unique · `{role:1, status:1, availability:1}` (danh sách hiện trường rảnh).

### 1.3 `profiles` — hồ sơ cá nhân (ERD `User 1–1 Profile`)

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|:---:|---------|
| userId | ObjectId | Y | **unique** → `users` |
| fullName | string | Y | V-NAME |
| dob | Date | N | V-DOB |

### 1.4 `elders` — hồ sơ NCT + máy NCT (nhóm `elders`, `device`)

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|:---:|---------|
| fullName, dob | string, Date | Y | V-NAME, V-DOB (50–120 tuổi) |
| gender | enum | N | `MALE` · `FEMALE` · `OTHER` |
| address | string | Y | ≤ 300 — dùng cho cứu hộ |
| phone | string | N | V-PHONE |
| note | string | N | V-TEXT |
| bloodType | enum | N | `A` · `B` · `AB` · `O` (chưa có Rh) |
| idNumber | string | N | Số CCCD / hộ chiếu (V-IDNUMBER) |
| conditions | string[] | N | Tiền sử bản thân — **21 mã** theo bảng "Tiền sử bệnh" của Giấy khám sức khỏe Mẫu số 03, đúng thứ tự: `INJURY_5Y` · `NEURO` · `EYE` · `EAR` · `HEART` · `PACEMAKER` · `HYPERTENSION` · `DYSPNEA` · `LUNG` · `KIDNEY` · `ALCOHOL_ADDICTION` · `DIABETES` · `MENTAL` · `UNCONSCIOUS` · `FAINTING` · `DIGESTIVE` · `SLEEP` · `STROKE` · `SPINE` · `ALCOHOL` · `DRUGS`. Mã cũ `NEURO_MENTAL` → `NEURO`+`MENTAL`, `SENSORY` → `EYE`+`EAR` (đổi khi đọc — `Elder.history()`) |
| otherCondition | string | N | Mục 22 "Bệnh khác (ghi rõ)" |
| familyHistory | string | N | Tiền sử gia đình; trống = không có |
| treatment | string | N | Đang điều trị bệnh gì, thuốc, liều; trống = không |
| familyId | ObjectId | Y | → `users` (`FAMILY`) — "Manages" |
| assignedTo | ObjectId | N | → `users` (`MONITOR`) — "Assign_to" (FR-64) |
| pairCodeHash | string | N | SHA-256 mã QR (FR-12) |
| pairCodeExpiresAt | Date | N | = lúc tạo + CFG-01 |
| device | object | N | `{ keyHash, fcmToken, pairedAt, lastSeenAt, offlineNotified }` — `null` khi chưa gắn |
| status | enum | Y | `ACTIVE` · `DELETED` (QT-12) |
| deletedAt | Date | N | |

Chỉ mục: `{familyId:1, status:1}` · `{assignedTo:1, status:1}` · `{pairCodeHash:1}` sparse · `{"device.keyHash":1}` unique sparse.

### 1.5 `medical_records` (nhóm `medicalRecords`)

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|:---:|---------|
| elderId | ObjectId | Y | → `elders` |
| recordDate | Date | Y | Ngày khám; không ở tương lai; bỏ trống = hôm nay |
| exam | object | Y | Một lần khám theo Mẫu số 03 — `{place, height, weight, pulse, bpSys, bpDia, circulatory, respiratory, digestive, urogenital, endocrine, musculoskeletal, neuro, mental, surgery, skin, eye, ent, dental, bloodCount, glucose, urea, creatinine, got, gpt, urine, xray, otherTests, conclusion, healthClass}` (chỉ ô có giá trị). `healthClass` ∈ `HEALTH_CLASSES` `I`…`V`. BMI tính khi đọc. Bản ghi cũ có `medicalHistory` (một đoạn chữ) đã chuyển vào `exam.conclusion` bằng `scripts/migrate-remove-encryption.js` |
| file | object | N | `{ publicId, resourceType: "image"\|"raw", format, bytes, originalName }` — Cloudinary `authenticated` |
| createdBy | ObjectId | Y | → `users` |

Chỉ mục: `{elderId:1, recordDate:-1}`.

### 1.6 `cameras` (nhóm `cameras`)

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|:---:|---------|
| elderId | ObjectId | Y | → `elders` ("Installed_for") |
| provider | enum | Y | `RTSP` (mặc định) · `IMOU` (camera Wi-Fi qua Imou Open Platform) — không đổi sau khi tạo |
| serial | string | N\* | Số serial in trên tem, viết hoa, V-SERIAL; **unique sparse** toàn hệ thống. \*Bắt buộc khi thêm / sửa (camera cũ có thể chưa có). IMOU: không đổi được |
| name | string | Y | 2–50, không trùng trong cùng NCT |
| roomLocation | string | Y | ≤ 50 |
| rtspUrl 🔒 | string | Chỉ RTSP | V-RTSP (gồm tài khoản camera) — không bao giờ trả ra API. IMOU không có (Safety Code chỉ dùng lúc gắn, không lưu) |
| enabled | bool | Y | Bật giám sát |
| status | enum | Y | `ONLINE` · `OFFLINE` (RTSP do `ai` báo; IMOU do `deviceMonitor` hỏi cloud; mặc định `OFFLINE`). API trả `DISABLED` khi `enabled=false` |
| approval | enum | N | `PENDING` · `APPROVED` · `REJECTED` — người thân thêm → `PENDING`; trống (camera cũ) = `APPROVED` |
| rejectReason | string | N | ≤ 200, người thân thấy ở F10 |
| reviewedAt, reviewedBy | Date, ObjectId | N | Admin duyệt / từ chối (#72b) |
| statusChangedAt, lastSeenAt | Date | N | |

Chỉ mục: `{elderId:1}` · `{serial:1}` unique sparse. Giới hạn CFG-14 kiểm trong service (`countDocuments`).

### 1.7 `wearables` — kho vòng tay (nhóm `wearables`)

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|:---:|---------|
| code | string | Y | **unique**, `EC-0001`…; in QR trên hộp; = tên quảng bá BLE |
| model | string | Y | vd `nRF52840-MAX30102-MPU6050 v2` (CR-05) |
| status | enum | Y | `IN_STOCK` · `ASSIGNED` · `PENDING_CHECK` (chờ kiểm tra, vẫn gắn NCT) · `BROKEN` · `LOST` (2026-12-14: bỏ `RETIRED` — script `scripts/migrate-wearable-status.js`) |
| elderId | ObjectId | N | Có khi `ASSIGNED` / `PENDING_CHECK` (`WEARABLE_ATTACHED`) — "Wears" |
| battery | int | N | 0–100 |
| worn | bool | N | |
| notWornSince | Date | N | Mốc bắt đầu tháo vòng (bản ghi `worn=false` đầu tiên của lần tháo); đeo lại → xóa |
| notWornAlertedAt, notWornAlertCount | Date, int | N | Lần / số lần hệ thống tự cảnh báo Admin vì tháo quá CFG-18 (12 giờ), nhắc lại mỗi 12 giờ |
| lastSeenAt | Date | N | |
| checkedAt | Date | N | |
| offlineNotified | bool | Y | QT-10 |
| lowBatteryNotifiedAt | Date | N | `WEARABLE_LOW_BATTERY` tối đa 1 lần / ngày |

Chỉ mục: `{code:1}` unique · `{elderId:1}` **unique partial** `{status: {$in: ["ASSIGNED","PENDING_CHECK"]}}` (`elderId_attached_unique` — mỗi NCT 1 vòng).

### 1.8 `heart_rate_readings` — time-series (nhóm `heartRate`)

Tạo bằng `db.createCollection("heart_rate_readings", { timeseries: { timeField: "time", metaField: "meta", granularity: "seconds" }, expireAfterSeconds: 2592000 })` (CFG-08).

| Trường | Kiểu | Ghi chú |
|--------|------|---------|
| time | Date | Thời điểm đo thật (máy NCT gửi bù giữ nguyên) |
| meta | object | `{ elderId, wearableId }` |
| bpm | int | 20–250; chỉ lưu bản ghi đang đeo có `bpm` (FR-31) |
| spo2 | int \| null | 70–100; `null` khi vòng chưa đo được. Chỉ hiển thị, không vào `isAbnormal` (D-56) |

Chỉ mục: `{"meta.elderId":1, time:-1}`. Biểu đồ: `$group` theo `$dateTrunc` phút (1 h), 10 phút (24 h), giờ (7 ngày).

### 1.9 `service_packages` (nhóm `billing`)

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|:---:|---------|
| name | string | Y | 2–50 |
| tier | enum | Y | `BASIC` · `ADVANCED` |
| durationDays | int | Y | 1–365 |
| price | int | Y | V-MONEY |
| description | string | N | V-TEXT |
| active | bool | Y | Đang bán |

### 1.10 `subscriptions` (nhóm `billing`)

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|:---:|---------|
| elderId | ObjectId | Y | → `elders` |
| packageId | ObjectId | Y | → `service_packages` |
| purchasedBy | ObjectId | Y | → `users` |
| tier, durationDays, amount | enum, int, int | Y | **Chép từ gói lúc mua** (Admin sửa gói không ảnh hưởng — FR-62) |
| status | enum | Y | `PENDING` · `ACTIVE` · `FAILED` |
| startDate, endDate | Date | N | Đặt khi `ACTIVE` (QT-04) |
| consent | object | Y | `{ termsAt, cameraAt }` — 2 ô đồng ý ở F16 |

Chỉ mục: `{elderId:1, status:1, endDate:-1}`.

### 1.11 `payments` (nhóm `billing`)

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|:---:|---------|
| subscriptionId | ObjectId | Y | **unique** (1–1) |
| elderId, userId | ObjectId | Y | Phục vụ lọc / thống kê |
| provider | enum | Y | `VNPAY` · `MOMO` |
| orderId | string | Y | **unique**, 20 ký tự ngẫu nhiên `[A-Z0-9]` |
| amount | int | Y | = `subscriptions.amount` |
| status | enum | Y | `PENDING` · `PAID` · `FAILED` (API trả thêm `EXPIRED` khi `PENDING` quá CFG-09 — tính khi đọc) |
| gatewayTxnId | string | N | `vnp_TransactionNo` / `transId` |
| paidAt | Date | N | |
| ipnLog | object[] | N | `{ at, ok, code }` — không lưu dữ liệu thẻ / ví |

### 1.12 `incidents` (nhóm `incidents`)

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|:---:|---------|
| elderId | ObjectId | Y | |
| source | enum | Y | Nguồn đầu tiên: `CAMERA` · `HEART_RATE` · `SOS` · `WEARABLE_FALL` (CR-05) · `MANUAL` |
| sources | object[] | Y | `{ source, at, cameraId?, confidence? }` — mọi phát hiện gộp vào (QT-05) |
| status | enum | Y | `NEW` · `IN_PROGRESS` · `CLOSED` |
| result | enum | N | `NO_ACTION` · `RESCUED` · `EXTERNAL` · `FAMILY_HANDLED` · `ELDER_OK` (NCT bấm "Tôi ổn" — #93) — có khi `CLOSED` |
| familyResponse | enum | N | `null` (chưa trả lời) · `NEED_HELP` · `SELF_HANDLE` (QT-17) |
| familyRespondedAt | Date | N | |
| handledBy | ObjectId | N | → `users` `MONITOR` (QT-06); `null` = chưa phân công |
| location | object | N | `{ lat, lng, accuracyM, at }` — SOS / ngã vòng tay mới nhất |
| heartRateSeries | object[] | N | `{ bpm, time }` — các bản ghi ngoài ngưỡng lúc phát hiện |
| externalCall | object | N | `{ unit: "AMBULANCE_115"\|"HOSPITAL"\|"OTHER", unitName?, vehicleInfo?, note? }` |
| note | string | N | Ghi chú nội bộ (người thân không thấy) |
| timeline | object[] | Y | `{ at, actorId\|null, action, detail? }` — `CREATED`, `MERGED`, `STARTED`, `DISPATCHED`, `MISSION_STATUS`, `MISSION_CANCELLED`, `REASSIGNED`, `EXTERNAL_CALL`, `FAMILY_RESPONSE`, `ELDER_OK`, `CLOSED` |
| startedAt, closedAt | Date | N | Cho thống kê FR-65 |

Chỉ mục: `{elderId:1}` **unique partial** `{status: {$in: ["NEW","IN_PROGRESS"]}}` (một sự cố mở / NCT — HLD SA-02) ·
`{handledBy:1, status:1}` · `{elderId:1, createdAt:-1}` · `{status:1, createdAt:-1}`.

### 1.13 `media` (nhóm `incidents`)

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|:---:|---------|
| incidentId, elderId | ObjectId | Y | |
| type | enum | Y | `IMAGE` · `VIDEO` |
| status | enum | Y | `UPLOADING` · `READY` · `FAILED` |
| source | enum | Y | `CAMERA` (AI phát hiện, mặc định) · `RESPONDER` (ảnh bằng chứng NV hiện trường chụp khi hoàn tất — FR-52) |
| publicId, resourceType, format | string | N | Cloudinary, thư mục `eldercare/incidents/<incidentId>` |
| capturedAt | Date | Y | |

### 1.14 `rescue_missions` (nhóm `missions`)

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|:---:|---------|
| incidentId, elderId | ObjectId | Y | Incident 1–N (theo thời gian) |
| responderId | ObjectId | Y | → `users` `RESPONDER` |
| assignedBy | ObjectId | Y | → `users` `MONITOR` |
| status | enum | Y | `ASSIGNED` · `HANDLING` · `COMPLETED` · `CANCELLED` (swimlane: Receive → Handle → Complete assignment) |
| assignedAt, handlingAt, completedAt, cancelledAt | Date | N | |
| cancelledBy | enum | N | `MONITOR` · `FAMILY` · `ELDER` (NCT bấm "Tôi ổn") |
| cancelReason | string | N | Bắt buộc khi hủy |
| note | string | N | Ghi chú khi hoàn tất |

Chỉ mục (**ràng buộc ở DB thay cho code**, QT-07):
- `{responderId:1}` unique partial `{status: {$in: ["ASSIGNED","HANDLING"]}}` — 1 nhiệm vụ đang chạy / người.
- `{incidentId:1}` unique partial cùng điều kiện — 1 nhiệm vụ đang chạy / sự cố.
- `{responderId:1, createdAt:-1}` (R01, R03) · `{incidentId:1, assignedAt:1}` (nhiệm vụ của một sự cố — C07).

### 1.15 `notifications` (nhóm `notifications`)

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|:---:|---------|
| userId | ObjectId | Y | Người thân / nhân viên hiện trường |
| type | enum | Y | SRS §3.4 — 14 loại: `INCIDENT_NEW` · `INCIDENT_DISPATCHED` · `INCIDENT_CLOSED` · `SOS_NO_PLAN` · `MISSION_ASSIGNED` · `MISSION_CANCELLED` · `SUBSCRIPTION_ACTIVE` · `DEVICE_OFFLINE` · `WEARABLE_LOW_BATTERY` · `WEARABLE_CHECK_ASSIGNED` · `WEARABLE_CHECK_CANCELLED` · `WEARABLE_CHECK_DONE` · `CAMERA_APPROVED` · `CAMERA_REJECTED` (`WEARABLE_CHANGED` chỉ push máy NCT, không lưu) |
| refId | ObjectId | Y | `incidentId` / `missionId` / `elderId` / `reportId` (kiểm tra vòng) |
| title, content | string | Y | `title = "ElderCare"`; `content` ghi rõ tên NCT + thiết bị (`CONTENTS` trong `notifications.service.js`) — chỉ xem sau khi đăng nhập; push dùng câu chung (QT-15) |
| readAt | Date | N | |

Chỉ mục: `{userId:1, createdAt:-1}`.

### 1.16 `package_histories` (nhóm `billing`, FR-62)

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|:---:|---------|
| packageId | ObjectId | Y | → `service_packages` |
| action | enum | Y | `CREATE` · `UPDATE` |
| changedBy | ObjectId | Y | → `users` `ADMIN` |
| changes | object[] | Y | `{ field: name\|tier\|durationDays\|price\|description\|active, from, to }` — `CREATE`: `from = null`; sửa không đổi gì → không ghi |
| createdAt | Date | Y | (không có `updatedAt`) |

Chỉ mục: `{packageId:1, createdAt:-1}`.

### 1.17 `wearable_events` — nhật ký vòng tay (nhóm `wearables`, FR-63)

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|:---:|---------|
| wearableId | ObjectId | Y | → `wearables` |
| action | enum | Y | `CREATE` · `EDIT_MODEL` · `PAIR` · `UNPAIR` · `RECALL` · `MARK_BROKEN` · `MARK_LOST` · `RESTOCK` · `FOUND` · `AUTO_PENDING_CHECK` · `CHECK_FIXED` · `CHECK_BROKEN` · `CHECK_LOST` |
| fromStatus | enum | N | Trạng thái trước (`CREATE` không có; `RETIRED` chỉ ở dòng chuyển đổi dữ liệu cũ) |
| toStatus | enum | Y | Trạng thái sau |
| elderId | ObjectId | N | NCT đang đeo lúc xảy ra |
| reason, note | string | N | Lý do (bắt buộc khi báo hỏng / mất / nhân viên cập nhật; hệ thống tự ghi), ghi chú |
| by | ObjectId | N | Người làm; trống = hệ thống (job chờ kiểm tra, gỡ khi xóa NCT) |
| createdAt | Date | Y | (không có `updatedAt`) |

Chỉ mục: `{wearableId:1, createdAt:-1}`. Ghi lỗi không làm hỏng thao tác chính (`logEvent` chỉ log).

### 1.18 `wearable_reports` — báo nhân viên trực & kiểm tra vòng (nhóm `wearables`, FR-63, FR-66)

| Trường | Kiểu | Bắt buộc | Ghi chú |
|--------|------|:---:|---------|
| wearableId, elderId | ObjectId | Y | Vòng `PENDING_CHECK` và NCT lúc báo |
| monitorId | ObjectId | Y | NV theo dõi phụ trách NCT lúc báo (`Elder.assignedTo`) |
| message | string | Y | "Vòng EC-0001 của … — lần cuối có tín hiệu dd/MM/yyyy HH:mm" |
| lastSeenAt | Date | N | Lần cuối vòng có tín hiệu (lúc báo) |
| createdBy | ObjectId | Y | Admin báo |
| status | enum | Y | `OPEN` → `ACCEPTED` → `DISPATCHED` → `RESOLVED` |
| acceptedAt | Date | N | NV theo dõi tiếp nhận |
| responderId, dispatchedAt, dispatchedBy | ObjectId, Date, ObjectId | N | NV hiện trường đang được điều (chỉ khi `DISPATCHED`) |
| resolvedAt, resolvedBy | Date, ObjectId | N | Trống `resolvedBy` = vòng bị gỡ khỏi NCT trước khi xong |
| resolution | enum | N | `ASSIGNED` · `BROKEN` · `LOST` (`WEARABLE_CHECK_RESULTS`) |
| reason, note | string | N | Bản sao lý do / ghi chú lúc cập nhật (tab "Đã xử lý") |

Chỉ mục: `{wearableId:1}` **unique partial** `{status: {$in: ["OPEN","ACCEPTED","DISPATCHED"]}}` (`wearableId_active_unique` — mỗi
vòng tối đa 1 lần báo chưa xong) · `{wearableId:1, createdAt:-1}` · `{monitorId:1, status:1, createdAt:-1}` · `{responderId:1,
status:1}` · `{status:1, resolvedAt:-1}`. Đổi index phải chạy `node backend/scripts/migrate-wearable-status.js` trên Atlas.

## 2. Cấu trúc code

### 2.1 Backend (`backend/src`, Express 5, JavaScript — HLD ADR-19)

```
src/
  app.js                 # tạo express app, rate limit, routes, hàm xử lý lỗi duy nhất
  server.js              # kết nối Mongo, http server, socket, deviceMonitor, lắng nghe cổng
  config/  env.js · db.js · constants.js (CFG-01..15, 18, 19; CFG-16 chỉ ở app / CMS) · swagger.json (sinh bởi scripts/swagger.js)
  routes/  auth · me · elders · medicalRecords · cameras · device · incidents · missions · responder · monitor · notifications
           packages · payments · admin · wearableChecks · internal   (.routes.js) — `/responders/available` và `/live/*` khai thẳng ở app.js
  controllers/  admin · auth · billing · cameras · device · elders · incidents · internal · medicalRecords · missions
                notifications · wearableChecks — dòng đầu kiểm đăng nhập (authService.checkLogin), gọi service, trả {data}
  services/     admin · auth · billing · cameras · device · elders · heartRate · incidents · medicalRecords · missions
                notifications · wearables · notWorn (giám sát đeo vòng) · imou (Imou Open Platform) · imouLive (chuyển tiếp HLS Imou)
                — kiểm dữ liệu + vai trò (throw AppError), nghiệp vụ, transaction, gọi model
  models/       User · Profile · Elder · MedicalRecord · Camera · Wearable · WearableEvent · WearableReport · HeartRateReading
                ServicePackage · PackageHistory · Subscription · Payment · Incident · Media · RescueMission · Notification   (.model.js)
  socket/index.js        # namespace /cms, phòng user:<id> · monitors · admins, emit helpers
  jobs/deviceMonitor.js  # setInterval 60 s — việc định kỳ duy nhất (§4.8)
  utils/  enums.js · errors.js (AppError) · validators.js (luật V-xxx) · crypto.js · access.js · push.js · media.js · mediamtx.js
          payGateway.js (VNPay + MoMo)
scripts/  seed.js · swagger.js · fake-ipn.js (giả IPN) · fake-detection.js (giả AI báo ngã) · migrate-wearable-status.js (RETIRED → BROKEN, đổi index)
tests/    Jest + mongodb-memory-server (replica set) — `npm test`
```

**Quy tắc gọi nhau:** route → controller → service → model (không có thư mục `middlewares/`). Controller không gọi model. Service nhóm A cần ghi
collection của nhóm B thì gọi hàm service B (bảng HLD §3.1). Mọi lỗi nghiệp vụ `throw new AppError(code)` — hàm xử lý lỗi cuối `app.js` tra
HTTP status + message theo SRS §3.6.

### 2.2 Kiểm tra trong service (không dùng middleware)

Controller gọi hàm kiểm ở dòng đầu; service kiểm dữ liệu ở đầu hàm. Sai → `throw new AppError(code)`.

| Hàm | Việc | Lỗi |
|-----------|------|-----|
| `authService.checkLogin(req)` → `{ user, channel }` | Đọc `Bearer` JWT `{sub, role, tv, ch}` → `users` theo `sub`; kiểm `tv === tokenVersion`, `status ≠ LOCKED`. `mustChangePassword` **không** chặn (2026-12-15). Vai trò: service tự kiểm (`FORBIDDEN`) | `AUTH_TOKEN_INVALID`, `AUTH_LOCKED` |
| `deviceService.checkDevice(req)` → `elder` | `X-Device-Key` → SHA-256 → `elders` theo `device.keyHash`, `status=ACTIVE`; cập nhật `device.lastSeenAt` nếu cũ hơn 30 s (đặt lại `offlineNotified=false`) | `DEVICE_KEY_INVALID` |
| `authService.checkServiceToken(req)` | `X-Service-Token` = `AI_SERVICE_TOKEN` (so `crypto.timingSafeEqual`) | `AUTH_TOKEN_INVALID` |
| `check.throwIfInvalid({...})` (`utils/validators.js`) | Đầu mỗi hàm service: `check.phone()`, `check.newPassword()`… trả câu lỗi SRS §3.2 → gom thành `details: [{field, message}]` | `VALIDATION_ERROR` |
| `uploadOne(field)` / `uploadDetection` (`utils/media.js`) | `multer.memoryStorage()` gắn trên route có tệp; service kiểm V-FILE: hồ sơ y tế `file` 5 MB; ảnh bằng chứng `photo` JPG/PNG 5 MB (#50); detections ảnh ≤ 2 MB + clip ≤ 20 MB | `VALIDATION_ERROR` |
| Rate limit (`app.js`) | `express-rate-limit`: đăng ký 5 / IP / giờ; gắn máy 10 / phút / IP; đăng nhập 10 / phút / IP (NFR-15); API chung 300 / phút / IP; `trust proxy = 1` (sau Tailscale Funnel); Jest bỏ qua | `RATE_LIMITED` |

**Quyền theo dữ liệu** (`utils/access.js`, gọi ở đầu mỗi service có `:id`):

```js
// Trả elder nếu user được truy cập, ngược lại throw FORBIDDEN / NOT_FOUND (QT-02)
async function canAccessElder(user, elderId, { health = false } = {}) { ... }
//   FAMILY  : elder.familyId == user._id
//   MONITOR : elder.assignedTo == user._id || elder.assignedTo == null
//   ADMIN   : chỉ khi health=false (không camera / nhịp tim / hồ sơ y tế) — biểu đồ #85 đi riêng qua notWorn.service
//   RESPONDER: elder có nhiệm vụ đang chạy của user
async function canAccessIncident(user, incidentId) { ... }  // theo elder + MONITOR: handledBy == user || null
async function canAccessMission(user, missionId) { ... }    // RESPONDER: responderId == user; MONITOR: qua incident
```

### 2.3 Hàm service chính

| Service | Hàm | Ghi chú |
|---------|-----|---------|
| `auth` | `checkLogin`, `checkServiceToken`, `register`, `login`, `logout`, `getMe`, `updateProfile`, `changePassword`, `setPushToken` | JWT ký `jsonwebtoken`; app `expiresIn: '30d'`, CMS `'12h'` (không còn TOTP) |
| `elders` | `list`, `create`, `get`, `update`, `remove`, `createPairCode`, `pairStatus`, `unpairDevice`, `listForMonitor` | `remove` theo QT-12 trong transaction; tiền sử bệnh đọc qua `Elder.history()` (đổi mã cũ sang mã mới) |
| `device` | `checkDevice`, `pair`, `me`, `setPushToken`, `sos`, `ok` | `sos({location, cause})`: `cause='FALL'` → `plan.tier != ADVANCED` → `PLAN_REQUIRED`, khác → `incidents.raise(elderId, 'WEARABLE_FALL', {location})`; `cause='SOS'` (mặc định) như cũ. `ok` → `incidents.elderOk` (#93). `me` trả `{elder:{id, fullName}, plan\|null, wearableCode\|null, wearable\|null, openIncident:{id, status, mission:{status}\|null}\|null}`. Nhịp tim (#46) do `heartRate.ingest` |
| `medicalRecords` | `list`, `create`, `update`, `remove`, `removeAllOfElder` | Kết quả khám = object `exam`; tải tệp lên Cloudinary **trước** khi ghi DB (lỗi ghi DB → xóa tệp); xóa bản ghi → `media.destroy` sau khi xóa DB |
| `cameras` | `list`, `create`, `update`, `remove`, `briefOfElder`, `removeAllOfElder`, `syncLivePaths`, `startLive`, `liveAuth`, `listForAi`, `setStatus`, `refreshImouStatus`, `adminList`, `adminReview` | RTSP đã duyệt + bật → khai đường MediaMTX (`syncPath`); IMOU → `imou.bind / unbind / isOnline / liveUrl`, xem qua `imouLive` |
| `imou` / `imouLive` | `configured`, `bind`, `unbind`, `isOnline`, `liveUrl`, `warmUp` / `playlistUrl`, `playlist`, `pipeSegment`, `forget` | Gọi Imou Open Platform (`IMOU_APP_ID`, `IMOU_APP_SECRET`, `IMOU_DATACENTER`); link HLS nhớ trong bộ nhớ, hết hạn tự lấy lại |
| `wearables` | `toWearable`, `assignedOf`, `release`, `pair`, `unpair`, `autoPendingCheck`, `adminList`, `adminCreate`, `adminImport`, `adminUpdate`, `adminUpdateModel`, `adminDetail`, `adminReport`, `adminReports`, `staffList`, `staffHistory`, `staffResponders`, `staffAccept`, `staffDispatch`, `staffCancelDispatch`, `staffUpdate` | `pair`: `findOneAndUpdate({code, status:'IN_STOCK'}, {status:'ASSIGNED', elderId})` + push `WEARABLE_CHANGED`; mỗi lần đổi trạng thái `logEvent` → `wearable_events`; `staff*` = FR-66 |
| `notWorn` | `list`, `heartRate`, `dueAlerts` | #84, #85; `dueAlerts` cho job (tháo ≥ CFG-18 và chưa cảnh báo trong CFG-18) |
| `heartRate` | `ingest`, `series`, `seriesOf`, `latest`, `latestOf`, `isAbnormal` | `isAbnormal` là **hàm thuần** |
| `billing` | `listPackages`, `listSubscriptions` (ghép `payments` lấy `provider`, `status`), `subscribe`, `getPayment`, `handleVnpayIpn`, `handleMomoIpn`, `paymentIdForReturn`, `activePlan`, `hasPaidTime`, `adminListPackages`, `adminCreatePackage`, `adminUpdatePackage`, `adminPackageHistory`, `adminPackageSubscribers` | `activePlan(elderId)` dùng chung toàn hệ thống (§3); tạo / sửa gói ghi `package_histories` |
| `incidents` | `raise`, `saveEvidence`, `handleDetection`, `openOf`, `reassignOpen`, `list`, `get`, `createManual`, `start`, `recordExternal`, `close`, `familyRespond`, `elderOk`, `notifyClosed` | `raise` là **cửa duy nhất** tạo / gộp sự cố (§4.2) |
| `missions` | `dispatch`, `cancel`, `updateStatus`, `listForResponder`, `get`, `setAvailability`, `listAvailable`, `listOfIncident`, `latestOf`, `runningOf` | §4.4 |
| `notifications` | `notify(userIds, type, refId, about)`, `notifyDevice(elderId, type, refId)`, `familyOf`, `list`, `markRead` | Lưu bản ghi (câu có tên NCT) → `push.send` (câu chung) |
| `admin` | `listUsers`, `getUser`, `createUser`, `updateUser`, `lock`, `unlock`, `resetPassword`, `listElders`, `assign`, `stats`, `exportCsv` | |

### 2.4 Tiện ích

| File | Nội dung (giữ ngắn, mỗi file ≤ ~60 dòng) |
|------|-------------------------------------------|
| `utils/push.js` | **Một hàm** `send(tokens, {type, id, body})` → `sendEachForMulticast({tokens, notification:{title, body}, data:{type, id}, android:{priority:'high', notification:{channelId, visibility:'public'}}})` — `channelId` `sos` (`INCIDENT_NEW`, `SOS_NO_PLAN`, tiêu đề "🚨 SOS KHẨN CẤP") / `mission` / `general`; trả token lỗi để service `$pull`. Không có `FIREBASE_SERVICE_ACCOUNT` → không gửi, bản ghi vẫn lưu. Không retry, không hàng đợi (D-50). |
| `utils/media.js` | `upload(buffer, {folder})` → `{publicId, resourceType, format, bytes}` (`type: 'authenticated'`); `signedUrl({publicId, resourceType, format})` (hạn CFG-15); `destroy({publicId, resourceType})`; middleware `uploadOne(field)`, `uploadDetection` |
| `utils/crypto.js` | `encrypt(text)`, `decrypt(blob)` AES-256-GCM với `FIELD_ENC_KEY`; `sha256(text)`; `randomToken(bytes)` (base64url) |
| `utils/mediamtx.js` | `setPath(cameraId, rtspUrl)` → `POST {MEDIAMTX_API}/v3/config/paths/replace/cam_<id>` body `{source: rtspUrl, sourceOnDemand: true}`; `removePath(cameraId)` → `DELETE …/paths/delete/cam_<id>`. Lỗi chỉ ghi log (xem trực tiếp hỏng không chặn lưu camera). Lúc khởi động `cameras.syncLivePaths()` khai lại mọi camera `enabled`. |
| `utils/payGateway.js` | VNPay: `vnpayPayUrl({orderId, amount, createdAt}, ip)`, `vnpayVerify(query)` (HMAC-SHA512 trên tham số `vnp_*` sắp xếp). MoMo: `momoPayUrl({orderId, amount})` (gọi `/v2/gateway/api/create`), `momoVerify(body)` (HMAC-SHA256). So chữ ký thời gian hằng |

### 2.5 Socket.IO (`socket/index.js`)

- Namespace `/cms`; `io.of('/cms').use()` kiểm token CMS giống `authService.checkLogin` + vai trò `MONITOR`/`ADMIN`.
- Khi kết nối: `join('user:' + id)`; `MONITOR` thêm `join('monitors')`; `ADMIN` thêm `join('admins')`.
- Hàm phát: `emitIncidentNew(incident)` → `handledBy ? 'user:'+handledBy : 'monitors'`; `emitIncidentUpdated(incident)` →
  như trên + phòng người xử lý cũ khi đổi phân công; `emitElderUpdated(elder)` → `assignedTo ? 'user:'+assignedTo : 'monitors'`;
  `emitNotWorn(elder)` → `admins` (`wearable.notWorn`); `emitWearableReport(report)` → `user:<monitorId>` (`wearable.report`,
  kèm `message`); `emitWearableUpdated(wearableId, monitorId)` → `admins` + `user:<monitorId>` (`wearable.updated`).
  Payload chỉ mã (+ `message`) — CMS gọi REST lấy chi tiết.

### 2.6 Dịch vụ `ai` (Python)

`ai/main.py`: vòng lặp 60 s gọi `GET /internal/cameras` (#77) → mỗi camera 1 luồng (`camera.py`) đọc `rtspUrl` bằng OpenCV qua
TCP (camera Imou: link HLS của cloud, đọc như RTSP), thu về 640 px, bộ đệm 10 s khung đã qua model. YOLO26-pose (`MODEL`, mặc
định `yolo26n-pose.pt`) mỗi 0,2 s → luật nằm (`fall_rule.py`: thân ngang + khung rộng hơn cao) với độ tin cậy ≥ CFG-07 liên tục
≥ CFG-07 → ảnh JPG + clip MP4 H.264 10 s (ffmpeg) → `POST /internal/detections` ở luồng riêng (thử lại 3 lần, mỗi 5 s). **Nghỉ
60 s / camera** sau mỗi lần báo. Đọc không được → báo `OFFLINE` (#79) một lần, thử lại thưa dần 5 → 60 s; đọc lại được → `ONLINE`.
`overlay.py`: `AI_DRAW=1` (mặc định) vẽ bộ xương 17 khớp + khung từng người (xanh đứng / ngồi, vàng đang nằm "x / 10 giây",
đỏ đã báo ngã) lên ảnh + clip bằng chứng; `AI_SHOW=1` mở cửa sổ xem trực tiếp. Chỉ nên **một máy** chạy AI (tránh trùng bằng chứng).

### 2.7 App Flutter (`apps/mobile/lib`)

| Thư mục | Nội dung |
|---------|----------|
| `shared/` | `api_client.dart` (Dio, gắn `Bearer` hoặc `X-Device-Key`, đổi `error.code` → câu hiển thị), `push.dart` (FCM `onMessage` / `onMessageOpenedApp` → điều hướng theo FSD §2.5; bật khi build có `--dart-define=FIREBASE_*`), `session.dart` (`flutter_secure_storage`: token, deviceKey), `open_home.dart` (chọn F04 / R01 theo vai trò), `secure_screen.dart` (FLAG_SECURE), `terms.dart`, `theme.dart`, F01–F03, F20 |
| `elder_mode/` | E01–E04; `sos.dart` (gửi SOS độc lập với màn hình — `triggerSos('SOS'\|'FALL')`, GPS ≤ 10 s, thử lại mỗi 10 s); `band_service.dart` (+ `flutter_foreground_task` giữ tiến trình khi tắt màn hình): E03 lấy `wearableCode` từ `GET /device/me` (mỗi 60 s + push `WEARABLE_CHANGED`) → quét BLE tên mã vòng, đọc đặc tính `wearableCode` để chắc đúng vòng, bật notify Heart Rate + `wornState` + `spo2` + `sosButton` + `fallAlert`, đọc pin lúc nối và mỗi 5 phút; mỗi CFG-04 (1 s) thêm `{bpm, spo2, worn, battery, time}` vào đệm RAM (≤ 3600 bản = 1 giờ) và `POST /device/heart-rate` gửi tối đa 300 bản cũ nhất, thành công thì xóa phần đã gửi; mất kết nối → quét lại sau 5 s. `sosButton` / `fallAlert` = 1 → `triggerSos` rồi đưa app lên + mở E04; `PLAN_REQUIRED` → bỏ, không mở E04. *shortcut: BLE chạy ở isolate chính — người dùng vuốt tắt app thì ngắt* |
| `family_mode/` | F04–F19 |
| `responder_mode/` | R01–R03, R03b (`r03b_history_detail_screen.dart`), R04 (`r04_wearable_check_screen.dart`) |

### 2.8 GATT vòng tay (`firmware/band/band.ino`, nRF52840 + MAX30102 + MPU6050 + nút)

Quảng bá tên **`EC-<mã vòng>`** (vd `EC-0007`) + UUID dịch vụ ElderCare. Số nguyên little-endian.

| Dịch vụ / đặc tính | UUID | Thuộc tính | Định dạng |
|--------------------|------|-----------|-----------|
| Heart Rate / Measurement | `0x180D` / `0x2A37` | notify 1 s | Chuẩn SIG: `flags` (bit 1–2 tiếp xúc da) + `uint8 bpm` |
| Battery / Level | `0x180F` / `0x2A19` | read | `uint8` 0–100 |
| ElderCare (dịch vụ riêng) | `4ec10001-1a2b-4c3d-9e8f-0c1d2e3f4a5b` | — | Có trong gói quảng bá để lọc khi quét |
| `wearableCode` | `4ec10002-1a2b-4c3d-9e8f-0c1d2e3f4a5b` | read | UTF-8 ≤ 20 byte = `wearables.code` — app đọc để xác nhận đúng vòng |
| `wornState` | `4ec10003-1a2b-4c3d-9e8f-0c1d2e3f4a5b` | read, notify | `uint8`: 0 không đeo · 1 đang đeo (MAX30102 phát hiện tiếp xúc) |
| `spo2` (CR-05) | `4ec10004-1a2b-4c3d-9e8f-0c1d2e3f4a5b` | read, notify 1 s | `uint8` 70–100; **0** = chưa đo được (máy NCT gửi `null`) |
| `sosButton` (CR-05) | `4ec10005-1a2b-4c3d-9e8f-0c1d2e3f4a5b` | notify | `uint8` 1 — gửi **một lần** khi nút được giữ đủ CFG-12 (3 s); phải thả ra mới bấm lại được |
| `fallAlert` (CR-05) | `4ec10006-1a2b-4c3d-9e8f-0c1d2e3f4a5b` | notify | `uint8` 1 — gửi một lần khi phát hiện ngã theo CFG-17 **lúc đang đeo hoặc vừa thấy da trong 10 s** (`FALL_WORN_GRACE`, D-60); không đeo → bỏ, Serial in `FALL bo qua: vong khong deo`; chờ 30 s mới xét ngã tiếp |

**Phát hiện ngã ở firmware (CFG-17):** MPU6050 gia tốc ±8 g, 50 Hz, tắt gyro (`PWR_MGMT_2 = 0x07`). `a = |(ax, ay, az)|` tính bằng g.
`a < 0,4` → nhớ thời điểm rơi; trong 1 s sau đó `a > 2,5` → va chạm; sau va chạm chờ 0,5 s rồi xét 2 s: mọi mẫu `|a − 1| < 0,3`
→ ngã. Logic nằm trong `firmware/band/fall.h` (`FallDetector::step`, không phụ thuộc Arduino) có bộ tự kiểm `fallSelfTest()` chạy lúc
khởi động (in "fall self-test: PASS" ra Serial). **Nhịp tim / SpO2:** thuật toán Maxim của SparkFun trên 100 mẫu (4 s), tính lại mỗi
1 s; nhịp tim chỉ notify khi hợp lệ và đang đeo.
**Chân (board nice!nano / SuperMini):** SDA P0.17 · SCL P0.20 · nút P0.22 ↔ GND · bật nguồn VCC P0.13.

Vẫn bỏ so với v1.1: `activity`, `config` (ngưỡng ngã là hằng số firmware). SpO2 dùng đặc tính riêng `uint8` thay Pulse Oximeter SIG `0x1822` (định dạng SFLOAT phức tạp, app chỉ cần 1 số).

## 3. Giá trị tính khi đọc (không lưu)

| Giá trị | Công thức | Dùng ở |
|---------|-----------|--------|
| `activePlan(elderId)` | `subscriptions.findOne({elderId, status:'ACTIVE', startDate:{$lte:now}, endDate:{$gt:now}})` → `{tier, endDate, daysLeft: ceil((endDate−now)/1 ngày)}` \| `null` | QT-03, QT-11; F04, F15, C04, C13, `device.me`, `internal/cameras`, `heartRate.ingest`, `incidents.raise` |
| `latestEndDate(elderId)` | `endDate` lớn nhất của bản `ACTIVE` chưa hết → ngày bắt đầu bản mới (QT-04) | `billing.subscribe`, IPN |
| `age` | Từ `dob` theo giờ VN | Mọi màn hiện NCT |
| Trạng thái vòng / máy NCT | `lastSeenAt` cũ hơn CFG-05 → `OFFLINE` ; `null` → `NEVER` | F06, F13, C04, C12 |
| Trạng thái camera | `enabled=false` → `DISABLED`, ngược lại `status` | F10, C04, C12 |
| Duyệt camera | `approval` trống → `APPROVED` | F10, C12, `internal/cameras`, `startLive` |
| BMI | `weight / (height/100)²`, làm tròn 1 số lẻ | F08, F09, C05, C07 |
| Tình trạng đeo vòng | `notWornSince` hoặc `worn=false` → `NOT_WORN`; `worn=true` → `WORN`; còn lại `UNKNOWN`; `overdue` = tháo ≥ CFG-18 | C12 Đang dùng (#84) |
| `payments` hết hạn | `PENDING` và `createdAt + CFG-09 < now` → trả `EXPIRED` | F17 |
| Người cần phân công lại | `assignedTo` rỗng **hoặc** trỏ tới `MONITOR` `LOCKED`, và `activePlan ≠ null` | C13 (QT-14) |

## 4. Sequence ở mức code

Luồng tổng quan ở HLD §4. Phần dưới chỉ ghi các điểm code phải làm đúng.

### 4.1 Gắn máy NCT (FR-12)
1. `elders.createPairCode`: `code = randomToken(16)`; lưu `pairCodeHash = sha256(code)`, `pairCodeExpiresAt = now + CFG-01`. Trả `{code, expiresAt}`.
2. `device.pair({code})`: `findOneAndUpdate({pairCodeHash: sha256(code), pairCodeExpiresAt: {$gt: now}, status:'ACTIVE'}, {$set: {device: {keyHash: sha256(key), pairedAt: now, lastSeenAt: now, offlineNotified:false}}, $unset: {pairCodeHash:1, pairCodeExpiresAt:1}})` với `key = randomToken(32)` → `null` → `PAIR_CODE_INVALID`. Ghi đè `device` = máy cũ mất hiệu lực.
3. `elders.pairStatus`: `{paired: device?.pairedAt > thời điểm tạo mã}` — client gửi kèm `since` = `expiresAt − CFG-01`.

### 4.2 `incidents.raise(elderId, source, payload)` — cửa duy nhất tạo / gộp sự cố
```
plan = billing.activePlan(elderId)
if !plan:                                    # QT-11
    if source == SOS: notifications.notify([elder.familyId], 'SOS_NO_PLAN', elderId)   # WEARABLE_FALL không tới đây: device.sos đã chặn khi không có Advanced
    return { created: false, noPlan: true }
entry = { source, at: now, cameraId?, confidence? }
open = Incident.findOne({ elderId, status: {$in: [NEW, IN_PROGRESS]} })
if open:
    if source == HEART_RATE and open.sources has HEART_RATE: cập nhật heartRateSeries, return (không phát lại)
    $push sources, timeline MERGED; SOS / WEARABLE_FALL → $set location
else:
    try Incident.create({ elderId, source, sources:[entry], status: NEW, handledBy: elder.assignedTo ?? null, ... })
    catch duplicate key (11000): quay lại nhánh gộp      # 2 nguồn cùng lúc — unique partial index
    notifications.notify([elder.familyId], 'INCIDENT_NEW', incident._id)   # chỉ khi tạo mới (FR-46)
socket.emitIncidentNew(incident)
return incident
```
- Media (`CAMERA`): controller `internal.detections` gọi `raise` → tạo 2 bản `media` `UPLOADING` → trả 201 → **không chờ**
  `uploadWithRetry(media, buffer)` (3 lần, cách 5 s) → `READY` + `publicId` hoặc `FAILED`. *ponytail: backend khởi động lại
  giữa chừng → media kẹt `UPLOADING`; chấp nhận ở demo.*
- `createManual` (C05): yêu cầu không có sự cố mở → tạo `IN_PROGRESS`, `handledBy = user`, `source MANUAL`, `startedAt = now`; push `INCIDENT_NEW` người thân như trên.

### 4.3 Nhịp tim (FR-31)
1. `device.heartRate({readings})` (≤ 1200, `time` không ở tương lai, không cũ hơn 1 giờ): `plan.tier != ADVANCED` → `PLAN_REQUIRED`; vòng tay của NCT `ASSIGNED` không có → `WEARABLE_NOT_AVAILABLE`.
2. `insertMany` các bản `worn=true`; cập nhật vòng tay từ bản mới nhất `{battery, worn, lastSeenAt, offlineNotified:false}`;
   `battery < CFG-06` và `lowBatteryNotifiedAt` khác ngày hôm nay → `WEARABLE_LOW_BATTERY`.
3. Lấy bản ghi trong CFG-03 gần nhất → `isAbnormal(rows)`:
```js
function isAbnormal(rows, { low = 45, high = 130, minCount = 6 } = {}) {
  if (rows.length < minCount) return null;
  if (rows.every(r => r.bpm < low)) return 'LOW';
  if (rows.every(r => r.bpm > high)) return 'HIGH';
  return null;
}
```
4. Khác `null` → `incidents.raise(elderId, 'HEART_RATE', {series: rows})`.

### 4.4 Điều nhân viên hiện trường & nhiệm vụ (FR-44, FR-52)
**`missions.dispatch(user, incidentId, responderId)`** — trong `session.withTransaction`:
1. `incident = Incident.findOne({_id, status: 'IN_PROGRESS', handledBy: user._id})` → không có → `INCIDENT_CLOSED` / `FORBIDDEN`.
2. `User.findOneAndUpdate({_id: responderId, role:'RESPONDER', status:'ACTIVE', availability:'AVAILABLE'}, {availability:'BUSY'})` → `null` → `RESPONDER_NOT_AVAILABLE`.
3. `RescueMission.create({incidentId, elderId, responderId, assignedBy, status:'ASSIGNED', assignedAt})` — trùng khóa ở
   index `incidentId` → `INCIDENT_HAS_ACTIVE_MISSION` (transaction hủy, người hiện trường quay lại `AVAILABLE`).
4. `$push timeline DISPATCHED`. Sau commit: `notify([responderId], MISSION_ASSIGNED)`, `notify([familyId], INCIDENT_DISPATCHED)`, `notifyDevice(elder, INCIDENT_DISPATCHED)`, `emitIncidentUpdated`.

**`missions.updateStatus(user, missionId, {status, note}, photo)`** — bảng chuyển hợp lệ `{ASSIGNED:'HANDLING', HANDLING:'COMPLETED'}`;
`COMPLETED` **bắt buộc `photo`** (`check.evidencePhoto`: JPG/PNG ≤ 5 MB):
`findOneAndUpdate({_id, responderId: user._id, status: prev(status)}, {status, <mốc>At: now})` → `null` → `MISSION_INVALID_TRANSITION` (`details.current`).
`COMPLETED` → **tải ảnh lên Cloudinary và chờ xong trước** (lỗi → `MEDIA_UPLOAD_FAILED`, không ghi gì, nhiệm vụ vẫn `HANDLING`), rồi cùng
transaction: `users` → `AVAILABLE`; `incidents` → `CLOSED`, `RESCUED`, `closedAt`; tạo `media` `{type:'IMAGE', source:'RESPONDER',
status:'READY'}`. Transaction lỗi / nhiệm vụ vừa bị hủy → xóa tệp vừa tải. Sau commit: `INCIDENT_CLOSED` (người thân + máy NCT), socket.

**`missions.cancel(user, missionId, reason)`**: chỉ `MONITOR` là `handledBy` của sự cố; trạng thái đang chạy → `CANCELLED`,
người hiện trường → `AVAILABLE`, `MISSION_CANCELLED`.

**`incidents.start`**: `findOneAndUpdate({_id, status:'NEW', $or:[{handledBy:user._id},{handledBy:null}]}, {status:'IN_PROGRESS', handledBy:user._id, startedAt})` → `null` → `INCIDENT_CLOSED` nếu đã đóng, ngược lại `FORBIDDEN` (người khác đã nhận — HLD SA-03).
**`incidents.close` / `recordExternal`**: kiểm `RescueMission.exists({incidentId, status: đang chạy})` → `INCIDENT_HAS_ACTIVE_MISSION`; cập nhật có điều kiện `status ≠ CLOSED`; sau commit push `INCIDENT_CLOSED` (người thân + máy NCT).

**`incidents.familyRespond(user, incidentId, response)`** (FR-46, QT-17) — `canAccessIncident` (người thân của NCT):
- `NEED_HELP`: `findOneAndUpdate({_id, status:{$ne:'CLOSED'}, familyResponse:null}, {familyResponse, familyRespondedAt, $push timeline FAMILY_RESPONSE})` → `null` → `INCIDENT_CLOSED` (đã đóng) hoặc trả bản hiện tại (đã trả lời rồi).
- `SELF_HANDLE` — `withTransaction`: `inc = findOneAndUpdate({_id, status:{$ne:'CLOSED'}}, {status:'CLOSED', result:'FAMILY_HANDLED', familyResponse, familyRespondedAt, closedAt})` → `null` → `INCIDENT_CLOSED`; `m = RescueMission.findOneAndUpdate({incidentId, status:{$in:['ASSIGNED','HANDLING']}}, {status:'CANCELLED', cancelledAt, cancelledBy:'FAMILY', cancelReason:'Người thân tự xử lý'})`; có `m` → `users` của `m.responderId` → `AVAILABLE`. Sau commit: `m` → `MISSION_CANCELLED`; `notifyDevice(elder, INCIDENT_CLOSED)`; `emitIncidentUpdated`.

**`incidents.elderOk(elderId)`** (#93 — NCT bấm "Tôi ổn"): `open = openOf([elderId])` → không có → `INCIDENT_CLOSED`. `withTransaction`
giống `SELF_HANDLE` nhưng `result:'ELDER_OK'`, timeline `ELDER_OK`, nhiệm vụ `cancelledBy:'ELDER'`, lý do "NCT tự báo đã ổn". Sau
commit: `emitIncidentUpdated`; `m` → `MISSION_CANCELLED`; `notify(familyOf(elderId), INCIDENT_CLOSED)` (máy NCT tự thấy qua E03).

### 4.5 Đăng ký gói & IPN (FR-21, FR-22)
1. `subscribe`: gói `active` (khác → `PACKAGE_INACTIVE`); `plan = activePlan` — có và `plan.tier ≠ package.tier` →
   `SUBSCRIPTION_TIER_CONFLICT`; `acceptTerms && acceptCamera` bắt buộc → tạo `subscriptions` `PENDING` + `payments`
   `PENDING` → `createPayUrl` (lỗi → cả hai `FAILED`, `PAYMENT_GATEWAY_ERROR`).
2. IPN: `verify` sai → VNPay `{RspCode:'97'}` / MoMo 400; không thấy đơn → `'01'`; `amount` lệch → `'04'`; cổng báo thất bại →
   `updateOne({orderId, status:'PENDING'}, {status:'FAILED'})` + `'00'`.
3. Thành công — `withTransaction`: `r = Payment.updateOne({orderId, status:'PENDING'}, {status:'PAID', paidAt, gatewayTxnId})`;
   `r.modifiedCount === 0` → đã xử lý → `'02'` (VNPay) / 204. Ngược lại `start = max(now, latestEndDate)`, `end = start +
   durationDays` → subscription `ACTIVE`. Sau commit: `SUBSCRIPTION_ACTIVE`, `emitElderUpdated` (C13 "Chưa phân công").
4. `GET /payments/return`: trang HTML tĩnh "Quay lại ứng dụng" (nút `eldercare://payment-result?paymentId=`) — **không** đổi dữ liệu.

### 4.6 Đăng nhập (FR-02) — không còn TOTP
1. `login({phone, password, channel})`: không thấy → `AUTH_INVALID`; đang khóa tạm → `AUTH_TEMP_LOCKED`; sai mật khẩu →
   `failedLogins++`, tới CFG-10 → `lockedUntil = now + 15 phút` → `AUTH_TEMP_LOCKED`. `status=LOCKED` → `AUTH_LOCKED`. Kênh sai
   vai trò → `FORBIDDEN`. Đúng → `failedLogins = 0`, trả `{token, me}` cho **mọi vai trò** (Admin bỏ bước TOTP 2026-12-09).
2. `logout`: `$pull fcmTokens`, `tokenVersion++` (đăng xuất mọi máy — đủ cho demo; một người một máy); `RESPONDER` → `BUSY`.
3. `changePassword`: sai mật khẩu hiện tại → `AUTH_WRONG_PASSWORD` (tính CFG-10); trùng cũ → `VALIDATION_ERROR`; đúng →
   `mustChangePassword = false`, `tokenVersion++`, trả **token mới** cho phiên hiện tại (FR-04 giữ phiên hiện tại).
4. Mật khẩu tạm (`admin.createUser`, `admin.resetPassword`): 12 ký tự, `mustChangePassword = true`; `checkLogin` **không** chặn.

### 4.7 Xem trực tiếp (FR-41)
`startLive(user, cameraId)`: `canAccessElder(…, {health:true})`; chưa duyệt → `CAMERA_NOT_APPROVED`; RTSP: `enabled && status==='ONLINE' && MEDIAMTX_HLS` → khác `LIVE_NOT_AVAILABLE` →
`token = jwt.sign({purpose:'live', cam: id}, secret, {expiresIn: CFG-11})` → `{hlsUrl: PUBLIC_URL + '/live/cam_'+id+'/index.m3u8?token='+token, token, expiresAt}`.
Backend chuyển tiếp `/live/*` sang `MEDIAMTX_HLS` (giữ `?token` + header `Authorization`; luồng đứt chỉ đóng yêu cầu đó — `stream.pipeline`).
MediaMTX chỉ có đường `cam_<id>` cho camera RTSP **bật + đã duyệt** (`syncPath`, khai lại mọi camera lúc backend khởi động).
`POST /internal/live-auth` (MediaMTX gửi `{action, path, query, …}`): `action==='read'`, token hợp lệ, `purpose='live'`,
`'cam_'+cam === path` → 200; còn lại 401. *(MediaMTX gọi hook cả khi tải từng đoạn HLS — token còn hạn thì vẫn xem tiếp,
hết CFG-11 thì dừng.)*
Camera **Imou** (2026-12-16, `imouLive.service`): không qua MediaMTX. `startLive` hỏi cloud online → lấy link HLS
(`imou.liveUrl`, nhớ trong bộ nhớ) → `hlsUrl = PUBLIC_URL + '/live/imou/cam_'+id+'/index.m3u8?token='`. `GET …/index.m3u8`
kiểm vé như `live-auth`, tải playlist của cloud (lỗi → lấy link mới, thử lại 1 lần) và đổi mỗi đoạn thành `seg?u=<base64url>&token=`;
`GET …/seg` chỉ chuyển tới máy chủ `*.imoulife.com` / `*.easy4ipcloud.com` (chặn SSRF), stream nguyên nội dung.

### 4.8 `jobs/deviceMonitor.js` (FR-33, FR-63, FR-13)
`setInterval(checkOnce, 60_000)` — việc định kỳ duy nhất; mỗi lượt:
1. **Mất kết nối** (QT-10): vòng `ASSIGNED` có `lastSeenAt < now − CFG-05` và chưa báo → **đánh dấu trước** (`updateOne({_id,
   offlineNotified:{$ne:true}}, {offlineNotified:true})`) rồi mới `DEVICE_OFFLINE` "Vòng tay" tới người thân (2 lượt chồng nhau vẫn
   chỉ báo 1 lần). Tương tự `elders.device` ("Điện thoại"). Nơi nhận dữ liệu đặt lại `offlineNotified = false`.
2. **Camera Imou:** `cameras.refreshImouStatus()` hỏi cloud từng camera Imou bật → `setStatus` (đổi ONLINE → OFFLINE thì push
   `DEVICE_OFFLINE` "Camera …"). Camera RTSP không qua job: `ai` gọi #79 → `setStatus` push ngay.
3. **Chờ kiểm tra:** `wearables.autoPendingCheck()` — vòng `ASSIGNED` không tín hiệu quá CFG-19 (24 giờ) → `PENDING_CHECK` (vẫn gắn
   NCT), nhật ký `AUTO_PENDING_CHECK` (by = hệ thống), socket `wearable.updated`.
4. **Tháo vòng quá lâu:** `notWorn.dueAlerts()` — vòng tháo ≥ CFG-18 (12 giờ) và chưa cảnh báo trong 12 giờ qua → cập nhật
   `notWornAlertedAt`, `notWornAlertCount++` → `socket.emitNotWorn(elder)` tới phòng `admins`. Không push người thân / máy NCT.

### 4.9 Đổi phân công (FR-64)
`admin.assign({elderIds, monitorId})`: người nhận `MONITOR` `ACTIVE` → `Elder.updateMany({_id:{$in}}, {assignedTo})` →
`Incident.updateMany({elderId:{$in}, status:{$in:[NEW, IN_PROGRESS]}}, {handledBy: monitorId, $push timeline REASSIGNED})` →
socket `incident.new` tới người mới, `incident.updated` tới người cũ, `elder.updated`.

## 5. Lỗi & trạng thái

### 5.1 Mã lỗi
Danh sách mã, HTTP và câu hiển thị: **SRS §3.6** (một nguồn duy nhất — `utils/errors.js` chép nguyên bảng đó). Mã → nơi phát sinh:

| Mã | Phát sinh ở |
|----|-------------|
| `AUTH_*` | `auth.service` (`checkLogin`, `login`, `changePassword`). `PASSWORD_CHANGE_REQUIRED` còn trong `errors.js` nhưng không nơi nào phát (QT-13) |
| `DEVICE_KEY_INVALID` | `deviceService.checkDevice` |
| `PAIR_CODE_INVALID` | `device.pair` |
| `CAMERA_LIMIT`, `LIVE_NOT_AVAILABLE`, `CAMERA_NOT_APPROVED` | `cameras.service` |
| `WEARABLE_NOT_AVAILABLE` | `wearables.pair`, `device.heartRate` |
| `PLAN_REQUIRED` | `wearables.pair`, `heartRate.*`, `device.heartRate` |
| `PACKAGE_INACTIVE`, `SUBSCRIPTION_TIER_CONFLICT`, `PAYMENT_GATEWAY_ERROR` | `billing.subscribe` |
| `MEDIA_UPLOAD_FAILED` | `missions.updateStatus` |
| `ELDER_HAS_ACTIVE_SUBSCRIPTION` | `elders.remove` |
| `RESPONDER_NOT_AVAILABLE`, `RESPONDER_HAS_ACTIVE_MISSION`, `MISSION_INVALID_TRANSITION` | `missions.service` |
| `INCIDENT_CLOSED`, `INCIDENT_HAS_ACTIVE_MISSION` | `incidents.service` (gồm `familyRespond`, `elderOk`), `missions.dispatch` |
| `VALIDATION_ERROR` theo ô `serial` / `deviceCode` / `provider` | `cameras.service`, `imou.service` (gắn camera Imou) |
| `VALIDATION_ERROR` ô `report` / `monitor` / `wearableId` / `action` | `wearables.service` (FR-63, FR-66) |

Lỗi không lường trước → `INTERNAL_ERROR` 500, log stack (không PII).

### 5.2 Bảng trạng thái

| Thực thể | Trạng thái | Chuyển | Ai / cái gì làm |
|----------|-----------|--------|-----------------|
| `users` | `ACTIVE` ⇄ `LOCKED` | khóa / mở | Admin (FR-60, FR-61) |
| `users.availability` | `AVAILABLE` ⇄ `BUSY` | công tắc; giao → `BUSY`; xong / hủy → `AVAILABLE`; đăng xuất → `BUSY` | NV hiện trường, `missions` |
| `elders` | `ACTIVE` → `DELETED` | xóa (QT-12) | Người thân |
| `wearables` | `IN_STOCK` → `ASSIGNED` → `IN_STOCK`; `ASSIGNED` quá 24 giờ không tín hiệu → `PENDING_CHECK` (job) → `ASSIGNED` / `BROKEN` / `LOST` (nhân viên); `IN_STOCK` / `ASSIGNED` → `BROKEN` / `LOST` → `IN_STOCK` | ghép / gỡ / thu hồi / báo hỏng / mất / tự chuyển chờ kiểm tra / nhân viên cập nhật | Người thân, Admin, hệ thống, NV theo dõi / NV hiện trường |
| `subscriptions` | `PENDING` → `ACTIVE` \| `FAILED` | IPN | Cổng |
| `payments` | `PENDING` → `PAID` \| `FAILED` | IPN / lỗi tạo giao dịch | Cổng, `billing` |
| `incidents` | `NEW` → `IN_PROGRESS` → `CLOSED`; `NEW` → `CLOSED` (`NO_ACTION`, `FAMILY_HANDLED`, `ELDER_OK`) | QT-09, QT-17, FR-32 | NV theo dõi, `missions` (`RESCUED`), người thân (`FAMILY_HANDLED`), máy NCT (`ELDER_OK`) |
| `rescue_missions` | `ASSIGNED` → `HANDLING` → `COMPLETED`; `ASSIGNED`/`HANDLING` → `CANCELLED` | QT-08, QT-17 | NV hiện trường / NV theo dõi / người thân / NCT |
| `media` | `UPLOADING` → `READY` \| `FAILED` | tải Cloudinary | `incidents`, `missions` (ảnh bằng chứng) |
| `cameras.status` | `ONLINE` ⇄ `OFFLINE` | RTSP: `ai` báo; IMOU: `deviceMonitor` / `startLive` hỏi cloud | `ai`, hệ thống |
| `cameras.approval` | (thêm) `PENDING` → `APPROVED` \| `REJECTED`; `REJECTED` / đổi nguồn hình của `APPROVED` → `PENDING` | duyệt / sửa | Admin (#72b), người thân |
| `wearable_reports` | `OPEN` → `ACCEPTED` → `DISPATCHED` ⇄ `ACCEPTED` (hủy điều) → `RESOLVED` | FR-66 | Admin, NV theo dõi, NV hiện trường, hệ thống (gỡ vòng) |

## 6. Bảo mật ở mức thiết kế

| Mối đe dọa | Biện pháp |
|-----------|-----------|
| Đoán mật khẩu | argon2id; khóa tạm CFG-10; đăng nhập 10 / phút / IP (Admin **không** còn TOTP — bỏ 2026-12-09) |
| Đánh cắp token | Hạn 30 ngày / 12 giờ; `tokenVersion` thu hồi; HTTPS qua Funnel |
| Xem dữ liệu NCT người khác | `utils/access.js` ở mọi service có `:id`; test phân quyền cho từng vai trò |
| Lộ RTSP | 🔒 AES-256-GCM; không trả `rtspUrl` ra API; Safety Code camera Imou không lưu |
| Lộ hồ sơ y tế / CCCD / lịch thuốc | Lưu chữ thường (D-67); kiểm quyền theo từng NCT ở mọi API (`utils/access.js`); ổ đĩa Atlas mã hóa sẵn |
| Lộ media | Cloudinary `authenticated`; URL tải có hạn CFG-15 |
| Mạo danh máy NCT | Khóa thiết bị 256 bit, lưu băm; mã QR 128 bit, 5 phút, dùng 1 lần |
| IPN giả / lặp | Kiểm chữ ký, số tiền, cập nhật có điều kiện trong transaction |
| Gọi API nội bộ từ ngoài | `/api/v1/internal/*` nằm **chung cổng 3000** (không có listener riêng) → chỉ dựa vào `X-Service-Token` (= `AI_SERVICE_TOKEN`, so thời gian hằng; trống → luôn từ chối). #80 không có header nhưng chỉ trả lời vé xem có hợp lệ không. **Chủ dự án chấp nhận (2026-12-17)** cho bản demo: qua Funnel ai cũng gọi tới được cửa này, nên `AI_SERVICE_TOKEN` phải là chuỗi ngẫu nhiên dài (≥ 32 byte) và không commit |
| SSRF qua chuyển tiếp HLS Imou | `/live/imou/…/seg?u=` chỉ chuyển tới `*.imoulife.com` / `*.easy4ipcloud.com`, phải có vé xem đúng camera |
| Push lộ thông tin | Chỉ `type` + mã, tiêu đề chung |

## 7. Truy vết FR → service / collection / endpoint

Endpoint đánh số theo [api-spec §2](api-spec.md); màn hình theo [FSD §8](../ba/FSD.md).

| FR | Service | Collection | Endpoint # |
|----|---------|-----------|-----------|
| FR-01 | auth.register | users, profiles | 1 |
| FR-02 | auth.login / logout / setPushToken | users | 2, 5, 9 |
| ~~FR-03~~ | — (bỏ 2026-12-09) | — | — |
| FR-04 | auth.changePassword, admin.resetPassword | users | 8, 64 |
| FR-05 | auth (me) | profiles | 6, 7 |
| FR-10 | elders | elders | 10–14 |
| FR-11 | medicalRecords (+ elders.get cho tiền sử) | medical_records, elders | 12, 18–21 |
| FR-12 | elders.createPairCode / pairStatus / unpairDevice, device.pair / setPushToken | elders | 15–17, 42, 44 |
| FR-13 | cameras, imou | cameras | 22–25, 72b |
| FR-14 | wearables.pair / unpair, device.me | wearables, wearable_events | 27, 28, 43 |
| FR-20 | billing.listPackages / listSubscriptions | service_packages, subscriptions | 31, 32 |
| FR-21 | billing.subscribe / getPayment | subscriptions, payments | 33, 34, 37 |
| FR-22 | billing.handle*Ipn | payments, subscriptions | 35, 36 |
| FR-30 | internal → incidents.raise | incidents, media, cameras | 77, 78 |
| FR-31 | device.heartRate → heartRate.ingest | heart_rate_readings, wearables, incidents | 46 |
| FR-32 | device.sos → incidents.raise; device.ok → incidents.elderOk | incidents, rescue_missions | 45, 93 |
| FR-34 | firmware `fallStep` → device.sos (`cause=FALL`) → incidents.raise | incidents | 45 |
| FR-33 | cameras.setStatus / refreshImouStatus, deviceMonitor, device.me | cameras, wearables, elders | 43, 46, 79 |
| FR-40 | elders.listForMonitor | elders | 51, 12 |
| FR-41 | cameras.startLive, internal live-auth, imouLive | cameras | 26, 80, `/live/*` |
| FR-42 | heartRate.series / latest, medicalRecords.list | heart_rate_readings, medical_records | 29, 30, 18 |
| FR-43 | incidents.list + socket | incidents | 38 |
| FR-44 | incidents.*, missions.dispatch / cancel / listAvailable | incidents, rescue_missions, users | 39, 52–58 |
| FR-45 | incidents.list / get | incidents, media, rescue_missions | 38, 39 |
| FR-46 | incidents.familyRespond | incidents, rescue_missions, users | 39, 81 |
| FR-50 | missions.setAvailability | users | 47 |
| FR-51 | missions.listForResponder / get | rescue_missions | 48, 49 |
| FR-52 | missions.updateStatus | rescue_missions, incidents, media | 50 |
| FR-53 | missions.listForResponder / get | rescue_missions, media | 48, 49 |
| FR-55 | notifications | notifications | 40, 41 |
| FR-60, FR-61 | admin users | users, profiles | 59–65 |
| FR-62 | billing (admin) | service_packages, package_histories, subscriptions | 66, 66b, 67, 68, 68b |
| FR-63 | wearables (admin), notWorn, cameras (admin), deviceMonitor | wearables, wearable_events, wearable_reports, cameras | 69–72, 70b, 71b, 71c, 72b, 82–85 |
| FR-64 | admin.listElders / assign | elders, incidents | 73, 74 |
| FR-65 | admin.stats / exportCsv | payments, subscriptions, incidents, rescue_missions | 75, 76 |
| FR-66 | wearables.staff* | wearable_reports, wearables, wearable_events | 86–92 |

---

## ✅ Checklist trước GATE-3 (duyệt lại theo CR-03)
- [x] 14 collection khớp ERD mới nhất của RDS; chỗ sửa ERD ghi ở §1.1 (E-1..E-8). v2.4: thêm 3 collection ngoài ERD (§1.16–§1.18) — nhóm cần bổ sung vào ERD của RDS.
- [x] Ràng buộc đồng thời dùng unique partial index + cập nhật có điều kiện (sự cố mở, nhiệm vụ đang chạy, điều người, IPN).
- [x] Không còn bộ chạy job; giá trị theo thời gian tính khi đọc (§3).
- [x] FCM gói trong 1 hàm `utils/push.js`; không OTP; không TOTP (bỏ 2026-12-09).
- [x] 35 / 35 FR có service + collection + endpoint (§7) — FR-03 bỏ, FR-66 thêm.
- [x] v2.4: đối chiếu `backend/src` (model, enum, hằng số, route, service) ngày 2026-12-17.
- [ ] Chủ dự án duyệt CR-03.
