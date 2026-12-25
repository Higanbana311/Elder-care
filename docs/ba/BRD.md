# BRD — ElderCare: Theo dõi sức khỏe, cảnh báo & xử lý sự cố cho người cao tuổi

| Phiên bản | v2.4.1 | Ngày | 2026-12-25 | Người viết | BA | Trạng thái | DONE — đồng bộ theo code, chờ duyệt |
|-----------|------|------|------------|------------|----|-----------|------------------------|

> **v2.4.1 (2026-12-25 — D-67):** bỏ mã hóa từng trường ở lịch thuốc, CCCD, tiền sử bệnh, kết quả khám; chỉ còn địa chỉ RTSP camera.

> **v2.4 (2026-12-17 — rà code, sửa phạm vi theo những gì nhóm đã làm):** bỏ **TOTP** Admin (D-61); NCT tự hủy sự cố bằng nút
> **"Tôi ổn"** (D-62); hồ sơ NCT / hồ sơ y tế theo **Giấy khám sức khỏe Mẫu số 03** (D-63); **camera Wi-Fi Imou** qua cloud + **Admin
> duyệt camera** (D-64); vòng tay 5 trạng thái, **kiểm tra vòng "Chờ kiểm tra"** bởi NV theo dõi / NV hiện trường (D-65); ảnh bằng
> chứng khi hoàn tất cứu hộ (D-66). D-61..D-66 **ghi nhận từ code** — chủ dự án cần xác nhận ở GATE-4.

> BRD trả lời **VÌ SAO & CÁI GÌ** ở mức nghiệp vụ. Luồng chi tiết, validate, công nghệ → SRS / HLD.
>
> **Lịch sử:** v0.2–v0.4 (GATE-1, CR-01); v1.0 (CR-02) gói Free/Premium, 3 vai trò CMS — lưu ở `docs/_archive/cr02/`.
>
> **v2.3 (2026-12-07 — CR-05 vòng tay thêm chức năng):** vòng tay (Advanced) đo thêm **SpO2** (chỉ hiển thị, nhãn "tham khảo",
> không cảnh báo), có **nút SOS trên vòng** (giữ 3 giây, đi đúng luồng SOS) và **phát hiện ngã** bằng MPU6050 → sự cố ngay
> (BR-29). Bỏ "đo SpO2" khỏi ngoài phạm vi. D-56..D-58.
>
> **v2.1 (2026-12-06 — swimlane "Incident Handling" mới, BP 1.2.2):** người thân nhận thông báo sự cố và chọn **"Tôi tự xử lý được"**
> (đóng sự cố `FAMILY_HANDLED`, hủy nhiệm vụ nếu có) hoặc **"Cần trung tâm hỗ trợ"**; nhiệm vụ cứu hộ rút còn 3 bước
> `ASSIGNED → HANDLING → COMPLETED`; gọi xe ngoài chỉ gửi thông báo hoàn tất (`INCIDENT_CLOSED`) — D-53..D-55.
>
> **v2.0 (CR-03, 2026-12-06 — đồng bộ với bản RDS Google Docs của nhóm):** phạm vi **đúng bằng 6 sơ đồ use case theo
> actor + Context Diagram + 2 Business Process + ERD** trong RDS. **12 actor**: thêm **Nhân viên hiện trường (Response
> Staff)** có tài khoản, dùng app Android; thêm **Khách (Guest)**, **Cloudinary**, **Camera IP**, **FCM** thành actor;
> bỏ **Chuyên viên y tế** và **Bộ hẹn giờ**. Hai gói **Basic / Advanced đều trả phí** (bỏ gói miễn phí). Bỏ: cảnh báo
> "Tôi ổn", phát hiện ngã bằng điện thoại, mời thêm người thân, danh sách liên hệ SOS, báo cáo sức khỏe tuần, chăm sóc tại
> nhà, ca trực & leo thang, danh mục, cấu hình, nhật ký truy cập. Thêm: **hồ sơ y tế** NCT, **TOTP** cho Admin, lưu ảnh/
> clip trên **Cloudinary**. Đánh số BR lại từ đầu. Quyết định D-39..D-52 ở mục 9.

---

## 1. Bối cảnh & Vấn đề

Người cao tuổi (NCT) sống một mình hoặc ở nhà một mình ban ngày có nguy cơ **ngã, đột quỵ, rối loạn nhịp tim** mà không
tự gọi được ai. Người thân thường đi làm, ở xa và **không biết xử lý**; họ cần một **trung tâm theo dõi** nhận trách nhiệm
thay: có người nhìn camera, xem nhịp tim, và **điều người tới tận nhà** khi có sự cố.

**ElderCare** gồm **1 ứng dụng Android** (3 chế độ) và **1 Web CMS** cho trung tâm:

| Kênh | Người dùng | Việc chính |
|------|-----------|-----------|
| **App — Chế độ NCT** (không đăng nhập) | NCT | Quét QR để gắn máy; nút **SOS** gửi kèm vị trí GPS; chuyển dữ liệu vòng tay lên hệ thống |
| **App — Chế độ người thân** (đăng nhập) | Con cháu / người chăm sóc | Hồ sơ NCT, hồ sơ y tế, gắn máy NCT, camera, vòng tay, mua gói, xem camera & nhịp tim, lịch sử sự cố, thông báo |
| **App — Chế độ nhân viên hiện trường** (đăng nhập) | Đội cứu hộ của trung tâm | Báo rảnh/bận, nhận nhiệm vụ cứu hộ kèm vị trí, cập nhật trạng thái |
| **Web CMS — Nhân viên theo dõi** | Nhân viên trực trung tâm | Theo dõi NCT được giao (camera, nhịp tim), nhận cảnh báo, xử lý sự cố, điều nhân viên hiện trường |
| **Web CMS — Admin** | Đội vận hành | Tài khoản, gói dịch vụ, thiết bị, phân công NCT cho nhân viên theo dõi, báo cáo thống kê |

