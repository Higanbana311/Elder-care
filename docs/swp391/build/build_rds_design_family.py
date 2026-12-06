# -*- coding: utf-8 -*-
"""RDS — III. Design Specifications — 2. Chế độ người thân (F01–F29), phạm vi CR-02 / FSD v1.0 §5, design.md §4.2.
Tạo mockup docs/swp391/mockups/F01..F29.png và fragment docs/swp391/parts/rds_3_family.docx.
Chạy: python -I -X utf8 docs/swp391/build/build_rds_design_family.py   (thêm --no-mock để bỏ qua bước chụp mockup)
"""
import sys; sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/kit")
import os, json, tempfile
import fitz
import docxkit as K
from mockkit import CSS, shot

ROOT = r"D:/duAnCaNhan/ElderCare"
MOCK = os.path.join(ROOT, "docs/swp391/mockups")
OUT = os.path.join(ROOT, "docs/swp391/parts/rds_3_family.docx")
SHARED = os.path.join(ROOT, "docs/swp391/shared")

# ---------- tên UC lấy từ dữ liệu dùng chung (UC-xx = FR-xx của SRS v1.0) ----------
UC = {u["id"]: u["name"] for u in json.load(open(os.path.join(SHARED, "usecases.json"), encoding="utf-8"))}
SCREENS = {s["code"]: s for s in json.load(open(os.path.join(SHARED, "screens.json"), encoding="utf-8"))}
COLLS = {c["name"] for c in json.load(open(os.path.join(SHARED, "collections.json"), encoding="utf-8"))}


def uc(*nums): return [f"UC-{n:02d}_{UC[f'UC-{n:02d}']}" for n in nums]


# ---------- mockup helpers ----------
STYLE = """<style>
.body label{margin:9px 0 4px;font-size:16px}
.body input,.body select{height:36px;font-size:16px}
.body textarea{height:60px;font-size:16px}
.sel:after{height:36px;width:36px}
.cb{display:flex;gap:8px;align-items:flex-start;font:15px "Times New Roman",serif;margin:7px 0}
.cb b{font-weight:normal;font-size:19px;line-height:17px}
.li{display:flex;justify-content:space-between;align-items:center;gap:8px;border-bottom:1px solid #bbb;padding:8px 2px;font:15px Arial}
.kv{display:flex;gap:8px;padding:5px 0;border-bottom:1px dotted #bbb;font:14px Arial}
.kv>span:first-child{width:112px;flex:none;color:#555}
.chip{display:inline-block;border:1.4px solid #888;border-radius:14px;padding:2px 9px;font:13px Arial;margin:3px 2px;white-space:nowrap}
.chip.on{background:#444;color:#fff;border-color:#444}
.chip.prem{border:2px solid #000;font-weight:bold}
.g2{display:grid;grid-template-columns:1fr 1fr;gap:9px}
.g3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:7px}
.tile{border:1.4px solid #888;border-radius:6px;padding:7px 8px;font:13.5px Arial}
.tile b{display:block;font-size:20px;margin:2px 0}
.tile.pick{border:3px solid #000}
.g3 .tile b{font-size:16px}
.banner{border:2px solid #000;border-radius:4px;padding:7px 9px;font:bold 14px Arial;margin:8px 0}
.band{border:2px dashed #000;border-radius:4px;padding:7px 9px;font:bold 13.5px Arial;margin:6px 0}
.cap{font:bold 15px Arial;margin:12px 0 4px;display:flex;justify-content:space-between;align-items:center}
.c{text-align:center}
.body button{font-size:16px;padding:7px 12px;min-width:0}
button.full{display:block;width:100%;margin:10px 0}
.row{margin:9px 0;gap:8px}
.row.wrap{flex-wrap:wrap;gap:6px}
.card{font-size:14px;margin:8px 0}
.card .t{font:bold 15px Arial;margin-bottom:3px}
.thumb{width:46px;height:46px;min-height:0;flex:none}
.dash{border:1.4px dashed #777;border-radius:6px;padding:4px 12px 8px;margin:10px 0}
.dash .ttl{font:italic 13px Arial;color:#555;margin:4px 0}
.body table{font-size:13px}.body th,.body td{padding:5px 5px}
.big{font:bold 40px Arial}
.muted{font-size:13px}
.tabs span{padding:7px 8px;font-size:13.5px;white-space:nowrap}
.card.danger{border:3px solid #000}
.cb a{font-family:"Times New Roman",serif}
.alarm{background:#000;color:#fff;padding:10px 12px;border-radius:4px;font:15px Arial;margin:4px 0 8px;line-height:1.45}
.alarm .a1{font:bold 30px Arial;display:flex;justify-content:space-between;align-items:baseline}
.alarm .a1 span{font:bold 14px Arial}
.steps{display:flex;gap:2px;margin:8px 0}
.steps span{flex:1;border:1.4px solid #888;font:11px Arial;text-align:center;padding:5px 1px;line-height:1.2}
.steps span.done{background:#ddd}.steps span.on{background:#444;color:#fff;border-color:#444;font-weight:bold}
.tl{border-left:2px solid #888;margin:6px 0 6px 8px;padding-left:13px;font:13.5px Arial}
.tl div{position:relative;margin:7px 0}
.tl div:before{content:"●";position:absolute;left:-21px;top:-2px;font-size:14px;background:#fff}
.tl div.cur{font-weight:bold}.tl div.cur:before{content:"◉"}
.tl div.todo{color:#888}.tl div.todo:before{content:"○"}
.lock{color:#777}
.cmp th,.cmp td{padding:4px 4px!important;font-size:12.5px!important}
.cmp td:nth-child(n+2),.cmp th:nth-child(n+2){text-align:center}
.code{font:bold 34px Arial;letter-spacing:6px;text-align:center;margin:6px 0}
.box6{display:flex;gap:7px;justify-content:center;margin:14px 0}
.box6 span{width:40px;height:48px;border:2px solid #a59d8f;border-radius:5px;font:bold 24px Arial;display:flex;align-items:center;justify-content:center}
.scan{border:2px solid #000;height:230px;position:relative;margin:8px 0;background:#f4f4f4}
.scan:after{content:"";position:absolute;left:22%;top:12%;width:56%;height:76%;border:3px dashed #000}
</style>"""

LOCK = ('<svg width="12" height="14" style="vertical-align:-1px"><rect x="1" y="6" width="10" height="7" fill="none" '
        'stroke="#555" stroke-width="1.5"/><path d="M3.5 6V4a2.5 2.5 0 0 1 5 0v2" fill="none" stroke="#555" stroke-width="1.5"/></svg>')


def qr(n=21, px=6):
    """Ô QR giả (có 3 ô định vị) — chỉ để minh họa."""
    import random
    rnd = random.Random(7); cells = []
    for y in range(n):
        for x in range(n):
            f = [(fx, fy) for fx, fy in ((0, 0), (n - 7, 0), (0, n - 7)) if fx <= x < fx + 7 and fy <= y < fy + 7]
            if f:
                dx, dy = x - f[0][0], y - f[0][1]
                on = dx in (0, 6) or dy in (0, 6) or (2 <= dx <= 4 and 2 <= dy <= 4)
            else:
                on = rnd.random() < 0.45
            if on: cells.append(f'<rect x="{x * px}" y="{y * px}" width="{px}" height="{px}"/>')
    w = n * px
    return (f'<svg width="{w + 16}" height="{w + 16}" style="display:block;margin:8px auto;border:1.4px solid #888">'
            f'<g transform="translate(8,8)" fill="#000">{"".join(cells)}</g></svg>')


def inp(lbl, val="", ph="", t="text"):
    return (f"<label>{lbl}</label>" if lbl else "") + f'<input type="{t}" value="{val}" placeholder="{ph}">'


def sel(lbl, val):
    return (f"<label>{lbl}</label>" if lbl else "") + f"<div class=sel><select><option>{val}</option></select></div>"


def ta(lbl, val=""): return (f"<label>{lbl}</label>" if lbl else "") + f"<textarea>{val}</textarea>"
def cb(txt, on=True): return f'<div class=cb><b>{"☑" if on else "☐"}</b><span>{txt}</span></div>'
def rb(txt, on=False): return f'<div class=cb><b>{"◉" if on else "○"}</b><span>{txt}</span></div>'
def li(l, r="›"): return f"<div class=li><span>{l}</span><span>{r}</span></div>"
def kv(k, v): return f"<div class=kv><span>{k}</span><span>{v}</span></div>"
def cap(t, r=""): return f"<div class=cap><span>{t}</span><span>{r}</span></div>"
def row(*items, wrap=False): return f'<div class="row{" wrap" if wrap else ""}">' + "".join(items) + "</div>"
def btn(t, cls=""): return f'<button class="{cls}">{t}</button>'
def chip(t, cls=""): return f'<span class="chip {cls}">{t}</span>'
def chips(*c): return "<div>" + "".join(f'<span class="chip{" on" if x.startswith("*") else ""}">{x.lstrip("*")}</span>' for x in c) + "</div>"
def tabs(*t): return "<div class=tabs>" + "".join(f'<span class="{"on" if x.startswith("*") else ""}">{x.lstrip("*")}</span>' for x in t) + "</div>"
def dash(title, html): return f"<div class=dash><div class=ttl>{title}</div>{html}</div>"
def card(t, body="", right="›", cls=""): return (f'<div class="card {cls}"><div class=row style="margin:0"><div class=grow>'
                                                f'<div class=t>{t}</div>{body}</div><span>{right}</span></div></div>')
def tile(lbl, val, sub="", cls=""): return f'<div class="tile {cls}">{lbl}<b>{val}</b>{sub}</div>'
def tl(*items): return "<div class=tl>" + "".join(f'<div class="{c}">{t}</div>' for c, t in items) + "</div>"
def steps(*s): return "<div class=steps>" + "".join(f'<span class="{c}">{t}</span>' for c, t in s) + "</div>"
def locked(t): return li(f'<span class=lock>{LOCK} {t}</span>', chip("Premium") + " ›")


FREE = chip("Free")
PREM = chip("Premium · đến 03/03/2027", "prem")


def line_chart(pts, lo=None, hi=None, h=110, labels=("", ""), marks=()):
    w = 330
    xs = [i * (w - 10) / (len(pts) - 1) + 5 for i in range(len(pts))]
    ys = [h - 8 - p * (h - 16) / 100 for p in pts]
    s = f'<svg width="{w}" height="{h}" style="border:1.4px solid #888;border-radius:4px;display:block;margin:6px 0">'
    for v, lb in ((hi, labels[0]), (lo, labels[1])):
        if v is not None:
            y = h - 8 - v * (h - 16) / 100
            s += f'<line x1="0" x2="{w}" y1="{y}" y2="{y}" stroke="#000" stroke-dasharray="5 4"/>'
            if lb: s += f'<text x="{w - 4}" y="{y - 3}" font-size="10" font-family="Arial" text-anchor="end">{lb}</text>'
    s += '<polyline fill="none" stroke="#333" stroke-width="1.8" points="' + " ".join(f"{x:.0f},{y:.0f}" for x, y in zip(xs, ys)) + '"/>'
    for i in marks:
        s += f'<polygon points="{xs[i]:.0f},{ys[i] - 12:.0f} {xs[i] - 5:.0f},{ys[i] - 4:.0f} {xs[i] + 5:.0f},{ys[i] - 4:.0f}" fill="#000"/>'
    return s + "</svg>"


def bar_chart(vals, labels, h=96, suffix="", vmax=100):
    w, n = 330, len(vals)
    bw = min(40, (w - 10) / n - 6)
    gap = (w - n * bw) / (n + 1)
    s = f'<svg width="{w}" height="{h}" style="display:block;margin:4px 0">'
    for i, (v, lb) in enumerate(zip(vals, labels)):
        x = gap + i * (bw + gap); bh = v * (h - 34) / vmax
        s += f'<rect x="{x:.0f}" y="{h - 18 - bh:.0f}" width="{bw:.0f}" height="{bh:.0f}" fill="#ddd" stroke="#555"/>'
        s += f'<text x="{x + bw / 2:.0f}" y="{h - 22 - bh:.0f}" font-size="10" font-family="Arial" text-anchor="middle">{v}{suffix}</text>'
        s += f'<text x="{x + bw / 2:.0f}" y="{h - 5}" font-size="10" font-family="Arial" text-anchor="middle">{lb}</text>'
    s += f'<line x1="0" x2="{w}" y1="{h - 18}" y2="{h - 18}" stroke="#555"/>'
    return s + "</svg>"


SHADES = ["#666", "#bbb", "#fff"]


def stacked_chart(data, labels, names, h=130):
    """Cột chồng theo kỳ: data = [(n1, n2, n3)...] theo thứ tự names."""
    w, n = 330, len(data)
    bw, top = 34, max(sum(d) for d in data)
    gap = (w - n * bw) / (n + 1); unit = (h - 54) / top
    s = f'<svg width="{w}" height="{h}" style="display:block;margin:4px 0">'
    for i, (d, lb) in enumerate(zip(data, labels)):
        x, y = gap + i * (bw + gap), h - 36
        for k, v in enumerate(d):
            if v:
                s += f'<rect x="{x:.0f}" y="{y - v * unit:.0f}" width="{bw}" height="{v * unit:.0f}" fill="{SHADES[k]}" stroke="#333"/>'
                y -= v * unit
        s += f'<text x="{x + bw / 2:.0f}" y="{y - 4:.0f}" font-size="10" font-family="Arial" text-anchor="middle">{sum(d)}</text>'
        s += f'<text x="{x + bw / 2:.0f}" y="{h - 23}" font-size="10" font-family="Arial" text-anchor="middle">{lb}</text>'
    s += f'<line x1="0" x2="{w}" y1="{h - 36}" y2="{h - 36}" stroke="#555"/>'
    lx = 6
    for k, nm in enumerate(names):
        s += f'<rect x="{lx}" y="{h - 13}" width="10" height="10" fill="{SHADES[k]}" stroke="#333"/>'
        s += f'<text x="{lx + 14}" y="{h - 4}" font-size="11" font-family="Arial">{nm}</text>'
        lx += 24 + len(nm) * 6.5
    return s + "</svg>"


def pie_chart(parts, r=46):
    import math
    tot = sum(v for _, v in parts); a = -math.pi / 2; cx = cy = r + 4
    s = f'<svg width="330" height="{2 * r + 8}" style="display:block;margin:4px 0">'
    for k, (nm, v) in enumerate(parts):
        b = a + 2 * math.pi * v / tot
        x1, y1, x2, y2 = cx + r * math.cos(a), cy + r * math.sin(a), cx + r * math.cos(b), cy + r * math.sin(b)
        s += (f'<path d="M{cx},{cy} L{x1:.1f},{y1:.1f} A{r},{r} 0 {1 if b - a > math.pi else 0} 1 {x2:.1f},{y2:.1f} Z" '
              f'fill="{SHADES[k]}" stroke="#333"/>')
        s += f'<rect x="{2 * r + 24}" y="{14 + k * 24}" width="11" height="11" fill="{SHADES[k]}" stroke="#333"/>'
        s += (f'<text x="{2 * r + 41}" y="{24 + k * 24}" font-size="12" font-family="Arial">'
              f'{nm}: {v} ({round(100 * v / tot)}%)</text>')
        a = b
    return s + "</svg>"


def P1(title, body, back=True, navbar=None):
    return dict(title=title, body=body, back=back, navbar=navbar)


def _frame(p):
    nav = ""
    if p["navbar"]:
        nav = '<div class="navbar">' + "".join(
            f'<span class="on">{n[1:]}</span>' if n.startswith("*") else f"<span>{n}</span>" for n in p["navbar"]) + "</div>"
    head = (f'<div class="appbar">{"<span class=back>←</span>" if p["back"] else ""}<span>{p["title"]}</span></div>'
            if p["title"] else "")
    pad = "" if p["navbar"] else ' style="padding-bottom:14px"'
    return f'<div class="frame mobile"{pad}>{head}<div class="body">{p["body"]}</div>{nav}</div>'


def render(code, panels):
    """1 hoặc 2 khung điện thoại cạnh nhau. Chụp 2 lần: lần 1 đo chiều cao nội dung, lần 2 chụp đúng chiều cao."""
    n = len(panels); W = 380 * n
    fix = (f"<style>.wrap{{display:flex;align-items:stretch}}.frame.mobile{{width:368px!important;flex:none}}"
           f"{'.frame.mobile + .frame.mobile{margin-left:0}' if n > 1 else ''}</style>")
    html = ('<!doctype html><html><head><meta charset="utf-8"><style>' + CSS + "</style>" + STYLE + "</head><body>"
            + fix + '<div class="wrap">' + "".join(_frame(p) for p in panels) + "</div></body></html>")
    with tempfile.TemporaryDirectory() as td:
        tmp = os.path.join(td, "m.png")
        shot(html.replace("</body>", "<style>.frame{min-height:0!important}.navbar{display:none}.wrap{align-items:flex-start}"
                                     "</style></body>"), tmp, w=W, h=2400)
        pm = fitz.Pixmap(tmp); best = 0
        for k in range(n):
            x, sm, y = int(pm.width * (2 * k + 1) / (2 * n)), pm.samples, pm.height - 1
            while y > 0 and sm[(y * pm.width + x) * pm.n] > 100: y -= 1
            best = max(best, y)
    h = max(600, int(best / 2) + 8)
    out = os.path.join(MOCK, f"{code}.png")
    shot(html, out, w=W, h=h)
    return out


# ---------- đặc tả 29 màn ----------
G = []  # [(tiêu đề H3, [screen...])]


def S(code, name, desc, ucs, panels, fields, db, sql):
    return dict(code=code, name=name, desc=desc, ucs=ucs, panels=panels, fields=fields, db=db, sql=sql)


NAV_HOME = ["*Trang chủ", "Tài khoản"]
ACCESS = "db.elder_links.findOne({ elderId, userId, status: 'ACTIVE' }, { _id: 1 })"
OPEN_EV = "OPEN"
OPEN_DEF = "const OPEN = ['COUNTDOWN', 'ALERTING', 'ACKNOWLEDGED']\n"

