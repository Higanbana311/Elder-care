# API Specification — ElderCare backend

| Phiên bản | v1.1 | Ngày | 2026-12-05 | Trạng thái | DONE — chờ duyệt CR-02 |
|-----------|------|------|------------|-----------|------------------------|

> **v1.0 so với v0.2:** CR-02 đổi phạm vi (D-19..D-38) — viết lại toàn bộ danh mục endpoint theo hợp đồng CR-02 §10 (đánh số lại 1..151). **Bỏ** mọi endpoint bác sĩ, cơ sở y tế, đặt lịch khám, bệnh án, tài liệu, chỉ số nhập tay, ngưỡng theo NCT, thuốc/liều, cẩm nang, thiết bị đeo của hãng, `POST /elder/pair`, `GET /elder/sync`. **Thêm:** gắn máy NCT bằng QR do máy NCT xin (`/elder/pair-codes` + `pollToken`, `/elders/{id}/bind-device`), gói Free/Premium và thanh toán VNPay/MoMo (IPN), vòng tay & chỉ số, ca sự cố/điều đội/ca trực cho CMS 3 vai trò, hồ sơ sức khỏe/thẻ y tế/báo cáo tuần, chăm sóc tại nhà, Socket.IO `/admin/ws`. Kiểu xác thực: `USER` (người thân), `ELDER`, `CMS` (3 vai trò), `SERVICE`, `GATEWAY`.

> Bản này đã áp các chốt **R-01..R-25** (hợp đồng CR-02 §14): `pairCode` 8 ký tự (QR + nhập tay), gắn máy không đổi `elders.status`, namespace `/admin` + `/family`, `VitalPoint.active`, push `LIVE_WATCH`, visit nháp, `autoPublished`, `?mine=true` cho SPC, mã lỗi R-18.

Căn cứ: Hợp đồng phạm vi CR-02 · [SRS v1.0](../ba/SRS.md) · [HLD v1.0](HLD.md) · [LLD v1.0](LLD.md) · [FSD v1.0](../ba/FSD.md). File này là **hợp đồng API**: dev code theo, tester viết case theo.
*(v1.1, 2026-12-05: endpoint không đổi; chỉ đổi công cụ Swagger theo backend Express.)*
OpenAPI/Swagger **sinh từ code** (`swagger-autogen` đọc `routes/`, xem ở `/api/docs` — LLD §2) ở B4 để đối chiếu khi nghiệm thu GATE-4 — không viết YAML tay. Mâu thuẫn giữa code và file này → file này (đã duyệt) thắng.

## 1. Quy ước chung *(khai một lần — endpoint không lặp lại)*

### 1.1 Địa chỉ & định dạng
- **Base URL:** dev `http://localhost:3000/api/v1` · demo `https://<may>.<tailnet>.ts.net/api/v1` (Tailscale Funnel). API nội bộ `/internal/*` chỉ trên mạng Docker, **không** có tiền tố `/api/v1`, không qua Funnel.
- JSON UTF-8. Thời điểm: ISO 8601 có múi giờ, server trả `+07:00`. Ngày thuần `YYYY-MM-DD`, tháng `YYYY-MM`. Tiền: số nguyên VND.
- `id` là chuỗi 24 hex (ObjectId). Tên trường & giá trị enum **khớp LLD**.

### 1.2 Xác thực
| Kiểu | Header | Dùng cho |
|------|--------|----------|
| `USER` | `Authorization: Bearer <accessToken>` (JWT 15 phút, claim `role = FAMILY`) | App — Chế độ người thân |
| `ELDER` | `X-Device-Key: <deviceKey>` | App — Chế độ NCT (`/elder/*`, trừ `pair-codes`) |
| `CMS` | `Authorization: Bearer <accessToken>` (JWT 15 phút, claim `scope = cms`, `role = ADMIN \| STAFF \| SPECIALIST`; nhàn rỗi 30 phút → refresh bị từ chối) | Web CMS (`/admin/*`) |
| `SERVICE` | `X-Service-Token: <token>` | Dịch vụ `ai`, MediaMTX (`/internal/*`) |
| `GATEWAY` | Không header — **chữ ký trong tham số** (`vnp_SecureHash` / `signature`) | IPN VNPay, MoMo |

Cột **Quyền** ở §2 (theo hợp đồng CR-02 §10): `PUB` công khai · `FAM` người thân có liên kết ACTIVE với NCT (ngang quyền) · `FAMILY` người thân bất kỳ đã đăng nhập · `ELD` máy NCT (NCT của chính thiết bị) · `STF` nhân viên theo dõi · `SPC` chuyên viên y tế · `ADM` admin · `CMS` mọi vai trò CMS · `CMS-H` NV/CV có quyền dữ liệu sức khỏe của NCT (phụ trách NCT Premium **hoặc** xử lý / được nhờ trong ca đang mở — LLD §6) · `SVC` nội bộ · `GW` cổng thanh toán. Ký hiệu **ⓟ** = thêm `PremiumGuard` (NCT Free → `PREMIUM_REQUIRED`).
`USER`/`CMS` có `mustChangePassword = true` chỉ gọi được đổi mật khẩu, đăng xuất, `GET /me` / `GET /admin/me` (còn lại → `PASSWORD_CHANGE_REQUIRED`).

### 1.3 Envelope
- **Thành công:** HTTP 200 (đọc/cập nhật) hoặc 201 (tạo mới) · body `{ "data": <kết quả> }`. Không có nội dung: 204, body rỗng. Đã nhận xử lý bất đồng bộ: 202.
- **Lỗi:** body `{ "error": { "code": "CASE_TAKEN", "message": "Trần Văn Nam đã nhận ca lúc 09:42.", "details": {...} } }`.
  - `code`: mã ở [LLD §5.1](LLD.md). `message`: tiếng Việt, hiển thị được ngay. `details`: tùy mã — `VALIDATION_ERROR` là `[{ "field": "phone", "message": "Số điện thoại không hợp lệ" }]`.
- **Ngoại lệ không dùng envelope:** `GET /payments/vnpay/ipn` (trả `{RspCode, Message}`), `POST /payments/momo/ipn` (204), `GET /payments/vnpay/return` (302), `POST /internal/live-auth` (200/401 rỗng), `GET /files/{fileId}` (nhị phân).
- **HTTP status:** 400 validate · 401 chưa xác thực · 403 không có quyền / cần Premium · 404 không tìm thấy / không được biết · 409 xung đột trạng thái nghiệp vụ · 410 hết hạn lưu trữ · 413 tệp quá lớn · 423 tạm khóa · 429 quá tần suất · 5xx lỗi hệ thống.
- **Mã lỗi chung mọi endpoint** *(không lặp ở từng endpoint)*: `VALIDATION_ERROR`, `UNAUTHENTICATED`, `PASSWORD_CHANGE_REQUIRED`, `FORBIDDEN`, `NOT_FOUND`, `RATE_LIMITED`, `INTERNAL_ERROR`; với `ELDER`: `DEVICE_REVOKED`; với endpoint ⓟ: `PREMIUM_REQUIRED`.

### 1.4 Phân trang & lọc
Danh sách có phân trang nhận `page` (từ 1, mặc định 1), `size` (mặc định 20, tối đa 100) → `data: { "items": [...], "page": 1, "size": 20, "total": 57 }`. Sắp xếp mặc định ghi ở từng endpoint. CMS: mọi danh sách nhận thêm `q` (tìm), `sort`.

### 1.5 Ràng buộc trường
Cột "Ràng buộc" tham chiếu **mã validate SRS v1.0** (V-PHONE, V-NAME, V-PASS, V-PIN) hoặc **bảng validate của FR** — không chép lại. Thông báo lỗi trong `details[].message` dùng **đúng câu SRS**.

### 1.6 Đối tượng dùng chung
Tên in nghiêng = tham chiếu. Đối tượng trả cho `ADM` (và cho `STF`/`SPC` không có `CMS-H`) là **bản metadata**: bỏ mọi trường đánh dấu 🩺.

| Đối tượng | Trường |
|-----------|--------|
| *User* | `id, phone, fullName, status, mustChangePassword` |
| *Tokens* | `accessToken, accessExpiresAt, refreshToken` |
| *CmsUser* | `id, email, fullName, phone, role, onDuty, onDutySince, status, mustChangePassword, lastActiveAt` |
| *ElderSummary* | `id, fullName, age, gender, status, plan, premiumUntil, premiumDaysLeft, badges: {openEventId, openCaseId, cameraOffline:bool, devicePaired:bool, bandState, renewSoon:bool}, openIncident: {type, status, eventId, caseId\|null, since}\|null` (R-21 — tóm tắt sự kiện/ca đang mở; `bandState` theo LLD §3.2, `null` khi Free) |
| *Elder* | *ElderSummary* + `dateOfBirth, phone, address, area: {id, name}\|null, geo, liveViewAllowed, centerConsent:bool, device: {model, lastSeenAt, permissions, fallServiceRunning}\|null, assignedStaff: {fullName, phone}\|null, assignedSpecialist: {fullName}\|null` |
| *Member* | `userId, fullName, phoneMasked, linkedAt, isMe` |
| *SosContact* | `order, userId\|null, name, phone, relation\|null` |
| *Camera* | `id, elderId, name, host, port, status, statusChangedAt, lastFrameAt, pausedUntil, indefinitePause:bool` (không bao giờ có mật khẩu) |
| *Event* | `id, elderId, elderName, type, source, sources: [{source, at, cameraName?, confidence?}], status, planAtDetect, detectedAt, countdownEndsAt, alertingAt, repeatCount, ack: {userId, fullName, at}\|null, resolved: {userId, fullName, at}\|null, outcome, note🩺, caseId, elderOkLateAt, noRecipients, media🩺: [{fileId, kind, url, expired:bool}], detail🩺: {metric, value, direction}\|null, sos: {callTarget, calledPhone, location: {lat,lng,accuracyM,at}\|null, locationUnavailable, mapUrl}\|null` |
| *IncidentCase* (CMS) | `id, elder: {id, fullName, age, gender, phone, address, area, plan, assignedStaffId, assignedSpecialistId}, type, sources[], status, createdAt, escalatedAt, handler: {id, fullName}\|null, takenAt, consultSpecialist: {id, fullName}\|null, familyAck: {fullName, at}\|null, events: Event[], dispatches: Dispatch[], timeline: [{at, kind, byName, text🩺}], outcome, outcomeDetail: {id, name}\|null, closeNote🩺, closedAt, overdue:bool, mine:bool, cameras: [{id, name, status}], familyContacts: [{fullName, phone}]` |
| *CaseProgress* (người thân) | `id, elderId, status, createdAt, escalatedAt, handler: {fullName}\|null, takenAt, dispatches: [{status, teamType, etaMinutes, calledAt, arrivedAt}], timeline: [{at, kind, text}]` (chỉ mục `visibleToFamily`), `outcome, closedAt` |
| *Dispatch* | `id, caseId, fieldTeamId, team: {name, phone, type}, status, calledAt, enRouteAt, arrivedAt, doneAt, cancelledAt, etaMinutes, note` |
| *FieldTeam* | `id, name, phone, type, areas: [{id, name}], note, active` |
| *Band* | `id, code, status, displayState, battery, lastDataAt, stateSince, pairedAt, recoverDue` (`recoverDue` chỉ CMS) |
| *VitalPoint* | `t, hrAvg, hrMin, hrMax, spo2Avg, spo2Min, worn, active` (theo phút: `active` bool; theo giờ: `worn` = `wornMinutes`, `active` = `activeMinutes` — R-02) 🩺 |
| *Plan* | `id, name, months, price, pricePerMonth, description, active` |
| *Subscription* | `elderId, plan, premiumUntil, daysLeft, status: "ACTIVE"\|"EXPIRED"\|null, startAt, lastPlan: {name, months}\|null, remindDays: [7, 1], band: {code, displayState}\|null, assignedStaff, assignedSpecialist` |
| *Payment* | `id, orderCode, elderId, elderName, payerName, purpose, plan: {name, months}\|null, visit: {serviceName, scheduledDate, slot}\|null, visitId, provider, amount, status, payUrl (chỉ khi PENDING), expiresAt, paidAt, failureCode, refundStatus, refundDue, lateIpn, createdAt` |
| *HealthProfile* 🩺 | `bloodType, heightCm, weightKg, chronicDiseases[], allergies[], noKnownAllergy, medicationsNote, history, mobility, emergencyNote, isComplete, version, updatedBy: {type, name}, updatedAt` |
| *EmergencyCard* 🩺 | `fullName, age, gender, bloodType, chronicDiseases[], allergies[], noKnownAllergy, medicationsNote, mobility, emergencyNote, address, sosContacts: SosContact[], centerHotline, assignedStaff: {fullName, phone}\|null, lastVitals: {hr, spo2, at}\|null` |
| *WeeklyReport* | `id, elderId, elderName, weekStart, weekEnd, status, metrics🩺, flags🩺, comment🩺, recommendations🩺[], specialist: {fullName}\|null, publishedAt, autoPublished:bool, generatedAt` (người thân chỉ nhận `PUBLISHED`; `autoPublished` → hiện "Chưa có nhận xét của chuyên viên" — R-16) |
| *HomeVisit* | `id, elderId, elderName, origin, centerReason, service: {id, name}, scheduledDate, slot, address, scheduledAt, status, paid, paymentId, fieldTeam: {name, phone}\|null, note🩺, result🩺, cancelledAt, cancelReason, quotaForfeited, cancelDeadline, createdAt` |
| *AccessLogItem* | `at, actorName, actorRole, action, dataType, caseId, channel` |

