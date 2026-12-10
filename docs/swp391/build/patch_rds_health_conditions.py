"""V2.5 (2026-12-10): hồ sơ sức khỏe theo Giấy khám sức khỏe Mẫu số 03 — NCT thêm nhóm máu + danh sách 11 bệnh (mã hóa),
hồ sơ y tế thêm loại CHECKUP "Kết quả khám sức khỏe". Vá tại chỗ bản RDS tải từ Google Drive của nhóm (bản nhóm sửa tay,
khác nhánh với out/ElderCare2_RDS_Document.docx), thêm dòng V2.5 ở Record of Changes, footer v2.5.
Chưa vẽ lại hình ERD (ảnh) — chỉ sửa chữ.
Chạy: python -I -X utf8 patch_rds_health_conditions.py <rds-tải-từ-drive.docx> <file-ra.docx>"""
import copy, os, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from docxpatch import Doc, W, _strip_ids

CONDITIONS = ("Tăng huyết áp · Bệnh tim mạch · Máy tạo nhịp, stent, mổ tim · Đái tháo đường · Tai biến, liệt · "
              "Ngất, chóng mặt, mất ý thức · Hen, bệnh phổi, khó thở · Bệnh thận, lọc máu · "
              "Thần kinh, tâm thần, sa sút trí tuệ · Bệnh cột sống · Giảm thị lực, thính lực, thăng bằng")


