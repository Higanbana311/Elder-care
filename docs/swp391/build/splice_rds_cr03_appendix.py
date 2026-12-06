"""CR-03 v2.1: thay RDS phần IV Appendix (giả định & phụ thuộc, giới hạn, business rules, hằng số CFG, NFR, thuật ngữ,
quyết định) theo BRD / SRS / techstack v2.1. Khuôn đoạn / bảng lấy từ phần IV hiện có.
Chạy: python -I -X utf8 splice_rds_cr03_appendix.py   (chạy lại an toàn: luôn ghép từ bản trước)"""
import os, re, random, shutil, zipfile
from html import escape

ROOT = r"D:/duAnCaNhan/ElderCare/docs/swp391"
DOCX = ROOT + "/out/ElderCare2_RDS_Document.docx"
BACKUP = ROOT + "/out/ElderCare2_RDS_Document_before-appendix-v2.1.docx"

ASSUME = [
    ("A-01", "Chưa có baseline thực tế; target dựa trên kịch bản demo."),
    ("A-02", "Nhà NCT có Wi-Fi, nguồn điện cho camera; dịch vụ AI chạy ở PC của dự án."),
    ("A-03", "Người thân và nhân viên hiện trường dùng Android; NCT có điện thoại Android, mang theo người và ở trong tầm Bluetooth (~10 m) của vòng tay."),
    ("A-04", "Vòng tay là sản phẩm tự chế (nRF52840 SuperMini + MAX30102 + MPU6050), không phải thiết bị y tế."),
    ("A-05", "Trung tâm có nhân viên theo dõi trực trong giờ demo; nhân viên hiện trường là thành viên nhóm cầm điện thoại."),
    ("A-06", "Thanh toán dùng tài khoản sandbox; giá gói do nhóm đặt. Không dùng hình ảnh NCT thật để huấn luyện mô hình."),
]
DEPEND = [
    ("DE-1", "Camera IP hỗ trợ giao thức RTSP (D-01)."),
    ("DE-2", "Vòng tay ElderCare tự chế giao tiếp BLE GATT với máy NCT: Heart Rate 0x180D, Battery 0x180F, dịch vụ riêng mã vòng / trạng thái đeo; tên quảng bá EC-<mã vòng> (D-27)."),
    ("DE-3", "Firebase Cloud Messaging để gửi push tới app người thân, nhân viên hiện trường và máy NCT (D-50)."),
    ("DE-4", "Cổng thanh toán VNPay / MoMo — môi trường sandbox, IPN server-to-server (D-25)."),
    ("DE-5", "Cloudinary lưu ảnh / clip sự cố và tệp hồ sơ y tế (chế độ authenticated, URL có chữ ký)."),
    ("DE-6", "GPS và engine giọng nói tiếng Việt trên điện thoại Android của NCT."),
    ("DE-7", "Một PC (GPU RTX 5060 Ti 16GB) chạy backend, AI, MediaMTX bằng Docker Compose (CSDL trên MongoDB Atlas M0 — CR-04), ra Internet qua Tailscale Funnel, kể cả IPN (T-06)."),
    ("DE-8", "Nền tảng công nghệ: Node.js 24 + Express 5 (JavaScript) + Mongoose 8 + Socket.IO; MongoDB 8 trên MongoDB Atlas M0; Python 3.12 + YOLO26-pose; MediaMTX; Flutter 3.50 (Android minSdk 26); React 19 + Vite + Ant Design."),
    ("DE-9", "Ứng dụng xác thực TOTP (Google / Microsoft Authenticator) trên điện thoại của Admin (D-47)."),
    ("DE-10", "Ứng dụng bản đồ bên ngoài (Google Maps) để mở vị trí GPS / chỉ đường tới địa chỉ NCT."),
    ("DE-11", "Giấy phép AGPL-3.0 của YOLO26 — chấp nhận cho đồ án phi thương mại (RT-01)."),
]
LIM_INTRO = ("Các tính năng / đặc điểm mà các bên liên quan có thể kỳ vọng nhưng ", "không", " nằm trong phạm vi sản phẩm (BRD v2.1 §3):")
EXCLUDE = [
    "Chẩn đoán bệnh bằng AI; đo SpO2, huyết áp, điện tim.",
    "OTP (SMS, Firebase Phone Auth) khi đăng ký (D-46); tự động gọi 115; server tự gọi điện; SMS.",
    "Cảnh báo \"Tôi ổn\" / đếm ngược; phát hiện ngã bằng điện thoại; chuông báo động lặp cho người thân (D-41).",
    "Nhiều người thân cùng quản lý 1 NCT; danh sách liên hệ SOS (D-48).",
    "Bác sĩ / chuyên viên y tế, đặt lịch khám, báo cáo sức khỏe tuần, chăm sóc tại nhà, ca trực và leo thang tự động (D-41).",
    "Danh mục, màn hình cấu hình tham số trên CMS (tham số là hằng số trong code), nhật ký truy cập dữ liệu.",
    "Gói miễn phí; hoàn tiền; đổi gói giữa kỳ; thanh toán thật; hóa đơn điện tử.",
    "Ứng dụng iOS; web cho người dùng cuối; camera phòng tắm / nhà vệ sinh; lưu video liên tục.",
]
LIM2_INTRO = "Các giới hạn đã biết của bản demo (đã được chủ dự án chấp nhận):"
LIMITS = [
    "Không xác thực OTP khi đăng ký — chưa kiểm chứng quyền sở hữu SĐT; giảm thiểu bằng giới hạn tần suất đăng ký (R-07).",
    "Không leo thang tự động: nhân viên theo dõi được giao vắng mặt thì Admin đổi người phụ trách, sự cố đang mở chuyển theo (R-02, D-51).",
    "SOS chỉ gửi cảnh báo kèm GPS, máy NCT không tự gọi điện; nhân viên gọi lại NCT (D-52).",
    "Phát hiện nhịp tim bất thường bằng quy tắc ngưỡng ở backend (CFG-02, CFG-03), không dùng mô hình AI.",
    "Toàn hệ thống chạy trên một PC: tắt máy / mất điện / mất mạng là dừng dịch vụ; IPN tới lúc PC tắt dựa vào cổng gửi lại.",
    "Tailscale Funnel giới hạn băng thông → mỗi phiên xem camera trực tiếp tối đa CFG-11 = 5 phút (RT-06).",
    "Hãng điện thoại có thể dừng app chạy nền → mất dữ liệu vòng tay; giảm thiểu bằng dịch vụ nền + màn kiểm tra quyền E02, CMS hiện vòng tay mất kết nối (R-04).",
    "Vòng tay tự chế không phải thiết bị y tế; số đo chỉ để tham khảo, cảnh báo (A-04).",
    "CSDL trên MongoDB Atlas M0 (CR-04): dữ liệu ở cloud bên thứ ba, giới hạn 512 MB, không tự sao lưu (chạy mongodump hằng ngày), "
    "chỉ IP được cho phép mới kết nối; Atlas mã hóa ổ đĩa, thêm AES-256-GCM tầng ứng dụng cho RTSP, hồ sơ y tế, TOTP secret.",
    "Không phát hiện ngã ở phòng tắm / nhà vệ sinh (không đặt camera) — dựa vào SOS và nhịp tim.",
    "Thanh toán chỉ chạy sandbox; hiệu năng, độ chính xác chỉ kiểm chứng ở quy mô demo (D-07).",
]
BR_INTRO = ("Quy tắc nghiệp vụ dùng chung cho nhiều use case (QT-xx theo SRS v2.1 §3.5; V-xx là quy tắc kiểm tra dữ liệu chung §3.2). "
            "Quy tắc chỉ áp dụng cho một use case được đặc tả ở mục II, phần \"b. Business Rules\" của use case đó (mã UCxx-BRn). "
            "Mã UC-xx trùng số FR của SRS.")
