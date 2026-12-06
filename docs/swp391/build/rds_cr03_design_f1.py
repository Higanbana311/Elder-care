# -*- coding: utf-8 -*-
"""RDS CR-03 v2.1 — III. Design Specifications: App ElderCare, Chế độ người thân & dùng chung, màn F01–F10.
Nguồn: FSD v2.1 §2, §3, §5 · SRS v2.1 §3.2–3.6, FR-01..05, FR-10..13, FR-33 · LLD v2.1 §1, §3, §4 · api-spec v2.1 · design.md §2.2, §4.2.
SCREENS dùng bởi splice_rds_cr03_design.py. Chạy riêng để vẽ mockup vào mockups/v21/:
    python -I -X utf8 rds_cr03_design_f1.py
"""
import os, sys, textwrap
sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/build")
sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/kit")
import build_rds_design_family as Fm  # helper wireframe cũ: inp, sel, ta, cb, card, chip, dash, qr, render…
from build_rds_design_family import inp, sel, ta, cb, cap, row, btn, chip, dash, card, tile, kv, li

MOCK = r"D:/duAnCaNhan/ElderCare/docs/swp391/mockups/v21"

# CSS thêm cho màn v2.1 (thẻ <style> đặt trong body vẫn có hiệu lực)
CSS = """<style>
.err{font:bold 14px Arial;margin:6px 0;border-left:4px solid #000;padding-left:7px}
.fab{width:50px;height:50px;border-radius:50%;border:2px solid #000;background:#e6e6e6;font:bold 30px Arial;
  display:flex;align-items:center;justify-content:center}
.fabrow{display:flex;justify-content:flex-end;margin:6px 0}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;background:#000;margin-right:5px}
.cd{font:bold 30px Arial;text-align:center;margin:4px 0}
.fade{opacity:.22}
.sub{font:13.5px Arial;color:#444;margin-top:2px}
.g3 .tile{min-height:64px}
</style>"""

NAV = ["Người cao tuổi", "Thông báo", "Tài khoản"]  # FSD §3.2 — chế độ người thân


def nav(active):
    return [("*" + n) if n == active else n for n in NAV]


def mock(title, body, back=True, navbar=None):
    """Trả hàm mock(out_png): 1 khung điện thoại 380 px, tự đo chiều cao (Fm.render ghi ra Fm.MOCK/<code>.png)."""
    def f(out):
        Fm.MOCK = os.path.dirname(os.path.abspath(out))
        os.makedirs(Fm.MOCK, exist_ok=True)
        return Fm.render(os.path.splitext(os.path.basename(out))[0], [Fm.P1(title, CSS + body, back, navbar)])
    return f


def q(s): return textwrap.dedent(s).strip("\n")


ADV = chip("Advanced · đến 05/01/2027", "prem")
BASIC_WARN = chip("Basic · còn 5 ngày", "prem")
NOPLAN = chip("Chưa có gói")
FAB = '<div class=fabrow><span class=fab>+</span></div>'
OPEN = "['NEW', 'IN_PROGRESS']"

SCREENS = []

# ------------------------------------------------------------------ F01
SCREENS.append(dict(
    code="F01", name="Đăng nhập", ucs=["02", "04"],
    mock=mock("Đăng nhập",
              '<div class="c" style="font:bold 28px Arial;margin:12px 0 2px">ElderCare</div>'
              '<div class="c muted">Người thân · Nhân viên hiện trường</div>'
              + inp("Số điện thoại*", "0912000001") + inp("Mật khẩu* &nbsp;<span class=muted>(👁 ẩn/hiện)</span>", "matkhau1", "", "password")
              + btn("Đăng nhập", "full")
              + '<div class=err>Số điện thoại hoặc mật khẩu không đúng</div>'
              + "<a style='font-size:15px'>Quên mật khẩu?</a>"
              + '<p class="c" style="font:15px Arial;margin:14px 0 6px">Chưa có tài khoản? <a style="font-size:15px">Đăng ký</a></p>'
              + dash("Hộp thoại Quên mật khẩu",
                     '<p style="font:14px Arial;margin:4px 0">Vui lòng liên hệ trung tâm ElderCare để đặt lại mật khẩu.</p>'
                     + row('<b class=grow style="font:bold 17px Arial">1900 0000</b>', btn("Gọi"), btn("Đóng")))),
    desc="Màn đăng nhập bằng số điện thoại + mật khẩu dùng chung cho người thân và nhân viên hiện trường; mở từ nút \"Đăng nhập\" "
         "của E01 (máy chưa gắn, chưa có phiên) hoặc khi phiên hết hạn (AUTH_TOKEN_INVALID). Đăng nhập thành công → lưu token "
         "(hạn CFG-13: 30 ngày), gửi push token rồi vào F04 (FAMILY) hoặc R01 (RESPONDER); có cờ mustChangePassword → phần đổi mật "
         "khẩu của F03 (QT-13). Sai mật khẩu liên tiếp CFG-10 (5 lần) → khóa tạm 15 phút.",
    fields=[
        ("← Quay lại", "Button", "Quay về E01 (Chế độ NCT – gắn máy)."),
        ("Số điện thoại*", "Text Box", "Bàn phím số; bỏ khoảng trắng, +84 → 0; kiểm tra V-PHONE khi rời ô (\"Số điện thoại không hợp lệ\")."),
        ("Mật khẩu*", "Password Box", "Có nút ẩn/hiện. Không kiểm tra định dạng ở màn này (chỉ không rỗng)."),
        ("Đăng nhập", "Button", "Bật khi 2 ô không rỗng. POST /auth/login (#2) {phone, password, channel: \"APP\"} → lưu token (secure storage) "
         "→ PUT /me/push-token (#9) → F04 nếu role FAMILY, R01 nếu RESPONDER; mustChangePassword → F03 (chỉ form đổi mật khẩu). "
         "Đang gửi: spinner + khóa nút."),
        ("Dòng lỗi", "Message", "Dòng đỏ dưới nút: AUTH_INVALID \"Số điện thoại hoặc mật khẩu không đúng\" · AUTH_TEMP_LOCKED \"Bạn đã nhập sai "
         "quá nhiều lần. Vui lòng thử lại sau {n} phút.\" (n = details.retryAfterMinutes) · AUTH_LOCKED \"Tài khoản đã bị khóa…\". "
         "Xóa ô mật khẩu, giữ SĐT."),
        ("Dialog sai kênh", "Message", "FORBIDDEN (tài khoản MONITOR / ADMIN) → dialog \"Tài khoản này dùng trên Web CMS\" + nút \"Đã hiểu\"."),
        ("Quên mật khẩu?", "Link Button", "Mở hộp thoại câu FR-04 \"Vui lòng liên hệ trung tâm ElderCare để đặt lại mật khẩu\" + SĐT hỗ trợ "
         "(hằng số) với nút \"Gọi\" (mở trình gọi điện). Không có OTP; Admin đặt lại mật khẩu tạm ở C09 / C10."),
        ("Đăng ký", "Link Button", "→ F02 Đăng ký (chỉ cho người thân)."),
        ("RATE_LIMITED / mất mạng", "Message", "Toast + khóa nút 30 giây / \"Không có kết nối mạng. Vui lòng thử lại.\" (FSD §2.1–2.2)."),
    ],
    db=[("users", "RU", "Tìm tài khoản theo SĐT, so mật khẩu (argon2id), kiểm tra status / lockedUntil / role; cập nhật failedLogins, "
                        "lockedUntil; thêm FCM token vào fcmTokens (≤ 5)."),
        ("profiles", "R", "Lấy fullName, dob để trả đối tượng Me.")],
    sql=[("Đăng nhập (POST /auth/login)", q("""
            db.users.findOne({ phone },
              { passwordHash: 1, role: 1, status: 1, failedLogins: 1, lockedUntil: 1,
                tokenVersion: 1, mustChangePassword: 1 })
            db.profiles.findOne({ userId: user._id }, { fullName: 1, dob: 1 })""")),
         ("Đếm sai mật khẩu / đặt lại khi đúng (CFG-10)", q("""
            db.users.updateOne({ _id: user._id }, { $inc: { failedLogins: 1 } })
            // failedLogins đạt 5 → khóa tạm 15 phút → AUTH_TEMP_LOCKED
            db.users.updateOne({ _id: user._id, failedLogins: { $gte: 5 } },
              { $set: { lockedUntil: new Date(Date.now() + 15 * 60 * 1000), failedLogins: 0 } })
            db.users.updateOne({ _id: user._id },
              { $set: { failedLogins: 0 }, $unset: { lockedUntil: 1 } })""")),
         ("Đăng ký push token (PUT /me/push-token)", q("""
            db.users.updateOne({ _id: me }, { $pull: { fcmTokens: fcmToken } })
            db.users.updateOne({ _id: me },
              { $push: { fcmTokens: { $each: [fcmToken], $slice: -5 } } })""")),
         ],
))

