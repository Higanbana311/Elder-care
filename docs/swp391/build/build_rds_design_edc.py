"""RDS – III. Design Specifications cho Chế độ NCT (E01–E07) và Web CMS (C01–C16) — phạm vi CR-02 v1.0.
Tạo mockup docs/swp391/mockups/{E,C}xx.png và 2 fragment:
  parts/rds_3_elder.docx  (H1 III. Design Specifications + H2 1. Chế độ người cao tuổi (App ElderCare))
  parts/rds_3_cms.docx    (H2 3. Web CMS)
Chạy: python -I -X utf8 build_rds_design_edc.py   [--no-mock để bỏ qua chụp mockup]
Nguồn: docs/ba/FSD.md §4, §6, §7 · docs/design/design.md §4 · docs/sa/LLD.md §1, §3, §4 · shared/usecases.json, screens.json."""
import json, os, random, sys, tempfile
sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/kit")
import docxkit as K
from mockkit import page, shot
from PIL import Image

ROOT = r"D:/duAnCaNhan/ElderCare"
SW = ROOT + "/docs/swp391"
MOCK = SW + "/mockups"
PARTS = SW + "/parts"
TPL = "Template2_RDS_Document.docx"

# ---------------- tên UC & tên màn: đọc từ dữ liệu dùng chung ----------------
UC = {int(u["id"][3:]): u["name"] for u in json.load(open(SW + "/shared/usecases.json", encoding="utf-8"))}
SCR = {s["code"]: s["name"] for s in json.load(open(SW + "/shared/screens.json", encoding="utf-8"))}


def uc(n): return f"UC-{n:02d}_{UC[n]}"


# ---------------- CSS bổ sung cho mockup ----------------
EXTRA = r"""<style>
.frame{position:relative}
.who{position:absolute;right:30px;top:28px;font:15px Arial;color:#333;display:flex;gap:14px;align-items:center}
.tb{display:flex;gap:12px;align-items:center;margin:6px 0 4px}
.tb .sel{width:210px;flex:none}.tb input{width:260px;flex:none}.tb .add{margin-left:auto}
table.s{font-size:15px}table.s th{padding:8px 6px}table.s td{padding:7px 6px}
td a{font-size:15px;margin-right:10px}
tr.hl td{background:#e6e6e6;font-weight:bold}tr.hl td:first-child{border-left:6px solid #000}
tr.warn td{background:#f2f2f2}
.upd{margin-left:auto;font:15px Arial;color:#444}
.grid2{display:grid;grid-template-columns:1fr 1fr;column-gap:40px}
.stats{display:grid;grid-template-columns:repeat(6,1fr);gap:12px;margin:10px 0}
.stats.s4{grid-template-columns:repeat(4,1fr)}.stats.s5{grid-template-columns:repeat(5,1fr)}
.stat{border:1.4px solid #888;border-radius:6px;padding:8px;text-align:center;font:15px Arial}
.stat b{display:block;font:bold 26px Arial;margin-top:4px}
.note{font:italic 14px Arial;color:#444;margin:6px 0}
.box{border:1.4px solid #888;border-radius:6px;padding:10px 14px;margin:8px 0;font:16px Arial}
.lbl{font:15px Arial;color:#555}
.chip{display:inline-block;border:1.4px solid #555;border-radius:12px;padding:1px 9px;font:13px Arial;margin-right:4px}
.chip.dk{background:#333;color:#fff;border-color:#333;font-weight:bold}
.kv{display:flex;gap:8px;font:15px Arial;margin:6px 0}.kv span:first-child{width:130px;flex:none;color:#555}
.cols3{display:grid;grid-template-columns:1fr 1.35fr 1.05fr;gap:16px}
.panel{border:1.4px solid #888;border-radius:6px;padding:10px 12px;font:15px Arial}
.panel h3{font:bold 17px Arial;margin:0 0 8px}
.tl{margin:0;padding:0;list-style:none}.tl li{font:14px Arial;margin:5px 0}
.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:10px 0}
.ncard{border:1.6px solid #666;border-radius:8px;padding:10px 12px;font:15px Arial;min-height:150px}
.ncard.case{border-left:9px solid #000}.ncard.alrt{border-left:9px solid #888}
.ncard b.v{font:bold 24px Arial}
.modal{border:2px solid #444;border-radius:8px;padding:12px 18px;box-shadow:4px 4px 0 #bbb;font:16px Arial}
.modal h3{font:bold 19px Arial;margin:0 0 6px}
.cal{font:13px Arial}.cal th{text-align:center;padding:6px 2px;font-size:13px}.cal td{height:46px;vertical-align:top;padding:3px}
.cal td span{display:block;border:1.2px solid #666;border-radius:4px;padding:2px 3px;margin-bottom:2px}
.split{display:grid;grid-template-columns:330px 1fr;gap:18px}
/* Chế độ NCT */
.et{font:500 24px/1.35 Arial;margin:10px 0}
.ett{font:bold 28px/1.3 Arial;margin:4px 0 12px}
.edisp{font:bold 48px Arial}
.sos{width:250px;height:250px;border-radius:50%;border:5px solid #000;background:#d4d4d4;margin:12px auto;
  display:flex;flex-direction:column;align-items:center;justify-content:center;font:bold 64px Arial}
.sos small{font:bold 22px Arial;margin-top:6px}
.ebanner{border:2px dashed #444;border-radius:8px;padding:8px 12px;font:22px Arial;margin:8px 0}
.estrip{background:#555;color:#fff;border-radius:8px;padding:10px 12px;font:bold 22px/1.3 Arial;margin:8px 0}
button.big,.mobile button.big{font:bold 26px Arial;border-radius:14px;padding:6px 10px}
button.out{background:#fff}
button.safe{border:4px solid #000}
.erow{display:flex;justify-content:space-between;align-items:center}
.ecard{border:2px solid #555;border-radius:12px;padding:12px;margin:10px 0;font:22px/1.3 Arial}
.perm{border-bottom:1.4px solid #aaa;padding:7px 0}
.perm .erow{font:21px Arial}
.elink{font:22px Arial;color:#2a1fff;text-decoration:underline;margin:12px 0 4px;display:flex;justify-content:space-between}
.alarm{background:#3a3a3a;color:#fff;border-color:#000}
.alarm.mid{background:#6a6a6a}
.alarm button{background:#fff;color:#000;border-color:#fff}
.alarm button.ghost{background:transparent;color:#fff;border:3px solid #fff}
.steps div{font:22px/1.5 Arial}
.qr{margin:8px auto;border:12px solid #fff;outline:1.4px solid #888;display:grid;width:max-content}
.qr i{display:block;width:8px;height:8px}.qr i.k{background:#000}
</style>"""


def H(html): return html.replace("</head>", EXTRA + "</head>")


def sel(text, w=None):
    st = f' style="width:{w}px"' if w else ""
    return f'<div class=sel{st}><select><option>{text}</option></select></div>'


def tbl(headers, rows, hl=(), warn=(), cls="s"):
    h = "".join(f"<th>{x}</th>" for x in headers)
    b = "".join(f'<tr{" class=hl" if i in hl else (" class=warn" if i in warn else "")}>'
                + ("".join(f"<td>{c}</td>" for c in r) if len(r) > 1 else f"<td colspan={len(headers)}>{r[0]}</td>")
                + "</tr>" for i, r in enumerate(rows))
    return f'<table class="{cls}"><tr>{h}</tr>{b}</table>'


def chart(t, h=150):
    return (f'<div class=img style="min-height:0;height:{h}px;display:flex;align-items:center;justify-content:center">'
            f'<span style="background:#fff;padding:3px 8px;font:14px Arial">{t}</span></div>')


def qr(n=25, px=8):
    """Mã QR minh họa (ngẫu nhiên cố định + 3 ô định vị)."""
    rnd = random.Random(7); cells = []
    for y in range(n):
        for x in range(n):
            f = None
            for ox, oy in ((0, 0), (n - 7, 0), (0, n - 7)):
                if ox <= x < ox + 7 and oy <= y < oy + 7:
                    dx, dy = x - ox, y - oy
                    f = dx in (0, 6) or dy in (0, 6) or (2 <= dx <= 4 and 2 <= dy <= 4)
            if f is None: f = rnd.random() < 0.45
            cells.append('<i class=k></i>' if f else '<i></i>')
    return f'<div class=qr style="grid-template-columns:repeat({n},{px}px)">{"".join(cells)}</div>'


PAGER = '<div class=pager><span>‹</span><span class=on>1</span><span>2</span><span>3</span><span>…</span><span>›</span></div>'


def who(user, duty=False):
    d = '<span>Đang trực <span class="toggle on"></span></span><span>● Realtime</span>' if duty else '<span>● Realtime</span>'
    return f'<div class=who>{d}<span>{user} ▾</span><u>Đăng xuất</u></div>'


# ---------------- chụp mockup, tự cắt chiều cao vừa nội dung ----------------
def _bottom(png, w, skip):
    im = Image.open(png).convert("L"); W, Hh = im.size; px = im.load()
    for y in range(Hh - skip - 1, 0, -1):
        if any(px[x, y] < 225 for x in range(16, w - 16, 2)): return y
    return 0


def render(html, out, w=380, h=None, minh=0, mobile=True):
    html = H(html)
    if h is None:
        with tempfile.TemporaryDirectory() as td:
            t = os.path.join(td, "p.png"); shot(html, t, w=w, h=2600, scale=1)
            b = _bottom(t, w, 16)
        h = max(minh, b + (52 if mobile else 36))
    shot(html, out, w=w, h=h)
    return out


def combine(paths, out, horizontal=False, gap=24):
    ims = [Image.open(p).convert("RGB") for p in paths]
    if horizontal:
        W = sum(i.width for i in ims) + gap * (len(ims) - 1); Hh = max(i.height for i in ims)
    else:
        W = max(i.width for i in ims); Hh = sum(i.height for i in ims) + gap * (len(ims) - 1)
    c = Image.new("RGB", (W, Hh), "white"); x = y = 0
    for i in ims:
        c.paste(i, (x, y))
        if horizontal: x += i.width + gap
        else: y += i.height + gap
    c.save(out)
    for p in paths: os.remove(p)


def elder(body, alarm=""):
    html = page(None, body, mobile=True)
    return html.replace('class="frame mobile"', f'class="frame mobile alarm {alarm}"') if alarm else html


def cms(title, body, user=None, duty=False):
    return page(title, (who(user, duty) if user else "") + body)


def cms_shot(title, body, out, user=None, duty=False, w=1280):
    return render(cms(title, body, user, duty), out, w=w, mobile=False)


def two(o, a_fn, b_fn):
    a, b = o + ".a.png", o + ".b.png"
    a_fn(a); b_fn(b); combine([a, b], o)
    return o


# =====================================================================================
# CHẾ ĐỘ NCT — mockup
# =====================================================================================
def M_E01(o): return render(elder(f"""
 <div class=ett>MÁY NÀY CHƯA ĐƯỢC GẮN</div>
 <div class=et>Nhờ người thân quét mã dưới đây.</div>
 {qr()}
 <div class=ett style="text-align:center;font-family:Consolas,monospace;margin:6px 0">K7Q2-9XMB</div>
 <div class=et style="text-align:center;font-size:21px">Mã đổi sau 09:12</div>
 <div class=et style="font-size:19px;line-height:1.4">1. Trên điện thoại của bạn, mở ElderCare và đăng nhập người thân.<br>
 2. Thêm người cao tuổi.<br>3. Quét mã này.</div>
 <div class=elink><span>Đăng nhập người thân</span><span>▸</span></div>"""), o)


def M_E02(o): return render(elder("""
 <div class=ett>Xin chào Nguyễn Văn Cụ.</div>
 <div class=et>Gia đình đã cài ElderCare để giúp bạn khi bị ngã hoặc cần trợ giúp: điện thoại và camera phát hiện
 khi bạn ngã, nút SOS gọi người thân. Bạn có đồng ý không?</div>
 <button class="big out" style="height:64px;font-size:22px">NGHE LẠI</button>
 <button class="big safe" style="height:150px">TÔI ĐỒNG Ý</button>
 <div style="height:16px"></div>
 <button class="big out">Không đồng ý</button>"""), o, minh=640)


def M_E03(o):
    items = [("Hiện toàn màn hình khi khóa máy", 1), ("Gọi điện", 1), ("Vị trí", 0), ("Chạy nền, bỏ tối ưu pin", 0),
             ("Cảm biến chuyển động", 1), ("Thông báo", 1), ("Bluetooth (Premium)", 1)]
    rows = "".join(f'<div class=perm><div class=erow><span>{n}</span><b style="font-size:26px">{"✔" if ok else "✘"}</b></div>'
                   + ("" if ok else '<button style="margin-top:6px;font:bold 18px Arial">CẤP QUYỀN</button>') + "</div>"
                   for n, ok in items)
    return render(elder(f"""<div class=ett>Kiểm tra quyền</div>{rows}
 <button class="big out">THỬ BÁO ĐỘNG</button><button class="big safe">XONG</button>"""), o)


def M_E04(o): return render(elder("""
 <div class=erow><span class=edisp>09:41</span><span style="font:bold 34px Arial;border:2px solid #555;border-radius:8px;padding:0 8px">⚙</span></div>
 <div class=et style="font-weight:bold;margin:4px 0">Thứ Năm, 03/12/2026</div>
 <div class=et style="font-size:22px;margin:2px 0">Nguyễn Văn Cụ · Đang có người xem camera</div>
 <div class=ebanner>[!] Điện thoại chưa đủ quyền</div>
 <div class=estrip>Người hỗ trợ đang đến nhà ông. Ông cứ ngồi yên.</div>
 <div class=sos>SOS<small>GIỮ 3 GIÂY</small></div>
 <div class=et>Vòng tay: đang đeo · Pin 80%</div>
 <div class=elink><span>Đăng nhập người thân</span><span>▸</span></div>
 <div style="text-align:center;font:16px Arial;background:#eee;margin:6px -18px 0;padding:6px">Đang chờ mạng</div>"""), o)


def M_E05(o):
    a, b, c = o + ".a.png", o + ".b.png", o + ".c.png"
    shot(H(elder("""
 <div class=ett style="margin-top:10px">CÓ PHẢI ÔNG VỪA BỊ NGÃ?</div>
 <div style="text-align:center;margin:26px 0 6px"><div style="font:bold 110px Arial">25</div><div class=et>(giây)</div></div>
 <div class=et>Nếu ông ổn, hãy bấm nút Tôi ổn.</div>
 <button class="big" style="height:170px;font-size:40px;margin-top:36px">TÔI ỔN</button>""", alarm=" ")), a, w=380, h=700)
    shot(H(elder("""
 <div class=ett style="margin-top:10px">ĐÃ GỬI SOS</div>
 <div class=et>Đang gọi:<br><b>Nguyễn Văn An</b></div>
 <div class=et style="font-size:19px">(Premium: "Tổng đài ElderCare")</div>
 <div style="height:40px"></div>
 <button class="big">GỌI NGƯỜI TIẾP THEO</button>
 <div style="height:30px"></div>
 <button class="big ghost">HỦY SOS (BẤM NHẦM)</button>
 <div class=et style="font-size:19px;margin-top:20px">Chỉ hủy được trong 30 giây</div>""", alarm=" ")), b, w=380, h=700)
    shot(H(elder("""
 <div class=ett style="margin-top:10px">TRUNG TÂM ĐÃ NHẬN</div>
 <div class=et>Nhân viên trung tâm đang hỗ trợ ông.</div>
 <div class=steps style="margin:26px 0">
  <div>✔ Đã báo trung tâm</div><div>✔ Đã có người nhận</div>
  <div><b>● Người hỗ trợ đang đến</b></div><div>○ Người hỗ trợ đã tới</div></div>
 <div class=et>Ông giữ điện thoại bên người.</div>
 <div style="height:60px"></div>
 <button class="big ghost">VỀ MÀN HÌNH CHÍNH</button>""", alarm="mid")), c, w=380, h=700)
    combine([a, b, c], o, horizontal=True, gap=26)
    return o


def M_E06(o): return render(elder("""
 <div class=ett>Cài đặt</div>
 <button class="big out">KIỂM TRA QUYỀN</button>
 <button class="big out">KẾT NỐI VÒNG TAY</button>
 <button class="big out">THỬ BÁO ĐỘNG</button>
 <div class=ecard style="font-size:20px">Nguyễn Văn Cụ<br>Gắn máy: 03/12/2026<br>Phiên bản: 1.0.0</div>
 <button class="big">ĐÓNG</button>"""), o)


def M_E07(o): return render(elder("""
 <div class=ett>Kết nối vòng tay</div>
 <div class=ecard><b>Vòng tay được cấp</b><br><span style="font:bold 30px Consolas,monospace">ECB-0007</span><br>Chưa ghép</div>
 <button class="big out">TÌM VÒNG TAY</button>
 <div class=et style="font-weight:bold">Vòng tay tìm thấy:</div>
 <div class=perm><div class=erow><span><b>ElderCare-0007</b><br><span style="font-size:18px">Vòng của Nguyễn Văn Cụ</span></span><span>●●●</span></div></div>
 <div class=perm><div class=erow><span>ElderCare-0012</span><span>●●○</span></div></div>
 <div class=et style="font-size:21px;color:#444">Đang kết nối…</div>"""), o)


# =====================================================================================
# WEB CMS — mockup
# =====================================================================================
NV, CV, AD = "Lan (NV)", "Hòa (CV)", "Admin A"


def M_C01(o): return render(cms("Đăng nhập CMS", """
 <label>Email*</label><input>
 <label>Mật khẩu*</label><input type=password>
 <label>Mã xác thực (TOTP)*</label>
 <div class=row style="margin-top:0">""" + "".join('<input style="width:52px;text-align:center">' for _ in range(6)) + """</div>
 <div class=row><button>Đăng nhập</button></div>
 <div class=note>Thông báo lỗi hiển thị dưới form; khóa tạm hiện giờ mở khóa.</div>"""), o, w=620, mobile=False)


