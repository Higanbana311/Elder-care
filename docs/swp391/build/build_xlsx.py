"""Dựng 3 file Excel SWP391 (AI Usage, Project Tracking, Issues Report) từ chính file mẫu.
Chạy: python -I -X utf8 build_xlsx.py   (idempotent — ghi đè docs/swp391/out/ElderCare{0,1,4}_*.xlsx)
"""

import math
import re
from copy import copy
from datetime import datetime, timedelta

import openpyxl
from openpyxl.styles import Alignment
from openpyxl.worksheet.cell_range import MultiCellRange

ROOT = r"D:/duAnCaNhan/ElderCare"
TPL = ROOT + "/docs/templates-swp391"
OUT = ROOT + "/docs/swp391/out"
PROJECT = "ElderCare – Hệ thống theo dõi sức khỏe, cảnh báo và xử lý sự cố cho người cao tuổi"
AI_TOOL = "Claude Code (Claude Opus)"
DAY = datetime(2026, 12, 3)

# ---------------------------------------------------------------- dữ liệu màn hình / chức năng (phạm vi v2.1.1, CR-03)
# 41 màn hình + FR của từng màn lấy từ tiêu đề "### SCR-xxx — tên *(FR-..)*" của FSD v2.1; feature / actor / mô tả ở bảng dưới.
FSD_TXT = open(ROOT + "/docs/ba/FSD.md", encoding="utf8").read()
FSD = {m[0]: (m[1], ", ".join(re.findall(r"FR-\d\d", m[2])))
       for m in re.findall(r"^### SCR-([EFRC]\d\d) — (.+?) \*\((.+)$", FSD_TXT, re.M)}

FAM, NCT, RES, MON, ADM = "Người thân", "Người cao tuổi (máy NCT)", "Nhân viên hiện trường", "Nhân viên theo dõi", "Admin"
SCR_TXT = """
E01|Hồ sơ NCT & gắn máy|NCT|Máy chưa gắn mở camera quét QR trên máy người thân → POST /device/pair, lưu khóa thiết bị vào bộ nhớ an toàn; nút Đăng nhập cho người thân / nhân viên hiện trường.
E02|Hồ sơ NCT & gắn máy|NCT|Kiểm tra 4 quyền chữ to (Vị trí, Thông báo, Bluetooth, chạy nền); Xong → khởi động dịch vụ nền và gửi FCM token.
E03|Sự cố & SOS|NCT|Màn hình chính: nút SOS giữ 3 giây (CFG-12), trạng thái vòng tay, dòng chưa có gói, banner thiếu quyền; GET /device/me định kỳ; nút SOS trên vòng và cảnh báo ngã từ vòng (FR-34, CR-05).
E04|Sự cố & SOS|NCT|Trạng thái trợ giúp chữ rất to + giọng nói: đang gửi / đã gửi trung tâm / phát hiện ngã — đã báo trung tâm / đã báo người thân / người hỗ trợ đang đến; tự về E03 khi sự cố đóng.
F01|Tài khoản|FAM,RES|Đăng nhập bằng SĐT + mật khẩu (channel APP), chuyển F04 hoặc R01 theo vai trò; dialog Quên mật khẩu với số hỗ trợ CFG-16.
F02|Tài khoản|FAM|Đăng ký người thân: họ tên, ngày sinh, SĐT, mật khẩu, đồng ý điều khoản; rate limit 5 / IP / giờ; không OTP.
F03|Tài khoản|FAM,RES|Hồ sơ cá nhân, đổi mật khẩu (bắt buộc khi có mật khẩu tạm), đăng xuất (nhân viên hiện trường tự chuyển Bận).
F04|Hồ sơ NCT & gắn máy|FAM|Danh sách NCT: tuổi, nhãn gói, máy NCT đã gắn, chấm đỏ khi có sự cố đang mở; nút + thêm NCT.
F05|Hồ sơ NCT & gắn máy|FAM|Thêm / sửa NCT (họ tên, ngày sinh, giới tính, địa chỉ cứu hộ, SĐT, ghi chú); xóa hồ sơ theo QT-12.
F06|Hồ sơ NCT & gắn máy|FAM|Trang NCT: thẻ sự cố đang mở, thẻ máy NCT (gắn / gỡ), lưới mục hồ sơ y tế, camera, vòng tay, nhịp tim, gói, lịch sử sự cố.
F07|Hồ sơ NCT & gắn máy|FAM|Hiện QR gắn máy hạn 5 phút (CFG-01), hỏi pair-status mỗi 2 giây, Tạo mã mới khi hết hạn.
F08|Hồ sơ y tế|FAM|Danh sách hồ sơ y tế theo loại (bệnh nền, tiền sử, dị ứng, thuốc, khác), mới trước.
F09|Hồ sơ y tế|FAM|Thêm / sửa / xóa hồ sơ y tế, đính kèm ảnh / PDF ≤ 5 MB lên Cloudinary; nội dung mã hóa AES-256-GCM.
F10|Camera|FAM|Danh sách camera với trạng thái Đang hoạt động / Mất kết nối / Đã tắt giám sát; nút Xem trực tiếp.
F11|Camera|FAM|Thêm / sửa camera RTSP (tối đa 4 — CFG-14), công tắc Giám sát; RTSP mã hóa, không trả ra API.
F12|Camera|FAM|Xem trực tiếp HLS qua MediaMTX, phiên 5 phút (CFG-11), Xem tiếp khi hết hạn.
F13|Vòng tay & nhịp tim|FAM|Ghép vòng tay bằng QR / mã (Advanced); trạng thái kết nối, đeo, pin; gỡ vòng trả về kho.
F14|Vòng tay & nhịp tim|FAM|Nhịp tim mới nhất (đỏ khi ngoài ngưỡng CFG-02) + SpO2 tham khảo, biểu đồ 1 giờ / 24 giờ / 7 ngày, số lần ngoài ngưỡng.
F15|Gói & thanh toán|FAM|Gói hiện tại + số ngày còn lại, so sánh Basic / Advanced, gói đang bán, lịch sử đăng ký kèm cổng / trạng thái đơn.
F16|Gói & thanh toán|FAM|Đăng ký gói: ngày bắt đầu → kết thúc (cộng dồn QT-04), 2 ô đồng ý, chọn VNPay / MoMo, mở trang thanh toán.
F17|Gói & thanh toán|FAM|Chờ IPN (hỏi mỗi 2 giây ≤ 60 giây): thành công / thất bại – thử lại / chưa có kết quả.
F18|Sự cố & SOS|FAM|Lịch sử sự cố theo NCT, khoảng thời gian; nguồn và kết quả từng sự cố.
F19|Sự cố & SOS|FAM|Chi tiết sự cố: ảnh / clip, vị trí, nhịp tim, dòng thời gian; thẻ phản hồi Tôi tự xử lý được / Cần trung tâm hỗ trợ (QT-17).
F20|Thông báo|FAM,RES|Danh sách thông báo, đánh dấu đã đọc, chạm mở màn theo loại thông báo.
R01|Cứu hộ hiện trường|RES|Công tắc Rảnh / Bận (khóa khi có nhiệm vụ đang chạy), thẻ nhiệm vụ đang chạy.
R02|Cứu hộ hiện trường|RES|Chi tiết nhiệm vụ: địa chỉ + chỉ đường, gọi NCT / nhân viên theo dõi, dị ứng & bệnh nền, nút Bắt đầu xử lý → Hoàn tất.
R03|Cứu hộ hiện trường|RES|Lịch sử cứu hộ: NCT, ngày, kết quả Hoàn tất / Bị hủy, thời gian xử lý.
C01|Tài khoản|MON,ADM|Đăng nhập CMS (channel CMS); Admin chuyển sang C02 với tempToken.
C02|Tài khoản|ADM|Thiết lập TOTP lần đầu (QR + secret) hoặc nhập mã 6 số; sai tính vào khóa tạm CFG-10.
C03|Tài khoản|MON,ADM|Hồ sơ cá nhân, đổi mật khẩu, đăng xuất trên Web CMS.
C04|Trung tâm theo dõi|MON|Bảng theo dõi NCT được giao / chưa phân công: nhịp tim + SpO2 tham khảo, camera, vòng tay, máy NCT, sự cố đang mở; realtime Socket.IO.
C05|Trung tâm theo dõi|MON|Chi tiết NCT: hồ sơ y tế, lưới camera xem trực tiếp, nhịp tim + SpO2 tham khảo, sự cố gần đây; Tạo sự cố thủ công.
C06|Trung tâm theo dõi|MON|Cảnh báo đang mở + thông báo nổi và âm báo lặp toàn CMS; cột phản hồi người thân, nhiệm vụ.
C07|Trung tâm theo dõi|MON|Xử lý sự cố 3 cột: thông tin, bằng chứng, hành động (Xử lý, Điều nhân viên hiện trường, Gọi xe ngoài, Đóng, Hủy nhiệm vụ).
C08|Trung tâm theo dõi|MON|Lịch sử sự cố đã đóng: lọc NCT, nguồn, kết quả, thời gian; mở C07 chỉ đọc.
C09|Quản trị|ADM|Người dùng (người thân): danh sách NCT của họ, khóa / mở khóa / đặt lại mật khẩu (mật khẩu tạm hiện 1 lần).
C10|Quản trị|ADM|Nhân viên (theo dõi, hiện trường, Admin): thêm, sửa họ tên, khóa / mở khóa, đặt lại mật khẩu; số NCT được giao, Rảnh / Bận.
C11|Quản trị|ADM|Gói dịch vụ: thêm / sửa tên, loại Basic / Advanced, thời hạn, giá, đang bán.
C12|Quản trị|ADM|Thiết bị: kho vòng tay (nhập, đánh dấu hỏng, thu hồi), danh sách camera chỉ xem.
C13|Quản trị|ADM|Phân công NCT: tab Chưa phân công / Đã phân công, giao nhiều NCT cho một nhân viên theo dõi; sự cố mở chuyển theo.
C14|Quản trị|ADM|Báo cáo thống kê: người dùng, gói đang hiệu lực, doanh thu, sự cố theo nguồn / kết quả, thời gian xử lý; xuất CSV.
"""
ACT = dict(FAM=FAM, NCT=NCT, RES=RES, MON=MON, ADM=ADM)
SCREENS = []
for line in SCR_TXT.strip().splitlines():
    code, feat, actors, desc = line.split("|")
    SCREENS.append(dict(code=code, name=FSD[code][0], feature=feat, roles=[ACT[a] for a in actors.split(",")], description=desc))
