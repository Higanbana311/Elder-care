"""Dựng 3 file Excel SWP391 (AI Usage, Project Tracking, Issues Report) từ chính file mẫu.
Chạy: python -I -X utf8 build_xlsx.py   (idempotent — ghi đè docs/swp391/out/ElderCare{0,1,4}_*.xlsx)
"""
import json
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

# ---------------------------------------------------------------- dữ liệu màn hình / chức năng (phạm vi v1.0, CR-02)
# 52 màn hình lấy từ docs/swp391/shared/screens.json; FR của từng màn lấy từ tiêu đề "### SCR-xxx — tên *(FR-..)*" của FSD v1.0.
SHARED = ROOT + "/docs/swp391/shared"
SCREENS = json.load(open(SHARED + "/screens.json", encoding="utf8"))
FSD_FR = {m[0]: ", ".join(re.findall(r"FR-\d\d", m[1]))
          for m in re.findall(r"^### SCR-([EFC]\d\d) — (.+)$", open(ROOT + "/docs/ba/FSD.md", encoding="utf8").read(), re.M)}


def module_of(fr):
    """FR → module backend (hợp đồng CR-02 §9 / HLD v1.0 §3.1)."""
    n = int(fr[3:])
    if n <= 3 or n == 80: return "auth"
    if n <= 9: return "elders"
    if n in (11, 12, 13) or 20 <= n <= 24: return "events"
    if n <= 16: return "cameras"
    if 30 <= n <= 33 or n == 83: return "billing"
    if 40 <= n <= 43: return "bands"
    if 50 <= n <= 56: return "incidents"
    if 60 <= n <= 63: return "health"
    if 70 <= n <= 73: return "homecare"
    return {87: "config", 89: "audit"}.get(n, "admin")


# Iteration — GIẢ ĐỊNH (chưa có hạn chót): iter1 nền tảng + tài khoản, iter2 phát hiện & báo động (gói Free),
# iter3 Premium: thanh toán, vòng tay, trung tâm xử lý sự cố; iter4 sức khỏe, chăm sóc tại nhà, báo cáo.
ITER_OF = {}
for k, codes in {1: "E01 E02 E03 E04 E06 F01 F02 F03 F04 F05 F06 F07 F08 F09 F10 F11 F28 F29 C01 C12",
                 2: "E05 F12 F13 F14 F15 F16 F17 F18 C08 C14 C16",
                 3: "E07 F19 F20 F21 F22 C02 C03 C04 C09 C10 C11 C13",
                 4: "F23 F24 F25 F26 F27 C05 C06 C07 C15"}.items():
    ITER_OF.update(dict.fromkeys(codes.split(), k))

