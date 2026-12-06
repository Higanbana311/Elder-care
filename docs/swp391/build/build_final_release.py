"""Dựng ElderCare5_Final_Release_Document.docx từ Template5. Chạy: python -I -X utf8 build_final_release.py
Hình mockup lấy từ docs/swp391/mockups/<MÃ>.png nếu có; chưa có thì ghi dòng "[Hình <MÃ> <tên>]" -> chạy lại sau.
Hai lượt: lượt 1 dựng + xuất PDF để lấy số trang của heading, lượt 2 ghi số trang vào mục lục."""
import copy, json, os, subprocess, sys
sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/kit")
import docxkit as K
import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

ROOT = r"D:/duAnCaNhan/ElderCare"
MOCK = os.environ.get("FRD_MOCK_DIR", ROOT + "/docs/swp391/mockups")  # biến môi trường chỉ dùng để thử bố cục hình
OUT = ROOT + "/docs/swp391/out/ElderCare5_Final_Release_Document.docx"
SOFFICE = r"C:/Program Files/LibreOffice/program/soffice.exe"
NAME = "ElderCare – Hệ thống theo dõi sức khỏe, cảnh báo và xử lý sự cố cho người cao tuổi"
GC = "<<GroupCode>>-ElderCare"
HOST = "https://<<tên-máy>>.<<tailnet>>.ts.net"

# tên màn lấy từ dữ liệu dùng chung (docs/swp391/shared/screens.json — 52 màn FSD v1.0)
SCR = {x["code"]: x["name"] for x in json.load(open(ROOT + "/docs/swp391/shared/screens.json", encoding="utf8"))}


# ---------------------------------------------------------------- helpers
def steps(doc, items, start=1):
    for i, s in enumerate(items, start):
        p = K.P(doc, f"**Bước {i}.** {s}")
        p.paragraph_format.left_indent = Cm(0.5); p.paragraph_format.space_after = Pt(3)


def _pic_or_note(par, code, width_cm):
    path = f"{MOCK}/{code}.png"
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if os.path.exists(path):
        par.add_run().add_picture(path, width=Cm(width_cm))
    else:
        r = par.add_run(f"[Hình {code} {SCR.get(code, '')}]"); r.italic = True


def _caption(par, code):
    if not os.path.exists(f"{MOCK}/{code}.png"): return   # dòng giữ chỗ đã ghi mã + tên màn
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = par.add_run(f"Hình {code} – {SCR.get(code, '')}"); r.italic = True; r.font.size = Pt(10)


def shots(doc, *codes):
    """Mockup mobile rộng 6 cm, xếp 2 hình/hàng trong bảng không viền; mã C* (web) rộng 15 cm."""
    web = [c for c in codes if c.startswith("C")]
    mob = [c for c in codes if not c.startswith("C")]
    for c in web:
        _pic_or_note(doc.add_paragraph(), c, 15); _caption(doc.add_paragraph(), c)
    for i in range(0, len(mob), 2):
        pair = mob[i:i + 2]
        t = doc.add_table(rows=1, cols=len(pair))
        t.alignment = 1  # center
        cs = OxmlElement("w:cantSplit"); t.rows[0]._tr.get_or_add_trPr().append(cs)  # ảnh + chú thích không bị tách trang
        for j, c in enumerate(pair):
            cell = t.rows[0].cells[j]; cell.width = Cm(7.5)
            _pic_or_note(cell.paragraphs[0], c, 6); _caption(cell.add_paragraph(), c)
        sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(0); sp.add_run(" ").font.size = Pt(4)


def table(doc, headers, rows, widths_cm):
    """K.table + ghi độ rộng vào tblGrid (LibreOffice/Word bỏ qua width từng ô nếu grid chia đều)."""
    t = K.table(doc, headers, rows, widths_cm=widths_cm)
    t.autofit = False
    for gc, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths_cm): gc.set(qn("w:w"), str(int(w * 567)))
    return t


def code(doc, text):
    K.code(doc, text.strip("\n"), size=8)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def note(doc, text):
    K.P(doc, text, italic=True)


def add_footer(doc, label):
    """Mẫu 5 không có footer -> thêm footer giống Template2: '<mã>  ...  Page N', viền trên."""
    p = doc.sections[0].footer.paragraphs[0]
    pPr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr"); top = OxmlElement("w:top")
    for k, v in (("val", "single"), ("sz", "8"), ("space", "1"), ("color", "auto")): top.set(qn(f"w:{k}"), v)
    bdr.append(top); pPr.append(bdr)
    tabs = OxmlElement("w:tabs")
    for val, pos in (("center", "4513"), ("right", "9026")):
        t = OxmlElement("w:tab"); t.set(qn("w:val"), val); t.set(qn("w:pos"), pos); tabs.append(t)
    pPr.append(tabs)
    p.add_run(label + "\t\tPage ")
    for kind, txt in (("begin", None), (None, " PAGE "), ("separate", None), (None, "1"), ("end", None)):
        r = p.add_run()
        if kind:
            fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), kind); r._r.append(fc)
        elif txt == " PAGE ":
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; r._r.append(it)
        else:
            r.text = txt


def rebuild_toc(doc, heads, pages):
    """Thay mục lục tĩnh của mẫu bằng danh sách heading thật (giữ field TOC để Word cập nhật được)."""
    sdt = doc.element.body.find(qn("w:sdt"))
    content = sdt.find(qn("w:sdtContent"))
    paras = content.findall(qn("w:p"))
    title, proto = paras[0], {1: paras[1], 2: paras[4]}   # TOC1, TOC2 của mẫu
    pb = OxmlElement("w:pageBreakBefore"); title.find(qn("w:pPr")).insert(1, pb)  # mục lục sang trang 2 như mẫu
    for p in paras[1:]: content.remove(p)
    for i, (lvl, text) in enumerate(heads):
        p = copy.deepcopy(proto[lvl])
        for el in list(p):
            if el.tag != qn("w:pPr"): p.remove(el)
        def run(child=None, t=None):
            r = OxmlElement("w:r")
            if child is not None: r.append(child)
            if t is not None:
                te = OxmlElement("w:t"); te.set(qn("xml:space"), "preserve"); te.text = t; r.append(te)
            p.append(r)
        def fld(kind):
            fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), kind); return fc
        if i == 0:
            run(fld("begin"))
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = ' TOC \\o "1-3" \\h \\z \\u '
            run(it); run(fld("separate"))
        run(t=text); run(OxmlElement("w:tab")); run(t=str(pages.get(i, "")))
        if i == len(heads) - 1: run(fld("end"))
        content.append(p)


# ---------------------------------------------------------------- content
KNOWN = [  # (vấn đề, ảnh hưởng / cách xử lý) — nguồn: techstack v1.0 §5, BRD v1.0 §6
    ("Chưa có bản build", "Dự án đang ở giai đoạn thiết kế (bộ tài liệu v1.0 theo CR-02 chờ duyệt); mã nguồn, APK, bản build CMS và firmware "
                          "sẽ được đóng gói khi phát hành. Hình ở phần III là mockup thiết kế."),
    ("Toàn hệ thống chạy trên 1 PC", "PC tắt / mất điện / mất mạng thì hệ thống dừng (RT-05). Docker tự khởi động lại; VNPay/MoMo gửi lại IPN; "
                                     "đơn quá hạn được hỏi lại trạng thái ở cổng trước khi đánh dấu hết hạn."),
    ("Thanh toán chỉ ở môi trường sandbox", "Bản demo dùng tài khoản merchant test của VNPay và MoMo, không thu tiền thật; giá gói do nhóm đặt (A-08)."),
    ("Vòng tay là sản phẩm tự chế", "Nhịp tim / SpO2 từ MAX30102 đeo cổ tay chỉ là chỉ số tham khảo, có thể nhiễu khi cử động (RT-14); thời lượng pin "
                                    "≥ 3 ngày mới là ước lượng, cần đo trên vòng thật (RT-13). ElderCare không chẩn đoán bệnh và không thay thế 115."),
    ("Ngã qua điện thoại cần NCT mang máy theo người", "Máy để trên bàn thì không phát hiện được ngã bằng gia tốc kế (A-04); camera và vòng tay bổ sung."),
    ("Hãng điện thoại có thể chặn chạy nền", "Có thể không đổ chuông / dừng dịch vụ nền trên máy NCT (RT-08); phải làm đủ mục ở màn kiểm tra quyền "
                                             "(E03, F04) và thử báo động sau khi cài."),
    ("Đội hiện trường, tổng đài là giả lập", "Đội hiện trường không đăng nhập hệ thống; nhân viên gọi điện rồi tự cập nhật trạng thái; ở bản demo dùng "
                                             "số điện thoại của thành viên nhóm (A-07)."),
    ("Không có OTP", "Đăng ký chỉ bằng SĐT + mật khẩu, quên mật khẩu do Admin đặt lại (T-07, RT-09)."),
    ("Xem trực tiếp có độ trễ", "HLS trễ khoảng 3–6 giây, mỗi phiên tối đa 5 phút; Tailscale Funnel giới hạn băng thông khi nhiều người xem (RT-06)."),
    ("Không chuyển ca giữa nhân viên", "Nhân viên còn ca đang xử lý thì không tắt được \"Đang trực\" và không bị khóa tài khoản (R-17)."),
]


