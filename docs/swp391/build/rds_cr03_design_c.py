"""RDS CR-03 (v2.1) — III. Design Specifications, Web CMS C01–C14 (nhân viên theo dõi + Admin).
Nguồn: docs/ba/FSD.md §2, §3, §7 · docs/ba/SRS.md §3.2–3.6, FR-02..05, FR-40..46, FR-60..65 ·
docs/sa/LLD.md §1–§4 · docs/sa/api-spec.md · docs/design/design.md §4.4.
Chạy: python -I -X utf8 rds_cr03_design_c.py  → mockups/v21/C01..C14.png + kiểm tra dữ liệu."""
import os, sys
sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/build")
sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/kit")
import build_rds_design_edc as D
from mockkit import CSS

OUT = D.MOCK + "/v21"

# ---------------- khung CMS v2.1: menu trái theo vai trò (FSD §3.2) ----------------
MY = """<style>
.lay{display:grid;grid-template-columns:212px 1fr;gap:22px}
.side{border-right:1.4px solid #888;padding-right:12px;font:16px Arial;min-height:420px}
.side .logo{font:bold 19px Arial;margin:6px 0 2px}
.side .role{font:13px Arial;color:#555;margin-bottom:14px}
.side .m{padding:9px 10px;border-radius:5px;margin:2px 0}
.side .m.on{background:#d9d9d9;font-weight:bold;border-left:5px solid #000}
.cnt{background:#000;color:#fff;border-radius:10px;padding:0 7px;font:bold 13px Arial;margin-left:6px}
main{min-width:0}
.toast{position:absolute;right:26px;top:64px;width:360px;background:#333;color:#fff;border-radius:8px;
  padding:10px 14px;box-shadow:4px 4px 0 #bbb;font:15px Arial;z-index:5}
.toast button{min-width:0;padding:3px 14px;font:bold 14px Arial;background:#fff}
.drw{display:grid;grid-template-columns:1fr 330px;gap:16px}
.drawer{border-left:2px solid #444;padding-left:14px;font:15px Arial}
.drawer h3{font:bold 18px Arial;margin:4px 0 8px}
.mods{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:18px;align-items:start}
.mods label{font:15px Arial;margin:8px 0 4px}
.mods input,.mods select{height:34px;font-size:15px}
.mods textarea{height:60px;font-size:15px}
.mods button{min-width:0;padding:5px 14px;font-size:15px}
.btns{display:flex;gap:10px;justify-content:flex-end;margin-top:12px}
.pick{border:1.2px solid #888;border-radius:5px;padding:6px 10px;margin:5px 0;font:15px Arial;display:flex;gap:8px;align-items:center}
.pick.on{border:2.4px solid #000;font-weight:bold}
.live{border:1.4px solid #888;border-radius:6px;padding:6px;font:14px Arial}
.cam2{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.sm{min-width:0 !important;padding:3px 10px !important;font-size:14px !important}
.banner{border:2px dashed #444;border-radius:6px;padding:6px 12px;font:15px Arial;margin:4px 0 10px;background:#f2f2f2}
.blink{background:#000;color:#fff;border-color:#000;font-weight:bold}
td .chip{white-space:nowrap}
input[type=checkbox],input[type=radio]{accent-color:#333}
.toast.inl{position:static;margin-left:auto;box-shadow:3px 3px 0 #bbb}
</style>"""

CB = '<input type=checkbox style="width:16px;height:16px;margin:0">'
CBX = '<input type=checkbox checked style="width:16px;height:16px;margin:0">'
RAD = '<input type=radio style="width:16px;height:16px;margin:0">'
RADX = '<input type=radio checked style="width:16px;height:16px;margin:0">'

MENU = {"MON": [("C04", "Bảng theo dõi", ""), ("C06", "Cảnh báo đang mở", "2"), ("C08", "Lịch sử sự cố", ""),
                ("C03", "Tài khoản", "")],
        "ADM": [("C09", "Người dùng", ""), ("C10", "Nhân viên", ""), ("C11", "Gói dịch vụ", ""), ("C12", "Thiết bị", ""),
                ("C13", "Phân công", "3"), ("C14", "Thống kê", ""), ("C03", "Tài khoản", "")]}
ROLE = {"MON": ("Đỗ Thị Mai", "Nhân viên theo dõi"), "ADM": ("Lê Quang", "Quản trị viên")}


def shell(role, on, title, body, toast=""):
    user, rname = ROLE[role]
    items = "".join(f'<div class="m{" on" if c == on else ""}">{n}' + (f"<span class=cnt>{k}</span>" if k else "")
                    + "</div>" for c, n, k in MENU[role])
    side = f"<div class=side><div class=logo>ElderCare CMS</div><div class=role>{rname}</div>{items}</div>"
    top = f"<div class=who><span>● Realtime</span><span>{user} ▾</span></div>"
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{MY}'
            f'<div class="frame">{top}{toast}<div class=lay>{side}<main><h1>{title}</h1>{body}</main></div></div>'
            "</body></html>")


def plain(title, body):
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{MY}'
            f'<div class="frame"><h1>{title}</h1>{body}</div></body></html>')


def shoot(html, out, w=1280):
    # mobile=True chỉ để render() chừa lề đáy 52px (nội dung có margin dưới) — tránh cắt viền khung
    return D.render(html, out, w=w, mobile=True)


def modal(title, body, ok="Lưu", danger=False):
    cls = " class=danger" if danger else ""
    return (f"<div class=modal><h3>{title}</h3>{body}"
            f"<div class=btns><button>Hủy</button><button{cls}>{ok}</button></div></div>")


def chip(t, dk=False): return f"<span class='chip{' dk' if dk else ''}'>{t}</span>"


ADV, BAS = "Advanced · đến 31/12/2026", "Basic · đến 15/01/2027"


# =====================================================================================
# MOCKUP
# =====================================================================================
def M_C01(o):
    return shoot(plain("Đăng nhập CMS", """
 <div class=lbl>ElderCare — Trung tâm theo dõi</div>
 <label>Số điện thoại*</label><input value="0912 345 678">
 <label>Mật khẩu*</label><div class=row style="margin:0"><input type=password value="12345678"><span>👁</span></div>
 <div class=row><button style="width:100%">Đăng nhập</button></div>
 <div style="color:#000;font:bold 15px Arial;border-left:5px solid #000;padding-left:8px">
  Số điện thoại hoặc mật khẩu không đúng</div>
 <div class=row><a>Quên mật khẩu?</a></div>
 <div class=box style="font-size:14px"><b>Hộp "Quên mật khẩu":</b> Vui lòng liên hệ trung tâm ElderCare để đặt lại mật
  khẩu · Hỗ trợ: <b>1900 0000</b> <button class=sm>Đã hiểu</button></div>"""), o, w=620)


def M_C02(o):
    def a(p):
        shoot(plain("Xác thực TOTP — thiết lập lần đầu", f"""
 <div class=grid2 style="column-gap:24px"><div>{D.qr(25, 7)}
  <div style="text-align:center;font:15px Consolas,monospace">JBSW Y3DP EHPK 3PXP <button class=sm>Sao chép</button></div></div>
  <div style="font:16px/1.6 Arial"><b>3 bước</b><br>1. Cài Google Authenticator hoặc Microsoft Authenticator.<br>
   2. Quét mã QR bên trái (tài khoản ElderCare:0901 000 001).<br>3. Nhập mã 6 số đang hiện trong ứng dụng.</div></div>
 <label>Mã xác thực*</label><div class=row style="margin-top:0">"""
              + "".join(f'<input style="width:52px;text-align:center" value="{d}">' for d in "4821") +
              """<input style="width:52px"><input style="width:52px"></div>
 <div class=note>Tự gửi khi đủ 6 số · mã tạm còn hạn 5 phút</div><a>Quay lại đăng nhập</a>"""), p, w=760)

    def b(p):
        shoot(plain("Xác thực TOTP", """
 <div class=lbl>Nhập mã 6 số trong ứng dụng xác thực của bạn.</div>
 <label>Mã xác thực*</label><div class=row style="margin-top:0">"""
              + "".join('<input style="width:52px">' for _ in range(6)) + """</div>
 <div style="font:bold 15px Arial;border-left:5px solid #000;padding-left:8px">Mã xác thực không đúng</div>
 <div class=row><a>Quay lại đăng nhập</a></div>"""), p, w=760)
    return D.two(o, a, b)


def M_C03(o):
    return shoot(shell("MON", "C03", "Tài khoản", """
 <div class=grid2><div><h3 style="font:bold 18px Arial;margin:0">Hồ sơ cá nhân</h3>
  <label>Họ tên*</label><input value="Đỗ Thị Mai">
  <label>Ngày sinh</label><input value="12/04/1996">
  <div class=kv style="margin-top:12px"><span>Số điện thoại</span><span>0912 345 678</span></div>
  <div class=kv><span>Vai trò</span><span>Nhân viên theo dõi</span></div>
  <div class=row><button>Lưu</button></div></div>
 <div><h3 style="font:bold 18px Arial;margin:0">Đổi mật khẩu</h3>
  <label>Mật khẩu hiện tại*</label><input type=password value="12345678">
  <label>Mật khẩu mới*</label><input type=password value="abc">
  <div style="font:14px Arial;margin-top:4px">Mật khẩu từ 8–32 ký tự, gồm cả chữ và số</div>
  <label>Nhập lại mật khẩu mới*</label><input type=password>
  <div class=row><button>Đổi mật khẩu</button></div></div></div>
 <div class=row style="border-top:1.4px solid #aaa;padding-top:10px"><span class=lbl>Phiên CMS hết hạn sau 12 giờ</span>
  <span class=grow></span><button class=danger>Đăng xuất</button></div>
 <div class=note>Mật khẩu tạm (Admin vừa đặt lại): ẩn menu và hồ sơ, chỉ còn khung "Đổi mật khẩu".</div>"""), o)


def M_C04(o):
    xl = "<button class=sm>Xử lý</button>"
    rows = [["<b>Nguyễn Thị Lan</b>", "78", chip(ADV), "<b>▲ 138</b> · 09:14", "2/2", "Đang đeo · 64%",
             "1 phút trước", f"Camera · 09:12 {xl}"],
            ["Lê Thị Cúc " + chip("Chưa phân công"), "85", chip("Advanced · còn 5 ngày", True), "<b>▲ 132</b> · 09:13",
             "1/1", "Đang đeo · 80%", "1 phút trước", f"SOS · 08:55 {xl}"],
            ["Trần Văn Hùng", "81", chip(BAS), "—", "1/1", "—", "3 phút trước", "—"],
            ["Phạm Văn Bình", "80", chip("Advanced · đến 20/01/2027"), "82 · 09:14", "<b>1/2 ✖</b>",
             "<b>Pin yếu 15%</b>", "1 phút trước", "—"],
            ["Hoàng Thị Na", "88", chip("Advanced · đến 02/02/2027"), "<span class=muted>— (mất kết nối)</span>",
             "1/1", "<b>Mất kết nối</b>", "<b>Mất kết nối 12 phút</b>", "—"]]
    return shoot(shell("MON", "C04", "Bảng theo dõi NCT", """
 <div class=tb><input placeholder="Tìm theo tên" style="width:280px">
  <span class=upd>Cập nhật 09:14:20 · nhịp tim làm mới mỗi 10 giây</span></div>"""
                       + D.tbl(["Tên", "Tuổi", "Gói", "Nhịp tim", "Camera", "Vòng tay", "Máy NCT", "Sự cố đang mở"],
                               rows, hl=(0, 1)) + """
 <div class=note>Dòng có sự cố mở: nền đỏ nhạt + vạch trái, luôn lên đầu. Chạm dòng → Chi tiết NCT (C05).</div>"""), o)


