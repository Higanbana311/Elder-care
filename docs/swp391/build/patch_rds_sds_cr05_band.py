"""CR-05 (2026-12-07, D-56..D-58): vòng tay gói Advanced thêm SpO2 (chỉ hiển thị), nút SOS trên vòng, phát hiện ngã bằng MPU6050
(FR-34, nguồn sự cố WEARABLE_FALL, CFG-17). Vá tại chỗ document.xml của RDS và SDS (không dựng lại — RDS đã đồng bộ tay với
Google Doc của nhóm), thay các hình đã vẽ lại, thêm dòng V2.3 ở Record of Changes, footer RDS v2.3, xuất PDF.
Hình vẽ lại trước bằng: sds_a_engine.render(MA, only=["device", "wearables"]) và build_rds_cr03_db_pkg.erd_1().
Bản trước: out/<tên>_before-cr05.docx. Chạy: python -I -X utf8 patch_rds_sds_cr05_band.py"""
import os, shutil, subprocess, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from docxpatch import Doc, W, ptext, _strip_ids
import copy
from PIL import Image

ROOT = "D:/duAnCaNhan/ElderCare/docs/swp391"
OUT = ROOT + "/out"
DIA = ROOT + "/diagrams"
SOFFICE = r"C:/Program Files/LibreOffice/program/soffice.exe"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"

# ảnh trong docx (tên media ở bản trước CR-05, đã đối chiếu bằng md5) → hình vẽ lại
IMAGES = {
    "rds": {"word/media/cr03_erd_cr03_1_account.png": "erd_cr03_1_account.png"},
    "sds": {"word/media/image8.png": "erd_cr03_1_account.png", "word/media/image17.png": "sds_cls_device.png",
            "word/media/image19.png": "sds_seq_device_2.png", "word/media/image25.png": "sds_cls_wearables.png",
            "word/media/image27.png": "sds_seq_wearables_2.png"},
}

FALL = "Ngã (vòng tay)"
GATT = ("dịch vụ riêng 4ec10001-1a2b-4c3d-9e8f-0c1d2e3f4a5b gồm wearableCode (4ec10002, read), wornState (4ec10003, notify), "
        "spo2 (4ec10004, read / notify, uint8, 0 = chưa đo), sosButton (4ec10005, notify 1 khi giữ nút CFG-12), "
        "fallAlert (4ec10006, notify 1 khi xác nhận ngã) — CR-05;")


def common(d):
    """Đoạn giống nhau ở RDS và SDS (package, database design)."""
    d.rep("kết nối BLE vòng tay, gửi nhịp tim theo lô, đệm khi mất mạng.",
          "kết nối BLE vòng tay, gửi nhịp tim + SpO2 theo lô, đệm khi mất mạng; nhận nút SOS / cảnh báo ngã từ vòng.")
    d.rep("Firmware vòng tay (nRF52840 + MAX30102, firmware/band): BLE GATT nhịp tim, pin, trạng thái đeo, mã vòng.",
          "Firmware vòng tay (nRF52840 + MAX30102 + MPU6050 + 1 nút, firmware/band): BLE GATT nhịp tim, SpO2, pin, trạng thái đeo, "
          "mã vòng, nút SOS, phát hiện ngã (CFG-17).")
    d.rep("Nhịp tim theo thời gian (collection time-series, tự xóa sau 30 ngày — CFG-08); chỉ lưu bản ghi đang đeo.",
          "Nhịp tim và SpO2 tham khảo (CR-05) theo thời gian (collection time-series, tự xóa sau 30 ngày — CFG-08); chỉ lưu bản ghi đang đeo.")
    d.rep("- Fields: time, meta.elderId, meta.wearableId, bpm", "- Fields: time, meta.elderId, meta.wearableId, bpm, spo2")
    d.rep("Sự cố của NCT từ camera, nhịp tim, SOS hoặc nhân viên tạo;", "Sự cố của NCT từ camera, nhịp tim, SOS, ngã vòng tay hoặc nhân viên tạo;")


