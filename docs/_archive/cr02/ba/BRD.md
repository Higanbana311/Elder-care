# BRD — ElderCare: Theo dõi sức khỏe realtime, cảnh báo & xử lý sự cố cho người cao tuổi

| Phiên bản | v1.0 | Ngày | 2026-12-03 | Người viết | BA | Trạng thái | DONE — chờ duyệt CR-02 |
|-----------|------|------|------------|------------|----|-----------|------------------------|

> BRD trả lời **VÌ SAO & CÁI GÌ** ở mức nghiệp vụ. Luồng chi tiết, validate trường, công nghệ → ở SRS / HLD.
>
> **Lịch sử:** v0.2 duyệt GATE-1; v0.3 tách 3 app, thêm thiết bị đeo và đặt lịch khám; v0.4 (CR-01) gộp actor 13 → 10.
>
> **v1.0 (CR-02, 2026-12-03 — theo góp ý của giáo viên hướng dẫn):** đổi định vị sản phẩm sang **theo dõi sức khỏe
> realtime, cảnh báo và chịu trách nhiệm xử lý sự cố** cho người cao tuổi. **Bỏ** bác sĩ, bệnh viện/cơ sở y tế, đặt
> lịch khám, bệnh án, nhắc thuốc, App Bác sĩ. **Một app Android** cho cả NCT (không đăng nhập) và người thân (đăng
> nhập). Chia **gói Free** (phát hiện sự cố + báo người thân) và **gói Premium** (vòng tay, trung tâm theo dõi chịu
> trách nhiệm xử lý sự cố, phân tích sức khỏe, chăm sóc tại nhà) mua trong app qua **VNPay / MoMo**. Web CMS có **3
> vai trò**: Admin, Nhân viên theo dõi, Chuyên viên y tế. Đánh số BR lại từ đầu. Xem D-19..D-38 ở mục 9.

---

## 1. Bối cảnh & Vấn đề

Người cao tuổi (NCT) có nguy cơ cao bị **đột quỵ, rối loạn nhịp tim, suy hô hấp, tụt huyết áp** — biểu hiện thường
gặp đầu tiên là **ngã** hoặc **chỉ số sinh tồn bất thường** (nhịp tim quá nhanh/chậm, SpO2 tụt). Nhiều NCT sống một
mình hoặc ở nhà một mình ban ngày khi con cháu đi làm:

- Khi gặp sự cố, NCT thường **không tự gọi được ai**; người thân chỉ biết khi về nhà — có thể sau nhiều giờ. Với đột
  quỵ, **"thời gian vàng" ~3–4,5 giờ đầu**.
- Ngay cả khi được báo, người thân **đang đi làm, ở xa, hoặc không biết xử lý** — họ cần một bên **nhận trách nhiệm
  thay**: có người trực 24/7, gọi kiểm tra, điều người đến tận nơi, theo dõi sức khỏe định kỳ.
- NCT **khó dùng smartphone** — ứng dụng phải gần như không cần thao tác.

**ElderCare** gồm **1 ứng dụng Android** (2 chế độ) và **1 Web CMS** cho trung tâm theo dõi:

| Kênh | Người dùng | Vai trò |
|------|-----------|---------|
| **App — Chế độ NCT** (không đăng nhập) | NCT | Nút SOS, cảnh báo "Tôi ổn", phát hiện ngã bằng điện thoại, giữ kết nối vòng tay, báo "người hỗ trợ đang đến" |
| **App — Chế độ người thân** (đăng nhập) | Con cháu / người chăm sóc | Hồ sơ NCT, camera, nhận báo động, theo dõi sự cố, mua Premium, xem chỉ số, báo cáo sức khỏe, đặt chăm sóc tại nhà |
| **Web CMS — Nhân viên theo dõi** | Nhân viên trực của trung tâm | Bảng theo dõi realtime, nhận & xử lý ca sự cố, điều đội hiện trường, xếp lịch chăm sóc tại nhà |
| **Web CMS — Chuyên viên y tế** | Điều dưỡng / chuyên viên | Nhận xét báo cáo sức khỏe tuần, tư vấn trong ca sự cố, quản lý hồ sơ sức khỏe |
| **Web CMS — Admin** | Đội vận hành | Nhân sự, người dùng, gói cước & giao dịch, kho vòng tay, đội hiện trường, phân công, cấu hình, báo cáo |

**Hai gói dịch vụ (theo từng NCT):**

| | **Free** | **Premium** |
|---|---|---|
| Phát hiện | Ngã qua **điện thoại NCT** + **camera IP** + **SOS** | Thêm **vòng tay ElderCare**: nhịp tim, SpO2, ngã |
| Ai chịu trách nhiệm | **Người thân** (chuông báo động lặp tới khi có người xác nhận) | **Trung tâm ElderCare**: nhân viên trực nhận ca, gọi kiểm tra, điều đội đến nhà; người thân theo dõi tiến trình |
| Sức khỏe | Biểu đồ thống kê sự cố | Hồ sơ sức khỏe, thẻ y tế khẩn cấp, **báo cáo tuần có nhận xét chuyên viên**, **chăm sóc tại nhà** |