**Hai gói dịch vụ (theo từng NCT, đều trả phí):**

| | **Basic** | **Advanced** |
|---|---|---|
| Phát hiện | **Camera IP** (AI phát hiện ngã) + **SOS** | Thêm **vòng tay ElderCare**: nhịp tim, SpO2 (tham khảo), trạng thái đeo, pin, **phát hiện ngã**, **nút SOS trên vòng** |
| Ai xử lý sự cố | **Trung tâm**: nhân viên theo dõi được giao xử lý, điều nhân viên hiện trường | Như Basic |
| Sức khỏe | Hồ sơ y tế | Hồ sơ y tế + **nhịp tim realtime & lịch sử**, cảnh báo nhịp tim bất thường, SpO2 tham khảo |

NCT **chưa có gói còn hạn** thì **không được theo dõi** (camera không được phân tích, SOS chỉ báo người thân).

> ⚠️ ElderCare **không chẩn đoán đột quỵ/bệnh** và **không thay thế cấp cứu 115**. "Sự cố" là các dấu hiệu bất thường
> phát hiện được: ngã (camera hoặc vòng tay), nhịp tim ngoài ngưỡng (vòng tay), SOS, hoặc nhân viên tự nhận thấy.

## 2. Mục tiêu kinh doanh (đo được)

Quy mô **demo đồ án** (D-07): đo trong buổi chạy thử với kịch bản dựng cảnh và dữ liệu mô phỏng.

| ID | Mục tiêu | Chỉ số (target) | Cách đo |
|----|----------|-----------------|---------|
| BG-01 | Trung tâm biết sự cố nhanh | Từ lúc phát hiện (ngã camera / ngã vòng tay / nhịp tim / SOS) tới khi cảnh báo hiện trên CMS của nhân viên được giao **≤ 15 giây** (P95) | Kịch bản dựng cảnh |
| BG-02 | Phát hiện ngã đáng tin cậy | Camera: recall **≥ 90%**, báo nhầm **≤ 1 lần/camera/ngày** | Bộ dữ liệu công khai + dựng cảnh |
| BG-03 | Có người tới hỗ trợ | **100%** sự cố cần hỗ trợ được điều nhân viên hiện trường hoặc ghi nhận gọi xe bên ngoài; nhân viên hiện trường nhận nhiệm vụ trên app **≤ 10 giây** sau khi được giao | Kịch bản demo |
| BG-04 | Người thân được báo đúng lúc | Người thân nhận thông báo khi sự cố được điều người, gọi xe ngoài và khi đóng — **100%** | Kịch bản demo |
| BG-05 | Theo dõi nhịp tim realtime (Advanced) | Nhịp tim hiển thị trên app người thân và CMS trễ **≤ 15 giây**; ngoài ngưỡng liên tục 2 phút → cảnh báo **100%** | Vòng tay thật + giả lập |
| BG-06 | Mua gói dễ, an toàn | Mua gói **≤ 5 thao tác**; kích hoạt **≤ 10 giây** sau khi cổng báo thành công; **0** lần kích hoạt khi IPN sai chữ ký / sai số tiền | Sandbox VNPay, MoMo |
| BG-07 | NCT dùng được không cần học | Chế độ NCT chỉ có **quét QR một lần** và **giữ nút SOS** (trên màn hình hoặc trên vòng tay) | Thử với người dùng demo |

## 3. Phạm vi

Giai đoạn 1 làm **đủ toàn bộ BR** (D-08).

### Trong phạm vi

