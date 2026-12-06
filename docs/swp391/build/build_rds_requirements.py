# -*- coding: utf-8 -*-
"""Dựng 2 fragment RDS (Template2) cho ElderCare — phạm vi CR-02 (v1.0):
  docs/swp391/parts/rds_2_requirements.docx  — "II. Requirement Specifications" (54 UC = 54 FR của SRS v1.0)
  docs/swp391/parts/rds_4_appendix.docx      — "IV. Appendix"
Nguồn: docs/ba/SRS.md, BRD.md, FSD.md v1.0; docs/sa/techstack.md; danh sách UC/actor: docs/swp391/shared/usecases.json.
Chạy: python -I -X utf8 docs/swp391/build/build_rds_requirements.py
"""
import json
import re
import sys

sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/kit")
import docxkit as K  # noqa: E402

ROOT = r"D:/duAnCaNhan/ElderCare"
TPL = "Template2_RDS_Document.docx"
OUT = f"{ROOT}/docs/swp391/parts"
SRS = f"{ROOT}/docs/ba/SRS.md"
BRD = f"{ROOT}/docs/ba/BRD.md"
FSD = f"{ROOT}/docs/ba/FSD.md"
UCS = json.load(open(f"{ROOT}/docs/swp391/shared/usecases.json", encoding="utf-8"))
DATE = "03/12/2026"
PRIO = {"Cao": "High – Must Have", "TB": "Medium – Should Have", "Thấp": "Low – Could Have"}

# Hành vi chung khi lỗi mạng (FSD §2.1) — chèn qua token @NET (app người thân) / @NETE (máy NCT) / @NETC (CMS)
NET = ("Lỗi mạng / 5xx: khối lỗi “Không có kết nối mạng. Vui lòng thử lại.” + nút “Thử lại”; form giữ dữ liệu đã nhập "
       "(trừ mật khẩu).")
NETE = ("Chế độ NCT khi mất mạng: thao tác ghi vào hàng đợi offline (mang clientEventId chống trùng), màn hình vẫn phản hồi "
        "như thành công, dải nhỏ “Đang chờ mạng” ở chân màn; tự gửi bù khi có mạng.")
NETC = ("CMS: lỗi mạng hiển thị toast đỏ + nút “Thử lại”; phiên hết hạn sau 30 phút không thao tác (trừ NV đang trực — QT-03) "
        "→ SCR-C01.")

_HDR = re.compile(r"^\d+\.\d+(\.E\d+)?\s")


def norm(s):
    """Bỏ thụt lề nguồn, thay token, in đậm dòng tiêu đề luồng ('4.0 …', '4.1 …', '4.0.E1 …') như mẫu."""
    s = str(s).replace("@NETE", NETE).replace("@NETC", NETC).replace("@NET", NET)
    out = []
    for ln in s.strip().splitlines():
        ln = ln.strip()
        if _HDR.match(ln):
            ln = f"**{ln}**"
        out.append(ln)
    return "\n".join(out)


def br_rows(s):
    return [[c.strip() for c in ln.split(" | ")] for ln in str(s).strip().splitlines() if ln.strip()]