> ⚠️ Ứng dụng **không chẩn đoán đột quỵ/bệnh** và **không thay thế dịch vụ cấp cứu 115**. "Nghi đột quỵ" chỉ là cách
> gọi các sự cố cấp tính phát hiện được (ngã, chỉ số bất thường, SOS).

## 2. Mục tiêu kinh doanh (đo được)

Dự án ở quy mô **demo đồ án** (D-07): đo trong buổi chạy thử / demo với kịch bản dựng cảnh và dữ liệu mô phỏng.

| ID | Mục tiêu | Chỉ số (baseline → target) | Cách đo |
|----|----------|-----------------------------|---------|
| BG-01 | Rút ngắn thời gian có người biết NCT gặp sự cố | Không xác định → **≤ 60 giây** từ lúc sự cố (hết đếm ngược "Tôi ổn") tới khi app người thân đổ chuông (Free) / ca hiện trên CMS (Premium) — P95 | Kịch bản dựng cảnh |
| BG-02 | Phát hiện ngã đáng tin cậy | Camera: recall **≥ 90%**, báo nhầm **≤ 1 lần/camera/ngày**. Điện thoại/vòng tay: recall **≥ 80%** với 20 cú ngã dựng cảnh lên nệm | Bộ dữ liệu công khai + dựng cảnh |
| BG-03 | Premium: có người **chịu trách nhiệm** ngay | **100%** ca sự cố được nhân viên nhận trong **≤ 2 phút** (CFG-18) hoặc được leo thang đúng hạn; mọi ca đóng đều có kết quả | Kịch bản demo |
| BG-04 | Gọi trợ giúp chủ động nhanh | SOS → cuộc gọi đi **≤ 5 giây**; báo động/ca sự cố tới nơi nhận **≤ 15 giây** | Kịch bản demo |
| BG-05 | Theo dõi chỉ số realtime | Nhịp tim, SpO2 từ vòng tay hiển thị trên app người thân và CMS trễ **≤ 10 giây**; chỉ số ngoài ngưỡng liên tục CFG-11 → cảnh báo **100%** | Vòng tay thật + giả lập |
| BG-06 | Mua Premium dễ, an toàn | Hoàn tất mua gói trong **≤ 5 thao tác**; mở khóa **≤ 10 giây** sau khi cổng báo thanh toán thành công; **0** lần mở khóa khi IPN sai chữ ký/sai số tiền | Sandbox VNPay, MoMo |
| BG-07 | NCT dùng được app không cần hướng dẫn dài | Chế độ NCT **≤ 4 loại màn hình** NCT phải dùng; NCT dùng được SOS và "Tôi ổn" sau **≤ 1 buổi** hướng dẫn | Thử với người dùng demo |

## 3. Phạm vi

Giai đoạn 1 làm **đủ toàn bộ BR** (D-08). Chưa có hạn chót cố định.

### Trong phạm vi

| Nhóm | Nội dung |
|------|----------|
| **1 app Android, 2 chế độ** | Chế độ NCT (không đăng nhập) + Chế độ người thân (đăng nhập); gắn máy NCT bằng QR |
| Phát hiện sự cố | Ngã qua **điện thoại NCT** (gia tốc kế), **camera IP** (RTSP + AI), **vòng tay** (Premium); **chỉ số bất thường** (Premium); **SOS** |
| Báo động Free | Chuông toàn màn hình như cuộc gọi đến tới mọi người thân, **lặp 5 phút/lần** tới khi có người xác nhận |
| **Gói Premium & thanh toán** | Gói 1/6/12 tháng theo NCT, thanh toán trong app qua **VNPay, MoMo** (sandbox), tự kích hoạt/gia hạn/hết hạn |
| **Vòng tay ElderCare** | Vòng tự chế (nRF52840 SuperMini + MAX30102 + MPU6050), công ty cấp kèm gói, kết nối BLE qua điện thoại NCT |
| **Trung tâm theo dõi** | Bảng theo dõi realtime, hàng chờ ca sự cố, nhận ca, gọi kiểm tra, xem camera khi có ca, nhờ chuyên viên, điều đội hiện trường, leo thang, đóng ca |
| Sức khỏe (Premium) | Hồ sơ sức khỏe, thẻ y tế khẩn cấp, báo cáo sức khỏe tuần tự động + nhận xét chuyên viên |
| Chăm sóc tại nhà (Premium) | Người thân đặt lịch định kỳ (có hạn mức miễn phí/tháng, mua thêm lượt); trung tâm tạo lượt khi sự cố |
| Web CMS | 3 vai trò; nhân sự, người dùng, phân công, gói cước & giao dịch, kho vòng tay, đội hiện trường, danh mục, cấu hình, báo cáo, nhật ký truy cập |

### Ngoài phạm vi