# ===== 2.1 Tài khoản & truy cập =====
G.append(("2.1 Tài khoản & truy cập", [
    S("F01", "Đăng nhập",
      "Màn hình cho phép Người thân xác thực bằng số điện thoại và mật khẩu để chuyển từ Chế độ NCT sang Chế độ người thân "
      "(mở từ nút \"Đăng nhập người thân\" trên E01/E04). Sau khi đăng nhập, app nhớ chế độ người thân tới khi đăng xuất: "
      "tài khoản có cờ bắt buộc đổi mật khẩu → F03; lần đầu đăng nhập trên thiết bị → F04; ngược lại → F05 Trang chủ.",
      uc(2, 3), [P1("Đăng nhập người thân",
      '<div class="c" style="font:bold 28px Arial;margin:14px 0 4px">ElderCare</div>'
      '<div class="c muted">Chế độ người thân</div>'
      + inp("Số điện thoại*", "", "09xx xxx xxx") + inp("Mật khẩu*", "matkhau1", "", "password")
      + btn("Đăng nhập", "full") + "<a>Quên mật khẩu?</a>"
      + '<p class="c" style="font:15px Arial;margin-top:22px">Chưa có tài khoản? <a style="font-size:15px">Đăng ký</a></p>')],
      [("← Quay lại", "Icon Button", "Về màn Chế độ NCT đã gọi (E01 nếu máy chưa gắn, E04 nếu máy đã gắn làm máy NCT)."),
       ("Số điện thoại*", "Text Box\nNumber (10)", "Bàn phím số; bỏ khoảng trắng, +84 → 0; kiểm tra V-PHONE khi rời ô."),
       ("Mật khẩu*", "Password Box", "Có nút ẩn/hiện. Sai (AUTH_INVALID) → lỗi dưới ô \"Số điện thoại hoặc mật khẩu không đúng\" và xóa ô mật khẩu."),
       ("Đăng nhập", "Button", "Enable khi 2 ô không rỗng. Gọi POST /auth/login {phone, password, deviceName} → lưu token trong secure storage → "
        "PUT /me/push-token (không gửi khi máy đang là máy NCT — R-23) → F03 / F04 / F05. AUTH_TEMP_LOCKED → dialog số phút còn khóa (CFG-23); "
        "AUTH_LOCKED → dialog; AUTH_PENDING_DELETE → hộp \"Khôi phục tài khoản?\", đồng ý thì gửi lại với restore: true."),
       ("Quên mật khẩu?", "Hyperlink", "Mở hộp \"Vui lòng liên hệ quản trị viên để đặt lại mật khẩu\" + SĐT/email hỗ trợ + nút gọi (FR-03, không OTP)."),
       ("Đăng ký", "Hyperlink", "Chuyển F02 Đăng ký.")],
      [("users", "RU", "Tìm tài khoản theo SĐT, kiểm tra mật khẩu (argon2id), trạng thái, khóa tạm; cập nhật bộ đếm sai / lần đăng nhập; khôi phục tài khoản PENDING_DELETE."),
       ("refresh_tokens", "CRU", "Tạo phiên + refresh token; tối đa 3 phiên hợp lệ / người thân (thu hồi phiên cũ nhất)."),
       ("push_tokens", "CU", "Đăng ký (upsert) FCM token ownerType USER của thiết bị để nhận báo động.")],
      [("Tìm tài khoản theo số điện thoại",
        "db.users.findOne({ phone },\n  { fullName: 1, status: 1, passwordHash: 1, mustChangePassword: 1,\n"
        "    failedLoginCount: 1, tempLockedUntil: 1 })"),
       ("Cập nhật bộ đếm khi sai mật khẩu / khi đăng nhập thành công",
        "db.users.updateOne({ _id: userId },\n  { $inc: { failedLoginCount: 1 }, $set: { tempLockedUntil } })  // đạt CFG-22\n"
        "db.users.updateOne({ _id: userId },\n  { $set: { failedLoginCount: 0, tempLockedUntil: null, lastLoginAt: now } })"),
       ("Khôi phục tài khoản đang chờ xóa (restore: true)",
        "db.users.updateOne({ _id: userId, status: 'PENDING_DELETE' },\n  { $set: { status: 'ACTIVE', deleteRequestedAt: null } })"),
       ("Tạo phiên đăng nhập (tối đa 3 phiên)",
        "db.refresh_tokens.find({ ownerType: 'USER', ownerId: userId, revokedAt: null })\n  .sort({ lastUsedAt: 1 })   // đủ 3 → thu hồi phiên đầu danh sách\n"
        "db.refresh_tokens.updateOne({ _id: oldestId }, { $set: { revokedAt: now } })\n"
        "db.refresh_tokens.insertOne({ ownerType: 'USER', ownerId: userId, tokenHash,\n  deviceName, lastUsedAt: now, expiresAt: now + 30d })"),
       ("Đăng ký thiết bị nhận push",
        "db.push_tokens.updateOne({ fcmToken, ownerType: 'USER' },\n  { $set: { ownerId: userId, refreshTokenId: sid } }, { upsert: true })")]),

    S("F02", "Đăng ký",
      "Màn hình cho phép khách tạo tài khoản Người thân bằng họ tên, số điện thoại, mật khẩu và đồng ý 3 văn bản pháp lý. "
      "Đăng ký thành công → tự đăng nhập → F04 Kiểm tra sẵn sàng → F05 Trang chủ ở trạng thái rỗng.",
      uc(1), [P1("Đăng ký",
      inp("Họ tên*", "Lê Văn An") + inp("Số điện thoại*", "0912345678") + inp("Mật khẩu*", "matkhau1", "", "password")
      + inp("Nhập lại mật khẩu*", "matkhau1", "", "password")
      + cb('Tôi đồng ý <a style="font-size:15px">Điều khoản sử dụng</a>')
      + cb('Tôi đồng ý <a style="font-size:15px">Chính sách xử lý dữ liệu cá nhân nhạy cảm</a>')
      + cb('Tôi đã đọc <a style="font-size:15px">Tuyên bố miễn trừ</a>: ElderCare không chẩn đoán bệnh và không thay thế 115')
      + btn("Đăng ký", "full") + '<p class="c" style="font:15px Arial">Đã có tài khoản? <a style="font-size:15px">Đăng nhập</a></p>')],
      [("Họ tên*", "Text Box\nString (100)", "2–100 ký tự chữ cái tiếng Việt (V-NAME); kiểm tra khi rời ô."),
       ("Số điện thoại*", "Text Box\nNumber (10)", "V-PHONE, duy nhất. AUTH_PHONE_EXISTS → lỗi dưới ô + link \"Đăng nhập\" (điền sẵn SĐT)."),
       ("Mật khẩu*", "Password Box", "8–32 ký tự, gồm cả chữ và số (V-PASS)."),
       ("Nhập lại mật khẩu*", "Password Box", "Phải trùng mật khẩu, sai → \"Mật khẩu nhập lại không khớp\"."),
       ("Điều khoản sử dụng", "Check Box + Hyperlink", "Bắt buộc tick; link mở nội dung điều khoản."),
       ("Chính sách xử lý dữ liệu cá nhân nhạy cảm", "Check Box + Hyperlink", "Bắt buộc tick; link mở nội dung chính sách."),
       ("Tuyên bố miễn trừ", "Check Box + Hyperlink", "Bắt buộc tick; nêu rõ ElderCare không chẩn đoán bệnh và không thay thế 115."),
       ("Đăng ký", "Button", "Enable khi đủ 3 tick. Gọi POST /auth/register → F04. RATE_LIMITED → toast, khóa nút 30 giây."),
       ("Đăng nhập", "Hyperlink", "Quay về F01.")],
      [("users", "CR", "Kiểm tra SĐT chưa tồn tại; tạo tài khoản trạng thái ACTIVE."),
       ("consents", "C", "Lưu 3 bản ghi đồng ý TERMS, PRIVACY_SENSITIVE, DISCLAIMER kèm phiên bản điều khoản."),
       ("refresh_tokens", "C", "Tạo phiên đăng nhập tự động sau khi đăng ký."),
       ("push_tokens", "C", "Đăng ký FCM token của thiết bị.")],
      [("Kiểm tra số điện thoại đã tồn tại", "db.users.countDocuments({ phone })   // > 0 → AUTH_PHONE_EXISTS"),
       ("Tạo tài khoản người thân",
        "db.users.insertOne({ phone, fullName, status: 'ACTIVE', passwordHash,\n  mustChangePassword: false, failedLoginCount: 0 })"),
       ("Lưu đồng ý",
        "db.consents.insertMany(['TERMS', 'PRIVACY_SENSITIVE', 'DISCLAIMER'].map(type => ({\n"
        "  subjectType: 'USER', subjectId: userId, type, accepted: true,\n  termsVersion, actorUserId: userId, at: now })))"),
       ("Tạo phiên và đăng ký push",
        "db.refresh_tokens.insertOne({ ownerType: 'USER', ownerId: userId, tokenHash,\n  deviceName, lastUsedAt: now, expiresAt: now + 30d })\n"
        "db.push_tokens.updateOne({ fcmToken, ownerType: 'USER' },\n  { $set: { ownerId: userId, refreshTokenId: sid } }, { upsert: true })")]),

    S("F03", "Đổi mật khẩu",
      "Màn hình cho phép Người thân đổi mật khẩu. Được mở từ F29 Tài khoản hoặc bắt buộc sau khi đăng nhập bằng mật khẩu tạm do Admin đặt lại "
      "(khi đó không có nút quay lại, chỉ có \"Đăng xuất\"; đổi xong → F04).",
      uc(3), [P1("Đổi mật khẩu",
      inp("Mật khẩu hiện tại*", "matkhau1", "", "password") + inp("Mật khẩu mới*", "matkhau2", "", "password")
      + inp("Nhập lại mật khẩu mới*", "matkhau2", "", "password")
      + '<p class="muted">Mật khẩu từ 8–32 ký tự, gồm cả chữ và số.</p>' + btn("Lưu", "full")
      + '<p class="c"><a>Đăng xuất</a></p><p class="c muted">(chỉ hiện khi bắt buộc đổi mật khẩu)</p>')],
      [("Mật khẩu hiện tại*", "Password Box", "Mật khẩu đang dùng hoặc mật khẩu tạm Admin cấp. Sai (AUTH_WRONG_PASSWORD) → lỗi dưới ô, tính vào CFG-22."),
       ("Mật khẩu mới*", "Password Box", "V-PASS; trùng mật khẩu hiện tại → \"Mật khẩu mới phải khác mật khẩu hiện tại\"."),
       ("Nhập lại mật khẩu mới*", "Password Box", "Phải trùng mật khẩu mới, sai → \"Mật khẩu nhập lại không khớp\"."),
       ("Lưu", "Button", "POST /auth/change-password → toast \"Đã đổi mật khẩu\" → F04 (nếu bắt buộc) hoặc quay lại F29."),
       ("Đăng xuất", "Hyperlink", "Chỉ hiện khi bắt buộc đổi mật khẩu: POST /auth/logout → về E01/E04 (Chế độ NCT).")],
      [("users", "RU", "Kiểm tra mật khẩu hiện tại; lưu mật khẩu mới, tắt cờ mustChangePassword; tăng bộ đếm sai khi nhập sai."),
       ("refresh_tokens", "U", "Thu hồi các phiên khác của tài khoản sau khi đổi mật khẩu.")],
      [("Lấy mật khẩu hiện tại để so khớp",
        "db.users.findOne({ _id: userId },\n  { passwordHash: 1, mustChangePassword: 1, failedLoginCount: 1 })"),
       ("Lưu mật khẩu mới",
        "db.users.updateOne({ _id: userId },\n  { $set: { passwordHash: newHash, mustChangePassword: false, failedLoginCount: 0 } })"),
       ("Thu hồi các phiên khác",
        "db.refresh_tokens.updateMany(\n  { ownerType: 'USER', ownerId: userId, _id: { $ne: sid }, revokedAt: null },\n"
        "  { $set: { revokedAt: now } })")]),

    S("F04", "Kiểm tra sẵn sàng",
      "Màn hình kiểm tra 3 điều kiện để điện thoại người thân chắc chắn nhận được báo động (FR-08) và cho phép gửi báo động thử. "
      "Hiện lần đầu vào Chế độ người thân trên thiết bị; mục chưa đạt còn lại hiện banner trên F05.",
      uc(8), [P1("Kiểm tra sẵn sàng",
      '<p style="font:15px Arial">Để không bỏ lỡ báo động, hãy bật đủ các mục sau:</p>'
      + card("✔ Thông báo & thông báo toàn màn hình / màn hình khóa", "", "")
      + card("✘ Bỏ tối ưu pin cho ElderCare", '<div class=muted>Hướng dẫn theo hãng máy: Cài đặt › Pin › …</div>', btn("Khắc phục"))
      + card("✔ Phát âm thanh khi Không làm phiền", "", "")
      + btn("Thử báo động", "full") + '<p class="muted">Báo động thử (nhãn "THỬ") sẽ hiện trên máy này sau 5 giây.</p>'
      + btn("Tiếp tục", "full danger"), back=False)],
      [("Danh sách mục kiểm tra", "Group", ""),
       ("Thông báo & toàn màn hình", "Label + Icon ✔/✘", "Quyền thông báo và thông báo toàn màn hình / trên màn hình khóa (kiểm tra cục bộ trên máy)."),
       ("Bỏ tối ưu pin", "Label + Icon ✔/✘", "App đã được bỏ tối ưu pin."),
       ("Âm thanh khi Không làm phiền", "Label + Icon ✔/✘", "Quyền phát âm thanh khi bật Không làm phiền."),
       ("Khắc phục", "Button", "Hiện ở mục ✘: mở trang cài đặt hệ thống tương ứng kèm hướng dẫn theo hãng máy; quay lại app thì kiểm tra lại."),
       ("Thử báo động", "Button", "POST /me/test-alarm → sau 5 giây máy nhận push ALARM có cờ test → F15 chế độ THỬ (không tạo sự kiện)."),
       ("Tiếp tục", "Button", "→ F05. Còn mục ✘ → F05 hiện banner \"Bạn có thể không nhận được báo động. Bấm để khắc phục.\" (mở lại màn này).")],
      [("push_tokens", "R", "Lấy FCM token của phiên hiện tại để gửi báo động thử (không ghi sự kiện, không gửi cho người khác).")],
      [("Lấy thiết bị nhận báo động thử",
        "db.push_tokens.find({ ownerType: 'USER', ownerId: userId, refreshTokenId: sid },\n  { fcmToken: 1 })")]),
]))

# ===== 2.2 Trang chủ, hồ sơ NCT & liên kết =====
F09_FREE = (
    '<div class=row style="margin:4px 0"><div class="img thumb"></div><div class=grow>78 tuổi · Nam ' + FREE
    + '<div class=muted>Điện thoại NCT: đã gắn ●</div></div></div>' + row(btn("Gọi ông"))
    + '<div class=g2>' + tile("Camera", "2/2", "hoạt động") + tile("Sự cố 30 ngày", "3", "Xem thống kê") + "</div>"
    + '<div class="card danger"><div class=t>Nâng cấp Premium</div>• Vòng tay đo nhịp tim, SpO2, phát hiện ngã<br>'
      '• Trung tâm xử lý sự cố thay bạn 24/7' + btn("Xem các gói", "full") + "</div>"
    + li("Lịch sử sự kiện") + li("Thống kê sự cố") + locked("Chỉ số & vòng tay") + locked("Hồ sơ sức khỏe")
    + locked("Thẻ y tế") + locked("Báo cáo tuần") + locked("Chăm sóc tại nhà") + li("Camera") + li("Gói dịch vụ") + li("Cài đặt"))
F09_PREM = (
    '<div class=row style="margin:4px 0"><div class="img thumb"></div><div class=grow>81 tuổi · Nữ<br>' + PREM + "</div></div>"
    + row(btn("Gọi bà"), btn("Thẻ y tế"))
    + '<div class=g2>' + tile("Nhịp tim", "72 lần/phút", "Đo lúc 09:41:05") + tile("SpO2", "97 %", "Đo lúc 09:41:05") + "</div>"
    + li("Vòng tay: Đang đeo · Pin 80%")
    + '<div class=card><div class=t>Trung tâm phụ trách</div>Nhân viên: Trần Lan<br>Chuyên viên y tế: Lê Hòa'
    + btn("Gọi tổng đài trung tâm", "full") + "</div>"
    + '<div class=g2>' + tile("Camera", "2/2", "hoạt động") + tile("Sự cố 30 ngày", "1", "Xem thống kê")
    + tile("Báo cáo tuần", "23/11–29/11", "Mới") + tile("Chăm sóc tại nhà", "05/12 · Sáng", "còn 1/2 lượt miễn phí") + "</div>"
    + li("Lịch sử sự kiện") + li("Chỉ số & vòng tay") + li("Hồ sơ sức khỏe") + li("Báo cáo tuần") + li("Chăm sóc tại nhà")
    + li("Camera") + li("Gói dịch vụ") + li("Cài đặt"))

