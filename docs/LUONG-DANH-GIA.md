# Luồng đánh giá sau sự cố — đọc code theo từng bước

> Phạm vi: phần 5, API **#121–#124**.
> Màn mới: app **F33** (chấm sao), **R05** (đánh giá của tôi) · CMS **C19** (tổng hợp đánh giá).
> Chèn thêm vào màn cũ: **F19** (khối đánh giá), **R03** (nút mở R05), **F20** (biểu tượng thông báo).

**Tóm tắt nghiệp vụ:** sự cố đóng với kết quả "Đã cứu hộ" → người thân chấm 1–5 sao, mỗi sự cố 1 lần, gửi rồi không sửa →
nhân viên hiện trường nhận thông báo và xem ở R05 → Admin xem tổng hợp ở C19.

## 1. Tìm file ở đâu

| Lớp | Thư mục | File chính |
|-----|---------|-----------|
| App người thân | `apps/mobile/lib/family_mode/` | `f33_review_screen.dart` · `f19_incident_screen.dart` (các chỗ ghi "Phần 5") |
| App nhân viên hiện trường | `apps/mobile/lib/responder_mode/` | `r05_my_reviews_screen.dart` · `r03_history_screen.dart` (nút "Đánh giá") |
| App dùng chung | `apps/mobile/lib/shared/` | `push.dart` (`openFromPush()`) · `f20_notifications_screen.dart` (`_typeStyle`) · `api_client.dart` (`callApi()`) |
| Web CMS | `cms/src/` | `pages/admin/C19ReviewsPage.jsx` · `App.jsx` (đường dẫn, menu) |
| Backend — đường dẫn API | `backend/src/routes/` | `incidents.routes.js` (#121, #122) · `responder.routes.js` (#123) · `admin.routes.js` (#124) |
| Backend — controller | `backend/src/controllers/` | `reviews.controller.js` (#121–#123) · `admin.controller.js` → `listReviews` (#124) |
| Backend — nghiệp vụ | `backend/src/services/` | `reviews.service.js` (mỗi API một hàm) · `notifications.service.js` (`notify()`) |
| Backend — dữ liệu | `backend/src/models/` | `Review.model.js` |
| Test | `backend/tests/`, `apps/mobile/test/` | `reviews.test.js` · `reviews_screens_test.dart` |

**Một request luôn đi theo một đường:**
màn hình → `callApi()` → `app.js` → `routes/*.routes.js` → controller (`checkLogin()` kiểm token) → `reviews.service.js`
(kiểm vai trò, dữ liệu, nghiệp vụ) → `models/` (MongoDB). Sai ở bước nào thì `throw new AppError('MÃ_LỖI')` →
hàm xử lý lỗi trong `app.js` trả `{ error: { code, message, details } }` → màn hình hiện `message`.

## 2. Collection `reviews`

| Trường | Lấy từ đâu |
|--------|-----------|
| `incidentId` | id trên đường dẫn API. Có index **unique**: mỗi sự cố chỉ 1 đánh giá |
| `missionId`, `responderId` | backend tự lấy từ nhiệm vụ `COMPLETED` của sự cố, app không gửi |
| `elderId` | sự cố |
| `familyId` | người đang đăng nhập |
| `rating` | app gửi, số nguyên 1–5 |
| `comment` | app gửi, tối đa 500 ký tự; để trống thì không lưu trường này |
| `createdAt`, `updatedAt` | mongoose tự ghi (`timestamps: true`) |

## 3. Mở F19 — có hiện khối đánh giá không? (#122)

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `f19_incident_screen.dart` → `load()` | Tải sự cố (#39). Chỉ khi `CLOSED` và `RESCUED` mới gọi `loadReview()` |
| 2 | `loadReview()` → `callApi('GET', '/incidents/:id/review')` | Hỏi sự cố này đã được đánh giá chưa |
| 3 | `incidents.routes.js` → `reviews.controller.js` → `getOfIncident()` | Kiểm đăng nhập rồi gọi service |
| 4 | `reviews.service.js` → `getOfIncident()` | Phải là `FAMILY` và là người thân của người già này (`canAccessIncident()`) |
| 5 | Collection `reviews` | Chỉ đọc: tìm theo `incidentId`. Không có → trả `null` |
| 6 | F19 → `reviewCard()` | `null` → nút "Đánh giá". Có → số sao và nhận xét |

**Đường lỗi:** #122 lỗi (mất mạng, máy chủ hỏng…) → `showReview = false` → ẩn khối đánh giá, phần còn lại của F19 vẫn dùng được.

## 4. Nút "Đánh giá" ở F19 → mở F33

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | F19 → `openReview()` | `Navigator.push` mở `ReviewScreen(incidentId)`. Chưa gọi API, chưa ghi gì |
| 2 | F33 | Người thân chọn sao (biến `rating`), viết nhận xét (`comment`) |
| 3 | F19 → `openReview()` | `await` chờ F33 đóng → gọi lại `loadReview()` → nút đổi thành số sao |

## 5. Nút "Gửi đánh giá" ở F33 (#121)

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `f33_review_screen.dart` → `submit()` | Chưa chọn sao → báo ngay, không gọi máy chủ. Có rồi → khóa nút (`sending = true`) |
| 2 | `callApi('POST', '/incidents/:id/review', { rating, comment })` | Gửi số sao và nhận xét |
| 3 | `incidents.routes.js` → `reviews.controller.js` → `create()` | Kiểm đăng nhập, gọi service, trả mã 201 |
| 4 | `reviews.service.js` → `create()` | Lần lượt: đúng vai trò `FAMILY`? → dữ liệu đúng? → sự cố của người già mình? → `CLOSED` + `RESCUED`? → tìm nhiệm vụ `COMPLETED` |
| 5 | Collection `reviews` | **Ghi** 1 dòng, đủ các trường ở mục 2 |
| 6 | `notifications.service.js` → `notify()` | **Ghi** 1 dòng vào `notifications`: `userId` = nhân viên hiện trường, `type` = `REVIEW_RECEIVED`, `refId` = id đánh giá, `title`, `content`. Rồi gửi push tới các `fcmTokens` của người đó |
| 7 | F33 → F19 | Báo "Đã gửi đánh giá", `Navigator.pop` về F19 |

**Đường lỗi:**

| Khi nào | Backend trả | Màn hình |
|---------|-------------|----------|
| Số sao không phải số nguyên 1–5; nhận xét quá 500 ký tự | 400 `VALIDATION_ERROR` + tên ô | Câu lỗi hiện dưới đúng ô đó (`e.fieldError()`) |
| Không phải người thân của người già này | 403 `FORBIDDEN` | Báo lỗi, ở lại F33 |
| Không có sự cố này | 404 `NOT_FOUND` | Báo lỗi, ở lại F33 |
| Sự cố chưa đóng, hoặc đóng nhưng không phải cứu hộ | 409 `REVIEW_NOT_ALLOWED` | Báo lỗi, ở lại F33. Bình thường không gặp vì F19 không hiện nút |
| Sự cố đã được đánh giá (gửi hai lần, hai máy cùng gửi) | 409 `REVIEW_EXISTS` | Báo lỗi, tự về F19 → thấy đánh giá đã có |
| Mất mạng | (app tự báo) `NETWORK` | Báo lỗi, ở lại F33, chữ đã gõ còn nguyên |
| Gửi thông báo hỏng | Vẫn 201 | Đánh giá đã lưu; `notify()` chỉ ghi log lỗi |

**Vì sao không hỏi "đã có đánh giá chưa" trước khi lưu?** Hai yêu cầu tới cùng lúc có thể cùng thấy "chưa có" rồi cùng lưu.
Index unique để MongoDB tự chặn: lần ghi thứ hai lỗi 11000, `create()` bắt lỗi đó và đổi thành `REVIEW_EXISTS`.

## 6. Nhân viên hiện trường: mở R05 (#123)

Có ba cách mở, đều tới `MyReviewsScreen()`:

| Bấm ở đâu | Code chạy |
|-----------|-----------|
| R03 → nút "Đánh giá" trên thanh tiêu đề | `r03_history_screen.dart` → `Navigator.push` |
| Chạm thông báo trên máy | `push.dart` → `openFromPush()`, nhánh `REVIEW_RECEIVED` |
| Chạm dòng thông báo ở F20 | `f20_notifications_screen.dart` → `open()`: **ghi** `notifications.readAt` (#41) → `openFromPush()` |

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | `r05_my_reviews_screen.dart` → `load()` | Chạy khi mở màn, kéo xuống, bấm "Thử lại", hoặc có push mới (`RefreshOnPush`) |
| 2 | `callApi('GET', '/responder/reviews?size=50')` | Xin 50 đánh giá mới nhất |
| 3 | `responder.routes.js` → `reviews.controller.js` → `listMine()` | Kiểm đăng nhập rồi gọi service |
| 4 | `reviews.service.js` → `listMine()` | Phải là `RESPONDER`. Chỉ lấy đánh giá có `responderId` = mình |
| 5 | Collection `reviews` | Chỉ đọc. `averageByResponder()` tính trung bình trên **mọi** đánh giá, `roundAverage()` làm tròn 1 số lẻ |
| 6 | R05 → `reviewList()`, `reviewCard()` | Điểm trung bình, số lượt, từng nhận xét. Không có tên người thân vì máy chủ không gửi (`toReviews()`) |

**Đường lỗi:** tải lỗi lần đầu → `ErrorView` + "Thử lại". Chưa ai đánh giá → `average = null`, hiện "Chưa có đánh giá nào".

## 7. Admin: trang C19 (#124)

| Bước | Ở đâu | Làm gì |
|------|-------|--------|
| 1 | Menu "Đánh giá" → `App.jsx` | Mở `/admin/reviews` → `C19ReviewsPage` |
| 2 | `useEffect` thứ nhất → `callApi('GET', '/admin/users?role=RESPONDER&size=100')` | API #59 có sẵn: tên nhân viên cho ô lọc |
| 3 | `useEffect` thứ hai → `callApi('GET', '/admin/reviews?…')` | Gửi `page`, `size` và bộ lọc đang chọn |
| 4 | `admin.routes.js` → `admin.controller.js` → `listReviews` | Hàm `handle()` có sẵn kiểm đăng nhập rồi gọi service |
| 5 | `reviews.service.js` → `adminList()` | Phải là `ADMIN`. Kiểm bộ lọc, tạo `summaryFilter` và `listFilter` |
| 6 | Collection `reviews` | Chỉ đọc |
| 7 | C19 | Bảng trên = `summary`, bảng dưới = `items` |

| Thao tác | Code chạy | Kết quả |
|----------|-----------|---------|
| Chọn nhân viên / số sao / khoảng ngày | `change()` → đổi `filters`, về trang 1 | `useEffect` thấy `filters` đổi → gọi lại #124 |
| Bấm số trang | `setPage` | `useEffect` thấy `page` đổi → gọi lại #124 |

**Vì sao bảng điểm trung bình không đổi khi lọc số sao?** Lọc "1 sao" mà tính cả bảng trên thì trung bình của ai cũng là 1.
Nên `summaryFilter` chỉ có nhân viên và ngày, còn `listFilter` có thêm số sao.

**Đường lỗi:** bộ lọc sai → 400 `VALIDATION_ERROR`; không phải Admin → 403 `FORBIDDEN`. C19 hiện thông báo, hai bảng trống.

## 8. Chạy thử

```bash
npm --prefix backend run dev     # cổng 3000, MONGO_URI trỏ eldercare_p5
npm --prefix cms run dev         # http://localhost:5173
cd apps/mobile && flutter run    # mở emulator Android trước
```

Tài khoản mẫu, mật khẩu `Demo12345`: `0900000001` Admin · `0900000002` nhân viên theo dõi · `0900000003` nhân viên hiện trường ·
`0900000004` người thân.

1. Máy người già bấm SOS → nhân viên theo dõi nhận xử lý, điều người → nhân viên hiện trường hoàn tất kèm ảnh.
2. Người thân mở F19 → "Đánh giá" → chọn sao → "Gửi đánh giá" → F19 hiện số sao.
3. Nhân viên hiện trường mở thông báo → R05 có đánh giá và điểm trung bình.
4. Admin mở menu "Đánh giá" → C19 có dòng mới.

Chỉ chạy test của phần này:

```bash
cd backend && npx jest reviews
cd apps/mobile && flutter test test/reviews_screens_test.dart
```
