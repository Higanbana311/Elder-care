"""CR-03 v2.1: thay RDS phần III Design Specifications bằng 41 màn của FSD v2.1 (E01–E04, F01–F20, R01–R03, C01–C14).
Dữ liệu màn ở rds_cr03_design_{er,f1,f2,c}.py (SCREENS), mockup ở mockups/v21/<mã>.png (chạy từng module để vẽ trước).
Khuôn tiêu đề / bảng / đoạn code lấy từ màn đầu tiên của phần III hiện có (giữ định dạng nhóm).
Chạy: python -I -X utf8 splice_rds_cr03_design.py   (chạy lại an toàn: luôn ghép từ bản trước)"""
import os, re, sys, random, shutil, zipfile
from html import escape
from PIL import Image

BUILD = r"D:/duAnCaNhan/ElderCare/docs/swp391/build"
sys.path.insert(0, BUILD); sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/kit")
import rds_cr03_design_er as ER, rds_cr03_design_f1 as F1, rds_cr03_design_f2 as F2, rds_cr03_design_c as CM

ROOT = r"D:/duAnCaNhan/ElderCare/docs/swp391"
DOCX = ROOT + "/out/ElderCare2_RDS_Document.docx"
BACKUP = ROOT + "/out/ElderCare2_RDS_Document_before-design-v2.1.docx"
MOCK = ROOT + "/mockups/v21"
CM_EMU = 360000

R = lambda a, b, p: [f"{p}{i:02d}" for i in range(a, b + 1)]
SECTIONS = [
    ("Chế độ người cao tuổi (App ElderCare)", True, [("Gắn máy & trợ giúp", R(1, 4, "E"))]),
    ("Chế độ người thân (App ElderCare)", True, [
        ("Tài khoản", R(1, 3, "F")), ("Hồ sơ người cao tuổi & gắn máy", R(4, 7, "F")), ("Hồ sơ y tế", R(8, 9, "F")),
        ("Camera & xem trực tiếp", R(10, 12, "F")), ("Vòng tay & nhịp tim", R(13, 14, "F")),
        ("Gói dịch vụ & thanh toán", R(15, 17, "F")), ("Sự cố & thông báo", R(18, 20, "F"))]),
    ("Chế độ nhân viên hiện trường (App ElderCare)", True, [("Nhiệm vụ cứu hộ", R(1, 3, "R"))]),
    ("Web CMS", False, [("Đăng nhập & tài khoản", R(1, 3, "C")), ("Theo dõi & xử lý sự cố", R(4, 8, "C")),
                        ("Quản trị", R(9, 14, "C"))]),
]


def uc_names():
    out = {}
    for ln in open(BUILD + "/rds_cr03_uc_specs.txt", encoding="utf8"):
        if ln.startswith("=== "):
            i, name, _ = ln[4:].strip().split(" | "); out[i] = name
    return out


def text_of(b): return "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", b))
T = r'(<w:t xml:space="preserve">)[^<]*(</w:t>)'