FSD_FR = {c: v[1] for c, v in FSD.items()}


def module_of(fr):
    """FR → nhóm service backend (LLD v2.1 §7)."""
    n = int(fr[3:])
    return {1: "auth", 2: "auth", 3: "auth", 4: "auth", 5: "auth", 10: "elders", 11: "medicalRecords", 12: "elders, device",
            13: "cameras", 14: "wearables", 20: "billing", 21: "billing", 22: "billing", 30: "internal, incidents",
            31: "device, heartRate", 32: "device, incidents", 34: "device, incidents", 33: "cameras, notifications", 40: "elders", 41: "cameras",
            42: "heartRate, medicalRecords", 43: "incidents", 44: "incidents, missions", 45: "incidents", 46: "incidents",
            50: "missions", 51: "missions", 52: "missions", 53: "missions", 55: "notifications"}.get(n, "admin")


# Iteration — GIẢ ĐỊNH (chưa có hạn chót): iter1 nền tảng, tài khoản, hồ sơ NCT, gắn máy; iter2 gói & thanh toán, phân công,
# camera; iter3 phát hiện & xử lý sự cố, cứu hộ hiện trường; iter4 vòng tay & nhịp tim, thiết bị, thống kê.
ITER_OF = {}
for k, codes in {1: "E01 E02 F01 F02 F03 F04 F05 F06 F07 F08 F09 C01 C02 C03 C09 C10",
                 2: "F10 F11 F12 F15 F16 F17 C11 C13",
                 3: "E03 E04 F18 F19 F20 R01 R02 R03 C04 C05 C06 C07 C08",
                 4: "F13 F14 C12 C14"}.items():
    ITER_OF.update(dict.fromkeys(codes.split(), k))

# Chức năng không UI: code | tên | feature | iteration | FR / NFR | nhóm service | mô tả (nguồn: HLD / LLD v2.1, RDS §2.4)
SYS_TXT = """
SYS-01|Hạ tầng triển khai (Docker Compose, Tailscale Funnel)|Nền tảng|1|NFR-08, NFR-19|deploy|Docker Compose 3 service (backend Express, ai, mediamtx) trên PC RTX 5060 Ti, CSDL trên MongoDB Atlas M0 (CR-04); Funnel map cổng 3000 và /live, cổng 3001 (/internal) chỉ trong mạng Docker; healthcheck /health, mongodump từ Atlas hằng ngày giữ 7 bản.
SYS-02|Xác thực, phân quyền & mã hóa trường|Nền tảng|1|FR-02, FR-03, NFR-12, NFR-13|auth, utils/access|Kiểm trong service, controller gọi ở dòng đầu: authService.checkLogin / checkTotpToken / checkServiceToken, deviceService.checkDevice; vai trò do service kiểm (FORBIDDEN); JWT một token (app 30 ngày, CMS 12 giờ) thu hồi bằng tokenVersion; canAccessElder / Incident / Mission (QT-02); AES-256-GCM cho rtspUrl, hồ sơ y tế, totpSecret.
SYS-03|Lưu media trên Cloudinary|Nền tảng|1|FR-11, FR-30, QT-16|utils/media|Tải tệp hồ sơ y tế và ảnh / clip sự cố chế độ authenticated, URL tải có chữ ký 1 giờ (CFG-15); tải nền 3 lần cho media sự cố.
SYS-04|Thanh toán VNPay / MoMo & IPN|Gói & thanh toán|2|FR-21, FR-22, NFR-07|billing|Tạo đơn PENDING và payUrl; IPN kiểm chữ ký HMAC, số tiền; Payment PENDING → PAID có điều kiện trong transaction (idempotent), kích hoạt gói cộng dồn QT-04; activePlan() là định nghĩa gói còn hiệu lực duy nhất.
SYS-05|Xem trực tiếp MediaMTX|Camera|2|FR-41|cameras, internal|Backend khai path cam_<id> qua Control API; token xem 5 phút; MediaMTX hỏi /internal/live-auth ở mỗi yêu cầu HLS.
SYS-06|Dịch vụ AI phát hiện ngã bằng camera|Sự cố & SOS|3|FR-30, NFR-04, NFR-05|ai (Python), internal|Đọc RTSP từng camera của NCT có gói, YOLO26-pose mỗi 0,2 s, nằm ≥ 0,6 liên tục ≥ 10 s (CFG-07) → POST /internal/detections kèm ảnh + clip 10 s; báo trạng thái camera ONLINE / OFFLINE.
SYS-07|Tạo / gộp sự cố (incidents.raise)|Sự cố & SOS|3|FR-30, FR-31, FR-32, FR-34, QT-05, QT-11|incidents|Cửa duy nhất tạo sự cố từ camera, nhịp tim, SOS, ngã vòng tay (WEARABLE_FALL — CR-05); unique partial index một sự cố mở / NCT, E11000 → gộp; không có gói: SOS chỉ báo người thân.
SYS-08|Push FCM & Socket.IO CMS|Thông báo|3|FR-43, FR-55, QT-15|notifications, socket|Một hàm utils/push.js gửi FCM không PII, lưu notifications; Socket.IO namespace /cms phòng user:<id> và monitors, sự kiện incident.new / incident.updated / elder.updated.
SYS-09|Điều nhân viên hiện trường & nhiệm vụ|Cứu hộ hiện trường|3|FR-44, FR-52, QT-07, QT-08|missions|AVAILABLE → BUSY bằng một lệnh có điều kiện; unique partial index một nhiệm vụ đang chạy / người và / sự cố; COMPLETED đóng sự cố RESCUED; người thân tự xử lý hủy nhiệm vụ.
SYS-10|Firmware vòng tay ElderCare (nRF52840)|Vòng tay & nhịp tim|4|FR-14, FR-31, FR-32, FR-34, NFR-06|firmware/band|Sketch Arduino cho nRF52840 SuperMini + MAX30102 + MPU6050 + 1 nút (CR-05): GATT Heart Rate 0x180D, Battery 0x180F, dịch vụ riêng wearableCode, wornState, spo2, sosButton (giữ CFG-12), fallAlert (ngưỡng CFG-17); quảng bá tên EC-<mã vòng>.
SYS-11|Dịch vụ nền máy NCT & gửi nhịp tim|Vòng tay & nhịp tim|4|FR-31, FR-32, FR-33, FR-34, NFR-10|device, heartRate|Foreground service: GET /device/me mỗi 60 s, nối BLE vòng tay, sosButton → SOS, fallAlert → POST /device/sos cause FALL, đệm nhịp tim + SpO2 RAM ≤ 360 bản ghi, gửi mỗi 10 s (CFG-04); backend lưu time-series TTL 30 ngày, isAbnormal() → raise(HEART_RATE).
SYS-12|Giám sát thiết bị mất kết nối (deviceMonitor)|Vòng tay & nhịp tim|4|FR-33, QT-10|jobs, notifications|setInterval 60 s: vòng tay / máy NCT im quá CFG-05 (2 phút) → DEVICE_OFFLINE một lần; pin < CFG-06 → WEARABLE_LOW_BATTERY tối đa 1 lần / ngày.
"""