def part1(doc):
    K.H(doc, "I. Deliverable Package", 1)
    note(doc, "Ghi chú phát hành: tại thời điểm lập tài liệu (03/12/2026) dự án ElderCare đang ở giai đoạn thiết kế; bộ đặc tả v1.0 "
              "(đổi phạm vi CR-02) đang chờ duyệt, mã nguồn và bản build chưa có. Bảng dưới là bộ bàn giao dự kiến của bản phát hành v1.0; "
              "các tệp build (.apk, bản build CMS, firmware vòng tay, mã nguồn) sẽ được đóng gói khi phát hành.")
    rows = [
        [f"{GC}_DB_init_seed.js", "Script mongosh khởi tạo CSDL MongoDB 8.0 (replica set rs0): tạo 35 collection và index (unique, TTL, "
                                  "time-series cho chỉ số theo phút), nạp dữ liệu khởi tạo: tham số cấu hình CFG-01..31 giá trị mặc định, "
                                  "danh mục (dịch vụ chăm sóc tại nhà, kết quả ca, khu vực, bệnh nền), gói Premium mẫu 1 / 6 / 12 tháng "
                                  "(giá demo, Admin sửa ở C09)."],
        [f"{GC}_RDS_Document.docx", "Final RDS (Requirement & Design Specification) – bản hiện tại: ElderCare2_RDS_Document.docx (Version 2.0)"],
        [f"{GC}_SDS_Document.docx", "Final SDS (Software Design Specification) – bản hiện tại: ElderCare3_SDS_Document.docx"],
        [f"{GC}_Project_Tracking.xlsx", "Final Product Backlog / theo dõi tiến độ: 52 màn hình + 17 chức năng không UI, 4 iteration"],
        [f"{GC}_Issues_Report.xlsx", "Danh sách issue (task, change request CR-01/CR-02, rủi ro) cuối cùng trong quá trình thực hiện dự án"],
        [f"{GC}_AI_Usage_Report.xlsx", "Báo cáo sử dụng công cụ AI trong quá trình làm dự án"],
        [f"{GC}_Final_Release_Document.docx", "Tài liệu này: danh mục bàn giao, hướng dẫn cài đặt, hướng dẫn sử dụng"],
        [f"{GC}_eldercare_v1.0.apk", "App ElderCare (vn.eldercare.app) – một APK hai chế độ: Chế độ NCT (không đăng nhập) và Chế độ người thân "
                                     "(đăng nhập). Android 8.0+ (minSdk 26, targetSdk 36). Trạng thái: chưa build"],
        [f"{GC}_cms_dist_v1.0.zip", "Bản build Web CMS (React 19 + Vite 8 + Ant Design 5, file tĩnh do backend NestJS phục vụ) cho 3 vai trò "
                                    "Admin, Nhân viên theo dõi, Chuyên viên y tế. Trạng thái: chưa build"],
        [f"{GC}_band_firmware_v1.0.zip", "Firmware vòng tay ElderCare (sketch Arduino thư mục firmware/band, tệp UF2 đã build, README khóa version "
                                         "lõi Adafruit nRF52 và thư viện cảm biến). Trạng thái: chưa build"],
        [f"{GC}_deploy_v1.0.zip", "Thư mục deploy/: docker-compose.yml (4 service backend, mongo, ai, mediamtx), .env.example (tên biến, "
                                  "không chứa giá trị bí mật), mediamtx.yml"],
        [f"{GC}_source_v1.0.zip", "Mã nguồn monorepo: backend/ (NestJS), ai/ (Python), apps/mobile/ (Flutter, 1 app), cms/ (React + Vite), "
                                  "firmware/band/ (Arduino), deploy/, docs/. Trạng thái: chưa có (giai đoạn thiết kế)"],
    ]
    table(doc, ["No.", "File", "Notes"], [[str(i)] + r for i, r in enumerate(rows, 1)], widths_cm=[1.2, 6.3, 8.5])
    K.P(doc, f"{GC} là mã nhóm & mã dự án (ví dụ G1-ElderCare cho nhóm G1); mã nhóm sẽ được điền khi phát hành.")
    K.P(doc, "Other related deliverables:")
    K.bullets(doc, ["Tagged source codes: <<git tag link>>", "Demonstration video: <<YouTube link>>"])
    K.P(doc, "Tính năng của bản phát hành v1.0 theo gói (gói tính theo từng hồ sơ người cao tuổi):")
    Y, N = "✔", "—"
    table(doc, ["Tính năng", "Free", "Premium"], [
        ["Phát hiện ngã bằng điện thoại NCT (gia tốc kế) và camera IP + AI", Y, Y],
        ["Phát hiện ngã bằng vòng tay ElderCare; nhịp tim, SpO2 realtime và cảnh báo chỉ số bất thường", N, Y],
        ["Cảnh báo \"Tôi ổn\" 30 giây trên máy NCT", Y, Y],
        ["Nút SOS (giữ 3 giây)", "Gọi liên hệ SOS số 1", "Gọi tổng đài trực ElderCare (CFG-19)"],
        ["Báo động người thân", "Chuông toàn màn hình lặp 5 phút/lần tới khi có người xác nhận",
         "Thông báo ưu tiên + theo dõi tiến trình ca; chuông lặp chỉ khi leo thang (quá 2 phút chưa ai nhận ca)"],
        ["Trung tâm theo dõi nhận & xử lý ca sự cố, điều đội hiện trường", N, Y],
        ["Lịch sử sự kiện, biểu đồ thống kê sự cố", Y, Y],
        ["Hồ sơ sức khỏe, thẻ y tế khẩn cấp", N, Y],
        ["Báo cáo sức khỏe tuần + nhận xét của chuyên viên y tế", N, Y],
        ["Chăm sóc tại nhà (2 lượt miễn phí/tháng – CFG-27, mua thêm từng lượt)", N, Y],
        ["Xem camera trực tiếp", "Người thân", "Người thân; nhân viên trung tâm chỉ khi có ca đang mở"],
    ], widths_cm=[7.6, 3.6, 4.8])
    K.P(doc, "Premium mua trong app qua VNPay hoặc MoMo, thời hạn 1 / 6 / 12 tháng, chỉ được mở khóa khi hệ thống nhận IPN hợp lệ "
             "(đúng chữ ký, đúng số tiền). Hết hạn tự về Free, dữ liệu được giữ nguyên.")
    K.P(doc, "**Known Issues** (giới hạn đã biết của bản phát hành v1.0):")
    table(doc, ["#", "Vấn đề", "Ảnh hưởng / cách xử lý"],
          [[str(i), a, b] for i, (a, b) in enumerate(KNOWN, 1)], widths_cm=[0.8, 4.7, 10.5])