- **Chẩn đoán đột quỵ / bệnh** bằng AI; tư vấn điều trị tự động; đo điện tim (ECG), huyết áp.
- **Bác sĩ, bệnh viện / cơ sở y tế, đặt lịch khám, bệnh án, đơn thuốc, nhắc uống thuốc** (D-19).
- **Tự động gọi 115**; **server tự gọi số điện thoại** (dịch vụ thoại trả phí); **SMS**.
- **Tài khoản / app cho đội hiện trường** — đội nằm ngoài hệ thống, được điều qua điện thoại (D-32).
- **Hoàn tiền tự động** qua cổng thanh toán (D-38); thanh toán thật (chỉ sandbox ở bản demo); hóa đơn điện tử.
- Thiết bị đeo của hãng (đồng hồ/vòng thương mại); vòng tay kết nối Wi-Fi trực tiếp.
- **Ứng dụng iOS**; web cho người dùng cuối.
- Camera trong **phòng tắm, nhà vệ sinh**; lưu video liên tục.
- Liên thông hồ sơ sức khỏe điện tử quốc gia / VNeID.

## 4. Stakeholders

| Vai trò | Người/Bộ phận | Quan tâm chính |
|---------|---------------|----------------|
| Chủ dự án (duyệt) | Chủ dự án / GV hướng dẫn | Duyệt phạm vi, phê duyệt các cổng |
| Người cao tuổi (NCT) | Người được chăm sóc | App cực đơn giản, được trợ giúp nhanh, quyền riêng tư tại nhà |
| Người thân | Con cháu / người chăm sóc | Biết ngay khi có sự cố; ở gói Premium **yên tâm có người chịu trách nhiệm thay** |
| Nhân viên theo dõi | Nhân viên trực trung tâm ElderCare | Thấy ca sự cố ngay, đủ thông tin để xử lý, ít thao tác |
| Chuyên viên y tế | Điều dưỡng / chuyên viên của trung tâm | Dữ liệu chỉ số đầy đủ để nhận xét, tư vấn nhanh trong ca |
| Admin | Đội vận hành | Vận hành, doanh thu gói, kho vòng tay, nhân sự, cấu hình |
| Đội hiện trường | Đội xử lý nghiệp vụ, nhân viên chăm sóc tại nhà (ngoài hệ thống) | Nhận lệnh rõ ràng qua điện thoại: địa chỉ, tình trạng NCT |
| Cổng thanh toán | VNPay, MoMo | Tích hợp đúng chuẩn, xác minh chữ ký |

## 5. Yêu cầu mức nghiệp vụ

### 5.1 Ứng dụng, tài khoản & liên kết

| ID | Yêu cầu nghiệp vụ | Ưu tiên | Mục tiêu |
|----|-------------------|---------|----------|
| BR-01 | **Một app Android, hai chế độ.** Mở app không đăng nhập = **Chế độ NCT** đủ chức năng cho NCT. Nút **"Đăng nhập người thân"** mở **Chế độ người thân**; đăng xuất về Chế độ NCT. Dịch vụ nền của máy NCT vẫn chạy khi người thân đăng nhập trên chính máy đó (D-20) | Cao | BG-07 |
| BR-02 | Người thân **tự đăng ký** bằng SĐT + mật khẩu; quên mật khẩu do Admin đặt lại (không OTP) | Cao | Tất cả |
| BR-03 | Người thân **tạo hồ sơ NCT** (đồng ý xử lý dữ liệu với tư cách người giám hộ), rồi **gắn máy NCT**: máy NCT chưa gắn hiện mã QR, người thân quét bằng app của mình (D-21). NCT **không có tài khoản** | Cao | BG-01 |
| BR-04 | Mời thêm người thân; mọi người thân **ngang quyền** (D-16). Người thân chọn **danh sách liên hệ SOS** có thứ tự | Cao | BG-04 |
| BR-05 | **Chế độ NCT** chỉ gồm: nút SOS lớn; cảnh báo "Tôi ổn"; trạng thái "trung tâm đang xử lý / người hỗ trợ đang đến"; trạng thái vòng tay (Premium); Cài đặt có PIN cho người thân (kết nối vòng tay, kiểm tra quyền). Chữ lớn, nút to, giọng nói tiếng Việt, **không nhập liệu** | Cao | BG-07 |

### 5.2 Phát hiện sự cố

| ID | Yêu cầu nghiệp vụ | Ưu tiên | Mục tiêu |
|----|-------------------|---------|----------|
| BR-06 | Người thân đăng ký **camera IP** (RTSP) tại nhà NCT; hệ thống phân tích **24/7** và phát hiện ngã | Cao | BG-01, BG-02 |
| BR-07 | **Điện thoại NCT** phát hiện ngã bằng gia tốc kế (va đập mạnh rồi nằm yên), chạy nền cả khi màn hình khóa. Áp dụng **cả Free và Premium** | Cao | BG-01, BG-02 |
| BR-08 | Mọi phát hiện ngã / chỉ số bất thường → **cảnh báo tại chỗ "Tôi ổn?"** trên máy NCT (chuông + giọng nói), NCT bấm để hủy trong **30 giây**; nhiều nguồn phát hiện cùng lúc gộp thành 1 sự kiện | Cao | BG-02 |
| BR-12 | Camera **mất kết nối** quá N phút → báo người thân | Cao | BG-01 |
| BR-13 | **Quyền riêng tư:** không lưu video liên tục; chỉ ảnh/clip sự kiện có thời hạn; xem trực tiếp chỉ khi người thân bật; tạm dừng giám sát được; nhân viên chỉ xem trực tiếp khi có ca sự cố đang mở (D-36) | Cao | — (tuân thủ) |

