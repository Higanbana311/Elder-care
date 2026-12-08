# -*- coding: utf-8 -*-
"""RDS CR-03 v2.1 — III. Design Specifications: Chế độ NCT (E01–E04) và Chế độ nhân viên hiện trường (R01–R03).
Nguồn: docs/ba/FSD.md §2, §3, §4, §6 · SRS §3.2–3.6, FR-02/12/31/32/33/50–53/55 · docs/sa/LLD.md · docs/sa/api-spec.md
· docs/design/design.md §2.2, §4.1, §4.3, §5–6.
Chạy: python -I -X utf8 rds_cr03_design_er.py  → mockup docs/swp391/mockups/v21/{E01..E04,R01..R03}.png
"""
import os, sys
SW = r"D:/duAnCaNhan/ElderCare/docs/swp391"
sys.path.insert(0, SW + "/build"); sys.path.insert(0, SW + "/kit")
import build_rds_design_edc as D      # render, elder, combine, CSS chế độ NCT (.ett .et .sos .estrip .perm ...)
import build_rds_design_family as F   # render nhiều khung mobile (appbar + navbar), card, chip, tl, kv ...
from mockkit import shot

V21 = SW + "/mockups/v21"

# =====================================================================================
# Mockup — Chế độ NCT (chữ ≥ 24sp, nút chính ≥ 96dp, giọng nói)
# =====================================================================================
ECSS = """<style>
.cap0{font:13px Arial;color:#777;margin:0 0 4px}.alarm .cap0{color:#ccc}
.scan{border:3px solid #000;height:320px;position:relative;background:#e9e9e9;margin:10px 0;border-radius:6px}
.scan:after{content:"";position:absolute;left:18%;top:16%;width:64%;height:64%;border:4px dashed #000}
.scan.off:after{display:none}
.scan span{position:absolute;left:0;right:0;bottom:8px;text-align:center;font:18px Arial;color:#333}
.perm .erow{font:26px Arial}
.ok{font:bold 30px Arial}
button.mid{display:block;width:100%;height:64px;font:bold 22px Arial;border:2.5px solid #555;border-radius:14px;
  background:#fff;margin:8px 0}
.ring{width:310px;height:310px;border-radius:50%;margin:10px auto;display:flex;align-items:center;justify-content:center}
.ring .sos{width:280px;height:280px;margin:0}
.big40{font:bold 40px/1.2 Arial;margin:26px 0 18px;text-align:center}
.spin{width:96px;height:96px;border-radius:50%;border:10px solid #ccc;border-top-color:#000;margin:30px auto 0}
.ico{width:110px;height:110px;border-radius:50%;border:5px solid currentColor;margin:30px auto 0;display:flex;
  align-items:center;justify-content:center;font:bold 46px Arial}
.net{text-align:center;font:18px Arial;background:#eee;margin:10px -18px 0;padding:6px}
</style>"""


def _ep(body, path, h=700, alarm=""):
    """Một khung NCT cố định 380×h (để ghép nhiều trạng thái cạnh nhau)."""
    shot(D.H(D.elder(ECSS + body, alarm)), path, w=380, h=h)
    return path


def _row(out, bodies, h=700, alarms=()):
    paths = [_ep(b, f"{out}.{i}.png", h, alarms[i] if i < len(alarms) else "") for i, b in enumerate(bodies)]
    D.combine(paths, out, horizontal=True, gap=26)
    return out


def cap0(t): return f"<div class=cap0>{t}</div>"


def M_E01(o):
    head = '<div class=ett>QUÉT MÃ QR TRÊN ĐIỆN THOẠI NGƯỜI THÂN</div>'
    guide = '<div class=et>Người thân mở ứng dụng ElderCare → Người cao tuổi → Gắn máy</div>'
    login = '<div style="text-align:right;margin-top:4px"><a style="font-size:18px">Đăng nhập</a></div>'
    return _row(o, [
        cap0("(a) Đang quét") + head + '<div class=scan><span>Đưa mã QR vào khung</span></div>' + guide + login,
        cap0("(b) Mã sai / hết hạn — đọc bằng giọng nói, quét tiếp") + head
        + '<div class=scan style="height:250px"></div>'
        + '<div class=estrip>Mã QR đã hết hạn hoặc đã được dùng. Vui lòng tạo mã mới.</div>' + login,
        cap0("(c) Chưa cấp quyền camera") + head
        + '<div class="scan off" style="background:#fff"><span style="top:45%;font-size:22px">Chưa cho phép dùng camera</span></div>'
        + '<button class="big safe">CHO PHÉP DÙNG CAMERA</button>' + login], h=740)


def M_E02(o):
    items = [("Vị trí (để gửi SOS)", 1), ("Thông báo", 1), ("Bluetooth (vòng tay)", 0), ("Chạy nền, bỏ tối ưu pin", 0)]
    rows = "".join(f'<div class=perm><div class=erow><span>{n}</span>'
                   + ('<b class=ok>✔</b>' if ok else '') + "</div>"
                   + ("" if ok else '<button class=mid>CHO PHÉP</button>') + "</div>" for n, ok in items)
    return D.render(D.elder(ECSS + f"""<div class=ett>Kiểm tra quyền</div>
 <div class=et>Cần Vị trí và Thông báo để gửi SOS.</div>{rows}
 <button class="big safe" style="margin-top:22px">XONG</button>"""), o)