def M_C02(o):
    cards = [
        ("case", "Trần Thị Mẫu ★", "81 tuổi · Khu vực 1", "<span class='chip dk'>Ca C-0142 · Đang xử lý · Lan</span>",
         "♥ <b class=v>96</b> &nbsp; SpO2 <b class=v>94</b> %", "Vòng: Đang đeo · 70%", "Camera 2/2 · máy NCT online"),
        ("alrt", "Lê Văn Tư", "85 tuổi · Khu vực 3", "<span class=chip>Vượt ngưỡng</span>",
         "♥ <b class=v>138</b> ▲ cao &nbsp; SpO2 <b class=v>95</b>", "Vòng: Đang đeo · 60%", "Camera 1/1 · máy NCT online"),
        ("", "Phạm Thị Hoa ★", "79 tuổi · Khu vực 1", "",
         "♥ <b class=v>72</b> &nbsp; SpO2 <b class=v>97</b> %", "Vòng: Đang đeo · 80%", "Camera 2/2 · máy NCT online"),
        ("alrt", "Đỗ Văn Ba", "88 tuổi · Khu vực 2", "<span class=chip>Mất kết nối</span>",
         "♥ <b class=v>—</b> &nbsp; SpO2 <b class=v>—</b>", "Vòng: Mất kết nối từ 09:12", "Camera 1/1 · lần cuối 09:10")]
    html = "".join(f'<div class="ncard {c}"><b>{n}</b><br><span class=lbl>{a}</span><br>{ch}<div style="margin:6px 0">{v}</div>'
                   f'{b}<br><span class=lbl>{cam}</span></div>' for c, n, a, ch, v, b, cam in cards)
    return cms_shot("Bảng theo dõi", f"""
 <div class="stats s4"><div class=stat>NCT Premium đang theo dõi<b>12</b></div><div class=stat>Ca đang chờ<b>1</b></div>
  <div class=stat>NCT có cảnh báo vòng tay<b>2</b></div><div class=stat>Trạng thái của tôi<b>Đang trực</b></div></div>
 <div class=tb><div class=tabs style="margin:0"><span class=on>Của tôi (12)</span><span>Tất cả Premium (48)</span></div>
  <label style="margin:0 0 0 10px;font:15px Arial"><input type=checkbox style="width:auto;height:auto"> Có cảnh báo</label>
  {sel('Tất cả khu vực', 190)}<input placeholder="Tìm NCT" style="width:200px"><span class=upd>Lưới ô ▦ | Bảng ☰ · cập nhật 09:41:32</span></div>
 <div class=cards>{html}</div>
 <div class=note>Thứ tự: có ca mở → chỉ số vượt ngưỡng → mất kết nối / không đeo / pin yếu → bình thường. ★ = NCT mình phụ trách.</div>""",
                    o, NV, duty=True)


def M_C03(o):
    nhan = "<button style='padding:4px 10px;min-width:0'>Nhận ca</button>"
    rows = [["02:47", "C-0145", "Lê Văn Tư ★<br><span class=lbl>85 tuổi</span>", "NGÃ · vòng tay, điện thoại", "Khu vực 3",
             "03/12/2026 09:38", "<span class='chip dk'>‼ Leo thang</span>", "NV Lan", nhan],
            ["00:38", "C-0146", "Phạm Thị Hoa", "SOS · nút SOS", "Khu vực 1", "03/12/2026 09:40", "<span class=chip>Chờ nhận</span>", "NV Minh", nhan],
            ["00:05", "C-0147", "Đỗ Văn Ba", "CHỈ SỐ · SpO2 thấp", "Khu vực 2", "03/12/2026 09:41", "<span class=chip>Chờ nhận</span>", "NV Lan", nhan]]
    return cms_shot("Hàng chờ ca sự cố", f"""
 <div class=tb><div class=tabs style="margin:0;flex:1"><span class=on>Đang chờ (3)</span><span>Đang xử lý (5)</span><span>Đã đóng</span></div>
  <span style="font:15px Arial">Chỉ ca của tôi <span class=toggle></span></span></div>"""
                    + tbl(["Chờ", "Mã ca", "NCT", "Sự cố (loại · nguồn)", "Khu vực", "Tạo lúc", "Trạng thái", "Phụ trách", "Hành động"],
                          rows, hl=(0,)) + """
 <div class=note>Âm báo bật · lặp mỗi 30 giây khi còn ca chờ. Ca ESCALATED luôn đứng đầu; dòng mở quá CFG-25 phút tô đỏ.</div>"""
                    + PAGER, o, NV, duty=True)


def M_C04(o):
    return cms_shot("Ca C-0142 · Trần Thị Mẫu ★", """
 <div class=row style="margin-top:-6px"><span class='chip dk'>Đang xử lý · Lan</span><span class=chip>NGÃ · camera, điện thoại</span>
  <span class=lbl>Mở ca 06:12</span><span class=grow></span><button>Nhờ chuyên viên</button><button>Tạo lượt chăm sóc</button>
  <button class=danger>ĐÓNG CA</button></div>
 <div class=cols3>
  <div class=panel><h3>NCT</h3>81 tuổi · Nữ · Khu vực 1<br>Địa chỉ: Số 12 ngõ Demo <a>Mở bản đồ</a>
   <div style="margin:8px 0"><b>Gọi NCT:</b> <span style="font:bold 20px Arial">0912 000 001</span> <a>Gọi</a></div>
   <b>Người thân</b><br>Bình (con) 0912 000 002 <a>Gọi</a><br>An (cháu) 0912 000 003 <a>Gọi</a>
   <div class=box style="font-size:14px"><b>Thẻ y tế khẩn cấp</b><br><b>Dị ứng: Penicillin</b><br>Nhóm máu O+ · Bệnh nền: Tăng huyết áp<br>
    Thuốc đang dùng: (ghi chú tự do)</div><a>Hồ sơ sức khỏe đầy đủ ▸</a>
   <div style="margin-top:10px"><button>Điều đội hiện trường</button></div></div>
  <div class=panel><h3>Sự cố</h3>""" + chart("Camera phòng khách — xem trực tiếp", 160) + """
   <div class=note>Lượt xem được ghi nhật ký; NCT thấy "Đang có người xem camera".</div>
   <div class=row style="margin:6px 0"><span>Ảnh sự kiện</span><div class=img style="min-height:0;width:60px;height:44px"></div>
    <div class=img style="min-height:0;width:60px;height:44px"></div><div class=img style="min-height:0;width:60px;height:44px"></div></div>
   <div>Phát hiện 09:40 · hết đếm ngược 09:40:30 · nguồn: camera, điện thoại</div>
   <div style="margin:6px 0">♥ <b style="font-size:22px">96</b> &nbsp; SpO2 <b style="font-size:22px">94</b> % · ±30 phút</div>"""
                    + chart("Biểu đồ nhịp tim & SpO2 quanh sự cố", 90) + """</div>
  <div class=panel><h3>Tiến trình</h3><ul class=tl>
   <li>● 09:40 Phát hiện ngã — tạo ca</li><li>● 09:41 Lan nhận ca</li><li>● 09:41 Gọi NCT: đau hông (người thân thấy)</li>
   <li>● 09:42 CV Hòa tư vấn (nội bộ)</li><li>◉ 09:43 Điều đội Khu vực 1</li></ul>
   <div class=box style="font-size:14px;padding:6px 10px">Đội Khu vực 1 · 0243 000 001<br>
    <button style="min-width:0;padding:3px 8px;font-size:14px">Đang đến</button> <button style="min-width:0;padding:3px 8px;font-size:14px">Đã đến</button>
    <button style="min-width:0;padding:3px 8px;font-size:14px">Xong</button> <a style="font-size:14px">Hủy điều</a></div>
   <textarea placeholder="Ghi tiến trình… (người thân thấy)" style="height:62px"></textarea>
   <div class=row style="margin:6px 0"><label style="margin:0;font:14px Arial"><input type=checkbox style="width:auto;height:auto"> Chỉ nội bộ</label>
    <span class=grow></span><button style="min-width:0">Thêm</button></div></div>
 </div>""", o, NV, duty=True)


def M_C05(o):
    return cms_shot("Hồ sơ NCT: Trần Thị Mẫu", """
 <div class=grid2><div><div class=kv><span>Tuổi · giới</span><span>81 · Nữ</span></div>
  <div class=kv><span>Gói</span><span>Premium · đến 31/05/2027</span></div></div>
  <div><div class=kv><span>NV / CV phụ trách</span><span>Lan / Hòa</span></div>
  <div class=kv><span>Liên hệ</span><span><button style="padding:3px 12px;min-width:0">Gọi NCT</button></span></div></div></div>
 <div class=tabs><span>Tổng quan</span><span class=on>Hồ sơ sức khỏe</span><span>Chỉ số</span><span>Sự cố</span><span>Báo cáo tuần</span>
  <span>Chăm sóc tại nhà</span></div>
 <div class=grid2 style="font:16px Arial">
  <div class=kv><span>Nhóm máu</span><span>O+</span></div><div class=kv><span>Chiều cao / cân nặng</span><span>152 cm / 48 kg</span></div>
  <div class=kv><span>Bệnh nền</span><span>Tăng huyết áp</span></div><div class=kv><span>Dị ứng</span><span><b>Penicillin</b></span></div>
  <div class=kv><span>Thuốc đang dùng</span><span>(ghi chú tự do)</span></div><div class=kv><span>Vận động</span><span>Cần hỗ trợ</span></div>
  <div class=kv><span>Tiền sử</span><span>(ghi chú)</span></div><div class=kv><span>Ghi chú khẩn cấp</span><span>(ghi chú)</span></div></div>
 <div class=row><span class=lbl>Cập nhật lần cuối bởi người thân Bình · 01/12/2026 20:15</span><span class=grow></span><button>Sửa (chuyên viên)</button></div>
 <div class=note>Lượt xem được ghi nhật ký.</div>""", o, CV)


def M_C06(o):
    lst = tbl(["NCT", "Tuần", "Hạn tự phát hành"],
              [["Trần Thị Mẫu ★<br><span class=chip>Có bất thường</span>", "24–30/11", "04/12 07:00<br><b>còn 21 giờ</b>"],
               ["Lê Văn Tư ★", "24–30/11", "04/12 07:00"], ["Phạm Thị Hoa", "24–30/11", "04/12 07:00"]], hl=(0,))
    st = [("♥ TB", "74", "min 52 · max 128"), ("SpO2 TB", "96 %", "min 89"), ("Đeo", "92 %", "22 giờ/ngày"),
          ("Sự cố", "1", "NGÃ 28/11"), ("Vượt ngưỡng", "3", "HR cao 2 · SpO2 1")]
    stats = "".join(f"<div class=stat>{a}<b>{b}</b><span class=lbl>{c}</span></div>" for a, b, c in st)
    return cms_shot("Báo cáo tuần chờ nhận xét", f"""
 <div class=split><div><div class=tabs><span class=on>Chờ nhận xét (6)</span><span>Đã phát hành</span><span>NCT phụ trách</span></div>
  <label style="margin:0;font:15px Arial"><input type=checkbox checked style="width:auto;height:auto"> Chỉ của tôi</label>{lst}</div>
 <div><div class=row style="margin-top:0"><b style="font:bold 19px Arial">Trần Thị Mẫu · Tuần 24/11–30/11/2026</b><span class=grow></span>
   <span class=chip>DRAFT · Chờ nhận xét</span></div>
  <div class="stats s5" style="margin-top:4px">{stats}</div>
  <div>Vận động: 46 phút/ngày · Sự cố: NGÃ 28/11 (Hỗ trợ từ xa)</div>
  {chart('Biểu đồ 7 ngày nhịp tim / SpO2 (dải min–max + ngưỡng)', 110)}
  <label>Nhận xét*</label><textarea style="height:60px"></textarea>
  <label>Khuyến nghị</label><input placeholder="Thêm khuyến nghị (≤ 10 dòng)">
  <div class=row><span class=lbl>Đã lưu nháp 09:41</span><span class=grow></span><button>Đề xuất chăm sóc tại nhà</button>
   <a>Hồ sơ NCT ▸</a><button class=danger>PHÁT HÀNH</button></div></div></div>""", o, CV)


def M_C07(o):
    def a(p):
        rows = [["05/12/2026", "Sáng", "—", "Trần Thị Mẫu", "Số 12 ngõ Demo", "Đo chỉ số & tư vấn", "FAMILY", "", "—", "REQUESTED",
                 "<a>Xếp lịch</a><a>Hủy</a>"],
                ["06/12/2026", "Chiều", "14:00", "Lê Văn Tư", "Số 8 phố Mẫu", "Vật lý trị liệu", "FAMILY", "<span class=chip>Trả phí</span>",
                 "Nhóm chăm sóc 1", "SCHEDULED", "<a>Đổi người/giờ</a><a>Bắt đầu</a>"],
                ["03/12/2026", "Sáng", "09:00", "Phạm Thị Hoa", "Số 3 ngõ Demo", "Đo chỉ số & tư vấn", "CENTER", "", "Nhóm chăm sóc 2",
                 "IN_PROGRESS", "<a>Hoàn tất</a><a>Hủy</a>"]]
        cms_shot("Lịch chăm sóc tại nhà", f"""
 <div class=tb><div class=tabs style="margin:0"><span>Lịch tuần</span><span class=on>Danh sách</span></div>{sel('Tất cả trạng thái', 180)}
  <input value="01/12/2026 – 07/12/2026" style="width:230px">{sel('Tất cả khu vực', 170)}{sel('Nguồn: tất cả', 160)}</div>"""
                 + tbl(["Ngày", "Buổi", "Giờ hẹn", "NCT", "Địa chỉ", "Dịch vụ", "Nguồn", "Phí", "Người đi", "Trạng thái", "Hành động"],
                       rows, warn=(0,)) + PAGER, p, NV, duty=True)

    def b(p):
        render(cms("Xếp lịch — Trần Thị Mẫu · 05/12/2026 Sáng", """
 <div class=grid2><div><label>Giờ hẹn trong buổi*</label><input value="09:00"></div>
  <div><label>Người đi (đội CARE)*</label>""" + sel("Nhóm chăm sóc 1 · 0243 000 011 · Khu vực 1") + """</div></div>
 <label>Ghi chú</label><textarea style="height:60px"></textarea>
 <div class=note>Gọi xác nhận với người đi trước khi lưu.</div>
 <div class=row><button>Lưu</button><button>Hủy</button></div>"""), p, w=900, mobile=False)
    return two(o, a, b)


def M_C08(o):
    def a(p):
        rows = [["<a>Trần Thị Mẫu</a>", "81", "ACTIVE", "Premium · 31/05/2027", "Đã gắn · 03/12 09:41", "ECB-0007 · PAIRED", "2", "3", "Lan / Hòa"],
                ["<a>Nguyễn Văn Cụ</a>", "78", "ACTIVE", "Free", "Đã gắn · 03/12 09:30", "—", "1", "2", "—"],
                ["<a>Đỗ Văn Ba</a>", "88", "CHO_GHEP", "Premium · 15/01/2027", "Chưa gắn", "—", "0", "1", "Chưa phân công"]]
        cms_shot("Người dùng & hồ sơ NCT", f"""<div class=tabs><span>Người thân</span><span class=on>Hồ sơ NCT</span></div>
 <div class=tb>{sel('Tất cả gói', 170)}{sel('Tất cả trạng thái', 190)}{sel('Premium chưa có vòng', 230)}<input placeholder="Tên NCT">
  <button>Tìm kiếm</button></div>""" + tbl(["Họ tên", "Tuổi", "Trạng thái", "Gói & hạn", "Máy NCT", "Vòng tay", "Camera",
                                           "Người thân", "NV / CV phụ trách"], rows) + PAGER, p, AD)

    def b(p):
        mem = [["Trần Thị Bình", "091****002", "<a>Gỡ liên kết</a>"], ["Nguyễn Văn An", "091****003", "<a>Gỡ liên kết</a>"]]
        cms_shot("Chi tiết NCT: Đỗ Văn Ba", """
 <div class=row style="justify-content:flex-end;margin-top:-6px"><button>Phân công</button><button>Cấp vòng tay</button>
  <button class=danger>Gỡ điện thoại NCT</button></div>
 <div class=grid2><div class=kv><span>Tuổi</span><span>88</span></div><div class=kv><span>Trạng thái</span><span>CHO_GHEP</span></div>
  <div class=kv><span>Gói</span><span>Premium · đến 15/01/2027</span></div><div class=kv><span>Máy NCT</span><span>Chưa gắn</span></div>
  <div class=kv><span>Vòng tay</span><span>Chưa cấp</span></div><div class=kv><span>Phụ trách</span><span>Chưa phân công</span></div></div>
 <div class=note>Admin chỉ xem metadata — không có dữ liệu sức khỏe, chỉ số, ảnh/clip.</div>
 <h3 style="font:bold 18px Arial;margin:12px 0 4px">Người thân</h3>""" + tbl(["Họ tên", "SĐT", "Hành động"], mem), p)
    return two(o, a, b)


def M_C09(o):
    def a(p):
        rows = [["Premium 1 tháng", "1", "299.000 ₫", "Mở bán", "01/12/2026 09:00", "<a>Sửa</a>"],
                ["Premium 6 tháng", "6", "1.590.000 ₫", "Mở bán", "01/12/2026 09:00", "<a>Sửa</a>"],
                ["Premium 12 tháng", "12", "2.990.000 ₫", "Mở bán", "01/12/2026 09:00", "<a>Sửa</a>"]]
        cms_shot("Gói cước & giao dịch", """<div class=tabs><span class=on>Gói cước</span><span>Giao dịch</span><span>Đăng ký gói</span></div>
 <div class=tb><span class=note>Đổi giá chỉ áp dụng cho đơn tạo sau khi lưu.</span><a class=add>Thêm gói</a></div>"""
                 + tbl(["Tên gói", "Số tháng", "Giá", "Trạng thái", "Cập nhật lúc", "Hành động"], rows), p, AD)

    def b(p):
        rows = [["EC2612030941001234", "14xxxxxx", "03/12 09:41 / 09:42", "Trần Thị Mẫu", "Trần Thị Bình", "SUBSCRIPTION",
                 "1.590.000 ₫", "VNPAY", "PAID", "NONE", ""],
                ["EC2612021015004321", "28xxxxxx", "02/12 10:15 / 10:16", "Lê Văn Tư", "Lê Thị Demo", "EXTRA_VISIT", "150.000 ₫", "MOMO",
                 "PAID", "NONE", "<a>Đánh dấu đã hoàn</a>"],
                ["EC2612011820005678", "—", "01/12 18:20 / —", "Phạm Thị Hoa", "Phạm Văn Demo", "SUBSCRIPTION", "299.000 ₫", "VNPAY",
                 "EXPIRED", "NONE", ""]]
        cms_shot("Tab Giao dịch", f"""<div class=tb><input value="01/12/2026 – 03/12/2026" style="width:220px">{sel('Cổng: tất cả', 170)}
 {sel('Mục đích: tất cả', 190)}{sel('Trạng thái: tất cả', 190)}<button>Lọc</button></div>"""
                 + tbl(["Mã GD", "Mã GD cổng", "Tạo / xác nhận", "NCT", "Người thanh toán", "Mục đích", "Số tiền", "Cổng",
                        "Trạng thái", "Hoàn tiền", "Hành động"], rows)
                 + '<div class=box style="display:inline-block">Tổng tiền PAID theo bộ lọc: <b>1.740.000 ₫</b></div>', p)
    return two(o, a, b)