### 5.3 Báo động & sự kiện (Free)

| ID | Yêu cầu nghiệp vụ | Ưu tiên | Mục tiêu |
|----|-------------------|---------|----------|
| BR-09 | Hết đếm ngược "Tôi ổn" → **báo động đồng thời tới tất cả người thân**: đổ chuông toàn màn hình như cuộc gọi đến, kèm thời điểm, nguồn phát hiện, ảnh/clip (camera), vị trí (SOS); **lặp 5 phút/lần** tới khi có người xác nhận; luôn có nút gọi NCT và gọi 115 | Cao | BG-01 |
| BR-10 | Người nhận **xác nhận đang xử lý** (dừng chuông với mọi người) và **đóng sự kiện** với kết quả (báo nhầm / đã hỗ trợ / chuyển viện / khác) | Cao | BG-01 |
| BR-11 | Lưu **lịch sử sự kiện**; **biểu đồ thống kê sự cố** theo tuần/tháng, theo loại và nguồn phát hiện, tỷ lệ báo nhầm (cả Free và Premium) | TB | BG-02 |

### 5.4 SOS

| ID | Yêu cầu nghiệp vụ | Ưu tiên | Mục tiêu |
|----|-------------------|---------|----------|
| BR-14 | Màn hình chính Chế độ NCT là **nút SOS lớn**, giữ 3 giây. **Free:** máy NCT **gọi điện thật** tới người liên hệ ưu tiên + báo động người thân kèm GPS. **Premium:** gọi **số tổng đài trực** của trung tâm + tạo ca sự cố (D-30) | Cao | BG-04 |

### 5.5 Gói Premium & thanh toán

| ID | Yêu cầu nghiệp vụ | Ưu tiên | Mục tiêu |
|----|-------------------|---------|----------|
| BR-15 | Mỗi hồ sơ NCT ở **gói Free** hoặc **Premium**; app hiển thị so sánh hai gói và khóa các tính năng Premium kèm lời mời nâng cấp (D-22..D-24) | Cao | BG-06 |
| BR-16 | Người thân mua Premium **1 / 6 / 12 tháng** cho một NCT, thanh toán trong app qua **VNPay hoặc MoMo**. Hệ thống **chỉ mở khóa khi cổng xác nhận đã nhận tiền** (thông báo IPN đúng chữ ký, đúng số tiền) (D-25) | Cao | BG-06 |
| BR-17 | Mua tiếp khi còn hạn = **cộng dồn**; nhắc gia hạn trước **7 ngày và 1 ngày**; hết hạn **tự về Free** (giữ dữ liệu, khóa truy cập; ca đang mở vẫn xử lý tới khi đóng); xem **lịch sử giao dịch** | Cao | BG-06 |

### 5.6 Vòng tay & chỉ số (Premium)

| ID | Yêu cầu nghiệp vụ | Ưu tiên | Mục tiêu |
|----|-------------------|---------|----------|
| BR-18 | **Vòng tay ElderCare do công ty cấp** kèm gói: Admin gán vòng (mã thiết bị) cho NCT; người thân ghép Bluetooth trên máy NCT; hết gói thì thu hồi (D-26) | Cao | BG-05 |
| BR-19 | Vòng tay đo **nhịp tim, SpO2**, trạng thái đeo, pin; gửi qua **Bluetooth tới điện thoại NCT** rồi lên hệ thống (D-27). Người thân và trung tâm xem **gần thời gian thực** và **lịch sử** (biểu đồ) | Cao | BG-05 |
| BR-20 | Chỉ số **ngoài ngưỡng liên tục** (mặc định nhịp tim < 45 hoặc > 130 lần/phút, SpO2 < 90% trong 2 phút) hoặc **vòng tay phát hiện ngã** → "Tôi ổn" → ca sự cố như BR-22. Ngưỡng là cấu hình chung do Admin đặt (D-37) | Cao | BG-01, BG-05 |
| BR-21 | Vòng tay **mất kết nối**, **không đeo** hoặc **pin yếu** → báo người thân và hiện trên bảng theo dõi của trung tâm | Cao | BG-05 |

### 5.7 Trung tâm theo dõi & xử lý sự cố (Premium)

