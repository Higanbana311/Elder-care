# -*- coding: utf-8 -*-
"""RDS CR-03 v2.1 — III. Design Specifications: F11–F20 (App ElderCare — Chế độ người thân & dùng chung).
Nguồn: FSD v2.1 §2, §3, §5 · SRS v2.1 §3.2–3.6, FR-13/14/20–22/33/41/42/45/46/55 · LLD v2.1 · api-spec v2.1 · design.md.
SCREENS được splice_rds_cr03_design.py đọc; mockup ở mockups/v21/<mã>.png.
Chạy: python -I -X utf8 rds_cr03_design_f2.py   (vẽ lại 10 mockup + kiểm tra dữ liệu)"""
import os, sys
sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/build")
sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/kit")
import build_rds_design_family as F  # helper wireframe của mockup người thân cũ (inp, cb, card, tl, line_chart…)
from build_rds_design_family import inp, cb, rb, li, kv, cap, row, btn, chip, tabs, dash, card, tl

V21 = r"D:/duAnCaNhan/ElderCare/docs/swp391/mockups/v21"
NAV = ["Người cao tuổi", "Thông báo", "Tài khoản"]  # FSD §3.2 — thanh dưới Chế độ người thân
EXTRA = """<style>
.toggle{margin-left:auto}.sw{display:flex;align-items:center;font:15px Arial;margin:12px 0 4px}
.resp{border:3px solid #000;background:#eee;border-radius:6px;padding:9px 10px;margin:4px 0 10px;font:bold 15px Arial}
.resp .row button{flex:1;padding:8px 4px;font-size:14.5px}
button.pri{background:#444;color:#fff;border-color:#444;font-weight:bold}
.ok{width:64px;height:64px;border:3px solid #000;border-radius:50%;margin:10px auto 6px;display:flex;
  align-items:center;justify-content:center;font:bold 34px Arial}
.hr{font:bold 52px Arial;text-align:center;margin:6px 0 0}.hr small{font:16px Arial}
.cmp td,.cmp th{text-align:center}.cmp td:first-child,.cmp th:first-child{text-align:left}
.logo{display:inline-block;border:1.4px solid #555;border-radius:4px;padding:1px 6px;font:bold 12px Arial;margin-left:6px}
.dim{opacity:.45}
.li b{font-weight:bold}.unread:before{content:"● ";font-size:11px}
</style>"""


def render(out, title, body, back=True, navbar=None):
    """1 khung điện thoại 380 px (khung + CSS của build_rds_design_family), tự đo chiều cao nội dung."""
    F.MOCK = os.path.dirname(os.path.abspath(out))
    return F.render(os.path.splitext(os.path.basename(out))[0], [F.P1(title, EXTRA + body, back, navbar)])


# ======================================================================= mockup
def M_F11(o):
    return render(o, "Sửa camera",
        inp("Tên camera*", "Camera phòng khách") + inp("Vị trí phòng*", "Phòng khách")
        + "<label>Địa chỉ RTSP*</label>"
        + row('<input class=grow value="rtsp://•••" disabled>', btn("Nhập lại"))
        + '<p class=muted style="margin:2px 0">Ví dụ: rtsp://user:pass@192.168.1.10:554/stream1</p>'
        + '<div class=sw><span>Giám sát (AI phát hiện ngã)</span><span class="toggle on"></span></div>'
        + btn("Lưu", "full pri") + btn("Xóa camera", "full danger")
        + dash("Dialog khi thêm camera thứ 5 (CAMERA_LIMIT)",
               '<p style="font:15px Arial;margin:4px 0">Mỗi người cao tuổi tối đa 4 camera</p>' + btn("Đã hiểu")))


def M_F12(o):
    return render(o, "Camera phòng khách",
        '<div class=img style="min-height:0;height:186px"></div>'
        + row('<span class=grow style="font:15px Arial">● Trực tiếp · Phòng khách</span>',
              '<b style="font:bold 16px Arial">Còn 04:12</b>')
        + btn("⛶ Toàn màn hình", "full")
        + dash("Khi hết 5 phút (CFG-11)",
               '<p style="font:15px Arial;margin:4px 0">Đã hết thời gian xem.</p>' + btn("Xem tiếp", "full pri"))
        + dash("Camera mất kết nối (LIVE_NOT_AVAILABLE)",
               '<p style="font:15px Arial;margin:4px 0">Camera đang mất kết nối</p>' + btn("Thử lại", "full")))


def M_F13(o):
    return render(o, "Vòng tay · Bà Lan",
        kv("Mã vòng", "EC-0007") + kv("Model", "nRF52840-MAX30102 v1")
        + kv("Kết nối", chip("● Đang đeo · pin 80 %", "on")) + kv("Đang đeo", "Có")
        + kv("Pin", "80 %") + kv("Dữ liệu cuối", "06/12/2026 09:41")
        + btn("Gỡ vòng tay", "full danger")
        + dash("Khi chưa ghép vòng tay",
               '<p style="font:15px Arial;margin:4px 0">Quét mã QR trên hộp vòng tay</p>'
               + '<div class=scan style="height:130px"></div>' + btn("Quét mã vòng", "full pri")
               + '<p class=c style="margin:4px 0"><a style="font-size:15px">Nhập mã</a></p>')
        + dash("Mã sai / vòng đã dùng (WEARABLE_NOT_AVAILABLE)",
               '<p style="font:15px Arial;margin:4px 0">Mã vòng tay không đúng hoặc vòng đã được dùng</p>'
               + btn("Đã hiểu")))


def _hr(b):  # bpm → % chiều cao biểu đồ (thang 20–160)
    return (b - 20) * 100 / 140


def M_F14(o):
    pts = [_hr(v) for v in (76, 78, 74, 80, 83, 79, 77, 82, 88, 135, 139, 96, 84, 80, 78, 81, 79, 82)]
    return render(o, "Nhịp tim · Bà Lan",
        '<div class=hr>82 <small>lần/phút</small></div>'
        + '<p class="c muted" style="margin:2px 0 8px">Đo lúc 06/12/2026 09:41 · tự cập nhật mỗi 10 giây</p>'
        + tabs("*1 giờ", "24 giờ", "7 ngày")
        + F.line_chart(pts, lo=_hr(45), hi=_hr(130), h=130, labels=("130", "45"), marks=(9, 10))
        + '<p style="font:15px Arial;margin:6px 0">Ngoài ngưỡng trong 1 giờ: <b>2 lần</b></p>'
        + '<p class=muted style="margin:0">Ngưỡng: dưới 45 hoặc trên 130 lần/phút</p>'
        + dash("Ngoài ngưỡng (chữ đỏ)", '<div class=hr style="font-size:36px">▲ 138 <small>lần/phút</small></div>')
        + dash("Vòng tay mất kết nối", '<div class=hr style="font-size:36px;color:#999">—</div>'
               + '<p class="c muted" style="margin:2px 0 4px">Chưa có dữ liệu</p>'))