`url` của tệp = `/api/v1/files/{fileId}` (gọi kèm header xác thực).

---

## 2. Danh mục endpoint

### 2.1 Tài khoản & hồ sơ NCT (app người thân)
| # | Method | Path | Mô tả | FR | Quyền |
|---|--------|------|-------|----|-------|
| 1 | GET | /health | Healthcheck | — | PUB |
| 2 | POST | /auth/register | Đăng ký người thân | FR-01 | PUB |
| 3 | POST | /auth/login | Đăng nhập (chuyển sang Chế độ người thân) | FR-02 | PUB |
| 4 | POST | /auth/refresh | Làm mới token | FR-02 | PUB (refresh token) |
| 5 | POST | /auth/logout | Đăng xuất (về Chế độ NCT nếu máy đã gắn) | FR-02 | FAMILY |
| 6 | POST | /auth/change-password | Đổi mật khẩu | FR-03 | FAMILY |
| 7 | GET | /me | Thông tin tài khoản | FR-02 | FAMILY |
| 8 | PATCH | /me | Sửa họ tên | FR-02 | FAMILY |
| 9 | DELETE | /me | Yêu cầu xóa tài khoản | FR-07 | FAMILY |
| 10 | PUT | /me/push-token | Đăng ký / đổi FCM token | FR-21 | FAMILY |
| 11 | POST | /me/test-alarm | Thử báo động trên chính máy | FR-08 | FAMILY |
| 12 | GET | /elders | NCT tôi theo dõi (nhãn gói) | FR-04 | FAMILY |
| 13 | POST | /elders | Tạo hồ sơ NCT | FR-04 | FAMILY |
| 14 | GET | /elders/{id} | Chi tiết hồ sơ | FR-04 | FAM |
| 15 | PATCH | /elders/{id} | Sửa hồ sơ | FR-04 | FAM |
| 16 | DELETE | /elders/{id} | Yêu cầu xóa hồ sơ | FR-07 | FAM |
| 17 | POST | /elders/{id}/restore | Khôi phục hồ sơ chờ xóa | FR-07 | FAM |
| 18 | POST | /elders/{id}/bind-device | Quét QR máy NCT → gắn máy | FR-04 | FAM |
| 19 | DELETE | /elders/{id}/device | Gỡ máy NCT | FR-04 | FAM |
| 20 | PUT | /elders/{id}/settings-pin | Đổi PIN Cài đặt máy NCT | FR-09 | FAM |
| 21 | PATCH | /elders/{id}/live-view | Bật/tắt cho phép người thân xem trực tiếp | FR-16 | FAM |
| 22 | POST | /elders/{id}/test-alarm | Thử báo động trên máy NCT | FR-08 | FAM |
| 23 | GET | /elders/{id}/members | Người thân của NCT | FR-05 | FAM |
| 24 | POST | /elders/{id}/invites | Tạo mã mời | FR-05 | FAM |
| 25 | POST | /links/join | Nhập mã mời | FR-05 | FAMILY |
| 26 | DELETE | /elders/{id}/members/{userId} | Gỡ người thân / tự rời | FR-05 | FAM |
| 27 | GET | /elders/{id}/sos-contacts | Liên hệ SOS | FR-06 | FAM |
| 28 | PUT | /elders/{id}/sos-contacts | Thay toàn bộ danh sách (thứ tự) | FR-06 | FAM |
| 29 | GET | /elders/{id}/access-logs | "Ai đã xem dữ liệu" 30 ngày | FR-89 | FAM |

### 2.2 Camera
| # | Method | Path | Mô tả | FR | Quyền |
|---|--------|------|-------|----|-------|
| 30 | GET | /elders/{id}/cameras | Danh sách camera | FR-10 | FAM |
| 31 | POST | /elders/{id}/cameras | Thêm camera | FR-10 | FAM |
| 32 | PATCH | /cameras/{id} | Sửa camera | FR-10 | FAM |
| 33 | DELETE | /cameras/{id} | Xóa camera | FR-10 | FAM |
| 34 | POST | /cameras/test | Kiểm tra kết nối (chưa lưu) | FR-10 | FAMILY |
| 35 | POST | /cameras/{id}/pause | Tạm dừng giám sát | FR-15 | FAM |
| 36 | POST | /cameras/{id}/resume | Bật lại giám sát | FR-15 | FAM |
| 37 | POST | /cameras/{id}/live-sessions | Xin phiên xem trực tiếp | FR-16 | FAM |

### 2.3 Sự kiện & tiến trình ca (app)
| # | Method | Path | Mô tả | FR | Quyền |
|---|--------|------|-------|----|-------|
| 38 | GET | /elders/{id}/events | Lịch sử sự kiện | FR-23 | FAM |
| 39 | GET | /events/{id} | Chi tiết sự kiện | FR-21..23 | FAM |
| 40 | POST | /events/{id}/ack | Xác nhận "Tôi đang xử lý" / dừng chuông leo thang | FR-22, FR-55 | FAM |
| 41 | POST | /events/{id}/resolve | Đóng sự kiện (Free) | FR-22 | FAM |
| 42 | GET | /elders/{id}/event-stats | Thống kê sự cố (biểu đồ) | FR-24 | FAM |
| 43 | GET | /cases/{id} | Tiến trình ca sự cố | FR-56 | FAM |
| 44 | GET | /files/{fileId} | Tải ảnh/clip sự kiện (giải mã) | FR-23 | FAM, CMS-H |

### 2.4 Chế độ NCT (`ELDER`)
| # | Method | Path | Mô tả | FR | Quyền |
|---|--------|------|-------|----|-------|
| 45 | POST | /elder/pair-codes | Máy chưa gắn xin mã QR (+ `pollToken`) | FR-04 | PUB |
| 46 | GET | /elder/pair-codes/{pollToken} | Chờ kết quả gắn → nhận `deviceKey` | FR-04 | PUB (pollToken) |
| 47 | GET | /elder/me | Hồ sơ, gói, PIN, liên hệ SOS, tổng đài, cấu hình | FR-09 | ELD |
| 48 | POST | /elder/consent | NCT đồng ý / không (E02) | FR-04 | ELD |
| 49 | PUT | /elder/permissions | Báo cáo quyền thiết bị (E03) | FR-08 | ELD |
| 50 | PUT | /elder/push-token | FCM token máy NCT | FR-21 | ELD |
| 51 | POST | /elder/events | Ngã điện thoại/vòng tay, chỉ số bất thường → COUNTDOWN | FR-12, FR-13, FR-42 | ELD |
| 52 | POST | /elder/events/{id}/ok | "Tôi ổn" | FR-13 | ELD |
| 53 | POST | /elder/sos | Kích hoạt SOS | FR-20 | ELD |
| 54 | POST | /elder/sos/{id}/cancel | Hủy SOS (bấm nhầm) | FR-20 | ELD |
| 55 | POST | /elder/sos/{id}/location | Cập nhật vị trí | FR-20 | ELD |
| 56 | POST | /elder/vitals | Lô chỉ số theo phút | FR-41 | ELD ⓟ |
| 57 | PUT | /elder/band-status | Trạng thái kết nối / đeo / pin vòng | FR-43 | ELD ⓟ |
| 58 | POST | /elder/band/pair | Ghép vòng tay (E07) | FR-40 | ELD ⓟ |
| 59 | GET | /elder/status | Sự kiện/ca đang mở, "người hỗ trợ đang đến" | FR-13, FR-56 | ELD |

### 2.5 Gói & thanh toán
| # | Method | Path | Mô tả | FR | Quyền |
|---|--------|------|-------|----|-------|
| 60 | GET | /plans | Gói đang bán + bảng so sánh | FR-30 | FAMILY |
| 61 | GET | /elders/{id}/subscription | Gói hiện tại, hạn | FR-30, FR-32 | FAM |
| 62 | POST | /payments | Tạo đơn → `payUrl` | FR-31, FR-73 | FAM (của `elderId`) |
| 63 | GET | /payments/{id} | Trạng thái đơn | FR-31 | FAM |
| 64 | GET | /elders/{id}/payments | Lịch sử giao dịch | FR-33 | FAM |
| 65 | GET | /payments/vnpay/return | Trang quay về sau VNPay → deep link | FR-31 | PUB |
| 66 | GET | /payments/vnpay/ipn | IPN VNPay | FR-31, FR-32 | GW |
| 67 | POST | /payments/momo/ipn | IPN MoMo | FR-31, FR-32 | GW |

### 2.6 Vòng tay, chỉ số, sức khỏe, chăm sóc tại nhà (app)
| # | Method | Path | Mô tả | FR | Quyền |
|---|--------|------|-------|----|-------|
| 68 | GET | /elders/{id}/band | Vòng tay & trạng thái | FR-40, FR-43 | FAM ⓟ |
| 69 | GET | /elders/{id}/vitals/live | Chỉ số hiện tại (poll 5 s) | FR-41 | FAM ⓟ |
| 70 | GET | /elders/{id}/vitals | Lịch sử chỉ số | FR-41 | FAM ⓟ |
| 71 | GET | /elders/{id}/health-profile | Hồ sơ sức khỏe | FR-60 | FAM ⓟ |
| 72 | PUT | /elders/{id}/health-profile | Cập nhật hồ sơ sức khỏe | FR-60 | FAM ⓟ |
| 73 | GET | /elders/{id}/card | Thẻ y tế khẩn cấp | FR-61 | FAM ⓟ |
| 74 | GET | /elders/{id}/weekly-reports | Báo cáo tuần đã phát hành | FR-62 | FAM ⓟ |
| 75 | GET | /weekly-reports/{id} | Chi tiết báo cáo tuần | FR-62 | FAM ⓟ |
| 76 | GET | /elders/{id}/home-visits | Lịch chăm sóc | FR-70, FR-72 | FAM ⓟ |
| 77 | GET | /elders/{id}/home-visit-quota | Lượt miễn phí còn lại tháng | FR-73 | FAM ⓟ |
| 78 | POST | /elders/{id}/home-visits | Đặt lịch chăm sóc | FR-70, FR-73 | FAM ⓟ |
| 79 | POST | /home-visits/{id}/cancel | Hủy lịch chăm sóc | FR-72 | FAM ⓟ |
| 80 | GET | /home-visit-services | Dịch vụ chăm sóc + giá lượt thêm | FR-70 | FAMILY |

### 2.7 CMS chung
| # | Method | Path | Mô tả | FR | Quyền |
|---|--------|------|-------|----|-------|
| 81 | POST | /admin/auth/login | Email + mật khẩu + TOTP | FR-80 | PUB |
| 82 | POST | /admin/auth/refresh | Làm mới token CMS | FR-80 | PUB (refresh token) |
| 83 | POST | /admin/auth/logout | Đăng xuất (STF: tự tắt đang trực) | FR-80 | CMS |
| 84 | POST | /admin/auth/change-password | Đổi mật khẩu CMS | FR-80, FR-03 | CMS |
| 85 | GET | /admin/me | Tài khoản CMS hiện tại | FR-80 | CMS |
| 86 | PUT | /admin/me/duty | Bật/tắt "Đang trực" | FR-50 | STF |
| 87 | WS | /admin/ws | Socket.IO realtime (§4) — namespace `/admin` (CMS) và `/family` (app) | FR-50, FR-51, FR-56 | CMS (`/admin`); FAMILY (`/family`) |

### 2.8 CMS — Nhân viên / Chuyên viên
| # | Method | Path | Mô tả | FR | Quyền |
|---|--------|------|-------|----|-------|
| 88 | GET | /admin/monitor/elders | Bảng theo dõi realtime · tab "NCT phụ trách" C06 (`mine=true`) | FR-50, FR-63 | STF, SPC (`mine=true` — R-19), ADM (metadata) |
| 89 | GET | /admin/cases | Hàng chờ / danh sách ca (`status`, `mine`) | FR-51 | STF, SPC, ADM (metadata) |
| 90 | GET | /admin/cases/{id} | Chi tiết ca | FR-52 | STF, SPC (được nhờ), ADM (metadata) |
| 91 | POST | /admin/cases/{id}/take | Nhận ca (409 `CASE_TAKEN`) | FR-51 | STF (đang trực) |
| 92 | POST | /admin/cases/{id}/notes | Ghi tiến trình (gọi NCT, ghi chú) | FR-52 | STF (người xử lý) |
| 93 | POST | /admin/cases/{id}/consult | Nhờ chuyên viên | FR-54 | STF (người xử lý) |
| 94 | POST | /admin/cases/{id}/advice | Chuyên viên ghi tư vấn | FR-54 | SPC (được nhờ) |
| 95 | POST | /admin/cases/{id}/dispatches | Điều đội hiện trường | FR-53 | STF (người xử lý) |
| 96 | PATCH | /admin/dispatches/{id} | Cập nhật trạng thái điều đội | FR-53 | STF (người xử lý) |
| 97 | POST | /admin/cases/{id}/close | Đóng ca với kết quả | FR-52 | STF (người xử lý) |
| 98 | POST | /admin/cases/{id}/live-sessions | Xem camera khi ca mở | FR-16, FR-52 | STF (người xử lý) |
| 99 | GET | /admin/elders/{id}/overview | Hồ sơ NCT Premium (C05) | FR-52, FR-60, FR-61 | CMS-H |
| 100 | GET | /admin/elders/{id}/health-profile | Hồ sơ sức khỏe | FR-60 | CMS-H |
| 101 | PUT | /admin/elders/{id}/health-profile | Cập nhật hồ sơ sức khỏe | FR-60 | SPC + CMS-H |
| 102 | GET | /admin/elders/{id}/vitals | Lịch sử chỉ số | FR-41 | CMS-H |
| 103 | GET | /admin/weekly-reports | Báo cáo tuần (`status`, `mine`) | FR-62, FR-63 | SPC, STF (CMS-H) |
| 104 | GET | /admin/weekly-reports/{id} | Chi tiết báo cáo | FR-62, FR-63 | CMS-H |
| 105 | PUT | /admin/weekly-reports/{id}/comment | Nhận xét + khuyến nghị | FR-63 | SPC + CMS-H |
| 106 | POST | /admin/weekly-reports/{id}/publish | Phát hành báo cáo | FR-63 | SPC + CMS-H |
| 107 | GET | /admin/home-visits | Lịch chăm sóc (`status`, `from`, `to`) | FR-71 | STF, SPC, ADM (metadata) |
| 108 | POST | /admin/elders/{id}/home-visits | Tạo lượt chăm sóc (origin `CENTER`) | FR-72 | STF, SPC (CMS-H) |
| 109 | PATCH | /admin/home-visits/{id} | Xếp lịch, người đi, trạng thái, kết quả | FR-71, FR-72 | STF |