| ID | Yêu cầu nghiệp vụ | Ưu tiên | Mục tiêu |
|----|-------------------|---------|----------|
| BR-22 | Sự cố của NCT Premium tạo **ca sự cố** vào **hàng chờ chung** trên CMS (âm báo, realtime) đồng thời báo người thân (thông báo ưu tiên, **không** chuông lặp). Nhân viên **đang trực** **nhận ca** — người nhận trước chịu trách nhiệm (D-28) | Cao | BG-01, BG-03 |
| BR-23 | Nhân viên xử lý ca: **gọi NCT**, xem thẻ y tế & hồ sơ, xem chỉ số, **xem camera trực tiếp** (chỉ khi ca mở, có nhật ký), **điều đội hiện trường** (gọi điện, ghi trạng thái: đã gọi → đang đến → đã đến → xong), ghi tiến trình, **đóng ca** với kết quả | Cao | BG-03 |
| BR-24 | Nhân viên **nhờ chuyên viên y tế** tư vấn trong ca; chuyên viên ghi lời khuyên vào ca | Cao | BG-03 |
| BR-25 | **Leo thang:** quá **2 phút** (CFG-18) chưa ai nhận ca → đổ chuông lặp tới người thân như Free **và** báo Admin; ca vẫn chờ nhân viên nhận và đóng (D-29) | Cao | BG-03 |
| BR-26 | Người thân **theo dõi tiến trình ca realtime** (ai nhận, đã gọi, đội đang đến, kết quả); Chế độ NCT hiện "trung tâm đang xử lý / người hỗ trợ đang đến" | Cao | BG-03 |

### 5.8 Sức khỏe (Premium)

| ID | Yêu cầu nghiệp vụ | Ưu tiên | Mục tiêu |
|----|-------------------|---------|----------|
| BR-27 | **Hồ sơ sức khỏe** NCT (nhóm máu, bệnh nền, tiền sử, dị ứng, thuốc đang dùng, BHYT, địa chỉ) do người thân và chuyên viên phụ trách cùng cập nhật; **thẻ y tế khẩn cấp** mở ngay từ báo động / ca sự cố | Cao | BG-03 |
| BR-28 | **Báo cáo sức khỏe tuần** tự sinh mỗi thứ Hai (nhịp tim, SpO2, thời gian đeo, số phút vận động, sự cố, số lần vượt ngưỡng); **chuyên viên phụ trách** viết nhận xét + khuyến nghị rồi **phát hành** → người thân nhận thông báo và xem (D-34) | Cao | BG-05 |

### 5.9 Chăm sóc tại nhà (Premium)

| ID | Yêu cầu nghiệp vụ | Ưu tiên | Mục tiêu |
|----|-------------------|---------|----------|
| BR-29 | Người thân **đặt lịch chăm sóc tại nhà** (ngày, buổi, loại dịch vụ, ghi chú); nhân viên **xếp lịch, chọn người đi** (đội hiện trường), ghi kết quả; người thân hủy được trước hạn. Nhân viên/chuyên viên cũng tạo lượt khi có sự cố hoặc báo cáo bất thường (D-35) | Cao | BG-03 |
| BR-30 | Mỗi tháng có **2 lượt miễn phí** (CFG-27); vượt thì **trả thêm từng lượt** qua VNPay/MoMo; lượt do trung tâm tạo không trừ hạn mức | TB | BG-06 |

### 5.10 Web CMS (quản trị)

| ID | Yêu cầu nghiệp vụ | Ưu tiên | Mục tiêu |
|----|-------------------|---------|----------|
| BR-31 | **3 vai trò CMS** (Admin, Nhân viên theo dõi, Chuyên viên y tế); Admin tạo/khóa tài khoản nhân sự; nhân viên bật/tắt **"Đang trực"** (D-31) | Cao | BG-03 |
| BR-32 | Quản lý **người dùng & hồ sơ NCT**: tìm, khóa/mở khóa, đặt lại mật khẩu, hỗ trợ gỡ liên kết / gỡ máy NCT | Cao | Tất cả |
| BR-33 | **Phân công** mỗi NCT Premium 1 nhân viên phụ trách + 1 chuyên viên phụ trách (D-33) | Cao | BG-03 |
| BR-34 | Quản lý **gói cước** (giá 1/6/12 tháng), **giao dịch**, đăng ký gói; đánh dấu đã hoàn tiền thủ công (D-38) | Cao | BG-06 |
| BR-35 | **Kho vòng tay** (nhập, gán, thu hồi, hỏng) và giám sát **camera, vòng tay** (trạng thái, lần hoạt động cuối) | Cao | BG-05 |
| BR-36 | Quản lý **đội hiện trường** (tên, SĐT, loại: xử lý sự cố / chăm sóc, khu vực) (D-32) | Cao | BG-03 |
| BR-37 | Quản lý **danh mục** (dịch vụ chăm sóc & giá lượt thêm, khu vực, bệnh nền) và **cấu hình tham số** nghiệp vụ | TB | BG-01..06 |
| BR-38 | **Báo cáo thống kê:** người dùng, gói & doanh thu, sự cố, thời gian nhận ca/xử lý, leo thang, báo nhầm, lượt chăm sóc | TB | BG-01..06 |
| BR-39 | **Nhật ký truy cập dữ liệu sức khỏe** (ai xem gì, khi nào — cả người thân và nhân sự CMS); người thân xem "ai đã xem hồ sơ" | Cao | — (tuân thủ) |

### 5.11 Luồng nghiệp vụ chính — Sự cố