def part2(doc):
    K.H(doc, "II. Installation Guides", 1)
    K.P(doc, "Hệ thống chạy toàn bộ trên một PC Windows có GPU RTX 5060 Ti 16GB, đặt cùng mạng LAN với camera, đóng gói bằng "
             "Docker Compose (4 container) và ra Internet qua Tailscale Funnel (cổng 443 duy nhất: API, Socket.IO, Web CMS, IPN thanh "
             "toán, HLS). App ElderCare trên điện thoại và Web CMS kết nối tới backend qua địa chỉ HTTPS của Funnel; vòng tay chỉ nói "
             "chuyện Bluetooth LE với điện thoại của người cao tuổi. Tên biến môi trường, tên lệnh dưới đây theo thiết kế (techstack, "
             "HLD, LLD v1.0); đối chiếu lại với README và .env.example trong bản phát hành.")

    K.H(doc, "1. Yêu cầu phần cứng & phần mềm", 2)
    table(doc, ["Thành phần", "Yêu cầu"], [
        ["Máy chủ (PC)", "PC Windows 64-bit hỗ trợ WSL2, GPU NVIDIA RTX 5060 Ti 16GB (driver hỗ trợ CUDA 12.8), nối mạng LAN cùng camera; "
                         "nên bật BitLocker cho ổ chứa dữ liệu"],
        ["Docker", "Docker Desktop (WSL2 + NVIDIA GPU) bản hiện hành, Docker Compose v2"],
        ["Tailscale", "Tailscale cho Windows bản hiện hành; tailnet được bật tính năng Funnel"],
        ["Camera", "Camera IP hỗ trợ RTSP trong LAN; không đặt trong phòng tắm/nhà vệ sinh"],
        ["Vòng tay ElderCare (Premium)", "nRF52840 SuperMini + MAX30102 + MPU6050 (GY-521) + pin LiPo 3.7 V 250–300 mAh có mạch bảo vệ; "
                                         "I2C chung SDA P0.17, SCL P0.20; sạc qua cổng USB-C của board"],
        ["Điện thoại", "Android 8.0 trở lên (minSdk 26), có Bluetooth LE. Máy người cao tuổi: có SIM để gọi SOS, có cảm biến gia tốc, "
                       "luôn mang theo người"],
        ["Trình duyệt CMS", "Chrome hoặc Edge bản mới, màn hình rộng ≥ 1366 px"],
        ["Cổng thanh toán", "Tài khoản merchant sandbox VNPay và tài khoản test MoMo (đăng ký ở trang dành cho nhà phát triển của từng cổng)"],
        ["Máy build", "Git; Flutter 3.50.x stable (Dart đi kèm) + Android SDK; Node.js 24.x LTS + npm (CMS); Python 3.12 (chỉ khi chạy "
                      "dịch vụ ai ngoài Docker); Arduino IDE 2.3.x hoặc arduino-cli 1.x + lõi Adafruit nRF52 (firmware vòng tay)"],
        ["Firebase", "Một project Firebase: tệp google-services.json cho app, tệp service account JSON cho backend (FCM HTTP v1)"],
    ], widths_cm=[3.8, 12.2])
    K.P(doc, "Phiên bản thành phần trong các container:")
    table(doc, ["Container", "Công nghệ / phiên bản", "Vai trò"], [
        ["backend", "Node.js 24.x LTS, TypeScript 5.9, NestJS 11, Mongoose 8, Socket.IO 4.8, firebase-admin 13",
         "REST API cho app + CMS + ai, Socket.IO (/admin, /family), IPN VNPay/MoMo, hẹn giờ (jobs), push, phục vụ file tĩnh CMS"],
        ["mongo", "MongoDB 8.0, replica set 1 node rs0", "CSDL vận hành (transaction, TTL, time-series chỉ số theo phút)"],
        ["ai", "Python 3.12, PyTorch 2.9 cu128, YOLO26-pose (Ultralytics), OpenCV 4", "Đọc RTSP, phát hiện ngã, cắt ảnh + clip 10 giây"],
        ["mediamtx", "MediaMTX 1.x", "Chuyển RTSP → HLS khi người thân hoặc nhân viên đang xử lý ca xem trực tiếp"],
        ["(CMS, build vào backend)", "React 19, Vite 8, Ant Design 5, React Router 7, TanStack Query 5, socket.io-client 4.8",
         "Web CMS 3 vai trò"],
    ], widths_cm=[3, 6.5, 6.5])

    K.H(doc, "2. Lấy mã nguồn", 2)
    code(doc, """
git clone <<git repo link>> eldercare
cd eldercare
git checkout <<release tag>>""")

    K.H(doc, "3. Cấu hình biến môi trường (.env)", 2)
    K.bullets(doc, [
        "Sao chép deploy/.env.example thành deploy/.env. Tệp .env chỉ nằm trên PC, **không commit** lên repo; APK và CMS không chứa bí mật.",
        "Đặt tệp service account Firebase vào thư mục ngoài repo (ví dụ deploy/secrets/) và trỏ biến tới tệp đó.",
        "Sinh giá trị bí mật ngẫu nhiên, ví dụ: openssl rand -base64 32 (mỗi biến một giá trị riêng). Bản demo **chỉ dùng khóa sandbox/test** của VNPay, MoMo.",
    ])
    table(doc, ["Biến", "Ý nghĩa"], [
        ["MONGO_URI", "Chuỗi kết nối MongoDB trong mạng Docker, có replicaSet=rs0 (vd mongodb://mongo:27017/eldercare?replicaSet=rs0)"],
        ["JWT_SECRET, JWT_CMS_SECRET", "Hai khóa ký JWT tách riêng cho người thân và nhân sự CMS (access 15 phút, refresh 30 ngày) – bí mật"],
        ["ENC_KEY", "Khóa AES-256-GCM 32 byte mã hóa trường nhạy cảm và tệp (ảnh/clip, hồ sơ sức khỏe) – bí mật, không được mất"],
        ["SERVICE_TOKEN", "Token dịch vụ cho API nội bộ /internal/* (header X-Service-Token) giữa ai, mediamtx và backend – bí mật"],
        ["FCM_SERVICE_ACCOUNT_PATH", "Đường dẫn (trong container) tới tệp service account Firebase"],
        ["PUBLIC_BASE_URL", f"Địa chỉ Funnel công khai, vd {HOST} (sinh link HLS, return URL / IPN URL cho cổng thanh toán)"],
        ["VNP_TMN_CODE, VNP_HASH_SECRET", "Mã website và khóa ký HMAC-SHA512 của tài khoản sandbox VNPay – bí mật"],
        ["MOMO_PARTNER_CODE, MOMO_ACCESS_KEY, MOMO_SECRET_KEY", "Thông tin tài khoản test MoMo, khóa ký HMAC-SHA256 – bí mật"],
        ["PAYMENT_IPN_IP_ALLOWLIST", "Tùy chọn: danh sách IP của cổng được gửi IPN; bản demo để trống (chữ ký là chốt chặn chính)"],
        ["TZ", "Asia/Ho_Chi_Minh"],
    ], widths_cm=[5.5, 10.5])

    K.H(doc, "4. Khởi động CSDL và khởi tạo dữ liệu", 2)
    K.P(doc, "MongoDB chạy replica set 1 node để dùng transaction (IPN → kích hoạt Premium, tạo ca sự cố); cần khởi tạo replica set "
             "một lần trước khi chạy backend.")
    code(doc, """
cd deploy
docker compose up -d mongo
docker compose exec mongo mongosh
  > rs.initiate({_id: "rs0", members: [{_id: 0, host: "mongo:27017"}]})
  > rs.status().members[0].stateStr          // phải trả về "PRIMARY"
  > exit
docker compose exec -T mongo mongosh eldercare < db/""" + GC + "_DB_init_seed.js")
    K.bullets(doc, ["Script seed tạo collection, index và nạp CFG-01..31, danh mục, gói Premium mẫu; chạy lại không tạo trùng dữ liệu."])

    K.H(doc, "5. Khởi động toàn bộ hệ thống", 2)
    code(doc, """
docker compose build
docker compose up -d
docker compose ps""")
    K.bullets(doc, [
        "Bốn service backend, mongo, ai, mediamtx ở trạng thái running/healthy; cấu hình restart: unless-stopped nên tự chạy lại khi PC khởi động.",
        "Cổng 3000 (backend) và 8888 (HLS của mediamtx) chỉ mở trên 127.0.0.1 cho Tailscale; Mongo, /internal/* và API điều khiển MediaMTX không mở ra ngoài.",
        "Kiểm tra GPU trong container ai: docker compose exec ai nvidia-smi (phải thấy RTX 5060 Ti). Nếu GPU trong WSL2 lỗi driver, "
        "chạy dự phòng thư mục ai/ bằng venv Python 3.12 trực tiếp trên Windows.",
    ])
    K.P(doc, "Tạo tài khoản Admin đầu tiên bằng công cụ dòng lệnh của backend; lệnh in ra mật khẩu tạm và mã QR/URI TOTP để quét "
             "bằng ứng dụng xác thực. Các tài khoản Nhân viên theo dõi và Chuyên viên y tế do Admin tạo trên CMS (C12).")
    code(doc, 'docker compose exec backend npm run cli -- create-admin --email <<email>> --name "<<Họ tên>>"')

    K.H(doc, "6. Cấu hình camera RTSP và MediaMTX", 2)
    K.P(doc, "Các mục chính trong deploy/mediamtx.yml (xem trực tiếp chỉ mở khi backend cấp token xem 5 phút; backend kiểm lại điều "
             "kiện mỗi lần: người thân có liên kết, hoặc nhân viên đang xử lý ca còn mở):")
    code(doc, """
api: yes
apiAddress: :9997                 # chỉ trong mạng Docker, không publish cổng
hls: yes
hlsAddress: :8888
authMethod: http
authHTTPAddress: http://backend:3000/api/v1/internal/live-auth
authHTTPExclude:
  - action: api""")
    steps(doc, [
        "Đặt camera cùng LAN với PC, bật RTSP trên camera, ghi lại địa chỉ RTSP (hoặc IP + cổng 554), tên đăng nhập, mật khẩu.",
        "Kiểm tra từ PC: ffprobe -rtsp_transport tcp \"rtsp://<user>:<mật khẩu>@<ip>:554/<đường dẫn>\" (hoặc mở bằng VLC).",
        "Thêm camera từ app ở Chế độ người thân (màn F13): nhập thông tin → \"Kiểm tra kết nối\" → thấy ảnh xem trước → tick cam kết "
        "→ \"Lưu\". Backend lưu mật khẩu camera đã mã hóa; dịch vụ ai tự đọc lại danh sách camera.",
        "Trên màn Camera (F12), camera chuyển trạng thái ONLINE (xanh) là hoàn tất.",
    ])

    K.H(doc, "7. Mở truy cập Internet qua Tailscale Funnel", 2)
    code(doc, """
tailscale up
tailscale funnel --bg 3000
tailscale funnel --bg --set-path /hls http://127.0.0.1:8888
tailscale funnel status""")
    K.bullets(doc, [
        f"Đường dẫn / chuyển tới backend:3000 (API, Socket.IO, Web CMS, IPN), /hls/ chuyển tới mediamtx:8888. Địa chỉ công khai có dạng {HOST}.",
        "Funnel chỉ mở cổng 443 (HTTPS, chứng chỉ do Tailscale cấp); không cần mở cổng router. Tên miền *.ts.net cố định nên dùng được làm IPN URL.",
        "Cập nhật PUBLIC_BASE_URL trong .env theo địa chỉ này rồi chạy lại docker compose up -d backend.",
    ])

    K.H(doc, "8. Cấu hình cổng thanh toán sandbox (VNPay, MoMo)", 2)
    steps(doc, [
        "Đăng ký tài khoản merchant sandbox VNPay; lấy mã website (TmnCode) và khóa bí mật (HashSecret) điền vào VNP_TMN_CODE, VNP_HASH_SECRET.",
        f"Trong trang quản lý merchant sandbox của VNPay, khai IPN URL: {HOST}/api/v1/payments/vnpay/ipn. Return URL "
        f"{HOST}/api/v1/payments/vnpay/return do backend gửi kèm từng đơn.",
        "Đăng ký tài khoản test MoMo (API v2, captureWallet); điền MOMO_PARTNER_CODE, MOMO_ACCESS_KEY, MOMO_SECRET_KEY. ipnUrl "
        f"({HOST}/api/v1/payments/momo/ipn) và redirectUrl được backend gửi theo từng đơn, không cần khai trước.",
        "Chạy lại docker compose up -d backend. Thử mua gói Premium 1 tháng trên app (F20) bằng thông tin thanh toán thử nghiệm mà "
        "cổng cung cấp trong tài liệu sandbox; giao dịch phải chuyển \"Thành công\" ở F21 và hiện ở CMS → Gói cước & giao dịch (C09).",
    ])
    K.bullets(doc, [
        "Premium chỉ được mở khóa khi backend nhận IPN hợp lệ (đúng chữ ký, đúng số tiền); trang return chỉ hiển thị kết quả.",
        "IPN lặp lại được xử lý idempotent (không cộng hạn lần hai). Đơn quá 15 phút (CFG-31) không có IPN: backend hỏi trạng thái ở cổng rồi mới đánh dấu hết hạn.",
    ])

    K.H(doc, "9. Build và cài đặt app ElderCare (Android)", 2)
    K.bullets(doc, [
        "Đặt google-services.json của Firebase vào apps/mobile/android/app/ (tệp này không chứa bí mật).",
        "Một app duy nhất apps/mobile/ cho cả hai chế độ; build với địa chỉ backend:",
    ])
    code(doc, f"""
cd apps/mobile
flutter pub get
flutter build apk --release --dart-define=API_BASE_URL={HOST}""")
    K.bullets(doc, [
        "Tệp kết quả: apps/mobile/build/app/outputs/flutter-apk/app-release.apk → đổi tên theo bảng mục I.",
        "Cài đặt: adb install -r <tệp>.apk, hoặc chép tệp vào điện thoại và cho phép cài ứng dụng từ nguồn này.",
        "Cài **cùng một APK** lên điện thoại của người cao tuổi và điện thoại của người thân. Máy chưa gắn mở app sẽ vào Chế độ NCT và "
        "hiện mã QR (E01); người thân bấm \"Đăng nhập người thân\" để vào Chế độ người thân.",
        "Cấp đủ quyền theo màn kiểm tra: trên máy NCT (E03) – hiển thị toàn màn hình khi khóa máy, gọi điện, vị trí, chạy nền & bỏ tối ưu "
        "pin, cảm biến chuyển động, thông báo, Bluetooth (Premium); trên máy người thân (F04) – thông báo toàn màn hình, bỏ tối ưu pin, "
        "vượt Không làm phiền.",
    ])

    K.H(doc, "10. Nạp firmware vòng tay ElderCare (Premium)", 2)
    steps(doc, [
        "Lắp vòng: MAX30102 và MPU6050 nối chung I2C (SDA P0.17, SCL P0.20, nguồn 3.3 V từ board); pin LiPo nối B+/B− của board nRF52840 SuperMini.",
        "Cài Arduino IDE 2.3.x (hoặc arduino-cli 1.x), thêm lõi Adafruit nRF52 và thư viện SparkFun MAX3010x 1.1.x theo version khóa trong firmware/band/README.",
        "Mở sketch firmware/band, đặt mã thiết bị của vòng (deviceCode, vd ECB-0007) theo hướng dẫn trong README, nạp qua cổng USB-C "
        "(bootloader UF2). Dán nhãn mã thiết bị lên vòng.",
        "Kiểm tra bằng ứng dụng nRF Connect trên Android: thấy dịch vụ Heart Rate 0x180D, Pulse Oximeter 0x1822, Battery 0x180F và dịch "
        "vụ riêng ElderCare (deviceCode, wornState, fallAlert, activity, config).",
        "Admin nhập mã thiết bị vào kho trên CMS (C10 → \"Nhập vòng\"); khi một NCT kích hoạt Premium, Admin \"Gán cho NCT\" rồi giao vòng. "
        "Người thân ghép vòng trên máy NCT theo mục III.8.",
    ])

    K.H(doc, "11. Web CMS", 2)
    code(doc, """
cd cms
npm ci
npm run build          # kết quả dist/ được đóng vào image backend khi docker compose build""")
    K.bullets(doc, [
        f"Mở Chrome/Edge tới {HOST}, đăng nhập bằng email + mật khẩu tạm + mã TOTP 6 số của tài khoản Admin, đổi mật khẩu ở lần đầu.",
        "Khai báo dữ liệu nền trước khi cho người dùng sử dụng: tài khoản Nhân viên theo dõi và Chuyên viên y tế (C12), đội hiện trường "
        "(C11), danh mục dịch vụ chăm sóc / khu vực / kết quả ca (C13), giá gói Premium (C09), kho vòng tay (C10); rà soát tham số "
        "CFG-01..31 (C14), đặc biệt CFG-19 số tổng đài trực, CFG-18 thời gian leo thang 2 phút, CFG-27 lượt chăm sóc miễn phí.",
    ])

    K.H(doc, "12. Kiểm tra sau cài đặt", 2)
    table(doc, ["#", "Kiểm tra", "Kết quả mong đợi"], [
        ["1", "docker compose ps", "4 service running/healthy"],
        ["2", f"Mở {HOST}/api/v1/health", "Phản hồi OK (backend + Mongo)"],
        ["3", "docker compose logs -f ai", "Có heartbeat đọc luồng của từng camera, không lỗi CUDA"],
        ["4", "Chế độ người thân → Tài khoản → Kiểm tra sẵn sàng → \"Thử báo động\"", "Sau 5 giây hiện màn báo động chế độ THỬ"],
        ["5", "Cài đặt NCT (F28) → \"Thử trên máy người cao tuổi\"", "Máy NCT đổ chuông, hiện màn TÔI ỔN? nhãn THỬ"],
        ["6", "Camera → \"Xem\" (F14)", "Phát hình trực tiếp (trễ khoảng 3–6 giây), tối đa 5 phút/lần"],
        ["7", "Gói dịch vụ → mua Premium bằng sandbox VNPay và MoMo", "Màn kết quả \"Đã kích hoạt Premium…\"; giao dịch PAID ở C09"],
        ["8", "Máy NCT → Cài đặt (PIN) → Kết nối vòng tay (E07)", "\"Đã kết nối — nhịp tim…, SpO2…\"; F22 và C02 cập nhật số đo trong ≤ 10 giây"],
        ["9", "CMS: Nhân viên bật \"Đang trực\", mở Hàng chờ ca sự cố (C03)", "Chấm realtime xanh; ca thử từ SOS của NCT Premium hiện trong ≤ 5 giây"],
    ], widths_cm=[0.8, 8, 7.2])

    K.H(doc, "13. Sao lưu và vận hành", 2)
    K.bullets(doc, [
        "Sao lưu CSDL hằng ngày bằng Windows Task Scheduler chạy lệnh dưới (thư mục /backup của container mongo gắn volume ra ổ PC), "
        "giữ 7 bản gần nhất; sao lưu kèm volume tệp đã mã hóa và cất riêng ENC_KEY. Khôi phục thử thành công trước buổi demo.",
        "Log JSON của backend (pino, không chứa dữ liệu cá nhân, dữ liệu sức khỏe hay khóa bí mật) giữ 30 ngày; xem bằng docker compose logs.",
        "Toàn hệ thống chạy trên 1 PC – nên đặt BIOS tự bật khi có điện (xem Known Issues ở mục I).",
    ])
    code(doc, 'docker compose exec mongo mongodump --gzip --archive=/backup/eldercare_<<yyyyMMdd>>.gz')