QT = [
    ("QT-01", "Constraints", "1 SĐT – 1 tài khoản – 1 vai trò (FAMILY, MONITOR, RESPONDER, ADMIN); vai trò không đổi sau khi tạo. Người thân tự đăng ký; vai trò khác do Admin tạo (Admin đầu tiên tạo bằng script khởi tạo)."),
    ("QT-02", "Constraints", "Phân quyền dữ liệu ở server: FAMILY chỉ NCT có familyId = mình; MONITOR chỉ NCT được giao hoặc chưa phân công; RESPONDER chỉ nhiệm vụ của mình; ADMIN quản trị tài khoản / gói / thiết bị / phân công / thống kê, không xem camera, nhịp tim, hồ sơ y tế. Máy NCT chỉ dữ liệu của NCT mình."),
    ("QT-03", "Computations", "Gói còn hiệu lực = subscriptions ACTIVE và startDate ≤ bây giờ < endDate; loại gói hiện tại = loại của gói đó. Không lưu số ngày còn lại — tính khi đọc."),
    ("QT-04", "Constraints", "Cộng dồn: mua khi còn hiệu lực chỉ được cùng loại (SUBSCRIPTION_TIER_CONFLICT); bản mới bắt đầu từ endDate muộn nhất của bản đang / sắp hiệu lực."),
    ("QT-05", "Action Enablers", "Gộp sự cố: NCT đang có sự cố NEW / IN_PROGRESS → phát hiện mới (bất kỳ nguồn) gắn vào sự cố đó, không tạo mới; vẫn báo CMS để nhân viên chú ý."),
    ("QT-06", "Facts", "Người xử lý sự cố = elders.assignedTo lúc tạo (có thể rỗng). Admin đổi phân công → sự cố đang mở chuyển sang người mới."),
    ("QT-07", "Constraints", "Chỉ điều nhân viên hiện trường ACTIVE và AVAILABLE; AVAILABLE → BUSY bằng một lệnh cập nhật có điều kiện (người trước thắng, người sau nhận RESPONDER_NOT_AVAILABLE). Mỗi sự cố tối đa 1 nhiệm vụ đang chạy."),
    ("QT-08", "Action Enablers", "Nhiệm vụ: ASSIGNED → HANDLING → COMPLETED (chỉ nhân viên của nhiệm vụ, đúng thứ tự); ASSIGNED / HANDLING → CANCELLED (nhân viên theo dõi hủy hoặc người thân tự xử lý). COMPLETED / CANCELLED → nhân viên về AVAILABLE; COMPLETED → sự cố CLOSED RESCUED."),
    ("QT-09", "Constraints", "Sự cố: NEW → IN_PROGRESS → CLOSED; kết quả NO_ACTION, RESCUED, EXTERNAL, FAMILY_HANDLED. Đóng NO_ACTION / EXTERNAL khi còn nhiệm vụ đang chạy → INCIDENT_HAS_ACTIVE_MISSION. Sự cố CLOSED không sửa được."),
    ("QT-10", "Inferences", "Camera theo trạng thái dịch vụ AI báo; vòng tay / máy NCT OFFLINE khi lastSeenAt cũ hơn CFG-05 (tính khi đọc); lần đầu chuyển OFFLINE → DEVICE_OFFLINE (vòng kiểm 60 giây)."),
    ("QT-11", "Constraints", "Không có gói còn hiệu lực: AI không phân tích camera, SOS chỉ báo người thân (SOS_NO_PLAN), không nhận nhịp tim. Nhịp tim và vòng tay cần gói Advanced."),
    ("QT-12", "Constraints", "Xóa hồ sơ NCT chỉ khi không có gói còn hiệu lực và không có sự cố mở; gỡ máy NCT, trả vòng tay về kho, xóa camera và hồ sơ y tế; hồ sơ chuyển DELETED."),
    ("QT-13", "Action Enablers", "Admin đặt lại mật khẩu → mật khẩu tạm 12 ký tự hiện một lần, cờ mustChangePassword; mọi API trừ đổi mật khẩu / đăng xuất trả PASSWORD_CHANGE_REQUIRED tới khi đổi."),
    ("QT-14", "Action Enablers", "Khóa tài khoản / đổi mật khẩu → mọi phiên cũ hết hiệu lực ngay (tăng tokenVersion). Khóa nhân viên theo dõi đang được giao NCT → NCT hiện ở \"cần phân công lại\"."),
    ("QT-15", "Constraints", "Push không chứa dữ liệu sức khỏe / cá nhân, chỉ loại + mã bản ghi; nội dung lấy qua API có phân quyền."),
    ("QT-16", "Constraints", "Media (ảnh / clip sự cố, tệp hồ sơ y tế) lưu Cloudinary chế độ authenticated; API chỉ trả URL có chữ ký hạn CFG-15 cho người có quyền."),
    ("QT-17", "Action Enablers", "Phản hồi của người thân khi sự cố chưa đóng: \"Tôi tự xử lý được\" (SELF_HANDLE) hoặc \"Cần trung tâm hỗ trợ\" (NEED_HELP); đổi được NEED_HELP → SELF_HANDLE, không đổi ngược. SELF_HANDLE → hủy nhiệm vụ đang chạy (báo nhân viên hiện trường) và đóng sự cố FAMILY_HANDLED. Nhân viên không phải chờ phản hồi để điều người."),
    ("V-PHONE", "Constraints", "Số điện thoại 10 chữ số, regex ^0(3|5|7|8|9)[0-9]{8}$; bỏ khoảng trắng; +84 → 0."),
    ("V-PASS", "Constraints", "Mật khẩu 8–32 ký tự, ít nhất 1 chữ và 1 số."),
    ("V-NAME", "Constraints", "Họ tên 2–100 ký tự; chữ cái tiếng Việt và khoảng trắng; trim."),
    ("V-DOB", "Constraints", "Ngày sinh hợp lệ, không ở tương lai; NCT tuổi 50–120."),
    ("V-TEXT", "Constraints", "Văn bản tự do ≤ 1000 ký tự; trim; chỉ khoảng trắng coi là rỗng."),
    ("V-FILE", "Constraints", "Tệp hồ sơ y tế JPG / PNG / PDF ≤ 5 MB."),
    ("V-RTSP", "Constraints", "Địa chỉ camera bắt đầu rtsp://, ≤ 300 ký tự."),
    ("V-MONEY", "Constraints", "Số tiền VND là số nguyên 1.000–100.000.000."),
    ("V-TOTP", "Constraints", "Mã TOTP gồm 6 chữ số."),
]
CFG_INTRO = ("Hệ thống không có màn hình cấu hình (D-41): các giá trị dưới đây là hằng số trong backend/src/config/constants.js "
             "(và tương ứng trong app / dịch vụ AI); đổi bằng cách sửa file và khởi động lại. Giá gói do Admin đặt ở C11, không phải CFG.")
