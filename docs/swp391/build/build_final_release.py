"""Dựng ElderCare5_Final_Release_Document.docx (v2.3, CR-03 + CR-04 MongoDB Atlas + CR-05 vòng tay) từ Template5. Chạy: python -I -X utf8 build_final_release.py
Hình mockup lấy từ docs/swp391/mockups/v21/<MÃ>.png nếu có; chưa có thì ghi dòng "[Hình <MÃ> <tên>]" -> chạy lại sau.
Hai lượt: lượt 1 dựng + xuất PDF để lấy số trang của heading, lượt 2 ghi số trang vào mục lục."""
import copy, os, re, subprocess, sys
sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/kit")
import docxkit as K
import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

ROOT = r"D:/duAnCaNhan/ElderCare"
MOCK = os.environ.get("FRD_MOCK_DIR", ROOT + "/docs/swp391/mockups/v21")  # biến môi trường chỉ dùng để thử bố cục hình
OUT = ROOT + "/docs/swp391/out/ElderCare5_Final_Release_Document.docx"
SOFFICE = r"C:/Program Files/LibreOffice/program/soffice.exe"
NAME = "ElderCare – Hệ thống theo dõi sức khỏe, cảnh báo và xử lý sự cố cho người cao tuổi"
GC = "<<GroupCode>>-ElderCare"
HOST = "https://<<tên-máy>>.<<tailnet>>.ts.net"

# tên màn lấy từ FSD v2.1 (41 màn: "### SCR-F07 — Gắn máy NCT (hiện QR) *(FR-12)*")
SCR = dict(re.findall(r"^### SCR-([ECFR]\d\d) — (.+?) \*\(", open(ROOT + "/docs/ba/FSD.md", encoding="utf8").read(), re.M))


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


# ---------------------------------------------------------------- content (CR-03 v2.1.1 + CR-04 + CR-05)
KNOWN = [  # (vấn đề, ảnh hưởng / cách xử lý) — nguồn: techstack v2.2 §5, BRD v2.0, SRS v2.1
    ("Chưa có bản build", "Bộ tài liệu v2.1.1 (CR-03), CR-04 và CR-05 đã duyệt; backend đang lập trình, APK, bản build CMS và firmware chưa có, "
                          "sẽ được đóng gói khi phát hành. Hình ở phần III là mockup thiết kế v2.1."),
    ("Backend, AI, MediaMTX chạy trên 1 PC", "PC tắt / mất điện / mất mạng thì hệ thống dừng (RT-05). Docker tự khởi động lại; VNPay / MoMo gửi lại IPN "
                                     "và IPN hợp lệ tới muộn vẫn kích hoạt gói."),
    ("CSDL trên MongoDB Atlas M0 (CR-04)", "Dữ liệu, kể cả dữ liệu sức khỏe, lưu trên dịch vụ cloud bên thứ ba; gói miễn phí giới hạn 512 MB, "
                                           "không tự sao lưu (tự chạy mongodump hằng ngày – mục II.13); chỉ IP có trong Network Access mới "
                                           "kết nối được; PC mất Internet thì backend không đọc / ghi được dữ liệu (RT-19)."),
    ("Thanh toán chỉ ở môi trường sandbox", "Bản demo dùng tài khoản merchant test của VNPay và MoMo, không thu tiền thật; giá gói do Admin đặt (C11)."),
    ("Vòng tay là sản phẩm tự chế", "Nhịp tim và SpO2 từ MAX30102 đeo cổ tay chỉ là chỉ số tham khảo (SpO2 chỉ hiển thị, không cảnh báo), "
                                    "có thể nhiễu khi cử động (RT-14); phát hiện ngã bằng gia tốc kế MPU6050 theo ngưỡng CFG-17 có thể báo nhầm "
                                    "(nhân viên đóng \"Không cần xử lý\") hoặc bỏ sót (CR-05); thời lượng pin "
                                    "3–5 ngày là ước lượng, đo lại sau khi thêm MPU6050 (RT-13). ElderCare không chẩn đoán bệnh và không thay thế 115."),
    ("Hãng điện thoại có thể chặn chạy nền", "Máy NCT có thể ngừng gửi nhịp tim khi tắt màn hình (RT-08, RT-12); phải cấp đủ quyền ở màn Kiểm tra "
                                             "quyền (E02). CMS hiện \"Mất kết nối\" khi máy NCT / vòng tay im quá 2 phút."),
    ("Không có OTP", "Đăng ký chỉ bằng SĐT + mật khẩu; quên mật khẩu thì gọi số hỗ trợ để Admin đặt lại (RT-09, CFG-16)."),
    ("Ảnh / clip và tệp y tế lưu trên Cloudinary", "Dịch vụ bên thứ ba, chế độ authenticated, URL tải có chữ ký 1 giờ (RT-10); gói miễn phí "
                                                   "25 credit/tháng đủ cho demo (RT-11)."),
    ("Xem trực tiếp có độ trễ", "HLS trễ khoảng 3–6 giây, mỗi phiên tối đa 5 phút (CFG-11); Tailscale Funnel giới hạn băng thông khi nhiều người xem (RT-06)."),
    ("Không ngã qua điện thoại, không \"Tôi ổn\"", "Phát hiện sự cố từ camera + AI, vòng tay (nhịp tim, ngã, nút SOS — Advanced) và SOS trên điện thoại; "
                                                  "ngã do vòng tay báo tạo sự cố ngay, không cho hủy (CR-05); bản CR-03 bỏ đếm ngược \"Tôi ổn\" "
                                                  "và phát hiện ngã bằng gia tốc kế điện thoại (D-41)."),
    ("Nhân viên hiện trường cập nhật thủ công", "Không định vị theo thời gian thực; nhân viên tự bấm \"Bắt đầu xử lý\" và \"Hoàn tất\" trên app. "
                                                "Nhân viên hiện trường bị khóa khi đang có nhiệm vụ thì nhiệm vụ giữ nguyên để nhân viên theo dõi hủy."),
]


