"""RDS v2.1: chốt 4 điểm treo (2026-12-07) — sửa tại chỗ document.xml + ảnh F01, không dựng lại.
C07 cho Đóng ở NEW; CFG-16 SĐT hỗ trợ; mockup F01 (1900 0000). Bản trước: _before-fix4-v2.1.docx."""
import re, shutil, zipfile
ROOT = "D:/duAnCaNhan/ElderCare/docs/swp391"
SRC = ROOT + "/out/ElderCare2_RDS_Document_before-fix4-v2.1.docx"
DST = ROOT + "/out/ElderCare2_RDS_Document.docx"
zin = zipfile.ZipFile(SRC); x = zin.read("word/document.xml").decode("utf8")

def rep(old, new, n=1):
    global x
    assert x.count(old) == n, (old, x.count(old)); x = x.replace(old, new)

rep("Ghi chú (tùy chọn) → POST /incidents/:id/close (#58)",
    "NEW hoặc IN_PROGRESS, không có nhiệm vụ chạy: Ghi chú (tùy chọn) → POST /incidents/:id/close (#58)")
rep("SĐT hỗ trợ của trung tâm là hằng số trong app.",
    "SĐT hỗ trợ của trung tâm là hằng số CFG-16 trong app / CMS (bản demo: 1900 0000).")
rep("SĐT hỗ trợ (hằng số)", "SĐT hỗ trợ (CFG-16)", 2)

# hàng CFG-16: chép hàng CFG-15 của bảng hằng số
rows = re.findall(r"<w:tr[ >].*?</w:tr>", x, flags=re.S)
r15 = [r for r in rows if ">CFG-15<" in r]; assert len(r15) == 1, len(r15); r15 = r15[0]
r16 = r15
for a, b in [(">CFG-15<", ">CFG-16<"), (">Hạn URL media có chữ ký<", ">SĐT hỗ trợ (hộp thoại Quên mật khẩu) — hằng số trong app / CMS<"),
             (">1 giờ<", ">1900 0000 (số mẫu)<"), (">UC-30, UC-11<", ">UC-04<")]:
    assert r16.count(a) == 1, a; r16 = r16.replace(a, b)
rep(r15, r15 + r16)

tmp = DST + ".tmp"
with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
    for i in zin.infolist():
        data = x.encode("utf8") if i.filename == "word/document.xml" else \
               open(ROOT + "/mockups/v21/F01.png", "rb").read() if i.filename == "word/media/cr03_scr_F01.png" else zin.read(i)
        zout.writestr(i, data)
shutil.move(tmp, DST); print("ok")
