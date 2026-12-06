"""RDS – I. Overview (1. User Requirements, 2. Overall Functionalities) cho ElderCare (phạm vi CR-02, v1.0).
Đọc: shared/usecases.json (54 UC), shared/screens.json (52 màn) — KHÔNG ghi đè các file này.
Tạo: diagrams/uc_*.png|svg|drawio, diagrams/flow_*.png|svg|drawio, parts/rds_1_overview.docx.
Chạy: python -I -X utf8 build_rds_overview.py   (idempotent)"""
import sys; sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/kit")
import glob, json, math, os
import docxkit as K
from drawkit import Canvas, Node, text_w, wrap

ROOT = r"D:/duAnCaNhan/ElderCare/docs/swp391"
DIA = ROOT + "/diagrams"
PROBLEMS = []

UCS = json.load(open(ROOT + "/shared/usecases.json", encoding="utf-8"))
SCRS = json.load(open(ROOT + "/shared/screens.json", encoding="utf-8"))
UCN = {u["id"][3:]: u["name"] for u in UCS}
SCN = {s["code"]: s["name"] for s in SCRS}

R_NCT, R_NT = "NCT", "Người thân"
R_NV, R_CV, R_AD = "Nhân viên theo dõi", "Chuyên viên y tế", "Admin"
A_AI, A_BAND = "Dịch vụ AI phát hiện ngã", "Vòng tay ElderCare"
A_PAY, A_JOB = "Cổng thanh toán (VNPay, MoMo)", "Bộ hẹn giờ (jobs)"

# ---------------- 1.1 Actors ----------------
ACTORS = [
    (R_NCT, "Người cao tuổi được theo dõi, không có tài khoản. Dùng app ElderCare ở Chế độ NCT trên điện thoại đã gắn bằng QR: "
     "đồng ý sử dụng, giữ nút SOS, bấm \"TÔI ỔN\", mang điện thoại theo người để phát hiện ngã; gói Premium đeo thêm Vòng tay ElderCare. "
     "Không có ô nhập liệu, chữ to, có giọng nói tiếng Việt."),
    (R_NT, "Tài khoản SĐT + mật khẩu tự đăng ký, dùng Chế độ người thân của cùng app. Mọi người thân của một NCT ngang quyền: tạo hồ sơ, "
     "gắn máy NCT, quản lý camera và liên hệ SOS, mua / gia hạn Premium, nhận báo động (Free; Premium khi leo thang) hoặc theo dõi "
     "tiến trình ca sự cố (Premium), xem chỉ số, hồ sơ sức khỏe, báo cáo tuần, đặt lịch chăm sóc tại nhà."),
    (R_NV, "Tài khoản Web CMS vai trò STAFF do Admin tạo. Bật \"Đang trực\", theo dõi bảng realtime NCT Premium, nhận và xử lý ca sự cố "
     "từ hàng chờ chung, điều đội hiện trường, xem camera trực tiếp khi đang xử lý ca mở, xếp lịch và ghi kết quả chăm sóc tại nhà."),
    (R_CV, "Tài khoản Web CMS vai trò SPECIALIST do Admin tạo. Nhận xét và phát hành báo cáo sức khỏe tuần của NCT mình phụ trách, "
     "tư vấn khi nhân viên nhờ trong ca sự cố, cùng người thân quản lý hồ sơ sức khỏe; không xem camera trực tiếp."),
    (R_AD, "Tài khoản Web CMS vai trò ADMIN: quản lý nhân sự 3 vai trò, người dùng và hồ sơ NCT (chỉ metadata), phân công phụ trách, "
     "gói cước & giao dịch, kho vòng tay & thiết bị, đội hiện trường, danh mục, cấu hình CFG-01..31, báo cáo, nhật ký truy cập; "
     "xem hàng chờ ca và nhận cảnh báo leo thang."),
    (A_AI, "Dịch vụ nội bộ (Python, YOLO26-pose) đọc luồng RTSP của từng camera IP, phát hiện ngã, gửi ảnh + clip 10 giây, "
     "trạng thái luồng và heartbeat cho backend qua REST nội bộ."),
    (A_BAND, "Thiết bị tự chế (nRF52840 SuperMini + MAX30102 + MPU6050) cấp kèm gói Premium; gửi nhịp tim, SpO2, trạng thái đeo, "
     "phút vận động, pin và cờ ngã qua Bluetooth LE (GATT) tới điện thoại NCT."),
    (A_PAY, "Hệ thống ngoài (sandbox ở bản demo): người thân được chuyển hướng tới để thanh toán; cổng gửi IPN server-to-server. "
     "Hệ thống chỉ mở khóa khi IPN đúng chữ ký và đúng số tiền."),
    (A_JOB, "Tác nhân thời gian (module jobs của backend): hết đếm ngược \"Tôi ổn\", lặp chuông, leo thang ca, kiểm tra camera / vòng tay / "
     "dịch vụ AI, nhắc và hết hạn Premium, hết hạn đơn thanh toán, sinh và tự phát hành báo cáo tuần, tổng hợp chỉ số, xóa dữ liệu hết hạn."),
]