CFG_HEAD = ("ID", "Parameter", "Value", "Used in")
CFG = [
    ("CFG-01", "Hạn mã QR gắn máy", "5 phút", "UC-12"),
    ("CFG-02", "Ngưỡng nhịp tim thấp / cao", "< 45 / > 130 lần/phút", "UC-31"),
    ("CFG-03", "Thời gian ngoài ngưỡng liên tục để cảnh báo", "2 phút", "UC-31"),
    ("CFG-04", "Chu kỳ máy NCT gửi nhịp tim", "10 giây", "UC-31, UC-42"),
    ("CFG-05", "Coi vòng tay / máy NCT mất kết nối sau", "2 phút không có dữ liệu", "UC-33"),
    ("CFG-06", "Pin vòng tay yếu", "< 20 %", "UC-33"),
    ("CFG-07", "AI: độ tin cậy ngã tối thiểu / thời gian nằm tối thiểu", "0,6 / 10 giây", "UC-30"),
    ("CFG-08", "Giữ dữ liệu nhịp tim", "30 ngày (TTL)", "UC-31"),
    ("CFG-09", "Hạn đơn thanh toán chờ IPN", "15 phút", "UC-21"),
    ("CFG-10", "Sai mật khẩu liên tiếp / thời gian khóa tạm", "5 lần / 15 phút", "UC-02"),
    ("CFG-11", "Phiên xem trực tiếp tối đa", "5 phút", "UC-41"),
    ("CFG-12", "Thời gian giữ nút SOS", "3 giây", "UC-32"),
    ("CFG-13", "Hạn phiên đăng nhập", "App 30 ngày · CMS 12 giờ", "UC-02"),
    ("CFG-14", "Số camera tối đa / NCT", "4", "UC-13"),
    ("CFG-15", "Hạn URL media có chữ ký", "1 giờ", "UC-30, UC-11"),
]
NFR_INTRO = ("Quy mô tham chiếu (demo — D-07): 20 NCT, 20 người thân, 3 nhân viên theo dõi, 3 nhân viên hiện trường, 2 Admin, "
             "4 camera đồng thời, 3 vòng tay.")
