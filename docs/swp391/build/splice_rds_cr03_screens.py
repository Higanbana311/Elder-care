"""CR-03 v2.1: thay RDS §2.2 Screen Descriptions và §2.3 Screen Authorization theo FSD v2.1
trong out/ElderCare2_RDS_Document.docx (chỉ 2 mục này). Chạy: python -I -X utf8 splice_rds_cr03_screens.py"""
import re, random, shutil, zipfile
from html import escape

ROOT = r"D:/duAnCaNhan/ElderCare/docs/swp391"
DOCX = ROOT + "/out/ElderCare2_RDS_Document.docx"
BACKUP = ROOT + "/out/ElderCare2_RDS_Document_before-screens-v2.1.docx"

E, FA, RS, CM = "Chế độ NCT", "Chế độ người thân", "Chế độ nhân viên hiện trường", "Web CMS"
SCREENS = [
    (E, "E01 Gắn máy (quét QR)", "Màn mở đầu khi máy chưa gắn và chưa có phiên: khung camera quét QR do máy người thân hiện (F07) kèm hướng dẫn, nút nhỏ \"Đăng nhập\" sang F01. Quét đúng → lưu khóa thiết bị → E02; mã hết hạn / sai → báo lỗi bằng chữ to và giọng nói."),
    (E, "E02 Kiểm tra quyền", "Danh sách 4 quyền chữ to (Vị trí, Thông báo, Bluetooth, chạy nền) với nút \"Cho phép\"; \"Xong\" bật khi đủ Vị trí + Thông báo → khởi động dịch vụ nền (vòng tay, nhịp tim), gửi push token → E03."),
    (E, "E03 Màn hình chính (SOS)", "Tên NCT, giờ, nút SOS đỏ chiếm nửa màn (giữ CFG-12 giây, có vòng tiến trình và rung), trạng thái vòng tay, dòng báo khi không có gói, banner thiếu quyền (→ E02). Giữ đủ → lấy GPS, gửi SOS → E04."),
    (E, "E04 Trạng thái trợ giúp", "Chữ rất to + giọng nói theo trạng thái: đang gửi, đã gửi (trung tâm đang xem), đã báo người thân (không có gói), \"Người hỗ trợ đang đến\" (push INCIDENT_DISPATCHED). Nút \"Về màn hình chính\"; push INCIDENT_CLOSED tự về E03."),
    (FA + " – Tài khoản", "F01 Đăng nhập", "SĐT, mật khẩu, nút Đăng nhập, link \"Quên mật khẩu\" (hộp thoại số hỗ trợ), \"Đăng ký\" (→ F02), \"Quay lại\" (→ E01). Đăng nhập theo vai trò: người thân → F04, nhân viên hiện trường → R01; tài khoản CMS bị từ chối."),
    (FA + " – Tài khoản", "F02 Đăng ký", "Họ tên, ngày sinh, SĐT, mật khẩu, nhập lại, ô đồng ý điều khoản; nút Đăng ký bật khi đủ → tạo tài khoản, đăng nhập, vào F04 trống với nút \"Thêm người cao tuổi\". Không OTP."),
    (FA + " – Tài khoản", "F03 Tài khoản", "Dùng chung người thân và nhân viên hiện trường: sửa họ tên, ngày sinh (SĐT, vai trò chỉ xem), đổi mật khẩu, đăng xuất. Khi bị buộc đổi mật khẩu chỉ hiện form đổi mật khẩu."),
    (FA + " – Hồ sơ NCT", "F04 Trang chủ – danh sách NCT", "Tab đầu của thanh dưới: thẻ mỗi NCT (tên, tuổi, gói, máy NCT đã gắn chưa, chấm đỏ khi có sự cố mở); nút \"+\" → F05; chạm thẻ → F06."),
    (FA + " – Hồ sơ NCT", "F05 Thêm / sửa NCT", "Họ tên*, ngày sinh*, giới tính, địa chỉ* (dùng cho cứu hộ), SĐT NCT, ghi chú; chế độ sửa có \"Xóa hồ sơ\" (xác nhận; không xóa được khi còn gói hiệu lực)."),
    (FA + " – Hồ sơ NCT", "F06 Trang NCT", "Thông tin NCT + gói; thẻ sự cố đang mở (→ F19); thẻ máy NCT (gắn → F07, gỡ máy); lưới mục: Hồ sơ y tế, Camera, Vòng tay, Nhịp tim (khóa nếu không Advanced), Gói dịch vụ, Lịch sử sự cố."),
    (FA + " – Hồ sơ NCT", "F07 Gắn máy NCT (hiện QR)", "QR một lần + đồng hồ đếm ngược CFG-01 và hướng dẫn cho máy NCT quét; tự hỏi trạng thái mỗi 2 giây, gắn xong → \"Đã gắn máy\" → F06; hết hạn → nút \"Tạo mã mới\"."),
    (FA + " – Hồ sơ NCT", "F08 Hồ sơ y tế", "Bản ghi y tế nhóm theo loại (bệnh nền, tiền sử, dị ứng, thuốc, khác): nội dung, ngày ghi nhận, biểu tượng tệp; nút \"+\" / chạm mục → F09."),
    (FA + " – Hồ sơ NCT", "F09 Thêm / sửa hồ sơ y tế", "Loại*, nội dung*, ngày ghi nhận, tệp đính kèm (chụp ảnh / chọn tệp, lưu Cloudinary); Lưu, Xóa (xóa cả tệp)."),
    (FA + " – Camera & vòng tay", "F10 Camera", "Danh sách camera: tên, phòng, trạng thái (hoạt động / mất kết nối / tắt giám sát), lần hoạt động cuối, nút \"Xem trực tiếp\" (→ F12); chạm → F11; nút \"+\" ẩn khi đủ CFG-14 camera."),
    (FA + " – Camera & vòng tay", "F11 Thêm / sửa camera", "Tên*, vị trí phòng*, địa chỉ RTSP* (khi sửa hiện dạng ẩn + \"Nhập lại\"), công tắc giám sát; Lưu, Xóa; vượt số camera → CAMERA_LIMIT."),
    (FA + " – Camera & vòng tay", "F12 Xem trực tiếp", "Khung video HLS 16:9, tên camera, đồng hồ còn lại của phiên xem (CFG-11), \"Xem tiếp\" khi hết hạn, toàn màn hình; camera mất kết nối → khối lỗi + \"Thử lại\"."),
    (FA + " – Camera & vòng tay", "F13 Vòng tay", "Gói Advanced. Chưa có vòng: quét QR / nhập mã vòng trên hộp. Đã có: mã, model, trạng thái kết nối, đang đeo, pin, lần cuối có dữ liệu, nút \"Gỡ vòng tay\"."),
    (FA + " – Camera & vòng tay", "F14 Nhịp tim", "Gói Advanced. Số nhịp tim mới nhất (đỏ nếu ngoài ngưỡng CFG-02, làm mới mỗi CFG-04), tab 1 giờ / 24 giờ / 7 ngày với biểu đồ và dải ngưỡng, số lần ngoài ngưỡng."),
    (FA + " – Gói & thanh toán", "F15 Gói dịch vụ", "Gói hiện tại (loại, hạn, số ngày còn lại), bảng so sánh Basic / Advanced, các gói đang bán (nút \"Chọn\" → F16; khác loại gói đang hiệu lực thì mờ), lịch sử đăng ký."),
    (FA + " – Gói & thanh toán", "F16 Đăng ký gói", "Tóm tắt NCT, gói, ngày bắt đầu → kết thúc, số tiền; 2 ô đồng ý bắt buộc (điều khoản, cho nhân viên xem camera và sức khỏe); chọn VNPay / MoMo → mở trang cổng."),
    (FA + " – Gói & thanh toán", "F17 Kết quả thanh toán", "Hỏi trạng thái đơn mỗi 2 giây tối đa 60 giây: thành công (gói hiệu lực đến ngày…) → \"Về trang NCT\"; thất bại → \"Thử lại\" (→ F16); chưa có kết quả → báo sẽ thông báo sau."),
    (FA + " – Sự cố", "F18 Lịch sử sự cố", "Lọc theo NCT và thời gian; mỗi dòng: nguồn (Camera / Nhịp tim / SOS / Nhân viên), thời gian, kết quả (đang xử lý, không cần xử lý, đã cứu hộ, gọi xe ngoài, người thân tự xử lý); chạm → F19."),
    (FA + " – Sự cố", "F19 Chi tiết sự cố & phản hồi", "Nguồn, thời gian, ảnh / clip, bản đồ vị trí, nhịp tim lúc phát hiện, dòng thời gian xử lý. Khi sự cố chưa đóng có thẻ phản hồi \"Tôi tự xử lý được\" (xác nhận → đóng sự cố, hủy nhiệm vụ nếu có) / \"Cần trung tâm hỗ trợ\"."),
    (FA + " – Thông báo", "F20 Thông báo", "Dùng chung người thân và nhân viên hiện trường: danh sách thông báo mới nhất trước, chưa đọc in đậm; chạm → đánh dấu đã đọc và mở màn liên quan (F19 / R02 / F15 / F06)."),
    (RS, "R01 Nhiệm vụ", "Tab đầu của nhân viên hiện trường: công tắc lớn Rảnh / Bận (khóa ở Bận khi đang có nhiệm vụ), thẻ nhiệm vụ đang chạy (NCT, địa chỉ, trạng thái) → R02; chuông góc trên → F20."),
    (RS, "R02 Chi tiết nhiệm vụ", "Thông tin NCT, nguồn sự cố, địa chỉ + \"Chỉ đường\" (Google Maps), nút gọi NCT / nhân viên theo dõi, ghi chú y tế quan trọng; nút bước lớn \"Bắt đầu xử lý\" → \"Hoàn tất\" (ghi chú tùy chọn); nhiệm vụ bị hủy → hộp thoại lý do → R01."),
    (RS, "R03 Lịch sử cứu hộ", "Nhiệm vụ đã hoàn tất / bị hủy của mình, mới nhất trước: NCT, địa chỉ, ngày, kết quả, thời gian giao → hoàn tất."),
    (CM + " – Tài khoản", "C01 Đăng nhập CMS", "SĐT, mật khẩu, \"Quên mật khẩu\" (hộp thoại liên hệ). Nhân viên theo dõi → C04; Admin → C02; tài khoản app bị từ chối."),
    (CM + " – Tài khoản", "C02 Xác thực TOTP", "Admin: lần đầu hiện QR + secret để cài ứng dụng xác thực; các lần sau chỉ ô nhập 6 số (tự gửi khi đủ) → C09; sai → xóa ô; mã tạm hết hạn → C01."),
    (CM + " – Tài khoản", "C03 Tài khoản", "Hồ sơ cá nhân, đổi mật khẩu, đăng xuất (như F03, giao diện web)."),
    (CM + " – Theo dõi", "C04 Bảng theo dõi NCT", "Bảng NCT được giao + NCT có gói chưa phân công: gói, nhịp tim (đỏ nếu ngoài ngưỡng), camera, vòng tay, máy NCT, sự cố đang mở (nút \"Xử lý\" → C07); dòng có sự cố lên đầu; cập nhật realtime; chạm → C05."),
    (CM + " – Theo dõi", "C05 Chi tiết NCT", "Trái: thông tin NCT, người thân (nút gọi), gói, hồ sơ y tế. Phải: lưới camera xem trực tiếp, nhịp tim (số mới nhất + biểu đồ), sự cố gần đây. Nút \"Tạo sự cố\" (ghi chú) khi NCT chưa có sự cố mở → C07."),
    (CM + " – Sự cố", "C06 Cảnh báo đang mở", "Bảng sự cố đang mở: thời gian, NCT, nguồn, trạng thái (Mới nhấp nháy / Đang xử lý), phản hồi người thân, nhiệm vụ; \"Mở\" → C07. Mọi màn CMS hiện thông báo nổi + âm báo lặp khi có sự cố mới."),
    (CM + " – Sự cố", "C07 Xử lý sự cố", "3 cột: thông tin NCT + hồ sơ y tế; bằng chứng (ảnh / clip, bản đồ, nhịp tim, camera trực tiếp); hành động theo trạng thái: Xử lý → Điều nhân viên hiện trường (danh sách Rảnh) / Ghi nhận gọi xe bên ngoài / Đóng — không cần xử lý / Hủy nhiệm vụ. Hiện phản hồi người thân realtime, không phải chờ."),
    (CM + " – Sự cố", "C08 Lịch sử sự cố", "Sự cố đã đóng của NCT được giao, lọc theo NCT / nguồn / kết quả / thời gian: thời gian xử lý, người xử lý; chạm → C07 chỉ đọc."),
    (CM + " – Quản trị", "C09 Người dùng", "Bảng người thân (họ tên, SĐT, ngày đăng ký, số NCT, trạng thái); ngăn chi tiết: hồ sơ, danh sách NCT (tên, gói); Khóa (lý do) / Mở khóa / Đặt lại mật khẩu (mật khẩu tạm hiện 1 lần)."),
    (CM + " – Quản trị", "C10 Nhân viên", "Bảng nhân viên theo dõi, nhân viên hiện trường, Admin (số NCT được giao, Rảnh / Bận); \"Thêm nhân viên\" (vai trò, họ tên, SĐT → mật khẩu tạm); sửa, khóa / mở khóa, đặt lại mật khẩu."),
    (CM + " – Quản trị", "C11 Gói dịch vụ", "Bảng gói (tên, loại, thời hạn, giá, số đăng ký hiệu lực, đang bán); form thêm / sửa (loại khóa khi sửa), công tắc đang bán."),
    (CM + " – Quản trị", "C12 Thiết bị", "Tab Vòng tay: mã, model, trạng thái, NCT, pin; nhập vòng tay, đánh dấu hỏng, thu hồi. Tab Camera: NCT, tên, phòng, trạng thái — chỉ xem, không xem hình."),
    (CM + " – Quản trị", "C13 Phân công NCT", "Tab Chưa phân công (số đếm đỏ trên menu; lý do: mới kích hoạt / nhân viên đã bị khóa) và Đã phân công (lọc theo nhân viên); chọn nhiều NCT → \"Giao cho…\" nhân viên theo dõi; sự cố đang mở chuyển theo."),
    (CM + " – Quản trị", "C14 Báo cáo thống kê", "Chọn khoảng thời gian; thẻ số (người thân, NCT, gói hiệu lực, doanh thu), biểu đồ doanh thu, sự cố theo nguồn / kết quả, thời gian xử lý (trung bình / P90), tỷ lệ báo nhầm và người thân tự xử lý; \"Xuất CSV\"."),
]