def part1(doc):
    K.H(doc, "I. Deliverable Package", 1)
    note(doc, "Ghi chú phát hành: tại thời điểm lập tài liệu (07/12/2026) bộ đặc tả v2.1.1 (đổi phạm vi CR-03) CR-04 (CSDL trên "
              "MongoDB Atlas) và CR-05 (vòng tay thêm SpO2, nút SOS, phát hiện ngã) đã được duyệt; backend đang được lập trình, các bản build chưa có. Bảng dưới là bộ bàn giao dự kiến của bản phát hành v2.1; "
              "các tệp build (.apk, bản build CMS, firmware vòng tay, mã nguồn) sẽ được đóng gói khi phát hành.")
    rows = [
        [f"{GC}_seed.js", "Script khởi tạo CSDL (backend/scripts/seed.js): tạo collection time-series heart_rate_readings, 14 collection và chỉ mục "
                          "(unique, unique một phần, TTL 30 ngày), tài khoản Admin đầu tiên, gói Basic / Advanced mẫu, vòng tay mẫu EC-0001…"],
        [f"{GC}_RDS_Document.docx", "Final RDS (Requirement & Design Specification) – bản hiện tại: ElderCare2_RDS_Document.docx (Version 2.3)"],
        [f"{GC}_SDS_Document.docx", "Final SDS (Software Design Specification) – bản hiện tại: ElderCare3_SDS_Document.docx (v2.3)"],
        [f"{GC}_Project_Tracking.xlsx", "Final Product Backlog / theo dõi tiến độ: 41 màn hình + chức năng không UI, 4 iteration"],
        [f"{GC}_Issues_Report.xlsx", "Danh sách issue (task, change request CR-01..CR-05, rủi ro) cuối cùng trong quá trình thực hiện dự án"],
        [f"{GC}_AI_Usage_Report.xlsx", "Báo cáo sử dụng công cụ AI trong quá trình làm dự án"],
        [f"{GC}_Final_Release_Document.docx", "Tài liệu này: danh mục bàn giao, hướng dẫn cài đặt, hướng dẫn sử dụng"],
        [f"{GC}_eldercare_v2.1.apk", "App ElderCare – một APK ba chế độ: Chế độ NCT (máy NCT, không đăng nhập), Chế độ người thân và Chế độ "
                                     "nhân viên hiện trường (đăng nhập). Android 8.0+ (minSdk 26, targetSdk 36). Trạng thái: chưa build"],
        [f"{GC}_cms_dist_v2.1.zip", "Bản build Web CMS (React 19 + Vite 8 + Ant Design 5, file tĩnh do backend Express phục vụ) cho 2 vai trò "
                                    "Admin, Nhân viên theo dõi. Trạng thái: chưa build"],
        [f"{GC}_band_firmware_v2.1.zip", "Firmware vòng tay ElderCare (sketch Arduino firmware/band, tệp UF2 đã build, README khóa version lõi "
                                         "Adafruit nRF52, thư viện MAX3010x và MPU6050). Trạng thái: chưa build"],
        [f"{GC}_deploy_v2.1.zip", "Thư mục deploy/: docker-compose.yml (3 service backend, ai, mediamtx — CSDL ở MongoDB Atlas), .env.example (tên biến, không "
                                  "chứa giá trị bí mật), mediamtx.yml"],
        [f"{GC}_source_v2.1.zip", "Mã nguồn monorepo: backend/ (Express 5 + JavaScript chia lớp), ai/ (Python), apps/mobile/ (Flutter, 1 app), "
                                  "cms/ (React + Vite), firmware/band/ (Arduino), deploy/, docs/. Trạng thái: chưa có (giai đoạn thiết kế)"],
    ]
    table(doc, ["No.", "File", "Notes"], [[str(i)] + r for i, r in enumerate(rows, 1)], widths_cm=[1.2, 6.3, 8.5])
    K.P(doc, f"{GC} là mã nhóm & mã dự án (ví dụ G1-ElderCare cho nhóm G1); mã nhóm sẽ được điền khi phát hành.")
    K.P(doc, "Other related deliverables:")
    K.bullets(doc, ["Tagged source codes: <<git tag link>>", "Demonstration video: <<YouTube link>>"])
    K.P(doc, "Tính năng của bản phát hành v2.1 theo gói (gói tính theo từng hồ sơ người cao tuổi; cả hai gói đều trả phí):")
    Y, N = "✔", "—"
    table(doc, ["Tính năng", "Chưa có gói", "Basic", "Advanced"], [
        ["Hồ sơ NCT, gắn máy NCT bằng QR, hồ sơ y tế, camera và xem trực tiếp (người thân)", Y, Y, Y],
        ["Phát hiện ngã bằng camera IP + AI → sự cố tới trung tâm theo dõi", N, Y, Y],
        ["Nút SOS (giữ 3 giây) kèm vị trí GPS", "Chỉ báo người thân (SOS_NO_PLAN)", "Tạo sự cố cho trung tâm", "Tạo sự cố cho trung tâm"],
        ["Người thân phản hồi sự cố (Tôi tự xử lý được / Cần trung tâm hỗ trợ)", N, Y, Y],
        ["Trung tâm điều nhân viên hiện trường, gọi xe ngoài, theo dõi tiến trình", N, Y, Y],
        ["Vòng tay ElderCare: nhịp tim gần thời gian thực + SpO2 tham khảo, biểu đồ, cảnh báo nhịp tim bất thường", N, N, Y],
        ["Vòng tay ElderCare: nút SOS trên vòng (giữ 3 giây), phát hiện ngã → sự cố tới trung tâm", N, N, Y],
        ["Lịch sử sự cố, thông báo trong app", Y, Y, Y],
    ], widths_cm=[7.0, 3.0, 3.0, 3.0])
    K.P(doc, "Gói mua trong app qua VNPay hoặc MoMo theo các gói Admin định nghĩa (loại, thời hạn, giá); gói chỉ được kích hoạt khi hệ "
             "thống nhận IPN hợp lệ (đúng chữ ký, đúng số tiền). Đang có gói thì chỉ gia hạn cùng loại, ngày bắt đầu nối tiếp ngày hết hạn "
             "(QT-04). Hết hạn thì NCT về trạng thái chưa có gói, dữ liệu được giữ nguyên.")
    K.P(doc, "**Known Issues** (giới hạn đã biết của bản phát hành v2.1):")
    table(doc, ["#", "Vấn đề", "Ảnh hưởng / cách xử lý"],
          [[str(i), a, b] for i, (a, b) in enumerate(KNOWN, 1)], widths_cm=[0.8, 4.7, 10.5])