def M_E03(o):
    top = ('<div class=erow><span style="font:bold 30px Arial">Bà Lan</span><span class=edisp>09:41</span></div>'
           '<div class=et style="margin:0 0 6px">Thứ Bảy, 06/12/2026</div>')
    sos = '<div class=ring><div class=sos>SOS<small>GIỮ 3 GIÂY</small></div></div>'
    hold = ('<div class=ring style="background:conic-gradient(#000 0 66%,#ccc 0)">'
            '<div class=sos style="background:#bbb">SOS<small>GIỮ TIẾP… 1</small></div></div>')
    return _row(o, [
        cap0("(a) Bình thường (gói Advanced, có vòng tay)") + top + sos
        + '<div class=et><b>●</b> Vòng tay đang đo</div>',
        cap0("(b) Đang giữ SOS (2/3 giây), không có gói") + top + hold
        + '<div class=et style="font-weight:bold">Chưa có gói dịch vụ — SOS sẽ báo người thân</div>',
        cap0("(c) Thiếu quyền, đang có yêu cầu trợ giúp") + top
        + '<div class=ebanner>[!] Điện thoại chưa đủ quyền ▸</div>'
        + '<div class=estrip>Đang có yêu cầu trợ giúp — chạm để xem ▸</div>' + sos
        + '<div class=et><b>✕</b> Mất kết nối vòng tay</div>'], h=700)


def M_E04(o):
    btns = ('<button class="big out" style="height:64px;font-size:22px">NGHE LẠI</button>'
            '<button class="big out">VỀ MÀN HÌNH CHÍNH</button>')
    dark = btns.replace('big out', 'big')
    a, b = o + ".ab.png", o + ".cd.png"
    _row(a, [cap0("(a) Chưa gửi được — thử lại mỗi 10 giây") + '<div class=spin></div>'
             + '<div class=big40>ĐANG GỬI YÊU CẦU TRỢ GIÚP…</div>' + btns + '<div class=net>Đang chờ mạng</div>',
             cap0("(b) Có gói — sự cố mới") + '<div class=ico>✔</div>'
             + '<div class=big40>ĐÃ GỬI.<br>TRUNG TÂM ELDERCARE ĐANG XEM.</div>' + btns], h=700)
    _row(b, [cap0("(c) Không có gói — noPlan = true") + '<div class=ico>✆</div>'
             + '<div class=big40>ĐÃ BÁO NGƯỜI THÂN.</div>' + btns,
             cap0("(d) Push INCIDENT_DISPATCHED") + '<div class=ico>➜</div>'
             + '<div class=big40>NGƯỜI HỖ TRỢ ĐANG ĐẾN</div>' + dark], h=700, alarms=("", "mid"))
    D.combine([a, b], o, gap=26)
    return o


# =====================================================================================
# Mockup — Chế độ nhân viên hiện trường (giao diện app thường: appbar + nội dung, nút bước to ở đáy)
# =====================================================================================
RCSS = """<style>
.av{display:flex;justify-content:space-between;align-items:center;border:2px solid #555;border-radius:10px;
  padding:14px 16px;font:bold 24px Arial;margin:4px 0}
.tg{width:66px;height:36px;border:2.5px solid #555;border-radius:18px;position:relative;background:#fff}
.tg:after{content:"";position:absolute;top:4px;left:4px;width:24px;height:24px;border-radius:50%;background:#999}
.tg.on{background:#444}.tg.on:after{left:34px;background:#fff}
.av.lock{color:#777;border-color:#aaa}
.step{display:block;width:100%;height:72px;font:bold 22px Arial!important;background:#333!important;color:#fff;
  border:2px solid #000!important;border-radius:10px!important;margin:14px 0 4px}
.mdl{border:2px solid #000;border-radius:8px;padding:12px 14px;box-shadow:4px 4px 0 #bbb;background:#fff;font:15px Arial}
.mdl h3{font:bold 18px Arial;margin:0 0 8px}
.dim{opacity:.35}
.nm{font:bold 20px Arial;margin:2px 0}
.mono{font:14px Arial;color:#444}
</style>"""
BELL = ('</span><span style="margin-left:auto;display:flex;gap:4px;align-items:center">'  # đóng span tiêu đề của appbar
        '<svg width="20" height="22" viewBox="0 0 20 22"><path d="M10 2a6 6 0 0 1 6 6v5l2 3H2l2-3V8a6 6 0 0 1 6-6z'
        'M7.5 18a2.5 2.5 0 0 0 5 0" fill="none" stroke="#000" stroke-width="1.8"/></svg>'
        '<span style="font:bold 13px Arial;border:1.4px solid #000;border-radius:9px;padding:0 6px">2</span>')
NAV_R = ["*Nhiệm vụ", "Lịch sử", "Tài khoản"]


def _r(out, panels):
    """Dùng F.render (đo chiều cao + chụp nhiều khung) nhưng ghi vào mockups/v21/."""
    F.MOCK = os.path.dirname(out)
    return F.render(os.path.basename(out)[:-4], panels)


def M_R01(o):
    hello = "Xin chào, Tuấn" + BELL
    card = F.card("Bà Nguyễn Thị Lan · 78 tuổi",
                  '<div class=mono>12 Lý Thường Kiệt, Hoàn Kiếm, Hà Nội</div>'
                  + F.chip("Đã giao") + ' <span class=mono>Giao lúc 06/12/2026 09:14</span>')
    return _r(o, [
        F.P1(hello, RCSS + F.cap("(a) Rảnh, chưa có nhiệm vụ")
             + '<div class=av><span>● RẢNH</span><span class="tg on"></span></div>'
             + '<p class="c muted" style="font-size:15px;margin:40px 10px">Chưa có nhiệm vụ. Bật Rảnh để nhận nhiệm vụ.</p>',
             back=False, navbar=NAV_R),
        F.P1(hello, RCSS + F.cap("(b) Có nhiệm vụ đang chạy")
             + '<div class="av lock"><span>○ BẬN ' + F.LOCK + '</span><span class=tg></span></div>'
             + '<div class=muted>Hoàn tất nhiệm vụ để chuyển sang Rảnh</div>'
             + F.cap("NHIỆM VỤ ĐANG CHẠY") + card, back=False, navbar=NAV_R)])