# ------------------------------------------------------------------ F02
SCREENS.append(dict(
    code="F02", name="Đăng ký", ucs=["01"],
    mock=mock("Đăng ký",
              inp("Họ tên*", "Nguyễn Văn An") + inp("Ngày sinh <span class=muted>(chọn ngày)</span>", "15/04/1985", "dd/MM/yyyy")
              + inp("Số điện thoại*", "0912000001")
              + '<div class=err>Số điện thoại đã được đăng ký · <a style="font-size:14px">Đăng nhập</a></div>'
              + inp("Mật khẩu*", "matkhau1", "", "password") + inp("Nhập lại mật khẩu*", "matkhau1", "", "password")
              + cb('Tôi đồng ý <a style="font-size:15px">Điều khoản sử dụng và Chính sách dữ liệu cá nhân</a>')
              + btn("Đăng ký", "full")),
    desc="Màn cho khách tạo tài khoản người thân (vai trò FAMILY) trên app, mở từ link \"Đăng ký\" của F01. Không có OTP (D-46): chỉ "
         "kiểm tra định dạng và SĐT chưa tồn tại (QT-01: 1 SĐT – 1 tài khoản – 1 vai trò). Đăng ký thành công → tự đăng nhập, gửi push "
         "token → F04 ở trạng thái rỗng \"Chưa có người cao tuổi nào\" + nút \"Thêm người cao tuổi\".",
    fields=[
        ("← Quay lại", "Button", "Về F01."),
        ("Họ tên*", "Text Box", "V-NAME: 2–100 ký tự chữ cái tiếng Việt, trim; kiểm tra khi rời ô."),
        ("Ngày sinh", "Date Picker", "Không bắt buộc; V-DOB (ngày hợp lệ, không ở tương lai) — \"Ngày sinh không hợp lệ\"."),
        ("Số điện thoại*", "Text Box", "V-PHONE, duy nhất. AUTH_PHONE_EXISTS → lỗi dưới ô \"Số điện thoại đã được đăng ký\" + link "
         "\"Đăng nhập\" (→ F01)."),
        ("Mật khẩu*", "Password Box", "V-PASS: 8–32 ký tự, ít nhất 1 chữ và 1 số."),
        ("Nhập lại mật khẩu*", "Password Box", "Chỉ kiểm ở client: khác mật khẩu → \"Mật khẩu nhập lại không khớp\"."),
        ("Đồng ý điều khoản", "Checkbox", "Bắt buộc; link mở trang Điều khoản sử dụng và Chính sách dữ liệu cá nhân. Gửi acceptTerms: true — "
         "server lưu termsAcceptedAt + termsVersion."),
        ("Đăng ký", "Button", "Bật khi đủ ô bắt buộc + đã tick. POST /auth/register (#1) {fullName, dob?, phone, password, acceptTerms} → "
         "201 {token, me} → PUT /me/push-token (#9) → F04 (toast xanh 3 giây)."),
        ("Lỗi chung", "Message", "VALIDATION_ERROR → lỗi dưới từng ô theo details[].field · RATE_LIMITED (5 lần / IP / giờ) → toast, khóa nút "
         "30 giây · mất mạng → giữ dữ liệu đã nhập trừ mật khẩu."),
    ],
    db=[("users", "CRU", "Kiểm tra SĐT chưa có; tạo tài khoản FAMILY ACTIVE (lưu termsAcceptedAt, termsVersion); thêm FCM token."),
        ("profiles", "C", "Tạo hồ sơ cá nhân 1–1 (fullName, dob).")],
    sql=[("Kiểm tra số điện thoại (POST /auth/register)",
          "db.users.countDocuments({ phone })   // > 0 → AUTH_PHONE_EXISTS"),
         ("Tạo tài khoản và hồ sơ cá nhân (1 transaction)", q("""
            db.users.insertOne({ phone, passwordHash, role: 'FAMILY', status: 'ACTIVE',
              tokenVersion: 0, mustChangePassword: false, failedLogins: 0, fcmTokens: [],
              termsAcceptedAt: new Date(), termsVersion: TERMS_VERSION })
            db.profiles.insertOne({ userId, fullName, dob })""")),
         ("Đăng ký push token (PUT /me/push-token)", q("""
            db.users.updateOne({ _id: userId },
              { $push: { fcmTokens: { $each: [fcmToken], $slice: -5 } } })""")),
         ],
))