NFR = [
    ("NFR-01", "Độ trễ cảnh báo", "Phát hiện (ngã camera xong CFG-07 / SOS gửi / nhịp tim đủ CFG-03) → cảnh báo hiện ở CMS ≤ 15 giây (P95).", "BR-11..13, BR-16"),
    ("NFR-02", "Độ trễ nhiệm vụ & thông báo", "Điều người → push tới nhân viên hiện trường ≤ 10 giây; cập nhật trạng thái → C07 ≤ 3 giây; thông báo người thân ≤ 15 giây.", "BR-17, BR-20, BR-21"),
    ("NFR-03", "Nhịp tim realtime", "Vòng đo → hiện trên F14 / C04 / C05 ≤ 15 giây.", "BR-12, BR-15"),
    ("NFR-04", "Năng lực AI", "≥ 5 khung hình/giây/camera, 4 camera đồng thời trên một máy.", "BR-11"),
    ("NFR-05", "Độ chính xác ngã camera", "Recall ≥ 90 % (dữ liệu công khai + ≥ 30 video dựng cảnh); báo nhầm ≤ 1 lần/camera/ngày.", "BR-11"),
    ("NFR-06", "Pin", "Máy NCT (BLE + gửi dữ liệu) ≤ 20 % pin / 24 giờ; vòng tay ≥ 3 ngày / lần sạc.", "BR-08, BR-12"),
    ("NFR-07", "Thanh toán", "IPN phản hồi cổng ≤ 5 giây; idempotent 100 %; 0 lần kích hoạt khi chưa có IPN hợp lệ; khóa bí mật cổng chỉ ở biến môi trường backend.", "BR-10"),
    ("NFR-08", "Hiệu năng", "API P95 < 500 ms với 30 người dùng đồng thời; sự kiện Socket.IO tới CMS ≤ 2 giây.", "—"),
    ("NFR-09", "Đồng thời", "Điều nhân viên hiện trường và IPN đồng thời không tạo trùng (QT-07, UC-22) — kiểm thử 10 yêu cầu song song.", "BR-10, BR-17"),
    ("NFR-10", "Sẵn sàng", "Backend, AI, MediaMTX tự khởi động lại khi lỗi; dịch vụ nền máy NCT tự chạy lại sau khởi động máy.", "BR-11, BR-12"),
    ("NFR-11", "Bảo mật truyền tải", "HTTPS (TLS ≥ 1.2) và WSS cho mọi kết nối ngoài; API không xác thực chỉ có: đăng ký, đăng nhập, gắn máy bằng mã QR, IPN (xác thực bằng chữ ký).", "Ràng buộc"),
    ("NFR-12", "Xác thực", "Mật khẩu băm argon2id; JWT có hạn CFG-13, thu hồi bằng tokenVersion; máy NCT bằng khóa thiết bị (lưu băm); Admin bắt buộc TOTP.", "BR-02"),
    ("NFR-13", "Bảo mật lưu trữ", "Mã hóa khi lưu: địa chỉ RTSP camera, nội dung hồ sơ y tế, TOTP secret; media Cloudinary authenticated + URL có chữ ký (QT-16).", "Ràng buộc"),
    ("NFR-14", "Phân quyền", "Mọi API kiểm tra vai trò và quan hệ dữ liệu ở server (QT-02); sai → FORBIDDEN.", "BR-15, BR-22"),
    ("NFR-15", "Lập trình an toàn", "Checklist ST.TIM.ITC.16; không bí mật trong mã nguồn / APK; không log PII / dữ liệu sức khỏe; giới hạn tần suất đăng nhập, đăng ký, gắn máy.", "Ràng buộc"),
    ("NFR-16", "Quyền riêng tư", "Nhịp tim tự xóa sau CFG-08; nhân viên chỉ xem NCT được giao; Admin không xem dữ liệu sức khỏe; dữ liệu không dùng huấn luyện mô hình.", "BR-15"),
    ("NFR-17", "Khả dụng", "Chế độ NCT: 4 màn, chữ ≥ 24sp, nút ≥ 96dp, tương phản ≥ 7:1, giọng nói tiếng Việt. App người thân / hiện trường: chữ ≥ 14sp, tương phản ≥ 4,5:1. CMS ≥ 1366 px.", "BR-13"),
    ("NFR-18", "Tương thích", "Android minSdk 26; thử Samsung, Xiaomi, Oppo; CMS trên Chrome / Edge mới nhất.", "—"),
    ("NFR-19", "Sao lưu & log", "Sao lưu CSDL hằng ngày giữ 7 bản; log kỹ thuật không chứa PII, giữ 30 ngày.", "—"),
    ("NFR-20", "Dễ giải thích", "Mỗi luồng nghiệp vụ đọc được theo thứ tự route → controller → service → model; không quá 1 lớp trừu tượng; phần FCM ≤ 1 file.", "D-50"),
]
GLOSS = [
    ("NCT", "Người cao tuổi — không có tài khoản; dùng app ở Chế độ NCT trên điện thoại đã gắn."),
    ("Người thân", "Tài khoản FAMILY tự đăng ký; quản lý NCT do mình tạo (1 người thân – N NCT; mỗi NCT 1 người thân)."),
    ("Nhân viên theo dõi", "Tài khoản MONITOR trên Web CMS do Admin tạo; theo dõi và xử lý sự cố của NCT được giao."),
    ("Nhân viên hiện trường", "Tài khoản RESPONDER trên app do Admin tạo; nhận và thực hiện nhiệm vụ cứu hộ."),
    ("Admin", "Tài khoản ADMIN trên Web CMS; đăng nhập có TOTP; quản trị tài khoản, gói, thiết bị, phân công, thống kê."),
    ("Khách", "Người chưa đăng nhập trên app; chỉ đăng ký / đăng nhập."),
    ("Chế độ NCT / người thân / nhân viên hiện trường", "Ba chế độ của cùng một app Android (1 APK): máy đã gắn → Chế độ NCT (E01–E04); đăng nhập FAMILY → Chế độ người thân (F01–F20); đăng nhập RESPONDER → Chế độ nhân viên hiện trường (R01–R03)."),
    ("Máy NCT", "Điện thoại Android đã gắn vào hồ sơ NCT bằng QR (UC-12); xác thực bằng khóa thiết bị (X-Device-Key)."),
    ("Mã QR gắn máy", "Mã dùng 1 lần, hạn CFG-01, hiện trên app người thân (F07) để máy NCT quét."),
    ("Gói Basic / Advanced", "Gói trả phí: Basic = camera + SOS, trung tâm xử lý; Advanced = Basic + vòng tay, nhịp tim (D-42)."),
    ("Đăng ký gói", "Bản ghi subscriptions của 1 NCT; còn hiệu lực khi đã thanh toán và startDate ≤ bây giờ < endDate (QT-03)."),
    ("IPN", "Instant Payment Notification — cổng thanh toán gọi server-to-server báo kết quả; chỉ IPN hợp lệ mới kích hoạt gói."),
    ("Sự cố", "Bản ghi incidents do camera AI, nhịp tim, SOS hoặc nhân viên tạo; NEW → IN_PROGRESS → CLOSED."),
    ("Nhiệm vụ cứu hộ", "Bản ghi rescue_missions giao 1 nhân viên hiện trường cho 1 sự cố; ASSIGNED → HANDLING → COMPLETED hoặc CANCELLED."),
    ("Phản hồi người thân", "\"Tôi tự xử lý được\" hoặc \"Cần trung tâm hỗ trợ\" trên F19 (QT-17)."),
    ("Gọi xe bên ngoài", "Nhân viên theo dõi ghi nhận đã gọi 115 / bệnh viện / đơn vị khác; sự cố đóng với kết quả EXTERNAL."),
    ("Media", "Ảnh / clip của sự cố, tệp hồ sơ y tế — lưu trên Cloudinary."),
    ("RTSP / HLS", "RTSP: giao thức luồng của camera IP; HLS: định dạng phát trên app / CMS do MediaMTX chuyển đổi."),
    ("TOTP", "Mã 6 số đổi mỗi 30 giây từ ứng dụng xác thực; bước thứ hai khi Admin đăng nhập."),
    ("FCM", "Firebase Cloud Messaging — dịch vụ push tới điện thoại Android."),
    ("BLE", "Bluetooth Low Energy — kết nối vòng tay với máy NCT."),
    ("CFG-xx", "Hằng số hệ thống (mục 4)."),
    ("QT-xx / V-xx", "Quy tắc nghiệp vụ dùng chung / quy tắc kiểm tra dữ liệu (mục 3)."),
    ("UC-xx / FR-xx", "Use case của RDS / yêu cầu chức năng của SRS; cùng số."),
]
DEC_INTRO = ("Quyết định đã chốt với chủ dự án (BRD v2.1 §9): các quyết định cũ còn hiệu lực và D-39..D-55 của CR-03. "
             "Các quyết định D-16, D-21..D-24, D-26, D-28..D-38 đã bị thay thế.")