G.append(("2.2 Trang chủ, hồ sơ người cao tuổi & liên kết", [
    S("F05", "Trang chủ",
      "Màn hình chính của Chế độ người thân: danh sách người cao tuổi đang theo dõi kèm nhãn gói Free/Premium, các thẻ sự cố đang mở "
      "luôn ở đầu trang, banner khi máy chưa sẵn sàng nhận báo động. Tự làm mới khi app trở lại foreground và khi nhận push ALARM "
      "hoặc NOTI nhóm sự cố (CASE_*, EVENT_*, ELDER_OK).",
      uc(4, 8, 14, 21), [P1("ElderCare",
      '<div class=banner>⚠ Bạn có thể không nhận được báo động. Bấm để khắc phục. ›</div>'
      + card("NGÃ · Nguyễn Văn Cụ · 09:40", "Camera + Điện thoại · Đang báo động · lần 2", "›", "danger")
      + card("NGÃ · Trần Thị Mẫu · 09:38", "Trung tâm đang xử lý · NV Trần Lan")
      + cap("Người cao tuổi")
      + card("Nguyễn Văn Cụ, 78 " + FREE, "Camera 2/2 · Điện thoại NCT ●")
      + card("Trần Thị Mẫu, 81", PREM + "<br>Vòng tay: Đang đeo")
      + card("Lê Văn Tư, 85 " + FREE, "Chưa gắn điện thoại người cao tuổi")
      + row(btn("+ Thêm người cao tuổi"), btn("Nhập mã mời")), back=False, navbar=NAV_HOME)],
      [("Banner sẵn sàng", "Banner", "Hiện khi F04 còn mục ✘ (kiểm tra cục bộ); chạm → F04."),
       ("Thẻ \"Đang có sự cố\"", "Card List", "Mỗi NCT có sự kiện/ca đang mở: 1 thẻ (NCT, loại, thời điểm; Free: trạng thái sự kiện, lần báo; "
        "Premium: bước ca \"Trung tâm đang xử lý\" / \"Người hỗ trợ đang đến\", leo thang thì nổi bật) → F16. Luôn ở đầu trang. "
        "Nguồn: tóm tắt badges.openEventId / badges.openCaseId của GET /elders (R-21)."),
       ("Danh sách NCT", "Card List", "Thẻ: tên, tuổi, nhãn gói (chip \"Free\" / \"Premium · đến dd/MM/yyyy\" / \"Premium · còn {n} ngày\" khi ≤ 7 ngày), "
        "biểu tượng camera mất kết nối, cảnh báo vòng tay (Premium), trạng thái hồ sơ (CHO_GHEP \"Chưa gắn điện thoại\", CHO_DONG_Y \"Chưa đồng ý\", "
        "PENDING_DELETE \"Đang chờ xóa\") → F09. GET /elders; kéo xuống để làm mới."),
       ("+ Thêm người cao tuổi", "Button", "→ F06."),
       ("Nhập mã mời", "Button", "→ F08."),
       ("Thanh điều hướng dưới", "Tab Bar", "Trang chủ · Tài khoản (F29)."),
       ("Trạng thái rỗng", "Empty State", "Minh họa + \"Bạn chưa theo dõi người cao tuổi nào\" + 2 nút trên.")],
      [("elder_links", "R", "Danh sách NCT người thân có liên kết ACTIVE."),
       ("elders", "R", "Tên, ngày sinh (tính tuổi), trạng thái hồ sơ, gói, hạn Premium."),
       ("cameras", "R", "Số camera ONLINE / tổng để hiện cảnh báo mất kết nối."),
       ("events, incident_cases", "R", "Sự kiện Free và ca Premium đang mở của từng NCT (thẻ \"Đang có sự cố\")."),
       ("bands", "R", "Trạng thái kết nối vòng tay của NCT Premium.")],
      [("Danh sách NCT đang theo dõi",
        "db.elder_links.find({ userId, status: 'ACTIVE' }, { elderId: 1 })\n"
        "db.elders.find({ _id: { $in: elderIds }, status: { $ne: 'DELETED' } },\n"
        "  { fullName: 1, dateOfBirth: 1, status: 1, plan: 1, premiumUntil: 1 })"),
       ("Đếm camera theo trạng thái",
        "db.cameras.aggregate([\n  { $match: { elderId: { $in: elderIds } } },\n"
        "  { $group: { _id: { elderId: '$elderId', status: '$status' }, n: { $sum: 1 } } } ])"),
       ("Sự kiện / ca đang mở (badges)",
        OPEN_DEF + f"db.events.find({{ elderId: {{ $in: elderIds }}, status: {{ $in: {OPEN_EV} }} }},\n"
        "  { elderId: 1, type: 1, sources: 1, status: 1, detectedAt: 1, repeatCount: 1 })\n"
        "db.incident_cases.find({ elderId: { $in: elderIds }, isOpen: true },\n"
        "  { elderId: 1, type: 1, status: 1, handlerId: 1, escalatedAt: 1 })"),
       ("Trạng thái vòng tay (NCT Premium)",
        "db.bands.find({ elderId: { $in: premiumIds } }, { elderId: 1, status: 1, connection: 1 })")]),

    S("F06", "Thêm NCT",
      "Màn hình tạo hồ sơ người cao tuổi (gói Free mặc định): thông tin cá nhân, địa chỉ nhà và khu vực (dùng cho đội hiện trường / chăm sóc tại nhà), "
      "xác nhận giám hộ và PIN Cài đặt của Chế độ NCT. Tạo xong → F07 quét QR trên máy NCT (\"Để sau\" → F09 với banner \"Chưa gắn điện thoại\").",
      uc(4), [P1("Thêm người cao tuổi",
      inp("Họ tên*", "Lê Văn Tư") + '<div class=g2><div>' + inp("Ngày sinh*", "12/05/1941") + "</div><div>" + sel("Giới tính*", "Nam") + "</div></div>"
      + inp("Số điện thoại người cao tuổi*", "0987654321") + inp("Địa chỉ nhà*", "12 ngõ 34 Trần Phú") + sel("Khu vực*", "Quận Hà Đông")
      + cb("Tôi là người giám hộ hoặc đã được người cao tuổi đồng ý cho ElderCare xử lý dữ liệu sức khỏe, hình ảnh camera, dữ liệu cảm biến của họ")
      + '<div class=g2><div>' + inp("PIN Cài đặt*", "1234", "", "password") + "</div><div>" + inp("Nhập lại PIN*", "1234", "", "password") + "</div></div>"
      + btn("Tạo hồ sơ", "full"))],
      [("Họ tên*", "Text Box\nString (100)", "V-NAME."),
       ("Ngày sinh*", "Date Picker", "01/01/1900 – hôm nay; sai → \"Ngày sinh không hợp lệ\"."),
       ("Giới tính*", "Combo Box\nSingle-Choice", "Nam / Nữ / Khác."),
       ("Số điện thoại người cao tuổi*", "Text Box\nNumber (10)", "V-PHONE (không cần duy nhất) — dùng cho nút \"Gọi {NCT}\" và nhân viên gọi khi có ca."),
       ("Địa chỉ nhà*", "Text Box\nString (255)", "5–255 ký tự — địa chỉ đội hiện trường / chăm sóc tại nhà tới."),
       ("Khu vực*", "Combo Box\nSingle-Choice", "Danh mục Khu vực đang hiển thị (FR-86)."),
       ("Xác nhận giám hộ", "Check Box", "Bắt buộc tick (câu FR-04); chưa tick → khóa nút \"Tạo hồ sơ\"."),
       ("PIN Cài đặt* / Nhập lại PIN*", "Password Box\nNumber (4)", "V-PIN 4 chữ số, 2 lần trùng; sai → \"PIN nhập lại không khớp\" dưới ô."),
       ("Tạo hồ sơ", "Button", "POST /elders → toast \"Đã tạo hồ sơ (gói Free)\" → F07. LINK_LIMIT_RELATIVE → dialog \"Bạn đã theo dõi tối đa 10 người cao tuổi.\"")],
      [("catalog_items", "R", "Danh mục khu vực (kind AREA)."),
       ("elder_links", "CR", "Kiểm tra giới hạn 10 NCT / người thân; tạo liên kết người tạo (CREATOR)."),
       ("elders", "C", "Tạo hồ sơ CHO_GHEP, gói FREE, PIN băm."),
       ("users", "R", "Tên, SĐT người tạo để làm liên hệ SOS số 1."),
       ("sos_contacts", "C", "Thêm người tạo làm liên hệ SOS số 1."),
       ("consents", "C", "Lưu xác nhận giám hộ GUARDIAN_CONFIRM.")],
      [("Danh mục khu vực", "db.catalog_items.find({ kind: 'AREA', hidden: false }, { name: 1 })\n  .sort({ sort: 1 })"),
       ("Kiểm tra giới hạn 10 NCT", "db.elder_links.countDocuments({ userId, status: 'ACTIVE' })   // ≥ 10 → lỗi"),
       ("Tạo hồ sơ (1 transaction)",
        "db.elders.insertOne({ fullName, dateOfBirth, gender, phone, address, areaId,\n"
        "  status: 'CHO_GHEP', plan: 'FREE', liveViewAllowed: false,\n"
        "  settingsPinHash, settingsPinVersion: 1, syncVersion: 1 })\n"
        "db.elder_links.insertOne({ elderId, userId, status: 'ACTIVE', joinedVia: 'CREATOR' })\n"
        "db.sos_contacts.insertOne({ elderId, order: 1, userId, name: user.fullName,\n  phone: user.phone })\n"
        "db.consents.insertOne({ subjectType: 'ELDER', subjectId: elderId,\n"
        "  type: 'GUARDIAN_CONFIRM', accepted: true, termsVersion, actorUserId: userId, at: now })")]),

    S("F07", "Quét QR máy NCT",
      "Màn hình gắn điện thoại người cao tuổi vào hồ sơ (D-21): máy NCT chưa gắn mở app sẽ hiện mã QR (E01), người thân quét bằng máy mình "
      "hoặc gõ mã chữ 8 ký tự hiện dưới QR. Mở từ F06, banner \"Chưa gắn điện thoại\" của F09 hoặc \"Gắn lại điện thoại\" ở F28 — luôn mang elderId.",
      uc(4), [P1("Gắn điện thoại · Lê Văn Tư",
      '<div class=scan></div><p style="font:14px Arial">Trên điện thoại của người cao tuổi, mở ElderCare — mã QR hiện ngay trên màn hình.</p>'
      + '<p class=c><a style="font-size:15px">Nhập mã thủ công</a></p>'
      + dash("Nhập mã thủ công", inp("Mã gắn máy*", "K7QM-4TXB") + btn("Gắn", "full"))
      + dash("Hộp xác nhận sau khi đọc mã", '<p style="font:15px Arial;margin:4px 0">Gắn điện thoại này cho Lê Văn Tư?</p>'
             + row(btn("Hủy"), btn("Gắn", "danger"))))],
      [("Khung quét QR", "Camera View", "Xin quyền camera khi vào màn; từ chối → nút \"Cấp quyền camera\". Đọc QR eldercare://bind?c=…; "
        "sai định dạng → toast \"Đây không phải mã ElderCare\", tiếp tục quét. Đọc được → rung nhẹ, dừng quét, mở hộp xác nhận."),
       ("Hướng dẫn", "Label", "\"Trên điện thoại của người cao tuổi, mở ElderCare — mã QR hiện ngay trên màn hình\"."),
       ("Nhập mã thủ công", "Hyperlink", "Mở ô nhập mã chữ (R-22)."),
       ("Mã gắn máy*", "Text Box\nString (8)", "8 ký tự chữ in hoa + số, chấp nhận dạng XXXX-XXXX; sai → \"Mã gồm 8 ký tự\"."),
       ("Gắn", "Button", "POST /elders/{id}/bind-device {code} → màn kết quả ✔ \"Đã gắn điện thoại của {tên}. Hãy đưa máy cho {tên} bấm Tôi đồng ý, "
        "sau đó kiểm tra quyền trên máy.\" + \"Xong\" → F09."),
       ("Xử lý lỗi", "Dialog", "PAIR_CODE_EXPIRED → \"Mã đã hết hạn. Mã trên máy người cao tuổi tự đổi — hãy quét lại.\"; DEVICE_ALREADY_BOUND → "
        "\"Điện thoại cũ của {tên} sẽ bị gỡ. Tiếp tục?\" → gửi lại {code, replace: true}; ELDER_NOT_ACTIVE → dialog hồ sơ đang chờ xóa; "
        "mất mạng → giữ mã đã quét + \"Thử lại\".")],
      [("elder_links", "R", "Kiểm tra người thân có liên kết ACTIVE với hồ sơ (FAM)."),
       ("pair_codes", "RU", "Tìm mã còn hiệu lực (CFG-21), đánh dấu BOUND, giữ khóa thiết bị chờ máy NCT lấy qua lần poll."),
       ("elder_devices", "CRU", "Kiểm tra hồ sơ đã có máy; thu hồi máy cũ khi replace; tạo máy NCT mới (khóa thiết bị băm)."),
       ("elders", "R", "Trạng thái hồ sơ (không nhận gắn khi PENDING_DELETE).")],
      [("Kiểm tra quyền FAM", ACCESS),
       ("Tìm mã gắn còn hiệu lực",
        "db.pair_codes.findOne({ codeHash: sha256(normalize(code)), status: 'PENDING',\n  expiresAt: { $gt: now } })"),
       ("Kiểm tra hồ sơ đã có máy NCT", "db.elder_devices.findOne({ elderId, status: 'ACTIVE' }, { model: 1, boundAt: 1 })"),
       ("Thu hồi máy cũ (replace: true)",
        "db.elder_devices.updateOne({ elderId, status: 'ACTIVE' }, { $set: { status: 'REVOKED',\n"
        "  revokedAt: now, revokedBy: { type: 'USER', id: userId } } })"),
       ("Tạo máy NCT và đánh dấu mã đã dùng",
        "db.elder_devices.insertOne({ elderId, deviceKeyHash, model, appVersion,\n"
        "  androidVersion, status: 'ACTIVE', boundAt: now, boundByUserId: userId })\n"
        "db.pair_codes.updateOne({ _id: pairCodeId }, { $set: { status: 'BOUND', elderId,\n"
        "  boundByUserId: userId, boundAt: now, deviceId, deviceKeyOnce } })")]),

    S("F08", "Nhập mã mời",
      "Màn hình cho người thân đã có tài khoản tham gia theo dõi một người cao tuổi bằng mã mời 6 số (hoặc quét QR mã mời) "
      "do người thân khác tạo ở F10. Liên kết có hiệu lực ngay, mọi người thân ngang quyền.",
      uc(5), [P1("Nhập mã mời",
      '<p style="font:15px Arial">Nhập mã 6 số người thân đã gửi cho bạn:</p>'
      + '<div class=box6>' + "".join(f"<span>{d}</span>" for d in "482913") + "</div>"
      + btn("Quét QR mã mời", "full") + btn("Tham gia", "full danger"))],
      [("Mã mời (6 ô)", "Text Box\nNumber (6)", "6 chữ số, tự nhảy ô; dán được cả mã 6 số. LINK_CODE_INVALID → lỗi dưới ô \"Mã mời không đúng hoặc đã hết hạn\"."),
       ("Quét QR mã mời", "Button", "Mở camera đọc QR mã mời → điền 6 ô."),
       ("Tham gia", "Button", "Enable khi đủ 6 số. POST /links/join {code} → toast \"Đã liên kết với {tên NCT}\" → F09. "
        "LINK_EXISTS \"Bạn đã theo dõi {NCT}\", LINK_LIMIT_ELDER, LINK_LIMIT_RELATIVE → dialog.")],
      [("invite_codes", "RU", "Tìm mã còn hạn chưa dùng; đánh dấu đã dùng."),
       ("elder_links", "CR", "Kiểm tra đã liên kết, giới hạn 10 người thân / NCT và 10 NCT / người thân; tạo liên kết INVITE."),
       ("sos_contacts", "CR", "Thêm người mới vào cuối danh sách liên hệ SOS nếu chưa đủ 5."),
       ("elders", "R", "Tên NCT cho thông báo.")],
      [("Tìm mã mời", "db.invite_codes.findOne({ codeHash: sha256(code), usedAt: null,\n  expiresAt: { $gt: now } })"),
       ("Kiểm tra liên kết & giới hạn",
        "db.elder_links.countDocuments({ elderId, userId, status: 'ACTIVE' })  // > 0: LINK_EXISTS\n"
        "db.elder_links.countDocuments({ elderId, status: 'ACTIVE' })          // ≥ 10\n"
        "db.elder_links.countDocuments({ userId, status: 'ACTIVE' })           // ≥ 10"),
       ("Tạo liên kết và đánh dấu mã đã dùng",
        "db.elder_links.insertOne({ elderId, userId, status: 'ACTIVE', joinedVia: 'INVITE' })\n"
        "db.invite_codes.updateOne({ _id: inviteId }, { $set: { usedAt: now, usedBy: userId } })"),
       ("Thêm vào cuối liên hệ SOS (nếu < 5)",
        "db.sos_contacts.countDocuments({ elderId })\n"
        "db.sos_contacts.insertOne({ elderId, order: n + 1, userId, name: user.fullName,\n  phone: user.phone })")]),

    S("F09", "Trang NCT",
      "Màn hình tổng quan một người cao tuổi. Bố cục theo gói (hình trái: Free, hình phải: Premium): NCT Free thấy thẻ \"Nâng cấp Premium\" "
      "và các mục Premium bị khóa; NCT Premium có khối chỉ số nhịp tim/SpO2 realtime, người phụ trách ở trung tâm, ô báo cáo tuần và chăm sóc tại nhà. "
      "Mỗi khối tự xử lý loading/lỗi riêng; thẻ sự kiện/ca đang mở luôn chen lên đầu trang.",
      uc(7, 14, 30, 41, 82), [P1("Nguyễn Văn Cụ ▾", F09_FREE), P1("Trần Thị Mẫu ▾", F09_PREM)],
      [("Đầu trang", "Group", ""),
       ("Bộ chọn NCT (tên ▾)", "Combo Box", "Đổi NCT khi theo dõi > 1 NCT, giữ nguyên màn (FSD §2.3)."),
       ("Thông tin & nhãn gói", "Label + Chip", "Tuổi, giới tính, chip \"Free\" / \"Premium · đến dd/MM/yyyy\" (vàng \"còn {n} ngày\" khi ≤ 7 ngày). GET /elders/{id}."),
       ("Gọi {NCT}", "Button", "Mở trình gọi điện tới SĐT người cao tuổi."),
       ("Thẻ y tế", "Button", "Premium → F24; Free: ẩn."),
       ("Thẻ sự kiện / ca đang mở", "Card", "Luôn ở đầu trang → F16. GET /elders/{id}/events?status=open."),
       ("Banner trạng thái hồ sơ", "Banner", "CHO_GHEP → \"Chưa gắn điện thoại người cao tuổi\" + nút → F07; CHO_DONG_Y → \"{tên} chưa đồng ý sử dụng ElderCare\"; "
        "PENDING_DELETE → \"Hồ sơ sẽ bị xóa vĩnh viễn ngày {dd/MM}\" + \"Khôi phục\" (POST /elders/{id}/restore)."),
       ("Banner gia hạn", "Banner", "Premium còn ≤ 7 ngày hoặc đã hết hạn: \"Gói Premium hết hạn ngày {dd/MM}\" + \"Gia hạn\" → F19."),
       ("Khối Premium", "Group", ""),
       ("Nhịp tim / SpO2", "Vital Tile", "Số lớn, tô nổi khi ngoài ngưỡng CFG-12/13, \"Đo lúc hh:mm:ss\". GET /elders/{id}/vitals/live mỗi 5 giây khi màn mở "
        "(dừng khi rời màn / app xuống nền). Vòng chưa ghép → \"Vòng tay chưa ghép — ghép trên máy người cao tuổi (Cài đặt → Kết nối vòng tay)\"."),
       ("Trạng thái vòng tay", "Label + Link", "Đang đeo / Chưa đeo / Pin yếu / Mất kết nối + % pin → F22."),
       ("Trung tâm phụ trách", "Card", "\"Nhân viên phụ trách\", \"Chuyên viên y tế\" (assignedStaff, assignedSpecialist); chưa phân công → \"Trung tâm đang phân công "
        "người phụ trách\". Nút \"Gọi tổng đài trung tâm\" gọi số CFG-19."),
       ("Ô tóm tắt & lưới mục", "Group", ""),
       ("Camera", "Tile", "Số ONLINE / tổng, nổi bật khi có OFFLINE/PAUSED → F12."),
       ("Sự cố 30 ngày", "Tile", "Tổng sự cố 30 ngày → F18 (GET /elders/{id}/event-stats)."),
       ("Báo cáo tuần", "Tile", "Premium: tuần mới nhất, \"Mới\" nếu chưa xem → F25."),
       ("Chăm sóc tại nhà", "Tile", "Premium: lượt kế tiếp + \"còn {x}/{CFG-27} lượt miễn phí\" → F26 (GET /elders/{id}/home-visit-quota)."),
       ("Nâng cấp Premium", "Card", "Chỉ NCT Free: lợi ích Premium + \"Xem các gói\" → F19."),
       ("Lưới mục", "List", "Lịch sử sự kiện (F17) · Thống kê sự cố (F18) · Chỉ số & vòng tay (F22) · Hồ sơ sức khỏe (F23) · Thẻ y tế (F24) · Báo cáo tuần (F25) · "
        "Chăm sóc tại nhà (F26) · Camera (F12) · Gói dịch vụ (F19) · Cài đặt (F28). Mục Premium trên NCT Free hiện mờ + ổ khóa + chip \"Premium\"; chạm → "
        "không gọi API, mở bottom sheet \"Mở khóa với gói Premium\" + \"Xem gói Premium\" → F19 (từng Premium: thêm \"Dữ liệu của bạn vẫn được giữ, gia hạn để xem lại.\").")],
      [("elders", "RU", "Thông tin, gói, hạn Premium, người phụ trách; khôi phục hồ sơ PENDING_DELETE."),
       ("cms_users", "R", "Tên nhân viên / chuyên viên phụ trách."),
       ("events, incident_cases", "R", "Sự kiện / ca đang mở; số sự cố 30 ngày."),
       ("cameras", "R", "Số camera theo trạng thái."),
       ("bands", "RU", "Trạng thái vòng; đặt liveWatchUntil để máy NCT gửi giá trị mới nhất mỗi 5 giây (R-10)."),
       ("vitals_minute", "R", "Nhịp tim, SpO2 mới nhất."),
       ("weekly_reports", "R", "Báo cáo tuần đã phát hành mới nhất."),
       ("home_visits", "R", "Lượt chăm sóc kế tiếp và số lượt miễn phí đã dùng trong tháng."),
       ("configs", "R", "CFG-19 số tổng đài, CFG-27 lượt miễn phí / tháng.")],
      [("Hồ sơ NCT và người phụ trách",
        "db.elders.findOne({ _id: elderId }, { fullName: 1, dateOfBirth: 1, gender: 1, phone: 1,\n"
        "  status: 1, plan: 1, premiumUntil: 1, assignedStaffId: 1, assignedSpecialistId: 1,\n"
        "  deleteRequestedAt: 1 })\n"
        "db.cms_users.find({ _id: { $in: [assignedStaffId, assignedSpecialistId] } },\n  { fullName: 1, role: 1 })"),
       ("Sự kiện / ca đang mở",
        OPEN_DEF + f"db.events.find({{ elderId, status: {{ $in: {OPEN_EV} }} }})\n"
        "db.incident_cases.findOne({ elderId, isOpen: true }, { status: 1, type: 1, handlerId: 1 })"),
       ("Chỉ số realtime (Premium, mỗi 5 giây)",
        "db.bands.updateOne({ elderId }, { $set: { liveWatchUntil: now + 30s } })\n"
        "db.vitals_minute.find({ elderId }, { t: 1, hrAvg: 1, spo2Avg: 1, worn: 1 })\n  .sort({ t: -1 }).limit(1)"),
       ("Ô tóm tắt",
        "db.events.countDocuments({ elderId, detectedAt: { $gte: now - 30d } })\n"
        "db.weekly_reports.find({ elderId, status: 'PUBLISHED' }, { weekStart: 1, weekEnd: 1 })\n"
        "  .sort({ weekStart: -1 }).limit(1)\n"
        "db.home_visits.countDocuments({ elderId, monthKey, quotaSlot: { $exists: true } })"),
       ("Khôi phục hồ sơ chờ xóa",
        "db.elders.updateOne({ _id: elderId, status: 'PENDING_DELETE' },\n"
        "  [ { $set: { status: '$statusBeforeDelete', deleteRequestedAt: null } } ])")]),

    S("F10", "Người thân của NCT",
      "Màn hình danh sách người thân ngang quyền của một người cao tuổi: mời thêm người thân bằng mã 6 số + QR, gỡ người khác, tự rời khỏi. "
      "Người thân duy nhất không rời được (chỉ có thể xóa hồ sơ ở F28).",
      uc(5), [P1("Người thân · Nguyễn Văn Cụ",
      card("Lê Văn An (Bạn)", "091****678 · liên kết 12/10/2026", "")
      + card("Lê Thị Bình", "098****321 · liên kết 15/10/2026", "⋮")
      + card("Phạm Thu Hà", "090****222 · liên kết 02/11/2026", "⋮")
      + btn("Mời người thân", "full") + btn("Rời khỏi", "full")
      + dash("Hộp mã mời", '<div class=code>482 913</div>' + qr() + '<p class="c muted">Còn hiệu lực 09:41</p>' + btn("Chia sẻ", "full")))],
      [("Danh sách thành viên", "Card List", "Tên, SĐT che (09x****123), ngày liên kết; dòng của mình có nhãn \"Bạn\". GET /elders/{id}/members."),
       ("Menu ⋮ › Gỡ", "Menu Item", "Không hiện ở dòng của mình. Hộp \"Sau khi gỡ, {tên} không còn xem hồ sơ và không nhận báo động của {NCT}.\" → "
        "DELETE /elders/{id}/members/{userId}."),
       ("Mời người thân", "Button", "POST /elders/{id}/invites → hộp mã mời."),
       ("Hộp mã mời", "Dialog", "Mã 6 số lớn + QR + đếm ngược hiệu lực CFG-21; \"Chia sẻ\" mở share sheet (chỉ gửi mã)."),
       ("Rời khỏi", "Button", "Hộp xác nhận → DELETE /elders/{id}/members/{userId của mình} → F05. Là người thân duy nhất → nút disable + dòng phụ "
        "\"Bạn là người thân duy nhất — chỉ có thể xóa hồ sơ ở Cài đặt\" (link F28). LAST_RELATIVE → dialog câu SRS + \"Xóa hồ sơ\" → F28.")],
      [("elder_links", "RU", "Danh sách liên kết ACTIVE; gỡ / rời → REVOKED."),
       ("users", "R", "Tên, SĐT thành viên."),
       ("invite_codes", "C", "Tạo mã mời 6 số (băm), hiệu lực CFG-21, dùng 1 lần."),
       ("sos_contacts", "UD", "Gỡ người thân khỏi liên hệ SOS và dồn lại thứ tự.")],
      [("Danh sách thành viên",
        "db.elder_links.find({ elderId, status: 'ACTIVE' }, { userId: 1, createdAt: 1 })\n"
        "db.users.find({ _id: { $in: userIds } }, { fullName: 1, phone: 1 })"),
       ("Tạo mã mời",
        "db.invite_codes.insertOne({ codeHash: sha256(code), elderId, createdBy: userId,\n"
        "  expiresAt: now + CFG21, purgeAt: now + 24h })"),
       ("Gỡ / rời khỏi",
        "db.elder_links.countDocuments({ elderId, status: 'ACTIVE' })   // = 1 → LAST_RELATIVE\n"
        "db.elder_links.updateOne({ elderId, userId: targetId, status: 'ACTIVE' },\n"
        "  { $set: { status: 'REVOKED', revokedAt: now, revokedBy: { type: 'USER', id: userId } } })\n"
        "db.sos_contacts.deleteOne({ elderId, userId: targetId })   // rồi dồn lại order")]),

    S("F11", "Liên hệ SOS",
      "Màn hình danh sách liên hệ khẩn cấp có thứ tự (1–5) của người cao tuổi. NCT Free: liên hệ số 1 được gọi điện thật khi NCT bấm SOS. "
      "NCT Premium: SOS gọi tổng đài trực (CFG-19), danh sách dùng cho \"Gọi người tiếp theo\", thẻ y tế và màn xử lý ca. "
      "Lưu xong server gửi SYNC để máy NCT cập nhật (gọi được cả khi máy NCT mất mạng dữ liệu).",
      uc(6), [P1("Liên hệ SOS · Nguyễn Văn Cụ",
      card("1. Lê Văn An · 0912 345 678", "Con trai · Trong app<br><b>Được gọi khi bấm SOS</b>", "↑↓ ✕")
      + card("2. Lê Thị Bình · 0987 654 321", "Con gái · Trong app", "↑↓ ✕")
      + card("3. Phạm Văn Hùng · 0903 111 222", "Hàng xóm · Ngoài app", "↑↓ ✕")
      + btn("+ Thêm liên hệ", "full")
      + dash("Thêm liên hệ khác", inp("Họ tên*", "Phạm Văn Hùng") + inp("Số điện thoại*", "0903111222") + inp("Quan hệ", "Hàng xóm") + btn("Thêm", "full"))
      + btn("Lưu", "full danger"))],
      [("Danh sách liên hệ", "Drag List", "Có thứ tự, kéo-thả (hoặc nút ↑↓) đổi thứ tự; mỗi dòng: tên, SĐT đầy đủ, quan hệ, nhãn \"Trong app\" / \"Ngoài app\". "
        "GET /elders/{id}/sos-contacts."),
       ("Nhãn dòng số 1", "Label", "Free: \"Được gọi khi bấm SOS\". Premium: \"Được gọi khi không gọi được tổng đài\" + banner \"Gói Premium: nút SOS gọi tổng đài trực ElderCare\"."),
       ("Xóa (✕)", "Icon Button", "Bỏ dòng khỏi danh sách; còn 1 dòng → disable, tooltip \"Cần ít nhất 1 liên hệ khẩn cấp\"."),
       ("+ Thêm liên hệ", "Button", "Ẩn khi đủ 5. Chọn người thân trong app hoặc \"Liên hệ khác\"."),
       ("Họ tên*", "Text Box\nString (100)", "Liên hệ ngoài app: V-NAME."),
       ("Số điện thoại*", "Text Box\nNumber (10)", "V-PHONE; không trùng trong danh sách."),
       ("Quan hệ", "Text Box\nString (30)", "≤ 30 ký tự."),
       ("Lưu", "Button", "Enable khi có thay đổi. PUT /elders/{id}/sos-contacts (cả danh sách theo thứ tự) → toast \"Đã lưu. Điện thoại người cao tuổi sẽ cập nhật "
        "trong giây lát.\". SOS_CONTACT_INVALID → dialog (trùng SĐT / thiếu liên hệ / quá 5).")],
      [("sos_contacts", "CRD", "Đọc danh sách; thay toàn bộ danh sách trong 1 transaction (xóa rồi chèn)."),
       ("elder_links, users", "R", "Người thân trong app để chọn làm liên hệ."),
       ("elders", "U", "Tăng syncVersion để máy NCT tải lại (SYNC scope SOS).")],
      [("Danh sách liên hệ", "db.sos_contacts.find({ elderId }).sort({ order: 1 })"),
       ("Người thân trong app để chọn",
        "db.elder_links.find({ elderId, status: 'ACTIVE' }, { userId: 1 })\n"
        "db.users.find({ _id: { $in: userIds } }, { fullName: 1, phone: 1 })"),
       ("Lưu cả danh sách (1 transaction)",
        "db.sos_contacts.deleteMany({ elderId })\n"
        "db.sos_contacts.insertMany(list.map((c, i) => ({ elderId, order: i + 1,\n"
        "  userId: c.userId ?? null, name: c.name, phone: c.phone, relation: c.relation })))\n"
        "db.elders.updateOne({ _id: elderId }, { $inc: { syncVersion: 1 } })")]),
]))