# ------------------------------------------------------------------ F03
SCREENS.append(dict(
    code="F03", name="Tài khoản", ucs=["04", "05", "02"],
    mock=mock("Tài khoản",
              cap("Hồ sơ cá nhân") + inp("Họ tên*", "Nguyễn Văn An") + inp("Ngày sinh <span class=muted>(chọn ngày)</span>", "15/04/1985")
              + kv("Số điện thoại", "0912000001") + kv("Vai trò", "Người thân")
              + btn("Lưu", "full")
              + dash("Đổi mật khẩu ▴ (mở rộng)",
                     inp("Mật khẩu hiện tại*", "matkhau1", "", "password") + inp("Mật khẩu mới*", "matkhau2", "", "password")
                     + inp("Nhập lại mật khẩu mới*", "matkhau2", "", "password") + btn("Đổi mật khẩu", "full"))
              + btn("Đăng xuất", "full danger")
              + '<p class="c muted">Phiên bản 2.1.0</p>',
              back=False, navbar=nav("Tài khoản")),
    desc="Màn tài khoản dùng chung cho người thân (tab \"Tài khoản\" của thanh dưới) và nhân viên hiện trường (tab thứ 3 của R01–R03): "
         "xem / sửa hồ sơ cá nhân, đổi mật khẩu, đăng xuất. Khi tài khoản có cờ mustChangePassword (mật khẩu tạm do Admin đặt lại — "
         "QT-13) hoặc API trả PASSWORD_CHANGE_REQUIRED, màn chỉ hiện form đổi mật khẩu, ẩn thanh dưới và không có nút quay lại; đổi "
         "xong → F04 / R01. Đổi mật khẩu làm các phiên khác hết hiệu lực, giữ phiên hiện tại (QT-14).",
    fields=[
        ("Hồ sơ cá nhân",),
        ("Họ tên*", "Text Box", "Nạp từ GET /me (#6). V-NAME."),
        ("Ngày sinh", "Date Picker", "V-DOB, không bắt buộc."),
        ("Số điện thoại / Vai trò", "Label", "Chỉ xem (FR-05). Vai trò: \"Người thân\" / \"Nhân viên hiện trường\"."),
        ("Lưu", "Button", "Bật khi có thay đổi hợp lệ. PUT /me/profile (#7) {fullName, dob?} → toast \"Đã lưu\"."),
        ("Đổi mật khẩu",),
        ("Mật khẩu hiện tại* / mới* / nhập lại*", "Password Box", "Mới theo V-PASS và khác mật khẩu hiện tại (\"Mật khẩu mới phải khác mật "
         "khẩu hiện tại\"); nhập lại không khớp → \"Mật khẩu nhập lại không khớp\"."),
        ("Đổi mật khẩu", "Button", "PUT /me/password (#8) {currentPassword, newPassword} → {token} mới, app thay token đang lưu → toast "
         "\"Đã đổi mật khẩu\". AUTH_WRONG_PASSWORD → lỗi dưới ô mật khẩu hiện tại (tính vào CFG-10)."),
        ("Đăng xuất", "Button", "Hộp xác nhận → POST /auth/logout (#5) {fcmToken} → xóa token → E01. Nhân viên hiện trường tự chuyển Bận."),
        ("Phiên bản app", "Label", "Số phiên bản build."),
        ("Thanh điều hướng dưới", "Button", "Người thân: Người cao tuổi (F04) · Thông báo (F20) · Tài khoản; hiện trường: Nhiệm vụ (R01) · "
         "Lịch sử (R03) · Tài khoản (FSD §3.2). Ẩn khi bắt buộc đổi mật khẩu."),
    ],
    db=[("users", "RU", "Đọc thông tin tài khoản; đổi passwordHash, tắt mustChangePassword, tăng tokenVersion; đăng xuất: gỡ FCM token, "
                        "tăng tokenVersion, RESPONDER → availability BUSY."),
        ("profiles", "RU", "Đọc / sửa fullName, dob.")],
    sql=[("Xem và sửa hồ sơ (GET /me, PUT /me/profile)", q("""
            db.users.findOne({ _id: me },
              { phone: 1, role: 1, status: 1, mustChangePassword: 1, availability: 1 })
            db.profiles.findOneAndUpdate({ userId: me }, { $set: { fullName, dob } },
              { returnDocument: 'after' })""")),
         ("Đổi mật khẩu (PUT /me/password)", q("""
            db.users.findOne({ _id: me }, { passwordHash: 1, failedLogins: 1 })
            db.users.updateOne({ _id: me },
              { $set: { passwordHash: newHash, mustChangePassword: false },
                $inc: { tokenVersion: 1 } })   // ký token mới với tv mới cho phiên này""")),
         ("Đăng xuất (POST /auth/logout)", q("""
            db.users.updateOne({ _id: me },
              { $pull: { fcmTokens: fcmToken }, $inc: { tokenVersion: 1 } })
            db.users.updateOne({ _id: me, role: 'RESPONDER' },
              { $set: { availability: 'BUSY' } })""")),
         ],
))