# ---------------- 1.2 Use case descriptions (UC-xx = FR-xx, tên lấy từ shared/usecases.json) ----------------
DESC = {
    "01": "Khách chọn \"Đăng ký\" ở F01, nhập họ tên, SĐT, mật khẩu và tick đủ 3 điều khoản (gồm tuyên bố không chẩn đoán, không thay thế 115) → tài khoản ACTIVE, lưu bản ghi đồng ý, tự đăng nhập rồi kiểm tra sẵn sàng. Không OTP ở bản demo.",
    "02": "Từ E01 / E04 bấm \"Đăng nhập người thân\" → F01 nhập SĐT + mật khẩu → Chế độ người thân (F05); khóa tạm sau CFG-22 lần sai. Đăng xuất ở F29 về Chế độ NCT (E01 hoặc E04). Trên máy NCT đã gắn, dịch vụ nền vẫn chạy và phiên tự thoát sau 10 phút không thao tác.",
    "03": "Đổi mật khẩu (hiện tại + mới + nhập lại) trên app hoặc CMS. Quên mật khẩu: không OTP — Admin xác minh qua điện thoại rồi đặt lại, cấp mật khẩu tạm hiển thị một lần, buộc đổi ở lần đăng nhập sau.",
    "04": "Người thân nhập thông tin NCT (F06) rồi quét mã QR hoặc nhập mã 8 ký tự hiện trên máy NCT chưa gắn (E01, hiệu lực CFG-21 phút); máy NCT nhận khóa thiết bị, NCT bấm \"TÔI ĐỒNG Ý\" (E02) → hồ sơ ACTIVE gói Free, người tạo được liên kết.",
    "05": "Mọi người thân ngang quyền: tạo mã mời / QR, xem danh sách, gỡ người thân khác hoặc tự rời (người thân cuối cùng không rời được); người được mời nhập mã ở F08 để liên kết.",
    "06": "Quản lý danh sách liên hệ SOS có thứ tự (người thân trong app hoặc số ngoài app); liên hệ số 1 là liên hệ ưu tiên được máy NCT gọi khi SOS ở gói Free; đồng bộ xuống máy NCT để gọi được cả khi mất mạng.",
    "07": "Người thân xóa tài khoản (nhập mật khẩu) hoặc xóa hồ sơ NCT (khi không còn ca mở); dữ liệu chờ xóa CFG-24 ngày, khôi phục được, sau đó job PURGE xóa vĩnh viễn.",
    "08": "Kiểm tra quyền thông báo toàn màn hình, chạy nền, âm thanh (máy người thân) và gọi điện, vị trí, cảm biến, Bluetooth (máy NCT); gửi báo động THỬ tới máy mình hoặc máy NCT.",
    "09": "Giao diện tối giản E01–E07 cho NCT: chữ to, giọng nói, nút SOS lớn, trạng thái vòng tay, thẻ \"người hỗ trợ đang đến\", không ô nhập liệu. Người thân giữ bánh răng 3 giây + PIN để vào Cài đặt (kiểm tra quyền, kết nối vòng tay, thử báo động).",
    "10": "Thêm / sửa / xóa camera IP (RTSP), kiểm tra kết nối trả ảnh xem trước, xác nhận không đặt trong phòng tắm; tối đa 4 camera/NCT; mật khẩu camera lưu mã hóa; dịch vụ AI nhận danh sách mới ≤ 1 phút.",
    "11": "Dịch vụ AI phân tích luồng RTSP ≥ 5 khung hình/giây; độ tin cậy ≥ CFG-03 và nằm trên sàn ≥ CFG-04 giây → gửi ảnh + clip 10 giây, backend tạo sự kiện FALL/CAMERA ở COUNTDOWN (gộp nguồn trong CFG-05 phút).",
    "12": "Dịch vụ nền trên máy NCT đọc gia tốc kế: va đập > CFG-09 rồi gần như bất động CFG-10 giây → tạo sự kiện FALL/PHONE và mở \"Tôi ổn\"; áp dụng cả Free và Premium.",
    "13": "Máy NCT hiện E05 có chuông + giọng nói, đếm ngược CFG-01 giây (tính ở server); bấm \"TÔI ỔN\" → hủy. Hết giờ: Free → ALERTING và báo động người thân; Premium → tạo ca sự cố vào hàng chờ trung tâm.",
    "14": "Mất luồng ≥ CFG-06 phút → camera OFFLINE, NOTI mọi người thân rằng khu vực không được giám sát; có lại luồng → ONLINE + NOTI. NCT Premium: nhân viên thấy cảnh báo trên C02.",
    "15": "Người thân tạm dừng một / tất cả camera 30 phút – 4 giờ hoặc tới khi bật lại; hết giờ job PAUSE_RESUME tự bật lại + NOTI. SOS, ngã điện thoại và vòng tay vẫn hoạt động.",
    "16": "Người thân xem trực tiếp tối đa 5 phút/phiên khi bật \"Cho phép xem\" hoặc khi có sự kiện / ca mở; nhân viên chỉ xem khi đang xử lý ca mở của NCT Premium; máy NCT hiện \"Đang có người xem camera\"; mỗi phiên ghi nhật ký.",
    "20": "NCT giữ nút SOS 3 giây → gọi điện bằng SIM (Free: liên hệ ưu tiên; Premium: tổng đài trực CFG-19), lấy GPS, tạo sự kiện SOS (Free ALERTING; Premium tạo ca); hủy được trong CFG-08 giây nếu bấm nhầm; mất mạng vẫn gọi và gửi bù.",
    "21": "Sự kiện Free chuyển ALERTING hoặc ca Premium leo thang → gửi ALARM toàn màn hình đồng thời tới mọi người thân (vị trí, ảnh hoặc chỉ số); lặp mỗi CFG-02 phút tới khi có người xác nhận.",
    "22": "Gói Free: người nhận bấm \"TÔI ĐANG XỬ LÝ\" → ACKNOWLEDGED, dừng lặp, báo người thân khác và máy NCT; xử lý xong đóng sự kiện với 1 trong 6 kết quả + ghi chú → RESOLVED. Người tới trước là người xác nhận.",
    "23": "Danh sách sự kiện (lọc loại, trạng thái, kết quả, ngày) và chi tiết: dòng thời gian, nguồn gộp, người xác nhận, thời gian phản hồi, ảnh/clip, chỉ số lúc sự kiện. CMS: nhân viên / chuyên viên xem theo quyền phụ trách; Admin chỉ metadata.",
    "24": "Biểu đồ thống kê sự cố 7 / 30 / 90 ngày (hoặc ≤ 365 ngày): số sự kiện theo loại, ngã theo nguồn, phân bố theo khung giờ, tỷ lệ báo nhầm; cả hai gói.",
    "30": "Xem bảng so sánh Free / Premium, gói hiện tại và hạn, các gói 1 / 6 / 12 tháng đang bán; nút \"Nâng cấp Premium\" / \"Gia hạn\" sang thanh toán.",
    "31": "Tạo đơn (mua / gia hạn Premium hoặc mua lượt chăm sóc thêm), chuyển sang VNPay / MoMo; chỉ ghi PAID khi nhận IPN đúng chữ ký, đúng số tiền (xử lý idempotent); quá CFG-31 phút chưa trả → EXPIRED.",
    "32": "Sau IPN hợp lệ: kích hoạt Premium hoặc cộng dồn hạn, tạo việc chờ cấp vòng tay và phân công cho Admin; nhắc gia hạn theo mốc CFG-20; hết hạn → về Free, giữ dữ liệu, gỡ phân công, đánh dấu thu hồi vòng tay.",
    "33": "Danh sách giao dịch của NCT (mục đích, số tiền, cổng, trạng thái, mã giao dịch cổng, trạng thái hoàn tiền) cho mọi người thân; Admin xem toàn bộ ở C09.",
    "40": "Admin nhập kho và gán vòng tay (mã thiết bị) cho NCT Premium; người thân vào Cài đặt có PIN trên máy NCT (E07), quét BLE, chọn vòng có deviceCode khớp → PAIRED; máy NCT ghi CFG-09/10 xuống vòng mỗi lần kết nối.",
    "41": "Dịch vụ nền máy NCT nhận nhịp tim, SpO2, trạng thái đeo, phút vận động qua BLE, gửi lô theo phút (đệm 24 giờ khi mất mạng) và mẫu mới nhất mỗi 5 giây khi có người đang xem; người thân, nhân viên, chuyên viên xem realtime và biểu đồ.",
    "42": "Máy NCT đánh giá ngưỡng chung CFG-11..13 (nhịp tim, SpO2 ngoài ngưỡng liên tục) và nhận cờ ngã từ vòng tay → tạo sự kiện VITALS hoặc FALL/BAND, mở \"Tôi ổn\"; không phản hồi → ca sự cố.",
    "43": "Vòng mất kết nối / không đeo quá CFG-15 phút hoặc pin dưới CFG-16 → NOTI người thân, cập nhật E04 và C02; có lại → báo hoạt động lại. Job BAND_CHECK phát hiện máy NCT ngừng gửi dữ liệu.",
    "50": "Nhân viên bật / tắt \"Đang trực\" (không tắt được khi còn ca đang xử lý); bảng theo dõi realtime thẻ NCT Premium (chỉ số, vòng tay, máy NCT, camera, badge ca mở), lọc \"Của tôi\"; Admin xem chỉ đọc.",
    "51": "Ca WAITING / ESCALATED vào hàng chờ chung, phát case.created ≤ 5 giây kèm âm báo cho nhân viên đang trực; bấm \"Nhận ca\" — người nhận trước thắng (CASE_TAKEN), ca → IN_PROGRESS; mỗi NCT tối đa 1 ca mở.",
    "52": "Nhân viên xử lý ca ở C04: gọi NCT / người thân, xem thẻ y tế, hồ sơ, chỉ số, ảnh/clip, camera trực tiếp; ghi tiến trình (người thân thấy hoặc nội bộ); đóng ca với 1 trong 6 kết quả + tóm tắt; người khác chỉ xem.",
    "53": "Nhân viên chọn đội RESPONSE (ưu tiên cùng khu vực), gọi điện ngoài hệ thống rồi ghi lượt điều đội; tự cập nhật CALLED → EN_ROUTE → ARRIVED → DONE (hoặc hủy có lý do); ca chuyển DISPATCHED / ON_SITE.",
    "54": "Nhân viên \"Nhờ chuyên viên\" kèm lời nhắn (mặc định chuyên viên phụ trách); chuyên viên mở C04 ở chế độ tư vấn, xem dữ liệu trong khi ca mở (không camera, không nhận / đóng ca), ghi tư vấn vào dòng tiến trình.",
    "55": "Ca WAITING quá CFG-18 phút chưa ai nhận → ESCALATED: đổ chuông lặp tới mọi người thân như gói Free và báo Admin; người thân \"TÔI ĐÃ BIẾT\" hoặc nhân viên nhận ca thì dừng chuông; ca vẫn chờ nhân viên xử lý.",
    "56": "Người thân xem realtime tiến trình ca (F16): chờ trung tâm → nhân viên xử lý → đã điều đội → đội đã tới → đã xong + kết quả, ghi chú không nội bộ, lượt điều đội; nút gọi NCT, gọi trung tâm, gọi 115, thẻ y tế, xem trực tiếp.",
    "60": "Hồ sơ sức khỏe NCT Premium (nhóm máu, bệnh nền, dị ứng, thuốc đang dùng dạng chữ, khả năng vận động, ghi chú khẩn cấp…): người thân và chuyên viên phụ trách sửa; nhân viên, chuyên viên đang tư vấn chỉ xem; Admin không xem.",
    "61": "Thẻ chỉ đọc tự tổng hợp (dị ứng chữ đỏ, nhóm máu, bệnh nền, thuốc, liên hệ SOS, tổng đài, chỉ số gần nhất), mở 1 chạm từ báo động, tiến trình ca, trang NCT và C04; lưu đệm mã hóa; chế độ hiển thị cho nhân viên cấp cứu.",
    "62": "Job WEEKLY_REPORT (CFG-30, mặc định Thứ Hai 07:00) sinh báo cáo DRAFT tuần trước cho NCT Premium: nhịp tim, SpO2, thời gian đeo, phút vận động, sự cố, số lần vượt ngưỡng; người thân xem bản đã phát hành; quá 72 giờ tự phát hành.",
    "63": "Chuyên viên phụ trách mở báo cáo chờ nhận xét (C06), viết nhận xét + khuyến nghị (tự lưu nháp), bấm \"Phát hành\" → PUBLISHED, người thân nhận NOTI; thấy bất thường thì tạo lượt chăm sóc tại nhà.",
    "70": "Người thân đặt từng lượt (ngày ≤ 60 ngày tới, trước ≥ CFG-28 giờ, buổi Sáng / Chiều, dịch vụ, ghi chú) → REQUESTED; trùng buổi bị từ chối; hết lượt miễn phí → mua lượt trả phí.",
    "71": "Nhân viên xem lượt REQUESTED ở C07, chọn đội CARE (ưu tiên cùng khu vực) và giờ đến trong buổi → SCHEDULED, NOTI người thân; đổi đội / giờ khi còn SCHEDULED.",
    "72": "Nhân viên cập nhật IN_PROGRESS → COMPLETED kèm kết quả; người thân hủy trước CFG-29 giờ (hoàn lượt miễn phí; lượt trả phí chờ Admin hoàn ngoài hệ thống), hủy muộn phải xác nhận mất lượt; nhân viên / chuyên viên tạo lượt (không trừ lượt) khi sự cố hoặc báo cáo bất thường.",
    "73": "Mỗi NCT Premium có CFG-27 lượt miễn phí / tháng; hết lượt → thanh toán lượt thêm theo giá dịch vụ qua VNPay / MoMo, lượt được tạo khi đơn PAID (lượt nháp gửi kèm đơn).",
    "80": "Nhân sự CMS đăng nhập bằng email + mật khẩu + mã TOTP (cả 3 vai trò), vào trang mặc định theo vai trò; Admin tạo tài khoản (mật khẩu tạm + QR TOTP), sửa, khóa / mở khóa (không khóa Admin cuối cùng, nhân viên còn ca đang xử lý).",
    "81": "Tra cứu người thân (khóa, mở khóa, đặt lại mật khẩu) và hồ sơ NCT dạng metadata (gói, hạn, máy NCT, vòng tay, người phụ trách); gỡ máy NCT, gỡ liên kết người thân.",
    "82": "Gán cho mỗi NCT Premium 1 nhân viên + 1 chuyên viên phụ trách (ACTIVE, đúng vai trò); hiệu lực ngay cho quyền dữ liệu, nhãn \"Của tôi\", báo cáo nháp; NOTI người thân.",
    "83": "Quản lý gói 1 / 6 / 12 tháng (tên, giá, mở / ngừng bán; đổi giá áp dụng cho đơn mới); tra cứu giao dịch và đăng ký gói; đánh dấu \"Đã hoàn\" cho lượt trả phí bị hủy.",
    "84": "Kho vòng tay (nhập, gán cho NCT, thu hồi, đưa lại kho, báo hỏng) và giám sát metadata camera (vô hiệu hóa / kích hoạt lại), máy NCT, dịch vụ AI — không xem giá trị chỉ số.",
    "85": "Khai báo đội hiện trường ngoài hệ thống: tên, SĐT, loại RESPONSE (xử lý sự cố) / CARE (chăm sóc tại nhà), khu vực, trạng thái; ngừng hoạt động thay cho xóa.",
    "86": "Quản lý danh mục dịch vụ chăm sóc (giá lượt thêm, thời lượng), lý do chi tiết kết quả ca (thuộc 6 mã kết quả cố định), khu vực, bệnh nền: thêm, sửa, ẩn / hiện.",
    "87": "Xem và sửa CFG-01..31 trong miền cho phép, bắt buộc lý do, lưu lịch sử, khôi phục mặc định; áp dụng cho sự kiện / ca / đơn phát sinh sau khi lưu, đồng bộ xuống máy NCT ≤ 5 phút.",
    "88": "Báo cáo theo khoảng ngày (≤ 365): người dùng, doanh thu theo cổng / mục đích, sự cố và ca (thời gian nhận, leo thang, điều đội, kết quả), chăm sóc tại nhà, thiết bị; xuất tệp không danh tính.",
    "89": "Hệ thống tự ghi (không sửa / xóa) mọi lần xem dữ liệu nhạy cảm, xem camera trực tiếp và thao tác quản trị; Admin tra cứu ở C16; người thân xem \"Ai đã xem hồ sơ\" của NCT.",
}
assert set(DESC) == set(UCN), set(DESC) ^ set(UCN)

