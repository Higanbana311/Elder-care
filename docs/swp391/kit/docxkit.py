"""docxkit — dựng tài liệu Word từ chính file mẫu SWP391 (giữ logo, style, header/footer, định dạng bảng).

    import sys; sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/kit")
    import docxkit as K
    doc = K.open_template("Template2_RDS_Document.docx")      # tên file trong docs/templates-swp391
    K.replace_text(doc, "Global Access Management System (GAMS)", "ElderCare – ...")
    K.replace_text(doc, "Hanoi, August 2022", "Hanoi, December 2026")
    K.replace_text(doc, "GAMS-SRS_v1.0", "ElderCare-RDS_v1.0")   # footer
    K.truncate_after(doc, "Record of Changes", keep_tables=1)  # giữ cover + bảng Record of Changes
    K.H(doc, "I. Overview", 1); K.P(doc, "..."); K.table(doc, ["#","Actor","Description"], rows)
    K.image(doc, r".../diagrams/uc_overall.png", width_cm=16)
    doc.save(r"D:/duAnCaNhan/ElderCare/docs/swp391/out/....docx")

Fragment (để ghép nhiều phần do nhiều người làm):
    frag = K.open_template("Template2_RDS_Document.docx"); K.clear_body(frag) ... frag.save(p)
    K.merge_into(main_doc, p)   # chép thân + ảnh của fragment vào cuối main_doc
"""
import copy, io, os, re
import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

TPL_DIR = r"D:/duAnCaNhan/ElderCare/docs/templates-swp391"
HEAD_FILL = "FFE8E1"
TABLE_FONT = "Calibri"  # chữ trong bảng của mẫu là Calibri (minorHAnsi)   # màu nền dòng tiêu đề bảng trong mẫu
_src_cache = {}


def _src(name):
    if name not in _src_cache:
        _src_cache[name] = docx.Document(os.path.join(TPL_DIR, name))
    return _src_cache[name]


def open_template(name):
    d = docx.Document(os.path.join(TPL_DIR, name))
    d._tpl_name = name
    return d


# ---------------- text replace ----------------
def _replace_in_par(p, old, new):
    if old not in p.text: return False
    full = p.text.replace(old, new)
    runs = p.runs
    if not runs: return False
    runs[0].text = full
    for r in runs[1:]: r.text = ""
    return True


def replace_text(doc, old, new):
    n = 0
    pars = list(doc.paragraphs)
    for s in doc.sections:
        for part in (s.header, s.footer, s.first_page_header, s.first_page_footer):
            try: pars += part.paragraphs
            except Exception: pass
    for t in doc.tables:
        for row in t.rows:
            for c in row.cells: pars += c.paragraphs
    for p in pars:
        # footer kiểu "GAMS-SRS_v1.0<tab><tab>Page..." nằm trong 1 run riêng -> thay theo run trước
        done = False
        for r in p.runs:
            if old in r.text:
                r.text = r.text.replace(old, new); done = True
        if not done: done = _replace_in_par(p, old, new)
        n += done
    return n


# ---------------- body manipulation ----------------
def clear_body(doc):
    body = doc.element.body
    for el in list(body):
        if el.tag != qn("w:sectPr"): body.remove(el)


def truncate_after(doc, heading_text, keep_tables=1):
    """Xoá mọi thứ sau đoạn có text == heading_text, nhưng giữ lại `keep_tables` bảng + đoạn chú thích
    ngay sau nó (vd bảng Record of Changes và dòng '*A - Added ...')."""
    body = doc.element.body
    els = [e for e in body if e.tag != qn("w:sectPr")]
    idx = None
    for i, e in enumerate(els):
        if e.tag == qn("w:p") and "".join(t.text or "" for t in e.iter(qn("w:t"))).strip().lower() == heading_text.lower():
            idx = i; break
    if idx is None: raise ValueError(f"không thấy '{heading_text}'")
    cut, tables = idx + 1, 0
    while cut < len(els) and tables < keep_tables:
        if els[cut].tag == qn("w:tbl"): tables += 1
        cut += 1
    # giữ đoạn chú thích ngay sau bảng (nếu có chữ)
    if cut < len(els) and els[cut].tag == qn("w:p") and "Added" in "".join(t.text or "" for t in els[cut].iter(qn("w:t"))):
        cut += 1
    for e in els[cut:]: body.remove(e)