def uc34(d):
    """Nhân bản khối đặc tả UC-32 thành UC-34, chèn trước mục 5."""
    blk = [_strip_ids(copy.deepcopy(e)) for e in d.block("4.3 UC-32_Gửi SOS kèm GPS", "4.4 UC-33_Trạng thái thiết bị")]
    anchor = d.find("5. Theo dõi & xử lý sự cố")
    assert anchor.getparent() is d.body
    for e in blk: anchor.addprevious(e)
    d.set_text(blk[0], "4.5 UC-34_Phát hiện ngã qua vòng tay")
    t1, t2 = [e for e in blk if e.tag == W + "tbl"]
    rows = t1.findall(W + "tr")
    vals = [
        [None, "UC-34_Phát hiện ngã qua vòng tay"],
        [None, "BA", None, "07/12/2026"],
        [None, "Vòng tay ElderCare (Wearable Device)", None, "Máy NCT (dịch vụ nền), Web CMS, FCM"],
        [None, "Vòng tay báo fallAlert qua BLE sau khi xác nhận ngã theo CFG-17."],
        [None, "Là hệ thống, tôi muốn vòng tay tự phát hiện NCT bị ngã, kể cả nơi không có camera, và báo trung tâm ngay kèm vị trí."],
        [None, "PRE-1. NCT có gói Advanced còn hiệu lực; vòng tay đã ghép (UC-14) và đang đeo; máy NCT đã gắn, dịch vụ nền đang chạy."],
        [None, "POST-1. Sự cố nguồn WEARABLE_FALL có vị trí (hoặc gộp, cập nhật vị trí — QT-05); CMS cảnh báo, người thân nhận INCIDENT_NEW."],
        [None, ["34.0 Phát hiện ngã qua vòng tay",
                "1. Firmware đọc gia tốc kế MPU6050 (tắt con quay): rơi tự do (< 0,4 g) → va chạm (> 2,5 g) trong 1 giây → nằm yên "
                "2 giây (|a| lệch 1 g ≤ 0,3 g) — CFG-17; chỉ xét khi vòng đang đeo.",
                "2. Vòng tay báo fallAlert (BLE notify) tới dịch vụ nền máy NCT.",
                "3. Máy NCT lấy vị trí GPS (chờ tối đa 10 giây; không có thì gửi không vị trí), gửi POST /device/sos {location, cause: \"FALL\"}.",
                f"4. Hệ thống tạo ngay sự cố nguồn WEARABLE_FALL — \"{FALL}\" (hoặc gộp — QT-05), báo CMS (UC-43) và người thân (UC-46).",
                "5. E04 hiển thị và đọc bằng giọng nói \"Phát hiện ngã — đã báo trung tâm\"."]],
        [None, ["34.1 Báo nhầm",
                "1. Không có đếm ngược hủy, không có \"Tôi ổn\" (D-58); nhân viên theo dõi gọi lại NCT rồi đóng sự cố với kết quả NO_ACTION (UC-44).",
                "34.2 Vòng chưa đeo", "1. Firmware không báo ngã khi wornState = chưa đeo; không gửi gì."]],
        [None, ["34.0.E1 Không có gói Advanced còn hiệu lực — PLAN_REQUIRED",
                "1. Hệ thống không tạo sự cố, không báo người thân; máy NCT bỏ cảnh báo, không mở E04 (QT-11).",
                "34.0.E2 Mất mạng", "1. App thử lại mỗi 10 giây tới khi gửi được; E04 hiện \"Đang gửi…\" (như UC-32)."]],
        [None, "High – Must Have"],
        [None, "Hiếm (khi NCT ngã)."],
        [None, "CFG-17, QT-05, QT-11, UC34-BR1"],
        [None, ["Màn hình: E03, E04, C06, C07, F19. Kênh: Vòng tay, App (Chế độ NCT), Hệ thống. Truy vết: FR-34, BRD BR-29.",
                "API: POST /device/sos (cause = FALL). BLE: fallAlert 4ec10006-1a2b-4c3d-9e8f-0c1d2e3f4a5b."]],
        [None, "Vòng tay tự chế có MPU6050 (GY-521, I2C 0x68, chung bus với MAX30102 0x57); NCT đã cấp quyền vị trí ở E02."],
    ]
    assert len(rows) == len(vals)
    for i, (tr, v) in enumerate(zip(rows, vals)):
        for c, x in zip(d.cells(tr), v):
            if x is not None: d.set_cell(c, x, tpl_idx=[0, 1, 0, 1] if i == 9 else None)
    d.set_row(t2.findall(W + "tr")[1], ["UC34-BR1", "Không hủy được",
              "Cảnh báo ngã từ vòng tay tạo sự cố ngay, không có cửa sổ hủy; vòng chỉ báo một lần cho mỗi lần ngã đã xác nhận và chỉ khi đang đeo."])