```mermaid
flowchart TD
    A1["Camera phát hiện ngã"] --> B
    A2["Điện thoại NCT phát hiện ngã"] --> B
    A3["Vòng tay: ngã / chỉ số ngoài ngưỡng ≥ 2 phút<br/>(Premium)"] --> B
    B["Chế độ NCT: chuông + 'Tôi ổn?'<br/>đếm ngược 30s"]
    B -->|"NCT bấm 'Tôi ổn'"| X["Đóng — báo nhầm"]
    B -->|"Hết giờ"| P{"Gói của NCT?"}
    S["NCT giữ SOS 3s"] --> P
    P -->|Free| F1["Gọi liên hệ ưu tiên (nếu SOS)<br/>Chuông báo động tới mọi người thân"]
    F1 --> F2{"Có người xác nhận?"}
    F2 -->|"Chưa — sau 5 phút"| F1
    F2 -->|"Có"| F3["Dừng chuông → xử lý → đóng sự kiện"]
    P -->|Premium| Q1["Gọi tổng đài (nếu SOS)<br/>Ca sự cố vào hàng chờ CMS<br/>Người thân: thông báo + tiến trình"]
    Q1 --> Q2{"Nhân viên nhận ca ≤ 2 phút?"}
    Q2 -->|"Không"| Q3["Leo thang: chuông lặp tới người thân + báo Admin<br/>(ca vẫn chờ nhận)"] --> Q2
    Q2 -->|"Có"| Q4["Gọi NCT · xem hồ sơ/camera · nhờ chuyên viên<br/>Điều đội hiện trường"] --> Q5["Đóng ca với kết quả<br/>Người thân xem toàn bộ tiến trình"]
```

### 5.12 Luồng nghiệp vụ — Mua Premium & chăm sóc

```mermaid
flowchart LR
    M1["Người thân chọn gói 1/6/12 tháng"] --> M2["Chọn VNPay / MoMo → trang thanh toán"] --> M3{"Cổng báo IPN<br/>đúng chữ ký & số tiền?"}
    M3 -->|"Có"| M4["Mở Premium / cộng dồn hạn<br/>Admin gán vòng tay, nhân viên & chuyên viên"] --> M5["Người thân ghép vòng tay trên máy NCT"]
    M3 -->|"Không / quá hạn đơn"| M6["Không mở khóa · báo thất bại"]
    M5 --> W["Mỗi thứ Hai: báo cáo tuần tự sinh → chuyên viên nhận xét → phát hành"]
    M5 --> H["Đặt chăm sóc tại nhà<br/>(2 lượt miễn phí/tháng, vượt thì trả thêm)"] --> H2["Nhân viên xếp lịch, chọn người đi → hoàn tất"]
```

## 6. Ràng buộc & Giả định

**Ràng buộc**

- **Pháp lý — dữ liệu cá nhân:** dữ liệu sức khỏe, chỉ số sinh tồn, hình ảnh trong nhà là **dữ liệu nhạy cảm** (Luật
  Bảo vệ dữ liệu cá nhân 2025, NĐ 13/2023) → cần **sự đồng ý** (người thân tạo hồ sơ đồng ý với tư cách người giám hộ,
  có xác nhận của NCT trên máy; khi mua Premium đồng ý thêm cho **trung tâm truy cập** hồ sơ, chỉ số và camera khi có
  ca), mã hóa, phân quyền, nhật ký truy cập, quyền xóa dữ liệu.
- **Thanh toán:** tích hợp theo tài liệu chính thức VNPay / MoMo; xác minh chữ ký mọi phản hồi; **không lưu thông tin
  thẻ/ví**; bản demo chạy **sandbox**.
- **Lập trình an toàn:** Web/backend theo `ST.TIM.ITC.16`; app Android theo `TC.CNVTQĐ.CNTT.19`.
- **Nền tảng:** chỉ **Android** (D-04). **Camera:** IP hỗ trợ **RTSP** (D-01). **Vòng tay:** BLE qua điện thoại NCT (D-27).
- **Không phát sinh chi phí viễn thông** từ server: không SMS, không gọi thoại tự động (D-02, D-05). Cuộc gọi thật chỉ
  phát ra từ SIM của NCT (SOS) và từ điện thoại của nhân viên (ngoài hệ thống).
- **Chế độ NCT:** chữ lớn, nút to, giọng nói tiếng Việt, **không có màn hình nhập liệu**.
- **Độ sẵn sàng:** phát hiện ngã điện thoại, giữ kết nối vòng tay, báo động hoạt động cả khi app đóng / màn hình khóa.

**Giả định**

- A-01: Chưa có baseline thực tế; target dựa trên tài liệu tham khảo và kịch bản demo.
- A-02: Nhà NCT có Wi-Fi, nguồn điện cho camera; máy xử lý AI chạy ở server của dự án.
- A-03: Mỗi NCT có ≥ 1 người thân dùng **Android**.
- A-04: NCT có **điện thoại Android có SIM**, **mang theo người** khi ở nhà (để phát hiện ngã bằng điện thoại) và ở
  trong tầm Bluetooth (~10 m) của vòng tay.
- A-05: Không dùng hình ảnh NCT thật để huấn luyện mô hình.
- A-06: **Vòng tay là sản phẩm tự chế** của nhóm (nRF52840 SuperMini + MAX30102 + MPU6050); độ chính xác ở mức demo, không phải
  thiết bị y tế.