def page_break(doc):
    doc.add_paragraph().add_run().add_break(docx.enum.text.WD_BREAK.PAGE)


# ---------------- paragraphs ----------------
def H(doc, text, level):
    return doc.add_paragraph(text, style=f"Heading {level}")


def P(doc, text="", style="Normal", bold=False, italic=False, align=None, size=None):
    p = doc.add_paragraph(style=style)
    _runs(p, text, bold, italic, size)
    if align == "center": p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return p


def _runs(p, text, bold=False, italic=False, size=None, font=None):
    """Hỗ trợ **đậm** và _nghiêng_ đơn giản trong text."""
    for part in re.split(r"(\*\*[^*]+\*\*|__[^_]+__)", str(text)):
        if not part: continue
        b, i = bold, italic
        if part.startswith("**"): part, b = part[2:-2], True
        elif part.startswith("__"): part, i = part[2:-2], True
        r = p.add_run(part); r.bold = b; r.italic = i
        if size: r.font.size = Pt(size)
        if font:
            r.font.name = font; r._element.rPr.rFonts.set(qn("w:hAnsi"), font); r._element.rPr.rFonts.set(qn("w:cs"), font)


def _bullet_ppr(tpl_name):
    for p in _src(tpl_name).paragraphs:
        if p.style.name == "List Paragraph" and p._p.pPr is not None and p._p.pPr.numPr is not None:
            return p._p.pPr
    return None


def bullets(doc, items, tpl_name=None):
    ppr = _bullet_ppr(tpl_name or getattr(doc, "_tpl_name", "Template2_RDS_Document.docx"))
    out = []
    for it in items:
        p = doc.add_paragraph(style="List Paragraph")
        if ppr is not None:
            p._p.remove(p._p.get_or_add_pPr()); p._p.insert(0, copy.deepcopy(ppr))
        else:
            it = "• " + it
        _runs(p, it); out.append(p)
    return out


def code(doc, lines, size=9):
    """Khối lệnh/truy vấn (Consolas)."""
    for ln in (lines.split("\n") if isinstance(lines, str) else lines):
        p = doc.add_paragraph(style="Normal")
        p.paragraph_format.space_after = Pt(0); p.paragraph_format.left_indent = Cm(0.5)
        r = p.add_run(ln); r.font.name = "Consolas"; r.font.size = Pt(size)
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")


def image(doc, path, width_cm=16, caption=None):
    p = doc.add_paragraph(style="Normal"); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(path, width=Cm(width_cm))
    if caption:
        c = P(doc, caption, italic=True, align="center", size=10)
    return p