| Nhóm | Nội dung |
|------|----------|
| Tài khoản | Khách đăng ký tài khoản người thân (SĐT + mật khẩu, **không OTP**); đăng nhập app / CMS bằng SĐT + mật khẩu (Admin cũng vậy — bỏ TOTP, D-61); hồ sơ cá nhân |
| Hồ sơ NCT | Người thân tạo/sửa/xóa hồ sơ NCT (theo **Giấy khám sức khỏe Mẫu số 03**: CCCD, tiền sử bệnh, thuốc đang dùng), **hồ sơ y tế** = các lần khám sức khỏe (D-63); gắn điện thoại NCT bằng **QR hiện trên app người thân** |
| Thiết bị | Camera IP (RTSP) hoặc **camera Wi-Fi Imou** (quét tem, qua cloud — D-64) tại nhà NCT, **Admin duyệt** trước khi giám sát; **vòng tay ElderCare** tự chế (Advanced) ghép bằng mã vòng, gửi BLE qua điện thoại NCT |
| Gói & thanh toán | Gói **Basic / Advanced** do Admin định nghĩa (thời hạn, giá); mua trong app qua **VNPay / MoMo** (sandbox), đồng ý điều khoản & cho phép trung tâm xem camera |
| Phát hiện sự cố | AI phát hiện ngã qua camera; vòng tay phát hiện ngã; nhịp tim bất thường; SOS kèm GPS (nút trên app hoặc trên vòng); nhân viên tự tạo sự cố |
| Trung tâm theo dõi | Danh sách NCT được giao (realtime), xem camera trực tiếp, nhịp tim, hồ sơ y tế; nhận & xử lý cảnh báo: **đóng (không cần xử lý)**, **điều nhân viên hiện trường**, **ghi nhận gọi xe bên ngoài** |
| Nhân viên hiện trường | Báo rảnh/bận; nhận nhiệm vụ (push); bắt đầu xử lý → hoàn tất (kèm ảnh bằng chứng — D-66); lịch sử; kiểm tra vòng tay "Chờ kiểm tra" (D-65) |
| NCT tự hủy | Sau khi SOS / sự cố được tạo, NCT bấm **"Tôi ổn"** trên điện thoại → sự cố đóng, nhiệm vụ đang chạy bị hủy (D-62) |
| Người thân & sự cố | Nhận thông báo khi có sự cố; trả lời **"Tôi tự xử lý được"** (hủy điều người) hoặc **"Cần trung tâm hỗ trợ"**; nhận thông báo hoàn tất |
| Thông báo | Push qua **FCM** tới người thân, nhân viên hiện trường, máy NCT; danh sách thông báo trong app |
| Web CMS Admin | Tài khoản người thân & nhân viên, gói dịch vụ (lịch sử sửa), thiết bị (kho vòng tay, nhập Excel, giám sát đeo vòng, báo nhân viên trực; duyệt camera), **phân công NCT cho nhân viên theo dõi**, báo cáo thống kê |

### Ngoài phạm vi

- **Chẩn đoán bệnh** bằng AI; đo huyết áp, điện tim; cảnh báo theo SpO2 (SpO2 chỉ hiển thị tham khảo — D-56).
- **OTP** (SMS, Firebase Phone Auth) — D-46; tự động gọi 115; server tự gọi điện; SMS.
- Đếm ngược "Tôi ổn" **trước khi** tạo sự cố; phát hiện ngã bằng điện thoại; chuông báo động lặp cho người thân (D-41). (Nút "Tôi ổn" **sau khi** đã gửi — D-62 — là trong phạm vi.)
- Nhiều người thân cùng quản lý 1 NCT; danh sách liên hệ SOS (D-48).
- Chuyên viên y tế, báo cáo sức khỏe tuần, chăm sóc tại nhà, ca trực & leo thang tự động (D-41).
- Danh mục, cấu hình tham số trên CMS (tham số là hằng số trong code — D-50), nhật ký truy cập dữ liệu.
- Gói miễn phí; hoàn tiền; đổi gói giữa kỳ; thanh toán thật (chỉ sandbox); hóa đơn điện tử.
- Ứng dụng iOS; web cho người dùng cuối; camera phòng tắm / nhà vệ sinh; lưu video liên tục.

## 4. Stakeholders

| Vai trò | Người/Bộ phận | Quan tâm chính |
|---------|---------------|----------------|
| Chủ dự án (duyệt) | Chủ dự án / GV hướng dẫn | Duyệt phạm vi, phê duyệt các cổng |
| NCT | Người được chăm sóc | App gần như không thao tác; được giúp nhanh |
| Người thân | Con cháu / người chăm sóc | Đăng ký dịch vụ thay NCT; yên tâm có trung tâm xử lý; được báo khi có sự cố |
| Nhân viên theo dõi | Nhân viên trực trung tâm | Thấy cảnh báo ngay, đủ thông tin để quyết định, ít thao tác |
| Nhân viên hiện trường | Đội cứu hộ có xe | Nhận lệnh rõ ràng: ai, ở đâu, tình trạng |
| Admin | Đội vận hành | Tài khoản, gói, thiết bị, phân công, doanh thu |
| Cổng thanh toán | VNPay, MoMo | Tích hợp đúng chuẩn, xác minh chữ ký |

## 5. Yêu cầu mức nghiệp vụ

### 5.1 Tài khoản

| ID | Yêu cầu nghiệp vụ | Ưu tiên | Mục tiêu |
|----|-------------------|---------|----------|
| BR-01 | Khách **tự đăng ký tài khoản người thân** bằng SĐT + mật khẩu, **không OTP** (D-46) | Cao | Tất cả |
| BR-02 | Đăng nhập: người thân và nhân viên hiện trường trên **app**; Admin và nhân viên theo dõi trên **CMS**. ~~Admin nhập thêm mã TOTP (D-47)~~ — bỏ, Admin đăng nhập bằng mật khẩu (D-61). Quên mật khẩu → Admin đặt lại | Cao | Tất cả |
| BR-03 | Mỗi tài khoản có **hồ sơ cá nhân** (họ tên, ngày sinh) | TB | — |

### 5.2 Hồ sơ NCT & thiết bị (người thân)