ITEMS = []
for s in SCREENS:
    frs = FSD_FR[s["code"]]
    mods = ", ".join(dict.fromkeys(m for f in frs.split(", ") for m in module_of(f).split(", ")))
    ITEMS.append(dict(code=s["code"], name=s["name"], label=f"{s['code']} {s['name']}", feat=s["feature"],
                      actor=", ".join(s["roles"]), iter=ITER_OF[s["code"]], frs=frs, mod=mods, desc=s["description"]))
for line in SYS_TXT.strip().splitlines():
    code, name, feat, it, frs, mod, desc = line.split("|")
    ITEMS.append(dict(code=code, name=name, label=f"{code} {name}", feat=feat, actor="Hệ thống",
                      iter=int(it), frs=frs, mod=mod, desc=desc))
assert len(SCREENS) == 41 and len(ITER_OF) == 41 and len(ITEMS) == 53
assert len({i["code"] for i in ITEMS}) == 53

# Hạn iteration — GIẢ ĐỊNH (chưa có hạn chót): 3 tuần/iteration.
ITER_END = {1: datetime(2026, 12, 28, 17), 2: datetime(2027, 1, 18, 17),
            3: datetime(2027, 2, 15, 17), 4: datetime(2027, 3, 8, 17)}
DOC_DONE = datetime(2026, 12, 7, 17)   # bộ tài liệu v2.1.1 (CR-03) hoàn tất
OLD_DONE = datetime(2026, 12, 2, 17)   # mốc các issue của phạm vi cũ

RDS_APP = {"E": "III.1 Chế độ NCT", "F": "III.2 Chế độ người thân", "R": "III.3 Chế độ nhân viên hiện trường", "C": "III.4 Web CMS"}


def uc_of(frs):
    return ", ".join("UC-" + f.split("-")[1] for f in frs.split(", ") if f.startswith("FR-"))


def rds_ref(it):
    if it["code"].startswith("SYS"):
        return "RDS I.2.4 Non-UI Functions"
    return f"RDS II ({uc_of(it['frs'])}), {RDS_APP[it['code'][0]]}"


def notes(it):
    fsd = "HLD / LLD v2.1" if it["code"].startswith("SYS") else f"FSD SCR-{it['code']}"
    return f"{rds_ref(it)}; SDS II nhóm {it['mod']}; {fsd} ({it['frs']})"


# ---------------------------------------------------------------- tiện ích định dạng
def snapshot(ws, row, ncol):
    return [copy(ws.cell(row, c)._style) for c in range(1, ncol + 1)]


def apply(ws, row, styles):
    for c, s in enumerate(styles, 1):
        ws.cell(row, c)._style = copy(s)


def wrap(ws, row, cols):
    for c in cols:
        cell = ws.cell(row, c)
        a = copy(cell.alignment)
        cell.alignment = Alignment(horizontal=a.horizontal, vertical=a.vertical or "top", wrap_text=True)


def wrap_lines(text, per):
    """Số dòng khi ngắt theo từ (greedy) với `per` ký tự/dòng."""
    n, cur = 1, 0
    for word in text.split():
        L = len(word)
        if cur and cur + 1 + L > per:
            n, cur = n + 1, 0
        cur = cur + 1 + L if cur else L
        while cur > per:
            n, cur = n + 1, cur - per
    return n


def fit_height(ws, row, line_pt, k=1.15, min_h=None):
    """Ước lượng chiều cao dòng theo số dòng chữ khi wrap (Excel/LibreOffice không tự giãn dòng có height cố định)."""
    lines = 1
    for cell in ws[row]:
        if cell.value is None or isinstance(cell.value, (int, float, datetime)):
            continue
        w = ws.column_dimensions[cell.column_letter].width or 8.43
        per = max(1.0, (w - 1) * k)  # k = số ký tự / đơn vị độ rộng cột (đo trên bản PDF LibreOffice)
        lines = max(lines, sum(wrap_lines(p, per) for p in str(cell.value).split("\n")))
    h = lines * line_pt + 4
    ws.row_dimensions[row].height = max(h, min_h or 0)


def set_dv(ws, formula, ref):
    for dv in ws.data_validations.dataValidation:
        if dv.formula1 == formula:
            dv.sqref = MultiCellRange(ref)
            return dv
    raise KeyError(formula)


def print_fit(wb):
    """In ngang, vừa 1 trang bề ngang (mẫu không đặt vùng in → LibreOffice/Excel cắt cột sang trang khác)."""
    for ws in wb.worksheets:
        ws.page_setup.orientation = "landscape"
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0


def clear_rows(ws, first, last, ncol):
    for r in range(first, last + 1):
        for c in range(1, ncol + 1):
            ws.cell(r, c).value = None


# ---------------------------------------------------------------- 1. Project Tracking
def build_tracking():
    wb = openpyxl.load_workbook(TPL + "/Template1_Project_Tracking.xlsx")
    ws = wb["Project"]
    st = snapshot(ws, 7, 10)  # dòng mẫu "User Login" (E wrap)
    clear_rows(ws, 4, 7, 10)
    rows = sorted(ITEMS, key=lambda i: (i["iter"], ITEMS.index(i)))
    for n, it in enumerate(rows):
        r = 4 + n
        apply(ws, r, st)
        wrap(ws, r, (2, 3, 4))  # tên màn/feature/actor dài hơn độ rộng cột mẫu
        ws.cell(r, 1).value = "=ROW()-3"
        for c, v in zip(range(2, 10), (it["label"], it["feat"], it["actor"], it["desc"], "Dev", "To Do",
                                       f"iter{it['iter']}", "none")):
            ws.cell(r, c).value = v
        fit_height(ws, r, 12.75)
    last = 3 + len(rows)
    set_dv(ws, '"To Do, Doing, Done, Updated"', f"G4:G{last}")
    set_dv(ws, '"iter1, iter2, iter3, iter4"', f"H4:H{last}")
    # mẫu có thêm DV "iter2..iter5" cho H5:H7 — chồng lên vùng trên và loại iter1 → bỏ
    ws.data_validations.dataValidation = [d for d in ws.data_validations.dataValidation
                                          if d.formula1 != '"iter2, iter3, iter4, iter5"']
    set_dv(ws, '"none, iter2, iter3, iter4"', f"I4:I{last}")
    ws.auto_filter.ref = f"A3:E{last}"

    for k in range(1, 5):
        ws = wb[f"Iter{k}"]
        st = snapshot(ws, 7, 9)
        clear_rows(ws, 6, 7, 9)
        its = [i for i in rows if i["iter"] == k]
        for n, it in enumerate(its):
            r = 6 + n
            apply(ws, r, st)
            wrap(ws, r, (2, 3, 9))
            ws.cell(r, 1).value = "=ROW()-5"
            for c, v in zip(range(2, 10), (it["label"], it["feat"], it["desc"], "Dev", "To Do", "Done", "Done",
                                           notes(it))):
                ws.cell(r, c).value = v
            fit_height(ws, r, 12.75)
        last = 5 + len(its)
        set_dv(ws, '"To Do, Doing, Done"', f"F6:F{last}")
        set_dv(ws, '"Pending, Doing, Done"', f"G6:H{last}")
    print_fit(wb)
    wb.save(OUT + "/ElderCare1_Project_Tracking.xlsx")
    return rows


