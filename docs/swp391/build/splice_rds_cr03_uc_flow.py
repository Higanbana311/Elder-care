"""CR-03 v2.1: thay bảng RDS §1.4.2 Descriptions và §2.1 Screens Flow trong out/ElderCare2_RDS_Document.docx
(giữ nguyên phần nhóm đã sửa). Ảnh lấy từ diagrams/flow_*.png (build_rds_cr03_flows.py).
Chạy: python -I -X utf8 splice_rds_cr03_uc_flow.py"""
import re, random, shutil, zipfile
from html import escape
from PIL import Image

ROOT = r"D:/duAnCaNhan/ElderCare/docs/swp391"
DOCX = ROOT + "/out/ElderCare2_RDS_Document.docx"
BACKUP = ROOT + "/out/ElderCare2_RDS_Document_before-uc-flow-v2.1.docx"

M1, M2, M3, M4 = "Tài khoản", "Hồ sơ NCT & thiết bị", "Gói & thanh toán", "Phát hiện sự cố"
M5, M6, M7, M8 = "Theo dõi & xử lý sự cố", "Nhân viên hiện trường", "Thông báo", "Quản trị (Admin)"
UC = [
    ("01", M1, "Đăng ký tài khoản người thân (Register)",
     "Khách mở F02 từ màn đăng nhập, nhập họ tên, ngày sinh, SĐT, mật khẩu, tick đồng ý điều khoản → tài khoản người thân ACTIVE kèm hồ sơ cá nhân, tự đăng nhập vào F04. Không OTP; SĐT đã có → báo lỗi, không tạo dữ liệu."),
    ("02", M1, "Đăng nhập / đăng xuất (Log In; Log In to CMS)",
     "App (F01): SĐT + mật khẩu → người thân vào F04, nhân viên hiện trường vào R01. CMS (C01): nhân viên theo dõi vào C04, Admin sang bước TOTP. Sai CFG-10 lần → khóa tạm. Máy đã gắn làm máy NCT luôn mở E03; đăng xuất về E01 / C01."),
    ("03", M1, "Xác thực TOTP cho Admin (Verify TOTP Code)",
     "Sau bước mật khẩu, Admin nhập mã 6 số từ ứng dụng xác thực ở C02; lần đầu quét QR để bật TOTP. Sai mã tính vào số lần sai; mã tạm hết hạn → về C01."),
    ("04", M1, "Quên / đổi mật khẩu",
     "Quên: F01 / C01 hiện hướng dẫn liên hệ trung tâm; Admin xác minh rồi đặt lại, cấp mật khẩu tạm và buộc đổi ở lần đăng nhập sau. Đổi (F03 / C03): mật khẩu hiện tại + mới + nhập lại; các phiên khác hết hiệu lực."),
    ("05", M1, "Hồ sơ cá nhân (Profile)",
     "Mỗi tài khoản có một hồ sơ (họ tên, ngày sinh); xem / sửa ở F03 (app) hoặc C03 (CMS). SĐT và vai trò chỉ xem."),
    ("10", M2, "Quản lý hồ sơ NCT (Manage Elderly Profile; View Elderly Profile List)",
     "Người thân xem danh sách NCT (F04: gói, máy NCT, sự cố mở), thêm / sửa hồ sơ (F05: họ tên, ngày sinh, giới tính, địa chỉ, SĐT, ghi chú), mở trang NCT (F06). Không xóa được khi NCT còn gói hiệu lực."),
    ("11", M2, "Quản lý hồ sơ y tế (Medical Record)",
     "Người thân thêm / sửa / xóa bản ghi y tế (bệnh nền, tiền sử, dị ứng, thuốc, khác; tệp đính kèm lưu Cloudinary) ở F08–F09; nhân viên theo dõi được giao chỉ xem ở C05 / C07."),
    ("12", M2, "Gắn điện thoại NCT bằng QR (Pair Elderly Phone; Generate / Scan Pairing QR Code)",
     "Theo BP 1.2.1: người thân bấm \"Gắn máy\" ở F06 → F07 hiện QR một lần có hạn → máy NCT ở E01 quét → hệ thống cấp khóa thiết bị, máy cũ mất hiệu lực → máy NCT qua E02 vào E03, F07 tự báo \"Đã gắn máy\". Mã hết hạn → tạo mã mới."),
    ("13", M2, "Quản lý camera (Manage Cameras; View Camera List)",
     "Người thân thêm / sửa / xóa camera IP (tên, vị trí phòng, địa chỉ RTSP lưu mã hóa, bật / tắt giám sát) ở F10–F11; tối đa CFG-14 camera / NCT; dịch vụ AI nhận danh sách mới ≤ 60 giây."),
    ("14", M2, "Ghép vòng tay (Pair Wearable Device)",
     "Gói Advanced: người thân quét QR mã vòng trên hộp ở F13 → vòng trong kho được gán cho NCT; máy NCT tự kết nối BLE với vòng có mã đó. Gỡ vòng → vòng về kho. Gói Basic → PLAN_REQUIRED."),
    ("20", M3, "Xem danh sách gói (View Service Package List)",
     "F15 hiện gói hiện tại của NCT (loại, hạn, số ngày còn lại), bảng so sánh Basic / Advanced, các gói đang bán và lịch sử đăng ký."),
    ("21", M3, "Đăng ký gói & thanh toán (Subscribe Service Package; Accept Terms & Camera Consent; Make Payment)",
     "Người thân chọn gói → F16 xem ngày bắt đầu / kết thúc dự kiến, tick đồng ý điều khoản và cho nhân viên xem camera, chọn VNPay / MoMo → thanh toán trên trang cổng → F17 chờ kết quả. Khác loại gói đang hiệu lực → từ chối."),
    ("22", M3, "Kích hoạt gói qua IPN & hiệu lực gói (Payment Gateway)",
     "Cổng gửi IPN: kiểm tra chữ ký và số tiền, cập nhật đơn PAID và gói ACTIVE trong một transaction (idempotent), push SUBSCRIPTION_ACTIVE; NCT chưa phân công hiện ở danh sách chờ của Admin. Hết hạn → NCT tự ngừng được theo dõi."),
    ("30", M4, "Phát hiện ngã qua camera (AI Detection Service)",
     "Dịch vụ AI đọc RTSP các camera của NCT có gói, phát hiện ngã → gửi ảnh + clip 10 giây; backend lưu Cloudinary, tạo sự cố nguồn CAMERA (hoặc gộp vào sự cố đang mở), báo CMS và push INCIDENT_NEW cho người thân."),
    ("31", M4, "Thu nhịp tim & phát hiện bất thường (Wearable Device)",
     "Gói Advanced: máy NCT nhận nhịp tim, trạng thái đeo, pin qua BLE và gửi theo chu kỳ (đệm khi mất mạng). Mọi bản ghi trong cửa sổ CFG-03 đều ngoài ngưỡng → tạo sự cố nguồn HEART_RATE."),
    ("32", M4, "Gửi SOS kèm GPS (Send SOS Alert; Share GPS Location)",
     "NCT giữ nút SOS ở E03 đủ thời gian → lấy GPS → gửi; có gói → sự cố nguồn SOS có vị trí, không gói → chỉ báo người thân. E04 đọc trạng thái bằng giọng nói; mất mạng tự gửi lại. Không tự gọi điện."),
    ("33", M4, "Trạng thái thiết bị (IP Camera, Wearable Device)",
     "Theo dõi camera ONLINE / OFFLINE, vòng tay (đeo, pin, lần cuối có dữ liệu), máy NCT (lần cuối gọi API); mất kết nối hoặc pin yếu → thông báo người thân; hiển thị ở F06, F10, F13, C04, C05, C12."),
    ("40", M5, "Danh sách NCT được giao (View Assigned Elderly List)",
     "C04 của nhân viên theo dõi: NCT được giao và NCT có gói chưa phân công; nhịp tim mới nhất, trạng thái thiết bị, sự cố đang mở (lên đầu); cập nhật realtime. Chạm dòng → C05; từ C05 có thể tạo sự cố thủ công."),
    ("41", M5, "Xem camera trực tiếp (View Live Camera)",
     "Người thân (F12) và nhân viên theo dõi được giao (C05, C07) xem luồng HLS bằng phiên xem có hạn CFG-11; camera mất kết nối → LIVE_NOT_AVAILABLE."),
    ("42", M5, "Xem dữ liệu sức khỏe (View Health Data)",
     "Nhịp tim (Advanced): giá trị mới nhất, biểu đồ 1 giờ / 24 giờ / 7 ngày ở F14 / C05; hồ sơ y tế ở F08 / C05. Không có Advanced → thẻ khóa."),
    ("43", M5, "Nhận cảnh báo sự cố (Receive Incident Alert)",
     "Sự cố mới → CMS của nhân viên được giao (hoặc mọi nhân viên nếu NCT chưa phân công) hiện thông báo nổi + âm báo lặp; C06 liệt kê sự cố đang mở kèm phản hồi của người thân; \"Mở\" → C07."),
    ("44", M5, "Xử lý sự cố (Handle Incident Alert; View Incident Details; Dispatch Response Staff; Record External Vehicle Call; Close Alert)",
     "Theo BP 1.2.2: nhân viên bấm \"Xử lý\" ở C07 (không phải chờ người thân trả lời), xem chi tiết, camera, hồ sơ y tế, rồi điều nhân viên hiện trường đang Rảnh (người trước thắng), ghi nhận gọi xe bên ngoài (CLOSED EXTERNAL) hoặc đóng không cần xử lý (NO_ACTION); hủy nhiệm vụ khi cần. Mọi kết quả → push thông báo hoàn tất."),
    ("45", M5, "Lịch sử sự cố (View Incident History)",
     "Người thân xem sự cố của NCT mình (F18 → F19: nguồn, ảnh / clip, kết quả, nhiệm vụ cứu hộ, không có ghi chú nội bộ); nhân viên theo dõi xem sự cố của NCT được giao ở C08 → C07 chỉ đọc."),
    ("46", M5, "Người thân phản hồi sự cố (Receive Incident Notification; Cancel Assignment)",
     "Push INCIDENT_NEW → F19 hỏi \"Bạn có tự xử lý được không?\". \"Tôi tự xử lý được\" (xác nhận) → hủy nhiệm vụ đang chạy nếu có, báo nhân viên hiện trường (MISSION_CANCELLED), sự cố CLOSED FAMILY_HANDLED. \"Cần trung tâm hỗ trợ\" → C06 / C07 hiện nhãn. Không trả lời không chặn xử lý."),
    ("50", M6, "Cập nhật trạng thái sẵn sàng (Update Availability Status)",
     "Nhân viên hiện trường bật Rảnh / Bận ở R01; đang có nhiệm vụ thì không chuyển sang Rảnh được. Hệ thống tự chuyển Bận khi được giao, Rảnh khi nhiệm vụ hoàn tất / bị hủy, Bận khi đăng xuất."),
    ("51", M6, "Nhận & xem nhiệm vụ cứu hộ (View Assigned Rescue Request)",
     "Push MISSION_ASSIGNED → R02: thông tin NCT, địa chỉ + nút chỉ đường, vị trí GPS, nút gọi NCT / nhân viên theo dõi, ghi chú y tế quan trọng; R01 luôn hiện nhiệm vụ đang chạy."),
    ("52", M6, "Cập nhật trạng thái cứu hộ (Update Rescue Status)",
     "R02 có một nút theo bước: \"Bắt đầu xử lý\" (HANDLING) → \"Hoàn tất\" (COMPLETED, ghi chú tùy chọn); mỗi bước cập nhật C07 realtime. Hoàn tất → sự cố CLOSED RESCUED, nhân viên về Rảnh. Nhiệm vụ đã bị hủy → báo lỗi."),
    ("53", M6, "Lịch sử cứu hộ (View Rescue History)",
     "R03: các nhiệm vụ đã hoàn tất / bị hủy của mình, mới nhất trước (NCT, địa chỉ, thời gian giao → hoàn tất, lý do hủy)."),
    ("55", M7, "Thông báo (View Notifications — FCM)",
     "Hệ thống gửi push FCM qua một hàm duy nhất và lưu bản ghi thông báo; người thân và nhân viên hiện trường xem ở F20, chạm → F19 / R02 / F15 / F06. Máy NCT: INCIDENT_DISPATCHED → E04 \"Người hỗ trợ đang đến\", INCIDENT_CLOSED → về E03."),
    ("60", M8, "Quản lý tài khoản người thân (Manage User Accounts; View User Account List; Lock User Account)",
     "C09: tìm, xem chi tiết (hồ sơ, danh sách NCT — không dữ liệu sức khỏe), khóa / mở khóa có lý do (phiên hết hiệu lực ngay), đặt lại mật khẩu tạm."),
    ("61", M8, "Quản lý tài khoản nhân viên (Manage Staff Accounts; View Staff Account List)",
     "C10: tạo nhân viên theo dõi / nhân viên hiện trường / Admin với mật khẩu tạm, sửa họ tên, khóa / mở khóa, đặt lại mật khẩu; phải còn ít nhất 1 Admin hoạt động."),
    ("62", M8, "Quản lý gói dịch vụ (Manage Service Packages)",
     "C11: thêm / sửa gói (tên, loại Basic / Advanced, thời hạn, giá, mô tả, đang bán). Sửa giá không ảnh hưởng đơn đã tạo; gói đã có người mua chỉ ngừng bán, không xóa."),
    ("63", M8, "Quản lý thiết bị (Manage Devices; View Device List)",
     "C12 tab Vòng tay: nhập kho, xem trạng thái, đánh dấu hỏng, thu hồi; tab Camera: chỉ xem trạng thái camera của các NCT (không xem hình)."),
    ("64", M8, "Phân công NCT cho nhân viên theo dõi (Assign Elderly to Monitoring Staff; View Unassigned Elderly List)",
     "C13: tab Chưa phân công (NCT mới kích hoạt gói hoặc nhân viên cũ bị khóa) và Đã phân công; chọn NCT → giao cho nhân viên theo dõi; sự cố đang mở chuyển theo người mới."),
    ("65", M8, "Báo cáo thống kê (View Statistical Reports)",
     "C14: số người dùng, NCT, gói hiệu lực, doanh thu, sự cố theo nguồn / kết quả, thời gian xử lý (trung bình, P90), số nhiệm vụ cứu hộ, tỷ lệ báo nhầm và người thân tự xử lý; xuất CSV."),
]
INTRO = ("Hộp chữ nhật là màn hình (mã màn theo FSD v2.1), hình elip là hộp thoại / trang ngoài / thao tác chính trên màn, "
         "hộp lớn chứa hộp con là màn có tab; hộp nét đứt là màn thuộc hình khác; khung nét đứt là thanh điều hướng / menu của một vai trò. "
         "Mũi tên thể hiện điều hướng, chữ nghiêng là ghi chú. App ElderCare là một APK có ba chế độ: Chế độ NCT (E01–E04, không đăng nhập), "
         "Chế độ người thân (F01–F20) và Chế độ nhân viên hiện trường (R01–R03, dùng chung F01, F03, F20). Web CMS có hai vai trò: "
         "Nhân viên theo dõi và Admin (Admin bắt buộc TOTP). Khi mở app: máy đã gắn làm máy NCT → E03; chưa gắn và có phiên → F04 hoặc R01 "
         "theo vai trò; còn lại → E01.")