# ------------------------------------------------------------------ F04
SCREENS.append(dict(
    code="F04", name="Trang chủ — danh sách NCT", ucs=["10"],
    mock=mock("Người cao tuổi",
              card("Nguyễn Thị Lan, 78", ADV + '<div class=sub>Máy NCT: đã gắn</div>'
                   '<div class=sub style="font-weight:bold;color:#000"><span class=dot></span>Có sự cố đang xử lý</div>')
              + card("Trần Văn Hùng, 81", NOPLAN + '<div class=sub>Máy NCT: chưa gắn</div>')
              + card("Lê Thị Mai, 85", BASIC_WARN + '<div class=sub>Máy NCT: đã gắn</div>')
              + FAB
              + dash("Trạng thái rỗng",
                     '<p class=c style="font:15px Arial;margin:6px 0">Chưa có người cao tuổi nào</p>' + btn("Thêm người cao tuổi", "full")),
              back=False, navbar=nav("Người cao tuổi")),
    desc="Trang chủ của Chế độ người thân (tab \"Người cao tuổi\"), mở sau F01 / F02 hoặc khi mở app đã có phiên FAMILY (FSD §3.1). "
         "Liệt kê các NCT do người thân quản lý (QT-02: familyId = mình), NCT có sự cố đang mở lên đầu rồi theo tên; chạm thẻ → F06, nút "
         "\"+\" → F05. Nhãn gói tính khi đọc theo QT-03 (gói ACTIVE và startDate ≤ bây giờ < endDate).",
    fields=[
        ("Danh sách NCT", "List", "GET /elders (#10) → ElderSummary[]; kéo xuống để làm mới; tự làm mới khi app trở lại foreground hoặc nhận "
         "push INCIDENT_*. Loading: skeleton thẻ."),
        ("Thẻ NCT", "Card", "Họ tên, tuổi (tính từ dob). Chạm → F06 Trang NCT."),
        ("Nhãn gói", "Label", "PlanBadge (FSD §2.3): \"Chưa có gói\" · \"Basic · đến dd/MM/yyyy\" · \"Advanced · đến dd/MM/yyyy\"; còn ≤ 7 "
         "ngày → \"… còn {n} ngày\" (plan.daysLeft)."),
        ("Máy NCT", "Label", "devicePaired → \"Máy NCT: đã gắn\" / \"Máy NCT: chưa gắn\"."),
        ("Chấm sự cố", "Label", "openIncident ≠ null → chấm đỏ \"Có sự cố đang xử lý\"."),
        ("+", "Button", "Nút nổi → F05 (chế độ thêm)."),
        ("Trạng thái rỗng", "Message", "\"Chưa có người cao tuổi nào\" + nút \"Thêm người cao tuổi\" (→ F05)."),
        ("Thanh điều hướng dưới", "Button", "Người cao tuổi (đang chọn) · Thông báo (F20) · Tài khoản (F03)."),
    ],
    db=[("elders", "R", "NCT ACTIVE của người thân (familyId = mình); device.pairedAt để biết đã gắn máy."),
        ("subscriptions", "R", "Gói còn hiệu lực của từng NCT (activePlan — LLD §3)."),
        ("incidents", "R", "Sự cố đang mở (NEW / IN_PROGRESS) của từng NCT.")],
    sql=[("Danh sách NCT của người thân (GET /elders)", q("""
            db.elders.find({ familyId: me, status: 'ACTIVE' },
              { fullName: 1, dob: 1, gender: 1, 'device.pairedAt': 1, assignedTo: 1 })""")),
         ("Gói còn hiệu lực (activePlan)", q("""
            db.subscriptions.find({ elderId: { $in: elderIds }, status: 'ACTIVE',
                startDate: { $lte: now }, endDate: { $gt: now } },
              { elderId: 1, tier: 1, endDate: 1 })""")),
         ("Sự cố đang mở", q(f"""
            db.incidents.find({{ elderId: {{ $in: elderIds }},
                status: {{ $in: {OPEN} }} }},
              {{ elderId: 1, status: 1, source: 1, createdAt: 1 }})""")),
         ],
))

# ------------------------------------------------------------------ F05
SCREENS.append(dict(
    code="F05", name="Thêm / sửa NCT", ucs=["10"],
    mock=mock("Sửa người cao tuổi",
              inp("Họ tên*", "Nguyễn Thị Lan")
              + '<div class=g2><div>' + inp("Ngày sinh* <span class=muted>(chọn ngày)</span>", "02/03/1948") + "</div><div>" + sel("Giới tính", "Nữ") + "</div></div>"
              + ta("Địa chỉ*", "12 ngõ 34 Trần Phú, P. Mộ Lao, Q. Hà Đông, Hà Nội")
              + inp("SĐT người cao tuổi", "0987654321") + ta("Ghi chú", "Đi lại chậm, nghe kém tai trái")
              + btn("Lưu", "full") + btn("Xóa hồ sơ", "full danger")
              + dash("Hộp xác nhận xóa",
                     '<p style="font:14px Arial;margin:4px 0">Xóa hồ sơ Nguyễn Thị Lan? Máy NCT sẽ bị gỡ, camera và hồ sơ y tế bị xóa.</p>'
                     + row('<span class=grow></span>', btn("Hủy"), btn("Xóa", "danger")))),
    desc="Form tạo hoặc sửa hồ sơ người cao tuổi; mở từ nút \"+\" của F04 (thêm) hoặc nút \"Sửa\" của F06 (sửa). Lưu → F06 của NCT đó; "
         "chế độ sửa có nút \"Xóa hồ sơ\" theo QT-12: chỉ xóa được khi NCT không có gói còn hiệu lực và không có sự cố đang mở, "
         "khi xóa thì gỡ máy NCT, trả vòng tay về kho, xóa camera và hồ sơ y tế, hồ sơ chuyển DELETED → về F04.",
    fields=[
        ("← Quay lại", "Button", "Về F04 / F06; có thay đổi chưa lưu → hỏi \"Bỏ thay đổi?\"."),
        ("Họ tên*", "Text Box", "V-NAME."),
        ("Ngày sinh*", "Date Picker", "V-DOB, NCT tuổi 50–120 (\"Ngày sinh không hợp lệ\")."),
        ("Giới tính", "Dropdown", "Nam / Nữ / Khác (MALE / FEMALE / OTHER), không bắt buộc."),
        ("Địa chỉ*", "Text Box", "Nhiều dòng, ≤ 300 ký tự — địa chỉ cho nhân viên hiện trường tới cứu hộ."),
        ("SĐT người cao tuổi", "Text Box", "V-PHONE, không bắt buộc."),
        ("Ghi chú", "Text Box", "V-TEXT ≤ 1000 ký tự; nhân viên theo dõi cũng thấy (C05)."),
        ("Lưu", "Button", "Thêm: POST /elders (#11) → 201 Elder → F06. Sửa: PUT /elders/:id (#13) → F06. Toast \"Đã lưu\"; "
         "VALIDATION_ERROR → lỗi dưới từng ô."),
        ("Xóa hồ sơ", "Button", "Chỉ chế độ sửa, viền đỏ. Hộp xác nhận câu FR-10 → DELETE /elders/:id (#14) → 204 → F04. "
         "ELDER_HAS_ACTIVE_SUBSCRIPTION → dialog \"Không thể xóa khi còn gói hiệu lực hoặc sự cố đang mở\"."),
    ],
    db=[("elders", "CRU", "Tạo hồ sơ (familyId = mình, status ACTIVE); sửa; xóa mềm (status DELETED, deletedAt, device = null)."),
        ("subscriptions, incidents", "R", "Kiểm tra gói còn hiệu lực / sự cố đang mở trước khi xóa (QT-12)."),
        ("cameras, medical_records", "D", "Xóa camera và hồ sơ y tế của NCT khi xóa hồ sơ (tệp Cloudinary xóa sau transaction)."),
        ("wearables", "U", "Trả vòng tay đang gán về IN_STOCK.")],
    sql=[("Thêm / sửa NCT (POST /elders, PUT /elders/:id)", q("""
            db.elders.insertOne({ fullName, dob, gender, address, phone, note,
              familyId: me, status: 'ACTIVE', device: null })
            db.elders.updateOne({ _id: id, familyId: me, status: 'ACTIVE' },
              { $set: { fullName, dob, gender, address, phone, note } })""")),
         ("Kiểm tra điều kiện xóa (QT-12)", q(f"""
            db.subscriptions.countDocuments({{ elderId: id, status: 'ACTIVE',
              startDate: {{ $lte: now }}, endDate: {{ $gt: now }} }})
            db.incidents.countDocuments({{ elderId: id, status: {{ $in: {OPEN} }} }})
            // một trong hai > 0 → ELDER_HAS_ACTIVE_SUBSCRIPTION""")),
         ("Xóa hồ sơ NCT (DELETE /elders/:id, 1 transaction)", q("""
            db.wearables.updateOne({ elderId: id, status: 'ASSIGNED' },
              { $set: { status: 'IN_STOCK' }, $unset: { elderId: 1 } })
            db.cameras.deleteMany({ elderId: id })
            db.medical_records.deleteMany({ elderId: id })
            db.elders.updateOne({ _id: id, familyId: me },
              { $set: { status: 'DELETED', deletedAt: now, device: null } })""")),
         ],
))