### 2.9 CMS — Admin
| # | Method | Path | Mô tả | FR | Quyền |
|---|--------|------|-------|----|-------|
| 110 | GET | /admin/cms-users | Nhân sự CMS | FR-80 | ADM |
| 111 | POST | /admin/cms-users | Tạo tài khoản (mật khẩu tạm + TOTP) | FR-80 | ADM |
| 112 | PATCH | /admin/cms-users/{id} | Sửa / khóa / mở khóa | FR-80 | ADM |
| 113 | POST | /admin/cms-users/{id}/reset-password | Đặt lại mật khẩu | FR-80 | ADM |
| 114 | GET | /admin/users | Người thân | FR-81 | ADM |
| 115 | PATCH | /admin/users/{id} | Khóa / mở khóa | FR-81 | ADM |
| 116 | POST | /admin/users/{id}/reset-password | Đặt lại mật khẩu (quên mật khẩu) | FR-03, FR-81 | ADM |
| 117 | GET | /admin/elders | Hồ sơ NCT (metadata) | FR-81 | ADM |
| 118 | GET | /admin/elders/{id} | Chi tiết metadata | FR-81 | ADM |
| 119 | DELETE | /admin/elders/{id}/members/{userId} | Gỡ liên kết người thân | FR-81 | ADM |
| 120 | DELETE | /admin/elders/{id}/device | Gỡ máy NCT | FR-81 | ADM |
| 121 | PUT | /admin/elders/{id}/assignment | Phân công NV + CV phụ trách | FR-82 | ADM |
| 122 | GET | /admin/plans | Gói cước | FR-83 | ADM |
| 123 | POST | /admin/plans | Tạo gói | FR-83 | ADM |
| 124 | PATCH | /admin/plans/{id} | Sửa giá / ngừng bán | FR-83 | ADM |
| 125 | GET | /admin/payments | Giao dịch (lọc "cần hoàn") | FR-83, FR-33 | ADM |
| 126 | POST | /admin/payments/{id}/refund-mark | Đánh dấu "Đã hoàn" | FR-83, FR-72 | ADM |
| 127 | GET | /admin/subscriptions | Đăng ký gói | FR-83 | ADM |
| 128 | GET | /admin/bands | Kho vòng tay | FR-84 | ADM |
| 129 | POST | /admin/bands | Nhập vòng vào kho | FR-84 | ADM |
| 130 | PATCH | /admin/bands/{id} | Hỏng / nhập lại kho / ghi chú | FR-84 | ADM |
| 131 | POST | /admin/bands/{id}/assign | Gán vòng cho NCT Premium | FR-40, FR-84 | ADM |
| 132 | POST | /admin/bands/{id}/recover | Thu hồi vòng | FR-40, FR-84 | ADM |
| 133 | GET | /admin/cameras | Camera (metadata) | FR-84 | ADM |
| 134 | PATCH | /admin/cameras/{id} | Vô hiệu hóa / kích hoạt | FR-84 | ADM |
| 135 | GET | /admin/field-teams | Đội hiện trường | FR-85, FR-53, FR-71 | ADM, STF (chỉ đọc — R-19) |
| 136 | POST | /admin/field-teams | Thêm đội | FR-85 | ADM |
| 137 | PATCH | /admin/field-teams/{id} | Sửa / ngừng dùng | FR-85 | ADM |
| 138 | GET | /admin/catalog | Danh mục (`kind`) | FR-86 | ADM; STF, SPC (đọc) |
| 139 | POST | /admin/catalog | Thêm mục | FR-86 | ADM |
| 140 | PATCH | /admin/catalog/{id} | Sửa / ẩn | FR-86 | ADM |
| 141 | GET | /admin/configs | Tham số CFG-01..31 | FR-87 | ADM |
| 142 | PUT | /admin/configs | Sửa tham số (một hoặc nhiều) | FR-87 | ADM |
| 143 | GET | /admin/configs/history | Lịch sử cấu hình | FR-87 | ADM |
| 144 | GET | /admin/reports | Báo cáo thống kê (`type`, `from`, `to`) | FR-88 | ADM |
| 145 | GET | /admin/reports/export | Xuất CSV | FR-88 | ADM |
| 146 | GET | /admin/access-logs | Nhật ký truy cập | FR-89 | ADM |

### 2.10 Nội bộ (`SERVICE`, không qua Funnel)
| # | Method | Path | Mô tả | FR | Quyền |
|---|--------|------|-------|----|-------|
| 147 | GET | /internal/cameras | Camera cần giám sát + tham số | FR-11 | SVC |
| 148 | POST | /internal/fall-events | Báo cú ngã (ảnh + clip) | FR-11 | SVC |
| 149 | POST | /internal/camera-status | Trạng thái luồng từng camera | FR-14 | SVC |
| 150 | POST | /internal/heartbeat | Dịch vụ `ai` còn sống | FR-11, FR-14 | SVC |
| 151 | POST | /internal/live-auth | MediaMTX xác thực phiên HLS | FR-16 | SVC |