WF = [  # (tiêu đề, mục đích, [(loại, nội dung)])
    ("Đăng ký, tạo hồ sơ người cao tuổi và gắn máy NCT bằng QR",
     "Người thân đăng ký tài khoản, tạo hồ sơ người cao tuổi (gói Free) rồi quét mã QR hiện trên điện thoại của NCT để gắn máy; "
     "sau đó mời người thân khác và khai báo liên hệ SOS (UC-01, UC-02, UC-04, UC-05, UC-06).",
     [("s", ["Cài app ElderCare lên máy của bạn. Máy chưa gắn sẽ hiện mã QR (Chế độ NCT) – bấm \"Đăng nhập người thân\", chọn "
             "\"Đăng ký\" (F02): nhập họ tên, SĐT, mật khẩu, tick 3 ô đồng ý → \"Đăng ký\". Lần sau đăng nhập bằng SĐT + mật khẩu (F01).",
             "Ở màn Kiểm tra sẵn sàng (F04), bấm \"Khắc phục\" cho từng mục ✘ và \"Thử báo động\" để chắc chắn nhận được chuông → \"Tiếp tục\".",
             "Trên Trang chủ (F05) bấm \"Thêm người cao tuổi\" (F06): nhập họ tên, ngày sinh, giới tính, SĐT, địa chỉ; tick xác nhận "
             "giám hộ; đặt PIN Cài đặt 4 số → \"Tạo hồ sơ\" (hồ sơ mới ở gói Free). Mọi người thân liên kết sau đều ngang quyền."]),
      ("i", ["F02", "F04", "F05", "F06"]),
      ("s", ["Cài app ElderCare lên điện thoại của NCT và mở app: màn Chờ gắn máy (E01) hiện mã QR lớn kèm mã chữ 8 ký tự, mã tự đổi "
             "sau 10 phút (CFG-21).",
             "Trên máy người thân, màn Quét QR máy NCT (F07) mở camera: đưa vào mã QR (hoặc \"Nhập mã thủ công\") → \"Gắn\" → \"Đã gắn "
             "điện thoại của {tên}\".",
             "Máy NCT đọc lời chào và câu đồng ý (E02); NCT bấm \"TÔI ĐỒNG Ý\". Ở màn Kiểm tra quyền (E03), người thân bấm \"Cấp quyền\" "
             "cho từng mục, \"Thử báo động\" rồi \"Xong\" → máy NCT vào Màn hình chính (E04) và chạy dịch vụ nền phát hiện ngã.",
             "Vào Trang NCT (F09) → Cài đặt (F28) → \"Người thân\" (F10) để mời người thân khác bằng mã 6 số; → \"Liên hệ SOS\" (F11) để "
             "sắp thứ tự tối đa 5 số được gọi khi NCT bấm SOS."]),
      ("i", ["E01", "F07", "E02", "E03", "F10", "F11"]),
      ("n", "Mã hết hạn (PAIR_CODE_EXPIRED): máy NCT tự đổi mã, quét lại. Hồ sơ đã có máy NCT (DEVICE_ALREADY_BOUND): hộp xác nhận "
            "\"Điện thoại cũ sẽ bị gỡ\". NCT bấm \"Không đồng ý\": app dừng ở màn chờ đồng ý, không chạy dịch vụ nền.")]),
    ("Thêm camera và xem trực tiếp",
     "Người thân khai báo camera IP để hệ thống phát hiện ngã bằng AI, và xem hình trực tiếp khi cần (UC-10, UC-15, UC-16).",
     [("s", ["Từ Trang NCT (F09) chọn ô Camera (F12) → \"Thêm camera\".",
             "Ở F13 nhập tên vị trí, địa chỉ RTSP (hoặc IP + cổng 554), tên đăng nhập, mật khẩu → \"Kiểm tra kết nối\" (tối đa 15 giây).",
             "Thấy ảnh xem trước → tick \"Camera không đặt trong phòng tắm/nhà vệ sinh\" → \"Lưu\". Camera hiện ONLINE trên F12.",
             "Tạm dừng giám sát (ví dụ khi có khách): F12 → \"Tạm dừng giám sát\" → chọn camera và thời lượng; bấm \"Bật lại\" để giám sát tiếp. "
             "Ngã vẫn được phát hiện qua điện thoại của NCT (và vòng tay nếu Premium).",
             "Xem trực tiếp: F12 → \"Xem\" (F14); mỗi lần xem tối đa 5 phút, hết giờ bấm \"Xem tiếp\". Máy NCT hiện dòng \"Đang có người xem camera\"."]),
      ("i", ["F12", "F13", "F14", "F28"]),
      ("n", "Kết nối thất bại (CAM_CONNECT_FAIL): khối lỗi đỏ dưới nút kiểm tra, nút \"Lưu\" bị khóa. Không được xem (LIVE_NOT_ALLOWED): "
            "một người thân bật công tắc \"Cho phép người thân xem trực tiếp camera\" ở Cài đặt NCT (F28).")]),
    ("Phát hiện ngã, xác nhận \"Tôi ổn\" và xử lý báo động (gói Free)",
     "Khi camera, điện thoại của NCT (hoặc vòng tay – Premium) phát hiện ngã, NCT có 30 giây (CFG-01) để bấm \"TÔI ỔN\"; quá giờ với "
     "gói Free hệ thống báo động tới mọi người thân, lặp chuông 5 phút/lần (CFG-02) tới khi có người xác nhận (UC-11, UC-12, UC-13, "
     "UC-21, UC-22, UC-23).",
     [("s", ["Máy NCT đổ chuông, hiện màn TÔI ỔN? (E05) với số đếm ngược lớn và giọng đọc \"Bạn có bị ngã không?\". Nếu không sao, NCT bấm "
             "nút xanh \"TÔI ỔN\" → \"Đã hủy cảnh báo\" → về E04.",
             "Hết giờ mà NCT không bấm: E05 chuyển \"Đã báo cho người thân. Hãy cố gắng giữ bình tĩnh.\"; máy mọi người thân hiện màn báo "
             "động toàn màn hình đỏ (F15) kèm loại (NGÃ – nguồn Camera / Điện thoại), ảnh, \"Lần báo thứ n\".",
             "Người thân bấm \"TÔI ĐANG XỬ LÝ\" → chuông dừng ở mọi người thân, mở Chi tiết sự kiện (F16); máy NCT hiện \"{Tên} đã biết và "
             "đang đến giúp bạn\". Có thể bấm \"Gọi {NCT}\", \"Gọi 115\", \"Xem trực tiếp\".",
             "Sau khi xử lý xong, trên F16 bấm \"Đóng sự kiện\" → chọn kết quả (Báo nhầm / Hỗ trợ từ xa / Hỗ trợ tại chỗ / Chuyển viện / "
             "Đã gọi 115 / Khác; ghi chú bắt buộc khi chọn Khác) → máy NCT báo \"Sự cố đã được xử lý xong\"."]),
      ("i", ["E05", "F15", "F16"]),
      ("n", "Người khác đã nhận trước (EVENT_ALREADY_ACK): hộp thoại \"{Tên} đã nhận xử lý lúc hh:mm\" rồi mở F16. NCT bấm \"TÔI ỔN\" sau khi "
            "đã báo: báo động vẫn tiếp tục, người thân thấy ghi chú \"NCT bấm Tôi ổn lúc hh:mm:ss\". Nhiều nguồn cùng phát hiện trong 2 phút "
            "(CFG-05) được gộp thành 1 sự kiện.")]),
    ("Gọi SOS khẩn cấp",
     "NCT chủ động kêu cứu: giữ nút SOS 3 giây. Gói Free gọi liên hệ SOS số 1 và báo động người thân; gói Premium gọi tổng đài trực "
     "ElderCare (CFG-19) và tạo ca sự cố cho trung tâm (UC-20).",
     [("s", ["Trên Màn hình chính của Chế độ NCT (E04), giữ nút SOS đỏ đủ 3 giây (thả sớm hơn thì không có gì xảy ra).",
             "Điện thoại tự gọi: Free → liên hệ SOS số 1 (\"Đã gửi SOS. Đang gọi {tên}\", có nút \"Gọi người tiếp theo\"); Premium → "
             "\"Đã gửi SOS. Đang gọi tổng đài ElderCare\" (nút \"Gọi lại tổng đài\"). Vị trí GPS được gửi kèm.",
             "Bấm nhầm: trong 30 giây (CFG-08) bấm \"Hủy SOS (bấm nhầm)\" → \"ĐÚNG, HỦY\". Với Premium, ca chưa có nhân viên nhận sẽ tự đóng là Báo nhầm.",
             "Người thân (Free) nhận màn báo động SOS (F15) có nút \"Mở bản đồ\" → \"TÔI ĐANG XỬ LÝ\" → xử lý và đóng sự kiện như mục 4."]),
      ("i", ["E04"]),
      ("n", "Máy không có SIM/không có quyền gọi: E05 báo không gọi được nhưng SOS vẫn được gửi. Mất mạng: cuộc gọi vẫn đi, SOS được gửi bù "
            "khi có mạng (dải \"Đang chờ mạng\").")]),
    ("Xem lịch sử và thống kê sự cố",
     "Người thân xem lại các sự kiện đã xảy ra và biểu đồ thống kê sự cố của NCT – có ở cả hai gói (UC-23, UC-24).",
     [("s", ["Trang NCT (F09) → \"Lịch sử sự kiện\" (F17): lọc theo loại (Ngã / Chỉ số / SOS), trạng thái, kết quả, khoảng ngày; chạm một "
             "dòng để mở chi tiết (F16).",
             "Trang NCT → \"Thống kê sự cố\" (F18): chọn 7 / 30 / 90 ngày và nhóm theo Ngày / Tuần / Tháng. Màn hiện 4 thẻ số (tổng sự cố, "
             "NCT tự hủy, tỷ lệ báo nhầm, thời gian phản hồi trung bình), biểu đồ cột theo loại, biểu đồ tròn ngã theo nguồn và biểu đồ theo giờ trong ngày."]),
      ("i", ["F17", "F18"])]),
    ("Nâng cấp Premium qua VNPay / MoMo",
     "Người thân so sánh gói và mua (hoặc gia hạn) Premium 1 / 6 / 12 tháng cho một NCT bằng VNPay hoặc MoMo (UC-30, UC-31, UC-32, UC-33).",
     [("s", ["Trang NCT → \"Gói dịch vụ\" (F19): xem gói hiện tại, hạn dùng, bảng so sánh Free ↔ Premium và giá các gói → \"Nâng cấp Premium\" "
             "(hoặc \"Gia hạn\").",
             "Màn Thanh toán (F20) – Bước 1: chọn thời hạn, xem \"Hiệu lực mới: đến dd/MM/yyyy\" (đang Premium thì cộng dồn); lần đầu nâng "
             "cấp tick đồng ý cho nhân viên trung tâm xem camera chỉ khi có ca sự cố đang mở, và điều khoản gói Premium.",
             "Bước 2: chọn VNPay hoặc MoMo → \"Thanh toán {số tiền}\" → hoàn tất trên trang của cổng (đơn có hiệu lực 15 phút – CFG-31).",
             "Bước 3: app chờ xác nhận từ cổng rồi hiện \"Đã kích hoạt Premium cho {tên} đến dd/MM/yyyy\" kèm hướng dẫn nhận và ghép vòng "
             "tay. Lịch sử giao dịch xem ở F21."]),
      ("i", ["F19", "F20", "F21"]),
      ("n", "Thanh toán thất bại → \"Thử lại\" tạo đơn mới. Đơn hết hạn → \"Tạo đơn mới\". Sau 60 giây chưa có xác nhận: app báo sẽ tự cập "
            "nhật và gửi thông báo khi cổng xác nhận. Premium hết hạn tự về Free, nhắc trước 7 ngày và 1 ngày; dữ liệu được giữ nguyên.")]),
    ("Ghép vòng tay và theo dõi nhịp tim, SpO2 (Premium)",
     "Sau khi Admin gán vòng tay cho NCT, người thân ghép vòng trên điện thoại của NCT; người thân và trung tâm theo dõi nhịp tim, "
     "SpO2 gần như thời gian thực. Chỉ số ngoài ngưỡng liên tục 2 phút (CFG-11) sẽ hỏi \"Tôi ổn?\" trên máy NCT (UC-40, UC-41, UC-42, UC-43).",
     [("s", ["Trên máy NCT, giữ biểu tượng bánh răng ở E04 3 giây → nhập PIN 4 số → Cài đặt (E06) → \"Kết nối vòng tay\" (E07). Màn hiện "
             "mã vòng được cấp (vd ECB-0007).",
             "Bật vòng (giữ nút 3 giây), để gần điện thoại → \"Tìm vòng tay\" (quét 30 giây) → chọn vòng có nhãn \"Vòng của {tên}\" → chờ "
             "\"Đã kết nối — nhịp tim {bpm}, SpO2 {%}\". Màn hình chính E04 hiện trạng thái \"Vòng tay đang đo\".",
             "Trên máy người thân, Trang NCT (F09) hiện khối nhịp tim, SpO2 làm mới 5 giây; chạm để mở Chỉ số & vòng tay (F22): số đo trực tiếp, "
             "trạng thái vòng, pin, biểu đồ 24 giờ / 7 ngày / 30 ngày có vạch ngưỡng chung (nhịp tim < 45 hoặc > 130 lần/phút – CFG-12; SpO2 < 90 % – CFG-13).",
             "Vòng mất kết nối, không đeo hoặc pin yếu quá 10 phút (CFG-15) → người thân và trung tâm nhận cảnh báo; E04 hiện chữ màu cam/đỏ tương ứng."]),
      ("i", ["E06", "E07", "F22", "F09"]),
      ("n", "Mã trên vòng khác mã được cấp: \"Vòng tay này không phải vòng được cấp cho {tên}\" và không ghép. Chưa có vòng được cấp: E07 báo "
            "trung tâm sẽ gửi vòng sau khi kích hoạt Premium. Ngưỡng chỉ số là cấu hình chung do Admin đặt, không chỉnh theo từng NCT.")]),
    ("Trung tâm theo dõi: nhận và xử lý ca sự cố (Premium)",
     "Với NCT Premium, hết đếm ngược \"Tôi ổn\" hoặc SOS sẽ tạo ca sự cố vào hàng chờ chung của trung tâm; Nhân viên theo dõi đang trực "
     "nhận ca, gọi NCT, điều đội hiện trường và đóng ca; người thân theo dõi tiến trình trên app (UC-50 … UC-56).",
     [("s", ["Nhân viên đăng nhập Web CMS (C01) bằng email, mật khẩu và mã TOTP 6 số, bật công tắc \"Đang trực\". Bảng theo dõi realtime "
             "(C02) hiện các NCT Premium (lọc \"Của tôi\"): nhịp tim, SpO2, trạng thái vòng, camera, ca đang mở.",
             "Ca mới hiện ngay ở Hàng chờ ca sự cố (C03) kèm âm báo; bấm \"Nhận ca\" (người nhận trước được giao ca) → mở màn Xử lý ca (C04).",
             "Trên C04: gọi NCT (ghi kết quả cuộc gọi), xem thẻ y tế khẩn cấp, chỉ số quanh thời điểm sự cố, ảnh/clip; khi cần \"Xem camera "
             "trực tiếp\" (chỉ khi ca đang mở, có ghi nhật ký) hoặc \"Nhờ chuyên viên\" tư vấn.",
             "Cần người tới nhà: \"Điều đội hiện trường\" → gọi điện cho đội (danh sách lọc theo khu vực) → \"Xác nhận đã điều\"; cập nhật "
             "\"Đang đến\" → \"Đã đến\" → \"Xong\". Ghi chú tiến trình (bỏ tick \"Chỉ nội bộ\" để người thân thấy).",
             "Kết thúc: \"Đóng ca\" → chọn kết quả, lý do chi tiết, tóm tắt (có thể tạo lượt chăm sóc theo dõi). Người thân xem toàn bộ tiến "
             "trình ca realtime ở F16; máy NCT hiện \"Người hỗ trợ đang đến\" / \"Người hỗ trợ đã đến\"."]),
      ("i", ["C02", "C03", "C04"]),
      ("n", "Ca đã được người khác nhận (CASE_TAKEN): thông báo tên người nhận, cập nhật dòng. Chưa bật trực (NOT_ON_DUTY): hộp \"Bật đang trực "
            "và nhận ca\". Quá 2 phút (CFG-18) chưa ai nhận: ca chuyển \"Leo thang\", người thân nhận chuông báo động lặp như gói Free và Admin "
            "được báo; nhân viên nhận ca thì chuông dừng.")]),
    ("Hồ sơ sức khỏe, thẻ y tế và báo cáo sức khỏe tuần (Premium)",
     "Người thân và chuyên viên y tế phụ trách cùng quản lý hồ sơ sức khỏe; hệ thống tự tổng hợp báo cáo tuần mỗi thứ Hai, chuyên viên "
     "nhận xét rồi phát hành cho người thân (UC-60, UC-61, UC-62, UC-63).",
     [("s", ["Trang NCT → \"Hồ sơ sức khỏe\" (F23): sửa nhóm Cá nhân và nhóm Y tế (nhóm máu, bệnh nền, tiền sử, dị ứng, thuốc đang dùng – "
             "ghi chú tự do, khả năng vận động, ghi chú khẩn cấp, số BHYT) → lưu.",
             "\"Thẻ y tế\" (F24) tóm tắt thông tin cấp cứu, dị ứng in đỏ; \"Hiển thị cho nhân viên cấp cứu\" mở chế độ toàn màn hình chữ lớn; "
             "thẻ được lưu đệm để xem khi mất mạng.",
             "Chuyên viên y tế đăng nhập CMS → \"Báo cáo tuần chờ nhận xét\" (C06): mở báo cáo, xem số liệu tự động (nhịp tim, SpO2, thời "
             "gian đeo, phút vận động, sự cố, số lần vượt ngưỡng), viết nhận xét và khuyến nghị → \"Phát hành\".",
             "Người thân nhận thông báo, xem báo cáo ở F25. Báo cáo chưa được nhận xét sau 72 giờ sẽ tự phát hành kèm dòng \"Chưa có nhận xét "
             "của chuyên viên\"."]),
      ("i", ["F23", "F24", "F25", "C06"])]),
    ("Đặt lịch chăm sóc tại nhà (Premium)",
     "Người thân đặt từng lượt chăm sóc tại nhà (2 lượt miễn phí mỗi tháng – CFG-27, vượt thì trả thêm qua VNPay/MoMo); nhân viên "
     "trung tâm xếp lịch, chọn người đi và ghi kết quả (UC-70, UC-71, UC-72, UC-73).",
     [("s", ["Trang NCT → \"Chăm sóc tại nhà\" (F26): xem số lượt miễn phí còn lại tháng này và các lượt sắp tới / đã qua → \"Đặt lịch chăm sóc\".",
             "Ở F27 chọn dịch vụ, ngày (sớm nhất sau 24 giờ – CFG-28, xa nhất 60 ngày), buổi Sáng / Chiều, địa chỉ, ghi chú → \"Đặt lịch\". "
             "Hết lượt miễn phí: nút đổi thành \"Tiếp tục thanh toán {giá}\" → thanh toán ở F20, lượt được tạo khi thanh toán thành công.",
             "Nhân viên theo dõi mở \"Lịch chăm sóc tại nhà\" (C07) trên CMS: \"Xếp lịch\" (giờ hẹn, người đi thuộc đội chăm sóc) → \"Bắt đầu\" "
             "→ \"Hoàn tất\" với kết quả. Người thân nhận thông báo ở mỗi bước.",
             "Hủy lịch ở F26: trước giờ hẹn ít nhất 12 giờ (CFG-29) thì lượt miễn phí được hoàn lại; muộn hơn phải xác nhận mất lượt. Lượt "
             "trả phí bị hủy do trung tâm được Admin hoàn tiền ngoài hệ thống."]),
      ("i", ["F26", "F27", "C07"]),
      ("n", "Trùng ngày + buổi đã có lịch (VISIT_SESSION_DUPLICATE): lỗi dưới ô buổi. Người thân khác vừa dùng hết lượt (VISIT_QUOTA_EXCEEDED): "
            "hộp thoại kèm giá lượt thêm.")]),
    ("Quản trị hệ thống trên Web CMS (Admin)",
     "Admin quản lý nhân sự CMS và phân công phụ trách, người dùng & hồ sơ NCT, gói cước & giao dịch, kho vòng tay, đội hiện trường, "
     "danh mục, cấu hình tham số, báo cáo và nhật ký truy cập. Admin chỉ thấy metadata, không thấy dữ liệu sức khỏe (UC-80 … UC-89).",
     [("s", ["Đăng nhập CMS (C01) bằng email, mật khẩu và mã TOTP. Sau 30 phút không thao tác phải đăng nhập lại.",
             "Nhân sự CMS & phân công (C12): \"Thêm nhân sự\" (email, họ tên, SĐT, vai trò Admin / Nhân viên theo dõi / Chuyên viên y tế) → "
             "giao mật khẩu tạm + mã QR TOTP (hiện 1 lần). Tab Phân công: gán mỗi NCT Premium 1 nhân viên + 1 chuyên viên phụ trách.",
             "Gói cước & giao dịch (C09): sửa giá gói 1 / 6 / 12 tháng (áp dụng cho đơn tạo sau), tra cứu giao dịch VNPay/MoMo, \"Đánh dấu đã "
             "hoàn\" cho lượt chăm sóc trả phí đã hủy. Không có nút kích hoạt Premium thủ công.",
             "Kho vòng tay & thiết bị (C10): \"Nhập vòng\" theo mã thiết bị, \"Gán cho NCT\" Premium, \"Thu hồi\" khi hết gói; tab Camera để vô hiệu hóa camera lỗi.",
             "Đội hiện trường (C11), Danh mục (C13); Cấu hình tham số (C14): \"Sửa\" một CFG → nhập giá trị trong miền cho phép + lý do → lưu; "
             "xem lịch sử ở tab Lịch sử. Báo cáo thống kê (C15) và Nhật ký truy cập (C16) chỉ xem."]),
      ("i", ["C12", "C09", "C10", "C14"])]),
]