# ------------------------------------------------------------------ F06
LOCK = Fm.LOCK
SCREENS.append(dict(
    code="F06", name="Trang NCT", ucs=["10", "12", "33"],
    mock=mock("Nguyễn Thị Lan",
              row('<div class=grow style="font:15px Arial">78 tuổi · Nữ<br>' + ADV
                  + '<div class=sub>12 ngõ 34 Trần Phú, Hà Đông, Hà Nội</div></div>', btn("Sửa"))
              + card("SỰ CỐ ĐANG XỬ LÝ", "Camera Phòng khách · 06/12/2026 09:12<br>Đang xử lý · NV Trần Mai<br>"
                     "Nhiệm vụ cứu hộ: Đã giao · Phạm Tuấn", "›", "danger")
              + card("Máy người cao tuổi", "Đã gắn lúc 01/12/2026 08:30<br>Hoạt động 1 phút trước", btn("Gỡ máy"))
              + '<div class=g3>' + tile("Hồ sơ y tế", "4", "bản ghi") + tile("Camera", "3", "1 mất KN")
              + tile("Vòng tay", "80%", "Đang đeo") + tile("Nhịp tim", "82", "lần/phút")
              + tile("Gói dịch vụ", "30", "ngày còn") + tile("Lịch sử sự cố", "5", "sự cố") + "</div>"
              + dash("NCT chưa gắn máy · không có Advanced",
                     card("Máy người cao tuổi", "Chưa gắn", "") + btn("Gắn máy người cao tuổi", "full")
                     + '<div class=g3>' + tile(f"<span class=lock>{LOCK} Vòng tay</span>", "—", "Advanced")
                     + tile(f"<span class=lock>{LOCK} Nhịp tim</span>", "—", "Advanced") + "</div>")),
    desc="Trang tổng quan một NCT, mở khi chạm thẻ ở F04 (hoặc từ push SOS_NO_PLAN, DEVICE_OFFLINE, WEARABLE_LOW_BATTERY). "
         "Hiện thông tin và nhãn gói, thẻ sự cố đang mở (→ F19), trạng thái máy NCT (gắn → F07, gỡ máy), lưới mục dẫn tới F08, F10, "
         "F13, F14, F15, F18. Trạng thái máy NCT / vòng tay tính khi đọc theo QT-10 (lastSeenAt cũ hơn CFG-05 = 2 phút → mất kết nối); "
         "Vòng tay và Nhịp tim bị khóa khi NCT không có gói Advanced (QT-11).",
    fields=[
        ("Thông tin NCT", "Label", "GET /elders/:id (#12) → Elder: họ tên (thanh tiêu đề), tuổi, giới tính, địa chỉ, nhãn gói (FSD §2.3)."),
        ("Sửa", "Button", "→ F05 chế độ sửa."),
        ("Thẻ sự cố đang mở", "Card", "Chỉ khi openIncident ≠ null: nguồn (Camera {phòng} / Nhịp tim / SOS / Nhân viên tạo), thời gian, trạng "
         "thái (Mới / Đang xử lý · {NV}), nhiệm vụ cứu hộ (lấy từ GET /incidents/:id #39, missions đang chạy). Chạm → F19."),
        ("Thẻ máy NCT", "Card", "device ≠ null: \"Đã gắn lúc dd/MM/yyyy HH:mm · hoạt động {n} phút trước\" (OFFLINE → \"Mất kết nối\"); "
         "null: \"Chưa gắn\"."),
        ("Gắn máy người cao tuổi", "Button", "Hiện khi chưa gắn → F07."),
        ("Gỡ máy", "Button", "Hộp xác nhận → DELETE /elders/:id/device (#17) → 204; máy NCT cũ nhận DEVICE_KEY_INVALID ở lần gọi kế → E01."),
        ("Lưới mục", "Button", "Hồ sơ y tế (F08) · Camera (F10, số camera + số mất kết nối) · Vòng tay (F13, pin / đang đeo) · Nhịp tim (F14) · "
         "Gói dịch vụ (F15, số ngày còn) · Lịch sử sự cố (F18)."),
        ("Mục khóa Advanced", "Button", "Vòng tay, Nhịp tim khi plan.tier ≠ ADVANCED: mờ + ổ khóa + \"Advanced\"; chạm → bottom sheet \"Cần gói "
         "Advanced để dùng vòng tay đo nhịp tim\" + nút \"Xem gói dịch vụ\" (→ F15), không gọi API."),
        ("Lỗi", "Message", "FORBIDDEN / NOT_FOUND (NCT không thuộc mình hoặc đã xóa) → khối lỗi toàn màn + \"Về trang chủ\"."),
    ],
    db=[("elders", "RU", "Đọc hồ sơ + device {pairedAt, lastSeenAt}; gỡ máy: đặt device = null."),
        ("subscriptions", "R", "Gói còn hiệu lực (activePlan)."),
        ("cameras, wearables", "R", "Danh sách camera + trạng thái; vòng tay đang gán (pin, đang đeo, lastSeenAt)."),
        ("incidents, rescue_missions", "R", "Sự cố đang mở và nhiệm vụ cứu hộ đang chạy của sự cố đó.")],
    sql=[("Chi tiết NCT (GET /elders/:id)", q("""
            db.elders.findOne({ _id: id, familyId: me, status: 'ACTIVE' })
            db.subscriptions.findOne({ elderId: id, status: 'ACTIVE',
              startDate: { $lte: now }, endDate: { $gt: now } }, { tier: 1, endDate: 1 })
            db.cameras.find({ elderId: id }, { name: 1, enabled: 1, status: 1 })
            db.wearables.findOne({ elderId: id, status: 'ASSIGNED' },
              { code: 1, model: 1, battery: 1, worn: 1, lastSeenAt: 1 })""")),
         ("Sự cố đang mở và nhiệm vụ đang chạy", q(f"""
            db.incidents.findOne({{ elderId: id, status: {{ $in: {OPEN} }} }},
              {{ source: 1, sources: 1, status: 1, handledBy: 1, createdAt: 1 }})
            db.rescue_missions.findOne({{ incidentId,
              status: {{ $in: ['ASSIGNED', 'HANDLING'] }} }}, {{ status: 1, responderId: 1 }})""")),
         ("Gỡ máy NCT (DELETE /elders/:id/device)", q("""
            db.elders.updateOne({ _id: id, familyId: me, status: 'ACTIVE' },
              { $set: { device: null } })""")),
         ],
))