| ID | Yêu cầu nghiệp vụ | Ưu tiên | Mục tiêu |
|----|-------------------|---------|----------|
| BR-04 | Người thân **tạo / sửa / xóa hồ sơ NCT** (họ tên, ngày sinh, CCCD, nhóm máu, địa chỉ, SĐT, tiền sử bệnh theo Mẫu số 03 — D-63). Mỗi NCT do **1 người thân** quản lý; 1 người thân quản lý nhiều NCT (D-48) | Cao | BG-03 |
| BR-05 | Người thân quản lý **hồ sơ y tế** của NCT = các **lần khám sức khỏe** theo Mẫu số 03 (thể lực, lâm sàng, cận lâm sàng, kết luận, phân loại sức khỏe, ảnh giấy khám); nhân viên theo dõi xem khi xử lý sự cố (D-49, D-63) | Cao | BG-03 |
| BR-06 | **Gắn điện thoại NCT bằng QR**: app người thân tạo mã QR có hạn; điện thoại NCT (Chế độ NCT) quét để gắn. NCT **không có tài khoản** (D-43) | Cao | BG-07 |
| BR-07 | Người thân **quản lý camera** tại nhà NCT, ghi vị trí phòng: camera IP (RTSP) hoặc **camera Wi-Fi Imou** chỉ cần quét tem dưới đáy camera; camera mới phải được **Admin duyệt** mới giám sát / xem được (D-64) | Cao | BG-01, BG-02 |
| BR-08 | Người thân **ghép vòng tay** (gói Advanced) bằng mã in trên vòng; điện thoại NCT tự kết nối vòng qua Bluetooth | Cao | BG-05 |

### 5.3 Gói & thanh toán

| ID | Yêu cầu nghiệp vụ | Ưu tiên | Mục tiêu |
|----|-------------------|---------|----------|
| BR-09 | Người thân xem **danh sách gói** (tên, loại Basic/Advanced, thời hạn, giá) và **đăng ký gói** cho một NCT: **đồng ý điều khoản** và **cho phép trung tâm xem camera**, rồi **thanh toán qua VNPay hoặc MoMo** (D-42) | Cao | BG-06 |
| BR-10 | Gói **chỉ kích hoạt khi cổng xác nhận đã nhận tiền** (IPN đúng chữ ký, đúng số tiền). Mua tiếp khi còn hạn = **cộng dồn** (cùng loại gói); hết hạn → NCT ngừng được theo dõi | Cao | BG-06 |

### 5.4 Phát hiện sự cố

| ID | Yêu cầu nghiệp vụ | Ưu tiên | Mục tiêu |
|----|-------------------|---------|----------|
| BR-11 | **Dịch vụ AI** phân tích camera của NCT có gói còn hạn **24/7**, phát hiện ngã, gửi **ảnh + clip** (lưu Cloudinary) → tạo **cảnh báo sự cố** | Cao | BG-01, BG-02 |
| BR-12 | Vòng tay gửi **nhịp tim**, **SpO2** (chỉ hiển thị, tham khảo — D-56), trạng thái đeo, pin qua điện thoại NCT; **nhịp tim ngoài ngưỡng liên tục 2 phút** → cảnh báo sự cố (Advanced) | Cao | BG-05 |
| BR-13 | NCT **giữ nút SOS 3 giây** — trên màn hình điện thoại hoặc **nút trên vòng tay** (D-57) → cảnh báo sự cố kèm **vị trí GPS** (D-52). Không có gói còn hạn → chỉ thông báo người thân | Cao | BG-01 |
| BR-29 | **Vòng tay phát hiện ngã** (gia tốc kế; chỉ khi đang đeo hoặc vừa đeo trong 10 giây trước — D-60) → cảnh báo sự cố kèm vị trí GPS ngay, không đếm ngược trước khi gửi (D-58, Advanced); NCT có thể bấm "Tôi ổn" sau đó (D-62) | Cao | BG-01 |
| BR-30 | NCT đang có sự cố mở bấm **"Tôi ổn"** trên điện thoại → sự cố đóng (kết quả *NCT tự báo ổn*), nhiệm vụ đang chạy bị hủy, người thân được báo (D-62) | TB | BG-01, BG-03 |
| BR-14 | Camera hoặc vòng tay **mất kết nối / pin yếu** → hiện trên danh sách theo dõi và báo người thân | TB | BG-01 |

### 5.5 Trung tâm theo dõi (nhân viên theo dõi)

| ID | Yêu cầu nghiệp vụ | Ưu tiên | Mục tiêu |
|----|-------------------|---------|----------|
| BR-15 | Nhân viên xem **danh sách NCT được giao** (realtime: trạng thái camera, vòng tay, nhịp tim mới nhất, sự cố đang mở); xem **camera trực tiếp**, **nhịp tim**, **hồ sơ y tế** của NCT được giao (D-44) | Cao | BG-01, BG-05 |
| BR-16 | Cảnh báo sự cố gửi **tới nhân viên theo dõi được giao** NCT đó (âm báo, realtime). NCT chưa được phân công → mọi nhân viên theo dõi đều thấy (D-51) | Cao | BG-01 |
| BR-17 | Nhân viên **xử lý cảnh báo**: xem chi tiết (ảnh/clip, vị trí, hồ sơ y tế), rồi **đóng (không cần xử lý)**, hoặc **điều 1 nhân viên hiện trường đang rảnh**, hoặc **ghi nhận đã gọi xe bên ngoài** (115 / xe khác) khi không ai rảnh. Nhân viên cũng **tự tạo sự cố** khi thấy dấu hiệu bất thường | Cao | BG-03 |
| BR-18 | Xem **lịch sử sự cố** | TB | BG-03 |

### 5.6 Nhân viên hiện trường

| ID | Yêu cầu nghiệp vụ | Ưu tiên | Mục tiêu |
|----|-------------------|---------|----------|
| BR-19 | Nhân viên hiện trường **báo rảnh / bận** trên app; chỉ người **rảnh** mới được điều | Cao | BG-03 |
| BR-20 | Nhận **nhiệm vụ cứu hộ** (push) kèm thông tin NCT, địa chỉ, vị trí; cập nhật **Bắt đầu xử lý → Hoàn tất** (theo swimlane: Receive → Handle → Complete assignment — D-54), hoàn tất phải **chụp ảnh bằng chứng** (D-66); xem lịch sử cứu hộ (D-45) | Cao | BG-03 |