def M_C05(o):
    mr = "".join(f'<div style="margin:5px 0">{chip(t)} {x} <span class=lbl>· {d}</span></div>' for t, x, d in
                 [("Bệnh nền", "Tăng huyết áp, đái tháo đường type 2", "02/03/2025"),
                  ("Dị ứng", "<b>Penicillin</b>", "10/01/2024"),
                  ("Thuốc", "Amlodipin 5 mg sáng · Metformin 500 mg 📎", "15/11/2026"),
                  ("Tiền sử", "Mổ thay khớp háng trái 2023", "20/06/2023")])
    recent = D.tbl(["Thời gian", "Nguồn", "Kết quả"],
                   [["28/11/2026 21:40", "Nhịp tim", "Không cần xử lý"], ["03/11/2026 07:12", "Camera", "Cứu hộ xong"]])

    def a(p):
        shoot(shell("MON", "C04", "Chi tiết NCT: Phạm Văn Bình", f"""
 <div class=row style="margin-top:-6px">{chip(ADV)}<span class=lbl>Phụ trách: Đỗ Thị Mai</span><span class=grow></span>
  <button class=danger>Tạo sự cố</button></div>
 <div class=grid2 style="grid-template-columns:0.9fr 1.1fr;column-gap:18px">
  <div><div class=panel><h3>Thông tin NCT</h3>80 tuổi · Nam<br>Địa chỉ: 25 Nguyễn Trãi, Thanh Xuân, Hà Nội
   <div style="margin:6px 0">SĐT: <b style="font-size:20px">0912 000 111</b> <a>Gọi</a></div>
   <span class=lbl>Ghi chú người thân:</span> Ông đi lại chậm, hay dậy đêm.</div>
   <div class=panel style="margin-top:10px"><h3>Người thân</h3>Phạm Thị Hà · <b style="font-size:18px">0903 222 333</b> <a>Gọi</a></div>
   <div class=panel style="margin-top:10px"><h3>Hồ sơ y tế</h3>{mr}</div></div>
  <div><div class=panel><h3>Camera</h3><div class=cam2>
    <div class=live>{D.chart('▶ Phòng khách · đang phát · còn 04:32', 110)}</div>
    <div class=live><div class=img style="min-height:110px"></div>Phòng ngủ · {chip('OFFLINE', True)}
     <div class=muted>Camera đang mất kết nối</div></div></div>
    <div class=row style="margin:6px 0 0"><button class=sm>Xem trực tiếp</button><span class=lbl>(nút trên từng ô camera)</span></div></div>
   <div class=panel style="margin-top:10px"><h3>Nhịp tim</h3>
    <div class=row style="margin:0">♥ <b style="font-size:30px">82</b> lần/phút · 09:14:10<span class=grow></span>
     <div class=tabs style="margin:0"><span class=on>1 giờ</span><span>24 giờ</span></div></div>
    {D.chart('Biểu đồ nhịp tim (avg, min–max) + đường ngưỡng 45 / 130', 100)}</div>
   <div class=panel style="margin-top:10px"><h3>Sự cố gần đây</h3>{recent}</div></div></div>"""), p)

    def b(p):
        shoot(plain("Hộp thoại trên C05", "<div class=mods>" + modal("Tạo sự cố — Phạm Văn Bình", """
 <label>Ghi chú*</label><textarea>Camera phòng khách thấy ông ngồi bệt dưới sàn > 5 phút, không phản ứng.</textarea>
 <div class=note>Sự cố nguồn "Nhân viên", trạng thái Đang xử lý, người xử lý là bạn.</div>""", "Tạo sự cố", True)
                    + "<div></div></div>"), p, w=900)
    return D.two(o, a, b)


def M_C06(o):
    mo = "<button class=sm>Mở</button>"
    rows = [["06/12/2026 09:12", "Nguyễn Thị Lan", "Camera", chip("Mới", True) + " ●", "Chưa trả lời", "—", mo],
            ["06/12/2026 08:55", "Lê Thị Cúc", "SOS · Nhịp tim", chip("Đang xử lý · Mai"), "<b>Cần hỗ trợ</b>",
             "Vũ Văn Tuấn · Đang xử lý", mo],
            ["06/12/2026 08:40", "Trần Văn Hùng", "Nhân viên", chip("Đang xử lý · Mai"), "Chưa trả lời",
             "Hoàng Minh · Đã giao", mo]]
    toast = """<div class="toast inl"><b>SỰ CỐ MỚI</b> · Nguyễn Thị Lan · Camera · 09:12
 <div class=row style="margin:6px 0 0"><span>🔊 âm báo lặp mỗi 10 giây</span><span class=grow></span><button>Mở</button></div></div>"""
    return shoot(shell("MON", "C06", "Cảnh báo đang mở", f"""
 <div class=tb><span class=lbl>Làm mới theo socket · dự phòng mỗi 30 giây</span>{toast}</div>"""
                       + D.tbl(["Thời gian", "NCT", "Nguồn", "Trạng thái", "Người thân", "Nhiệm vụ", ""], rows, hl=(0,))
                       + """<div class=note>Thông báo nổi + âm báo hiện ở mọi màn CMS khi có incident.new; tab ẩn → thông báo
 trình duyệt. Tắt khi sự cố chuyển Đang xử lý hoặc nhân viên mở C07.</div>"""), o)


def M_C07(o):
    def a(p):
        shoot(shell("MON", "C06", "Sự cố · Nguyễn Thị Lan, 78", f"""
 <div class=row style="margin-top:-6px">{chip('Đang xử lý · Mai', True)}{chip('Camera')}{chip('SOS (gộp)')}
  <span class=lbl>Tạo 06/12/2026 09:12 · Xử lý 09:13</span></div>
 <div class=banner>⚠ Người thân chưa trả lời — cân nhắc gọi cho người thân trước khi điều người (không bắt buộc chờ).</div>
 <div class=cols3>
  <div class=panel><h3>Thông tin</h3>Nguyễn Thị Lan · 78 tuổi · Nữ<br>Địa chỉ: 12 Lý Thường Kiệt, Hoàn Kiếm, Hà Nội
   <div style="margin:6px 0">SĐT: <b style="font-size:19px">0912 000 123</b> <a>Gọi</a></div>
   Người thân: Trần Thu Hà<br><b style="font-size:18px">0903 000 456</b> <a>Gọi</a>
   <div class=box style="font-size:14px"><b>Hồ sơ y tế</b><br>▾ Dị ứng: <b>Penicillin</b><br>▸ Bệnh nền (2)<br>
    ▸ Thuốc (1)<br>▸ Tiền sử (1)</div></div>
  <div class=panel><h3>Bằng chứng</h3>Camera Phòng khách · 09:12:05 · tin cậy 0,87
   <div class=row style="margin:6px 0"><div class=img style="min-height:0;width:150px;height:84px"></div>
    <div class=img style="min-height:0;width:150px;height:84px"></div><span>Ảnh · ▶ Clip 10 giây</span></div>
   SOS 09:13 · vị trí ±15 m <a>Mở bản đồ</a>
   <div class=row style="margin:8px 0 4px"><b style="white-space:nowrap">Camera trực tiếp</b>{D.sel('Phòng khách', 170)}<button class=sm>Xem</button></div>
   {D.chart('Video HLS · còn 04:32 (CFG-11)', 120)}
   <div class=note>Nguồn Nhịp tim → biểu đồ nhịp tim quanh thời điểm phát hiện.</div></div>
  <div class=panel><h3>Hành động</h3>Trạng thái: <b>Đang xử lý</b> · Mai<br>
   Người thân: <b>Chưa trả lời</b><br>Nhiệm vụ hiện tại: —
   <div style="display:grid;gap:8px;margin:10px 0"><button>Điều nhân viên hiện trường</button>
    <button>Ghi nhận gọi xe bên ngoài</button><button class=danger>Đóng — không cần xử lý</button></div>
   <b>Lịch sử thao tác</b><ul class=tl><li>● 09:12 AI phát hiện ngã (Camera)</li><li>● 09:13 SOS gộp vào sự cố</li>
    <li>● 09:13 Mai bắt đầu xử lý</li></ul></div></div>"""), p)

    def b(p):
        ppl = (f"<div class='pick on'>{RADX} Vũ Văn Tuấn · 0987 654 321</div>"
               f"<div class=pick>{RAD} Hoàng Minh · 0978 111 222</div>")
        shoot(plain("Hộp thoại trên C07", "<div class=mods>"
                    + modal("Điều nhân viên hiện trường", ppl + """<div class=note>Chỉ người đang Rảnh. Danh sách rỗng:
 "Không có nhân viên hiện trường rảnh — hãy gọi xe bên ngoài" + nút Ghi nhận gọi xe bên ngoài.</div>""", "Điều đi")
                    + modal("Ghi nhận gọi xe bên ngoài", f"""<label>Đơn vị*</label>{D.sel('Cấp cứu 115')}
 <label>Thông tin xe / biển số</label><input value="29A-123.45"><label>Ghi chú</label><textarea></textarea>""",
                            "Lưu & đóng sự cố")
                    + modal("Đóng — không cần xử lý", """<label>Ghi chú</label><textarea>Báo nhầm, bà đang tập thể dục.</textarea>""",
                            "Đóng sự cố", True)
                    + modal("Hủy nhiệm vụ · Vũ Văn Tuấn", """<div class=lbl>Đang xử lý từ 09:20</div>
 <label>Lý do*</label><textarea>Người thân đã đưa bà đi viện.</textarea>""", "Hủy nhiệm vụ", True)
                    + "</div>"), p)
    return D.two(o, a, b)


def M_C08(o):
    rows = [["06/12/2026 07:40", "Nguyễn Thị Lan", "Camera", "Người thân tự xử lý", "6 phút", "Đỗ Thị Mai"],
            ["05/12/2026 22:15", "Lê Thị Cúc", "SOS", "Cứu hộ xong", "48 phút", "Đỗ Thị Mai"],
            ["04/12/2026 14:02", "Trần Văn Hùng", "Nhịp tim", "Gọi xe ngoài: Cấp cứu 115", "12 phút", "Ngô Văn Phúc"],
            ["03/12/2026 09:30", "Phạm Văn Bình", "Nhân viên", "Không cần xử lý", "4 phút", "Đỗ Thị Mai"]]
    return shoot(shell("MON", "C08", "Lịch sử sự cố", f"""
 <div class=tb>{D.sel('NCT: tất cả', 180)}{D.sel('Nguồn: tất cả', 170)}{D.sel('Kết quả: tất cả', 190)}
  <input value="06/11/2026 – 06/12/2026" style="width:230px"><button>Lọc</button></div>"""
                       + D.tbl(["Thời gian", "NCT", "Nguồn", "Kết quả", "Thời gian xử lý", "Người xử lý"], rows)
                       + D.PAGER + '<div class=note>Chạm dòng → C07 chế độ chỉ đọc.</div>'), o)


def M_C09(o):
    def a(p):
        rows = [["<b>Phạm Thị Hà</b>", "0903 222 333", "02/11/2026", "2", chip("Hoạt động")],
                ["Trần Thu Hà", "0903 000 456", "15/10/2026", "1", chip("Hoạt động")],
                ["Lê Văn Nam", "0988 765 432", "01/09/2026", "1", chip("Đã khóa", True)],
                ["Vũ Thị Hoa", "0977 123 456", "20/08/2026", "0", chip("Hoạt động")]]
        shoot(shell("ADM", "C09", "Người dùng", f"""
 <div class=tb><input placeholder="Tìm tên / SĐT">{D.sel('Trạng thái: tất cả', 200)}</div>
 <div class=drw><div>{D.tbl(['Họ tên', 'SĐT', 'Ngày đăng ký', 'Số NCT', 'Trạng thái'], rows, hl=(0,))}{D.PAGER}</div>
  <div class=drawer><h3>Phạm Thị Hà</h3><div class=kv><span>SĐT</span><span>0903 222 333</span></div>
   <div class=kv><span>Ngày sinh</span><span>08/08/1980</span></div>
   <div class=kv><span>Ngày đăng ký</span><span>02/11/2026</span></div>
   <div class=kv><span>Trạng thái</span><span>Hoạt động</span></div>
   <b>Người cao tuổi</b><div style="margin:4px 0">Phạm Văn Bình · {chip('Advanced · 20/01/2027')}</div>
   <div style="margin:4px 0">Phạm Thị Tư · {chip('Chưa có gói')}</div>
   <div class=note>Không hiển thị camera, nhịp tim, hồ sơ y tế (QT-02).</div>
   <div class=row><button class=danger>Khóa</button><button>Đặt lại mật khẩu</button></div></div></div>"""), p)

    def b(p):
        shoot(plain("Hộp thoại trên C09", "<div class=mods>"
                    + modal("Khóa tài khoản Phạm Thị Hà", "<label>Lý do*</label><textarea>Người dùng yêu cầu tạm khóa.</textarea>"
                            "<div class=note>Mọi phiên của người dùng hết hiệu lực ngay.</div>", "Khóa", True)
                    + "<div class=modal><h3>Mật khẩu tạm</h3><div style='font:bold 24px Consolas,monospace;margin:8px 0'>"
                      "k7Qm2xPa9wLt</div><div class=note>Chỉ hiện 1 lần. Người dùng phải đổi mật khẩu khi đăng nhập."
                      "</div><div class=btns><button>Sao chép</button><button>Đóng</button></div></div></div>"), p, w=900)
    return D.two(o, a, b)