def M_C10(o):
    def a(p):
        rows = [["ECB-0007", "PAIRED", "Trần Thị Mẫu", "20/11 / 21/11 / —", "CONNECTED · 03/12 09:41", "70%", "<a>Thu hồi</a>"],
                ["ECB-0012", "IN_STOCK", "—", "— / — / —", "—", "—", "<a>Gán cho NCT</a>"],
                ["ECB-0003", "ASSIGNED", "Lê Văn Tư", "01/12 / — / —", "DISCONNECTED", "—", "<a>Thu hồi</a>"],
                ["ECB-0001", "RECOVERED", "—", "01/10 / 02/10 / 30/11", "—", "—", "<a>Đưa lại vào kho</a><a>Báo hỏng</a>"]]
        st = "".join(f"<div class=stat>{n}<b>{v}</b></div>" for n, v in
                     [("IN_STOCK", 8), ("ASSIGNED", 3), ("PAIRED", 21), ("RECOVERED", 2), ("BROKEN", 1)])
        cms_shot("Kho vòng tay & thiết bị", f"""<div class=tabs><span class=on>Kho vòng tay</span><span>Camera</span></div>
 <div class="stats s5">{st}</div>
 <div class=tb>{sel('Tất cả trạng thái')}{sel('NCT Premium chưa có vòng', 260)}<input placeholder="Mã thiết bị hoặc NCT">
  <button>Tìm kiếm</button><a class=add>Nhập vòng</a></div>"""
                 + tbl(["Mã thiết bị", "Trạng thái", "NCT được gán", "Gán / ghép / thu hồi", "Kết nối cuối", "Pin", "Hành động"], rows)
                 + PAGER, p, AD)

    def b(p):
        render(cms("Gán vòng ECB-0012 cho NCT", """
 <label>Người cao tuổi* (chỉ NCT Premium chưa có vòng)</label><input value="Đỗ Văn Ba">
 <div class=note>Người thân nhận thông báo BAND_ASSIGNED; máy NCT tải lại vòng được cấp.</div>
 <div class=row><button>Gán</button><button>Hủy</button></div>"""), p, w=700, mobile=False)
    return two(o, a, b)


def M_C11(o):
    rows = [["Đội phản ứng Khu vực 1", "0243 000 001", "Xử lý sự cố", "Khu vực 1", "Hoạt động", "6", "<a>Sửa</a><a>Ngừng hoạt động</a>"],
            ["Nhóm chăm sóc 1", "0243 000 011", "Chăm sóc tại nhà", "Khu vực 1, 2", "Hoạt động", "9", "<a>Sửa</a><a>Ngừng hoạt động</a>"],
            ["Đội phản ứng Khu vực 3", "0243 000 003", "Xử lý sự cố", "Khu vực 3", "Ngừng", "0", "<a>Sửa</a><a>Kích hoạt lại</a>"]]
    return cms_shot("Đội hiện trường", f"""
 <div class=tb>{sel('Tất cả loại')}{sel('Tất cả khu vực')}<input placeholder="Tên hoặc SĐT"><button>Tìm kiếm</button>
  <a class=add>Thêm</a></div>""" + tbl(["Tên đội / người", "SĐT", "Loại", "Khu vực", "Trạng thái", "Lượt điều 30 ngày", "Hành động"], rows)
                    + '<div class=note>Đội hiện trường không đăng nhập hệ thống — nhân viên gọi điện và tự cập nhật trạng thái.</div>'
                    + PAGER, o, AD)


def M_C12(o):
    def a(p):
        rows = [["admin.a@example.com", "Admin A (bạn)", "ADMIN", "ACTIVE", "—", "—", "03/12/2026 09:41", "<a>Sửa</a><span class=muted>Khóa</span>"],
                ["lan@example.com", "Lan", "STAFF", "ACTIVE", "Đang trực", "12", "03/12/2026 09:41", "<a>Sửa</a><a>Khóa</a><a>Đặt lại MK</a>"],
                ["hoa@example.com", "Hòa", "SPECIALIST", "ACTIVE", "—", "20", "03/12/2026 09:30", "<a>Sửa</a><a>Khóa</a><a>Đặt lại MK</a>"]]
        cms_shot("Nhân sự CMS & phân công", f"""<div class=tabs><span class=on>Nhân sự</span><span>Phân công</span></div>
 <div class=tb>{sel('Tất cả vai trò')}{sel('Tất cả trạng thái')}<input placeholder="Email hoặc họ tên"><button>Tìm kiếm</button>
  <a class=add>Thêm nhân sự</a></div>""" + tbl(["Email", "Họ tên", "Vai trò", "Trạng thái", "Đang trực", "NCT phụ trách",
                                              "Hoạt động cuối", "Hành động"], rows), p, AD)

    def b(p):
        rows = [["Trần Thị Mẫu", "Khu vực 1", "31/05/2027", sel("Lan (12)"), sel("Hòa (20)")],
                ["Đỗ Văn Ba", "Khu vực 2", "15/01/2027", sel("— Chọn nhân viên —"), sel("— Chọn chuyên viên —")]]
        cms_shot("Tab Phân công", f"""<div class=tb>{sel('Chưa phân công', 200)}{sel('Theo NV / CV', 200)}</div>"""
                 + tbl(["NCT Premium", "Khu vực", "Hạn gói", "NV phụ trách", "CV phụ trách"], rows)
                 + '<div class=note>Bảng phụ "Khối lượng": số NCT mỗi NV/CV đang phụ trách.</div>', p)
    return two(o, a, b)


def M_C13(o):
    rows = [["Đo chỉ số & tư vấn", "Đo huyết áp, nhịp tim, tư vấn sinh hoạt", "60 phút", "150.000 ₫", "Hiện", "<a>Sửa</a><a>Ẩn</a>"],
            ["Vật lý trị liệu", "Bài tập vận động tại nhà", "90 phút", "250.000 ₫", "Hiện", "<a>Sửa</a><a>Ẩn</a>"],
            ["Tắm gội & vệ sinh", "Hỗ trợ vệ sinh cá nhân", "60 phút", "120.000 ₫", "Ẩn", "<a>Sửa</a><a>Hiện</a>"]]
    return cms_shot("Danh mục", f"""
 <div class=tabs><span class=on>Dịch vụ chăm sóc</span><span>Kết quả ca</span><span>Khu vực</span><span>Bệnh nền</span></div>
 <div class=tb>{sel('Tất cả trạng thái')}<input placeholder="Tên"><button>Tìm kiếm</button><a class=add>Thêm</a></div>"""
                    + tbl(["Tên", "Mô tả", "Thời lượng", "Giá 1 lượt thêm", "Trạng thái", "Hành động"], rows) + PAGER, o, AD)


def M_C14(o):
    def a(p):
        act = "<a>Sửa</a><a>Khôi phục mặc định</a>"
        g = lambda t: [f"<b>{t}</b>"]
        rows = [g("Phát hiện & báo động"),
                ["CFG-01", 'Đếm ngược "Tôi ổn"', "30 giây", "30 giây", "10–120 giây", "01/12/2026 09:00 · Admin A", act],
                ["CFG-02", "Chu kỳ lặp chuông báo động", "5 phút", "5 phút", "1–30 phút", "01/12/2026 09:00 · Admin A", act],
                g("Ngưỡng chỉ số & vòng tay"),
                ["CFG-12", "Ngưỡng nhịp tim", "< 45 hoặc > 130", "< 45 hoặc > 130", "min 30–60, max 100–200", "01/12/2026 09:00 · Admin A", act],
                g("Trung tâm"),
                ["CFG-18", "Chờ nhân viên nhận ca trước khi leo thang", "2 phút", "2 phút", "1–10 phút", "01/12/2026 09:00 · Admin A", act],
                ["CFG-25", "Ca mở quá X phút → tô đỏ CMS", "15 phút", "15 phút", "5–60 phút", "01/12/2026 09:00 · Admin A", act]]
        cms_shot("Cấu hình tham số", """<div class=tabs><span class=on>Tham số</span><span>Lịch sử</span></div>
 <div class=tb><input placeholder="Mã hoặc ý nghĩa"><button>Tìm kiếm</button></div>"""
                 + tbl(["Mã", "Ý nghĩa", "Giá trị hiện tại", "Mặc định", "Miền", "Cập nhật lúc / bởi", "Hành động"], rows), p, AD)

    def b(p):
        render(cms("Sửa CFG-18", """<div class=lbl>Chờ nhân viên nhận ca trước khi leo thang · miền 1–10 phút</div>
 <label>Giá trị (phút)*</label><input value="2">
 <label>Lý do thay đổi*</label><textarea></textarea>
 <div class=note>Áp dụng cho sự kiện/lịch phát sinh sau khi lưu; máy NCT cập nhật trong giây lát.</div>
 <div class=row><button>Lưu</button><button>Hủy</button></div>"""), p, w=640, mobile=False)
    return two(o, a, b)


def M_C15(o):
    st = [("NCT Premium", "48"), ("Ca sự cố / tuần", "9"), ("Nhận ca trung vị", "1 phút 05 giây"), ("Tỷ lệ leo thang", "4,2 %"),
          ("Doanh thu PAID", "18.450.000 ₫"), ("Lượt chăm sóc", "37")]
    stats = "".join(f"<div class=stat>{n}<b style='font-size:20px'>{v}</b></div>" for n, v in st)
    return cms_shot("Báo cáo thống kê", f"""
 <div class=tb><span class=lbl>Từ ngày</span><input value="03/11/2026" style="width:150px"><span class=lbl>Đến ngày</span>
  <input value="03/12/2026" style="width:150px"><button>Xem</button><button class=add>Xuất CSV</button></div>
 <div class=tabs><span>Tổng quan & thiết bị</span><span class=on>Sự kiện</span><span>Trung tâm</span><span>Gói & doanh thu</span>
  <span>Chăm sóc tại nhà</span></div>
 <div class=stats>{stats}</div>
 <div class=grid2 style="column-gap:20px"><div>{chart('Cột chồng: sự kiện theo ngày × nguồn (camera, điện thoại, vòng tay, SOS)')}</div>
  <div>{chart('Đường: thời gian nhận ca TB / P95 theo ngày')}</div></div>"""
                    + tbl(["Kết quả (outcome)", "Số ca / sự kiện", "Tỷ lệ"],
                          [["FALSE_ALARM", "14", "35,0 %"], ["SUPPORTED_REMOTE", "15", "37,5 %"], ["SUPPORTED_ON_SITE", "8", "20,0 %"],
                           ["HOSPITAL_TRANSFER", "2", "5,0 %"], ["CALLED_115", "1", "2,5 %"]]), o, AD)


def M_C16(o):
    rows = [["03/12/2026 09:43", "Lan · STAFF", "LIVE_VIEW", "Trần Thị Mẫu", "CAMERA", "C-0142", "CMS", "192.168.1.20"],
            ["03/12/2026 09:42", "Hòa · SPECIALIST", "VIEW_HEALTH_PROFILE", "Trần Thị Mẫu", "HEALTH_PROFILE", "C-0142", "CMS", "192.168.1.31"],
            ["03/12/2026 09:30", "Trần Thị Bình · FAMILY", "VIEW_VITALS", "Trần Thị Mẫu", "VITALS", "—", "APP", "192.168.1.45"],
            ["03/12/2026 09:25", "Admin A · ADMIN", "ADMIN_RESET_PASSWORD", "—", "USER", "—", "CMS", "192.168.1.5"]]
    return cms_shot("Nhật ký truy cập", f"""<div class=tb><input placeholder="NCT" style="width:170px">
 <input placeholder="Người thực hiện" style="width:170px">{sel('Tất cả vai trò', 170)}{sel('Tất cả hành động', 200)}
 <input value="26/11/2026" style="width:125px"><input value="03/12/2026" style="width:125px"><button>Tìm kiếm</button></div>"""
                    + tbl(["Thời điểm", "Người thực hiện · vai trò", "Hành động", "NCT", "Loại dữ liệu", "Ca liên quan", "Kênh", "IP"], rows)
                    + PAGER, o, AD)