### 5.7 Thông báo

| ID | Yêu cầu nghiệp vụ | Ưu tiên | Mục tiêu |
|----|-------------------|---------|----------|
| BR-21 | Người thân nhận thông báo (FCM) khi: **có sự cố mới**, sự cố được điều người, sự cố hoàn tất (kể cả gọi xe ngoài); gói kích hoạt; thiết bị mất kết nối, pin yếu. Điện thoại NCT hiện "Người hỗ trợ đang đến" khi được điều người. Xem danh sách thông báo trong app | Cao | BG-04 |
| BR-28 | Khi nhận thông báo sự cố, người thân chọn **"Tôi tự xử lý được"** → sự cố đóng (kết quả *người thân tự xử lý*), nhiệm vụ đang chạy (nếu có) bị hủy; hoặc **"Cần trung tâm hỗ trợ"** → nhân viên theo dõi thấy ngay để điều người. Nhân viên **không phải chờ** người thân trả lời mới được điều người (D-53) | Cao | BG-03, BG-04 |

### 5.8 Web CMS — Admin

| ID | Yêu cầu nghiệp vụ | Ưu tiên | Mục tiêu |
|----|-------------------|---------|----------|
| BR-22 | **Quản lý tài khoản người thân**: tìm, xem, **khóa / mở khóa**, đặt lại mật khẩu | Cao | Tất cả |
| BR-23 | **Quản lý tài khoản nhân viên** (nhân viên theo dõi, nhân viên hiện trường): tạo, sửa, khóa, đặt lại mật khẩu | Cao | BG-03 |
| BR-24 | **Quản lý gói dịch vụ** (tên, loại Basic/Advanced, thời hạn, giá, đang bán / ngừng bán); xem lịch sử sửa và NCT đang dùng gói | Cao | BG-06 |
| BR-25 | **Quản lý thiết bị**: kho vòng tay 5 trạng thái (trong kho, đang dùng, chờ kiểm tra, hỏng, mất — nhập tay / từ Excel, nhật ký), giám sát NCT tháo vòng quá lâu, **báo nhân viên trực** kiểm tra vòng không có tín hiệu → NV theo dõi / NV hiện trường kiểm tra và cập nhật (D-65); xem & **duyệt camera** (D-64) | Cao | BG-05 |
| BR-26 | **Phân công** mỗi NCT có gói cho **1 nhân viên theo dõi**; danh sách NCT chưa phân công; đổi người phụ trách (sự cố đang mở chuyển theo) | Cao | BG-01 |
| BR-27 | **Báo cáo thống kê**: người dùng, gói đang hiệu lực, doanh thu, sự cố theo nguồn / kết quả, thời gian xử lý, nhiệm vụ cứu hộ | TB | BG-01..06 |

### 5.9 Luồng nghiệp vụ chính — Xử lý sự cố (theo Business Process 1.2.2 của RDS)

```mermaid
flowchart TD
    A1["AI: camera phát hiện ngã"] --> C
    A5["Vòng tay phát hiện ngã (kèm GPS)"] --> C
    A2["Vòng tay: nhịp tim bất thường 2 phút"] --> C
    A3["NCT giữ SOS 3s — app hoặc vòng (kèm GPS)"] --> C
    A4["Nhân viên thấy dấu hiệu bất thường<br/>→ tạo sự cố"] --> C
    C["Tạo sự cố → cảnh báo nhân viên theo dõi được giao (realtime, âm báo)<br/>+ thông báo người thân"] --> H{"Người thân: tự xử lý được?"}
    H -->|"Có"| Y["Người thân bấm 'Tôi tự xử lý được'<br/>→ đóng sự cố, hủy nhiệm vụ nếu có"]
    H -->|"Không / chưa trả lời"| D{"Nhân viên: kiểu điều phối"}
    D -->|"Không cần xử lý (báo nhầm)"| X["Đóng — không cần xử lý"]
    D -->|"Nhân viên hiện trường"| E{"Có nhân viên hiện trường rảnh?"}
    D -->|"Xe bên ngoài"| G
    E -->|"Có"| F["Giao 1 nhân viên → nhận nhiệm vụ trên app<br/>Bắt đầu xử lý → Hoàn tất"]
    E -->|"Không"| G["Gọi xe bên ngoài (115 / xe khác)<br/>ghi nhận thông tin xe"]
    F --> N["Đóng sự cố → thông báo hoàn tất tới người thân"]
    G --> N
    X --> N
```

### 5.10 Luồng nghiệp vụ — Tạo hồ sơ NCT & đăng ký gói (theo Business Process 1.2.1 của RDS)

```mermaid
flowchart LR
    M1["Người thân đăng nhập → Thêm NCT"] --> M2["Nhập thông tin → hợp lệ → lưu"] --> M3["Bấm Gắn máy → app hiện QR (có hạn)"]
    M3 --> M4["Điện thoại NCT quét QR"] --> M5{"QR còn hạn?"}
    M5 -->|"Hết hạn"| M3
    M5 -->|"Còn"| M6["Gắn máy NCT → kết quả trong danh sách NCT"]
    M6 --> P1["Chọn gói Basic/Advanced → đồng ý điều khoản & camera"] --> P2["VNPay / MoMo"] --> P3{"IPN hợp lệ?"}
    P3 -->|"Có"| P4["Kích hoạt gói → Admin phân công nhân viên theo dõi"]
    P3 -->|"Không"| P5["Không kích hoạt · báo thất bại"]
```