# ------------------------------------------------------------------ F07
SCREENS.append(dict(
    code="F07", name="Gắn máy NCT (hiện QR)", ucs=["12"],
    mock=mock("Gắn máy người cao tuổi",
              '<p class=c style="font:15px Arial;margin:2px 0">Nguyễn Thị Lan</p>' + Fm.qr(25, 8)
              + '<div class=cd>Còn 04:12</div>'
              + '<p class=c style="font:15px Arial;margin:6px 0">Trên điện thoại người cao tuổi: mở ElderCare và đưa camera vào mã này</p>'
              + '<p class="c muted">⟳ Đang chờ máy người cao tuổi quét mã…</p>'
              + dash("Khi mã hết hạn",
                     '<div class=fade>' + Fm.qr(21, 5) + '</div><div class=c style="font:bold 15px Arial">Mã đã hết hạn</div>'
                     + btn("Tạo mã mới", "full"))),
    desc="Màn hiện mã QR một lần để điện thoại của NCT (đang ở E01) quét và gắn vào hồ sơ — BP 1.2.1; mở từ nút \"Gắn máy người cao tuổi\" "
         "của F06. Vào màn gọi tạo mã (hạn CFG-01 = 5 phút; tạo mã mới làm mã cũ mất hiệu lực), hiện đồng hồ đếm ngược và hỏi trạng thái "
         "gắn mỗi 2 giây; gắn xong → toast \"Đã gắn máy\" → F06. Hết hạn → QR mờ + nút \"Tạo mã mới\". Gắn máy mới cho NCT đã có máy thì "
         "máy cũ mất hiệu lực (DEVICE_KEY_INVALID).",
    fields=[
        ("← Quay lại", "Button", "Dừng hỏi trạng thái, về F06."),
        ("Tên NCT", "Label", "Họ tên NCT đang gắn máy."),
        ("Mã QR", "Image (QR)", "POST /elders/:id/pair-code (#15) → {code, qrText: \"eldercare://pair?code=<code>\", expiresAt}; vẽ QR 240 dp "
         "từ qrText. Màn chặn chụp ảnh không bắt buộc (mã một lần, hạn ngắn)."),
        ("Đồng hồ đếm ngược", "Label", "\"Còn mm:ss\" = expiresAt − bây giờ (CFG-01). Về 0 → dừng hỏi trạng thái, QR mờ, \"Mã đã hết hạn\"."),
        ("Hướng dẫn", "Label", "\"Trên điện thoại người cao tuổi: mở ElderCare và đưa camera vào mã này\"."),
        ("Hỏi trạng thái gắn", "Polling", "GET /elders/:id/pair-status?since=<expiresAt − CFG-01> (#16) mỗi 2 giây khi màn đang mở; "
         "paired = true → toast xanh \"Đã gắn máy\" → F06 (làm mới thẻ máy NCT)."),
        ("Tạo mã mới", "Button", "Chỉ hiện khi hết hạn (hoặc máy NCT báo PAIR_CODE_INVALID): gọi lại #15, đặt lại đồng hồ, chạy lại polling."),
        ("Lỗi", "Message", "Mất mạng → \"Không có kết nối mạng. Vui lòng thử lại.\" + Thử lại; polling tự thử lại ở lượt kế."),
    ],
    db=[("elders", "RU", "Lưu pairCodeHash (SHA-256) + pairCodeExpiresAt; đọc device.pairedAt để biết đã gắn; máy NCT quét (#42) "
                         "ghi device {keyHash, pairedAt, lastSeenAt} và xóa mã.")],
    sql=[("Tạo mã gắn máy (POST /elders/:id/pair-code)", q("""
            db.elders.updateOne({ _id: id, familyId: me, status: 'ACTIVE' },
              { $set: { pairCodeHash: sha256(code),
                        pairCodeExpiresAt: new Date(Date.now() + 5 * 60 * 1000) } })""")),
         ("Hỏi trạng thái gắn (GET /elders/:id/pair-status)", q("""
            db.elders.findOne({ _id: id, familyId: me }, { 'device.pairedAt': 1 })
            // paired = device != null && device.pairedAt > since""")),
         ("Máy NCT quét mã (POST /device/pair — E01, để F07 thấy paired)", q("""
            db.elders.findOneAndUpdate({ pairCodeHash: sha256(code),
                pairCodeExpiresAt: { $gt: now }, status: 'ACTIVE' },
              { $set: { device: { keyHash: sha256(key), pairedAt: now, lastSeenAt: now,
                                  offlineNotified: false } },
                $unset: { pairCodeHash: 1, pairCodeExpiresAt: 1 } })
            // null → PAIR_CODE_INVALID""")),
         ],
))