# ---------------- tables ----------------
def _set_cell_fill(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    for s in tcPr.findall(qn("w:shd")): tcPr.remove(s)
    shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def _borders(tbl):
    tblPr = tbl._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{side}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4")
        e.set(qn("w:space"), "0"); e.set(qn("w:color"), "auto"); b.append(e)
    tblPr.append(b)


def _cell_text(cell, text, bold=False, size=None, align=None):
    cell.text = ""
    lines = str(text if text is not None else "").split("\n")
    p = cell.paragraphs[0]
    for i, ln in enumerate(lines):
        if i: p = cell.add_paragraph()
        p.paragraph_format.space_after = Pt(0); p.paragraph_format.space_before = Pt(0)
        if align == "center": p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if align == "right": p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        _runs(p, ln, bold, size=size, font=TABLE_FONT)


def table(doc, headers, rows, widths_cm=None, header_fill=HEAD_FILL, size=None, group_rows=()):
    """Bảng kiểu mẫu: viền đơn, dòng tiêu đề nền hồng nhạt FFE8E1 chữ đậm.
    group_rows: chỉ số dòng (trong rows) là dòng nhóm -> gộp cả hàng, chữ đậm (như 'Search Fields')."""
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    _borders(t)
    for j, h in enumerate(headers):
        c = t.rows[0].cells[j]; _cell_text(c, h, bold=True, size=size); _set_cell_fill(c, header_fill)
    for i, r in enumerate(rows):
        cells = t.rows[i + 1].cells
        if i in group_rows:
            m = cells[0].merge(cells[-1]); _cell_text(m, r[0] if isinstance(r, (list, tuple)) else r, bold=True, size=size)
            continue
        for j, v in enumerate(r): _cell_text(cells[j], v, size=size)
    if widths_cm:
        for row in t.rows:
            for j, w in enumerate(widths_cm): row.cells[j].width = Cm(w)
        # LibreOffice đọc độ rộng từ tblGrid, không phải từ ô
        for j, gc in enumerate(t._tbl.tblGrid.findall(qn("w:gridCol"))):
            if j < len(widths_cm): gc.set(qn("w:w"), str(int(widths_cm[j] * 567)))
    doc.add_paragraph()
    return t


UC_LABELS = ["UC ID and Name:", "Created By:", "Primary Actor:", "Trigger:", "Description:", "Preconditions:",
             "Postconditions:", "Normal Flow:", "Alternative Flows:", "Exceptions:", "Priority:", "Frequency of Use:",
             "Business Rules:", "Other Information:", "Assumptions:"]


def uc_table(doc, uc):
    """Bảng Functional Description giống mẫu (nhân bản bảng trống trong Template2).
    uc = dict(id_name, created_by, date, primary, secondary, trigger, description, pre, post,
              normal, alternative, exceptions, priority, frequency, rules, other, assumptions)
    Giá trị nhiều dòng dùng '\\n'; dòng tiêu đề con (vd '2.0 Đăng nhập') bọc **...** để in đậm."""
    src = _src("Template2_RDS_Document.docx").tables[8]._tbl
    tbl = copy.deepcopy(src)
    doc.element.body.insert(len(doc.element.body) - 1, tbl)
    t = docx.table.Table(tbl, doc._body)
    vals = [uc.get("id_name", ""), None, None, uc.get("trigger", ""), uc.get("description", ""), uc.get("pre", ""),
            uc.get("post", ""), uc.get("normal", ""), uc.get("alternative", ""), uc.get("exceptions", ""),
            uc.get("priority", ""), uc.get("frequency", ""), uc.get("rules", ""), uc.get("other", ""), uc.get("assumptions", "")]
    for i, row in enumerate(t.rows):
        cells = row.cells
        if i == 1:
            _cell_text(cells[1], uc.get("created_by", "")); _cell_text(cells[3], uc.get("date", ""))
        elif i == 2:
            _cell_text(cells[1], uc.get("primary", "")); _cell_text(cells[3], uc.get("secondary", ""))
        else:
            _cell_text(cells[1], vals[i], bold=(i == 0))
        # giữ nhãn cột trái của mẫu (căn phải)
    doc.add_paragraph()
    return t


# ---------------- merge fragments ----------------
def merge_into(dst, src_path):
    """Chép toàn bộ thân (trừ sectPr) của src_path vào cuối dst, ánh xạ lại ảnh."""
    src = docx.Document(src_path)
    body = dst.element.body
    sect = body[-1] if body[-1].tag == qn("w:sectPr") else None
    for el in list(src.element.body):
        if el.tag == qn("w:sectPr"): continue
        el = copy.deepcopy(el)
        for blip in el.iter(qn("a:blip")):
            rid = blip.get(qn("r:embed"))
            if rid and rid in src.part.related_parts:
                new_rid, _ = dst.part.get_or_add_image(io.BytesIO(src.part.related_parts[rid].blob))
                blip.set(qn("r:embed"), new_rid)
        if sect is not None: sect.addprevious(el)
        else: body.append(el)


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_demo.docx")
    d = open_template("Template2_RDS_Document.docx")
    assert replace_text(d, "Global Access Management System (GAMS)", "ElderCare") >= 1
    truncate_after(d, "Record of Changes")
    H(d, "I. Overview", 1); H(d, "1. User Requirements", 2)
    table(d, ["#", "Actor", "Description"], [["1", "Admin", "Quản trị"], ["Nhóm", ], ["2", "Bác sĩ", "**đậm** thường"]],
          widths_cm=[1, 4, 11], group_rows=(1,))
    bullets(d, ["một", "hai"])
    uc_table(d, dict(id_name="UC-01_Đăng nhập", created_by="BA", date="02/12/2026", primary="Người thân",
                     secondary="None", normal="**1.0 Đăng nhập**\n1. Bước một\n2. Bước hai", priority="Must Have"))
    image(d, os.path.join(os.path.dirname(out), "_demo.png"), 15)
    d.save(out)
    d2 = docx.Document(out)
    assert any("ElderCare" in p.text for p in d2.paragraphs) and len(d2.tables) == 3
    print("ok", out)