DEC = [
    ("D-01", "Camera giám sát là camera IP hỗ trợ RTSP."),
    ("D-04", "Chỉ làm ứng dụng Android."),
    ("D-05", "Không SMS, không phát sinh chi phí viễn thông."),
    ("D-07", "Sản phẩm ở quy mô demo đồ án."),
    ("D-08", "Làm đủ mọi yêu cầu nghiệp vụ (BR) trong phạm vi."),
    ("D-25", "Thanh toán VNPay / MoMo sandbox; chỉ kích hoạt gói khi IPN hợp lệ; mua thêm thì cộng dồn."),
    ("D-27", "Vòng tay kết nối BLE qua điện thoại NCT."),
    ("D-39", "Nguồn phạm vi CR-03 là bản RDS Google Docs của nhóm (6 sơ đồ UC theo actor, Context Diagram, 2 Business Process, ERD mới nhất); tính năng CR-02 không có trong RDS bị bỏ."),
    ("D-40", "12 actor: NCT, Người thân, Nhân viên theo dõi, Nhân viên hiện trường, Admin, Khách, Dịch vụ AI, Vòng tay, Cổng thanh toán, Cloudinary, Camera IP, FCM."),
    ("D-41", "Bỏ: \"Tôi ổn\", ngã qua điện thoại, chuông lặp người thân, chuyên viên y tế, báo cáo tuần, chăm sóc tại nhà, ca trực, leo thang, danh mục, cấu hình, nhật ký truy cập."),
    ("D-42", "Gói Basic (camera + SOS, trung tâm xử lý) và Advanced (+ vòng tay, nhịp tim) — đều trả phí, không gói miễn phí."),
    ("D-43", "Gắn máy NCT: QR hiện trên app người thân, điện thoại NCT quét (theo BP 1.2.1)."),
    ("D-44", "Nhân viên theo dõi xem trực tiếp camera của NCT được giao bất cứ lúc nào; căn cứ là đồng ý camera khi mua gói."),
    ("D-45", "Nhân viên hiện trường có tài khoản (Admin tạo), dùng cùng app Android (chế độ thứ 3), nhận nhiệm vụ qua push."),
    ("D-46", "Không OTP khi đăng ký (bỏ Firebase Phone Auth); bỏ VerifyOTP khỏi sơ đồ UC Khách."),
    ("D-47", "Admin đăng nhập CMS cần mã TOTP."),
    ("D-48", "Người thân – NCT quan hệ 1–N theo ERD (Manages): mỗi NCT 1 người thân quản lý."),
    ("D-49", "Hồ sơ y tế do người thân nhập, nhân viên theo dõi xem; nhiều bản ghi / NCT; tệp đính kèm lưu Cloudinary."),
    ("D-50", "Giữ FCM nhưng code tối giản: một hàm gửi, message chỉ chứa loại và mã bản ghi."),
    ("D-51", "Cảnh báo tới nhân viên theo dõi được giao; NCT chưa phân công → mọi nhân viên theo dõi; Admin đổi người phụ trách khi cần; không leo thang tự động."),
    ("D-52", "SOS chỉ gửi cảnh báo kèm GPS, máy NCT không tự gọi điện; nhân viên gọi lại NCT."),
    ("D-53", "Người thân nhận thông báo sự cố, chọn \"Tôi tự xử lý được\" (đóng sự cố, hủy nhiệm vụ nếu có) hoặc \"Cần trung tâm hỗ trợ\"; nhân viên không phải chờ câu trả lời; người thân hủy được cả khi đã điều người — nhân viên hiện trường nhận thông báo hủy ngay."),
    ("D-54", "Bước nhiệm vụ cứu hộ theo swimlane: Nhận → Đang xử lý → Hoàn tất (ASSIGNED → HANDLING → COMPLETED)."),
    ("D-55", "Khi gọi xe ngoài chỉ gửi thông báo hoàn tất; kết quả hiện trong chi tiết sự cố."),
]


