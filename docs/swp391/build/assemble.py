"""Ghép fragment thành RDS + SDS hoàn chỉnh. Chạy: python -I -X utf8 assemble.py"""
import os, sys
sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/kit")
import docxkit as K

ROOT = r"D:/duAnCaNhan/ElderCare/docs/swp391"
PARTS, OUT = ROOT + "/parts", ROOT + "/out"
NAME = "ElderCare – Hệ thống theo dõi sức khỏe, cảnh báo và xử lý sự cố cho người cao tuổi"
DATE = "02/12/2026"
CR02 = ("CR-02 đổi phạm vi theo góp ý GV (D-19..D-38): bỏ bác sĩ, cơ sở y tế, đặt lịch khám, bệnh án, nhắc thuốc; "
        "một app Android 2 chế độ (Chế độ NCT / Chế độ người thân); gói Free/Premium thanh toán VNPay/MoMo; "
        "vòng tay ElderCare nRF52840; trung tâm theo dõi & xử lý sự cố; Web CMS 3 vai trò (Admin, Nhân viên theo dõi, "
        "Chuyên viên y tế)")
CR03 = ("CR-03 (D-39..D-55) theo RDS của nhóm: viết lại toàn bộ theo HLD / LLD / api-spec v2.1.1 — backend Express 5 + "
        "JavaScript chia lớp (ADR-19), 14 collection, 81 endpoint, 12 nhóm service + dịch vụ AI; app 3 chế độ (NCT / người thân "
        "/ nhân viên hiện trường), CMS 2 vai trò; bỏ module events, bands, health, homecare, config, audit, jobs, files")


def fill_changes(doc, rows, has_version=True):
    t = doc.tables[0]
    for i, r in enumerate(rows):
        cells = t.rows[i + 1].cells
        vals = r if has_version else r[1:]
        for j, v in enumerate(vals): K._cell_text(cells[j], v)


def fix_numpages(doc):
    """Footer mẫu ghi cứng ' / 20' -> thay bằng field NUMPAGES."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    for sec in doc.sections:
        for p in sec.footer.paragraphs:
            for r in p.runs:
                if r.text.strip() == "/ 20":
                    r.text = " / "
                    prev = r._r
                    for kind, txt in (("begin", None), (None, " NUMPAGES "), ("separate", None), (None, "1"), ("end", None)):
                        nr = OxmlElement("w:r")
                        if kind:
                            fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), kind); nr.append(fc)
                        elif txt.startswith(" NUM"):
                            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; nr.append(it)
                        else:
                            t = OxmlElement("w:t"); t.text = txt; nr.append(t)
                        prev.addnext(nr); prev = nr


def trim_cover(doc, n=3):
    """Tên dự án dài (2–3 dòng) đẩy ngày bìa sang trang 2 -> bỏ n dòng trống ngay trên dòng ngày."""
    date = next(p for p in doc.paragraphs if p.text.startswith("– Hanoi"))._p
    for _ in range(n):
        prev = date.getprevious()
        if prev is not None and prev.tag.endswith("}p") and not "".join(prev.itertext()).strip():
            prev.getparent().remove(prev)


def merge(doc, names):
    missing = [n for n in names if not os.path.exists(f"{PARTS}/{n}")]
    for n in names:
        if n not in missing: K.merge_into(doc, f"{PARTS}/{n}")
    return missing


def rds():
    d = K.open_template("Template2_RDS_Document.docx")
    K.replace_text(d, "Global Access Management System (GAMS)", NAME)
    K.replace_text(d, "Hanoi, August 2022", "Hanoi, December 2026")
    K.replace_text(d, "GAMS-SRS_v1.0", "ElderCare-RDS_v2.0")
    K.replace_text(d, "Version: 1.0", "Version: 2.0")
    trim_cover(d, 1)   # tên dự án thêm 1 dòng so với mẫu
    fix_numpages(d)
    K.truncate_after(d, "Record of Changes")
    fill_changes(d, [["V1.0", DATE, "A", "BA, SA, Designer",
                      "Khởi tạo tài liệu: Overview, Requirement Specifications, Design Specifications, Appendix "
                      "(tổng hợp từ BRD v0.3, SRS v0.3, FSD v0.1, HLD v0.1, LLD v0.1, design v0.1)"],
                     ["V1.1", "03/12/2026", "M, D", "BA, SA, Designer",
                      "CR-01 gộp actor: bỏ Người thân chính và chuyển quyền (D-16); một vai trò Bác sĩ, bỏ bác sĩ khám, "
                      "QT-13, CFG-27 (D-17); một vai trò Admin, bỏ Super Admin / Operator (D-18). Theo BRD v0.4, SRS v0.4, "
                      "FSD v0.2, HLD v0.2, LLD v0.2, api-spec v0.2, design v0.2"],
                     ["V2.0", "03/12/2026", "A, M, D", "BA, SA, Designer",
                      CR02 + ". Theo BRD v1.0, SRS v1.0, FSD v1.0, HLD v1.0, LLD v1.0, api-spec v1.0, design v1.0"]])
    miss = merge(d, ["rds_1_overview.docx", "rds_1_hld.docx", "rds_2_requirements.docx", "rds_3_elder.docx",
                     "rds_3_family.docx", "rds_3_cms.docx", "rds_4_appendix.docx"])
    d.save(f"{OUT}/ElderCare2_RDS_Document.docx")
    return miss


def sds():
    d = K.open_template("Template3_SDS_Document.docx")
    K.replace_text(d, "<<Project name>>", NAME)
    K.replace_text(d, "Hanoi, August 2022", "Hanoi, December 2026")
    trim_cover(d, 3)   # tên dự án 3 dòng (mẫu 1 dòng)
    K.truncate_after(d, "Record of changeS")
    fill_changes(d, [["", DATE, "A", "SA", "Khởi tạo tài liệu: Code Packages, Database Design, Code Designs "
                      "(14 module backend + dịch vụ AI), tổng hợp từ HLD v0.1, LLD v0.1, api-spec v0.1"],
                     ["", "03/12/2026", "M, D", "SA", "CR-01 gộp actor (D-16..D-18): bỏ người thân chính, bác sĩ khám (QT-13, CFG-27), "
                      "vai trò SUPER_ADMIN / OPERATOR; theo HLD v0.2, LLD v0.2, api-spec v0.2"],
                     ["", "03/12/2026", "A, M, D", "SA", CR02 + ". Thiết kế lại theo HLD v1.0 (15 module + dịch vụ AI), "
                      "LLD v1.0 (35 collection), api-spec v1.0"],
                     ["", "07/12/2026", "A, M, D", "SA", CR03]], has_version=False)
    miss = merge(d, ["sds_1_overview.docx", "sds_2_code.docx"])   # dựng bằng build_sds_cr03.py
    d.save(f"{OUT}/ElderCare3_SDS_Document.docx")
    return miss


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    print("RDS thiếu:", rds())
    print("SDS thiếu:", sds())