CMP = ('<table class=cmp><tr><th>Chức năng</th><th>Basic</th><th>Advanced</th></tr>'
       + "".join(f"<tr><td>{a}</td><td>{b}</td><td>✔</td></tr>" for a, b in (
           ("Camera AI phát hiện ngã", "✔"), ("SOS → trung tâm xử lý", "✔"), ("Điều nhân viên cứu hộ", "✔"),
           ("Vòng tay đo nhịp tim", "—"), ("Cảnh báo nhịp tim", "—"))) + "</table>")


def M_F15(o):
    return render(o, "Gói dịch vụ · Bà Lan",
        card("Gói hiện tại", chip("Basic · đến 31/12/2026", "prem") + " còn 25 ngày", "")
        + cap("So sánh gói") + CMP
        + cap("Gói đang bán")
        + card("Basic 30 ngày", "199.000 ₫", btn("Chọn"))
        + card("Basic 90 ngày", "549.000 ₫", btn("Chọn"))
        + card("Advanced 30 ngày", '299.000 ₫<div class=muted>Gia hạn được khi gói hiện tại hết hạn</div>',
               '<button class=dim>Chọn</button>')
        + cap("Lịch sử đăng ký")
        + li('Basic 30 ngày<div class=muted>01/12 → 31/12/2026<br>199.000 ₫ · VNPay</div>', chip("Đã thanh toán"))
        + li('Basic 30 ngày<div class=muted>30/11/2026 · 199.000 ₫ · MoMo</div>', chip("Thất bại")))


def M_F16(o):
    return render(o, "Đăng ký gói",
        kv("Người cao tuổi", "Nguyễn Thị Lan") + kv("Gói", "Basic 30 ngày")
        + kv("Thời gian", "31/12/2026 → 30/01/2027") + kv("Số tiền", "<b>199.000 ₫</b>")
        + cb('Tôi đồng ý <a style="font-size:15px">Điều khoản dịch vụ</a>')
        + cb("Cho phép nhân viên trung tâm xem camera và dữ liệu sức khỏe của Nguyễn Thị Lan")
        + cap("Cổng thanh toán")
        + rb('VNPay <span class=logo>VNPAY</span>', True) + rb('MoMo <span class=logo>MoMo</span>')
        + btn("Thanh toán 199.000 ₫", "full pri")
        + dash("Dialog khác loại gói (SUBSCRIPTION_TIER_CONFLICT)",
               '<p style="font:15px Arial;margin:4px 0">Gói hiện tại còn hạn. Chỉ gia hạn được cùng loại gói.</p>'
               + btn("Đã hiểu")))


def M_F17(o):
    return render(o, "Kết quả thanh toán",
        '<div class=ok>✔</div><p class=c style="font:bold 18px Arial;margin:4px 0">Đăng ký thành công</p>'
        + '<p class=c style="font:15px Arial;margin:0 0 8px">Basic hiệu lực đến 30/01/2027</p>'
        + kv("Mã đơn", "K7Q2X9MBA4T1C8ZP3R5D") + kv("Số tiền", "199.000 ₫") + kv("Cổng", "VNPay")
        + btn("Về trang NCT", "full pri")
        + dash("Đang chờ (hỏi mỗi 2 giây)", '<p class=c style="font:15px Arial;margin:6px 0">◌ Đang xác nhận thanh toán…</p>')
        + dash("FAILED / hết hạn", '<p style="font:bold 15px Arial;margin:4px 0">✘ Thanh toán chưa thành công</p>'
               + btn("Thử lại", "full"))
        + dash("Hết 60 giây vẫn PENDING",
               '<p style="font:15px Arial;margin:4px 0">Chưa nhận được kết quả. Chúng tôi sẽ thông báo khi có kết quả.</p>'
               + btn("Về trang NCT", "full")), back=False)


def M_F18(o):
    rows = (("Camera · Phòng khách", "06/12/2026 09:12", "*Đang xử lý"),
            ("SOS", "01/12/2026 20:05", "Đã cứu hộ"),
            ("Nhịp tim 138", "25/11/2026 03:40", "Gọi xe ngoài · 115"),
            ("Nhân viên tạo", "20/11/2026 15:22", "Không cần xử lý"),
            ("Camera · Phòng ngủ", "12/11/2026 07:10", "Người thân tự xử lý"))
    return render(o, "Lịch sử sự cố",
        '<div class=g2>' + F.sel("Người cao tuổi", "Nguyễn Thị Lan") + F.sel("Thời gian", "30 ngày qua") + "</div>"
        + "".join(card(s, f'<span class=muted>{t}</span><br>' + chip(r.lstrip("*"), "on" if r[0] == "*" else ""))
                  for s, t, r in rows)
        + '<p class="c muted">Cuộn để tải thêm</p>'
        + dash("Trống", '<p style="font:15px Arial;margin:4px 0">Chưa có sự cố nào</p>'))


def M_F19(o):
    return render(o, "Sự cố 06/12/2026 09:12",
        '<div class=resp>Bạn có tự xử lý được sự cố này không?'
        + row(btn("Tôi tự xử lý được"), btn("Cần trung tâm hỗ trợ", "pri")) + "</div>"
        + chip("Đang xử lý", "on") + '<div style="font:bold 15px Arial;margin:6px 0 2px">Camera · Phòng khách · 09:12</div>'
        + '<div class=g2><div class=img style="min-height:90px"></div>'
          '<div class=img style="min-height:90px;display:flex;align-items:center;justify-content:center">'
          '<span style="background:#fff;font:14px Arial;padding:2px 6px">▶ Clip 10 giây</span></div></div>'
        + cap("Tiến trình")
        + tl(("", "09:12 Phát hiện ngã (camera Phòng khách)"), ("", "09:13 Nhân viên bắt đầu xử lý"),
             ("cur", "09:14 Đã điều Trần Văn Tuấn"), ("todo", "Đang xử lý"), ("todo", "Hoàn tất"))
        + dash("Đã chọn \"Cần trung tâm hỗ trợ\"",
               '<p style="font:bold 15px Arial;margin:4px 0">Trung tâm đang hỗ trợ</p>' + btn("Tôi tự xử lý được"))
        + dash("Hộp xác nhận \"Tôi tự xử lý được\"",
               '<p style="font:15px Arial;margin:4px 0">Trung tâm sẽ dừng hỗ trợ sự cố này. Tiếp tục?</p>'
               + row(btn("Hủy"), btn("Tiếp tục", "danger"))))