def text_of(b): return "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", b))
T = r'(<w:t xml:space="preserve">)[^<]*(</w:t>)'


def main():
    if not os.path.exists(BACKUP): shutil.copyfile(DOCX, BACKUP)
    zin = zipfile.ZipFile(BACKUP)
    files = {k: zin.read(k) for k in zin.namelist()}
    x = files["word/document.xml"].decode("utf8")
    used = set(re.findall(r'w14:paraId="([0-9A-F]{8})"', x))
    rnd = random.Random(61)

    def pid(m):
        while True:
            v = "%08X" % rnd.randrange(1, 0x7FFFFFFF)
            if v not in used: used.add(v); return f'w14:paraId="{v}"'

    def put(xml, *vals):
        n = len(re.findall(T, xml)); assert len(vals) <= n, (vals, n)
        vals = list(vals) + [""] * (n - len(vals)); it = iter(vals)
        return re.sub(T, lambda m: m.group(1) + escape(next(it), quote=False) + m.group(2), xml)

    blocks = list(re.finditer(r"<w:p[ >].*?</w:p>|<w:p/>|<w:tbl>.*?</w:tbl>", x, flags=re.S))
    bt = [m.group() for m in blocks]
    i0 = next(i for i, b in enumerate(bt) if text_of(b) == "IV. Appendix")
    reg = bt[i0 + 1:]
    h = lambda s: next(b for b in reg if text_of(b) == s.replace("&", "&amp;"))
    sw = lambda s: next(b for b in reg if text_of(b).startswith(s))
    tb = lambda s: next(b for b in reg if b.startswith("<w:tbl>") and text_of(b).startswith(s))
    p_id, p_lim, p_bul, p_txt = sw("A-01:"), sw("Các tính năng"), sw("Chẩn đoán"), sw("Các giới hạn đã biết")
    p_empty = bt[i0 + 1 + reg.index(tb("IDCategoryRule")) + 1]
    assert not text_of(p_empty)

    def table(tmpl, rows, head=None):
        trs = re.findall(r"<w:tr[ >].*?</w:tr>", tmpl, flags=re.S)
        return tmpl[:tmpl.index("<w:tr")] + (put(trs[0], *head) if head else trs[0]) + \
            "".join(put(trs[1], *r) for r in rows) + "</w:tbl>"

    out = [h("1. Assumptions & Dependencies")] + [put(p_id, f"{a}:", b) for a, b in ASSUME + DEPEND]
    out += [h("2. Limitations & Exclusions"), put(p_lim, *LIM_INTRO)] + [put(p_bul, s) for s in EXCLUDE]
    out += [put(p_txt, LIM2_INTRO)] + [put(p_bul, s) for s in LIMITS]
    out += [h("3. Business Rules"), put(p_txt, BR_INTRO), table(tb("IDCategoryRule"), QT), p_empty]
    out += [h("4. Configurable Parameters"), put(p_txt, CFG_INTRO), table(tb("IDParameter"), CFG, CFG_HEAD), p_empty]
    out += [h("5. Non-functional Requirements"), put(p_txt, NFR_INTRO), table(tb("IDCategoryRequirement"), NFR), p_empty]
    out += [h("6. Glossary"), table(tb("TermDefinition"), GLOSS), p_empty]
    out += [h("7. Key Decisions"), put(p_txt, DEC_INTRO), table(tb("IDDecision"), DEC)]
    tail = bt[-1] if not text_of(bt[-1]) and "<w:sectPr" not in bt[-1] else ""
    new = re.sub(r'w14:paraId="[0-9A-F]{8}"', pid, "".join(out))
    x = x[:blocks[i0 + 1].start()] + new + x[blocks[-1].end():] if not tail else \
        x[:blocks[i0 + 1].start()] + new + x[blocks[-1].start():]
    files["word/document.xml"] = x.encode("utf8")
    with zipfile.ZipFile(DOCX, "w", zipfile.ZIP_DEFLATED) as zo:
        for k in zin.namelist(): zo.writestr(k, files[k])
    print(f"IV: {len(ASSUME)} A, {len(DEPEND)} DE, {len(EXCLUDE)}+{len(LIMITS)} giới hạn, {len(QT)} BR, {len(CFG)} CFG, "
          f"{len(NFR)} NFR, {len(GLOSS)} thuật ngữ, {len(DEC)} quyết định")


if __name__ == "__main__":
    main()
