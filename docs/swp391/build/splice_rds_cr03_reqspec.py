"""CR-03 v2.1: thay RDS phần II Requirement Specifications bằng 35 UC (UC-xx = FR-xx của SRS v2.1, 8 module M1..M8).
Nội dung ở rds_cr03_uc_specs.txt; khuôn bảng / tiêu đề lấy từ UC đầu tiên của bản hiện có (giữ định dạng nhóm).
Chạy: python -I -X utf8 splice_rds_cr03_reqspec.py   (chạy lại an toàn: luôn ghép từ bản trước)"""
import os, re, random, shutil, zipfile
from html import escape

ROOT = r"D:/duAnCaNhan/ElderCare/docs/swp391"
DOCX = ROOT + "/out/ElderCare2_RDS_Document.docx"
BACKUP = ROOT + "/out/ElderCare2_RDS_Document_before-reqspec-v2.1.docx"
SPEC = ROOT + "/build/rds_cr03_uc_specs.txt"
DATE = "06/12/2026"
PRIO = {"H": "High – Must Have", "M": "Medium – Should Have"}


def parse():
    mods, uc = [], None
    for ln in open(SPEC, encoding="utf8").read().splitlines():
        if not ln.strip() or ln.startswith("# "): continue
        if ln.startswith("## "):
            mods.append((ln[3:].split(" | ")[1], [])); continue
        if ln.startswith("=== "):
            i, name, pr = ln[4:].split(" | ")
            uc = dict(id=i, name=name, prio=PRIO[pr], pre=[], post=[], flow=[], alt=[], exc=[], other=[], br=[])
            mods[-1][1].append(uc); last = None; continue
        if ln.startswith("- "):
            uc[last][-1][1].append(ln[2:]); continue
        k, v = ln.split(": ", 1)
        if k in ("flow", "alt", "exc"):
            uc[k].append((v, [])); last = k
        elif k == "br":
            uc["br"].append(tuple(v.split(" | ", 1)))
        elif k in ("pre", "post", "other"):
            uc[k].append(v)
        else:
            uc[k] = v
    return mods


def text_of(b): return "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", b))
T = r'(<w:t xml:space="preserve">)[^<]*(</w:t>)'