# ------------------------------------------------------------------ F08
CLIP = "▤ có tệp"
SCREENS.append(dict(
    code="F08", name="Hồ sơ y tế", ucs=["11"],
    mock=mock("Hồ sơ y tế · Bà Lan",
              cap("Bệnh nền")
              + card("Tăng huyết áp, tiểu đường type 2", f'<div class=sub>Ghi nhận 12/03/2024 · {CLIP}</div>')
              + cap("Dị ứng") + card("Penicillin — nổi mẩn đỏ toàn thân", '<div class=sub>Ghi nhận 05/06/2020</div>')
              + cap("Thuốc đang dùng")
              + card("Amlodipine 5 mg sáng 1 viên; Metformin 500 mg sau ăn trưa…", f'<div class=sub>Ghi nhận 01/11/2026 · {CLIP}</div>')
              + cap("Tiền sử bệnh") + card("Mổ thay khớp háng phải năm 2019", '<div class=sub>Ghi nhận 20/08/2019</div>')
              + FAB
              + dash("Trạng thái rỗng",
                     '<p style="font:14px Arial;margin:4px 0">Chưa có hồ sơ y tế. Thông tin này giúp trung tâm xử lý sự cố chính xác hơn.</p>'
                     + btn("Thêm", "full"))),
    desc="Danh sách hồ sơ y tế của một NCT, mở từ mục \"Hồ sơ y tế\" ở F06. Bản ghi nhóm theo loại (Bệnh nền · Tiền sử bệnh · Dị ứng · "
         "Thuốc đang dùng · Khác), trong nhóm mới nhất trước; nút \"+\" → F09 thêm, chạm mục → F09 sửa. Nội dung được mã hóa khi lưu "
         "(NFR-13), nhân viên theo dõi được giao cũng xem được ở C05 / C07; màn bật chặn chụp màn hình (FLAG_SECURE — FSD §2.3).",
    fields=[
        ("Danh sách hồ sơ", "List", "GET /elders/:id/medical-records (#18) → MedicalRecord[]; nhóm theo type: CHRONIC \"Bệnh nền\" · HISTORY "
         "\"Tiền sử bệnh\" · ALLERGY \"Dị ứng\" · MEDICATION \"Thuốc đang dùng\" · OTHER \"Khác\"; nhóm rỗng thì ẩn."),
        ("Mục hồ sơ", "Card", "MedicalRecordItem: nội dung (medicalHistory, tối đa 2 dòng, cắt \"…\"), \"Ghi nhận dd/MM/yyyy\" (recordDate), "
         "biểu tượng tệp (▤) khi có tệp. Chạm → F09 chế độ sửa."),
        ("+", "Button", "Nút nổi → F09 chế độ thêm."),
        ("Trạng thái rỗng", "Message", "\"Chưa có hồ sơ y tế. Thông tin này giúp trung tâm xử lý sự cố chính xác hơn.\" + nút \"Thêm\" (→ F09)."),
        ("Chặn chụp màn hình", "Label", "FLAG_SECURE khi màn đang mở (dữ liệu sức khỏe)."),
        ("Lỗi", "Message", "FORBIDDEN / NOT_FOUND → khối lỗi toàn màn + \"Về trang chủ\"; mất mạng → \"Không có kết nối mạng…\" + Thử lại."),
    ],
    db=[("elders", "R", "Kiểm tra NCT thuộc người thân (familyId = mình, ACTIVE) — QT-02."),
        ("medical_records", "R", "Đọc bản ghi theo elderId, sắp theo type, recordDate giảm dần; giải mã medicalHistory; tệp trả URL có "
                                 "chữ ký hạn CFG-15 (1 giờ).")],
    sql=[("Kiểm tra quyền trên NCT", q("""
            db.elders.countDocuments({ _id: id, familyId: me, status: 'ACTIVE' })
            // 0 → FORBIDDEN / NOT_FOUND""")),
         ("Danh sách hồ sơ y tế (GET /elders/:id/medical-records)", q("""
            db.medical_records.find({ elderId: id },
              { type: 1, medicalHistory: 1, recordDate: 1, file: 1, createdAt: 1 })
              .sort({ type: 1, recordDate: -1 })
            // medicalHistory: decrypt(); file.publicId → media.signedUrl(…, CFG-15)""")),
         ],
))

# ------------------------------------------------------------------ F09
SCREENS.append(dict(
    code="F09", name="Thêm / sửa hồ sơ y tế", ucs=["11"],
    mock=mock("Sửa hồ sơ y tế",
              sel("Loại*", "Thuốc đang dùng")
              + ta("Nội dung*", "Amlodipine 5 mg sáng 1 viên; Metformin 500 mg sau ăn trưa 1 viên")
              + inp("Ngày ghi nhận <span class=muted>(chọn ngày)</span>", "01/11/2026")
              + "<label>Tệp đính kèm</label>"
              + card("▤ don-thuoc.jpg", '<div class=sub>JPG · 820 KB</div>', btn("Xem") + " " + btn("Bỏ"))
              + row(btn("Chụp ảnh"), btn("Chọn tệp"))
              + '<p class=muted>JPG, PNG hoặc PDF, tối đa 5 MB</p>'
              + btn("Lưu", "full") + btn("Xóa", "full danger")),
    desc="Form thêm hoặc sửa một bản ghi hồ sơ y tế, mở từ nút \"+\" (thêm) hoặc khi chạm một mục (sửa) ở F08. Gồm loại, nội dung, ngày "
         "ghi nhận và tệp đính kèm tùy chọn (ảnh chụp / tệp, lưu Cloudinary chế độ authenticated — QT-16); Lưu / Xóa xong quay về F08. "
         "Xóa bản ghi xóa luôn tệp trên Cloudinary; màn bật FLAG_SECURE như F08.",
    fields=[
        ("← Quay lại", "Button", "Về F08; có thay đổi chưa lưu → hỏi \"Bỏ thay đổi?\"."),
        ("Loại*", "Dropdown", "Bệnh nền / Tiền sử bệnh / Dị ứng / Thuốc đang dùng / Khác (CHRONIC, HISTORY, ALLERGY, MEDICATION, OTHER)."),
        ("Nội dung*", "Text Box", "Nhiều dòng; V-TEXT (≤ 1000 ký tự, chỉ khoảng trắng coi là rỗng) — \"Tối đa 1000 ký tự\"."),
        ("Ngày ghi nhận", "Date Picker", "Mặc định hôm nay; không ở tương lai."),
        ("Tệp hiện có", "Card", "Chế độ sửa: tên tệp, định dạng, dung lượng; \"Xem\" mở file.url (URL có chữ ký hạn CFG-15); \"Bỏ\" → gửi "
         "removeFile=true khi Lưu."),
        ("Chụp ảnh / Chọn tệp", "Button", "Mở camera hoặc trình chọn tệp; V-FILE: JPG/PNG/PDF ≤ 5 MB (\"Tệp phải là JPG, PNG hoặc PDF và không "
         "quá 5 MB\"). Chọn tệp mới thay tệp cũ."),
        ("Lưu", "Button", "Thêm: POST /elders/:id/medical-records (#19, multipart: type, medicalHistory, recordDate, file?). Sửa: PUT "
         "/medical-records/:id (#20, multipart, removeFile?). Thành công → toast \"Đã lưu\" → F08."),
        ("Xóa", "Button", "Chỉ chế độ sửa: hộp xác nhận \"Xóa bản ghi này?\" → DELETE /medical-records/:id (#21) → 204 → F08."),
        ("Lỗi", "Message", "VALIDATION_ERROR → lỗi dưới ô; mất mạng → giữ dữ liệu đã nhập + Thử lại."),
    ],
    db=[("elders", "R", "Kiểm tra NCT của bản ghi thuộc người thân (QT-02)."),
        ("medical_records", "CRUD", "Tạo / sửa (medicalHistory mã hóa, file {publicId, resourceType, format, bytes, originalName}, "
                                     "createdBy) / xóa bản ghi; tệp tải lên Cloudinary trước khi ghi DB, xóa tệp sau khi xóa DB.")],
    sql=[("Thêm hồ sơ y tế (POST /elders/:id/medical-records)", q("""
            // file = await media.upload(buffer, { folder: 'eldercare/medical/' + id })
            db.medical_records.insertOne({ elderId: id, type, recordDate, file,
              medicalHistory: encrypt(text), createdBy: me })""")),
         ("Sửa hồ sơ y tế (PUT /medical-records/:id)", q("""
            const rec = db.medical_records.findOne({ _id: recId }, { elderId: 1, file: 1 })
            db.elders.countDocuments({ _id: rec.elderId, familyId: me, status: 'ACTIVE' })
            db.medical_records.updateOne({ _id: recId },
              { $set: { type, recordDate, medicalHistory: encrypt(text), file } })
            // removeFile=true → { $unset: { file: 1 } } rồi media.destroy(rec.file.publicId)""")),
         ("Xóa hồ sơ y tế (DELETE /medical-records/:id)", q("""
            db.medical_records.deleteOne({ _id: recId, elderId: rec.elderId })
            // sau đó media.destroy(rec.file.publicId, rec.file.resourceType)""")),
         ],
))