def _r02_info(chipst):
    return (RCSS + '<div class=nm>Bà Nguyễn Thị Lan</div><div class=mono>78 tuổi · Nữ</div>'
            + F.chips("SOS", "Giao 06/12/2026 09:14", chipst)
            + F.cap("Địa chỉ") + '<div style="font:15px Arial">12 Lý Thường Kiệt, Hoàn Kiếm, Hà Nội</div>'
            + F.btn("➜ CHỈ ĐƯỜNG", "full")
            + F.row(F.btn("Gọi NCT", "grow"), F.btn("Gọi NV theo dõi", "grow"))
            + '<div class="card danger"><b>Lưu ý y tế</b><br>Dị ứng: penicillin<br>Bệnh nền: tăng huyết áp</div>')


def M_R02(o):
    a = (_r02_info("*Đã giao") + F.cap("Tiến trình")
         + F.tl(("cur", "09:14 Đã giao"), ("todo", "Đang xử lý"), ("todo", "Hoàn tất"))
         + '<button class=step>BẮT ĐẦU XỬ LÝ</button>')
    b = ('<div class=dim>' + _r02_info("*Đang xử lý") + '</div>'
         + '<div class=mdl style="margin-top:-150px;position:relative"><h3>Hoàn tất nhiệm vụ?</h3>'
         + F.ta("Ghi chú (không bắt buộc)", "Đã đưa bà vào giường, huyết áp ổn.")
         + F.row(F.btn("Hủy"), '<span class=grow></span>', F.btn("<b>Hoàn tất</b>", "danger")) + '</div>'
         + '<button class=step style="opacity:.35">HOÀN TẤT</button>')
    c = ('<div class=dim>' + _r02_info("*Đã giao") + '</div>'
         + '<div class=mdl style="margin-top:-170px;position:relative"><h3>Nhiệm vụ đã bị hủy</h3>'
         + 'Nhiệm vụ đã bị hủy: Người thân tự xử lý'
         + F.row('<span class=grow></span>', F.btn("<b>Về Nhiệm vụ</b>")) + '</div>')
    return _r(o, [F.P1("Nhiệm vụ", F.cap("(a) Đã giao") + a), F.P1("Nhiệm vụ", F.cap("(b) Đang xử lý → Hoàn tất") + b),
                  F.P1("Nhiệm vụ", F.cap("(c) Bị hủy (MISSION_CANCELLED)") + c)])


def M_R03(o):
    rows = [("Bà Nguyễn Thị Lan", "12 Lý Thường Kiệt, Hoàn Kiếm", "06/12/2026 09:14", "Hoàn tất", "Giao → hoàn tất: 38 phút"),
            ("Ông Trần Văn Hùng", "45 Kim Mã, Ba Đình", "04/12/2026 21:02", "Bị hủy · Người thân tự xử lý", ""),
            ("Bà Lê Thị Mai", "8 Ngõ Huế, Hai Bà Trưng", "01/12/2026 15:40", "Hoàn tất", "Giao → hoàn tất: 52 phút"),
            ("Ông Phạm Văn Tư", "21 Tôn Đức Thắng, Đống Đa", "28/11/2026 07:55", "Bị hủy · NV theo dõi hủy", "")]
    body = "".join(F.card(n, f'<div class=mono>{a}</div><div class=mono>{d}{" · " + t if t else ""}</div>'
                          + F.chip(r, "on" if r == "Hoàn tất" else ""), right="") for n, a, d, r, t in rows)
    return _r(o, [F.P1("Lịch sử cứu hộ" + BELL, RCSS + body + '<p class="c muted">Cuộn để tải thêm</p>', back=False,
                       navbar=["Nhiệm vụ", "*Lịch sử", "Tài khoản"])])


# =====================================================================================
# Đặc tả màn hình
# =====================================================================================
OPEN, RUN = "{ $in: OPEN }", "{ $in: RUN }"
C_OPEN = "const OPEN = ['NEW', 'IN_PROGRESS'], RUN = ['ASSIGNED', 'HANDLING']\n"
C_RUN = "const RUN = ['ASSIGNED', 'HANDLING']\n"
DEV_AUTH = ("// deviceService.checkDevice: X-Device-Key → NCT (null → DEVICE_KEY_INVALID)\n"
            "db.elders.findOne({ 'device.keyHash': sha256(deviceKey), status: 'ACTIVE' },\n"
            "  { fullName: 1, familyId: 1, assignedTo: 1, device: 1 })\n")