def part2(doc):
    K.H(doc, "II. Installation Guides", 1)
    K.P(doc, "Backend, dịch vụ AI và MediaMTX chạy trên một PC Windows có GPU RTX 5060 Ti 16GB, đặt cùng mạng LAN với camera, đóng gói bằng "
             "Docker Compose (3 container) và ra Internet qua Tailscale Funnel (HTTPS cổng 443: API, Socket.IO, Web CMS, IPN thanh "
             "toán, HLS). App ElderCare và Web CMS kết nối tới backend qua địa chỉ Funnel; vòng tay chỉ nói chuyện Bluetooth LE với "
             "điện thoại của người cao tuổi. CSDL nằm trên MongoDB Atlas (cluster M0, CR-04). Ảnh / clip sự cố và tệp hồ sơ y tế lưu trên Cloudinary, push qua Firebase Cloud Messaging. "
             "Tên biến môi trường, tên lệnh dưới đây theo thiết kế (techstack v2.2, HLD v2.2, LLD v2.1); đối chiếu lại với README và "
             ".env.example trong bản phát hành.")

    K.H(doc, "1. Yêu cầu phần cứng & phần mềm", 2)
    table(doc, ["Thành phần", "Yêu cầu"], [
        ["Máy chủ (PC)", "PC Windows 64-bit hỗ trợ WSL2, GPU NVIDIA RTX 5060 Ti 16GB (driver hỗ trợ CUDA 12.8), nối mạng LAN cùng camera và có Internet ổn định "
                         "(backend kết nối CSDL trên Atlas)"],
        ["Docker", "Docker Desktop (WSL2 + NVIDIA GPU) bản hiện hành, Docker Compose v2"],
        ["Tailscale", "Tailscale cho Windows bản hiện hành; tailnet được bật tính năng Funnel"],
        ["Camera", "Camera IP hỗ trợ RTSP trong LAN; không đặt trong phòng tắm / nhà vệ sinh"],
        ["Vòng tay ElderCare (Advanced)", "nRF52840 SuperMini + MAX30102 + pin LiPo 3.7 V 250–300 mAh có mạch bảo vệ; sạc qua cổng USB-C của board"],
        ["Điện thoại", "Android 8.0 trở lên (minSdk 26), có Bluetooth LE và camera (quét QR). Máy người cao tuổi bật định vị để gửi vị trí khi SOS"],
        ["Trình duyệt CMS", "Chrome hoặc Edge bản mới, màn hình rộng ≥ 1366 px"],
        ["Dịch vụ ngoài", "Tài khoản MongoDB Atlas (cluster M0 miễn phí); tài khoản Cloudinary (gói miễn phí); một project Firebase (google-services.json cho app, service account JSON cho "
                          "backend); tài khoản merchant sandbox VNPay và tài khoản test MoMo"],
        ["Máy build", "Git; Flutter 3.50.x stable + Android SDK; Node.js 24.x LTS + npm (CMS); Python 3.12 (chỉ khi chạy dịch vụ ai ngoài "
                      "Docker); Arduino IDE 2.3.x + lõi Adafruit nRF52 (firmware vòng tay)"],
    ], widths_cm=[3.8, 12.2])
    K.P(doc, "Phiên bản thành phần trong các container và CSDL:")
    table(doc, ["Container", "Công nghệ / phiên bản", "Vai trò"], [
        ["backend", "Node.js 24.x LTS, JavaScript (CommonJS), Express 5, Mongoose 8, Socket.IO 4.8, firebase-admin 13, cloudinary 2",
         "REST API cổng 3000 (app + CMS + IPN, Swagger /api/docs), /internal cổng 3001 (chỉ mạng Docker), Socket.IO /cms, deviceMonitor 60 s, "
         "phục vụ file tĩnh CMS"],
        ["(ngoài PC) MongoDB Atlas", "MongoDB 8.0, cluster M0, replica set có sẵn", "CSDL 14 collection (transaction, TTL, time-series nhịp tim)"],
        ["ai", "Python 3.12, PyTorch 2.9 cu128, YOLO26-pose (Ultralytics), OpenCV 4", "Đọc RTSP, phát hiện ngã, gửi ảnh + clip 10 giây"],
        ["mediamtx", "MediaMTX 1.x", "Chuyển RTSP → HLS khi người thân hoặc nhân viên theo dõi xem trực tiếp"],
        ["(CMS, build vào backend)", "React 19, Vite 8, Ant Design 5, React Router 7, TanStack Query 5, socket.io-client 4.8, hls.js 1.x",
         "Web CMS 2 vai trò"],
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
        ["MONGO_URI", "Chuỗi kết nối MongoDB Atlas, có tên database eldercare (vd mongodb+srv://<user>:<mật khẩu>@<cluster>.mongodb.net/"
                      "eldercare?retryWrites=true&w=majority) – bí mật"],
        ["JWT_SECRET", "Khóa ký JWT một token cho mọi vai trò (app 30 ngày, CMS 12 giờ – CFG-13), token tạm TOTP 5 phút và token xem trực tiếp – bí mật"],
        ["FIELD_ENC_KEY", "Khóa AES-256-GCM 32 byte mã hóa rtspUrl, nội dung hồ sơ y tế, totpSecret – bí mật, không được mất"],
        ["AI_SERVICE_TOKEN", "Token dịch vụ cho /internal/* (header X-Service-Token) giữa ai và backend – bí mật"],
        ["CLOUDINARY_URL", "cloudinary://<api_key>:<api_secret>@<cloud_name> – bí mật"],
        ["FIREBASE_SERVICE_ACCOUNT", "Đường dẫn (trong container) tới tệp service account Firebase (FCM HTTP v1)"],
        ["PUBLIC_URL", f"Địa chỉ Funnel công khai, vd {HOST} (sinh link HLS, return URL / IPN URL cho cổng thanh toán)"],
        ["MEDIAMTX_API", "Địa chỉ Control API của MediaMTX trong mạng Docker, vd http://mediamtx:9997"],
        ["VNP_TMN_CODE, VNP_HASH_SECRET", "Mã website và khóa ký HMAC-SHA512 của tài khoản sandbox VNPay – bí mật"],
        ["MOMO_PARTNER_CODE, MOMO_ACCESS_KEY, MOMO_SECRET_KEY", "Thông tin tài khoản test MoMo, khóa ký HMAC-SHA256 – bí mật"],
        ["TZ", "Asia/Ho_Chi_Minh"],
    ], widths_cm=[5.5, 10.5])

    K.H(doc, "4. Chuẩn bị CSDL trên MongoDB Atlas và khởi tạo dữ liệu", 2)
    K.P(doc, "CSDL dùng MongoDB Atlas (CR-04). Cluster Atlas có sẵn replica set nên dùng được transaction (IPN → kích hoạt gói, điều "
             "nhân viên hiện trường) mà không phải khởi tạo gì thêm. Làm một lần trên trang cloud.mongodb.com:")
    steps(doc, [
        "Database → Clusters → Create: chọn M0 (Free), MongoDB 8.0.",
        "Security → Database Access → Add New Database User: kiểu Password, tên ví dụ eldercare_app, quyền \"Read and write to any database\".",
        "Security → Network Access → Add IP Address: thêm IP công khai của PC chạy hệ thống (và máy của thành viên cần truy cập).",
        "Cluster → Connect → Drivers: sao chép chuỗi kết nối, thay <db_username>, <db_password>, thêm /eldercare trước dấu ? rồi ghi vào MONGO_URI (mục 3).",
    ])
    code(doc, """
cd deploy
docker compose run --rm backend node scripts/seed.js""")
    K.bullets(doc, [
        "seed.js tạo collection time-series heart_rate_readings (TTL 30 ngày – CFG-08), chỉ mục của 14 collection, tài khoản Admin đầu tiên "
        "(in mật khẩu tạm một lần), gói Basic / Advanced mẫu và vòng tay mẫu; chạy lại không tạo trùng dữ liệu.",
        "Admin mất thiết bị xác thực: docker compose exec backend node scripts/reset-totp.js <SĐT> để thiết lập lại TOTP ở lần đăng nhập kế.",
    ])

    K.H(doc, "5. Khởi động toàn bộ hệ thống", 2)
    code(doc, """
docker compose build
docker compose up -d
docker compose ps""")
    K.bullets(doc, [
        "Ba service backend, ai, mediamtx ở trạng thái running/healthy (healthcheck GET /health); restart: unless-stopped nên tự chạy lại khi PC khởi động.",
        "Cổng 3000 (backend) và 8888 (HLS của mediamtx) chỉ mở trên 127.0.0.1 cho Tailscale; cổng 3001 (/internal/*) và API điều khiển MediaMTX không mở ra ngoài. CSDL Atlas chỉ nhận kết nối TLS từ IP trong Network Access.",
        "Kiểm tra GPU trong container ai: docker compose exec ai nvidia-smi (phải thấy RTX 5060 Ti). Nếu GPU trong WSL2 lỗi driver, "
        "chạy dự phòng thư mục ai/ bằng venv Python 3.12 trực tiếp trên Windows (RT-07).",
    ])

    K.H(doc, "6. Cấu hình camera RTSP và MediaMTX", 2)
    K.P(doc, "Các mục chính trong deploy/mediamtx.yml. Backend khai path cam_<id> cho từng camera qua Control API; xem trực tiếp chỉ mở "
             "khi backend cấp token 5 phút cho người thân của NCT hoặc nhân viên theo dõi được giao:")
    code(doc, """
api: yes
apiAddress: :9997                 # chỉ trong mạng Docker, không publish cổng
hls: yes
hlsAddress: :8888
authMethod: http
authHTTPAddress: http://backend:3001/internal/live-auth
authHTTPExclude:
  - action: api""")
    steps(doc, [
        "Đặt camera cùng LAN với PC, bật RTSP trên camera, ghi lại địa chỉ RTSP (IP + cổng 554 + đường dẫn), tên đăng nhập, mật khẩu.",
        "Kiểm tra từ PC: ffprobe -rtsp_transport tcp \"rtsp://<user>:<mật khẩu>@<ip>:554/<đường dẫn>\" (hoặc mở bằng VLC).",
        "Thêm camera từ app ở Chế độ người thân (F10 → \"+\" → F11): nhập tên, vị trí phòng, địa chỉ RTSP → \"Lưu\". Backend lưu địa chỉ "
        "đã mã hóa và không trả ra API; dịch vụ ai lấy lại danh sách camera mỗi 60 giây.",
        "Trên màn Camera (F10), camera chuyển \"Đang hoạt động\" là hoàn tất (chỉ phân tích khi NCT có gói còn hiệu lực).",
    ])

    K.H(doc, "7. Mở truy cập Internet qua Tailscale Funnel", 2)
    code(doc, """
tailscale up
tailscale funnel --bg 3000
tailscale funnel --bg --set-path /live http://127.0.0.1:8888
tailscale funnel status""")
    K.bullets(doc, [
        f"Đường dẫn / chuyển tới backend:3000 (API /api/v1, Socket.IO, Web CMS, IPN), /live/ chuyển tới mediamtx:8888. Địa chỉ công khai có dạng {HOST}.",
        "Funnel chỉ mở cổng 443 (HTTPS, chứng chỉ do Tailscale cấp); không cần mở cổng router. Tên miền *.ts.net cố định nên dùng được làm IPN URL.",
        "Cập nhật PUBLIC_URL trong .env theo địa chỉ này rồi chạy lại docker compose up -d backend.",
    ])

    K.H(doc, "8. Cấu hình cổng thanh toán sandbox (VNPay, MoMo)", 2)
    steps(doc, [
        "Đăng ký tài khoản merchant sandbox VNPay; lấy mã website (TmnCode) và khóa bí mật (HashSecret) điền vào VNP_TMN_CODE, VNP_HASH_SECRET.",
        f"Trong trang quản lý merchant sandbox của VNPay, khai IPN URL: {HOST}/api/v1/payments/vnpay/ipn. Return URL "
        f"{HOST}/api/v1/payments/return do backend gửi kèm từng đơn.",
        "Đăng ký tài khoản test MoMo (API v2, captureWallet); điền MOMO_PARTNER_CODE, MOMO_ACCESS_KEY, MOMO_SECRET_KEY. ipnUrl "
        f"({HOST}/api/v1/payments/momo/ipn) và redirectUrl được backend gửi theo từng đơn.",
        "Chạy lại docker compose up -d backend. Thử mua một gói trên app (F15 → F16) bằng thông tin thanh toán thử nghiệm của cổng; F17 "
        "phải hiện \"Đăng ký thành công\" và NCT xuất hiện ở tab \"Chưa phân công\" của CMS (C13).",
    ])
    K.bullets(doc, [
        "Gói chỉ được kích hoạt khi backend nhận IPN hợp lệ (đúng chữ ký, đúng số tiền); trang return chỉ hiện \"Quay lại ứng dụng\".",
        "IPN lặp lại được xử lý idempotent (không cộng hạn lần hai). Đơn chờ quá 15 phút (CFG-09) hiển thị \"hết hạn\"; người thân tạo đơn mới.",
    ])

    K.H(doc, "9. Build và cài đặt app ElderCare (Android)", 2)
    K.bullets(doc, [
        "Đặt google-services.json của Firebase vào apps/mobile/android/app/ (tệp này không chứa bí mật).",
        "Một app duy nhất apps/mobile/ cho cả ba chế độ; build với địa chỉ backend:",
    ])
    code(doc, f"""
cd apps/mobile
flutter pub get
flutter build apk --release --dart-define=API_BASE_URL={HOST}/api/v1""")
    K.bullets(doc, [
        "Tệp kết quả: apps/mobile/build/app/outputs/flutter-apk/app-release.apk → đổi tên theo bảng mục I.",
        "Cài đặt: adb install -r <tệp>.apk, hoặc chép tệp vào điện thoại và cho phép cài ứng dụng từ nguồn này.",
        "Cài **cùng một APK** lên điện thoại của người cao tuổi, người thân và nhân viên hiện trường. Máy chưa gắn mở app sẽ vào màn Gắn máy "
        "(E01) để quét QR; người thân / nhân viên hiện trường bấm \"Đăng nhập\" (F01) – app tự chọn chế độ theo vai trò.",
        "Trên máy NCT cấp đủ quyền ở màn Kiểm tra quyền (E02): Vị trí (SOS), Thông báo, Bluetooth (vòng tay), Bỏ tối ưu pin / chạy nền.",
    ])

    K.H(doc, "10. Nạp firmware vòng tay ElderCare (Advanced)", 2)
    steps(doc, [
        "Lắp vòng: MAX30102 (0x57) và MPU6050 GY-521 (0x68) nối chung I2C với board nRF52840 SuperMini (nguồn 3.3 V từ board); "
        "nút bấm nối P0.22 với GND (dùng pull-up trong); pin LiPo nối B+/B− của board.",
        "Cài Arduino IDE 2.3.x, thêm lõi Adafruit nRF52 và thư viện SparkFun MAX3010x 1.1.x, thư viện MPU6050 theo version khóa trong firmware/band/README.",
        "Mở sketch firmware/band, đặt mã vòng (wearableCode, vd EC-0007) theo README, nạp qua cổng USB-C (bootloader UF2). In mã QR của mã "
        "vòng dán lên hộp.",
        "Kiểm tra bằng ứng dụng nRF Connect: tên quảng bá EC-<mã vòng>, dịch vụ Heart Rate 0x180D, Battery 0x180F và dịch vụ riêng "
        "ElderCare 4ec10001-… (wearableCode, wornState, spo2, sosButton, fallAlert).",
        "Admin nhập mã vòng vào kho trên CMS (C12 → \"Nhập vòng tay\"). Người thân của NCT có gói Advanced ghép vòng ở F13 (mục III.6).",
    ])

    K.H(doc, "11. Web CMS", 2)
    code(doc, """
cd cms
npm ci
npm run build          # kết quả dist/ được đóng vào image backend khi docker compose build""")
    K.bullets(doc, [
        f"Mở Chrome/Edge tới {HOST}, đăng nhập (C01) bằng SĐT + mật khẩu tạm của Admin do seed.js in ra, thiết lập TOTP bằng ứng dụng "
        "xác thực (C02), rồi đổi mật khẩu.",
        "Khai báo dữ liệu trước khi cho người dùng sử dụng: tài khoản nhân viên theo dõi và nhân viên hiện trường (C10), gói dịch vụ và "
        "giá (C11), kho vòng tay (C12). Hằng số nghiệp vụ CFG-01..15 nằm trong backend/src/config/constants.js (không có màn cấu hình); "
        "SĐT hỗ trợ CFG-16 là hằng số trong app và CMS.",
    ])

    K.H(doc, "12. Kiểm tra sau cài đặt", 2)
    table(doc, ["#", "Kiểm tra", "Kết quả mong đợi"], [
        ["1", "docker compose ps", "3 service running/healthy"],
        ["2", f"Mở {HOST}/health và {HOST}/api/docs", "Phản hồi OK (backend + kết nối Atlas); trang Swagger liệt kê endpoint"],
        ["3", "docker compose logs -f ai", "Đọc được luồng của từng camera, không lỗi CUDA"],
        ["4", "Người thân: F06 → \"Gắn máy người cao tuổi\" (F07), máy NCT quét QR (E01)", "F07 báo \"Đã gắn máy\"; máy NCT vào E02 → E03"],
        ["5", "Gói dịch vụ → mua gói bằng sandbox VNPay và MoMo", "F17 \"Đăng ký thành công\"; NCT hiện ở C13 tab \"Chưa phân công\""],
        ["6", "Camera → \"Xem trực tiếp\" (F12)", "Phát hình (trễ khoảng 3–6 giây), tối đa 5 phút/lần"],
        ["7", "Máy NCT: giữ nút SOS 3 giây (E03)", "E04 \"Đã gửi. Trung tâm ElderCare đang xem\"; C06 hiện sự cố trong ≤ 5 giây kèm âm báo; người thân nhận push"],
        ["8", "Advanced: ghép vòng (F13), đeo vòng", "F14 và C04 hiện nhịp tim + SpO2 tham khảo, cập nhật mỗi 10 giây"],
        ["9", "NV hiện trường bật Rảnh (R01); NV theo dõi \"Xử lý\" → \"Điều nhân viên hiện trường\" (C07)", "R01 nhận nhiệm vụ; R02 \"Bắt đầu xử lý\" → \"Hoàn tất\" đóng sự cố"],
        ["10", "Advanced, đeo vòng: thả vòng rơi xuống đệm rồi để yên (CFG-17)", "E04 đọc \"Phát hiện ngã — đã báo trung tâm\"; C06 có sự cố nguồn \"Ngã (vòng tay)\" trong ≤ 15 giây"],
    ], widths_cm=[0.8, 8, 7.2])

    K.H(doc, "13. Sao lưu và vận hành", 2)
    K.bullets(doc, [
        "Sao lưu CSDL hằng ngày bằng Windows Task Scheduler chạy lệnh dưới (Atlas M0 không tự sao lưu; lệnh dùng image mongo:8.0 "
        "chỉ để chạy mongodump, tệp lưu ở D:/backup trên PC), giữ 7 bản gần nhất; cất riêng FIELD_ENC_KEY (mất khóa là mất RTSP, hồ sơ y tế, TOTP). Media nằm trên Cloudinary.",
        "Log JSON của backend (pino, đã che SĐT, mật khẩu, rtspUrl, nội dung hồ sơ y tế) xem bằng docker compose logs.",
        "Backend, AI, MediaMTX chạy trên 1 PC – nên đặt BIOS tự bật khi có điện (xem Known Issues ở mục I).",
    ])
    code(doc, 'docker run --rm -v D:/backup:/backup mongo:8.0 mongodump --uri "<<MONGO_URI>>" --gzip --archive=/backup/eldercare_<<yyyyMMdd>>.gz')