def part3(doc):
    K.H(doc, "III. User Manual", 1)
    K.H(doc, "1. Overview", 2)
    K.P(doc, "ElderCare theo dõi sức khỏe người cao tuổi (NCT) theo thời gian thực, cảnh báo và xử lý sự cố: phát hiện ngã bằng điện "
             "thoại, camera IP + AI và vòng tay ElderCare, nút SOS, báo động người thân; gói Premium có trung tâm theo dõi chịu trách "
             "nhiệm xử lý sự cố, hồ sơ sức khỏe, báo cáo tuần và chăm sóc tại nhà. ElderCare không chẩn đoán bệnh và không thay thế 115. "
             "Hệ thống gồm một ứng dụng Android hai chế độ và một trang quản trị web:")
    table(doc, ["Ứng dụng / chế độ", "Người dùng", "Chức năng chính"], [
        ["App ElderCare – Chế độ NCT (E01–E07)", "Người cao tuổi (không cần tài khoản)",
         "Giao diện tối giản, chữ to, giọng nói tiếng Việt: nút SOS, xác nhận \"TÔI ỔN\", trạng thái \"người hỗ trợ đang đến\"; dịch vụ nền "
         "phát hiện ngã bằng điện thoại và giữ kết nối vòng tay; Cài đặt có PIN (người thân thao tác)"],
        ["App ElderCare – Chế độ người thân (F01–F29)", "Người thân (mọi người thân ngang quyền)",
         "Tạo hồ sơ NCT, gắn máy NCT bằng QR, camera & xem trực tiếp, nhận và xử lý báo động, tiến trình ca sự cố, thống kê sự cố, mua "
         "Premium, chỉ số & vòng tay, hồ sơ sức khỏe, thẻ y tế, báo cáo tuần, chăm sóc tại nhà"],
        ["Web CMS – Nhân viên theo dõi", "Nhân viên trung tâm (Admin tạo)",
         "Ca trực, bảng theo dõi realtime, hàng chờ và xử lý ca sự cố, điều đội hiện trường, xếp lịch chăm sóc tại nhà"],
        ["Web CMS – Chuyên viên y tế", "Chuyên viên (Admin tạo)",
         "Tư vấn trong ca sự cố, quản lý hồ sơ sức khỏe NCT phụ trách, nhận xét & phát hành báo cáo tuần"],
        ["Web CMS – Admin", "Quản trị viên",
         "Nhân sự & phân công, người dùng & hồ sơ NCT, gói cước & giao dịch, kho vòng tay, đội hiện trường, danh mục, cấu hình, báo cáo, nhật ký"],
    ], widths_cm=[4.2, 3.8, 8])
    K.P(doc, "Luồng nghiệp vụ tổng quát:")
    code(doc, """
[Người thân] Đăng ký -> Tạo hồ sơ NCT (Free) -> Quét QR trên máy NCT
             -> Camera, liên hệ SOS; (tùy chọn) mua Premium qua VNPay/MoMo
1) Phát hiện sự cố
   Ngã: điện thoại NCT / camera AI / vòng tay (Premium) --+
   Chỉ số bất thường từ vòng tay (Premium) --------------+-> "TÔI ỔN?" 30 giây
                                     |-- NCT bấm TÔI ỔN -> hủy cảnh báo
                                     +-- Hết giờ / NCT giữ SOS 3 giây
2a) Free:    chuông báo động mọi người thân (lặp 5 phút/lần)
             -> người thân "TÔI ĐANG XỬ LÝ" -> đóng sự kiện
2b) Premium: ca sự cố -> hàng chờ trung tâm + thông báo người thân
             -> Nhân viên nhận ca -> gọi NCT, điều đội hiện trường -> đóng ca
             (quá 2 phút chưa ai nhận -> leo thang: chuông người thân + báo Admin)
3) Premium hằng tuần: báo cáo sức khỏe tự động -> Chuyên viên nhận xét
   -> người thân xem; đặt lịch chăm sóc tại nhà -> Nhân viên xếp người đi
[Admin] CMS: nhân sự & phân công, kho vòng tay, gói cước, cấu hình CFG""")
    K.P(doc, "Các mục 2–12 dưới đây hướng dẫn từng quy trình. Mã màn hình (E01–E07 Chế độ NCT, F01–F29 Chế độ người thân, C01–C16 "
             "Web CMS) và mã use case (UC-xx = FR-xx) khớp tài liệu FSD/RDS.")
    note(doc, "Lưu ý: hình minh họa là mockup thiết kế (giai đoạn thiết kế, chưa có bản build); sẽ được thay bằng ảnh chụp ứng dụng thật khi phát hành.")
    for n, (title, purpose, blocks) in enumerate(WF, 2):
        K.H(doc, f"{n}. {title}", 2)
        K.P(doc, f"**Mục đích:** {purpose}")
        k = 1
        for b in blocks:
            if b[0] == "s":
                steps(doc, b[1], k); k += len(b[1])
            elif b[0] == "i":
                shots(doc, *b[1])
            else:
                K.P(doc, f"**Trường hợp đặc biệt:** {b[1]}")