# ---------------------------------------------------------------- 2. Issues Report
REAL_ISSUES = [
    # title, description, state, assignee, milestone, labels, functions, due
    # Các Change Request của phạm vi cũ giữ lại làm lịch sử (như Record of Changes), đã ghi rõ bị CR sau thay thế.
    ("Q1–Q8: câu hỏi mở của BRD v0.1",
     "BRD v0.1 có 8 câu hỏi mở (loại camera, nền tảng, hình thức báo động, không ai phản hồi, SMS, quy mô, phạm vi). "
     "Chủ dự án trả lời ngày 02/12/2026 → chốt D-01..D-08; D-01 (camera RTSP), D-04 (chỉ Android), D-05 (không SMS), D-07 (demo đồ án) "
     "vẫn hiệu lực ở v2.1.",
     "Closed", "BA", 1, "Issue, 3_Done", "Toàn hệ thống", OLD_DONE),
    ("CR D-09..D-15: đổi phạm vi sau GATE-1 (lịch sử)",
     "Chủ dự án đổi phạm vi ngày 02/12/2026 (tách 3 app, ghép QR, thiết bị đeo của hãng, đặt lịch khám…). Đã bị CR-02 rồi CR-03 thay thế.",
     "Closed", "BA", 1, "Change Request, 3_Done", "Toàn hệ thống", OLD_DONE),
    ("CR T-07: Bỏ OTP ở bản demo",
     "Bỏ OTP (vẫn hiệu lực ở v2.1, D-47): đăng ký chỉ SĐT + mật khẩu, quên mật khẩu gọi số hỗ trợ để Admin đặt lại (FR-04, CFG-16). "
     "Rủi ro RT-09 được chấp nhận cho demo; Admin dùng TOTP (FR-03).",
     "Closed", "BA", 1, "Change Request, 3_Done", "F02 Đăng ký, F01 Đăng nhập, C09 Người dùng", OLD_DONE),
    ("CR-01 (D-16..D-18): Gộp actor 13 → 10",
     "Chủ dự án chốt ngày 03/12/2026. Các vai trò bác sĩ / quản trị đã bị CR-02 rồi CR-03 thay thế (CMS 2 vai trò Admin, Nhân viên theo dõi).",
     "Closed", "BA", 1, "Change Request, 3_Done", "Toàn hệ thống", datetime(2026, 12, 3, 12)),
    ("CR-02 (D-19..D-38): Đổi phạm vi theo góp ý giáo viên hướng dẫn",
     "Gói Free / Premium, ngã qua điện thoại, \"Tôi ổn\", hồ sơ sức khỏe, báo cáo tuần, chăm sóc tại nhà, Web CMS 3 vai trò; viết lại bộ tài liệu "
     "v1.0 (RDS v2.0). Đã bị CR-03 thay thế (bản lưu ở docs/_archive/cr02/).",
     "Closed", "BA", 1, "Change Request, 3_Done", "Toàn hệ thống", datetime(2026, 12, 6, 12)),
    ("CR T-02: Backend Express 5 + JavaScript chia lớp thay NestJS 11 + TypeScript",
     "Chủ dự án đổi ngày 05/12/2026 để nhóm tự giải thích code trước hội đồng (ADR-19): routes → controllers → services → models (07/12/2026 "
     "chuyển kiểm token / dữ liệu / vai trò vào service), Swagger tự sinh ở /api/docs. Rủi ro RT-18 (không kiểu tĩnh) giảm bằng utils/enums.js, "
     "Mongoose enum, utils/validators.js.",
     "Closed", "SA", 1, "Change Request, 3_Done", "SYS-01 Hạ tầng triển khai, SYS-02 Xác thực, phân quyền & mã hóa trường", datetime(2026, 12, 5, 17)),
    ("CR-03 (D-39..D-55): Đồng bộ phạm vi theo RDS Google Docs của nhóm",
     "12 actor (thêm Response Staff dùng app, Guest, Cloudinary, IP Camera, FCM); app Android 3 chế độ, CMS 2 vai trò; gói Basic / Advanced đều trả phí; "
     "không OTP, Admin TOTP; bỏ \"Tôi ổn\", ngã qua điện thoại, báo cáo tuần, chăm sóc tại nhà, trực / leo thang; swimlane Incident Handling mới "
     "(người thân phản hồi, nhiệm vụ ASSIGNED → HANDLING → COMPLETED). Đã viết lại BRD, SRS (35 FR), FSD (41 màn), HLD, LLD (14 collection), "
     "api-spec (81 endpoint), design v2.1.1 và bộ SWP391 (RDS v2.1, SDS v2.1, Final Release v2.1); chủ dự án duyệt GATE-CR-2 và GATE-3 ngày 07/12/2026.",
     "Closed", "BA", 1, "Change Request, 3_Done", "Toàn hệ thống (35 UC, 41 màn hình, 14 collection)", DOC_DONE),
    ("CR-04: CSDL dùng MongoDB Atlas M0 thay container mongo trên PC",
     "Cả nhóm dùng chung một CSDL khi lập trình, không phụ thuộc PC demo bật (ADR-28). Code không đổi: transaction, time-series + TTL đã thử "
     "trên M0. Sửa techstack v2.2 (T-03, T-06, RT-19), HLD v2.2, architecture, RDS / SDS V2.2, Final Release v2.2 (cài đặt, sao lưu "
     "mongodump từ Atlas). Rủi ro: dữ liệu sức khỏe ở cloud, giới hạn 512 MB, phải cho phép từng IP. Duyệt 07/12/2026.",
     "Closed", "SA", 1, "Change Request, 3_Done", "SYS-01 Hạ tầng triển khai (Docker Compose, Tailscale Funnel)", datetime(2026, 12, 7, 23)),
    ("CR-05 (D-56..D-58): Vòng tay Advanced thêm SpO2, nút SOS, phát hiện ngã",
     "Chủ dự án duyệt 07/12/2026: SpO2 từ MAX30102 chỉ hiển thị \"tham khảo\" (không ngưỡng, không sự cố); 1 nút trên vòng giữ CFG-12 → "
     "luồng SOS FR-32; lắp lại MPU6050 (chỉ gia tốc kế) phát hiện ngã CFG-17 → FR-34, POST /device/sos cause FALL, nguồn sự cố mới "
     "WEARABLE_FALL, không cho hủy. Sửa BRD / SRS / FSD v2.3, RDS / SDS V2.3 (UC-34), Final Release v2.3. Thêm ≈ 30–45k đ linh kiện; "
     "pin NFR-06 đo lại.",
     "Closed", "BA", 1, "Change Request, 3_Done", "SYS-10 Firmware vòng tay ElderCare (nRF52840), SYS-11 Dịch vụ nền máy NCT & gửi nhịp tim, "
     "E03 Màn hình chính (SOS), F14 Nhịp tim, C04 Bảng theo dõi NCT", datetime(2026, 12, 7, 23, 30)),
    ("Backend: kiểm token, dữ liệu, vai trò chuyển vào service (bỏ thư mục kiểm riêng)",
     "Chủ dự án đổi ngày 07/12/2026 cho nhóm dễ đọc code: controller gọi authService.checkLogin(req) ở dòng đầu, service kiểm dữ liệu "
     "bằng utils/validators.js (check.throwIfInvalid, thay thư viện kiểm dữ liệu) và vai trò, sai → throw AppError; rate limit và hàm xử lý "
     "lỗi duy nhất ở app.js; luồng route → controller → service → model. Sửa HLD §7.1/§7.3, LLD §2, techstack, RDS V2.4, SDS (vẽ lại "
     "package backend, class auth / device / records). 13/13 test qua.",
     "Closed", "SA", 1, "Change Request, 3_Done", "SYS-02 Xác thực, phân quyền & mã hóa trường", datetime(2026, 12, 7, 23, 45)),
    ("Chốt 4 điểm treo của tài liệu v2.1",
     "IncidentSummary thêm startedAt, familyRespondedAt (F19); Subscription thêm payment {provider, status} (F15); C07 cho Đóng — không cần xử lý "
     "cả ở NEW (khớp FR-44); thêm CFG-16 SĐT hỗ trợ là hằng số trong app / CMS. Tài liệu lên v2.1.1.",
     "Closed", "SA", 1, "Issue, 3_Done", "F15 Gói dịch vụ, F19 Chi tiết sự cố & phản hồi, C07 Xử lý sự cố, F01 Đăng nhập", DOC_DONE),
    ("OQ-01: Kênh gửi OTP",
     "Câu hỏi mở trong SRS v0.1, chuyển SA chốt. Đã đóng: bỏ OTP ở bản demo (T-07).",
     "Closed", "SA", 1, "Issue, 3_Done", "F02 Đăng ký, F01 Đăng nhập", OLD_DONE),
    ("OQ-02: Máy xử lý AI đặt ở đâu",
     "Câu hỏi mở trong SRS v0.1, chuyển SA chốt. Đã đóng: toàn bộ hệ thống chạy trên PC RTX 5060 Ti cùng mạng LAN với camera (T-06).",
     "Closed", "SA", 1, "Issue, 3_Done", "SYS-06 Dịch vụ AI phát hiện ngã bằng camera", OLD_DONE),
    ("Xác nhận các dòng techstack ⏳ của CR-03 (T-12 Cloudinary, T-13 FCM, TOTP, Socket.IO, gói Flutter)",
     "Cloudinary (media authenticated), FCM qua một hàm utils/push.js, otplib + qrcode, Socket.IO /cms, multer, hls.js, bỏ MPU6050 khỏi vòng tay… "
     "chủ dự án đã xác nhận cùng GATE-CR-2 ngày 07/12/2026.",
     "Closed", "SA", 1, "Issue, 3_Done", "SYS-03 Lưu media trên Cloudinary, SYS-08 Push FCM & Socket.IO CMS", DOC_DONE),
    ("Mua linh kiện & lắp thử vòng tay ElderCare",
     "nRF52840 SuperMini + MAX30102 + MPU6050 GY-521 + 1 nút bấm (CR-05) + pin LiPo 502030 có PCM (xem vong-tay-linh-kien.html). Cần ≥ 2 vòng "
     "trước khi code ghép BLE và firmware.",
     "Open", "Dev", 4, "Task, 1_To Do", "SYS-10 Firmware vòng tay ElderCare (nRF52840), F13 Vòng tay", ITER_END[3]),
    ("RT-13: Thời lượng pin vòng tay chỉ là ước lượng",
     "Ước lượng 3–5 ngày với 250 mAh; bản clone SuperMini có thể tốn ~1 mA khi chờ; MPU6050 (CR-05) tốn thêm dòng. Đo dòng thật khi có hàng "
     "(mục tiêu NFR-06 ≥ 3 ngày); báo pin yếu theo CFG-06.",
     "Open", "Dev", 4, "Issue, 1_To Do", "SYS-10 Firmware vòng tay ElderCare (nRF52840)", ITER_END[4]),
    ("RT-16: Đăng ký tài khoản merchant sandbox VNPay và MoMo",
     "Cần tài khoản test của 2 cổng và IPN URL cố định https://<<tên-máy>>.<<tailnet>>.ts.net/api/v1/payments/... trước khi demo thanh toán; "
     "kèm công cụ giả IPN ký bằng secret test cho kiểm thử tự động.",
     "Open", "Dev", 2, "Task, 1_To Do", "SYS-04 Thanh toán VNPay / MoMo & IPN, F16 Đăng ký gói", ITER_END[1]),
    ("RT-10, RT-11: Cloudinary là bên thứ ba, hạn mức gói miễn phí",
     "Ảnh trong nhà và tệp y tế rời PC; dùng chế độ authenticated + URL có chữ ký 1 giờ, nêu trong điều khoản; clip 10 s nén H.264 để ở dưới "
     "25 credit/tháng. Tạo tài khoản Cloudinary riêng cho dự án.",
     "Open", "SA", 1, "Issue, 1_To Do", "SYS-03 Lưu media trên Cloudinary, F09 Thêm / sửa hồ sơ y tế", ITER_END[1]),
    ("RT-12: BLE trong foreground service trên Android 14+",
     "Android 14+ bắt buộc foregroundServiceType=connectedDevice; flutter_blue_plus có thể dừng khi tắt màn hình. Spike trên máy thật đầu iter4; "
     "dự phòng phần BLE bằng Kotlin native.",
     "Open", "Dev", 4, "Issue, 1_To Do", "SYS-11 Dịch vụ nền máy NCT & gửi nhịp tim", ITER_END[3]),
    ("RT-01: Giấy phép AGPL-3.0 của YOLO26",
     "Thương mại hóa phải mở mã nguồn hoặc mua giấy phép. Đồ án phi thương mại → chấp nhận; nếu thương mại chuyển MediaPipe/RTMPose.",
     "Open", "SA", 3, "Issue, 1_To Do", "SYS-06 Dịch vụ AI phát hiện ngã bằng camera", ITER_END[3]),
    ("RT-02: Kiểm tra giấy phép flutter_blue_plus khi scaffold",
     "Các bản gần đây đổi điều khoản cho tổ chức thương mại. Kiểm tra khi dựng mã nguồn; dự phòng flutter_reactive_ble.",
     "Open", "Dev", 1, "Issue, 1_To Do", "SYS-11 Dịch vụ nền máy NCT & gửi nhịp tim", ITER_END[1]),
    ("RT-07: GPU trong Docker trên Windows (WSL2) có thể lỗi driver",
     "Dịch vụ AI có thể không chạy được trong container. Chốt driver NVIDIA + CUDA 12.8 khi scaffold; dự phòng chạy ai/ bằng venv trên Windows.",
     "Open", "Dev", 1, "Issue, 1_To Do", "SYS-01 Hạ tầng triển khai (Docker Compose, Tailscale Funnel), SYS-06 Dịch vụ AI phát hiện ngã bằng camera", ITER_END[1]),
    ("RT-08: Hãng điện thoại chặn chạy nền và thông báo",
     "Có thể mất dữ liệu vòng tay, không nhận push sự cố / nhiệm vụ. Giảm thiểu: màn Kiểm tra quyền (E02), foreground service, kênh thông báo "
     "ưu tiên cao; thử trên Samsung / Xiaomi / Oppo / Vivo.",
     "Open", "Dev", 1, "Issue, 1_To Do", "E02 Kiểm tra quyền, SYS-11 Dịch vụ nền máy NCT & gửi nhịp tim", ITER_END[1]),
    ("Dựng scaffold mã nguồn trước GATE-3",
     "Sau khi duyệt GATE-CR-2: dựng khung backend Express chia lớp (12 nhóm service, 14 model), ai, 1 app Flutter apps/mobile (3 chế độ), Web CMS, "
     "firmware/band, deploy; sau đó trình GATE-3 (đóng băng thiết kế).",
     "Open", "Dev", 1, "Task, 1_To Do", "SYS-01 Hạ tầng triển khai (Docker Compose, Tailscale Funnel)", ITER_END[1]),
]