def M_F20(o):
    items = ((1, "Nhân viên hỗ trợ đang đến.", "06/12/2026 09:14"),
             (1, "Có sự cố cần bạn xác nhận. Mở ứng dụng để xem.", "06/12/2026 09:12"),
             (0, "Sự cố đã được xử lý xong.", "05/12/2026 18:30"),
             (0, "Gói dịch vụ đã được kích hoạt.", "01/12/2026 10:02"),
             (0, "Một thiết bị đã mất kết nối.", "28/11/2026 22:15"),
             (0, "Vòng tay sắp hết pin.", "27/11/2026 07:40"))
    return render(o, "Thông báo",
        "".join(li((f'<b class=unread>{t}</b>' if u else t) + f'<div class=muted>{d}</div>') for u, t, d in items)
        + dash("Trống", '<p style="font:15px Arial;margin:4px 0">Chưa có thông báo</p>'),
        back=False, navbar=["Người cao tuổi", "*Thông báo (2)", "Tài khoản"])


# ======================================================================= đặc tả
SCREENS = [
    dict(code="F11", name="Thêm / sửa camera", ucs=["13"], mock=M_F11,
         desc="Màn hình thêm hoặc sửa camera IP của người cao tuổi; mở từ nút \"+\" / \"Thêm camera\" hoặc chạm một camera "
              "ở F10, lưu xong quay về F10. Địa chỉ RTSP (gồm tài khoản camera) được lưu mã hóa và không bao giờ trả ra API, "
              "nên khi sửa chỉ hiện rtsp://••• kèm nút \"Nhập lại\". Mỗi NCT tối đa CFG-14 = 4 camera; hệ thống không kiểm "
              "tra kết nối khi lưu — dịch vụ AI nhận danh sách mới và báo trạng thái trong ≤ 60 giây.",
         fields=[
             ("Tên camera*", "Text Box\nString (50)", "2–50 ký tự, không trùng camera khác của cùng NCT; sai / trùng → "
              "VALIDATION_ERROR, lỗi dưới ô theo details[].field."),
             ("Vị trí phòng*", "Text Box\nString (50)", "roomLocation, ≤ 50 ký tự (vd \"Phòng khách\")."),
             ("Địa chỉ RTSP*", "Text Box\nString (300)", "V-RTSP: bắt đầu rtsp://, ≤ 300 ký tự → \"Địa chỉ RTSP không hợp lệ\". "
              "Gợi ý định dạng rtsp://user:pass@192.168.1.10:554/stream1. Chế độ sửa: ô chỉ đọc rtsp://•••."),
             ("Nhập lại", "Button", "Chỉ chế độ sửa: mở ô RTSP trống để nhập địa chỉ mới; không bấm → gửi rtspUrl rỗng "
              "= giữ địa chỉ cũ (#24)."),
             ("Giám sát", "Toggle", "enabled (mặc định bật). Tắt → camera hiện \"Tắt giám sát\" (DISABLED) ở F10, AI không "
              "phân tích camera này (FR-13)."),
             ("Lưu", "Button", "Thêm: POST /elders/:id/cameras (#23); sửa: PUT /cameras/:id (#24). Spinner + khóa nút khi gửi; "
              "thành công → toast \"Đã lưu camera\" → F10."),
             ("Xóa camera", "Button", "Chỉ chế độ sửa, nút đỏ: hộp xác nhận → DELETE /cameras/:id (#25) → F10."),
             ("Dialog giới hạn", "Message", "CAMERA_LIMIT → dialog \"Mỗi người cao tuổi tối đa 4 camera\" + nút \"Đã hiểu\" "
              "(CFG-14). Lỗi mạng → FSD §2.1, form giữ dữ liệu."),
         ],
         db=[("elders", "R", "Kiểm tra NCT thuộc người thân đang đăng nhập (familyId — QT-02)."),
             ("cameras", "CRUD", "Đếm camera của NCT (CFG-14), kiểm tra trùng tên; thêm / sửa (rtspUrl mã hóa "
              "AES-256-GCM) / xóa camera; service khai báo lại đường dẫn xem trực tiếp trên MediaMTX.")],
         sql=[("Kiểm tra quyền, giới hạn và trùng tên (POST /elders/:id/cameras)",
               "db.elders.findOne({ _id: elderId, familyId: userId, status: 'ACTIVE' },\n"
               "  { _id: 1 })                                  // null → FORBIDDEN / NOT_FOUND\n"
               "db.cameras.countDocuments({ elderId })          // ≥ 4 (CFG-14) → CAMERA_LIMIT\n"
               "db.cameras.findOne({ elderId, name, _id: { $ne: cameraId } })  // → VALIDATION_ERROR"),
              ("Thêm camera (POST /elders/:id/cameras)",
               "db.cameras.insertOne({ elderId, name, roomLocation,\n"
               "  rtspUrl: encrypt(rtspUrl), enabled: true, status: 'OFFLINE', statusChangedAt: now })"),
              ("Sửa / xóa camera (PUT /cameras/:id, DELETE /cameras/:id)",
               "db.cameras.updateOne({ _id: cameraId, elderId },\n"
               "  { $set: { name, roomLocation, enabled,\n"
               "    ...(rtspUrl ? { rtspUrl: encrypt(rtspUrl) } : {}) } })   // rtspUrl rỗng = giữ\n"
               "db.cameras.deleteOne({ _id: cameraId, elderId })")]),

    dict(code="F12", name="Xem trực tiếp", ucs=["41"], mock=M_F12,
         desc="Màn hình xem camera trực tiếp, mở từ nút \"Xem trực tiếp\" của một camera ONLINE ở F10. Mỗi phiên xem có "
              "token dùng 1 lần, hạn CFG-11 = 5 phút; hết hạn thì dừng phát và cho \"Xem tiếp\" để xin phiên mới. "
              "Màn chặn chụp màn hình (FLAG_SECURE); nút quay lại về F10.",
         fields=[
             ("Khung video", "Video", "Vào màn → POST /cameras/:id/live (#26) → phát hlsUrl (HLS qua MediaMTX, token theo "
              "phiên), tỷ lệ 16:9. FLAG_SECURE chặn chụp màn hình (FSD §2.3). Rời màn → dừng phát."),
             ("Tên camera", "Label", "Tên camera trên thanh tiêu đề; dòng dưới video: \"● Trực tiếp · {vị trí phòng}\"."),
             ("Đồng hồ còn lại", "Label", "Đếm ngược tới expiresAt (CFG-11 = 5 phút); về 0 → dừng phát, hiện khối "
              "\"Đã hết thời gian xem\"."),
             ("Xem tiếp", "Button", "Chỉ hiện khi hết hạn: gọi lại POST /cameras/:id/live (#26) lấy phiên mới."),
             ("Toàn màn hình", "Button", "Xoay ngang, video phủ toàn màn; chạm nút thu nhỏ hoặc Back để thoát."),
             ("Khối lỗi", "Message", "LIVE_NOT_AVAILABLE → \"Camera đang mất kết nối\" + nút \"Thử lại\" (gọi lại #26). "
              "Không phát được luồng / lỗi mạng → khối lỗi FSD §2.1. FORBIDDEN → khối lỗi + \"Về trang chủ\"."),
         ],
         db=[("elders", "R", "Kiểm tra NCT của camera thuộc người thân (QT-02)."),
             ("cameras", "R", "Đọc tên, vị trí, enabled, status; chỉ cấp phiên khi enabled = true và status = ONLINE.")],
         sql=[("Kiểm tra camera trước khi cấp phiên xem (POST /cameras/:id/live)",
               "const cam = db.cameras.findOne({ _id: cameraId },\n"
               "  { elderId: 1, name: 1, roomLocation: 1, enabled: 1, status: 1 })\n"
               "db.elders.findOne({ _id: cam.elderId, familyId: userId, status: 'ACTIVE' },\n"
               "  { _id: 1 })                                  // null → FORBIDDEN\n"
               "// cam.enabled && cam.status === 'ONLINE' → jwt { purpose: 'live', cam } hạn CFG-11\n"
               "// ngược lại → LIVE_NOT_AVAILABLE")]),

    dict(code="F13", name="Vòng tay", ucs=["14", "33"], mock=M_F13,
         desc="Màn hình ghép, xem trạng thái và gỡ vòng tay đo nhịp tim của NCT; mở từ mục \"Vòng tay\" ở F06. Chỉ NCT có gói "
              "Advanced còn hiệu lực mới vào được (khác → mục khóa + bottom sheet theo FSD §2.3). Chưa có vòng: quét QR trên "
              "hộp vòng tay hoặc nhập mã; đã có vòng: hiện kết nối (từ máy NCT), đang đeo, pin, lần cuối có dữ liệu. "
              "Máy NCT tự nhận / bỏ mã vòng ở lần GET /device/me kế tiếp (≤ 60 giây).",
         fields=[
             ("Đã ghép vòng tay",),
             ("Mã vòng, Model", "Label", "wearable.code, wearable.model từ GET /elders/:id (#12)."),
             ("Kết nối", "Chip", "wearable.state: lastSeenAt cũ hơn CFG-05 (2 phút) → \"Mất kết nối\"; ngược lại theo "
              "design §2.2: \"Đang đeo · pin n %\" / \"Chưa đeo\" / \"Pin yếu n %\" (< CFG-06 = 20 %)."),
             ("Đang đeo, Pin, Dữ liệu cuối", "Label", "worn, battery %, lastSeenAt (dd/MM/yyyy HH:mm)."),
             ("Gỡ vòng tay", "Button", "Nút đỏ: hộp xác nhận → DELETE /elders/:id/wearable (#28) → vòng về IN_STOCK → "
              "màn chuyển sang trạng thái chưa ghép."),
             ("Chưa ghép vòng tay",),
             ("Quét mã vòng", "Button", "Mở khung quét QR (QrScanner); chưa cấp quyền camera → nút \"Cho phép dùng "
              "camera\". Đọc được mã → POST /elders/:id/wearable (#27) { wearableCode }."),
             ("Nhập mã", "Link Button", "Mở hộp nhập mã vòng (vd EC-0007) → POST /elders/:id/wearable (#27)."),
             ("Lỗi ghép", "Message", "WEARABLE_NOT_AVAILABLE → dialog \"Mã vòng tay không đúng hoặc vòng đã được dùng\"; "
              "PLAN_REQUIRED → dialog + nút \"Xem gói dịch vụ\" → F15 (FSD §2.2)."),
         ],
         db=[("elders", "R", "Kiểm tra quyền (familyId) và đọc vòng tay của NCT cho GET /elders/:id."),
             ("subscriptions", "R", "activePlan(elderId): gói còn hiệu lực phải là ADVANCED (QT-03, QT-11)."),
             ("wearables", "RU", "Đọc trạng thái vòng; ghép IN_STOCK → ASSIGNED (gán elderId); gỡ ASSIGNED → IN_STOCK.")],
         sql=[("Đọc vòng tay của NCT (GET /elders/:id)",
               "db.wearables.findOne({ elderId, status: 'ASSIGNED' },\n"
               "  { code: 1, model: 1, battery: 1, worn: 1, lastSeenAt: 1 })\n"
               "// state = !lastSeenAt ? 'NEVER' : lastSeenAt < now - 2 phút ? 'OFFLINE' : 'ONLINE'"),
              ("Ghép vòng tay (POST /elders/:id/wearable)",
               "db.subscriptions.findOne({ elderId, status: 'ACTIVE', startDate: { $lte: now },\n"
               "  endDate: { $gt: now } }, { tier: 1 })     // tier ≠ 'ADVANCED' → PLAN_REQUIRED\n"
               "db.wearables.findOneAndUpdate({ code: wearableCode, status: 'IN_STOCK' },\n"
               "  { $set: { status: 'ASSIGNED', elderId, offlineNotified: false } },\n"
               "  { returnDocument: 'after' })  // null / trùng elderId → WEARABLE_NOT_AVAILABLE"),
              ("Gỡ vòng tay (DELETE /elders/:id/wearable)",
               "db.wearables.updateOne({ elderId, status: 'ASSIGNED' },\n"
               "  { $set: { status: 'IN_STOCK' }, $unset: { elderId: '' } })")]),

    dict(code="F14", name="Nhịp tim", ucs=["42"], mock=M_F14,
         desc="Màn hình xem nhịp tim của NCT có gói Advanced, mở từ mục \"Nhịp tim\" ở F06 (NCT không có Advanced → mục khóa, "
              "FSD §2.3). Số mới nhất tự làm mới mỗi CFG-04 = 10 giây khi màn đang mở, tô đỏ khi ngoài ngưỡng CFG-02 "
              "(< 45 hoặc > 130 lần/phút); biểu đồ 1 giờ / 24 giờ / 7 ngày kèm dải ngưỡng và số lần ngoài ngưỡng. "
              "Dữ liệu giữ CFG-08 = 30 ngày; màn chặn chụp màn hình.",
         fields=[
             ("Nhịp tim mới nhất", "Label", "Số lớn {bpm} lần/phút từ GET /elders/:id/heart-rate/latest (#30). abnormal = "
              "true (ngoài CFG-02) → chữ đỏ + ▲."),
             ("Thời điểm đo", "Label", "\"Đo lúc dd/MM/yyyy HH:mm\" (time của bản ghi mới nhất)."),
             ("Chưa có dữ liệu", "Label", "{ bpm: null } hoặc wearable.state = OFFLINE (CFG-05) → \"—\" xám + \"Chưa có dữ liệu\"."),
             ("Làm mới", "Polling", "Gọi lại #30 mỗi CFG-04 = 10 giây khi màn ở foreground; rời màn / app vào nền → dừng."),
             ("1 giờ / 24 giờ / 7 ngày", "Tab", "GET /elders/:id/heart-rate?range=1h|24h|7d (#29) → points gộp theo phút / "
              "10 phút / giờ."),
             ("Biểu đồ", "Chart", "Đường avg; dải ngưỡng 45 / 130 nét đứt có nhãn; điểm ngoài ngưỡng ▲ (design §2.4). "
              "FLAG_SECURE (FSD §2.3)."),
             ("Số lần ngoài ngưỡng", "Label", "outOfRangeCount của khoảng đang chọn."),
             ("Lỗi gói", "Message", "PLAN_REQUIRED (gói hết hạn khi đang xem) → dialog + \"Xem gói dịch vụ\" → F15."),
         ],
         db=[("elders", "R", "Kiểm tra quyền người thân (QT-02)."),
             ("subscriptions", "R", "activePlan(elderId) phải là ADVANCED, khác → PLAN_REQUIRED."),
             ("wearables", "R", "Trạng thái vòng (lastSeenAt) để hiện \"Chưa có dữ liệu\"."),
             ("heart_rate_readings", "R", "Bản ghi mới nhất; gộp avg / min / max theo khoảng; đếm bản ghi ngoài ngưỡng.")],
         sql=[("Nhịp tim mới nhất (GET /elders/:id/heart-rate/latest)",
               "db.heart_rate_readings.find({ 'meta.elderId': elderId }, { bpm: 1, time: 1 })\n"
               "  .sort({ time: -1 }).limit(1)      // abnormal = bpm < 45 || bpm > 130 (CFG-02)"),
              ("Biểu đồ 24 giờ, gộp 10 phút (GET /elders/:id/heart-rate?range=24h)",
               "db.heart_rate_readings.aggregate([\n"
               "  { $match: { 'meta.elderId': elderId, time: { $gte: from } } },  // from = now - 24h\n"
               "  { $group: { _id: { $dateTrunc: { date: '$time', unit: 'minute', binSize: 10 } },\n"
               "      avg: { $avg: '$bpm' }, min: { $min: '$bpm' }, max: { $max: '$bpm' } } },\n"
               "  { $sort: { _id: 1 } } ])"),
              ("Số lần ngoài ngưỡng trong khoảng (outOfRangeCount)",
               "db.heart_rate_readings.countDocuments({ 'meta.elderId': elderId,\n"
               "  time: { $gte: from }, $or: [{ bpm: { $lt: 45 } }, { bpm: { $gt: 130 } }] })")]),

    dict(code="F15", name="Gói dịch vụ", ucs=["20", "22"], mock=M_F15,
         desc="Màn hình gói dịch vụ của một NCT, mở từ mục \"Gói dịch vụ\" ở F06, từ dialog PLAN_REQUIRED / bottom sheet "
              "\"Cần gói Advanced\" hoặc từ thông báo SUBSCRIPTION_ACTIVE. Hiện gói hiện tại (loại, hạn, số ngày còn lại — "
              "tính khi đọc, QT-03), bảng so sánh Basic / Advanced, các gói đang bán và lịch sử đăng ký. Chọn gói → F16; "
              "khi đang có gói còn hạn chỉ gia hạn được cùng loại (QT-04).",
         fields=[
             ("Gói hiện tại", "Card", "GET /elders/:id/subscriptions (#32) → plan { tier, endDate, daysLeft }; chip theo FSD "
              "§2.3 (≤ 7 ngày → chip vàng \"còn {n} ngày\"); plan = null → \"Chưa có gói\"."),
             ("So sánh gói", "Label", "Bảng tĩnh Basic / Advanced theo SRS §2.2: camera AI, SOS, điều cứu hộ (cả hai); "
              "vòng tay, nhịp tim (chỉ Advanced)."),
             ("Gói đang bán", "List", "GET /packages (#31) — gói active, theo tier rồi price: tên, thời hạn, giá \"199.000 ₫\"."),
             ("Chọn", "Button", "→ F16 (packageId, nextStartDate từ #32). Gói khác loại với gói đang hiệu lực → nút mờ + "
              "\"Gia hạn được khi gói hiện tại hết hạn\" (QT-04)."),
             ("Lịch sử đăng ký", "List", "items của #32: gói, startDate → endDate (hoặc ngày tạo), số tiền, cổng, trạng thái "
              "đơn: Đang chờ / Đã thanh toán / Thất bại / Hết hạn."),
             ("Cập nhật khi kích hoạt", "Polling", "Push SUBSCRIPTION_ACTIVE khi màn đang mở (onMessage) → gọi lại #32; "
              "kéo xuống để làm mới."),
         ],
         db=[("elders", "R", "Kiểm tra quyền người thân (QT-02)."),
             ("service_packages", "R", "Danh sách gói active."),
             ("subscriptions", "R", "Gói còn hiệu lực, ngày bắt đầu dự kiến (latestEndDate), lịch sử đăng ký."),
             ("payments", "R", "Cổng và trạng thái đơn cho từng đăng ký trong lịch sử.")],
         sql=[("Gói đang bán (GET /packages)",
               "db.service_packages.find({ active: true },\n"
               "  { name: 1, tier: 1, durationDays: 1, price: 1, description: 1 })\n"
               "  .sort({ tier: 1, price: 1 })"),
              ("Gói hiện tại và ngày bắt đầu dự kiến (GET /elders/:id/subscriptions)",
               "db.subscriptions.findOne({ elderId, status: 'ACTIVE', startDate: { $lte: now },\n"
               "  endDate: { $gt: now } })        // plan; daysLeft = ceil((endDate - now) / 1 ngày)\n"
               "db.subscriptions.find({ elderId, status: 'ACTIVE', endDate: { $gt: now } })\n"
               "  .sort({ endDate: -1 }).limit(1) // nextStartDate = endDate (QT-04), không có → now"),
              ("Lịch sử đăng ký kèm cổng và trạng thái đơn",
               "db.subscriptions.aggregate([\n"
               "  { $match: { elderId } }, { $sort: { createdAt: -1 } },\n"
               "  { $lookup: { from: 'payments', localField: '_id', foreignField: 'subscriptionId',\n"
               "      as: 'payment' } }, { $unwind: '$payment' },\n"
               "  { $project: { tier: 1, durationDays: 1, amount: 1, startDate: 1, endDate: 1,\n"
               "      createdAt: 1, 'payment.provider': 1, 'payment.status': 1 } } ])")]),

    dict(code="F16", name="Đăng ký gói", ucs=["21"], mock=M_F16,
         desc="Màn hình xác nhận đăng ký một gói cho NCT, mở từ nút \"Chọn\" ở F15 hoặc \"Thử lại\" ở F17. Hiện tóm tắt "
              "(NCT, gói, thời hạn, ngày bắt đầu dự kiến theo QT-04 → ngày kết thúc, số tiền), 2 ô đồng ý bắt buộc và chọn "
              "cổng VNPay / MoMo. \"Thanh toán\" tạo đăng ký + đơn PENDING, mở trang cổng bằng Custom Tabs; quay lại app → "
              "F17. Trang trả về của cổng không kích hoạt gói — chỉ IPN kích hoạt (FR-22).",
         fields=[
             ("Tóm tắt", "Label", "NCT, gói, thời hạn, \"bắt đầu dd/MM/yyyy → kết thúc dd/MM/yyyy\" (nextStartDate của #32 + "
              "durationDays), số tiền \"199.000 ₫\"."),
             ("Đồng ý Điều khoản dịch vụ", "Checkbox", "Bắt buộc; link mở trang điều khoản."),
             ("Cho phép nhân viên trung tâm xem camera và dữ liệu sức khỏe", "Checkbox", "Bắt buộc (FR-21 bước 2); "
              "gửi acceptCamera = true, lưu consent.cameraAt."),
             ("Cổng thanh toán", "Radio", "VNPay / MoMo (kèm logo) → provider VNPAY | MOMO; mặc định VNPay."),
             ("Thanh toán {số tiền}", "Button", "Bật khi đủ 2 tick. POST /elders/:id/subscriptions (#33) { packageId, "
              "provider, acceptTerms, acceptCamera } → mở payUrl bằng Custom Tabs → link eldercare://payment-result"
              "?paymentId= (#37) → F17. Spinner + khóa nút khi gửi."),
             ("Lỗi nghiệp vụ", "Message", "PACKAGE_INACTIVE \"Gói này đã ngừng bán\", SUBSCRIPTION_TIER_CONFLICT \"Gói hiện tại "
              "còn hạn. Chỉ gia hạn được cùng loại gói.\" → dialog → F15; PAYMENT_GATEWAY_ERROR → toast \"Cổng thanh "
              "toán đang lỗi. Vui lòng thử lại.\", giữ lựa chọn."),
         ],
         db=[("elders", "R", "Kiểm tra quyền người thân (QT-02)."),
             ("service_packages", "R", "Gói phải active; lấy tier, durationDays, price để chép vào đăng ký."),
             ("subscriptions", "CRU", "Kiểm tra loại gói đang hiệu lực (QT-04); tạo đăng ký PENDING kèm consent; FAILED "
              "khi cổng lỗi."),
             ("payments", "CU", "Tạo đơn PENDING (orderId ngẫu nhiên 20 ký tự, amount = giá gói); FAILED khi cổng lỗi.")],
         sql=[("Kiểm tra gói và loại gói đang hiệu lực (QT-04)",
               "const pkg = db.service_packages.findOne({ _id: packageId, active: true })\n"
               "                                              // null → PACKAGE_INACTIVE\n"
               "db.subscriptions.findOne({ elderId, status: 'ACTIVE', startDate: { $lte: now },\n"
               "  endDate: { $gt: now } }, { tier: 1 })  // khác pkg.tier → SUBSCRIPTION_TIER_CONFLICT"),
              ("Tạo đăng ký và đơn thanh toán (POST /elders/:id/subscriptions)",
               "const sub = db.subscriptions.insertOne({ elderId, packageId, purchasedBy: userId,\n"
               "  tier: pkg.tier, durationDays: pkg.durationDays, amount: pkg.price,\n"
               "  status: 'PENDING', consent: { termsAt: now, cameraAt: now } })\n"
               "db.payments.insertOne({ subscriptionId: sub.insertedId, elderId, userId, provider,\n"
               "  orderId: randomOrderId(20), amount: pkg.price, status: 'PENDING' })"),
              ("Cổng lỗi khi tạo payUrl (PAYMENT_GATEWAY_ERROR)",
               "db.subscriptions.updateOne({ _id: subId }, { $set: { status: 'FAILED' } })\n"
               "db.payments.updateOne({ subscriptionId: subId }, { $set: { status: 'FAILED' } })")]),

    dict(code="F17", name="Kết quả thanh toán", ucs=["21", "22"], mock=M_F17,
         desc="Màn hình chờ và hiện kết quả thanh toán, mở khi người thân quay lại app từ trang cổng (link "
              "eldercare://payment-result?paymentId=). App hỏi trạng thái đơn mỗi 2 giây, tối đa 60 giây: PAID → đăng ký "
              "thành công; FAILED / hết hạn (PENDING quá CFG-09 = 15 phút) → thất bại, cho thử lại; hết 60 giây vẫn chờ → "
              "báo sẽ thông báo sau. Gói chỉ được kích hoạt bởi IPN của cổng (FR-22); IPN tới muộn vẫn kích hoạt và gửi "
              "push SUBSCRIPTION_ACTIVE.",
         fields=[
             ("Hỏi trạng thái đơn", "Polling", "GET /payments/:id (#34) mỗi 2 giây, tối đa 60 giây; dừng khi PAID / FAILED / "
              "EXPIRED hoặc rời màn."),
             ("Đang chờ", "Label", "Vòng xoay + \"Đang xác nhận thanh toán…\"."),
             ("Thành công", "Label", "PAID → dấu ✔ \"Đăng ký thành công — {gói} hiệu lực đến dd/MM/yyyy\" (endDate lấy lại từ "
              "#32); kèm mã đơn, số tiền, cổng."),
             ("Về trang NCT", "Button", "→ F06 của NCT (hiện ở trạng thái thành công và hết 60 giây)."),
             ("Thất bại", "Message", "FAILED hoặc EXPIRED → \"Thanh toán chưa thành công\"."),
             ("Thử lại", "Button", "→ F16 giữ gói và cổng đã chọn (tạo đơn mới)."),
             ("Hết 60 giây", "Message", "Vẫn PENDING → \"Chưa nhận được kết quả. Chúng tôi sẽ thông báo khi có kết quả.\" "
              "(push SUBSCRIPTION_ACTIVE → F15)."),
         ],
         db=[("payments", "RU", "Màn đọc trạng thái đơn (EXPIRED tính khi đọc); IPN (#35, #36) cập nhật PAID / FAILED có "
              "điều kiện status = PENDING (idempotent)."),
             ("subscriptions", "RU", "Đọc endDate để hiện hạn gói; IPN chuyển PENDING → ACTIVE, đặt startDate / endDate.")],
         sql=[("Đọc trạng thái đơn (GET /payments/:id)",
               "db.payments.findOne({ _id: paymentId, userId }, { subscriptionId: 1, orderId: 1,\n"
               "  provider: 1, amount: 1, status: 1, paidAt: 1, createdAt: 1 })\n"
               "// status PENDING và createdAt + 15 phút (CFG-09) < now → trả EXPIRED"),
              ("IPN thành công: đánh dấu đơn đã thanh toán (idempotent)",
               "db.payments.updateOne({ orderId, status: 'PENDING' },\n"
               "  { $set: { status: 'PAID', paidAt: now, gatewayTxnId } }) // modifiedCount 0 → bỏ qua"),
              ("Kích hoạt đăng ký trong cùng transaction (QT-04)",
               "// start = max(now, latestEndDate(elderId)); end = start + durationDays ngày\n"
               "db.subscriptions.updateOne({ _id: subscriptionId, status: 'PENDING' },\n"
               "  { $set: { status: 'ACTIVE', startDate: start, endDate: end } })")]),

    dict(code="F18", name="Lịch sử sự cố", ucs=["45"], mock=M_F18,
         desc="Màn hình danh sách sự cố của các NCT do người thân quản lý, mở từ mục \"Lịch sử sự cố\" ở F06. Lọc theo NCT "
              "(khi có hơn 1 NCT) và khoảng thời gian; mỗi dòng có nguồn, thời gian và kết quả, mới nhất trước. Chạm một "
              "dòng → F19.",
         fields=[
             ("Người cao tuổi", "Dropdown", "Chỉ hiện khi người thân có > 1 NCT (GET /elders #10); mặc định NCT đang xem ở F06."),
             ("Thời gian", "Dropdown", "7 ngày / 30 ngày / 90 ngày qua / Tùy chọn (chọn từ ngày – đến ngày) → from, to."),
             ("Danh sách sự cố", "List", "GET /incidents?elderId=&from=&to= (#38), 20 dòng / trang, cuộn để tải thêm, kéo xuống "
              "để làm mới."),
             ("Nguồn", "Label", "source (+ sources gộp — QT-05): Camera · {phòng} / Nhịp tim {bpm} / SOS / Nhân viên tạo."),
             ("Thời gian sự cố", "Label", "createdAt dd/MM/yyyy HH:mm."),
             ("Kết quả", "Chip", "NEW / IN_PROGRESS → \"Đang xử lý\"; CLOSED theo result: NO_ACTION \"Không cần xử lý\" · "
              "RESCUED \"Đã cứu hộ\" · EXTERNAL \"Gọi xe ngoài · {đơn vị}\" · FAMILY_HANDLED \"Người thân tự xử lý\"."),
             ("Chạm dòng", "Link Button", "→ F19 (incidentId)."),
             ("Trống", "Message", "\"Chưa có sự cố nào\" (FSD §2.1)."),
         ],
         db=[("elders", "R", "NCT của người thân (familyId) — quyền và bộ lọc."),
             ("incidents", "R", "Sự cố theo NCT và khoảng thời gian, mới nhất trước (chỉ mục elderId, createdAt).")],
         sql=[("Danh sách sự cố (GET /incidents?elderId=&from=&to=)",
               "const elderIds = db.elders.find({ familyId: userId }, { _id: 1 }).map(e => e._id)\n"
               "db.incidents.find({ elderId: { $in: elderIds }, createdAt: { $gte: from, $lt: to } },\n"
               "  { elderId: 1, source: 1, sources: 1, status: 1, result: 1, externalCall: 1,\n"
               "    createdAt: 1, closedAt: 1 })\n"
               "  .sort({ createdAt: -1 }).skip((page - 1) * size).limit(size)"),
              ("Tổng số dòng cho phân trang",
               "db.incidents.countDocuments({ elderId: { $in: elderIds },\n"
               "  createdAt: { $gte: from, $lt: to } })")]),

    dict(code="F19", name="Chi tiết sự cố & phản hồi", ucs=["45", "46"], mock=M_F19,
         desc="Màn hình chi tiết một sự cố, mở từ push INCIDENT_NEW / INCIDENT_DISPATCHED / INCIDENT_CLOSED, từ F18, F20 "
              "hoặc thẻ sự cố đang mở ở F04 / F06. Khi sự cố chưa đóng, thẻ phản hồi ghim trên cùng cho người thân chọn "
              "\"Tôi tự xử lý được\" (đóng sự cố FAMILY_HANDLED, hủy nhiệm vụ đang chạy) hoặc \"Cần trung tâm hỗ trợ\" (QT-17); "
              "nhân viên trung tâm không phải chờ câu trả lời. Không hiện ghi chú nội bộ; màn chặn chụp màn hình.",
         fields=[
             ("Thẻ phản hồi", "Card", "Chỉ khi status ≠ CLOSED, ghim trên cùng, nền cảnh báo. familyResponse = null → câu hỏi "
              "+ 2 nút; NEED_HELP → \"Trung tâm đang hỗ trợ\" + nút phụ \"Tôi tự xử lý được\"."),
             ("Tôi tự xử lý được", "Button", "Nút viền: hộp xác nhận \"Trung tâm sẽ dừng hỗ trợ sự cố này. Tiếp tục?\" → "
              "POST /incidents/:id/family-response (#81) { response: SELF_HANDLE } → sự cố CLOSED FAMILY_HANDLED."),
             ("Cần trung tâm hỗ trợ", "Button", "Nút chính: #81 { response: NEED_HELP }; chỉ khi chưa trả lời, không đổi "
              "ngược được (QT-17)."),
             ("Nguồn và thời gian", "Label", "source + các nguồn gộp (QT-05), createdAt; chip trạng thái / kết quả như F18."),
             ("Ảnh / clip", "Video", "media[] (ảnh + clip 10 giây của camera), URL có chữ ký hạn CFG-15 = 1 giờ; UPLOADING → "
              "\"Đang tải…\". FLAG_SECURE."),
             ("Vị trí / nhịp tim", "Label", "SOS: bản đồ theo location { lat, lng } + \"Mở bản đồ\"; nguồn nhịp tim: các giá "
              "trị heartRateSeries lúc phát hiện."),
             ("Dòng thời gian", "List", "Phát hiện → Người thân trả lời → Nhân viên bắt đầu xử lý → Đã điều {NV hiện trường} "
              "→ Đang xử lý → Hoàn tất / Gọi xe ngoài {đơn vị} / Không cần xử lý / Người thân tự xử lý; dựng từ các mốc "
              "của sự cố và missions[] (không có note, timeline nội bộ)."),
             ("Tải lại", "Polling", "GET /incidents/:id (#39) khi vào, khi nhận push có incidentId này (onMessage), và mỗi "
              "10 giây khi sự cố chưa đóng."),
             ("Sự cố đã đóng", "Message", "INCIDENT_CLOSED khi bấm phản hồi → toast \"Sự cố đã đóng\", tải lại hiện kết quả."),
         ],
         db=[("elders", "R", "Kiểm tra sự cố thuộc NCT của người thân (QT-02)."),
             ("incidents", "RU", "Đọc chi tiết (bỏ note, timeline); ghi familyResponse; SELF_HANDLE → CLOSED FAMILY_HANDLED."),
             ("media", "R", "Ảnh / clip của sự cố, tạo URL có chữ ký."),
             ("rescue_missions", "RU", "Nhiệm vụ của sự cố cho dòng thời gian; SELF_HANDLE → hủy nhiệm vụ đang chạy "
              "(cancelledBy FAMILY)."),
             ("users, profiles", "RU", "Tên NV hiện trường (profiles); trả NV hiện trường về AVAILABLE khi hủy nhiệm vụ."),
             ("notifications", "C", "Lưu MISSION_CANCELLED cho NV hiện trường bị hủy nhiệm vụ.")],
         sql=[("Chi tiết sự cố cho người thân (GET /incidents/:id)",
               "db.incidents.findOne({ _id: incidentId, elderId: { $in: myElderIds } },\n"
               "  { note: 0, timeline: 0 })                     // null → FORBIDDEN / NOT_FOUND\n"
               "db.media.find({ incidentId, status: { $ne: 'FAILED' } }, { type: 1, status: 1,\n"
               "  publicId: 1, capturedAt: 1 })\n"
               "db.rescue_missions.find({ incidentId }).sort({ assignedAt: 1 })"),
              ("Cần trung tâm hỗ trợ (POST /incidents/:id/family-response, NEED_HELP)",
               "db.incidents.findOneAndUpdate(\n"
               "  { _id: incidentId, status: { $ne: 'CLOSED' }, familyResponse: null },\n"
               "  { $set: { familyResponse: 'NEED_HELP', familyRespondedAt: now },\n"
               "    $push: { timeline: { at: now, actorId: userId, action: 'FAMILY_RESPONSE' } } })"),
              ("Tôi tự xử lý được (SELF_HANDLE, một transaction — QT-17)",
               "db.incidents.findOneAndUpdate({ _id: incidentId, status: { $ne: 'CLOSED' } },\n"
               "  { $set: { status: 'CLOSED', result: 'FAMILY_HANDLED', familyResponse: 'SELF_HANDLE',\n"
               "      familyRespondedAt: now, closedAt: now } })   // null → INCIDENT_CLOSED\n"
               "const m = db.rescue_missions.findOneAndUpdate(\n"
               "  { incidentId, status: { $in: ['ASSIGNED', 'HANDLING'] } },\n"
               "  { $set: { status: 'CANCELLED', cancelledAt: now, cancelledBy: 'FAMILY',\n"
               "      cancelReason: 'Người thân tự xử lý' } })\n"
               "if (m) db.users.updateOne({ _id: m.responderId },\n"
               "  { $set: { availability: 'AVAILABLE' } })")]),

    dict(code="F20", name="Thông báo", ucs=["55"], mock=M_F20,
         desc="Màn hình danh sách thông báo dùng chung: tab \"Thông báo\" của Chế độ người thân và chuông góc trên ở R01 "
              "của nhân viên hiện trường. Hiện mới nhất trước, thông báo chưa đọc in đậm; nội dung là câu chung không có "
              "dữ liệu cá nhân (QT-15). Chạm một thông báo → đánh dấu đã đọc và mở màn liên quan theo FSD §2.5.",
         fields=[
             ("Danh sách thông báo", "List", "GET /notifications (#40), 20 dòng / trang, mới nhất trước, cuộn để tải thêm; "
              "unreadCount hiện số trên tab Thông báo / chuông R01."),
             ("Dòng thông báo", "Label", "content (câu chung theo api-spec §5) + thời gian dd/MM/yyyy HH:mm; readAt = null → "
              "in đậm + chấm."),
             ("Chạm dòng", "Link Button", "PUT /notifications/:id/read (#41) rồi mở màn theo type: INCIDENT_NEW / "
              "INCIDENT_DISPATCHED / INCIDENT_CLOSED → F19; SOS_NO_PLAN, DEVICE_OFFLINE, WEARABLE_LOW_BATTERY → F06; "
              "SUBSCRIPTION_ACTIVE → F15; MISSION_ASSIGNED → R02; MISSION_CANCELLED → R01."),
             ("Nhận push khi đang mở", "Polling", "onMessage (FCM) → tải lại #40 và cập nhật số chưa đọc."),
             ("Trống", "Message", "\"Chưa có thông báo\"."),
         ],
         db=[("notifications", "RU", "Đọc thông báo của người dùng (chỉ mục userId, createdAt), đếm chưa đọc; ghi readAt.")],
         sql=[("Danh sách thông báo (GET /notifications)",
               "db.notifications.find({ userId }, { type: 1, refId: 1, title: 1, content: 1,\n"
               "  readAt: 1, createdAt: 1 })\n"
               "  .sort({ createdAt: -1 }).skip((page - 1) * size).limit(size)\n"
               "db.notifications.countDocuments({ userId, readAt: null })      // unreadCount"),
              ("Đánh dấu đã đọc (PUT /notifications/:id/read)",
               "db.notifications.updateOne({ _id: notificationId, userId, readAt: null },\n"
               "  { $set: { readAt: now } })")]),
]

COLLS = {"users", "profiles", "elders", "medical_records", "cameras", "wearables", "heart_rate_readings",
         "service_packages", "subscriptions", "payments", "incidents", "media", "rescue_missions", "notifications"}


def check():
    assert [s["code"] for s in SCREENS] == [f"F{i}" for i in range(11, 21)]
    for s in SCREENS:
        assert 5 <= len([f for f in s["fields"] if len(f) == 3]) <= 12, s["code"]
        assert all(len(f) in (1, 3) for f in s["fields"]), s["code"]
        assert all(len(u) == 2 and u.isdigit() for u in s["ucs"]), s["code"]
        for t, crud, _ in s["db"]:
            assert set(crud) <= set("CRUD"), (s["code"], crud)
            for c in t.split(", "): assert c in COLLS, (s["code"], c)
        assert 1 <= len(s["sql"]) <= 3, s["code"]
        for _, q in s["sql"]:
            for ln in q.split("\n"): assert len(ln) <= 86, (s["code"], len(ln), ln)


if __name__ == "__main__":
    check()
    os.makedirs(V21, exist_ok=True)
    for s in SCREENS:
        print("mockup", s["mock"](os.path.join(V21, s["code"] + ".png")))
    print("ok", len(SCREENS), "screens")
