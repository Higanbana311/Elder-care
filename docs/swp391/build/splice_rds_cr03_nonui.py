"""CR-03 v2.1: thay RDS §2.4 Non-UI Functions theo HLD / LLD v2.1 trong out/ElderCare2_RDS_Document.docx (chỉ mục này).
Chạy: python -I -X utf8 splice_rds_cr03_nonui.py"""
import re, random, shutil, zipfile
from html import escape

ROOT = r"D:/duAnCaNhan/ElderCare/docs/swp391"
DOCX = ROOT + "/out/ElderCare2_RDS_Document.docx"
BACKUP = ROOT + "/out/ElderCare2_RDS_Document_before-nonui-v2.1.docx"

INTRO = ("Các chức năng chạy nền, dịch vụ hệ thống và tích hợp không có giao diện. Hệ thống chỉ có một việc định kỳ "
         "(vòng kiểm thiết bị 60 giây); hạn gói, hạn đơn thanh toán, hạn mã QR được tính khi đọc dữ liệu nên không cần job.")
ROWS = [
    ("Phát hiện sự cố", "Dịch vụ AI phát hiện ngã (container ai)",
     "Python 3.12 + YOLO26-pose trên GPU. Mỗi 60 giây lấy danh sách camera cần phân tích (GET /internal/cameras: camera bật giám sát của NCT có gói còn hiệu lực), đọc RTSP ≥ 5 khung hình/giây, giữ bộ đệm 10 giây. Phát hiện ngã đủ ngưỡng CFG-07 → POST /internal/detections kèm ảnh + clip 10 giây; lỗi mạng thử lại 3 lần, giữ phát hiện trong RAM ≤ 5 phút."),
    ("Phát hiện sự cố", "Báo trạng thái camera",
     "Dịch vụ AI báo ONLINE / OFFLINE khi luồng đổi trạng thái (PUT /internal/cameras/:id/status) → backend cập nhật camera, push DEVICE_OFFLINE cho người thân (1 lần mỗi lần chuyển trạng thái)."),
    ("Phát hiện sự cố", "Tạo / gộp sự cố (incidents.raise)",
     "Một hàm duy nhất cho mọi nguồn (camera, nhịp tim, SOS, nhân viên tạo). Kiểm NCT có gói còn hiệu lực (không: SOS → push SOS_NO_PLAN cho người thân, dừng); có sự cố NEW / IN_PROGRESS thì gộp, không thì tạo mới (unique index một phần chống tạo trùng khi hai nguồn tới cùng lúc); người xử lý = nhân viên được giao; socket incident.new tới CMS; tạo mới thì push INCIDENT_NEW cho người thân."),
    ("Phát hiện sự cố", "Tải media lên Cloudinary",
     "Sau khi trả 201 cho dịch vụ AI, backend tải ảnh + clip lên Cloudinary chế độ authenticated (thử lại 3 lần, cách 5 giây) → media READY hoặc FAILED; sự cố vẫn được tạo khi tải lỗi. API chỉ trả URL có chữ ký hạn 1 giờ."),
    ("Nhịp tim", "Dịch vụ nền máy NCT",
     "flutter_foreground_task, chỉ chạy trên máy NCT: kết nối BLE với vòng tay tên EC-<mã vòng> (mã lấy từ GET /device/me mỗi 60 giây), đọc nhịp tim, trạng thái đeo, pin; mỗi CFG-04 gửi lô POST /device/heart-rate; mất mạng đệm RAM ≤ 1 giờ rồi gửi bù; tự chạy lại sau khởi động máy."),
    ("Nhịp tim", "Lưu nhịp tim & quy tắc bất thường (isAbnormal)",
     "Backend nhận lô: chỉ gói Advanced; lưu bản ghi đang đeo vào collection time-series (TTL 30 ngày), cập nhật pin / đeo / lần cuối của vòng tay; pin < CFG-06 → WEARABLE_LOW_BATTERY tối đa 1 lần / ngày. Trong CFG-03 gần nhất có ≥ 6 bản ghi và tất cả < 45 hoặc tất cả > 130 → tạo sự cố HEART_RATE."),
    ("SOS", "Gửi lại SOS khi mất mạng",
     "Máy NCT không gửi được SOS thì thử lại mỗi 10 giây tới khi thành công, E04 hiện \"Đang gửi…\"; không tự gọi điện."),
    ("Thiết bị", "Vòng kiểm thiết bị (deviceMonitor 60 giây)",
     "setInterval 60 giây khởi động cùng backend — việc định kỳ duy nhất: vòng tay đã gán hoặc máy NCT không có dữ liệu quá CFG-05 → push DEVICE_OFFLINE cho người thân (cờ offlineNotified để chỉ báo 1 lần; có dữ liệu mới thì đặt lại)."),
    ("Thanh toán", "Xử lý IPN VNPay / MoMo",
     "Endpoint công khai nhận IPN qua Funnel: kiểm chữ ký HMAC, tìm đơn, so số tiền; trong một transaction cập nhật có điều kiện PENDING → PAID (idempotent) và kích hoạt gói (tính ngày bắt đầu / kết thúc); push SUBSCRIPTION_ACTIVE. Sai chữ ký / số tiền → trả mã lỗi theo chuẩn cổng, không đổi dữ liệu, ghi log."),
    ("Thông báo", "Gửi push FCM (utils/push.js)",
     "Một hàm gửi duy nhất (firebase-admin), tin data-only chỉ gồm loại + mã bản ghi (không dữ liệu cá nhân); token hỏng → xóa token; FCM lỗi vẫn lưu bản ghi thông báo để xem ở F20."),
    ("Thông báo", "Realtime CMS (Socket.IO namespace /cms)",
     "Xác thực token CMS khi kết nối; room user:<id> và monitors (NCT chưa phân công). Sự kiện incident.new, incident.updated, elder.updated; CMS tự nối lại, C06 tự tải lại mỗi 30 giây để dự phòng."),
    ("Xem trực tiếp", "MediaMTX RTSP → HLS + hook live-auth",
     "Backend khai path cam_<id> qua API điều khiển MediaMTX khi thêm / sửa / xóa camera và lúc khởi động (sourceOnDemand: chỉ kéo luồng khi có người xem). Mỗi lần mở luồng MediaMTX gọi POST /internal/live-auth → backend kiểm token phiên xem → 200 / 401."),
    ("Bảo mật", "Xác thực & phân quyền",
     "Hàm kiểm trong service, controller gọi ở dòng đầu: checkLogin (JWT + tokenVersion, trạng thái, bắt buộc đổi mật khẩu; vai trò do service kiểm), checkDevice (khóa thiết bị máy NCT, lưu băm), checkServiceToken (token nội bộ, API /internal chỉ mở cổng 3001 trong mạng Docker); quan hệ dữ liệu kiểm bằng canAccessElder / canAccessIncident / canAccessMission → FORBIDDEN."),
    ("Bảo mật", "Mã hóa & che dữ liệu nhạy cảm",
     "AES-256-GCM cho địa chỉ RTSP camera, nội dung hồ sơ y tế, TOTP secret; mật khẩu băm argon2id; log (pino) che SĐT, mật khẩu, RTSP, hồ sơ y tế; push không chứa dữ liệu cá nhân."),
    ("Vận hành", "Healthcheck & xử lý lỗi",
     "GET /health (backend + MongoDB) cho Docker; container tự khởi động lại khi lỗi; một hàm xử lý lỗi cuối app.js chuyển AppError thành envelope lỗi chuẩn của API."),
]