SCREENS = [
    dict(code="E01", name="Gắn máy (quét QR)", ucs=["12", "02"], mock=M_E01,
         desc="Màn mở đầu của app khi máy chưa gắn làm máy NCT và không có phiên đăng nhập (FSD §3.1). Camera quét mã QR "
              "`eldercare://pair?code=…` do người thân hiện ở F07 (hạn CFG-01 = 5 phút); quét đúng thì máy nhận khóa thiết bị "
              "và chuyển E02 Kiểm tra quyền. Mã hết hạn / đã dùng → câu lỗi chữ to kèm giọng nói, tiếp tục quét; máy cũ của "
              "NCT (nếu có) mất hiệu lực ngay khi máy mới gắn. Nút nhỏ \"Đăng nhập\" chuyển sang F01 cho người thân / nhân viên hiện trường.",
         fields=[
             ("Tiêu đề", "Label", "\"Quét mã QR trên điện thoại người thân\" — chữ đậm ≥ 28sp, tương phản ≥ 7:1."),
             ("Khung quét QR", "Camera View", "Chiếm 2/3 màn, quét liên tục. Chỉ nhận chuỗi đúng dạng eldercare://pair?code=…; "
              "QR khác định dạng → bỏ qua, không báo lỗi."),
             ("Hướng dẫn", "Label", "\"Người thân mở ứng dụng ElderCare → Người cao tuổi → Gắn máy\" (24sp)."),
             ("Gắn máy", "API call (ẩn)", "Quét được mã → POST /device/pair {code} (#42) → 201 {deviceKey, elder} → lưu elderId + "
              "deviceKey vào bộ nhớ an toàn (flutter_secure_storage) → E02. Đang gửi: giữ màn + vòng xoay lớn, tạm dừng quét."),
             ("Thông báo lỗi", "Message", "PAIR_CODE_INVALID → dải chữ to \"Mã QR đã hết hạn hoặc đã được dùng. Vui lòng tạo mã mới.\" "
              "+ đọc bằng giọng nói, quét tiếp. RATE_LIMITED (10 lần / IP / phút) → câu SRS, khóa quét 30 giây. Mất mạng → "
              "\"Không có kết nối mạng. Vui lòng thử lại.\""),
             ("Cho phép dùng camera", "Button", "Chỉ hiện khi chưa cấp quyền camera (thay khung quét) → hộp xin quyền Android; "
              "bị từ chối hẳn → mở Cài đặt ứng dụng."),
             ("Đăng nhập", "Button (link nhỏ)", "→ F01 Đăng nhập (người thân / nhân viên hiện trường). Không thu hút NCT bấm nhầm: chữ 18sp ở góc dưới."),
         ],
         db=[("elders", "RU", "Tìm NCT theo pairCodeHash còn hạn; ghi device {keyHash, pairedAt, lastSeenAt, offlineNotified} "
              "(ghi đè = máy cũ mất hiệu lực), xóa pairCodeHash / pairCodeExpiresAt (mã dùng 1 lần).")],
         sql=[("Gắn máy NCT (POST /device/pair)",
               "const key = randomToken(32)   // trả cho máy 1 lần, DB chỉ lưu băm\n"
               "db.elders.findOneAndUpdate(\n"
               "  { pairCodeHash: sha256(code), pairCodeExpiresAt: { $gt: now }, status: 'ACTIVE' },\n"
               "  { $set: { device: { keyHash: sha256(key), fcmToken: null, pairedAt: now,\n"
               "      lastSeenAt: now, offlineNotified: false } },\n"
               "    $unset: { pairCodeHash: 1, pairCodeExpiresAt: 1 } },\n"
               "  { projection: { fullName: 1 }, returnDocument: 'after' })\n"
               "// null → PAIR_CODE_INVALID")]),

    dict(code="E02", name="Kiểm tra quyền", ucs=["12", "31", "32"], mock=M_E02,
         desc="Danh sách 4 quyền chữ to cần cho máy NCT, hiện ngay sau khi gắn máy hoặc khi E03 phát hiện thiếu quyền (chạm banner). "
              "Vị trí và Thông báo là bắt buộc (SOS kèm GPS — FR-32, nhận push trợ giúp); Bluetooth và chạy nền để dịch vụ nền đọc "
              "vòng tay, gửi nhịp tim mỗi CFG-04 = 10 giây (FR-31). \"Xong\" khởi động dịch vụ nền, gửi push token rồi vào E03.",
         fields=[
             ("Vị trí (để gửi SOS)", "Label + Button", "Quyền vị trí chính xác. ✔ nếu đã cấp, ngược lại nút \"CHO PHÉP\" (64dp) "
              "→ hộp xin quyền Android. Bắt buộc."),
             ("Thông báo", "Label + Button", "Quyền POST_NOTIFICATIONS để nhận INCIDENT_DISPATCHED / INCIDENT_CLOSED. Bắt buộc."),
             ("Bluetooth (vòng tay)", "Label + Button", "Quyền BLUETOOTH_SCAN / CONNECT để nối vòng tay EC-<code>. Không bắt buộc "
              "(chỉ cần khi NCT có vòng tay — gói Advanced)."),
             ("Chạy nền, bỏ tối ưu pin", "Label + Button", "Xin bỏ tối ưu pin để foreground service không bị tắt. Không bắt buộc."),
             ("Cho phép", "Button", "Bị từ chối hẳn (\"không hỏi lại\") → mở Cài đặt ứng dụng; trở lại app thì kiểm tra lại cả 4 dòng."),
             ("Xong", "Button", "Bật khi Vị trí + Thông báo đã ✔. Khởi động dịch vụ nền → lấy FCM token → PUT /device/push-token "
              "{fcmToken} (#44) → E03. DEVICE_KEY_INVALID → xóa khóa thiết bị → E01."),
             ("Dịch vụ nền", "Background Service", "Foreground service khởi động từ nút Xong: GET /device/me (#43) mỗi 60 giây; có "
              "wearableCode → BLE vòng tay, gom {bpm, worn, battery, time} mỗi CFG-04, gửi POST /device/heart-rate (#46). "
              "PLAN_REQUIRED → bỏ đệm, ngừng gửi tới lần GET /device/me kế."),
             ("Lỗi mạng", "Message", "Không gửi được push token → dải nhỏ \"Đang chờ mạng\", vẫn vào E03; dịch vụ nền gửi lại token khi có mạng."),
         ],
         db=[("elders", "RU", "Xác thực khóa thiết bị (device.keyHash); ghi device.fcmToken, device.lastSeenAt."),
             ("wearables", "RU", "Dịch vụ nền: tìm vòng tay ASSIGNED của NCT; cập nhật battery, worn, lastSeenAt."),
             ("heart_rate_readings", "C", "Dịch vụ nền: lưu bản ghi nhịp tim đang đeo (time-series, TTL CFG-08).")],
         sql=[("Lưu push token máy NCT (PUT /device/push-token)",
               DEV_AUTH
               + "db.elders.updateOne({ _id: elderId },\n"
               "  { $set: { 'device.fcmToken': fcmToken, 'device.lastSeenAt': now } })"),
              ("Dịch vụ nền gửi nhịp tim (POST /device/heart-rate)",
               "const band = db.wearables.findOne({ elderId, status: 'ASSIGNED' })\n"
               "// null → WEARABLE_NOT_AVAILABLE; plan.tier ≠ ADVANCED → PLAN_REQUIRED\n"
               "db.heart_rate_readings.insertMany(readings.filter(r => r.worn).map(r =>\n"
               "  ({ time: r.time, meta: { elderId, wearableId: band._id }, bpm: r.bpm })))\n"
               "db.wearables.updateOne({ _id: band._id },\n"
               "  { $set: { battery: last.battery, worn: last.worn, lastSeenAt: now,\n"
               "      offlineNotified: false } })")]),

    dict(code="E03", name="Màn hình chính (SOS)", ucs=["32", "33"], mock=M_E03,
         desc="Màn chính của máy NCT, mở thẳng khi app khởi động trên máy đã gắn (FSD §3.1); không có menu. Nút SOS đỏ tròn chiếm "
              "≥ 1/2 màn: giữ đủ CFG-12 = 3 giây → lấy GPS (≤ 10 giây) → gửi SOS → E04; không có gói còn hiệu lực thì SOS chỉ báo "
              "người thân (QT-11). Hiện trạng thái vòng tay (FR-33), dòng báo chưa có gói và banner thiếu quyền (→ E02).",
         fields=[
             ("Tên NCT, giờ, ngày", "Label", "elder.fullName từ GET /device/me (#43); giờ HH:mm 48sp, ngày \"Thứ Bảy, 06/12/2026\"."),
             ("SOS", "Button (giữ)", "Tròn ≥ 1/2 màn. Giữ → vòng tiến trình CFG-12 (3 giây) + rung mỗi giây; thả sớm → vòng chạy "
              "ngược, không gửi. TalkBack đọc \"Nút khẩn cấp, giữ 3 giây\"."),
             ("Gửi SOS", "API call (ẩn)", "Giữ đủ → lấy GPS tối đa 10 giây (không có → location null) → POST /device/sos "
              "{location} (#45) → E04. Mất mạng → E04 trạng thái \"Đang gửi…\", thử lại mỗi 10 giây. Không tự gọi điện."),
             ("Trạng thái vòng tay", "Label", "Chỉ khi wearableCode ≠ null. Theo dữ liệu BLE của dịch vụ nền: \"Vòng tay đang đo\" · "
              "\"Vòng tay chưa đeo\" · \"Vòng tay sắp hết pin — hãy sạc\" (pin < CFG-06 = 20 %) · \"Mất kết nối vòng tay\"."),
             ("Dòng gói", "Label", "Chỉ khi plan = null (QT-03): \"Chưa có gói dịch vụ — SOS sẽ báo người thân\"."),
             ("Điện thoại chưa đủ quyền", "Banner", "Khi thiếu Vị trí hoặc Thông báo (kiểm tra mỗi lần vào màn) → chạm mở E02."),
             ("Đang có yêu cầu trợ giúp", "Banner", "Khi openIncident ≠ null → chạm mở E04 (trạng thái lấy theo openIncident.mission)."),
             ("Làm mới", "Polling", "GET /device/me khi vào màn, khi trở lại foreground, khi nhận push; dịch vụ nền gọi mỗi 60 giây "
              "(cập nhật device.lastSeenAt — FR-33). DEVICE_KEY_INVALID (máy đã bị gỡ) → xóa khóa, dừng dịch vụ nền → E01."),
             ("Push", "Push handling", "INCIDENT_DISPATCHED → E04 \"Người hỗ trợ đang đến\" + giọng nói; INCIDENT_CLOSED → ở lại E03, làm mới."),
         ],
         db=[("elders", "RU", "Xác thực khóa thiết bị, cập nhật device.lastSeenAt / offlineNotified; đọc familyId, assignedTo."),
             ("subscriptions", "R", "activePlan(elderId) — gói ACTIVE còn hiệu lực (QT-03)."),
             ("wearables", "R", "Mã vòng tay đã ghép (wearableCode)."),
             ("incidents", "CRU", "Sự cố đang mở (openIncident); SOS tạo sự cố nguồn SOS hoặc gộp vào sự cố đang mở (QT-05)."),
             ("rescue_missions", "R", "Trạng thái nhiệm vụ đang chạy của sự cố (openIncident.mission)."),
             ("notifications", "C", "Lưu SOS_NO_PLAN (không có gói) hoặc INCIDENT_NEW (tạo sự cố) cho người thân."),
             ("users", "R", "fcmTokens của người thân để gửi push.")],
         sql=[("Trạng thái máy NCT (GET /device/me)",
               C_OPEN + DEV_AUTH
               + "db.subscriptions.findOne({ elderId, status: 'ACTIVE',\n"
               "  startDate: { $lte: now }, endDate: { $gt: now } }, { tier: 1, endDate: 1 })\n"
               "db.wearables.findOne({ elderId, status: 'ASSIGNED' }, { code: 1 })\n"
               f"db.incidents.findOne({{ elderId, status: {OPEN} }}, {{ status: 1 }})\n"
               f"db.rescue_missions.findOne({{ incidentId, status: {RUN} }}, {{ status: 1 }})"),
              ("Gửi SOS khi không có gói (POST /device/sos — QT-11)",
               "// activePlan = null → không tạo sự cố, trả { incidentId: null, noPlan: true }\n"
               "db.notifications.insertOne({ userId: elder.familyId, type: 'SOS_NO_PLAN',\n"
               "  refId: elderId, title: 'ElderCare', content: 'Người thân của bạn vừa bấm SOS.',\n"
               "  readAt: null })\n"
               "db.users.findOne({ _id: elder.familyId }, { fcmTokens: 1 })   // → push.send"),
              ("Gửi SOS khi có gói — gộp hoặc tạo sự cố (incidents.raise)",
               C_OPEN + f"db.incidents.findOneAndUpdate({{ elderId, status: {OPEN} }},\n"
               "  { $push: { sources: { source: 'SOS', at: now },\n"
               "      timeline: { at: now, actorId: null, action: 'MERGED' } },\n"
               "    $set: { location } })              // location = { lat, lng, accuracyM, at }\n"
               "// null → tạo mới (unique partial index chặn 2 sự cố mở / NCT) + INCIDENT_NEW\n"
               "db.incidents.insertOne({ elderId, source: 'SOS',\n"
               "  sources: [{ source: 'SOS', at: now }],\n"
               "  status: 'NEW', familyResponse: null, handledBy: elder.assignedTo ?? null, location,\n"
               "  timeline: [{ at: now, actorId: null, action: 'CREATED' }] })")]),

    dict(code="E04", name="Trạng thái trợ giúp", ucs=["32", "55"], mock=M_E04,
         desc="Màn trấn an sau khi NCT gửi SOS hoặc khi máy NCT nhận push INCIDENT_DISPATCHED: một câu chữ rất to (≥ 40sp) theo "
              "trạng thái, đọc bằng giọng nói tiếng Việt mỗi khi đổi. Bốn trạng thái: đang gửi (mất mạng, thử lại mỗi 10 giây), đã gửi "
              "trung tâm (có gói), đã báo người thân (SOS_NO_PLAN — QT-11), người hỗ trợ đang đến. \"Về màn hình chính\" → E03 (sự cố "
              "vẫn mở); push INCIDENT_CLOSED tự về E03.",
         fields=[
             ("Câu trạng thái", "Label", "\"Đang gửi yêu cầu trợ giúp…\" (chưa gửi được) · \"Đã gửi. Trung tâm ElderCare đang xem.\" "
              "(201, noPlan = false) · \"Đã báo người thân.\" (noPlan = true) · \"Người hỗ trợ đang đến\" (push / mission ASSIGNED, HANDLING)."),
             ("Giọng nói", "Text-to-Speech", "Đọc câu trạng thái bằng TTS tiếng Việt mỗi khi trạng thái đổi."),
             ("Nghe lại", "Button", "64dp, đọc lại câu hiện tại."),
             ("Về màn hình chính", "Button", "96dp → E03; sự cố vẫn mở. Đang ở \"Đang gửi…\" thì việc gửi lại vẫn chạy ở nền."),
             ("Gửi lại SOS", "Polling", "Mất mạng / 5xx → POST /device/sos (#45) lại mỗi 10 giây tới khi nhận 201; dải nhỏ \"Đang chờ mạng\"."),
             ("Trạng thái khi mở lại", "API call (ẩn)", "Vào từ banner E03 hoặc chạm thông báo → GET /device/me (#43): "
              "openIncident.mission ASSIGNED / HANDLING → \"Người hỗ trợ đang đến\"; có sự cố, chưa có nhiệm vụ → \"Đã gửi…\"; "
              "openIncident = null → E03."),
             ("Push INCIDENT_DISPATCHED", "Push handling", "App đang mở → đổi sang \"Người hỗ trợ đang đến\" + giọng nói; app ở nền → "
              "thông báo hệ thống (không PII), chạm → E04."),
             ("Push INCIDENT_CLOSED", "Push handling", "Tự về E03 (kể cả khi người thân chọn \"Tôi tự xử lý được\")."),
         ],
         db=[("elders", "R", "Xác thực khóa thiết bị; device.fcmToken để nhận push."),
             ("incidents", "CRU", "SOS gửi lại: tạo hoặc gộp sự cố (như E03); đọc sự cố đang mở."),
             ("rescue_missions", "R", "Nhiệm vụ đang chạy → trạng thái \"Người hỗ trợ đang đến\"."),
             ("subscriptions", "R", "activePlan khi gửi lại SOS."),
             ("notifications", "C", "Bản ghi cho người thân (SOS_NO_PLAN / INCIDENT_NEW); push tới máy NCT không lưu bản ghi.")],
         sql=[("Xác định trạng thái hiển thị (GET /device/me)",
               C_OPEN + f"const inc = db.incidents.findOne({{ elderId, status: {OPEN} }}, {{ status: 1 }})\n"
               "const m = inc && db.rescue_missions.findOne(\n"
               f"  {{ incidentId: inc._id, status: {RUN} }}, {{ status: 1 }})\n"
               "// m → \"Người hỗ trợ đang đến\" · inc, không m → \"Đã gửi…\" · inc = null → về E03"),
              ("Gửi push tới máy NCT (notifications.notifyDevice)",
               "db.elders.findOne({ _id: elderId }, { 'device.fcmToken': 1 })\n"
               "// push.send([fcmToken], { type: 'INCIDENT_DISPATCHED', id: incidentId })\n"
               "// FCM báo token hỏng → gỡ token\n"
               "db.elders.updateOne({ _id: elderId, 'device.fcmToken': badToken },\n"
               "  { $set: { 'device.fcmToken': null } })")]),

    dict(code="R01", name="Nhiệm vụ (trang chủ hiện trường)", ucs=["50", "51"], mock=M_R01,
         desc="Tab đầu của Chế độ nhân viên hiện trường, mở sau F01 với vai trò RESPONDER (FSD §3.1). Công tắc lớn Rảnh / Bận "
              "(FR-50) quyết định nhân viên có trong danh sách điều người ở C07; khóa ở Bận khi đang có nhiệm vụ chưa hoàn tất. "
              "Nhiệm vụ đang chạy (tối đa 1 — QT-07) luôn hiện đầu màn, chạm → R02. Thanh dưới: Nhiệm vụ · Lịch sử (R03) · "
              "Tài khoản (F03); chuông góc trên → F20.",
         fields=[
             ("Chuông thông báo", "Icon Button", "Số chưa đọc = unreadCount của GET /notifications (#40) → F20."),
             ("Rảnh / Bận", "Toggle", "Theo me.availability. Đổi → PUT /responder/availability {availability} (#47), spinner + khóa khi "
              "gửi. RESPONDER_HAS_ACTIVE_MISSION → toast \"Bạn đang có nhiệm vụ chưa hoàn tất\". Đăng xuất → server tự chuyển Bận."),
             ("Chú thích khóa", "Label", "Khi có nhiệm vụ đang chạy: công tắc khóa ở Bận + \"Hoàn tất nhiệm vụ để chuyển sang Rảnh\"."),
             ("Nhiệm vụ đang chạy", "Card", "GET /responder/missions?status=active (#48) → 0–1 MissionDetail: tên, tuổi NCT, địa chỉ, "
              "chip trạng thái (Đã giao / Đang xử lý), \"Giao lúc dd/MM/yyyy HH:mm\". Chạm → R02."),
             ("Chưa có nhiệm vụ", "Message", "Danh sách rỗng: \"Chưa có nhiệm vụ. Bật Rảnh để nhận nhiệm vụ.\""),
             ("Push MISSION_ASSIGNED", "Push handling", "Kênh ưu tiên cao, âm mission.ogg + rung; chạm (hoặc app đang mở) → R02 (missionId)."),
             ("Push MISSION_CANCELLED", "Push handling", "→ R01, tải lại danh sách và công tắc (server đã chuyển Rảnh)."),
             ("Thanh điều hướng", "Tab Bar", "Nhiệm vụ (R01) · Lịch sử (R03) · Tài khoản (F03)."),
         ],
         db=[("users", "RU", "Đọc / đổi availability của nhân viên hiện trường."),
             ("rescue_missions", "R", "Nhiệm vụ ASSIGNED / HANDLING của mình (index {responderId:1} unique partial)."),
             ("elders", "R", "Tên, ngày sinh (tính tuổi), địa chỉ NCT của nhiệm vụ."),
             ("notifications", "R", "Đếm thông báo chưa đọc cho chuông.")],
         sql=[("Đổi Rảnh / Bận (PUT /responder/availability)",
               C_RUN + "// sang AVAILABLE: chặn khi còn nhiệm vụ đang chạy\n"
               f"db.rescue_missions.countDocuments({{ responderId: userId, status: {RUN} }})\n"
               "// > 0 → RESPONDER_HAS_ACTIVE_MISSION\n"
               "db.users.findOneAndUpdate({ _id: userId, role: 'RESPONDER', status: 'ACTIVE' },\n"
               "  { $set: { availability } }, { returnDocument: 'after' })"),
              ("Nhiệm vụ đang chạy (GET /responder/missions?status=active)",
               C_RUN + f"const m = db.rescue_missions.findOne({{ responderId: userId, status: {RUN} }})\n"
               "db.elders.findOne({ _id: m.elderId },\n"
               "  { fullName: 1, dob: 1, gender: 1, address: 1, phone: 1 })"),
              ("Số thông báo chưa đọc (GET /notifications)",
               "db.notifications.countDocuments({ userId, readAt: null })")]),

    dict(code="R02", name="Chi tiết nhiệm vụ", ucs=["51", "52"], mock=M_R02,
         desc="Màn làm việc chính của nhân viên hiện trường, mở từ push MISSION_ASSIGNED hoặc thẻ nhiệm vụ ở R01. Hiện đủ thông tin "
              "để tới nơi: NCT, nguồn sự cố, địa chỉ + \"Chỉ đường\" (Google Maps), nút gọi NCT / nhân viên theo dõi, ghi chú y tế quan "
              "trọng. Một nút bước lớn ở đáy đi đúng thứ tự Đã giao → Đang xử lý → Hoàn tất (QT-08); hoàn tất đóng sự cố RESCUED, "
              "nhân viên tự về Rảnh. Nhiệm vụ bị hủy → hộp thoại lý do → R01.",
         fields=[
             ("Thông tin NCT", "Label", "elder.fullName, tuổi, giới tính; chip nguồn sự cố (Camera / Nhịp tim / SOS / Nhân viên tạo); "
              "\"Giao dd/MM/yyyy HH:mm\" (assignedAt)."),
             ("Địa chỉ", "Label", "elder.address (≤ 300 ký tự), hiện đủ, không cắt."),
             ("Chỉ đường", "Map Link", "Có location (GPS SOS) → Google Maps chỉ đường tới lat,lng; không có → tìm theo địa chỉ."),
             ("Gọi NCT / Gọi NV theo dõi", "Button", "Mở trình gọi điện tới elder.phone (ẩn nút nếu rỗng) / assignedBy.phone."),
             ("Lưu ý y tế", "Label", "medicalNotes (chỉ ALLERGY, CHRONIC), tối đa 3 dòng, khung viền đậm."),
             ("Tiến trình", "Timeline", "Mốc assignedAt · handlingAt · completedAt; mốc hiện tại đậm, mốc chưa tới vòng rỗng."),
             ("Nút bước", "Button (72dp)", "ASSIGNED: \"BẮT ĐẦU XỬ LÝ\" → PUT /missions/:id/status {status: HANDLING} (#50). HANDLING: "
              "\"HOÀN TẤT\" → hộp xác nhận + ô ghi chú tùy chọn (V-TEXT ≤ 1000) → {status: COMPLETED, note} → toast → R01. Spinner + khóa khi gửi."),
             ("Lỗi chuyển bước", "Message", "MISSION_INVALID_TRANSITION: details.current = CANCELLED → dialog \"Nhiệm vụ đã bị hủy: "
              "{cancelReason}\" → R01; khác → dialog 1 nút \"Đã hiểu\", tải lại màn."),
             ("Làm mới", "Polling", "GET /missions/:id (#49) khi vào màn, khi nhận push, mỗi 10 giây khi đang mở; status CANCELLED → dialog bị hủy."),
             ("Push MISSION_CANCELLED", "Push handling", "Dialog \"Nhiệm vụ đã bị hủy: {lý do}\" (NV theo dõi hủy / Người thân tự xử lý) → R01."),
         ],
         db=[("rescue_missions", "RU", "Đọc nhiệm vụ của mình; chuyển ASSIGNED → HANDLING → COMPLETED có điều kiện, ghi mốc giờ, note."),
             ("elders", "R", "Tên, ngày sinh, giới tính, địa chỉ, SĐT NCT."),
             ("incidents", "RU", "Nguồn, vị trí GPS; timeline MISSION_STATUS; COMPLETED → CLOSED kết quả RESCUED."),
             ("medical_records", "R", "Ghi chú dị ứng, bệnh nền (medicalHistory 🔒 giải mã ở service)."),
             ("users", "RU", "SĐT NV theo dõi (assignedBy); hoàn tất → availability AVAILABLE."),
             ("profiles", "R", "Họ tên NV theo dõi."),
             ("notifications", "C", "INCIDENT_CLOSED cho người thân sau khi hoàn tất (máy NCT chỉ nhận push).")],
         sql=[("Chi tiết nhiệm vụ (GET /missions/:id)",
               "const m = db.rescue_missions.findOne({ _id: missionId, responderId: userId })\n"
               "db.elders.findOne({ _id: m.elderId },\n"
               "  { fullName: 1, dob: 1, gender: 1, address: 1, phone: 1 })\n"
               "db.incidents.findOne({ _id: m.incidentId }, { source: 1, location: 1 })\n"
               "db.medical_records.find({ elderId: m.elderId, type: { $in: ['ALLERGY', 'CHRONIC'] } },\n"
               "  { type: 1, medicalHistory: 1 }).sort({ recordDate: -1 }).limit(3)"),
              ("Bắt đầu xử lý (PUT /missions/:id/status HANDLING)",
               "db.rescue_missions.findOneAndUpdate(\n"
               "  { _id: missionId, responderId: userId, status: 'ASSIGNED' },\n"
               "  { $set: { status: 'HANDLING', handlingAt: now } }, { returnDocument: 'after' })\n"
               "// null → MISSION_INVALID_TRANSITION (details.current)\n"
               "db.incidents.updateOne({ _id: m.incidentId }, { $push: { timeline:\n"
               "  { at: now, actorId: userId, action: 'MISSION_STATUS', detail: 'HANDLING' } } })"),
              ("Hoàn tất (COMPLETED — trong một transaction)",
               "db.rescue_missions.findOneAndUpdate(\n"
               "  { _id: missionId, responderId: userId, status: 'HANDLING' },\n"
               "  { $set: { status: 'COMPLETED', completedAt: now, note } })\n"
               "db.users.updateOne({ _id: userId }, { $set: { availability: 'AVAILABLE' } })\n"
               "db.incidents.updateOne({ _id: m.incidentId, status: { $ne: 'CLOSED' } },\n"
               "  { $set: { status: 'CLOSED', result: 'RESCUED', closedAt: now },\n"
               "    $push: { timeline: { at: now, actorId: userId, action: 'CLOSED' } } })\n"
               "// sau commit: INCIDENT_CLOSED → người thân (lưu notifications) + máy NCT")]),

    dict(code="R03", name="Lịch sử cứu hộ", ucs=["53"], mock=M_R03,
         desc="Tab Lịch sử của nhân viên hiện trường: các nhiệm vụ đã COMPLETED / CANCELLED của chính mình, mới nhất trước (FR-53). "
              "Mỗi dòng cho biết NCT, địa chỉ, ngày giao, kết quả (Hoàn tất / Bị hủy kèm lý do) và thời gian giao → hoàn tất. "
              "Màn chỉ đọc, phân trang 20 dòng khi cuộn.",
         fields=[
             ("Danh sách nhiệm vụ", "List", "GET /responder/missions?status=history&page=&size=20 (#48), mới nhất trước; cuộn tới cuối → tải trang kế."),
             ("Tên NCT", "Label", "elder.fullName (in đậm)."),
             ("Địa chỉ", "Label", "elder.address, tối đa 2 dòng."),
             ("Ngày giao", "Label", "assignedAt dạng dd/MM/yyyy HH:mm."),
             ("Kết quả", "Chip", "COMPLETED → \"Hoàn tất\"; CANCELLED → \"Bị hủy · {cancelReason}\" (vd \"Người thân tự xử lý\")."),
             ("Thời gian giao → hoàn tất", "Label", "Chỉ khi COMPLETED: completedAt − assignedAt, tính bằng phút."),
             ("Chưa có lịch sử", "Message", "Danh sách rỗng: \"Chưa có nhiệm vụ nào.\""),
             ("Thanh điều hướng", "Tab Bar", "Nhiệm vụ (R01) · Lịch sử (R03) · Tài khoản (F03); chuông góc trên → F20."),
         ],
         db=[("rescue_missions", "R", "Nhiệm vụ COMPLETED / CANCELLED của mình (index {responderId:1, createdAt:-1})."),
             ("elders", "R", "Tên, địa chỉ NCT của từng nhiệm vụ.")],
         sql=[("Lịch sử cứu hộ (GET /responder/missions?status=history)",
               "const q = { responderId: userId, status: { $in: ['COMPLETED', 'CANCELLED'] } }\n"
               "db.rescue_missions.find(q, { elderId: 1, status: 1, assignedAt: 1, handlingAt: 1,\n"
               "    completedAt: 1, cancelledAt: 1, cancelReason: 1 })\n"
               "  .sort({ createdAt: -1 }).skip((page - 1) * size).limit(size)\n"
               "db.rescue_missions.countDocuments(q)              // total"),
              ("Tên, địa chỉ NCT của trang hiện tại",
               "db.elders.find({ _id: { $in: elderIds } }, { fullName: 1, address: 1 })")]),
]


if __name__ == "__main__":
    os.makedirs(V21, exist_ok=True)
    assert [s["code"] for s in SCREENS] == ["E01", "E02", "E03", "E04", "R01", "R02", "R03"]
    colls = {"users", "profiles", "elders", "medical_records", "cameras", "wearables", "heart_rate_readings",
             "service_packages", "subscriptions", "payments", "incidents", "media", "rescue_missions", "notifications"}
    for s in SCREENS:
        assert all(len(u) == 2 and u.isdigit() for u in s["ucs"]), s["code"]
        assert 5 <= len([f for f in s["fields"] if len(f) == 3]) <= 10, s["code"]
        assert all(c in colls and set(crud) <= set("CRUD") for c, crud, _ in s["db"]), s["code"]
        assert 1 <= len(s["sql"]) <= 3, s["code"]
        for t, code in s["sql"]:
            for ln in code.split("\n"):
                assert len(ln) <= 86, (s["code"], t, len(ln), ln)
    for s in SCREENS:
        out = f"{V21}/{s['code']}.png"
        s["mock"](out)
        assert os.path.getsize(out) > 5000, out
        print("ok", out)