def build_issues(rows):
    wb = openpyxl.load_workbook(TPL + "/Template4_Issues_Report.xlsx")
    ws = wb["Issues Report"]
    st = snapshot(ws, 7, 11)  # dòng mẫu có wrap ở A, B
    clear_rows(ws, 2, 7, 11)
    t = DAY.replace(hour=8)
    out = []
    for it in rows:
        kind = "chức năng" if it["code"].startswith("SYS") else "màn hình"
        due, ms = ITER_END[it["iter"]], f"iter{it['iter']}"
        out += [
            (it["label"], it["desc"], "Open", "Dev", due, ms, "WP, 1_To Do"),
            (f"Write SRS for {it['label']}",
             f"Viết đặc tả yêu cầu chi tiết (use case, business rules, mô tả {kind}) cho {it['label']} — {rds_ref(it)}",
             "Closed", "BA", DOC_DONE, ms, "Task, 3_Done"),
            (f"Write SDS for {it['label']}",
             f"Viết thiết kế chi tiết (class diagram, class specifications, sequence diagram, truy vấn MongoDB) cho {it['label']} — SDS II nhóm {it['mod']}",
             "Closed", "SA", DOC_DONE, ms, "Task, 3_Done"),
            (f"Write Code for {it['label']}", f"Code & unit test cho {kind} {it['label']}",
             "Open", "Dev", due, ms, "Task, 1_To Do"),
            (f"Integrate {it['label']} with others", f"Tích hợp {kind} {it['label']} với các màn hình/chức năng khác",
             "Open", "Dev", due, ms, "Task, 1_To Do"),
        ]
        out[-5:] = [o + (it["label"],) for o in out[-5:]]
    for title, desc, state, who, it, labels, fn, due in REAL_ISSUES:
        out.append((title, desc, state, who, due, f"iter{it}", labels, fn))

    for n, (title, desc, state, who, due, ms, labels, fn) in enumerate(out):
        r = 2 + n
        apply(ws, r, st)
        wrap(ws, r, (10, 11))
        for c, v in enumerate((title, desc, n + 1, "<<GitLab issue link>>", state, who, t, due, ms, labels, fn), 1):
            ws.cell(r, c).value = v
        t += timedelta(seconds=30)
        fit_height(ws, r, 15.5, k=1.2)
    print_fit(wb)
    wb.save(OUT + "/ElderCare4_Issues_Report.xlsx")
    return out