AUTH_INTRO = ("Ma trận quyền truy cập màn hình theo vai trò (X = được phép); các dòng thụt lề là thao tác (screen activity) có quyền hẹp hơn màn "
              "hình chứa nó. Quyền luôn kiểm tra ở server theo cả vai trò và quan hệ dữ liệu: người thân chỉ thao tác NCT của mình; nhân viên "
              "theo dõi chỉ thấy NCT được giao (và NCT có gói chưa phân công); nhân viên hiện trường chỉ thấy nhiệm vụ của mình; Admin không xem "
              "camera, nhịp tim, hồ sơ y tế. F13, F14 cần gói Advanced; NCT không có gói còn hiệu lực thì không được trung tâm theo dõi.")
U, N, G, F_, R_, M_, A_ = "Máy chưa gắn", "NCT (máy đã gắn)", "Khách", "Người thân", "NV hiện trường", "NV theo dõi", "Admin"
AUTH = [
    ("Chế độ NCT (máy NCT, không đăng nhập)", [U, N], [
        ("E01 Gắn máy (quét QR)", {U}, 0), ("Quét QR từ máy người thân (F07)", {U}, 1), ("\"Đăng nhập\" (→ F01)", {U}, 1),
        ("E02 Kiểm tra quyền", {N}, 0), ("E03 Màn hình chính (SOS)", {N}, 0), ("Giữ SOS 3 giây", {N}, 1),
        ("E04 Trạng thái trợ giúp", {N}, 0)]),
    ("Chế độ người thân & Chế độ nhân viên hiện trường", [G, F_, R_], [
        ("F01 Đăng nhập", {G}, 0), ("Quên mật khẩu (số hỗ trợ)", {G}, 1), ("F02 Đăng ký", {G}, 0),
        ("F03 Tài khoản", {F_, R_}, 0), ("Sửa hồ sơ, đổi mật khẩu, đăng xuất", {F_, R_}, 1),
        ("F04 Trang chủ – danh sách NCT", {F_}, 0), ("F05 Thêm / sửa NCT", {F_}, 0), ("Xóa hồ sơ NCT (không còn gói hiệu lực)", {F_}, 1),
        ("F06 Trang NCT", {F_}, 0), ("Gỡ máy NCT", {F_}, 1), ("F07 Gắn máy NCT (hiện QR)", {F_}, 0),
        ("F08 Hồ sơ y tế", {F_}, 0), ("F09 Thêm / sửa hồ sơ y tế", {F_}, 0),
        ("F10 Camera", {F_}, 0), ("F11 Thêm / sửa camera", {F_}, 0), ("F12 Xem trực tiếp", {F_}, 0),
        ("F13 Vòng tay (gói Advanced)", {F_}, 0), ("Ghép / gỡ vòng tay", {F_}, 1), ("F14 Nhịp tim (gói Advanced)", {F_}, 0),
        ("F15 Gói dịch vụ", {F_}, 0), ("F16 Đăng ký gói", {F_}, 0), ("Thanh toán VNPay / MoMo", {F_}, 1),
        ("F17 Kết quả thanh toán", {F_}, 0), ("F18 Lịch sử sự cố", {F_}, 0), ("F19 Chi tiết sự cố & phản hồi", {F_}, 0),
        ("\"Tôi tự xử lý được\" / \"Cần trung tâm hỗ trợ\" (sự cố chưa đóng)", {F_}, 1),
        ("F20 Thông báo", {F_, R_}, 0), ("R01 Nhiệm vụ", {R_}, 0), ("Bật Rảnh / Bận (không có nhiệm vụ đang chạy)", {R_}, 1),
        ("R02 Chi tiết nhiệm vụ", {R_}, 0), ("\"Bắt đầu xử lý\" → \"Hoàn tất\" (nhiệm vụ của mình)", {R_}, 1),
        ("R03 Lịch sử cứu hộ", {R_}, 0)]),
    ("Web CMS", [M_, A_], [
        ("C01 Đăng nhập CMS", {M_, A_}, 0), ("C02 Xác thực TOTP", {A_}, 0), ("C03 Tài khoản", {M_, A_}, 0),
        ("C04 Bảng theo dõi NCT", {M_}, 0), ("C05 Chi tiết NCT", {M_}, 0), ("Xem camera trực tiếp", {M_}, 1),
        ("Tạo sự cố", {M_}, 1), ("C06 Cảnh báo đang mở", {M_}, 0), ("C07 Xử lý sự cố", {M_}, 0),
        ("Xử lý, điều NV hiện trường, gọi xe ngoài, đóng, hủy nhiệm vụ", {M_}, 1), ("C08 Lịch sử sự cố", {M_}, 0),
        ("C09 Người dùng", {A_}, 0), ("Khóa / mở khóa, đặt lại mật khẩu", {A_}, 1),
        ("C10 Nhân viên", {A_}, 0), ("Thêm, khóa / mở khóa, đặt lại mật khẩu", {A_}, 1),
        ("C11 Gói dịch vụ", {A_}, 0), ("C12 Thiết bị", {A_}, 0), ("Nhập / đánh dấu hỏng / thu hồi vòng tay", {A_}, 1),
        ("C13 Phân công NCT", {A_}, 0), ("C14 Báo cáo thống kê", {A_}, 0), ("Xuất CSV", {A_}, 1)]),
]
assert len(SCREENS) == 41