# ---------------------------------------------------------------- build
def build(pages=None):
    doc = K.open_template("Template5_Final_Release_Document.docx")
    K.replace_text(doc, "<<Project name>>", NAME)
    K.replace_text(doc, "Hanoi, Jul 2022", "Hanoi, December 2026")
    add_footer(doc, "ElderCare-FRD_v1.0")
    # tên dự án dài hơn mẫu (3 dòng) -> bớt 3 dòng trống trên bìa để ngày vẫn nằm ở trang 1
    title = next(p for p in doc.paragraphs if p.text == "Final Release Document")._p
    for _ in range(3):
        nxt = title.getnext()
        if nxt.tag == qn("w:p") and not "".join(nxt.itertext()).strip(): nxt.getparent().remove(nxt)
    # xoá phần hướng dẫn mẫu sau mục lục, giữ bìa + mục lục + ngắt trang
    body = doc.element.body
    els = [e for e in body if e.tag != qn("w:sectPr")]
    sdt_i = next(i for i, e in enumerate(els) if e.tag == qn("w:sdt"))
    for e in els[sdt_i + 2:]: body.remove(e)   # +1 = đoạn ngắt trang của mẫu
    part1(doc); part2(doc); part3(doc)
    heads = [(int(p.style.name[-1]), p.text) for p in doc.paragraphs if p.style.name in ("Heading 1", "Heading 2")]
    rebuild_toc(doc, heads, pages or {})
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc.save(OUT)
    return heads