# Chức năng không UI: code | tên | feature | iteration | FR / NFR | module | mô tả (nguồn: HLD v1.0 §3–6, techstack v1.0)
SYS_TXT = """
SYS-01|Hạ tầng triển khai (Docker Compose, Tailscale Funnel)|Nền tảng|1|NFR-13, NFR-15, NFR-23|deploy|Monorepo và Docker Compose 4 service (backend, mongo replica set rs0, ai, mediamtx) trên PC RTX 5060 Ti; ra Internet duy nhất qua Tailscale Funnel cổng 443 (REST, Socket.IO, CMS, IPN, HLS). Healthcheck mỗi phút, mongodump hằng ngày giữ 7 bản.
SYS-02|Xác thực, phân quyền & bảo vệ dữ liệu|Nền tảng|1|NFR-15..NFR-20|auth, audit|JWT access 15 phút + refresh token xoay vòng cho người thân và nhân sự CMS (TOTP cả 3 vai trò), khóa thiết bị X-Device-Key cho máy NCT. Guard kiểm vai trò và quan hệ (liên kết, phân công, ca đang mở — CMS-H); mã hóa trường nhạy cảm AES-256-GCM, ghi nhật ký truy cập.
SYS-03|Bộ chạy job hẹn giờ|Nền tảng|1|NFR-03|jobs|Hẹn giờ bền vững bằng collection jobs quét mỗi 2 giây, nhận việc nguyên tử bằng findOneAndUpdate, chạy bù khi backend khởi động lại. Nền cho 14 loại job: đếm ngược "Tôi ổn", lặp chuông, leo thang ca, hết hạn đơn/gói, báo cáo tuần, PURGE…
SYS-04|Push FCM & Socket.IO gateway|Nền tảng|1|NFR-01, NFR-02, NFR-12|notifications|Gửi FCM data message (ALARM, NOTI, SYNC, STATUS, LIVE_VIEW…) không chứa dữ liệu sức khỏe. Socket.IO namespace /admin (hàng chờ ca, bảng theo dõi) và /family (tiến trình ca F16); mất socket thì client poll REST.
SYS-05|Dịch vụ nền Chế độ NCT & hàng đợi offline|Nền tảng|1|FR-09, NFR-09, NFR-13|elders|Foreground service trên máy NCT chạy độc lập với chế độ giao diện: phát hiện ngã điện thoại, giữ BLE vòng tay, đánh giá ngưỡng. Thao tác offline (sự kiện, SOS, lô chỉ số) lưu SQLite mã hóa tối đa 24 giờ, gửi bù kèm clientEventId chống trùng.
SYS-06|Dịch vụ AI phát hiện ngã bằng camera|Phát hiện sự cố|2|FR-11, NFR-05, NFR-06|ai (Python)|Dịch vụ Python đọc RTSP từng camera ≥ 5 fps, YOLO26-pose + quy tắc tư thế/thời gian (CFG-03, CFG-04). Khi ngã gửi ảnh + clip 10 giây qua API nội bộ; heartbeat để backend biết camera/AI còn sống.
SYS-07|Phát hiện ngã bằng điện thoại NCT|Phát hiện sự cố|2|FR-12, NFR-07|events|Dịch vụ nền đọc gia tốc kế ~50 Hz: đỉnh gia tốc tổng > CFG-09 rồi gần bất động CFG-10 → sự kiện FALL/PHONE và màn "Tôi ổn". Gộp với ngã camera/vòng tay trong cửa sổ CFG-05.
SYS-08|Đếm ngược "Tôi ổn" & lặp báo động|Báo động & sự kiện|2|FR-13, FR-21|events, jobs|Sự kiện chờ NCT xác nhận trong CFG-01 giây (job COUNTDOWN_EXPIRE); hết giờ: Free → ALERTING và chuông lặp CFG-02 phút tới mọi người thân tới khi có người xác nhận; Premium → chuyển thành ca sự cố.
SYS-09|Giám sát camera, AI & xem trực tiếp MediaMTX|Phát hiện sự cố|2|FR-14, FR-15, FR-16, NFR-13|cameras, jobs|Job CAMERA_CHECK / AI_HEARTBEAT_CHECK báo camera mất luồng quá CFG-06; PAUSE_RESUME tự bật lại giám sát. MediaMTX chuyển RTSP → HLS, mỗi phiên xem 5 phút được backend xác thực qua hook /internal/live-auth.
SYS-10|Thanh toán VNPay / MoMo & xử lý IPN|Gói Premium & thanh toán|3|FR-31, NFR-10, NFR-11|billing|Tạo đơn (giá do server tính), chuyển người dùng sang trang cổng sandbox; chỉ IPN hợp lệ (đúng chữ ký HMAC, đúng số tiền) mới ghi PAID. Xử lý IPN idempotent trong transaction; job PAYMENT_EXPIRE hỏi cổng trước khi đánh dấu EXPIRED, IPN muộn vẫn ghi PAID (lateIpn).
SYS-11|Kích hoạt, gia hạn & hết hạn Premium|Gói Premium & thanh toán|3|FR-32|billing, jobs|IPN PAID cộng dồn thời hạn gói 1/6/12 tháng; job PREMIUM_REMIND nhắc trước 7 và 1 ngày (CFG-20); PREMIUM_EXPIRE đưa NCT về Free (giữ dữ liệu, gỡ phân công, báo Admin thu hồi vòng tay).
SYS-12|Firmware vòng tay ElderCare (nRF52840)|Vòng tay & chỉ số|3|FR-40, FR-41, FR-42, NFR-09|firmware/band|Sketch Arduino (lõi Adafruit nRF52, Bluefruit) cho nRF52840 SuperMini + MAX30102 + MPU6050: GATT Heart Rate 0x180D, Pulse Oximeter 0x1822, Battery 0x180F và dịch vụ riêng ElderCare (deviceCode, wornState, fallAlert, activity, config). Mục tiêu pin ≥ 3 ngày.
SYS-13|Thu chỉ số BLE, ngưỡng cục bộ & cảnh báo vòng tay|Vòng tay & chỉ số|3|FR-41, FR-42, FR-43, NFR-04|bands, jobs|Máy NCT tổng hợp nhịp tim, SpO2, phút vận động theo phút, gửi lô POST /elder/vitals (thêm giá trị mới nhất mỗi 5 giây khi có người xem). Ngưỡng CFG-11..13 đánh giá ngay trên máy NCT; job BAND_CHECK báo mất kết nối/không đeo/pin yếu.
SYS-14|Leo thang ca sự cố chưa có người nhận|Trung tâm theo dõi & xử lý sự cố|3|FR-55, NFR-03|incidents, jobs|Job CASE_ESCALATE: ca quá CFG-18 = 2 phút chưa nhân viên nào nhận → ESCALATED, đổ chuông lặp tới người thân như Free và báo Admin. Nhân viên nhận ca hoặc người thân xác nhận thì dừng chuông.
SYS-15|Sinh báo cáo sức khỏe tuần & tự phát hành|Sức khỏe|4|FR-62|health, jobs|Job WEEKLY_REPORT (CFG-30, thứ Hai 07:00) tổng hợp nhịp tim, SpO2, thời gian đeo, phút vận động, sự cố, số lần vượt ngưỡng thành báo cáo DRAFT; quá 72 giờ chưa có nhận xét thì REPORT_AUTOPUBLISH tự phát hành kèm ghi chú.
SYS-16|Hạn mức lượt chăm sóc & lượt trả phí|Chăm sóc tại nhà|4|FR-73|homecare, billing|Mỗi tháng CFG-27 = 2 lượt miễn phí/NCT; vượt hạn mức trả về VISIT_QUOTA_EXCEEDED kèm giá, người thân thanh toán lượt nháp qua VNPay/MoMo — lượt chỉ được tạo khi PAID. Hủy lượt trả phí → Admin hoàn tiền ngoài hệ thống.
SYS-17|Xóa dữ liệu hết hạn (PURGE)|Nền tảng|4|FR-07, NFR-20|jobs, files|Job PURGE hằng ngày xóa vĩnh viễn hồ sơ/tài khoản chờ xóa quá CFG-24, ảnh/clip quá CFG-07, nhật ký quá CFG-26. Chỉ số theo phút (CFG-17), mã mời / mã QR gắn máy dùng TTL index.
"""