def rds(d):
    # Record of Changes: dòng V2.5 ngay sau dòng V2.2 (CR-04)
    tr = next(d.find("CR-04: CSDL chuyển sang MongoDB Atlas", exact=False).iterancestors(W + "tr"))
    row = _strip_ids(copy.deepcopy(tr))
    d.set_row(row, ["V2.5", "10/12/2026", "A, M", "BA, SA",
                    "Hồ sơ sức khỏe theo Giấy khám sức khỏe Mẫu số 03: NCT thêm nhóm máu (A / B / AB / O) và danh sách 11 bệnh "
                    "tick sẵn (lưu mã hóa AES-256-GCM); hồ sơ y tế thêm loại Kết quả khám sức khỏe (CHECKUP). Sửa UC-10, UC-11, "
                    "F05, F06, F08, F09, R02, C05, C07, collection elders, NFR mã hóa. Theo SRS, FSD, LLD, api-spec 10/12/2026"])
    tr.addnext(row)

    # Phần tổng quan chức năng
    d.rep("(F05: họ tên, ngày sinh, giới tính, địa chỉ, SĐT, ghi chú)",
          "(F05: họ tên, ngày sinh, giới tính, địa chỉ, SĐT, ghi chú, nhóm máu, danh sách bệnh)")
    d.rep("(bệnh nền, tiền sử, dị ứng, thuốc, khác;", "(bệnh nền, tiền sử, dị ứng, thuốc, kết quả khám sức khỏe, khác;")
    d.rep("nút gọi NCT / nhân viên theo dõi, ghi chú y tế quan trọng; R01",
          "nút gọi NCT / nhân viên theo dõi, nhóm máu, danh sách bệnh, ghi chú y tế quan trọng; R01")
    d.rep("(chronic disease, history, allergy, medication, other)",
          "(chronic disease, history, allergy, medication, health check result, other)")

    # Mã hóa + collection elders
    d.rep("AES-256-GCM cho địa chỉ RTSP camera, nội dung hồ sơ y tế, TOTP secret",
          "AES-256-GCM cho địa chỉ RTSP camera, nội dung hồ sơ y tế, danh sách bệnh của NCT, TOTP secret")
    d.rep("Trường rtspUrl, medicalHistory, totpSecret", "Trường rtspUrl, medicalHistory, elders.conditions, totpSecret")
    d.rep("- Fields: fullName, dob, gender, address, phone, note, familyId",
          "- Fields: fullName, dob, gender, address, phone, note, bloodType, conditions (mã hóa), familyId")

    # UC-10, UC-11
    d.rep("2. Người thân nhập họ tên, ngày sinh, giới tính, địa chỉ, SĐT NCT (không bắt buộc), ghi chú.",
          "2. Người thân nhập họ tên, ngày sinh, giới tính, địa chỉ, SĐT NCT (không bắt buộc), ghi chú, nhóm máu và các bệnh "
          "đang mắc hoặc đã mắc (tick, không bắt buộc).")
    d.rep("SĐT V-PHONE không bắt buộc; ghi chú V-TEXT.",
          "SĐT V-PHONE không bắt buộc; ghi chú V-TEXT; nhóm máu A / B / AB / O và danh sách bệnh (11 mục, không trùng) "
          "không bắt buộc.")
    d.rep("Dị ứng / Thuốc đang dùng / Khác", "Dị ứng / Thuốc đang dùng / Kết quả khám sức khỏe / Khác", n=2)  # UC-11, F09

    # F05: 2 dòng mới sau "Ghi chú" (chèn ngược để ra đúng thứ tự)
    d.add_row("Ghi chú", ["Bệnh đang mắc hoặc đã mắc", "Chip group",
                          "Tick nhiều, không bắt buộc (conditions): " + CONDITIONS + ". Lấy từ phần \"Tiền sử bản thân\" "
                          "của Giấy khám sức khỏe Mẫu số 03; bệnh khác ghi ở F08."], after="b. F05 Thêm / sửa NCT")
    d.add_row("Ghi chú", ["Nhóm máu", "Dropdown", "Chưa rõ / A / B / AB / O (bloodType), không bắt buộc."],
              after="b. F05 Thêm / sửa NCT")
    d.rep("db.elders.insertOne({ fullName, dob, gender, address, phone, note,",
          "db.elders.insertOne({ fullName, dob, gender, address, phone, note, bloodType, conditions,")
    p = d.find("{ $set: { fullName, dob, gender, address, phone, note } })", exact=False)
    d._rep_in(p, "phone, note } })", "phone, note, bloodType, conditions } })")
    d.par_after(p, "// conditions = encrypt(danh sách bệnh nối bằng dấu phẩy) — NFR-13")

    # F06, F08, F09
    d.rep("tuổi, giới tính, địa chỉ, nhãn gói (FSD §2.3).",
          "tuổi, giới tính, địa chỉ, dòng \"Nhóm máu … · bệnh …\" (bloodType, conditions — khi đã khai), nhãn gói (FSD §2.3).")
    d.rep("Dị ứng · Thuốc đang dùng · Khác", "Dị ứng · Thuốc đang dùng · Kết quả khám sức khỏe · Khác")
    d.rep("MEDICATION \"Thuốc đang dùng\" · OTHER", "MEDICATION \"Thuốc đang dùng\" · CHECKUP \"Kết quả khám sức khỏe\" · OTHER")
    d.rep("(CHRONIC, HISTORY, ALLERGY, MEDICATION, OTHER)", "(CHRONIC, HISTORY, ALLERGY, MEDICATION, CHECKUP, OTHER)")

    # R02
    d.rep("medicalNotes (chỉ ALLERGY, CHRONIC), tối đa 3 dòng, khung viền đậm.",
          "Dòng in đậm \"Nhóm máu … · bệnh …\" (elder.bloodType, elder.conditions) + medicalNotes (chỉ ALLERGY, CHRONIC), "
          "tối đa 3 dòng, khung viền đậm.")
    d.rep("Tên, ngày sinh, giới tính, địa chỉ, SĐT NCT.",
          "Tên, ngày sinh, giới tính, địa chỉ, SĐT NCT, nhóm máu, danh sách bệnh (conditions 🔒 giải mã ở service).")
    p = d.find("{ fullName: 1, dob: 1, gender: 1, address: 1, phone: 1 })", exact=False,
               after="1/ Chi tiết nhiệm vụ (GET /missions/:id)")  # câu lệnh này có cả ở R01
    d._rep_in(p, "phone: 1 })", "phone: 1, bloodType: 1, conditions: 1 })")

    # C05, C07
    d.rep("ghi chú người thân (note);", "ghi chú người thân (note), nhóm máu (\"Chưa rõ\" khi trống), danh sách bệnh (nhãn đỏ);")
    d.rep("elder: tên, tuổi, địa chỉ, SĐT (tel:);", "elder: tên, tuổi, địa chỉ, SĐT (tel:), nhóm máu, danh sách bệnh;")


def main(src, dst):
    zin = zipfile.ZipFile(src)
    files = {i.filename: zin.read(i) for i in zin.infolist()}
    d = Doc(files["word/document.xml"])
    rds(d)
    files["word/document.xml"] = d.bytes()
    footers = [n for n in files if n.startswith("word/footer") and b"ElderCare-RDS_v2.2" in files[n]]
    assert footers, "không thấy footer ElderCare-RDS_v2.2"
    for n in footers:
        files[n] = files[n].replace(b"ElderCare-RDS_v2.2", b"ElderCare-RDS_v2.5")
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for i in zin.infolist(): zout.writestr(i, files[i.filename])
    print("ok", dst)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