# ===== 2.3 Camera =====
G.append(("2.3 Camera & xem trực tiếp", [
    S("F12", "Camera",
      "Màn hình danh sách camera IP của người cao tuổi kèm trạng thái, xem trực tiếp, sửa, xóa và tạm dừng giám sát camera "
      "(tạm dừng chỉ áp dụng camera; SOS, phát hiện ngã qua điện thoại và vòng tay vẫn hoạt động).",
      uc(10, 14, 15), [P1("Camera · Nguyễn Văn Cụ",
      '<p class=muted>Ngã còn được phát hiện qua điện thoại của người cao tuổi.</p>'
      + card("Phòng khách", "● Hoạt động", btn("Xem") + " ⋮")
      + card("Phòng ngủ", "✘ Mất kết nối từ 08:15", "⋮")
      + card("Hành lang", "Tạm dừng đến 10:30", btn("Bật lại") + " ⋮")
      + row(btn("Tạm dừng giám sát"), btn("+ Thêm camera"))
      + dash("Bottom sheet tạm dừng", sel("Camera", "Tất cả camera") + "<label>Thời lượng</label>"
             + chips("30 phút", "*1 giờ", "2 giờ", "4 giờ", "Đến khi bật lại") + btn("Tạm dừng", "full danger")))],
      [("Dòng phụ đầu trang", "Label", "\"Ngã còn được phát hiện qua điện thoại của người cao tuổi{, và vòng tay — Premium}\"."),
       ("Danh sách camera", "Card List", "Tên + trạng thái: ONLINE \"Hoạt động\" / OFFLINE \"Mất kết nối từ hh:mm\" / PAUSED \"Tạm dừng đến hh:mm\" hoặc \"Tạm dừng\" / "
        "DISABLED \"Bị vô hiệu hóa bởi quản trị viên\". GET /elders/{id}/cameras."),
       ("Xem", "Button", "→ F14; ẩn khi OFFLINE / DISABLED."),
       ("Bật lại", "Button", "Chỉ camera PAUSED: POST /cameras/{id}/resume."),
       ("Menu ⋮", "Menu", "Sửa → F13; Xóa → hộp xác nhận → DELETE /cameras/{id}."),
       ("Tạm dừng giám sát", "Button", "Mở bottom sheet tạm dừng."),
       ("Camera", "Combo Box\nSingle-Choice", "1 camera hoặc \"Tất cả camera\" (gọi cho từng camera, báo lỗi riêng camera thất bại)."),
       ("Thời lượng", "Chip\nSingle-Choice", "30 phút / 1 / 2 / 4 giờ / \"Đến khi bật lại\" → POST /cameras/{id}/pause; hết giờ tự bật lại + NOTI."),
       ("+ Thêm camera", "Button", "→ F13; ẩn khi đủ 4 camera."),
       ("Trạng thái rỗng", "Empty State", "\"Chưa có camera\" + \"Thêm camera\" + nhắc \"Không đặt camera trong phòng tắm/nhà vệ sinh\".")],
      [("cameras", "RUD", "Danh sách, tạm dừng / bật lại, xóa camera."),
       ("jobs", "CU", "Hẹn / hủy job PAUSE_RESUME tự bật lại camera.")],
      [("Danh sách camera",
        "db.cameras.find({ elderId }, { name: 1, status: 1, statusChangedAt: 1, pausedUntil: 1,\n"
        "  disabledReason: 1 }).sort({ name: 1 })"),
       ("Tạm dừng camera",
        "db.cameras.updateOne({ _id: cameraId, status: { $in: ['ONLINE', 'OFFLINE'] } },\n"
        "  { $set: { status: 'PAUSED', pausedUntil, pausedBy: userId, statusChangedAt: now } })\n"
        "db.jobs.insertOne({ type: 'PAUSE_RESUME', runAt: pausedUntil, payload: { cameraId },\n"
        "  dedupeKey: 'PAUSE:' + cameraId, status: 'PENDING', attempts: 0 })"),
       ("Bật lại camera",
        "db.cameras.updateOne({ _id: cameraId, status: 'PAUSED' },\n"
        "  { $set: { status: 'ONLINE', pausedUntil: null, statusChangedAt: now } })\n"
        "db.jobs.updateOne({ dedupeKey: 'PAUSE:' + cameraId, status: 'PENDING' },\n  { $set: { status: 'CANCELLED' } })"),
       ("Xóa camera", "db.cameras.deleteOne({ _id: cameraId, elderId })")]),

    S("F13", "Thêm / sửa camera",
      "Màn hình thêm hoặc sửa camera IP (địa chỉ RTSP hoặc IP + cổng), kiểm tra kết nối kèm ảnh xem trước và xác nhận camera không đặt trong "
      "phòng tắm/nhà vệ sinh. Nút \"Lưu\" chỉ bật khi kiểm tra thành công sau lần sửa thông tin kết nối cuối và đã tick xác nhận.",
      uc(10), [P1("Thêm camera",
      inp("Tên vị trí*", "Phòng khách") + tabs("*Nhập địa chỉ RTSP", "Nhập IP")
      + inp("Địa chỉ RTSP*", "rtsp://192.168.1.20:554/stream1")
      + '<div class=g2><div>' + inp("Tên đăng nhập", "admin") + "</div><div>" + inp("Mật khẩu", "camera01", "", "password") + "</div></div>"
      + "<a style='font-size:14px'>Cách lấy địa chỉ RTSP</a>" + btn("Kiểm tra kết nối", "full")
      + '<div class=img style="min-height:120px"></div><p class="muted c">Ảnh xem trước</p>'
      + cb("Camera không đặt trong phòng tắm/nhà vệ sinh") + btn("Lưu", "full danger"))],
      [("Tên vị trí*", "Text Box\nString (50)", "1–50 ký tự, không trùng camera khác của NCT (lỗi dưới ô)."),
       ("Nhập địa chỉ RTSP / Nhập IP", "Tab", "Chọn cách nhập; IP: ô IP/tên miền (≤ 100) + Cổng (1–65535, mặc định 554)."),
       ("Địa chỉ RTSP*", "Text Box\nString (255)", "Bắt đầu rtsp://, không chứa mật khẩu; sai → \"Địa chỉ RTSP không hợp lệ\"."),
       ("Tên đăng nhập", "Text Box\nString (50)", "Không bắt buộc."),
       ("Mật khẩu", "Password Box", "≤ 64 ký tự, lưu mã hóa; khi sửa để trống = giữ nguyên."),
       ("Cách lấy địa chỉ RTSP", "Hyperlink", "Hướng dẫn theo hãng camera phổ biến."),
       ("Kiểm tra kết nối", "Button", "Spinner ≤ 15 giây → POST /cameras/test → ảnh xem trước. CAM_CONNECT_FAIL → khối lỗi dưới nút, khóa \"Lưu\"."),
       ("Ảnh xem trước", "Image", "Khung hình lấy được từ luồng camera."),
       ("Xác nhận không đặt phòng tắm/WC", "Check Box", "Bắt buộc tick."),
       ("Lưu", "Button", "POST /elders/{id}/cameras hoặc PATCH /cameras/{id} → toast \"Đã lưu camera\" → F12. CAM_LIMIT, CAM_DUPLICATE → dialog.")],
      [("cameras", "CRU", "Kiểm tra giới hạn 4 camera, trùng địa chỉ luồng (rtspKey), trùng tên; thêm / sửa camera (địa chỉ, tài khoản mã hóa).")],
      [("Kiểm tra giới hạn và trùng",
        "db.cameras.countDocuments({ elderId })                     // ≥ 4 → CAM_LIMIT\n"
        "db.cameras.findOne({ rtspKey, _id: { $ne: cameraId } })     // → CAM_DUPLICATE\n"
        "db.cameras.findOne({ elderId, name, _id: { $ne: cameraId } })"),
       ("Thêm camera",
        "db.cameras.insertOne({ elderId, name, rtspUrl: enc(rtspUrl), rtspKey,\n"
        "  username: enc(username), password: enc(password), status: 'ONLINE',\n"
        "  statusChangedAt: now, noBathroomConfirmed: true })"),
       ("Sửa camera (mật khẩu chỉ ghi khi nhập mới)",
        "db.cameras.updateOne({ _id: cameraId, elderId }, { $set: { name, rtspUrl: enc(rtspUrl),\n"
        "  rtspKey, username: enc(username), noBathroomConfirmed: true } })")]),

    S("F14", "Xem trực tiếp",
      "Màn hình xem camera trực tiếp tối đa 5 phút mỗi phiên. Người thân xem được khi đã bật \"Cho phép người thân xem trực tiếp\" (F28) "
      "hoặc khi NCT đang có sự kiện / ca sự cố mở. Máy NCT hiện dòng \"Đang có người xem camera\"; mỗi phiên được ghi nhật ký. Màn chặn chụp màn hình.",
      uc(16), [P1("Phòng khách",
      '<div class=img style="min-height:190px"></div>' + row('<span class=grow style="font:15px Arial">● Trực tiếp</span>',
                                                          '<b style="font:bold 16px Arial">Còn 4:12</b>')
      + btn("Đóng", "full")
      + dash("Khi hết 5 phút", '<p style="font:15px Arial;margin:4px 0">Đã hết 5 phút xem.</p>' + btn("Xem tiếp", "full"))
      + dash("Chưa được phép xem", '<p style="font:14px Arial;margin:4px 0">Chưa bật cho phép xem trực tiếp.</p>' + btn("Bật cho phép xem", "full")))],
      [("Trình phát", "Video Player", "Vào màn → POST /cameras/{id}/live-sessions → phát URL HLS trả về (token theo phiên). Lỗi phát 10 giây → "
        "\"Không phát được hình ảnh. Thử lại?\". FLAG_SECURE."),
       ("Tên camera", "Label", "Tên vị trí trên thanh tiêu đề."),
       ("Đồng hồ còn lại", "Label", "Đếm ngược từ 5:00; hết giờ dừng phát, hiện \"Đã hết 5 phút xem\"."),
       ("Xem tiếp", "Button", "Tạo phiên mới (POST /cameras/{id}/live-sessions)."),
       ("Đóng", "Button", "Dừng phát, quay lại màn trước."),
       ("Bật cho phép xem", "Button", "Khi LIVE_NOT_ALLOWED: khối câu SRS + nút → F28. Camera OFFLINE/PAUSED → \"Camera hiện không hoạt động.\"")],
      [("cameras", "R", "Trạng thái camera, địa chỉ luồng."),
       ("elders", "R", "Cài đặt liveViewAllowed."),
       ("events, incident_cases", "R", "Có sự kiện / ca đang mở thì cho xem bất kể cài đặt."),
       ("live_sessions", "C", "Tạo phiên xem 5 phút (viewerType USER)."),
       ("access_logs", "C", "Ghi nhật ký LIVE_VIEW.")],
      [("Kiểm tra quyền xem",
        OPEN_DEF + "db.elders.findOne({ _id: elderId }, { liveViewAllowed: 1 })\n"
        f"db.events.countDocuments({{ elderId, status: {{ $in: {OPEN_EV} }} }})\n"
        "db.incident_cases.countDocuments({ elderId, isOpen: true })"),
       ("Tạo phiên xem",
        "db.live_sessions.insertOne({ cameraId, elderId, viewerType: 'USER', viewerId: userId,\n"
        "  reason: hasOpenEvent ? 'EVENT' : 'SETTING', tokenHash, expiresAt: now + 5min })"),
       ("Ghi nhật ký truy cập",
        "db.access_logs.insertOne({ at: now, actor: { type: 'USER', id: userId, role: 'FAMILY' },\n"
        "  action: 'LIVE_VIEW', elderId, target: { dataType: 'CAMERA', id: cameraId },\n"
        "  channel: 'APP', ip, purgeAt })")]),
]))

# ===== 2.4 Báo động & sự kiện =====
F15_FREE = (
    '<div class=alarm><div class=a1>NGÃ <span>Lần báo 2</span></div>Nguyễn Văn Cụ · 09:40<br>Camera Phòng khách + Điện thoại</div>'
    + '<div class=img style="min-height:150px"></div><p class="muted c">Ảnh khoảnh khắc ngã</p>'
    + '<button class="big">TÔI ĐANG XỬ LÝ</button>'
    + row(btn("Gọi ông"), btn("Gọi 115"), btn("Xem trực tiếp")))
F15_ESC = (
    '<div class=band>TRUNG TÂM CHƯA CÓ NHÂN VIÊN NHẬN CA sau 2 phút — đã báo quản trị viên. Hãy kiểm tra bà Mẫu ngay.</div>'
    + '<div class=alarm><div class=a1>NGÃ <span>Lần báo 1</span></div>Trần Thị Mẫu · 09:38<br>Vòng tay · 12 ngõ 34 Trần Phú</div>'
    + '<button class="big">TÔI ĐÃ BIẾT</button>'
    + row(btn("Gọi bà"), btn("Gọi 115"), btn("Gọi tổng đài"), wrap=True) + row(btn("Thẻ y tế"), btn("Xem trực tiếp")))
F16_FREE = (
    chip("Đã xác nhận", "on") + '<div style="font:bold 16px Arial;margin:6px 0 2px">NGÃ · 03/12/2026 09:40</div>'
    + '<div class=muted>Camera Phòng khách + Điện thoại</div><div class=img style="min-height:120px;margin-top:6px"></div>'
    + kv("Người xác nhận", "Lê Văn An · 09:46") + kv("Phản hồi", "5 phút 27 giây")
    + tl(("", "09:40:12 Phát hiện ngã (camera, điện thoại)"), ("", "09:40:42 Ông chưa bấm Tôi ổn"),
         ("", "09:40:43 Báo động lượt 1"), ("", "09:45:43 Báo động lượt 2"), ("cur", "09:46:10 Lê Văn An đang xử lý"))
    + row(btn("Gọi ông"), btn("Xem trực tiếp")) + btn("ĐÓNG SỰ KIỆN", "full danger")
    + dash("Bottom sheet đóng sự kiện", rb("Báo nhầm") + rb("Hỗ trợ từ xa") + rb("Có người tới hỗ trợ", True) + rb("Đưa đi viện")
           + rb("Đã gọi 115") + rb("Khác") + inp("Ghi chú", "Ông trượt chân, đã đỡ dậy") + btn("Đóng sự kiện", "full danger")))
F16_PREM = (
    chip("Đang xử lý · NV Trần Lan", "on") + '<div style="font:bold 16px Arial;margin:6px 0 2px">NGÃ · 09:38 · Ca C-0142</div>'
    + '<div class=muted>Vòng tay + Camera Phòng ngủ</div>'
    + steps(("done", "Đã tiếp nhận"), ("done", "Nhân viên xử lý"), ("on", "Đã điều đội"), ("", "Đội đã tới"), ("", "Đã đóng"))
    + card("Nhân viên: Trần Lan", "Nhận ca lúc 09:39", btn("Gọi tổng đài"))
    + card("Đội hỗ trợ Hà Đông", "Đang đến · gọi lúc 09:43", "")
    + cap("Tiến trình", '<span class=muted>● trực tiếp</span>')
    + tl(("", "09:38:12 Phát hiện ngã (vòng tay, camera)"), ("", "09:38:42 Bà chưa bấm Tôi ổn — chuyển trung tâm"),
         ("", "09:39:05 NV Trần Lan nhận ca"), ("", "09:39:40 Đã gọi bà: đau hông, tỉnh táo"), ("", "09:41:20 Chuyên viên đã tư vấn"),
         ("cur", "09:43:00 Đã điều đội hỗ trợ · đang đến"), ("todo", "Đội tới nơi"), ("todo", "Đóng ca"))
    + row(btn("Gọi bà"), btn("Camera"), btn("Thẻ y tế")))