- A-07: Trung tâm có nhân viên trực trong giờ demo; đội hiện trường và tổng đài là **giả lập** (số điện thoại của thành viên nhóm).
- A-08: Thanh toán dùng **tài khoản sandbox** VNPay / MoMo; giá gói trong demo do nhóm đặt.

## 7. Tiêu chí thành công / Nghiệm thu

- SC-01: NCT Free — ngã dựng cảnh (camera hoặc điện thoại) → sau 30 s, mọi app người thân đổ chuông ≤ 60 s ở ≥ 95% lần thử; chuông lặp đúng 5 phút; một người xác nhận → dừng ở mọi máy (BG-01).
- SC-02: NCT Premium — ngã/SOS → ca hiện ở hàng chờ CMS ≤ 15 s; hai nhân viên bấm nhận cùng lúc → chỉ một người nhận được (BG-03).
- SC-03: Không ai nhận ca trong 2 phút → người thân bị đổ chuông lặp và Admin được báo đúng hạn ±5 s (BG-03).
- SC-04: Recall ngã camera ≥ 90%, báo nhầm ≤ 1 lần/camera/ngày; ngã điện thoại/vòng tay recall ≥ 80% (BG-02).
- SC-05: SOS gọi điện ≤ 5 s (Free: người liên hệ ưu tiên; Premium: tổng đài) ở 100% lần thử (BG-04).
- SC-06: Giả lập nhịp tim > 130 hoặc SpO2 < 90% liên tục 2 phút → "Tôi ổn" → ca sự cố; chỉ số hiển thị trễ ≤ 10 s (BG-05).
- SC-07: Mua gói qua sandbox VNPay và MoMo đều mở Premium ≤ 10 s sau IPN; IPN giả (sai chữ ký / sai số tiền) không mở khóa; IPN lặp không cộng hạn hai lần (BG-06).
- SC-08: Hết hạn Premium → NCT tự về Free; nhắc gia hạn đúng 7 ngày và 1 ngày trước.
- SC-09: Báo cáo tuần tự sinh đúng lịch; chuyên viên phát hành → người thân nhận thông báo.
- SC-10: Đặt lượt chăm sóc thứ 3 trong tháng → yêu cầu trả phí; trả xong lượt được tạo; nhân viên xếp lịch và hoàn tất.
- SC-11: Đủ mọi BR được hiện thực và demo được (D-08); không lỗi bảo mật High/Critical ở B5.

## 8. Rủi ro

| Rủi ro | Ảnh hưởng | Giảm thiểu |
|--------|-----------|------------|
| R-01: Báo nhầm nhiều (điện thoại rơi, vòng lỏng) → người thân/nhân viên bỏ qua | Cao | "Tôi ổn" 30 s; yêu cầu nằm yên sau va đập; thống kê báo nhầm; ngưỡng cấu hình được |
| R-02: Hãng điện thoại chặn chạy nền (tiết kiệm pin) → mất phát hiện ngã, mất kết nối vòng | Rất cao | Màn kiểm tra quyền + thử báo động; CMS và người thân được báo khi máy/vòng mất kết nối |
| R-03: NCT không mang điện thoại theo người | Cao | Camera vẫn hoạt động; Premium có vòng tay; nêu rõ trong hướng dẫn |
| R-04: Không có nhân viên trực / nhân viên quá tải → ca không ai nhận | Rất cao | Leo thang tự động về người thân + Admin sau CFG-18; bảng theo dõi tô đỏ ca quá hạn |
| R-05: Lộ hình ảnh, hồ sơ sức khỏe, chỉ số | Rất cao | Mã hóa, phân quyền theo phụ trách/ca mở, nhật ký truy cập, kiểm thử bảo mật B5 |
| R-06: Gian lận / sai sót thanh toán (IPN giả, IPN lặp, lệch số tiền) | Cao | Xác minh chữ ký, đối chiếu số tiền & mã đơn, xử lý idempotent, chỉ mở khóa từ IPN (không tin trang trả về) |
| R-07: Vòng tay tự chế đo sai khi cử động / đeo lỏng | TB | Chỉ báo khi bất thường **liên tục** 2 phút và đang tiếp xúc da; NCT bấm "Tôi ổn"; ghi rõ không phải thiết bị y tế |
| R-08: Mất Wi-Fi / điện / camera / máy AI tắt | Cao | Cảnh báo camera offline; điện thoại và vòng tay vẫn hoạt động qua mạng di động |
| R-09: Người dùng hiểu nhầm trung tâm thay thế cấp cứu | Cao | Tuyên bố miễn trừ; nhân viên gọi 115 khi cần; luôn có nút gọi 115 |
| R-10: Đội hiện trường ngoài hệ thống không cập nhật trạng thái | TB | Nhân viên chịu trách nhiệm cập nhật sau mỗi cuộc gọi; ca quá CFG-25 phút tô đỏ |

## 9. Quyết định đã chốt