def text_of(b): return "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", b))
T = r'(<w:t xml:space="preserve">)[^<]*(</w:t>)'


def main():
    shutil.copyfile(DOCX, BACKUP)
    zin = zipfile.ZipFile(BACKUP)
    files = {n: zin.read(n) for n in zin.namelist()}
    x = files["word/document.xml"].decode("utf8")
    used = set(re.findall(r'w14:paraId="([0-9A-F]{8})"', x))
    rnd = random.Random(24)

    def pid(m):
        while True:
            v = "%08X" % rnd.randrange(1, 0x7FFFFFFF)
            if v not in used: used.add(v); return f'w14:paraId="{v}"'

    def put(xml, vals):
        it = iter(vals)
        return re.sub(T, lambda m: m.group(1) + escape(next(it)) + m.group(2), xml)

    blocks = list(re.finditer(r"<w:p[ >].*?</w:p>|<w:p/>|<w:tbl>.*?</w:tbl>", x, flags=re.S))
    i = next(k for k, m in enumerate(blocks) if text_of(m.group()) == "2.4 Non-UI Functions")
    intro, tbl = blocks[i + 1], blocks[i + 2]
    assert tbl.group().startswith("<w:tbl>") and "System Function" in text_of(tbl.group())
    t = tbl.group()
    rows = re.findall(r"<w:tr[ >].*?</w:tr>", t, flags=re.S)
    assert len(re.findall(T, rows[1])) == 4
    body = "".join(re.sub(r'w14:paraId="[0-9A-F]{8}"', pid, put(rows[1], [str(k + 1), f, n, d])) for k, (f, n, d) in enumerate(ROWS))
    new_t = t[:t.index("<w:tr")] + rows[0] + body + "</w:tbl>"
    nt = len(re.findall(T, intro.group()))
    new_intro = put(intro.group(), [INTRO] + [""] * (nt - 1))
    x = x[:intro.start()] + new_intro + x[intro.end():tbl.start()] + new_t + x[tbl.end():]
    files["word/document.xml"] = x.encode("utf8")
    with zipfile.ZipFile(DOCX, "w", zipfile.ZIP_DEFLATED) as zo:
        for n in zin.namelist(): zo.writestr(n, files[n])
    print(f"2.4: {len(ROWS)} chức năng")


if __name__ == "__main__":
    main()