def main():
    mods = parse()
    n = sum(len(u) for _, u in mods)
    assert n == 35, n
    if not os.path.exists(BACKUP): shutil.copyfile(DOCX, BACKUP)
    zin = zipfile.ZipFile(BACKUP)
    files = {k: zin.read(k) for k in zin.namelist()}
    x = files["word/document.xml"].decode("utf8")
    used = set(re.findall(r'w14:paraId="([0-9A-F]{8})"', x))
    rnd = random.Random(46)

    def pid(m):
        while True:
            v = "%08X" % rnd.randrange(1, 0x7FFFFFFF)
            if v not in used: used.add(v); return f'w14:paraId="{v}"'
    fresh = lambda s: re.sub(r'w14:paraId="[0-9A-F]{8}"', pid, s)

    def put(xml, *vals):
        vals = list(vals); vals += [""] * (len(re.findall(T, xml)) - len(vals)); it = iter(vals)
        return re.sub(T, lambda m: m.group(1) + escape(next(it), quote=False) + m.group(2), xml)

    blocks = list(re.finditer(r"<w:p[ >].*?</w:p>|<w:p/>|<w:tbl>.*?</w:tbl>", x, flags=re.S))
    bt = [m.group() for m in blocks]
    i0 = next(i for i, b in enumerate(bt) if text_of(b) == "II. Requirement Specifications")
    i1 = next(i for i, b in enumerate(bt) if text_of(b) == "III. Design Specifications")
    h2, h3, h4a, tbl, empty, h4b, brt = bt[i0 + 1:i0 + 8]
    assert text_of(h4a) == "a. Functional Description" and tbl.startswith("<w:tbl>") and brt.startswith("<w:tbl>")

    rows = re.findall(r"<w:tr[ >].*?</w:tr>", tbl, flags=re.S)
    assert len(rows) == 15
    t_head = tbl[:tbl.index("<w:tr")]
    paras = lambda c: re.findall(r"<w:p[ >].*?</w:p>", c, flags=re.S)
    cells = lambda r: re.findall(r"<w:tc>.*?</w:tc>", r, flags=re.S)
    flow_ps = paras(cells(rows[7])[1])
    p_bold, p_step = flow_ps[0], flow_ps[1]

    def cell(c, lines, steps=False):
        """Thay nội dung ô c bằng các đoạn; steps=True: [(tiêu đề đậm, [bước])] hoặc chuỗi thường."""
        head = c[:c.index("<w:p")]
        plain = paras(c)[0]
        out = []
        if steps:
            if not lines: out.append(put(plain, "Không có"))
            for title, st in lines:
                if not st: out.append(put(plain, title)); continue
                out.append(put(p_bold, title))
                out += [put(p_step, f"{k}. {s}") for k, s in enumerate(st, 1)]
        else:
            out = [put(plain, ln) for ln in lines]
        return head + "".join(out) + "</w:tc>"

    def row(r, *vals):
        cs = cells(r); tr = r[:r.index("<w:tc>")]
        if len(vals) == 1:
            return tr + cs[0] + vals[0](cs[1]) + "</w:tr>"
        return tr + cs[0] + vals[0](cs[1]) + cs[2] + vals[1](cs[3]) + "</w:tr>"

    def uc_table(u):
        uid = f"UC-{u['id']}_{u['name']}"
        txt = lambda *ls: (lambda c: cell(c, list(ls)))
        alt = [a for a in u["alt"] if a[0] != "Không có"]
        exc = [e for e in u["exc"] if e[0] != "Không có"]
        body = [
            row(rows[0], txt(uid)),
            row(rows[1], txt("BA"), txt(DATE)),
            row(rows[2], txt(u["actor"]), txt(u["second"])),
            row(rows[3], txt(u["trigger"])),
            row(rows[4], txt(u["desc"])),
            row(rows[5], txt(*[f"PRE-{k}. {s}" for k, s in enumerate(u["pre"], 1)])),
            row(rows[6], txt(*[f"POST-{k}. {s}" for k, s in enumerate(u["post"], 1)])),
            row(rows[7], lambda c: cell(c, u["flow"], True)),
            row(rows[8], lambda c: cell(c, alt, True)),
            row(rows[9], lambda c: cell(c, exc, True)),
            row(rows[10], txt(u["prio"])),
            row(rows[11], txt(u["freq"])),
            row(rows[12], txt(u["rules"])),
            row(rows[13], txt(*u["other"])),
            row(rows[14], txt(u["assume"])),
        ]
        return t_head + "".join(body) + "</w:tbl>"

    br_rows = re.findall(r"<w:tr[ >].*?</w:tr>", brt, flags=re.S)
    br_head = brt[:brt.index("<w:tr")]

    def br_table(u):
        return br_head + br_rows[0] + "".join(put(br_rows[1], f"UC{u['id']}-BR{k}", nm, d)
                                              for k, (nm, d) in enumerate(u["br"], 1)) + "</w:tbl>"

    out = []
    for mi, (mname, ucs) in enumerate(mods, 1):
        out.append(put(h2, f"{mi}. {mname}"))
        for k, u in enumerate(ucs, 1):
            out += [put(h3, f"{mi}.{k} UC-{u['id']}_{u['name']}"), h4a, uc_table(u), empty]
            if u["br"]:
                out += [h4b, br_table(u), empty]
    new = fresh("".join(out))
    x = x[:blocks[i0 + 1].start()] + new + x[blocks[i1 - 1].end():]
    files["word/document.xml"] = x.encode("utf8")
    with zipfile.ZipFile(DOCX, "w", zipfile.ZIP_DEFLATED) as zo:
        for k in zin.namelist(): zo.writestr(k, files[k])
    print(f"II: {len(mods)} module, {n} UC, {sum(len(u['br']) for _, us in mods for u in us)} business rule")


if __name__ == "__main__":
    main()