def _md_cells(line):
    return [c.strip().replace("\\|", "|").replace("`", "").replace("**", "")
            for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


def srs_rows(prefix, path=SRS):
    """Các dòng bảng markdown bắt đầu bằng `| <prefix>` → list ô (bỏ `**`, backtick, `\\|`)."""
    return [_md_cells(ln) for ln in open(path, encoding="utf-8") if ln.startswith("| " + prefix)]


def section_lines(path, start, stop):
    """Các dòng giữa dòng bắt đầu bằng `start` và dòng kế tiếp bắt đầu bằng `stop`."""
    out, on = [], False
    for ln in open(path, encoding="utf-8"):
        if ln.startswith(start):
            on = True
            continue
        if on and ln.startswith(stop):
            break
        if on:
            out.append(ln.rstrip("\n"))
    return out


# Dữ liệu suy ra từ nguồn: ưu tiên, kênh, gói, truy vết BRD (SRS §3.1) và màn hình theo FR (tiêu đề màn FSD)
FR_META = {int(r[0][3:]): r for r in srs_rows("FR-") if len(r) == 6}
FR_SCR = {}
for _ln in open(FSD, encoding="utf-8"):
    _m = re.match(r"### (SCR-[ECF]\d\d) — .*?\*\((FR-[^)]*)\)\*", _ln)
    if _m:
        for _n in re.findall(r"FR-(\d+)", _m.group(2)):
            FR_SCR.setdefault(int(_n), []).append(_m.group(1))

UC_DATA = []  # điền theo thứ tự usecases.json

# =====================================================================================================
# M1 — Ứng dụng, tài khoản & liên kết
# =====================================================================================================
UC_DATA += [
dict(n=1, pa="Người thân (chưa có tài khoản)", sa="Không có",
trg="Người dùng ở Chế độ NCT bấm “Đăng nhập người thân” rồi chọn “Đăng ký” trên màn hình Đăng nhập (SCR-F01).",
desc="Là người thân của NCT, tôi muốn tự đăng ký tài khoản bằng số điện thoại và mật khẩu để tạo hồ sơ NCT hoặc tham gia theo dõi NCT bằng mã mời. Kết quả: tài khoản ACTIVE, có bản ghi đồng ý 3 văn bản và được đăng nhập tự động.",
pre="""PRE-1. App ElderCare đã cài trên điện thoại Android, có kết nối mạng.
PRE-2. Người dùng chưa đăng nhập (app đang ở Chế độ NCT).""",
post="""POST-1. Tài khoản người thân (users) ACTIVE, mật khẩu lưu dạng băm có salt.
POST-2. Bản ghi đồng ý (consents) lưu thời điểm và phiên bản của 3 văn bản.
POST-3. Người dùng được đăng nhập, chuyển tới Kiểm tra sẵn sàng (UC-08).
POST-4. Thất bại: không tạo dữ liệu nào.""",
nf="""1.0 Đăng ký tài khoản người thân
1. Người dùng chọn “Đăng ký” trên SCR-F01.
2. Hệ thống hiển thị form Đăng ký (SCR-F02).
3. Người dùng nhập Họ tên, Số điện thoại, Mật khẩu, Nhập lại mật khẩu.
4. Hệ thống kiểm tra từng trường khi rời ô (UC01-BR2). (xem 1.0.E3)
5. Người dùng tick đủ 3 ô: Điều khoản sử dụng, Chính sách xử lý dữ liệu cá nhân nhạy cảm, Tuyên bố miễn trừ (“ElderCare không chẩn đoán bệnh và không thay thế dịch vụ cấp cứu 115”).
6. Hệ thống bật nút “Đăng ký” khi đủ 3 tick.
7. Người dùng bấm “Đăng ký”.
8. Hệ thống kiểm tra SĐT chưa tồn tại, tạo tài khoản, lưu đồng ý, đăng nhập (UC-02). (xem 1.0.E1, 1.0.E2)
9. Hệ thống chuyển tới Kiểm tra sẵn sàng (SCR-F04 — UC-08), sau đó Trang chủ (SCR-F05) trống với 2 nút “Thêm người cao tuổi” (UC-04) và “Nhập mã mời” (UC-05).""",
af="Không có",
ex="""1.0.E1 Số điện thoại đã được đăng ký — AUTH_PHONE_EXISTS
1. Hệ thống hiển thị “Số điện thoại đã được đăng ký. Vui lòng đăng nhập.”; không tạo bản ghi nào.
1.0.E2 Quá 5 lần đăng ký / IP / giờ — RATE_LIMITED
1. Hệ thống hiển thị “Bạn thao tác quá nhanh. Vui lòng thử lại sau.” và khóa nút 30 giây.
1.0.E3 Dữ liệu không hợp lệ — VALIDATION_ERROR
1. Hệ thống hiển thị lỗi dưới từng ô theo V-NAME / V-PHONE / V-PASS hoặc “Mật khẩu nhập lại không khớp”; giữ dữ liệu đã nhập.
1.0.E4 Mất kết nối mạng
1. Hệ thống hiển thị “Không có kết nối mạng. Vui lòng thử lại.”, giữ dữ liệu đã nhập (trừ mật khẩu).""",
fq="Mỗi người thân 1 lần; quy mô demo khoảng 50 tài khoản (D-07).",
rules="QT-01, QT-02, V-NAME, V-PHONE, V-PASS, UC01-BR1, UC01-BR2",
oth="""API: POST /auth/register. NFR-15 (HTTPS), NFR-17 (mật khẩu băm), NFR-19 (≤ 5 đăng ký/IP/giờ).
Giới hạn đã biết của bản demo (T-07, RT-09): không xác thực quyền sở hữu SĐT bằng OTP.""",
asm="Ba văn bản điều khoản đã được ban hành và có số phiên bản; thiết bị có Google Play Services (DE-3).",
br="""UC01-BR1 | Đồng ý bắt buộc | Không tạo tài khoản khi chưa tick đủ 3 ô đồng ý; lưu thời điểm và phiên bản từng văn bản đã đồng ý.
UC01-BR2 | Kiểm tra dữ liệu | Họ tên: V-NAME. SĐT: V-PHONE, duy nhất trong users. Mật khẩu: V-PASS. Nhập lại mật khẩu phải trùng (“Mật khẩu nhập lại không khớp”)."""),

dict(n=2, pa="Người thân", sa="Không có",
trg="Người dùng bấm “Đăng nhập người thân” trên SCR-E01 hoặc nút nhỏ ở góc SCR-E04; hoặc mở app khi đã có phiên người thân; hoặc bấm “Đăng xuất” ở SCR-F29.",
desc="Là người thân, tôi muốn đăng nhập bằng SĐT và mật khẩu để chuyển app sang Chế độ người thân, và đăng xuất để trả app về Chế độ NCT. App ElderCare là một app duy nhất hai chế độ (D-20): không đăng nhập = Chế độ NCT.",
pre="""PRE-1. Tài khoản người thân đã tồn tại (UC-01).
PRE-2. Thiết bị có kết nối mạng.""",
post="""POST-1. Phiên mới (access token + refresh token), app ở Chế độ người thân (SCR-F05), push token của thiết bị được đăng ký.
POST-2. Đăng xuất: phiên bị hủy, push token gỡ khỏi thiết bị, app về Chế độ NCT (SCR-E01 nếu máy chưa gắn, SCR-E04 nếu đã gắn).
POST-3. Bộ đếm đăng nhập sai được đặt lại khi đăng nhập thành công.""",
nf="""2.0 Đăng nhập người thân
1. Khi mở app, hệ thống chọn chế độ theo UC02-BR1.
2. Người dùng bấm “Đăng nhập người thân” (SCR-E01 hoặc góc SCR-E04).
3. Hệ thống hiển thị SCR-F01 (có nút “Quay lại chế độ người cao tuổi”).
4. Người dùng nhập SĐT, mật khẩu và bấm “Đăng nhập”.
5. Hệ thống kiểm tra thông tin và trạng thái ACTIVE. (xem 2.0.E1 – 2.0.E4, 2.2)
6. Hệ thống tạo phiên, đăng ký push token (PUT /me/push-token).
7. Tài khoản có cờ bắt buộc đổi mật khẩu → chuyển 2.1; ngược lại → SCR-F05.""",
af="""2.1 Bắt buộc đổi mật khẩu
1. Hệ thống chuyển tới SCR-F03 (không quay lại được); người dùng đổi mật khẩu theo UC-03.
2. Quay lại bước 7 → SCR-F05.

2.2 Khôi phục tài khoản đang chờ xóa
1. Hệ thống trả AUTH_PENDING_DELETE và hỏi “Tài khoản đang chờ xóa. Bạn có muốn khôi phục?”.
2. Người dùng chọn “Có” → hệ thống khôi phục tài khoản (UC-07) và đăng nhập; quay lại bước 6.

2.3 Đăng xuất
1. Người dùng bấm “Đăng xuất” ở SCR-F29 và xác nhận.
2. Hệ thống hủy phiên, gỡ push token của thiết bị → về Chế độ NCT (SCR-E01 nếu máy chưa gắn, SCR-E04 nếu đã gắn).

2.4 Đăng nhập trên máy NCT đã gắn
1. Được phép (vd để xem hồ sơ); dịch vụ nền Chế độ NCT vẫn chạy (QT-07); thiết bị không đăng ký nhận ALARM người thân.
2. Có sự kiện → SCR-E05 hiện đè lên mọi màn.
3. Phiên tự đăng xuất sau 10 phút không thao tác hoặc khi đóng app (QT-03) → về SCR-E04.""",
ex="""2.0.E1 Sai SĐT hoặc mật khẩu — AUTH_INVALID
1. Hệ thống hiển thị “Số điện thoại hoặc mật khẩu không đúng”, tăng bộ đếm sai.
2.0.E2 Sai liên tiếp CFG-22 lần — AUTH_TEMP_LOCKED
1. Hệ thống khóa tạm CFG-23 phút: “Bạn đã nhập sai quá nhiều lần. Vui lòng thử lại sau {n} phút.”; lần nhập đúng trong thời gian khóa vẫn bị từ chối.
2.0.E3 Tài khoản bị Admin khóa — AUTH_LOCKED
1. Hệ thống hiển thị “Tài khoản đã bị khóa. Vui lòng liên hệ quản trị viên.”
2.0.E4 Mất kết nối mạng
1. Hệ thống hiển thị “Không có kết nối mạng. Vui lòng thử lại.”, giữ SĐT đã nhập.""",
fq="Khoảng 1 lần / 30 ngày / thiết bị (phiên giữ 30 ngày); khoảng 50 người thân ở quy mô demo.",
rules="QT-03, QT-07, V-PHONE, UC02-BR1",
oth="""API: POST /auth/login, POST /auth/refresh, POST /auth/logout, PUT /me/push-token. NFR-15, NFR-19 (CFG-22/23 chống dò mật khẩu).
Access token 15 phút + refresh token xoay vòng; phiên hết hạn → app tự làm mới 1 lần, thất bại → SCR-F01.""",
asm="Thiết bị có Google Play Services để nhận push (DE-3).",
br="""UC02-BR1 | Chọn chế độ khi mở app | Máy chưa gắn + có phiên người thân hợp lệ → SCR-F05; máy chưa gắn + không có phiên → SCR-E01 (mã QR + nút “Đăng nhập người thân”); máy đã gắn làm máy NCT → SCR-E04 (phiên người thân không được nhớ)."""),

dict(n=3, pa="Người thân, Nhân viên theo dõi, Chuyên viên y tế", sa="Admin (đặt lại mật khẩu trên CMS)",
trg="""(a) Người dùng bấm “Quên mật khẩu” trên SCR-F01; hoặc
(b) Người dùng chọn “Đổi mật khẩu” (SCR-F03 trên app, mục “Tài khoản” trên CMS); hoặc
(c) Hệ thống bắt buộc đổi mật khẩu sau khi đăng nhập bằng mật khẩu tạm.""",
desc="Là người thân hoặc nhân sự CMS, tôi muốn lấy lại quyền truy cập khi quên mật khẩu (qua Admin, không OTP ở bản demo — T-07) và tự đổi mật khẩu để giữ an toàn tài khoản.",
pre="""PRE-1. Tài khoản tồn tại.
PRE-2. Với đổi mật khẩu: người dùng đã đăng nhập (kể cả phiên bị giới hạn PASSWORD_CHANGE_REQUIRED).""",
post="""POST-1. Đổi thành công: mật khẩu mới lưu dạng băm, xóa cờ bắt buộc đổi, đăng xuất các phiên khác, giữ phiên hiện tại.
POST-2. Đặt lại: sinh mật khẩu tạm 12 ký tự (hiển thị một lần cho Admin), bật cờ bắt buộc đổi, đăng xuất mọi phiên.""",
nf="""3.0 Đổi mật khẩu
1. Người dùng mở “Đổi mật khẩu” (SCR-F03 / CMS “Tài khoản”).
2. Người dùng nhập Mật khẩu hiện tại (hoặc mật khẩu tạm), Mật khẩu mới, Nhập lại.
3. Người dùng bấm “Lưu”.
4. Hệ thống kiểm tra mật khẩu hiện tại, V-PASS, mới khác cũ, nhập lại khớp. (xem 3.0.E1 – 3.0.E3)
5. Hệ thống lưu mật khẩu mới, xóa cờ bắt buộc đổi, đăng xuất các phiên khác, thông báo “Đã đổi mật khẩu”.""",
af="""3.1 Quên mật khẩu (không OTP)
1. Người dùng bấm “Quên mật khẩu” trên SCR-F01.
2. Hệ thống hiển thị “Vui lòng liên hệ quản trị viên để đặt lại mật khẩu” + SĐT/email hỗ trợ (cấu hình hệ thống).
3. Người dùng gọi Admin; Admin xác minh người yêu cầu qua điện thoại rồi đặt lại trên CMS: người thân ở SCR-C08 (UC-81), nhân sự CMS ở SCR-C12 (UC-80).
4. Hệ thống sinh mật khẩu tạm 12 ký tự hiển thị một lần, bật cờ bắt buộc đổi, đăng xuất mọi phiên.
5. Người dùng đăng nhập bằng mật khẩu tạm → hệ thống buộc thực hiện luồng 3.0.""",
ex="""3.0.E1 Mật khẩu hiện tại không đúng — AUTH_WRONG_PASSWORD
1. Hệ thống hiển thị “Mật khẩu hiện tại không đúng”; lần sai được tính vào CFG-22.
3.0.E2 Mật khẩu mới trùng mật khẩu hiện tại
1. Hệ thống hiển thị “Mật khẩu mới phải khác mật khẩu hiện tại”.
3.0.E3 Mật khẩu mới không hợp lệ / nhập lại không khớp — VALIDATION_ERROR
1. Hệ thống hiển thị thông báo V-PASS hoặc “Mật khẩu nhập lại không khớp”.
3.0.E4 Đăng nhập bằng mật khẩu tạm — PASSWORD_CHANGE_REQUIRED
1. Mọi API trừ đổi mật khẩu trả PASSWORD_CHANGE_REQUIRED cho tới khi đổi xong.""",
fq="Thấp: vài lần/năm/người dùng; mỗi nhân sự CMS mới bắt buộc đổi 1 lần.",
rules="QT-02, V-PASS, UC03-BR1",
oth="""API: POST /auth/change-password, POST /admin/auth/change-password, POST /admin/users/{id}/reset-password, POST /admin/cms-users/{id}/reset-password.
Thao tác đặt lại mật khẩu của Admin được ghi nhật ký (UC-89).""",
asm="SĐT/email hỗ trợ đã được cấu hình; Admin có quy trình xác minh người yêu cầu qua điện thoại.",
br="""UC03-BR1 | Đặt lại mật khẩu bởi Admin | Chỉ sau khi xác minh người yêu cầu qua điện thoại; mật khẩu tạm 12 ký tự hiển thị một lần, bật cờ bắt buộc đổi, đăng xuất mọi phiên."""),

dict(n=4, pa="Người thân", sa="NCT (trên máy NCT)",
trg="Người thân bấm “Thêm người cao tuổi” trên SCR-F05 (phần A); máy NCT chưa gắn mở app ở Chế độ NCT và hiện mã QR, người thân bấm “Gắn điện thoại người cao tuổi” trên SCR-F09 (phần B).",
desc="Là người thân, tôi muốn tạo hồ sơ NCT và gắn điện thoại của NCT bằng cách quét mã QR hiện trên máy NCT (D-21), để NCT không cần tài khoản vẫn được giám sát và dùng SOS. NCT xác nhận đồng ý trên chính máy của mình.",
pre="""PRE-1. Người thân đã đăng nhập trên máy của mình; đang theo dõi ít hơn 10 NCT.
PRE-2. Máy NCT là điện thoại Android đã cài app, ở Chế độ NCT, chưa gắn; cả hai máy có mạng.""",
post="""POST-1. Hồ sơ NCT (elders) gói FREE; người tạo có liên kết ACTIVE, là liên hệ SOS số 1; đồng ý giám hộ được lưu.
POST-2. Máy NCT có khóa thiết bị (elder_devices); NCT đã đồng ý → hồ sơ ACTIVE, dịch vụ nền chạy, máy ở SCR-E04.
POST-3. Mọi người thân nhận NOTI “Đã gắn điện thoại của {tên}”.""",
nf="""4.0 Tạo hồ sơ NCT (phần A)
1. Người thân bấm “Thêm người cao tuổi” → SCR-F06.
2. Người thân nhập họ tên, ngày sinh, giới tính, SĐT của NCT, địa chỉ nhà, khu vực, ảnh (tùy chọn) (UC04-BR1).
3. Người thân tick xác nhận giám hộ / đã được NCT đồng ý cho ElderCare xử lý dữ liệu sức khỏe, hình ảnh camera, dữ liệu cảm biến.
4. Người thân đặt PIN 4 số cho Cài đặt Chế độ NCT (nhập 2 lần).
5. Hệ thống tạo hồ sơ CHO_GHEP, gói FREE; liên kết người tạo ACTIVE; thêm người tạo làm liên hệ SOS số 1; lưu đồng ý → SCR-F09 với thẻ “Gắn điện thoại người cao tuổi”. (xem 4.0.E1)

4.1 Gắn máy NCT bằng QR (phần B)
1. Máy NCT mở app lần đầu (không đăng nhập); hệ thống cấp pairCode (dùng 1 lần, hiệu lực CFG-21 phút) + pollToken; SCR-E01 hiện mã QR, mã chữ 8 ký tự, đồng hồ hiệu lực, giọng nói “Hãy nhờ người thân quét mã này”. (xem 4.1.E1)
2. Máy NCT hỏi kết quả mỗi 3 giây; mã hết hạn → tự xin mã mới, QR đổi.
3. Người thân trên máy mình mở SCR-F07, quét QR (hoặc “Nhập mã thủ công”).
4. Hệ thống kiểm tra quyền, mã hợp lệ, hồ sơ chưa có máy (QT-06) → tạo khóa thiết bị, đánh dấu mã đã dùng; SCR-F07 hiện “Đã gắn. Hãy đưa máy cho {tên} để xác nhận.” (xem 4.1.E2 – 4.1.E4)
5. Máy NCT nhận deviceKey, lưu vào kho bảo mật → SCR-E02 (chữ to + giọng nói giới thiệu ElderCare).
6. NCT bấm “TÔI ĐỒNG Ý”. (xem 4.1.E5)
7. Hệ thống chuyển hồ sơ ACTIVE; máy NCT chạy SCR-E03 kiểm tra quyền (UC-08) → SCR-E04, bật dịch vụ nền; NOTI mọi người thân.""",
af="""4.2 Gỡ máy NCT
1. Người thân (SCR-F28) hoặc Admin (UC-81) chọn gỡ máy, xác nhận “Sau khi gỡ, {tên} không được giám sát cho tới khi gắn máy mới.”
2. Hệ thống thu hồi khóa thiết bị, hồ sơ về CHO_GHEP (dừng mọi giám sát), máy về SCR-E01; NOTI mọi người thân.""",
ex="""4.0.E1 Người thân đã theo dõi 10 NCT — LINK_LIMIT_RELATIVE
1. Hệ thống hiển thị “Bạn đã theo dõi tối đa 10 người cao tuổi.”
4.1.E1 Máy NCT không có mạng
1. SCR-E01 hiện “Cần kết nối Internet để gắn máy” + nút “Thử lại”; không hiện QR.
4.1.E2 Mã sai / hết hạn / đã dùng — PAIR_CODE_EXPIRED
1. SCR-F07 hiện “Mã đã hết hạn hoặc không đúng. Mã trên điện thoại người cao tuổi tự đổi — hãy quét lại.”
4.1.E3 Hồ sơ đã có máy NCT khác — DEVICE_ALREADY_BOUND
1. SCR-F07 hỏi “{tên} đang dùng máy {model}, gắn lúc {thời điểm}. Thay bằng máy này?”.
2. Đồng ý → gửi lại với replace = true: máy cũ bị thu hồi khóa (nhận DEVICE_REVOKED, về SCR-E01), máy mới được gắn; NOTI mọi người thân.
4.1.E4 Người quét không có liên kết ACTIVE với hồ sơ — FORBIDDEN
4.1.E5 NCT bấm “Không đồng ý”
1. Hồ sơ CHO_DONG_Y: không giám sát, SOS không hoạt động; SCR-E02 giữ nút “TÔI ĐỒNG Ý” và dòng “Bạn có thể đổi ý bất cứ lúc nào”.
2. NOTI mọi người thân “{tên} chưa đồng ý sử dụng ElderCare”.""",
fq="1 lần cho mỗi NCT (gắn lại khi đổi máy); quy mô demo 20 hồ sơ NCT.",
rules="QT-06, QT-07, V-NAME, V-PHONE, V-IMG, V-PIN, UC04-BR1, UC04-BR2",
oth="""API: GET|POST /elders, POST /elder/pair-codes, GET /elder/pair-codes/{pollToken}, POST /elders/{id}/bind-device, POST /elder/consent, DELETE /elders/{id}/device.
NFR-16 (khóa thiết bị thu hồi được; pollToken chỉ dùng bởi máy đã xin mã), NFR-19 (≤ 10 lần xin mã QR/IP/giờ).""",
asm="Người thân thao tác hộ NCT khi cài app và cấp quyền trên máy NCT.",
br="""UC04-BR1 | Kiểm tra dữ liệu hồ sơ | Họ tên V-NAME; ngày sinh 01/01/1900 – hôm nay; giới tính Nam/Nữ/Khác; SĐT NCT V-PHONE (không cần duy nhất); địa chỉ 5–255 ký tự; khu vực là mục danh mục đang hiển thị; ảnh V-IMG; xác nhận giám hộ bắt buộc; PIN V-PIN nhập 2 lần trùng; mã nhập tay 8 ký tự chữ in hoa + số.
UC04-BR2 | Trạng thái hồ sơ | Tạo → CHO_GHEP; gắn máy + NCT đồng ý → ACTIVE; gắn máy + NCT không đồng ý → CHO_DONG_Y (→ ACTIVE khi NCT đồng ý); gỡ máy → CHO_GHEP; xóa hồ sơ → PENDING_DELETE (UC-07). Giám sát (camera, điện thoại, vòng, SOS) chỉ chạy khi hồ sơ ACTIVE."""),

dict(n=5, pa="Người thân", sa="Không có",
trg="Người thân bấm “Mời người thân” trên SCR-F10; người được mời mở SCR-F08 để nhập/quét mã; hoặc người thân chọn gỡ người khác / “Rời”.",
desc="Là người thân, tôi muốn mời thêm người thân khác cùng theo dõi NCT bằng mã mời và quản lý danh sách người thân. Mọi người thân ACTIVE ngang quyền (D-16, QT-04).",
pre="""PRE-1. Người mời có liên kết ACTIVE với NCT.
PRE-2. Người được mời đã có tài khoản người thân và đã đăng nhập.""",
post="""POST-1. Mời thành công: liên kết ACTIVE mới; người mới được thêm vào cuối danh sách liên hệ SOS (nếu chưa đủ 5); nhận báo động / PRIORITY từ sự kiện kế tiếp.
POST-2. Gỡ / rời: liên kết REVOKED, gỡ khỏi liên hệ SOS và danh sách người nhận báo động ngay (QT-13).""",
nf="""5.0 Mời người thân
1. Người thân mở SCR-F10 (danh sách: tên, SĐT che, ngày liên kết, nhãn “Bạn”) và bấm “Mời người thân”.
2. Hệ thống sinh mã 6 số + QR (hiệu lực CFG-21 phút, dùng 1 lần).
3. Người thân gửi mã qua kênh ngoài (Zalo, gọi điện).
4. Người được mời mở SCR-F08, nhập hoặc quét mã.
5. Hệ thống kiểm tra mã và giới hạn (xem 5.0.E1 – 5.0.E4) → tạo liên kết ACTIVE, thêm vào cuối liên hệ SOS (nếu chưa đủ 5).
6. Hệ thống gửi NOTI tới các người thân khác “{tên} đã tham gia theo dõi {NCT}”.""",
af="""5.1 Gỡ người thân khác / tự rời
1. Người thân chọn “Gỡ” một người (hoặc “Rời”) trên SCR-F10.
2. Hệ thống hỏi “Sau khi gỡ, {tên} không còn xem hồ sơ và không nhận báo động của {NCT}.”
3. Người thân xác nhận → liên kết REVOKED, gỡ khỏi liên hệ SOS và người nhận báo động ngay; NOTI người bị gỡ và các người thân còn lại. (xem 5.1.E1)""",
ex="""5.0.E1 Mã sai / hết hạn — LINK_CODE_INVALID
1. Hệ thống hiển thị “Mã mời không đúng hoặc đã hết hạn”.
5.0.E2 Đã liên kết — LINK_EXISTS
1. Hệ thống hiển thị “Bạn đã theo dõi {NCT}”.
5.0.E3 NCT đủ 10 người thân — LINK_LIMIT_ELDER
1. Hệ thống hiển thị “Mỗi người cao tuổi tối đa 10 người thân”.
5.0.E4 Người được mời đã theo dõi 10 NCT — LINK_LIMIT_RELATIVE
5.1.E1 Người thân duy nhất còn lại — LAST_RELATIVE
1. Hệ thống hiển thị “Bạn là người thân duy nhất của {NCT}. Chỉ có thể xóa hồ sơ.”""",
fq="Vài lần cho mỗi NCT khi bắt đầu dùng; thỉnh thoảng gỡ / rời.",
rules="QT-04, QT-05, QT-13",
oth="""API: GET /elders/{id}/members, POST /elders/{id}/invites, POST /links/join, DELETE /elders/{id}/members/{userId}.
Người bị gỡ trong lúc sự kiện Free đang ALERTING không nhận lần lặp chuông kế tiếp.""",
asm="Người thân gửi mã mời cho nhau qua kênh ngoài hệ thống (Zalo, gọi điện).",
br="""UC05-BR1 | Mã mời | Mã 6 số + QR, hiệu lực CFG-21 phút, dùng 1 lần; liên kết ngay khi nhập đúng (người mời đã đồng ý thay NCT).
UC05-BR2 | Giới hạn liên kết | Mỗi NCT tối đa 10 người thân; mỗi người thân theo dõi tối đa 10 NCT."""),

dict(n=6, pa="Người thân", sa="NCT (máy NCT nhận danh sách đồng bộ)",
trg="Người thân mở “Liên hệ SOS” (SCR-F11) để thêm, sửa, xóa hoặc đổi thứ tự liên hệ.",
desc="Là người thân, tôi muốn quản lý danh sách liên hệ SOS có thứ tự của NCT, để khi NCT bấm SOS máy NCT gọi đúng người (gói Free gọi liên hệ số 1; gói Premium gọi tổng đài CFG-19 và dùng danh sách cho nút “Gọi người tiếp theo”).",
pre="PRE-1. Người thân có liên kết ACTIVE với NCT.",
post="""POST-1. Danh sách 1–5 liên hệ được lưu đúng thứ tự.
POST-2. Danh sách đồng bộ xuống máy NCT ≤ 1 phút và lưu cục bộ để gọi được khi mất mạng dữ liệu.""",
nf="""6.0 Quản lý liên hệ SOS
1. Người thân mở SCR-F11; hệ thống hiển thị danh sách theo thứ tự, liên hệ số 1 gắn nhãn “Liên hệ ưu tiên”.
2. Người thân thêm liên hệ: chọn người thân đã liên kết, hoặc nhập liên hệ ngoài app (họ tên, SĐT, quan hệ).
3. Người thân kéo-thả đổi thứ tự hoặc xóa liên hệ.
4. Người thân bấm “Lưu”; hệ thống gửi cả danh sách (PUT /elders/{id}/sos-contacts) và kiểm tra. (xem 6.0.E1 – 6.0.E3)
5. Hệ thống lưu, đồng bộ xuống máy NCT (push dữ liệu im lặng + GET /elder/me) ≤ 1 phút.""",
af="Không có",
ex="""6.0.E1 Trùng SĐT — SOS_CONTACT_INVALID
1. Hệ thống hiển thị “Số điện thoại này đã có trong danh sách”.
6.0.E2 Xóa liên hệ cuối cùng — SOS_CONTACT_INVALID
1. Hệ thống hiển thị “Cần ít nhất 1 liên hệ khẩn cấp”.
6.0.E3 Quá 5 liên hệ
1. Hệ thống hiển thị “Tối đa 5 liên hệ khẩn cấp”.""",
fq="Thiết lập 1 lần cho mỗi NCT, sửa khi có thay đổi.",
rules="QT-04, QT-16, V-NAME, V-PHONE, UC06-BR1",
oth="Liên hệ SOS ngoài app chỉ nhận cuộc gọi SOS, không nhận báo động (QT-13). Danh sách hiển thị trên thẻ y tế (UC-61) và màn xử lý ca (UC-52).",
asm="Không có",
br="""UC06-BR1 | Danh sách liên hệ SOS | Có thứ tự, 1–5 liên hệ; mỗi liên hệ là người thân đã liên kết hoặc liên hệ ngoài app (họ tên V-NAME, SĐT V-PHONE, quan hệ ≤ 30 ký tự); không trùng SĐT. Liên hệ số 1 là liên hệ ưu tiên."""),

dict(n=7, pa="Người thân", sa="Bộ hẹn giờ (jobs) — xóa vĩnh viễn khi hết CFG-24",
trg="Người thân chọn “Xóa tài khoản” ở SCR-F29 hoặc “Xóa hồ sơ” ở SCR-F28.",
desc="Là người thân, tôi muốn xóa tài khoản của mình hoặc xóa hồ sơ NCT cùng toàn bộ dữ liệu, có thời gian chờ CFG-24 ngày để khôi phục, đáp ứng quyền xóa dữ liệu theo Luật BVDLCN 2025 / NĐ 13/2023.",
pre="""PRE-1. Người thân đã đăng nhập.
PRE-2. Với xóa hồ sơ: người thân có liên kết ACTIVE với NCT (mọi người thân ngang quyền — QT-04).""",
post="""POST-1. Tài khoản / hồ sơ ở PENDING_DELETE trong CFG-24 ngày; hết hạn → xóa vĩnh viễn.
POST-2. Giao dịch thanh toán giữ lại ở dạng ẩn danh; nhật ký truy cập ẩn danh hóa (QT-35).""",
nf="""7.0 Xóa hồ sơ NCT
1. Người thân chọn “Xóa hồ sơ” ở SCR-F28.
2. Hệ thống yêu cầu nhập mật khẩu và gõ đúng tên NCT; NCT Premium → cảnh báo thêm “Gói Premium còn đến {ngày} sẽ không được hoàn tiền; vòng tay cần trả lại trung tâm.” (xem 7.0.E1 – 7.0.E3)
3. Người thân xác nhận.
4. Hệ thống chuyển hồ sơ PENDING_DELETE: dừng giám sát camera, ngắt vòng tay, thu hồi máy NCT, hủy lượt chăm sóc chưa thực hiện (lượt trả phí → danh sách chờ hoàn tiền — QT-33), gỡ phân công, đưa vòng tay vào danh sách “Cần thu hồi”.
5. Hệ thống gửi NOTI mọi người thân và NV/CV phụ trách.
6. Hết CFG-24 ngày, Bộ hẹn giờ (job PURGE) xóa vĩnh viễn hồ sơ, hồ sơ sức khỏe, báo cáo tuần, sự kiện, ảnh/clip, chỉ số, lịch chăm sóc.""",
af="""7.1 Xóa tài khoản người thân
1. Người thân chọn “Xóa tài khoản” ở SCR-F29, nhập mật khẩu.
2. Là người thân duy nhất của hồ sơ nào → bắt buộc xóa hồ sơ đó trước (LAST_RELATIVE); còn người thân khác → chỉ gỡ liên kết của mình.
3. Hệ thống chuyển tài khoản PENDING_DELETE CFG-24 ngày, rồi xóa vĩnh viễn.

7.2 Khôi phục trong thời gian chờ
1. Tài khoản: đăng nhập lại và chọn khôi phục (UC-02, luồng 2.2).
2. Hồ sơ NCT: người đã yêu cầu xóa chọn khôi phục; liên kết người thân khác không tự khôi phục; gói Premium vẫn tính hạn trong thời gian chờ.""",
ex="""7.0.E1 Hồ sơ đang có ca sự cố chưa đóng — ELDER_HAS_OPEN_CASE
1. Hệ thống hiển thị “Đang có sự cố chưa xử lý xong. Vui lòng thử lại sau khi ca được đóng.”
7.0.E2 Sai mật khẩu — AUTH_WRONG_PASSWORD
7.0.E3 Tên gõ không khớp
1. Hệ thống hiển thị “Tên không khớp”.""",
fq="Rất thấp (khi ngừng sử dụng dịch vụ).",
rules="QT-04, QT-05, QT-33, QT-35",
oth="""API: DELETE /me, DELETE /elders/{id}, POST /elders/{id}/restore. NFR-20 (quyền riêng tư).""",
asm="Không có",
br="""UC07-BR1 | Thời gian chờ xóa | Tài khoản và hồ sơ ở PENDING_DELETE trong CFG-24 ngày (mặc định 30) trước khi xóa vĩnh viễn; trong thời gian này có thể khôi phục.
UC07-BR2 | Dữ liệu giữ lại | Giao dịch thanh toán giữ ở dạng ẩn danh phục vụ đối soát; nhật ký truy cập được ẩn danh hóa, không xóa."""),

dict(n=8, pa="Người thân", sa="NCT (máy NCT tự kiểm tra quyền)",
trg="Lần đầu vào mỗi chế độ trên thiết bị; mỗi lần mở app khi còn mục chưa đạt; máy NCT: khi gắn máy và mỗi ngày 1 lần; người thân bấm “Thử báo động”.",
desc="Là người thân, tôi muốn kiểm tra điện thoại của mình và máy NCT đã cấp đủ quyền (thông báo toàn màn hình, bỏ tối ưu pin, âm thanh khi Không làm phiền, cảm biến, Bluetooth…) và thử báo động, để chắc chắn báo động và phát hiện ngã hoạt động khi có sự cố.",
pre="PRE-1. Người thân đã đăng nhập, hoặc máy NCT đã gắn (UC-04).",
post="""POST-1. Trạng thái từng quyền được ghi nhận (máy NCT gửi lên server).
POST-2. Còn mục chưa đạt → banner đỏ trên SCR-F05 (máy người thân) hoặc NOTI mọi người thân (máy NCT).""",
nf="""8.0 Kiểm tra sẵn sàng trên máy người thân (SCR-F04)
1. Hệ thống hiển thị 3 mục: thông báo + thông báo toàn màn hình / trên màn hình khóa; bỏ tối ưu pin; phát âm thanh khi Không làm phiền, kèm trạng thái ✔/✘.
2. Người thân bấm “Khắc phục” ở mục ✘; hệ thống mở trang cài đặt tương ứng kèm hướng dẫn theo hãng máy.
3. Người thân cấp quyền rồi quay lại; hệ thống đọc lại trạng thái.
4. Người thân bấm “Thử trên máy tôi” (POST /me/test-alarm).
5. Sau 5 giây máy nhận ALARM nhãn “THỬ” (SCR-F15).
6. Người thân bấm “Tiếp tục” → SCR-F05. (xem 8.0.E1)""",
af="""8.1 Kiểm tra trên máy NCT (SCR-E03)
1. Sau khi NCT đồng ý (UC-04) hoặc từ Cài đặt có PIN (SCR-E06), máy NCT hiển thị danh sách quyền: 3 mục chung + gọi điện, vị trí, cảm biến chuyển động / dịch vụ nền liên tục, Bluetooth (Premium), giọng nói tiếng Việt.
2. Người thân thao tác hộ bấm “Cấp quyền” từng mục; máy NCT gửi trạng thái lên server (PUT /elder/permissions).
3. Mỗi ngày 1 lần dịch vụ nền tự kiểm; mục chưa đạt → NOTI mọi người thân “Điện thoại của {NCT} chưa cấp quyền {mục}” và hiện trên SCR-C02 (NCT Premium).

8.2 Thử trên máy NCT
1. Người thân bấm “Thử trên máy người cao tuổi” ở SCR-F28 (hoặc “Thử báo động” ở SCR-E06).
2. Máy NCT hiện SCR-E05 thử (chuông, giọng nói, nút “TÔI ỔN”, nhãn “THỬ”); không tạo sự kiện, không báo ai, không tạo ca.""",
ex="""8.0.E1 Người thân bỏ qua mục chưa đạt
1. Hệ thống cho tiếp tục và hiện banner đỏ trên SCR-F05 “Bạn có thể không nhận được báo động. Bấm để khắc phục.”
8.1.E1 Máy NCT không có giọng đọc tiếng Việt
1. SCR-E03 hiện mục “Giọng nói tiếng Việt” ✘ kèm nút mở cài đặt chuyển văn bản thành giọng nói.""",
fq="1 lần khi cài trên mỗi thiết bị; tự kiểm lại mỗi lần mở app (còn mục chưa đạt) và mỗi ngày 1 lần trên máy NCT.",
rules="UC08-BR1, UC08-BR2",
oth="""API: POST /me/test-alarm, POST /elders/{id}/test-alarm, PUT /elder/permissions.
Giảm thiểu rủi ro R-02 / RT-08 (hãng điện thoại chặn chạy nền). NFR-22 (thử trên Samsung, Xiaomi, Oppo, Vivo).""",
asm="Người dùng có quyền thay đổi cài đặt trên máy; hướng dẫn theo các hãng phổ biến đã soạn sẵn.",
br="""UC08-BR1 | Danh sách quyền | Máy người thân: 3 mục (thông báo toàn màn hình, bỏ tối ưu pin, âm thanh khi Không làm phiền). Máy NCT: thêm gọi điện, vị trí, cảm biến chuyển động / dịch vụ nền, Bluetooth (Premium), giọng nói tiếng Việt.
UC08-BR2 | Báo động thử | Nhãn “THỬ”; không tạo sự kiện, không gửi tới người khác, không tạo ca."""),

dict(n=9, pa="NCT", sa="Người thân (đổi PIN, thao tác Cài đặt hộ NCT)",
trg="Máy NCT đã gắn khởi động app / khởi động lại máy; NCT hoặc người thân giữ biểu tượng bánh răng 3 giây trên SCR-E04.",
desc="Là NCT, tôi muốn dùng một giao diện rất đơn giản (chữ to, nút to, giọng nói tiếng Việt, không nhập liệu) với nút SOS lớn; phần Cài đặt được bảo vệ bằng PIN để người thân thao tác hộ.",
pre="PRE-1. Máy NCT đã gắn với hồ sơ NCT (UC-04).",
post="""POST-1. Máy NCT ở SCR-E04, dịch vụ nền chạy liên tục.
POST-2. Vào Cài đặt thành công khi nhập đúng PIN.""",
nf="""9.0 Dùng Chế độ NCT
1. Máy NCT mở app (hoặc khởi động lại máy); dịch vụ nền tự chạy lại, hiển thị SCR-E04.
2. SCR-E04 hiển thị: nút SOS đỏ chiếm ≥ 1/2 màn hình; giờ, ngày; tên NCT; dòng trạng thái giám sát; (Premium) biểu tượng vòng tay + pin; dòng “Người hỗ trợ đang đến” khi có sự cố; dòng “Đang có người xem camera” khi có phiên xem; nút nhỏ “Đăng nhập người thân”; bánh răng ở góc.
3. Mọi thông báo trên SCR-E04/E05 được đọc bằng giọng nói tiếng Việt.
4. NCT chỉ thao tác 1 chạm (SOS: giữ 3 giây — UC-20); nút Back ở SCR-E04 không thoát app.""",
af="""9.1 Vào Cài đặt có PIN
1. Người dùng giữ bánh răng 3 giây.
2. Hệ thống yêu cầu PIN 4 số, so với PIN băm đã đồng bộ từ server (chạy được khi mất mạng). (xem 9.1.E1)
3. Đúng PIN → SCR-E06: Kiểm tra quyền (SCR-E03), Kết nối vòng tay (SCR-E07 — chỉ Premium), Thử báo động, Thông tin máy.

9.2 Đổi PIN
1. Người thân đổi PIN ở SCR-F28 (PUT /elders/{id}/settings-pin).
2. Hệ thống đồng bộ PIN băm xuống máy NCT ≤ 1 phút.""",
ex="""9.1.E1 Sai PIN 5 lần
1. Hệ thống khóa 15 phút: “Nhập sai quá nhiều lần. Thử lại sau 15 phút.”""",
fq="Liên tục (máy NCT luôn ở Chế độ NCT); vào Cài đặt thỉnh thoảng.",
rules="QT-07, V-PIN, UC09-BR1",
oth="""Màn hình Chế độ NCT: SCR-E01..SCR-E07. API: GET /elder/me, GET /elder/status. NFR-21 (khả dụng).
@NETE""",
asm="NCT được hướng dẫn dùng SOS ≤ 1 buổi (NFR-21).",
br="""UC09-BR1 | Giao diện Chế độ NCT | Chỉ 7 màn SCR-E01..E07; chữ ≥ 24sp, nút chính ≥ 96dp, tương phản ≥ 7:1, giọng nói tiếng Việt; không ô nhập liệu cho NCT; không xem hồ sơ, lịch sử, chỉ số chi tiết. Gói Free: SCR-E06 không có mục “Kết nối vòng tay”."""),
]

# =====================================================================================================
# M2 — Phát hiện sự cố
# =====================================================================================================
UC_DATA += [
dict(n=10, pa="Người thân", sa="Dịch vụ AI phát hiện ngã (nhận danh sách camera)",
trg="Người thân bấm “Thêm camera” hoặc chọn sửa / xóa một camera trên SCR-F12.",
desc="Là người thân, tôi muốn thêm, sửa, xóa camera IP (RTSP) trong nhà NCT để dịch vụ AI giám sát và phát hiện ngã.",
pre="""PRE-1. Người thân có liên kết ACTIVE; hồ sơ NCT ACTIVE.
PRE-2. Camera IP hỗ trợ RTSP, cùng mạng với máy xử lý AI (A-02).""",
post="""POST-1. Camera (cameras) lưu với mật khẩu mã hóa, trạng thái ONLINE, bắt đầu giám sát.
POST-2. Dịch vụ AI nhận danh sách camera mới ≤ 1 phút; NOTI người thân khác.""",
nf="""10.0 Thêm camera
1. Người thân bấm “Thêm camera” trên SCR-F12 (kèm hướng dẫn lấy địa chỉ RTSP theo hãng).
2. Hệ thống hiển thị SCR-F13; người thân nhập tên vị trí, địa chỉ RTSP hoặc IP + cổng, tên đăng nhập / mật khẩu camera.
3. Người thân bấm “Kiểm tra kết nối”.
4. Hệ thống thử kết nối (≤ 15 giây) và trả ảnh xem trước. (xem 10.0.E1)
5. Người thân tick “Camera không đặt trong phòng tắm/nhà vệ sinh” và bấm “Lưu”. (xem 10.0.E2, 10.0.E3)
6. Hệ thống lưu (mật khẩu mã hóa), báo dịch vụ AI ≤ 1 phút; NOTI người thân khác.""",
af="""10.1 Sửa camera
1. Đổi địa chỉ / thông tin đăng nhập → phải “Kiểm tra kết nối” lại trước khi lưu.

10.2 Xóa camera
1. Hệ thống dừng đọc luồng ngay; ảnh/clip cũ giữ tới hết CFG-07.""",
ex="""10.0.E1 Không kết nối được / sai đăng nhập / quá 15 giây — CAM_CONNECT_FAIL
1. Hệ thống hiển thị “Không kết nối được camera. Kiểm tra camera đã bật, cùng mạng và thông tin đăng nhập.”, khóa nút Lưu.
10.0.E2 Đủ 4 camera — CAM_LIMIT
1. Hệ thống hiển thị “Mỗi người cao tuổi tối đa 4 camera.”
10.0.E3 Trùng địa chỉ luồng — CAM_DUPLICATE
1. Hệ thống hiển thị “Camera này đã được thêm.”""",
fq="Vài lần cho mỗi NCT khi lắp đặt; quy mô demo 4 camera đồng thời.",
rules="QT-04, QT-09, UC10-BR1",
oth="""API: GET|POST /elders/{id}/cameras, PATCH|DELETE /cameras/{id}, POST /cameras/test. NFR-17 (mật khẩu camera mã hóa).
@NET""",
asm="Nhà NCT có Wi-Fi và nguồn điện cho camera (A-02).",
br="""UC10-BR1 | Kiểm tra dữ liệu camera | Tên vị trí 1–50 ký tự, không trùng camera khác của NCT; RTSP bắt đầu rtsp://, ≤ 255 ký tự, không chứa mật khẩu (hoặc IPv4 / tên miền ≤ 100); cổng 1–65535 (mặc định 554); tên đăng nhập ≤ 50, mật khẩu ≤ 64 (lưu mã hóa, không hiển thị lại); bắt buộc tick xác nhận không đặt phòng tắm/WC; tối đa 4 camera / NCT."""),

dict(n=11, pa="Dịch vụ AI phát hiện ngã", sa="Bộ hẹn giờ (jobs) — AI_HEARTBEAT_CHECK",
trg="Dịch vụ AI phân tích luồng camera và phát hiện tư thế ngã thỏa ngưỡng.",
desc="Là hệ thống, dịch vụ AI đọc luồng RTSP của camera, phát hiện cú ngã (YOLO26-pose + quy tắc tư thế & thời gian) và gửi sự kiện kèm ảnh, clip về backend để bắt đầu “Tôi ổn” (UC-13).",
pre="PRE-1. Camera ONLINE, không PAUSED/DISABLED; hồ sơ NCT ACTIVE.",
post="""POST-1. Sự kiện FALL / nguồn CAMERA ở COUNTDOWN kèm 1 ảnh và clip 10 giây; hoặc nguồn CAMERA được gộp vào sự kiện FALL đang mở (QT-08).""",
nf="""11.0 Phát hiện ngã bằng camera
1. Dịch vụ AI phân tích ≥ 5 khung hình/giây mỗi camera, giữ bộ đệm vòng ≤ 10 giây trong RAM.
2. Phát hiện độ tin cậy ngã ≥ CFG-03 và người vẫn nằm/ngồi bệt trên sàn ≥ CFG-04 giây.
3. Dịch vụ AI gọi POST /internal/fall-events kèm camera, thời điểm, độ tin cậy, 1 ảnh, clip 10 giây (5 trước + 5 sau).
4. Backend kiểm tra gộp (QT-08); không có FALL đang mở trong CFG-05 → tạo sự kiện FALL / CAMERA ở COUNTDOWN → UC-13.
5. Dịch vụ AI gửi heartbeat (POST /internal/heartbeat) mỗi 30 giây.""",
af="""11.1 Gộp vào sự kiện đang mở
1. Đã có FALL đang mở của NCT trong CFG-05 phút → đính thêm nguồn CAMERA + ảnh vào sự kiện đó.
2. Sự kiện đã giao cho ca (Premium) → thêm dòng tiến trình “Camera {tên} phát hiện ngã lúc hh:mm:ss” + ảnh vào ca.

11.2 Nhiều người trong khung hình
1. Vẫn tạo sự kiện, ghi chú “Có nhiều người trong khung hình”.""",
ex="""11.0.E1 Dịch vụ AI ngừng hoạt động
1. Job AI_HEARTBEAT_CHECK: quá 2 phút không có heartbeat → mọi camera coi là OFFLINE (UC-14), cảnh báo Admin (UC-84).
11.0.E2 Người ngồi xuống ghế / chuyển động bình thường
1. Không thỏa điều kiện 2 → không tạo sự kiện.""",
fq="Liên tục 24/7 trên 4 camera đồng thời (demo).",
rules="QT-08, QT-09",
oth="""API nội bộ: GET /internal/cameras, POST /internal/fall-events, POST /internal/heartbeat. NFR-01, NFR-05 (≥ 5 FPS × 4 camera), NFR-06 (recall ≥ 90 %, báo nhầm ≤ 1 lần/camera/ngày), NFR-13.""",
asm="Không dùng hình ảnh NCT thật để huấn luyện mô hình (A-05); camera không đặt trong phòng tắm / nhà vệ sinh.",
br="""UC11-BR1 | Điều kiện cú ngã | Độ tin cậy ≥ CFG-03 (mặc định 0,70) và nằm/ngồi bệt trên sàn ≥ CFG-04 giây (mặc định 5)."""),

dict(n=12, pa="NCT", sa="Không có (dịch vụ nền trên máy NCT)",
trg="Gia tốc kế của máy NCT ghi nhận va đập vượt CFG-09 rồi máy gần như bất động trong CFG-10 giây.",
desc="Là NCT mang điện thoại theo người, tôi muốn điện thoại tự phát hiện khi tôi bị ngã để hệ thống hỏi “Tôi ổn?” và báo động nếu tôi không phản hồi. Áp dụng cả gói Free và Premium.",
pre="""PRE-1. Máy NCT đã gắn, hồ sơ ACTIVE; đã cấp quyền cảm biến và dịch vụ nền (UC-08).
PRE-2. NCT mang máy theo người (A-04).""",
post="""POST-1. Sự kiện FALL / nguồn PHONE ở COUNTDOWN (hoặc gộp vào FALL đang mở — QT-08); SCR-E05 hiện ngay trên máy NCT.""",
nf="""12.0 Phát hiện ngã bằng điện thoại
1. Dịch vụ nền đọc gia tốc kế ≥ 25 Hz liên tục (kể cả màn hình tắt).
2. Độ lớn gia tốc tổng vượt CFG-09 (mặc định 2,5 g) → bỏ qua 2 giây sau đỉnh.
3. Trong CFG-10 giây tiếp theo, ≥ 90 % mẫu có |a| lệch 1 g không quá 0,15 g (gần như bất động) → kết luận ngã. (xem 12.0.E1)
4. Máy NCT hiện ngay SCR-E05 “Tôi ổn?” cục bộ (chuông + rung + giọng nói), bắt đầu đếm cục bộ.
5. Máy NCT gửi POST /elder/events (clientEventId, FALL, PHONE, detectedAt, peakG, stillSec).
6. Server: có FALL đang mở trong CFG-05 → gộp, trả sự kiện cũ (merged = true); không → tạo COUNTDOWN, hẹn job COUNTDOWN_EXPIRE tại detectedAt + CFG-01.
7. Máy NCT đồng bộ đồng hồ SCR-E05 theo countdownEndsAt → UC-13.""",
af="""12.1 Đang có cuộc gọi SOS
1. Vẫn phát hiện ngã và gộp theo QT-08.""",
ex="""12.0.E1 Có chuyển động lớn trong cửa sổ nằm yên (nhặt máy, đứng dậy đi)
1. Hủy, không tạo gì.
12.0.E2 Máy NCT mất mạng
1. SCR-E05 vẫn chạy cục bộ; NCT bấm “TÔI ỔN” → hủy cục bộ, ghi bản ghi CANCELLED_BY_ELDER vào hàng đợi để thống kê.
2. Không bấm → SCR-E05 “Chưa gửi được báo động — hãy giữ nút SOS để gọi”; sự kiện gửi ngay khi có mạng với detectedAt thật và localCountdownDone = true; server xử lý như hết giờ (giới hạn đã biết — OQ-03).
12.0.E3 Hồ sơ không ACTIVE / đang có phiên “Thử báo động”
1. Không tạo sự kiện.""",
fq="Liên tục trên mọi máy NCT; sự kiện phát sinh khi có va đập thỏa điều kiện.",
rules="QT-07, QT-08, QT-10, QT-11, UC12-BR1",
oth="""API: POST /elder/events. NFR-01, NFR-07 (recall ≥ 80 %, báo nhầm ≤ 1 lần/ngày), NFR-09 (pin máy NCT ≤ 20 %/24 giờ).
Hằng số 25 Hz, 2 giây, 0,15 g, 90 % là mặc định hiệu chỉnh được ở LLD (thử nghiệm NFR-07); CFG-09, CFG-10 đồng bộ từ GET /elder/me.""",
asm="NCT mang điện thoại theo người khi ở nhà lẫn khi ra ngoài (A-04).",
br="""UC12-BR1 | Thuật toán ngã điện thoại | Va đập |a| > CFG-09, bỏ qua 2 giây sau đỉnh, rồi trong CFG-10 giây ≥ 90 % mẫu gần như bất động → ngã; có chuyển động lớn trong cửa sổ nằm yên → hủy."""),

dict(n=13, pa="NCT", sa="Bộ hẹn giờ (jobs) — COUNTDOWN_EXPIRE",
trg="Một sự kiện FALL (mọi nguồn) hoặc VITALS (UC-42) được tạo ở trạng thái COUNTDOWN.",
desc="Là NCT, tôi muốn có CFG-01 giây để bấm “TÔI ỔN” hủy cảnh báo khi báo nhầm; nếu tôi không bấm, hệ thống tự báo động người thân (Free) hoặc chuyển trung tâm xử lý (Premium). Đếm ngược chạy ở server (an toàn mặc định).",
pre="PRE-1. Sự kiện ở COUNTDOWN (không áp dụng cho SOS — UC-20).",
post="""POST-1. Bấm “TÔI ỔN” kịp: sự kiện CANCELLED_BY_ELDER, không báo ai (vẫn có trong lịch sử).
POST-2. Hết giờ, NCT Free: sự kiện ALERTING → UC-21.
POST-3. Hết giờ, NCT Premium: sự kiện HANDED_OVER, ca sự cố WAITING (hoặc gắn vào ca đang mở — QT-12), PRIORITY tới người thân.""",
nf="""13.0 Cảnh báo “Tôi ổn”
1. Sự kiện do server tạo (camera) → ALARM tới máy NCT; sự kiện do máy NCT tạo → SCR-E05 đã hiện.
2. SCR-E05 toàn màn hình, chuông to + rung, giọng nói (NGÃ: “Có phải bạn vừa bị ngã? Nếu bạn ổn, hãy bấm nút Tôi ổn.”; CHỈ SỐ: nhịp tim cao/thấp hoặc SpO2 thấp), đếm ngược + nút xanh rất lớn “TÔI ỔN”.
3. NCT bấm “TÔI ỔN” trong thời gian → POST /elder/events/{id}/ok → CANCELLED_BY_ELDER, hủy job; SCR-E05 “Đã hủy cảnh báo.” (xem 13.0.E2)
4. NCT không bấm → hết CFG-01, job COUNTDOWN_EXPIRE phân nhánh theo gói tại thời điểm này (QT-11): Free → 13.1; Premium → 13.2.""",
af="""13.1 Nhánh Free
1. Sự kiện ALERTING → UC-21 (ALARM mọi người thân, lặp CFG-02).
2. SCR-E05: “Đã báo cho người thân. Hãy cố gắng giữ bình tĩnh.”

13.2 Nhánh Premium
1. Sự kiện HANDED_OVER; NCT chưa có ca mở → tạo ca WAITING vào hàng chờ (UC-51), hẹn job CASE_ESCALATE tại +CFG-18; đã có ca mở → gắn vào ca đó.
2. PRIORITY tới mọi người thân “{NCT} có thể bị ngã lúc hh:mm. Trung tâm ElderCare đang xử lý.” (mở SCR-F16), không chuông lặp.
3. SCR-E05: “Trung tâm ElderCare đã nhận thông tin và đang xử lý. Hãy giữ bình tĩnh, nhân viên sẽ gọi cho bạn.”""",
ex="""13.0.E1 Máy NCT mất mạng / tắt máy
1. Server vẫn chạy bước 4 khi hết giờ (an toàn mặc định — QT-10).
13.0.E2 “TÔI ỔN” tới server sau khi đã rời COUNTDOWN
1. Không hủy; trả trạng thái hiện tại kèm noted = true (ghi elderOkLateAt).
2. Free: ghi chú “NCT bấm Tôi ổn lúc hh:mm:ss” cho người nhận báo động; Premium: thêm dòng tiến trình vào ca, NV vẫn gọi xác minh và đóng ca.
13.0.E3 Có nguồn mới gộp vào trong lúc COUNTDOWN
1. Không đặt lại đồng hồ.
13.0.E4 Gói đổi trong lúc đếm
1. Phân nhánh theo gói tại lúc hết giờ.""",
fq="Mỗi sự kiện ngã / chỉ số bất thường.",
rules="QT-10, QT-11, QT-12, UC13-BR1",
oth="""API: POST /elder/events/{id}/ok. NFR-01 (tổng từ lúc ngã tới chuông ≤ 60 giây), NFR-02, NFR-03 (hết “Tôi ổn” đúng CFG-01 ± 2 giây).""",
asm="Không có",
br="""UC13-BR1 | Trạng thái sự kiện | COUNTDOWN → CANCELLED_BY_ELDER (bấm “TÔI ỔN” trong CFG-01) / ALERTING (hết giờ, Free) / HANDED_OVER (hết giờ, Premium, gắn caseId). ALERTING → ACKNOWLEDGED → RESOLVED (UC-22). Sự kiện HANDED_OVER không đổi trạng thái nữa; vòng đời tiếp theo nằm ở ca sự cố (UC-52)."""),

dict(n=14, pa="Người thân", sa="Dịch vụ AI phát hiện ngã; Bộ hẹn giờ (jobs) — CAMERA_CHECK",
trg="Camera mất luồng ≥ CFG-06 phút, hoặc có lại luồng sau khi OFFLINE.",
desc="Là người thân, tôi muốn được báo khi camera ở nhà NCT mất kết nối, để biết NCT đang không được giám sát bằng camera ở khu vực đó.",
pre="PRE-1. Camera đã được thêm (UC-10), không PAUSED / DISABLED.",
post="""POST-1. Camera chuyển OFFLINE (hoặc ONLINE khi có lại luồng); đúng 1 NOTI cho mỗi lần chuyển trạng thái.""",
nf="""14.0 Báo camera mất kết nối
1. Dịch vụ AI báo trạng thái luồng (POST /internal/camera-status); job CAMERA_CHECK phát hiện mất luồng ≥ CFG-06 phút.
2. Hệ thống chuyển camera OFFLINE.
3. Hệ thống gửi NOTI mọi người thân: “Camera {tên} ở nhà {NCT} mất kết nối từ hh:mm. {NCT} hiện không được giám sát bằng camera ở khu vực này.”
4. SCR-F05 / SCR-F12 hiện biểu tượng đỏ; NCT Premium: SCR-C02 hiện cảnh báo cho NV (UC-50); Admin thấy ở SCR-C10.""",
af="""14.1 Camera hoạt động lại
1. Có lại luồng → ONLINE + NOTI “Camera {tên} đã hoạt động lại.”""",
ex="Không có",
fq="Khi camera mất điện / mất mạng; tối đa 1 NOTI cho mỗi lần chuyển trạng thái.",
rules="UC14-BR1",
oth="API nội bộ: POST /internal/camera-status. NFR-13.",
asm="Không có",
br="""UC14-BR1 | Ngưỡng offline | Mất luồng ≥ CFG-06 phút (mặc định 5) → OFFLINE; một NOTI cho mỗi lần chuyển trạng thái."""),

dict(n=15, pa="Người thân", sa="Bộ hẹn giờ (jobs) — PAUSE_RESUME",
trg="Người thân chọn “Tạm dừng” cho một camera hoặc “Tất cả camera” trên SCR-F12.",
desc="Là người thân, tôi muốn tạm dừng giám sát camera trong một khoảng thời gian (vd khi có khách) mà vẫn giữ SOS, phát hiện ngã điện thoại và vòng tay hoạt động.",
pre="PRE-1. Người thân có liên kết ACTIVE; camera đang ONLINE.",
post="""POST-1. Camera PAUSED: không đọc luồng, không phát hiện; tự bật lại khi hết giờ.""",
nf="""15.0 Tạm dừng giám sát camera
1. Người thân chọn camera / “Tất cả camera” và thời lượng 30 phút / 1 / 2 / 4 giờ / “Đến khi bật lại”.
2. Hệ thống chuyển PAUSED (POST /cameras/{id}/pause), hẹn job PAUSE_RESUME.
3. Hệ thống gửi NOTI mọi người thân “{Tên} đã tạm dừng giám sát {camera} đến hh:mm.”; NCT Premium: SCR-C02 hiện “Camera tạm dừng đến hh:mm”.
4. Hết giờ, job tự bật lại camera + NOTI.""",
af="""15.1 Bật lại thủ công
1. Người thân bấm “Bật lại” (POST /cameras/{id}/resume) → ONLINE.

15.2 Tạm dừng “Đến khi bật lại”
1. Quá 24 giờ → nhắc người thân mỗi 24 giờ.""",
ex="Không có",
fq="Thỉnh thoảng (khi có khách, sửa chữa trong nhà).",
rules="QT-04, UC15-BR1",
oth="Đề xuất tạm dừng phát hiện ngã điện thoại chưa làm ở v1.0 (OQ-04).",
asm="Không có",
br="""UC15-BR1 | Phạm vi tạm dừng | Chỉ áp dụng cho camera; SOS, phát hiện ngã bằng điện thoại và vòng tay vẫn hoạt động."""),

dict(n=16, pa="Người thân, Nhân viên theo dõi", sa="NCT (máy NCT hiện dòng “Đang có người xem camera”)",
trg="Người thân bấm “Xem trực tiếp” (SCR-F14, SCR-F15, SCR-F16); NV người xử lý ca bấm “Xem camera trực tiếp” trên SCR-C04.",
desc="Là người thân, tôi muốn xem trực tiếp camera nhà NCT khi được cho phép hoặc khi có sự cố; là nhân viên theo dõi đang xử lý ca, tôi cần xem camera để đánh giá tình huống (D-36).",
pre="""PRE-1. Camera ONLINE.
PRE-2. Người thân: đã bật “Cho phép người thân xem trực tiếp” hoặc NCT có sự kiện / ca đang mở.
PRE-3. NV: là người xử lý ca đang mở của NCT (Premium) — QT-30.""",
post="""POST-1. Phiên xem tối đa 5 phút được tạo và ghi nhật ký (UC-89); máy NCT hiện dòng thông báo có người xem.""",
nf="""16.0 Người thân xem trực tiếp
1. Người thân bấm “Xem trực tiếp”.
2. Hệ thống kiểm tra quyền (xem 16.0.E1, 16.0.E3), tạo phiên (POST /cameras/{id}/live-sessions) tối đa 5 phút.
3. Máy chủ xem trực tiếp xác thực phiên với backend (POST /internal/live-auth) và phát luồng; SCR-F14 hiển thị.
4. Máy NCT SCR-E04 hiện “Đang có người xem camera”; phiên được ghi nhật ký.""",
af="""16.1 Bật/tắt cho phép xem
1. Người thân bật/tắt “Cho phép người thân xem trực tiếp” (PATCH /elders/{id}/live-view; mặc định TẮT).

16.2 Nhân viên xem trong ca sự cố
1. NV người xử lý bấm “Xem camera trực tiếp” trên SCR-C04 (POST /admin/cases/{id}/live-sessions). (xem 16.0.E2)
2. Phiên tối đa 5 phút, mở lại được nhiều lần khi ca còn mở; máy NCT hiện “Trung tâm ElderCare đang xem camera”.
3. Ca CLOSED → phiên đang xem bị cắt ≤ 10 giây.""",
ex="""16.0.E1 Người thân, cài đặt TẮT, không có sự kiện / ca mở — LIVE_NOT_ALLOWED
1. Hệ thống hiển thị “Chưa bật cho phép xem trực tiếp.”
16.0.E2 NV không xử lý ca mở của NCT / ca đã đóng — LIVE_VIEW_NO_OPEN_CASE
1. Hệ thống hiển thị “Chỉ xem được camera khi đang xử lý sự cố của người cao tuổi này.”
16.0.E3 Camera OFFLINE / PAUSED
1. Hệ thống hiển thị “Camera hiện không hoạt động.”""",
fq="Người thân: thỉnh thoảng và khi có sự cố; NV: trong một phần các ca sự cố.",
rules="QT-29, QT-30, UC16-BR1",
oth="""API: PATCH /elders/{id}/live-view, POST /cameras/{id}/live-sessions, POST /admin/cases/{id}/live-sessions, POST /internal/live-auth. NFR-20.
Giới hạn Tailscale Funnel (RT-06) → phiên tối đa 5 phút.""",
asm="Người thân đã đồng ý cho NV xem camera khi có ca mở lúc mua Premium (UC-31).",
br="""UC16-BR1 | Ai được xem trực tiếp | Người thân: khi bật cho phép hoặc NCT có sự kiện / ca mở. NV: chỉ người xử lý ca mở của NCT đó. Chuyên viên y tế và Admin không xem camera trực tiếp (R-15). Mỗi phiên ≤ 5 phút, ghi nhật ký."""),
]

# =====================================================================================================
# M3 — SOS
# =====================================================================================================
UC_DATA += [
dict(n=20, pa="NCT", sa="Người thân (nhận báo động — Free), Nhân viên theo dõi (nhận ca — Premium)",
trg="NCT giữ nút SOS trên SCR-E04 đủ 3 giây.",
desc="Là NCT, tôi muốn giữ nút SOS để máy gọi điện ngay cho người hỗ trợ (Free: liên hệ ưu tiên; Premium: tổng đài trực CFG-19) và đồng thời báo động người thân hoặc trung tâm, kèm vị trí GPS.",
pre="PRE-1. Máy NCT đã gắn, hồ sơ ACTIVE.",
post="""POST-1. Cuộc gọi điện thật bằng SIM máy NCT.
POST-2. Sự kiện SOS / nguồn BUTTON: Free → ALERTING (UC-21); Premium → HANDED_OVER + ca sự cố nhãn SOS, PRIORITY tới người thân.""",
nf="""20.0 Kích hoạt SOS
1. NCT giữ nút SOS; hệ thống hiện vòng tiến trình 3 giây + rung (thả trước 3 giây → không làm gì).
2. Giữ đủ 3 giây → song song: (a) gọi điện bằng SIM (Free → liên hệ SOS số 1; Premium → tổng đài CFG-19); (b) lấy GPS (chờ ≤ 10 giây); (c) POST /elder/sos tạo sự kiện SOS. (xem 20.0.E1 – 20.0.E4)
3. Free: sự kiện ALERTING → UC-21. Premium: HANDED_OVER + tạo ca WAITING nhãn SOS (hoặc gắn vào ca mở — QT-12), PRIORITY mọi người thân “{NCT} vừa bấm SOS lúc hh:mm. Trung tâm ElderCare đang xử lý.”, hẹn CASE_ESCALATE.
4. SCR-E05: “Đã gửi SOS. Đang gọi {tên liên hệ / Tổng đài ElderCare}.” + nút “Gọi người tiếp theo” + nút “Hủy SOS (bấm nhầm)” trong CFG-08 giây.
5. Có vị trí → POST /elder/sos/{id}/location; hiển thị cho người thân (SCR-F15/F16) và NV (SCR-C04).""",
af="""20.1 Gọi người tiếp theo
1. Free: gọi liên hệ kế tiếp trong danh sách UC-06 (hết danh sách → quay lại số 1); Premium: lần lượt liên hệ SOS số 1, 2…

20.2 Hủy SOS (bấm nhầm) trong CFG-08 giây
1. NCT bấm “Hủy SOS” (POST /elder/sos/{id}/cancel) → sự kiện CANCELLED_BY_ELDER.
2. Free: dừng chuông, NOTI “{NCT} đã hủy SOS (bấm nhầm)”.
3. Premium: ca chỉ gồm SOS này và còn WAITING/ESCALATED → tự đóng FALSE_ALARM (người đóng = hệ thống — R-12) + NOTI người thân; ca đã có NV nhận → chỉ thêm dòng “NCT hủy SOS (bấm nhầm)”, NV đóng ca.

20.3 Giữ SOS lần nữa khi SOS trước chưa kết thúc
1. Gọi lại số ở bước 2a; Free: gửi lặp ALARM ngay; Premium: thêm dòng tiến trình “NCT bấm SOS lần nữa”, PRIORITY + cảnh báo CMS; không tạo sự kiện mới.""",
ex="""20.0.E1 Không có quyền gọi / không SIM / chế độ máy bay
1. SCR-E05 “Không thể gọi điện. Đã gửi báo động.” (vẫn tạo sự kiện).
20.0.E2 Không có GPS trong 10 giây
1. Gửi kèm “Chưa xác định vị trí” + địa chỉ nhà; thử thêm 60 giây.
20.0.E3 Không có mạng dữ liệu
1. Vẫn gọi điện; sự kiện xếp hàng, tự gửi khi có mạng (ghi thời điểm kích hoạt thật).
20.0.E4 Premium nhưng CFG-19 chưa cấu hình
1. Gọi liên hệ SOS số 1 (dự phòng) và ghi cảnh báo cho Admin.
20.2.E1 Quá CFG-08 giây — SOS_CANCEL_EXPIRED
1. Nút “Hủy SOS” bị ẩn.""",
fq="Khi NCT cần trợ giúp; demo thử 100 % lần (SC-05).",
rules="QT-11, QT-12, QT-16, UC20-BR1",
oth="""API: POST /elder/sos, POST /elder/sos/{id}/cancel, POST /elder/sos/{id}/location. NFR-08 (bắt đầu gọi ≤ 5 giây; Free chuông ≤ 15 giây; Premium ca ở SCR-C03 ≤ 10 giây).
@NETE""",
asm="Máy NCT có SIM và đã cấp quyền gọi điện, vị trí (UC-08).",
br="""UC20-BR1 | Kích hoạt SOS | Phải giữ liên tục 3 giây; SOS không qua “Tôi ổn”; được hủy trong CFG-08 giây (mặc định 30); số gọi được đồng bộ sẵn xuống máy NCT để gọi được khi mất mạng dữ liệu."""),
]

# =====================================================================================================
# M4 — Báo động & sự kiện
# =====================================================================================================
UC_DATA += [
dict(n=21, pa="Người thân", sa="Bộ hẹn giờ (jobs) — ALARM_REPEAT",
trg="Sự kiện NCT Free chuyển ALERTING (UC-13, UC-20); hoặc ca Premium chuyển ESCALATED (UC-55 dùng cùng cơ chế).",
desc="Là người thân, tôi muốn điện thoại đổ chuông toàn màn hình như cuộc gọi đến (vượt im lặng / Không làm phiền) và lặp lại mỗi CFG-02 phút cho tới khi có người xác nhận, để không bỏ lỡ sự cố của NCT.",
pre="PRE-1. Sự kiện ALERTING (Free) hoặc ca ESCALATED (Premium).",
post="""POST-1. ALARM được gửi đồng thời tới mọi thiết bị của mọi người thân ACTIVE (trừ máy NCT); mỗi lượt gửi ghi alarm_deliveries.
POST-2. Lặp mỗi CFG-02 phút, không giới hạn, tới khi có xác nhận (UC-22 / UC-55).""",
nf="""21.0 Phát báo động người thân
1. Hệ thống xác định người nhận: liên kết ACTIVE, tài khoản ACTIVE, thiết bị có push token, trừ máy NCT (QT-13). (xem 21.0.E1)
2. Hệ thống gửi ALARM tới mọi thiết bị: loại (NGÃ / CHỈ SỐ / SOS), tên NCT, thời điểm, nguồn + vị trí, ảnh (camera). (xem 21.0.E2)
3. Máy người thân mở SCR-F15 với các nút “TÔI ĐANG XỬ LÝ”, “Gọi {NCT}”, “Gọi 115”, “Xem clip” (camera), “Xem trực tiếp” (nếu có camera); Premium leo thang thêm “Thẻ y tế”, “Gọi trung tâm” và dòng “Trung tâm chưa tiếp nhận — vui lòng kiểm tra {NCT}”.
4. Chuông kêu tới khi người nhận mở SCR-F15 hoặc 60 giây.
5. Mỗi CFG-02 phút (job ALARM_REPEAT), nếu chưa xác nhận → gửi lại ALARM tới tất cả người nhận, repeatCount + 1. (xem 21.0.E3)""",
af="Không có",
ex="""21.0.E1 Không có người nhận
1. Sự kiện vẫn ALERTING; máy NCT SCR-E05 “Chưa có người thân nào để báo. Hãy gọi 115 nếu cần.” + nút gọi 115; Admin thấy cảnh báo “KHÔNG CÓ NGƯỜI NHẬN” ở SCR-C08.
21.0.E2 Push thất bại tới một thiết bị
1. Ghi lỗi, thử lại ở chu kỳ kế tiếp.
21.0.E3 Người nhận bị gỡ liên kết / bị khóa khi đang báo động
1. Loại khỏi lần lặp kế tiếp.""",
fq="Mỗi sự kiện Free hết “Tôi ổn” / SOS; mỗi ca Premium leo thang.",
rules="QT-13, QT-14",
oth="""Loại thông báo ALARM (FCM ưu tiên cao → màn toàn phần). NFR-01 (ALERTING → đổ chuông ≤ 10 giây P95), NFR-03 (lặp CFG-02 ± 10 giây).
NCT Premium chưa leo thang: không máy người thân nào đổ chuông.""",
asm="Người thân đã cấp quyền thông báo toàn màn hình và âm thanh khi Không làm phiền (UC-08).",
br="""UC21-BR1 | Nội dung báo động | Gồm loại sự kiện, tên NCT, thời điểm, nguồn / vị trí, ảnh (camera); SCR-F15 luôn có nút “Gọi 115” (sản phẩm không thay thế 115)."""),

dict(n=22, pa="Người thân", sa="NCT (máy NCT nhận thông báo “đã biết”)",
trg="Người nhận báo động bấm “TÔI ĐANG XỬ LÝ” trên SCR-F15, hoặc “Đóng sự kiện” trên SCR-F16.",
desc="Là người thân nhận báo động (NCT Free), tôi muốn xác nhận mình đang xử lý để dừng chuông với mọi người, rồi đóng sự kiện với kết quả sau khi xử lý xong.",
pre="PRE-1. Sự kiện Free ở ALERTING hoặc ACKNOWLEDGED; người thao tác là người nhận báo động.",
post="""POST-1. Xác nhận: sự kiện ACKNOWLEDGED, dừng lặp chuông, máy NCT đọc “{Tên} đã biết và đang đến giúp bạn.”
POST-2. Đóng: sự kiện RESOLVED với outcome + ghi chú; NOTI người nhận khác.""",
nf="""22.0 Xác nhận & đóng sự kiện
1. Người thân bấm “TÔI ĐANG XỬ LÝ” (POST /events/{id}/ack).
2. Hệ thống: còn ALERTING → ACKNOWLEDGED, dừng lặp; NOTI người nhận khác “{Tên} đang xử lý sự cố của {NCT}”. (xem 22.0.E1)
3. Máy NCT SCR-E04/E05 hiện và đọc “{Tên} đã biết và đang đến giúp bạn.”
4. Sau xử lý, người thân bấm “Đóng sự kiện” trên SCR-F16 (POST /events/{id}/resolve), chọn kết quả + ghi chú.
5. Hệ thống kiểm tra (UC22-BR1) → RESOLVED; NOTI người nhận khác “Sự cố của {NCT} đã được đóng: {kết quả}”. (xem 22.0.E2)""",
af="""22.1 Người nhận khác đóng sự kiện
1. Bất kỳ người nhận nào cũng đóng được.

22.2 Đóng thẳng từ ALERTING
1. Được phép; hệ thống dừng lặp chuông.""",
ex="""22.0.E1 Hai người bấm gần cùng lúc — EVENT_ALREADY_ACK
1. Người tới server trước là người xác nhận (QT-15); người sau thấy “{Tên} đã nhận xử lý lúc hh:mm”.
22.0.E2 Đóng sự kiện đã đóng — EVENT_CLOSED
1. Hệ thống hiển thị “Sự kiện đã kết thúc.”""",
fq="Mỗi sự kiện Free được báo động.",
rules="QT-15, UC22-BR1",
oth="""NFR-14 (xác nhận đồng thời chỉ 1 người thắng). Sự kiện Premium (HANDED_OVER) không đóng ở app — NV đóng ca (UC-52).
@NET""",
asm="Không có",
br="""UC22-BR1 | Kết quả đóng sự kiện | Bắt buộc chọn 1 trong 6 mã outcome dùng chung với ca sự cố (R-14): FALSE_ALARM (báo nhầm), SUPPORTED_REMOTE, SUPPORTED_ON_SITE, HOSPITAL_TRANSFER, CALLED_115, OTHER; ghi chú ≤ 500 ký tự, bắt buộc khi OTHER (“Vui lòng ghi chú (tối đa 500 ký tự)”)."""),

dict(n=23, pa="Người thân", sa="Nhân viên theo dõi, Chuyên viên y tế, Admin (xem trên CMS)",
trg="Người thân mở “Lịch sử sự kiện” (SCR-F17) hoặc chi tiết một sự kiện (SCR-F16); nhân sự CMS mở SCR-C05 / SCR-C08.",
desc="Là người thân, tôi muốn xem lịch sử sự kiện của NCT với dòng thời gian, người xác nhận, thời gian phản hồi và ảnh/clip; nhân sự CMS xem theo quyền dữ liệu (QT-29).",
pre="PRE-1. Người thân có liên kết ACTIVE; nhân sự CMS đăng nhập đúng vai trò.",
post="POST-1. Mỗi lần mở ảnh/clip được ghi nhật ký (UC-89).",
nf="""23.0 Xem lịch sử sự kiện (người thân)
1. Người thân mở SCR-F17; hệ thống hiển thị danh sách mới nhất trước, 20/trang.
2. Người thân lọc theo loại (NGÃ / CHỈ SỐ / SOS), trạng thái (có “đang mở”), kết quả, khoảng ngày.
3. Người thân chọn một sự kiện → SCR-F16: dòng thời gian (phát hiện → nguồn gộp → “Tôi ổn” → báo động → các lần lặp → xác nhận → đóng; Premium: → ca sự cố + tiến trình UC-56), người xác nhận, thời gian phản hồi, ảnh/clip, giá trị chỉ số lúc sự kiện (VITALS). (xem 23.0.E1)""",
af="""23.1 Xem trên CMS
1. NV/CV xem lịch sử sự kiện và ca của NCT trong SCR-C05 theo QT-29.
2. Admin xem danh sách metadata (thời điểm, loại, nguồn, trạng thái, kết quả — không ảnh/clip, không giá trị chỉ số) ở SCR-C08.""",
ex="""23.0.E1 Ảnh/clip quá CFG-07 ngày — FILE_EXPIRED
1. Hệ thống hiển thị “Ảnh/clip đã hết hạn lưu trữ”.""",
fq="Người thân xem vài lần/tuần; sau mỗi sự cố.",
rules="QT-29, UC23-BR1",
oth="API: GET /elders/{id}/events (hỗ trợ status=open — R-21), GET /events/{id}, GET /files/{fileId}. GET /elders trả kèm tóm tắt sự kiện/ca đang mở cho SCR-F05.",
asm="Không có",
br="""UC23-BR1 | Thời gian phản hồi | Free = thời điểm xác nhận − thời điểm bắt đầu ALERTING; Premium = thời điểm nhận ca − thời điểm tạo ca."""),

dict(n=24, pa="Người thân", sa="Không có",
trg="Người thân mở “Thống kê sự cố” (SCR-F18).",
desc="Là người thân, tôi muốn xem biểu đồ thống kê sự cố của NCT (theo loại, nguồn, khung giờ, tỷ lệ báo nhầm, thời gian phản hồi) để nắm xu hướng. Áp dụng mọi gói.",
pre="PRE-1. Người thân có liên kết ACTIVE với NCT.",
post="POST-1. Không thay đổi dữ liệu.",
nf="""24.0 Xem thống kê sự cố
1. Người thân mở SCR-F18; hệ thống mặc định khoảng 30 ngày.
2. Người thân chọn khoảng 7 / 30 / 90 ngày hoặc tùy chọn ≤ 365 ngày, nhóm theo ngày / tuần / tháng.
3. Hệ thống (GET /elders/{id}/event-stats) hiển thị: cột chồng số sự kiện theo loại; biểu đồ tròn ngã theo nguồn (CAMERA / PHONE / BAND); cột phân bố theo khung giờ 0–23; tỷ lệ báo nhầm; thời gian phản hồi trung bình và lớn nhất. (xem 24.0.E1)""",
af="Không có",
ex="""24.0.E1 Không có dữ liệu
1. Hệ thống hiển thị “Chưa có sự cố nào trong khoảng thời gian này”.""",
fq="Vài lần/tháng/người thân.",
rules="UC24-BR1, UC23-BR1",
oth="Sự kiện gộp được đếm cho mọi nguồn có trong danh sách nguồn.",
asm="Không có",
br="""UC24-BR1 | Tỷ lệ báo nhầm | = (số sự kiện CANCELLED_BY_ELDER + số sự kiện kết quả FALSE_ALARM) / tổng sự kiện đã kết thúc × 100, làm tròn 1 chữ số thập phân."""),
]

# =====================================================================================================
# M5 — Gói Premium & thanh toán
# =====================================================================================================
UC_DATA += [
dict(n=30, pa="Người thân", sa="Không có",
trg="Người thân mở “Gói dịch vụ” (SCR-F19) từ SCR-F09, SCR-F28 hoặc khi chạm một mục có khóa 🔒.",
desc="Là người thân, tôi muốn so sánh gói Free và Premium, xem gói hiện tại và hạn của NCT, và chọn gói 1 / 6 / 12 tháng để nâng cấp hoặc gia hạn.",
pre="PRE-1. Người thân có liên kết ACTIVE với NCT.",
post="POST-1. Không thay đổi dữ liệu; chọn gói → chuyển SCR-F20 (UC-31).",
nf="""30.0 Xem & so sánh gói
1. Người thân mở SCR-F19.
2. Hệ thống hiển thị bảng so sánh Free / Premium, gói hiện tại của NCT; Premium: premiumUntil và số ngày còn lại.
3. Hệ thống hiển thị các gói đang bán (GET /plans): thời hạn 1 / 6 / 12 tháng, giá, giá quy đổi/tháng.
4. Người thân bấm “Nâng cấp Premium” (Free) hoặc “Gia hạn” (Premium) → SCR-F20 (UC-31).""",
af="Không có",
ex="Không có",
fq="Khi cân nhắc mua / gia hạn; sau mỗi nhắc gia hạn (UC-32).",
rules="QT-04, QT-17",
oth="API: GET /plans, GET /elders/{id}/subscription. SCR-F05, SCR-F09 hiện nhãn FREE / PREMIUM.",
asm="Giá gói do Admin đặt trên CMS (UC-83).",
br="""UC30-BR1 | Nội dung so sánh | Theo ma trận gói Free / Premium (SRS §2.2); mọi người thân ACTIVE xem và mua được."""),

dict(n=31, pa="Người thân", sa="Cổng thanh toán VNPay, MoMo",
trg="Người thân bấm “Nâng cấp Premium” / “Gia hạn” (SCR-F19) hoặc “Thanh toán” lượt chăm sóc thêm (SCR-F27).",
desc="Là người thân, tôi muốn thanh toán trong app qua VNPay hoặc MoMo để mua / gia hạn Premium hoặc mua lượt chăm sóc thêm. Hệ thống chỉ ghi nhận khi nhận IPN hợp lệ (đúng chữ ký, đúng số tiền) từ cổng (D-25).",
pre="""PRE-1. Người thân có liên kết ACTIVE; hồ sơ NCT không PENDING_DELETE.
PRE-2. Gói đang bán (SUBSCRIPTION) hoặc dịch vụ chăm sóc đang hiển thị (EXTRA_VISIT).""",
post="""POST-1. Thành công: đơn (payments) PAID và tác dụng theo mục đích (UC-32 hoặc UC-73) chỉ sau IPN hợp lệ.
POST-2. Thất bại: đơn FAILED / EXPIRED, gói không đổi.""",
nf="""31.0 Thanh toán
1. Người thân ở SCR-F20 chọn gói 1/6/12 tháng (SUBSCRIPTION) hoặc xác nhận lượt thêm (EXTRA_VISIT); hệ thống hiển thị NCT, nội dung, số tiền, hạn mới dự kiến (QT-21).
2. (SUBSCRIPTION, lần đầu của NCT) Người thân tick Điều khoản Premium: NV/CV được xem dữ liệu sức khỏe để theo dõi & xử lý sự cố; NV được xem camera trực tiếp khi có ca đang mở; vòng tay là tài sản công ty phải trả lại khi hết gói; ElderCare không thay 115.
3. Người thân chọn VNPay hoặc MoMo → “Thanh toán”.
4. Backend (POST /payments) kiểm tra quyền, tạo đơn PENDING: mã đơn duy nhất, số tiền chụp giá (QT-20), expiresAt = now + CFG-31; đơn PENDING cũ cùng NCT + mục đích → EXPIRED; dựng payUrl có chữ ký → trả paymentId, payUrl. (xem 31.0.E1 – 31.0.E3)
5. App mở payUrl (Custom Tabs / ứng dụng MoMo); người thân thanh toán trên trang cổng (sandbox).
6. Cổng gửi IPN server-to-server; backend xử lý theo UC31-BR2.
7. Trình duyệt quay về return URL; backend chỉ hiển thị kết quả rồi mở lại app (QT-18).
8. SCR-F20 hỏi GET /payments/{id} mỗi 2 giây tối đa 60 giây: PAID → “Thanh toán thành công. Premium của {NCT} có hiệu lực đến dd/MM/yyyy.”; FAILED → “Thanh toán không thành công. Bạn chưa bị trừ tiền cho đơn này.”; còn PENDING → “Đang chờ cổng thanh toán xác nhận. Chúng tôi sẽ báo khi có kết quả.”
9. Khi PAID: NOTI mọi người thân của NCT “{Tên} đã thanh toán {nội dung} cho {NCT}.”""",
af="""31.1 Tiếp tục đơn đang chờ
1. Trong hạn đơn, SCR-F20 hiện “Bạn có đơn đang chờ thanh toán” + nút “Tiếp tục” (dùng lại payUrl).

31.2 Hết hạn đơn
1. Job PAYMENT_EXPIRE tại expiresAt: đơn còn PENDING → hỏi trạng thái giao dịch ở cổng trước; cổng báo đã thanh toán → xử lý như IPN thành công; chưa → EXPIRED.
2. SCR-F20 hiện “Đơn thanh toán đã hết hạn. Vui lòng tạo đơn mới.” (PAYMENT_EXPIRED).

31.3 IPN hợp lệ tới sau khi đơn EXPIRED
1. Vẫn ghi PAID, gắn cờ lateIpn, kích hoạt / tạo lượt bình thường; Admin thấy cờ để đối soát (R-09).""",
ex="""31.0.E1 NCT không thuộc người thân — FORBIDDEN
31.0.E2 Gói ngừng bán / dịch vụ bị ẩn
1. Hệ thống hiển thị “Gói không còn được bán. Vui lòng chọn gói khác.”
31.0.E3 Hồ sơ PENDING_DELETE — ELDER_NOT_ACTIVE
31.0.E4 Người thân đóng trang cổng
1. Đơn giữ PENDING tới expiresAt.
31.0.E5 App bị tắt trước khi có kết quả
1. Kết quả báo bằng NOTI ở bước 9.""",
fq="Mỗi NCT Premium 1 lần / kỳ gói; mua lượt chăm sóc thêm khi vượt hạn mức.",
rules="QT-04, QT-18, QT-19, QT-20, V-MONEY, UC31-BR1, UC31-BR2",
oth="""API: POST /payments, GET /payments/{id}, GET /payments/vnpay/return, GET /payments/vnpay/ipn, POST /payments/momo/ipn.
NFR-10 (IPN ≤ 5 giây, idempotent 100 %), NFR-11 (khóa bí mật cổng chỉ ở backend; không lưu thẻ/ví). App không bao giờ tự kết luận thanh toán thành công.""",
asm="Thanh toán chạy trên sandbox VNPay / MoMo; IPN URL công khai qua Tailscale Funnel (A-08, T-06).",
br="""UC31-BR1 | Dữ liệu đơn | elderId có liên kết ACTIVE; purpose SUBSCRIPTION hoặc EXTRA_VISIT; planId (gói đang bán) khi SUBSCRIPTION; lượt nháp visit (ngày, buổi, dịch vụ, ghi chú — như UC-70, chưa tạo lượt) khi EXTRA_VISIT; provider VNPAY hoặc MOMO; tick Điều khoản Premium ở lần mua đầu.
UC31-BR2 | Xử lý IPN theo thứ tự | I1 chữ ký hợp lệ (sai → PAYMENT_INVALID_SIGNATURE, không đổi đơn, VNPay RspCode 97); I2 tìm thấy đơn (VNPay 01); I3 đơn còn PENDING hoặc EXPIRED (đã PAID/FAILED → PAYMENT_ALREADY_PROCESSED, không tác dụng phụ, VNPay 02); I4 số tiền khớp (sai → PAYMENT_AMOUNT_MISMATCH, đơn FAILED, cảnh báo Admin, VNPay 04); I5 cổng báo thành công (không → đơn FAILED); I6 trong một transaction: đơn → PAID và thực hiện UC-32 / UC-73. Mọi bước ghi log IPN thô (không lưu khóa bí mật)."""),

dict(n=32, pa="Bộ hẹn giờ (jobs) — PREMIUM_REMIND, PREMIUM_EXPIRE", sa="Cổng thanh toán VNPay, MoMo (IPN hợp lệ kích hoạt / gia hạn); Người thân, Admin (nhận thông báo / việc chờ)",
trg="Đơn SUBSCRIPTION chuyển PAID sau IPN hợp lệ (UC-31); đến mốc nhắc CFG-20; đến premiumUntil.",
desc="Là hệ thống, tôi kích hoạt hoặc gia hạn (cộng dồn) Premium cho NCT sau thanh toán hợp lệ, nhắc gia hạn trước 7 và 1 ngày, và tự chuyển NCT về Free khi hết hạn mà vẫn giữ nguyên dữ liệu.",
pre="PRE-1. Đơn SUBSCRIPTION vừa PAID; hoặc NCT đang Premium.",
post="""POST-1. Kích hoạt / gia hạn: subscriptions ACTIVE, elders.plan = PREMIUM, premiumUntil mới theo QT-21.
POST-2. Hết hạn: plan = FREE, subscriptions EXPIRED, áp dụng QT-22.""",
nf="""32.0 Kích hoạt Premium (Free → Premium)
1. Hệ thống tạo subscriptions ACTIVE (paidAt → paidAt + số tháng); elders.plan = PREMIUM, premiumUntil = cuối kỳ.
2. Máy NCT nhận cấu hình mới ≤ 1 phút: bật mục vòng tay ở SCR-E06, SOS chuyển sang gọi CFG-19.
3. Hệ thống tạo việc chờ cho Admin: “Cấp vòng tay” (UC-40) và “Phân công NV/CV” (UC-82).
4. Hệ thống gửi NOTI mọi người thân “{NCT} đã được nâng cấp Premium đến dd/MM/yyyy. Trung tâm sẽ liên hệ giao vòng tay.”; hồ sơ từng Premium → dữ liệu cũ hiện lại (QT-17).""",
af="""32.1 Gia hạn khi còn hạn
1. premiumUntil mới = premiumUntil hiện tại + số tháng (QT-21); tạo subscriptions cho kỳ mới; không gián đoạn dịch vụ, không đổi phân công, vòng tay.

32.2 Nhắc gia hạn
1. Job PREMIUM_REMIND tại mỗi mốc CFG-20 trước premiumUntil (mặc định 7 ngày, 1 ngày) → NOTI mọi người thân “Gói Premium của {NCT} hết hạn ngày dd/MM/yyyy. Gia hạn để trung tâm tiếp tục theo dõi.” (mở SCR-F19).
2. Mỗi mốc gửi 1 lần; đã gia hạn qua mốc hoặc mốc đã qua lúc kích hoạt → bỏ.

32.3 Hết hạn
1. Job PREMIUM_EXPIRE tại premiumUntil kiểm tra lại premiumUntil (có thể vừa gia hạn).
2. plan = FREE, subscriptions EXPIRED: máy NCT dừng gửi chỉ số (server trả PREMIUM_REQUIRED), SCR-E04 ẩn trạng thái vòng, SOS về gọi liên hệ ưu tiên; mục Premium trên app hiện khóa 🔒, dữ liệu giữ nguyên.
3. Gỡ phân công NV/CV (lưu lịch sử); báo cáo tuần DRAFT bị hủy; vòng tay vào danh sách “Cần thu hồi”; lượt chăm sóc REQUESTED/SCHEDULED → CANCELLED (“Hết hạn Premium”, không tính lượt; lượt trả phí → chờ hoàn tiền).
4. Ca sự cố đang mở tiếp tục tới khi NV đóng; sự kiện mới đi luồng Free.
5. NOTI mọi người thân “Gói Premium của {NCT} đã hết hạn. {NCT} chuyển về gói Free.”""",
ex="Không có",
fq="Mỗi lần thanh toán gói; 2 lần nhắc / kỳ; 1 lần hết hạn / kỳ.",
rules="QT-17, QT-21, QT-22, QT-19",
oth="NFR-03 (job còn treo chạy bù ≤ 30 giây sau khi backend lên lại), NFR-10 (PAID hiện trên app ≤ 10 giây sau IPN).",
asm="Không có",
br="""UC32-BR1 | Ví dụ cộng dồn | premiumUntil 10/12/2026 10:00 + gói 6 tháng mua 03/12 → 10/06/2027 10:00; đã hết hạn 10/12, mua 1 tháng lúc 15/12 09:00 → 15/01/2027 09:00; premiumUntil 31/01 + 1 tháng → 28/02 (29/02 năm nhuận)."""),

dict(n=33, pa="Người thân", sa="Admin (xem toàn bộ giao dịch ở SCR-C09)",
trg="Người thân mở “Lịch sử giao dịch” (SCR-F21).",
desc="Là người thân, tôi muốn xem các giao dịch thanh toán của NCT (gói Premium, lượt chăm sóc) cùng trạng thái và trạng thái hoàn tiền.",
pre="PRE-1. Người thân có liên kết ACTIVE với NCT.",
post="POST-1. Không thay đổi dữ liệu.",
nf="""33.0 Xem lịch sử giao dịch
1. Người thân mở SCR-F21 (GET /elders/{id}/payments).
2. Hệ thống hiển thị mới nhất trước: thời điểm, mục đích (Gói Premium x tháng / Lượt chăm sóc ngày …), số tiền, cổng, trạng thái (PENDING / PAID / FAILED / EXPIRED), mã giao dịch cổng, người thanh toán, nhãn “Đã hoàn” khi REFUNDED_MANUAL.""",
af="""33.1 Admin xem giao dịch
1. Admin xem toàn bộ giao dịch ở SCR-C09 (UC-83).""",
ex="Không có",
fq="Thỉnh thoảng, sau mỗi thanh toán.",
rules="QT-04",
oth="Mọi người thân ACTIVE của NCT xem được.",
asm="Không có",
br="""UC33-BR1 | Hiển thị hoàn tiền | Giao dịch có refundStatus = REFUNDED_MANUAL hiển thị nhãn “Đã hoàn”."""),
]

# =====================================================================================================
# M6 — Vòng tay & chỉ số
# =====================================================================================================
UC_DATA += [
dict(n=40, pa="Admin, Người thân", sa="Vòng tay ElderCare",
trg="Admin xử lý việc chờ “Cấp vòng tay” hoặc chọn vòng trên SCR-C10 (phần A); người thân chọn “Kết nối vòng tay” trong Cài đặt có PIN của máy NCT (phần B); vòng cần thu hồi / hỏng (phần C).",
desc="Là Admin, tôi gán một vòng tay trong kho cho NCT Premium (D-26); là người thân, tôi ghép vòng với điện thoại NCT qua Bluetooth LE để máy NCT bắt đầu thu nhịp tim, SpO2 và phát hiện ngã từ vòng.",
pre="""PRE-1. NCT có gói Premium; máy NCT đã gắn, Bluetooth bật.
PRE-2. Vòng ở IN_STOCK (gán) hoặc ASSIGNED cho đúng NCT (ghép).""",
post="""POST-1. Vòng PAIRED, kết nối CONNECTED, máy NCT bắt đầu thu chỉ số.
POST-2. Thu hồi: vòng RECOVERED, gỡ khỏi NCT, máy NCT ngắt kết nối ≤ 1 phút.""",
nf="""40.0 Cấp vòng (Admin, SCR-C10)
1. Admin chọn vòng IN_STOCK → “Gán cho NCT” → chọn NCT Premium.
2. Hệ thống (POST /admin/bands/{id}/assign) kiểm tra vòng IN_STOCK, NCT Premium, NCT chưa có vòng (QT-26) → ASSIGNED. (xem 40.0.E1 – 40.0.E3)
3. Admin giao vòng cho gia đình (ngoài hệ thống); hệ thống gửi NOTI mọi người thân “Vòng tay {mã} đã được cấp cho {NCT}. Hãy ghép vòng trên điện thoại của {NCT} (Cài đặt → Kết nối vòng tay).”

40.1 Ghép vòng trên máy NCT (SCR-E07)
1. Người thân đeo vòng cho NCT; trên SCR-E04 giữ bánh răng 3 giây → PIN → “Kết nối vòng tay”.
2. Máy NCT quét BLE 30 giây, đọc deviceCode, liệt kê mã + cường độ tín hiệu; vòng có mã khớp đứng đầu, nhãn “Vòng của {NCT}”. (xem 40.1.E1)
3. Người thân chọn vòng; máy NCT kết nối GATT, đọc deviceCode, gọi POST /elder/band/pair.
4. Server: NCT có vòng ASSIGNED/PAIRED và mã khớp → PAIRED (lưu địa chỉ BLE, thời điểm ghép). (xem 40.1.E2, 40.1.E3)
5. Máy NCT ghi đặc tính config (CFG-09, CFG-10) xuống vòng, bật notify nhịp tim, SpO2, pin, wornState, fallAlert, activity.
6. Nhận số đo đầu tiên ≤ 30 giây → SCR-E07 “Đã kết nối — nhịp tim {x}, SpO2 {y}%”; NOTI người thân “Đã kết nối vòng tay cho {NCT}”. (xem 40.1.E4, 40.1.E5)""",
af="""40.2 Thu hồi / báo hỏng (Admin)
1. Vòng trong danh sách “Cần thu hồi” (hết hạn, xóa hồ sơ) hoặc đổi vòng → Admin nhận lại vòng (ngoài hệ thống) → POST /admin/bands/{id}/recover → RECOVERED.
2. Kiểm tra, sạc xong → Admin chuyển RECOVERED → IN_STOCK; vòng hỏng → BROKEN (lý do bắt buộc).

40.3 Đổi máy NCT
1. Ghép lại vòng cũ trên máy mới (cùng mã), vòng giữ PAIRED.""",
ex="""40.0.E1 Vòng không IN_STOCK — BAND_NOT_IN_STOCK
1. Hệ thống hiển thị “Vòng tay không còn trong kho.”
40.0.E2 NCT Free — PREMIUM_REQUIRED
40.0.E3 NCT đã có vòng ASSIGNED/PAIRED — BAND_ALREADY_ASSIGNED
1. Hệ thống hiển thị “NCT đã có vòng tay {mã}. Hãy thu hồi vòng cũ trước.”
40.1.E1 Không tìm thấy vòng trong 30 giây
1. Hệ thống hiển thị “Không tìm thấy vòng tay. Hãy kiểm tra vòng đã bật, đã sạc và ở gần điện thoại.” + “Quét lại”.
40.1.E2 NCT chưa được gán vòng — BAND_NOT_ASSIGNED
1. Hệ thống hiển thị “Người cao tuổi chưa được cấp vòng tay. Vui lòng liên hệ trung tâm.”
40.1.E3 Mã không khớp — BAND_CODE_MISMATCH
1. Hệ thống hiển thị “Vòng tay này không phải vòng được cấp cho {NCT} (mã đúng: {mã}).”
40.1.E4 Vòng báo chưa đeo
1. Hệ thống hiển thị “Hãy đeo vòng sát cổ tay.”
40.1.E5 Không nhận số đo trong 30 giây
1. Hệ thống hiển thị “Không đọc được chỉ số. Hãy đeo sát cổ tay và thử lại.”""",
fq="1 lần cho mỗi NCT khi kích hoạt Premium; thu hồi khi hết gói; quy mô demo 5 vòng.",
rules="QT-17, QT-26, UC40-BR1",
oth="""API: GET|POST /admin/bands, PATCH /admin/bands/{id}, POST /admin/bands/{id}/assign, POST /admin/bands/{id}/recover, POST /elder/band/pair, PUT /elder/band-status.
Vòng tay: nRF52840 SuperMini + MAX30102 + MPU6050 (R-01); GATT Heart Rate 0x180D, Pulse Oximeter 0x1822, Battery 0x180F + dịch vụ riêng ElderCare (deviceCode, wornState, fallAlert, activity, config).""",
asm="Vòng tay là thiết bị tự chế mẫu thử, không phải thiết bị y tế (A-06).",
br="""UC40-BR1 | Trạng thái vòng | Nhập kho → IN_STOCK; gán NCT Premium chưa có vòng → ASSIGNED; ghép đúng mã → PAIRED; ASSIGNED/PAIRED thu hồi → RECOVERED; RECOVERED kiểm tra xong → IN_STOCK; mọi trạng thái trừ BROKEN báo hỏng (có lý do) → BROKEN."""),

dict(n=41, pa="Người thân", sa="Vòng tay ElderCare; Nhân viên theo dõi, Chuyên viên y tế (xem trên CMS)",
trg="Vòng tay đã ghép gửi số đo liên tục qua BLE; người thân mở SCR-F22; NV/CV mở SCR-C02 / SCR-C04 / SCR-C05.",
desc="Là người thân của NCT Premium, tôi muốn xem nhịp tim và SpO2 hiện tại (trễ ≤ 10 giây) cùng biểu đồ 24 giờ / 7 / 30 ngày; máy NCT thu dữ liệu từ vòng và gửi lên server theo lô mỗi phút.",
pre="PRE-1. NCT Premium, vòng PAIRED (UC-40).",
post="""POST-1. Bản ghi theo phút (vitals_minute) lưu CFG-17 ngày; tổng hợp theo giờ (vitals_hour) giữ tới khi xóa hồ sơ.""",
nf="""41.0 Thu thập chỉ số
1. Dịch vụ nền máy NCT giữ kết nối BLE (mất kết nối → tự kết nối lại mỗi 30 giây).
2. Máy NCT nhận mẫu, bỏ mẫu ngoài miền hoặc khi không đeo (UC41-BR1).
3. Mỗi 1 phút tổng hợp: nhịp tim TB/min/max, SpO2 TB/min, số mẫu, tỷ lệ thời gian đeo, pin, phút có vận động (active).
4. Máy NCT luôn gửi lô theo phút (POST /elder/vitals); khi có người đang xem (liveWatch = true) gửi thêm giá trị mới nhất mỗi 5 giây (R-10).
5. Job VITALS_ROLLUP mỗi giờ tổng hợp vitals_hour (TB, min, max).

41.1 Người thân xem chỉ số (SCR-F22)
1. Người thân mở SCR-F22; app hỏi GET /elders/{id}/vitals/live mỗi 5 giây.
2. Hệ thống hiển thị giá trị hiện tại, thời điểm đo cuối, trạng thái vòng (CONNECTED / DISCONNECTED / NOT_WORN / LOW_BATTERY), pin %.
3. Hệ thống hiển thị biểu đồ 24 giờ (theo phút), 7 / 30 ngày (theo giờ: TB + dải min–max) với vạch ngưỡng CFG-12/13.""",
af="""41.2 Xem trên CMS
1. NV (SCR-C02, C04, C05), CV (SCR-C05) xem giá trị và biểu đồ theo QT-29; Admin chỉ thấy trạng thái kết nối, pin, lần nhận dữ liệu cuối (UC-84).""",
ex="""41.0.E1 Máy NCT mất mạng
1. Đệm 24 giờ (mã hóa), gửi bù khi có mạng.
41.1.E1 NCT Free — PREMIUM_REQUIRED
1. SCR-F22 hiện khóa 🔒 → SCR-F19.""",
fq="Liên tục; người thân xem vài lần/ngày.",
rules="QT-17, QT-29, UC41-BR1",
oth="API: POST /elder/vitals, GET /elders/{id}/vitals/live, GET /elders/{id}/vitals, GET /admin/elders/{id}/vitals. NFR-04 (trễ ≤ 10 giây; đệm offline ≥ 24 giờ), NFR-17 (chỉ số mã hóa khi lưu), NFR-19 (≤ 15 lô/phút/máy NCT).",
asm="Vòng trong tầm BLE (~10 m) của máy NCT (A-04); số đo chỉ để tham khảo, cảnh báo (A-06).",
br="""UC41-BR1 | Mẫu hợp lệ | Nhịp tim 30–220 lần/phút, SpO2 70–100 %, wornState = đang đeo; mẫu ngoài miền hoặc khi không đeo bị bỏ qua."""),

dict(n=42, pa="NCT", sa="Vòng tay ElderCare",
trg="Dịch vụ nền máy NCT phát hiện chỉ số ngoài ngưỡng liên tục CFG-11 phút; hoặc vòng gửi notify fallAlert.",
desc="Là NCT Premium, tôi muốn máy tự phát hiện nhịp tim / SpO2 bất thường kéo dài và cú ngã do vòng tay phát hiện, để hỏi “Tôi ổn?” rồi chuyển trung tâm xử lý nếu tôi không phản hồi. Đánh giá ngưỡng chạy trên máy NCT (D-27).",
pre="PRE-1. NCT Premium, vòng PAIRED, đang đeo.",
post="""POST-1. Sự kiện VITALS / nguồn BAND (detail: metric, value, direction) hoặc FALL / BAND ở COUNTDOWN → UC-13 → ca sự cố (Premium).""",
nf="""42.0 Phát hiện chỉ số bất thường
1. Máy NCT đánh giá mỗi 5 giây trên cửa sổ trượt CFG-11 phút theo QT-24 (chạy cả khi mất mạng).
2. Đạt điều kiện (nhịp tim < min / > max CFG-12, hoặc SpO2 < CFG-13) → SCR-E05 “Tôi ổn” cục bộ ngay.
3. Máy NCT gửi POST /elder/events (VITALS, BAND, detail, series10m); value = trung bình 30 giây cuối.
4. Server kiểm tra QT-25 → tạo COUNTDOWN → UC-13 (Premium: ca sự cố nhãn CHỈ SỐ). (xem 42.0.E1)

42.1 Ngã từ vòng tay
1. Vòng tự phát hiện va đập > CFG-09 + nằm yên CFG-10 → notify fallAlert.
2. Máy NCT gửi POST /elder/events (FALL, BAND) → gộp theo QT-08 với ngã điện thoại / camera → UC-13.""",
af="""42.2 Nhịp tim và SpO2 cùng bất thường
1. Tạo 1 sự kiện; detail theo chỉ số đạt điều kiện trước, chỉ số kia ghi vào ghi chú sự kiện.

42.3 Đổi ngưỡng / CFG
1. Ngưỡng đổi trên CMS (UC-87) → máy NCT áp dụng ≤ 5 phút; CFG-09/10 ghi xuống vòng ở lần kết nối kế tiếp (R-03).""",
ex="""42.0.E1 Đang có VITALS mở hoặc chưa qua CFG-14
1. Server không tạo mới, trả sự kiện hiện có; máy NCT đóng SCR-E05 cục bộ và không đánh giá lại tới hết CFG-14.
42.0.E2 Máy NCT mất mạng
1. SCR-E05 cục bộ; bấm “Tôi ổn” → hủy trước khi gửi (ghi lại để thống kê); không bấm → xử lý như UC-12 (12.0.E2 — giới hạn đã biết OQ-03).
42.0.E3 NCT vừa hết Premium — PREMIUM_REQUIRED
1. Máy NCT dừng đánh giá khi đồng bộ cấu hình.
42.0.E4 Vòng NOT_WORN / mất kết nối
1. Không đủ mẫu → không đánh giá (cảnh báo theo UC-43).""",
fq="Liên tục; sự kiện phát sinh khi thỏa điều kiện.",
rules="QT-08, QT-11, QT-23, QT-24, QT-25",
oth="NFR-04 (đủ điều kiện → SCR-E05 ≤ 5 giây), NFR-07 (ngã vòng tay recall ≥ 80 %).",
asm="Vòng tay là thiết bị tự chế, không dùng chẩn đoán (A-06).",
br="""UC42-BR1 | Ví dụ | Nhịp tim 140 liên tục 2 phút → sự kiện; 140 trong 1 phút rồi về 90 → không tạo; SpO2 88 % liên tục 2 phút → VITALS {SPO2, LOW}; fallAlert 20 giây sau FALL/PHONE → 1 sự kiện, nguồn [PHONE, BAND]."""),

dict(n=43, pa="Người thân", sa="Vòng tay ElderCare; Nhân viên theo dõi (cảnh báo trên SCR-C02); Bộ hẹn giờ (jobs) — BAND_CHECK",
trg="Máy NCT báo đổi trạng thái vòng (PUT /elder/band-status); job BAND_CHECK phát hiện máy NCT ngừng gửi dữ liệu.",
desc="Là người thân, tôi muốn được báo khi vòng tay mất kết nối, NCT tháo vòng hoặc vòng sắp hết pin, để kịp xử lý và NCT luôn được theo dõi. Không phải sự cố nên không tạo sự kiện/ca.",
pre="PRE-1. NCT Premium, vòng PAIRED.",
post="""POST-1. Trạng thái kết nối cập nhật; đúng 1 NOTI cho mỗi lần chuyển trạng thái.""",
nf="""43.0 Cảnh báo trạng thái vòng
1. Máy NCT báo mọi lần đổi trạng thái; job BAND_CHECK phát hiện máy NCT ngừng gửi dữ liệu.
2. Hệ thống xác định trạng thái theo UC43-BR1.
3. Hệ thống gửi NOTI người thân tương ứng; phát socket band.status → SCR-C02 (NV phụ trách thấy cảnh báo), SCR-C10 (Admin); SCR-E04 biểu tượng vòng đổi đỏ.""",
af="""43.1 Trở lại bình thường
1. Hệ thống chuyển CONNECTED, NOTI “Vòng tay của {NCT} đã hoạt động lại.”""",
ex="Không có",
fq="Khi vòng tháo ra, hết pin, ở xa điện thoại.",
rules="UC43-BR1",
oth="Không tạo sự kiện / ca sự cố.",
asm="Không có",
br="""UC43-BR1 | Trạng thái kết nối | DISCONNECTED: mất BLE hoặc server không nhận dữ liệu ≥ CFG-15 phút (“Vòng tay của {NCT} mất kết nối từ hh:mm…”); NOT_WORN: không đeo ≥ CFG-15 phút (“{NCT} có thể đã tháo vòng tay từ hh:mm.”); LOW_BATTERY: pin ≤ CFG-16, tối đa 1 lần/ngày (“Vòng tay của {NCT} sắp hết pin ({x}%). Hãy sạc vòng.”); CONNECTED khi trở lại bình thường."""),
]

# =====================================================================================================
# M7 — Trung tâm theo dõi & xử lý sự cố
# =====================================================================================================
UC_DATA += [
dict(n=50, pa="Nhân viên theo dõi", sa="Admin (xem chỉ đọc)",
trg="NV bấm “Bắt đầu trực” / “Kết thúc trực”; NV mở Bảng theo dõi realtime (SCR-C02).",
desc="Là nhân viên theo dõi, tôi muốn bắt đầu / kết thúc ca trực và theo dõi realtime danh sách NCT Premium (máy NCT, vòng tay, chỉ số, camera, ca đang mở) để phát hiện sớm bất thường.",
pre="PRE-1. NV đã đăng nhập CMS (vai trò STAFF).",
post="""POST-1. onDuty = true/false, lưu ca trực (duty_shifts).
POST-2. Chỉ NV đang trực nhận cảnh báo ca mới và nhận ca được (QT-27).""",
nf="""50.0 Ca trực & bảng theo dõi
1. NV bấm “Bắt đầu trực” (PUT /admin/me/duty) → onDuty = true; thanh trên cùng CMS hiện số NV đang trực.
2. NV mở SCR-C02 (GET /admin/monitor/elders + socket vitals.tick, band.status, elder.status, case.*); mặc định lọc “NCT tôi phụ trách”, chuyển được sang “Tất cả NCT Premium”.
3. Hệ thống hiển thị mỗi dòng: tên, tuổi, khu vực; máy NCT (trực tuyến / lần hoạt động cuối, quyền thiếu); vòng tay (trạng thái, pin); nhịp tim, SpO2 hiện tại (theo QT-29, ngược lại “—”); camera (số online / tổng, tạm dừng); ca đang mở.
4. Hệ thống sắp xếp: có ca mở → có cảnh báo → theo tên; cập nhật ≤ 10 giây không cần tải lại (mất socket → tự làm mới mỗi 10 giây).
5. NV bấm “Kết thúc trực” → onDuty = false, đóng ca trực. (xem 50.0.E1)""",
af="""50.1 Chuyên viên xem NCT phụ trách
1. CV dùng cùng API (GET /admin/monitor/elders?mine=true) cho tab “NCT phụ trách” trong SCR-C06 (R-19).

50.2 Không có NV nào đang trực
1. SCR-C03 và màn Admin hiện banner đỏ “Không có nhân viên nào đang trực”; ca vẫn vào hàng chờ và leo thang theo UC-55.""",
ex="""50.0.E1 Kết thúc trực khi còn ca đang xử lý — STAFF_HAS_OPEN_CASES
1. Hệ thống hiển thị “Bạn còn {n} ca đang xử lý. Hãy đóng ca trước khi kết thúc trực.” (không có chuyển ca ở v1.0 — R-17)""",
fq="Mỗi ca trực của NV; bảng mở liên tục khi trực.",
rules="QT-03, QT-27, QT-29, QT-36",
oth="""NFR-12 (sự kiện Socket.IO tới CMS ≤ 2 giây). Phiên CMS của NV đang trực không hết hạn do không thao tác (tối đa 12 giờ); đăng xuất / hết phiên khi không còn ca → onDuty = false tự động.
@NETC""",
asm="Trung tâm có nhân viên trực trong giờ demo (A-07).",
br="""UC50-BR1 | Quyền trong ca trực | Chỉ NV đang trực nhận âm báo ca mới và nhận ca; NV còn ca IN_PROGRESS / DISPATCHED / ON_SITE không được kết thúc trực."""),

dict(n=51, pa="Nhân viên theo dõi", sa="Admin (xem hàng chờ, không nhận ca)",
trg="Ca sự cố WAITING được tạo (UC-13, UC-20, UC-42) và hiện trên hàng chờ SCR-C03; NV bấm “Nhận ca”.",
desc="Là nhân viên theo dõi đang trực, tôi muốn thấy ngay ca sự cố mới trong hàng chờ chung và nhận ca (người nhận trước thắng) để chịu trách nhiệm xử lý (D-28, D-33).",
pre="PRE-1. NV đang trực (onDuty = true); ca ở WAITING hoặc ESCALATED.",
post="""POST-1. Ca IN_PROGRESS, người xử lý = NV, takenAt; hủy job CASE_ESCALATE; ca đang ESCALATED → dừng chuông ở người thân (R-11).
POST-2. PRIORITY mọi người thân “Nhân viên {tên} đã tiếp nhận sự cố của {NCT}.”; máy NCT “Nhân viên {tên} đang xử lý, sẽ gọi cho bạn.”""",
nf="""51.0 Hàng chờ & nhận ca
1. Hệ thống tạo ca WAITING (mã ca, NCT, sự kiện gốc, loại, nguồn, thời điểm, NV/CV phụ trách), phát case.created tới mọi phiên CMS ≤ 5 giây; NV đang trực nhận âm báo lặp mỗi 30 giây tới khi ca được nhận.
2. NV mở SCR-C03 (GET /admin/cases): nhóm 1 — ca ESCALATED rồi WAITING, cũ nhất trước; nhóm 2 — ca mình đang xử lý. Mỗi dòng: thời gian chờ, NCT, tuổi, loại, nguồn, khu vực, nhãn “Của tôi”, trạng thái; quá CFG-25 phút tô đỏ; ESCALATED gắn nhãn “ĐÃ LEO THANG”.
3. NV bấm “Nhận ca” (POST /admin/cases/{id}/take).
4. Hệ thống kiểm tra theo UC51-BR1, cập nhật có điều kiện → IN_PROGRESS. (xem 51.0.E1 – 51.0.E4)
5. Hệ thống phát case.updated, gửi PRIORITY người thân, cập nhật máy NCT, mở SCR-C04 (UC-52).""",
af="""51.1 Nhiều ca cùng lúc
1. Một NV có thể xử lý nhiều ca; bất kỳ NV đang trực nào cũng nhận được mọi ca (không ưu tiên NV phụ trách — QT-31).""",
ex="""51.0.E1 Không phải vai trò STAFF — FORBIDDEN
51.0.E2 NV chưa trực — NOT_ON_DUTY
1. Hệ thống hiển thị “Bạn cần bắt đầu ca trực để nhận ca.”
51.0.E3 Ca đã đóng — CASE_CLOSED
1. Hệ thống hiển thị “Ca đã được đóng.”
51.0.E4 Người khác đã nhận trước — CASE_TAKEN
1. Hệ thống hiển thị “Ca đã được {tên} nhận lúc hh:mm:ss.”""",
fq="Mỗi ca sự cố Premium (ngã, chỉ số, SOS).",
rules="QT-12, QT-27, QT-31, UC51-BR1",
oth="""NFR-02 (ca hiện ở SCR-C03 ≤ 5 giây P95), NFR-14 (nhận ca đồng thời không bao giờ có 2 người xử lý — kiểm thử 10 yêu cầu song song).
@NETC""",
asm="Không có",
br="""UC51-BR1 | Kiểm tra nhận ca | 1. vai trò STAFF; 2. onDuty = true; 3. ca chưa CLOSED; 4. cập nhật có điều kiện status ∈ {WAITING, ESCALATED} → IN_PROGRESS, handlerId, takenAt — người nhận trước thắng."""),

dict(n=52, pa="Nhân viên theo dõi", sa="NCT, Người thân (nhận cuộc gọi / thông báo tiến trình)",
trg="NV người xử lý mở SCR-C04 sau khi nhận ca (UC-51).",
desc="Là nhân viên theo dõi xử lý ca, tôi muốn xem đầy đủ thông tin NCT (thẻ y tế, hồ sơ, chỉ số, ảnh/clip, vị trí, camera), gọi điện cho NCT / người thân (ngoài hệ thống), ghi tiến trình, nhờ chuyên viên, điều đội và đóng ca với kết quả.",
pre="PRE-1. NV là người xử lý của ca; ca ở IN_PROGRESS / DISPATCHED / ON_SITE.",
post="""POST-1. Ca CLOSED với outcome, closedAt, tóm tắt; PRIORITY mọi người thân “Sự cố của {NCT} đã được xử lý xong: {kết quả}.”
POST-2. Máy NCT xóa dòng “người hỗ trợ”; hủy mọi job còn treo; phiên xem camera của NV bị cắt.""",
nf="""52.0 Xử lý ca sự cố
1. NV mở SCR-C04 (GET /admin/cases/{id}); hệ thống hiển thị NCT (tuổi, giới tính, địa chỉ + bản đồ, khu vực, gói, NV/CV phụ trách), dòng tiến trình, thẻ y tế (UC-61), hồ sơ sức khỏe tóm tắt (UC-60), chỉ số 10 phút gần nhất + trực tiếp, ảnh/clip, vị trí GPS (SOS), SĐT đầy đủ NCT / người thân / liên hệ SOS. Mở SCR-C04 được ghi nhật ký.
2. NV gọi NCT / người thân / 115 bằng điện thoại ngoài hệ thống.
3. NV ghi tiến trình (POST /admin/cases/{id}/notes), dùng mẫu nhanh (“Đã gọi NCT — không nghe máy”, “Đã gọi NCT — NCT trả lời ổn”, “Đã gọi người thân {tên}”, “Đã gọi 115”), có cờ “Chỉ nội bộ” (mặc định tắt — dòng hiện cho người thân).
4. Khi cần: nhờ chuyên viên (UC-54), điều đội (UC-53), xem camera (UC-16), tạo lượt chăm sóc sau sự cố (UC-72).
5. NV bấm “Đóng ca”, chọn kết quả, (tùy chọn) lý do chi tiết, nhập tóm tắt.
6. Hệ thống kiểm tra (UC52-BR1) → CLOSED; phát case.updated; gửi PRIORITY người thân; hủy job leo thang / lặp chuông. (xem 52.0.E1 – 52.0.E3)""",
af="""52.1 Người khác mở ca
1. NV khác, Admin xem SCR-C04 chỉ đọc (mọi nút hành động vô hiệu); CV được nhờ xem ở chế độ tư vấn (UC-54).""",
ex="""52.0.E1 Người không phải người xử lý thao tác — FORBIDDEN
52.0.E2 Thao tác trên ca đã đóng — CASE_CLOSED
52.0.E3 Còn lượt điều đội chưa kết thúc
1. Hệ thống hiển thị “Còn {n} lượt điều đội chưa kết thúc”.
52.0.E4 Ca mở quá CFG-25 phút
1. SCR-C03, SCR-C04 tô đỏ; Admin thấy ở SCR-C03.""",
fq="Mỗi ca sự cố Premium.",
rules="QT-29, QT-30, UC52-BR1, UC52-BR2",
oth="""API: GET /admin/cases/{id}, POST /admin/cases/{id}/notes, /consult, /dispatches, /live-sessions, /close; POST /admin/elders/{id}/home-visits. NFR-02 (tiến trình tới SCR-F16 ≤ 5 giây).
Mỗi lần mở xem SĐT đầy đủ và mở SCR-C04 được ghi nhật ký (UC-89).
@NETC""",
asm="NV gọi điện bằng điện thoại ngoài hệ thống (server không gọi thoại).",
br="""UC52-BR1 | Kiểm tra đóng ca | Kết quả bắt buộc (6 mã outcome); lý do chi tiết (tùy chọn) là mục CASE_OUTCOME đang hiển thị thuộc đúng outcome; tóm tắt 10–1000 ký tự (HOSPITAL_TRANSFER ghi rõ nơi chuyển đến); SUPPORTED_ON_SITE cần ≥ 1 lượt điều đội từng ARRIVED (“Chưa có đội nào tới nơi”); không còn lượt CALLED / EN_ROUTE / ARRIVED. Ghi chú tiến trình 1–1000 ký tự.
UC52-BR2 | Trạng thái ca | WAITING → ESCALATED (UC-55); WAITING/ESCALATED → IN_PROGRESS (nhận ca) hoặc CLOSED FALSE_ALARM (NCT hủy SOS — UC-20); IN_PROGRESS → DISPATCHED (lượt điều đội đầu tiên); DISPATCHED → ON_SITE (một lượt ARRIVED) hoặc IN_PROGRESS (mọi lượt CANCELLED); IN_PROGRESS/DISPATCHED/ON_SITE → CLOSED."""),

dict(n=53, pa="Nhân viên theo dõi", sa="Người thân, NCT (nhận thông báo đội đang đến)",
trg="NV người xử lý bấm “Điều đội” trong khối “Điều đội” của SCR-C04.",
desc="Là nhân viên theo dõi, tôi muốn điều đội hiện trường (gọi điện ngoài hệ thống) tới nhà NCT và cập nhật trạng thái lượt điều đội để người thân và NCT biết người hỗ trợ đang đến (D-32).",
pre="PRE-1. NV là người xử lý ca đang mở; có đội hiện trường ACTIVE (UC-85).",
post="""POST-1. Lượt điều đội (dispatches) CALLED → EN_ROUTE → ARRIVED → DONE (hoặc CANCELLED); ca DISPATCHED / ON_SITE tương ứng.""",
nf="""53.0 Điều đội hiện trường
1. NV bấm “Điều đội”; hệ thống hiển thị đội ACTIVE (GET /admin/field-teams): đội RESPONSE cùng khu vực NCT đứng đầu, rồi RESPONSE khu vực khác, rồi CARE; mỗi đội: tên, loại, khu vực, SĐT, số lượt đang đi.
2. NV gọi điện cho đội (ngoài hệ thống), chọn đội, nhập giờ dự kiến tới, ghi chú.
3. Hệ thống (POST /admin/cases/{id}/dispatches) tạo lượt CALLED; ca IN_PROGRESS → DISPATCHED; thêm dòng tiến trình; PRIORITY người thân “Trung tâm đã điều {tên đội} tới nhà {NCT}, dự kiến hh:mm.”; máy NCT “Người hỗ trợ đang đến”.
4. NV cập nhật theo điện thoại của đội: Đang đến → Đã tới → Hoàn tất (PATCH /admin/dispatches/{id}).
5. ARRIVED → ca ON_SITE, PRIORITY người thân “{tên đội} đã tới nhà {NCT} lúc hh:mm”, máy NCT “Người hỗ trợ đã tới”.""",
af="""53.1 Hủy lượt điều đội
1. CALLED/EN_ROUTE/ARRIVED → CANCELLED (lý do bắt buộc); mọi lượt đều hủy → ca về IN_PROGRESS.

53.2 Nhiều lượt cho một ca
1. Được phép (vd đội xử lý + đội chăm sóc). Gọi 115 không phải lượt điều đội — NV ghi tiến trình và có thể đóng ca với CALLED_115.""",
ex="""53.0.E1 Chưa chọn đội / đội không ACTIVE
1. Hệ thống hiển thị “Vui lòng chọn đội”.
53.0.E2 Chuyển trạng thái lùi — VALIDATION_ERROR
1. Hệ thống hiển thị “Không thể chuyển sang trạng thái này”.""",
fq="Một phần các ca sự cố cần hỗ trợ tại nhà.",
rules="UC53-BR1",
oth="""API: GET /admin/field-teams (NV chỉ đọc — R-19), POST /admin/cases/{id}/dispatches, PATCH /admin/dispatches/{id}.
Người thân không thấy SĐT đội (UC-56).
@NETC""",
asm="Đội hiện trường nằm ngoài hệ thống, được điều qua điện thoại (D-32); trong demo do người đóng vai (A-07).",
br="""UC53-BR1 | Kiểm tra lượt điều đội | Đội bắt buộc, ACTIVE; giờ dự kiến tới (không bắt buộc) > hiện tại và ≤ hiện tại + 24 giờ (“Giờ dự kiến không hợp lệ”); ghi chú ≤ 500; lý do hủy 5–200 (“Lý do hủy từ 5–200 ký tự”); trạng thái chỉ đi tới, không lùi."""),

dict(n=54, pa="Chuyên viên y tế", sa="Nhân viên theo dõi (người nhờ)",
trg="NV người xử lý bấm “Nhờ chuyên viên” trên SCR-C04.",
desc="Là chuyên viên y tế, tôi muốn được NV nhờ tư vấn trong ca sự cố, xem dữ liệu của NCT ở chế độ tư vấn và ghi lời tư vấn cho NV, để ca được xử lý đúng chuyên môn.",
pre="PRE-1. Ca đang mở; NV là người xử lý; CV được nhờ ở trạng thái ACTIVE.",
post="""POST-1. Lời tư vấn được ghi vào dòng tiến trình; NV nhận cảnh báo CMS.
POST-2. Quyền xem tạm của CV hết khi ca CLOSED (trừ khi CV là phụ trách).""",
nf="""54.0 Nhờ & tư vấn
1. NV bấm “Nhờ chuyên viên” (POST /admin/cases/{id}/consult): mặc định CV phụ trách của NCT, chọn được CV ACTIVE khác; nhập lời nhắn 5–500 ký tự.
2. Hệ thống gửi cảnh báo CMS tới CV “Ca {mã} — NV {tên} cần hỗ trợ: {lời nhắn}” (âm thanh, lặp mỗi 60 giây tới khi CV mở).
3. CV mở SCR-C04 ở chế độ tư vấn: xem mọi dữ liệu như NV (quyền tạm theo QT-29 trong khi ca mở); không nhận/đóng ca, không điều đội, không xem camera.
4. CV ghi tư vấn (POST /admin/cases/{id}/advice, 1–2000 ký tự). (xem 54.0.E1, 54.0.E2)
5. Hệ thống thêm dòng tiến trình, gửi cảnh báo CMS tới NV người xử lý; người thân chỉ thấy dòng “Chuyên viên đã tư vấn” trên SCR-F16.""",
af="""54.1 Nhờ nhiều lần / nhiều CV
1. Được phép; NV quyết định chuyển lời tới người thân qua ghi tiến trình.""",
ex="""54.0.E1 CV không phải người được nhờ — FORBIDDEN
54.0.E2 Ca đã đóng — CASE_CLOSED""",
fq="Một phần các ca sự cố có yếu tố sức khỏe.",
rules="QT-29, QT-30, UC54-BR1",
oth="""API: POST /admin/cases/{id}/consult, POST /admin/cases/{id}/advice. Mọi lần CV được nhờ xem dữ liệu được ghi nhật ký (UC-89).
@NETC""",
asm="Không có",
br="""UC54-BR1 | Phạm vi tư vấn | Lời nhắn 5–500 ký tự; tư vấn 1–2000 ký tự; người thân không thấy nội dung tư vấn; CV không xem camera trực tiếp (R-15)."""),

dict(n=55, pa="Bộ hẹn giờ (jobs) — CASE_ESCALATE", sa="Người thân (nhận ALARM, xác nhận), Admin (nhận cảnh báo leo thang)",
trg="Đến mốc createdAt + CFG-18 của một ca mà ca vẫn WAITING.",
desc="Là hệ thống, khi không nhân viên nào nhận ca trong CFG-18 phút, tôi leo thang: đổ chuông lặp tới người thân như gói Free và báo Admin, để sự cố không bị bỏ sót (D-29).",
pre="PRE-1. Ca ở WAITING; job CASE_ESCALATE được hẹn lúc tạo ca (CFG-18 đọc lúc tạo ca).",
post="""POST-1. Ca ESCALATED, escalatedAt; ALARM lặp tới người thân; Admin nhận cảnh báo; ca vẫn chờ NV nhận và đóng.""",
nf="""55.0 Leo thang
1. Lúc tạo ca, hệ thống hẹn job tại createdAt + CFG-18.
2. Job chạy: ca còn WAITING → ESCALATED, escalatedAt (QT-28); ca đã nhận / đóng → bỏ qua.
3. Hệ thống: (a) gửi ALARM tới mọi người thân như UC-21 (kèm “Trung tâm chưa tiếp nhận”), lặp mỗi CFG-02 phút; (b) cảnh báo CMS tới mọi Admin đang đăng nhập “Ca {mã} của {NCT} chưa có nhân viên nhận sau {CFG-18} phút” + tô đỏ ở SCR-C03; (c) âm báo tăng cường ở SCR-C03 của mọi NV đang trực; (d) dòng tiến trình “Đã leo thang”. (xem 55.0.E1)
4. Người thân bấm “TÔI ĐÃ BIẾT” trên SCR-F15 (POST /events/{id}/ack) → dừng chuông với mọi người thân, NOTI người thân khác “{Tên} đã biết sự cố của {NCT}”, dòng tiến trình “Người thân {tên} đã xác nhận”; ca vẫn ESCALATED. (xem 55.0.E2)
5. NV nhận ca (UC-51) → IN_PROGRESS; chuông còn lặp → dừng ở mọi người thân (R-11); PRIORITY “Nhân viên {tên} đã tiếp nhận”.""",
af="""55.1 Admin xử lý ngoài hệ thống
1. Admin không nhận ca được; Admin gọi điện cho NV / người thân ngoài hệ thống; ca leo thang vẫn hiện tới khi có NV nhận.""",
ex="""55.0.E1 Không có người thân ACTIVE
1. Bỏ (a); cảnh báo Admin ghi thêm “KHÔNG CÓ NGƯỜI THÂN NHẬN”.
55.0.E2 Hai người thân bấm gần cùng lúc — EVENT_ALREADY_ACK
1. Người tới server trước là người xác nhận (QT-15).""",
fq="Chỉ khi không NV nào nhận ca trong CFG-18 phút (hiếm trong vận hành bình thường).",
rules="QT-13, QT-14, QT-15, QT-28",
oth="NFR-03 (leo thang đúng CFG-18 ± 5 giây). Ca nhận trước mốc → không bao giờ leo thang, người thân không đổ chuông.",
asm="Không có",
br="""UC55-BR1 | Leo thang một lần | Mỗi ca leo thang tối đa 1 lần; người thân xác nhận chỉ dừng chuông, không làm ca ngừng chờ NV."""),

dict(n=56, pa="Người thân", sa="Không có",
trg="Người thân chạm thông báo PRIORITY của ca, hoặc mở ca từ SCR-F09 / SCR-F17 → SCR-F16.",
desc="Là người thân của NCT Premium, tôi muốn theo dõi realtime tiến trình xử lý sự cố của trung tâm (ai đang xử lý, đội đã điều, đội đã tới, kết quả) mà không bị đổ chuông lặp.",
pre="PRE-1. NCT Premium có ca sự cố; người thân có liên kết ACTIVE.",
post="POST-1. Không thay đổi dữ liệu ca (người thân không thao tác trên ca, trừ “TÔI ĐÃ BIẾT” khi leo thang — UC-55).",
nf="""56.0 Theo dõi tiến trình ca
1. Người thân chạm PRIORITY → mở thẳng SCR-F16 (không qua SCR-F15 — R-20).
2. Hệ thống (GET /cases/{id}) hiển thị thanh bước: Đang chờ trung tâm → (Đã leo thang) → NV {tên} đang xử lý → Đã điều {đội} (dự kiến hh:mm) → Đội đã tới → Đã xử lý xong: {kết quả}.
3. Hệ thống hiển thị dòng tiến trình: sự kiện, nguồn, ghi chú không nội bộ của NV, dòng “Chuyên viên đã tư vấn”, lượt điều đội (tên đội, loại, giờ dự kiến, trạng thái — không SĐT đội), ảnh/clip, vị trí GPS.
4. Màn đang mở kết nối Socket.IO namespace /family, vào phòng của ca, nhận case.updated, cập nhật ≤ 5 giây. (xem 56.0.E1)
5. Người thân dùng các nút “Gọi {NCT}”, “Gọi trung tâm” (CFG-19), “Gọi 115”, “Thẻ y tế”, “Xem trực tiếp”, “Xem clip”.""",
af="""56.1 Đổi trạng thái ca
1. Mỗi lần đổi trạng thái → PRIORITY tới người thân, chạm mở thẳng SCR-F16.""",
ex="""56.0.E1 Mất socket
1. App gọi GET /cases/{id} mỗi 10 giây.""",
fq="Mỗi ca sự cố Premium, từ lúc tạo tới khi đóng.",
rules="QT-29, UC56-BR1",
oth="NFR-02 (cập nhật tiến trình tới SCR-F16 ≤ 5 giây). Ghi chú NV đánh dấu “Chỉ nội bộ” không hiện cho người thân.",
asm="Không có",
br="""UC56-BR1 | Nội dung người thân được thấy | Không hiện ghi chú “Chỉ nội bộ”, nội dung tư vấn của CV và SĐT đội hiện trường."""),
]

# =====================================================================================================
# M8 — Sức khỏe
# =====================================================================================================
UC_DATA += [
dict(n=60, pa="Người thân, Chuyên viên y tế", sa="Nhân viên theo dõi (chỉ xem)",
trg="Người thân mở SCR-F23; CV phụ trách mở hồ sơ sức khỏe trong SCR-C05; NV / CV đang tư vấn mở từ SCR-C04 / SCR-C05.",
desc="Là người thân hoặc chuyên viên phụ trách, tôi muốn khai báo và cập nhật hồ sơ sức khỏe của NCT Premium (nhóm máu, bệnh nền, dị ứng, thuốc đang dùng…) để trung tâm xử lý sự cố chính xác hơn.",
pre="""PRE-1. NCT có gói Premium.
PRE-2. Người thân có liên kết ACTIVE; CV là phụ trách; NV / CV xem theo QT-29.""",
post="""POST-1. Hồ sơ sức khỏe (health_profiles) được lưu (mã hóa); lịch sử thay đổi ghi người sửa, thời điểm, trường, giá trị cũ.
POST-2. Mỗi lần NV / CV mở hồ sơ được ghi nhật ký (UC-89).""",
nf="""60.0 Cập nhật hồ sơ sức khỏe
1. Người dùng mở hồ sơ sức khỏe (SCR-F23 / SCR-C05).
2. Hệ thống hiển thị: nhóm máu, bệnh nền (gợi ý từ danh mục), tiền sử, dị ứng / “Không có dị ứng đã biết”, thuốc đang dùng (chữ tự do), số thẻ BHYT, khả năng vận động, ghi chú khẩn cấp.
3. Người dùng sửa và bấm “Lưu”.
4. Hệ thống kiểm tra (UC60-BR1) và phiên bản (version). (xem 60.0.E1, 60.0.E2)
5. Hệ thống lưu, ghi lịch sử thay đổi; hồ sơ chưa “đủ mục” → SCR-F09 hiện nhắc “Hoàn thiện hồ sơ sức khỏe để trung tâm xử lý sự cố tốt hơn”.""",
af="""60.1 Nhân viên xem
1. NV (phụ trách hoặc đang xử lý ca mở) và CV đang tư vấn chỉ xem, không sửa. Admin không xem.""",
ex="""60.0.E1 Sửa đồng thời — VALIDATION_ERROR
1. Người lưu sau với phiên bản cũ nhận “Hồ sơ vừa được người khác cập nhật”, tải lại rồi sửa tiếp.
60.0.E2 Không có quyền — FORBIDDEN / PREMIUM_REQUIRED
1. CV không phụ trách, không có ca mở → FORBIDDEN; NV gọi PUT → FORBIDDEN; NCT Free → PREMIUM_REQUIRED (dữ liệu cũ giữ nguyên).""",
fq="Khai báo 1 lần khi lên Premium, cập nhật khi có thay đổi; NV/CV xem trong ca sự cố.",
rules="QT-17, QT-29, UC60-BR1, UC60-BR2",
oth="""API: GET|PUT /elders/{id}/health-profile, GET|PUT /admin/elders/{id}/health-profile (PUT chỉ CV). NFR-17 (mã hóa khi lưu), NFR-19 (chặn chụp màn hình).
Thông tin cá nhân (họ tên, ngày sinh, địa chỉ…) thuộc hồ sơ NCT (UC-04), sửa ở SCR-F28 mọi gói.""",
asm="Không có",
br="""UC60-BR1 | Kiểm tra dữ liệu | Nhóm máu A+…O−/Chưa rõ; bệnh nền và dị ứng ≤ 20 mục × 2–100 ký tự, không trùng; tiền sử ≤ 1000; thuốc đang dùng chữ tự do ≤ 500 (chỉ tham khảo khi cấp cứu — R-24); BHYT 2 chữ in hoa + 13 chữ số; khả năng vận động, ghi chú khẩn cấp ≤ 500.
UC60-BR2 | Hồ sơ “đủ mục” | Nhóm máu ≠ “Chưa rõ” và đã khai bệnh nền (hoặc “Không có”) và đã khai dị ứng (hoặc “Không có dị ứng đã biết”)."""),

dict(n=61, pa="Người thân", sa="Nhân viên theo dõi, Chuyên viên y tế (xem trong ca)",
trg="Người thân bấm “Thẻ y tế” từ SCR-F15 (khi leo thang), SCR-F16, SCR-F09 (SCR-F24); NV / CV mở thẻ trên SCR-C04.",
desc="Là người thân, tôi muốn mở thẻ y tế khẩn cấp của NCT bằng 1 chạm (kể cả khi mạng yếu) để đưa cho nhân viên cấp cứu xem; NV dùng thẻ trong ca sự cố.",
pre="PRE-1. NCT có gói Premium.",
post="POST-1. Không thay đổi dữ liệu; mở thẻ trên CMS được ghi nhật ký.",
nf="""61.0 Mở thẻ y tế khẩn cấp
1. Người dùng bấm “Thẻ y tế”.
2. Hệ thống (GET /elders/{id}/card) tổng hợp chỉ đọc: ảnh, họ tên, tuổi, giới tính, nhóm máu, bệnh nền, dị ứng (chữ đỏ), thuốc đang dùng, khả năng vận động, ghi chú khẩn cấp, BHYT, địa chỉ, SĐT NCT, liên hệ SOS, số tổng đài (CFG-19), NV phụ trách, nhịp tim + SpO2 gần nhất (thời điểm đo).
3. Người thân bấm “Hiển thị cho nhân viên cấp cứu” → chữ lớn toàn màn hình (không gửi file ra ngoài).""",
af="""61.1 Mở khi mất mạng
1. App mở bản đệm mã hóa gần nhất trên máy người thân (cập nhật mỗi khi hồ sơ đổi).""",
ex="""61.0.E1 NCT Free — PREMIUM_REQUIRED""",
fq="Khi có sự cố hoặc đi khám, cấp cứu.",
rules="QT-17, QT-29, UC61-BR1",
oth="NFR-17 (bản đệm mã hóa), NFR-19 (chặn chụp màn hình).",
asm="Không có",
br="""UC61-BR1 | Truy cập nhanh | Mở thẻ tổng ≤ 2 thao tác từ thông báo; vẫn mở được bản đệm khi máy người thân mất mạng."""),

dict(n=62, pa="Bộ hẹn giờ (jobs) — WEEKLY_REPORT", sa="Người thân (xem bản đã phát hành); Nhân viên theo dõi, Chuyên viên y tế (xem trên CMS)",
trg="Đến thời điểm CFG-30 (mặc định Thứ Hai 07:00).",
desc="Là hệ thống, tôi tự tổng hợp báo cáo sức khỏe tuần cho mỗi NCT Premium (nhịp tim, SpO2, thời gian đeo, vận động, sự cố, số lần vượt ngưỡng) để chuyên viên nhận xét rồi phát hành cho người thân (D-34).",
pre="PRE-1. NCT có gói Premium tại thời điểm chạy job.",
post="""POST-1. Báo cáo tuần (weekly_reports) DRAFT gán CV phụ trách hiện tại; cảnh báo CMS tới CV “Có {n} báo cáo tuần chờ nhận xét”.
POST-2. Người thân chưa thấy bản DRAFT (QT-34).""",
nf="""62.0 Sinh báo cáo tuần
1. Job WEEKLY_REPORT chạy tại CFG-30 cho mọi NCT Premium; kỳ báo cáo Thứ Hai 00:00 → Chủ nhật 23:59:59 (UTC+7) tuần trước.
2. Hệ thống tính các chỉ số từ vitals_minute, events, incident_cases theo UC62-BR1.
3. Thời gian đeo < 20 % → gắn nhãn “Dữ liệu không đủ để đánh giá”.
4. Hệ thống lưu DRAFT, gán CV phụ trách, gửi cảnh báo CMS.""",
af="""62.1 NCT chỉ Premium một phần tuần
1. Chỉ tính phần Premium, ghi “Dữ liệu từ dd/MM”.

62.2 NCT chưa có CV phụ trách
1. Báo cáo vào nhóm “Chưa có chuyên viên” ở SCR-C06 và việc chờ “Phân công” của Admin.

62.3 Xem báo cáo
1. Người thân xem bản PUBLISHED ở SCR-F25 (GET /elders/{id}/weekly-reports, mới nhất trước); NV/CV xem ở SCR-C05, SCR-C06 theo QT-29.""",
ex="Không có",
fq="1 lần/tuần/NCT Premium.",
rules="QT-29, QT-34, UC62-BR1",
oth="NFR-03 (job chạy bù khi backend khởi động lại). NCT Free lúc chạy job → không sinh báo cáo.",
asm="Không có",
br="""UC62-BR1 | Công thức báo cáo | Nhịp tim: TB, thấp nhất, cao nhất, TB theo ngày. SpO2: TB, thấp nhất, % thời gian < CFG-13. Thời gian đeo: giờ/tuần, % so với thời gian Premium. Vận động: phút vận động TB/ngày (vitals_minute.active). Sự cố: số sự kiện theo loại và kết quả, số ca, số lần leo thang. Số lần vượt ngưỡng: số đoạn liên tục ≥ 1 phút có TB phút ngoài CFG-12/13. So sánh % với tuần trước (nhịp tim TB, SpO2 TB, giờ đeo)."""),

dict(n=63, pa="Chuyên viên y tế", sa="Người thân (nhận báo cáo đã phát hành); Bộ hẹn giờ (jobs) — REPORT_AUTOPUBLISH",
trg="CV phụ trách mở SCR-C06 có báo cáo DRAFT chờ nhận xét.",
desc="Là chuyên viên y tế phụ trách, tôi muốn viết nhận xét và khuyến nghị cho báo cáo tuần của NCT rồi phát hành để người thân nhận được, và đề xuất chăm sóc tại nhà khi thấy bất thường.",
pre="PRE-1. Báo cáo ở DRAFT; người thao tác là CV phụ trách của NCT.",
post="""POST-1. Báo cáo PUBLISHED, publishedAt, người phát hành; mọi người thân nhận NOTI.""",
nf="""63.0 Nhận xét & phát hành
1. CV mở SCR-C06 (GET /admin/weekly-reports?status=DRAFT&mine=true): danh sách báo cáo chờ nhận xét của NCT mình phụ trách, cũ nhất trước.
2. CV mở báo cáo: chỉ số, biểu đồ, danh sách sự cố, liên kết SCR-C05.
3. CV viết Nhận xét + Khuyến nghị, lưu nháp nhiều lần (PUT /admin/weekly-reports/{id}/comment). (xem 63.0.E1)
4. CV bấm “Phát hành” (POST /admin/weekly-reports/{id}/publish).
5. Hệ thống kiểm tra có nhận xét → PUBLISHED; NOTI mọi người thân “Báo cáo sức khỏe tuần dd/MM–dd/MM của {NCT} đã có nhận xét của chuyên viên.” (mở SCR-F25). (xem 63.0.E2)""",
af="""63.1 Đề xuất chăm sóc tại nhà
1. CV bấm “Đề xuất chăm sóc tại nhà” → tạo lượt origin CENTER gắn reportId (UC-72).

63.2 Tự phát hành sau 72 giờ (R-16)
1. Báo cáo còn DRAFT sau 72 giờ kể từ lúc sinh → hệ thống tự PUBLISHED với nhận xét “Chưa có nhận xét của chuyên viên” (người phát hành = hệ thống), NOTI người thân, cảnh báo CMS tới Admin để nhắc CV.

63.3 Đổi CV phụ trách
1. Báo cáo DRAFT chuyển sang CV mới, giữ nháp nhận xét.

63.4 Danh sách NCT phụ trách
1. CV mở tab “NCT phụ trách” trong SCR-C06 (GET /admin/monitor/elders?mine=true) → SCR-C05.""",
ex="""63.0.E1 CV không phải phụ trách — FORBIDDEN
63.0.E2 Sửa / phát hành bản đã PUBLISHED — REPORT_ALREADY_PUBLISHED
1. Hệ thống hiển thị “Báo cáo đã phát hành, không thể sửa.”""",
fq="1 lần/tuần cho mỗi NCT phụ trách.",
rules="QT-34, UC63-BR1",
oth="""Phát hành báo cáo được ghi nhật ký (UC-89). NCT hết Premium khi báo cáo còn DRAFT → báo cáo bị hủy (UC-32).
@NETC""",
asm="Không có",
br="""UC63-BR1 | Kiểm tra nhận xét | Nhận xét bắt buộc 10–2000 ký tự (“Nhận xét từ 10–2000 ký tự”); khuyến nghị ≤ 10 mục × ≤ 300 ký tự (“Mỗi khuyến nghị tối đa 300 ký tự, tối đa 10 mục”)."""),
]

# =====================================================================================================
# M9 — Chăm sóc tại nhà
# =====================================================================================================
UC_DATA += [
dict(n=70, pa="Người thân", sa="Nhân viên theo dõi (nhận cảnh báo lượt mới)",
trg="Người thân bấm “Đặt lịch” trên SCR-F26.",
desc="Là người thân của NCT Premium, tôi muốn đặt từng lượt chăm sóc tại nhà (ngày, buổi, dịch vụ, ghi chú) trong hạn mức miễn phí của tháng, và được hướng dẫn mua lượt thêm khi hết hạn mức (D-35).",
pre="PRE-1. NCT có gói Premium, hồ sơ ACTIVE; người thân có liên kết ACTIVE.",
post="""POST-1. Lượt chăm sóc (home_visits) REQUESTED, origin FAMILY, paid = false; hạn mức tháng cập nhật.
POST-2. Hết hạn mức: không tạo lượt, chuyển sang mua lượt thêm (UC-73).""",
nf="""70.0 Đặt lịch chăm sóc
1. Người thân mở SCR-F26: danh sách lượt (sắp tới / đã qua) + “Còn {x}/{CFG-27} lượt miễn phí tháng MM” (GET /elders/{id}/home-visit-quota).
2. Người thân bấm “Đặt lịch” → SCR-F27: chọn ngày, buổi, dịch vụ (GET /home-visit-services), ghi chú, kiểm tra địa chỉ.
3. Người thân bấm “Đặt lịch” (POST /elders/{id}/home-visits).
4. Hệ thống kiểm tra (UC70-BR1) và hạn mức của tháng của ngày hẹn (QT-32). (xem 70.0.E1 – 70.0.E3)
5. Còn lượt → tạo REQUESTED, paid = false; NOTI người thân khác; cảnh báo CMS tới NV phụ trách; SCR-F26 cập nhật hạn mức.""",
af="Không có",
ex="""70.0.E1 Hết lượt miễn phí — VISIT_QUOTA_EXCEEDED
1. SCR-F27 hiện “Đã dùng hết {CFG-27} lượt miễn phí tháng MM. Lượt thêm: {giá} đ.” + nút “Thanh toán” → UC-73.
70.0.E2 Đặt quá sát / quá xa — VISIT_LEAD_TIME
1. Hệ thống hiển thị “Vui lòng đặt trước ít nhất {CFG-28} giờ” hoặc “Chỉ đặt trước tối đa 60 ngày”.
70.0.E3 Trùng ngày + buổi — VISIT_SESSION_DUPLICATE
1. Hệ thống hiển thị “{NCT} đã có lịch chăm sóc buổi này”.""",
fq="Vài lần/tháng/NCT Premium (hạn mức CFG-27 = 2 lượt miễn phí/tháng).",
rules="QT-04, QT-32, UC70-BR1",
oth="@NET",
asm="Không có",
br="""UC70-BR1 | Kiểm tra đặt lịch | Đặt từng lượt, không lịch lặp (R-05); giờ bắt đầu buổi ≥ hiện tại + CFG-28 và ≤ hôm nay + 60 ngày; buổi Sáng (08:00–12:00) hoặc Chiều (13:00–17:00); dịch vụ là mục danh mục đang hiển thị; ghi chú ≤ 500; địa chỉ 5–255 ký tự (mặc định địa chỉ hồ sơ NCT); không trùng ngày + buổi với lượt chưa hủy."""),

dict(n=71, pa="Nhân viên theo dõi", sa="Người thân (nhận lịch đã xếp)",
trg="NV mở “Lịch chăm sóc tại nhà” (SCR-C07) có lượt REQUESTED.",
desc="Là nhân viên theo dõi, tôi muốn xếp lịch cho các lượt chăm sóc: chọn đội chăm sóc (CARE) và giờ đến dự kiến trong buổi, để người thân biết ai sẽ đến và lúc nào.",
pre="PRE-1. Lượt ở REQUESTED (hoặc SCHEDULED khi đổi); có đội CARE ACTIVE (UC-85). NV không cần đang trực.",
post="""POST-1. Lượt SCHEDULED với đội và giờ dự kiến; NOTI mọi người thân.""",
nf="""71.0 Xếp lịch & phân công người đi
1. NV mở SCR-C07 (GET /admin/home-visits): lượt REQUESTED (sớm nhất trước) và lịch theo ngày; lọc trạng thái, khoảng ngày, khu vực, “của tôi”.
2. NV mở một lượt, chọn đội CARE ACTIVE (cùng khu vực đứng đầu) và giờ đến dự kiến trong buổi.
3. NV bấm “Lưu” (PATCH /admin/home-visits/{id}); hệ thống kiểm tra (UC71-BR1). (xem 71.0.E1, 71.0.E2)
4. Hệ thống chuyển SCHEDULED, NOTI mọi người thân “Lịch chăm sóc dd/MM ({buổi}): {tên đội} sẽ đến khoảng hh:mm.”""",
af="""71.1 Đổi đội / giờ
1. Khi còn SCHEDULED, NV đổi được đội hoặc giờ; hệ thống gửi NOTI lại.""",
ex="""71.0.E1 Giờ ngoài buổi đã đặt
1. Hệ thống từ chối: “Giờ đến phải trong buổi {Sáng/Chiều}”.
71.0.E2 Đội đã có lượt khác trùng ±1 giờ
1. Hệ thống cảnh báo “Đội {tên} đã có lịch lúc hh:mm” (vẫn cho lưu).""",
fq="Mỗi lượt chăm sóc được đặt.",
rules="UC71-BR1",
oth="@NETC",
asm="Đội chăm sóc nằm ngoài hệ thống, NV liên hệ qua điện thoại (D-32).",
br="""UC71-BR1 | Kiểm tra xếp lịch | Đội bắt buộc, loại CARE, ACTIVE; giờ dự kiến thuộc buổi đã đặt; trùng lịch đội ±1 giờ chỉ cảnh báo."""),

dict(n=72, pa="Nhân viên theo dõi, Người thân", sa="Chuyên viên y tế (tạo lượt từ báo cáo tuần)",
trg="Đội báo đã tới / đã xong (NV cập nhật trên SCR-C07); người thân bấm “Hủy” trên SCR-F26; NV hủy trên SCR-C07; NV/CV tạo lượt từ ca sự cố hoặc báo cáo tuần.",
desc="Là nhân viên theo dõi, tôi muốn cập nhật thực hiện và ghi kết quả lượt chăm sóc, hoặc hủy lượt; là người thân, tôi muốn hủy lượt đã đặt với quy tắc hoàn lượt rõ ràng; trung tâm cũng tạo được lượt miễn phí sau sự cố hoặc khi báo cáo thấy bất thường.",
pre="PRE-1. Lượt ở REQUESTED / SCHEDULED / IN_PROGRESS tùy thao tác; NCT Premium.",
post="""POST-1. Hoàn tất: lượt COMPLETED với kết quả; NOTI người thân.
POST-2. Hủy: lượt CANCELLED; hạn mức / hoàn tiền theo UC72-BR1.""",
nf="""72.0 Thực hiện & hoàn tất
1. Đội báo đã tới → NV chuyển SCHEDULED → IN_PROGRESS.
2. Xong → NV ghi kết quả 10–2000 ký tự (việc đã làm, tình trạng NCT, đề xuất) → COMPLETED.
3. Hệ thống gửi NOTI người thân “Đã hoàn tất chăm sóc {NCT} ngày dd/MM.”; SCR-F26 hiện kết quả.
4. Kết quả cho thấy bất thường → NV ghi đề xuất, có thể nhờ CV xem (ngoài luồng ca).""",
af="""72.1 Người thân hủy (POST /home-visits/{id}/cancel)
1. Lượt REQUESTED/SCHEDULED và còn ≥ CFG-29 giờ trước giờ bắt đầu buổi → CANCELLED (lý do ≤ 200, không bắt buộc): lượt miễn phí hoàn lại hạn mức; lượt trả phí → danh sách chờ hoàn tiền (QT-33).
2. Hủy muộn (< CFG-29 giờ): lần gọi đầu trả VISIT_CANCEL_TOO_LATE “Hủy lúc này sẽ không được hoàn lượt/tiền. Vẫn hủy?” → người thân xác nhận → gọi lại với acceptForfeit: true → CANCELLED, quotaForfeited = true (lượt miễn phí vẫn tính đã dùng; lượt trả phí không hoàn tiền).

72.2 Trung tâm hủy (NV, SCR-C07)
1. Bất kỳ lúc nào trước COMPLETED; chọn loại lý do + lý do 5–500 ký tự; xử lý hạn mức / hoàn tiền theo UC72-BR1.

72.3 Trung tâm tạo lượt (POST /admin/elders/{id}/home-visits — NV hoặc CV)
1. Từ ca sự cố (UC-52) hoặc báo cáo tuần (UC-63): origin CENTER, paid = false, không tính hạn mức, không áp dụng CFG-28; gắn caseId / reportId.
2. NV có thể xếp luôn (SCHEDULED); NOTI người thân “Trung tâm đã tạo lịch chăm sóc {NCT} ngày dd/MM (miễn phí).”""",
ex="""72.0.E1 Kết quả không hợp lệ — VALIDATION_ERROR
1. Kết quả phải 10–2000 ký tự.""",
fq="Mỗi lượt chăm sóc; hủy thỉnh thoảng.",
rules="QT-32, QT-33, UC72-BR1, UC72-BR2",
oth="Hết hạn Premium / xóa hồ sơ → lượt REQUESTED/SCHEDULED tự CANCELLED, không tính lượt (QT-22).",
asm="Không có",
br="""UC72-BR1 | Hủy do trung tâm | Loại “Trung tâm không sắp xếp được / sự cố từ trung tâm”: lượt miễn phí không tính, lượt trả phí chờ hoàn tiền. Loại “Người thân hủy muộn (qua điện thoại) / NCT vắng nhà”: lượt miễn phí tính lượt, lượt trả phí không hoàn tiền.
UC72-BR2 | Trạng thái lượt | Đặt / IPN lượt trả phí / trung tâm tạo → REQUESTED; xếp đội + giờ → SCHEDULED; đội tới → IN_PROGRESS; ghi kết quả → COMPLETED; REQUESTED/SCHEDULED (/IN_PROGRESS với trung tâm) hủy → CANCELLED."""),

dict(n=73, pa="Người thân", sa="Cổng thanh toán VNPay, MoMo",
trg="Người thân đặt lượt khi đã hết hạn mức (VISIT_QUOTA_EXCEEDED ở UC-70) và bấm “Thanh toán”; người thân xem hạn mức trên SCR-F26.",
desc="Là người thân, tôi muốn biết NCT còn bao nhiêu lượt chăm sóc miễn phí trong tháng và mua thêm từng lượt qua VNPay / MoMo khi hết hạn mức; lượt trả phí chỉ được tạo khi thanh toán thành công.",
pre="PRE-1. NCT có gói Premium; người thân có liên kết ACTIVE.",
post="""POST-1. IPN hợp lệ: lượt home_visits REQUESTED, paid = true, gắn paymentId (trong cùng transaction); GET /payments/{id} trả visitId.
POST-2. IPN lặp không tạo lượt thứ hai (QT-19).""",
nf="""73.0 Mua lượt chăm sóc thêm
1. Từ 70.0.E1, người thân bấm “Thanh toán” → SCR-F20 với purpose = EXTRA_VISIT, số tiền = giá lượt thêm của dịch vụ đã chọn (chụp giá — QT-20).
2. App gửi POST /payments kèm lượt nháp visit (serviceId, scheduledDate, slot, note — không có visitId, R-08) → thanh toán theo UC-31.
3. IPN hợp lệ → hệ thống tạo lượt REQUESTED, paid = true, gắn paymentId.
4. Hệ thống gửi NOTI người thân “Đã đặt lượt chăm sóc ngày dd/MM (trả phí)”.""",
af="""73.1 Xem hạn mức
1. GET /elders/{id}/home-visit-quota?month trả month, freePerMonth (= CFG-27), used, remaining theo QT-32; NCT không Premium → hạn mức 0.

73.2 Ngày đã đặt vi phạm CFG-28 trong lúc thanh toán
1. Vẫn tạo lượt; NV liên hệ sắp xếp lại.

73.3 Hoàn tiền
1. Không tự động (D-38): lượt trả phí bị hủy theo quy tắc hoàn tiền → giao dịch vào “Chờ hoàn tiền” ở SCR-C09 → Admin hoàn ngoài hệ thống và đánh dấu REFUNDED_MANUAL (UC-83); SCR-F21 hiện “Đã hoàn”.""",
ex="""73.0.E1 Thanh toán thất bại / hết hạn đơn
1. Không tạo lượt; xem UC-31.""",
fq="Khi vượt CFG-27 lượt miễn phí trong tháng.",
rules="QT-19, QT-20, QT-32, QT-33",
oth="CFG-27 đổi → áp dụng ngay cho tháng hiện tại và các tháng sau (còn lại không âm). NFR-10.",
asm="Giá lượt thêm do Admin đặt trong danh mục dịch vụ chăm sóc (UC-86).",
br="""UC73-BR1 | Hạn mức | remaining = max(0, CFG-27 − số lượt đã dùng của tháng của ngày hẹn) (QT-32)."""),
]

# =====================================================================================================
# M10 — Web CMS quản trị
# =====================================================================================================
UC_DATA += [
dict(n=80, pa="Admin", sa="Nhân viên theo dõi, Chuyên viên y tế (đăng nhập CMS)",
trg="Nhân sự mở Web CMS (SCR-C01); Admin mở “Nhân sự CMS & phân công” (SCR-C12).",
desc="Là nhân sự trung tâm, tôi muốn đăng nhập CMS bằng email + mật khẩu + mã TOTP và chỉ thấy chức năng của vai trò mình; là Admin, tôi tạo và quản lý tài khoản 3 vai trò Admin / Nhân viên theo dõi / Chuyên viên y tế (D-31).",
pre="""PRE-1. Tài khoản CMS đã được tạo (Admin đầu tiên tạo bằng công cụ dòng lệnh khi cài đặt).
PRE-2. Người dùng có ứng dụng xác thực TOTP trên điện thoại.""",
post="""POST-1. Đăng nhập: phiên CMS theo QT-03; Admin → SCR-C08, NV → SCR-C02, CV → SCR-C06.
POST-2. Tạo tài khoản: cms_users với mật khẩu tạm 12 ký tự + mã thiết lập TOTP hiển thị một lần, cờ bắt buộc đổi mật khẩu.""",
nf="""80.0 Đăng nhập CMS
1. Người dùng nhập email, mật khẩu, mã TOTP 6 số trên SCR-C01 (POST /admin/auth/login).
2. Hệ thống kiểm tra thông tin, TOTP, trạng thái (xem 80.0.E1 – 80.0.E4); cờ bắt buộc đổi mật khẩu → đổi trước (UC-03).
3. Hệ thống tạo phiên, điều hướng theo vai trò; menu chỉ hiện chức năng của vai trò.

80.1 Quản lý nhân sự (Admin, SCR-C12)
1. Admin bấm “Thêm nhân sự”, nhập họ tên, email, SĐT, vai trò, chuyên môn (chỉ CV).
2. Hệ thống kiểm tra (UC80-BR1) → tạo tài khoản, hiển thị một lần mật khẩu tạm + mã thiết lập TOTP.
3. Admin sửa họ tên, SĐT, chuyên môn; đặt lại mật khẩu (POST /admin/cms-users/{id}/reset-password → mật khẩu tạm mới + mã TOTP mới, đăng xuất mọi phiên).
4. Admin khóa (lý do 5–500) / mở khóa: đăng xuất mọi phiên, NV → onDuty = false. (xem 80.1.E1 – 80.1.E4)""",
af="Không có",
ex="""80.0.E1 Sai email / mật khẩu — AUTH_INVALID
1. Hệ thống hiển thị “Email hoặc mật khẩu không đúng”.
80.0.E2 Sai TOTP — AUTH_TOTP_INVALID
1. Hệ thống hiển thị “Mã xác thực không đúng.”
80.0.E3 Tài khoản bị khóa — AUTH_LOCKED
80.0.E4 Sai nhiều lần — AUTH_TEMP_LOCKED (CFG-22/23)
80.1.E1 Khóa Admin cuối cùng — LAST_ADMIN
1. Hệ thống hiển thị “Phải còn ít nhất 1 admin đang hoạt động.”
80.1.E2 Tự khóa chính mình — FORBIDDEN
80.1.E3 Khóa NV còn ca đang xử lý — STAFF_HAS_OPEN_CASES
1. Hệ thống hiển thị “Nhân viên còn {n} ca đang xử lý.”
80.1.E4 Khóa NV/CV đang phụ trách NCT
1. Hệ thống cảnh báo “{n} NCT cần phân công lại” và đưa vào việc chờ “Phân công” (vẫn cho khóa).""",
fq="Đăng nhập mỗi ca làm việc; quản lý nhân sự thỉnh thoảng (demo: 4 NV, 2 CV, 2 Admin).",
rules="QT-01, QT-02, QT-03, QT-36, V-EMAIL, V-PASS, V-NAME, V-PHONE, UC80-BR1",
oth="""API: POST /admin/auth/login, /refresh, /logout, GET /admin/me, GET|POST /admin/cms-users, PATCH /admin/cms-users/{id}. Mọi thao tác quản lý nhân sự ghi nhật ký (UC-89). NFR-17 (TOTP secret mã hóa).
@NETC""",
asm="Mỗi nhân sự có ứng dụng xác thực TOTP trên điện thoại.",
br="""UC80-BR1 | Dữ liệu nhân sự | Họ tên V-NAME; email V-EMAIL, duy nhất trong cms_users (“Email đã được dùng cho tài khoản khác”); SĐT V-PHONE; vai trò ADMIN / STAFF / SPECIALIST, không sửa sau khi tạo; chuyên môn (chỉ CV) ≤ 100 ký tự. Mật khẩu CMS tối thiểu 10 ký tự; TOTP bắt buộc cho cả 3 vai trò (R-06)."""),

dict(n=81, pa="Admin", sa="Không có",
trg="Admin mở “Người dùng & hồ sơ NCT” (SCR-C08).",
desc="Là Admin, tôi muốn quản lý tài khoản người thân (khóa / mở khóa, đặt lại mật khẩu) và hồ sơ NCT ở mức metadata (gói, máy NCT, camera, vòng tay, phân công), cùng danh sách việc chờ xử lý.",
pre="PRE-1. Admin đã đăng nhập CMS.",
post="""POST-1. Thay đổi trạng thái tài khoản / liên kết / máy NCT được lưu và ghi nhật ký (UC-89).""",
nf="""81.0 Quản lý người thân
1. Admin mở tab Người thân (GET /admin/users): họ tên, SĐT (che; tìm được theo SĐT đầy đủ), trạng thái, số NCT theo dõi, ngày tạo, đăng nhập cuối; lọc trạng thái.
2. Admin khóa (lý do 5–500) → đăng xuất mọi phiên, chặn đăng nhập, ngừng nhận báo động (QT-13); hoặc mở khóa.
3. Admin đặt lại mật khẩu sau khi xác minh qua điện thoại (UC-03).

81.1 Quản lý hồ sơ NCT
1. Admin mở tab Hồ sơ NCT (GET /admin/elders): họ tên, tuổi, khu vực, trạng thái, gói + premiumUntil, số người thân, máy NCT, số camera, mã vòng + trạng thái, NV/CV phụ trách — không dữ liệu sức khỏe.
2. Admin gỡ máy NCT (vd mất điện thoại — UC-04), gỡ liên kết người thân, mở phân công (UC-82), gán / thu hồi vòng (UC-40). (xem 81.1.E1)""",
af="""81.2 Việc chờ xử lý (đầu SCR-C08)
1. Hệ thống hiển thị: NCT Premium chưa có vòng / chưa phân công; vòng cần thu hồi; sự kiện Free “KHÔNG CÓ NGƯỜI NHẬN”; giao dịch chờ hoàn tiền.""",
ex="""81.1.E1 Gỡ người thân cuối cùng — LAST_RELATIVE""",
fq="Hằng ngày khi vận hành.",
rules="QT-05, QT-13, QT-29",
oth="""API: GET /admin/users, PATCH /admin/users/{id}, POST /admin/users/{id}/reset-password, GET /admin/elders, GET /admin/elders/{id}, DELETE /admin/elders/{id}/members/{userId}, DELETE /admin/elders/{id}/device.
@NETC""",
asm="Không có",
br="""UC81-BR1 | Khóa người thân | Lý do 5–500 ký tự; người bị khóa khi sự kiện Free đang ALERTING không nhận lần lặp kế tiếp."""),

dict(n=82, pa="Admin", sa="Không có",
trg="Admin mở tab Phân công trong SCR-C12, hoặc từ việc chờ “Phân công NV/CV” trên SCR-C08.",
desc="Là Admin, tôi muốn gán cho mỗi NCT Premium 1 nhân viên phụ trách và 1 chuyên viên phụ trách để có người chịu trách nhiệm theo dõi và nhận xét báo cáo (D-33).",
pre="PRE-1. NCT có gói Premium; NV (STAFF) và CV (SPECIALIST) ACTIVE.",
post="""POST-1. Phân công hiệu lực ngay: quyền dữ liệu (QT-29), nhãn “Của tôi”, báo cáo DRAFT chuyển cho CV mới; ca đang mở giữ người xử lý.
POST-2. Lịch sử phân công lưu trong assignments (từ ngày – đến ngày); NOTI người thân.""",
nf="""82.0 Phân công
1. Admin chọn NCT, chọn NV và CV (danh sách hiện số NCT mỗi người đang phụ trách).
2. Admin bấm “Lưu” (PUT /admin/elders/{id}/assignment); thay người → xác nhận “Thay {cũ} bằng {mới}?”.
3. Hệ thống kiểm tra (UC82-BR1). (xem 82.0.E1)
4. Hệ thống lưu, gửi cảnh báo CMS tới người mới / cũ; NOTI người thân “Nhân viên phụ trách {NCT}: {tên}; chuyên viên: {tên}.” (SCR-F09 hiện tên).""",
af="""82.1 Hết hạn Premium
1. Hệ thống tự gỡ phân công (QT-22).""",
ex="""82.0.E1 NCT Free — PREMIUM_REQUIRED""",
fq="Mỗi NCT khi lên Premium; khi thay đổi nhân sự.",
rules="QT-29, QT-31, UC82-BR1",
oth="Phân công được ghi nhật ký (UC-89). Không giới hạn cứng số NCT mỗi người phụ trách.",
asm="Không có",
br="""UC82-BR1 | Kiểm tra phân công | NCT Premium; staffId là STAFF ACTIVE; specialistId là SPECIALIST ACTIVE; cả hai bắt buộc (“Vui lòng chọn nhân viên và chuyên viên phụ trách”)."""),

dict(n=83, pa="Admin", sa="Không có",
trg="Admin mở “Gói cước & giao dịch” (SCR-C09).",
desc="Là Admin, tôi muốn đặt giá các gói Premium 1 / 6 / 12 tháng, tra cứu giao dịch và đăng ký gói, và đánh dấu đã hoàn tiền thủ công cho lượt chăm sóc trả phí bị hủy (D-38).",
pre="PRE-1. Admin đã đăng nhập CMS.",
post="""POST-1. Gói cước lưu (giá mới chỉ áp dụng cho đơn tạo sau — QT-20).
POST-2. Đánh dấu hoàn tiền: refundStatus = REFUNDED_MANUAL, người đánh dấu, thời điểm; NOTI người trả.""",
nf="""83.0 Quản lý gói cước
1. Admin thêm / sửa gói: tên, thời hạn, giá, mô tả, trạng thái Đang bán / Ngừng bán. (UC83-BR1)
2. Hệ thống lưu; đổi giá chỉ áp dụng đơn tạo sau.

83.1 Tra cứu giao dịch
1. Admin lọc giao dịch (GET /admin/payments) theo khoảng ngày, trạng thái, cổng, mục đích; cột: thời điểm, mã đơn, NCT, người trả, mục đích, số tiền, cổng, trạng thái, mã giao dịch cổng, cờ “IPN trễ”, cảnh báo sai số tiền, trạng thái hoàn.
2. Chi tiết: nhật ký IPN (đã che khóa); không có thao tác sửa trạng thái đơn.
3. Admin xem đăng ký gói (GET /admin/subscriptions): NCT, kỳ, trạng thái ACTIVE/EXPIRED, đơn liên quan.""",
af="""83.2 Đánh dấu đã hoàn tiền
1. Admin chọn đơn PAID mục đích EXTRA_VISIT có lượt bị hủy thuộc diện hoàn (UC-72), nhập mã/ghi chú hoàn tiền 5–200 ký tự (POST /admin/payments/{id}/refund-mark).
2. Hệ thống lưu REFUNDED_MANUAL, NOTI người trả “Đã hoàn {số tiền} cho lượt chăm sóc ngày dd/MM.” (xem 83.2.E1)""",
ex="""83.0.E1 Đã có gói đang bán cho thời hạn này
1. Hệ thống hiển thị “Đã có gói đang bán cho thời hạn này”.
83.2.E1 Đơn không đủ điều kiện hoàn — VALIDATION_ERROR
1. Hệ thống hiển thị “Giao dịch không thuộc diện hoàn tiền”.""",
fq="Đặt giá thỉnh thoảng; tra cứu / hoàn tiền hằng tuần.",
rules="QT-20, QT-33, V-MONEY, UC83-BR1",
oth="""API: GET|POST /admin/plans, PATCH /admin/plans/{id}, GET /admin/payments, POST /admin/payments/{id}/refund-mark, GET /admin/subscriptions. Đổi giá gói, đánh dấu hoàn tiền được ghi nhật ký (UC-89).
@NETC""",
asm="Admin hoàn tiền ngoài hệ thống (chuyển khoản) trước khi đánh dấu.",
br="""UC83-BR1 | Dữ liệu gói | Tên 2–100 ký tự; thời hạn 1 / 6 / 12 tháng, mỗi thời hạn tối đa 1 gói đang bán; giá V-MONEY; mô tả ≤ 500; không xóa gói đã có giao dịch (chỉ Ngừng bán)."""),

dict(n=84, pa="Admin", sa="Không có",
trg="Admin mở “Kho vòng tay & thiết bị” (SCR-C10).",
desc="Là Admin, tôi muốn quản lý kho vòng tay (nhập, gán, thu hồi, báo hỏng) và giám sát trạng thái thiết bị — camera, vòng tay, máy NCT, dịch vụ AI — mà không xem dữ liệu sức khỏe hay hình ảnh.",
pre="PRE-1. Admin đã đăng nhập CMS.",
post="""POST-1. Vòng mới ở IN_STOCK; thay đổi trạng thái vòng / camera được lưu và ghi nhật ký.""",
nf="""84.0 Kho vòng tay
1. Admin thêm vòng: mã thiết bị, phiên bản firmware, ghi chú → IN_STOCK. (xem 84.0.E1)
2. Hệ thống hiển thị danh sách: mã, trạng thái, NCT, kết nối, pin, lần nhận dữ liệu cuối — không giá trị chỉ số.
3. Admin gán (UC-40), thu hồi, chuyển RECOVERED → IN_STOCK, báo hỏng (lý do 5–200); bộ lọc nhanh “Cần thu hồi” (gán cho NCT Free / hồ sơ đang xóa), “Chưa gán cho NCT Premium mới”.

84.1 Giám sát camera
1. Admin xem camera (GET /admin/cameras): tên vị trí, NCT, trạng thái ONLINE/OFFLINE/PAUSED/DISABLED, lần nhận khung hình cuối, số sự kiện 30 ngày, tỷ lệ báo nhầm — không RTSP đầy đủ, mật khẩu, hình ảnh.
2. Admin vô hiệu hóa (lý do 5–200) / kích hoạt lại camera (PATCH /admin/cameras/{id}); NOTI người thân.

84.2 Máy NCT & dịch vụ AI
1. Hệ thống hiển thị lần hoạt động cuối, phiên bản app, quyền còn thiếu của máy NCT; lần heartbeat cuối của dịch vụ AI (cảnh báo khi quá 2 phút).""",
af="Không có",
ex="""84.0.E1 Mã thiết bị đã tồn tại
1. Hệ thống hiển thị “Mã thiết bị đã tồn tại”.""",
fq="Hằng ngày khi vận hành; nhập kho khi có vòng mới.",
rules="QT-26, QT-29, UC84-BR1",
oth="""API: GET|POST /admin/bands, PATCH /admin/bands/{id}, GET /admin/cameras, PATCH /admin/cameras/{id}. NFR-13 (AI ngừng > 2 phút → cảnh báo Admin).
@NETC""",
asm="Không có",
br="""UC84-BR1 | Dữ liệu vòng | Mã thiết bị 4–20 ký tự chữ in hoa / số / gạch ngang, duy nhất; firmware ≤ 20; ghi chú ≤ 200."""),

dict(n=85, pa="Admin", sa="Không có",
trg="Admin mở “Đội hiện trường” (SCR-C11).",
desc="Là Admin, tôi muốn khai báo danh sách đội hiện trường (đội xử lý sự cố, đội chăm sóc tại nhà) với SĐT và khu vực để NV điều đội và xếp lịch. Đội nằm ngoài hệ thống, không đăng nhập, không nhận push (D-32).",
pre="PRE-1. Admin đã đăng nhập CMS; danh mục Khu vực đã có (UC-86).",
post="POST-1. Đội (field_teams) được lưu; đội ngừng hoạt động không còn trong danh sách chọn của UC-53, UC-71.",
nf="""85.0 Quản lý đội hiện trường
1. Admin bấm “Thêm đội”, nhập tên đội / người, SĐT, loại, khu vực, ghi chú, trạng thái.
2. Hệ thống kiểm tra (UC85-BR1) và lưu.
3. Admin sửa hoặc chuyển Ngừng hoạt động. (xem 85.0.E1)""",
af="Không có",
ex="""85.0.E1 Ngừng đội còn lượt chưa kết thúc
1. Hệ thống cảnh báo “Đội còn {n} lượt chưa kết thúc” (vẫn cho ngừng; lượt cũ giữ nguyên).""",
fq="Thỉnh thoảng.",
rules="V-PHONE, UC85-BR1",
oth="API: GET|POST /admin/field-teams, PATCH /admin/field-teams/{id}. NV được đọc danh sách (R-19).",
asm="Đội hiện trường trong demo là giả lập (A-07).",
br="""UC85-BR1 | Dữ liệu đội | Tên 2–100 ký tự; SĐT V-PHONE; loại RESPONSE (xử lý sự cố) hoặc CARE (chăm sóc tại nhà); ≥ 1 khu vực; ghi chú ≤ 500; trạng thái Hoạt động / Ngừng (không xóa đội đã có lượt điều đội / chăm sóc)."""),

dict(n=86, pa="Admin", sa="Không có",
trg="Admin mở “Danh mục” (SCR-C13).",
desc="Là Admin, tôi muốn quản lý các danh mục dùng chung: dịch vụ chăm sóc (kèm giá lượt thêm), lý do chi tiết của kết quả ca, khu vực và bệnh nền gợi ý.",
pre="PRE-1. Admin đã đăng nhập CMS.",
post="POST-1. Mục danh mục (catalog_items) được thêm / sửa / ẩn; mục đã dùng không xóa cứng.",
nf="""86.0 Quản lý danh mục
1. Admin chọn loại danh mục: Dịch vụ chăm sóc, Kết quả ca (CASE_OUTCOME), Khu vực, Bệnh nền (CHRONIC_DISEASE).
2. Admin thêm / sửa / ẩn mục theo UC86-BR1. (xem 86.0.E1)
3. Hệ thống lưu; mục ẩn không còn trong danh sách chọn, dữ liệu đã dùng giữ nguyên (vd ẩn dịch vụ X → X không còn ở SCR-F27, lượt đã đặt với X giữ nguyên).""",
af="Không có",
ex="""86.0.E1 Trùng tên — CATALOG_EXISTS
1. Hệ thống hiển thị “Đã tồn tại”.""",
fq="Thỉnh thoảng.",
rules="V-MONEY, UC86-BR1",
oth="API: GET|POST /admin/catalog, PATCH /admin/catalog/{id}, GET /home-visit-services.",
asm="Không có",
br="""UC86-BR1 | Dữ liệu danh mục | Dịch vụ chăm sóc: tên 2–100 (duy nhất), mô tả ≤ 500, giá lượt thêm V-MONEY, thời lượng 30–240 phút, Hiển thị / Ẩn. Kết quả ca: 6 mã outcome cố định, danh mục chỉ là lý do phụ — tên 2–50, thuộc đúng 1 mã outcome (R-14). Khu vực: tên 2–100 (duy nhất). Bệnh nền: tên 2–100 (duy nhất), chỉ là gợi ý."""),

dict(n=87, pa="Admin", sa="Không có",
trg="Admin mở “Cấu hình tham số” (SCR-C14).",
desc="Là Admin, tôi muốn xem và chỉnh các tham số nghiệp vụ CFG-01..31 (ngưỡng ngã, ngưỡng chỉ số, thời gian leo thang, số tổng đài, hạn mức chăm sóc…) trong miền cho phép, có lý do và lịch sử thay đổi.",
pre="PRE-1. Admin đã đăng nhập CMS.",
post="""POST-1. Giá trị mới lưu trong configs, ghi config_history (người sửa, lý do, giá trị cũ/mới); áp dụng cho sự kiện / ca / đơn / lịch phát sinh sau thời điểm lưu.""",
nf="""87.0 Cấu hình tham số
1. Admin mở SCR-C14 (GET /admin/configs): danh sách CFG với giá trị hiện tại, mặc định, miền, người sửa cuối.
2. Admin sửa giá trị và nhập lý do 5–200 ký tự.
3. Hệ thống kiểm tra miền (UC87-BR1). (xem 87.0.E1)
4. Hệ thống lưu, ghi lịch sử (GET /admin/configs/history); tham số dùng trên máy NCT (CFG-01, 08..13) đồng bộ ≤ 5 phút.""",
af="""87.1 Khôi phục mặc định
1. Admin bấm “Khôi phục mặc định” cho từng tham số (vẫn cần lý do).""",
ex="""87.0.E1 Ngoài miền — CONFIG_OUT_OF_RANGE
1. Hệ thống hiển thị “Giá trị phải trong khoảng {min}–{max}”.""",
fq="Hiếm; khi hiệu chỉnh vận hành.",
rules="UC87-BR1",
oth="Danh sách tham số: Appendix mục 4. Đổi cấu hình được ghi nhật ký (UC-89).",
asm="Không có",
br="""UC87-BR1 | Kiểm tra & hiệu lực | Miền theo bảng CFG; CFG-19 theo V-PHONE hoặc 1900/1800 + 4–6 số; CFG-20 1–3 mốc 1–30 ngày, không trùng; CFG-30 thứ + HH:mm. CFG-18 đọc lúc tạo ca, CFG-31 lúc tạo đơn, CFG-30 áp dụng lần chạy kế tiếp (vd CFG-18 đổi 2 → 5 lúc 10:00: ca tạo 09:59 leo thang 10:01, ca tạo 10:01 leo thang 10:06)."""),

dict(n=88, pa="Admin", sa="Không có",
trg="Admin mở “Báo cáo thống kê” (SCR-C15).",
desc="Là Admin, tôi muốn xem báo cáo tổng hợp về người dùng, doanh thu, sự kiện, ca sự cố, điều đội, chăm sóc tại nhà, báo cáo tuần và thiết bị, và xuất CSV không chứa danh tính NCT / người thân.",
pre="PRE-1. Admin đã đăng nhập CMS.",
post="POST-1. Mỗi lần xuất CSV được ghi nhật ký (UC-89).",
nf="""88.0 Xem báo cáo thống kê
1. Admin chọn nhóm báo cáo và khoảng ngày (mặc định 30, tối đa 365) (GET /admin/reports).
2. Hệ thống hiển thị chỉ số theo UC88-BR1.
3. Admin bấm “Xuất CSV” (GET /admin/reports/export) → tệp dữ liệu tổng hợp.""",
af="Không có",
ex="Không có",
fq="Hằng tuần / hằng tháng.",
rules="UC88-BR1, UC24-BR1",
oth="@NETC",
asm="Không có",
br="""UC88-BR1 | Chỉ số | Người dùng (người thân mới/hoạt động, NCT Free/Premium, chuyển đổi, máy NCT, vòng hoạt động); Doanh thu (tiền PAID theo cổng/mục đích/gói, số đơn PAID/FAILED/EXPIRED, tiền đã hoàn); Sự kiện (theo loại, nguồn, tỷ lệ báo nhầm); Ca sự cố (số ca, thời gian chờ nhận TB & P95 = takenAt − createdAt, tỷ lệ leo thang = ca từng ESCALATED / tổng ca, thời gian xử lý TB = closedAt − takenAt, theo kết quả, theo NV); Điều đội (thời gian tới nơi TB = ARRIVED − CALLED); Chăm sóc tại nhà; Báo cáo tuần (% phát hành trong 2 ngày); Thiết bị (camera online %, vòng theo trạng thái). CSV không có danh tính NCT / người thân (riêng thống kê theo NV có tên NV)."""),

dict(n=89, pa="Admin", sa="Người thân (xem “Ai đã xem hồ sơ”)",
trg="Hệ thống ghi tự động khi có truy cập dữ liệu nhạy cảm / thao tác quản trị; Admin mở SCR-C16; người thân mở “Ai đã xem hồ sơ của {NCT}” trên SCR-F28.",
desc="Là Admin, tôi muốn tra cứu nhật ký truy cập dữ liệu không thể sửa / xóa; là người thân, tôi muốn biết ai đã xem hồ sơ, chỉ số, camera của NCT trong 30 ngày gần nhất.",
pre="PRE-1. Admin đã đăng nhập CMS; người thân có liên kết ACTIVE.",
post="POST-1. Bản ghi access_logs được lưu CFG-26 tháng; không ai sửa / xóa được.",
nf="""89.0 Ghi & tra cứu nhật ký
1. Hệ thống ghi tự động mỗi hành động thuộc UC89-BR1: thời điểm, người thực hiện (id, vai trò), hành động, đối tượng (NCT, loại dữ liệu, id), ngữ cảnh (mã ca nếu có), kênh (App / CMS), IP.
2. Admin mở SCR-C16 (GET /admin/access-logs), lọc theo người, NCT, hành động, ngày.
3. Hệ thống hiển thị danh sách bản ghi.""",
af="""89.1 Người thân xem “Ai đã xem hồ sơ”
1. Người thân mở mục trên SCR-F28 (GET /elders/{id}/access-logs).
2. Hệ thống hiển thị 30 ngày gần nhất: tên + vai trò người xem (NV / CV / người thân), hành động, thời điểm.""",
ex="Không có",
fq="Ghi liên tục; Admin tra cứu khi cần; người thân xem thỉnh thoảng.",
rules="QT-35, UC89-BR1",
oth="NFR-18, NFR-20. Ví dụ: NV mở SCR-C04 và xem camera của NCT X → SCR-F28 của người thân X hiện 2 dòng tương ứng với tên NV.",
asm="Không có",
br="""UC89-BR1 | Hành động được ghi | NV/CV xem hồ sơ sức khỏe, thẻ y tế, chỉ số, báo cáo tuần, ảnh/clip, SCR-C04, SCR-C05; CV được nhờ tư vấn; xem camera trực tiếp (người thân và NV — mỗi phiên); xem SĐT đầy đủ; xuất báo cáo; Admin khóa/mở, đặt lại mật khẩu, gỡ liên kết / máy NCT, phân công, gán / thu hồi vòng, đổi cấu hình, đổi giá gói, đánh dấu hoàn tiền, quản lý nhân sự; CV phát hành báo cáo."""),
]
# ==== END OF UC DATA ====

# =====================================================================================================
# Appendix — đọc thẳng từ SRS / BRD (chỉ đọc) để không lệch nguồn
# =====================================================================================================
QT_CAT = {1: "Constraints", 2: "Constraints", 3: "Constraints", 4: "Facts", 5: "Constraints", 6: "Constraints",
          7: "Facts", 8: "Inferences", 9: "Constraints", 10: "Action Enablers", 11: "Action Enablers", 12: "Inferences",
          13: "Facts", 14: "Action Enablers", 15: "Constraints", 16: "Facts", 17: "Constraints", 18: "Constraints",
          19: "Constraints", 20: "Computations", 21: "Computations", 22: "Action Enablers", 23: "Facts", 24: "Inferences",
          25: "Constraints", 26: "Constraints", 27: "Constraints", 28: "Action Enablers", 29: "Constraints",
          30: "Constraints", 31: "Facts", 32: "Computations", 33: "Constraints", 34: "Constraints", 35: "Constraints",
          36: "Constraints"}
QT29 = ("Quyền dữ liệu sức khỏe trên CMS: NV/CV chỉ xem dữ liệu sức khỏe (hồ sơ sức khỏe, thẻ y tế, giá trị chỉ số, "
        "báo cáo tuần, ảnh/clip sự kiện) của NCT Premium mà mình phụ trách (FR-82) hoặc đang xử lý (NV đã nhận) / được "
        "nhờ tư vấn (CV) trong ca đang mở. Admin chỉ thấy metadata (không giá trị chỉ số, không hồ sơ sức khỏe, không "
        "ảnh/clip). NCT Free: CMS chỉ thấy metadata. Mọi lần xem ghi nhật ký (FR-89)")


def _fr2uc(s):
    return re.sub(r"\bFR-(\d+)", r"UC-\1", s)


def qt_rules():
    rows = []
    for r in srs_rows("QT-"):
        if not re.match(r"QT-\d\d$", r[0]):
            continue
        n = int(r[0][3:])
        text = QT29 if n == 29 else r[1]
        rows.append([r[0], QT_CAT[n], _fr2uc(f"{text}. (Áp dụng: {r[2]})")])
    return rows


CFGS = [r for r in srs_rows("CFG-") if re.match(r"CFG-\d\d$", r[0])]
NFRS = [[_fr2uc(c) for c in r] for r in srs_rows("NFR-")]
V_RULES = [[r[0], "Constraints", f"{r[1]}: {r[2]}. Lỗi: “{r[3].strip(chr(34))}”."] for r in srs_rows("V-")]
COMMON_RULES = qt_rules() + V_RULES

GLOSSARY = [_md_cells(ln) for ln in section_lines(SRS, "### 1.3 Thuật ngữ", "## 2.")
            if ln.startswith("| ") and not ln.startswith("| Thuật ngữ")]
GLOSSARY = [[a, _fr2uc(b)] for a, b in GLOSSARY]

DECISIONS_KEPT = [  # BRD §9: quyết định cũ còn hiệu lực
    ["D-01", "Camera giám sát là camera IP hỗ trợ RTSP"],
    ["D-02", "Báo động lặp mỗi 5 phút tới khi có người xác nhận; hệ thống không tự gọi 115"],
    ["D-02b", "Báo động người thân bằng chuông trong app (toàn màn hình như cuộc gọi đến)"],
    ["D-04", "Chỉ hỗ trợ Android"],
    ["D-05", "Không gửi SMS"],
    ["D-07", "Sản phẩm là bản demo đồ án (quy mô demo)"],
    ["D-08", "Làm đủ mọi BR"],
    ["D-16", "Mọi người thân của một NCT ngang quyền"],
]
DECISIONS = DECISIONS_KEPT + [[r[0], f"{r[2]}: {r[3]}"] for r in srs_rows("D-", BRD) if re.match(r"D-\d+$", r[0])]

def md_bullets(lines):
    """Gạch đầu dòng markdown (gộp dòng tiếp nối thụt lề) → list chuỗi, bỏ '**'."""
    out = []
    for ln in lines:
        if ln.startswith("- "):
            out.append(ln[2:].strip())
        elif ln.startswith("  ") and out:
            out[-1] += " " + ln.strip()
    return [s.replace("**", "") for s in out]


ASSUMPTIONS = [re.sub(r"^(A-\d+):\s*", r"\1:\t", s)
               for s in md_bullets(section_lines(BRD, "**Giả định**", "## ")) if s.startswith("A-")]
DEPENDENCIES = [
    "DE-1:\tCamera IP hỗ trợ giao thức RTSP (D-01).",
    "DE-2:\tVòng tay ElderCare tự chế: nRF52840 SuperMini + MAX30102 + MPU6050 + pin LiPo, giao tiếp BLE GATT với máy NCT (T-09, D-27).",
    "DE-3:\tFirebase Cloud Messaging / Google Play Services để gửi ALARM, PRIORITY, NOTI.",
    "DE-4:\tCổng thanh toán VNPay (API 2.1.0) và MoMo (API v2, captureWallet) — môi trường sandbox (T-11).",
    "DE-5:\tTrình gọi điện và SIM của máy NCT (SOS); GPS; cảm biến gia tốc; engine giọng nói tiếng Việt trên Android.",
    "DE-6:\tMột PC (GPU RTX 5060 Ti) chạy toàn bộ hệ thống bằng Docker Compose, ra Internet qua Tailscale Funnel, kể cả IPN (T-06).",
    "DE-7:\tNền tảng công nghệ: Node.js 24 + NestJS 11 + Socket.IO; MongoDB 8.0 (replica set 1 node) + Mongoose 8; Python 3.12 + "
    "PyTorch 2.9 + YOLO26-pose + OpenCV 4; MediaMTX; Flutter 3.50 (Android minSdk 26); React 19 + Vite + Ant Design.",
    "DE-8:\tỨng dụng xác thực TOTP trên điện thoại của nhân sự CMS (R-06).",
    "DE-9:\tỨng dụng bản đồ bên ngoài (mở vị trí GPS / địa chỉ NCT).",
    "DE-10:\tGiấy phép AGPL-3.0 của YOLO26 và điều khoản flutter_blue_plus — chấp nhận cho đồ án phi thương mại (RT-01, RT-02).",
]

EXCLUSIONS = md_bullets(section_lines(BRD, "### Ngoài phạm vi", "## "))

LIMITATIONS = [
    "Không xác thực OTP khi đăng ký — chưa kiểm chứng quyền sở hữu SĐT; giảm thiểu bằng giới hạn tần suất đăng ký (T-07, RT-09).",
    "Máy NCT mất mạng khi ngã / chỉ số bất thường và NCT không bấm “Tôi ổn”: chỉ báo động khi có mạng lại (OQ-03).",
    "Chưa có tạm dừng phát hiện ngã bằng điện thoại; NCT bấm “Tôi ổn” khi báo nhầm (OQ-04).",
    "Toàn hệ thống chạy trên một PC: tắt máy / mất điện / mất mạng là dừng dịch vụ; IPN tới lúc PC tắt dựa vào cổng gửi lại (RT-05).",
    "Tailscale Funnel giới hạn băng thông → mỗi phiên xem camera trực tiếp tối đa 5 phút (RT-06).",
    "Hãng điện thoại có thể dừng app chạy nền / chặn thông báo → mất phát hiện ngã, mất dữ liệu vòng, không đổ chuông; giảm thiểu "
    "bằng UC-08 và cảnh báo trên CMS (R-02, RT-08).",
    "Vòng tay tự chế không phải thiết bị y tế; số đo chỉ để tham khảo, cảnh báo (A-06, R-07).",
    "MongoDB Community không mã hóa khi lưu → AES-256-GCM tầng ứng dụng cho trường nhạy cảm + BitLocker ổ đĩa (RT-03).",
    "Không phát hiện ngã bằng camera ở phòng tắm / nhà vệ sinh — dựa vào điện thoại, vòng tay và SOS (R-03).",
    "Không chuyển ca giữa nhân viên ở v1.0 (R-17); thanh toán chỉ chạy sandbox; hiệu năng, độ chính xác chỉ kiểm chứng ở quy mô demo (D-07).",
]


def uc_list():
    """Ghép dữ liệu UC với usecases.json theo thứ tự; nhóm theo feature."""
    data = {u["n"]: u for u in UC_DATA}
    groups = []
    for j in UCS:
        n = int(j["id"][3:])
        u = dict(data[n], code=f"{j['id']}_{j['name']}", actors=j["actors"])
        if not groups or groups[-1][0] != j["feature"]:
            groups.append((j["feature"], []))
        groups[-1][1].append(u)
    return groups


def check():
    """Tự kiểm: đủ 54 UC khớp usecases.json; actor JSON có mặt; mã quy tắc tham chiếu đều có định nghĩa; không sót phạm vi cũ."""
    ns = [u["n"] for u in UC_DATA]
    expect = [int(j["id"][3:]) for j in UCS]
    assert len(ns) == len(set(ns)) and sorted(ns) == sorted(expect), f"thiếu/thừa UC: {sorted(set(expect) ^ set(ns))}"
    assert len(expect) == 54 and set(FR_META) == set(expect), "SRS §3.1 không khớp usecases.json"
    defined = {r[0] for r in COMMON_RULES}
    for u in UC_DATA:
        defined |= {r[0] for r in br_rows(u["br"])}
    old = re.compile(r"bác sĩ|App Người già|App Bác sĩ|nhắc thuốc|lịch khám|bệnh án|cơ sở y tế|Heart Rate của hãng", re.I)
    for g, ucs in uc_list():
        for u in ucs:
            who = u["pa"] + " " + u["sa"]
            for a in u["actors"]:
                assert a.split(" (")[0].split(",")[0] in who, f"UC-{u['n']:02d}: thiếu actor {a}"
            for code in [c.strip() for c in u["rules"].split(",")]:
                assert code in defined, f"UC-{u['n']:02d}: mã quy tắc {code} chưa định nghĩa"
            for r in br_rows(u["br"]):
                assert len(r) == 3, f"UC-{u['n']:02d}: dòng BR sai định dạng {r}"
            blob = " ".join(str(v) for v in u.values())
            assert not old.search(blob), f"UC-{u['n']:02d}: còn nội dung phạm vi cũ: {old.search(blob).group(0)}"
    assert len(CFGS) == 31 and len(NFRS) == 24 and len(qt_rules()) == 36, (len(CFGS), len(NFRS), len(qt_rules()))
    assert len(ASSUMPTIONS) == 8 and EXCLUSIONS and GLOSSARY and len(DECISIONS) == 8 + 20
    return len(ns)


def other_info(u):
    m = FR_META[u["n"]]
    scr = ", ".join(FR_SCR.get(u["n"], [])) or "Không có (chức năng hệ thống)"
    head = f"Màn hình: {scr}. Kênh: {m[2]}. Gói: {m[3]}. Truy vết BRD: {m[5]}."
    return head + "\n" + norm(u["oth"])


def build_requirements():
    doc = K.open_template(TPL)
    K.clear_body(doc)
    K.H(doc, "II. Requirement Specifications", 1)
    for gi, (title, ucs) in enumerate(uc_list(), 1):
        K.H(doc, f"{gi}. {title}", 2)
        for ui, u in enumerate(ucs, 1):
            K.H(doc, f"{gi}.{ui} {u['code']}", 3)
            K.H(doc, "a. Functional Description", 4)
            K.uc_table(doc, dict(
                id_name=u["code"], created_by="BA", date=DATE, primary=u["pa"], secondary=u["sa"],
                trigger=norm(u["trg"]), description=norm(u["desc"]), pre=norm(u["pre"]), post=norm(u["post"]),
                normal=norm(u["nf"]), alternative=norm(u["af"]), exceptions=norm(u["ex"]),
                priority=PRIO[FR_META[u["n"]][4]], frequency=norm(u["fq"]), rules=u["rules"], other=other_info(u),
                assumptions=norm(u["asm"])))
            K.H(doc, "b. Business Rules", 4)
            K.table(doc, ["ID", "Business Rule", "Business Rule Description"], br_rows(u["br"]), widths_cm=[2.2, 3.8, 10.0])
    p = f"{OUT}/rds_2_requirements.docx"
    doc.save(p)
    return p


def build_appendix():
    doc = K.open_template(TPL)
    K.clear_body(doc)
    K.H(doc, "IV. Appendix", 1)
    K.H(doc, "1. Assumptions & Dependencies", 2)
    for s in ASSUMPTIONS + DEPENDENCIES:
        K.P(doc, s, style="List")
    K.H(doc, "2. Limitations & Exclusions", 2)
    K.P(doc, "Các tính năng / đặc điểm mà các bên liên quan có thể kỳ vọng nhưng **không** nằm trong phạm vi sản phẩm (BRD §3):")
    K.bullets(doc, EXCLUSIONS)
    K.P(doc, "Các giới hạn đã biết của bản demo (đã được chủ dự án chấp nhận hoặc ghi ở câu hỏi mở của SRS):")
    K.bullets(doc, LIMITATIONS)
    K.H(doc, "3. Business Rules", 2)
    K.P(doc, "Quy tắc nghiệp vụ dùng chung cho nhiều use case (QT-xx theo SRS v1.0 §3.5, V-xx là quy tắc kiểm tra dữ liệu chung "
             "§3.2). Quy tắc chỉ áp dụng cho một use case được đặc tả ở mục II, phần “b. Business Rules” của use case đó "
             "(mã UCxx-BRn). Mã UC-xx trùng số FR của SRS.")
    K.table(doc, ["ID", "Category", "Rule Definition"], COMMON_RULES, widths_cm=[2.0, 2.8, 11.2])
    K.H(doc, "4. Configurable Parameters", 2)
    K.P(doc, "Tham số nghiệp vụ do Admin chỉnh trên CMS (UC-87); giá trị mới áp dụng cho sự kiện / ca / đơn / lịch phát sinh sau "
             "thời điểm lưu. Giá gói và giá lượt chăm sóc thêm không phải CFG (UC-83, UC-86).")
    K.table(doc, ["ID", "Parameter", "Default Value", "Range"], CFGS, widths_cm=[1.8, 8.2, 3.0, 3.0])
    K.H(doc, "5. Non-functional Requirements", 2)
    K.P(doc, "Quy mô tham chiếu (demo – D-07): 20 hồ sơ NCT (≥ 10 Premium), 50 người thân, 4 nhân viên theo dõi, 2 chuyên viên "
             "y tế, 2 Admin, 4 camera đồng thời, 5 vòng tay, 5 đội hiện trường.")
    K.table(doc, ["ID", "Category", "Requirement", "Trace"], NFRS, widths_cm=[1.8, 2.8, 9.2, 2.2])
    K.H(doc, "6. Glossary", 2)
    K.table(doc, ["Term", "Definition"], GLOSSARY, widths_cm=[3.6, 12.4])
    K.H(doc, "7. Key Decisions", 2)
    K.P(doc, "Quyết định đã chốt với chủ dự án (BRD v1.0 §9): các quyết định cũ còn hiệu lực và D-19..D-38 của CR-02.")
    K.table(doc, ["ID", "Decision"], DECISIONS, widths_cm=[1.8, 14.2])
    p = f"{OUT}/rds_4_appendix.docx"
    doc.save(p)
    return p


if __name__ == "__main__":
    print("UC:", check())
    print(build_requirements())
    print(build_appendix())