def pdf_pages(heads):
    import pymupdf as fitz
    outdir = os.path.dirname(OUT)
    subprocess.run([SOFFICE, "--headless", "--convert-to", "pdf", "--outdir", outdir, OUT], check=True, capture_output=True)
    pdf = fitz.open(OUT[:-5] + ".pdf")
    txt = ["".join(pg.get_text().split()) for pg in pdf]
    key = lambda s: "".join(s.split())
    start = max(i for i, t in enumerate(txt) if key(heads[0][1]) in t)  # lần xuất hiện cuối = thân bài (không phải mục lục)
    pages, cur = {}, start
    for i, (_, h) in enumerate(heads):
        while cur < len(txt) and key(h) not in txt[cur]: cur += 1
        if cur < len(txt): pages[i] = cur + 1
        else: cur = start
    return pages


if __name__ == "__main__":
    heads = build()
    pages = pdf_pages(heads)
    build(pages)
    pdf_pages(heads)  # xuất lại PDF có số trang đúng để kiểm tra
    print(f"OK {OUT}\n{len(heads)} heading, trang: {pages}")
    miss = sorted({c for t in WF for b in t[2] if b[0] == 'i' for c in b[1] if not os.path.exists(f'{MOCK}/{c}.png')})
    print("Mockup chưa có:", miss)