ITEMS = []
for s in SCREENS:
    frs = FSD_FR[s["code"]]
    mods = ", ".join(dict.fromkeys(module_of(f) for f in frs.split(", ")))
    ITEMS.append(dict(code=s["code"], name=s["name"], label=f"{s['code']} {s['name']}", feat=s["feature"],
                      actor=", ".join(s["roles"]), iter=ITER_OF[s["code"]], frs=frs, mod=mods, desc=s["description"]))
for line in SYS_TXT.strip().splitlines():
    code, name, feat, it, frs, mod, desc = line.split("|")
    ITEMS.append(dict(code=code, name=name, label=f"{code} {name}", feat=feat, actor="Hệ thống",
                      iter=int(it), frs=frs, mod=mod, desc=desc))
assert len(SCREENS) == 52 and len(ITER_OF) == 52 and len(ITEMS) == 69
assert len({i["code"] for i in ITEMS}) == 69

# Hạn iteration — GIẢ ĐỊNH (chưa có hạn chót): 3 tuần/iteration, iter3 4 tuần (thanh toán + vòng tay + trung tâm).
ITER_END = {1: datetime(2026, 12, 24, 17), 2: datetime(2027, 1, 14, 17),
            3: datetime(2027, 2, 11, 17), 4: datetime(2027, 3, 4, 17)}