# =====================================================================================
# NỘI DUNG TỪNG MÀN.  fields: tuple 3 phần tử, hoặc 1 phần tử = dòng nhóm.
# =====================================================================================
ELDER = [
    ("Gắn máy & đồng ý sử dụng", [
        dict(code="E01", ucs=[4, 2], mock=M_E01,
             desc="Màn hình duy nhất của Chế độ NCT khi máy chưa có deviceKey (chạy lần đầu, bị gỡ hoặc nhận DEVICE_REVOKED) và không có "
                  "phiên người thân. Máy NCT tự xin mã gắn và hiện mã QR; người thân đăng nhập trên máy của mình, quét QR (F07) để gắn "
                  "máy này vào hồ sơ NCT (D-21). Mọi câu trên màn được đọc bằng giọng nói; gắn máy bắt buộc có mạng.",
             fields=[("Máy này chưa được gắn", "Label", "Tiêu đề 32sp; tự đọc bằng giọng nói khi vào màn."),
                     ("Mã QR", "Image (QR)", "Rộng ≥ 60% màn hình, nội dung qrPayload = eldercare://bind?c={pairCode}; độ sáng màn hình tự tăng tối đa. "
                      "Lấy từ POST /elder/pair-codes {model, appVersion, androidVersion} → {pairCode, qrPayload, pollToken, expiresAt}."),
                     ("Mã chữ", "Label", "8 ký tự chia 2 nhóm (vd K7Q2-9XMB) để người thân nhập ở F07 \"Nhập mã thủ công\" khi không quét được (R-22)."),
                     ("Mã đổi sau mm:ss", "Label", "Đếm tới expiresAt (CFG-21 = 10 phút). Hết hạn hoặc poll trả EXPIRED → QR mờ 1 giây, tự xin mã mới."),
                     ("Hướng dẫn 3 bước", "Label", "\"1. Trên điện thoại của bạn, mở ElderCare và đăng nhập người thân. 2. Thêm người cao tuổi "
                      "(hoặc Cài đặt NCT → Gắn lại điện thoại). 3. Quét mã này.\" + dòng phụ \"Dùng một điện thoại khác để quét.\""),
                     ("Chờ gắn (ẩn)", "Polling", "GET /elder/pair-codes/{pollToken} mỗi 3 giây khi màn đang mở. BOUND → rung + \"Đã gắn với hồ sơ "
                      "{tên}\", lưu deviceKey (secure storage), PUT /elder/push-token → E02. App xuống nền → dừng poll. RATE_LIMITED → giãn 10 giây."),
                     ("Khối mất mạng", "Message", "\"Không có kết nối mạng. Hãy bật Wi-Fi hoặc dữ liệu di động.\" + nút \"Thử lại\" (thay chỗ QR); "
                      "poll lỗi 5 lần liên tiếp cũng hiện khối này."),
                     ("Đăng nhập người thân", "Link Button", "→ F01 (Chế độ người thân); dừng polling khi rời màn.")],
             db=[("pair_codes", "CR", "Tạo mã gắn (codeHash, pollTokenHash, device, expiresAt = now + CFG-21, ipHash; ≤ 10 mã / IP / 10 phút); "
                                     "poll đọc trạng thái PENDING/BOUND và trả deviceKeyOnce một lần."),
                 ("elders", "R", "Đọc họ tên NCT trả về khi BOUND (hiển thị và dùng ở E02)."),
                 ("push_tokens", "CU", "Lưu FCM token của máy NCT (ownerType ELDER_DEVICE) sau khi gắn.")],
             sql=[("Máy NCT xin mã gắn (POST /elder/pair-codes)",
                   """db.pair_codes.insertOne({ codeHash: sha256(pairCode),
  pollTokenHash: sha256(pollToken), status: "PENDING",
  device: { model, appVersion, androidVersion }, ipHash,
  expiresAt: now + CFG21, purgeAt: now + 24h })"""),
                  ("Poll kết quả gắn (GET /elder/pair-codes/{pollToken})",
                   """db.pair_codes.findOne({ pollTokenHash: sha256(pollToken) },
  { status: 1, expiresAt: 1, elderId: 1, deviceKeyOnce: 1 })
db.elders.findOne({ _id: elderId }, { fullName: 1 })"""),
                  ("Lưu push token của máy NCT (PUT /elder/push-token)",
                   """db.push_tokens.updateOne({ fcmToken, ownerType: "ELDER_DEVICE" },
  { $set: { ownerId: deviceId } }, { upsert: true })""")]),
        dict(code="E02", ucs=[4], mock=M_E02,
             desc="Sau khi gắn máy, NCT được hỏi ý kiến bằng chữ to và giọng nói (câu đồng ý FR-04 bước B7). Chỉ khi NCT bấm \"TÔI ĐỒNG Ý\" "
                  "hồ sơ mới chuyển ACTIVE và máy bắt đầu giám sát; nếu từ chối, hồ sơ ở CHO_DONG_Y: không vào E04, không chạy dịch vụ nền, "
                  "SOS không hoạt động.",
             fields=[("Lời chào & câu đồng ý", "Label", "\"Xin chào {tên}. Gia đình đã cài ElderCare để giúp bạn khi bị ngã hoặc cần trợ giúp: "
                      "điện thoại và camera phát hiện khi bạn ngã, nút SOS gọi người thân. Bạn có đồng ý không?\" — tên từ elder.fullName; tự đọc khi vào màn."),
                     ("NGHE LẠI", "Button", "Nút phụ có biểu tượng loa — đọc lại câu đồng ý."),
                     ("TÔI ĐỒNG Ý", "Button", "Nút chính màu safe, chiếm ≥ 1/3 màn. POST /elder/consent {accepted:true} → E03."),
                     ("Không đồng ý", "Button", "Nút viền, cách nút chính 32dp. Gửi {accepted:false} → dòng \"Bạn có thể đổi ý bất cứ lúc nào\" "
                      "kèm lại nút TÔI ĐỒNG Ý."),
                     ("Thông báo lỗi mạng", "Label", "Mất mạng → giữ màn, đọc \"Chưa gửi được, hãy thử lại\", các nút giữ nguyên.")],
             db=[("consents", "C", "Ghi ý kiến của NCT (subjectType ELDER, type ELDER_CONSENT, accepted, termsVersion)."),
                 ("elders", "U", "CHO_GHEP/CHO_DONG_Y → ACTIVE (đồng ý) hoặc CHO_DONG_Y (từ chối)."),
                 ("elder_links, push_tokens", "R", "Lấy người thân để gửi NOTI DEVICE_BOUND / ELDER_CONSENT_DECLINED.")],
             sql=[("Ghi nhận ý kiến của NCT",
                   """db.consents.insertOne({ subjectType: "ELDER", subjectId: elderId,
  type: "ELDER_CONSENT", accepted, termsVersion, at: now })"""),
                  ("Cập nhật trạng thái hồ sơ",
                   """db.elders.updateOne(
  { _id: elderId, status: { $in: ["CHO_GHEP", "CHO_DONG_Y"] } },
  { $set: { status: accepted ? "ACTIVE" : "CHO_DONG_Y" } })"""),
                  ("Lấy thiết bị người thân để gửi thông báo",
                   """db.elder_links.find({ elderId, status: "ACTIVE" }, { userId: 1 })
db.push_tokens.find({ ownerType: "USER", ownerId: { $in: userIds } })""")]),
        dict(code="E03", ucs=[8], mock=M_E03,
             desc="Người thân thao tác hộ để cấp đủ quyền FR-08 (cột \"Máy NCT\") trên điện thoại NCT. Mở sau E02, từ E06, hoặc tự kiểm tra "
                  "mỗi ngày 1 lần (nếu còn mục chưa đạt chỉ hiện banner trên E04, không chặn NCT). Thoát màn bằng \"Xong\" sẽ khởi động "
                  "dịch vụ nền (phát hiện ngã bằng điện thoại, BLE vòng tay, outbox).",
             fields=[("Danh sách quyền", "List", "Hiện toàn màn hình khi khóa máy · gọi điện · vị trí · chạy nền & bỏ tối ưu pin · cảm biến chuyển động · "
                      "thông báo · Bluetooth (chỉ hiện khi NCT Premium). Mỗi lần quay lại màn → đọc lại quyền → PUT /elder/permissions."),
                     ("Trạng thái ✔ / ✘", "Label", "Kết quả kiểm tra từng quyền."),
                     ("CẤP QUYỀN", "Button", "Hiện ở mục ✘; mở dialog hệ thống hoặc trang cài đặt tương ứng, kèm hướng dẫn theo hãng máy."),
                     ("Cài giọng đọc tiếng Việt", "Link Button", "Chỉ hiện khi máy chưa có giọng đọc tiếng Việt; mở cài đặt TTS."),
                     ("THỬ BÁO ĐỘNG", "Button", "Enable khi mục toàn màn hình ✔. Hẹn 5 giây hiện E05 chế độ THỬ (cục bộ, không gọi API)."),
                     ("XONG", "Button", "Luôn enable (người thân có thể bỏ qua mục chưa đạt) → E04, khởi động dịch vụ nền.")],
             db=[("elder_devices", "U", "Lưu permissions {notification, fullScreen, batteryOpt, dnd, call, location, bluetooth, activity} và lastSeenAt."),
                 ("elder_links, push_tokens", "R", "Gửi NOTI PERMISSION_MISSING tới mọi người thân (≤ 1 lần/ngày/mục) khi còn mục chưa đạt.")],
             sql=[("Cập nhật quyền của máy NCT (PUT /elder/permissions)",
                   """db.elder_devices.updateOne(
  { deviceKeyHash: sha256(deviceKey), status: "ACTIVE" },
  { $set: { permissions: { notification, fullScreen, batteryOpt, dnd,
            call, location, bluetooth, activity }, lastSeenAt: now } })"""),
                  ("Lấy người thân để báo quyền còn thiếu",
                   """db.elder_links.find({ elderId, status: "ACTIVE" }, { userId: 1 })
db.push_tokens.find({ ownerType: "USER", ownerId: { $in: userIds } })""")]),
    ]),
    ("Màn hình chính, cảnh báo & SOS", [
        dict(code="E04", ucs=[9, 20, 41, 43, 56, 16], mock=M_E04,
             desc="Màn hình mặc định của NCT theo phong cách \"Lớn & ít\": giờ, ngày, tên NCT, nút SOS lớn, trạng thái hỗ trợ và (Premium) trạng "
                  "thái vòng tay. Không có ô nhập liệu; nút Back hệ thống bị vô hiệu. Vào màn gọi GET /elder/me (lưu đệm để chạy offline) và "
                  "GET /elder/status (khi vào màn, trở lại foreground, nhận push STATUS, mỗi 30 giây khi có sự kiện/ca đang mở).",
             fields=[("Giờ, thứ, ngày, tên NCT", "Label", "Đồng hồ máy, cập nhật mỗi phút (giờ 48sp)."),
                     ("Bánh răng ⚙", "Icon Button (giữ)", "Góc trên phải, vùng chạm 64dp. Giữ 3 giây → hộp nhập PIN 4 số (bàn phím số to), so với "
                      "settingsPin.hash trong bản đệm (offline được). Đúng → E06; sai → \"PIN không đúng\"; sai 5 lần → khóa 15 phút (đếm cục bộ)."),
                     ("Đang có người xem camera", "Label", "Hiện khi nhận push LIVE_VIEW active=1, ẩn khi active=0 (người thân hoặc nhân viên — D-36)."),
                     ("Điện thoại chưa đủ quyền", "Banner", "Hiện khi E03 còn mục ✘; chạm không làm gì (dành cho người thân)."),
                     ("Thẻ trạng thái hỗ trợ", "Card", "Chỉ hiện khi có sự kiện/ca đang mở và E05 đã đóng về E04. Free: \"Đã báo người thân\" → "
                      "\"{tên} đã biết và đang đến\". Premium: \"Trung tâm ElderCare đang xử lý\" → \"Người hỗ trợ đang đến\" (DISPATCHED) → "
                      "\"Người hỗ trợ đã đến\" (ON_SITE). Chạm → mở lại E05; đọc giọng nói mỗi lần đổi chữ."),
                     ("SOS – GIỮ 3 GIÂY", "Button (giữ)", "Nút tròn ≥ 1/2 màn. Giữ: vòng tiến trình 3 giây + rung mỗi giây; thả sớm → không làm gì. "
                      "Đủ 3 giây → ngay lập tức gọi điện (Free: liên hệ SOS số 1; Premium: số tổng đài CFG-19, thiếu số thì gọi liên hệ số 1), "
                      "lấy GPS, POST /elder/sos (outbox nếu offline) → E05 chế độ SOS; có tọa độ sau → POST /elder/sos/{id}/location."),
                     ("Vòng tay", "Icon + Label", "Chỉ Premium có vòng PAIRED: \"Vòng tay đang đo\" / \"chưa đeo\" (NOT_WORN) / \"sắp hết pin — hãy sạc\" "
                      "(LOW_BATTERY) / \"Mất kết nối vòng tay\" (DISCONNECTED). Vòng ASSIGNED chưa ghép → \"Chưa ghép vòng tay\". Free → ẩn."),
                     ("Đăng nhập người thân", "Link Button", "Góc dưới, chữ ≥ 16sp màu xám, không cần PIN → F01."),
                     ("Đang chờ mạng", "Label", "Dải nhỏ ở đáy khi hàng đợi offline (outbox) còn mục.")],
             db=[("elders, sos_contacts, bands, configs", "R", "GET /elder/me: hồ sơ, plan, PIN băm, liên hệ SOS, số tổng đài CFG-19 (Premium), "
                                                              "vòng được cấp, cấu hình CFG-01, 08..13, 15, 16."),
                 ("events", "C", "Tạo sự kiện SOS (ALERTING ngay, không đếm ngược); clientEventId chống tạo trùng khi gửi bù."),
                 ("incident_cases", "CRU", "Premium: mở ca WAITING hoặc gắn vào ca đang mở (≤ 1 ca mở / NCT — R-13); đọc trạng thái ca cho thẻ hỗ trợ."),
                 ("dispatches", "R", "GET /elder/status: lượt điều đội CALLED/EN_ROUTE → \"Người hỗ trợ đang đến\"."),
                 ("jobs", "C", "Free: ALARM_REPEAT sau CFG-02; Premium: CASE_ESCALATE sau CFG-18.")],
             sql=[("Dữ liệu đệm của máy NCT (GET /elder/me)",
                   """db.elders.findOne({ _id: elderId }, { fullName: 1, status: 1, plan: 1,
  premiumUntil: 1, settingsPinHash: 1, settingsPinVersion: 1, syncVersion: 1 })
db.sos_contacts.find({ elderId }).sort({ order: 1 })
db.bands.findOne({ elderId }, { code: 1, status: 1 })"""),
                  ("Tạo sự kiện SOS (POST /elder/sos)",
                   """db.events.insertOne({ elderId, type: "SOS", source: "BUTTON",
  sources: [{ source: "BUTTON", at: triggeredAt }], planAtDetect: plan,
  status: "ALERTING", detectedAt: triggeredAt, alertingAt: now,
  clientEventId, sos: { callTarget, calledPhone, location } })"""),
                  ("Premium: mở ca sự cố và hẹn leo thang",
                   """db.incident_cases.insertOne({ elderId, isOpen: true, eventIds: [eventId],
  type: "SOS", sources: ["BUTTON"], status: "WAITING",
  timeline: [{ at: now, kind: "CREATED", visibleToFamily: true }] })
db.events.updateOne({ _id: eventId },
  { $set: { status: "HANDED_OVER", caseId } })
db.jobs.insertOne({ type: "CASE_ESCALATE", runAt: now + CFG18,
  payload: { caseId }, dedupeKey: "ESCALATE:" + caseId, status: "PENDING" })"""),
                  ("Trạng thái hỗ trợ (GET /elder/status)",
                   """db.incident_cases.findOne({ elderId, isOpen: true },
  { status: 1, handlerId: 1 })
db.dispatches.find({ caseId, status: { $in: ["CALLED", "EN_ROUTE", "ARRIVED"] } })""")]),
        dict(code="E05", ucs=[12, 13, 20, 42, 56], mock=M_E05, wcm=16,
             desc="Màn hình toàn phần đè mọi màn (kể cả Chế độ người thân trên cùng máy — D-20), một màn nhiều chế độ. Vào từ: push COUNTDOWN "
                  "(ngã camera), dịch vụ nền phát hiện ngã bằng điện thoại (FR-12), ngã từ vòng tay (fallAlert) hoặc chỉ số bất thường "
                  "(FR-42, đánh giá cục bộ CFG-11..13), hoặc SOS từ E04. Hình từ trái sang: chế độ TÔI ỔN?, SOS, TRUNG TÂM ĐANG XỬ LÝ.",
             fields=[("Chế độ TÔI ỔN? (sự kiện ở COUNTDOWN)",),
                     ("Câu cảnh báo", "Label", "NGÃ: \"Có phải bạn vừa bị ngã? Nếu bạn ổn, hãy bấm nút Tôi ổn.\" / VITALS: \"Nhịp tim của bạn đang "
                      "{cao/thấp}\" hoặc \"Nồng độ oxy trong máu của bạn đang thấp…\"; đọc lặp mỗi 10 giây, chuông to + rung."),
                     ("Đồng hồ đếm ngược", "Label", "Phát hiện trên máy → đếm cục bộ CFG-01 ngay, POST /elder/events trả countdownEndsAt để căn lại; "
                      "push COUNTDOWN mang sẵn countdownEndsAt. merged:true → giữ màn; suppressed:true → về E04."),
                     ("TÔI ỔN", "Button", "Nút xanh rất lớn (≥ 160dp). POST /elder/events/{id}/ok → tắt chuông, \"Đã hủy cảnh báo.\" → E04 sau 3 giây. "
                      "Sự kiện còn trong outbox → xóa khỏi outbox. Phản hồi noted:true (bấm muộn) → chuyển ĐÃ BÁO / TRUNG TÂM ĐANG XỬ LÝ kèm câu "
                      "\"…sẽ biết bạn đã bấm Tôi ổn.\""),
                     ("Chế độ ĐÃ BÁO / ĐANG ĐẾN (Free)",),
                     ("Thông báo", "Label", "\"Đã báo cho người thân. Hãy cố gắng giữ bình tĩnh.\" → khi GET /elder/status có helperComing: "
                      "\"{tên} đã biết và đang đến giúp bạn.\" (đọc 2 lần). noRecipients → câu SRS FR-21 + nút \"GỌI 115\"."),
                     ("Chế độ TRUNG TÂM ĐANG XỬ LÝ (Premium)",),
                     ("Bước trạng thái ca", "Label", "Theo case.status từ GET /elder/status: WAITING/ESCALATED → \"Đã báo trung tâm ElderCare và người "
                      "thân…\" · IN_PROGRESS → \"Nhân viên trung tâm đang hỗ trợ bạn. Hãy nghe điện thoại.\" · DISPATCHED → \"Người hỗ trợ đang đến.\" "
                      "· ON_SITE → \"Người hỗ trợ đã đến.\" NCT không thấy chữ \"leo thang\"."),
                     ("Chế độ SOS",),
                     ("Đã gửi SOS. Đang gọi …", "Label", "Free: tên liên hệ SOS số 1; Premium: \"tổng đài ElderCare\". Không SIM / không quyền gọi → "
                      "câu SRS FR-20. Cuộc gọi kết thúc → ĐÃ BÁO (Free) / TRUNG TÂM ĐANG XỬ LÝ (Premium)."),
                     ("GỌI NGƯỜI TIẾP THEO / GỌI LẠI TỔNG ĐÀI", "Button", "Free: gọi liên hệ kế tiếp, hết danh sách vòng lại đầu. Premium: gọi lại số CFG-19."),
                     ("HỦY SOS (BẤM NHẦM)", "Button", "Chỉ hiện trong CFG-08 giây. Hộp xác nhận to \"Bạn bấm nhầm?\" → \"ĐÚNG, HỦY\" → "
                      "POST /elder/sos/{id}/cancel (Premium, ca chưa có người nhận → ca đóng FALSE_ALARM — R-12). SOS_CANCEL_EXPIRED → ẩn nút."),
                     ("Chung",),
                     ("VỀ MÀN HÌNH CHÍNH", "Button", "Ở các chế độ sau báo động → E04; thẻ trạng thái hỗ trợ trên E04 tiếp tục hiển thị."),
                     ("Tự đóng", "—", "Kiểm tra GET /elder/status mỗi 30 giây; sự kiện RESOLVED/CANCELLED_BY_ELDER hoặc ca CLOSED → "
                      "\"Sự cố đã được xử lý xong.\" → E04. Chế độ THỬ (từ E03/E06): như TÔI ỔN? có nhãn THỬ, không gọi API.")],
             db=[("events", "CRU", "Tạo sự kiện FALL (PHONE/BAND) hoặc VITALS ở COUNTDOWN, gộp nguồn ngã trong cửa sổ CFG-05; \"Tôi ổn\" → "
                                   "CANCELLED_BY_ELDER hoặc ghi elderOkLateAt; hủy SOS trong CFG-08."),
                 ("incident_cases", "RU", "Đọc trạng thái ca; NCT hủy SOS khi ca còn WAITING/ESCALATED → đóng ca FALSE_ALARM (closedBy SYSTEM); "
                                          "ca đã nhận → thêm mốc ELDER_CANCELLED."),
                 ("jobs", "CU", "Hẹn COUNTDOWN_EXPIRE tại countdownEndsAt; hủy job khi NCT bấm Tôi ổn / hủy SOS.")],
             sql=[("Tạo sự kiện phát hiện trên máy (POST /elder/events)",
                   """db.events.findOne({ elderId, type: "FALL", detectedAt: { $gte: now - CFG05 },
  status: { $in: ["COUNTDOWN", "ALERTING", "ACKNOWLEDGED", "HANDED_OVER"] } })
db.events.insertOne({ elderId, type, source, sources: [{ source, at }],
  planAtDetect: plan, status: "COUNTDOWN", detectedAt,
  countdownEndsAt: detectedAt + CFG01, clientEventId, detail })
db.jobs.insertOne({ type: "COUNTDOWN_EXPIRE", runAt: countdownEndsAt,
  payload: { eventId }, dedupeKey: "COUNTDOWN:" + eventId, status: "PENDING" })"""),
                  ("NCT bấm \"TÔI ỔN\" (POST /elder/events/{id}/ok)",
                   """db.events.findOneAndUpdate({ _id: eventId, elderId, status: "COUNTDOWN" },
  { $set: { status: "CANCELLED_BY_ELDER", cancelledAt: now } }, { new: true })
db.jobs.updateOne({ dedupeKey: "COUNTDOWN:" + eventId, status: "PENDING" },
  { $set: { status: "CANCELLED" } })
// không khớp (đã báo động) → chỉ ghi nhận, trả noted: true
db.events.updateOne({ _id: eventId }, { $set: { elderOkLateAt: now } })"""),
                  ("Hủy SOS bấm nhầm (POST /elder/sos/{id}/cancel)",
                   """db.events.findOneAndUpdate({ _id: eventId, type: "SOS",
  cancelledAt: null, detectedAt: { $gte: now - CFG08 } },
  { $set: { status: "CANCELLED_BY_ELDER", cancelledAt: now } })
db.incident_cases.updateOne({ _id: caseId,
  status: { $in: ["WAITING", "ESCALATED"] } },
  { $set: { status: "CLOSED", isOpen: false, outcome: "FALSE_ALARM",
            closedAt: now, closedBy: { type: "SYSTEM" } } })""")]),
    ]),
    ("Cài đặt & vòng tay", [
        dict(code="E06", ucs=[8, 9], mock=M_E06,
             desc="Màn Cài đặt dành cho người thân thao tác trên máy NCT, mở bằng cách giữ bánh răng ở E04 3 giây rồi nhập đúng PIN 4 số "
                  "(người thân đặt ở F28). Không có đăng xuất, gỡ máy hay xem hồ sơ (FR-09) — gỡ máy chỉ làm từ F28 hoặc CMS. Tự đóng về "
                  "E04 sau 2 phút không thao tác.",
             fields=[("Hộp nhập PIN (trước khi vào)", "PIN Input (4 ô số)", "Bàn phím số to; so với settingsPinHash đã đồng bộ (kiểm tra offline). "
                      "Sai 5 lần → \"Nhập sai quá nhiều lần. Thử lại sau 15 phút.\""),
                     ("KIỂM TRA QUYỀN", "Button", "→ E03."),
                     ("KẾT NỐI VÒNG TAY", "Button", "→ E07. Chỉ hiện khi NCT Premium (SRS FR-09: gói Free không có mục này)."),
                     ("THỬ BÁO ĐỘNG", "Button", "Hẹn 5 giây hiện E05 chế độ THỬ (cục bộ, không gọi API)."),
                     ("Thông tin máy", "Label", "Tên NCT, ngày gắn máy, phiên bản app."),
                     ("ĐÓNG", "Button", "→ E04.")],
             db=[("elders", "R", "Đọc từ bản đệm GET /elder/me: settingsPinHash, settingsPinVersion, plan, fullName (đổi PIN ở F28 → push SYNC scope=PIN)."),
                 ("elder_devices", "R", "Ngày gắn (boundAt) của máy NCT hiện tại.")],
             sql=[("PIN và gói của NCT (trong GET /elder/me)",
                   """db.elders.findOne({ _id: elderId },
  { fullName: 1, plan: 1, settingsPinHash: 1, settingsPinVersion: 1 })"""),
                  ("Thông tin máy NCT",
                   """db.elder_devices.findOne(
  { deviceKeyHash: sha256(deviceKey), status: "ACTIVE" },
  { boundAt: 1, appVersion: 1, model: 1 })""")]),
        dict(code="E07", ucs=[40, 41, 43], mock=M_E07,
             desc="Ghép vòng tay ElderCare (nRF52840 + MAX30102 + MPU6050) được Admin gán cho NCT Premium với điện thoại NCT qua Bluetooth LE. "
                  "Chỉ chấp nhận vòng có dịch vụ GATT riêng ElderCare và đặc tính deviceCode khớp mã được gán. Không có vòng được gán → khối "
                  "\"Chưa có vòng tay được cấp cho {tên}. Trung tâm sẽ gửi vòng tay sau khi kích hoạt Premium.\" (không có nút quét).",
             fields=[("Vòng tay được cấp", "Label", "Mã thiết bị band.code (chữ to) và trạng thái ASSIGNED \"Chưa ghép\" / PAIRED \"Đã ghép\" — từ GET /elder/me."),
                     ("Khối trực tiếp", "Label", "Khi đã ghép & kết nối: nhịp tim, SpO2, pin, trạng thái đeo (dịch vụ nền BLE)."),
                     ("TÌM VÒNG TAY / GHÉP LẠI", "Button", "Bật Bluetooth nếu tắt (dialog hệ thống); quét 30 giây, lọc theo UUID dịch vụ ElderCare. "
                      "\"Ghép lại\" khi PAIRED (đổi điện thoại / mất ghép)."),
                     ("Danh sách vòng tìm thấy", "List", "Tên quảng bá + cột sóng; vòng có mã trùng mã được gán đứng đầu, nhãn \"Vòng của {tên}\". "
                      "Chọn → \"Đang kết nối…\" (≤ 20 giây) → đọc deviceCode."),
                     ("Kiểm tra mã", "Message", "deviceCode khác mã được gán → ngắt kết nối, khối đỏ \"Vòng tay này không phải vòng được cấp cho {tên}. "
                      "Mã trên vòng: {X} — mã được cấp: {Y}.\" + \"Tìm lại\" (kiểm tra cục bộ, không gửi)."),
                     ("Ghép thành công", "Message", "Mã khớp → ghi đặc tính config (CFG-09/10, mỗi lần kết nối — R-03), đăng ký notify 0x180D, 0x1822, "
                      "0x180F, wornState, fallAlert, activity; POST /elder/band/pair {deviceCode, bleAddress, firmware} → \"Đã kết nối — nhịp tim "
                      "{bpm}, SpO2 {%}\" (đọc giọng nói). Sau đó gửi lô POST /elder/vitals mỗi phút, PUT /elder/band-status khi đổi trạng thái."),
                     ("Thông báo lỗi", "Message", "Không tìm thấy → \"Không tìm thấy vòng tay. Hãy bật vòng (giữ nút 3 giây) và để gần điện thoại.\" · "
                      "quá 20 giây → \"Không kết nối được\" · BAND_CODE_MISMATCH → như kiểm tra mã + tải lại GET /elder/me · BAND_NOT_ASSIGNED → khối "
                      "chưa có vòng · PREMIUM_REQUIRED → \"Gói Premium của {tên} đã hết hạn, không thể ghép vòng tay.\"")],
             db=[("bands", "RU", "Kiểm tra vòng gán cho NCT, mã khớp; ASSIGNED → PAIRED (bleAddress, firmware, pairedAt, history PAIR); "
                                 "cập nhật connection {state, since, battery, lastDataAt} theo PUT /elder/band-status."),
                 ("elders", "R", "Kiểm tra gói PREMIUM còn hạn (PREMIUM_REQUIRED)."),
                 ("vitals_minute", "C", "Lô chỉ số theo phút (hrAvg/Min/Max, spo2Avg/Min, worn, battery, active) — bỏ qua phút đã có (gửi bù offline 24 giờ).")],
             sql=[("Ghép vòng tay (POST /elder/band/pair)",
                   """db.elders.findOne({ _id: elderId, plan: "PREMIUM",
  premiumUntil: { $gt: now } })
db.bands.findOneAndUpdate({ elderId, code: deviceCode,
  status: { $in: ["ASSIGNED", "PAIRED"] } },
  { $set: { status: "PAIRED", bleAddress, firmware, pairedAt: now },
    $push: { history: { at: now, action: "PAIR", elderId } } },
  { new: true })"""),
                  ("Gửi lô chỉ số theo phút (POST /elder/vitals)",
                   """db.vitals_minute.find({ elderId, t: { $in: minuteStarts } }, { t: 1 })
db.vitals_minute.insertMany(newMinutes, { ordered: false })"""),
                  ("Cập nhật trạng thái vòng (PUT /elder/band-status)",
                   """db.bands.updateOne({ elderId, status: "PAIRED" },
  { $set: { connection: { state, since, battery, lastDataAt } } })""")]),
    ]),
]