G.append(("2.4 Báo động & sự kiện", [
    S("F15", "Báo động toàn màn hình",
      "Màn hình báo động toàn màn hình kèm chuông, mở bằng full-screen intent kể cả khi khóa máy. Chỉ mở bởi push ALARM (R-20): sự kiện của NCT Free "
      "(hình trái) hoặc ca của NCT Premium đã leo thang vì quá CFG-18 chưa có nhân viên nhận (hình phải). Server gửi lại mỗi CFG-02 tới khi có người thân "
      "xác nhận hoặc (leo thang) nhân viên nhận ca. Ca Premium chưa leo thang không mở màn này mà mở thẳng F16.",
      uc(21, 55), [P1("", F15_FREE, back=False), P1("", F15_ESC, back=False)],
      [("Dải leo thang", "Banner", "Chỉ khi escalated = \"1\": \"Trung tâm chưa có nhân viên nhận ca sau {CFG-18} phút — đã báo quản trị viên. Hãy kiểm tra {tên} ngay.\""),
       ("Loại báo động", "Label", "Chữ lớn: NGÃ (kèm nguồn Camera {tên} / Điện thoại / Vòng tay) / SOS / CHỈ SỐ BẤT THƯỜNG (chỉ leo thang Premium); nhãn \"THỬ\" khi báo động thử."),
       ("Tên NCT, thời điểm, lần báo", "Label", "\"Lần báo {round+1}\" khi round ≥ 1."),
       ("Vị trí", "Label + Link", "Tên camera / \"Mở bản đồ\" (SOS có tọa độ) / địa chỉ nhà."),
       ("Ảnh / giá trị chỉ số", "Image / Label", "Ảnh ngã từ camera hoặc giá trị chỉ số (VITALS) — tải sau khi mở màn (GET /events/{id})."),
       ("TÔI ĐANG XỬ LÝ / TÔI ĐÃ BIẾT", "Button", "Free: \"TÔI ĐANG XỬ LÝ\"; leo thang: \"TÔI ĐÃ BIẾT\". POST /events/{id}/ack → dừng chuông lặp cho mọi người thân → F16 "
        "(leo thang: ca vẫn chờ nhân viên nhận). Chế độ THỬ: chỉ đóng màn. EVENT_ALREADY_ACK → dialog \"{Tên} đã nhận xử lý lúc hh:mm\" → F16; "
        "EVENT_CLOSED → dialog \"Sự kiện đã kết thúc.\" → F16."),
       ("Gọi {NCT} / Gọi 115", "Button", "Mở trình gọi điện."),
       ("Xem trực tiếp", "Button", "Hiện khi có camera ONLINE → F14."),
       ("Thẻ y tế / Gọi tổng đài", "Button", "Chỉ Premium: F24 (dùng bản đệm khi mất mạng) / gọi số CFG-19."),
       ("Chuông", "Sound", "Kêu tới khi chạm màn hoặc 60 giây mỗi lượt. Nhận NOTI CASE_TAKEN khi đang kêu → dừng chuông, đóng màn, mở F16 (R-11). "
        "GET thất bại → vẫn hiện dữ liệu từ push + các nút.")],
      [("events", "RU", "Đọc chi tiết sự kiện; ghi xác nhận (người tới trước thắng — QT-15)."),
       ("incident_cases", "RU", "Ca leo thang: ghi familyAck và mốc FAMILY_ACK vào dòng thời gian."),
       ("jobs", "U", "Hủy job ALARM_REPEAT để dừng chuông lặp."),
       ("files", "R", "Ảnh khoảnh khắc ngã."),
       ("cameras", "R", "Tên camera, camera ONLINE để hiện nút xem trực tiếp.")],
      [("Chi tiết sự kiện",
        "db.events.findOne({ _id: eventId }, { type: 1, source: 1, sources: 1, status: 1,\n"
        "  detectedAt: 1, repeatCount: 1, media: 1, detail: 1, sos: 1, caseId: 1 })"),
       ("Xác nhận sự kiện Free (người tới trước thắng)",
        "db.events.findOneAndUpdate({ _id: eventId, status: 'ALERTING' },\n"
        "  { $set: { status: 'ACKNOWLEDGED', ackAt: now, ackByUserId: userId } })\n"
        "// null → EVENT_ALREADY_ACK hoặc EVENT_CLOSED"),
       ("Xác nhận khi leo thang (Premium)",
        "db.events.updateOne({ _id: eventId, ackAt: null },\n  { $set: { ackAt: now, ackByUserId: userId } })\n"
        "db.incident_cases.updateOne({ _id: caseId, familyAck: null }, {\n"
        "  $set: { familyAck: { userId, at: now } },\n"
        "  $push: { timeline: { at: now, kind: 'FAMILY_ACK',\n"
        "    by: { type: 'USER', id: userId, name }, visibleToFamily: true } } })"),
       ("Dừng chuông lặp",
        "db.jobs.updateOne({ dedupeKey: 'ALARM:' + eventId, status: 'PENDING' },\n  { $set: { status: 'CANCELLED' } })")]),

    S("F16", "Chi tiết sự kiện & tiến trình ca",
      "Màn hình chi tiết một sự kiện. NCT Free (hình trái): dòng thời gian sự kiện, người xác nhận và nút \"Đóng sự kiện\" chọn kết quả. "
      "NCT Premium (hình phải): người thân chỉ xem tiến trình ca sự cố do trung tâm xử lý theo thời gian thực (Socket.IO namespace /family, "
      "mất kết nối thì đọc lại mỗi 10 giây), không đóng ca. Phần ảnh/clip chặn chụp màn hình.",
      uc(22, 23, 56), [P1("Sự cố · Nguyễn Văn Cụ", F16_FREE), P1("Sự cố · Trần Thị Mẫu", F16_PREM)],
      [("Phần chung", "Group", ""),
       ("Đầu trang", "Label + Chip", "Loại, nguồn (nhiều nguồn khi đã gộp), trạng thái, thời điểm; Premium thêm mã ca. GET /events/{id}; có caseId → GET /cases/{id}."),
       ("Ảnh / clip", "Image / Video", "Ngã camera: GET /files/{fileId}; FILE_EXPIRED → khung xám \"Ảnh/clip đã hết hạn lưu trữ\"."),
       ("Chỉ số / vị trí / ghi chú", "Label", "Giá trị chỉ số lúc sự kiện (VITALS); vị trí + \"Mở bản đồ\" (SOS); \"NCT bấm Tôi ổn lúc hh:mm:ss\" khi bấm muộn."),
       ("Gọi {NCT} / Xem trực tiếp", "Button", "Gọi điện; xem trực tiếp khi sự kiện đang mở và có camera ONLINE → F14."),
       ("Bố cục Free", "Group", ""),
       ("Người xác nhận & dòng thời gian", "Label + Timeline", "Người xác nhận, thời điểm, thời gian phản hồi; các mốc phát hiện → đếm ngược → báo động lượt n → xác nhận → đóng."),
       ("TÔI ĐANG XỬ LÝ", "Button", "Khi ALERTING: POST /events/{id}/ack."),
       ("Đóng sự kiện", "Button", "Khi ALERTING / ACKNOWLEDGED: mở bottom sheet."),
       ("Kết quả*", "Radio Button", "Báo nhầm / Hỗ trợ từ xa / Có người tới hỗ trợ / Đưa đi viện / Đã gọi 115 / Khác (6 outcome dùng chung với ca — R-14)."),
       ("Ghi chú", "Text Box\nString (500)", "Bắt buộc khi \"Khác\"; ≤ 500 ký tự. Xác nhận → POST /events/{id}/resolve → toast \"Đã đóng sự kiện\"; EVENT_CLOSED → dialog."),
       ("Bố cục Premium (chỉ xem)", "Group", ""),
       ("Thanh bước", "Step Bar", "Đã tiếp nhận (WAITING) → Nhân viên xử lý (IN_PROGRESS) → Đã điều đội (DISPATCHED) → Đội đã tới (ON_SITE) → Đã đóng (CLOSED)."),
       ("Dải \"Leo thang\"", "Banner", "Khi ESCALATED: \"Chưa có nhân viên nhận ca — đã báo quản trị viên\" + \"TÔI ĐÃ BIẾT\" (POST /events/{id}/ack) nếu chưa ai xác nhận."),
       ("Thẻ nhân viên xử lý", "Card", "Sau IN_PROGRESS: tên, \"Nhận ca lúc hh:mm\", nút \"Gọi tổng đài\" (CFG-19)."),
       ("Thẻ điều đội", "Card List", "Mỗi lượt: đội, trạng thái Đã gọi đội / Đang đến / Đã đến / Hoàn tất / Đã hủy, thời điểm."),
       ("Dòng thời gian realtime", "Timeline", "Mới nhất ở trên khi cập nhật; mốc hệ thống + ghi chú nhân viên có cờ hiển thị cho người thân + \"Chuyên viên đã tư vấn\" "
        "(không nội dung). Socket.IO case.updated; rời màn → case.unsubscribe; mất socket → GET /cases/{id} mỗi 10 giây."),
       ("Kết quả khi đóng", "Label", "Khi CLOSED: Báo nhầm / Hỗ trợ từ xa / Hỗ trợ tại chỗ / Chuyển viện / Đã gọi 115 / Khác + tóm tắt; toast \"Trung tâm đã đóng ca\"."),
       ("Đặt lịch chăm sóc theo dõi", "Hyperlink", "Khi CLOSED và chưa có lượt chăm sóc nguồn CENTER cho ca → F27.")],
      [("events", "RU", "Chi tiết sự kiện; xác nhận, đóng sự kiện Free (RESOLVED + outcome)."),
       ("incident_cases", "R", "Tiến trình ca: trạng thái, người xử lý, dòng thời gian (chỉ mục cho phép người thân xem)."),
       ("dispatches", "R", "Các lượt điều đội của ca."),
       ("users, cms_users", "R", "Tên người xác nhận, tên nhân viên xử lý."),
       ("files", "R", "Ảnh/clip sự kiện còn hạn lưu (CFG-07)."),
       ("access_logs", "C", "Ghi nhật ký VIEW_EVENT_MEDIA khi mở ảnh/clip."),
       ("jobs", "U", "Hủy ALARM_REPEAT khi đóng thẳng từ ALERTING."),
       ("home_visits", "R", "Kiểm tra đã có lượt chăm sóc nguồn CENTER cho ca.")],
      [("Chi tiết sự kiện và người xác nhận",
        "db.events.findOne({ _id: eventId, elderId })\n"
        "db.users.findOne({ _id: event.ackByUserId }, { fullName: 1 })"),
       ("Tiến trình ca (lọc mục cho người thân)",
        "db.incident_cases.aggregate([ { $match: { _id: caseId, elderId } },\n"
        "  { $project: { status: 1, handlerId: 1, takenAt: 1, escalatedAt: 1, outcome: 1,\n"
        "      closedAt: 1, timeline: { $filter: { input: '$timeline',\n"
        "        cond: { $ne: ['$$this.kind', 'CONSULT_REQUESTED'] } } } } } ])\n"
        "// mục visibleToFamily = false: server bỏ text, giữ nhãn mốc"),
       ("Lượt điều đội",
        "db.dispatches.find({ caseId }, { team: 1, status: 1, calledAt: 1, enRouteAt: 1,\n"
        "  arrivedAt: 1, doneAt: 1 }).sort({ calledAt: 1 })"),
       ("Mở ảnh/clip",
        "db.files.findOne({ _id: fileId, elderId, purgeAt: { $gt: now } })   // null → FILE_EXPIRED\n"
        "db.access_logs.insertOne({ at: now, actor: { type: 'USER', id: userId, role: 'FAMILY' },\n"
        "  action: 'VIEW_EVENT_MEDIA', elderId, target: { dataType: 'FILE', id: fileId },\n"
        "  channel: 'APP', ip, purgeAt })"),
       ("Đóng sự kiện Free",
        "db.events.findOneAndUpdate(\n  { _id: eventId, status: { $in: ['ALERTING', 'ACKNOWLEDGED'] } },\n"
        "  { $set: { status: 'RESOLVED', resolvedAt: now, resolvedByUserId: userId,\n"
        "      outcome, resolveNote: enc(note) } })\n"
        "db.jobs.updateOne({ dedupeKey: 'ALARM:' + eventId, status: 'PENDING' },\n  { $set: { status: 'CANCELLED' } })"),
       ("Gợi ý đặt lịch theo dõi", "db.home_visits.countDocuments({ caseId, origin: 'CENTER' })")]),

    S("F17", "Lịch sử sự kiện",
      "Màn hình lịch sử sự kiện của người cao tuổi (mới nhất trước, 20 sự kiện/trang) có bộ lọc loại, trạng thái, kết quả và khoảng ngày; "
      "chạm một dòng → F16. Lọc \"Chỉ số\" chỉ hiện khi NCT từng dùng Premium.",
      uc(23), [P1("Lịch sử sự kiện · Trần Thị Mẫu",
      chips("*Tất cả", "Ngã", "Chỉ số", "SOS")
      + '<div class=g2><div>' + sel("", "Mọi trạng thái") + "</div><div>" + sel("", "Mọi kết quả") + "</div></div>"
      + inp("", "03/11/2026 – 03/12/2026")
      + card("NGÃ · Vòng tay + Camera", "03/12 09:38 · Đang xử lý · Trung tâm xử lý")
      + card("CHỈ SỐ · Vòng tay", "28/11 02:15 · Đã đóng — Hỗ trợ từ xa<br>Trung tâm xử lý · phản hồi 48 giây")
      + card("SOS · Nút SOS", "20/11 20:05 · Đã đóng — Báo nhầm<br>Trung tâm xử lý · phản hồi 1 phút 05 giây")
      + card("NGÃ · Điện thoại", "12/11 06:05 · NCT tự hủy (Tôi ổn)")
      + '<p class=c><a style="font-size:15px">Xem thống kê</a></p>')],
      [("Loại", "Chip\nSingle-Choice", "Tất cả / Ngã / Chỉ số / SOS (\"Chỉ số\" chỉ khi NCT từng Premium)."),
       ("Trạng thái", "Combo Box\nSingle-Choice", "Tất cả / Đang mở (status=open — R-21) / Đã kết thúc."),
       ("Kết quả", "Combo Box\nSingle-Choice", "Tất cả / Báo nhầm / Hỗ trợ từ xa / Hỗ trợ tại chỗ / Chuyển viện / Đã gọi 115 / Khác."),
       ("Khoảng ngày", "Date Range Picker", "Mặc định 30 ngày gần nhất."),
       ("Danh sách sự kiện", "Card List", "Loại, nguồn, thời điểm, trạng thái/kết quả, người xác nhận hoặc \"Trung tâm xử lý\", thời gian phản hồi → F16. "
        "GET /elders/{id}/events?type&status&outcome&from&to&page; cuộn tới cuối tải trang kế tiếp. Rỗng: \"Chưa có sự kiện nào trong khoảng thời gian này.\""),
       ("Xem thống kê", "Hyperlink", "→ F18 với cùng khoảng ngày.")],
      [("events", "R", "Danh sách sự kiện theo bộ lọc, phân trang 20."),
       ("users", "R", "Tên người xác nhận (Free)."),
       ("incident_cases", "R", "Thời điểm tạo / nhận ca để tính thời gian phản hồi Premium.")],
      [("Danh sách sự kiện theo bộ lọc",
        "db.events.find({ elderId, type, outcome, detectedAt: { $gte: from, $lte: to } },\n"
        "  { type: 1, sources: 1, status: 1, detectedAt: 1, alertingAt: 1, ackAt: 1,\n"
        "    ackByUserId: 1, outcome: 1, caseId: 1 })\n"
        "  .sort({ detectedAt: -1 }).skip(page * 20).limit(20)"),
       ("Lọc \"Đang mở\" (status=open)",
        OPEN_DEF + f"{{ elderId, $or: [ {{ status: {{ $in: {OPEN_EV} }} }},\n"
        "                  { caseId: { $in: openCaseIds } } ] }"),
       ("Thời gian phản hồi Premium",
        "db.incident_cases.find({ _id: { $in: caseIds } }, { createdAt: 1, takenAt: 1, status: 1 })")]),

    S("F18", "Thống kê sự cố",
      "Màn hình thống kê sự cố bằng biểu đồ cho cả hai gói: chọn khoảng 7 / 30 / 90 ngày hoặc tùy chọn (≤ 365 ngày) và nhóm theo ngày / tuần / tháng; "
      "4 thẻ số, biểu đồ cột chồng theo loại, biểu đồ tròn sự kiện ngã theo nguồn và biểu đồ theo giờ trong ngày. NCT Free không có chuỗi \"Chỉ số\" và nguồn \"Vòng tay\".",
      uc(24), [P1("Thống kê sự cố · Trần Thị Mẫu",
      chips("7 ngày", "*30 ngày", "90 ngày", "Tùy chọn") + chips("Ngày", "*Tuần", "Tháng")
      + '<div class=g2>' + tile("Tổng sự cố", "6") + tile("NCT tự hủy (Tôi ổn)", "2")
      + tile("Báo nhầm", "50,0 %") + tile("Phản hồi TB", "1 phút 10 giây") + "</div>"
      + cap("Sự cố theo loại") + stacked_chart([(1, 0, 0), (2, 1, 0), (0, 0, 1), (1, 0, 0)], ["T1", "T2", "T3", "T4"], ["Ngã", "Chỉ số", "SOS"])
      + cap("Sự kiện ngã theo nguồn") + pie_chart([("Camera", 2), ("Điện thoại", 1), ("Vòng tay", 3)])
      + cap("Theo giờ trong ngày") + bar_chart([2, 0, 1, 1, 2, 0], ["0–3", "4–7", "8–11", "12–15", "16–19", "20–23"], vmax=3)
      + '<p class=c><a style="font-size:15px">Xem danh sách</a></p>')],
      [("Khoảng thời gian", "Chip\nSingle-Choice", "7 / 30 (mặc định) / 90 ngày / Tùy chọn (≤ 365 ngày); đổi → tải lại."),
       ("Nhóm theo", "Chip\nSingle-Choice", "Ngày / Tuần / Tháng. GET /elders/{id}/event-stats?from&to&groupBy=day|week|month."),
       ("Thẻ số", "Tile", "Tổng sự cố · NCT tự hủy (\"Tôi ổn\") · Báo nhầm % = (CANCELLED_BY_ELDER + FALSE_ALARM) / sự kiện đã kết thúc, 1 chữ số thập phân · "
        "Thời gian phản hồi TB (Free: tới khi người thân xác nhận; Premium: tới khi nhân viên nhận ca)."),
       ("Sự cố theo loại", "Stacked Bar Chart", "Cột chồng Ngã / Chỉ số / SOS theo kỳ; chạm cột → tooltip số từng loại."),
       ("Sự kiện ngã theo nguồn", "Pie Chart", "Camera / Điện thoại / Vòng tay + số và % (sự kiện gộp đếm cho mọi nguồn có trong danh sách)."),
       ("Theo giờ trong ngày", "Bar Chart", "Phân bố theo khung giờ 0–23 (giờ Việt Nam)."),
       ("Xem danh sách", "Hyperlink", "→ F17 với cùng khoảng ngày."),
       ("Trạng thái rỗng", "Empty State", "\"Chưa có sự cố nào trong khoảng này — tốt lắm!\" (giữ trục biểu đồ rỗng).")],
      [("events", "R", "Gộp nhóm sự kiện theo kỳ × loại, theo nguồn, theo giờ; tỷ lệ báo nhầm, thời gian phản hồi Free."),
       ("incident_cases", "R", "Thời gian phản hồi Premium (takenAt − createdAt).")],
      [("Sự cố theo kỳ × loại",
        "db.events.aggregate([\n  { $match: { elderId, detectedAt: { $gte: from, $lte: to } } },\n"
        "  { $group: { _id: { k: { $dateTrunc: { date: '$detectedAt', unit: groupBy,\n"
        "      timezone: 'Asia/Ho_Chi_Minh' } }, type: '$type' }, n: { $sum: 1 } } },\n"
        "  { $sort: { '_id.k': 1 } } ])"),
       ("Sự kiện ngã theo nguồn",
        "db.events.aggregate([\n  { $match: { elderId, type: 'FALL', detectedAt: { $gte: from, $lte: to } } },\n"
        "  { $unwind: '$sources' },\n  { $group: { _id: '$sources.source', n: { $sum: 1 } } } ])"),
       ("Theo giờ trong ngày",
        "db.events.aggregate([\n  { $match: { elderId, detectedAt: { $gte: from, $lte: to } } },\n"
        "  { $group: { _id: { $hour: { date: '$detectedAt', timezone: 'Asia/Ho_Chi_Minh' } },\n"
        "      n: { $sum: 1 } } } ])"),
       ("Tỷ lệ báo nhầm và phản hồi TB (Free)",
        "db.events.aggregate([\n  { $match: { elderId, detectedAt: { $gte: from, $lte: to },\n"
        "      status: { $in: ['RESOLVED', 'CANCELLED_BY_ELDER', 'HANDED_OVER'] } } },\n"
        "  { $group: { _id: null, ended: { $sum: 1 },\n"
        "      fa: { $sum: { $cond: [ { $or: [ { $eq: ['$outcome', 'FALSE_ALARM'] },\n"
        "        { $eq: ['$status', 'CANCELLED_BY_ELDER'] } ] }, 1, 0 ] } },\n"
        "      resp: { $avg: { $subtract: ['$ackAt', '$alertingAt'] } } } } ])"),
       ("Phản hồi TB (Premium)",
        "db.incident_cases.aggregate([\n  { $match: { elderId, createdAt: { $gte: from, $lte: to },\n"
        "      takenAt: { $ne: null } } },\n"
        "  { $group: { _id: null, resp: { $avg: { $subtract: ['$takenAt', '$createdAt'] } } } } ])")]),
]))

# ===== 2.5 Gói Premium & thanh toán =====
CMP = ("<table class=cmp><tr><th>Chức năng</th><th>Free</th><th>Premium</th></tr>"
       + "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in (
           ("Ngã qua điện thoại, camera", "✔", "✔"), ("Vòng tay nhịp tim, SpO2, ngã", "—", "✔"),
           ("SOS gọi", "Người thân", "Tổng đài"), ("Báo người thân", "Chuông lặp", "Thông báo + tiến trình"),
           ("Trung tâm xử lý & điều đội", "—", "✔"), ("Hồ sơ sức khỏe, thẻ y tế", "—", "✔"),
           ("Báo cáo tuần + chuyên viên", "—", "✔"), ("Chăm sóc tại nhà", "—", "2 lượt/tháng"),
           ("Thống kê sự cố", "✔", "✔"))) + "</table>")
F20_PAY = (
    '<div style="font:bold 15px Arial">Nguyễn Văn Cụ · Gói Premium</div>' + cap("1. Chọn thời hạn")
    + rb("1 tháng — 300.000 đ") + rb("6 tháng — 1.500.000 đ", True) + rb("12 tháng — 2.700.000 đ")
    + '<p class=muted>Hiệu lực mới: đến 03/06/2027</p>'
    + cb("Tôi đồng ý để nhân viên trung tâm ElderCare xem camera trực tiếp của Nguyễn Văn Cụ <strong>chỉ khi có ca sự cố đang mở</strong>; mọi lượt xem được ghi nhật ký")
    + cb('Tôi đã đọc <a style="font-size:15px">điều khoản gói Premium</a>')
    + cap("2. Chọn cổng thanh toán")
    + '<div class=g2>' + tile("", "VNPay", "Thẻ ATM / QR", "pick") + tile("", "MoMo", "Ví MoMo") + "</div>"
    + kv("Số tiền", "<b>1.500.000 đ</b>") + btn("Thanh toán 1.500.000 đ", "full danger")
    + '<p class="muted c">Đơn có hiệu lực 15 phút.</p>')
F20_RES = (
    '<p class=c style="font:15px Arial">⏳ Đang chờ xác nhận từ VNPay…</p>'
    + dash("Thành công", '<p style="font:bold 15px Arial;margin:4px 0">✔ Đã kích hoạt Premium cho Nguyễn Văn Cụ đến 03/06/2027</p>'
           '<div class=muted>Bước tiếp theo: trung tâm sẽ gửi vòng tay; khi nhận vòng, ghép trên máy người cao tuổi (Cài đặt → Kết nối vòng tay).</div>'
           + btn("Về trang người cao tuổi", "full"))
    + dash("Không thành công", '<p style="font:bold 15px Arial;margin:4px 0">✘ Thanh toán không thành công</p>'
           '<div class=muted>Giao dịch bị hủy tại cổng thanh toán.</div>' + btn("Thử lại", "full"))
    + dash("Đơn hết hạn", '<p style="font:bold 15px Arial;margin:4px 0">⌛ Đơn thanh toán đã hết hạn.</p>'
           '<div class=muted>Vui lòng tạo đơn mới.</div>' + btn("Tạo đơn mới", "full"))
    + dash("Chưa có xác nhận sau 60 giây", '<div class=muted>Chưa nhận được xác nhận từ cổng thanh toán. Hệ thống sẽ tự cập nhật và gửi thông báo cho bạn.</div>'
           + row(btn("Kiểm tra lại"), btn("Về trang chủ"))))