## 6. Ràng buộc & Giả định

**Ràng buộc**

- **Dữ liệu cá nhân nhạy cảm:** hồ sơ y tế, nhịp tim, hình ảnh trong nhà (Luật Bảo vệ dữ liệu cá nhân 2025, NĐ 13/2023)
  → người thân **đồng ý điều khoản** khi đăng ký tài khoản và **đồng ý cho trung tâm xem camera** khi mua gói; mã hóa
  địa chỉ camera; phân quyền theo phân công (D-67).
- **Thanh toán:** theo tài liệu chính thức VNPay / MoMo; xác minh chữ ký; không lưu thông tin thẻ/ví; bản demo **sandbox**.
- **Lập trình an toàn:** Web/backend theo `ST.TIM.ITC.16`.
- **Nền tảng:** chỉ **Android** (D-04). **Camera:** IP hỗ trợ **RTSP** (D-01). **Vòng tay:** BLE qua điện thoại NCT.
- **Không phát sinh chi phí viễn thông:** không SMS, không OTP, server không gọi thoại (D-05, D-46).
- **Đơn giản để nhóm tự giải thích:** chọn cấu trúc và thư viện quen thuộc nhất; phần push FCM chỉ là **một hàm gửi** (D-50).

**Giả định**

- A-01: Chưa có baseline thực tế; target dựa trên kịch bản demo.
- A-02: Nhà NCT có Wi-Fi, nguồn điện cho camera; máy AI chạy ở PC của dự án.
- A-03: Người thân và nhân viên hiện trường dùng **Android**; NCT có điện thoại Android, mang theo người và ở trong tầm
  Bluetooth (~10 m) của vòng tay.
- A-04: Vòng tay là **sản phẩm tự chế** (nRF52840 SuperMini + MAX30102 + MPU6050), không phải thiết bị y tế.
- A-05: Trung tâm có nhân viên trực trong giờ demo; nhân viên hiện trường là thành viên nhóm cầm điện thoại.
- A-06: Thanh toán dùng tài khoản **sandbox**; giá gói do nhóm đặt. Không dùng hình ảnh NCT thật để huấn luyện mô hình.

## 7. Tiêu chí thành công / Nghiệm thu

- SC-01: Ngã dựng cảnh trước camera của NCT có gói → cảnh báo kèm ảnh/clip hiện ở CMS của nhân viên được giao ≤ 15 s ở ≥ 95% lần thử (BG-01).
- SC-02: Recall ngã camera ≥ 90%, báo nhầm ≤ 1 lần/camera/ngày (BG-02).
- SC-03: Nhân viên điều nhân viên hiện trường rảnh → app hiện trường nhận push ≤ 10 s; hai nhân viên theo dõi cùng điều 1 người → chỉ 1 thành công; hoàn tất → sự cố đóng, người thân nhận thông báo (BG-03, BG-04).
- SC-04: Không ai rảnh → nhân viên ghi nhận gọi xe ngoài → sự cố đóng, người thân được báo (BG-03).
- SC-05: Giả lập nhịp tim > 130 liên tục 2 phút → cảnh báo sự cố; nhịp tim hiển thị trễ ≤ 15 s (BG-05).
- SC-06: Giữ SOS 3 s (trên app hoặc trên vòng tay) → cảnh báo có vị trí GPS trên CMS ≤ 15 s (BG-01).
- SC-10: Thả rơi vòng tay đang đeo (dựng cảnh ngã) → cảnh báo nguồn "Ngã (vòng tay)" trên CMS ≤ 15 s (BG-01, BR-29).
- SC-07: Mua gói qua sandbox VNPay và MoMo đều kích hoạt ≤ 10 s sau IPN; IPN sai chữ ký / sai số tiền không kích hoạt; IPN lặp không cộng hạn hai lần (BG-06).
- SC-08: Sai mật khẩu 5 lần thì tài khoản bị khóa tạm 15 phút (mọi vai trò); QR gắn máy hết hạn thì không gắn được.
- SC-09: Đủ mọi BR được hiện thực và demo được (D-08); không lỗi bảo mật High/Critical ở B5.

## 8. Rủi ro

| Rủi ro | Ảnh hưởng | Giảm thiểu |
|--------|-----------|------------|
| R-01: Báo nhầm nhiều (camera) → nhân viên quá tải | Cao | Quy tắc tư thế + thời gian nằm; nhân viên đóng nhanh "không cần xử lý"; thống kê báo nhầm |
| R-02: Nhân viên theo dõi được giao vắng mặt → cảnh báo không ai xử lý | Rất cao | Admin đổi người phụ trách (sự cố đang mở chuyển theo); **không có leo thang tự động** — chấp nhận ở bản demo (D-51) |
| R-03: Không có nhân viên hiện trường rảnh | Cao | Nhánh gọi xe bên ngoài (115) có sẵn trên màn xử lý |
| R-04: Hãng điện thoại dừng app chạy nền → mất dữ liệu vòng tay | Cao | Foreground service + màn kiểm tra quyền; CMS hiện vòng tay mất kết nối |
| R-05: Lộ hình ảnh, hồ sơ y tế | Rất cao | Phân quyền theo phân công, mã hóa địa chỉ camera, URL ảnh có chữ ký hết hạn, kiểm thử bảo mật B5 |
| R-06: Gian lận thanh toán (IPN giả, lặp, lệch tiền) | Cao | Xác minh chữ ký, đối chiếu số tiền, xử lý idempotent, chỉ kích hoạt từ IPN |
| R-07: Không OTP → đăng ký mạo danh SĐT | TB | Chấp nhận ở bản demo; giới hạn tần suất đăng ký |
| R-08: Người dùng hiểu nhầm trung tâm thay cấp cứu | Cao | Tuyên bố miễn trừ; nhánh gọi 115 |