APP = {"elder": "Chế độ NCT", "family": "Chế độ người thân", "cms": "Web CMS"}

# ---------------- 2.3 Screen authorization ----------------
def _scr(code): return f"{code} {SCN[code]}"

G0, GF, GP = "Chưa đăng nhập", "Người thân – NCT Free", "Người thân – NCT Premium"
FP = [GF, GP]
AUTH_TABLES = [
    ("Chế độ NCT (máy NCT, không đăng nhập)", [R_NCT, R_NT], [
        (_scr("E01"), [R_NCT, R_NT], 0), ("Quét QR / nhập mã từ máy người thân (F07)", [R_NT], 1), ("\"Đăng nhập người thân\"", [R_NT], 1),
        (_scr("E02"), [R_NCT], 0), ("Bấm \"TÔI ĐỒNG Ý\"", [R_NCT], 1),
        (_scr("E03"), [R_NT], 0),
        (_scr("E04"), [R_NCT], 0), ("Giữ SOS 3 giây", [R_NCT], 1), ("Giữ bánh răng 3 giây + nhập PIN", [R_NT], 1),
        ("\"Đăng nhập người thân\" (không cần PIN)", [R_NT], 1),
        (_scr("E05"), [R_NCT], 0), ("Bấm \"TÔI ỔN\" / \"Hủy SOS\"", [R_NCT], 1),
        (_scr("E06"), [R_NT], 0), (_scr("E07") + " (Premium)", [R_NT], 0),
    ]),
    ("Chế độ người thân", [G0, GF, GP], [
        (_scr("F01"), [G0], 0), (_scr("F02"), [G0], 0),
        (_scr("F03"), FP, 0), (_scr("F04"), FP, 0), (_scr("F05"), FP, 0), (_scr("F06"), FP, 0),
        (_scr("F07"), FP, 0), (_scr("F08"), FP, 0), (_scr("F09"), FP, 0),
        ("Chỉ số realtime, nhân viên / chuyên viên phụ trách", [GP], 1),
        (_scr("F10"), FP, 0), ("Mời / gỡ người thân khác, rời khỏi", FP, 1),
        (_scr("F11"), FP, 0), (_scr("F12"), FP, 0), ("Tạm dừng / bật lại giám sát", FP, 1),
        (_scr("F13"), FP, 0), (_scr("F14"), FP, 0),
        (_scr("F15"), FP, 0), ("Free: \"TÔI ĐANG XỬ LÝ\"", [GF], 1), ("Premium (ca leo thang): \"TÔI ĐÃ BIẾT\"", [GP], 1),
        (_scr("F16"), FP, 0), ("Đóng sự kiện (Free)", [GF], 1), ("Theo dõi tiến trình ca sự cố", [GP], 1),
        (_scr("F17"), FP, 0), (_scr("F18"), FP, 0), (_scr("F19"), FP, 0),
        (_scr("F20"), FP, 0), ("Mua lượt chăm sóc thêm", [GP], 1), (_scr("F21"), FP, 0),
        (_scr("F22"), [GP], 0), (_scr("F23"), [GP], 0), (_scr("F24"), [GP], 0), (_scr("F25"), [GP], 0),
        (_scr("F26"), [GP], 0), ("Hủy lượt chăm sóc", [GP], 1), (_scr("F27"), [GP], 0),
        (_scr("F28"), FP, 0), ("Cho phép xem trực tiếp, gỡ máy NCT, xóa hồ sơ, \"Ai đã xem hồ sơ\"", FP, 1),
        (_scr("F29"), FP, 0), ("Đăng xuất (về Chế độ NCT), xóa tài khoản", FP, 1),
    ]),
    ("Web CMS", [R_AD, R_NV, R_CV], [
        (_scr("C01"), [R_AD, R_NV, R_CV], 0),
        (_scr("C02"), [R_AD, R_NV], 0), ("Bật / tắt \"Đang trực\"", [R_NV], 1),
        (_scr("C03"), [R_AD, R_NV, R_CV], 0), ("Nhận ca", [R_NV], 1), ("Ca nhờ tư vấn (chỉ ca mình được nhờ)", [R_CV], 1),
        (_scr("C04"), [R_AD, R_NV, R_CV], 0), ("Ghi tiến trình, nhờ chuyên viên, điều đội, xem camera, đóng ca", [R_NV], 1),
        ("Ghi tư vấn (chế độ tư vấn)", [R_CV], 1), ("Tạo lượt chăm sóc tại nhà", [R_NV, R_CV], 1), ("Chỉ xem metadata ca", [R_AD], 1),
        (_scr("C05"), [R_NV, R_CV], 0), ("Sửa hồ sơ sức khỏe", [R_CV], 1),
        (_scr("C06"), [R_CV], 0), ("Nhận xét & phát hành báo cáo", [R_CV], 1),
        (_scr("C07"), [R_NV], 0), ("Xếp lịch, chọn người đi, ghi kết quả, hủy lượt", [R_NV], 1),
        (_scr("C08"), [R_AD], 0), ("Khóa / mở khóa, đặt lại mật khẩu, gỡ máy NCT, gỡ liên kết", [R_AD], 1),
        (_scr("C09"), [R_AD], 0), ("Đánh dấu đã hoàn tiền", [R_AD], 1),
        (_scr("C10"), [R_AD], 0), ("Gán / thu hồi vòng tay, vô hiệu hóa camera", [R_AD], 1),
        (_scr("C11"), [R_AD], 0), (_scr("C12"), [R_AD], 0), ("Thêm nhân sự, phân công phụ trách", [R_AD], 1),
        (_scr("C13"), [R_AD], 0), (_scr("C14"), [R_AD], 0), (_scr("C15"), [R_AD], 0), (_scr("C16"), [R_AD], 0),
    ]),
]