def rds(d):
    common(d)
    d.add_row("CR-04: CSDL chuyển sang MongoDB Atlas M0 (ADR-28) — sửa giới thiệu Database Design (3.1), package mongo_db, cấu trúc "
              "repo (deploy 3 service), giả định DE-7, DE-8, giới hạn mã hóa khi lưu. Theo techstack v2.2, HLD v2.2",
              ["V2.3", "07/12/2026", "A, M", "BA, SA",
               "CR-05 (D-56..D-58): vòng tay gói Advanced thêm SpO2 tham khảo (chỉ hiển thị, không ngưỡng), nút SOS trên vòng (giữ CFG-12 → "
               "luồng SOS UC-32), phát hiện ngã bằng MPU6050 → UC-34 / FR-34, nguồn sự cố WEARABLE_FALL, CFG-17, GATT spo2 / sosButton / "
               "fallAlert; sửa UC-31, UC-32, UC-42, E02–E04, F13, F14, F18, F19, C04–C08, C14, ERD heart_rate_readings.spo2, DE-2, QT-11, "
               "NFR-01, D-56..D-58. Theo BRD v2.3, SRS v2.3, FSD v2.3"])
    # 1.3 actor, 1.4.2 UC
    d.rep("sends heart rate readings and wear and battery status to the system.",
          "sends heart rate and SpO2 readings, wear and battery status, SOS button presses and detected falls to the system.")
    d.rep("Gói Advanced: máy NCT nhận nhịp tim, trạng thái đeo, pin qua BLE",
          "Gói Advanced: máy NCT nhận nhịp tim, SpO2 (tham khảo, không ngưỡng), trạng thái đeo, pin qua BLE")
    d.rep("NCT giữ nút SOS ở E03 đủ thời gian → lấy GPS", "NCT giữ nút SOS ở E03 hoặc nút trên vòng tay đủ thời gian → lấy GPS")
    d.add_row("UC-33", ["UC-34", "Phát hiện sự cố", "Phát hiện ngã qua vòng tay (Wearable Device)",
                        "Gói Advanced: vòng tay (gia tốc kế MPU6050) phát hiện ngã khi đang đeo theo CFG-17 → máy NCT lấy GPS, gửi SOS với "
                        "cause FALL → tạo ngay sự cố nguồn WEARABLE_FALL (hoặc gộp); không đếm ngược hủy, báo nhầm thì nhân viên đóng NO_ACTION."])
    d.rep("Nhịp tim (Advanced): giá trị mới nhất, biểu đồ", "Nhịp tim (Advanced): giá trị mới nhất kèm SpO2 tham khảo, biểu đồ")
    # 2.2 danh sách màn
    d.rep("Giữ đủ → lấy GPS, gửi SOS → E04.",
          "Giữ đủ (hoặc giữ nút trên vòng tay) → lấy GPS, gửi SOS → E04; vòng tay báo ngã → gửi cảnh báo ngã → E04.")
    d.rep("đã báo người thân (không có gói), ", "đã báo người thân (không có gói), \"Phát hiện ngã — đã báo trung tâm\" (vòng tay báo ngã), ")
    d.rep("làm mới mỗi CFG-04),", "làm mới mỗi CFG-04), SpO2 tham khảo (không ngưỡng),")
    d.rep("/ Nhịp tim / SOS / Nhân viên", f"/ Nhịp tim / SOS / {FALL} / Nhân viên", n=None)
    d.rep("Nhịp tim {bpm} / SOS / Nhân viên tạo", f"Nhịp tim {{bpm}} / SOS / {FALL} / Nhân viên tạo")
    d.rep("gói, nhịp tim (đỏ nếu ngoài ngưỡng), camera", "gói, nhịp tim (đỏ nếu ngoài ngưỡng) + SpO2 tham khảo, camera")
    d.rep("nhịp tim (số mới nhất + biểu đồ)", "nhịp tim (số mới nhất + SpO2 tham khảo + biểu đồ)")
    # 2.4 chức năng không UI
    d.rep("Một hàm duy nhất cho mọi nguồn (camera, nhịp tim, SOS, nhân viên tạo).",
          "Một hàm duy nhất cho mọi nguồn (camera, nhịp tim, SOS, ngã vòng tay, nhân viên tạo).")
    d.rep("đọc nhịp tim, trạng thái đeo, pin; mỗi CFG-04 gửi lô POST /device/heart-rate;",
          "đọc nhịp tim, SpO2, trạng thái đeo, pin; mỗi CFG-04 gửi lô POST /device/heart-rate; vòng báo sosButton → luồng SOS, "
          "fallAlert → POST /device/sos cause FALL (CR-05);")
    d.rep("lưu bản ghi đang đeo vào collection time-series", "lưu bản ghi đang đeo (kèm SpO2, chỉ hiển thị) vào collection time-series")
    d.rep("Máy NCT không gửi được SOS thì thử lại", "Máy NCT không gửi được SOS (kể cả SOS từ nút vòng tay và cảnh báo ngã) thì thử lại")
    # II. UC-31, UC-32, UC-34, UC-42
    d.rep("1. Dịch vụ nền máy NCT nhận nhịp tim, trạng thái đeo, pin từ vòng tay qua BLE.",
          "1. Dịch vụ nền máy NCT nhận nhịp tim, SpO2, trạng thái đeo, pin từ vòng tay qua BLE.")
    d.rep("máy NCT gửi lô {bpm, worn, battery, time}", "máy NCT gửi lô {bpm, spo2, worn, battery, time} (spo2 rỗng khi vòng chưa đo)")
    d.rep("POST-1. heart_rate_readings lưu bản ghi đang đeo (TTL 30 ngày)", "POST-1. heart_rate_readings lưu bản ghi đang đeo kèm SpO2 (TTL 30 ngày)")
    d.rep("phải đủ ≥ 6 bản ghi trong CFG-03 và tất cả cùng ngoài ngưỡng mới tạo sự cố.",
          "phải đủ ≥ 6 bản ghi trong CFG-03 và tất cả cùng ngoài ngưỡng mới tạo sự cố. SpO2 chỉ hiển thị, không xét ngưỡng, không tạo sự cố (D-56).")
    d.set_text(d.find("NCT giữ nút SOS ở E03."), "NCT giữ nút SOS ở E03 hoặc nút trên vòng tay (CR-05).")
    d.rep("1. NCT giữ nút SOS CFG-12 (3 giây); app hiện vòng tiến trình và rung.",
          "1. NCT giữ nút SOS CFG-12 (3 giây); app hiện vòng tiến trình và rung. Nút trên vòng tay: giữ CFG-12 → vòng báo sosButton qua "
          "BLE → dịch vụ nền máy NCT chạy tiếp từ bước 2 và mở E04 (D-57).")
    uc34(d)
    d.rep("tôi muốn xem nhịp tim và hồ sơ y tế của NCT.", "tôi muốn xem nhịp tim (kèm SpO2 tham khảo) và hồ sơ y tế của NCT.")
    d.rep("1. Hệ thống hiển thị giá trị mới nhất (làm mới mỗi CFG-04) và trạng thái đeo.",
          "1. Hệ thống hiển thị giá trị mới nhất (làm mới mỗi CFG-04), SpO2 mới nhất nhãn \"tham khảo\" (không tô đỏ, không biểu đồ) và trạng thái đeo.")
    # III. E02, E03, E04
    d.rep("đọc vòng tay, gửi nhịp tim mỗi CFG-04 = 10 giây (FR-31).",
          "đọc vòng tay, gửi nhịp tim + SpO2 mỗi CFG-04 = 10 giây (FR-31), nhận nút SOS / cảnh báo ngã từ vòng (FR-32, FR-34).")
    d.rep("gom {bpm, worn, battery, time} mỗi CFG-04", "gom {bpm, spo2, worn, battery, time} mỗi CFG-04")
    d.rep("PLAN_REQUIRED → bỏ đệm, ngừng gửi tới lần GET /device/me kế.",
          "PLAN_REQUIRED → bỏ đệm, ngừng gửi tới lần GET /device/me kế. Vòng báo sosButton → luồng SOS như E03; fallAlert → "
          "POST /device/sos {location, cause: \"FALL\"} (#45) → E04 (FR-34).")
    d.rep("Dịch vụ nền: lưu bản ghi nhịp tim đang đeo", "Dịch vụ nền: lưu bản ghi nhịp tim (kèm SpO2) đang đeo")
    d.rep("bpm: r.bpm })))", "bpm: r.bpm, spo2: r.spo2 ?? null })))")
    d.rep("dòng báo chưa có gói và banner thiếu quyền (→ E02).",
          "dòng báo chưa có gói và banner thiếu quyền (→ E02). Giữ nút trên vòng tay CFG-12 chạy cùng luồng SOS (D-57); vòng tay báo "
          "ngã (FR-34) → gửi cảnh báo ngã → E04.")
    E03, E04 = "c. E03 Màn hình chính (SOS)", "d. E04 Trạng thái trợ giúp"
    d.par_after(d.find("UC-33_Trạng thái thiết bị", after=E03), "UC-34_Phát hiện ngã qua vòng tay")
    d.add_row("Gửi SOS", ["Nút SOS trên vòng tay", "BLE notify (ẩn)",
                          "Dịch vụ nền nhận sosButton (4ec10005, vòng giữ nút CFG-12) → như giữ nút SOS: lấy GPS, POST /device/sos {location} (#45) "
                          "→ E04 (FR-32, D-57)."], after=E03)
    d.add_row("Nút SOS trên vòng tay", ["Vòng tay báo ngã", "BLE notify (ẩn)",
                                        "Dịch vụ nền nhận fallAlert (4ec10006, CFG-17) → lấy GPS tối đa 10 giây → POST /device/sos "
                                        "{location, cause: \"FALL\"} (#45) → E04 \"Phát hiện ngã — đã báo trung tâm\". PLAN_REQUIRED → bỏ, "
                                        "không mở E04 (FR-34)."])
    d.rep("SOS tạo sự cố nguồn SOS hoặc gộp vào sự cố đang mở (QT-05).",
          "SOS tạo sự cố nguồn SOS, cảnh báo ngã từ vòng tạo nguồn WEARABLE_FALL, hoặc gộp vào sự cố đang mở (QT-05).")
    d.rep("Màn trấn an sau khi NCT gửi SOS hoặc", "Màn trấn an sau khi NCT gửi SOS (nút E03 hoặc nút trên vòng tay), khi vòng tay báo ngã hoặc")
    d.rep("Bốn trạng thái: đang gửi (mất mạng, thử lại mỗi 10 giây), đã gửi trung tâm (có gói),",
          "Năm trạng thái: đang gửi (mất mạng, thử lại mỗi 10 giây), đã gửi trung tâm (có gói), phát hiện ngã — đã báo trung tâm "
          "(vòng tay báo ngã, FR-34),")
    d.rep("\"Đã gửi. Trung tâm ElderCare đang xem.\" (201, noPlan = false) · ",
          "\"Đã gửi. Trung tâm ElderCare đang xem.\" (201, noPlan = false) · \"Phát hiện ngã — đã báo trung tâm.\" (cause = FALL, 201) · ")
    d.par_after(d.find("UC-32_Gửi SOS kèm GPS", after=E04), "UC-34_Phát hiện ngã qua vòng tay")
    # F13, F14, F19
    d.rep("Màn hình ghép, xem trạng thái và gỡ vòng tay đo nhịp tim của NCT",
          "Màn hình ghép, xem trạng thái và gỡ vòng tay (nhịp tim, SpO2, nút SOS, phát hiện ngã) của NCT")
    d.rep("tô đỏ khi ngoài ngưỡng CFG-02 (< 45 hoặc > 130 lần/phút);",
          "tô đỏ khi ngoài ngưỡng CFG-02 (< 45 hoặc > 130 lần/phút); SpO2 mới nhất chữ nhỏ dưới số nhịp tim, nhãn \"tham khảo\", "
          "không tô đỏ, không biểu đồ (D-56);")
    d.add_row("Thời điểm đo", ["SpO2 (tham khảo)", "Label",
                               "\"SpO2 {spo2} % · tham khảo\" chữ nhỏ màu textMuted dưới số nhịp tim, từ spo2 của #30; spo2 = null → ẩn. "
                               "Không tô đỏ, không ngưỡng, không tạo sự cố (D-56)."], after="b. F14 Nhịp tim")
    d.rep("Bản ghi mới nhất; gộp avg", "Bản ghi mới nhất (bpm, spo2); gộp avg")
    d.rep("{ bpm: 1, time: 1 })", "{ bpm: 1, spo2: 1, time: 1 })")
    d.rep("SOS: bản đồ theo location", f"SOS / {FALL}: bản đồ theo location")
    # C04, C05, C07, C14
    d.rep("mỗi dòng có gói, nhịp tim mới nhất,", "mỗi dòng có gói, nhịp tim mới nhất (kèm SpO2 tham khảo),")
    d.rep("latestHeartRate.bpm + giờ đo;",
          "latestHeartRate.bpm + giờ đo; latestHeartRate.spo2 → \"SpO2 n %\" chữ nhỏ xám bên dưới (tham khảo, không tô đỏ);")
    d.rep("bpm mới nhất của NCT Advanced.", "bpm, spo2 mới nhất của NCT Advanced.")
    d.rep("nhịp tim (cần Advanced)", "nhịp tim kèm SpO2 tham khảo (cần Advanced)")
    d.rep("Số mới nhất GET /elders/:id/heart-rate/latest (#30) mỗi CFG-04;",
          "Số mới nhất + \"SpO2 n % · tham khảo\" GET /elders/:id/heart-rate/latest (#30) mỗi CFG-04;")
    d.rep("SOS → vị trí + \"Mở bản đồ\";", "SOS / WEARABLE_FALL → vị trí + \"Mở bản đồ\";")
    d.rep("màu cố định theo nguồn (design.md).", f"màu cố định theo nguồn (design.md; {FALL} màu #3F3F46, biểu tượng watch).")
    # IV. Appendix
    d.rep("(nRF52840 SuperMini + MAX30102 + MPU6050)", "(nRF52840 SuperMini + MAX30102 + MPU6050 GY-521 chung I2C, 1 nút bấm P0.22 — CR-05)")
    d.rep("Heart Rate 0x180D, Battery 0x180F, dịch vụ riêng mã vòng / trạng thái đeo;", "Heart Rate 0x180D, Battery 0x180F, " + GATT)
    d.rep("Chẩn đoán bệnh bằng AI; đo SpO2, huyết áp, điện tim.",
          "Chẩn đoán bệnh bằng AI; đo huyết áp, điện tim; cảnh báo theo SpO2 (SpO2 chỉ hiển thị tham khảo — D-56).")
    d.rep("Vòng tay tự chế không phải thiết bị y tế; số đo chỉ để tham khảo, cảnh báo (A-04).",
          "Vòng tay tự chế không phải thiết bị y tế; số đo chỉ để tham khảo, cảnh báo (A-04). Phát hiện ngã bằng gia tốc kế theo ngưỡng "
          "CFG-17 có thể báo nhầm / bỏ sót (báo nhầm do nhân viên đóng NO_ACTION); SpO2 đo ở cổ tay kém chính xác nên chỉ hiển thị.")
    d.rep("Không phát hiện ngã ở phòng tắm / nhà vệ sinh (không đặt camera) — dựa vào SOS và nhịp tim.",
          "Không đặt camera ở phòng tắm / nhà vệ sinh — ở đó dựa vào vòng tay (phát hiện ngã, nút SOS — gói Advanced), SOS và nhịp tim.")
    d.rep("Nhịp tim và vòng tay cần gói Advanced.",
          "Nhịp tim, SpO2, vòng tay và ngã vòng tay cần gói Advanced (không có → PLAN_REQUIRED, máy NCT bỏ).")
    d.rep("(và tương ứng trong app / dịch vụ AI)", "(và tương ứng trong app / dịch vụ AI; CFG-17 trong firmware vòng tay)")
    d.add_row("CFG-16", ["CFG-17", "Ngưỡng ngã vòng tay — hằng số trong firmware, đổi phải nạp lại vòng",
                         "Rơi tự do < 0,4 g → va chạm > 2,5 g trong 1 giây → nằm yên 2 giây (|a| lệch 1 g ≤ 0,3 g)", "UC-34"])
    d.rep("Phát hiện (ngã camera xong CFG-07 / SOS gửi", "Phát hiện (ngã camera xong CFG-07 / ngã vòng tay xong CFG-17 / SOS gửi")
    d.set_row(d.row_of("NFR-01"), [None, None, None, "BR-11..13, BR-16, BR-29"])
    d.rep("Vòng đo → hiện trên F14 / C04 / C05", "Vòng đo (nhịp tim, SpO2) → hiện trên F14 / C04 / C05")
    d.rep("vòng tay ≥ 3 ngày / lần sạc.", "vòng tay ≥ 3 ngày / lần sạc (giữ sau CR-05 thêm MPU6050, đo lại khi có hàng).")
    d.rep("Advanced = Basic + vòng tay, nhịp tim (D-42).",
          "Advanced = Basic + vòng tay: nhịp tim, SpO2 tham khảo, nút SOS trên vòng, phát hiện ngã (D-42, CR-05).")
    d.rep("Bản ghi incidents do camera AI, nhịp tim, SOS hoặc nhân viên tạo;", "Bản ghi incidents do camera AI, nhịp tim, SOS, ngã vòng tay hoặc nhân viên tạo;")
    d.rep("D-39..D-55 của CR-03.", "D-39..D-55 của CR-03, D-56..D-58 của CR-05.")
    r = d.add_row("D-55", ["D-56", "Vòng tay đo SpO2 bằng MAX30102 sẵn có; chỉ hiển thị nhãn \"tham khảo\", không ngưỡng, không tạo sự cố."])
    r = d.add_row("D-56", ["D-57", "Thêm 1 nút trên vòng; giữ 3 giây (CFG-12) → máy NCT chạy đúng luồng SOS như nút trên màn hình."])
    d.add_row("D-57", ["D-58", f"Lắp lại MPU6050 (chỉ gia tốc kế); phát hiện ngã → tạo sự cố ngay nguồn \"{FALL}\" (WEARABLE_FALL), không "
                               "cho hủy; báo nhầm → nhân viên đóng NO_ACTION. Cần gói Advanced."])


