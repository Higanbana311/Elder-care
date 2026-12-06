"""CR-04 (2026-12-07): CSDL chuyển sang MongoDB Atlas M0 — sửa tại chỗ document.xml của RDS và SDS, không dựng lại.
RDS: giới thiệu 3.1, package mongo_db, cấu trúc repo, DE-7, DE-8, giới hạn mã hóa; thêm dòng V2.2 ở Record of Changes; footer v2.2.
SDS: giới thiệu Database Design, package mongo_db, cấu trúc repo; thêm dòng ở Record of changes.
Bản trước: out/<tên>_before-cr04.docx. Chạy: python -I -X utf8 patch_rds_sds_cr04_atlas.py"""
import os, re, shutil, subprocess, zipfile
from xml.sax.saxutils import escape

ROOT = "D:/duAnCaNhan/ElderCare/docs/swp391/out"
SOFFICE = r"C:/Program Files/LibreOffice/program/soffice.exe"

TEXT = [  # (cũ, mới, có trong SDS không)
    ("replica set 1 node rs0 để dùng transaction", "chạy trên MongoDB Atlas M0, replica set có sẵn để dùng transaction", True),
    ("MongoDB 8 replica set rs0, 14 collection", "MongoDB 8 trên MongoDB Atlas M0, 14 collection", True),
    ("docker-compose (backend, mongo, ai, mediamtx)", "docker-compose (backend, ai, mediamtx; CSDL ở MongoDB Atlas)", True),
    ("chạy toàn bộ hệ thống bằng Docker Compose (backend, mongo, ai, mediamtx)",
     "chạy backend, AI, MediaMTX bằng Docker Compose (CSDL trên MongoDB Atlas M0 — CR-04)", False),
    ("MongoDB 8 (replica set 1 node);", "MongoDB 8 trên MongoDB Atlas M0;", False),
    ("MongoDB Community không mã hóa khi lưu → mã hóa AES-256-GCM tầng ứng dụng cho RTSP, hồ sơ y tế, TOTP secret.",
     "CSDL trên MongoDB Atlas M0 (CR-04): dữ liệu ở cloud bên thứ ba, giới hạn 512 MB, không tự sao lưu (chạy mongodump hằng ngày), "
     "chỉ IP được cho phép mới kết nối; Atlas mã hóa ổ đĩa, thêm AES-256-GCM tầng ứng dụng cho RTSP, hồ sơ y tế, TOTP secret.", False),
]
RDS_ROW = ["V2.2", "07/12/2026", "M", "SA",
           "CR-04: CSDL chuyển sang MongoDB Atlas M0 (ADR-28) — sửa giới thiệu Database Design (3.1), package mongo_db, cấu trúc "
           "repo (deploy 3 service), giả định DE-7, DE-8, giới hạn mã hóa khi lưu. Theo techstack v2.2, HLD v2.2"]
SDS_ROW = ["07/12/2026", "M", "SA",
           "CR-04 (ADR-28): CSDL trên MongoDB Atlas M0 — sửa giới thiệu Database Design, package mongo_db, cấu trúc repo "
           "(deploy 3 service). Theo techstack v2.2, HLD v2.2"]


def cells(row):
    return re.findall(r"<w:tc>.*?</w:tc>", row, flags=re.S)


def set_cell_text(cell, text):
    """Ô có nhiều <w:t>: ô đầu nhận chữ mới, các ô sau để rỗng (giữ định dạng của run đầu)."""
    parts = re.split(r"(<w:t(?: [^>]*)?>.*?</w:t>)", cell, flags=re.S)
    first = True
    for i in range(1, len(parts), 2):  # vị trí lẻ = thẻ <w:t> bắt được
        parts[i] = '<w:t xml:space="preserve">' + (escape(text) if first else "") + "</w:t>"
        first = False
    return "".join(parts)


def add_row_after_last(x, first_cell_pattern, values):
    """Chép dòng cuối cùng có ô đầu khớp first_cell_pattern, ghi values vào, chèn ngay sau dòng đó."""
    rows = re.findall(r"<w:tr[ >].*?</w:tr>", x, flags=re.S)
    match = [r for r in rows if re.fullmatch(first_cell_pattern, re.sub(r"<[^>]+>", "", cells(r)[0]).strip())]
    assert match, first_cell_pattern
    last = match[-1]
    cs = cells(last); assert len(cs) == len(values), (len(cs), values)
    new = last
    for c, v in zip(cs, values):
        new = new.replace(c, set_cell_text(c, v), 1)
    assert x.count(last) == 1
    return x.replace(last, last + new)


def patch(name, sds):
    src = f"{ROOT}/{name[:-5]}_before-cr04.docx"
    dst = f"{ROOT}/{name}"
    if not os.path.exists(src): shutil.copy(dst, src)   # luôn vá từ bản trước CR-04 → chạy lại an toàn
    zin = zipfile.ZipFile(src)
    x = zin.read("word/document.xml").decode("utf8")
    for old, new, in_sds in TEXT:
        if sds and not in_sds: continue
        assert x.count(old) == 1, (name, old, x.count(old)); x = x.replace(old, escape(new))
    x = add_row_after_last(x, r"\d\d/12/2026", SDS_ROW) if sds else add_row_after_last(x, r"V\d\.\d(\.\d)?", RDS_ROW)

    tmp = dst + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for i in zin.infolist():
            data = zin.read(i)
            if i.filename == "word/document.xml": data = x.encode("utf8")
            elif i.filename.startswith("word/footer") and not sds:
                data = data.decode("utf8").replace("ElderCare-RDS_v2.1", "ElderCare-RDS_v2.2").encode("utf8")
            zout.writestr(i, data)
    zin.close()
    from lxml import etree
    for n in ("word/document.xml",):
        etree.fromstring(zipfile.ZipFile(tmp).read(n))  # XML hỏng thì dừng, không ghi đè
    shutil.move(tmp, dst)
    subprocess.run([SOFFICE, "--headless", "--convert-to", "pdf", "--outdir", ROOT, dst], check=True, capture_output=True)
    print("ok", dst)


if __name__ == "__main__":
    patch("ElderCare2_RDS_Document.docx", sds=False)
    patch("ElderCare3_SDS_Document.docx", sds=True)