def M_C10(o):
    act = "<a>Sửa</a><a>Khóa</a><a>Đặt lại MK</a>"

    def a(p):
        rows = [["Đỗ Thị Mai", "0912 345 678", "Theo dõi", chip("Hoạt động"), "12", "—", act],
                ["Ngô Văn Phúc", "0912 888 999", "Theo dõi", chip("Hoạt động"), "9", "—", act],
                ["Vũ Văn Tuấn", "0987 654 321", "Hiện trường", chip("Hoạt động"), "—", "Bận", act],
                ["Hoàng Minh", "0978 111 222", "Hiện trường", chip("Hoạt động"), "—", "Rảnh", act],
                ["Trần Thu", "0966 555 444", "Theo dõi", chip("Đã khóa", True), "0", "—", "<a>Sửa</a><a>Mở khóa</a>"],
                ["Lê Quang (bạn)", "0901 000 001", "Admin", chip("Hoạt động"), "—", "—", "<a>Sửa</a><a>Đặt lại MK</a>"]]
        shoot(shell("ADM", "C10", "Nhân viên", f"""
 <div class=tb>{D.sel('Vai trò: tất cả', 190)}{D.sel('Trạng thái: tất cả', 190)}<input placeholder="Tìm tên / SĐT"
  style="width:200px"><button class=add>+ Thêm nhân viên</button></div>"""
              + D.tbl(["Họ tên", "SĐT", "Vai trò", "Trạng thái", "Số NCT được giao", "Rảnh/Bận", "Hành động"], rows)
              + D.PAGER), p)

    def b(p):
        shoot(plain("Hộp thoại trên C10", "<div class=mods>"
                    + modal("Thêm nhân viên", f"""<label>Vai trò*</label>{D.sel('Nhân viên hiện trường')}
 <label>Họ tên*</label><input value="Đinh Văn Sơn"><label>Số điện thoại*</label><input value="0912 000 999">
 <div style="font:14px Arial;margin-top:4px">Số điện thoại đã được đăng ký</div>""", "Tạo tài khoản")
                    + modal("Khóa nhân viên Đỗ Thị Mai", """<div style="font:15px Arial">Nhân viên đang phụ trách
 <b>12</b> người cao tuổi. Sau khi khóa, hãy phân công lại ở mục Phân công.</div><label>Lý do*</label>
 <textarea>Nghỉ việc từ 07/12/2026.</textarea>""", "Khóa", True) + "</div>"), p, w=900)
    return D.two(o, a, b)


def M_C11(o):
    sua = "<a>Sửa</a>"

    def a(p):
        rows = [["Basic 1 tháng", chip("Basic"), "30 ngày", "150.000 ₫", "18", "Đang bán", sua],
                ["Basic 6 tháng", chip("Basic"), "180 ngày", "790.000 ₫", "25", "Đang bán", sua],
                ["Advanced 1 tháng", chip("Advanced", True), "30 ngày", "290.000 ₫", "21", "Đang bán", sua],
                ["Advanced 12 tháng", chip("Advanced", True), "365 ngày", "2.990.000 ₫", "26", "Đang bán", sua],
                ["Advanced thử nghiệm", chip("Advanced", True), "7 ngày", "50.000 ₫", "0", "<b>Ngừng bán</b>", sua]]
        shoot(shell("ADM", "C11", "Gói dịch vụ", """<div class=tb><span class=note>Không xóa gói — chỉ ngừng bán.
 Sửa giá không ảnh hưởng đơn đã tạo.</span><button class=add>+ Thêm gói</button></div>"""
              + D.tbl(["Tên gói", "Loại", "Thời hạn", "Giá", "Đăng ký đang hiệu lực", "Đang bán", "Hành động"], rows)), p)

    def b(p):
        shoot(plain("Hộp thoại trên C11", "<div class=mods>" + modal("Sửa gói: Advanced 1 tháng", f"""
 <label>Tên gói*</label><input value="Advanced 1 tháng">
 <label>Loại* (khóa khi sửa)</label><div style="opacity:.55">{D.sel('Advanced')}</div>
 <div class=grid2 style="column-gap:12px"><div><label>Thời hạn (ngày)*</label><input value="30"></div>
  <div><label>Giá (đ)*</label><input value="290.000"></div></div>
 <label>Mô tả</label><textarea>Camera AI phát hiện ngã + vòng tay đo nhịp tim + SOS.</textarea>
 <div class=row>Đang bán <span class="toggle on"></span></div>""") + "<div></div></div>"), p, w=900)
    return D.two(o, a, b)


def M_C12(o):
    a, b, c = o + ".a.png", o + ".b.png", o + ".c.png"
    rows = [["EC-0007", "nRF52840-MAX30102 v1", "ASSIGNED", "Nguyễn Thị Lan", "64%", "06/12/2026 09:14",
             "<a>Thu hồi</a><a>Đánh dấu hỏng</a>"],
            ["EC-0003", "nRF52840-MAX30102 v1", "ASSIGNED", "Phạm Văn Bình", "<b>15%</b>", "06/12/2026 09:14",
             "<a>Thu hồi</a><a>Đánh dấu hỏng</a>"],
            ["EC-0011", "nRF52840-MAX30102 v1", "ASSIGNED", "Hoàng Thị Na", "52%", "<b>Mất kết nối · 09:02</b>",
             "<a>Thu hồi</a><a>Đánh dấu hỏng</a>"],
            ["EC-0012", "nRF52840-MAX30102 v1", "IN_STOCK", "—", "—", "—", "<a>Đánh dấu hỏng</a>"],
            ["EC-0001", "nRF52840-MAX30102 v1", "BROKEN", "—", "—", "—", "<a>Nhập lại kho</a>"]]
    shoot(shell("ADM", "C12", "Thiết bị", f"""<div class=tabs><span class=on>Vòng tay</span><span>Camera</span></div>
 <div class=tb>{D.sel('Trạng thái: tất cả', 200)}<input placeholder="Mã vòng hoặc tên NCT" style="width:240px">
  <button class=add>+ Nhập vòng tay</button></div>"""
          + D.tbl(["Mã vòng", "Model", "Trạng thái", "NCT", "Pin", "Lần cuối có dữ liệu", "Hành động"], rows)
          + D.PAGER), a)
    cams = [["Nguyễn Thị Lan", "Camera 1", "Phòng khách", "ONLINE", "06/12/2026 09:14"],
            ["Nguyễn Thị Lan", "Camera 2", "Phòng ngủ", "ONLINE", "06/12/2026 09:14"],
            ["Phạm Văn Bình", "Camera ngủ", "Phòng ngủ", "<b>OFFLINE</b>", "06/12/2026 07:55"],
            ["Trần Văn Hùng", "Cửa sau", "Bếp", "DISABLED", "01/12/2026 18:20"]]
    shoot(shell("ADM", "C12", "Thiết bị", f"""<div class=tabs><span>Vòng tay</span><span class=on>Camera</span></div>
 <div class=tb>{D.sel('Trạng thái: tất cả', 200)}<input placeholder="Tên NCT" style="width:240px"></div>"""
          + D.tbl(["NCT", "Tên camera", "Phòng", "Trạng thái", "Lần hoạt động cuối"], cams)
          + '<div class=note>Chỉ xem — Admin không xem hình camera (QT-02).</div>' + D.PAGER), b)
    shoot(plain("Hộp thoại trên C12", "<div class=mods>"
                + modal("Nhập vòng tay", """<label>Mã vòng*</label><input value="EC-0031">
 <label>Model*</label><input value="nRF52840-MAX30102 v1">""", "Nhập kho")
                + modal("Thu hồi vòng EC-0007", "<div style='font:15px Arial'>Gỡ vòng khỏi Nguyễn Thị Lan và đưa về kho?</div>",
                        "Thu hồi", True) + "</div>"), c, w=900)
    D.combine([a, b, c], o)
    return o


def M_C13(o):
    def a(p):
        rows = [[CBX, "Lê Thị Cúc", "85", chip("Advanced · còn 5 ngày", True), "01/12/2026", "Mới kích hoạt"],
                [CBX, "Hoàng Văn Nam", "79", chip(BAS), "28/11/2026", "<b>Nhân viên đã bị khóa</b> (Trần Thu)"],
                [CB, "Vũ Thị Lệ", "83", chip(ADV), "05/12/2026", "Mới kích hoạt"]]
        shoot(shell("ADM", "C13", "Phân công NCT", """<div class=tabs><span class=on>Chưa phân công <span class=cnt>3</span>
 </span><span>Đã phân công</span></div>
 <div class=tb><b style="font:15px Arial">Đã chọn 2 NCT</b><button class=add>Giao cho…</button></div>"""
              + D.tbl([CB, "NCT", "Tuổi", "Gói", "Ngày kích hoạt", "Lý do"], rows, hl=(0, 1))
              + '<div class=note>Tab "Đã phân công": thêm bộ lọc theo nhân viên theo dõi; cột Lý do thay bằng Người phụ trách.</div>'), p)

    def b(p):
        ppl = (f"<div class='pick on'>{RADX} Đỗ Thị Mai · đang giao 12 NCT</div>"
               f"<div class=pick>{RAD} Ngô Văn Phúc · đang giao 9 NCT</div>")
        shoot(plain("Hộp thoại trên C13", "<div class=mods>" + modal("Giao 2 NCT cho…", ppl, "Lưu")
                    + modal("Xác nhận", "<div style='font:15px Arial'>Sự cố đang mở của NCT này sẽ chuyển sang "
                            "<b>Đỗ Thị Mai</b>.</div><div class=lbl>(Lê Thị Cúc — SOS 08:55)</div>", "Đồng ý")
                    + "</div>"), p, w=900)
    return D.two(o, a, b)


def M_C14(o):
    st = [("Người thân", "128"), ("Người cao tuổi", "142"), ("Gói Basic hiệu lực", "61"),
          ("Gói Advanced hiệu lực", "47"), ("Doanh thu kỳ", "18.450.000 ₫")]
    stats = "".join(f"<div class=stat>{n}<b style='font-size:22px'>{v}</b></div>" for n, v in st)
    tt = D.tbl(["Thời gian xử lý", "Trung bình", "P90"],
               [["Tạo → bấm Xử lý", "1 phút 20 giây", "3 phút 05 giây"], ["Tạo → đóng", "24 phút", "52 phút"],
                ["Giao nhiệm vụ → hoàn tất", "31 phút", "58 phút"]])
    return shoot(shell("ADM", "C14", "Báo cáo thống kê", f"""
 <div class=tb><span class=lbl>Từ ngày</span><input value="06/11/2026" style="width:140px"><span class=lbl>Đến ngày</span>
  <input value="06/12/2026" style="width:140px"><button>Xem</button><span class=grow></span>{D.sel('CSV: Thanh toán', 190)}
  <button>Xuất CSV</button></div>
 <div class="stats s5">{stats}</div>
 <div class=grid2 style="column-gap:18px"><div>{D.chart('Cột: doanh thu theo ngày, tách Basic / Advanced', 160)}</div>
  <div>{D.chart('Cột chồng: sự cố theo nguồn (Camera, Nhịp tim, SOS, Nhân viên) × kết quả', 160)}</div></div>
 <div class=grid2 style="column-gap:18px"><div>{tt}</div>
  <div class=box>Đóng "không cần xử lý": <b>32,5 %</b><br>Người thân tự xử lý: <b>18,0 %</b><br>
   Nhiệm vụ cứu hộ: <b>23</b> (hoàn tất 20 · hủy 3)</div></div>"""), o)