WF = [  # (tiêu đề, mục đích, [(loại, nội dung)])
    ("Đăng ký, tạo hồ sơ người cao tuổi và gắn máy NCT bằng QR",
     "Người thân đăng ký tài khoản, tạo hồ sơ người cao tuổi rồi gắn điện thoại của NCT bằng mã QR để máy NCT gửi SOS và nhịp tim "
     "(UC-01, UC-02, UC-10, UC-12).",
     [("s", ["Cài app ElderCare lên máy của bạn, mở app → \"Đăng nhập\" → \"Đăng ký\" (F02): nhập họ tên, ngày sinh, SĐT, mật khẩu, tick "
             "đồng ý điều khoản → \"Đăng ký\". Lần sau đăng nhập bằng SĐT + mật khẩu (F01).",
             "Trang chủ (F04) bấm \"Thêm người cao tuổi\" (F05): nhập họ tên, ngày sinh, giới tính, địa chỉ (dùng khi cứu hộ), SĐT, ghi chú → "
             "\"Lưu\" → mở Trang NCT (F06).",
             "Trên F06 bấm \"Gắn máy người cao tuổi\" (F07): màn hiện mã QR có hạn 5 phút (CFG-01) và tự chờ máy NCT quét."]),
      ("i", ["F02", "F04", "F05", "F06"]),
      ("s", ["Cài app ElderCare lên điện thoại của NCT và mở app: màn Gắn máy (E01) mở camera – đưa vào mã QR trên máy người thân.",
             "Gắn thành công: máy người thân báo \"Đã gắn máy\"; máy NCT chuyển sang Kiểm tra quyền (E02) – bấm \"Cho phép\" cho Vị trí, "
             "Thông báo, Bluetooth, Bỏ tối ưu pin → \"Xong\" → Màn hình chính (E03)."]),
      ("i", ["F07", "E01", "E02", "E03"]),
      ("n", "Mã hết hạn hoặc đã dùng (PAIR_CODE_INVALID): máy NCT báo bằng chữ to và giọng nói; người thân bấm \"Tạo mã mới\". Gắn một máy "
            "mới cho cùng NCT thì máy cũ tự về màn E01 ở lần kết nối kế. Gỡ máy: F06 → \"Gỡ máy\".")]),
    ("Hồ sơ y tế",
     "Người thân ghi bệnh nền, tiền sử, dị ứng, thuốc đang dùng (kèm ảnh / PDF) để trung tâm và nhân viên hiện trường xử lý sự cố chính "
     "xác hơn (UC-11).",
     [("s", ["F06 → \"Hồ sơ y tế\" (F08): các mục nhóm theo loại, mới trước.",
             "Bấm \"+\" (F09): chọn loại, nhập nội dung, ngày ghi nhận, đính kèm ảnh chụp hoặc tệp PDF ≤ 5 MB → \"Lưu\". Chạm một mục để sửa / xóa.",
             "Nội dung được mã hóa khi lưu; tệp chỉ mở được qua liên kết có hạn 1 giờ. Nhân viên theo dõi thấy hồ sơ y tế ở C05, C07; nhân "
             "viên hiện trường chỉ thấy dị ứng và bệnh nền của nhiệm vụ đang chạy; Admin không xem được."]),
      ("i", ["F08", "F09"])]),
    ("Thêm camera và xem trực tiếp",
     "Người thân khai báo camera IP để AI phát hiện ngã (khi có gói) và xem hình trực tiếp khi cần (UC-13, UC-41).",
     [("s", ["F06 → \"Camera\" (F10) → \"+\" (F11): nhập tên, vị trí phòng, địa chỉ RTSP (vd rtsp://user:pass@192.168.1.10:554/stream1), "
             "bật \"Giám sát\" → \"Lưu\". Mỗi NCT tối đa 4 camera (CFG-14).",
             "Trong vòng 60 giây camera chuyển \"Đang hoạt động\" trên F10; tắt công tắc \"Giám sát\" ở F11 khi không muốn AI phân tích.",
             "Xem trực tiếp: F10 → \"Xem trực tiếp\" (F12); mỗi lần xem tối đa 5 phút (CFG-11), hết giờ bấm \"Xem tiếp\"."]),
      ("i", ["F10", "F11", "F12"]),
      ("n", "Đủ 4 camera (CAMERA_LIMIT): hộp thoại báo giới hạn. Camera mất kết nối (LIVE_NOT_AVAILABLE): khối lỗi + \"Thử lại\"; người thân "
            "nhận thông báo \"Một thiết bị đã mất kết nối\".")]),
    ("Đăng ký gói Basic / Advanced qua VNPay / MoMo",
     "Người thân chọn và thanh toán gói cho một NCT; gói còn hiệu lực mới có trung tâm theo dõi, AI phân tích camera và (Advanced) "
     "nhịp tim (UC-20, UC-21, UC-22).",
     [("s", ["F06 → \"Gói dịch vụ\" (F15): xem gói hiện tại và số ngày còn lại, bảng so sánh Basic / Advanced, các gói đang bán, lịch sử đăng ký.",
             "Bấm \"Chọn\" một gói (F16): xem ngày bắt đầu → kết thúc (đang có gói cùng loại thì nối tiếp ngày hết hạn), tick 2 ô đồng ý "
             "(điều khoản; cho nhân viên trung tâm xem camera khi xử lý sự cố), chọn VNPay hoặc MoMo → \"Thanh toán {số tiền}\".",
             "Hoàn tất trên trang của cổng rồi quay lại app: F17 chờ xác nhận tối đa 60 giây → \"Đăng ký thành công — {gói} hiệu lực đến dd/MM/yyyy\"."]),
      ("i", ["F15", "F16", "F17"]),
      ("n", "Đang có gói khác loại (SUBSCRIPTION_TIER_CONFLICT): chỉ gia hạn được cùng loại. Thanh toán thất bại / hết hạn: \"Thử lại\". Sau 60 "
            "giây chưa có kết quả: app sẽ gửi thông báo \"Gói dịch vụ đã được kích hoạt\" khi cổng xác nhận.")]),
    ("Ghép vòng tay và theo dõi nhịp tim (Advanced)",
     "Với gói Advanced, người thân ghép vòng tay ElderCare cho NCT; máy NCT tự kết nối vòng và gửi nhịp tim mỗi 10 giây. Nhịp tim dưới "
     "45 hoặc trên 130 lần/phút liên tục 2 phút tạo sự cố cho trung tâm (UC-14, UC-31, UC-42).",
     [("s", ["F06 → \"Vòng tay\" (F13) → \"Quét mã vòng\" (QR trên hộp) hoặc \"Nhập mã\" (vd EC-0007) → vòng được ghép cho NCT.",
             "Đeo vòng cho NCT, để điện thoại NCT gần vòng; trong khoảng 1 phút máy NCT tự kết nối, E03 hiện \"Vòng tay đang đo\".",
             "F06 → \"Nhịp tim\" (F14): số đo mới nhất (đỏ nếu ngoài ngưỡng) kèm \"SpO2 n % · tham khảo\" chữ nhỏ, biểu đồ 1 giờ / 24 giờ / 7 ngày có dải ngưỡng, số lần ngoài ngưỡng.",
             "F13 hiện trạng thái đeo, pin, lần cuối có dữ liệu; pin dưới 20 % (CFG-06) hoặc mất kết nối quá 2 phút người thân nhận thông báo. "
             "\"Gỡ vòng tay\" trả vòng về kho.",
             "Khi đeo vòng, NCT giữ nút trên vòng 3 giây cũng gửi SOS như nút trên E03; vòng phát hiện ngã thì máy NCT tự gửi cảnh báo, "
             "E04 đọc \"Phát hiện ngã — đã báo trung tâm\" và trung tâm nhận sự cố nguồn \"Ngã (vòng tay)\" (không hủy được; báo nhầm "
             "thì trung tâm gọi lại rồi đóng)."]),
      ("i", ["F13", "F14"]),
      ("n", "Mã sai, vòng đã được dùng hoặc NCT đã có vòng (WEARABLE_NOT_AVAILABLE): hộp thoại báo lỗi. Không có gói Advanced: mục Vòng tay "
            "và Nhịp tim bị khóa, kèm nút mua gói.")]),
    ("Gọi SOS khẩn cấp trên máy NCT",
     "NCT chủ động kêu cứu: giữ nút SOS 3 giây (CFG-12); máy gửi vị trí GPS và hiện trạng thái trợ giúp bằng chữ to + giọng nói (UC-32).",
     [("s", ["Trên Màn hình chính (E03), giữ nút SOS đỏ tới khi vòng tiến trình chạy đủ 3 giây (thả sớm thì không gửi).",
             "Màn Trạng thái trợ giúp (E04) đọc to: \"Đã gửi. Trung tâm ElderCare đang xem.\" (có gói) hoặc \"Đã báo người thân.\" (chưa có gói).",
             "Khi trung tâm điều người, E04 đổi thành \"Người hỗ trợ đang đến\"; sự cố đóng thì máy tự về E03."]),
      ("i", ["E03", "E04"]),
      ("n", "Mất mạng: E04 hiện \"Đang gửi yêu cầu trợ giúp…\" và thử lại mỗi 10 giây. Chưa có gói: người thân nhận thông báo \"Người thân "
            "của bạn vừa bấm SOS\", không tạo sự cố cho trung tâm.")]),
    ("Người thân nhận sự cố và phản hồi",
     "Khi camera, nhịp tim hoặc SOS tạo sự cố, người thân nhận thông báo, cho trung tâm biết mình tự xử lý được hay cần hỗ trợ và theo "
     "dõi tiến trình (UC-45, UC-46, UC-55).",
     [("s", ["Chạm thông báo \"Có sự cố cần bạn xác nhận\" → Chi tiết sự cố (F19): nguồn, thời gian, ảnh / clip (camera), vị trí (SOS), nhịp "
             "tim lúc phát hiện, dòng thời gian xử lý.",
             "Thẻ phản hồi ở đầu màn: \"Cần trung tâm hỗ trợ\" để trung tâm tiếp tục, hoặc \"Tôi tự xử lý được\" (xác nhận) để đóng sự cố – nhiệm vụ "
             "cứu hộ đang chạy (nếu có) bị hủy. Đã chọn cần hỗ trợ vẫn có thể đổi sang tự xử lý.",
             "Theo dõi các bước: Nhân viên bắt đầu xử lý → Đã điều {nhân viên hiện trường} → Đang xử lý → Hoàn tất / Gọi xe ngoài / Đóng.",
             "Xem lại sự cố cũ ở F06 → \"Lịch sử sự cố\" (F18); mọi thông báo ở F20."]),
      ("i", ["F19", "F18", "F20"]),
      ("n", "Trung tâm không chờ câu trả lời của người thân mới điều người. Sự cố đã đóng khi bấm (INCIDENT_CLOSED): toast \"Sự cố đã đóng\" và tải lại.")]),
    ("Trung tâm theo dõi: cảnh báo và xử lý sự cố",
     "Nhân viên theo dõi giám sát các NCT được giao (và NCT chưa phân công), nhận cảnh báo realtime, xử lý sự cố: điều nhân viên hiện "
     "trường, ghi nhận gọi xe ngoài hoặc đóng (UC-40, UC-43, UC-44).",
     [("s", ["Đăng nhập Web CMS (C01) bằng SĐT + mật khẩu → Bảng theo dõi NCT (C04): gói, nhịp tim, camera, vòng tay, máy NCT, sự cố đang "
             "mở; dòng có sự cố lên đầu, nền đỏ nhạt. Chạm dòng → Chi tiết NCT (C05): hồ sơ y tế, camera trực tiếp, nhịp tim; nút \"Tạo sự cố\" "
             "khi phát hiện qua camera / cuộc gọi.",
             "Sự cố mới bật thông báo nổi + âm báo lặp ở mọi màn; danh sách ở Cảnh báo đang mở (C06) kèm cột phản hồi của người thân → \"Mở\".",
             "Ở Xử lý sự cố (C07) bấm \"Xử lý\"; xem bằng chứng (ảnh / clip, bản đồ SOS, biểu đồ nhịp tim, camera trực tiếp) và hồ sơ y tế.",
             "Chọn một hướng: \"Điều nhân viên hiện trường\" (danh sách đang Rảnh), \"Ghi nhận gọi xe bên ngoài\" (115 / bệnh viện / khác) hoặc "
             "\"Đóng — không cần xử lý\". Khi đã điều người, trạng thái nhiệm vụ cập nhật realtime; \"Hủy nhiệm vụ\" cần nhập lý do.",
             "Tra cứu sự cố đã đóng ở Lịch sử sự cố (C08)."]),
      ("i", ["C04", "C06", "C07"]),
      ("n", "Người khác đã nhận xử lý (FORBIDDEN): thông báo và tải lại. Nhân viên hiện trường vừa được người khác điều (RESPONDER_NOT_AVAILABLE): "
            "tải lại danh sách. Còn nhiệm vụ đang chạy thì không gọi xe ngoài / đóng được (INCIDENT_HAS_ACTIVE_MISSION). Người thân tự xử lý: "
            "C07 chuyển chỉ đọc với banner \"Người thân đã tự xử lý lúc {giờ}\".")]),
    ("Nhân viên hiện trường: nhận và hoàn tất nhiệm vụ cứu hộ",
     "Nhân viên hiện trường dùng cùng app ElderCare, bật Rảnh để được điều đi, xem địa chỉ và thông tin y tế quan trọng, cập nhật "
     "Bắt đầu xử lý → Hoàn tất (UC-50, UC-51, UC-52, UC-53).",
     [("s", ["Đăng nhập (F01) bằng tài khoản Admin cấp → màn Nhiệm vụ (R01). Bật công tắc \"Rảnh\" khi sẵn sàng.",
             "Có nhiệm vụ: nhận thông báo \"Bạn có nhiệm vụ cứu hộ mới\", chạm thẻ nhiệm vụ → Chi tiết nhiệm vụ (R02): NCT, địa chỉ + \"Chỉ "
             "đường\", nút gọi NCT / nhân viên theo dõi, dị ứng và bệnh nền.",
             "Tới nơi bấm \"Bắt đầu xử lý\"; xong bấm \"Hoàn tất\" (ghi chú tùy chọn) → sự cố đóng \"Đã cứu hộ\", bạn tự về Rảnh.",
             "Xem các nhiệm vụ đã làm ở Lịch sử cứu hộ (R03)."]),
      ("i", ["R01", "R02", "R03"]),
      ("n", "Nhiệm vụ bị hủy (nhân viên theo dõi hủy hoặc người thân tự xử lý): hộp thoại \"Nhiệm vụ đã bị hủy: {lý do}\" → về R01. Đang có "
            "nhiệm vụ thì không chuyển sang Rảnh được (RESPONDER_HAS_ACTIVE_MISSION). Đăng xuất tự chuyển sang Bận.")]),
    ("Quản trị hệ thống trên Web CMS (Admin)",
     "Admin quản lý tài khoản người thân và nhân viên, gói dịch vụ, kho vòng tay, phân công NCT cho nhân viên theo dõi và xem thống "
     "kê. Admin không xem camera, nhịp tim, hồ sơ y tế (UC-02, UC-03, UC-60 … UC-65).",
     [("s", ["Đăng nhập CMS (C01) bằng SĐT + mật khẩu → Xác thực TOTP (C02): lần đầu quét QR bằng ứng dụng xác thực, các lần sau nhập mã 6 số.",
             "Người dùng (C09): tìm người thân, xem danh sách NCT của họ; Khóa (nhập lý do) / Mở khóa / Đặt lại mật khẩu (mật khẩu tạm hiện một lần).",
             "Nhân viên (C10): \"Thêm nhân viên\" (vai trò Nhân viên theo dõi / Nhân viên hiện trường / Admin, họ tên, SĐT) → giao mật khẩu tạm; "
             "người dùng phải đổi mật khẩu ở lần đăng nhập đầu.",
             "Gói dịch vụ (C11): thêm / sửa gói (tên, loại Basic / Advanced, thời hạn, giá, đang bán) – sửa giá không ảnh hưởng đăng ký đã mua.",
             "Thiết bị (C12): \"Nhập vòng tay\", Đánh dấu hỏng / Thu hồi; tab Camera chỉ xem trạng thái.",
             "Phân công NCT (C13): tab \"Chưa phân công\" (NCT mới mua gói hoặc nhân viên phụ trách bị khóa) → chọn nhiều dòng → \"Giao cho…\" "
             "nhân viên theo dõi; sự cố đang mở chuyển theo.",
             "Báo cáo thống kê (C14): chọn khoảng thời gian, xem doanh thu, sự cố theo nguồn / kết quả, thời gian xử lý → \"Xuất CSV\"."]),
      ("i", ["C02", "C10", "C13", "C14"])]),
]