def sds(d):
    common(d)
    d.add_row("CR-04 (ADR-28): CSDL trên MongoDB Atlas M0 — sửa giới thiệu Database Design, package mongo_db, cấu trúc repo "
              "(deploy 3 service). Theo techstack v2.2, HLD v2.2",
              ["07/12/2026", "A, M", "SA",
               "CR-05 (D-56..D-58): vòng tay thêm SpO2, nút SOS, phát hiện ngã — POST /device/sos thêm cause (SOS | FALL) → nguồn "
               "WEARABLE_FALL; heart_rate_readings.spo2; ElderBackgroundService.onBandAlert; sửa class / sequence nhóm device, wearables, "
               "đặc tả incidents, ERD nhóm 1. Theo SRS v2.3, FSD v2.3"])
    # device
    d.rep("FR-31 gửi nhịp tim theo lô, FR-32 SOS, FR-33 báo máy còn sống",
          "FR-31 gửi nhịp tim (kèm SpO2) theo lô, FR-32 SOS (nút E03 hoặc nút trên vòng tay), FR-34 cảnh báo ngã từ vòng tay (CR-05), "
          "FR-33 báo máy còn sống")
    d.rep("#45 · requireDevice → sos.", "#45 · requireDevice · validate(cause SOS | FALL, mặc định SOS) → sos.")
    d.rep("#46 · requireDevice · validate(≤ 360 bản ghi) → heartRate.", "#46 · requireDevice · validate(≤ 360 bản ghi; spo2 70–100 hoặc null) → heartRate.")
    d.rep("#45 → 201 {incidentId | null, noPlan}.", "#45 {location, cause} → 201 {incidentId | null, noPlan}; FALL không có Advanced → 403 PLAN_REQUIRED.")
    d.rep("sos(elder: Elder, location?: Location): Promise<{incidentId, noPlan}>",
          "sos(elder: Elder, location?: Location, cause?: 'SOS' | 'FALL'): Promise<{incidentId, noPlan}>")
    d.rep("incidents.raise(elderId, 'SOS', {location}).",
          "cause = FALL (FR-34): activePlan.tier ≠ ADVANCED → PLAN_REQUIRED (QT-11), có → incidents.raise(elderId, 'WEARABLE_FALL', {location}); "
          "cause = SOS (mặc định) → incidents.raise(elderId, 'SOS', {location}).")
    d.rep("bật notify Heart Rate 0x2A37 + wornState.",
          "bật notify Heart Rate 0x2A37 + wornState + spo2 (4ec10004), sosButton (4ec10005), fallAlert (4ec10006) của dịch vụ riêng "
          "4ec10001-1a2b-4c3d-9e8f-0c1d2e3f4a5b.")
    d.rep("onReading(bpm: int, worn: bool): void", "onReading(bpm: int, spo2: int?, worn: bool): void")
    d.rep("thêm {bpm, worn, battery, time} vào đệm RAM ≤ 360 bản ghi;",
          "thêm {bpm, spo2, worn, battery, time} vào đệm RAM ≤ 360 bản ghi (spo2 = 0 từ vòng → null);")
    d.add_row("flush(): Future<void>", ["05", "onBandAlert(kind: String): Future<void>",
               "sosButton (giữ CFG-12) → như giữ nút SOS ở E03: lấy GPS ≤ 10 s, POST /device/sos {location}, mở E04; fallAlert → "
               "POST /device/sos {location, cause: 'FALL'}, E04 \"Phát hiện ngã — đã báo trung tâm\"; PLAN_REQUIRED → bỏ, không mở E04; "
               "mất mạng → thử lại mỗi 10 s."])
    d.rep("NCT bấm SOS (FR-32, QT-11)", "NCT bấm SOS / vòng tay báo ngã (FR-32, FR-34, QT-11)", n=2)
    d.set_text(d.find("Giữ nút SOS CFG-12 (3 giây) ở E03. Có gói còn hiệu lực → tạo hoặc gộp sự cố, báo trung tâm; không có gói → chỉ push "
                      "SOS_NO_PLAN cho người thân và E04 đọc \"Đã báo người thân\"."),
               "Giữ nút SOS CFG-12 (3 giây) ở E03 hoặc trên vòng tay (sosButton) → cause = SOS; vòng tay báo fallAlert → cause = FALL (CR-05). "
               "SOS: có gói còn hiệu lực → tạo hoặc gộp sự cố, báo trung tâm; không có gói → chỉ push SOS_NO_PLAN cho người thân và E04 đọc "
               "\"Đã báo người thân\". FALL: cần Advanced (không có → PLAN_REQUIRED, máy NCT bỏ), tạo sự cố nguồn WEARABLE_FALL ngay, không hủy được.")
    # wearables
    d.rep("ElderCare (nRF52840 + MAX30102) cho NCT", "ElderCare (nRF52840 + MAX30102 + MPU6050) cho NCT")
    d.rep("FR-42 Biểu đồ / chỉ số mới nhất. Cả hai",
          "FR-42 Biểu đồ / chỉ số mới nhất (kèm SpO2 tham khảo — chỉ hiển thị, không ngưỡng, không tạo sự cố — D-56). Cả hai")
    d.rep("#30 → {bpm, time, abnormal, wearable} | {bpm: null}.", "#30 → {bpm, spo2, time, abnormal, wearable} | {bpm: null}.")
    d.rep("WEARABLE_NOT_AVAILABLE; insertMany bản worn = true;", "WEARABLE_NOT_AVAILABLE; insertMany bản worn = true (kèm spo2, null khi vòng chưa đo);")
    d.rep("Bản ghi mới nhất + abnormal theo ngưỡng CFG-02.", "Bản ghi mới nhất (bpm, spo2) + abnormal theo ngưỡng CFG-02 (chỉ xét bpm).")
    d.add_row("bpm: Number", ["04", "spo2: Number | null",
                              "70–100 % hoặc null (vòng chưa đo được); chỉ hiển thị nhãn \"tham khảo\", không ngưỡng (D-56, CR-05)."])
    # incidents
    d.rep("camera, nhịp tim, SOS (QT-05, QT-11)", "camera, nhịp tim, SOS, ngã vòng tay (QT-05, QT-11)")
    d.rep("SOS cập nhật location; HEART_RATE", "SOS / WEARABLE_FALL cập nhật location; HEART_RATE")
    d.rep("CAMERA | HEART_RATE | SOS | MANUAL; mọi phát hiện gộp.", "CAMERA | HEART_RATE | SOS | WEARABLE_FALL | MANUAL; mọi phát hiện gộp.")
    d.rep("heartRate.ingest và device.sos.", "heartRate.ingest và device.sos (SOS, WEARABLE_FALL).")