G.append(("2.5 Gói Premium & thanh toán", [
    S("F19", "Gói dịch vụ",
      "Màn hình gói dịch vụ của một người cao tuổi: gói hiện tại và hạn Premium, bảng so sánh Free ↔ Premium, các gói 1 / 6 / 12 tháng đang mở bán "
      "(giá do Admin đặt trên CMS) và nút nâng cấp / gia hạn. Mở từ F09, F28, khi chạm mục bị khóa hoặc thông báo nhắc gia hạn.",
      uc(30, 32), [P1("Gói dịch vụ · Nguyễn Văn Cụ",
      card("Gói hiện tại: " + FREE, '<div class=muted>Nâng cấp để có vòng tay và trung tâm xử lý sự cố 24/7.</div>', "")
      + CMP + cap("Chọn thời hạn")
      + '<div class=g3>' + tile("1 tháng", "300.000 đ", "300.000 đ/tháng") + tile("6 tháng", "1.500.000 đ", "250.000 đ/tháng<br><span style='font-weight:bold'>Tiết kiệm 17%</span>", "pick")
      + tile("12 tháng", "2.700.000 đ", "225.000 đ/tháng<br><span style='font-weight:bold'>Tiết kiệm 25%</span>") + "</div>"
      + btn("Nâng cấp Premium", "full danger") + '<p class=c><a style="font-size:15px">Lịch sử giao dịch</a></p>'
      + '<p class="muted c">Thanh toán qua VNPay hoặc MoMo. Giá tính cho 1 người cao tuổi.</p>')],
      [("Thẻ gói hiện tại", "Card", "Free / Premium, \"Hiệu lực đến dd/MM/yyyy\", \"còn {n} ngày\" (nổi bật khi ≤ 7), lần gia hạn gần nhất; Free từng Premium: "
        "\"Premium đã hết hạn ngày … — dữ liệu được giữ\". GET /elders/{id}/subscription."),
       ("Bảng so sánh", "Table", "Các dòng của ma trận gói SRS (nguồn phát hiện ngã, vòng tay & chỉ số, SOS gọi ai, cách báo người thân, trung tâm & điều đội, hồ sơ & thẻ y tế, "
        "báo cáo tuần, chăm sóc tại nhà {CFG-27} lượt/tháng, thống kê); ✔ / —."),
       ("Gói đang mở bán", "Tile\nSingle-Choice", "1 / 6 / 12 tháng: giá, giá quy đổi/tháng, nhãn \"Tiết kiệm {x}%\". GET /plans. Không có gói → khối \"Hiện chưa mở bán gói Premium\"."),
       ("Nâng cấp Premium / Gia hạn", "Button", "Free: \"Nâng cấp Premium\"; Premium: \"Gia hạn\" → F20 (mang gói đã chọn). Ẩn khi không có gói mở bán."),
       ("Lịch sử giao dịch", "Hyperlink", "→ F21."),
       ("Dòng phụ", "Label", "\"Thanh toán qua VNPay hoặc MoMo. Giá tính cho 1 người cao tuổi.\"")],
      [("elders", "R", "Gói hiện tại, premiumUntil."),
       ("subscriptions", "R", "Giai đoạn Premium gần nhất (bắt đầu, hết hạn, lần gia hạn)."),
       ("plans", "R", "Các gói đang bán (active) và giá."),
       ("configs", "R", "CFG-27 số lượt chăm sóc miễn phí / tháng cho bảng so sánh.")],
      [("Gói hiện tại",
        "db.elders.findOne({ _id: elderId }, { plan: 1, premiumUntil: 1 })\n"
        "db.subscriptions.find({ elderId }, { status: 1, startAt: 1, endAt: 1, expiredAt: 1 })\n"
        "  .sort({ startAt: -1 }).limit(1)"),
       ("Gói đang mở bán",
        "db.plans.find({ active: true }, { name: 1, months: 1, price: 1, description: 1 })\n  .sort({ sort: 1 })"),
       ("Số lượt chăm sóc miễn phí", "db.configs.findOne({ key: 'CFG-27' }, { value: 1 })")]),

    S("F20", "Thanh toán",
      "Màn hình thanh toán 3 bước cho 2 mục đích: mua/gia hạn Premium (SUBSCRIPTION, từ F19) và mua lượt chăm sóc thêm (EXTRA_VISIT, từ F27 — bỏ bước 1). "
      "Hình trái: bước 1 chọn thời hạn + đồng ý (lần đầu nâng cấp) và bước 2 chọn VNPay/MoMo; hình phải: bước 3 kết quả. "
      "Premium chỉ được mở khóa khi server nhận IPN hợp lệ — bước 3 luôn đọc trạng thái từ server, không dựa vào tham số deep link.",
      uc(31, 73), [P1("Thanh toán", F20_PAY), P1("Kết quả thanh toán", F20_RES, back=False)],
      [("Bước 1 — Chọn thời hạn", "Group", ""),
       ("Thời hạn", "Radio Button", "1 / 6 / 12 tháng, giá từ GET /plans."),
       ("Hiệu lực mới", "Label", "Đang Premium → cộng dồn từ premiumUntil; Free → từ hôm nay."),
       ("Đồng ý trung tâm xem camera", "Check Box", "Chỉ lần đầu nâng cấp, bắt buộc: nhân viên chỉ xem camera khi có ca sự cố đang mở, mọi lượt xem được ghi nhật ký (D-36)."),
       ("Điều khoản gói Premium", "Check Box + Hyperlink", "Chỉ lần đầu nâng cấp, bắt buộc."),
       ("Bước 2 — Chọn cổng", "Group", ""),
       ("VNPay / MoMo", "Tile\nSingle-Choice", "2 thẻ lớn (logo, mô tả ngắn)."),
       ("Tóm tắt", "Label", "NCT, gói / lượt chăm sóc (ngày, buổi, dịch vụ), số tiền."),
       ("Thanh toán {số tiền}", "Button", "Enable khi đã chọn cổng và đủ tick. POST /payments {elderId, purpose, planId | visit, provider, consentCenterAccess?} → "
        "{paymentId, orderCode, amount, payUrl, expiresAt} → mở payUrl bằng Custom Tabs hoặc app MoMo; hiện \"Đang thanh toán qua {cổng} · còn mm:ss\" (CFG-31). "
        "Không mở được → \"Không mở được trang thanh toán\" + \"Thử lại\". Quay lại app không có deep link → hộp \"Bạn đã thanh toán xong chưa?\"."),
       ("Bước 3 — Kết quả", "Group", ""),
       ("Đang chờ xác nhận", "Label + Spinner", "Deep link eldercare://payment-result hoặc \"Đã thanh toán\" → GET /payments/{id} mỗi 2 giây, tối đa 60 giây; "
        "nhận push PAYMENT_SUCCESS / PAYMENT_FAILED → đọc ngay."),
       ("Thành công (PAID)", "Label + Button", "SUBSCRIPTION: \"Đã kích hoạt Premium cho {tên} đến dd/MM/yyyy\" + hướng dẫn nhận & ghép vòng tay + \"Về trang người cao tuổi\" (F09). "
        "EXTRA_VISIT: \"Đã thanh toán lượt chăm sóc ngày {…}\" → F26 chi tiết lượt visitId."),
       ("Không thành công (FAILED)", "Label + Button", "Lý do từ cổng (nếu có) + \"Thử lại\" (→ bước 2, tạo đơn mới)."),
       ("Hết hạn (EXPIRED)", "Label + Button", "\"Đơn thanh toán đã hết hạn. Vui lòng tạo đơn mới.\" + \"Tạo đơn mới\" (→ bước 2, giữ lựa chọn)."),
       ("Chưa xác nhận sau 60 giây", "Label + Button", "Khối thông báo + \"Kiểm tra lại\" + \"Về trang chủ\". Lỗi tạo đơn: gói ngừng bán → về F19; "
        "PREMIUM_REQUIRED → dialog §2.2; VISIT_LEAD_TIME → về F27.")],
      [("plans", "R", "Giá gói (server tự tính số tiền, không nhận từ client)."),
       ("catalog_items", "R", "Giá lượt chăm sóc thêm của dịch vụ (EXTRA_VISIT)."),
       ("consents", "RC", "Kiểm tra / lưu đồng ý PREMIUM_CENTER_ACCESS lần đầu nâng cấp."),
       ("payments", "CR", "Tạo đơn PENDING (ảnh chụp gói hoặc lượt nháp visitDraft), đọc trạng thái khi polling."),
       ("jobs", "C", "Hẹn PAYMENT_EXPIRE tại expiresAt + 2 phút."),
       ("elders, subscriptions, home_visits", "R", "Đọc hạn Premium mới / visitId sau khi IPN hợp lệ đã kích hoạt (ghi do module billing khi nhận IPN).")],
      [("Kiểm tra lần đầu nâng cấp",
        "db.consents.countDocuments({ subjectType: 'ELDER', subjectId: elderId,\n"
        "  type: 'PREMIUM_CENTER_ACCESS', accepted: true })"),
       ("Tạo đơn mua Premium",
        "db.plans.findOne({ _id: planId, active: true }, { name: 1, months: 1, price: 1 })\n"
        "db.payments.insertOne({ orderCode, elderId, payerUserId: userId,\n"
        "  purpose: 'SUBSCRIPTION', planId, plan: { name, months, price }, provider,\n"
        "  amount: price, status: 'PENDING', expiresAt: now + CFG31, payUrl, clientIp,\n"
        "  refundStatus: 'NONE', refundDue: false })\n"
        "db.jobs.insertOne({ type: 'PAYMENT_EXPIRE', runAt: expiresAt + 2min,\n"
        "  payload: { paymentId }, dedupeKey: 'PAYMENT_EXPIRE:' + paymentId,\n"
        "  status: 'PENDING', attempts: 0 })"),
       ("Tạo đơn lượt chăm sóc thêm (lượt nháp — R-08)",
        "db.catalog_items.findOne({ _id: serviceId, kind: 'CARE_SERVICE', hidden: false },\n"
        "  { name: 1, extra: 1 })\n"
        "db.payments.insertOne({ orderCode, elderId, payerUserId: userId,\n"
        "  purpose: 'EXTRA_VISIT', visitDraft: { serviceId, serviceName, scheduledDate,\n"
        "  slot, note: enc(note) }, provider, amount: service.extra.price,\n"
        "  status: 'PENDING', expiresAt: now + CFG31, payUrl, clientIp,\n"
        "  refundStatus: 'NONE', refundDue: false })"),
       ("Đọc kết quả (polling)",
        "db.payments.findOne({ _id: paymentId, elderId },\n"
        "  { status: 1, failureCode: 1, purpose: 1, visitId: 1, paidAt: 1 })\n"
        "db.elders.findOne({ _id: elderId }, { plan: 1, premiumUntil: 1 })")]),

    S("F21", "Lịch sử giao dịch",
      "Màn hình lịch sử giao dịch của một người cao tuổi (mới nhất trên cùng): mua/gia hạn Premium và lượt chăm sóc thêm, kèm trạng thái và "
      "đánh dấu đã hoàn tiền (Admin hoàn ngoài hệ thống — D-38).",
      uc(33), [P1("Giao dịch · Trần Thị Mẫu",
      card("Gói Premium 6 tháng · 1.500.000 đ", "03/12/2026 10:05 · VNPay · Lê Văn An", chip("Thành công"))
      + card("Gói Premium 1 tháng · 300.000 đ", "03/12/2026 10:01 · MoMo · Lê Văn An<br>" + btn("Kiểm tra trạng thái"), chip("Đang chờ"))
      + card("Lượt chăm sóc thêm 20/12 · 200.000 đ", "01/12/2026 21:30 · MoMo · Lê Thị Bình<br>" + chip("Đã hoàn tiền"), chip("Thành công"))
      + card("Gói Premium 1 tháng · 300.000 đ", "02/11/2026 08:12 · VNPay · Lê Văn An", chip("Hết hạn"))
      + dash("Bottom sheet chi tiết", kv("Mã giao dịch", "EC2612031005" + "4821") + kv("Mã cổng", "14678231")
             + kv("Xác nhận lúc", "03/12/2026 10:06") + kv("Trạng thái", "Thành công")))],
      [("Danh sách giao dịch", "Card List", "Thời điểm, mục đích (\"Gói Premium {n} tháng\" / \"Lượt chăm sóc thêm {ngày}\"), số tiền, cổng (VNPay/MoMo), người thanh toán, "
        "trạng thái PENDING \"Đang chờ\" / PAID \"Thành công\" / FAILED \"Thất bại\" / EXPIRED \"Hết hạn\"; chip \"Đã hoàn tiền\" khi refundStatus = REFUNDED_MANUAL. "
        "GET /elders/{id}/payments. Rỗng: \"Chưa có giao dịch nào.\""),
       ("Kiểm tra trạng thái", "Button", "Chỉ đơn PENDING còn hạn → F20 bước 3."),
       ("Chi tiết giao dịch", "Bottom Sheet", "Chạm dòng: mã giao dịch hệ thống, mã giao dịch cổng, thời điểm xác nhận, lý do thất bại (nếu có). GET /payments/{id}.")],
      [("payments", "R", "Danh sách và chi tiết giao dịch của NCT."),
       ("users", "R", "Tên người thanh toán.")],
      [("Danh sách giao dịch",
        "db.payments.find({ elderId }, { orderCode: 1, purpose: 1, plan: 1, visitDraft: 1,\n"
        "  amount: 1, provider: 1, status: 1, refundStatus: 1, payerUserId: 1, createdAt: 1 })\n"
        "  .sort({ createdAt: -1 }).skip(page * 20).limit(20)"),
       ("Chi tiết giao dịch",
        "db.payments.findOne({ _id: paymentId, elderId },\n"
        "  { orderCode: 1, providerTxnId: 1, paidAt: 1, failureCode: 1, status: 1 })")]),
]))

# ===== 2.6 Vòng tay & sức khỏe =====
F25_LIST = (
    '<div class=card style="background:#eee">Báo cáo tuần này đang chờ chuyên viên nhận xét</div>'
    + card("Tuần 23/11 – 29/11", "Chuyên viên Lê Hòa " + chip("Mới", "on"))
    + card("Tuần 16/11 – 22/11", "Chuyên viên Lê Hòa")
    + card("Tuần 09/11 – 15/11", "Chưa có nhận xét của chuyên viên " + chip("Tự phát hành")))
F25_DET = (
    '<div class=g2>' + tile("Nhịp tim TB", "74 ↑3", "thấp 58 · cao 118") + tile("SpO2 TB", "96 %", "thấp nhất 92 %")
    + tile("Thời gian đeo", "20,5 giờ/ngày", "85 % tuần") + tile("Vận động", "95 phút/ngày", "↓10 so tuần trước")
    + tile("Sự cố", "1") + tile("Vượt ngưỡng", "2 lần") + "</div>"
    + cap("Nhịp tim TB theo ngày") + line_chart([52, 55, 50, 58, 62, 54, 53], h=80)
    + cap("Sự cố trong tuần") + li("27/11 02:15 · Chỉ số — Hỗ trợ từ xa")
    + '<div class="card danger"><div class=t>Nhận xét của chuyên viên Lê Hòa</div>Nhịp tim ban đêm có 2 lần tăng trên 130. '
      'Thời gian đeo tốt.<br><b>Khuyến nghị:</b><br>• Theo dõi nhịp tim ban đêm<br>• Đi bộ nhẹ 20 phút mỗi sáng</div>'
    + btn("Đặt lịch chăm sóc tại nhà", "full"))