def main():
    scr = {s["code"]: s for m in (ER, F1, F2, CM) for s in m.SCREENS}
    want = [c for _, _, gs in SECTIONS for _, cs in gs for c in cs]
    assert sorted(scr) == sorted(want) and len(want) == 41, set(want) ^ set(scr)
    UCN = uc_names()
    for c in want:
        s = scr[c]
        assert os.path.exists(f"{MOCK}/{c}.png"), c
        for u in s["ucs"]: assert u in UCN, (c, u)
        for _, q in s["sql"]:
            for ln in q.split("\n"): assert len(ln) <= 86, (c, ln)

    if not os.path.exists(BACKUP): shutil.copyfile(DOCX, BACKUP)
    zin = zipfile.ZipFile(BACKUP)
    files = {k: zin.read(k) for k in zin.namelist()}
    x = files["word/document.xml"].decode("utf8")
    rels = files["word/_rels/document.xml.rels"].decode("utf8")
    used = set(re.findall(r'w14:paraId="([0-9A-F]{8})"', x))
    rnd = random.Random(53)

    def pid(m):
        while True:
            v = "%08X" % rnd.randrange(1, 0x7FFFFFFF)
            if v not in used: used.add(v); return f'w14:paraId="{v}"'

    def put(xml, *vals):
        vals = list(vals); vals += [""] * (len(re.findall(T, xml)) - len(vals)); it = iter(vals)
        return re.sub(T, lambda m: m.group(1) + escape(next(it), quote=False) + m.group(2), xml)

    blocks = list(re.finditer(r"<w:p[ >].*?</w:p>|<w:p/>|<w:tbl>.*?</w:tbl>", x, flags=re.S))
    bt = [m.group() for m in blocks]
    i0 = next(i for i, b in enumerate(bt) if text_of(b) == "III. Design Specifications")
    i1 = next(i for i, b in enumerate(bt) if text_of(b) == "IV. Appendix")
    (h2, h3, h4, p_desc, p_rel, p_uc, _, h5ui, p_img, t_fld, p_empty, h5db, t_db, _, p_sqlh, p_qt, p_code) = bt[i0 + 1:i0 + 18]
    assert text_of(h5ui) == "UI Design" and text_of(h5db) == "Database Access" and text_of(p_sqlh) == "SQL Commands:"
    assert "<w:drawing>" in p_img and t_fld.startswith("<w:tbl>") and t_db.startswith("<w:tbl>")
    region = bt[i0 + 1:i1]
    t_grp = next(b for b in region if b.startswith("<w:tbl>") and "gridSpan" in b and text_of(b).startswith("Field Name"))
    r_grp = next(r for r in re.findall(r"<w:tr[ >].*?</w:tr>", t_grp, flags=re.S) if "gridSpan" in r)

    def table(tmpl, rows3, grp=None):
        rows = re.findall(r"<w:tr[ >].*?</w:tr>", tmpl, flags=re.S)
        out = [rows[0]]
        for r in rows3:
            out.append(put(grp, r[0]) if len(r) == 1 else put(rows[1], *r))
        return tmpl[:tmpl.index("<w:tr")] + "".join(out) + "</w:tbl>"

    old_rids = set(re.findall(r'r:embed="(rId\d+)"', "".join(region)))
    nid = max(int(v) for v in re.findall(r'Id="rId(\d+)"', rels)) + 1
    docpr = max(int(v) for v in re.findall(r'<wp:docPr id="(\d+)"', x)) + 1

    def image(code, mobile):
        nonlocal nid, docpr, rels
        png = f"{MOCK}/{code}.png"
        w, h = Image.open(png).size
        cx = int(min(16, 7 * w / 760) * CM_EMU) if mobile else 16 * CM_EMU  # nhiều khung điện thoại → rộng theo số khung
        cy = int(cx * h / w)
        if cy > 19 * CM_EMU: cy = 19 * CM_EMU; cx = int(cy * w / h)
        rid, media = f"rId{nid}", f"media/cr03_scr_{code}.png"; nid += 1
        files["word/" + media] = open(png, "rb").read()
        rels = rels.replace("</Relationships>", f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="{media}"/></Relationships>')
        b = re.sub(r'r:embed="rId\d+"', f'r:embed="{rid}"', p_img)
        b = re.sub(r'cx="\d+" cy="\d+"', f'cx="{cx}" cy="{cy}"', b)
        b = re.sub(r'<wp:docPr id="\d+" name="[^"]*"', f'<wp:docPr id="{docpr}" name="cr03_scr_{code}.png"', b)
        b = re.sub(r'<pic:cNvPr id="0" name="[^"]*"', f'<pic:cNvPr id="0" name="cr03_scr_{code}.png"', b)
        docpr += 1
        return b

    out = []
    for ni, (title, mobile, groups) in enumerate(SECTIONS, 1):
        out.append(put(h2, f"{ni}. {title}"))
        for gi, (gname, codes) in enumerate(groups, 1):
            out.append(put(h3, f"{ni}.{gi} {gname}"))
            for si, c in enumerate(codes):
                s = scr[c]
                out += [put(h4, f"{'abcdefghij'[si]}. {c} {s['name']}"), put(p_desc, s["desc"]), p_rel]
                out += [put(p_uc, f"UC-{u}_{UCN[u]}") for u in s["ucs"]]
                out += [h5ui, image(c, mobile), table(t_fld, s["fields"], r_grp), p_empty,
                        h5db, table(t_db, s["db"]), p_empty, p_sqlh]
                for qi, (qt, q) in enumerate(s["sql"], 1):
                    out.append(put(p_qt, f"{qi}/ {qt}"))
                    out += [put(p_code, ln) for ln in q.split("\n")]
                    out.append(p_empty)
    new = re.sub(r'w14:paraId="[0-9A-F]{8}"', pid, "".join(out))
    x = x[:blocks[i0 + 1].start()] + new + x[blocks[i1 - 1].end():]
    for rid in old_rids:
        if f'r:embed="{rid}"' in x: continue
        m = re.search(rf'<Relationship Id="{rid}" [^>]*Target="([^"]+)"/>', rels)
        if m:
            rels = rels.replace(m.group(0), "")
            if m.group(1) not in rels: files.pop("word/" + m.group(1), None)
    files["word/document.xml"] = x.encode("utf8")
    files["word/_rels/document.xml.rels"] = rels.encode("utf8")
    with zipfile.ZipFile(DOCX, "w", zipfile.ZIP_DEFLATED) as zo:
        for k in zin.namelist():
            if k in files: zo.writestr(k, files.pop(k))
        for k, v in files.items(): zo.writestr(k, v)
    print(f"III: {len(want)} màn, bỏ {len(old_rids)} hình cũ")


if __name__ == "__main__":
    main()