def swap_images(files, xml, mapping):
    """Thay ảnh đã vẽ lại; giữ bề rộng, sửa chiều cao theo tỉ lệ mới."""
    from lxml import etree
    rels = etree.fromstring(files["word/_rels/document.xml.rels"])
    rid = {"word/" + r.get("Target"): r.get("Id") for r in rels}
    root = etree.fromstring(xml)
    for media, png in mapping.items():
        data = open(f"{DIA}/{png}", "rb").read()
        files[media] = data
        w, h = Image.open(f"{DIA}/{png}").size
        blips = [b for b in root.iter(A + "blip") if b.get(R + "embed") == rid[media]]
        assert blips, media
        for b in blips:
            box = next(b.iterancestors(WP + "inline", WP + "anchor"))
            ext = box.find(WP + "extent")
            cy = str(round(int(ext.get("cx")) * h / w))
            ext.set("cy", cy)
            for e in box.iter(A + "ext"):
                if e.get("cy") is not None: e.set("cy", cy)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def patch(name, fn, kind):
    src = f"{OUT}/{name[:-5]}_before-cr05.docx"
    dst = f"{OUT}/{name}"
    if not os.path.exists(src): shutil.copy(dst, src)   # luôn vá từ bản trước CR-05 → chạy lại an toàn
    zin = zipfile.ZipFile(src)
    files = {i.filename: zin.read(i) for i in zin.infolist()}
    d = Doc(files["word/document.xml"])
    fn(d)
    files["word/document.xml"] = swap_images(files, d.bytes(), IMAGES[kind])
    if kind == "rds":
        for n in files:
            if n.startswith("word/footer"):
                files[n] = files[n].decode("utf8").replace("ElderCare-RDS_v2.2", "ElderCare-RDS_v2.3").encode("utf8")
    tmp = dst + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for i in zin.infolist(): zout.writestr(i, files[i.filename])
    zin.close()
    shutil.move(tmp, dst)
    subprocess.run([SOFFICE, "--headless", "--convert-to", "pdf", "--outdir", OUT, dst], check=True, capture_output=True)
    print("ok", dst)


if __name__ == "__main__":
    patch("ElderCare2_RDS_Document.docx", rds, "rds")
    patch("ElderCare3_SDS_Document.docx", sds, "sds")