# ---------------- 2.4 Non-UI functions ----------------
F_DET, F_SOS, F_ALM, F_PAY = "Phát hiện sự cố", "SOS", "Báo động & sự kiện", "Gói Premium & thanh toán"
F_BAND, F_CTR, F_HLT, F_SHR = "Vòng tay & chỉ số", "Trung tâm theo dõi", "Sức khỏe", "Dùng chung"
NONUI = [
    (F_DET, "Dịch vụ AI phát hiện ngã", "Tiến trình Python + YOLO26-pose trên GPU đọc RTSP từng camera ≥ 5 khung hình/giây; ngã = độ tin cậy ≥ CFG-03 và nằm trên sàn ≥ CFG-04 giây; bộ đệm 10 giây chỉ trong RAM; gửi 1 ảnh + clip 10 giây qua POST /internal/fall-events."),
    (F_DET, "Đồng bộ camera & heartbeat AI", "AI đọc GET /internal/cameras mỗi 30 giây (camera đang giám sát, RTSP đã giải mã, CFG-03/04), gửi POST /internal/camera-status và POST /internal/heartbeat; chỉ trong mạng Docker nội bộ, xác thực token dịch vụ."),
    (F_DET, "Phát hiện ngã bằng điện thoại NCT", "Dịch vụ nền (foreground service) trên máy NCT đọc gia tốc kế liên tục: đỉnh gia tốc > CFG-09 rồi gần như bất động CFG-10 giây → POST /elder/events (FALL/PHONE) và mở E05."),
    (F_DET, "Tạo & gộp sự kiện", "Backend tạo SuKien ở COUNTDOWN; sự kiện ngã cùng NCT trong CFG-05 phút được gộp nguồn (CAMERA / PHONE / BAND); mỗi NCT tối đa 1 ca mở — sự kiện mới gắn vào dòng thời gian ca đó."),
    (F_DET, "Job COUNTDOWN_EXPIRE", "Đếm ngược \"Tôi ổn\" CFG-01 giây chạy ở server: hết giờ mà NCT chưa bấm → Free: ALERTING + ALARM; Premium: tạo ca sự cố WAITING (an toàn khi máy NCT tắt / mất mạng)."),
    (F_DET, "Job CAMERA_CHECK, AI_HEARTBEAT_CHECK, PAUSE_RESUME", "Mỗi phút: camera mất luồng ≥ CFG-06 → OFFLINE + NOTI; dịch vụ AI im > 2 phút → coi camera không được giám sát; hết thời gian tạm dừng → tự bật lại giám sát + NOTI."),
    (F_DET, "Xem trực tiếp qua MediaMTX", "MediaMTX chuyển RTSP → HLS theo yêu cầu; hook POST /internal/live-auth để backend kiểm tra token xem 5 phút và điều kiện (người thân có quyền; nhân viên đang xử lý ca mở); ghi nhật ký mỗi phiên."),
    (F_SOS, "Gọi điện SOS bằng SIM", "Máy NCT gọi Intent ACTION_CALL tới liên hệ ưu tiên (Free) hoặc tổng đài CFG-19 (Premium) lấy từ bản đệm GET /elder/me — không qua server, gọi được khi mất mạng; song song lấy GPS và POST /elder/sos."),
    (F_ALM, "Job ALARM_REPEAT", "Sự kiện Free ALERTING hoặc ca Premium ESCALATED: gửi lại ALARM tới người thân chưa xác nhận mỗi CFG-02 phút, không giới hạn số lần; dừng khi có người xác nhận / nhân viên nhận ca."),
    (F_ALM, "Xác nhận nguyên tử", "Xác nhận sự kiện / nhận ca bằng findOneAndUpdate có điều kiện trạng thái — người tới server trước thắng (CASE_TAKEN cho người sau)."),
    (F_PAY, "Xử lý IPN VNPay / MoMo", "Kiểm chữ ký HMAC (SHA512 / SHA256), đối chiếu đơn và số tiền, xử lý idempotent (PAYMENT_ALREADY_PROCESSED); PAID → kích hoạt / gia hạn Premium hoặc tạo lượt chăm sóc trả phí trong cùng transaction; trả phản hồi theo định dạng của cổng."),
    (F_PAY, "Job PAYMENT_EXPIRE", "Đơn còn PENDING sau CFG-31 + 2 phút → hỏi trạng thái ở cổng; chưa trả → EXPIRED. IPN thành công tới muộn vẫn ghi PAID (cờ lateIpn)."),
    (F_PAY, "Job PREMIUM_REMIND, PREMIUM_EXPIRE", "Nhắc gia hạn theo mốc CFG-20 (7 ngày, 1 ngày); hết hạn → về Free: dừng nhận dữ liệu vòng tay, gỡ phân công, đánh dấu cần thu hồi vòng, hủy lượt chăm sóc chưa thực hiện và báo cáo nháp."),
    (F_BAND, "Dịch vụ nền BLE vòng tay", "Máy NCT giữ kết nối GATT (Heart Rate, Pulse Oximeter, Battery, dịch vụ riêng ElderCare), tự nối lại mỗi 30 giây, tổng hợp theo phút gửi POST /elder/vitals (đệm 24 giờ khi mất mạng), gửi mẫu mới nhất mỗi 5 giây khi có người xem."),
    (F_BAND, "Đánh giá ngưỡng cục bộ", "Đánh giá CFG-11..13 trên cửa sổ trượt ngay trên máy NCT (chạy khi mất mạng), chống lặp CFG-14; nhận cờ fallAlert từ vòng → tạo sự kiện VITALS / FALL-BAND."),
    (F_BAND, "Job BAND_CHECK, VITALS_ROLLUP", "Mỗi phút: không có lô mới / không đeo quá CFG-15, pin < CFG-16 → NOTI người thân + Socket.IO band.status; mỗi giờ gộp vitals_minute → vitals_hour cho biểu đồ và báo cáo tuần."),
    (F_CTR, "Phát ca realtime (Socket.IO)", "Namespace /admin phát case.created, case.updated, vitals.tick, band.status, elder.status tới phòng đã kiểm quyền; namespace /family phát case.updated cho F16; mất socket thì client poll REST."),
    (F_CTR, "Job CASE_ESCALATE", "Ca còn WAITING sau CFG-18 phút → ESCALATED, đổ chuông lặp tới người thân (ALARM_REPEAT) và cảnh báo Admin; nhân viên nhận ca thì dừng chuông."),
    (F_HLT, "Job WEEKLY_REPORT, REPORT_AUTOPUBLISH", "Theo CFG-30 sinh báo cáo DRAFT tuần trước cho mọi NCT Premium (không sinh trùng); sau 72 giờ vẫn DRAFT → tự phát hành kèm \"Chưa có nhận xét của chuyên viên\"."),
    (F_SHR, "Gửi push qua FCM", "Module notifications gửi ALARM (ưu tiên cao, toàn màn hình), PRIORITY, NOTI, SYNC (dữ liệu im lặng), STATUS, LIVE_VIEW qua FCM HTTP v1; payload không chứa dữ liệu sức khỏe."),
    (F_SHR, "Hàng đợi offline (outbox) máy NCT", "Lưu mã hóa (SQLCipher) các thao tác khi mất mạng (SOS, sự kiện, \"Tôi ổn\", lô chỉ số ≤ 24 giờ) và gửi bù khi có mạng kèm thời điểm thật."),
    (F_SHR, "Job PURGE & TTL", "Hằng ngày xóa vĩnh viễn hồ sơ / tài khoản chờ xóa quá CFG-24 ngày, ảnh/clip quá CFG-07 ngày, nhật ký quá CFG-26 tháng; TTL chỉ số theo phút CFG-17."),
    (F_SHR, "Mã hóa dữ liệu nhạy cảm", "Plugin Mongoose mã hóa AES-256-GCM (IV riêng mỗi bản ghi) cho mật khẩu camera, hồ sơ sức khỏe, thẻ y tế, ghi chú ca / tư vấn, nhận xét báo cáo; tệp ảnh/clip mã hóa trước khi ghi, chỉ tải qua GET /files/{fileId} có kiểm quyền."),
    (F_SHR, "Phân quyền & nhật ký truy cập", "Guard xếp tầng RolesGuard → ElderAccessGuard → PremiumGuard → HealthAccessGuard cho mọi API và phòng Socket.IO; Admin chỉ nhận DTO metadata; mọi lần xem dữ liệu nhạy cảm tự ghi access_logs (không sửa / xóa)."),
    (F_SHR, "Chống dò & khóa tạm", "@nestjs/throttler giới hạn tần suất theo người dùng / IP / thiết bị; khóa đăng nhập CFG-23 phút sau CFG-22 lần sai (app và CMS)."),
    (F_SHR, "Sao lưu & healthcheck", "mongodump hằng ngày; healthcheck GET /health (backend + MongoDB), container tự khởi động lại khi lỗi."),
]


# ======================= DIAGRAM HELPERS =======================
class D:
    """Canvas + danh sách vật cản / đoạn thẳng để tự kiểm tra va chạm."""
    def __init__(self, name, w, h, fs=13):
        self.name, self.c = name, Canvas(w, h, fs)
        self.fs, self.W, self.H = fs, w, h
        self.nodes, self.segs, self.labels = [], [], []

    def uc(self, cx, cy, uid, w=250, h=None):
        label = balanced(f"UC-{uid} {UCN[uid]}", w * 0.74, self.fs)
        n = len(label.split("\n"))
        h = h or max(52, n * self.fs * 1.25 + 22)
        node = self.c.ellipse(cx, cy, w, h, label, size=self.fs)
        self.nodes.append((node, "ellipse", "UC-" + uid))
        return node

    def actor(self, cx, cy, label, pos="left"):
        """Người que; nhãn đặt bên trái (actor trái) / bên phải (actor phải) để các đường hình quạt không cắt chữ."""
        self.c.actor(cx, cy, "")
        lines = label.split("\n")
        tw = max(text_w(l, self.fs) for l in lines)
        lh = self.fs * 1.2
        y0 = cy + 4 - (len(lines) - 1) * lh / 2
        anchor, x = ("end", cx - 20) if pos == "left" else ("start", cx + 20)
        for i, ln in enumerate(lines):
            self.c.text(x, y0 + i * lh, ln, self.fs, anchor)
        n = Node(cx - 15, cy - 30, 30, 60)
        self.nodes.append((n, "rect", "actor:" + label))
        lx = x - tw if anchor == "end" else x
        self.nodes.append((Node(lx, y0 - self.fs, tw, len(lines) * lh + 2), "rect", "actorlabel:" + label))
        return n

    def boundary(self, x, y, w, h, title=""):
        self.c.boundary(x, y, w, h)
        if title:
            self.c.text(x + w / 2, y + 20, title, self.fs + 1, bold=True, layer=self.c.back)

    def path(self, pts, tag, **kw):
        self.c.path(pts, **kw)
        for i in range(len(pts) - 1):
            self.segs.append((pts[i], pts[i + 1], tag))
        if kw.get("label"):
            lab, size = kw["label"], kw.get("size", 11)
            la = kw.get("label_at")
            if la is None:
                best = max(range(len(pts) - 1), key=lambda i: math.dist(pts[i], pts[i + 1]))
                la = ((pts[best][0] + pts[best + 1][0]) / 2, (pts[best][1] + pts[best + 1][1]) / 2)
            tw = text_w(lab, size) + 6
            self.labels.append((la[0] - tw / 2, la[1] - size * 0.75, tw, size * 1.4, tag))

    def assoc(self, actor, uc, side="right"):
        if side == "right":
            p0 = (actor.cx + 17, actor.cy - 6); p1 = (uc.x, uc.cy)
        else:
            p0 = (actor.cx - 17, actor.cy - 6); p1 = (uc.x + uc.w, uc.cy)
        self.path([p0, p1], "assoc", end="classic")

    def rel(self, a, b, kind, a_pt=None, b_pt=None, via=(), label_at=None):
        """kind: ext (a extends b) | inc (a includes b)."""
        lab = "<<extends>>" if kind == "ext" else "<<includes>>"
        via = list(via)
        ft = via[0] if via else (b_pt or (b.cx, b.cy))
        ls = via[-1] if via else (a_pt or (a.cx, a.cy))
        p0 = a_pt or a.edge_toward(*ft)
        p1 = b_pt or b.edge_toward(*ls)
        self.path([p0] + via + [p1], "rel", dashed=True, label=lab, size=11, label_at=label_at)

    def check(self):
        errs = []
        for p, q, tag in self.segs:
            steps = max(2, int(math.dist(p, q) / 2))
            for n, k, t in self.nodes:
                for i in range(steps + 1):
                    s = i / steps
                    x, y = p[0] + (q[0] - p[0]) * s, p[1] + (q[1] - p[1]) * s
                    if math.dist((x, y), p) < 12 or math.dist((x, y), q) < 12: continue
                    if k == "ellipse":
                        if ((x - n.cx) / (n.w / 2 + 5)) ** 2 + ((y - n.cy) / (n.h / 2 + 5)) ** 2 < 1:
                            errs.append(f"seg {tag} {tuple(map(round,p))}->{tuple(map(round,q))} cắt {t}"); break
                    elif n.x + 1 < x < n.x + n.w - 1 and n.y + 1 < y < n.y + n.h - 1:
                        errs.append(f"seg {tag} {tuple(map(round,p))}->{tuple(map(round,q))} cắt {t}"); break
        S = self.segs
        for i in range(len(S)):
            for j in range(i + 1, len(S)):
                if _cross(S[i][0], S[i][1], S[j][0], S[j][1]):
                    errs.append(f"giao nhau: {S[i][2]} {tuple(map(round,S[i][0]))}-{tuple(map(round,S[i][1]))} x {S[j][2]} {tuple(map(round,S[j][0]))}-{tuple(map(round,S[j][1]))}")
        nn = self.nodes
        for i in range(len(nn)):
            for j in range(i + 1, len(nn)):
                a, b = nn[i][0], nn[j][0]
                if a.x < b.x + b.w + 2 and b.x < a.x + a.w + 2 and a.y < b.y + b.h + 2 and b.y < a.y + a.h + 2:
                    errs.append(f"chồng hình: {nn[i][2]} x {nn[j][2]}")
        for lx, ly, lw, lh, lt in self.labels:
            for n, k, t in nn:
                if k == "ellipse":
                    pts = [(lx + dx, ly + dy) for dx in (0, lw / 2, lw) for dy in (0, lh)]
                    if any(((x - n.cx) / (n.w / 2)) ** 2 + ((y - n.cy) / (n.h / 2)) ** 2 < 1 for x, y in pts):
                        errs.append(f"nhãn {lt}@{round(lx)},{round(ly)} đè {t}")
                elif lx < n.x + n.w and n.x < lx + lw and ly < n.y + n.h and n.y < ly + lh:
                    errs.append(f"nhãn {lt}@{round(lx)},{round(ly)} đè {t}")
        return errs

    def save(self):
        errs = self.check()
        for n, k, t in self.nodes:
            if n.x < 0 or n.y < 0 or n.x + n.w > self.W or n.y + n.h > self.H: errs.append(f"{t} tràn canvas")
        for p, q, t in self.segs:
            if not all(0 <= v[0] <= self.W and 0 <= v[1] <= self.H for v in (p, q)): errs.append(f"seg {t} tràn canvas")
        for e in errs: PROBLEMS.append(f"[{self.name}] {e}")
        out = os.path.join(DIA, self.name + ".png")
        self.c.save(out)
        return out