def text_of(b): return "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", b))
T = r'(<w:t xml:space="preserve">)[^<]*(</w:t>)'


def main():
    shutil.copyfile(DOCX, BACKUP)
    zin = zipfile.ZipFile(BACKUP)
    files = {n: zin.read(n) for n in zin.namelist()}
    x = files["word/document.xml"].decode("utf8")
    used = set(re.findall(r'w14:paraId="([0-9A-F]{8})"', x))
    rnd = random.Random(22)

    def pid(m):
        while True:
            v = "%08X" % rnd.randrange(1, 0x7FFFFFFF)
            if v not in used: used.add(v); return f'w14:paraId="{v}"'
    fresh = lambda s: re.sub(r'w14:paraId="[0-9A-F]{8}"', pid, s)

    def put(xml, vals):
        it = iter(vals)
        return re.sub(T, lambda m: m.group(1) + escape(next(it)) + m.group(2), xml)

    blocks = list(re.finditer(r"<w:p[ >].*?</w:p>|<w:p/>|<w:tbl>.*?</w:tbl>", x, flags=re.S))
    idx = lambda s: next(i for i, m in enumerate(blocks) if text_of(m.group()) == s)
    i22, i23, i24 = idx("2.2 Screen Descriptions"), idx("2.3 Screen Authorization"), idx("2.4 Non-UI Functions")

    # ---- 2.2: bảng 4 cột, nhân bản hàng mẫu
    t = blocks[i22 + 1].group()
    rows = re.findall(r"<w:tr[ >].*?</w:tr>", t, flags=re.S)
    assert len(re.findall(T, rows[1])) == 4
    body = "".join(fresh(put(rows[1], [str(i + 1), f, s, d])) for i, (f, s, d) in enumerate(SCREENS))
    t22 = t[:t.index("<w:tr")] + rows[0] + body + "</w:tbl>"

    # ---- 2.3: đoạn giới thiệu + 3 cặp (tiêu đề đậm, bảng) dựng lại theo số cột mới
    sec = [m.group() for m in blocks[i23 + 1:i24]]
    intro = put(sec[0], [AUTH_INTRO] + [""] * (len(re.findall(T, sec[0])) - 1))
    titles = [b for b in sec[1:] if b.startswith("<w:p") and text_of(b)]
    tables = [b for b in sec if b.startswith("<w:tbl>")]
    empty_p = next(b for b in sec if b.startswith("<w:p") and not text_of(b))
    assert len(titles) == 3 and len(tables) == 3
    tb = tables[1]
    trs = re.findall(r"<w:tr[ >].*?</w:tr>", tb, flags=re.S)
    tcs_h = re.findall(r"<w:tc>.*?</w:tc>", trs[0], flags=re.S)
    tcs_b = re.findall(r"<w:tc>.*?</w:tc>", trs[1], flags=re.S)  # F01 | X | trống | trống
    h_cell, txt_cell, x_cell, e_cell = tcs_h[0], tcs_b[0], tcs_b[1], tcs_b[2]
    tr_open = trs[1][:trs[1].index("<w:tc>")]
    out = [intro]
    for k, (title, roles, rws) in enumerate(AUTH):
        out.append(fresh(put(titles[k], [title] + [""] * (len(re.findall(T, titles[k])) - 1))))
        n = len(roles); rw = 1474 if n == 3 else 1700
        grid = "".join(f'<w:gridCol w:w="{v}"/>' for v in [9071 - rw * n] + [rw] * n)
        pr = tables[k][:tables[k].index("<w:tblGrid>")]
        hdr = tr_open + "".join(put(h_cell, [v]) for v in ["Screen"] + roles) + "</w:tr>"
        rr = []
        for lbl, rs, act in rws:
            cells = [put(txt_cell, [("      " + lbl) if act else lbl])] + [x_cell if r in rs else e_cell for r in roles]
            rr.append(tr_open + "".join(cells) + "</w:tr>")
        out.append(fresh(pr + f"<w:tblGrid>{grid}</w:tblGrid>" + hdr + "".join(rr) + "</w:tbl>"))
        out.append(fresh(empty_p))

    s0, e0 = blocks[i23 + 1].start(), blocks[i24 - 1].end()
    x = x[:s0] + "".join(out) + x[e0:]
    tb22 = blocks[i22 + 1]
    x = x[:tb22.start()] + t22 + x[tb22.end():]
    files["word/document.xml"] = x.encode("utf8")
    with zipfile.ZipFile(DOCX, "w", zipfile.ZIP_DEFLATED) as zo:
        for nme in zin.namelist(): zo.writestr(nme, files[nme])
    print(f"2.2: {len(SCREENS)} màn; 2.3: " + ", ".join(f"{a[0]} {len(a[2])} dòng" for a in AUTH))


if __name__ == "__main__":
    main()