CMS_SECTIONS = [
    ("Đăng nhập & trung tâm theo dõi", [
        dict(code="C01", ucs=[80, 3, 50], mock=M_C01, wcm=10,
             desc="Đăng nhập Web CMS cho cả 3 vai trò (Admin, Nhân viên theo dõi, Chuyên viên y tế) bằng email, mật khẩu và mã TOTP 6 số "
                  "(bắt buộc — R-06). Sau đăng nhập, menu trái và trang mặc định theo vai trò: STAFF → C02, SPECIALIST → C06, ADMIN → C03. "
                  "Phiên hết hạn sau 30 phút không thao tác. Thanh trên của Nhân viên có công tắc \"Đang trực\".",
             fields=[("Email*", "Text Box\nString (≤ 100)", "Email nhân sự (lowercase)."),
                     ("Mật khẩu*", "Password Box", "V-PASS."),
                     ("Mã xác thực (TOTP)*", "OTP Input (6 ô)", "Mã 6 số từ ứng dụng xác thực."),
                     ("Đăng nhập", "Button", "POST /admin/auth/login {email, password, totp} → GET /admin/me (role, onDuty) → trang mặc định theo vai trò. "
                      "AUTH_INVALID, AUTH_TOTP_INVALID → thông báo dưới form (không chỉ rõ ô sai); AUTH_TEMP_LOCKED, AUTH_LOCKED → khối cảnh báo."),
                     ("Hộp đổi mật khẩu bắt buộc", "Modal", "Tài khoản mới / vừa được đặt lại (mật khẩu tạm) → nhập mật khẩu mới → "
                      "POST /admin/auth/change-password; không đóng được."),
                     ("Đang trực (thanh trên, STAFF)", "Toggle", "PUT /admin/me/duty {onDuty}. Tắt khi còn ca IN_PROGRESS/DISPATCHED/ON_SITE → "
                      "STAFF_HAS_OPEN_CASES → dialog \"Bạn còn {n} ca đang xử lý…\", công tắc giữ Đang trực (R-17). Lần đầu trong ngày → toast "
                      "\"Bạn đang không trực. Bật 'Đang trực' để nhận ca sự cố.\"")],
             db=[("cms_users", "RU", "Xác thực email + mật khẩu (argon2id) + TOTP; tăng/đặt lại failedLoginCount, khóa tạm CFG-22/23; "
                                     "lastActiveAt; onDuty/onDutySince."),
                 ("refresh_tokens", "C", "Tạo phiên CMS (ownerType CMS, hết hạn sau 30 phút không dùng)."),
                 ("duty_shifts", "CU", "Bật trực → mở ca trực (1 ca mở / nhân viên); tắt → endedAt, endedReason MANUAL."),
                 ("incident_cases", "R", "Đếm ca mình đang giữ (handlerId, isOpen) trước khi cho tắt trực.")],
             sql=[("Đọc tài khoản và ghi nhận đăng nhập sai",
                   """db.cms_users.findOne({ email: email.toLowerCase(), status: "ACTIVE" })
db.cms_users.updateOne({ _id },
  { $inc: { failedLoginCount: 1 },
    $set: { tempLockedUntil: count + 1 >= CFG22 ? now + CFG23 : null } })"""),
                  ("Tạo phiên CMS",
                   """db.refresh_tokens.insertOne({ ownerType: "CMS", ownerId: cmsUserId,
  tokenHash: sha256(refreshToken), lastUsedAt: now, expiresAt: now + 30min })"""),
                  ("Bật / tắt Đang trực (PUT /admin/me/duty)",
                   """db.incident_cases.countDocuments({ handlerId: me, isOpen: true })
db.cms_users.updateOne({ _id: me, role: "STAFF" },
  { $set: { onDuty, onDutySince: onDuty ? now : null } })
db.duty_shifts.insertOne({ cmsUserId: me, startedAt: now, casesTaken: 0 })
db.duty_shifts.updateOne({ cmsUserId: me, endedAt: null },
  { $set: { endedAt: now, endedReason: "MANUAL" } })""")]),
        dict(code="C02", ucs=[50, 41, 43], mock=M_C02,
             desc="Bảng theo dõi realtime của Nhân viên theo dõi: lưới thẻ NCT Premium (mặc định NCT mình phụ trách) với nhịp tim, SpO2, "
                  "trạng thái vòng tay, máy NCT, camera và ca đang mở. Cập nhật tại chỗ qua Socket.IO namespace /admin (vitals.tick, band.status, "
                  "elder.status, case.*); mất socket > 30 giây → refetch 10 giây/lần.",
             fields=[("Dải đầu", "Statistic", "Số NCT Premium đang theo dõi · số ca đang chờ (đỏ nếu có ESCALATED; bấm → C03) · số NCT có cảnh báo "
                      "vòng tay · trạng thái trực của mình."),
                     ("Của tôi / Tất cả Premium", "Tab", "mine=true mặc định (R-19). Empty: \"Bạn chưa được phân công NCT nào\" / \"Chưa có NCT Premium nào\"."),
                     ("Có cảnh báo · Khu vực · Tìm NCT", "Check Box, Drop-down, Text Box", "Lọc theo alert, khu vực, tên."),
                     ("Lưới ô / Bảng", "Toggle", "Đổi cách hiển thị; thứ tự: có ca mở → vượt ngưỡng → mất kết nối / không đeo / pin yếu → bình thường."),
                     ("Thẻ NCT", "Card", "Tên (★ = mình phụ trách), tuổi, khu vực; nhịp tim & SpO2 số lớn, ▲▼ + chữ cao/thấp khi ngoài ngưỡng CFG-12/13; "
                      "trạng thái vòng (CONNECTED / NOT_WORN / LOW_BATTERY / DISCONNECTED + thời điểm); máy NCT online/lần cuối; camera ONLINE/tổng; "
                      "badge ca mở (trạng thái + đồng hồ). NCT ngoài phạm vi quyền: ô chỉ số \"—\". Chạm thẻ → C05; chạm badge → C04."),
                     ("Ca mới", "Toast", "case.created → thẻ NCT đỏ + âm báo + toast \"Ca mới: {NCT} — {loại}\" kèm nút \"Nhận ca\" (như C03)."),
                     ("Bạn đang không trực", "Banner", "Hiện khi onDuty = false: sẽ không nhận âm báo ca mới.")],
             db=[("elders", "R", "NCT Premium (lọc assignedStaffId = me khi Của tôi), tuổi, khu vực."),
                 ("bands", "RU", "Trạng thái kết nối, pin; đặt liveWatchUntil khi đang xem để máy NCT gửi giá trị mới nhất mỗi 5 giây (R-10)."),
                 ("vitals_minute", "R", "Giá trị chỉ số gần nhất của từng NCT (chỉ NCT trong phạm vi CMS-H)."),
                 ("incident_cases", "R", "Ca đang mở của các NCT (badge, sắp xếp)."),
                 ("elder_devices, cameras", "R", "Máy NCT lastSeenAt; số camera ONLINE / tổng.")],
             sql=[("Danh sách NCT theo dõi (GET /admin/monitor/elders?mine=true)",
                   """db.elders.find({ plan: "PREMIUM", assignedStaffId: me,
  status: "ACTIVE" }, { fullName: 1, dateOfBirth: 1, areaId: 1 })
db.bands.find({ elderId: { $in: elderIds } }, { status: 1, connection: 1 })
db.incident_cases.find({ elderId: { $in: elderIds }, isOpen: true },
  { status: 1, createdAt: 1, handlerId: 1 })"""),
                  ("Chỉ số mới nhất mỗi NCT",
                   """db.vitals_minute.aggregate([
  { $match: { elderId: { $in: elderIds }, t: { $gte: now - 10min } } },
  { $sort: { t: -1 } },
  { $group: { _id: "$elderId", hr: { $first: "$hrAvg" },
              spo2: { $first: "$spo2Avg" }, t: { $first: "$t" } } }])"""),
                  ("Bật gửi realtime khi có người xem",
                   """db.bands.updateMany({ elderId: { $in: elderIds }, status: "PAIRED" },
  { $set: { liveWatchUntil: now + 2min } })""")]),
        dict(code="C03", ucs=[51, 55, 23], mock=M_C03,
             desc="Hàng chờ chung của mọi ca sự cố Premium. Nhân viên đang trực nhận ca (người nhận trước thắng); Admin chỉ xem (không có "
                  "nút Nhận ca, có banner leo thang); Chuyên viên dùng cùng màn ở menu \"Ca nhờ tư vấn\" (mine=true, không có tab Đang chờ).",
             fields=[("Đang chờ · Đang xử lý · Đã đóng", "Tab", "WAITING+ESCALATED · IN_PROGRESS+DISPATCHED+ON_SITE · CLOSED (lọc ngày, outcome). "
                      "GET /admin/cases?status&mine."),
                     ("Chỉ ca của tôi", "Toggle", "mine: ca của NCT mình phụ trách hoặc mình xử lý."),
                     ("Bảng ca", "Table", "Đồng hồ chờ / mở (mm:ss, chạy mỗi giây; ≥ CFG-18 chữ đậm), mã ca, NCT (+ ★ \"Của tôi\"), loại + nguồn, khu vực, "
                      "tạo lúc, trạng thái, nhân viên phụ trách / xử lý. ESCALATED → chip \"Leo thang\", luôn đứng đầu."),
                     ("Tô đỏ dòng", "Row Style", "Ca mở quá CFG-25 phút chưa đóng; tooltip \"Ca mở quá {CFG-25} phút\" (tính ở client)."),
                     ("Nhận ca", "Button", "Chỉ STAFF, disable + tooltip khi không trực. POST /admin/cases/{id}/take → toast \"Bạn đã nhận ca {mã}\" → C04. "
                      "CASE_TAKEN → toast \"Ca đã được {tên} nhận lúc {giờ}\"; NOT_ON_DUTY → modal \"Bật đang trực và nhận ca\"; CASE_CLOSED → xóa dòng."),
                     ("Mở", "Link", "Tab Đang xử lý / Đã đóng → C04 (ca người khác: chỉ xem; Admin: metadata; Chuyên viên: chế độ tư vấn)."),
                     ("Âm báo", "Label + Button", "Socket case.created → thêm dòng trên cùng, âm báo + thông báo trình duyệt; lặp mỗi 30 giây khi còn ca chờ; "
                      "\"Tắt tiếng 5 phút\"."),
                     ("{n} ca leo thang chưa có nhân viên nhận", "Banner", "Chỉ Admin, khi có ca ESCALATED (FR-55).")],
             db=[("incident_cases", "RU", "Đọc theo trạng thái / mine; nhận ca bằng cập nhật có điều kiện WAITING|ESCALATED → IN_PROGRESS (handlerId, takenAt, timeline TAKEN)."),
                 ("elders, cms_users", "R", "Tên, tuổi, khu vực NCT; tên nhân viên phụ trách / xử lý."),
                 ("jobs", "U", "Hủy CASE_ESCALATE của ca và ALARM_REPEAT của các sự kiện (ca leo thang được nhận → dừng chuông người thân — R-11)."),
                 ("duty_shifts", "U", "casesTaken + 1 cho ca trực đang mở.")],
             sql=[("Danh sách ca đang chờ",
                   """db.incident_cases.find({ status: { $in: ["WAITING", "ESCALATED"] } })
  .sort({ status: 1, createdAt: 1 })   // ESCALATED trước"""),
                  ("Nhận ca — người nhận trước thắng (POST /admin/cases/{id}/take)",
                   """db.incident_cases.findOneAndUpdate(
  { _id: caseId, status: { $in: ["WAITING", "ESCALATED"] } },
  { $set: { status: "IN_PROGRESS", handlerId: me, takenAt: now },
    $push: { timeline: { at: now, kind: "TAKEN", by, visibleToFamily: true } } },
  { new: true })   // null → 409 CASE_TAKEN / CASE_CLOSED"""),
                  ("Hủy leo thang, dừng chuông, đếm ca trực",
                   """db.jobs.updateMany({ status: "PENDING", dedupeKey: { $in:
  ["ESCALATE:" + caseId, ...eventIds.map(id => "ALARM:" + id)] } },
  { $set: { status: "CANCELLED" } })
db.duty_shifts.updateOne({ cmsUserId: me, endedAt: null },
  { $inc: { casesTaken: 1 } })""")]),
        dict(code="C04", ucs=[52, 53, 54, 16, 61, 72], mock=M_C04,
             desc="Màn xử lý một ca sự cố, bố cục 3 cột: NCT & liên lạc · Sự cố (ảnh/clip, chỉ số, camera trực tiếp) · Tiến trình & hành động. "
                  "Đầu trang: mã ca, NCT, loại + nguồn, trạng thái, đồng hồ mở ca (đỏ khi > CFG-25), nhân viên xử lý. Cập nhật realtime "
                  "case.updated. Hành động chỉ dành cho STAFF đang xử lý ca; Chuyên viên ở chế độ tư vấn, Admin chỉ xem metadata.",
             fields=[("Cột trái — NCT & liên lạc",),
                     ("Thông tin NCT", "Label", "Tên, tuổi, địa chỉ + \"Mở bản đồ\", vị trí SOS (nếu có) — GET /admin/cases/{id}."),
                     ("Gọi NCT", "Link (tel:)", "SĐT NCT đầy đủ, chữ to. Gọi xong → hộp ghi cuộc gọi (Nghe máy / Không nghe máy) → "
                      "POST /admin/cases/{id}/notes {kind: CALL, text, callResult}."),
                     ("Người thân", "List", "Tên, SĐT đầy đủ + Gọi (familyContacts)."),
                     ("Thẻ y tế khẩn cấp", "Card", "Dị ứng (đỏ, đầu thẻ), nhóm máu, bệnh nền, thuốc đang dùng (chữ tự do) + link \"Hồ sơ sức khỏe đầy đủ\" "
                      "→ C05 tab mới (GET /admin/elders/{id}/overview, CMS-H)."),
                     ("Cột giữa — Sự cố",),
                     ("Thông tin sự kiện", "Label + Image", "Nguồn (đã gộp), thời điểm phát hiện, hết đếm ngược, ảnh/clip ngã camera (GET /files/{fileId} — ghi nhật ký)."),
                     ("Chỉ số quanh sự cố", "Chart", "Nhịp tim & SpO2 ±30 phút + giá trị hiện tại realtime (vitals.tick) — GET /admin/elders/{id}/vitals."),
                     ("Xem camera trực tiếp", "Button + Video", "Chỉ hiện khi ca chưa CLOSED và có camera ONLINE; POST /admin/cases/{id}/live-sessions → "
                      "trình phát trong modal + dòng \"Lượt xem được ghi nhật ký…\". LIVE_VIEW_NO_OPEN_CASE → toast, ẩn nút."),
                     ("Cột phải — Tiến trình & hành động",),
                     ("Dòng thời gian ca", "Timeline", "Mốc hệ thống, ghi chú, tư vấn CV, điều đội; ghi chú người thân thấy có biểu tượng con mắt."),
                     ("Ô ghi chú + Chỉ nội bộ", "Text Area (1–1000), Check Box", "Mẫu nhanh (\"Đã gọi NCT — không nghe máy\"…) → \"Thêm\" → "
                      "POST /admin/cases/{id}/notes {kind: NOTE, text, visibleToFamily}; ghi chú không nội bộ hiện cho người thân ở F16."),
                     ("Nhờ chuyên viên", "Button → Modal", "Chọn chuyên viên (mặc định CV phụ trách) + câu hỏi → POST /admin/cases/{id}/consult; mốc \"Đã nhờ {CV}\"."),
                     ("Điều đội hiện trường", "Button → Modal", "Đội RESPONSE (cùng khu vực đứng đầu; tên, SĐT gọi) → NV gọi đội → chọn đội + ghi chú → "
                      "\"Xác nhận đã điều\" → POST /admin/cases/{id}/dispatches; ca → DISPATCHED, người thân thấy \"Người hỗ trợ đang đến\"."),
                     ("Thẻ lượt điều đội", "Button group", "Đang đến (EN_ROUTE) → Đã đến (ARRIVED, ca → ON_SITE) → Xong (DONE) · Hủy điều (CANCELLED, lý do "
                      "bắt buộc) → PATCH /admin/dispatches/{id}."),
                     ("Tạo lượt chăm sóc tại nhà", "Button → Modal", "Dịch vụ, ngày, buổi, ghi chú → POST /admin/elders/{id}/home-visits "
                      "(origin CENTER, centerReason INCIDENT, caseId; không trừ lượt)."),
                     ("ĐÓNG CA", "Button → Modal", "Kết quả (radio 6 giá trị FALSE_ALARM · SUPPORTED_REMOTE · SUPPORTED_ON_SITE · HOSPITAL_TRANSFER · "
                      "CALLED_115 · OTHER) + lý do chi tiết (CASE_OUTCOME, tùy chọn — R-14) + tóm tắt closeNote (10–1000) + tick \"Tạo lượt chăm sóc "
                      "theo dõi\" → POST /admin/cases/{id}/close. Còn điều đội chưa DONE/CANCELLED → cảnh báo trong modal."),
                     ("Chế độ khác",),
                     ("Chế độ tư vấn (Chuyên viên)", "—", "Thấy cột trái, giữa (không có camera trực tiếp — R-15), dòng thời gian + ô \"Tư vấn\" (1–2000) → "
                      "POST /admin/cases/{id}/advice; có \"Tạo lượt chăm sóc\". Không Nhận ca / Điều đội / Đóng ca."),
                     ("Chế độ chỉ xem (Admin)", "—", "Đầu trang, bước trạng thái, mốc thời gian, tên NV, đội đã điều, outcome; không có dữ liệu sức khỏe, "
                      "chỉ số, ảnh/clip, camera, nội dung ghi chú.")],
             db=[("incident_cases", "RU", "Đọc ca; $push timeline (CALL, NOTE, CONSULT_REQUESTED, ADVICE, DISPATCH, LIVE_VIEW, CLOSED); đổi status; đóng ca."),
                 ("elders, elder_links, users, health_profiles", "R", "Thông tin NCT, người thân để gọi, thẻ y tế khẩn cấp (CMS-H)."),
                 ("events, files, vitals_minute", "R", "Sự kiện của ca, ảnh/clip, chỉ số ±30 phút."),
                 ("dispatches", "CRU", "Tạo lượt điều đội (ảnh chụp tên/SĐT đội), cập nhật mốc CALLED → EN_ROUTE → ARRIVED → DONE | CANCELLED."),
                 ("field_teams, catalog_items", "R", "Đội RESPONSE đang hoạt động; lý do chi tiết CASE_OUTCOME."),
                 ("live_sessions, home_visits, access_logs", "C", "Phiên xem camera (reason CASE, caseId); lượt chăm sóc CENTER; nhật ký xem dữ liệu.")],
             sql=[("Thêm ghi chú tiến trình (POST /admin/cases/{id}/notes)",
                   """db.incident_cases.updateOne({ _id: caseId, handlerId: me, isOpen: true },
  { $push: { timeline: { at: now, kind: "NOTE", by, text,
             visibleToFamily } } })"""),
                  ("Điều đội hiện trường (POST /admin/cases/{id}/dispatches)",
                   """db.dispatches.insertOne({ caseId, elderId, fieldTeamId,
  team: { name, phone, type: "RESPONSE" }, status: "CALLED",
  calledAt: now, note, createdBy: me })
db.incident_cases.updateOne({ _id: caseId, isOpen: true },
  { $set: { status: "DISPATCHED" },
    $push: { timeline: { at: now, kind: "DISPATCH", refId: dispatchId,
             visibleToFamily: true } } })"""),
                  ("Đội đã đến (PATCH /admin/dispatches/{id})",
                   """db.dispatches.updateOne({ _id: dispatchId, status: { $in: ["CALLED", "EN_ROUTE"] } },
  { $set: { status: "ARRIVED", arrivedAt: now } })
db.incident_cases.updateOne({ _id: caseId }, { $set: { status: "ON_SITE" } })"""),
                  ("Đóng ca (POST /admin/cases/{id}/close)",
                   """db.incident_cases.findOneAndUpdate({ _id: caseId, handlerId: me, isOpen: true },
  { $set: { status: "CLOSED", isOpen: false, outcome, outcomeDetailId,
            closeNote, closedAt: now, closedBy: { type: "CMS", id: me } } })
db.events.updateMany({ caseId }, { $set: { outcome } })"""),
                  ("Xem camera trực tiếp khi ca mở",
                   """db.live_sessions.insertOne({ cameraId, elderId, viewerType: "CMS",
  viewerId: me, reason: "CASE", caseId, tokenHash, expiresAt: now + 5min })
db.access_logs.insertOne({ at: now, actor: { type: "CMS", id: me,
  role: "STAFF" }, action: "LIVE_VIEW", elderId, caseId, channel: "CMS" })""")]),
    ]),
    ("Sức khỏe & chăm sóc tại nhà", [
        dict(code="C05", ucs=[60, 41, 23, 62, 72], mock=M_C05,
             desc="Hồ sơ một NCT Premium cho Nhân viên và Chuyên viên phụ trách (hoặc đang xử lý / được nhờ tư vấn trong ca mở). Vào từ C02, "
                  "C04 (thẻ y tế) hoặc tab \"NCT phụ trách\" của Chuyên viên ở C06 (R-19). Mọi lần xem dữ liệu sức khỏe được ghi nhật ký (FR-89).",
             fields=[("Đầu trang", "Label", "Tên, tuổi, giới, gói & hạn, NV/CV phụ trách, nút \"Gọi NCT\"."),
                     ("Tổng quan", "Tab", "Máy NCT (online, quyền), vòng tay (mã, trạng thái, pin), camera, người thân (SĐT đủ), ca đang mở → C04 — "
                      "GET /admin/elders/{id}/overview."),
                     ("Hồ sơ sức khỏe", "Tab", "Như F23: nhóm máu, chiều cao/cân nặng, bệnh nền, dị ứng, thuốc đang dùng (chữ tự do), tiền sử, vận động, "
                      "ghi chú khẩn cấp; dòng \"Cập nhật lần cuối bởi…\" — GET /admin/elders/{id}/health-profile."),
                     ("Sửa (chuyên viên)", "Button → Form", "Chỉ SPECIALIST; PUT /admin/elders/{id}/health-profile kèm version — sai lệch phiên bản → "
                      "VALIDATION_ERROR \"Hồ sơ vừa được người khác cập nhật\"; người thân nhận NOTI HEALTH_PROFILE_UPDATED."),
                     ("Chỉ số", "Tab (Chart)", "Biểu đồ nhịp tim, SpO2 24 giờ / 7 / 30 ngày — GET /admin/elders/{id}/vitals."),
                     ("Sự cố", "Tab (Table)", "10 sự kiện gần nhất (loại, nguồn, outcome) + ca đang mở → C04 chỉ xem."),
                     ("Báo cáo tuần", "Tab (Table)", "4 báo cáo gần nhất (trạng thái) → C06 chi tiết (CV) / chỉ xem (NV)."),
                     ("Chăm sóc tại nhà", "Tab (Table)", "Lượt sắp tới & đã qua + nút \"Tạo lượt chăm sóc\" (modal như C04) — GET /admin/home-visits?elderId, "
                      "POST /admin/elders/{id}/home-visits."),
                     ("Khối không có quyền", "Message", "FORBIDDEN → \"Bạn không phụ trách người cao tuổi này\" + \"Quay lại\"; PREMIUM_REQUIRED → \"NCT không "
                      "còn dùng gói Premium — chỉ xem được metadata ở mục Người dùng & NCT\".")],
             db=[("elders, elder_devices, bands, cameras, elder_links", "R", "Tổng quan NCT (kiểm tra quyền CMS-H: phụ trách hoặc ca mở)."),
                 ("health_profiles", "RU", "Đọc hồ sơ; chuyên viên sửa với kiểm tra version, updatedBy CMS."),
                 ("vitals_minute, vitals_hour", "R", "Biểu đồ chỉ số theo khoảng thời gian."),
                 ("events, incident_cases, weekly_reports", "R", "Sự cố gần đây, ca mở, báo cáo tuần."),
                 ("home_visits", "CR", "Danh sách lượt; tạo lượt CENTER."),
                 ("access_logs", "C", "VIEW_HEALTH_PROFILE, EDIT_HEALTH_PROFILE, VIEW_VITALS.")],
             sql=[("Kiểm tra quyền xem (CMS-H)",
                   """db.elders.findOne({ _id: elderId, plan: "PREMIUM",
  $or: [{ assignedStaffId: me }, { assignedSpecialistId: me }] })
  ?? db.incident_cases.findOne({ elderId, isOpen: true,
       $or: [{ handlerId: me }, { consultSpecialistId: me }] })"""),
                  ("Chuyên viên sửa hồ sơ sức khỏe",
                   """db.health_profiles.findOneAndUpdate({ elderId, version },
  { $set: { medical: encrypt(medical), isComplete,
            updatedBy: { type: "CMS", id: me } }, $inc: { version: 1 } },
  { new: true })   // null → VALIDATION_ERROR (sai phiên bản)"""),
                  ("Biểu đồ chỉ số 7 ngày",
                   """db.vitals_hour.find({ elderId, hour: { $gte: now - 7d } },
  { hour: 1, hrAvg: 1, hrMin: 1, hrMax: 1, spo2Avg: 1, spo2Min: 1 })
  .sort({ hour: 1 })"""),
                  ("Tạo lượt chăm sóc từ trung tâm",
                   """db.home_visits.insertOne({ elderId, origin: "CENTER", centerReason,
  serviceId, scheduledDate, slot, sessionKey: scheduledDate + ":" + slot,
  monthKey, status: "REQUESTED", paid: false, address,
  createdBy: { type: "CMS", id: me } })""")]),
        dict(code="C06", ucs=[62, 63, 72], mock=M_C06,
             desc="Chuyên viên y tế nhận xét và phát hành báo cáo sức khỏe tuần do hệ thống tự sinh (CFG-30, thứ Hai 07:00). Báo cáo chưa phát "
                  "hành sau 72 giờ sẽ tự phát hành kèm ghi chú \"Chưa có nhận xét của chuyên viên\" (R-16). Bố cục 2 cột: danh sách bên trái, "
                  "chi tiết bên phải.",
             fields=[("Danh sách",),
                     ("Chờ nhận xét · Đã phát hành · NCT phụ trách", "Tab", "DRAFT (mặc định mine=true) · PUBLISHED · bảng NCT phụ trách "
                      "(GET /admin/monitor/elders?mine=true — R-19, chạm dòng → C05)."),
                     ("Bảng báo cáo", "Table", "NCT, tuần, sinh lúc, hạn tự phát hành (sinh lúc + 72 giờ, đỏ khi < 24 giờ), số sự cố, số lần vượt ngưỡng, "
                      "chip \"Có bất thường\" (đứng đầu), trạng thái, chip \"Tự phát hành\" — GET /admin/weekly-reports?status&mine."),
                     ("Chi tiết báo cáo",),
                     ("Số liệu tự động", "Statistic + Chart", "Nhịp tim TB/min/max, SpO2 TB/min, thời gian đeo, phút vận động/ngày, sự cố, lần vượt ngưỡng, "
                      "so sánh tuần trước, biểu đồ 7 ngày; cờ gợi ý (LOW_WEAR, HR_TREND_UP…) — GET /admin/weekly-reports/{id}."),
                     ("Nhận xét*", "Text Area (10–2000)", "Bắt buộc khi phát hành; tự lưu nháp 30 giây/lần và khi rời ô — PUT /admin/weekly-reports/{id}/comment."),
                     ("Khuyến nghị", "List of Text (≤ 10 × ≤ 300)", "Thêm / xóa dòng; lưu cùng nhận xét."),
                     ("Đề xuất chăm sóc tại nhà", "Button → Modal", "Như C04 (origin CENTER, centerReason REPORT, reportId; không trừ lượt)."),
                     ("PHÁT HÀNH", "Button", "Hộp \"Người thân của {NCT} sẽ nhận báo cáo và không sửa được nữa.\" → POST /admin/weekly-reports/{id}/publish → "
                      "toast, chuyển tab Đã phát hành; người thân nhận NOTI WEEKLY_REPORT. REPORT_ALREADY_PUBLISHED → dialog, tải lại chỉ đọc; "
                      "báo cáo bị hủy do hết Premium → dialog \"Báo cáo đã bị hủy…\".")],
             db=[("weekly_reports", "RU", "Danh sách theo status + specialistId; lưu comment/recommendations (🔒); DRAFT → PUBLISHED (publishedAt, publishedBy)."),
                 ("elders", "R", "Tên NCT, phạm vi phụ trách."),
                 ("jobs", "U", "Hủy REPORT_AUTOPUBLISH khi chuyên viên phát hành."),
                 ("home_visits", "C", "Lượt chăm sóc đề xuất (CENTER, REPORT)."),
                 ("access_logs", "C", "VIEW_WEEKLY_REPORT.")],
             sql=[("Báo cáo chờ nhận xét của tôi",
                   """db.weekly_reports.find({ status: "DRAFT", specialistId: me })
  .sort({ generatedAt: 1 })"""),
                  ("Lưu nhận xét (PUT /admin/weekly-reports/{id}/comment)",
                   """db.weekly_reports.updateOne({ _id: reportId, status: "DRAFT",
  specialistId: me },
  { $set: { comment: encrypt(comment), recommendations,
            commentedAt: now, commentedBy: me } })"""),
                  ("Phát hành báo cáo (POST /admin/weekly-reports/{id}/publish)",
                   """db.weekly_reports.findOneAndUpdate({ _id: reportId, status: "DRAFT",
  comment: { $ne: null } },
  { $set: { status: "PUBLISHED", publishedAt: now, publishedBy: me,
            autoPublished: false } })   // null → REPORT_ALREADY_PUBLISHED
db.jobs.updateOne({ dedupeKey: "REPORT_AUTOPUBLISH:" + reportId,
  status: "PENDING" }, { $set: { status: "CANCELLED" } })""")]),
        dict(code="C07", ucs=[71, 72], mock=M_C07,
             desc="Nhân viên theo dõi xếp lịch các lượt chăm sóc tại nhà (người thân đặt hoặc trung tâm tạo), chọn người đi từ đội CARE, "
                  "theo dõi thực hiện, hoàn tất hoặc hủy. Hai chế độ xem: Lịch tuần (cột ngày × buổi) và Danh sách. Hình dưới: modal Xếp lịch.",
             fields=[("Lịch tuần / Danh sách", "Toggle", "Lịch tuần: thẻ lượt màu theo trạng thái; Danh sách: bảng."),
                     ("Bộ lọc", "Drop-down, Date Range", "Trạng thái, khoảng ngày, khu vực, nguồn (FAMILY/CENTER), trả phí — "
                      "GET /admin/home-visits?status&from&to&elderId&mine."),
                     ("Bảng lượt", "Table", "Ngày, buổi, giờ hẹn, NCT, địa chỉ, dịch vụ, nguồn, chip \"Trả phí\", người đi, trạng thái. REQUESTED còn < 24 giờ "
                      "chưa xếp → tô vàng. Empty: \"Không có lượt chăm sóc trong khoảng này.\""),
                     ("Xếp lịch (REQUESTED)", "Button → Modal", "Giờ hẹn trong buổi, người đi (đội CARE lọc khu vực; tên, SĐT gọi — NV gọi xác nhận trước), "
                      "ghi chú → PATCH /admin/home-visits/{id} {status: SCHEDULED}."),
                     ("Đổi người / giờ · Bắt đầu (SCHEDULED)", "Link", "Đổi → như Xếp lịch; Bắt đầu → IN_PROGRESS."),
                     ("Hoàn tất (IN_PROGRESS)", "Link → Modal", "Kết quả (bắt buộc), ghi chú tình trạng NCT, tick \"Cần chuyên viên xem\" → COMPLETED."),
                     ("Hủy", "Link → Modal", "Loại lý do (trung tâm không sắp xếp được / sự cố từ trung tâm → không tính lượt, lượt trả phí chờ hoàn tiền · "
                      "người thân hủy muộn / NCT vắng nhà → tính lượt, không hoàn) + lý do 5–500 → CANCELLED. Lượt trả phí được hoàn → dòng "
                      "\"Lượt đã thanh toán — Admin sẽ hoàn tiền ngoài hệ thống\"."),
                     ("Thông báo người thân", "—", "Mỗi thay đổi → NOTI VISIT_SCHEDULED / VISIT_COMPLETED / VISIT_CANCELLED.")],
             db=[("home_visits", "RU", "Lọc theo trạng thái/khoảng ngày; xếp lịch (scheduledAt, fieldTeamId, scheduledBy); startedAt; result 🔒; "
                                       "hủy ($unset sessionKey; $unset quotaSlot khi không tính lượt)."),
                 ("field_teams", "R", "Đội CARE đang hoạt động theo khu vực."),
                 ("elders", "R", "Tên, địa chỉ, khu vực NCT."),
                 ("payments", "U", "Lượt trả phí hủy do trung tâm → refundDue = true để Admin hoàn (C09).")],
             sql=[("Danh sách lượt trong tuần",
                   """db.home_visits.find({ scheduledDate: { $gte: from, $lte: to },
  status: { $in: statuses } }).sort({ scheduledDate: 1, slot: 1 })"""),
                  ("Xếp lịch (PATCH /admin/home-visits/{id})",
                   """db.home_visits.updateOne({ _id: visitId, status: "REQUESTED" },
  { $set: { status: "SCHEDULED", scheduledAt, fieldTeamId,
            scheduledBy: me } })"""),
                  ("Hủy do trung tâm (không tính lượt, chờ hoàn tiền)",
                   """db.home_visits.updateOne({ _id: visitId,
  status: { $in: ["REQUESTED", "SCHEDULED", "IN_PROGRESS"] } },
  { $set: { status: "CANCELLED", cancelledAt: now, cancelCategory: "CENTER",
            cancelReason, cancelledBy: { type: "CMS", id: me } },
    $unset: { sessionKey: "", quotaSlot: "" } })
db.payments.updateOne({ _id: paymentId, status: "PAID" },
  { $set: { refundDue: true } })""")]),
    ]),
    ("Người dùng, gói cước & thiết bị", [
        dict(code="C08", ucs=[81, 3], mock=M_C08,
             desc="Admin quản lý tài khoản người thân và hồ sơ NCT ở mức metadata (không có dữ liệu sức khỏe, chỉ số, ảnh/clip). Hai tab: "
                  "Người thân và Hồ sơ NCT; chạm tên NCT mở trang chi tiết với các thao tác gỡ máy, gỡ liên kết, phân công, cấp vòng tay.",
             fields=[("Tab Người thân",),
                     ("Bảng người thân", "Table", "Họ tên, SĐT che, trạng thái, số NCT theo dõi, ngày tạo, đăng nhập cuối; tìm theo tên / SĐT đầy đủ — GET /admin/users."),
                     ("Khóa / Mở khóa", "Link → Modal", "Lý do 5–500 → PATCH /admin/users/{id}; khóa thu hồi mọi phiên."),
                     ("Đặt lại mật khẩu", "Link → Modal", "Cảnh báo \"Hãy gọi điện xác minh người yêu cầu trước khi đặt lại\" + tick \"Đã xác minh\" → "
                      "POST /admin/users/{id}/reset-password → modal hiện mật khẩu tạm 1 lần + \"Sao chép\"."),
                     ("Tab Hồ sơ NCT",),
                     ("Bảng hồ sơ NCT", "Table", "Họ tên, tuổi, trạng thái hồ sơ, gói & hạn, máy NCT (đã gắn / hoạt động cuối), vòng tay (mã / trạng thái), "
                      "số camera, số người thân, NV/CV phụ trách — GET /admin/elders."),
                     ("Bộ lọc", "Drop-down", "Gói, trạng thái, \"Premium chưa có vòng\", \"Premium chưa phân công\"."),
                     ("Chi tiết NCT (metadata)",),
                     ("Gỡ điện thoại NCT", "Button", "Hộp \"Điện thoại của {NCT} sẽ về màn hình chờ gắn, người thân phải gắn lại.\" → DELETE /admin/elders/{id}/device."),
                     ("Gỡ liên kết", "Link → Modal", "Mỗi người thân, lý do bắt buộc → DELETE /admin/elders/{id}/members/{userId}; LAST_RELATIVE → thông báo trong modal."),
                     ("Phân công", "Button", "Premium: như C12 tab Phân công → PUT /admin/elders/{id}/assignment."),
                     ("Cấp vòng tay", "Button", "Premium chưa có vòng → C10 với bộ lọc NCT.")],
             db=[("users", "RU", "Danh sách; khóa (status LOCKED, lockReason); đặt lại mật khẩu (passwordHash, mustChangePassword)."),
                 ("refresh_tokens", "U", "Thu hồi mọi phiên khi khóa / đặt lại mật khẩu."),
                 ("elders, elder_devices, bands, cameras, assignments", "R", "Metadata hồ sơ NCT."),
                 ("elder_devices, elders", "U", "Gỡ máy: REVOKED (revokedBy ADMIN), hồ sơ → CHO_GHEP, push DEVICE_REVOKED."),
                 ("elder_links", "U", "Gỡ liên kết: REVOKED."),
                 ("access_logs", "C", "ADMIN_LOCK_USER, ADMIN_RESET_PASSWORD, ADMIN_REVOKE_DEVICE, ADMIN_REVOKE_LINK.")],
             sql=[("Khóa tài khoản người thân",
                   """db.users.updateOne({ _id: userId, status: "ACTIVE" },
  { $set: { status: "LOCKED", lockReason: reason } })
db.refresh_tokens.updateMany({ ownerType: "USER", ownerId: userId,
  revokedAt: null }, { $set: { revokedAt: now } })"""),
                  ("Đặt lại mật khẩu",
                   """db.users.updateOne({ _id: userId },
  { $set: { passwordHash: argon2(tempPassword), mustChangePassword: true,
            failedLoginCount: 0, tempLockedUntil: null } })"""),
                  ("Admin gỡ điện thoại NCT",
                   """db.elder_devices.updateOne({ elderId, status: "ACTIVE" },
  { $set: { status: "REVOKED", revokedAt: now,
            revokedBy: { type: "ADMIN", id: me } } })
db.elders.updateOne({ _id: elderId }, { $set: { status: "CHO_GHEP" } })""")]),
        dict(code="C09", ucs=[83, 33, 32], mock=M_C09,
             desc="Admin quản lý gói cước Premium (1 / 6 / 12 tháng, giá), tra cứu giao dịch VNPay / MoMo và các giai đoạn đăng ký gói. "
                  "Không có nút kích hoạt Premium thủ công — chỉ IPN hợp lệ mới mở khóa (D-25). Hình dưới: tab Giao dịch.",
             fields=[("Tab Gói cước",),
                     ("Bảng gói", "Table", "Tên, thời hạn, giá, trạng thái Mở bán / Ngừng bán, cập nhật lúc — GET /admin/plans. Không có xóa."),
                     ("Thêm gói / Sửa", "Link → Modal", "Tên, số tháng ∈ {1, 6, 12}, giá ₫ (1.000–100.000.000), mô tả, trạng thái → POST /admin/plans / "
                      "PATCH /admin/plans/{id}. Dòng \"Đổi giá chỉ áp dụng cho đơn tạo sau khi lưu\"; ≤ 1 gói đang bán mỗi thời hạn."),
                     ("Tab Giao dịch",),
                     ("Bộ lọc", "Date Range, Drop-down", "Khoảng ngày, cổng (VNPAY/MOMO), mục đích (SUBSCRIPTION/EXTRA_VISIT), trạng thái, hoàn tiền."),
                     ("Bảng giao dịch", "Table", "Mã GD, mã GD cổng, thời điểm tạo / xác nhận, NCT, người thanh toán, mục đích, số tiền, cổng, trạng thái, "
                      "refundStatus — GET /admin/payments; dòng tổng tiền PAID theo bộ lọc."),
                     ("Đánh dấu đã hoàn", "Link → Modal", "Chỉ ở giao dịch PAID mục đích EXTRA_VISIT có lượt CANCELLED và refundStatus = NONE → số tiền đã hoàn, "
                      "kênh hoàn, ghi chú bắt buộc → POST /admin/payments/{id}/refund-mark → chip \"Đã hoàn\" (D-38)."),
                     ("Tab Đăng ký gói",),
                     ("Bảng đăng ký", "Table", "NCT, gói, từ — đến, ACTIVE/EXPIRED, số ngày còn lại, nguồn giao dịch; lọc \"Sắp hết hạn ≤ 7 ngày\", "
                      "\"Đã hết hạn — chưa thu hồi vòng\" (link → C10) — GET /admin/subscriptions.")],
             db=[("plans", "CRU", "Danh sách, thêm, sửa gói (giá do Admin đặt, không phải CFG)."),
                 ("payments", "RU", "Tra cứu, tổng tiền PAID; đánh dấu hoàn tiền thủ công (refundStatus REFUNDED_MANUAL, refundMarkedBy/At, refundNote)."),
                 ("subscriptions, elders", "R", "Giai đoạn Premium, số ngày còn lại."),
                 ("home_visits", "R", "Kiểm tra lượt của giao dịch EXTRA_VISIT đã CANCELLED."),
                 ("access_logs", "C", "ADMIN_PLAN_UPDATE, ADMIN_REFUND_MARK.")],
             sql=[("Sửa gói cước",
                   """db.plans.updateOne({ _id: planId },
  { $set: { name, months, price, description, active } })"""),
                  ("Tổng tiền PAID theo bộ lọc",
                   """db.payments.aggregate([
  { $match: { status: "PAID", provider, purpose,
              paidAt: { $gte: from, $lte: to } } },
  { $group: { _id: null, total: { $sum: "$amount" }, count: { $sum: 1 } } }])"""),
                  ("Đánh dấu đã hoàn tiền (POST /admin/payments/{id}/refund-mark)",
                   """db.home_visits.findOne({ paymentId, status: "CANCELLED" })
db.payments.findOneAndUpdate({ _id: paymentId, status: "PAID",
  purpose: "EXTRA_VISIT", refundStatus: "NONE" },
  { $set: { refundStatus: "REFUNDED_MANUAL", refundMarkedBy: me,
            refundMarkedAt: now, refundNote: note } })""")]),
        dict(code="C10", ucs=[84, 40], mock=M_C10,
             desc="Admin quản lý kho vòng tay ElderCare (nhập kho, gán cho NCT Premium, thu hồi khi hết gói, báo hỏng) và giám sát camera ở mức "
                  "metadata (không giá trị chỉ số). Hai tab: Kho vòng tay và Camera. Hình dưới: modal Gán cho NCT.",
             fields=[("Tab Kho vòng tay",),
                     ("Dải đếm", "Statistic", "Số vòng theo trạng thái IN_STOCK, ASSIGNED, PAIRED, RECOVERED, BROKEN."),
                     ("Bảng vòng tay", "Table", "Mã thiết bị, trạng thái, NCT được gán, ngày gán / ghép / thu hồi, kết nối cuối (CONNECTED/DISCONNECTED/"
                      "NOT_WORN/LOW_BATTERY), pin; lọc trạng thái, \"NCT Premium chưa có vòng\" — GET /admin/bands."),
                     ("Nhập vòng", "Link → Modal", "Mã thiết bị (1 mã hoặc dán nhiều dòng), ghi chú → POST /admin/bands; mã trùng → lỗi theo dòng."),
                     ("Gán cho NCT", "Link → Modal", "IN_STOCK; ô tìm NCT (chỉ NCT Premium chưa có vòng) → POST /admin/bands/{id}/assign {elderId} → người thân "
                      "nhận NOTI BAND_ASSIGNED, máy NCT nhận SYNC scope=BAND. BAND_NOT_IN_STOCK, BAND_ALREADY_ASSIGNED, PREMIUM_REQUIRED → thông báo trong modal."),
                     ("Thu hồi", "Link → Modal", "ASSIGNED / PAIRED; hộp \"Vòng {mã} sẽ ngừng nhận dữ liệu của {NCT}\" + ghi chú → POST /admin/bands/{id}/recover → RECOVERED."),
                     ("Đưa lại vào kho / Báo hỏng", "Link", "RECOVERED → PATCH /admin/bands/{id} {status: IN_STOCK | BROKEN, note} (báo hỏng: lý do bắt buộc)."),
                     ("Tab Camera",),
                     ("Bảng camera", "Table", "Tên vị trí, NCT, trạng thái, khung hình cuối, sự kiện 30 ngày, tỷ lệ báo nhầm — GET /admin/cameras."),
                     ("Vô hiệu hóa / Kích hoạt lại", "Link → Modal", "Lý do bắt buộc → PATCH /admin/cameras/{id}; người thân nhận NOTI CAMERA_DISABLED.")],
             db=[("bands", "CRU", "Nhập kho; gán (elderId, assignedAt, history ASSIGN); thu hồi (elderId = null, recoveredAt, recoverDue = false); IN_STOCK/BROKEN."),
                 ("elders", "RU", "Kiểm tra NCT Premium chưa có vòng; tăng syncVersion để máy NCT tải lại."),
                 ("cameras", "RU", "Metadata camera; DISABLED + disabledReason."),
                 ("events", "R", "Số sự kiện 30 ngày, tỷ lệ báo nhầm theo camera."),
                 ("access_logs", "C", "ADMIN_BAND_ASSIGN, ADMIN_BAND_RECOVER, ADMIN_DISABLE_CAMERA.")],
             sql=[("Nhập vòng vào kho",
                   """db.bands.insertMany(codes.map(code => ({ code, status: "IN_STOCK",
  connection: { state: "DISCONNECTED" }, history: [], note })),
  { ordered: false })   // mã trùng → lỗi dòng"""),
                  ("Gán vòng cho NCT (POST /admin/bands/{id}/assign)",
                   """db.bands.findOneAndUpdate({ _id: bandId, status: "IN_STOCK" },
  { $set: { status: "ASSIGNED", elderId, assignedAt: now },
    $push: { history: { at: now, action: "ASSIGN", elderId, by } } })
db.elders.updateOne({ _id: elderId }, { $inc: { syncVersion: 1 } })"""),
                  ("Thu hồi vòng",
                   """db.bands.updateOne({ _id: bandId, status: { $in: ["ASSIGNED", "PAIRED"] } },
  { $set: { status: "RECOVERED", elderId: null, recoveredAt: now,
            recoverDue: false },
    $push: { history: { at: now, action: "RECOVER", by } } })"""),
                  ("Vô hiệu hóa camera",
                   """db.cameras.updateOne({ _id: cameraId },
  { $set: { status: "DISABLED", disabledReason: reason,
            statusChangedAt: now } })""")]),
        dict(code="C11", ucs=[85], mock=M_C11,
             desc="Admin khai báo đội hiện trường — đội xử lý sự cố (RESPONSE) và nhân viên chăm sóc tại nhà (CARE). Đội nằm ngoài hệ thống, "
                  "không đăng nhập: nhân viên theo dõi gọi điện rồi tự cập nhật trạng thái ở C04 / C07 (D-32).",
             fields=[("Bảng đội", "Table", "Tên đội/người, SĐT, loại (Xử lý sự cố / Chăm sóc tại nhà), khu vực, trạng thái Hoạt động/Ngừng, "
                      "số lượt điều 30 ngày — GET /admin/field-teams."),
                     ("Bộ lọc", "Drop-down, Text Box", "Loại, khu vực, tên hoặc SĐT."),
                     ("Thêm / Sửa", "Link → Modal", "Tên* (duy nhất), SĐT* (V-PHONE hoặc số cố định), loại*, khu vực (chọn từ danh mục, rỗng = mọi khu vực), "
                      "ghi chú → POST /admin/field-teams / PATCH /admin/field-teams/{id}."),
                     ("Ngừng hoạt động / Kích hoạt lại", "Link", "Đổi active; không có xóa (giữ lịch sử điều đội). Đội ngừng không hiện trong danh sách chọn."),
                     ("Chú thích", "Label", "\"Đội hiện trường không đăng nhập hệ thống — nhân viên gọi điện và tự cập nhật trạng thái.\"")],
             db=[("field_teams", "CRU", "Danh sách, thêm, sửa, ngừng hoạt động (active = false)."),
                 ("catalog_items", "R", "Danh mục khu vực (AREA)."),
                 ("dispatches, home_visits", "R", "Đếm lượt điều 30 ngày theo fieldTeamId.")],
             sql=[("Thêm đội hiện trường",
                   """db.field_teams.insertOne({ name, phone, type, areaIds, note,
  active: true })   // trùng tên → lỗi dưới ô"""),
                  ("Ngừng hoạt động",
                   """db.field_teams.updateOne({ _id: teamId }, { $set: { active: false } })"""),
                  ("Số lượt điều 30 ngày",
                   """db.dispatches.aggregate([
  { $match: { calledAt: { $gte: now - 30d } } },
  { $group: { _id: "$fieldTeamId", n: { $sum: 1 } } }])""")]),
        dict(code="C12", ucs=[80, 82, 3], mock=M_C12,
             desc="Admin tạo và quản lý tài khoản nhân sự CMS (1 tài khoản = 1 vai trò, không đổi vai trò sau khi tạo) và phân công mỗi NCT "
                  "Premium 1 nhân viên + 1 chuyên viên phụ trách (D-33). Hai tab: Nhân sự và Phân công (hình dưới).",
             fields=[("Tab Nhân sự",),
                     ("Bảng nhân sự", "Table", "Email, họ tên, vai trò ADMIN/STAFF/SPECIALIST, trạng thái, đang trực (STAFF), số NCT phụ trách, hoạt động cuối "
                      "— GET /admin/cms-users."),
                     ("Thêm nhân sự", "Link → Modal", "Email*, họ tên*, SĐT*, vai trò* → POST /admin/cms-users → modal 1 lần: mật khẩu tạm + mã QR TOTP. "
                      "Email trùng → lỗi dưới ô."),
                     ("Sửa · Khóa / Mở khóa", "Link → Modal", "Sửa họ tên, SĐT → PATCH /admin/cms-users/{id}; dòng của chính mình: Khóa disable. Khóa NV/CV "
                      "đang phụ trách → cảnh báo \"{n} NCT sẽ cần phân công lại\". LAST_ADMIN, STAFF_HAS_OPEN_CASES → thông báo trong modal."),
                     ("Đặt lại mật khẩu", "Link", "POST /admin/cms-users/{id}/reset-password → mật khẩu tạm 1 lần."),
                     ("Tab Phân công",),
                     ("Bảng phân công", "Table", "NCT Premium: tên, khu vực, hạn gói, NV phụ trách, CV phụ trách; lọc \"Chưa phân công\", theo NV/CV."),
                     ("NV phụ trách / CV phụ trách", "Drop-down (có tìm)", "Chỉ tài khoản ACTIVE đúng vai trò, hiện số NCT đang phụ trách → hộp \"Thay {cũ} bằng "
                      "{mới}?\" → PUT /admin/elders/{id}/assignment {staffId, specialistId}; người thân nhận NOTI ASSIGNMENT_CHANGED."),
                     ("Khối lượng", "Table", "Mỗi NV/CV — số NCT phụ trách.")],
             db=[("cms_users", "CRU", "Tạo (passwordHash tạm, totpSecret 🔒, mustChangePassword); sửa; khóa/mở; đặt lại mật khẩu."),
                 ("refresh_tokens", "U", "Thu hồi phiên khi khóa / đặt lại."),
                 ("incident_cases", "R", "Kiểm tra STAFF_HAS_OPEN_CASES (R-17)."),
                 ("assignments", "CRU", "Kết thúc bản ACTIVE (REPLACED) + tạo bản mới trong 1 transaction."),
                 ("elders", "RU", "Danh sách NCT Premium; cập nhật assignedStaffId / assignedSpecialistId."),
                 ("access_logs", "C", "ADMIN_CMS_USER_CREATE, ADMIN_CMS_USER_UPDATE, ADMIN_ASSIGN.")],
             sql=[("Tạo tài khoản nhân sự",
                   """db.cms_users.insertOne({ email: email.toLowerCase(), fullName, phone,
  role, status: "ACTIVE", onDuty: false, mustChangePassword: true,
  passwordHash: argon2(tempPassword), totpSecret: encrypt(secret),
  failedLoginCount: 0, createdBy: me })"""),
                  ("Kiểm tra trước khi khóa",
                   """db.cms_users.countDocuments({ role: "ADMIN", status: "ACTIVE" })
db.incident_cases.countDocuments({ handlerId: userId, isOpen: true })
db.assignments.find({ status: "ACTIVE",
  $or: [{ staffId: userId }, { specialistId: userId }] })"""),
                  ("Đổi phân công (PUT /admin/elders/{id}/assignment — transaction)",
                   """db.assignments.updateOne({ elderId, status: "ACTIVE" },
  { $set: { status: "ENDED", endedAt: now, endedReason: "REPLACED" } })
db.assignments.insertOne({ elderId, staffId, specialistId, status: "ACTIVE",
  assignedAt: now, assignedBy: me })
db.elders.updateOne({ _id: elderId, plan: "PREMIUM" },
  { $set: { assignedStaffId: staffId, assignedSpecialistId: specialistId } })""")]),
    ]),
    ("Danh mục, cấu hình, báo cáo & nhật ký", [
        dict(code="C13", ucs=[86], mock=M_C13,
             desc="Admin quản lý các danh mục dùng chung: dịch vụ chăm sóc (kèm giá 1 lượt trả thêm), lý do chi tiết kết quả ca, khu vực, bệnh nền. "
                  "Không có xóa — chỉ ẩn/hiện.",
             fields=[("Dịch vụ chăm sóc · Kết quả ca · Khu vực · Bệnh nền", "Tab", "CARE_SERVICE · CASE_OUTCOME · AREA · CHRONIC_DISEASE — GET /admin/catalog."),
                     ("Bảng danh mục", "Table", "Cột theo loại: dịch vụ (tên, mô tả, thời lượng, giá 1 lượt thêm ₫, trạng thái); kết quả ca (tên, mã outcome); "
                      "khu vực (tên, phạm vi); bệnh nền (tên)."),
                     ("Thêm / Sửa", "Link → Modal", "Theo loại: tên 2–100 (kết quả ca 2–50) + chọn 1 trong 6 mã outcome cố định (không thêm/xóa mã — R-14); "
                      "dịch vụ: giá, thời lượng, mô tả → POST /admin/catalog / PATCH /admin/catalog/{id}. CATALOG_EXISTS → lỗi dưới ô tên."),
                     ("Ẩn / Hiện", "Link", "PATCH /admin/catalog/{id} {hidden}; mục ẩn không hiện trong danh sách chọn ở app và CMS.")],
             db=[("catalog_items", "CRU", "Danh sách theo kind; thêm; sửa; ẩn/hiện (unique (kind, name) collation vi).")],
             sql=[("Danh sách dịch vụ chăm sóc",
                   """db.catalog_items.find({ kind: "CARE_SERVICE" }).sort({ sort: 1, name: 1 })"""),
                  ("Thêm dịch vụ chăm sóc",
                   """db.catalog_items.insertOne({ kind: "CARE_SERVICE", name,
  extra: { price, durationMin, description }, hidden: false, sort })"""),
                  ("Ẩn mục danh mục",
                   """db.catalog_items.updateOne({ _id: itemId }, { $set: { hidden: true } })""")]),
        dict(code="C14", ucs=[87], mock=M_C14,
             desc="Admin xem và sửa 31 tham số cấu hình CFG-01..CFG-31, nhóm theo: Phát hiện & báo động · Ngưỡng chỉ số & vòng tay · Trung tâm · "
                  "Gói & thanh toán · Tài khoản & bảo mật · Chăm sóc & báo cáo. Mọi thay đổi bắt buộc ghi lý do và lưu lịch sử. Hình dưới: modal Sửa.",
             fields=[("Bảng tham số", "Table", "Mã, ý nghĩa, giá trị hiện tại, mặc định, miền, đơn vị, cập nhật lúc / bởi — GET /admin/configs."),
                     ("Sửa", "Link → Modal", "Ô giá trị theo kiểu (số; CFG-12 hai ô min/max; CFG-19 SĐT; CFG-20 ≤ 3 mốc; CFG-30 thứ + giờ) + lý do bắt buộc + "
                      "dòng \"Áp dụng cho sự kiện/lịch phát sinh sau khi lưu; máy NCT cập nhật trong giây lát\" → PUT /admin/configs. "
                      "CONFIG_OUT_OF_RANGE → lỗi dưới ô."),
                     ("Khôi phục mặc định", "Link → Modal", "Lý do bắt buộc; gửi giá trị mặc định qua cùng API."),
                     ("Tab Lịch sử", "Table", "Thời điểm, người sửa, mã, giá trị cũ → mới, lý do — GET /admin/configs/history.")],
             db=[("configs", "RU", "Đọc / ghi giá trị theo key (cache RAM); key nhóm máy NCT dùng → push SYNC scope=CONFIG tới mọi máy NCT."),
                 ("config_history", "CR", "Ghi oldValue, newValue, reason, byCmsUserId, at; xem lịch sử."),
                 ("access_logs", "C", "ADMIN_UPDATE_CONFIG.")],
             sql=[("Đọc tham số",
                   """db.configs.find({}).sort({ key: 1 })"""),
                  ("Sửa tham số (PUT /admin/configs)",
                   """db.configs.findOneAndUpdate({ key },
  { $set: { value: newValue, updatedBy: me, updatedAt: now } })
db.config_history.insertOne({ key, oldValue, newValue, reason,
  byCmsUserId: me, at: now })"""),
                  ("Lịch sử thay đổi",
                   """db.config_history.find({ key }).sort({ at: -1 }).limit(20)""")]),
        dict(code="C15", ucs=[88], mock=M_C15,
             desc="Báo cáo thống kê tổng hợp cho Admin theo 5 loại (tab): Tổng quan & thiết bị · Sự kiện · Trung tâm · Gói & doanh thu · Chăm sóc tại nhà. "
                  "Chỉ số tổng hợp — không có danh tính người dùng hay giá trị chỉ số cá nhân. Xuất CSV UTF-8 có BOM.",
             fields=[("Từ ngày / Đến ngày", "Date Picker", "Mặc định 30 ngày gần nhất, tối đa 365 (quá → \"Khoảng thời gian tối đa 365 ngày\")."),
                     ("Xem", "Button", "GET /admin/reports?type&from&to."),
                     ("Loại báo cáo", "Tab", "OVERVIEW · INCIDENTS · CENTER · REVENUE · HOMECARE."),
                     ("Thẻ số", "Statistic", "Vd NCT Premium, ca/tuần, thời gian nhận ca trung vị, % leo thang, doanh thu PAID, lượt chăm sóc."),
                     ("Biểu đồ", "Chart", "INCIDENTS: cột chồng sự kiện theo ngày × nguồn, đường thời gian nhận ca TB/P95; các tab khác theo FSD §7."),
                     ("Bảng", "Table", "Phân bố outcome / theo nhân viên, chuyên viên / theo cổng, gói…"),
                     ("Xuất CSV", "Button", "GET /admin/reports/export?type&from&to → eldercare-baocao-<type>-<from>-<to>.csv; mỗi lần xuất ghi EXPORT_REPORT.")],
             db=[("users, elders, elder_devices, cameras, bands, cms_users", "R", "OVERVIEW: đếm theo gói, trạng thái, vai trò."),
                 ("events, incident_cases, dispatches", "R", "INCIDENTS: theo loại × nguồn, outcome, tỷ lệ báo nhầm, thời gian nhận/xử lý, tỷ lệ leo thang, thời gian đội tới."),
                 ("duty_shifts, weekly_reports", "R", "CENTER: ca trực, số ca nhận theo NV; báo cáo phát hành, độ trễ theo CV."),
                 ("payments, subscriptions, home_visits", "R", "REVENUE, HOMECARE."),
                 ("access_logs", "C", "EXPORT_REPORT.")],
             sql=[("Sự kiện theo ngày × nguồn (INCIDENTS)",
                   """db.events.aggregate([
  { $match: { detectedAt: { $gte: from, $lte: to } } },
  { $unwind: "$sources" },
  { $group: { _id: { d: { $dateToString: { format: "%Y-%m-%d",
      date: "$detectedAt", timezone: "+07:00" } }, src: "$sources.source" },
      n: { $sum: 1 } } }])"""),
                  ("Thời gian nhận ca và tỷ lệ leo thang",
                   """db.incident_cases.aggregate([
  { $match: { createdAt: { $gte: from, $lte: to } } },
  { $group: { _id: null, n: { $sum: 1 },
      takeMs: { $avg: { $subtract: ["$takenAt", "$createdAt"] } },
      escalated: { $sum: { $cond: [{ $ne: ["$escalatedAt", null] }, 1, 0] } } } }])"""),
                  ("Doanh thu theo mục đích và cổng (REVENUE)",
                   """db.payments.aggregate([
  { $match: { status: "PAID", paidAt: { $gte: from, $lte: to } } },
  { $group: { _id: { purpose: "$purpose", provider: "$provider" },
              total: { $sum: "$amount" } } }])""")]),
        dict(code="C16", ucs=[89], mock=M_C16,
             desc="Admin tra cứu nhật ký truy cập dữ liệu (FR-89): ai xem/sửa dữ liệu sức khỏe, chỉ số, ảnh/clip, camera trực tiếp của NCT nào, "
                  "trong ca sự cố nào; và các thao tác quản trị. Chỉ xem — không sửa/xóa; lưu CFG-26 tháng.",
             fields=[("Bộ lọc", "Text Box, Drop-down, Date Range", "NCT, người thực hiện, vai trò (Người thân / NV / CV / Admin), hành động (xem hồ sơ sức khỏe, "
                      "xem chỉ số, xem ảnh/clip, xem camera trực tiếp, sửa hồ sơ, xuất báo cáo, đặt lại mật khẩu…), khoảng ngày."),
                     ("Tìm kiếm", "Button", "GET /admin/access-logs."),
                     ("Bảng nhật ký", "Table", "Thời điểm, người thực hiện + vai trò, hành động, NCT, loại dữ liệu, ca sự cố liên quan (lượt xem camera của NV — "
                      "D-36), kênh APP/CMS, IP. Người dùng đã xóa hiển thị ẩn danh."),
                     ("Phân trang", "Pager", "20 dòng / trang, mới nhất trước.")],
             db=[("access_logs", "R", "Lọc theo elderId, actor, action, khoảng thời gian (chỉ mục (elderId, at), (actor.id, at))."),
                 ("users, cms_users, elders, incident_cases", "R", "Hiển thị tên người thực hiện, tên NCT, mã ca.")],
             sql=[("Tra cứu nhật ký",
                   """db.access_logs.find({ elderId, "actor.role": role, action,
  at: { $gte: from, $lte: to } }).sort({ at: -1 }).skip(page * 20).limit(20)"""),
                  ("Tên người thực hiện",
                   """db.cms_users.find({ _id: { $in: cmsIds } }, { fullName: 1, role: 1 })
db.users.find({ _id: { $in: userIds } }, { fullName: 1 })""")]),
    ]),
]


