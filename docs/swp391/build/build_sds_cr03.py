"""SDS v2.1 (CR-03): dựng lại toàn bộ ElderCare3_SDS_Document theo HLD / LLD / api-spec v2.1.1.
  I. Overview  — Code Packages + Database Design: dùng lại dữ liệu và hình của RDS §3.1/3.2 (build_rds_cr03_db_pkg.py).
  II. Code Designs — 12 nhóm service backend Express + dịch vụ AI (sds_cr03_mods_a.py, sds_cr03_mods_b.py).
Chạy: python -I -X utf8 build_sds_cr03.py [key ...]   (có key = chỉ vẽ lại hình của nhóm đó)
  → diagrams/sds_cls_<key>.png, sds_seq_<key>_<n>.png, parts/sds_1_overview.docx, parts/sds_2_code.docx,
    out/ElderCare3_SDS_Document.docx (+ .pdf)"""
import os, sys, glob, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "kit"))
import docxkit as K
import sds_a_engine as E
import build_rds_cr03_db_pkg as D
from sds_cr03_mods_a import MODULES as MA
from sds_cr03_mods_b import MODULES as MB

ROOT, DIA = E.ROOT, E.DIA
MODULES = MA + MB
E.ALL_KEYS = [m["key"] for m in MODULES]   # cleanup() xóa hình sds_* của nhóm cũ (CR-02)


def grouped(groups):
    """[(tên nhóm, [(tên, mô tả | [dòng])])] -> rows, group_rows cho K.table."""
    rows, grp, k = [], [], 0
    for g, items in groups:
        grp.append(len(rows)); rows.append([g])
        for name, lines in items:
            k += 1
            rows.append([f"{k:02d}", name, "\n".join(lines) if isinstance(lines, list) else lines])
    return rows, grp


def overview():
    d = K.open_template(E.TPL); K.clear_body(d)
    K.H(d, "I. Overview", 1)
    K.H(d, "1. Code Packages", 2)
    K.P(d, D.PKG_INTRO)
    for stem, cap in D.FIG_PKG:
        K.image(d, f"{DIA}/{stem}.png", width_cm=16, caption=cap)
    K.P(d, "Package descriptions", bold=True)
    rows, grp = grouped([(g, list(it)) for g, it in D.PKG_ROWS])
    K.table(d, ["No", "Package", "Description"], rows, widths_cm=[1.0, 3.2, 11.8], group_rows=grp)
    K.P(d, "Quy ước đặt tên package / class:")
    K.bullets(d, D.NAMING)
    K.H(d, "2. Database Design", 2)
    K.H(d, "a. Database Schema", 3)
    K.P(d, D.DB_INTRO.replace("ERD khái niệm của nhóm ở mục 2.5", "ERD khái niệm ở RDS §2.5"))
    K.bullets(d, D.DB_LEGEND)
    for stem, cap in D.FIG_ERD:
        K.image(d, f"{DIA}/{stem}.png", width_cm=16, caption=cap)
    K.H(d, "b. Table Description", 3)
    rows, grp = grouped(D.table_items())
    K.table(d, ["No", "Table", "Description"], rows, widths_cm=[1.0, 3.4, 11.6], group_rows=grp)
    K.P(d, "SQL Commands", bold=True)
    K.P(d, D.SQL_INTRO)
    K.code(d, D.sql_lines(), size=8)
    p = f"{ROOT}/parts/sds_1_overview.docx"
    d.save(p)
    return p


def code(only=None):
    sizes = E.render(MODULES, only)
    for p, (w, h) in sizes.items(): print(f"{os.path.basename(p)}  {w}x{h}")
    if only: return None
    print("removed:", E.cleanup(MODULES))
    # lớp tham chiếu (ref) chỉ vẽ trong hình, bảng đặc tả nằm ở nhóm sở hữu
    docm = [dict(m, classes=[c for c in m["classes"] if not c.get("ref")]) for m in MODULES]
    return E.build_docx(docm, sizes, f"{ROOT}/parts/sds_2_code.docx", 1, "II. Code Designs")


def pdf(docx_path):
    subprocess.run([r"C:/Program Files/LibreOffice/program/soffice.exe", "--headless", "--convert-to", "pdf",
                    "--outdir", os.path.dirname(docx_path), docx_path], check=True, capture_output=True)
    return docx_path[:-5] + ".pdf"


if __name__ == "__main__":
    only = set(sys.argv[1:])
    if only:
        code(only); sys.exit()
    print(overview()); print(code())
    for f in glob.glob(f"{ROOT}/parts/sds_2_code_[ab].docx"): os.remove(f); print("removed", f)
    import assemble
    print("SDS thiếu:", assemble.sds())
    print(pdf(f"{ROOT}/out/ElderCare3_SDS_Document.docx"))