def balanced(s, maxw, size):
    """Ngắt 2 dòng cân đối; dài quá thì 3 dòng."""
    if "\n" in s or text_w(s, size) <= maxw: return s
    words = s.split(" ")
    best = None
    for i in range(2, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        m = max(text_w(a, size), text_w(b, size))
        if best is None or m < best[0]: best = (m, a + "\n" + b)
    if best[0] <= maxw * 1.08: return best[1]
    best = None
    for i in range(2, len(words)):
        for j in range(i + 1, len(words)):
            parts = [" ".join(words[:i]), " ".join(words[i:j]), " ".join(words[j:])]
            m = max(text_w(p, size) for p in parts)
            if best is None or m < best[0]: best = (m, "\n".join(parts))
    return best[1]


def _cross(p1, p2, p3, p4, eps=2.5):
    def orient(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    for a in (p1, p2):
        for b in (p3, p4):
            if math.dist(a, b) < eps: return False
    d1, d2 = orient(p3, p4, p1), orient(p3, p4, p2)
    d3, d4 = orient(p1, p2, p3), orient(p1, p2, p4)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) and min(abs(d1), abs(d2), abs(d3), abs(d4)) > 1e-6


class F(D):
    """Screen flow: hộp chữ nhật = màn, elip = popup/dialog, hộp chứa hộp con = màn nhiều tab / nhóm vai trò."""
    BW, BH = 180, 40

    def box(self, x, y, label, w=None, h=None, dashed=False):
        w, h = w or max(self.BW, text_w(label, self.fs) + 26), h or self.BH
        n = self.c.rect(x, y, w, h, label, size=self.fs, dashed=dashed)
        self.nodes.append((n, "rect", label))
        return n

    def pop(self, x, y, label, w=None, h=44):
        w = w or self.BW
        n = self.c.ellipse(x + w / 2, y + h / 2, w, h, label, size=self.fs)
        self.nodes.append((n, "ellipse", label))
        return n

    def cont(self, x, y, w, h, title, tabs, cols=2, th=30, gap=10, dashed=False, bold=False):
        rows = (len(tabs) + cols - 1) // cols
        h = h or 28 + rows * (th + 8) + 4
        n = self.c.rect(x, y, w, h, title, size=self.fs, label_top=True, dashed=dashed, bold=bold)
        self.nodes.append((n, "cont", title))
        tw = (w - gap * (cols + 1)) / cols
        n.kids = []
        for i, t in enumerate(tabs):
            cx, cy = x + gap + (i % cols) * (tw + gap), y + 28 + (i // cols) * (th + 8)
            k = self.c.rect(cx, cy, tw, th, t, size=self.fs - 1)
            self.nodes.append((k, "rect", t)); n.kids.append(k)
        return n

    def text(self, x, y, s, anchor="middle", size=None, italic=True):
        self.c.text(x, y, s, size or self.fs - 1, anchor, italic=italic)
        tw = text_w(s, size or self.fs - 1)
        x0 = x - tw / 2 if anchor == "middle" else (x - tw if anchor == "end" else x)
        self.nodes.append((Node(x0, y - 11, tw, 14), "rect", "text:" + s))

    def w(self, pts, arrow=True, tag="wire", label=None, label_at=None):
        self.path(pts, tag, end="classic" if arrow else None, label=label, size=11, label_at=label_at)

    def trunk(self, src_pt, xt, targets, side="left"):
        ys = [src_pt[1]] + [t.cy for t in targets]
        self.w([src_pt, (xt, src_pt[1])], arrow=False, tag="trunk")
        self.w([(xt, min(ys)), (xt, max(ys))], arrow=False, tag="trunk")
        for t in targets:
            self.w([(xt, t.cy), (t.x if side == "left" else t.x + t.w, t.cy)], tag="branch")

    def check(self):
        errs = []
        for p, q, tag in self.segs:
            steps = max(2, int(math.dist(p, q) / 2))
            pts = [(p[0] + (q[0] - p[0]) * i / steps, p[1] + (q[1] - p[1]) * i / steps) for i in range(steps + 1)]
            for n, k, t in self.nodes:
                if k == "cont":
                    inside = lambda x, y: n.x - 1 <= x <= n.x + n.w + 1 and n.y - 1 <= y <= n.y + n.h + 1
                    if inside(*p) or inside(*q): continue
                    if any(n.x + 1 < x < n.x + n.w - 1 and n.y + 1 < y < n.y + n.h - 1 for x, y in pts):
                        errs.append(f"seg {tag} {tuple(map(round,p))}->{tuple(map(round,q))} cắt hộp chứa {t}")
                    continue
                for x, y in pts:
                    if math.dist((x, y), p) < 3 or math.dist((x, y), q) < 3: continue
                    if k == "ellipse":
                        if ((x - n.cx) / (n.w / 2)) ** 2 + ((y - n.cy) / (n.h / 2)) ** 2 < 0.97:
                            errs.append(f"seg {tag} {tuple(map(round,p))}->{tuple(map(round,q))} cắt {t}"); break
                    elif n.x + 1 < x < n.x + n.w - 1 and n.y + 1 < y < n.y + n.h - 1:
                        errs.append(f"seg {tag} {tuple(map(round,p))}->{tuple(map(round,q))} cắt {t}"); break
        S = self.segs
        for i in range(len(S)):
            for j in range(i + 1, len(S)):
                if _cross(S[i][0], S[i][1], S[j][0], S[j][1]):
                    errs.append(f"giao nhau: {S[i][2]} {tuple(map(round,S[i][0]))}-{tuple(map(round,S[i][1]))} x {S[j][2]} {tuple(map(round,S[j][0]))}-{tuple(map(round,S[j][1]))}")
        nn = self.nodes
        for i in range(len(nn)):
            for j in range(i + 1, len(nn)):
                a, b = nn[i][0], nn[j][0]
                if "cont" in (nn[i][1], nn[j][1]):
                    big, small = (a, b) if nn[i][1] == "cont" else (b, a)
                    if big.x <= small.x and small.x + small.w <= big.x + big.w and big.y <= small.y and small.y + small.h <= big.y + big.h:
                        continue
                if a.x < b.x + b.w + 3 and b.x < a.x + a.w + 3 and a.y < b.y + b.h + 3 and b.y < a.y + a.h + 3:
                    errs.append(f"chồng hình: {nn[i][2]} x {nn[j][2]}")
        for lx, ly, lw, lh, lt in self.labels:
            for n, k, t in nn:
                if k == "cont": continue
                if lx < n.x + n.w and n.x < lx + lw and ly < n.y + n.h and n.y < ly + lh:
                    errs.append(f"nhãn @{round(lx)},{round(ly)} đè {t}")
        if self.c.w > 1600: errs.append("canvas > 1600px")
        for p, q, tag in self.segs:
            if abs(p[0] - q[0]) > 0.5 and abs(p[1] - q[1]) > 0.5:
                errs.append(f"đường xiên {tag} {tuple(map(round,p))}->{tuple(map(round,q))}")
        return errs


# ======================= USE CASE DIAGRAMS =======================
def ucd(name, title, colA, colB, left, right=(), rels=(), UCW=250, rowh=82, gap=130, act_y=None):
    """Khung chuẩn 2 cột UC trong boundary, actor trái nối cột A, actor phải nối cột B (hoặc ô trống cột B).
    colA: [uid|None] theo hàng; colB: {hàng: uid}; left/right: [(nhãn, [uid])]; rels: [(a, b, ext|inc, a_side, b_side)]."""
    rows = max(len(colA), int(max(colB, default=0)) + 1)
    hasB = bool(colB)
    X0, top = 245, 20
    xA = X0 + 40 + UCW / 2
    xB = xA + UCW + gap
    xR = (xB if hasB else xA) + UCW / 2 + 40
    W = xR + (70 + 20 + max((max(text_w(l, 13) for l in lab.split("\n")) for lab, _ in right), default=0) + 20
              if right else 30)
    Hh = top + 75 + (rows - 1) * rowh + 62
    d = D(name, int(W), int(Hh + 20))
    d.boundary(X0, top, xR - X0, Hh - top, title)
    y = lambda r: top + 75 + r * rowh
    U = {}
    for r, u in enumerate(colA):
        if u: U[u] = d.uc(xA, y(r), u, UCW)
    for r, u in colB.items():
        U[u] = d.uc(xB, y(r), u, UCW)
    act_y = act_y or {}
    for lab, ids in left:
        ay = act_y.get(lab, sum(U[i].cy for i in ids) / len(ids))
        a = d.actor(125, ay - 15, lab, "left")
        for i in ids: d.assoc(a, U[i])
    for lab, ids in right:
        ay = act_y.get(lab, sum(U[i].cy for i in ids) / len(ids))
        a = d.actor(xR + 70, ay - 15, lab, "right")
        for i in ids: d.assoc(a, U[i], side="left")
    side = {"l": lambda n: n.left(), "r": lambda n: n.right(), "t": lambda n: n.top(), "b": lambda n: n.bottom(),
            "tr": lambda n: (n.x + n.w - 34, n.y + 8), "br": lambda n: (n.x + n.w - 34, n.y + n.h - 8),
            "tl": lambda n: (n.x + 34, n.y + 8), "bl": lambda n: (n.x + 34, n.y + n.h - 8)}
    for a, b, kind, sa, sb in rels:
        d.rel(U[a], U[b], kind, a_pt=side[sa](U[a]), b_pt=side[sb](U[b]))
    return d.save()


def uc_elder():
    return ucd("uc_elder", "ElderCare App — Chế độ NCT",
               ["09", "04", "20", "12", "13"], {0: "40", 1: "08", 2: "41", 3: "43", 4: "42", 5: "11"},
               left=[("Người thân", ["09"]), (R_NCT, ["09", "04", "20", "12", "13"])],
               right=[("Vòng tay\nElderCare", ["40", "41", "43", "42"]), ("Dịch vụ AI\nphát hiện ngã", ["11"])],
               rels=[("40", "09", "ext", "l", "r"), ("08", "09", "ext", "l", "br"), ("12", "13", "inc", "b", "t"),
                     ("42", "13", "inc", "l", "r"), ("11", "13", "inc", "l", "br")],
               act_y={"Người thân": 95 - 40, "Vòng tay\nElderCare": 95 + 2 * 82, "Dịch vụ AI\nphát hiện ngã": 95 + 5 * 82 + 20})


def uc_family_1():
    A = ["01", "02", "04", "05", "06", "07", "08", "10", "14", "16", "21", "23", "24", "89"]
    return ucd("uc_family_1", "ElderCare App — Chế độ người thân: tài khoản, liên kết, camera & sự kiện",
               A, {1: "03", 7: "15", 10: "22"},
               left=[(R_NT, A)],
               rels=[("03", "02", "ext", "l", "r"), ("15", "10", "ext", "l", "r"), ("22", "21", "ext", "l", "r")],
               rowh=76)


def uc_family_2():
    A = ["30", "33", "41", "43", "55", "56", "61", "60", "62", "70", "72"]
    return ucd("uc_family_2", "ElderCare App — Chế độ người thân: gói Premium, sức khỏe & chăm sóc tại nhà",
               A, {0: "31", 9: "73"},
               left=[(R_NT, A)], right=[("Cổng thanh toán\n(VNPay, MoMo)", ["31", "73"])],
               rels=[("31", "30", "ext", "l", "r"), ("73", "70", "ext", "l", "r")])


def uc_staff():
    A = ["80", "50", "51", "52", "41", "43", "23", "60", "61", "62", "71", "72"]
    return ucd("uc_staff", "Web CMS — Nhân viên theo dõi",
               A, {0: "03", 2: "16", 3: "53", 4: "54"},
               left=[("Nhân viên\ntheo dõi", A)], right=[("Chuyên viên\ny tế", ["54"])],
               rels=[("03", "80", "ext", "l", "r"), ("16", "52", "ext", "l", "tr"), ("53", "52", "ext", "l", "r"),
                     ("54", "52", "ext", "l", "br")])


def uc_specialist():
    A = ["80", "54", "23", "41", "60", "61", "62", "63"]
    return ucd("uc_specialist", "Web CMS — Chuyên viên y tế",
               A, {0: "03", 7: "72"},
               left=[("Chuyên viên\ny tế", A)], right=[("Nhân viên\ntheo dõi", ["54"])],
               rels=[("03", "80", "ext", "l", "r"), ("72", "63", "ext", "l", "r"), ("63", "62", "ext", "t", "b")],
               act_y={"Nhân viên\ntheo dõi": 95 + 82 + 15})


def uc_admin():
    A = ["80", "81", "83", "84", "85", "86", "87", "88", "89", "50", "23", "55"]
    return ucd("uc_admin", "Web CMS — Admin",
               A, {0: "82", 1: "03", 2: "33", 3: "40"},
               left=[(R_AD, A)],
               rels=[("82", "81", "ext", "l", "tr"), ("03", "81", "ext", "l", "r"), ("33", "83", "ext", "l", "r"),
                     ("40", "84", "ext", "l", "r")])


def uc_system():
    return ucd("uc_system", "Chức năng do tác nhân hệ thống khởi phát",
               ["11", None, None, "31", "73"], {0: "13", 1: "14", 2: "15", 3: "32", 4: "21", 5: "55", 6: "43", 7: "62", 8: "07"},
               left=[("Dịch vụ AI\nphát hiện ngã", ["11", "14"]), ("Cổng thanh toán\n(VNPay, MoMo)", ["31", "73"])],
               right=[("Bộ hẹn giờ\n(jobs)", ["13", "14", "15", "32", "21", "55", "43", "62", "07"])],
               rels=[("11", "13", "inc", "r", "l"), ("31", "32", "inc", "r", "l"), ("55", "21", "inc", "t", "b")],
               act_y={"Dịch vụ AI\nphát hiện ngã": 95 + 30})


# ======================= SCREEN FLOWS =======================
def S(code): return f"{code} {SCN[code]}"


def flow_elder():
    d = F("flow_elder", 1420, 440, fs=13)
    e01 = d.box(20, 40, S("E01"), w=190)
    e02 = d.box(270, 40, S("E02"), w=190)
    e03 = d.box(520, 40, S("E03"), w=250)
    d.w([e01.right(), e02.left()], label="quét QR")
    d.w([e02.right(), e03.left()])
    e04 = d.box(545, 190, S("E04"), w=200, h=70)
    d.w([e03.bottom(), e04.top()], label="Xong")
    # Cài đặt (PIN) phía trên-phải
    e06 = d.box(870, 40, S("E06"), w=200)
    e07 = d.box(1180, 40, S("E07"), w=200)
    d.w([e06.left(), e03.right()], label="Kiểm tra quyền")
    d.w([e06.right(), e07.left()])
    pin = d.pop(880, 112, "Nhập PIN", w=180, h=40)
    d.w([e04.top(dx=70), (e04.cx + 70, pin.cy), pin.left()], label="giữ bánh răng 3s", label_at=(e04.cx + 152, pin.cy))
    d.w([pin.top(), e06.bottom()])
    # Cảnh báo
    e05 = d.cont(900, 180, 500, None, S("E05"),
                 ["TÔI ỔN? (đếm ngược)", "SOS", "ĐÃ BÁO (Free)", "TRUNG TÂM ĐANG XỬ LÝ", "ĐANG ĐẾN (Free)", "THỬ"], cols=2)
    d.w([e04.right(-18), (e05.x, e04.cy - 18)], label="giữ SOS 3s")
    d.w([(e05.x, e04.cy + 18), e04.right(18)], label="Tôi ổn / Về màn chính")
    sos = e05.kids[1]
    huy = d.pop(sos.cx - 95, 345, "Xác nhận hủy SOS", w=190)
    d.w([(sos.cx, e05.y + e05.h), huy.top()])
    d.text(e05.kids[0].cx, 400, "(ngã điện thoại / vòng tay, chỉ số,")
    d.text(e05.kids[0].cx, 420, "push COUNTDOWN)")
    d.w([(e05.kids[0].cx, 386), (e05.kids[0].cx, e05.y + e05.h)])
    # Chế độ người thân (màn ngoài, nét đứt)
    f01 = d.box(20, 205, S("F01") + " (Chế độ người thân)", w=280, dashed=True)
    f29 = d.box(20, 345, S("F29") + " (Chế độ người thân)", w=280, dashed=True)
    d.w([e01.bottom(), (e01.cx, f01.y)], label="Đăng nhập người thân", label_at=(e01.cx, 160))
    d.w([e04.left(), (f01.x + f01.w, e04.cy)], label="Đăng nhập người thân")
    d.w([f01.bottom(), f29.top()], label="… F05 …")
    d.w([f29.right(), (e04.cx, f29.cy), e04.bottom()], label="Đăng xuất (máy đã gắn)", label_at=(445, f29.cy))
    d.w([f29.left(), (8, f29.cy), (8, e01.cy), e01.left()], label=None)
    d.text(20, f29.y + f29.h + 18, "Đăng xuất (máy chưa gắn) → E01", anchor="start")
    return d.save()


def flow_family_1():
    d = F("flow_family_1", 1545, 690, fs=13)
    r = lambda i: 30 + i * 58
    c = [20, 245, 450, 665, 895, 1125, 1355]
    W = 180
    f02 = d.box(c[0], r(0), S("F02"), w=W)
    f01 = d.box(c[0], r(2), S("F01"), w=W)
    qmk = d.pop(c[0], r(4) - 2, "Quên mật khẩu", w=W)
    nct = d.box(c[0], r(6), "E01 / E04 Chế độ NCT", w=W, dashed=True)
    f04 = d.box(c[1], r(2), S("F04"), w=W)
    f03 = d.box(c[1], r(4), S("F03"), w=W)
    f05 = d.box(c[2], r(2), S("F05"), w=W)
    d.w([f01.top(), f02.bottom()])
    d.w([f02.right(), (f04.cx, f02.cy), f04.top()])
    d.w([f01.right(-8), (f04.x, f01.cy - 8)])
    d.w([f01.right(10), (c[1] - 20, f01.cy + 10), (c[1] - 20, f03.cy), f03.left()])
    d.w([f03.top(), f04.bottom()])
    d.w([f01.bottom(), qmk.top()])
    d.w([f04.right(), f05.left()])
    d.w([nct.left(), (8, nct.cy), (8, f01.cy), f01.left()])
    # Trang chủ → trục rẽ nhánh
    f06 = d.box(c[3], r(0), S("F06"), w=W)
    f08 = d.box(c[3], r(1), S("F08"), w=W)
    f09 = d.box(c[3], r(4), S("F09"), w=W)
    f29 = d.box(c[3], r(6), S("F29"), w=W)
    d.trunk(f05.right(), c[3] - 25, [f06, f08, f09, f29])
    d.w([f08.bottom(-30), (f08.cx - 30, f09.y)])
    f07 = d.box(c[4], r(0), S("F07"), w=W)
    d.w([f06.right(), f07.left()])
    d.w([f07.bottom(-60), (f07.cx - 60, r(1) + 49), (f09.cx + 30, r(1) + 49), (f09.cx + 30, f09.y)])
    # F29 → F03, F29 → Chế độ NCT
    y1, y2 = r(7) + 8, r(7) + 34
    d.w([f29.bottom(-30), (f29.cx - 30, y1), (f03.cx, y1), f03.bottom()])
    d.w([f29.bottom(30), (f29.cx + 30, y2), (nct.cx, y2), nct.bottom()], label="Đăng xuất")
    # Trang NCT → trục rẽ nhánh
    f28 = d.box(c[4], r(2), S("F28"), w=W)
    f12 = d.box(c[4], r(3), S("F12"), w=W)
    f18 = d.box(c[4], r(4), S("F18"), w=W)
    f17 = d.box(c[4], r(5), S("F17"), w=W)
    f16 = d.box(c[4], r(6.4), S("F16"), w=W, h=46)
    more = d.box(c[4], r(9.2), "F19–F27: gói, Premium\n(Hình F-2)", w=W, h=46, dashed=True)
    d.trunk(f09.right(), c[4] - 25, [f28, f12, f18, f17, f16, more])
    d.w([f28.top(50), (f28.cx + 50, f07.y + f07.h)], label="gắn lại máy", label_at=(f28.cx + 50, r(1) + 22))
    f10 = d.box(c[5], r(1), S("F10"), w=W)
    f11 = d.box(c[5], r(2), S("F11"), w=W)
    xoa = d.pop(c[5], r(0) - 4, "Xác nhận xóa hồ sơ", w=W)
    d.trunk(f28.right(), c[5] - 25, [xoa, f10, f11])
    moi = d.pop(c[6], r(1) - 2, "Mã mời / QR", w=170)
    d.w([f10.right(), moi.left()])
    f13 = d.box(c[5], r(3), S("F13"), w=W)
    tam = d.pop(c[5], r(4) - 2, "Tạm dừng giám sát", w=W)
    f14 = d.box(c[5], r(5), S("F14"), w=W)
    d.trunk(f12.right(), c[5] - 25, [f13, tam, f14])
    # sự kiện
    d.w([f17.bottom(), f16.top()])
    d.w([f16.right(-10), (f14.x + 40, f16.cy - 10), (f14.x + 40, f14.y + f14.h)])
    dong = d.pop(c[4], r(8) - 2, "Xác nhận / đóng sự kiện", w=W + 20, h=40)
    d.w([f16.bottom(), (f16.cx, dong.y)])
    f15 = d.box(c[5], r(8.4), S("F15"), w=W + 30)
    d.w([f15.top(), (f15.cx, f16.cy + 12), (f16.x + f16.w, f16.cy + 12)])
    d.text(f15.cx, r(10) + 14, "(push ALARM: Free / leo thang)")
    d.w([(f15.cx, r(10)), (f15.cx, f15.y + f15.h)])
    d.text(c[6] + 85, r(6.4) - 4, "(push ca Premium)")
    d.w([(c[6] + 85, r(6.4) + 2), (c[6] + 85, f16.cy - 2), (f16.x + f16.w, f16.cy - 2)])
    return d.save()


def flow_family_2():
    d = F("flow_family_2", 1000, 640, fs=13)
    r = lambda i: 30 + i * 58
    c = [20, 255, 490, 740]
    W = 190
    f09 = d.box(c[0], r(4), S("F09"), w=W)
    d.text(f09.cx, r(3) + 16, "(từ F05 Trang chủ)")
    d.w([(f09.cx, r(3) + 22), f09.top()])
    f19 = d.box(c[1], r(1), S("F19"), w=W)
    f22 = d.box(c[1], r(3), S("F22"), w=W)
    f23 = d.box(c[1], r(4), S("F23"), w=W)
    f24 = d.box(c[1], r(5), S("F24"), w=W)
    f25 = d.box(c[1], r(6), S("F25"), w=W)
    f26 = d.box(c[1], r(8.5), S("F26"), w=W)
    d.trunk(f09.right(), c[1] - 25, [f19, f22, f23, f24, f25, f26])
    d.text(c[1] - 30, r(2) + 32, "Premium", anchor="end", size=11)
    f21 = d.box(c[2], r(0), S("F21"), w=W)
    f20 = d.box(c[2], r(2), S("F20"), w=W)
    d.trunk(f19.right(), c[2] - 25, [f21, f20])
    gw = d.pop(c[3], r(2) - 2, "Cổng VNPay / MoMo", w=W + 20)
    d.w([f20.right(), gw.left()])
    kq = d.pop(c[3], r(3.6), "Kết quả thanh toán", w=W + 20)
    d.w([gw.bottom(), kq.top()])
    d.w([kq.left(), (f20.cx + 40, kq.cy), f20.bottom(40)])
    f27 = d.box(c[2], r(8.5), S("F27"), w=W)
    d.w([f26.right(), f27.left()])
    d.w([f27.top(-40), f20.bottom(-40)], label="vượt hạn mức", label_at=(f20.cx - 40, r(6)))
    huy = d.pop(c[1], r(7.3) - 4, "Chi tiết / hủy lượt", w=W)
    d.w([f26.top(), huy.bottom()])
    d.text(f19.cx, r(0) + 22, "(cả hai gói)")
    return d.save()


def lane(d, x, y, w, h, title):
    """Nhóm vai trò: khung nét đứt + tiêu đề in đậm góc trên-trái."""
    n = d.c.rect(x, y, w, h, "", dashed=True, fill="none")
    d.c.text(x + 10, y + 18, title, d.fs, "start", bold=True)
    d.nodes.append((n, "cont", title))
    return n


def flow_cms_1():
    d = F("flow_cms_1", 1345, 690, fs=13)
    r = lambda i: 60 + i * 56
    c = [20, 270, 550, 830, 1105]
    W = 220
    c01 = d.box(c[0], r(5.6), S("C01"), w=200)
    doi = d.pop(c[0] + 10, r(6.9), "Đổi mật khẩu tạm", w=180)
    d.w([c01.bottom(), doi.top()])
    lane(d, c[1] - 10, r(0) - 44, 1070, r(5.3) - (r(0) - 44), "Nhân viên theo dõi (STAFF) — mặc định C02")
    lane(d, c[1] - 10, r(6.8) - 34, 1070, r(10.3) - (r(6.8) - 34), "Chuyên viên y tế (SPECIALIST) — mặc định C06")
    # STAFF: menu C02, C03, C07
    c02 = d.box(c[1], r(0), S("C02"), w=W)
    c03 = d.box(c[1], r(2), S("C03"), w=W)
    c07 = d.box(c[1], r(4), S("C07"), w=W)
    xs = c[1] - 40
    d.w([c01.right(-8), (xs, c01.cy - 8)], arrow=False, tag="trunk")
    d.w([(xs, c01.cy - 8), (xs, c02.cy)], arrow=False, tag="trunk")
    for t in (c02, c03, c07): d.w([(xs, t.cy), t.left()])
    d.text(xs - 6, c01.y - 8, "STAFF", anchor="end", size=11)
    c04 = d.box(c[2], r(2), S("C04"), w=W)
    c05 = d.box(c[4], r(1), S("C05"), w=W)
    d.w([c02.right(-8), (c05.cx, c02.cy - 8), c05.top()], label="chạm thẻ NCT", label_at=(c[3] + 60, c02.cy - 8))
    d.w([c02.right(10), (c04.cx, c02.cy + 10), c04.top()], label="badge ca", label_at=(c04.cx, r(1) + 14))
    d.w([c04.top(70), (c04.cx + 70, c05.cy), c05.left()], label="hồ sơ đầy đủ", label_at=(c[3] + 110, c05.cy))
    d.w([c03.right(), c04.left()], label="Nhận ca")
    acts = ["Xem camera trực tiếp", "Điều đội hiện trường", "Nhờ chuyên viên", "Tạo lượt chăm sóc", "Đóng ca (kết quả)"]
    pops = [d.pop(c[3], r(1.9 + 0.75 * i) - 18, t, w=W, h=36) for i, t in enumerate(acts)]
    d.trunk(c04.right(), c[3] - 25, pops)
    xl = d.pop(c[2], r(4) - 2, "Xếp lịch / hoàn tất / hủy", w=W)
    d.w([c07.right(), xl.left()])
    # SPECIALIST: menu C06, C03 (ca nhờ tư vấn)
    c06 = d.cont(c[1], r(7), 300, None, S("C06"), ["Chờ nhận xét", "NCT phụ trách"], cols=2)
    c03t = d.box(c[1], r(9.4), S("C03") + " (ca nhờ tư vấn)", w=300)
    xp = c[1] - 20
    d.w([c01.right(10), (xp, c01.cy + 10)], arrow=False, tag="trunk")
    d.w([(xp, c01.cy + 10), (xp, c03t.cy)], arrow=False, tag="trunk")
    for t in (c06, c03t): d.w([(xp, t.cy), t.left()])
    d.text(xp - 6, c01.y + c01.h + 16, "SPECIALIST", anchor="end", size=11)
    k0, k1 = c06.kids
    c05s = d.box(c[3], k1.cy - 20, S("C05"), w=W)
    d.w([k1.right(), c05s.left()])
    nx = d.pop(c[2] + 50, r(8.3), "Nhận xét & phát hành", w=W)
    d.w([(k0.cx, k0.y + k0.h), (k0.cx, nx.cy), nx.left()])
    lc2 = d.pop(c[3] + 60, r(8.3), "Tạo lượt chăm sóc", w=W)
    d.w([nx.right(), lc2.left()])
    c04t = d.box(c[2] + 50, r(9.4), S("C04") + " (tư vấn)", w=W + 20)
    d.w([c03t.right(), c04t.left()], label="Mở")
    tv = d.pop(c[3] + 60, r(9.4) - 2, "Ghi tư vấn", w=W)
    d.w([c04t.right(), tv.left()])
    return d.save()


def flow_cms_2():
    d = F("flow_cms_2", 1200, 800, fs=13)
    r = lambda i: 70 + i * 62
    c = [20, 280, 600, 900]
    W = 250
    c01 = d.box(c[0], r(4.5), S("C01"), w=200)
    doi = d.pop(c[0] + 10, r(5.9), "Đổi mật khẩu tạm", w=180)
    d.w([c01.bottom(), doi.top()])
    lane(d, c[1] - 10, r(0) - 50, 910, r(10) + 60 - (r(0) - 50), "Admin (ADMIN) — mặc định C03")
    c03 = d.box(c[1], r(0), S("C03") + " (chỉ xem)", w=W)
    c08 = d.cont(c[1], r(1) - 8, W, None, S("C08"), ["Người thân", "Hồ sơ NCT"])
    c09 = d.cont(c[1], r(2.25), W, None, S("C09"), ["Gói cước", "Giao dịch"])
    c10 = d.cont(c[1], r(3.5), W, None, S("C10"), ["Kho vòng tay", "Camera"])
    c12 = d.cont(c[1], r(4.75), W, None, S("C12"), ["Nhân sự", "Phân công"])
    c11 = d.box(c[1], r(6), S("C11"), w=W)
    c13 = d.box(c[1], r(7), S("C13"), w=W)
    c14 = d.box(c[1], r(8), S("C14"), w=W)
    c15 = d.box(c[1], r(9), S("C15"), w=W)
    c16 = d.box(c[1], r(10), S("C16"), w=W)
    d.trunk(c01.right(), c[1] - 40, [c03, c08, c09, c10, c12, c11, c13, c14, c15, c16])
    d.text(c[1] - 46, c01.y - 8, "ADMIN", anchor="end", size=11)
    c04 = d.box(c[2], r(0), S("C04") + " (metadata)", w=W)
    d.w([c03.right(), c04.left()], label="Mở")

    def act(cn, dy, txt, w=W):
        """Thao tác của màn cn: popup cột c[2], dy = lệch tâm so với tâm màn."""
        p = d.pop(c[2], cn.cy + dy - 16, txt, w=w, h=32)
        d.w([(cn.x + cn.w, p.cy), p.left()])
        return p
    a1 = act(c08, -19, "Khóa, đặt lại mật khẩu")
    a1b = d.pop(c[3], a1.y, "Mật khẩu tạm (1 lần)", w=230, h=32); d.w([a1.right(), a1b.left()])
    act(c08, 19, "Gỡ máy NCT / gỡ liên kết")
    act(c09, -19, "Thêm / sửa gói")
    act(c09, 19, "Đánh dấu đã hoàn tiền")
    act(c10, -19, "Nhập / gán / thu hồi vòng")
    act(c10, 19, "Vô hiệu hóa camera (lý do)")
    a5 = act(c12, -19, "Thêm nhân sự")
    a5b = d.pop(c[3], a5.y, "Mật khẩu tạm + QR TOTP", w=250, h=32); d.w([a5.right(), a5b.left()])
    act(c12, 19, "Phân công NV + CV")
    act(c11, 0, "Thêm / sửa đội")
    act(c13, 0, "Thêm / sửa / ẩn mục")
    act(c14, 0, "Sửa tham số (lý do)")
    act(c15, 0, "Xuất báo cáo")
    return d.save()


# ======================= DOCX =======================
UC_DIAGRAMS = [
    (uc_elder, "Hình UC-1 – Use case Chế độ NCT (NCT, Vòng tay ElderCare, Dịch vụ AI)"),
    (uc_family_1, "Hình UC-2 – Use case Chế độ người thân: tài khoản, liên kết, camera & sự kiện"),
    (uc_family_2, "Hình UC-3 – Use case Chế độ người thân: gói Premium, sức khỏe & chăm sóc tại nhà"),
    (uc_staff, "Hình UC-4 – Use case Web CMS: Nhân viên theo dõi"),
    (uc_specialist, "Hình UC-5 – Use case Web CMS: Chuyên viên y tế"),
    (uc_admin, "Hình UC-6 – Use case Web CMS: Admin"),
    (uc_system, "Hình UC-7 – Use case do tác nhân hệ thống khởi phát (Dịch vụ AI, Cổng thanh toán, Bộ hẹn giờ)"),
]
FLOWS = [
    (flow_elder, "Hình E – Screen flow Chế độ NCT (E01–E07) và nút chuyển sang Chế độ người thân"),
    (flow_family_1, "Hình F-1 – Screen flow Chế độ người thân: đăng nhập, trang chủ, NCT, camera, sự kiện (F01–F18, F28, F29)"),
    (flow_family_2, "Hình F-2 – Screen flow Chế độ người thân: gói & thanh toán, Premium, chăm sóc tại nhà (F19–F27)"),
    (flow_cms_1, "Hình C-1 – Screen flow Web CMS: menu Nhân viên theo dõi và Chuyên viên y tế"),
    (flow_cms_2, "Hình C-2 – Screen flow Web CMS: menu Admin"),
]
OLD = ["uc_doctor", "flow_doctor", "flow_cms"]


def _img(doc, path, caption):
    from PIL import Image
    w, h = Image.open(path).size
    K.image(doc, path, width_cm=round(min(16, 22 * w / h), 2), caption=caption)


def build():
    os.makedirs(DIA, exist_ok=True)
    for stem in OLD:
        for f in glob.glob(f"{DIA}/{stem}.*"): os.remove(f)
    imgs_uc = [(fn(), cap) for fn, cap in UC_DIAGRAMS]
    imgs_fl = [(fn(), cap) for fn, cap in FLOWS]
    if PROBLEMS:
        print("DIAGRAM PROBLEMS:"); [print("  ", p) for p in PROBLEMS]

    doc = K.open_template("Template2_RDS_Document.docx")
    K.clear_body(doc)
    K.H(doc, "I. Overview", 1)
    K.H(doc, "1. User Requirements", 2)
    K.H(doc, "1.1 Actors", 3)
    K.P(doc, "Các tác nhân (người dùng và hệ thống) tương tác với ElderCare — một app Android hai chế độ (Chế độ NCT, Chế độ người thân) "
             "và Web CMS ba vai trò:")
    K.table(doc, ["#", "Actor", "Description"],
            [(i + 1, a, d) for i, (a, d) in enumerate(ACTORS)], widths_cm=[1, 4, 11], size=10)
    K.P(doc, "Đội hiện trường (xử lý sự cố, chăm sóc tại nhà) và 115 nằm ngoài hệ thống: không đăng nhập, không nhận thông báo; "
             "nhân viên gọi điện cho họ và tự cập nhật trạng thái trên Web CMS.")

    K.H(doc, "1.2 Use Cases", 3)
    K.H(doc, "a. Diagram(s)", 4)
    K.P(doc, "Sơ đồ use case tách theo kênh và actor; mã UC-xx trùng số FR-xx trong SRS, tên UC là tên FR. Chức năng Premium (vòng tay, "
             "trung tâm theo dõi, sức khỏe, chăm sóc tại nhà) chỉ thực hiện được với NCT đang dùng gói Premium. Trên Web CMS, nhân viên và "
             "chuyên viên chỉ xem dữ liệu sức khỏe của NCT Premium mình phụ trách hoặc đang xử lý / được nhờ tư vấn trong ca mở; Admin chỉ thấy metadata.")
    for p, cap in imgs_uc: _img(doc, p, cap)

    K.H(doc, "b. Descriptions", 4)
    K.table(doc, ["ID", "Feature", "Use Case", "Use Case Description"],
            [(u["id"], u["feature"], u["name"], DESC[u["id"][3:]]) for u in UCS], widths_cm=[1.6, 2.9, 3.8, 7.7], size=10)

    K.H(doc, "2. Overall Functionalities", 2)
    K.H(doc, "2.1 Screens Flow", 3)
    K.P(doc, "Hộp chữ nhật là màn hình (mã màn theo FSD), hình elip là popup / hộp thoại / trang ngoài, hộp lớn chứa hộp con là màn có tab "
             "hoặc chế độ hiển thị; hộp nét đứt là màn thuộc chế độ / hình khác; khung nét đứt trong Web CMS là menu của một vai trò "
             "(1 tài khoản = 1 vai trò, mục không thuộc vai trò không hiện). Mũi tên thể hiện điều hướng. Khi mở app: có phiên người thân → F05; "
             "máy đã gắn → E04 (NCT chưa đồng ý → E02); còn lại → E01. Push ALARM (gói Free hoặc ca Premium leo thang) mở F15; "
             "thông báo ca Premium chưa leo thang mở thẳng F16.")
    for p, cap in imgs_fl: _img(doc, p, cap)

    K.H(doc, "2.2 Screen Descriptions", 3)
    K.table(doc, ["#", "Feature", "Screen", "Description"],
            [(i + 1, f"{APP[s['app']]} – {s['feature']}", f"{s['code']} {s['name']}", s["description"]) for i, s in enumerate(SCRS)],
            widths_cm=[1, 3.2, 3.8, 8], size=10)

    K.H(doc, "2.3 Screen Authorization", 3)
    K.P(doc, "Ma trận quyền truy cập màn hình theo vai trò (X = được phép); các dòng thụt lề là thao tác (screen activity) có quyền hẹp hơn "
             "màn hình chứa nó. Mọi người thân của một NCT ngang quyền; cột Free / Premium là gói của NCT đang xem. Trên Web CMS, quyền xem "
             "dữ liệu sức khỏe còn phụ thuộc phân công phụ trách hoặc ca đang mở; Admin chỉ thấy metadata.")
    for title, roles, rows in AUTH_TABLES:
        K.P(doc, title, bold=True)
        n = len(roles); rw = 2.6 if n == 3 else 2.8
        K.table(doc, ["Screen"] + roles,
                [(("      " + lbl) if act else lbl, *["X" if r in rs else "" for r in roles]) for lbl, rs, act in rows],
                widths_cm=[16 - rw * n] + [rw] * n, size=10)

    K.H(doc, "2.4 Non-UI Functions", 3)
    K.P(doc, "Các chức năng chạy nền, dịch vụ hệ thống và tác vụ định kỳ (module jobs) không có giao diện:")
    K.table(doc, ["#", "Feature", "System Function", "Description"],
            [(i + 1, f, fn, d) for i, (f, fn, d) in enumerate(NONUI)], widths_cm=[1, 2.6, 4, 8.4], size=10)

    os.makedirs(ROOT + "/parts", exist_ok=True)
    out = ROOT + "/parts/rds_1_overview.docx"
    doc.save(out)
    print(out, f"{len(ACTORS)} actors, {len(UCS)} UC, {len(SCRS)} screens, {len(NONUI)} non-UI, "
          f"{len(imgs_uc) + len(imgs_fl)} diagrams")


if __name__ == "__main__":
    build()