# =====================================================================================
# Dựng docx
# =====================================================================================
def _keep_head(t):
    """Dòng tiêu đề bảng lặp lại khi sang trang và không bị bỏ lại một mình cuối trang."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    trPr = t.rows[0]._tr.get_or_add_trPr()
    for tag in ("w:tblHeader", "w:cantSplit"):
        e = OxmlElement(tag); trPr.append(e)
    for c in t.rows[0].cells:
        for p in c.paragraphs: p.paragraph_format.keep_with_next = True


def write_screen(doc, letter, s, mobile):
    png = f"{MOCK}/{s['code']}.png"
    K.H(doc, f"{letter}. {s['code']} {SCR[s['code']]}", 4)
    K.P(doc, s["desc"])
    K.P(doc, "Related use cases:")
    K.bullets(doc, [uc(n) for n in s["ucs"]])
    K.H(doc, "UI Design", 5)
    w = s.get("wcm", 7 if mobile else 16)
    im = Image.open(png); max_h = 19.0  # cm
    if im.height / im.width * w > max_h: w = max_h * im.width / im.height
    K.image(doc, png, width_cm=round(w, 2))
    rows, groups = [], []
    for f in s["fields"]:
        if len(f) == 1: groups.append(len(rows)); rows.append([f[0]])
        else: rows.append(list(f))
    _keep_head(K.table(doc, ["Field Name", "Field Type", "Description"], rows, widths_cm=[4.2, 3.0, 8.8], group_rows=groups))
    K.H(doc, "Database Access", 5)
    _keep_head(K.table(doc, ["Table", "CRUD", "Description"], [list(r) for r in s["db"]], widths_cm=[4.2, 1.6, 10.2]))
    K.P(doc, "SQL Commands:")
    for i, (t, q) in enumerate(s["sql"], 1):
        K.P(doc, f"{i}/ {t}")
        K.code(doc, q)
        K.P(doc, "")


def write_feature(doc, num, title, groups, mobile):
    K.H(doc, f"{num}. {title}", 2)
    for gi, (gname, screens) in enumerate(groups, 1):
        K.H(doc, f"{num}.{gi} {gname}", 3)
        for si, s in enumerate(screens):
            write_screen(doc, "abcdefghij"[si], s, mobile)


def all_screens():
    for groups, mob in ((ELDER, True), (CMS_SECTIONS, False)):
        for _, ss in groups:
            for s in ss: yield s, mob


def main(make_mock=True):
    os.makedirs(MOCK, exist_ok=True); os.makedirs(PARTS, exist_ok=True)
    codes = [s["code"] for s, _ in all_screens()]
    assert codes == [f"E{i:02d}" for i in range(1, 8)] + [f"C{i:02d}" for i in range(1, 17)], codes
    for s, _ in all_screens():
        for n in s["ucs"]: assert n in UC, (s["code"], n)
        for _, q in s["sql"]:
            for ln in q.split("\n"): assert len(ln) <= 86, (s["code"], len(ln), ln)
    # dọn đầu ra phạm vi cũ thuộc phần của script này
    old = [f"{MOCK}/D{i:02d}.png" for i in range(1, 11)] + [f"{MOCK}/E08.png", f"{MOCK}/E09.png", f"{PARTS}/rds_3_doctor_cms.docx"]
    for p in old:
        if os.path.exists(p): os.remove(p); print("xóa", p)
    if make_mock:
        for s, _ in all_screens():
            s["mock"](f"{MOCK}/{s['code']}.png"); print("mockup", s["code"])
    d = K.open_template(TPL); K.clear_body(d)
    K.H(d, "III. Design Specifications", 1)
    write_feature(d, 1, "Chế độ người cao tuổi (App ElderCare)", ELDER, True)
    d.save(f"{PARTS}/rds_3_elder.docx")
    d = K.open_template(TPL); K.clear_body(d)
    write_feature(d, 3, "Web CMS", CMS_SECTIONS, False)
    d.save(f"{PARTS}/rds_3_cms.docx")
    print("ok", len(codes), "màn")


if __name__ == "__main__":
    main(make_mock="--no-mock" not in sys.argv)