G.append(("2.6 Vòng tay & sức khỏe (Premium)", [
    S("F22", "Chỉ số & vòng tay",
      "Màn hình (Premium) xem nhịp tim, SpO2 realtime và theo thời gian do vòng tay ElderCare đo (gửi qua Bluetooth LE tới điện thoại NCT rồi lên server), "
      "trạng thái vòng tay (kết nối, đeo, pin). Ngưỡng cảnh báo là cấu hình chung CFG-12/13, chỉ hiển thị, không chỉnh ở app. Màn chặn chụp màn hình.",
      uc(40, 41, 43), [P1("Chỉ số · Trần Thị Mẫu",
      '<div class=g2>' + tile("Nhịp tim", "72 lần/phút", "Bình thường · 09:41:05") + tile("SpO2", "97 %", "Bình thường · 09:41:05") + "</div>"
      + kv("Vòng tay", "Đang đo · Pin 80%")
      + tabs("*Nhịp tim", "SpO2") + chips("*24 giờ", "7 ngày", "30 ngày")
      + line_chart([45, 47, 44, 50, 78, 52, 48, 46, 49, 47], lo=22, hi=72, h=120, labels=("Ngưỡng 130", "Ngưỡng 45"), marks=(4,))
      + "<a style='font-size:14px'>Xem dạng bảng</a>"
      + '<div class=card><div class=t>Vòng tay ECB-0007</div>Đã ghép lúc 05/11/2026 08:30<br>Nhận dữ liệu lúc 09:41 · qua máy của bà<br>'
        'Thời gian đeo hôm nay: 9 giờ 20 phút</div>')],
      [("Nhịp tim / SpO2 trực tiếp", "Vital Tile", "Số lớn, \"Đo lúc hh:mm:ss\", nổi bật khi ngoài ngưỡng. GET /elders/{id}/vitals/live mỗi 5 giây khi màn mở (server đặt "
        "liveWatchUntil để máy NCT gửi giá trị mới nhất — R-10)."),
       ("Trạng thái vòng", "Label", "CONNECTED \"Đang đo\" / NOT_WORN \"Chưa đeo từ hh:mm\" / LOW_BATTERY \"Pin yếu {x}%\" / DISCONNECTED \"Mất kết nối từ hh:mm\"; % pin."),
       ("Chỉ số", "Tab", "Nhịp tim / SpO2 — mỗi lần một biểu đồ."),
       ("Khoảng thời gian", "Chip\nSingle-Choice", "24 giờ (theo phút) / 7 ngày / 30 ngày (theo giờ: TB, min, max). "
        "GET /elders/{id}/vitals?metric=HR|SPO2&from&to&res=minute|hour; đổi → tải lại."),
       ("Biểu đồ", "Line Chart", "Đường giá trị + vạch ngưỡng nét đứt CFG-12/13; điểm sự kiện VITALS đánh dấu ▲, chạm → F16. Không có dữ liệu → \"Không có dữ liệu\"."),
       ("Xem dạng bảng", "Hyperlink", "Hiện giá trị dạng bảng (thời điểm, TB, min, max)."),
       ("Khối vòng tay", "Card", "Mã thiết bị, ASSIGNED \"Đã cấp — chưa ghép\" + hướng dẫn \"Trên máy người cao tuổi: giữ bánh răng 3 giây → nhập PIN → Kết nối vòng tay\" / "
        "PAIRED \"Đã ghép lúc…\", lần nhận dữ liệu cuối, thời gian đeo hôm nay. Chưa được cấp → \"Trung tâm đang chuẩn bị vòng tay cho {tên}\". "
        "Không có nút gỡ / đổi vòng (Admin thu hồi). GET /elders/{id}/band.")],
      [("bands", "RU", "Mã vòng, trạng thái cấp phát, kết nối, pin; đặt liveWatchUntil khi đang xem."),
       ("vitals_minute", "R", "Giá trị mới nhất; chuỗi theo phút cho tab 24 giờ; thời gian đeo hôm nay."),
       ("vitals_hour", "R", "Chuỗi theo giờ (TB, min, max) cho tab 7 / 30 ngày."),
       ("events", "R", "Sự kiện VITALS trong khoảng để đánh dấu trên biểu đồ."),
       ("configs", "R", "Ngưỡng CFG-12, CFG-13, ngưỡng pin yếu CFG-16."),
       ("access_logs", "C", "Ghi nhật ký VIEW_VITALS (gộp lượt xem lặp trong 5 phút).")],
      [("Vòng tay và giá trị trực tiếp",
        "db.bands.findOneAndUpdate({ elderId }, { $set: { liveWatchUntil: now + 30s } },\n"
        "  { projection: { code: 1, status: 1, connection: 1, pairedAt: 1 } })\n"
        "db.vitals_minute.find({ elderId }, { t: 1, hrAvg: 1, spo2Avg: 1, battery: 1 })\n"
        "  .sort({ t: -1 }).limit(1)"),
       ("Biểu đồ 24 giờ (theo phút)",
        "db.vitals_minute.find({ elderId, t: { $gte: from, $lt: to } },\n"
        "  { t: 1, hrAvg: 1, spo2Avg: 1 }).sort({ t: 1 })"),
       ("Biểu đồ 7 / 30 ngày (theo giờ)",
        "db.vitals_hour.find({ elderId, hour: { $gte: from, $lt: to } },\n"
        "  { hour: 1, hrAvg: 1, hrMin: 1, hrMax: 1, spo2Avg: 1, spo2Min: 1 }).sort({ hour: 1 })"),
       ("Điểm sự kiện chỉ số",
        "db.events.find({ elderId, type: 'VITALS', detectedAt: { $gte: from, $lt: to } },\n"
        "  { detectedAt: 1, status: 1 })"),
       ("Thời gian đeo hôm nay",
        "db.vitals_minute.aggregate([ { $match: { elderId, t: { $gte: startOfDay } } },\n"
        "  { $group: { _id: null, wornMin: { $sum: '$worn' } } } ])"),
       ("Ngưỡng hiển thị", "db.configs.find({ key: { $in: ['CFG-12', 'CFG-13', 'CFG-16'] } })")]),

    S("F23", "Hồ sơ sức khỏe",
      "Màn hình (Premium) xem và sửa hồ sơ sức khỏe của người cao tuổi. Hồ sơ do người thân và chuyên viên y tế phụ trách cùng quản lý; "
      "lưu kèm số phiên bản để phát hiện sửa đồng thời. Dữ liệu y tế được mã hóa; màn chặn chụp màn hình.",
      uc(60), [P1("Hồ sơ sức khỏe · Trần Thị Mẫu",
      cap("Cá nhân", btn("Sửa")) + kv("Họ tên", "Trần Thị Mẫu") + kv("Ngày sinh", "20/03/1945 · Nữ") + kv("Điện thoại", "0987 654 321")
      + kv("Địa chỉ", "12 ngõ 34 Trần Phú, Hà Đông")
      + cap("Y tế", btn("Sửa")) + kv("Nhóm máu", "B+") + kv("Chiều cao · cân nặng", "152 cm · 48 kg")
      + kv("Bệnh nền", chip("Tăng huyết áp") + chip("Đái tháo đường type 2")) + kv("Dị ứng", chip("Penicillin", "prem"))
      + kv("Thuốc đang dùng", "Thuốc huyết áp buổi sáng; thuốc tiểu đường sau ăn") + kv("Tiền sử", "Thay khớp háng phải năm 2022")
      + kv("Số thẻ BHYT", "HT2790123456789") + kv("Vận động", "Đi lại cần gậy") + kv("Ghi chú khẩn cấp", "Nghe kém tai trái")
      + '<p class=muted>Cập nhật lần cuối bởi Lê Hòa (Chuyên viên y tế) lúc 28/11/2026 15:20</p>'
      + dash("Sửa nhóm Y tế", sel("Nhóm máu", "B+") + inp("Bệnh nền", "", "Gõ hoặc chọn nhanh…")
             + row('<span class="toggle"></span>', '<span style="font:15px Arial">Không có dị ứng đã biết</span>')
             + ta("Thuốc đang dùng", "Thuốc huyết áp buổi sáng") + btn("Lưu", "full danger")))],
      [("Nhóm Cá nhân", "Group", ""),
       ("Họ tên, ngày sinh, giới tính, SĐT, địa chỉ", "Label", "Từ GET /elders/{id}; \"Sửa\" → form (V-NAME, V-PHONE, địa chỉ 5–255) → PATCH /elders/{id}."),
       ("Nhóm Y tế", "Group", ""),
       ("Nhóm máu", "Combo Box\nSingle-Choice", "A+, A−, B+, B−, AB+, AB−, O+, O−, Chưa rõ (mặc định)."),
       ("Chiều cao / cân nặng", "Text Box\nNumber", "cm / kg, không bắt buộc."),
       ("Bệnh nền", "Chip Input", "≤ 20 mục × 2–100 ký tự, không trùng; gõ tự do hoặc chọn nhanh từ danh mục bệnh nền (options.chronicDiseases)."),
       ("Dị ứng", "Chip Input + Toggle", "≤ 20 mục × 2–100 ký tự, chip nổi bật; công tắc \"Không có dị ứng đã biết\" loại trừ danh sách."),
       ("Thuốc đang dùng", "Text Area\nString (500)", "Chữ tự do, chỉ để tham khảo khi cấp cứu (R-24) — không có lịch nhắc."),
       ("Tiền sử", "Text Area\nString (1000)", "≤ 1000 ký tự."),
       ("Số thẻ BHYT", "Text Box\nString (15)", "2 chữ in hoa + 13 chữ số; sai → \"Số thẻ BHYT gồm 2 chữ cái và 13 chữ số\"."),
       ("Khả năng vận động / Ghi chú khẩn cấp", "Text Box\nString (500)", "≤ 500 ký tự mỗi ô."),
       ("Nhãn chưa đủ mục", "Label", "Hiện \"Hồ sơ chưa đủ mục bắt buộc\" khi isComplete = false (thiếu nhóm máu, bệnh nền hoặc dị ứng)."),
       ("Cập nhật lần cuối", "Label", "\"Cập nhật lần cuối bởi {tên} (Người thân / Chuyên viên y tế) lúc …\"."),
       ("Lưu", "Button", "PUT /elders/{id}/health-profile {…, version} → toast \"Đã lưu hồ sơ\". Sai version → VALIDATION_ERROR \"Hồ sơ vừa được người khác cập nhật\" → "
        "dialog + tải lại. PREMIUM_REQUIRED → §2.2.")],
      [("elders", "RU", "Thông tin cá nhân của NCT; tăng syncVersion khi đổi."),
       ("health_profiles", "RU", "Hồ sơ y tế (medical mã hóa), isComplete, version, người cập nhật."),
       ("catalog_items", "R", "Gợi ý bệnh nền (kind CHRONIC_DISEASE)."),
       ("users, cms_users", "R", "Tên người cập nhật lần cuối."),
       ("access_logs", "C", "Ghi nhật ký VIEW_HEALTH_PROFILE / EDIT_HEALTH_PROFILE.")],
      [("Thông tin cá nhân",
        "db.elders.findOne({ _id: elderId },\n  { fullName: 1, dateOfBirth: 1, gender: 1, phone: 1, address: 1, areaId: 1 })"),
       ("Hồ sơ y tế", "db.health_profiles.findOne({ elderId },\n  { medical: 1, isComplete: 1, version: 1, updatedBy: 1, updatedAt: 1 })"),
       ("Gợi ý bệnh nền", "db.catalog_items.find({ kind: 'CHRONIC_DISEASE', hidden: false }, { name: 1 })\n  .sort({ sort: 1 })"),
       ("Lưu nhóm Y tế (kiểm tra phiên bản)",
        "db.health_profiles.updateOne({ elderId, version },\n"
        "  { $set: { medical: enc(medical), isComplete,\n"
        "      updatedBy: { type: 'USER', id: userId } }, $inc: { version: 1 } })\n"
        "// matchedCount = 0 → VALIDATION_ERROR \"Hồ sơ vừa được người khác cập nhật\""),
       ("Sửa thông tin cá nhân",
        "db.elders.updateOne({ _id: elderId },\n"
        "  { $set: { fullName, dateOfBirth, gender, phone, address }, $inc: { syncVersion: 1 } })")]),

    S("F24", "Thẻ y tế khẩn cấp",
      "Màn hình (Premium) thẻ y tế khẩn cấp chỉ đọc, tự tổng hợp từ hồ sơ sức khỏe, liên hệ SOS, người phụ trách và chỉ số gần nhất; mở bằng 1 chạm từ F09, F15 "
      "(leo thang), F16. Bản đệm mã hóa trên máy giúp mở được khi mất mạng. Nút \"Hiển thị cho nhân viên cấp cứu\" chuyển sang chế độ chữ lớn toàn màn. "
      "Màn chặn chụp màn hình.",
      uc(61), [P1("Thẻ y tế · Trần Thị Mẫu",
      '<div class=banner style="font-size:17px">DỊ ỨNG: PENICILLIN</div>'
      + '<div style="font:bold 20px Arial">Trần Thị Mẫu</div><div style="font:15px Arial;margin-bottom:6px">81 tuổi · Nữ · Nhóm máu B+</div>'
      + kv("Bệnh nền", "Tăng huyết áp, Đái tháo đường type 2") + kv("Thuốc đang dùng", "Thuốc huyết áp buổi sáng; thuốc tiểu đường sau ăn")
      + kv("Vận động", "Đi lại cần gậy") + kv("Ghi chú khẩn cấp", "Nghe kém tai trái") + kv("BHYT", "HT2790123456789")
      + kv("Địa chỉ", "12 ngõ 34 Trần Phú, Hà Đông") + kv("Liên hệ khẩn cấp", "Lê Văn An · 0912 345 678")
      + kv("Tổng đài ElderCare", "1900 xxxx") + kv("NV phụ trách", "Trần Lan")
      + kv("Chỉ số gần nhất", "Nhịp tim 72 · SpO2 97 % (09:41)")
      + btn("Hiển thị cho nhân viên cấp cứu", "full danger") + '<p class="muted c">Cập nhật lúc 03/12/2026 09:41</p>')],
      [("Dị ứng", "Banner", "In nổi đầu thẻ; \"Không có dị ứng đã biết\" khi khai không có."),
       ("Thông tin chính", "Label", "Họ tên, tuổi, giới tính, nhóm máu."),
       ("Thông tin y tế", "Label", "Bệnh nền, thuốc đang dùng (chữ tự do — R-24), khả năng vận động, ghi chú khẩn cấp, số thẻ BHYT."),
       ("Liên hệ", "Label + Call", "Địa chỉ, SĐT NCT, liên hệ SOS, số tổng đài ElderCare (CFG-19), nhân viên phụ trách — chạm số để gọi."),
       ("Chỉ số gần nhất", "Label", "Nhịp tim + SpO2 gần nhất kèm thời điểm đo."),
       ("Hiển thị cho nhân viên cấp cứu", "Button", "Chế độ toàn màn chữ lớn, nền trắng, xoay ngang được (không gửi file ra ngoài)."),
       ("Cập nhật lúc", "Label", "GET /elders/{id}/card thành công → ghi bản đệm mã hóa. Lỗi mạng → hiện bản đệm + \"Cập nhật lúc {…}\"; không có bản đệm → khối lỗi. "
        "PREMIUM_REQUIRED → §2.4 (giữ bản đệm nhưng không hiển thị khi đang khóa).")],
      [("elders", "R", "Họ tên, ngày sinh, giới tính, SĐT, địa chỉ, người phụ trách."),
       ("health_profiles", "R", "Hồ sơ y tế (giải mã medical)."),
       ("sos_contacts", "R", "Liên hệ khẩn cấp theo thứ tự."),
       ("cms_users", "R", "Tên nhân viên phụ trách."),
       ("vitals_minute", "R", "Nhịp tim, SpO2 gần nhất."),
       ("configs", "R", "Số tổng đài CFG-19."),
       ("access_logs", "C", "Ghi nhật ký VIEW_EMERGENCY_CARD.")],
      [("Dữ liệu thẻ",
        "db.elders.findOne({ _id: elderId }, { fullName: 1, dateOfBirth: 1, gender: 1,\n"
        "  phone: 1, address: 1, assignedStaffId: 1 })\n"
        "db.health_profiles.findOne({ elderId }, { medical: 1 })\n"
        "db.sos_contacts.find({ elderId }, { name: 1, phone: 1, relation: 1 }).sort({ order: 1 })\n"
        "db.cms_users.findOne({ _id: assignedStaffId }, { fullName: 1 })"),
       ("Chỉ số gần nhất và tổng đài",
        "db.vitals_minute.find({ elderId, hrAvg: { $ne: null } }, { t: 1, hrAvg: 1, spo2Avg: 1 })\n"
        "  .sort({ t: -1 }).limit(1)\n"
        "db.configs.findOne({ key: 'CFG-19' }, { value: 1 })")]),

    S("F25", "Báo cáo sức khỏe tuần",
      "Màn hình (Premium) danh sách báo cáo sức khỏe tuần đã phát hành (hình trái) và chi tiết một báo cáo (hình phải): số liệu tự tổng hợp mỗi thứ Hai "
      "(nhịp tim, SpO2, thời gian đeo, vận động, sự cố, vượt ngưỡng) kèm nhận xét và khuyến nghị của chuyên viên y tế phụ trách. "
      "Báo cáo chuyên viên chưa nhận xét sau 72 giờ được hệ thống tự phát hành (R-16). Màn chặn chụp màn hình.",
      uc(62), [P1("Báo cáo tuần · Trần Thị Mẫu", F25_LIST), P1("Tuần 23/11 – 29/11", F25_DET)],
      [("Danh sách", "Group", ""),
       ("Thẻ tuần hiện tại", "Card", "Tuần hiện tại chưa phát hành → thẻ xám \"Báo cáo tuần này đang chờ chuyên viên nhận xét\"."),
       ("Danh sách báo cáo", "Card List", "Các tuần PUBLISHED, mới nhất trên: \"Tuần dd/MM – dd/MM\", chuyên viên, chấm \"Mới\" nếu chưa mở; tự phát hành → chip \"Tự phát hành\". "
        "GET /elders/{id}/weekly-reports. Rỗng: \"Chưa có báo cáo nào. Báo cáo đầu tiên có sau tuần đầu đeo vòng tay.\""),
       ("Chi tiết (GET /weekly-reports/{id})", "Group", ""),
       ("Thẻ số", "Tile", "Nhịp tim TB / thấp nhất / cao nhất · SpO2 TB / thấp nhất · Thời gian đeo (giờ/ngày, % tuần) · Vận động (phút/ngày) · Số sự cố · Số lần vượt ngưỡng — "
        "mũi tên so với tuần trước."),
       ("Biểu đồ", "Line / Bar Chart", "Nhịp tim & SpO2 theo ngày (TB + dải min–max); cột thời gian đeo theo ngày."),
       ("Sự cố trong tuần", "List", "Danh sách rút gọn → F16."),
       ("Nhận xét của chuyên viên", "Card", "Tên chuyên viên, thời điểm phát hành, nhận xét, khuyến nghị. Tự phát hành → \"Chưa có nhận xét của chuyên viên\"."),
       ("Đặt lịch chăm sóc tại nhà", "Button", "Hiện khi khuyến nghị có gợi ý chăm sóc → F27.")],
      [("weekly_reports", "R", "Danh sách báo cáo PUBLISHED, báo cáo DRAFT tuần hiện tại, chi tiết metrics, nhận xét, khuyến nghị."),
       ("cms_users", "R", "Tên chuyên viên nhận xét."),
       ("vitals_hour", "R", "Chuỗi theo ngày cho biểu đồ."),
       ("events", "R", "Sự cố trong tuần."),
       ("access_logs", "C", "Ghi nhật ký VIEW_WEEKLY_REPORT.")],
      [("Danh sách báo cáo",
        "db.weekly_reports.find({ elderId, status: 'PUBLISHED' }, { weekStart: 1, weekEnd: 1,\n"
        "  commentedBy: 1, publishedAt: 1, autoPublished: 1 }).sort({ weekStart: -1 })\n"
        "db.weekly_reports.countDocuments({ elderId, status: 'DRAFT' })   // thẻ \"đang chờ\""),
       ("Chi tiết báo cáo",
        "db.weekly_reports.findOne({ _id: reportId, elderId, status: 'PUBLISHED' },\n"
        "  { weekStart: 1, weekEnd: 1, metrics: 1, comment: 1, recommendations: 1,\n"
        "    commentedBy: 1, publishedAt: 1, autoPublished: 1 })"),
       ("Chuỗi theo ngày cho biểu đồ",
        "db.vitals_hour.aggregate([ { $match: { elderId, hour: { $gte: weekStart, $lt: weekEnd } } },\n"
        "  { $group: { _id: { $dateTrunc: { date: '$hour', unit: 'day',\n"
        "      timezone: 'Asia/Ho_Chi_Minh' } }, hrMin: { $min: '$hrMin' },\n"
        "      hrMax: { $max: '$hrMax' }, worn: { $sum: '$wornMinutes' } } },\n"
        "  { $sort: { _id: 1 } } ])"),
       ("Sự cố trong tuần",
        "db.events.find({ elderId, detectedAt: { $gte: weekStart, $lt: weekEnd } },\n"
        "  { type: 1, detectedAt: 1, outcome: 1 }).sort({ detectedAt: 1 })")]),
]))

# ===== 2.7 Chăm sóc tại nhà =====
G.append(("2.7 Chăm sóc tại nhà (Premium)", [
    S("F26", "Lịch chăm sóc tại nhà",
      "Màn hình (Premium) danh sách lượt chăm sóc tại nhà của người cao tuổi và số lượt miễn phí còn lại trong tháng (CFG-27). Chạm một lượt mở chi tiết; "
      "người thân hủy được lượt do mình đặt khi còn REQUESTED/SCHEDULED (hủy muộn hơn CFG-29 giờ thì mất lượt/tiền).",
      uc(72, 73), [P1("Chăm sóc tại nhà · Bà Mẫu",
      '<div class=card><div class=t>Tháng 12: còn 1/2 lượt miễn phí</div><span class=muted>Vượt hạn mức: 200.000 đ/lượt</span></div>'
      + tabs("*Sắp tới", "Đã qua")
      + card("05/12 · Sáng · Kiểm tra sức khỏe định kỳ", chip("Đã xếp — 08:30"))
      + card("10/12 · Sáng · Kiểm tra sau sự cố", chip("Chờ xếp lịch") + chip("Trung tâm tạo"))
      + card("20/12 · Chiều · Vật lý trị liệu", chip("Chờ xếp lịch") + chip("Trả phí"))
      + btn("Đặt lịch chăm sóc", "full")
      + dash("Bottom sheet chi tiết lượt", kv("Ngày, buổi", "05/12/2026 · Sáng (08:30)") + kv("Dịch vụ", "Kiểm tra sức khỏe định kỳ")
             + kv("Địa chỉ", "12 ngõ 34 Trần Phú") + kv("Người đi", "Đội chăm sóc Hà Đông") + kv("Trạng thái", "Đã xếp lịch")
             + btn("Hủy lịch", "full danger"))
      + dash("Hộp hủy muộn", '<p style="font:14px Arial;margin:4px 0">Hủy lúc này sẽ không được hoàn lượt/tiền. Vẫn hủy?</p>'
             + row(btn("Giữ lịch"), btn("Vẫn hủy", "danger"))))],
      [("Thẻ lượt còn lại", "Card", "\"Tháng {MM}: còn {x}/{CFG-27} lượt miễn phí\" + \"Vượt hạn mức: {giá}/lượt\"; x = 0 → thẻ nổi bật. GET /elders/{id}/home-visit-quota."),
       ("Sắp tới / Đã qua", "Tab", "GET /elders/{id}/home-visits."),
       ("Danh sách lượt", "Card List", "Ngày, buổi, dịch vụ, trạng thái REQUESTED \"Chờ xếp lịch\" / SCHEDULED \"Đã xếp — {giờ}\" / IN_PROGRESS \"Đang thực hiện\" / COMPLETED / CANCELLED; "
        "chip \"Trả phí\" (paid), \"Trung tâm tạo\" (origin CENTER), \"Đã tính lượt\" (quotaForfeited)."),
       ("Đặt lịch chăm sóc", "Button", "→ F27."),
       ("Chi tiết lượt", "Bottom Sheet", "Mọi trường của lượt + người đi (tên, SĐT → gọi) từ SCHEDULED + kết quả khi COMPLETED + lý do khi CANCELLED."),
       ("Hủy lịch", "Button", "Chỉ REQUESTED/SCHEDULED và origin FAMILY. Hộp xác nhận: lượt miễn phí ≥ CFG-29 giờ → \"Lượt miễn phí sẽ được hoàn lại.\"; lượt trả phí → "
        "\"Quản trị viên sẽ liên hệ hoàn tiền ngoài hệ thống (thường trong vài ngày làm việc).\" → POST /home-visits/{id}/cancel {reason} → toast \"Đã hủy lịch\"."),
       ("Hộp hủy muộn", "Dialog", "VISIT_CANCEL_TOO_LATE (R-04): \"Vẫn hủy\" gửi lại {reason, acceptForfeit: true}; \"Giữ lịch\" đóng hộp."),
       ("Trạng thái rỗng", "Empty State", "\"Chưa có lịch chăm sóc nào\" + nút \"Đặt lịch chăm sóc\". Push VISIT_* khi đang mở → tải lại.")],
      [("home_visits", "RU", "Danh sách lượt, đếm lượt miễn phí đã dùng trong tháng, hủy lượt."),
       ("catalog_items", "R", "Tên và giá dịch vụ chăm sóc."),
       ("field_teams", "R", "Tên, SĐT đội chăm sóc được xếp đi."),
       ("payments", "U", "Lượt trả phí hủy đủ sớm → đánh dấu refundDue (danh sách chờ hoàn tiền của Admin)."),
       ("configs", "R", "CFG-27, CFG-29.")],
      [("Hạn mức tháng",
        "db.home_visits.countDocuments({ elderId, monthKey: '2026-12',\n  quotaSlot: { $exists: true } })\n"
        "db.configs.find({ key: { $in: ['CFG-27', 'CFG-29'] } })"),
       ("Danh sách lượt sắp tới",
        "db.home_visits.find({ elderId, scheduledDate: { $gte: today } },\n"
        "  { scheduledDate: 1, slot: 1, serviceId: 1, status: 1, scheduledAt: 1, paid: 1,\n"
        "    origin: 1, fieldTeamId: 1, quotaForfeited: 1 }).sort({ scheduledDate: 1 })"),
       ("Dịch vụ và người đi",
        "db.catalog_items.find({ _id: { $in: serviceIds } }, { name: 1, extra: 1 })\n"
        "db.field_teams.find({ _id: { $in: teamIds } }, { name: 1, phone: 1 })"),
       ("Hủy lượt (còn ≥ CFG-29 giờ)",
        "db.home_visits.updateOne({ _id: visitId, elderId, origin: 'FAMILY',\n"
        "    status: { $in: ['REQUESTED', 'SCHEDULED'] } },\n"
        "  { $set: { status: 'CANCELLED', cancelledAt: now, cancelCategory: 'FAMILY',\n"
        "      cancelledBy: { type: 'USER', id: userId }, cancelReason: reason },\n"
        "    $unset: { sessionKey: '', quotaSlot: '' } })\n"
        "db.payments.updateOne({ _id: visit.paymentId }, { $set: { refundDue: true } })"),
       ("Hủy muộn (acceptForfeit: true)",
        "db.home_visits.updateOne({ _id: visitId, status: { $in: ['REQUESTED', 'SCHEDULED'] } },\n"
        "  { $set: { status: 'CANCELLED', cancelledAt: now, cancelCategory: 'FAMILY',\n"
        "      quotaForfeited: true }, $unset: { sessionKey: '' } })   // giữ quotaSlot")]),

    S("F27", "Đặt lịch chăm sóc",
      "Màn hình (Premium) đặt một lượt chăm sóc tại nhà: dịch vụ, ngày (sớm nhất bây giờ + CFG-28, xa nhất 60 ngày), buổi Sáng/Chiều, địa chỉ, ghi chú. "
      "Còn lượt miễn phí trong tháng của ngày hẹn → tạo lượt REQUESTED; hết lượt → chuyển F20 mua lượt thêm với lượt nháp (lượt chỉ được tạo khi thanh toán PAID — R-08).",
      uc(70, 73), [P1("Đặt lịch chăm sóc · Bà Mẫu",
      '<div class=card><div class=t>Tháng 12: còn 1/2 lượt miễn phí</div>■ □</div>'
      + "<label>Dịch vụ*</label>" + rb("Kiểm tra sức khỏe định kỳ · 60 phút", True) + rb("Vật lý trị liệu · 90 phút")
      + inp("Ngày*", "05/12/2026") + "<label>Buổi*</label>" + chips("*Sáng (08:00–12:00)", "Chiều (13:00–17:00)")
      + inp("Địa chỉ*", "12 ngõ 34 Trần Phú, Hà Đông") + ta("Ghi chú cho người đi chăm sóc", "Bà nghe kém, gọi to trước cửa")
      + '<div class=card>Bà Mẫu · Thứ Sáu 05/12 · Sáng<br><b>Lượt này miễn phí</b> (còn 0 lượt sau khi đặt)</div>'
      + btn("Đặt lịch", "full danger") + '<p class="muted c">Hủy trước 12 giờ để được hoàn lượt.</p>'
      + dash("Khi đã hết lượt miễn phí", '<div class=card>Đã hết lượt miễn phí tháng 12 — lượt này <b>200.000 đ</b></div>'
             + btn("Tiếp tục thanh toán 200.000 đ", "full danger")))],
      [("Hạn mức", "Card", "\"Tháng {MM}: còn {x}/{CFG-27} lượt miễn phí\" theo tháng của ngày chọn (GET /elders/{id}/home-visit-quota?month)."),
       ("Dịch vụ*", "Radio Button", "Thẻ chọn 1: tên, mô tả, thời lượng — GET /home-visit-services; chưa chọn → \"Vui lòng chọn dịch vụ\"."),
       ("Ngày*", "Date Picker", "Ngày sớm nhất = bây giờ + CFG-28, xa nhất hôm nay + 60 ngày (R-05), ngày ngoài khoảng mờ. Đặt từng lượt, không lặp. "
        "VISIT_LEAD_TIME → lỗi dưới ô."),
       ("Buổi*", "Chip\nSingle-Choice", "Sáng (08:00–12:00) / Chiều (13:00–17:00). VISIT_SESSION_DUPLICATE → \"{NCT} đã có lịch chăm sóc buổi này\" dưới ô."),
       ("Địa chỉ*", "Text Box\nString (255)", "Điền sẵn địa chỉ NCT, sửa được cho lượt này; 5–255 ký tự."),
       ("Ghi chú cho người đi chăm sóc", "Text Area\nString (500)", "≤ 500 ký tự (mã hóa)."),
       ("Dòng hạn mức", "Label", "\"Lượt này miễn phí (còn {x−1} lượt sau khi đặt)\" hoặc \"Đã hết lượt miễn phí tháng {MM} — lượt này {giá}\"."),
       ("Đặt lịch / Tiếp tục thanh toán {giá}", "Button", "Enable khi dịch vụ, ngày, buổi, địa chỉ hợp lệ. Còn lượt → POST /elders/{id}/home-visits → màn thành công "
        "\"Đã gửi yêu cầu chăm sóc ngày {…}, buổi {…}. Trung tâm sẽ xếp người đi và báo cho bạn.\" → F26. Hết lượt / VISIT_QUOTA_EXCEEDED (kèm giá) → "
        "dialog \"Đã hết lượt miễn phí tháng này. Lượt thêm: {giá}\" + \"Thanh toán {giá}\" → F20 (EXTRA_VISIT, lượt nháp {serviceId, scheduledDate, slot, note})."),
       ("Dòng nhắc hủy", "Label", "\"Hủy trước {CFG-29} giờ để được hoàn lượt\".")],
      [("catalog_items", "R", "Danh mục dịch vụ chăm sóc (CARE_SERVICE) kèm thời lượng, giá lượt thêm."),
       ("elders", "R", "Địa chỉ mặc định, hạn Premium (giờ bắt đầu buổi phải trước premiumUntil)."),
       ("home_visits", "CR", "Đếm lượt miễn phí trong tháng, kiểm tra trùng ngày + buổi, tạo lượt REQUESTED."),
       ("configs", "R", "CFG-27, CFG-28, CFG-29.")],
      [("Danh mục dịch vụ",
        "db.catalog_items.find({ kind: 'CARE_SERVICE', hidden: false }, { name: 1, extra: 1 })\n  .sort({ sort: 1 })"),
       ("Hạn mức tháng của ngày chọn",
        "db.home_visits.countDocuments({ elderId, monthKey, quotaSlot: { $exists: true } })"),
       ("Kiểm tra trùng buổi",
        "db.home_visits.countDocuments({ elderId, sessionKey: scheduledDate + ':' + slot })\n"
        "// > 0 → VISIT_SESSION_DUPLICATE"),
       ("Tạo lượt miễn phí",
        "db.home_visits.insertOne({ elderId, origin: 'FAMILY', serviceId, scheduledDate, slot,\n"
        "  sessionKey, quotaSlot, monthKey, status: 'REQUESTED', paid: false, address,\n"
        "  note: enc(note), quotaForfeited: false, createdBy: { type: 'USER', id: userId } })\n"
        "// trùng (elderId, monthKey, quotaSlot) → thử số kế tiếp; hết số → VISIT_QUOTA_EXCEEDED")]),
]))