DOC_DONE = datetime(2026, 12, 3, 17)   # bộ tài liệu v1.0 (CR-02) hoàn tất
OLD_DONE = datetime(2026, 12, 2, 17)   # mốc các issue của phạm vi cũ

RDS_APP = {"E": "III.1 Chế độ NCT", "F": "III.2 Chế độ người thân", "C": "III.3 Web CMS"}


def uc_of(frs):
    return ", ".join("UC-" + f.split("-")[1] for f in frs.split(", ") if f.startswith("FR-"))


def rds_ref(it):
    if it["code"].startswith("SYS"):
        return "RDS I.2.4 Non-UI Functions"
    return f"RDS II ({uc_of(it['frs'])}), {RDS_APP[it['code'][0]]}"


def notes(it):
    fsd = "HLD §3–6" if it["code"].startswith("SYS") else f"FSD SCR-{it['code']}"
    return f"{rds_ref(it)}; SDS II module {it['mod']}; {fsd} ({it['frs']})"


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
    # Các Change Request của phạm vi cũ giữ lại làm lịch sử (như Record of Changes), đã ghi rõ bị CR-02 thay thế.
    ("Q1–Q8: câu hỏi mở của BRD v0.1",
     "BRD v0.1 có 8 câu hỏi mở (loại camera, nền tảng, hình thức báo động, không ai phản hồi, SMS, quy mô, phạm vi). "
     "Chủ dự án trả lời ngày 02/12/2026 → chốt D-01..D-08; D-01 (camera RTSP), D-02 (lặp 5 phút, không tự gọi 115), D-04 (chỉ Android), "
     "D-05 (không SMS), D-07 (demo đồ án) vẫn hiệu lực ở v1.0.",
     "Closed", "BA", 1, "Issue, 3_Done", "Toàn hệ thống", OLD_DONE),
    ("CR D-09..D-15: đổi phạm vi sau GATE-1 (lịch sử)",
     "Chủ dự án đổi phạm vi ngày 02/12/2026 (tách 3 app, ghép QR, thiết bị đeo của hãng, đặt lịch khám…); BA cập nhật BRD v0.3, SRS v0.2. "
     "Toàn bộ các quyết định này đã bị CR-02 (D-19..D-38) thay thế.",
     "Closed", "BA", 1, "Change Request, 3_Done", "Toàn hệ thống", OLD_DONE),
    ("CR T-07: Bỏ OTP ở bản demo",
     "Chủ dự án chốt bỏ OTP (techstack T-07, vẫn hiệu lực ở v1.0): đăng ký chỉ SĐT + mật khẩu, quên mật khẩu do Admin đặt lại (FR-03). "
     "Rủi ro RT-09 (không xác thực quyền sở hữu SĐT) được chấp nhận cho demo.",
     "Closed", "BA", 1, "Change Request, 3_Done", "F02 Đăng ký, F01 Đăng nhập, C08 Người dùng & hồ sơ NCT", OLD_DONE),
    ("CR-01 (D-16..D-18): Gộp actor 13 → 10",
     "Chủ dự án chốt ngày 03/12/2026: mọi người thân ngang quyền (D-16 — vẫn hiệu lực ở v1.0); D-17, D-18 về vai trò bác sĩ/quản trị "
     "đã bị CR-02 thay thế (CMS 3 vai trò Admin, Nhân viên theo dõi, Chuyên viên y tế). Đóng cùng CR-02.",
     "Closed", "BA", 1, "Change Request, 3_Done", "F10 Người thân của NCT, F28 Cài đặt NCT", datetime(2026, 12, 3, 12)),
    ("CR-02 (D-19..D-38): Đổi phạm vi theo góp ý giáo viên hướng dẫn",
     "Bỏ bác sĩ, cơ sở y tế, đặt lịch khám, bệnh án, nhắc thuốc; một app Android 2 chế độ (Chế độ NCT không đăng nhập / Chế độ người thân); "
     "gói Free (ngã qua điện thoại + camera + SOS, chuông lặp tới người thân, thống kê sự cố) và Premium (vòng tay nRF52840, trung tâm theo dõi "
     "nhận & xử lý ca sự cố, điều đội hiện trường, hồ sơ sức khỏe, báo cáo tuần, chăm sóc tại nhà) mua qua VNPay/MoMo; Web CMS 3 vai trò. "
     "Đã viết lại BRD, SRS, FSD, HLD, LLD, api-spec, design v1.0 và bộ SWP391 (RDS v2.0); chờ duyệt GATE-CR-2.",
     "Open", "BA", 1, "Change Request, 2_Doing", "Toàn hệ thống (54 UC, 52 màn hình, 35 collection)", DOC_DONE),
    ("OQ-01: Kênh gửi OTP",
     "Câu hỏi mở trong SRS v0.1, chuyển SA chốt. Đã đóng: bỏ OTP ở bản demo (T-07).",
     "Closed", "SA", 1, "Issue, 3_Done", "F02 Đăng ký, F01 Đăng nhập", OLD_DONE),
    ("OQ-02: Máy xử lý AI đặt ở đâu",
     "Câu hỏi mở trong SRS v0.1, chuyển SA chốt. Đã đóng: toàn bộ hệ thống chạy trên PC RTX 5060 Ti cùng mạng LAN với camera (T-06).",
     "Closed", "SA", 1, "Issue, 3_Done", "SYS-06 Dịch vụ AI phát hiện ngã bằng camera", OLD_DONE),
    ("Xác nhận các dòng techstack ⏳ của CR-02 (T-10, T-11, gói Flutter mới)",
     "Socket.IO, VNPay/MoMo sandbox, sensors_plus, sqflite_sqlcipher, socket_io_client, linh kiện vòng tay… đang chờ chủ dự án xác nhận cùng GATE-CR-2.",
     "Open", "SA", 1, "Issue, 1_To Do", "SYS-04 Push FCM & Socket.IO gateway, SYS-10 Thanh toán VNPay / MoMo & xử lý IPN", ITER_END[1]),
    ("Mua linh kiện & lắp thử vòng tay ElderCare",
     "nRF52840 SuperMini + MAX30102 + MPU6050 (GY-521) + pin LiPo 502030 có PCM (xem vong-tay-linh-kien.html). Cần có ≥ 2 vòng (NFR-22) "
     "trước khi code ghép BLE và firmware.",
     "Open", "Dev", 3, "Task, 1_To Do", "SYS-12 Firmware vòng tay ElderCare (nRF52840), E07 Kết nối vòng tay", ITER_END[2]),
    ("RT-13: Thời lượng pin vòng tay chỉ là ước lượng",
     "NFR-09 yêu cầu ≥ 3 ngày/lần sạc; bản clone SuperMini có thể tốn ~1 mA khi chờ. Đo dòng thật khi có hàng; tắt gyro MPU6050, "
     "giảm tần suất đo khi NCT nằm yên; báo pin yếu theo CFG-16.",
     "Open", "Dev", 3, "Issue, 1_To Do", "SYS-12 Firmware vòng tay ElderCare (nRF52840)", ITER_END[3]),
    ("RT-16: Đăng ký tài khoản merchant sandbox VNPay và MoMo",
     "Cần tài khoản test của 2 cổng và khai IPN URL cố định https://<<tên-máy>>.<<tailnet>>.ts.net/api/v1/payments/... trước khi demo thanh toán; "
     "kèm công cụ giả IPN ký bằng secret test cho kiểm thử tự động.",
     "Open", "Dev", 3, "Task, 1_To Do", "SYS-10 Thanh toán VNPay / MoMo & xử lý IPN, F20 Thanh toán", ITER_END[2]),
    ("RT-12: Cảm biến và BLE trong isolate của foreground service",
     "Android 14+ bắt buộc khai foregroundServiceType; sensors_plus / flutter_blue_plus có thể dừng khi tắt màn hình. Spike trên máy thật đầu iteration; "
     "dự phòng viết phần cảm biến + BLE bằng Kotlin native.",
     "Open", "Dev", 1, "Issue, 1_To Do", "SYS-05 Dịch vụ nền Chế độ NCT & hàng đợi offline, SYS-07 Phát hiện ngã bằng điện thoại NCT", ITER_END[1]),
    ("RT-01: Giấy phép AGPL-3.0 của YOLO26",
     "Thương mại hóa phải mở mã nguồn hoặc mua giấy phép. Đồ án phi thương mại → chấp nhận; nếu thương mại chuyển MediaPipe/RTMPose.",
     "Open", "SA", 2, "Issue, 1_To Do", "SYS-06 Dịch vụ AI phát hiện ngã bằng camera", ITER_END[2]),
    ("RT-02: Kiểm tra giấy phép flutter_blue_plus khi scaffold",
     "Các bản gần đây đổi điều khoản cho tổ chức thương mại. Kiểm tra khi dựng mã nguồn; dự phòng flutter_reactive_ble.",
     "Open", "Dev", 1, "Issue, 1_To Do", "E07 Kết nối vòng tay, SYS-13 Thu chỉ số BLE, ngưỡng cục bộ & cảnh báo vòng tay", ITER_END[1]),
    ("RT-07: GPU trong Docker trên Windows (WSL2) có thể lỗi driver",
     "Dịch vụ AI có thể không chạy được trong container. Chốt driver NVIDIA + CUDA 12.8 khi scaffold; dự phòng chạy ai/ bằng venv trên Windows.",
     "Open", "Dev", 1, "Issue, 1_To Do", "SYS-01 Hạ tầng triển khai (Docker Compose, Tailscale Funnel), SYS-06 Dịch vụ AI phát hiện ngã bằng camera", ITER_END[1]),
    ("RT-08: Hãng điện thoại chặn chạy nền và thông báo",
     "Có thể không đổ chuông báo động, mất phát hiện ngã điện thoại, mất dữ liệu vòng tay. Giảm thiểu: màn kiểm tra quyền (FR-08), "
     "foreground service; thử trên Samsung/Xiaomi/Oppo/Vivo (NFR-22).",
     "Open", "Dev", 1, "Issue, 1_To Do", "E03 Kiểm tra quyền trên máy NCT, F04 Kiểm tra sẵn sàng", ITER_END[1]),
    ("Dựng scaffold mã nguồn trước GATE-3",
     "Sau khi duyệt GATE-CR-2: dựng khung backend (15 module), ai, 1 app Flutter apps/mobile (2 chế độ), Web CMS, firmware/band, deploy; "
     "sau đó trình GATE-3 (đóng băng thiết kế).",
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
             f"Viết thiết kế chi tiết (class diagram, class specifications, sequence diagram, truy vấn MongoDB) cho {it['label']} — SDS II module {it['mod']}",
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