Tổng: **151** dòng = 150 endpoint HTTP + 1 kết nối Socket.IO (#87).

---

## 3. Đặc tả endpoint

> Mỗi khối chỉ ghi phần **riêng**: request, `data` trả về, mã lỗi nghiệp vụ (ngoài mã chung §1.3). Ví dụ JSON đầy đủ cho luồng phức tạp / đồng thời / tiền tệ; CRUD đơn giản theo đúng mẫu envelope §1.3 với đối tượng §1.6. Dữ liệu ví dụ là dữ liệu giả.

### 3.1 Xác thực & tài khoản

#### `POST /auth/register` *(FR-01)*
| Trường | Kiểu | BB | Ràng buộc |
|--------|------|:--:|-----------|
| fullName | string | ✓ | V-NAME |
| phone | string | ✓ | V-PHONE, duy nhất |
| password | string | ✓ | V-PASS |
| consents | `{terms, privacySensitive, disclaimer}` | ✓ | cả 3 = `true` |
| termsVersion | string | ✓ | |
| deviceName, fcmToken | string | ✗ | |

`201 data`: `{ user: User, tokens: Tokens }`. Lỗi: `AUTH_PHONE_EXISTS` 409 · `RATE_LIMITED` (> 5/IP/giờ).

#### `POST /auth/login` *(FR-02)*
Request `{ phone, password, deviceName?, fcmToken?, restore? }` → `{ user: User, tokens: Tokens }`. Phiên thứ 4 → phiên cũ nhất bị thu hồi. Đăng nhập trên máy đã gắn làm máy NCT: dịch vụ nền Chế độ NCT vẫn chạy (D-20), `fcmToken` được ghi thêm bản `USER` (LLD `push_tokens`).
Lỗi: `AUTH_INVALID` 401 · `AUTH_TEMP_LOCKED` 423 (`details.minutes`) · `AUTH_LOCKED` 403 · `AUTH_PENDING_DELETE` 409 (gửi lại với `restore: true`).
```json
{ "phone": "0912000001", "password": "sai", "deviceName": "Samsung A15" }
// 423 sau lần sai thứ CFG-22
{ "error": { "code": "AUTH_TEMP_LOCKED", "message": "Bạn đã nhập sai quá nhiều lần. Vui lòng thử lại sau 15 phút.", "details": { "minutes": 15 } } }
```

#### `POST /auth/refresh` `{ refreshToken }` → `Tokens` (xoay vòng; dùng lại token cũ → thu hồi cả chuỗi). Lỗi: `UNAUTHENTICATED`.
#### `POST /auth/logout` → 204. Thu hồi phiên + xóa FCM token `USER` của phiên (bản `ELDER_DEVICE` giữ nguyên).
#### `POST /auth/change-password` *(FR-03)* `{ currentPassword, newPassword (V-PASS, ≠ cũ) }` → 204; tắt `mustChangePassword`; thu hồi các phiên khác. Lỗi: `AUTH_WRONG_PASSWORD`.
#### `GET /me` → `User`. `PATCH /me` `{ fullName }` → `User`.
#### `DELETE /me` *(FR-07)* `{ password }` → 204, `PENDING_DELETE`. Lỗi: `AUTH_WRONG_PASSWORD` · `LAST_RELATIVE` 409 (`details.elders: [{id, fullName}]`).
#### `PUT /me/push-token` `{ fcmToken }` → 204. `POST /me/test-alarm` → 202 (ALARM nhãn "THỬ" sau 5 giây tới thiết bị của phiên).

### 3.2 Hồ sơ NCT, gắn máy, người thân, SOS

#### `GET /elders` → `ElderSummary[]` (≤ 10, không phân trang): có sự kiện/ca mở trước (`openIncident` — R-21, F05 hiện thẻ đỏ), rồi theo tên.

#### `POST /elders` *(FR-04)*
| Trường | Kiểu | BB | Ràng buộc |
|--------|------|:--:|-----------|
| fullName, dateOfBirth, gender | | ✓ | FR-04 |
| address | string | ✓ | 5–255 |
| phone | string | ✗ | V-PHONE |
| areaId | string | ✗ | catalog `AREA` |
| geo | `{lat, lng}` | ✗ | |
| guardianConfirmed | bool | ✓ | `true` |
| settingsPin | string | ✓ | V-PIN |

`201 data`: *Elder* (`status CHO_GHEP`, `plan FREE`; người tạo có link ACTIVE và là liên hệ SOS số 1). Lỗi: `LINK_LIMIT_RELATIVE` 409.
#### `GET /elders/{id}` → *Elder*. `PATCH /elders/{id}` — các trường trên (một phần, trừ `guardianConfirmed`, `settingsPin`) → *Elder*.
#### `DELETE /elders/{id}` *(FR-07)* `{ password, confirmName }` → 204 (`PENDING_DELETE`; Premium đang chạy **không** hoàn tiền — client cảnh báo). Lỗi: `AUTH_WRONG_PASSWORD` · `ELDER_HAS_OPEN_CASE` 409 (còn ca sự cố chưa đóng — R-18). `POST /elders/{id}/restore` → *Elder*; lỗi `ELDER_NOT_ACTIVE` khi không ở `PENDING_DELETE`.

#### `POST /elders/{id}/bind-device` *(FR-04, D-21, R-22)* — người thân quét QR hoặc nhập tay mã trên máy NCT
| Trường | Kiểu | BB | Ràng buộc |
|--------|------|:--:|-----------|
| pairCode | string | ✓ | 8 ký tự chữ in hoa + số (giá trị `c` trong QR `eldercare://bind?c=…` hoặc mã chữ dưới QR ở E01); server bỏ `-`/khoảng trắng, không phân biệt hoa thường |
| replace | bool | ✗ | `true` = thay máy NCT đang gắn (sau khi người dùng xác nhận) |

`200 data`: `{ elderStatus, device: { model, boundAt } }` — `elderStatus` **không đổi** khi gắn (thường `CHO_GHEP`; NCT đồng ý ở E02 → `ACTIVE`, từ chối → `CHO_DONG_Y`). Máy NCT nhận `deviceKey` ở lần poll kế tiếp (#46), máy cũ (nếu `replace`) nhận push `DEVICE_REVOKED`.
Lỗi: `PAIR_CODE_EXPIRED` 400 (sai / hết hạn / đã dùng) · `DEVICE_ALREADY_BOUND` 409 · `ELDER_NOT_ACTIVE` 409 (hồ sơ `PENDING_DELETE`). Rate-limit 10 lần/user/10 phút.
```json
// Request
{ "pairCode": "K7QM29XA" }
// 409 — hồ sơ đã có máy NCT
{ "error": { "code": "DEVICE_ALREADY_BOUND", "message": "Hồ sơ đã gắn với một máy khác. Thay bằng máy này?",
  "details": { "model": "Xiaomi Redmi 13C", "lastSeenAt": "2026-12-03T08:55:00+07:00" } } }
// Request lần 2
{ "pairCode": "K7QM29XA", "replace": true }
// 200
{ "data": { "elderStatus": "CHO_GHEP", "device": { "model": "Samsung Galaxy A05", "boundAt": "2026-12-03T09:01:12+07:00" } } }
// 400
{ "error": { "code": "PAIR_CODE_EXPIRED", "message": "Mã đã hết hạn hoặc không đúng. Mã trên điện thoại người cao tuổi tự đổi — hãy quét lại." } }
```
#### `DELETE /elders/{id}/device` → 204; máy NCT nhận `DEVICE_REVOKED` (về E01), `elders.status → CHO_GHEP`.
#### `PUT /elders/{id}/settings-pin` `{ pin }` (V-PIN) → 204; push `SYNC scope=PIN`.
#### `PATCH /elders/{id}/live-view` `{ allowed: bool }` → *Elder*.
#### `POST /elders/{id}/test-alarm` → 202; máy NCT hiện E05 nhãn THỬ, không tạo sự kiện.

#### `GET /elders/{id}/members` → `Member[]`. `POST /elders/{id}/invites` → `201 { code: "482913", expiresAt }`; lỗi `LINK_LIMIT_ELDER`.
#### `POST /links/join` `{ code }` → `201 ElderSummary`. Lỗi: `LINK_CODE_INVALID` 400 · `LINK_EXISTS` 409 · `LINK_LIMIT_ELDER` 409 · `LINK_LIMIT_RELATIVE` 409.
#### `DELETE /elders/{id}/members/{userId}` → 204 (gỡ khỏi SOS và người nhận báo động ngay). Lỗi: `LAST_RELATIVE` 409.
#### `PUT /elders/{id}/sos-contacts` *(FR-06)*
Request `{ contacts: [{ userId?, name?, phone?, relation? }] }` — 1–5 phần tử, **thứ tự mảng = thứ tự gọi** (gói Free); có `userId` thì lấy tên/SĐT từ tài khoản, không có thì bắt buộc `name` (V-NAME), `phone` (V-PHONE). → `SosContact[]`; push `SYNC scope=SOS`. Lỗi: `SOS_CONTACT_INVALID`.
#### `GET /elders/{id}/access-logs` → phân trang `AccessLogItem` 30 ngày, mới nhất trước (gồm lượt xem của nhân viên/chuyên viên trung tâm).

### 3.3 Camera

#### `POST /cameras/test` *(FR-10)* — `rtspUrl` **hoặc** (`host`, `port`=554, `path`?), `username`?, `password`? → `{ ok: true, previewJpegBase64 }` trong ≤ 15 s. Lỗi: `CAM_CONNECT_FAIL` 400.
#### `POST /elders/{id}/cameras` — như trên + `name` (1–50, không trùng) + `noBathroomConfirmed: true`; server kiểm tra kết nối lại → `201 Camera`. Lỗi: `CAM_CONNECT_FAIL` · `CAM_LIMIT` 409 · `CAM_DUPLICATE` 409.
#### `PATCH /cameras/{id}` (đổi kết nối → kiểm tra lại; `password` trống = giữ) → `Camera`. `DELETE /cameras/{id}` → 204.
#### `POST /cameras/{id}/pause` *(FR-15)* `{ duration: "30m"|"1h"|"2h"|"4h"|"INDEFINITE" }` → `Camera`. `POST /cameras/{id}/resume` → `Camera`. Lỗi: `VALIDATION_ERROR` (camera `DISABLED`).
#### `POST /cameras/{id}/live-sessions` *(FR-16)* → `201 { hlsUrl, expiresAt }` (5 phút; xin lại để xem tiếp). Điều kiện: `liveViewAllowed` **hoặc** NCT có sự kiện/ca đang mở. Lỗi: `LIVE_NOT_ALLOWED` 403 · `VALIDATION_ERROR` "Camera đang mất kết nối".

### 3.4 Sự kiện & tiến trình ca (app)

#### `GET /elders/{id}/events` *(FR-23)* — query `type`?, `status`? (mã trạng thái hoặc `open` = sự kiện chưa kết thúc — R-21), `outcome`?, `from`?, `to`?, phân trang; mới nhất trước → `Event` (không `sos.location` chi tiết, không `media`). Free và Premium như nhau.
#### `GET /events/{id}` → *Event* đầy đủ (tải `media.url` ghi `VIEW_EVENT_MEDIA`).

#### `POST /events/{id}/ack` *(FR-22, FR-55)*
Không body. Free: `ALERTING → ACKNOWLEDGED`, dừng chuông, NOTI người thân khác + máy NCT "{Tên} đang đến". Premium (`HANDED_OVER`): ghi `ackAt`, dừng chuông leo thang, ca giữ nguyên.
`200 data: Event`. Lỗi: `EVENT_ALREADY_ACK` 409 · `EVENT_CLOSED` 409.
```json
// 409 — người tới sau
{ "error": { "code": "EVENT_ALREADY_ACK", "message": "Trần Thị Bình đã nhận xử lý lúc 09:42",
  "details": { "ackByName": "Trần Thị Bình", "ackAt": "2026-12-03T09:42:10+07:00" } } }
```
#### `POST /events/{id}/resolve` *(FR-22, chỉ Free)* `{ outcome, note? }` — `outcome` ∈ enum kết quả (LLD), `note` bắt buộc khi `OTHER` (≤ 500); từ `ALERTING`/`ACKNOWLEDGED` → `RESOLVED`. Lỗi: `EVENT_CLOSED` · `FORBIDDEN` (sự kiện `HANDED_OVER` — trung tâm đóng ca).

#### `GET /elders/{id}/event-stats?from&to&groupBy=day|week|month` *(FR-24)*
`from`–`to` ≤ 366 ngày (mặc định 30 ngày gần nhất, `groupBy=day`). `byHour` = số sự cố theo giờ trong ngày 0–23 (giờ VN, F18). → 
```json
{ "data": { "from": "2026-11-01", "to": "2026-11-30", "groupBy": "week",
  "buckets": [ { "period": "2026-11-03", "FALL": 1, "SOS": 0, "VITALS": 2 }, { "period": "2026-11-10", "FALL": 0, "SOS": 1, "VITALS": 0 } ],
  "totals": { "FALL": 1, "SOS": 1, "VITALS": 2 },
  "bySource": { "CAMERA": 1, "PHONE": 0, "BAND": 2, "BUTTON": 1 },
  "byOutcome": { "FALSE_ALARM": 2, "SUPPORTED_REMOTE": 1, "SUPPORTED_ON_SITE": 1 },
  "byHour": [0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0],
  "falseAlarmRate": 0.5, "avgResponseSec": 74 } }
```
#### `GET /cases/{id}` *(FR-56)* → *CaseProgress*. Màn F16 vào phòng `case:<id>` ở namespace `/family` để nhận `case.updated` (§4); không socket → poll 10 s.
#### `GET /files/{fileId}` → nhị phân, `Content-Type` gốc, `Cache-Control: private, no-store`. Quyền: `FAM` của NCT, hoặc `CMS-H` (ghi `VIEW_EVENT_MEDIA` + `caseId`). Hết CFG-07 → 410 `FILE_EXPIRED`.

### 3.5 Chế độ NCT

#### `POST /elder/pair-codes` *(FR-04)* · công khai
Request `{ model, appVersion, androidVersion }` → `201 data: { pairCode (8 ký tự, E01 hiện dạng `XXXX-XXXX` dưới QR — R-22), qrPayload, pollToken, expiresAt }`. `pollToken` chỉ trả **một lần**, app lưu secure storage. Rate-limit 10 / IP / 10 phút.
```json
// Request
{ "model": "Samsung Galaxy A05", "appVersion": "1.0.0", "androidVersion": "14" }
// 201
{ "data": { "pairCode": "K7QM29XA",
  "qrPayload": "eldercare://bind?c=K7QM29XA",
  "pollToken": "pt_Yk2vX0b8LrM1n9QwE4tZsA7cD3fH6jK5gP2uR8yV1o", "expiresAt": "2026-12-03T09:10:00+07:00" } }
```

#### `GET /elder/pair-codes/{pollToken}` *(FR-04)* — poll 3 s/lần
→ `{ status: "PENDING", expiresAt }` · `{ status: "EXPIRED" }` (app xin mã mới) · `{ status: "BOUND", deviceKey, elder: {id, fullName}, termsVersion }`. `deviceKey` còn trả ở mọi lần poll tới khi máy gọi thành công một request `ELDER` (bù mất gói tin), sau đó không trả nữa. Lỗi: `NOT_FOUND` (pollToken sai / quá 24 giờ). Rate-limit 30/phút/pollToken.
```json
// 200 — sau khi người thân quét
{ "data": { "status": "BOUND", "deviceKey": "dk_hT8s2Wq9...", "elder": { "id": "6750a1c2e4b0a1b2c3d4e600", "fullName": "Nguyễn Văn Cụ" }, "termsVersion": "1.0" } }
```

#### `GET /elder/me?since=<syncVersion>` *(FR-09)*
→ `{ syncVersion, elder: {id, fullName, status, plan, premiumUntil}, settingsPin: {hash, version}, sosContacts: SosContact[], centerHotline (Premium, CFG-19) | null, band: {code, status} | null, config: {"CFG-01":30, "CFG-08":30, "CFG-09":2.5, "CFG-10":10, "CFG-11":2, "CFG-12":[45,130], "CFG-13":90, "CFG-15":10, "CFG-16":20} }`. `since` = `syncVersion` hiện tại → 204. Gọi khi mở app, khi nhận `SYNC`, mỗi 15 phút.
#### `POST /elder/consent` `{ accepted: bool }` → `{ elderStatus: "ACTIVE" | "CHO_DONG_Y" }`.
#### `PUT /elder/permissions` `{ notification, fullScreen, batteryOpt, dnd, call, location, bluetooth, activity, fallServiceRunning }` → 204 (mục `false` → NOTI `PERMISSION_MISSING` người thân, ≤ 1 lần/ngày/mục).
#### `PUT /elder/push-token` `{ fcmToken }` → 204.

#### `POST /elder/events` *(FR-12, FR-13, FR-42)*
| Trường | Kiểu | BB | Ràng buộc |
|--------|------|:--:|-----------|
| clientEventId | UUID | ✓ | duy nhất theo NCT |
| type | enum | ✓ | `FALL` \| `VITALS` |
| source | enum | ✓ | `PHONE` \| `BAND` (`VITALS` chỉ `BAND`) |
| detectedAt | ISO | ✓ | kẹp [now − 24 h, now] |
| detail | object | khi `VITALS` | `{metric:'HR'\|'SPO2', value, direction:'LOW'\|'HIGH', series10m:[{t,v}] ≤ 600}` |
| fall | object | khi `FALL` | `{peakG, stillSec}` |
| localCountdownDone | bool | ✗ | `true` = máy đã tự đếm ngược offline, NCT không bấm "Tôi ổn" → báo động/mở ca ngay |

`201 data`: `{ eventId, status: "COUNTDOWN"|"ALERTING"|"HANDED_OVER", countdownEndsAt?, caseId? }` · gộp vào sự kiện ngã đang mở (CFG-05) → `200 { eventId, merged: true, status }` · chỉ số bị chặn (CFG-14) → `200 { eventId: null, suppressed: true }` (app đóng E05). `clientEventId` trùng → 200 bản cũ.
Lỗi: `PREMIUM_REQUIRED` (NCT Free với `BAND`/`VITALS`).
```json
// Request — SpO2 thấp phát hiện cục bộ
{ "clientEventId": "0b6f7b5e-7d1a-4e8a-9a51-3f0c1d2e9a10", "type": "VITALS", "source": "BAND",
  "detectedAt": "2026-12-03T09:30:05+07:00",
  "detail": { "metric": "SPO2", "value": 86, "direction": "LOW", "series10m": [ { "t": "2026-12-03T09:28:00+07:00", "v": 88 } ] } }
// 201
{ "data": { "eventId": "6750d100e4b0a1b2c3d4e801", "status": "COUNTDOWN", "countdownEndsAt": "2026-12-03T09:30:35+07:00" } }
```
#### `POST /elder/events/{id}/ok` *(FR-13)* → `{ status: "CANCELLED_BY_ELDER" }`; đã báo động → `200 { status: "ALERTING"|"HANDED_OVER", noted: true }` (ghi `elderOkLateAt`, không hủy). Body tùy chọn `{ at }` (lúc bấm, kẹp [now − 24 h, now]); gọi lại khi gửi bù là vô hại.

#### `POST /elder/sos` *(FR-20, D-30)*
Request `{ clientEventId, triggeredAt, location?: {lat, lng, accuracyM, at} }` →
`201 data: { eventId, status, caseId?, cancelUntil, callTarget: { type: "CONTACT"|"CENTER", name, phone } }` — máy tự gọi điện tới `callTarget` (Free: liên hệ ưu tiên số 1, lần lượt tiếp nếu không nghe; Premium: tổng đài CFG-19). Đã có SOS mở → `200` sự kiện đó (Free: gửi lặp báo động ngay). `clientEventId` trùng → 200 bản cũ.
```json
// Request
{ "clientEventId": "9b0c6a4e-2f1d-4c1b-9b7e-1c2d3e4f5a6b", "triggeredAt": "2026-12-03T09:40:02+07:00" }
// 201 — NCT Premium
{ "data": { "eventId": "6750d100e4b0a1b2c3d4e800", "status": "HANDED_OVER", "caseId": "6750d101e4b0a1b2c3d4e900",
  "cancelUntil": "2026-12-03T09:40:32+07:00",
  "callTarget": { "type": "CENTER", "name": "Tổng đài ElderCare", "phone": "19001234" } } }
// 201 — NCT Free
{ "data": { "eventId": "6750d100e4b0a1b2c3d4e802", "status": "ALERTING", "cancelUntil": "2026-12-03T09:40:32+07:00",
  "callTarget": { "type": "CONTACT", "name": "Nguyễn Văn An", "phone": "0912000001" } } }
```
#### `POST /elder/sos/{id}/cancel` → `{ status: "CANCELLED_BY_ELDER" }`. Lỗi: `SOS_CANCEL_EXPIRED` 409 · `EVENT_CLOSED` 409.
#### `POST /elder/sos/{id}/location` `{ lat, lng, accuracyM, at }` hoặc `{ unavailable: true }` → 204 (cập nhật cả `incident_cases.location`).

#### `POST /elder/vitals` *(FR-41, D-27)* ⓟ
| Trường | Kiểu | BB | Ràng buộc |
|--------|------|:--:|-----------|
| minutes | array | ✓ (có thể rỗng khi chỉ gửi `latest`) | ≤ 1440 phần tử; mỗi phần tử `{t (đầu phút), hrAvg?, hrMin?, hrMax?, spo2Avg?, spo2Min?, worn (0–1), battery (0–100), active (bool \| null — đặc tính `activity`, R-02)}`; HR 20–250, SpO2 50–100 |
| latest | object | ✗ | `{hr, spo2, at}` — gửi mỗi 5 s khi `liveWatch = true` (bật bằng push `LIVE_WATCH` hoặc trường `liveWatch` của phản hồi — R-10) |

`200 data`: `{ accepted, duplicates, liveWatch: bool }`. Rate-limit: lô đầy đủ ≤ 2/phút, lô chỉ `latest` ≤ 15/phút. NCT về Free → `PREMIUM_REQUIRED` (app dừng BLE, xóa đệm).
```json
// Request — gửi bù sau 2 giờ mất mạng
{ "minutes": [
    { "t": "2026-12-03T07:00:00+07:00", "hrAvg": 72, "hrMin": 68, "hrMax": 77, "spo2Avg": 96, "spo2Min": 95, "worn": 1, "battery": 81, "active": true },
    { "t": "2026-12-03T07:01:00+07:00", "hrAvg": null, "hrMin": null, "hrMax": null, "spo2Avg": null, "spo2Min": null, "worn": 0, "battery": 81, "active": null } ] }
// 200
{ "data": { "accepted": 118, "duplicates": 2, "liveWatch": false } }
```
#### `PUT /elder/band-status` *(FR-43)* ⓟ `{ state: "CONNECTED"|"DISCONNECTED"|"NOT_WORN", battery?, at }` → 204 (job `BAND_CHECK` áp ngưỡng CFG-15/16; socket `band.status`).
#### `POST /elder/band/pair` *(FR-40)* ⓟ `{ deviceCode, bleAddress, firmware? }` → `200 Band` (`status PAIRED`). Lỗi: `BAND_NOT_ASSIGNED` 409 · `BAND_CODE_MISMATCH` 409 (`details.expectedCode`).
#### `GET /elder/status` *(E04/E05)*
→ `{ openEvent: {id, type, status, countdownEndsAt} | null, case: { id, status, handlerName, takenAt } | null, helperComing: bool, dispatch: { status, teamType, etaMinutes } | null, message }` — `helperComing = true` khi Free có `ACKNOWLEDGED` hoặc ca có điều đội `EN_ROUTE`/`ARRIVED`; `message` là câu hiển thị sẵn cho E04/E05 ("Trung tâm đang xử lý", "Người hỗ trợ đang đến"). **Không** chứa dữ liệu sức khỏe.

### 3.6 Gói & thanh toán

#### `GET /plans` → `{ plans: Plan[] (active, theo months), matrix: [{feature, free, premium}] }` (ma trận hợp đồng §4, cố định trong mã).
#### `GET /elders/{id}/subscription` → *Subscription* (Free: `status null`, `premiumUntil null`).

#### `POST /payments` *(FR-31, FR-73)*
| Trường | Kiểu | BB | Ràng buộc |
|--------|------|:--:|-----------|
| elderId | string | ✓ | người gọi là `FAM`, hồ sơ `ACTIVE` |
| purpose | enum | ✓ | `SUBSCRIPTION` \| `EXTRA_VISIT` |
| planId | string | khi `SUBSCRIPTION` | gói `active` |
| visit | object | khi `EXTRA_VISIT` | **Nháp** `{serviceId, scheduledDate, slot, address?, note?}` (không có `visitId` — R-08) — như #78; NCT phải Premium, kiểm tra CFG-28, ≤ 60 ngày, `< premiumUntil`, không trùng ngày + buổi |
| provider | enum | ✓ | `VNPAY` \| `MOMO` |
| consentCenterAccess | bool | khi lần mua Premium đầu tiên | `true` (D-36 — ghi `consents PREMIUM_CENTER_ACCESS`) |

`201 data`: `{ paymentId, orderCode, amount, payUrl, expiresAt }`. App mở `payUrl` (Custom Tab / app MoMo), sau đó poll #63. Số tiền **luôn do server tính** (giá gói / giá dịch vụ).
Lỗi: `VALIDATION_ERROR` (thiếu `consentCenterAccess`) · `PREMIUM_REQUIRED` (`EXTRA_VISIT` cho NCT Free) · `VISIT_LEAD_TIME` 400 · `VISIT_SESSION_DUPLICATE` 409 · `INTERNAL_ERROR` (MoMo không phản hồi) · `RATE_LIMITED` (> 10/user/giờ).
```json
// Request — mua 6 tháng qua VNPay
{ "elderId": "6750a1c2e4b0a1b2c3d4e600", "purpose": "SUBSCRIPTION", "planId": "6751000ae4b0a1b2c3d4ea06",
  "provider": "VNPAY", "consentCenterAccess": true }
// 201
{ "data": { "paymentId": "6751100ce4b0a1b2c3d4eb01", "orderCode": "EC2612030930121234", "amount": 990000,
  "payUrl": "https://sandbox.vnpayment.vn/paymentv2/vpcpay.html?vnp_Amount=99000000&vnp_TxnRef=EC2612030930121234&...&vnp_SecureHash=3f9a...",
  "expiresAt": "2026-12-03T09:45:12+07:00" } }
// Request — lượt chăm sóc thêm qua MoMo (sau 409 VISIT_QUOTA_EXCEEDED)
{ "elderId": "6750a1c2e4b0a1b2c3d4e600", "purpose": "EXTRA_VISIT", "provider": "MOMO",
  "visit": { "serviceId": "6751200ae4b0a1b2c3d4ec01", "scheduledDate": "2026-12-10", "slot": "MORNING", "note": "Đo huyết áp, hỗ trợ tắm" } }
```
#### `GET /payments/{id}` → *Payment* (`PAID` + `EXTRA_VISIT` → có `visitId` của lượt vừa tạo — R-08; IPN thành công tới sau khi đơn `EXPIRED` vẫn `PAID`, `lateIpn: true` — R-09). `GET /elders/{id}/payments` → phân trang *Payment*, mới nhất trước.

#### `GET /payments/vnpay/return` · công khai (trình duyệt quay về)
Xác minh chữ ký, **không đổi trạng thái** (IPN là nguồn sự thật) → `302 Location: eldercare://payment-result?paymentId=<id>&status=<PAID|PENDING|FAILED|EXPIRED|INVALID>&code=<mã?>` (`code` = `PAYMENT_INVALID_SIGNATURE` / `PAYMENT_EXPIRED` / `vnp_ResponseCode`). App mở lại F20 và poll #63. MoMo: `redirectUrl` đặt thẳng `eldercare://payment-result?paymentId=<id>` (không cần endpoint return riêng).

#### `GET /payments/vnpay/ipn` *(FR-31, FR-32)* · `GW` — **không envelope**
Query: toàn bộ tham số `vnp_*` VNPay gửi (`vnp_TmnCode, vnp_Amount, vnp_BankCode, vnp_CardType, vnp_OrderInfo, vnp_PayDate, vnp_ResponseCode, vnp_TransactionNo, vnp_TransactionStatus, vnp_TxnRef, vnp_SecureHash`…). Xử lý theo LLD §4.5; luôn trả **HTTP 200** với body:

| Tình huống | `RspCode` | `Message` | Mã nội bộ | Tác động |
|-----------|:---------:|-----------|-----------|----------|
| Chữ ký sai | `97` | `Invalid signature` | `PAYMENT_INVALID_SIGNATURE` | Không đổi gì, ghi log cảnh báo |
| Không có `vnp_TxnRef` | `01` | `Order not found` | `NOT_FOUND` | |
| `vnp_Amount ≠ amount × 100` | `04` | `Invalid amount` | `PAYMENT_AMOUNT_MISMATCH` | Đơn `FAILED`, `failureCode` |
| Đơn đã `PAID`/`FAILED` | `02` | `Order already confirmed` | `PAYMENT_ALREADY_PROCESSED` | Idempotent |
| Hợp lệ, `vnp_ResponseCode = 00` & `vnp_TransactionStatus = 00` | `00` | `Confirm Success` | — | `PAID` + kích hoạt/gia hạn hoặc tạo lượt |
| Hợp lệ, mã khác (khách hủy, lỗi thẻ…) | `00` | `Confirm Success` | — | `FAILED` (`failureCode = vnp_ResponseCode`) |
| Lỗi hệ thống | `99` | `Unknown error` | `INTERNAL_ERROR` | VNPay gửi lại |
```json
// GET /api/v1/payments/vnpay/ipn?vnp_Amount=99000000&vnp_BankCode=NCB&vnp_PayDate=20261203093512&vnp_ResponseCode=00
//     &vnp_TmnCode=DEMO0001&vnp_TransactionNo=14212345&vnp_TransactionStatus=00&vnp_TxnRef=EC2612030930121234&vnp_SecureHash=8b1c...
// 200
{ "RspCode": "00", "Message": "Confirm Success" }
// 200 — gửi lại lần 2
{ "RspCode": "02", "Message": "Order already confirmed" }
```

#### `POST /payments/momo/ipn` *(FR-31, FR-32)* · `GW` — **không envelope**
Body JSON MoMo: `{ partnerCode, orderId, requestId, amount, orderInfo, orderType, transId, resultCode, message, payType, responseTime, extraData, signature }`. Chữ ký HMAC-SHA256 (`MOMO_SECRET_KEY`) trên chuỗi `accessKey=…&amount=…&extraData=…&message=…&orderId=…&orderInfo=…&orderType=…&partnerCode=…&payType=…&requestId=…&responseTime=…&resultCode=…&transId=…`.
Trả lời: **HTTP 204** (body rỗng) trong ≤ 15 s cho mọi IPN có chữ ký hợp lệ — `resultCode = 0` → `PAID`; mã khác → `FAILED`; số tiền lệch → `FAILED` (`PAYMENT_AMOUNT_MISMATCH`); đã xử lý → bỏ qua (`PAYMENT_ALREADY_PROCESSED`). Chữ ký sai → `400 { error: { code: "PAYMENT_INVALID_SIGNATURE" } }`; `orderId` không tồn tại → `404 NOT_FOUND`.
```json
{ "partnerCode": "MOMODEMO0001", "orderId": "EC2612031002457788", "requestId": "EC2612031002457788", "amount": 300000,
  "orderInfo": "ElderCare - luot cham soc them", "orderType": "momo_wallet", "transId": 4100000123, "resultCode": 0,
  "message": "Successful.", "payType": "qr", "responseTime": 1764730990123, "extraData": "", "signature": "c2a1..." }
// → 204 No Content
```

### 3.7 Vòng tay & chỉ số (app)

#### `GET /elders/{id}/band` → *Band* \| `null` (chưa cấp — app hiện "Đang chờ trung tâm cấp vòng").
#### `GET /elders/{id}/vitals/live` *(FR-41)* → `{ hr, spo2, at, displayState, battery, thresholds: { hr: [45, 130], spo2Low: 90 } }`. Mỗi lần gọi gia hạn `bands.liveWatchUntil` 60 s. Ghi `VIEW_VITALS` (gộp 5 phút).
#### `GET /elders/{id}/vitals?metric=HR|SPO2|ALL&from&to&res=minute|hour` → `{ res, points: VitalPoint[], thresholds }`. `res=minute` cho khoảng ≤ 24 giờ (từ `vitals_minute`, ≤ CFG-17 ngày trước), `hour` cho ≤ 90 ngày (từ `vitals_hour`). Mặc định 24 giờ gần nhất.

### 3.8 Sức khỏe (app)

#### `GET /elders/{id}/health-profile` → `{ profile: HealthProfile | null, options: { chronicDiseases: string[] } }` (`options` từ danh mục `CHRONIC_DISEASE` để chọn nhanh). Ghi `VIEW_HEALTH_PROFILE`.
#### `PUT /elders/{id}/health-profile` *(FR-60)* — toàn bộ trường *HealthProfile* có thể sửa + `version` (lần đầu `0`) → *HealthProfile*. Ràng buộc: `bloodType` ∈ `A+…O-`\|`UNKNOWN`, `heightCm` 100–220, `weightKg` 25–200, mỗi danh sách ≤ 20 mục × 100 ký tự, các ghi chú ≤ 500. Lỗi: `VALIDATION_ERROR` "Hồ sơ vừa được người khác cập nhật" (sai `version`).
#### `GET /elders/{id}/card` *(FR-61)* → *EmergencyCard*. Ghi `VIEW_EMERGENCY_CARD`.
#### `GET /elders/{id}/weekly-reports` → phân trang `{ id, weekStart, weekEnd, publishedAt, flagsCount }` (chỉ `PUBLISHED`), mới nhất trước. `GET /weekly-reports/{id}` → *WeeklyReport*; ghi `VIEW_WEEKLY_REPORT`.

### 3.9 Chăm sóc tại nhà (app)

#### `GET /home-visit-services` → `[{ id, name, price, durationMin, description }]` (danh mục `CARE_SERVICE` không ẩn; `price` = giá 1 lượt trả thêm).
#### `GET /elders/{id}/home-visit-quota?month=YYYY-MM` (mặc định tháng hiện tại) → `{ month, freePerMonth, used, remaining }` (công thức LLD §3.2).
#### `GET /elders/{id}/home-visits?status&from&to` → phân trang *HomeVisit*, `scheduledDate` tăng dần với lịch sắp tới, giảm dần với lịch đã qua.

#### `POST /elders/{id}/home-visits` *(FR-70, FR-73)*
| Trường | Kiểu | BB | Ràng buộc |
|--------|------|:--:|-----------|
| serviceId | string | ✓ | `CARE_SERVICE` không ẩn |
| scheduledDate | `YYYY-MM-DD` | ✓ | buổi bắt đầu ≥ now + CFG-28, ≤ hôm nay + 60 ngày (R-05) và < `premiumUntil` |
| slot | enum | ✓ | `MORNING` (08:00–12:00) \| `AFTERNOON` (13:00–17:00) |
| address | string | ✗ | 5–255; mặc định địa chỉ hồ sơ NCT |
| note | string | ✗ | ≤ 500 |

Còn lượt miễn phí tháng của `scheduledDate` → `201 HomeVisit` (`REQUESTED`, `paid:false`); NOTI tới nhân viên phụ trách qua socket. Hết lượt → `409 VISIT_QUOTA_EXCEEDED` → app hỏi trả thêm và gọi #62 `purpose EXTRA_VISIT` (lượt được tạo khi IPN `PAID`).
Lỗi: `VISIT_LEAD_TIME` 400 (`details.minHours` hoặc `details.maxDays`) · `VISIT_SESSION_DUPLICATE` 409 (đã có lượt chưa hủy cùng ngày + buổi — R-18) · `VISIT_QUOTA_EXCEEDED` 409.
```json
// Request
{ "serviceId": "6751200ae4b0a1b2c3d4ec01", "scheduledDate": "2026-12-10", "slot": "MORNING", "note": "Đo huyết áp, hỗ trợ tắm" }
// 409
{ "error": { "code": "VISIT_QUOTA_EXCEEDED", "message": "Đã hết lượt miễn phí tháng 12/2026. Lượt thêm: 300.000 đ.",
  "details": { "month": "2026-12", "freePerMonth": 2, "used": 2, "price": 300000, "serviceName": "Chăm sóc tổng quát 2 giờ" } } }
// 201 (còn lượt)
{ "data": { "id": "6751300ae4b0a1b2c3d4ed01", "elderId": "6750a1c2e4b0a1b2c3d4e600", "origin": "FAMILY",
  "service": { "id": "6751200ae4b0a1b2c3d4ec01", "name": "Chăm sóc tổng quát 2 giờ" }, "scheduledDate": "2026-12-10",
  "slot": "MORNING", "scheduledAt": null, "status": "REQUESTED", "paid": false, "fieldTeam": null,
  "note": "Đo huyết áp, hỗ trợ tắm", "cancelDeadline": "2026-12-09T20:00:00+07:00" } }
```

#### `POST /home-visits/{id}/cancel` *(FR-72)*
Request `{ reason? (≤ 300), acceptForfeit? }`. Chỉ `REQUESTED`/`SCHEDULED`, `origin FAMILY`. Trước `cancelDeadline` (CFG-29) → `CANCELLED`, lượt miễn phí được hoàn / lượt trả phí `refundDue = true` (Admin hoàn ngoài hệ thống, D-38). Sau hạn → `409 VISIT_CANCEL_TOO_LATE` trừ khi `acceptForfeit: true` (R-04: `CANCELLED`, `quotaForfeited`, lượt miễn phí vẫn tính, lượt trả phí không hoàn tiền).
```json
// 409
{ "error": { "code": "VISIT_CANCEL_TOO_LATE", "message": "Hủy lúc này sẽ không được hoàn lượt/tiền. Vẫn hủy?",
  "details": { "cancelDeadline": "2026-12-09T20:00:00+07:00", "paid": false } } }
// Request lần 2 → 200 HomeVisit {status: CANCELLED, quotaForfeited: true}
{ "reason": "Gia đình đưa cụ về quê", "acceptForfeit": true }
```

### 3.10 CMS chung

#### `POST /admin/auth/login` *(FR-80)* `{ email, password, totp }` → `{ cmsUser: CmsUser, tokens: Tokens }`. Lỗi: `AUTH_INVALID` · `AUTH_TOTP_INVALID` · `AUTH_TEMP_LOCKED` · `AUTH_LOCKED`.
#### `POST /admin/auth/refresh` `{ refreshToken }` → `Tokens` (nhàn rỗi > 30 phút → `UNAUTHENTICATED`). `POST /admin/auth/logout` → 204 (STF: `onDuty=false`, đóng `duty_shifts` `LOGOUT`). `POST /admin/auth/change-password` `{ currentPassword, newPassword }` → 204. `GET /admin/me` → *CmsUser*.
#### `PUT /admin/me/duty` *(FR-50)* `{ onDuty: bool }` → *CmsUser*. Bật → mở `duty_shifts`, vào phòng socket `staff:onduty`; tắt khi còn ca chưa đóng (`handlerId = me`) → `409 STAFF_HAS_OPEN_CASES` (`details.caseIds`) — R-17, không có chuyển ca ở v1.0.

### 3.11 CMS — Nhân viên / Chuyên viên

#### `GET /admin/monitor/elders?mine=true|false&alert=` *(FR-50, R-19)*
→ phân trang `[{ elder: {id, fullName, age, address, area}, plan, mine, assignedStaff: {fullName}, deviceOnline, cameraOffline, band: {displayState, battery, lastDataAt} | null, latest🩺: {hr, spo2, at} | null, openCase: {id, status, overdue} | null, alerts: ["BAND_DISCONNECTED"|"NOT_WORN"|"LOW_BATTERY"|"CAMERA_OFFLINE"|"DEVICE_OFFLINE"|"PERMISSION_MISSING"] }]`. Mặc định STF `mine=true` (NCT Premium phụ trách + NCT có ca mở); SPC chỉ được `mine=true` (tab "NCT phụ trách" ở C06 → C05, R-19); có ca mở → đầu danh sách. `latest` chỉ khi `CMS-H`. Client vào phòng `elder:<id>` (§4) để nhận `vitals.tick`.

#### `GET /admin/cases?status=OPEN|WAITING|ESCALATED|IN_PROGRESS|DISPATCHED|ON_SITE|CLOSED&mine=true&from&to` *(FR-51)*
`status=OPEN` (mặc định) = mọi trạng thái khác `CLOSED`; sắp xếp: `ESCALATED` → `WAITING` (cũ trước) → còn lại theo `createdAt`. → phân trang `[{ id, elderName, elderAge, type, sources, status, createdAt, escalatedAt, handlerName, overdue, mine }]`. SPC chỉ thấy ca được nhờ; ADM thấy tất cả (metadata).
#### `GET /admin/cases/{id}` → *IncidentCase* (bản 🩺 đầy đủ khi `CMS-H`; người xử lý/được nhờ luôn có). Ghi `CASE_VIEW`.

#### `POST /admin/cases/{id}/take` *(FR-51)*
Không body. → `200 IncidentCase` (`IN_PROGRESS`, `handler = me`). Lỗi: `NOT_ON_DUTY` 409 · `CASE_TAKEN` 409 · `CASE_CLOSED` 409.
```json
// 200
{ "data": { "id": "6750d101e4b0a1b2c3d4e900", "status": "IN_PROGRESS",
  "handler": { "id": "6750e000e4b0a1b2c3d4ef01", "fullName": "Trần Văn Nam" }, "takenAt": "2026-12-03T09:41:05+07:00",
  "elder": { "id": "6750a1c2e4b0a1b2c3d4e600", "fullName": "Nguyễn Văn Cụ", "age": 78, "phone": "0987000111", "address": "Số 1 ngõ Demo, Phường Mẫu, Hà Nội", "plan": "PREMIUM" },
  "type": "SOS", "sources": ["BUTTON"], "createdAt": "2026-12-03T09:40:02+07:00", "overdue": false, "mine": true, "...": "..." } }
// 409 — người tới sau
{ "error": { "code": "CASE_TAKEN", "message": "Trần Văn Nam đã nhận ca lúc 09:41.",
  "details": { "handlerName": "Trần Văn Nam", "takenAt": "2026-12-03T09:41:05+07:00" } } }
```
#### `POST /admin/cases/{id}/notes` *(FR-52)* `{ kind: "CALL"|"NOTE", text (1–1000), callResult?: "ANSWERED"|"NO_ANSWER", visibleToFamily?: bool (mặc định true; ô "Chỉ nội bộ" ở C04 → false) }` → `IncidentCase`. Lỗi: `CASE_CLOSED`.
#### `POST /admin/cases/{id}/consult` *(FR-54)* `{ specialistId? (mặc định CV phụ trách), message (≤ 500) }` → `IncidentCase`; socket `case.updated` tới `user:<specialistId>`. Lỗi: `CASE_CLOSED` · `VALIDATION_ERROR` (CV không ACTIVE).
#### `POST /admin/cases/{id}/advice` *(FR-54)* `{ text (1–2000) }` → `IncidentCase` (timeline `ADVICE`, người thân chỉ thấy "Chuyên viên đã tư vấn"). Lỗi: `CASE_CLOSED`.

#### `POST /admin/cases/{id}/dispatches` *(FR-53)*
Request `{ fieldTeamId, etaMinutes? (1–240), note? (≤ 500) }` — nhân viên đã gọi điện cho đội rồi ghi nhận (D-32). → `201 Dispatch` (`CALLED`); ca `IN_PROGRESS → DISPATCHED`; NOTI `CASE_UPDATE` người thân; máy NCT `STATUS` ("Người hỗ trợ đang đến" khi `EN_ROUTE`).
Lỗi: `CASE_CLOSED` 409 · `FORBIDDEN` (không phải người xử lý / ca chưa nhận) · `VALIDATION_ERROR` (đội ngừng dùng).
```json
// Request
{ "fieldTeamId": "6750f000e4b0a1b2c3d4f101", "etaMinutes": 20, "note": "Đội Cầu Giấy, anh Hùng nhận" }
// 201
{ "data": { "id": "6750f100e4b0a1b2c3d4f201", "caseId": "6750d101e4b0a1b2c3d4e900", "fieldTeamId": "6750f000e4b0a1b2c3d4f101",
  "team": { "name": "Đội phản ứng Cầu Giấy", "phone": "0901000222", "type": "RESPONSE" }, "status": "CALLED",
  "calledAt": "2026-12-03T09:44:00+07:00", "etaMinutes": 20, "note": "Đội Cầu Giấy, anh Hùng nhận" } }
```
#### `PATCH /admin/dispatches/{id}` `{ status: "EN_ROUTE"|"ARRIVED"|"DONE"|"CANCELLED", etaMinutes?, note? }` → `Dispatch` (chỉ tiến theo LLD §5.3; `ARRIVED` → ca `ON_SITE`). Lỗi: `CASE_CLOSED` · `VALIDATION_ERROR` (lùi trạng thái).

#### `POST /admin/cases/{id}/close` *(FR-52)*
Request `{ outcome, outcomeDetailId?, closeNote? (bắt buộc khi OTHER, ≤ 1000), createHomeVisit?: {serviceId, scheduledDate, slot, note?} }`. Điều kiện: mọi điều đội `DONE`/`CANCELLED`. → `IncidentCase` (`CLOSED`); sự kiện của ca nhận `outcome`; NOTI `CASE_CLOSED` người thân; máy NCT `STATUS`. `createHomeVisit` → tạo lượt `origin CENTER, centerReason INCIDENT` (không trừ lượt).
Lỗi: `CASE_CLOSED` 409 · `FORBIDDEN` · `VALIDATION_ERROR` "Còn đội đang làm nhiệm vụ".
```json
// Request
{ "outcome": "SUPPORTED_ON_SITE", "outcomeDetailId": "6751400ae4b0a1b2c3d4ee03", "closeNote": "Cụ trượt chân, trầy nhẹ, đội đã sơ cứu" }
// 409
{ "error": { "code": "CASE_CLOSED", "message": "Ca sự cố đã đóng." } }
```

#### `POST /admin/cases/{id}/live-sessions` *(FR-16, D-36)*
Request `{ cameraId }` → `201 { hlsUrl, expiresAt }`. Push `LIVE_VIEW {by: CENTER}` máy NCT + NOTI `LIVE_VIEW_BY_CENTER` người thân; ghi `LIVE_VIEW` (kèm `caseId`).
Lỗi: `LIVE_VIEW_NO_OPEN_CASE` 403 (ca đã đóng) · `FORBIDDEN` (không phải người xử lý) · `NOT_FOUND` (camera không thuộc NCT của ca) · `VALIDATION_ERROR` "Camera đang mất kết nối".
```json
// 201
{ "data": { "hlsUrl": "https://demo.example.ts.net/hls/cam_6750b2aae4b0a1b2c3d4e710/index.m3u8?t=lv_9Qe3...", "expiresAt": "2026-12-03T09:50:00+07:00" } }
// 403
{ "error": { "code": "LIVE_VIEW_NO_OPEN_CASE", "message": "Chỉ xem được camera khi có ca sự cố đang mở." } }
```

#### `GET /admin/elders/{id}/overview` *(C05)* · `CMS-H`
→ `{ elder: Elder, card: EmergencyCard, band: Band|null, latestVitals: {hr, spo2, at}|null, openCase: {id, status}|null, recentEvents: Event[≤10], reports: [{id, weekStart, status}] ≤ 4, upcomingVisits: HomeVisit[≤ 5], access: "ASSIGNED"|"CASE_HANDLER"|"CASE_CONSULT" }`. Ghi `VIEW_HEALTH_PROFILE` (+ `caseId`).
#### `GET /admin/elders/{id}/health-profile` → như #71. `PUT` (SPC) → như #72, `updatedBy {type: CMS}`, ghi `EDIT_HEALTH_PROFILE`, NOTI người thân "Chuyên viên đã cập nhật hồ sơ sức khỏe".
#### `GET /admin/elders/{id}/vitals` → như #70; ghi `VIEW_VITALS`.

#### `GET /admin/weekly-reports?status=DRAFT|PUBLISHED|CANCELLED&mine=true&weekStart=` → phân trang `[{ id, elderName, weekStart, status, flags, specialistName, generatedAt }]` (SPC mặc định `mine=true&status=DRAFT`).
#### `GET /admin/weekly-reports/{id}` → *WeeklyReport* (ghi `VIEW_WEEKLY_REPORT`).
#### `PUT /admin/weekly-reports/{id}/comment` *(FR-63)* `{ comment (10–2000), recommendations: string[≤10] (mỗi ≤ 300) }` → *WeeklyReport*. Lỗi: `REPORT_ALREADY_PUBLISHED` 409.
#### `POST /admin/weekly-reports/{id}/publish` *(FR-63)*
Không body. → *WeeklyReport* (`PUBLISHED`); hủy job `REPORT_AUTOPUBLISH`; NOTI `WEEKLY_REPORT` mọi người thân. Không ai phát hành sau 72 giờ → hệ thống tự phát hành (`autoPublished: true`, R-16); NCT hết Premium khi còn `DRAFT` → `CANCELLED`. Lỗi: `REPORT_ALREADY_PUBLISHED` 409 · `VALIDATION_ERROR` "Vui lòng nhập nhận xét trước khi phát hành".
```json
// 200
{ "data": { "id": "6751500ae4b0a1b2c3d4ef10", "elderId": "6750a1c2e4b0a1b2c3d4e600", "weekStart": "2026-11-24", "weekEnd": "2026-11-30",
  "status": "PUBLISHED", "metrics": { "hr": { "avg": 74, "min": 52, "max": 118 }, "spo2": { "avg": 95, "min": 88 },
  "wornHoursPerDay": 19.4, "wornPct": 0.81, "activeMinutesPerDay": 46, "coveragePct": 0.83,
  "incidents": { "FALL": 0, "SOS": 1, "VITALS": 1, "falseAlarm": 1 }, "breaches": { "HR_HIGH": 0, "HR_LOW": 0, "SPO2_LOW": 1 },
  "outOfRangeMinutes": 3, "prev": { "hrAvg": 72, "spo2Avg": 96, "wornHoursPerDay": 20.1, "activeMinutesPerDay": 52 } },
  "flags": ["LOW_ACTIVITY"], "comment": "Nhịp tim ổn định, SpO2 có 1 đợt giảm ngắn lúc ngủ…",
  "recommendations": ["Đi bộ nhẹ 15 phút sau bữa sáng", "Đeo vòng cả khi ngủ"],
  "specialist": { "fullName": "ThS. Lê Thu Hà" }, "publishedAt": "2026-12-01T15:20:00+07:00", "autoPublished": false } }
// 409
{ "error": { "code": "REPORT_ALREADY_PUBLISHED", "message": "Báo cáo đã được phát hành." } }
```

#### `GET /admin/home-visits?status&from&to&elderId&mine` → phân trang *HomeVisit* (`REQUESTED` trước, rồi `scheduledDate` tăng dần). ADM: metadata (không `note`, `result`).
#### `POST /admin/elders/{id}/home-visits` *(FR-72)* `{ serviceId, scheduledDate, slot, centerReason: "INCIDENT"|"REPORT"|"OTHER", caseId?, reportId?, note? }` → `201 HomeVisit` (`origin CENTER`, không trừ lượt, **không** áp CFG-28; vẫn cần NCT Premium hoặc `caseId` của ca còn mở). NOTI `VISIT_SCHEDULED` người thân khi đã xếp lịch.
#### `PATCH /admin/home-visits/{id}` *(FR-71, FR-72)*
| Trường | Kiểu | Khi nào |
|--------|------|---------|
| scheduledAt | ISO | Xếp lịch — nằm trong buổi `slot` của `scheduledDate` |
| fieldTeamId | string | Đội `CARE` đang dùng |
| status | enum | `SCHEDULED` (cần `scheduledAt` + `fieldTeamId`) → `IN_PROGRESS` → `COMPLETED`; `CANCELLED` (cần `cancelReason`) |
| result | `{summary (≤ 1000), observations?, followUp?}` | Bắt buộc khi `COMPLETED` |
| cancelCategory | enum | Khi `CANCELLED`: `CENTER` (trung tâm không sắp xếp được / sự cố từ trung tâm → không tính lượt, lượt trả phí `refundDue = true`) \| `FAMILY_SIDE` (người thân hủy muộn qua điện thoại / NCT vắng nhà → `quotaForfeited`, không hoàn tiền) — QT-32, FR-72 |
| cancelReason | string(5–500) | Khi `CANCELLED` |

→ *HomeVisit*; NOTI `VISIT_SCHEDULED` / `VISIT_COMPLETED` / `VISIT_CANCELLED` người thân. Lỗi: `VALIDATION_ERROR` (chuyển trạng thái sai).
```json
// Request — xếp lịch
{ "status": "SCHEDULED", "scheduledAt": "2026-12-10T09:00:00+07:00", "fieldTeamId": "6750f000e4b0a1b2c3d4f305" }
// Request — hoàn tất
{ "status": "COMPLETED", "result": { "summary": "Đo HA 135/85, hỗ trợ tắm, nhắc uống đủ nước", "followUp": "Theo dõi HA tuần sau" } }
```

### 3.12 CMS — Admin

Quy ước: dữ liệu trả cho Admin là **metadata** (không trường 🩺). Mọi thao tác ghi `access_logs` (`ADMIN_*`).

#### `GET /admin/cms-users?role&status&q` → phân trang *CmsUser* + `assignedCount`.
#### `POST /admin/cms-users` *(FR-80)* `{ email, fullName (V-NAME), phone (V-PHONE), role }` → `201 { cmsUser, temporaryPassword, totpUri }` (TOTP bắt buộc cả 3 vai trò — R-06) (hiển thị 1 lần). Lỗi: `VALIDATION_ERROR` (email trùng).
#### `PATCH /admin/cms-users/{id}` `{ fullName?, phone?, status? }` (`role` không đổi được) → *CmsUser*. Khóa → thu hồi phiên, `onDuty=false`. Lỗi: `LAST_ADMIN` 409 · `STAFF_HAS_OPEN_CASES` 409 (STAFF còn ca chưa đóng — R-17) · `FORBIDDEN` (tự khóa mình) · `VALIDATION_ERROR` "Hãy chuyển phân công trước khi khóa" (`details.elders`).
#### `POST /admin/cms-users/{id}/reset-password` `{ resetTotp?: bool }` → `{ temporaryPassword, totpUri? }`.

#### `GET /admin/users?status&q` → `[{ id, fullName, phoneMasked, status, elderCount, createdAt, lastLoginAt }]` (`q` khớp tên hoặc SĐT đầy đủ).
#### `PATCH /admin/users/{id}` `{ status: "LOCKED"|"ACTIVE", reason (5–500 khi khóa) }` → `User`. `POST /admin/users/{id}/reset-password` → `{ temporaryPassword }` (12 ký tự, 1 lần; FR-03).

#### `GET /admin/elders?plan&status&q&unassigned&needsBand` → `[{ id, fullName, age, status, plan, premiumUntil, memberCount, device: {paired, lastSeenAt}, cameraCount, band: {code, status} | null, assignment: {staffName, specialistName} | null, hasOpenCase }]`. `unassigned=true` / `needsBand=true` lọc NCT Premium chưa phân công / chưa cấp vòng.
#### `GET /admin/elders/{id}` → như trên + `members[]` (tên, SĐT che), `subscription`, `recentPayments[≤5]`.
#### `DELETE /admin/elders/{id}/members/{userId}` `{ reason }` → 204. `DELETE /admin/elders/{id}/device` → 204.

#### `PUT /admin/elders/{id}/assignment` *(FR-82, D-33)*
Request `{ staffId, specialistId }` — NCT `PREMIUM`; `staffId` role `STAFF`, `specialistId` role `SPECIALIST`, cả hai `ACTIVE`. Thay thế phân công cũ (`REPLACED`); báo cáo tuần `DRAFT` chuyển sang chuyên viên mới.
→ `200 { elderId, staff: {id, fullName, phone}, specialist: {id, fullName}, assignedAt }`; NOTI người thân "Nhân viên phụ trách: …". Lỗi: `PREMIUM_REQUIRED` 403 · `VALIDATION_ERROR` (sai vai trò / bị khóa).
```json
// Request
{ "staffId": "6750e000e4b0a1b2c3d4ef01", "specialistId": "6750e000e4b0a1b2c3d4ef05" }
// 200
{ "data": { "elderId": "6750a1c2e4b0a1b2c3d4e600", "staff": { "id": "6750e000e4b0a1b2c3d4ef01", "fullName": "Trần Văn Nam", "phone": "0903000111" },
  "specialist": { "id": "6750e000e4b0a1b2c3d4ef05", "fullName": "ThS. Lê Thu Hà" }, "assignedAt": "2026-12-03T10:05:00+07:00" } }
// 403
{ "error": { "code": "PREMIUM_REQUIRED", "message": "Tính năng này thuộc gói Premium.", "details": { "elderId": "6750a1c2e4b0a1b2c3d4e600" } } }
```

#### `GET /admin/plans` → `Plan[]` (cả gói ngừng bán). `POST /admin/plans` `{ name, months (1|6|12), price, description?, sort? }` → `201 Plan`. `PATCH /admin/plans/{id}` `{ name?, price?, active?, description?, sort? }` → `Plan` (đơn đang `PENDING` giữ giá cũ). Lỗi: `VALIDATION_ERROR` (đã có gói đang bán cùng `months`).
#### `GET /admin/payments?status&provider&purpose&refundDue&from&to&q` → phân trang *Payment* (`q` khớp `orderCode`, tên NCT). 
#### `POST /admin/payments/{id}/refund-mark` *(D-38)* `{ note (5–500) }` → *Payment* (`refundStatus REFUNDED_MANUAL`, `refundDue false`). Lỗi: `VALIDATION_ERROR` (đơn không `PAID` / đã đánh dấu).
#### `GET /admin/subscriptions?status&expiringInDays` → phân trang `[{ elderId, elderName, status, startAt, endAt, lastPlan, renewals }]`.

#### `GET /admin/bands?status&recoverDue&q` → phân trang `Band & {elder: {id, fullName} | null, history}`.
#### `POST /admin/bands` `{ codes: string[1..100], firmware?, note? }` → `201 { created: Band[], skipped: string[] }` (mã trùng bị bỏ qua).
#### `PATCH /admin/bands/{id}` `{ status?: "BROKEN"|"IN_STOCK" (chỉ từ RECOVERED), firmware?, note? }` → *Band*.
#### `POST /admin/bands/{id}/assign` *(FR-40)* `{ elderId }` → *Band* (`ASSIGNED`); NOTI `BAND_ASSIGNED` người thân, push `SYNC scope=BAND` máy NCT (E07 hiện nút ghép). Lỗi: `BAND_NOT_IN_STOCK` 409 · `PREMIUM_REQUIRED` 403 · `BAND_ALREADY_ASSIGNED` 409 (NCT đã có vòng — R-18).
#### `POST /admin/bands/{id}/recover` `{ note? }` → *Band* (`RECOVERED`, `elderId = null`); push `SYNC scope=BAND`.
#### `GET /admin/cameras?status&q` → `[{ id, name, elderName, status, offlineReason, lastFrameAt, events30d, falseAlarmRate }]`. `PATCH /admin/cameras/{id}` `{ disabled: bool, reason (khi true) }` → mục đã cập nhật; NOTI người thân.

#### `GET /admin/field-teams?type&areaId&active` → *FieldTeam[]* (STF chỉ đọc — R-19 — dùng khi điều đội / xếp lịch, gợi ý đội cùng `areaId` của NCT trước). `POST` `{ name, phone, type, areaIds[], note? }` → `201 FieldTeam`. `PATCH /{id}` (một phần + `active`) → *FieldTeam*.
#### `GET /admin/catalog?kind` → `[{ id, kind, name, extra, hidden, sort }]`. `POST` `{ kind, name, extra?, sort? }` · `PATCH /{id}` `{ name?, extra?, hidden?, sort? }`. `CARE_SERVICE.extra.price` 0–10.000.000; `CASE_OUTCOME.extra.outcome` ∈ enum kết quả. Lỗi: `CATALOG_EXISTS` 409.
#### `GET /admin/configs` → `[{ key, label, value, default, min, max, unit, updatedAt }]` (CFG-01..31).
#### `PUT /admin/configs` `{ items: [{ key, value }], reason (5–500) }` → các mục đã cập nhật (tất cả hoặc không). Lỗi: `CONFIG_OUT_OF_RANGE` 400 (`details: {key, min, max}`).
#### `GET /admin/configs/history?key&from&to` → phân trang `config_history`.

#### `GET /admin/reports?type&from&to` *(FR-88)* — khoảng ≤ 366 ngày
| `type` | `data` |
|--------|--------|
| `OVERVIEW` | `{ users, elders: {total, free, premium}, pairedDevices, cameras, bandsByStatus, cmsUsersByRole }` |
| `INCIDENTS` | `{ byType, bySource, byOutcome, falseAlarmRate, free: {avgResponseSec}, premium: {avgTakeSec, p95TakeSec, avgHandleSec, escalationRate, avgArriveSec}, byDay: [{date, FALL, SOS, VITALS}] }` |
| `CENTER` | `[{ staffName, shifts, dutyHours, casesTaken, avgTakeSec, avgHandleSec }]` + `[{ specialistName, reportsPublished, avgPublishDelayHours, consults }]` |
| `REVENUE` | `{ total, byPurpose, byProvider, byPlan, refundedManual, newPremium, renewals, expired }` |
| `HOMECARE` | `{ total, byStatus, free, paid, center, cancelRate, forfeited }` |

`GET /admin/reports/export?type&from&to` → `text/csv` UTF-8 BOM (ghi `EXPORT_REPORT`).
#### `GET /admin/access-logs?elderId&actorId&action&from&to` → phân trang bản ghi `access_logs`.

### 3.13 API nội bộ

#### `GET /internal/cameras` → `{ config: { confidence: 0.70, lieSeconds: 5, mergeMinutes: 2 }, cameras: [{ id, elderId, rtspUrl (đã gồm user:pass), status }] }` — chỉ camera hồ sơ `ACTIVE`, không `PAUSED`/`DISABLED`.
#### `POST /internal/fall-events` (multipart) — `cameraId`, `detectedAt`, `confidence`, `multiPerson`, `image` (JPEG), `clip` (MP4 ≤ 20 MB) → `201 { eventId, merged: bool, status }`. Lỗi: `NOT_FOUND` (camera đã xóa) · `CAM_PAUSED` 409 (`ai` bỏ sự kiện).
#### `POST /internal/camera-status` `{ sentAt, cameras: [{ id, streamOk, lastFrameAt }] }` → 204 (OFFLINE/ONLINE do `CAMERA_CHECK` quyết theo CFG-06).
#### `POST /internal/heartbeat` `{ sentAt, version, gpu: {name, memUsedMb}, workers }` → 204 (`AI_HEARTBEAT_CHECK` dùng mốc này).
#### `POST /internal/live-auth` — body MediaMTX (`{ user, password, ip, action, path, protocol, id, query }`) → 200 cho phép / 401 từ chối (không envelope). Chỉ chấp nhận `action = read`, `path = cam_<cameraId>`, `query` chứa `t` hợp lệ; phiên `reason = CASE` → ca còn `isOpen`.

---

## 4. Hợp đồng Socket.IO (#87)

- **Kết nối:** `io("https://<host>", { path: "/api/v1/admin/ws", auth: { token: <accessToken> }, transports: ["websocket"] })`. Token hết hạn → server ngắt với `connect_error {code: "UNAUTHENTICATED"}`, client refresh rồi nối lại. Nối lại → **gọi REST làm mới** (không phát lại sự kiện cũ).
- **Namespace `/admin`** (CMS JWT — `io("https://<host>/admin", {path: "/api/v1/admin/ws", …})`) và **`/family`** (USER JWT — màn F16; E04/E05 không dùng socket) — R-07. Namespace gốc `/` từ chối. App mất socket → poll `GET /cases/{id}` mỗi 10 s.

**Phòng (server tự gán / client xin vào)** — mọi phòng thuộc `/admin`, trừ `case:<id>` có ở cả hai namespace:

| Phòng | Thành viên | Cách vào |
|-------|-----------|----------|
| `cms` | mọi kết nối CMS | tự động |
| `admin` | `ADMIN` | tự động |
| `staff:onduty` | `STAFF` có `onDuty = true` | tự động khi kết nối / `PUT /admin/me/duty` |
| `user:<cmsUserId>` | chính người đó | tự động |
| `elder:<elderId>` | NV/CV có `CMS-H` | client gửi `elders.subscribe` |
| `case:<caseId>` | CMS mở C04; người thân (`/family`) có `FAM` | client gửi `case.subscribe` |

**Client → server** (ack trả `{ ok, granted? }`):

| Sự kiện | Payload | Ghi chú |
|---------|---------|---------|
| `elders.subscribe` / `elders.unsubscribe` | `{ elderIds: string[≤50] }` | Ack `granted[]` = id có `CMS-H` |
| `case.subscribe` / `case.unsubscribe` | `{ caseId }` | `/admin` : CMS có quyền xem ca · `/family` : `FAM` |

**Server → client:**

| Sự kiện | Phòng | Payload | Dùng ở |
|---------|-------|---------|--------|
| `case.created` | `staff:onduty`, `admin`, `user:<assignedStaffId>` | `{ caseId, elderId, elderName, type, sources, status: "WAITING", createdAt, assignedStaffId }` (client tự tính "của tôi") | C03 (âm báo), C02 |
| `case.updated` | `staff:onduty`, `admin`, `case:<id>`, `user:<consultSpecialistId>` | `{ caseId, elderId, status, handler: {id, fullName}\|null, escalatedAt, consultSpecialistId, familyAck: bool, lastTimeline: {at, kind, byName}, updatedAt }` | C02, C03, C04 |
| `case.updated` (namespace `/family`) | `case:<id>` | *CaseProgress* | F16 |
| `vitals.tick` | `elder:<id>` | `{ elderId, t, hr, spo2, worn, battery, active? }` (mỗi lô phút và mỗi `latest`) | C02, C05 |
| `band.status` | `elder:<id>`, `cms` | `{ elderId, bandId, displayState, battery, since }` | C02, C10 |
| `elder.status` | `cms` | `{ elderId, plan, deviceOnline, cameraOffline, openCaseId, alerts[] }` | C02, C08 |

Không phát dữ liệu sức khỏe ngoài phòng `elder:<id>` / `case:<id>` đã kiểm tra quyền.

## 5. Hợp đồng push (FCM data message)

Mọi message là **data-only**, không chứa giá trị y tế; luôn có `audience` = `ELDER` (máy NCT) \| `FAMILY` (người thân) để app một-cho-hai-chế-độ định tuyến (D-20). `android.priority = high` cho `ALARM`, `COUNTDOWN`, `NOTI` category `CASE_*`.

| `kind` | `audience` | Trường `data` | Hành vi app |
|--------|-----------|---------------|-------------|
| `ALARM` | FAMILY | `eventId, eventType, elderName, round, test, escalated ("0"\|"1"), caseId?` | Full-screen intent + chuông (F15); mở → `GET /events/{id}`; `escalated` → hiện thêm "Trung tâm chưa nhận ca" |
| `COUNTDOWN` | ELDER | `eventId, type, countdownEndsAt` | Máy NCT hiện E05 "Tôi ổn" (sự kiện từ camera; sự kiện phát hiện tại máy thì máy tự hiện) |
| `STATUS` | ELDER | — | Gọi `GET /elder/status` (E04/E05: "Trung tâm đang xử lý", "Người hỗ trợ đang đến") |
| `SYNC` | ELDER | `scope` (`ALL` \| `SOS` \| `PIN` \| `PLAN` \| `BAND` \| `CONFIG`) | Gọi `GET /elder/me`; `CONFIG` → ghi lại đặc tính GATT `config` (CFG-09/10) xuống vòng — R-03 |
| `LIVE_VIEW` | ELDER | `active ("1"\|"0"), by ("FAMILY"\|"CENTER")` | Hiện / ẩn "Đang có người xem camera" |
| `LIVE_WATCH` | ELDER | `until` (ISO) | Có người xem chỉ số (F22, C02, C05): gửi `latest` mỗi 5 s tới `until` (gia hạn bằng `liveWatch` trong phản hồi `POST /elder/vitals`) — R-10 |
| `DEVICE_REVOKED` | ELDER | — | Xóa `deviceKey`, về E01 |
| `NOTI` | FAMILY | `category, title, body, elderId?, refId?` | Thông báo thường; `title/body` chỉ chứa tên + loại việc. Premium chưa leo thang (`CASE_OPENED`) mở thẳng F16; F15 chỉ cho `ALARM` (Free và ca leo thang) — R-20 |

`NOTI.category` (màn đích: FSD):

| Nhóm | Category |
|------|----------|
| Sự cố | `CASE_OPENED` (Premium, ưu tiên cao, **không** chuông) · `CASE_TAKEN` · `CASE_UPDATE` (điều đội, đội tới) · `CASE_ESCALATED` (đi kèm `ALARM`) · `CASE_CLOSED` · `EVENT_ACKED` · `EVENT_RESOLVED` · `ELDER_OK` · `LIVE_VIEW_BY_CENTER` |
| Thiết bị | `CAMERA_OFFLINE` · `CAMERA_ONLINE` · `CAMERA_DISABLED` · `PAUSE_ENDED` · `BAND_ASSIGNED` · `BAND_DISCONNECTED` · `BAND_NOT_WORN` · `BAND_LOW_BATTERY` · `PERMISSION_MISSING` · `DEVICE_BOUND` · `ELDER_CONSENT_DECLINED` |
| Gói & thanh toán | `PAYMENT_SUCCESS` · `PAYMENT_FAILED` · `PREMIUM_REMIND` (`body` chứa số ngày còn lại) · `PREMIUM_EXPIRED` |
| Sức khỏe & chăm sóc | `WEEKLY_REPORT` · `HEALTH_PROFILE_UPDATED` · `ASSIGNMENT_CHANGED` · `VISIT_SCHEDULED` · `VISIT_COMPLETED` · `VISIT_CANCELLED` |
| Người thân | `MEMBER_JOINED` · `MEMBER_REMOVED` |

---

## ✅ Checklist trước GATE-3
- [x] §1 quy ước chung (base URL, 5 kiểu xác thực, ký hiệu quyền theo hợp đồng CR-02 §10, envelope + ngoại lệ IPN/return/live-auth, phân trang, mã lỗi chung) — khai một lần.
- [x] §2 danh mục endpoint đánh số liên tục 1..151 (150 HTTP + Socket.IO), **đúng đường dẫn hợp đồng §10**, không thêm endpoint ngoài hợp đồng; mỗi dòng gắn FR và quyền; phủ FR-01..FR-89.
- [x] Đối tượng dùng chung mới (ElderSummary có plan/premiumUntil/badges, Event, IncidentCase, CaseProgress, Dispatch, Band, VitalPoint, Plan, Subscription, Payment, HealthProfile, EmergencyCard, WeeklyReport, HomeVisit, FieldTeam, CmsUser); đánh dấu trường 🩺 bị bỏ khỏi bản metadata.
- [x] Chi tiết + ví dụ JSON cho: bind-device, elder pair-codes (2), elder/events, elder/sos, elder/vitals, payments + 2 IPN + return, cases take/close/dispatches, live-sessions CMS, home-visits (app + CMS), weekly-reports publish, assignment.
- [x] IPN trả đúng định dạng cổng: VNPay `{RspCode, Message}` (00/01/02/04/97/99), MoMo HTTP 204.
- [x] Hợp đồng Socket.IO (§4, namespace `/admin` + `/family` — R-07) và push FCM có `audience` + category mới, `LIVE_WATCH` (§5).
- [x] Áp R-01..R-25: `pairCode` 8 ký tự, gắn máy không đổi trạng thái, `openIncident` + `status=open`, `active`, visit nháp + `lateIpn`, ≤ 60 ngày, `autoPublished`, `mine=true` cho SPC, STF đọc đội hiện trường, mã lỗi R-18.
- [x] Tên trường & enum khớp LLD v1.0; mã lỗi khớp LLD §5.1.
- [x] OpenAPI sinh từ code (`swagger-autogen`) đối chiếu ở GATE-4.