# ===== 2.8 Cài đặt & tài khoản =====
G.append(("2.8 Cài đặt người cao tuổi & tài khoản", [
    S("F28", "Cài đặt NCT",
      "Màn hình cài đặt một người cao tuổi: thông tin và quyền của điện thoại NCT, gắn lại / gỡ máy, thử báo động trên máy NCT, đổi PIN Cài đặt, "
      "cho phép người thân xem trực tiếp camera, lối vào Người thân / Liên hệ SOS / Gói dịch vụ, \"Ai đã xem dữ liệu\" và xóa hồ sơ.",
      uc(4, 7, 8, 9, 16, 89), [P1("Cài đặt · Trần Thị Mẫu",
      li("Thông tin người cao tuổi")
      + cap("Điện thoại người cao tuổi") + kv("Máy", "Android 14 · hoạt động 09:41")
      + kv("Quyền", "✔ Thông báo ✔ Pin ✔ Không làm phiền ✔ Gọi điện ✔ Vị trí ✔ Cảm biến ✘ Bluetooth")
      + li("Gắn lại điện thoại") + li("<b>Gỡ điện thoại người cao tuổi</b>") + li("Thử trên máy người cao tuổi") + li("Đổi PIN Cài đặt")
      + cap("Giám sát") + li("Cho phép người thân xem trực tiếp camera", '<span class="toggle on"></span>')
      + '<p class=muted>Nhân viên trung tâm được xem camera chỉ khi có ca sự cố đang mở (bạn đã đồng ý khi đăng ký Premium).</p>'
      + li("Người thân") + li("Liên hệ SOS") + li("Gói dịch vụ") + li("Ai đã xem dữ liệu")
      + btn("Xóa hồ sơ người cao tuổi", "full danger")
      + dash("Hộp xóa hồ sơ", '<p style="font:14px Arial;margin:4px 0">Gói Premium còn đến 03/03/2027 sẽ không được hoàn tiền; vòng tay cần trả lại trung tâm.</p>'
             + inp("Mật khẩu của bạn*", "matkhau1", "", "password") + inp("Gõ tên người cao tuổi*", "Trần Thị Mẫu") + btn("Xóa hồ sơ", "full danger")))],
      [("Thông tin người cao tuổi", "List Item", "Sửa họ tên, ngày sinh, giới tính, SĐT, địa chỉ, khu vực (mọi gói) → PATCH /elders/{id}."),
       ("Điện thoại người cao tuổi", "Label", "Model, hoạt động lần cuối, danh sách quyền ✔/✘ (FR-08) — GET /elders/{id} (device)."),
       ("Gắn lại điện thoại", "List Item", "→ F07."),
       ("Gỡ điện thoại người cao tuổi", "List Item", "Hộp \"Điện thoại sẽ trở về màn hình chờ gắn, giám sát trên máy dừng.\" → DELETE /elders/{id}/device."),
       ("Thử trên máy người cao tuổi", "List Item", "POST /elders/{id}/test-alarm → toast \"Đã gửi thử\" (máy NCT hiện E05 nhãn THỬ, không tạo sự kiện)."),
       ("Đổi PIN Cài đặt", "List Item", "Hộp nhập PIN 4 số 2 lần (V-PIN) → PUT /elders/{id}/settings-pin."),
       ("Cho phép người thân xem trực tiếp camera", "Toggle", "PATCH /elders/{id}/live-view (mặc định tắt)."),
       ("Dòng quyền trung tâm (Premium)", "Label", "Chỉ đọc: nhân viên chỉ xem camera khi có ca sự cố đang mở (D-36)."),
       ("Người thân / Liên hệ SOS / Gói dịch vụ", "List Item", "→ F10 / F11 / F19."),
       ("Ai đã xem dữ liệu", "List Item", "Danh sách thời điểm, người, vai trò (Người thân / Nhân viên / Chuyên viên / Quản trị viên), loại dữ liệu (hồ sơ, chỉ số, camera trực tiếp, "
        "ảnh/clip). GET /elders/{id}/access-logs."),
       ("Xóa hồ sơ người cao tuổi", "Button", "Hộp: mật khẩu + gõ đúng tên NCT (+ cảnh báo không hoàn tiền nếu Premium) → DELETE /elders/{id} → F05. "
        "AUTH_WRONG_PASSWORD → lỗi dưới ô; tên không khớp → \"Tên không khớp\"; ELDER_HAS_OPEN_CASE → dialog \"Đang có ca sự cố chưa đóng, chưa xóa được hồ sơ\".")],
      [("elders", "RU", "Thông tin NCT, PIN, liveViewAllowed, chuyển PENDING_DELETE; trạng thái CHO_GHEP khi gỡ máy."),
       ("elder_devices", "RU", "Máy NCT đang gắn, quyền; thu hồi khi gỡ máy."),
       ("access_logs", "R", "Nhật ký ai đã xem dữ liệu của NCT."),
       ("users", "R", "Kiểm tra mật khẩu người thân khi xóa hồ sơ."),
       ("incident_cases", "R", "Chặn xóa khi còn ca sự cố mở."),
       ("home_visits, assignments, bands", "U", "Khi xóa hồ sơ: hủy lượt chăm sóc chưa thực hiện, kết thúc phân công, đánh dấu vòng tay cần thu hồi.")],
      [("Điện thoại người cao tuổi",
        "db.elder_devices.findOne({ elderId, status: 'ACTIVE' },\n"
        "  { model: 1, androidVersion: 1, lastSeenAt: 1, permissions: 1, fallServiceRunning: 1 })"),
       ("Gỡ điện thoại",
        "db.elder_devices.updateOne({ elderId, status: 'ACTIVE' }, { $set: { status: 'REVOKED',\n"
        "  revokedAt: now, revokedBy: { type: 'USER', id: userId } } })\n"
        "db.elders.updateOne({ _id: elderId }, { $set: { status: 'CHO_GHEP' } })"),
       ("Đổi PIN / cho phép xem trực tiếp",
        "db.elders.updateOne({ _id: elderId },\n"
        "  { $set: { settingsPinHash }, $inc: { settingsPinVersion: 1, syncVersion: 1 } })\n"
        "db.elders.updateOne({ _id: elderId }, { $set: { liveViewAllowed } })"),
       ("Ai đã xem dữ liệu",
        "db.access_logs.find({ elderId }, { at: 1, actor: 1, action: 1, target: 1 })\n"
        "  .sort({ at: -1 }).skip(page * 20).limit(20)"),
       ("Xóa hồ sơ",
        "db.incident_cases.countDocuments({ elderId, isOpen: true })  // > 0: ELDER_HAS_OPEN_CASE\n"
        "db.elders.updateOne({ _id: elderId, status: { $ne: 'PENDING_DELETE' } },\n"
        "  [ { $set: { statusBeforeDelete: '$status', status: 'PENDING_DELETE',\n"
        "      deleteRequestedAt: now } } ])\n"
        "db.home_visits.updateMany({ elderId, status: { $in: ['REQUESTED', 'SCHEDULED'] } },\n"
        "  { $set: { status: 'CANCELLED', cancelledAt: now, cancelCategory: 'ELDER_DELETED' },\n"
        "    $unset: { sessionKey: '', quotaSlot: '' } })\n"
        "db.assignments.updateOne({ elderId, status: 'ACTIVE' }, { $set: { status: 'ENDED',\n"
        "  endedAt: now, endedReason: 'ELDER_DELETED' } })\n"
        "db.bands.updateOne({ elderId }, { $set: { recoverDue: true } })")]),

    S("F29", "Tài khoản",
      "Màn hình tài khoản người thân: thông tin cá nhân, đổi mật khẩu, kiểm tra sẵn sàng, đăng xuất về Chế độ NCT và xóa tài khoản. "
      "Trên máy đã gắn làm máy NCT, phiên người thân tự đăng xuất sau 10 phút không thao tác hoặc khi đóng app, và máy không đăng ký nhận báo động người thân (R-23).",
      uc(2, 3, 7), [P1("Tài khoản",
      kv("Họ tên", "Lê Văn An " + btn("Sửa")) + kv("Số điện thoại", "0912 345 678")
      + li("Đổi mật khẩu") + li("Kiểm tra sẵn sàng")
      + btn("Đăng xuất", "full") + '<p class=c><a style="font-size:15px">Xóa tài khoản</a></p>'
      + dash("Hộp đăng xuất", '<p style="font:15px Arial;margin:4px 0">Đăng xuất khỏi chế độ người thân?</p>'
             '<p class=muted>(trên máy NCT) Điện thoại vẫn tiếp tục bảo vệ Nguyễn Văn Cụ.</p>' + row(btn("Hủy"), btn("Đăng xuất", "danger")))
      + dash("Hộp xóa tài khoản", inp("Mật khẩu*", "matkhau1", "", "password") + btn("Xóa tài khoản", "full danger")),
      back=False, navbar=["Trang chủ", "*Tài khoản"])],
      [("Họ tên", "Label + Button", "\"Sửa\" → V-NAME → PATCH /me (cập nhật tên trong liên hệ SOS trong app)."),
       ("Số điện thoại", "Label", "GET /me; không đổi được."),
       ("Đổi mật khẩu", "List Item", "→ F03."),
       ("Kiểm tra sẵn sàng", "List Item", "→ F04 (gồm \"Thử báo động\" trên máy này)."),
       ("Đăng xuất", "Button", "Hộp \"Đăng xuất khỏi chế độ người thân?\" (trên máy NCT thêm \"Điện thoại vẫn tiếp tục bảo vệ {tên NCT}\") → POST /auth/logout → xóa token → "
        "về E04 (máy có deviceKey) hoặc E01."),
       ("Xóa tài khoản", "Hyperlink", "Hộp nhập mật khẩu → DELETE /me → tài khoản PENDING_DELETE CFG-24 ngày → như Đăng xuất. AUTH_WRONG_PASSWORD → lỗi dưới ô; "
        "LAST_RELATIVE → dialog liệt kê NCT phải xóa hồ sơ trước (details.elders), mỗi NCT có link tới F28.")],
      [("users", "RU", "Thông tin tài khoản; sửa họ tên; chuyển PENDING_DELETE khi xóa."),
       ("sos_contacts", "U", "Cập nhật tên ở các liên hệ SOS gắn userId."),
       ("refresh_tokens", "U", "Thu hồi phiên khi đăng xuất / mọi phiên khi xóa tài khoản."),
       ("push_tokens", "D", "Xóa token USER của phiên khi đăng xuất."),
       ("elder_links", "RU", "Kiểm tra người thân duy nhất (LAST_RELATIVE); gỡ liên kết khi xóa tài khoản.")],
      [("Thông tin tài khoản", "db.users.findOne({ _id: userId }, { fullName: 1, phone: 1 })"),
       ("Sửa họ tên",
        "db.users.updateOne({ _id: userId }, { $set: { fullName } })\n"
        "db.sos_contacts.updateMany({ userId }, { $set: { name: fullName } })"),
       ("Đăng xuất",
        "db.refresh_tokens.updateOne({ _id: sid }, { $set: { revokedAt: now } })\n"
        "db.push_tokens.deleteMany({ ownerType: 'USER', refreshTokenId: sid })"),
       ("Xóa tài khoản",
        "db.elder_links.find({ userId, status: 'ACTIVE' }, { elderId: 1 })\n"
        "db.elder_links.countDocuments({ elderId, status: 'ACTIVE' })   // = 1 → LAST_RELATIVE\n"
        "db.users.updateOne({ _id: userId },\n  { $set: { status: 'PENDING_DELETE', deleteRequestedAt: now } })\n"
        "db.elder_links.updateMany({ userId, status: 'ACTIVE' },\n"
        "  { $set: { status: 'REVOKED', revokedAt: now, revokedBy: { type: 'USER', id: userId } } })\n"
        "db.refresh_tokens.updateMany({ ownerType: 'USER', ownerId: userId, revokedAt: null },\n"
        "  { $set: { revokedAt: now } })")]),
]))


# ---------- dựng ----------
def _keep_head(t):
    """Dòng tiêu đề bảng lặp lại khi sang trang và không bị bỏ lại một mình cuối trang."""
    from docx.oxml import OxmlElement
    trPr = t.rows[0]._tr.get_or_add_trPr()
    for tag in ("w:tblHeader", "w:cantSplit"):
        trPr.append(OxmlElement(tag))
    for c in t.rows[0].cells:
        for p in c.paragraphs: p.paragraph_format.keep_with_next = True


def check():
    screens = [s for _, ss in G for s in ss]
    codes = [s["code"] for s in screens]; bad = []
    assert codes == [f"F{i:02d}" for i in range(1, 30)], codes
    for s in screens:
        assert s["name"] == SCREENS[s["code"]]["name"] or s["code"] in ("F06", "F13"), (s["code"], s["name"])
        for t, _, _ in s["db"]:
            for c in t.split(", "): assert c in COLLS, (s["code"], c)
        for _, q in s["sql"]:
            bad += [(s["code"], len(ln), ln) for ln in q.split("\n") if len(ln) > 92]
    assert not bad, "\n".join(map(str, bad))
    return screens


def build(make_mock=True):
    from PIL import Image
    from docx.shared import Cm
    screens = check()
    os.makedirs(MOCK, exist_ok=True); os.makedirs(os.path.dirname(OUT), exist_ok=True)
    for old in ("F30", "F31", "F32"):  # màn của phạm vi cũ
        p = os.path.join(MOCK, f"{old}.png")
        if os.path.exists(p): os.remove(p)
    doc = K.open_template("Template2_RDS_Document.docx"); K.clear_body(doc)
    K.H(doc, "2. Chế độ người thân (App ElderCare)", 2)
    K.P(doc, "Phần này đặc tả thiết kế 29 màn hình của Chế độ người thân (F01–F29) trong app Android ElderCare: người thân đăng nhập bằng số điện thoại "
             "+ mật khẩu từ nút \"Đăng nhập người thân\" của Chế độ NCT; đăng xuất thì app trở về Chế độ NCT (E01/E04). Mỗi hồ sơ người cao tuổi có "
             "gói Free hoặc Premium (nhãn gói hiện ở F05, F09, F19); trên NCT Free, các mục Premium (F22–F27) hiện mờ kèm ổ khóa và dẫn tới F19 Gói dịch vụ. "
             "Collection MongoDB đóng vai trò \"Table\"; mục \"SQL Commands\" ghi truy vấn MongoDB tương ứng (tham số viết dạng biến; trường đánh dấu "
             "enc(...) được mã hóa AES-256-GCM ở tầng Mongoose). Quy ước chung về trạng thái loading/rỗng/lỗi và hiển thị mã lỗi theo FSD §2.")
    for h3, ss in G:
        K.H(doc, h3, 3)
        for i, s in enumerate(ss):
            png = os.path.join(MOCK, f"{s['code']}.png")
            if make_mock or not os.path.exists(png):
                png = render(s["code"], s["panels"]); print("mockup", png)
            K.H(doc, f"{chr(97 + i)}. {s['code']} {s['name']}", 4)
            K.P(doc, s["desc"])
            K.P(doc, "Related use cases:")
            K.bullets(doc, s["ucs"])
            K.H(doc, "UI Design", 5)
            im = Image.open(png)
            w = 7.0 * len(s["panels"]); max_h = 20.0
            if im.height / im.width * w > max_h: w = max_h * im.width / im.height
            K.image(doc, png, width_cm=round(w, 2))
            K.P(doc, "Screen Details:", bold=True, italic=True)
            rows, grp = [], []
            for f in s["fields"]:
                if f[1] == "Group": grp.append(len(rows)); rows.append([f[0], "", ""])
                else: rows.append(list(f))
            _keep_head(K.table(doc, ["Field Name", "Field Type", "Description"], rows, widths_cm=[3.8, 3.0, 9.2], group_rows=tuple(grp)))
            K.H(doc, "Database Access", 5)
            _keep_head(K.table(doc, ["Table", "CRUD", "Description"], [[r[0].replace(", ", "\n"), r[1], r[2]] for r in s["db"]],
                               widths_cm=[4.2, 1.4, 10.4]))
            K.P(doc, "SQL Commands:", bold=True, italic=True)
            for j, (t, q) in enumerate(s["sql"], 1):
                K.P(doc, f"{j}/ {t}")
                n0 = len(doc.paragraphs)
                K.code(doc, q, size=8.5)
                for p in doc.paragraphs[n0:]:  # dòng dài tự xuống dòng thì phần tràn thụt vào thêm (hanging indent)
                    p.paragraph_format.left_indent = Cm(1.3); p.paragraph_format.first_line_indent = Cm(-0.8)
                K.P(doc)
    doc.save(OUT)
    print("ok", OUT, len(screens), "screens")


if __name__ == "__main__":
    build(make_mock="--no-mock" not in sys.argv)