# =====================================================================================
# NỘI DUNG TỪNG MÀN.  fields: (tên, kiểu, mô tả) hoặc 1 phần tử = dòng nhóm.
# =====================================================================================
SCREENS = [
    dict(code="C01", name="Đăng nhập CMS", ucs=["02", "04"], mock=M_C01,
         desc="Màn đăng nhập chung của Web CMS cho nhân viên theo dõi (MONITOR) và Admin; mở khi chưa có phiên, phiên CMS "
              "hết hạn (CFG-13: 12 giờ) hoặc bị thu hồi (AUTH_TOKEN_INVALID). Đăng nhập bằng SĐT + mật khẩu với "
              "channel=CMS: MONITOR vào thẳng C04, ADMIN phải qua bước TOTP (C02). Sai liên tiếp CFG-10 (5 lần) bị khóa "
              "tạm 15 phút; tài khoản FAMILY / RESPONDER bị từ chối vì dùng ứng dụng di động.",
         fields=[("Số điện thoại*", "Text Box", "V-PHONE: 10 số, đầu 03/05/07/08/09; bỏ khoảng trắng, +84 → 0. Sai → "
                                               "\"Số điện thoại không hợp lệ\" dưới ô."),
                 ("Mật khẩu*", "Password Box", "Bắt buộc; nút ẩn/hiện. Không giữ lại sau lỗi mạng (FSD §2.1)."),
                 ("Đăng nhập", "Button", "POST /auth/login (#2) {phone, password, channel: \"CMS\"}; spinner + khóa nút. "
                  "MONITOR → lưu token, kết nối Socket.IO namespace /cms → C04. ADMIN ({totpRequired, totpSetup, "
                  "tempToken}) → C02."),
                 ("Dòng lỗi", "Message", "Đỏ dưới nút: AUTH_INVALID \"Số điện thoại hoặc mật khẩu không đúng\"; "
                  "AUTH_TEMP_LOCKED \"Bạn đã nhập sai quá nhiều lần. Vui lòng thử lại sau {n} phút.\" "
                  "(details.retryAfterMinutes); AUTH_LOCKED \"Tài khoản đã bị khóa. Vui lòng liên hệ quản trị viên.\"; "
                  "FORBIDDEN \"Tài khoản này dùng trên ứng dụng di động\"."),
                 ("Quên mật khẩu?", "Link Button", "Dialog câu FR-04 \"Vui lòng liên hệ trung tâm ElderCare để đặt lại "
                  "mật khẩu\" + SĐT hỗ trợ (hằng số) + nút \"Đã hiểu\"; không gọi API."),
                 ("Bắt buộc đổi mật khẩu", "Navigation", "me.mustChangePassword = true (mật khẩu tạm — QT-13) → mở C03 "
                  "chỉ có khung đổi mật khẩu, không quay lại được."),
                 ("RATE_LIMITED", "Message", "Toast \"Bạn thao tác quá nhanh. Vui lòng thử lại sau.\", khóa nút 30 giây.")],
         db=[("users", "RU", "Tìm theo phone; kiểm passwordHash (argon2id), status, role, lockedUntil; tăng / đặt lại "
                             "failedLogins, đặt lockedUntil khi sai CFG-10 lần."),
             ("profiles", "R", "fullName, dob cho đối tượng Me trả về.")],
         sql=[("Đăng nhập sai — tăng bộ đếm, khóa tạm (POST /auth/login)",
               """const u = await User.findOne({ phone: "0912345678" })
// argon2.verify(u.passwordHash, password) === false
await User.updateOne({ _id: u._id }, {
  $inc: { failedLogins: 1 },
  $set: { lockedUntil: u.failedLogins + 1 >= 5 ? new Date(Date.now() + 15 * 60e3)
                                               : null } })"""),
              ("Đăng nhập đúng — đặt lại bộ đếm, đọc hồ sơ",
               """await User.updateOne({ _id: u._id, status: "ACTIVE" },
  { $set: { failedLogins: 0, lockedUntil: null } })
const p = await Profile.findOne({ userId: u._id }, { fullName: 1, dob: 1 })
// ADMIN → jwt.sign({ sub, purpose: "totp" }, secret, { expiresIn: "5m" })""")]),

    dict(code="C02", name="Xác thực TOTP", ucs=["03"], mock=M_C02,
         desc="Bước 2 của đăng nhập CMS, chỉ dành cho Admin (FR-03), mở từ C01 khi API trả totpRequired. Lần đầu "
              "(totpSetup = true) màn hiện mã QR + chuỗi secret để quét bằng ứng dụng xác thực; các lần sau chỉ có 6 ô "
              "nhập mã. Mã tạm (tempToken) có hạn 5 phút; mất điện thoại xác thực thì chạy script reset-totp trên máy "
              "chủ (không có giao diện).",
         fields=[("Lần đầu (totpSetup = true)",),
                 ("Mã QR", "Image", "POST /auth/totp/setup (#3, Bearer tempToken) → qrDataUrl (200 px) của "
                  "otpauth://totp/ElderCare:<SĐT>?secret=…"),
                 ("Chuỗi secret", "Label", "secret Base32 chia nhóm 4 ký tự + nút \"Sao chép\" khi không quét được."),
                 ("Hướng dẫn 3 bước", "Label", "1. Cài Google / Microsoft Authenticator · 2. Quét mã · 3. Nhập mã 6 số."),
                 ("Mọi lần",),
                 ("Mã xác thực*", "Text Box (6 ô)", "V-TOTP \"Mã xác thực gồm 6 chữ số\"; chỉ nhận số, tự chuyển ô, dán "
                  "được; đủ 6 số tự gửi POST /auth/totp/verify (#4) {code}."),
                 ("Xác thực thành công", "Navigation", "Mã đúng (lệch ±1 bước 30 giây) → lưu token CMS, kết nối socket "
                  "/cms → C09."),
                 ("Lỗi mã", "Message", "AUTH_TOTP_INVALID → \"Mã xác thực không đúng\" dưới ô, xóa 6 ô, focus ô đầu "
                  "(tính vào CFG-10); AUTH_TEMP_LOCKED → toast + về C01."),
                 ("Mã tạm hết hạn", "Message", "AUTH_TOKEN_INVALID → toast \"Phiên đăng nhập đã hết hạn. Vui lòng đăng "
                  "nhập lại.\" → C01."),
                 ("Quay lại đăng nhập", "Link Button", "Bỏ tempToken → C01.")],
         db=[("users", "RU", "Đọc role, totpEnabled; setup ghi totpSecret 🔒 (AES-256-GCM); verify đặt totpEnabled = true, "
                             "tăng / đặt lại failedLogins.")],
         sql=[("Tạo secret lần đầu (POST /auth/totp/setup)",
               """const secret = authenticator.generateSecret()
await User.updateOne({ _id: sub, role: "ADMIN", totpEnabled: { $ne: true } },
  { $set: { totpSecret: encrypt(secret) } })   // modifiedCount 0 → FORBIDDEN"""),
              ("Kiểm mã 6 số (POST /auth/totp/verify)",
               """const u = await User.findById(sub, { totpSecret: 1, failedLogins: 1 })
const ok = authenticator.verify({ token: code, secret: decrypt(u.totpSecret) })
await User.updateOne({ _id: sub }, ok
  ? { $set: { totpEnabled: true, failedLogins: 0 } }
  : { $inc: { failedLogins: 1 } })              // sai → AUTH_TOTP_INVALID""")]),

    dict(code="C03", name="Tài khoản", ucs=["04", "05"], mock=M_C03,
         desc="Trang tài khoản dùng chung cho mọi vai trò CMS, mở từ mục \"Tài khoản\" ở menu trái hoặc tự mở khi tài "
              "khoản có cờ mustChangePassword (QT-13). Xem / sửa hồ sơ cá nhân (FR-05), đổi mật khẩu (FR-04) và đăng "
              "xuất. Đổi mật khẩu làm các phiên khác hết hiệu lực (QT-14) nhưng giữ phiên hiện tại bằng token mới.",
         fields=[("Hồ sơ cá nhân",),
                 ("Họ tên*", "Text Box", "V-NAME; giá trị ban đầu từ GET /me (#6)."),
                 ("Ngày sinh", "Date Picker", "V-DOB, không bắt buộc, dd/MM/yyyy."),
                 ("Số điện thoại · Vai trò", "Label", "Chỉ xem (QT-01): \"Nhân viên theo dõi\" / \"Quản trị viên\"."),
                 ("Lưu", "Button", "PUT /me/profile (#7) {fullName, dob} → toast xanh \"Đã lưu\"; VALIDATION_ERROR → lỗi "
                  "dưới ô theo details[].field."),
                 ("Đổi mật khẩu",),
                 ("Mật khẩu hiện tại* · mới* · nhập lại*", "Password Box", "Mới theo V-PASS và khác mật khẩu hiện tại "
                  "(\"Mật khẩu mới phải khác mật khẩu hiện tại\"); nhập lại không khớp → \"Mật khẩu nhập lại không "
                  "khớp\" (kiểm ở client)."),
                 ("Đổi mật khẩu", "Button", "PUT /me/password (#8) → lưu token mới, toast xanh; AUTH_WRONG_PASSWORD "
                  "\"Mật khẩu hiện tại không đúng\" dưới ô đầu (tính vào CFG-10)."),
                 ("Chế độ bắt buộc đổi", "Panel", "mustChangePassword = true (PASSWORD_CHANGE_REQUIRED): ẩn menu trái và "
                  "phần hồ sơ, chỉ còn khung đổi mật khẩu; đổi xong → C04 (MONITOR) / C09 (ADMIN)."),
                 ("Đăng xuất", "Button", "Hộp xác nhận → POST /auth/logout (#5) (tokenVersion++) → ngắt socket /cms, xóa "
                  "token → C01.")],
         db=[("users", "RU", "phone, role, mustChangePassword; đổi mật khẩu ghi passwordHash, tắt mustChangePassword, "
                             "tăng tokenVersion; đăng xuất tăng tokenVersion."),
             ("profiles", "RU", "Đọc / sửa fullName, dob.")],
         sql=[("Sửa hồ sơ (PUT /me/profile)",
               """await Profile.findOneAndUpdate({ userId: me },
  { $set: { fullName: "Đỗ Thị Mai", dob: new Date("1996-04-12") } },
  { new: true, runValidators: true })"""),
              ("Đổi mật khẩu (PUT /me/password)",
               """const u = await User.findById(me)   // argon2.verify(currentPassword) sai
                                     // → AUTH_WRONG_PASSWORD, failedLogins + 1
await User.updateOne({ _id: me }, {
  $set: { passwordHash: await argon2.hash(newPassword), mustChangePassword: false },
  $inc: { tokenVersion: 1 } })        // trả token mới với tv = tokenVersion + 1"""),
              ("Đăng xuất (POST /auth/logout)",
               """await User.updateOne({ _id: me }, { $inc: { tokenVersion: 1 } })""")]),

    dict(code="C04", name="Bảng theo dõi NCT", ucs=["40", "33"], mock=M_C04,
         desc="Trang mặc định của nhân viên theo dõi (menu \"Bảng theo dõi\"). Liệt kê NCT được giao cho mình và NCT có gói "
              "còn hiệu lực nhưng chưa phân công (nhãn \"Chưa phân công\" — QT-02), mỗi dòng có gói, nhịp tim mới nhất, "
              "trạng thái camera / vòng tay / máy NCT và sự cố đang mở; dòng có sự cố mở lên đầu. Làm mới khi nhận socket "
              "elder.updated / incident.* và cột nhịp tim mỗi CFG-04 (10 giây); thiết bị coi là mất kết nối sau CFG-05.",
         fields=[("Tìm theo tên", "Text Box", "Lọc ngay trên danh sách đã tải (client), không phân biệt dấu / hoa thường."),
                 ("Bảng NCT", "Table", "GET /monitor/elders (#51); sắp xếp: có sự cố mở trước, rồi theo tên. Dòng có sự cố "
                  "mở: nền đỏ nhạt + vạch trái. Empty: \"Không có dữ liệu\"."),
                 ("Tên · Tuổi", "Column", "fullName (+ nhãn \"Chưa phân công\" khi assigned = false); tuổi tính từ dob."),
                 ("Gói", "Column", "Nhãn gói FSD §2.3: Basic (teal) / Advanced (tím) · đến dd/MM/yyyy; còn ≤ 7 ngày → "
                  "chip vàng \"… còn {n} ngày\"."),
                 ("Nhịp tim", "Column", "latestHeartRate.bpm + giờ đo; abnormal (< 45 hoặc > 130 — CFG-02) → đỏ + ▲/▼; "
                  "gói Basic → \"—\"; vòng mất kết nối → \"—\" xám."),
                 ("Camera", "Column", "Số ONLINE / tổng từ cameraStates; có camera OFFLINE → chữ đỏ + ✖."),
                 ("Vòng tay · Máy NCT", "Column", "wearableState: đang đeo / pin % (đỏ khi < 20% — CFG-06) / Mất kết nối; "
                  "deviceState: \"{n} phút trước\" hoặc \"Mất kết nối\" (lastSeenAt quá CFG-05)."),
                 ("Sự cố đang mở", "Column", "openIncident: nguồn (Camera / Nhịp tim / SOS / Nhân viên) + giờ tạo + nút "
                  "\"Xử lý\" → C07 (incidentId)."),
                 ("Chạm dòng", "Navigation", "→ C05 Chi tiết NCT (elderId)."),
                 ("Làm mới realtime", "Socket", "incident.new / incident.updated / elder.updated (namespace /cms) → gọi "
                  "lại #51 (REST là nguồn sự thật); setInterval 10 giây (CFG-04) cho cột nhịp tim; mất socket → tự nối lại."),
                 ("Cảnh báo toàn cục", "Toast + Sound", "incident.new → thông báo nổi + âm báo lặp (đặc tả ở C06).")],
         db=[("elders", "R", "NCT ACTIVE có assignedTo = mình hoặc null; fullName, dob, device.lastSeenAt."),
             ("subscriptions", "R", "activePlan (QT-03): tier, endDate; lọc NCT chưa phân công phải có gói còn hiệu lực."),
             ("heart_rate_readings", "R", "bpm mới nhất của NCT Advanced."),
             ("wearables, cameras", "R", "battery, worn, lastSeenAt của vòng ASSIGNED; status / enabled của camera."),
             ("incidents", "R", "Sự cố NEW / IN_PROGRESS của các NCT (openIncident).")],
         sql=[("NCT được giao + chưa phân công có gói (GET /monitor/elders)",
               """const elders = await Elder.find({ status: "ACTIVE",
  $or: [{ assignedTo: me }, { assignedTo: null }] }).lean()
const plans = await Subscription.find({ elderId: { $in: ids }, status: "ACTIVE",
  startDate: { $lte: now }, endDate: { $gt: now } },
  { elderId: 1, tier: 1, endDate: 1 })
const open = await Incident.find({ elderId: { $in: ids },
  status: { $in: ["NEW", "IN_PROGRESS"] } }, { elderId: 1, status: 1, source: 1 })"""),
              ("Nhịp tim mới nhất mỗi NCT Advanced",
               """db.heart_rate_readings.aggregate([
  { $match: { "meta.elderId": { $in: advancedIds },
              time: { $gte: new Date(Date.now() - 10 * 60e3) } } },
  { $sort: { time: -1 } },
  { $group: { _id: "$meta.elderId",
              bpm: { $first: "$bpm" }, time: { $first: "$time" } } }])"""),
              ("Trạng thái thiết bị",
               """db.wearables.find({ elderId: { $in: ids }, status: "ASSIGNED" },
  { elderId: 1, battery: 1, worn: 1, lastSeenAt: 1 })
db.cameras.find({ elderId: { $in: ids } },
  { elderId: 1, name: 1, status: 1, enabled: 1 })""")]),

    dict(code="C05", name="Chi tiết NCT", ucs=["40", "41", "42", "11", "44"], mock=M_C05,
         desc="Chi tiết một NCT cho nhân viên theo dõi, mở khi chạm dòng ở C04 (BP: Open elderly detail). Cột trái: thông "
              "tin NCT, người thân, gói, hồ sơ y tế (chỉ xem); cột phải: lưới camera xem trực tiếp (FR-41, phiên CFG-11), "
              "nhịp tim (cần Advanced) và sự cố gần đây. Khi thấy dấu hiệu bất thường mà NCT chưa có sự cố mở, nhân viên "
              "bấm \"Tạo sự cố\" (nguồn MANUAL, người xử lý = mình) rồi chuyển sang C07; NCT ngoài phạm vi → FORBIDDEN (QT-02).",
         fields=[("Cột trái — Thông tin",),
                 ("Thông tin NCT", "Label", "GET /elders/:id (#12): họ tên, tuổi, giới tính, địa chỉ, ghi chú người thân "
                  "(note); SĐT chữ to + link tel: \"Gọi\"."),
                 ("Người thân · Gói", "Label", "Họ tên + SĐT người quản lý (familyId) + \"Gọi\" (tel:); nhãn gói FSD §2.3."),
                 ("Hồ sơ y tế", "List", "GET /elders/:id/medical-records (#18): chip loại, nội dung, ngày; 📎 mở tệp bằng "
                  "URL có chữ ký (CFG-15). Chỉ xem."),
                 ("Cột phải — Theo dõi",),
                 ("Lưới camera", "Video", "GET /elders/:id/cameras (#22): ô mỗi camera (tên, phòng, trạng thái). \"Xem "
                  "trực tiếp\" → POST /cameras/:id/live (#26) → phát HLS trong ô, đếm ngược CFG-11 (5 phút); hết hạn → "
                  "\"Xem tiếp\". LIVE_NOT_AVAILABLE → \"Camera đang mất kết nối\" trong ô."),
                 ("Nhịp tim", "Chart", "Số mới nhất GET /elders/:id/heart-rate/latest (#30) mỗi CFG-04; tab 1 giờ / 24 giờ "
                  "GET /elders/:id/heart-rate?range= (#29), đường ngưỡng 45 / 130. Gói Basic → thẻ khóa \"Cần gói "
                  "Advanced\" (PLAN_REQUIRED), không gọi lại."),
                 ("Sự cố gần đây", "Table", "GET /incidents?elderId=&size=5 (#38): thời gian, nguồn, trạng thái / kết quả; "
                  "chạm → C07."),
                 ("Tạo sự cố", "Button", "Ẩn khi NCT đang có sự cố mở (openIncident ≠ null)."),
                 ("Hộp \"Tạo sự cố\"", "Modal", "Ghi chú* (V-TEXT, bắt buộc) → POST /incidents (#52) {elderId, note} → C07. "
                  "VALIDATION_ERROR \"NCT đang có sự cố mở\" → toast + mở C07 của details.incidentId."),
                 ("elder.updated / incident.*", "Socket", "Sự kiện có elderId trùng → tải lại #12 và sự cố gần đây.")],
         db=[("elders", "R", "Hồ sơ NCT (canAccessElder: assignedTo = mình hoặc null)."),
             ("users, profiles", "R", "SĐT và họ tên người thân (familyId)."),
             ("subscriptions", "R", "activePlan để hiện nhãn gói, quyết định có gọi API nhịp tim."),
             ("medical_records", "R", "Danh sách hồ sơ y tế, giải mã medicalHistory 🔒."),
             ("cameras", "R", "Danh sách camera (không trả rtspUrl); kiểm ONLINE trước khi cấp phiên xem."),
             ("heart_rate_readings", "R", "Giá trị mới nhất và chuỗi gộp theo phút / 10 phút."),
             ("incidents", "CR", "Sự cố gần đây; tạo sự cố MANUAL."),
             ("notifications", "C", "INCIDENT_NEW cho người thân khi tạo sự cố (push FCM).")],
         sql=[("Biểu đồ nhịp tim 1 giờ (GET /elders/:id/heart-rate?range=1h)",
               """db.heart_rate_readings.aggregate([
  { $match: { "meta.elderId": elderId,
              time: { $gte: new Date(Date.now() - 3600e3) } } },
  { $group: { _id: { $dateTrunc: { date: "$time", unit: "minute" } },
              avg: { $avg: "$bpm" }, min: { $min: "$bpm" }, max: { $max: "$bpm" } } },
  { $sort: { _id: 1 } }])"""),
              ("Hồ sơ y tế & camera",
               """db.medical_records.find({ elderId }).sort({ type: 1, recordDate: -1 })
db.cameras.find({ elderId }, { rtspUrl: 0 })"""),
              ("Tạo sự cố (POST /incidents)",
               """await Incident.create({ elderId, source: "MANUAL",
  sources: [{ source: "MANUAL", at: now }], status: "IN_PROGRESS",
  handledBy: me, startedAt: now, note,
  timeline: [{ at: now, actorId: me, action: "CREATED" }] })
// trùng unique partial index { elderId } (sự cố mở) → VALIDATION_ERROR""")]),

    dict(code="C06", name="Cảnh báo đang mở", ucs=["43"], mock=M_C06,
         desc="Danh sách sự cố chưa đóng (NEW, IN_PROGRESS) do nhân viên theo dõi phụ trách hoặc của NCT chưa phân công "
              "(FR-43), mở từ menu \"Cảnh báo đang mở\" (số đếm đỏ). Làm mới theo socket incident.new / incident.updated "
              "và mỗi 30 giây (dự phòng mất socket). Màn này cũng đặc tả cảnh báo toàn cục: ở mọi màn CMS, sự cố mới hoặc "
              "phát hiện gộp (QT-05) bật thông báo nổi + âm báo lặp tới khi sự cố IN_PROGRESS hoặc nhân viên mở C07.",
         fields=[("Bảng sự cố đang mở", "Table", "GET /incidents?status=open (#38), mới nhất trước. Empty: \"Không có dữ "
                                                 "liệu\"."),
                 ("Thời gian · NCT · Nguồn", "Column", "createdAt dd/MM/yyyy HH:mm; elderName; nguồn đầu + nguồn gộp "
                  "(Camera / Nhịp tim / SOS / Nhân viên)."),
                 ("Trạng thái", "Column", "NEW → chip đỏ nhấp nháy \"Mới\"; IN_PROGRESS → \"Đang xử lý · {handledBy}\"."),
                 ("Người thân", "Column", "familyResponse null → \"Chưa trả lời\"; NEED_HELP → \"Cần hỗ trợ\" (đậm); cập "
                  "nhật realtime (QT-17)."),
                 ("Nhiệm vụ", "Column", "Nhiệm vụ đang chạy: tên NV hiện trường + \"Đã giao\" / \"Đang xử lý\"; không có → \"—\"."),
                 ("Mở", "Button", "→ C07 (incidentId); dừng âm báo của sự cố đó."),
                 ("Số đếm menu", "Label", "Badge đỏ trên mục \"Cảnh báo đang mở\" = total của #38 status=open."),
                 ("Thông báo nổi", "Toast", "Mọi màn CMS khi nhận incident.new {incidentId, elderId}: góc trên phải \"SỰ CỐ "
                  "MỚI · {NCT} · {nguồn} · HH:mm\" + nút \"Mở\" → C07; không tự đóng; tối đa 3 hộp + \"và n sự cố khác\"."),
                 ("Âm báo", "Sound", "incident_new.mp3 lặp mỗi 10 giây tới khi sự cố IN_PROGRESS hoặc nhân viên mở C07."),
                 ("Thông báo trình duyệt", "Notification", "Tab CMS đang ẩn → Notification API \"Sự cố mới\" (không PII); "
                  "bấm → focus tab, mở C07."),
                 ("Làm mới", "Socket + Timer", "incident.new / incident.updated → gọi lại #38; setInterval 30 giây; socket "
                  "tự nối lại.")],
         db=[("incidents", "R", "Sự cố NEW / IN_PROGRESS có handledBy = mình hoặc null."),
             ("elders, profiles", "R", "Tên NCT; họ tên người xử lý và NV hiện trường."),
             ("rescue_missions", "R", "Nhiệm vụ đang chạy (ASSIGNED / HANDLING) của từng sự cố.")],
         sql=[("Sự cố đang mở của tôi (GET /incidents?status=open)",
               """db.incidents.find({ status: { $in: ["NEW", "IN_PROGRESS"] },
  $or: [{ handledBy: me }, { handledBy: null }] })
  .sort({ createdAt: -1 }).skip((page - 1) * size).limit(size)"""),
              ("Nhiệm vụ đang chạy của các sự cố",
               """db.rescue_missions.find({ incidentId: { $in: incidentIds },
  status: { $in: ["ASSIGNED", "HANDLING"] } },
  { incidentId: 1, responderId: 1, status: 1 })"""),
              ("Phòng nhận incident.new (socket/index.js)",
               """// emitIncidentNew(incident)
io.of("/cms").to(incident.handledBy ? "user:" + incident.handledBy : "monitors")
  .emit("incident.new", { incidentId: incident._id, elderId: incident.elderId })""")]),

    dict(code="C07", name="Xử lý sự cố", ucs=["44", "41"], mock=M_C07,
         desc="Màn xử lý một sự cố (FR-44) cho nhân viên theo dõi, mở từ C06, C04, thông báo nổi hoặc ngay sau khi tạo sự "
              "cố ở C05; mở từ C08 thì chỉ đọc. Bố cục 3 cột: Thông tin NCT · Bằng chứng (ảnh/clip, GPS, nhịp tim, camera "
              "trực tiếp) · Hành động theo trạng thái (QT-07..QT-09). Nhân viên điều người được ngay cả khi người thân "
              "chưa trả lời (QT-17); phản hồi người thân và trạng thái nhiệm vụ cập nhật realtime qua incident.updated.",
         fields=[("Thanh trên", "Label", "GET /incidents/:id (#39): tên NCT, chip trạng thái, nguồn, giờ tạo; nhắc \"Người "
                  "thân chưa trả lời\" khi familyResponse = null; CLOSED FAMILY_HANDLED → banner \"Người thân đã tự xử lý "
                  "lúc {giờ}\"."),
                 ("Cột trái — Thông tin", "Panel", "elder: tên, tuổi, địa chỉ, SĐT (tel:); người thân (tel:); "
                  "medicalRecords thu gọn theo loại, Dị ứng mở sẵn."),
                 ("Cột giữa — Bằng chứng", "Panel", "sources + thời gian; media ảnh/clip (URL ký CFG-15; UPLOADING → "
                  "\"Đang tải…\", FAILED → \"Không tải được\"); SOS → vị trí + \"Mở bản đồ\"; HEART_RATE → biểu đồ "
                  "heartRateSeries."),
                 ("Camera trực tiếp", "Dropdown + Video", "Chọn camera → POST /cameras/:id/live (#26) → HLS, phiên CFG-11; "
                  "LIVE_NOT_AVAILABLE → \"Camera đang mất kết nối\"."),
                 ("Phản hồi người thân · Nhiệm vụ", "Label", "Chưa trả lời / Cần trung tâm hỗ trợ; nhiệm vụ: tên, SĐT NV "
                  "hiện trường, trạng thái (Đã giao / Đang xử lý / Hoàn tất / Đã hủy) + mốc giờ."),
                 ("Xử lý", "Button", "Chỉ khi NEW: POST /incidents/:id/start (#53) → IN_PROGRESS, tắt âm báo. FORBIDDEN → "
                  "toast \"Bạn không có quyền thực hiện thao tác này\" (người khác đã nhận) + tải lại."),
                 ("Điều nhân viên hiện trường", "Button + Modal", "IN_PROGRESS, không có nhiệm vụ chạy: GET "
                  "/responders/available (#54) → chọn 1 → POST /incidents/:id/missions (#55). Rỗng → \"Không có nhân viên "
                  "hiện trường rảnh — hãy gọi xe bên ngoài\" + nút gọi xe. RESPONDER_NOT_AVAILABLE → toast + tải lại."),
                 ("Ghi nhận gọi xe bên ngoài", "Button + Modal", "Đơn vị* (115 / Bệnh viện / Khác + ô chữ), Thông tin xe / "
                  "biển số (≤ 100), Ghi chú (V-TEXT) → POST /incidents/:id/external-call (#57) → CLOSED EXTERNAL."),
                 ("Đóng — không cần xử lý", "Button + Modal", "Ghi chú (tùy chọn) → POST /incidents/:id/close (#58) → "
                  "CLOSED NO_ACTION. INCIDENT_HAS_ACTIVE_MISSION → dialog \"Sự cố còn nhiệm vụ cứu hộ đang chạy. Hãy hủy "
                  "nhiệm vụ trước.\""),
                 ("Hủy nhiệm vụ", "Button + Modal", "Chỉ khi có nhiệm vụ chạy (thay cho 3 nút trên): Lý do* (1–500) → POST "
                  "/missions/:id/cancel (#56) → CANCELLED, NV hiện trường về Rảnh; MISSION_INVALID_TRANSITION → tải lại."),
                 ("Lịch sử thao tác", "List", "timeline: giờ + người + hành động (CREATED, MERGED, STARTED, DISPATCHED, "
                  "MISSION_STATUS, FAMILY_RESPONSE, CLOSED…). CLOSED → không còn nút (chỉ đọc); INCIDENT_CLOSED → tải lại."),
                 ("incident.updated", "Socket", "Cùng incidentId → gọi lại #39 (trạng thái, nhiệm vụ, phản hồi người thân), "
                  "không cần tải lại trang.")],
         db=[("incidents", "RU", "Đọc chi tiết; start, external-call, close cập nhật có điều kiện status, result, "
                                 "closedAt, externalCall, timeline."),
             ("rescue_missions", "CRU", "Tạo nhiệm vụ ASSIGNED; hủy → CANCELLED (cancelledBy MONITOR, cancelReason)."),
             ("users", "RU", "Danh sách RESPONDER AVAILABLE; AVAILABLE → BUSY khi giao, → AVAILABLE khi hủy (QT-07)."),
             ("elders, profiles, medical_records", "R", "Thông tin NCT, người thân, hồ sơ y tế (chỉ MON)."),
             ("media, cameras", "R", "Ảnh / clip sự cố (URL ký); camera cho xem trực tiếp."),
             ("notifications", "C", "MISSION_ASSIGNED / MISSION_CANCELLED (NV hiện trường), INCIDENT_DISPATCHED / "
                                    "INCIDENT_CLOSED (người thân) + push FCM.")],
         sql=[("Bấm Xử lý (POST /incidents/:id/start)",
               """db.incidents.findOneAndUpdate(
  { _id: id, status: "NEW", $or: [{ handledBy: me }, { handledBy: null }] },
  { $set: { status: "IN_PROGRESS", handledBy: me, startedAt: now },
    $push: { timeline: { at: now, actorId: me, action: "STARTED" } } },
  { new: true })   // null → INCIDENT_CLOSED (đã đóng) hoặc FORBIDDEN"""),
              ("Điều nhân viên hiện trường (POST /incidents/:id/missions)",
               """// session.withTransaction — QT-07
db.users.findOneAndUpdate({ _id: responderId, role: "RESPONDER", status: "ACTIVE",
  availability: "AVAILABLE" }, { $set: { availability: "BUSY" } })
  // null → RESPONDER_NOT_AVAILABLE
db.rescue_missions.insertOne({ incidentId: id, elderId, responderId,
  assignedBy: me, status: "ASSIGNED", assignedAt: now })   // trùng index
  // { incidentId } partial → INCIDENT_HAS_ACTIVE_MISSION
db.incidents.updateOne({ _id: id },
  { $push: { timeline: { at: now, actorId: me, action: "DISPATCHED" } } })"""),
              ("Ghi nhận gọi xe bên ngoài (POST /incidents/:id/external-call)",
               """db.rescue_missions.exists({ incidentId: id,
  status: { $in: ["ASSIGNED", "HANDLING"] } })   // có → INCIDENT_HAS_ACTIVE_MISSION
db.incidents.updateOne({ _id: id, status: { $ne: "CLOSED" } },
  { $set: { status: "CLOSED", result: "EXTERNAL", closedAt: now,
            externalCall: { unit: "AMBULANCE_115", vehicleInfo, note } },
    $push: { timeline: { at: now, actorId: me, action: "EXTERNAL_CALL" } } })""")]),

    dict(code="C08", name="Lịch sử sự cố", ucs=["45"], mock=M_C08,
         desc="Tra cứu sự cố đã đóng (FR-45) của NCT đang giao cho nhân viên theo dõi, kể cả sự cố do người khác xử lý "
              "trước khi đổi phân công; mở từ menu \"Lịch sử sự cố\". Lọc theo NCT, nguồn, kết quả và khoảng thời gian; "
              "chạm dòng mở C07 ở chế độ chỉ đọc vì sự cố CLOSED không sửa được (QT-09).",
         fields=[("NCT", "Dropdown", "Danh sách NCT lấy từ GET /monitor/elders (#51); mặc định \"Tất cả\"."),
                 ("Nguồn", "Dropdown", "Tất cả / Camera / Nhịp tim / SOS / Nhân viên (source)."),
                 ("Kết quả", "Dropdown", "Tất cả / Cứu hộ xong (RESCUED) / Gọi xe ngoài (EXTERNAL) / Không cần xử lý "
                  "(NO_ACTION) / Người thân tự xử lý (FAMILY_HANDLED)."),
                 ("Từ ngày – Đến ngày", "Date Picker", "Mặc định 30 ngày gần nhất; từ ≤ đến."),
                 ("Lọc", "Button", "GET /incidents?status=closed&elderId=&source=&result=&from=&to= (#38) [P]."),
                 ("Bảng lịch sử", "Table", "Thời gian (createdAt), NCT, nguồn, kết quả (EXTERNAL kèm đơn vị), thời gian xử "
                  "lý (closedAt − createdAt), người xử lý (handledBy). Empty: \"Không có dữ liệu\"."),
                 ("Chạm dòng", "Navigation", "→ C07 chỉ đọc (không có nút hành động)."),
                 ("Phân trang", "Pager", "page, size 20 (≤ 100), tổng total.")],
         db=[("incidents", "R", "Sự cố CLOSED có handledBy = mình hoặc của NCT đang giao cho mình."),
             ("elders", "R", "Danh sách NCT đang giao (assignedTo = mình) và tên NCT."),
             ("profiles", "R", "Họ tên người xử lý.")],
         sql=[("Lịch sử có lọc (GET /incidents?status=closed)",
               """const myIds = await Elder.distinct("_id", { assignedTo: me })
db.incidents.aggregate([
  { $match: { status: "CLOSED", $or: [{ handledBy: me }, { elderId: { $in: myIds } }],
              source: "CAMERA", result: "RESCUED",
              createdAt: { $gte: from, $lt: to } } },
  { $sort: { createdAt: -1 } }, { $skip: (page - 1) * 20 }, { $limit: 20 },
  { $lookup: { from: "profiles", localField: "handledBy",
               foreignField: "userId", as: "handler" } },
  { $set: { durationMin: { $dateDiff: { startDate: "$createdAt",
                                        endDate: "$closedAt", unit: "minute" } } } }])""")]),

    dict(code="C09", name="Người dùng", ucs=["60"], mock=M_C09,
         desc="Admin quản lý tài khoản người thân (FR-60); là trang mặc định sau C02. Bảng có tìm theo tên / SĐT, lọc trạng "
              "thái; ngăn kéo phải hiện hồ sơ cá nhân và danh sách NCT (chỉ tên, gói — Admin không xem camera, nhịp tim, "
              "hồ sơ y tế theo QT-02). Admin khóa / mở khóa (QT-14: mọi phiên hết hiệu lực ngay) và đặt lại mật khẩu tạm "
              "12 ký tự hiện một lần (QT-13) sau khi gọi xác minh người dùng (FR-04).",
         fields=[("Tìm tên / SĐT", "Text Box", "q của GET /admin/users?role=FAMILY&q=&status= (#59) [P], gửi sau 300 ms."),
                 ("Trạng thái", "Dropdown", "Tất cả / Hoạt động (ACTIVE) / Đã khóa (LOCKED)."),
                 ("Bảng người thân", "Table", "Họ tên, SĐT, ngày đăng ký (createdAt), số NCT, trạng thái (chip). Chạm dòng → "
                  "ngăn kéo. Phân trang 20."),
                 ("Ngăn kéo chi tiết", "Drawer", "GET /admin/users/:id (#65): họ tên, ngày sinh, SĐT, ngày đăng ký, lý do "
                  "khóa (nếu có), danh sách NCT (tên + nhãn gói)."),
                 ("Khóa", "Button + Modal", "Lý do* (1–200) → POST /admin/users/:id/lock (#62) → LOCKED, toast xanh."),
                 ("Mở khóa", "Button", "Hiện khi LOCKED; hộp xác nhận → POST /admin/users/:id/unlock (#63)."),
                 ("Đặt lại mật khẩu", "Button", "Hộp xác nhận \"Đặt lại mật khẩu cho {tên}?\" → POST "
                  "/admin/users/:id/reset-password (#64)."),
                 ("Mật khẩu tạm", "Modal", "Hiện tempPassword 12 ký tự đúng 1 lần + \"Sao chép\"; đóng là không xem lại "
                  "được; người dùng bị buộc đổi khi đăng nhập (PASSWORD_CHANGE_REQUIRED).")],
         db=[("users", "RU", "Danh sách FAMILY; khóa (status, lockReason, tokenVersion++), mở khóa, đặt lại mật khẩu "
                             "(passwordHash, mustChangePassword)."),
             ("profiles", "R", "Họ tên, ngày sinh."),
             ("elders, subscriptions", "R", "NCT ACTIVE theo familyId và gói còn hiệu lực của từng NCT.")],
         sql=[("Danh sách người thân (GET /admin/users?role=FAMILY)",
               """db.users.aggregate([
  { $match: { role: "FAMILY", status: "ACTIVE" } },
  { $lookup: { from: "profiles", localField: "_id",
               foreignField: "userId", as: "p" } },
  { $match: { $or: [{ phone: /^0903/ }, { "p.fullName": /hà/i }] } },
  { $lookup: { from: "elders", localField: "_id", foreignField: "familyId",
               pipeline: [{ $match: { status: "ACTIVE" } }], as: "e" } },
  { $set: { elderCount: { $size: "$e" } } },
  { $sort: { createdAt: -1 } }, { $skip: 0 }, { $limit: 20 }])"""),
              ("Khóa tài khoản (POST /admin/users/:id/lock)",
               """db.users.updateOne({ _id: id, role: "FAMILY" },
  { $set: { status: "LOCKED", lockReason: reason }, $inc: { tokenVersion: 1 } })"""),
              ("Đặt lại mật khẩu (POST /admin/users/:id/reset-password)",
               """const tempPassword = randomPassword(12)
db.users.updateOne({ _id: id }, {
  $set: { passwordHash: await argon2.hash(tempPassword), mustChangePassword: true },
  $inc: { tokenVersion: 1 } })""")]),

    dict(code="C10", name="Nhân viên", ucs=["61"], mock=M_C10,
         desc="Admin quản lý tài khoản nhân viên theo dõi, nhân viên hiện trường và Admin (FR-61), mở từ menu \"Nhân viên\". "
              "Tạo tài khoản với mật khẩu tạm (QT-13), sửa họ tên, khóa / mở khóa, đặt lại mật khẩu như C09; không tự khóa "
              "chính mình và phải còn ít nhất 1 Admin ACTIVE. Khóa nhân viên theo dõi đang phụ trách NCT → các NCT đó "
              "chuyển sang tab \"Chưa phân công\" ở C13 (QT-14).",
         fields=[("Vai trò · Trạng thái · Tìm", "Dropdown, Text Box", "GET /admin/users?role=MONITOR,RESPONDER,ADMIN"
                  "&status=&q= (#59) [P]."),
                 ("Bảng nhân viên", "Table", "Họ tên, SĐT, vai trò, trạng thái, số NCT được giao (assignedCount — theo "
                  "dõi), Rảnh / Bận (availability — hiện trường)."),
                 ("Thêm nhân viên", "Button + Modal", "Vai trò* (Theo dõi / Hiện trường / Admin), Họ tên* (V-NAME), SĐT* "
                  "(V-PHONE) → POST /admin/users (#60) → hộp mật khẩu tạm. AUTH_PHONE_EXISTS → \"Số điện thoại đã được "
                  "đăng ký\" dưới ô SĐT."),
                 ("Sửa", "Link Button + Modal", "Chỉ sửa họ tên → PUT /admin/users/:id (#61); vai trò, SĐT chỉ xem (QT-01)."),
                 ("Khóa", "Link Button + Modal", "Lý do* (1–200) → POST /admin/users/:id/lock (#62). Nhân viên theo dõi có "
                  "assignedCount n > 0 → câu \"Nhân viên đang phụ trách {n} người cao tuổi. Sau khi khóa, hãy phân công "
                  "lại ở mục Phân công.\". FORBIDDEN (Admin ACTIVE cuối cùng) → dialog."),
                 ("Mở khóa", "Link Button", "Dòng LOCKED → POST /admin/users/:id/unlock (#63)."),
                 ("Đặt lại MK", "Link Button", "Như C09 → #64 → hộp mật khẩu tạm 1 lần + \"Sao chép\"."),
                 ("Dòng của chính mình", "Row", "Đánh dấu \"(bạn)\", ẩn \"Khóa\" (không tự khóa).")],
         db=[("users", "CRU", "Tạo tài khoản (mustChangePassword = true, RESPONDER mặc định BUSY); khóa / mở / đặt lại."),
             ("profiles", "CRU", "Tạo hồ sơ khi tạo tài khoản; sửa fullName."),
             ("elders", "R", "Đếm NCT ACTIVE theo assignedTo (assignedCount).")],
         sql=[("Danh sách + số NCT được giao",
               """db.users.find({ role: { $in: ["MONITOR", "RESPONDER", "ADMIN"] } })
  .sort({ role: 1, createdAt: -1 }).skip(0).limit(20)
db.elders.aggregate([
  { $match: { status: "ACTIVE", assignedTo: { $in: monitorIds } } },
  { $group: { _id: "$assignedTo", assignedCount: { $sum: 1 } } }])"""),
              ("Tạo nhân viên (POST /admin/users)",
               """// session.withTransaction; tempPassword 12 ký tự trả 1 lần
const [u] = await User.create([{ phone, role, status: "ACTIVE",
  passwordHash: await argon2.hash(tempPassword), mustChangePassword: true,
  tokenVersion: 0, failedLogins: 0, fcmTokens: [],
  availability: role === "RESPONDER" ? "BUSY" : undefined }], { session })
await Profile.create([{ userId: u._id, fullName }], { session })"""),
              ("Kiểm tra trước khi khóa (POST /admin/users/:id/lock)",
               """if (id === me) throw new AppError("FORBIDDEN")
db.users.countDocuments({ role: "ADMIN", status: "ACTIVE",
  _id: { $ne: id } })                                // 0 → FORBIDDEN
db.elders.countDocuments({ assignedTo: id, status: "ACTIVE" })   // n cho hộp xác nhận""")]),

    dict(code="C11", name="Gói dịch vụ", ucs=["62"], mock=M_C11,
         desc="Admin quản lý danh mục gói Basic / Advanced (FR-62), mở từ menu \"Gói dịch vụ\". Thêm / sửa gói (tên, loại, "
              "thời hạn, giá, mô tả, đang bán); loại khóa khi sửa, sửa giá không ảnh hưởng đơn đã tạo vì subscriptions "
              "chép tier / durationDays / amount lúc mua. Không xóa gói — chỉ ngừng bán (gói ngừng bán không hiện ở F15, "
              "đơn mới bị PACKAGE_INACTIVE).",
         fields=[("Bảng gói", "Table", "GET /admin/packages (#66) — cả gói ngừng bán; tên, loại (chip), thời hạn (ngày), "
                                      "giá (1.290.000 ₫), số đăng ký đang hiệu lực, đang bán."),
                 ("Thêm gói", "Button", "Mở form trống → POST /admin/packages (#67)."),
                 ("Sửa", "Link Button", "Mở form điền sẵn → PUT /admin/packages/:id (#68)."),
                 ("Tên gói*", "Text Box", "2–50 ký tự."),
                 ("Loại*", "Dropdown", "BASIC / ADVANCED; disabled khi sửa."),
                 ("Thời hạn (ngày)*", "Number Box", "Số nguyên 1–365."),
                 ("Giá (đ)*", "Number Box", "V-MONEY 1.000–100.000.000 → \"Số tiền từ 1.000 đến 100.000.000 đ\"."),
                 ("Mô tả", "Text Area", "V-TEXT ≤ 1000 ký tự; hiển thị ở F15."),
                 ("Đang bán", "Toggle", "active; tắt = ngừng bán."),
                 ("Lưu / Hủy", "Button", "Lưu → toast xanh, bảng làm mới; VALIDATION_ERROR → lỗi dưới ô.")],
         db=[("service_packages", "CRU", "Danh sách, tạo, sửa gói (tier không đổi khi sửa)."),
             ("subscriptions", "R", "Đếm đăng ký đang hiệu lực theo packageId.")],
         sql=[("Danh sách gói + số đăng ký hiệu lực (GET /admin/packages)",
               """db.service_packages.find().sort({ tier: 1, price: 1 })
db.subscriptions.aggregate([
  { $match: { status: "ACTIVE", startDate: { $lte: now }, endDate: { $gt: now } } },
  { $group: { _id: "$packageId", activeCount: { $sum: 1 } } }])"""),
              ("Thêm / sửa gói (POST, PUT /admin/packages)",
               """db.service_packages.insertOne({ name: "Advanced 1 tháng", tier: "ADVANCED",
  durationDays: 30, price: 290000, description, active: true })
db.service_packages.updateOne({ _id: id },   // không có tier
  { $set: { name, durationDays, price, description, active } })""")]),

    dict(code="C12", name="Thiết bị", ucs=["63", "33"], mock=M_C12,
         desc="Admin quản lý kho vòng tay và xem danh sách camera (FR-63, FR-33), mở từ menu \"Thiết bị\". Tab Vòng tay: "
              "nhập vòng mới, lọc IN_STOCK / ASSIGNED / BROKEN, đánh dấu hỏng, thu hồi (gỡ khỏi NCT về IN_STOCK). Tab "
              "Camera chỉ xem thông tin và trạng thái, không có luồng hình (QT-02). Trạng thái kết nối tính khi đọc: "
              "lastSeenAt cũ hơn CFG-05 → mất kết nối; pin < CFG-06 tô đậm.",
         fields=[("Vòng tay · Camera", "Tab", "Đổi danh sách; giữ bộ lọc của từng tab."),
                 ("Tab Vòng tay",),
                 ("Trạng thái · Tìm", "Dropdown, Text Box", "GET /admin/wearables?status=&q= (#69) [P]; q theo mã vòng / "
                  "tên NCT."),
                 ("Bảng vòng tay", "Table", "Mã vòng, model, trạng thái, NCT (elder.fullName), pin %, lần cuối có dữ liệu "
                  "(lastSeenAt; quá CFG-05 → \"Mất kết nối\")."),
                 ("Nhập vòng tay", "Button + Modal", "Mã vòng* (EC-xxxx, duy nhất), Model* → POST /admin/wearables (#70) → "
                  "IN_STOCK. Trùng mã → VALIDATION_ERROR dưới ô Mã vòng."),
                 ("Đánh dấu hỏng", "Link Button", "Xác nhận → PUT /admin/wearables/:id (#71) {action: \"MARK_BROKEN\"}; vòng "
                  "hỏng không ghép được (WEARABLE_NOT_AVAILABLE)."),
                 ("Thu hồi", "Link Button", "Dòng ASSIGNED: xác nhận \"Gỡ vòng khỏi {NCT}?\" → #71 {action: \"RECALL\"} → "
                  "IN_STOCK; máy NCT biết qua GET /device/me (mỗi 60 giây)."),
                 ("Nhập lại kho", "Link Button", "Dòng BROKEN: #71 {action: \"RESTOCK\"} → IN_STOCK."),
                 ("Tab Camera",),
                 ("Bảng camera", "Table", "GET /admin/cameras?q=&state= (#72) [P]: NCT, tên, phòng, trạng thái (ONLINE / "
                  "OFFLINE / DISABLED), lần hoạt động cuối — chỉ xem, không có nút xem hình.")],
         db=[("wearables", "CRU", "Danh sách, nhập kho, MARK_BROKEN / RECALL / RESTOCK."),
             ("elders", "R", "Tên NCT đang dùng vòng / đặt camera."),
             ("cameras", "R", "Danh sách camera (không trả rtspUrl).")],
         sql=[("Danh sách vòng tay (GET /admin/wearables)",
               """db.wearables.aggregate([
  { $match: { status: "ASSIGNED" } },
  { $lookup: { from: "elders", localField: "elderId", foreignField: "_id",
               pipeline: [{ $project: { fullName: 1 } }], as: "elder" } },
  { $sort: { code: 1 } }, { $skip: 0 }, { $limit: 20 }])"""),
              ("Nhập kho và thu hồi (POST /admin/wearables, PUT /admin/wearables/:id)",
               """db.wearables.insertOne({ code: "EC-0031", model: "nRF52840-MAX30102 v1",
  status: "IN_STOCK", offlineNotified: false })   // trùng code → VALIDATION_ERROR
db.wearables.updateOne({ _id: id, status: "ASSIGNED" },          // RECALL
  { $set: { status: "IN_STOCK" }, $unset: { elderId: 1, worn: 1 } })"""),
              ("Danh sách camera (GET /admin/cameras)",
               """db.cameras.find({}, { rtspUrl: 0 }).sort({ elderId: 1, name: 1 })""")]),

    dict(code="C13", name="Phân công NCT", ucs=["64"], mock=M_C13,
         desc="Admin phân công NCT cho nhân viên theo dõi (FR-64), mở từ menu \"Phân công\" (số đếm đỏ = số NCT cần phân "
              "công). Tab \"Chưa phân công\" gồm NCT có gói còn hiệu lực mà assignedTo rỗng hoặc người được giao đã bị khóa "
              "(QT-14); tab \"Đã phân công\" lọc theo nhân viên. Đổi người → sự cố đang mở của NCT chuyển sang người mới "
              "(QT-06) và CMS của người mới nhận incident.new.",
         fields=[("Chưa phân công · Đã phân công", "Tab", "GET /admin/elders?assigned=false (#73) [P] / "
                                                        "?assigned=true&monitorId=."),
                 ("Nhân viên", "Dropdown", "Chỉ ở tab Đã phân công: lọc theo nhân viên theo dõi."),
                 ("Bảng NCT", "Table", "Ô chọn, NCT, tuổi, gói (nhãn FSD §2.3), ngày kích hoạt (startDate gói hiện tại), "
                  "lý do (\"Mới kích hoạt\" / \"Nhân viên đã bị khóa\" khi needsReassign); tab 2 thay lý do bằng người "
                  "phụ trách."),
                 ("Chọn nhiều", "Check Box", "Chọn 1–100 dòng; ô đầu bảng chọn cả trang."),
                 ("Giao cho…", "Button + Modal", "Bật khi có dòng được chọn; danh sách nhân viên theo dõi ACTIVE kèm số NCT "
                  "đang giao (GET /admin/users?role=MONITOR&status=ACTIVE — #59)."),
                 ("Xác nhận chuyển sự cố", "Modal", "NCT được chọn có sự cố đang mở → \"Sự cố đang mở của NCT này sẽ "
                  "chuyển sang {tên}\" + Hủy / Đồng ý."),
                 ("Lưu", "Button", "PUT /admin/elders/assign (#74) {elderIds, monitorId} → toast \"Đã giao {updated} "
                  "NCT\"; VALIDATION_ERROR (người nhận không còn ACTIVE) → tải lại danh sách nhân viên."),
                 ("Số đếm menu", "Socket", "Badge đỏ = total của #73 assigned=false; làm mới khi nhận elder.updated (gói "
                  "vừa kích hoạt qua IPN).")],
         db=[("elders", "RU", "NCT cần phân công; cập nhật assignedTo."),
             ("subscriptions", "R", "Gói còn hiệu lực (QT-03) và ngày kích hoạt."),
             ("users, profiles", "R", "Nhân viên theo dõi ACTIVE / LOCKED, họ tên, số NCT đang giao."),
             ("incidents", "RU", "Sự cố NEW / IN_PROGRESS của NCT được giao lại → handledBy mới, timeline REASSIGNED.")],
         sql=[("Tab Chưa phân công (GET /admin/elders?assigned=false)",
               """const locked = await User.distinct("_id", { role: "MONITOR", status: "LOCKED" })
const planIds = await Subscription.distinct("elderId", { status: "ACTIVE",
  startDate: { $lte: now }, endDate: { $gt: now } })
db.elders.find({ status: "ACTIVE", _id: { $in: planIds },
  $or: [{ assignedTo: null }, { assignedTo: { $in: locked } }] })"""),
              ("Giao NCT và chuyển sự cố mở (PUT /admin/elders/assign)",
               """db.users.findOne({ _id: monitorId, role: "MONITOR", status: "ACTIVE" })
db.elders.updateMany({ _id: { $in: elderIds } }, { $set: { assignedTo: monitorId } })
db.incidents.updateMany({ elderId: { $in: elderIds },
  status: { $in: ["NEW", "IN_PROGRESS"] } },
  { $set: { handledBy: monitorId },
    $push: { timeline: { at: now, actorId: adminId, action: "REASSIGNED" } } })""")]),

    dict(code="C14", name="Báo cáo thống kê", ucs=["65"], mock=M_C14,
         desc="Báo cáo thống kê cho Admin (FR-65), mở từ menu \"Thống kê\"; mặc định 30 ngày gần nhất. Gồm số người thân, "
              "NCT, gói đang hiệu lực theo loại, doanh thu, sự cố theo nguồn và kết quả, thời gian xử lý (trung bình / P90), "
              "tỷ lệ đóng \"không cần xử lý\" và \"người thân tự xử lý\"; xuất CSV. Chỉ số liệu tổng hợp, không có dữ liệu "
              "sức khỏe (QT-02).",
         fields=[("Từ ngày – Đến ngày", "Date Picker", "Mặc định hôm nay − 30 ngày → hôm nay; từ ≤ đến."),
                 ("Xem", "Button", "GET /admin/stats?from=&to= (#75); skeleton thẻ và biểu đồ khi tải."),
                 ("Hàng thẻ số", "Statistic", "families, elders, activePlans BASIC / ADVANCED, revenue.total (1.290.000 ₫)."),
                 ("Doanh thu theo ngày", "Chart", "Cột theo ngày (revenue.byDay), tách Basic / Advanced (byTier)."),
                 ("Sự cố theo nguồn", "Chart", "Cột chồng: Camera / Nhịp tim / SOS / Nhân viên × kết quả "
                  "(incidents.bySource, byResult); màu cố định theo nguồn (design.md)."),
                 ("Thời gian xử lý", "Table", "Trung bình / P90: tạo → xử lý (timeToStart), tạo → đóng (timeToClose), "
                  "giao → hoàn tất (missions.avgCompleteSec)."),
                 ("Tỷ lệ", "Label", "Đóng \"không cần xử lý\" (noActionRate) · người thân tự xử lý (FAMILY_HANDLED / tổng "
                  "đã đóng) · số nhiệm vụ (hoàn tất / hủy)."),
                 ("Loại CSV + Xuất CSV", "Dropdown + Button", "Thanh toán / Sự cố / Nhiệm vụ → GET "
                  "/admin/stats/export?from=&to=&type= (#76) → tải tệp .csv UTF-8 có BOM."),
                 ("Không có dữ liệu", "Message", "Kỳ không có bản ghi → thẻ = 0, biểu đồ hiện \"Không có dữ liệu\".")],
         db=[("users", "R", "Đếm tài khoản FAMILY."),
             ("elders", "R", "Đếm NCT ACTIVE."),
             ("subscriptions", "R", "Gói đang hiệu lực theo tier; tier của đơn đã trả."),
             ("payments", "R", "Doanh thu PAID theo ngày / cổng."),
             ("incidents", "R", "Theo nguồn, kết quả; createdAt, startedAt, closedAt cho thời gian xử lý."),
             ("rescue_missions", "R", "Số nhiệm vụ, hoàn tất / hủy, assignedAt → completedAt.")],
         sql=[("Doanh thu theo ngày × loại gói",
               """db.payments.aggregate([
  { $match: { status: "PAID", paidAt: { $gte: from, $lt: to } } },
  { $lookup: { from: "subscriptions", localField: "subscriptionId",
               foreignField: "_id", as: "s" } }, { $unwind: "$s" },
  { $group: { _id: { tier: "$s.tier",
                      day: { $dateToString: { format: "%Y-%m-%d",
                             date: "$paidAt", timezone: "+07:00" } } },
              amount: { $sum: "$amount" } } },
  { $sort: { "_id.day": 1 } }])"""),
              ("Sự cố theo nguồn × kết quả",
               """db.incidents.aggregate([
  { $match: { createdAt: { $gte: from, $lt: to } } },
  { $group: { _id: { source: "$source", result: "$result" }, n: { $sum: 1 } } }])"""),
              ("Thời gian tạo → xử lý (trung bình, P90)",
               """db.incidents.aggregate([
  { $match: { startedAt: { $ne: null }, createdAt: { $gte: from, $lt: to } } },
  { $set: { sec: { $dateDiff: { startDate: "$createdAt", endDate: "$startedAt",
                                unit: "second" } } } },
  { $group: { _id: null, avgSec: { $avg: "$sec" },
              p90: { $percentile: { input: "$sec", p: [0.9],
                                    method: "approximate" } } } }])""")]),
]