## 9. Quyết định đã chốt

**Còn hiệu lực từ trước:** D-01 camera IP RTSP · D-04 chỉ Android · D-05 không SMS · D-07 demo đồ án · D-08 làm đủ mọi BR ·
D-25 thanh toán VNPay/MoMo sandbox, chỉ kích hoạt khi IPN hợp lệ, cộng dồn · D-27 vòng tay BLE qua điện thoại NCT.
**Bị thay thế bởi CR-03:** D-16, D-21..D-24, D-26, D-28..D-38.

| # | Ngày | Câu hỏi | Quyết định |
|---|------|---------|-----------|
| D-39 | 2026-12-06 | Nguồn phạm vi (CR-03) | **Bản RDS Google Docs của nhóm**: 6 sơ đồ UC theo actor + Context Diagram + 2 Business Process + ERD mới nhất. Tính năng CR-02 không có trong RDS bị bỏ |
| D-40 | 2026-12-06 | Actor | 12 actor: NCT, Người thân, Nhân viên theo dõi, Nhân viên hiện trường, Admin, Khách, Dịch vụ AI, Vòng tay, Cổng thanh toán, Cloudinary, Camera IP, FCM |
| D-41 | 2026-12-06 | Tính năng bỏ | "Tôi ổn", ngã qua điện thoại, chuông lặp người thân, chuyên viên y tế, báo cáo tuần, chăm sóc tại nhà, ca trực, leo thang, danh mục, cấu hình, nhật ký truy cập |
| D-42 | 2026-12-06 | Gói | **Basic** (camera + SOS, trung tâm xử lý) và **Advanced** (+ vòng tay, nhịp tim) — **đều trả phí**, không gói miễn phí |
| D-43 | 2026-12-06 | Gắn máy NCT | **QR hiện trên app người thân**, điện thoại NCT quét (theo BP 1.2.1 RDS) — đảo chiều so với D-21 |
| D-44 | 2026-12-06 | Camera với nhân viên | Nhân viên theo dõi xem trực tiếp camera của **NCT được giao** bất cứ lúc nào; căn cứ là đồng ý camera khi mua gói |
| D-45 | 2026-12-06 | Nhân viên hiện trường | Có tài khoản (Admin tạo), dùng **cùng app Android** (chế độ thứ 3), nhận nhiệm vụ qua push |
| D-46 | 2026-12-06 | OTP | **Không OTP** khi đăng ký (bỏ Firebase Phone Auth); nhóm bỏ `VerifyOTP` khỏi sơ đồ UC Guest |
| D-47 | 2026-12-06 | TOTP | **Admin** đăng nhập CMS cần mã **TOTP** (ứng dụng xác thực) |
| D-48 | 2026-12-06 | Người thân – NCT | Quan hệ **1–N** theo ERD (`Manages`): mỗi NCT 1 người thân quản lý |
| D-49 | 2026-12-06 | Hồ sơ y tế | **Người thân nhập**, nhân viên theo dõi xem; nhiều bản ghi / NCT; tệp đính kèm lưu Cloudinary |
| D-50 | 2026-12-06 | Push | **Giữ FCM** (Android chỉ đánh thức app đã tắt qua FCM) nhưng code tối giản: **một hàm gửi**, message chỉ chứa mã & loại |
| D-51 | 2026-12-06 | Ai nhận cảnh báo | **Nhân viên theo dõi được giao**; NCT chưa phân công → mọi nhân viên theo dõi; Admin đổi người phụ trách khi cần; không leo thang tự động |
| D-52 | 2026-12-06 | SOS | **Chỉ gửi cảnh báo kèm GPS**, máy NCT không tự gọi điện; nhân viên gọi lại NCT |
| D-53 | 2026-12-06 | Người thân trong xử lý sự cố (swimlane 1.2.2 mới) | Người thân nhận thông báo sự cố, chọn "Tôi tự xử lý được" (đóng sự cố, hủy nhiệm vụ nếu có) hoặc "Cần trung tâm hỗ trợ". **Nhân viên không bị chặn chờ** câu trả lời (sự cố khẩn cấp, người thân có thể không xem điện thoại). Người thân hủy được **cả khi đã điều người** — nhân viên hiện trường nhận thông báo hủy ngay — **chủ dự án chốt** |
| D-54 | 2026-12-06 | Bước nhiệm vụ cứu hộ | Theo swimlane: **Nhận → Đang xử lý → Hoàn tất** (`ASSIGNED → HANDLING → COMPLETED`), bỏ "Đang đến / Đã đến" |
| D-55 | 2026-12-06 | Thông báo khi gọi xe ngoài | Chỉ gửi **thông báo hoàn tất** (bỏ loại riêng "đã gọi xe ngoài"); kết quả hiện trong chi tiết sự cố |
| D-56 | 2026-12-07 | SpO2 (CR-05) | Vòng tay đo SpO2 bằng MAX30102 sẵn có; **chỉ hiển thị** nhãn "tham khảo", **không** ngưỡng, **không** tạo sự cố (đo ở cổ tay kém chính xác). 2026-12-14: bỏ chữ "tham khảo" ở F14, F15, C05 — **chủ dự án quyết định** |
| D-57 | 2026-12-07 | Nút SOS trên vòng (CR-05) | Thêm 1 nút trên vòng; giữ 3 giây → máy NCT chạy đúng luồng SOS như nút trên màn hình |
| D-58 | 2026-12-07 | Ngã bằng vòng tay (CR-05) | Lắp lại **MPU6050** (chỉ gia tốc kế); phát hiện ngã → **tạo sự cố ngay** nguồn "Ngã (vòng tay)", không cho hủy (vòng không có rung/còi; "Tôi ổn" đã bỏ — D-41); báo nhầm → nhân viên đóng "Không cần xử lý" |
| D-59 | 2026-12-14 | Ngã không cần "đang đeo" | Vòng báo ngã **cả khi cảm biến nhịp tim không thấy da**: vòng lệch khỏi da lúc ngã vẫn báo được. Chấp nhận báo nhầm khi vòng không đeo bị rơi (tháo ra thả xuống giường, rơi khỏi bàn); nhân viên đóng "Không cần xử lý" như D-58 — **chủ dự án quyết định**. **Thay bằng D-60** |
| D-60 | 2026-12-17 | Ngã cần "đang đeo" (thay D-59) | Vòng chỉ báo ngã khi cảm biến nhịp tim **đang thấy da hoặc vừa thấy da trong 10 giây trước** cú ngã: vòng lệch khỏi da lúc ngã vẫn báo, vòng không đeo bị rơi (tháo ra thả xuống giường, rơi khỏi bàn) không báo nữa. Đổi lại: vòng đeo quá lỏng (cảm biến không áp da) thì ngã không được báo — **chủ dự án quyết định** |
| D-61 | 2026-12-09 | Bỏ TOTP Admin (thay D-47) | Admin đăng nhập CMS bằng SĐT + mật khẩu như nhân viên khác; vẫn khóa tạm sau 5 lần sai. *Ghi nhận từ code (commit `f69722c`) — chờ chủ dự án xác nhận* |
| D-62 | 2026-12-17 | NCT tự hủy sự cố | Khi đang có sự cố mở, nút SOS ở điện thoại NCT đổi thành **"Tôi ổn"**; bấm → sự cố đóng `ELDER_OK`, nhiệm vụ đang chạy hủy. Khác D-41 (đếm ngược trước khi gửi vẫn bỏ). *Ghi nhận từ code (`de2c7d7`)* |
| D-63 | 2026-12-14 | Hồ sơ theo Mẫu số 03 | Hồ sơ NCT theo phần hành chính + tiền sử bệnh của Giấy khám sức khỏe Mẫu số 03 (21 bệnh, tiền sử gia đình, đang điều trị); hồ sơ y tế = các lần khám (mục I–IV + phân loại I–V). *Ghi nhận từ code* |
| D-64 | 2026-12-14 / 2026-12-15 | Camera Imou + duyệt camera | Theo góp ý GV "người nhà chỉ cần quét QR và cho phép": thêm camera Wi-Fi **Imou** qua cloud của hãng (quét tem, không cần RTSP); camera người thân thêm phải được **Admin duyệt** |
| D-65 | 2026-12-14 | Kiểm tra vòng tay | Vòng đang dùng quá 24 giờ không tín hiệu → "Chờ kiểm tra"; Admin báo NV theo dõi phụ trách → tiếp nhận → điều NV hiện trường (không đổi Rảnh / Bận) → cập nhật đã khắc phục / hỏng / mất; không dùng bảng sự cố |
| D-66 | 2026-12-13 | Ảnh bằng chứng cứu hộ | NV hiện trường phải chụp 1 ảnh khi bấm "Hoàn tất" nhiệm vụ. *Ghi nhận từ code (`90628ac`)* |
| D-67 | 2026-12-25 | Bỏ mã hóa trường sức khỏe | Lịch thuốc, CCCD, tiền sử bệnh, kết quả khám **lưu chữ thường** để code đơn giản, cả nhóm tự giải thích được. Chỉ còn **địa chỉ RTSP camera** mã hóa (có mật khẩu camera). Bảo vệ bằng phân quyền theo từng NCT; ổ đĩa MongoDB Atlas đã mã hóa sẵn. *Chủ dự án quyết định* |

---

## ✅ Checklist BRD
- [x] Mục tiêu `BG-xx` đo được; có trong & ngoài phạm vi.
- [x] Mọi `BR-xx` nối về `BG-xx` hoặc yêu cầu tuân thủ.
- [x] Phạm vi khớp 6 sơ đồ UC + Context Diagram + 2 BP + ERD của RDS (D-39).
- [ ] Chủ dự án duyệt **CR-03** (v2.1 — D-39..D-55) và duyệt lại GATE-1.
- [x] CR-05 (v2.3 — D-56..D-58): chủ dự án chọn chức năng và chốt cách báo ngã / SpO2 ngày 2026-12-07.
- [ ] v2.4: chủ dự án xác nhận D-61..D-66 (ghi nhận từ code ngày 2026-12-17).