# ---------------------------------------------------------------- 3. AI Usage Report
def build_ai(n_items, n_issues):
    E = "<<link Google Drive ảnh chụp phiên chat>>"
    week1 = [
        ("Requirement", "Viết BRD (bối cảnh, mục tiêu, phạm vi, yêu cầu nghiệp vụ, rủi ro)",
         "BRD v0.1: 7 mục tiêu đo được BG-01..BG-07, yêu cầu nghiệp vụ BR, 10 rủi ro R-01..R-10, 8 câu hỏi mở Q1–Q8",
         "Chủ dự án trả lời Q1–Q8 → chốt D-01..D-08 (camera RTSP, chỉ Android, chuông lặp 5 phút/lần gửi cả bác sĩ, bác sĩ do Admin tạo & gán, không SMS, demo đồ án, làm đủ 34 BR); BA sửa thành v0.2; GATE-1 APPROVED",
         "docs/ba/BRD.md\nPROJECT_STATE.md\n" + E, "7 BG, 34 BR (v0.2), 10 rủi ro, 8 câu hỏi → 8 quyết định", 4,
         "AI phải giả định nhiều điểm (loại camera, nền tảng, SMS) → cần câu hỏi mở để chủ dự án quyết; chưa kiểm chứng với người dùng thật"),
        ("Requirement", "Cập nhật phạm vi theo thay đổi sau GATE-1 (D-09..D-15)",
         "BRD v0.3 (+10 BR: BR-35..BR-44 thiết bị đeo, đặt lịch khám), SRS v0.2 (FR-01..FR-70, CFG-01..27), function-map v0.2",
         "Chủ dự án đưa 7 quyết định D-09..D-15 (tách 3 app, ghép QR, nút \"Đã uống\", thiết bị đeo Bluetooth Heart Rate, đặt lịch theo cơ sở y tế, tự xác nhận); rà và chấp nhận các quy tắc BA tự đặt trong SRS v0.2; GATE-1 APPROVED lại",
         "docs/ba/BRD.md (§9)\ndocs/ba/SRS.md\n" + E, "7 quyết định; BR 34 → 44; FR 39 → 49; CFG 18 → 27", 5,
         "Thay đổi lan sang nhiều tài liệu cùng lúc; AI tự đặt quy tắc/ngưỡng mới → người duyệt phải đọc kỹ"),
        ("Requirement", "Viết SRS (FR, NFR, tham số CFG, quy tắc, validate, tiêu chí chấp nhận)",
         "SRS v0.3: 49 FR (FR-01..FR-70, 9 nhóm M1–M9), 21 NFR, 27 CFG, quy tắc QT, tiêu chí Given–When–Then, bảng trạng thái, ma trận truy vết BR → FR",
         "v0.1 (39 FR) → v0.2 (đổi phạm vi) → v0.3 bỏ OTP theo T-07, đóng OQ-01, OQ-02; chủ dự án duyệt GATE-2 cùng techstack + HLD",
         "docs/ba/SRS.md\n" + E, "49 FR, 21 NFR, 27 CFG, 44/44 BR được truy vết, 3 câu hỏi mở (2 đã đóng)", 5,
         "Tài liệu dài (~840 dòng), dễ sót mâu thuẫn; giá trị CFG do AI đề xuất cần kiểm chứng khi demo"),
        ("Requirement", "Sơ đồ chức năng (function-map.html)",
         "Trang HTML sơ đồ chức năng theo 9 nhóm M1–M9 và 4 ứng dụng (3 app + CMS)",
         "Cập nhật lại v0.2 sau đổi phạm vi; đối chiếu với danh mục FR của SRS",
         "docs/ba/function-map.html", "49/49 FR có trên sơ đồ", 4,
         "Chỉ là bản nhìn nhanh, phải cập nhật lại mỗi khi SRS đổi"),
        ("Design", "Chọn công nghệ (techstack)",
         "Bảng công nghệ backend, dịch vụ AI, mobile, CMS, hạ tầng kèm version; chuẩn dự án; 11 rủi ro công nghệ RT-01..RT-11",
         "Chủ dự án chốt T-01..T-08 (modular monolith, NestJS 11, MongoDB 8.0, Flutter 3 app + core, React 19, chạy trên PC RTX 5060 Ti, bỏ OTP) và xác nhận toàn bộ version; GATE-2 APPROVED",
         "docs/sa/techstack.md\n" + E, "8 quyết định T-01..T-08, 11 rủi ro", 4,
         "Version/giấy phép thư viện mới (YOLO26 AGPL-3.0, flutter_blue_plus) phải kiểm tra lại khi scaffold"),
        ("Design", "Thiết kế kiến trúc tổng thể (HLD + architecture.html)",
         "9 thành phần, 14 module NestJS + dịch vụ AI Python (REST nội bộ), 6 luồng chính (ngã, SOS, nhịp tim, đặt lịch, nhắc thuốc, hẹn giờ jobs), tích hợp ngoài, 10 ADR",
         "Chủ dự án duyệt GATE-2 (SRS v0.3, techstack v0.1, HLD v0.1); từ đây đổi version/kiến trúc phải qua Change Request",
         "docs/sa/HLD.md\ndocs/sa/architecture.html\n" + E, "14 module, 10 ADR, 9 loại job", 5,
         "Một PC chạy toàn hệ thống (RT-05); kiến trúc chưa được kiểm chứng bằng code"),
        ("Design", "Thiết kế chi tiết (LLD)",
         "37 collection MongoDB (trường nhạy cảm mã hóa AES-256-GCM), phân rã 14 module, 5 sequence (ghép QR, xác nhận đồng thời, job runner, gửi bù offline, xem trực tiếp), bảng mã lỗi",
         "Đối chiếu chéo với FSD và api-spec trước GATE-3; GATE-3 chưa duyệt (còn scaffold)",
         "docs/sa/LLD.md\n" + E, "37 collection, 5 sequence, 41 mã lỗi", 5,
         "Chưa có code để kiểm chứng; MongoDB không có khóa ngoại → toàn vẹn phải tự kiểm tra trong service (RT-04)"),
        ("Design", "Đặc tả API (api-spec)",
         "154 endpoint, envelope {data} / {error:{code,message,details}}, hợp đồng push FCM",
         "Sửa sau đối chiếu với FSD: thêm đổi mật khẩu cho phiên admin, trỏ danh mục NOTI.category sang FSD",
         "docs/sa/api-spec.md\n" + E, "154 endpoint", 5,
         "Có thể lệch khi code thật; cần kiểm thử hợp đồng API"),
        ("Requirement", "Đặc tả chức năng theo màn hình (FSD)",
         "64 màn hình (E01–E09, F01–F32, D01–D10, C01–C13), quy ước UI chung (4 trạng thái, hiển thị lỗi theo error.code, push → màn), ma trận FR ↔ màn ↔ API ↔ dữ liệu",
         "Đối chiếu tự động: mọi endpoint FSD dùng đều có trong api-spec; ma trận phủ 49/49 FR; chờ GATE-3",
         "docs/ba/FSD.md\n" + E, "64 màn hình, 49/49 FR", 5,
         "Một số chi tiết UI do AI tự đặt (hiện SĐT 30 giây, tự đóng E08 sau 2 phút) — đã ghi rõ là quyết định trình bày"),
        ("Design", "Thiết kế UI/UX (design.md)",
         "Design token (màu kèm tỷ lệ tương phản WCAG: App Người già ≥ 7:1, app khác ≥ 4.5:1; Be Vietnam Pro; 24sp/96dp cho NCT), 9 user flow có nhánh lỗi, wireframe, component đủ trạng thái, truy vết 64 màn → FR",
         "Đối chiếu FSD ↔ design.md: khớp mã màn; 64/64 màn có wireframe hoặc mẫu bố cục",
         "docs/design/design.md\n" + E, "9 user flow, 64/64 màn", 4,
         "Wireframe dạng ASCII khó hình dung; cần thử với người cao tuổi thật (BG-07)"),
        ("Design", "Dựng bản thiết kế Figma",
         "34 biến màu + 14 biến kích thước, 18 text style, 10 component có variant, 9 màn chính (E04, E05, E06, F05, F09, F15, F23, D07, C02)",
         "Dựng theo token của design.md (nguồn sự thật); link Figma ghi ở đầu design.md",
         "docs/design/design.md (link Figma ở đầu file)", "9/64 màn hi-fi, 10 component", 4,
         "Mới có 9/64 màn mức hi-fi; các màn còn lại theo mẫu bố cục"),
        ("Reporting", "Bộ tài liệu SWP391: RDS, SDS, Final Release + diagram",
         "Dựng .docx từ chính mẫu SWP391, chuyển nội dung BRD/SRS/FSD/HLD/LLD sang cấu trúc RDS/SDS; use case, screen flow, ERD, package, class, sequence, mockup vẽ bằng script (drawkit, mockkit, docxkit)",
         "Soát theo quy ước chung (không bịa tên người/URL, mã UC = mã FR, mã màn theo FSD); mỗi hình render → xem PNG → sửa tới khi sạch",
         "docs/swp391/out/ElderCare2_RDS_Document.docx\ndocs/swp391/out/ElderCare3_SDS_Document.docx\ndocs/swp391/out/ElderCare5_Final_Release_Document.docx",
         "3 tài liệu Word theo 3 mẫu", 4,
         "Đang làm, chưa duyệt; diagram tự động cần soát tay để tránh chồng chéo; nội dung lặp lại tài liệu gốc → phải giữ đồng bộ"),
        ("Requirement", "Áp dụng CR-01 gộp actor (D-16..D-18) lên toàn bộ tài liệu",
         "Sửa BRD, SRS, FSD, HLD, LLD, api-spec, design.md và bộ sinh RDS/SDS/Final Release (script, diagram, mockup) theo 3 quyết định gộp actor",
         "Chủ dự án chọn cách gộp quyền (người thân ngang quyền; giữ Admin gán bác sĩ); grep chéo mọi tài liệu không còn vai trò cũ; diagram/mockup render → xem PNG → sửa",
         "docs/ba/SRS.md (ghi chú v0.4)\nPROJECT_STATE.md (CR-01)\n" + E, "3 quyết định, 9 tài liệu đặc tả + bộ sinh SWP391", 4,
         "Thay đổi rộng, AI tự chọn vài chi tiết (mã lỗi LAST_RELATIVE, trường bookedBy) → chủ dự án cần đọc ghi chú thay đổi trước khi duyệt"),
        ("Requirement", "Áp dụng CR-02 đổi phạm vi theo góp ý giáo viên (D-19..D-38): viết lại toàn bộ tài liệu đặc tả lên v1.0",
         "Viết lại BRD, SRS (54 FR, 24 NFR, CFG-01..31), FSD (52 màn E01–E07, F01–F29, C01–C16), function-map, techstack, HLD (15 module + dịch vụ AI), "
         "LLD (35 collection), api-spec, design.md theo một hợp đồng phạm vi chung; bỏ hẳn bác sĩ, cơ sở y tế, đặt lịch khám, bệnh án, nhắc thuốc",
         "Chủ dự án chốt 20 quyết định D-19..D-38; các tài liệu được viết song song rồi đối chiếu chéo mã FR/màn/collection/endpoint, "
         "vòng chốt thứ hai R-01..R-25 (vòng tay nRF52840, phút vận động, hủy muộn, TOTP 3 vai trò…); chờ duyệt GATE-CR-2",
         "docs/ba/BRD.md (§9 D-19..D-38)\ndocs/ba/SRS.md\ndocs/ba/FSD.md\ndocs/sa/HLD.md\ndocs/sa/LLD.md\nPROJECT_STATE.md (CR-02)\n" + E,
         "20 quyết định, 54 FR, 52 màn hình, 35 collection, 15 module", 4,
         "Đổi phạm vi rất lớn trong 1 ngày; AI tự đề xuất nhiều chi tiết mới (luồng ca sự cố, leo thang, hạn mức chăm sóc, IPN muộn) → chủ dự án phải đọc kỹ trước khi duyệt"),
        ("Reporting", "Viết lại bộ tài liệu SWP391 theo CR-02 (RDS v2.0, SDS, Final Release, diagram, mockup)",
         "Sinh lại toàn bộ fragment RDS/SDS, use case / screen flow / ERD / package / class / sequence diagram và mockup 52 màn từ dữ liệu dùng chung "
         "(usecases.json, screens.json, collections.json); RDS lên Version 2.0, Record of Changes thêm V2.0; Final Release viết lại theo gói Free/Premium",
         "Nhiều agent viết song song theo cùng hợp đồng phạm vi, mỗi hình render → xem PNG → sửa; xuất PDF bằng LibreOffice kiểm tra bảng/hình; "
         "grep đầu ra không còn nội dung phạm vi cũ (trừ Record of Changes và lịch sử issue)",
         "docs/swp391/out/ElderCare2_RDS_Document.docx\ndocs/swp391/out/ElderCare3_SDS_Document.docx\ndocs/swp391/out/ElderCare5_Final_Release_Document.docx",
         "3 tài liệu Word, 52 mockup", 4,
         "Hình và bảng sinh tự động vẫn cần người soát lại; nội dung lặp tài liệu gốc → mỗi lần đổi đặc tả phải chạy lại bộ sinh"),
        ("Planning", "Project Tracking, Issues Report, AI Usage Report (cập nhật theo CR-02)",
         f"Kế hoạch 4 iteration cho 52 màn hình + 17 chức năng không UI của phạm vi v1.0 (bỏ toàn bộ hạng mục phạm vi cũ); {n_issues} issue "
         "(WP + Task SRS/SDS/Code/Integrate, Change Request CR-01/CR-02, Issue, rủi ro công nghệ)",
         "Chia iteration theo phụ thuộc: iter1 nền tảng & tài khoản, iter2 phát hiện & báo động (Free), iter3 thanh toán, vòng tay, trung tâm, "
         "iter4 sức khỏe & chăm sóc tại nhà; trạng thái phản ánh thực tế (đặc tả + thiết kế Done, code To Do)",
         "docs/swp391/out/ElderCare1_Project_Tracking.xlsx\ndocs/swp391/out/ElderCare4_Issues_Report.xlsx\ndocs/swp391/out/ElderCare0_AI_Usage_Report.xlsx",
         f"{n_items} hạng mục, {n_issues} issue", 4,
         "Hạn iteration là giả định (chưa có hạn chót); nhóm cần điều chỉnh theo lịch học kỳ"),
        ("Design", "Đổi backend sang Express 5 + JavaScript chia lớp (CR T-02)",
         "Cập nhật techstack v1.1, HLD v1.1 (ADR-19, Guard → middleware), LLD v1.1 (cây thư mục, 6 quy tắc gọi nhau, middleware), api-spec v1.1 (Swagger tự sinh), architecture.html",
         "Chủ dự án chọn Express để nhóm tự giải thích code trước hội đồng; giữ nguyên data model, API, sequence",
         "docs/sa/techstack.md\ndocs/sa/HLD.md\ndocs/sa/LLD.md\nPROJECT_STATE.md (05/12)\n" + E, "1 ADR mới, 4 tài liệu SA", 4,
         "Không có kiểu tĩnh (RT-18) → phải dựa vào enums dùng chung và validate đầu vào"),
        ("Requirement", "Áp dụng CR-03 theo RDS Google Docs của nhóm: viết lại toàn bộ tài liệu đặc tả lên v2.0 / v2.1 / v2.1.1",
         "Viết lại BRD (BR-01..28), SRS (35 FR, CFG-01..16, QT-01..17), FSD (41 màn E01–E04 / F01–F20 / R01–R03 / C01–C14), design.md, techstack "
         "(T-12 Cloudinary, T-13 FCM), HLD (ADR-20..27), LLD (14 collection, E-1..E-8), api-spec (81 endpoint), function-map, architecture; "
         "bổ sung swimlane Incident Handling (người thân phản hồi, nhiệm vụ 3 bước) và chốt 4 điểm treo",
         "Chủ dự án chốt D-39..D-55 qua nhiều đợt hỏi đáp; đối chiếu chéo mã lỗi, endpoint, loại thông báo giữa SRS / FSD / LLD / api-spec; "
         "bản CR-02 lưu ở docs/_archive/cr02/; chờ duyệt GATE-CR-2",
         "docs/ba/SRS.md\ndocs/ba/FSD.md\ndocs/sa/LLD.md\ndocs/sa/api-spec.md\nPROJECT_STATE.md (CR-03)\n" + E,
         "17 quyết định, 35 FR, 41 màn hình, 14 collection, 81 endpoint", 4,
         "Đổi phạm vi lần thứ ba; AI tự chọn nhiều chi tiết (unique partial index thay khóa, tính khi đọc thay job) → chủ dự án cần đọc ghi chú v2.x trước khi duyệt"),
        ("Reporting", "RDS v2.1 theo CR-03 (ghép từng phần vào bản Google Docs của nhóm)",
         "Viết lại §1.4.2 UC descriptions, §2.1 screen flow (6 hình), §2.2–2.4 mô tả màn / phân quyền / chức năng nền, §3.1–3.2 DB + package, "
         "phần II (35 UC, 42 BR), phần III (41 màn kèm mockup v2.1), phần IV phụ lục; giữ phần nhóm đã sửa tay",
         "Mỗi phần ghép bằng script splice riêng, giữ bản trước khi sửa; render PDF kiểm tra bảng / hình; chủ dự án tự tải lên Drive",
         "docs/swp391/out/ElderCare2_RDS_Document.docx (+ .pdf)\ndocs/swp391/build/splice_rds_cr03_*.py",
         "RDS 148 trang, 41 mockup, 6 screen flow, 3 ERD", 4,
         "Ghép XML trực tiếp vào docx dễ vỡ định dạng → phải mở PDF soát từng phần"),
        ("Reporting", "SDS v2.1, Final Release v2.1 và 3 file Excel theo CR-03",
         f"SDS: Code Packages + Database Design dùng lại dữ liệu RDS; Code Designs 12 nhóm service + dịch vụ AI (class diagram, đặc tả, 24 sequence, "
         f"truy vấn Mongoose). Final Release: bàn giao, cài đặt (Express, Cloudinary, FCM, cổng 3000/3001), 10 quy trình sử dụng có mockup. "
         f"Project Tracking {n_items} hạng mục (41 màn + 12 chức năng nền), Issues Report {n_issues} issue",
         "Đối chiếu từng lớp / hàm / mã lỗi với LLD và api-spec v2.1.1; soát mã màn với FSD; render hình và PDF kiểm tra; grep đầu ra không còn "
         "nội dung CR-02 ngoài lịch sử",
         "docs/swp391/out/ElderCare3_SDS_Document.docx\ndocs/swp391/out/ElderCare5_Final_Release_Document.docx\ndocs/swp391/out/ElderCare1_Project_Tracking.xlsx\n"
         "docs/swp391/out/ElderCare4_Issues_Report.xlsx",
         "SDS 68 trang, Final Release 28 trang", 4,
         "SDS mô tả code chưa có → phải cập nhật khi code lệch thiết kế; hạn iteration vẫn là giả định"),
        ("Design", "CR-04: chuyển CSDL sang MongoDB Atlas M0 và cập nhật tài liệu",
         "Thử kết nối Atlas, thử transaction / time-series + TTL trên M0; sửa techstack v2.2, HLD v2.2 (ADR-28), architecture; vá tại chỗ "
         "RDS / SDS (giới thiệu CSDL, package, DE-7, DE-8, Record of Changes V2.2); dựng lại Final Release v2.2 (cài đặt Atlas, sao lưu)",
         "Chủ dự án tự tạo cluster và user database (AI không đặt mật khẩu); chuỗi kết nối chỉ ở backend/.env; test tự động vẫn chạy Mongo "
         "local; grep đầu ra không còn container mongo; mở PDF soát trang cài đặt và Record of Changes",
         "docs/sa/techstack.md\ndocs/sa/HLD.md\ndocs/swp391/build/patch_rds_sds_cr04_atlas.py\ndocs/swp391/build/build_final_release.py\nPROJECT_STATE.md (CR-04)",
         "1 ADR, 1 rủi ro mới, 3 tài liệu SWP391", 4,
         "Mật khẩu database từng lộ trong nhóm chat (cluster cũ của Vinh) → không dùng cluster đó; vùng của cluster mới chưa ghi vào tài liệu"),
        ("Requirement", "CR-05: vòng tay thêm SpO2, nút SOS, phát hiện ngã và cập nhật tài liệu",
         "BRD / SRS / FSD v2.3 (D-56..D-58, FR-34, BR-29, CFG-17, nguồn WEARABLE_FALL); vá tại chỗ RDS / SDS V2.3 (UC-34 mới, E03 / E04 / "
         "F14 / C04 / C05, GATT, ERD heart_rate_readings.spo2), vẽ lại class / sequence nhóm device, wearables; dựng lại Final Release v2.3",
         "Chủ dự án chọn 3 chức năng và chốt: SpO2 chỉ hiển thị, ngã vòng tay không cho hủy; grep đầu ra theo spo2 / WEARABLE_FALL / "
         "FR-34; mở PDF soát UC-34, bảng E03, sequence 3.2 và Record of Changes",
         "docs/ba/SRS.md\ndocs/ba/FSD.md\ndocs/swp391/build/patch_rds_sds_cr05_band.py\ndocs/swp391/build/build_final_release.py\nPROJECT_STATE.md (CR-05)",
         "1 FR, 1 UC, 3 quyết định, 1 CFG, 4 hình vẽ lại", 4,
         "Ngưỡng ngã CFG-17 chưa thử trên vòng thật; SpO2 ở cổ tay kém chính xác; sơ đồ use case lấy từ Google Doc của nhóm chưa có UC-34"),
        ("Design", "Chuyển kiểm token / dữ liệu / vai trò của backend vào service và cập nhật tài liệu",
         "Code: authService.checkLogin / checkTotpToken gọi ở dòng đầu controller, utils/validators.js ở đầu hàm service, rate limit + hàm xử "
         "lý lỗi trong app.js; sửa HLD, LLD, techstack, architecture; vá tại chỗ RDS V2.4 / SDS (package backend, lớp AuthService, "
         "DeviceService.checkDevice, MediaUtil.fileUpload, lớp App), vẽ lại 4 hình",
         "Chủ dự án yêu cầu bỏ thư mục kiểm riêng cho dễ hiểu; 13/13 test backend qua; grep script, sơ đồ và docx / xlsx sinh lại; mở PDF "
         "soát package backend và class diagram auth / device / records",
         "backend/src/app.js\nbackend/src/services/auth.service.js\nbackend/src/utils/validators.js\ndocs/sa/LLD.md\n"
         "docs/swp391/build/patch_rds_sds_checks_in_service.py",
         "1 thư mục bỏ, 4 hình vẽ lại, 3 tài liệu SA", 4,
         "Mỗi controller phải nhớ gọi checkLogin ở dòng đầu (quên = API mở) → test từng route cần token"),
    ]

    wb = openpyxl.load_workbook(TPL + "/Template0_AI_Usage_Report.xlsx")
    ws = wb["0.Overview"]
    for r, v in zip(range(2, 9), ("SWP391", "Software development project", "<<Class Code>>", "<<Semester>>",
                                  "<<Lecturer Name>>", "<<Group Code>>", PROJECT)):
        ws.cell(r, 2).value = v
    wrap(ws, 8, (2,))  # tên dự án dài hơn cột B
    ws.row_dimensions[8].height = 40
    for r in range(12, 17):
        ws.cell(r, 2).value, ws.cell(r, 3).value, ws.cell(r, 4).value = "<<StudentCode>>", "<<StudentName>>", "<<Role In Group>>"
        ws.cell(r, 5).value = AI_TOOL
        wrap(ws, r, (4, 5))  # cột D/E mẫu hẹp → cho xuống dòng thay vì tràn qua viền
        ws.row_dimensions[r].height = 26.4

    ws = wb["1. Week 1"]
    st = snapshot(ws, 3, 10)
    clear_rows(ws, 2, 3, 10)
    for n, (phase, task, outp, valid, ev, qty, val, risk) in enumerate(week1):
        r = 2 + n
        apply(ws, r, st)
        for c, v in enumerate((n + 1, phase, task, AI_TOOL, outp, valid, ev, qty, val, risk), 1):
            ws.cell(r, c).value = v
        fit_height(ws, r, 12.75)

    clear_rows(wb["2. Week n"], 2, 3, 11)  # để trống cho tuần sau, giữ header + khung
    print_fit(wb)
    wb.save(OUT + "/ElderCare0_AI_Usage_Report.xlsx")
    return len(week1)


if __name__ == "__main__":
    rows = build_tracking()
    issues = build_issues(rows)
    n_ai = build_ai(len(rows), len(issues))
    print(f"tracking: {len(rows)} hạng mục | issues: {len(issues)} | AI week1: {n_ai} dòng")