FLOWS = [
    ("flow_elder", "Hình E – Screen flow Chế độ NCT (E01–E04)"),
    ("flow_family_1", "Hình F-1 – Screen flow Chế độ người thân: đăng nhập, tài khoản, hồ sơ NCT, gắn máy, hồ sơ y tế, camera, vòng tay (F01–F14)"),
    ("flow_family_2", "Hình F-2 – Screen flow Chế độ người thân: gói & thanh toán, sự cố & phản hồi, thông báo (F15–F20)"),
    ("flow_responder", "Hình R – Screen flow Chế độ nhân viên hiện trường (R01–R03)"),
    ("flow_cms_1", "Hình C-1 – Screen flow Web CMS: Nhân viên theo dõi (C01, C03–C08)"),
    ("flow_cms_2", "Hình C-2 – Screen flow Web CMS: Admin (C01–C03, C09–C14)"),
]


def text_of(b): return "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", b))


def main():
    shutil.copyfile(DOCX, BACKUP)
    zin = zipfile.ZipFile(BACKUP)
    files = {n: zin.read(n) for n in zin.namelist()}
    x = files["word/document.xml"].decode("utf8")
    rels = files["word/_rels/document.xml.rels"].decode("utf8")
    used = set(re.findall(r'w14:paraId="([0-9A-F]{8})"', x))
    rnd = random.Random(21)

    def pid(m):
        while True:
            v = "%08X" % rnd.randrange(1, 0x7FFFFFFF)
            if v not in used: used.add(v); return f'w14:paraId="{v}"'

    blocks = list(re.finditer(r"<w:p[ >].*?</w:p>|<w:p/>|<w:tbl>.*?</w:tbl>", x, flags=re.S))
    i_desc = next(i for i, m in enumerate(blocks) if text_of(m.group()) == "1.4.2. Descriptions")
    i_flow = next(i for i, m in enumerate(blocks) if text_of(m.group()) == "2.1 Screens Flow")
    i_next = next(i for i, m in enumerate(blocks) if text_of(m.group()) == "2.2 Screen Descriptions")
    tbl = blocks[i_desc + 1]
    assert tbl.group().startswith("<w:tbl>") and "Use Case Description" in tbl.group()

    # ---- bảng UC: giữ tblPr + hàng tiêu đề, nhân bản hàng mẫu
    t = tbl.group()
    rows = re.findall(r"<w:tr[ >].*?</w:tr>", t, flags=re.S)
    head, tmpl = t[:t.index("<w:tr")], rows[1]
    cells = re.findall(r'(<w:t xml:space="preserve">)([^<]*)(</w:t>)', tmpl)
    assert len(cells) == 4
    new_rows = []
    for uid, feat, name, desc in UC:
        r, k = tmpl, 0
        def sub(m):
            nonlocal k
            v = [f"UC-{uid}", feat, name, desc][k]; k += 1
            return m.group(1) + escape(v, quote=True) + m.group(3)
        r = re.sub(r'(<w:t xml:space="preserve">)([^<]*)(</w:t>)', sub, r)
        new_rows.append(re.sub(r'w14:paraId="[0-9A-F]{8}"', pid, r))
    new_tbl = head + rows[0] + "".join(new_rows) + "</w:tbl>"

    # ---- screen flow: đoạn giới thiệu + mẫu ảnh + mẫu chú thích
    fb = [m.group() for m in blocks[i_flow + 1:i_next]]
    intro_t = next(b for b in fb if "<w:drawing>" not in b and len(text_of(b)) > 100)
    img_t = next(b for b in fb if "<w:drawing>" in b)
    cap_t = next(b for b in fb if text_of(b).startswith("Hình "))
    intro = re.sub(r'(<w:t xml:space="preserve">)[^<]*(</w:t>)', lambda m: m.group(1) + escape(INTRO) + m.group(2), intro_t, count=1)
    old_rids = re.findall(r'r:embed="(rId\d+)"', "".join(fb))
    nums = [int(v) for v in re.findall(r'Id="rId(\d+)"', rels)]
    nid = max(nums) + 1
    docpr = max(int(v) for v in re.findall(r'<wp:docPr id="(\d+)"', x)) + 1
    out = [intro]
    for stem, cap in FLOWS:
        png = f"{ROOT}/diagrams/{stem}.png"
        w, h = Image.open(png).size
        cx = 5760000; cy = int(cx * h / w)
        if cy > 8100000: cy = 8100000; cx = int(cy * w / h)
        rid, media = f"rId{nid}", f"media/cr03_{stem}.png"; nid += 1
        files["word/" + media] = open(png, "rb").read()
        rels = rels.replace("</Relationships>", f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="{media}"/></Relationships>')
        b = re.sub(r'r:embed="rId\d+"', f'r:embed="{rid}"', img_t)
        b = re.sub(r'cx="\d+" cy="\d+"', f'cx="{cx}" cy="{cy}"', b)
        b = re.sub(r'<wp:docPr id="\d+" name="[^"]*"', f'<wp:docPr id="{docpr}" name="cr03_{stem}.png"', b)
        b = re.sub(r'<pic:cNvPr id="0" name="[^"]*"', f'<pic:cNvPr id="0" name="cr03_{stem}.png"', b)
        docpr += 1
        c = re.sub(r'(<w:t xml:space="preserve">)[^<]*(</w:t>)', lambda m: m.group(1) + escape(cap) + m.group(2), cap_t, count=1)
        out += [re.sub(r'w14:paraId="[0-9A-F]{8}"', pid, b), re.sub(r'w14:paraId="[0-9A-F]{8}"', pid, c)]

    # ---- ghép: thay từ cuối lên đầu để vị trí không lệch
    s0, e0 = blocks[i_flow + 1].start(), blocks[i_next - 1].end()
    x = x[:s0] + "".join(out) + x[e0:]
    x = x[:tbl.start()] + new_tbl + x[tbl.end():]

    # ---- gỡ ảnh flow cũ nếu không còn dùng
    for rid in old_rids:
        if f'r:embed="{rid}"' in x: continue
        m = re.search(rf'<Relationship Id="{rid}" [^>]*Target="([^"]+)"/>', rels)
        rels = rels.replace(m.group(0), "")
        if m.group(1) not in rels: files.pop("word/" + m.group(1), None)
    files["word/document.xml"] = x.encode("utf8")
    files["word/_rels/document.xml.rels"] = rels.encode("utf8")
    with zipfile.ZipFile(DOCX, "w", zipfile.ZIP_DEFLATED) as zo:
        for n in zin.namelist():
            if n in files: zo.writestr(n, files.pop(n))
        for n, v in files.items(): zo.writestr(n, v)
    print(f"UC rows {len(UC)}, flows {len(FLOWS)}, removed rIds {old_rids}")


if __name__ == "__main__":
    main()