FSD_NAMES = {"C01": "Đăng nhập CMS", "C02": "Xác thực TOTP", "C03": "Tài khoản", "C04": "Bảng theo dõi NCT",
             "C05": "Chi tiết NCT", "C06": "Cảnh báo đang mở", "C07": "Xử lý sự cố", "C08": "Lịch sử sự cố",
             "C09": "Người dùng", "C10": "Nhân viên", "C11": "Gói dịch vụ", "C12": "Thiết bị", "C13": "Phân công NCT",
             "C14": "Báo cáo thống kê"}
COLLS = {"users", "profiles", "elders", "medical_records", "cameras", "wearables", "heart_rate_readings",
         "service_packages", "subscriptions", "payments", "incidents", "media", "rescue_missions", "notifications"}


def check():
    assert [s["code"] for s in SCREENS] == [f"C{i:02d}" for i in range(1, 15)]
    for s in SCREENS:
        c = s["code"]
        assert s["name"] == FSD_NAMES[c], c
        assert all(len(u) == 2 and u.isdigit() for u in s["ucs"]), c
        assert 5 <= len(s["fields"]) <= 14 and all(len(f) in (1, 3) for f in s["fields"]), c
        assert 1 <= len(s["sql"]) <= 3, c
        for name, crud, _ in s["db"]:
            assert set(crud) <= set("CRUD") and crud, c
            assert {x.strip() for x in name.split(",")} <= COLLS, (c, name)
        for t, code in s["sql"]:
            for ln in code.splitlines():
                assert len(ln) <= 86, (c, t, len(ln), ln)


if __name__ == "__main__":
    check()
    os.makedirs(OUT, exist_ok=True)
    only = sys.argv[1:]
    for s in SCREENS:
        if only and s["code"] not in only: continue
        p = s["mock"](f"{OUT}/{s['code']}.png")
        assert os.path.getsize(p) > 5000, p
        print("ok", p)
