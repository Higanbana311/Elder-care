# Luồng nhắc uống thuốc — đọc code theo từng bước

> Màn hình: app người thân **F24, F25, F26** · máy người già **E05** (mở từ E03) · CMS **C21**.
> API **#94–#101** · Database: `medications` (lịch thuốc), `medication_logs` (mỗi liều một dòng).

## 1. Tóm tắt trong 5 câu

1. Người thân thêm thuốc và giờ uống ở F25 → lưu 1 dòng vào `medications`.
2. Backend có một việc chạy ngầm mỗi 60 giây. Đến giờ uống → thêm 1 dòng `PENDING` (chờ uống) vào `medication_logs` và gửi thông báo tới máy người già.
3. Máy người già tự mở E05, đọc to "Đến giờ uống thuốc".
4. Người già bấm "Đã uống" → dòng đó thành `TAKEN`, ghi `takenAt`.
5. Quá 30 phút chưa bấm → dòng đó thành `MISSED` (bỏ liều), người thân nhận thông báo, C21 hiện màu đỏ.

```
PENDING ──(bấm "Đã uống")──> TAKEN
   └─────(quá 30 phút)─────> MISSED
```

## 2. Tìm file ở đâu

| Lớp | File | Làm gì |
|---|---|---|
| App người thân | `family_mode/f24_medications_screen.dart` | danh sách thuốc, nút Ngừng thuốc |
| | `family_mode/f25_medication_form_screen.dart` | form thêm / sửa |
| | `family_mode/f26_medication_logs_screen.dart` | lịch sử uống theo ngày |
| Máy người già | `elder_mode/e05_medications_today_screen.dart` | thuốc hôm nay, nút "Đã uống", đọc thành tiếng |
| | `elder_mode/e03_elder_home.dart` → `checkMedications()` | tự mở E05 khi có liều đến giờ |
| CMS | `pages/monitor/C21MedicationsPage.jsx` | bảng các liều, lọc |
| Đường dẫn API | `routes/elders.routes.js` (#94, #95, #98) · `medications.routes.js` (#96, #97) · `device.routes.js` (#99, #100) · `monitor.routes.js` (#101) | |
| Controller | `controllers/medications.controller.js` | kiểm đăng nhập / khóa máy → gọi service |
| Nghiệp vụ | `services/medications.service.js` | mỗi API một hàm |
| Chạy ngầm | `jobs/medicationReminder.js` | tạo liều đúng giờ, đánh dấu bỏ liều. `server.js` gọi `medicationReminder.start()` |
| Database | `models/Medication.model.js` · `models/MedicationLog.model.js` | |

File app nằm trong `apps/mobile/lib/`, CMS trong `cms/src/`, còn lại trong `backend/src/`.

## 3. Người thân thêm thuốc (F25, nút "Lưu")

| Bước | Ở đâu | Làm gì |
|---|---|---|
| 1 | `f25_…` → `save()` | Khóa nút "Lưu", gom các ô thành `{ name, dose, times, startDate, endDate, note }` |
| 2 | `api_client.dart` → `callApi('POST', '/elders/:id/medications')` | Gắn token rồi gửi. Sửa thì `PUT /medications/:id` |
| 3 | `elders.routes.js` #95 → `medications.controller.js` → `create()` | `checkLogin()` xem ai đang gọi |
| 4 | `medications.service.js` → `create()` | Phải là người thân (`requireFamily`), phải là người già của mình (`canAccessElder`) |
| 5 | → `checkForm()` | Kiểm từng ô: tên, liều bắt buộc; 1–6 giờ dạng `HH:mm`, không trùng; ngày kết thúc không trước ngày bắt đầu |
| 6 | → `formToFields()` rồi `Medication.create()` | Bỏ khoảng trắng thừa, xếp giờ uống rồi ghi 1 dòng vào **`medications`**: `name`, `dose`, `note`, `times`, `startDate`, `endDate`, `active: true`, `createdBy` |
| 7 | F25 | Hiện "Đã lưu", quay về F24, F24 tải lại danh sách |

**Lỗi:** sai ô nào → `VALIDATION_ERROR` kèm tên ô → chữ đỏ ngay dưới ô đó. Sửa thuốc đã ngừng → `MEDICATION_STOPPED`.

**Nút "Ngừng thuốc" (F24):** hỏi lại → `POST /medications/:id/stop` → `stop()` đặt `active = false` và xóa các dòng `PENDING` của thuốc đó trong `medication_logs`, để không báo "bỏ liều" nhầm. Các dòng đã uống / bỏ liều vẫn giữ.

**Chữ "Đã hết ngày uống" (F24):** thuốc chưa bấm ngừng nhưng đã qua ngày kết thúc. Máy không nhắc nữa. F24 tự so ngày trong `isFinished()`, không lưu gì vào database. Muốn uống tiếp thì chạm vào thuốc và đổi ngày kết thúc.

## 4. Đến giờ uống (chạy ngầm, không có nút)

`jobs/medicationReminder.js` → `runOnce()`, mỗi 60 giây:

**Việc 1 — `createDueDoses()`**

| Bước | Làm gì |
|---|---|
| 1 | `findMedicationsOn()` tìm trong `medications` các thuốc `active = true` và còn trong khoảng ngày uống |
| 2 | `isDue()` xét từng giờ uống: nằm trong 30 phút vừa qua, và thuốc được lưu trước giờ đó |
| 3 | `createDose()` bỏ qua người già đã xóa |
| 4 | `createDose()` → `MedicationLog.create()` thêm 1 dòng `PENDING` vào **`medication_logs`** |
| 5 | `notifyDevice(…, 'MEDICATION_DUE')` gửi 1 push tới máy người già, dù có nhiều thuốc cùng giờ |

**Việc 2 — `markMissedDoses()`**

| Bước | Làm gì |
|---|---|
| 1 | Tìm các dòng `PENDING` đã quá 30 phút |
| 2 | Đổi thành `MISSED` |
| 3 | `notify(…, 'MEDICATION_MISSED')`: thêm 1 dòng vào **`notifications`** và gửi push cho người thân. Bỏ nhiều thuốc thì gộp tên vào 1 thông báo |

## 5. Máy người già nhắc và bấm "Đã uống"

| Bước | Ở đâu | Làm gì |
|---|---|---|
| 1 | `e03_…` → `load()` → `checkMedications()` | Mỗi 60 giây, hoặc ngay khi có push, gọi `GET /device/medications/today` (#99) |
| 2 | `medications.service.js` → `today()` | Ghép các liều đã tới giờ (từ `medication_logs`) với giờ chưa tới (tính từ `medications`, trạng thái `UPCOMING`, không lưu database) |
| 3 | `checkMedications()` | Có liều `PENDING` chưa nhắc → mở E05. **Không mở** khi đang có sự cố, đang giữ nút SOS, hoặc đang ở màn khác |
| 4 | `e05_…` → `load()` → `speakNewDoses()` | Hiện liều đang chờ với nút lớn, `voice.speak()` đọc tên thuốc và liều |
| 5 | Bấm "Đã uống" → `markTaken()` | `POST /device/medication-logs/:id/taken` (#100), kèm khóa thiết bị `X-Device-Key` |
| 6 | `medications.service.js` → `markTaken()` | `findOneAndUpdate({ _id, elderId, status: 'PENDING' })` → **`medication_logs`**: `status: 'TAKEN'`, `takenAt: giờ hiện tại` |
| 7 | E05 | Đọc "Đã ghi nhận", tải lại, liều chuyển xuống dưới với chữ "Đã uống" |

**Lỗi:** bấm khi vừa quá 30 phút → `MEDICATION_LOG_CLOSED` "Đã quá giờ xác nhận liều này". Bấm hai lần → không lỗi, giữ giờ uống lần đầu.

## 6. Xem lại

- **F26 (người thân):** `GET /elders/:id/medication-logs?date=` → `logs()` đọc `medication_logs` của ngày đó.
- **C21 (nhân viên theo dõi):** `GET /monitor/medication-logs` → `listForMonitor()` chỉ lấy người già giao cho mình hoặc chưa giao cho ai, kèm số điện thoại để gọi.

## 7. Câu thầy hay hỏi

**Sao phải có hai collection?** `medications` là lịch ("mỗi ngày uống lúc 8 giờ"), `medication_logs` là việc đã xảy ra ("ngày 23 lúc 8 giờ: đã uống"). Gộp lại thì không biết ngày nào uống, ngày nào bỏ.

**Khác gì ô "Đang điều trị" ở F05?** Ô đó là chữ tự do cho nhân viên cứu hộ đọc. `medications` có giờ uống riêng nên máy mới nhắc được.

**Job chạy hai lần, hoặc hai backend cùng chạy, có bị nhắc trùng không?** Không. `medication_logs` có index **unique** trên (`medicationId`, `scheduledAt`). Lần tạo thứ hai bị database báo lỗi 11000, code bỏ qua và không gửi push.

**Người già bấm "Đã uống" đúng lúc job đổi sang bỏ liều thì sao?** Cả hai lệnh đều có điều kiện `status: 'PENDING'`, nên chỉ lệnh tới trước được thực hiện.

**Backend tắt lúc 8 giờ thì sao?** Bật lại trong 30 phút vẫn nhắc bù, vì job nhìn lại 30 phút vừa qua. Lâu hơn thì liều đó không được tạo.

**Thêm thuốc lúc 8:10 mà giờ uống là 8:00?** Hôm nay không nhắc giờ 8:00 nữa, vì `isDue()` so với `updatedAt` của thuốc. Mặt trái: sửa thuốc sau giờ uống nhưng trước khi job kịp chạy (tối đa 1 phút) thì liều đó cũng bị bỏ qua.

**Sửa tên thuốc có làm đổi lịch sử không?** Không. Tên và liều được chép vào `medication_logs` lúc tạo liều.

**Tên thuốc có được mã hóa không?** Không, lưu chữ thường cho code dễ đọc (đã bỏ mã hóa ngày 25/12/2026). Bảo vệ bằng kiểm quyền `canAccessElder()`. Câu push hiện trên màn khóa không có tên thuốc.

**Máy không nhận được push thì sao?** E03 tự hỏi server mỗi 60 giây nên vẫn nhắc, trễ tối đa khoảng 2 phút. Điều kiện là app đang mở ở màn E03. App đã tắt thì phải có push.

## 8. Đã kiểm

- Test tự động: `backend/tests/medications.test.js` (17 test), `apps/mobile/test/medications_test.dart` (8 test).
- Chạy thử trên máy ảo Android + CMS với database tạm, ngày 23/12/2026: thêm thuốc → tới giờ E05 tự mở → bấm "Đã uống" → F26 đúng; đang có sự cố thì không tự mở, bấm "Tôi ổn" xong mới nhắc; bỏ liều → thông báo ở F20 mở đúng F26 → C21 lọc ra đúng.
- Chạy thử lại ngày 25/12/2026 sau khi viết lại code cho dễ đọc: push FCM thật tới máy ảo cho cả hai loại (`MEDICATION_DUE` khi app chạy nền và khi app đã tắt, `MEDICATION_MISSED` khi app chạy nền), chạm vào mở đúng E05 / F26; đang có sự cố SOS thì E05 không tự mở.
- **Chưa kiểm:** tiếng đọc trên điện thoại thật.