def part3(doc):
    K.H(doc, "III. User Manual", 1)
    K.H(doc, "1. Overview", 2)
    K.P(doc, "ElderCare theo dõi người cao tuổi (NCT) và xử lý sự cố: phát hiện ngã bằng camera IP + AI hoặc vòng tay, nhịp tim bất thường từ vòng tay "
             "ElderCare (gói Advanced) và nút SOS (trên điện thoại hoặc vòng tay); sự cố tới trung tâm theo dõi, người thân được báo và phản hồi, trung tâm điều nhân viên "
             "hiện trường tới nhà. ElderCare không chẩn đoán bệnh và không thay thế 115. Hệ thống gồm một ứng dụng Android ba chế độ và "
             "một trang quản trị web:")
    table(doc, ["Ứng dụng / chế độ", "Người dùng", "Chức năng chính"], [
        ["App ElderCare – Chế độ NCT (E01–E04)", "Người cao tuổi (không cần tài khoản)",
         "Gắn máy bằng QR, kiểm tra quyền, nút SOS lớn, trạng thái trợ giúp chữ to + giọng nói; dịch vụ nền kết nối vòng tay, gửi nhịp tim + SpO2, nhận nút SOS / cảnh báo ngã từ vòng"],
        ["App ElderCare – Chế độ người thân (F01–F20)", "Người thân (tự đăng ký)",
         "Hồ sơ NCT, gắn máy NCT, hồ sơ y tế, camera & xem trực tiếp, vòng tay & nhịp tim, gói dịch vụ & thanh toán, sự cố & phản hồi, thông báo"],
        ["App ElderCare – Chế độ nhân viên hiện trường (R01–R03)", "Nhân viên hiện trường (Admin tạo)",
         "Rảnh / Bận, nhận nhiệm vụ cứu hộ, chỉ đường, Bắt đầu xử lý → Hoàn tất, lịch sử cứu hộ"],
        ["Web CMS – Nhân viên theo dõi (C01, C03–C08)", "Nhân viên trung tâm (Admin tạo)",
         "Bảng theo dõi NCT, chi tiết NCT, cảnh báo realtime, xử lý sự cố, điều nhân viên hiện trường, lịch sử sự cố"],
        ["Web CMS – Admin (C01–C03, C09–C14)", "Quản trị viên",
         "Người dùng, nhân viên, gói dịch vụ, thiết bị, phân công NCT, báo cáo thống kê"],
    ], widths_cm=[4.2, 3.8, 8])
    K.P(doc, "Luồng nghiệp vụ tổng quát:")
    code(doc, """
[Người thân] Đăng ký -> Tạo hồ sơ NCT -> Gắn máy NCT bằng QR -> Hồ sơ y tế, camera
             -> Mua gói Basic / Advanced (VNPay / MoMo) -> [Admin] phân công NV theo dõi
1) Phát hiện: camera + AI (ngã) | vòng tay (nhịp tim, ngã, Advanced) | NCT giữ SOS 3 giây (điện thoại / vòng)
   - không có gói: SOS chỉ báo người thân
   - có gói: tạo / gộp sự cố -> CMS cảnh báo realtime + push người thân
2) Người thân: "Tôi tự xử lý được" (đóng sự cố) | "Cần trung tâm hỗ trợ"
3) NV theo dõi: Xử lý -> Điều NV hiện trường | Gọi xe ngoài | Đóng — không cần xử lý
4) NV hiện trường: Nhận nhiệm vụ -> Bắt đầu xử lý -> Hoàn tất -> sự cố đóng (Đã cứu hộ)
[Admin] CMS: người dùng, nhân viên, gói dịch vụ, kho vòng tay, phân công, thống kê""")
    K.P(doc, "Các mục 2–11 dưới đây hướng dẫn từng quy trình. Mã màn hình (E01–E04 Chế độ NCT, F01–F20 Chế độ người thân, R01–R03 Chế "
             "độ nhân viên hiện trường, C01–C14 Web CMS) và mã use case (UC-xx = FR-xx) khớp tài liệu FSD / RDS v2.1.")
    note(doc, "Lưu ý: hình minh họa là mockup thiết kế v2.1 (giai đoạn thiết kế, chưa có bản build); sẽ được thay bằng ảnh chụp ứng dụng thật khi phát hành.")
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
    add_footer(doc, "ElderCare-FRD_v2.3")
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