D-01..D-18 (2026-12-02/03) xem BRD v0.4 trong lịch sử. **Còn hiệu lực:** D-01 camera IP RTSP · D-02 lặp 5 phút, không
tự gọi 115 · D-02b báo động bằng chuông trong app · D-04 chỉ Android · D-05 không SMS · D-07 demo đồ án · D-08 làm đủ
mọi BR · D-16 mọi người thân ngang quyền. **Bị thay thế bởi CR-02:** D-03, D-06, D-09..D-15, D-17, D-18.

| # | Ngày | Câu hỏi | Quyết định |
|---|------|---------|-----------|
| D-19 | 2026-12-03 | Định vị sản phẩm (CR-02) | **Bỏ** bác sĩ, App Bác sĩ, cơ sở y tế, đặt lịch khám, bệnh án, nhắc thuốc. Tập trung theo dõi realtime + cảnh báo + chịu trách nhiệm xử lý sự cố |
| D-20 | 2026-12-03 | Số app | **Một app Android**: không đăng nhập = Chế độ NCT; nút "Đăng nhập người thân" = Chế độ người thân; dịch vụ nền máy NCT chạy cả khi người thân đăng nhập trên máy đó |
| D-21 | 2026-12-03 | Gắn máy NCT | **QR hiện trên máy NCT**, người thân quét bằng app đã đăng nhập |
| D-22 | 2026-12-03 | Mô hình dịch vụ | **Free / Premium theo từng hồ sơ NCT** |
| D-23 | 2026-12-03 | Gói Free | Ngã qua **điện thoại NCT** + **camera** + **SOS**; báo động người thân lặp 5 phút; **thống kê sự cố**. Không vòng tay, không hồ sơ sức khỏe |
| D-24 | 2026-12-03 | Gói Premium | Vòng tay, trung tâm theo dõi chịu trách nhiệm xử lý sự cố, hồ sơ sức khỏe + thẻ y tế, báo cáo tuần + nhận xét chuyên viên, chăm sóc tại nhà |
| D-25 | 2026-12-03 | Thanh toán | **Trong app qua VNPay và MoMo** (sandbox); chỉ mở khóa khi IPN hợp lệ; gói **1/6/12 tháng**, giá Admin đặt; hết hạn về Free; nhắc trước 7 và 1 ngày; mua khi còn hạn thì cộng dồn |
| D-26 | 2026-12-03 | Cấp vòng tay | **Công ty cấp kèm gói**: Admin quản lý kho & gán; người thân ghép trên máy NCT; hết gói thu hồi |
| D-27 | 2026-12-03 | Kết nối vòng tay | **BLE qua điện thoại NCT**; ngưỡng chỉ số đánh giá trên máy NCT |
| D-28 | 2026-12-03 | Luồng sự cố Premium | Ca vào **hàng chờ chung**; nhân viên trực nhận ca (người trước thắng) và chịu trách nhiệm; người thân nhận thông báo + tiến trình, không chuông lặp |
| D-29 | 2026-12-03 | Không ai nhận ca | Quá **2 phút** → chuông lặp tới người thân như Free + báo Admin; ca vẫn chờ nhân viên |
| D-30 | 2026-12-03 | SOS Premium | Gọi **số tổng đài trực** (cấu hình) + tạo ca sự cố |
| D-31 | 2026-12-03 | Vai trò CMS | **Admin**, **Nhân viên theo dõi**, **Chuyên viên y tế**; 1 tài khoản – 1 vai trò |
| D-32 | 2026-12-03 | Đội hiện trường | **Ngoài hệ thống**: Admin khai báo danh sách; nhân viên gọi điện điều đội và tự cập nhật trạng thái |
| D-33 | 2026-12-03 | Phân công | Mỗi NCT Premium có **1 nhân viên + 1 chuyên viên phụ trách**; ca vào hàng chờ chung, ca của NCT mình phụ trách được đánh dấu |
| D-34 | 2026-12-03 | Phân tích sức khỏe | **Báo cáo tuần tự động + nhận xét của chuyên viên** |
| D-35 | 2026-12-03 | Chăm sóc tại nhà | **Định kỳ do người thân đặt + khi sự cố do trung tâm tạo**; 2 lượt miễn phí/tháng, vượt thì trả từng lượt |
| D-36 | 2026-12-03 | Camera với nhân viên | Chỉ xem trực tiếp **khi có ca đang mở**; ghi nhật ký; người thân đồng ý khi mua Premium |
| D-37 | 2026-12-03 | Ngưỡng chỉ số | Cấu hình **chung** do Admin đặt, không chỉnh theo từng NCT |
| D-38 | 2026-12-03 | Hoàn tiền | Không hoàn tự động; Admin hoàn ngoài hệ thống và đánh dấu trên CMS |

---

## ✅ Checklist BRD
- [x] Mục tiêu `BG-xx` đo được; có trong & ngoài phạm vi.
- [x] Mọi `BR-xx` nối về `BG-xx` hoặc yêu cầu tuân thủ.
- [x] Ràng buộc dữ liệu nhạy cảm và thanh toán ghi nhận; không dữ liệu thật.
- [ ] Chủ dự án duyệt **CR-02** (v1.0 — D-19..D-38) và **duyệt lại GATE-1**.