# ------------------------------------------------------------------ F10
SCREENS.append(dict(
    code="F10", name="Camera", ucs=["13", "33"],
    mock=mock("Camera · Bà Lan",
              '<p class=muted>3 / 4 camera</p>'
              + card("Camera phòng khách", '<div class=sub>Phòng khách</div>' + chip("● Hoạt động")
                     + '<div class=sub>Lần cuối 06/12/2026 09:41</div>' + btn("Xem trực tiếp"), "›")
              + card("Camera phòng ngủ", '<div class=sub>Phòng ngủ</div>' + chip("✕ Mất kết nối", "prem")
                     + '<div class=sub>Lần cuối 06/12/2026 08:15</div>', "›")
              + card("Camera hành lang", '<div class=sub>Hành lang</div>' + chip("⏸ Tắt giám sát")
                     + '<div class=sub>Lần cuối 05/12/2026 21:02</div>', "›")
              + FAB
              + dash("Trạng thái rỗng",
                     '<p class=c style="font:15px Arial;margin:6px 0">Chưa có camera</p>' + btn("Thêm camera", "full"))),
    desc="Danh sách camera IP lắp cho một NCT kèm trạng thái, mở từ mục \"Camera\" ở F06 (hoặc push DEVICE_OFFLINE). Trạng thái tính khi "
         "đọc: tắt giám sát → \"Tắt giám sát\", ngược lại theo trạng thái dịch vụ AI báo (Hoạt động / Mất kết nối — QT-10). Nút \"Xem "
         "trực tiếp\" → F12 chỉ khi ONLINE; chạm thẻ → F11 sửa; nút \"+\" → F11 thêm, ẩn khi đã đủ CFG-14 = 4 camera.",
    fields=[
        ("Số camera", "Label", "\"{n} / 4 camera\" (CFG-14)."),
        ("Danh sách camera", "List", "GET /elders/:id/cameras (#22) → Camera[] (không bao giờ có rtspUrl); kéo xuống để làm mới."),
        ("Thẻ camera", "Card", "Tên, vị trí phòng (roomLocation), \"Hoạt động lúc / Lần cuối dd/MM/yyyy HH:mm\" (lastSeenAt). Chạm → F11 chế độ sửa."),
        ("Chip trạng thái", "Label", "DeviceStatusChip: ONLINE \"Hoạt động\" · OFFLINE \"Mất kết nối\" · DISABLED \"Tắt giám sát\" (design.md §2.2)."),
        ("Xem trực tiếp", "Button", "Chỉ hiện khi state = ONLINE → F12 (POST /cameras/:id/live #26 gọi ở F12)."),
        ("+", "Button", "Nút nổi → F11 chế độ thêm; ẩn khi đã có 4 camera (server vẫn chặn bằng CAMERA_LIMIT)."),
        ("Trạng thái rỗng", "Message", "\"Chưa có camera\" + nút \"Thêm camera\" (→ F11)."),
        ("Lỗi", "Message", "FORBIDDEN / NOT_FOUND → khối lỗi toàn màn + \"Về trang chủ\"; mất mạng → \"Không có kết nối mạng…\" + Thử lại."),
    ],
    db=[("elders", "R", "Kiểm tra NCT thuộc người thân (QT-02)."),
        ("cameras", "R", "Danh sách camera của NCT: name, roomLocation, enabled, status, lastSeenAt (bỏ rtspUrl).")],
    sql=[("Kiểm tra quyền trên NCT", q("""
            db.elders.countDocuments({ _id: id, familyId: me, status: 'ACTIVE' })""")),
         ("Danh sách camera (GET /elders/:id/cameras)", q("""
            db.cameras.find({ elderId: id },
              { name: 1, roomLocation: 1, enabled: 1, status: 1, lastSeenAt: 1 })
              .sort({ createdAt: 1 })
            // state = enabled ? status : 'DISABLED'   (LLD §3)""")),
         ],
))


if __name__ == "__main__":
    codes = [s["code"] for s in SCREENS]
    assert codes == [f"F{i:02d}" for i in range(1, 11)], codes
    COLLS = {"users", "profiles", "elders", "medical_records", "cameras", "wearables", "heart_rate_readings",
             "service_packages", "subscriptions", "payments", "incidents", "media", "rescue_missions", "notifications"}
    for s in SCREENS:
        assert all(len(u) == 2 and u.isdigit() for u in s["ucs"]), s["code"]
        assert 5 <= sum(len(f) == 3 for f in s["fields"]) <= 12, (s["code"], len(s["fields"]))
        assert all(len(f) in (1, 3) for f in s["fields"]), s["code"]
        for t, crud, _ in s["db"]:
            assert set(crud) <= set("CRUD"), (s["code"], crud)
            for c in t.split(", "): assert c in COLLS, (s["code"], c)
        assert 1 <= len(s["sql"]) <= 3, s["code"]
        for _, code in s["sql"]:
            for ln in code.split("\n"): assert len(ln) <= 86, (s["code"], len(ln), ln)
    only = sys.argv[1:]
    for s in SCREENS:
        if only and s["code"] not in only: continue
        print("mockup", s["mock"](os.path.join(MOCK, s["code"] + ".png")))
    print("ok", len(SCREENS), "screens")
