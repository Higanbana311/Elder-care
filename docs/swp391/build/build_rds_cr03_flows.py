"""CR-03 v2.1: vẽ lại screen flow RDS §2.1 theo FSD v2.1 (E01–E04, F01–F20, R01–R03, C01–C14).
Dùng lớp F của build_rds_overview (không chạy build() cũ). Ra diagrams/flow_*.png|svg|drawio.
Chạy: python -I -X utf8 build_rds_cr03_flows.py"""
import sys; sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/build")
import build_rds_overview as B
from build_rds_overview import F, lane

N = {
    "E01": "Gắn máy (quét QR)", "E02": "Kiểm tra quyền", "E03": "Màn hình chính (SOS)", "E04": "Trạng thái trợ giúp",
    "F01": "Đăng nhập", "F02": "Đăng ký", "F03": "Tài khoản", "F04": "Trang chủ – danh sách NCT", "F05": "Thêm / sửa NCT",
    "F06": "Trang NCT", "F07": "Gắn máy NCT (hiện QR)", "F08": "Hồ sơ y tế", "F09": "Thêm / sửa hồ sơ y tế",
    "F10": "Camera", "F11": "Thêm / sửa camera", "F12": "Xem trực tiếp", "F13": "Vòng tay", "F14": "Nhịp tim",
    "F15": "Gói dịch vụ", "F16": "Đăng ký gói", "F17": "Kết quả thanh toán", "F18": "Lịch sử sự cố",
    "F19": "Chi tiết sự cố & phản hồi", "F20": "Thông báo",
    "R01": "Nhiệm vụ", "R02": "Chi tiết nhiệm vụ", "R03": "Lịch sử cứu hộ",
    "C01": "Đăng nhập CMS", "C02": "Xác thực TOTP", "C03": "Tài khoản", "C04": "Bảng theo dõi NCT", "C05": "Chi tiết NCT",
    "C06": "Cảnh báo đang mở", "C07": "Xử lý sự cố", "C08": "Lịch sử sự cố", "C09": "Người dùng", "C10": "Nhân viên",
    "C11": "Gói dịch vụ", "C12": "Thiết bị", "C13": "Phân công NCT", "C14": "Báo cáo thống kê",
}
def S(c): return f"{c} {N[c]}"


def flow_elder():
    d = F("flow_elder", 1180, 330, fs=13)
    e01 = d.box(20, 40, S("E01"), w=200)
    e02 = d.box(320, 40, S("E02"), w=190)
    e03 = d.box(610, 40, S("E03"), w=210)
    e04 = d.box(940, 40, S("E04"), w=210)
    d.w([e01.right(), e02.left()], label="quét QR")
    d.w([e02.right(), e03.left()], label="Xong")
    d.w([e03.right(-10), (e04.x, e04.cy - 10)], label="giữ SOS 3s", label_at=(880, 28))
    d.w([(e04.x, e04.cy + 10), e03.right(10)])
    d.text(880, 86, "Về màn chính /")
    d.text(880, 104, "push INCIDENT_CLOSED")
    d.w([e03.bottom(-50), (e03.cx - 50, 150), (e02.cx, 150), e02.bottom()], label="thiếu quyền", label_at=(600, 150))
    d.text(e04.cx, 190, "(push INCIDENT_DISPATCHED:")
    d.text(e04.cx, 208, "\"Người hỗ trợ đang đến\")")
    d.w([(e04.cx, 176), e04.bottom()])
    f01 = d.box(20, 210, S("F01") + " (Hình F-1)", w=200, dashed=True)
    d.w([e01.bottom(), f01.top()], label="Đăng nhập", label_at=(e01.cx, 140))
    d.text(20, 290, "Mở app: máy đã gắn → E03 · chưa gắn + có phiên → F04 / R01 · còn lại → E01", anchor="start")
    return d.save()


def flow_family_1():
    d = F("flow_family_1", 1360, 560, fs=13)
    r = lambda i: 40 + i * 58
    c = [20, 360, 630, 890, 1140]
    W = 200
    e01 = d.box(c[0], r(0), "E01 Gắn máy (Hình E)", w=W, dashed=True)
    f01 = d.box(c[0], r(2), S("F01"), w=W)
    qmk = d.pop(c[0], r(4) - 2, "Quên mật khẩu (liên hệ trung tâm)", w=W + 20)
    f02 = d.box(c[0], r(6), S("F02"), w=W)
    d.w([e01.bottom(), f01.top()], label="Đăng nhập")
    d.w([f01.bottom(), (f01.cx, qmk.y)])
    d.w([f01.left(), (8, f01.cy), (8, f02.cy), f02.left()], label=None)
    d.text(c[0] + 14, r(5) + 30, "Đăng ký", anchor="start", size=11)
    r01 = d.box(c[1], r(0), "R01 Nhiệm vụ (Hình R)", w=W, dashed=True)
    d.w([f01.right(-12), (c[1] - 90, f01.cy - 12), (c[1] - 90, r01.cy), r01.left()], label="RESPONDER", label_at=(c[1] - 90, r(1) + 10))
    lane(d, c[1] - 12, r(1.4), W + 24, r(7) + 52 - r(1.4), "Thanh dưới")
    f04 = d.box(c[1], r(2), S("F04"), w=W)
    f20 = d.box(c[1], r(4), S("F20") + " (Hình F-2)", w=W)
    f03 = d.box(c[1], r(6), S("F03"), w=W)
    d.w([f01.right(), f04.left()], label="FAMILY", label_at=(c[1] - 45, f04.cy - 10))
    d.w([f02.right(), (c[1] - 40, f02.cy), (c[1] - 40, f04.cy + 12), (f04.x, f04.cy + 12)])
    dmk = d.pop(c[2], f03.y - 2, "Đổi mật khẩu", w=W)
    d.w([f03.right(), dmk.left()])
    d.text(f03.cx, r(7) + 30, "Đăng xuất → E01")
    d.w([(f03.cx, r(7) + 16), f03.bottom()], arrow=False)
    # Trang chủ → thêm NCT / trang NCT
    xoa = d.pop(c[2], r(0) - 2, "Xác nhận xóa hồ sơ", w=W)
    f05 = d.box(c[2], r(1.4), S("F05"), w=W)
    f06 = d.box(c[2], r(3.4), S("F06"), w=W)
    d.w([f05.top(), xoa.bottom()])
    d.w([f04.right(-10), (c[2] - 30, f04.cy - 10), (c[2] - 30, f05.cy), f05.left()], label="+", label_at=(c[2] - 18, r(1.4) + 8))
    d.w([f04.right(10), (c[2] - 20, f04.cy + 10), (c[2] - 20, f06.cy), f06.left()], label="chạm thẻ", label_at=(c[2] - 20, r(2.7)))
    d.w([f06.top(), f05.bottom()], label="Sửa")
    # Trang NCT → các mục
    f07 = d.box(c[3], r(0), S("F07"), w=W)
    f08 = d.box(c[3], r(1), S("F08"), w=W)
    f10 = d.box(c[3], r(2), S("F10"), w=W)
    f13 = d.box(c[3], r(3.3), S("F13") + " (Advanced)", w=W)
    f14 = d.box(c[3], r(4.3), S("F14") + " (Advanced)", w=W)
    f15 = d.box(c[3], r(5.5), "F15 Gói dịch vụ (Hình F-2)", w=W, dashed=True)
    f18 = d.box(c[3], r(6.5), "F18 / F19 Sự cố (Hình F-2)", w=W, dashed=True)
    d.trunk(f06.right(), c[3] - 25, [f07, f08, f10, f13, f14, f15, f18])
    f09 = d.box(c[4], r(1), S("F09"), w=W - 10)
    d.w([f08.right(), f09.left()])
    f11 = d.box(c[4], r(2), S("F11"), w=W - 10)
    f12 = d.box(c[4], r(3), S("F12"), w=W - 10)
    d.w([f10.right(), f11.left()])
    d.w([f10.right(12), (c[4] - 25, f10.cy + 12), (c[4] - 25, f12.cy), f12.left()], label=None)
    d.text(c[4] + (W - 10) / 2, r(4) + 22, "(\"Xem trực tiếp\" — tối đa 5 phút)")
    d.text(f07.cx + W / 2 + 140, r(0) + 26, "QR + đếm ngược → máy NCT quét", size=11)
    return d.save()


def flow_family_2():
    d = F("flow_family_2", 1240, 520, fs=13)
    r = lambda i: 40 + i * 58
    c = [20, 280, 540, 820]
    W = 210
    f06 = d.box(c[0], r(2.5), "F06 Trang NCT (Hình F-1)", w=W, dashed=True)
    f20 = d.box(c[0], r(6), S("F20"), w=W)
    f15 = d.box(c[1], r(0), S("F15"), w=W)
    f18 = d.box(c[1], r(2.5), S("F18"), w=W)
    d.w([f06.right(-12), (c[1] - 30, f06.cy - 12), (c[1] - 30, f15.cy), f15.left()], label=None)
    d.w([f06.right(), f18.left()])
    f16 = d.box(c[2], r(0), S("F16"), w=W)
    d.w([f15.right(), f16.left()], label="Chọn")
    gw = d.pop(c[3] + 30, r(0) - 2, "Cổng VNPay / MoMo (trình duyệt)", w=W + 60)
    d.w([f16.right(), gw.left()], label="Thanh toán")
    f17 = d.box(c[3] + 60, r(1.5), S("F17"), w=W)
    d.w([gw.bottom(), (gw.cx, f17.y)])
    d.w([f17.left(), (f16.cx, f17.cy), f16.bottom()], label="Thử lại", label_at=(c[2] + 175, f17.cy - 10))
    d.text(f17.cx, r(2.5) + 18, "PAID → \"Về trang NCT\" (F06)")
    d.w([(f17.cx, r(2.5) + 4), (f17.cx, f17.y + f17.h)], arrow=False)
    f19 = d.box(c[2], r(4.2), S("F19"), w=W + 20)
    d.w([f18.right(), (f19.cx, f18.cy), f19.top()], label="chạm dòng", label_at=(c[2] + 45, f18.cy - 10))
    d.w([f06.bottom(), (f06.cx, f19.cy - 10), (f19.x, f19.cy - 10)], label="thẻ sự cố đang mở", label_at=(c[1] + 105, f19.cy - 22))
    d.w([f20.right(), (f19.cx, f20.cy), f19.bottom()], label="push INCIDENT_*", label_at=(c[1] + 105, f20.cy - 10))
    self_ = d.pop(c[3] + 30, r(3.6), "Tôi tự xử lý được (xác nhận)", w=W + 40)
    help_ = d.pop(c[3] + 30, r(4.8), "Cần trung tâm hỗ trợ", w=W + 40)
    d.trunk(f19.right(), c[3], [self_, help_])
    d.text(self_.cx, r(3.6) - 8, "→ CLOSED FAMILY_HANDLED, hủy nhiệm vụ nếu có", size=11)
    d.text(help_.cx, r(5.6) + 24, "→ C06 / C07 hiện \"Người thân cần hỗ trợ\"", size=11)
    d.text(f20.cx, r(7) + 22, "(push → F19 / F15 / F06 theo loại)")
    d.w([(f20.cx, r(7) + 8), (f20.cx, f20.y + f20.h)], arrow=False)
    d.text(f15.cx, r(1) + 18, "(gói hiện tại, Basic / Advanced)", size=11)
    return d.save()


def flow_responder():
    d = F("flow_responder", 1330, 470, fs=13)
    r = lambda i: 40 + i * 58
    c = [20, 380, 740, 1050]
    W = 220
    f01 = d.box(c[0], r(1), "F01 Đăng nhập (Hình F-1)", w=W, h=46, dashed=True)
    lane(d, c[1] - 12, r(0) - 4, W + 24, r(6) + 30 - (r(0) - 4), "Thanh dưới")
    r01 = d.box(c[1], r(1), "R01 Nhiệm vụ\n(công tắc Rảnh / Bận)", w=W, h=46)
    r03 = d.box(c[1], r(4), S("R03"), w=W)
    f03 = d.box(c[1], r(5.2), "F03 Tài khoản", w=W)
    d.w([f01.right(), r01.left()], label="RESPONDER")
    r02 = d.box(c[2], r(1), "R02 Chi tiết nhiệm vụ\n(Bắt đầu xử lý → Hoàn tất)", w=W + 20, h=46)
    d.w([r01.right(), r02.left()], label="thẻ nhiệm vụ")
    done = d.pop(c[3], r(1) + 1, "Xác nhận Hoàn tất (ghi chú)", w=W + 20)
    d.w([r02.right(), done.left()])
    cancel = d.pop(c[2], r(2.4) - 2, "Nhiệm vụ đã bị hủy: {lý do}", w=W + 20)
    d.w([cancel.left(), (r01.cx + 60, cancel.cy), (r01.cx + 60, r01.y + r01.h)])
    d.text(cancel.cx, r(3.4) + 26, "(push MISSION_CANCELLED: NV theo dõi hủy", size=11)
    d.text(cancel.cx, r(3.4) + 46, "hoặc người thân tự xử lý)", size=11)
    d.w([(cancel.cx, r(3.4) + 12), (cancel.cx, cancel.y + cancel.h)])
    d.text(r02.cx, r(0) + 6, "(push MISSION_ASSIGNED → R02)", size=11)
    d.w([(r02.cx, r(0) + 12), r02.top()])
    d.text(done.cx, r(2) + 30, "→ sự cố CLOSED RESCUED, về Rảnh", size=11)
    d.text(c[0], r(6) + 62, "Chuông góc trên → F20 Thông báo · F03: đổi mật khẩu, đăng xuất (tự chuyển Bận) → E01", anchor="start")
    return d.save()


def flow_cms_1():
    d = F("flow_cms_1", 1300, 560, fs=13)
    r = lambda i: 50 + i * 60
    c = [20, 300, 640, 930]
    W = 230
    c01 = d.box(c[0], r(3), S("C01"), w=200)
    qmk = d.pop(c[0], r(4.5), "Quên mật khẩu", w=200)
    d.w([c01.bottom(), (c01.cx, qmk.y)])
    lane(d, c[1] - 12, r(0) - 34, W + 24, r(6) + 50 - (r(0) - 34), "Nhân viên theo dõi")
    c04 = d.box(c[1], r(0), S("C04"), w=W)
    c06 = d.box(c[1], r(2), S("C06"), w=W)
    c08 = d.box(c[1], r(4), S("C08"), w=W)
    c03 = d.box(c[1], r(6), S("C03"), w=W)
    d.trunk(c01.right(), c[1] - 40, [c04, c06, c08, c03])
    d.text(c[1] - 46, c01.y - 8, "MONITOR", anchor="end", size=11)
    c05 = d.box(c[2], r(0), S("C05"), w=W)
    d.w([c04.right(), c05.left()], label="chạm dòng")
    tao = d.pop(c[2], r(1) - 2, "Tạo sự cố (ghi chú)", w=W)
    d.w([c05.bottom(), tao.top()])
    c07 = d.box(c[2], r(2), S("C07"), w=W, h=r(5) + 40 - r(2))
    d.w([tao.bottom(), c07.top()])
    d.w([c04.right(14), (c[2] - 30, c04.cy + 14), (c[2] - 30, c07.y + 14), (c07.x, c07.y + 14)])
    d.text(c[2] - 34, r(1) + 8, "Xử lý", anchor="end", size=11)
    d.w([c06.right(), (c07.x, c06.cy)], label="Mở", label_at=(c[2] - 40, c06.cy + 14))
    d.w([c08.right(), (c07.x, c08.cy)], label="chỉ đọc")
    alert = d.pop(c[2], r(6) - 2, "Thông báo nổi + âm báo", w=W)
    d.w([alert.top(), c07.bottom()])
    d.text(alert.cx, r(7) + 16, "(socket incident.new, mọi màn CMS)", size=11)
    acts = ["Xử lý (NEW → IN_PROGRESS)", "Điều NV hiện trường (Rảnh)", "Ghi nhận gọi xe bên ngoài",
            "Đóng — không cần xử lý", "Hủy nhiệm vụ (lý do)", "Xem camera trực tiếp"]
    pops = [d.pop(c[3], r(2) + i * 46 - 2, t, w=W + 120, h=36) for i, t in enumerate(acts)]
    d.trunk(c07.right(), c[3] - 25, pops)
    d.text(c[3] + 175, r(1) + 30, "không phải chờ người thân trả lời", size=11)
    d.text(c03.cx, r(7) + 30, "Đổi mật khẩu · Đăng xuất → C01")
    d.w([(c03.cx, r(7) + 16), c03.bottom()], arrow=False)
    return d.save()


def flow_cms_2():
    d = F("flow_cms_2", 1200, 640, fs=13)
    r = lambda i: 60 + i * 72
    c = [20, 290, 600, 900]
    W = 250
    c01 = d.box(c[0], r(2.2), S("C01"), w=200)
    c02 = d.box(c[0], r(3.6), S("C02"), w=200)
    d.w([c01.bottom(), c02.top()], label="ADMIN")
    d.text(c01.cx, r(2.2) - 26, "MONITOR → C04 (Hình C-1)", size=11)
    d.w([(c01.cx, r(2.2) - 20), c01.top()], arrow=False)
    d.text(c02.cx, r(4.6) + 6, "lần đầu: QR + secret", size=11)
    lane(d, c[1] - 12, r(0) - 40, 900, r(7) + 46 - (r(0) - 40), "Admin")
    c09 = d.box(c[1], r(0), S("C09"), w=W)
    c10 = d.box(c[1], r(1), S("C10"), w=W)
    c11 = d.box(c[1], r(2), S("C11"), w=W)
    c12 = d.cont(c[1], r(3) - 14, W, None, S("C12"), ["Vòng tay", "Camera (chỉ xem)"])
    c13 = d.cont(c[1], r(4.2) - 14, W, None, S("C13"), ["Chưa phân công", "Đã phân công"])
    c14 = d.box(c[1], r(5.4), S("C14"), w=W)
    c03 = d.box(c[1], r(6.6), S("C03"), w=W)
    d.trunk(c02.right(), c[1] - 40, [c09, c10, c11, c12, c13, c14, c03])

    def act(cn, dy, txt, x=c[2], w=W + 30):
        p = d.pop(x, cn.cy + dy - 16, txt, w=w, h=32)
        d.w([(cn.x + cn.w, p.cy), p.left()])
        return p
    a = act(c09, -19, "Khóa / mở khóa (lý do)")
    a = act(c09, 19, "Đặt lại mật khẩu")
    b = d.pop(c[3] + 10, a.y, "Mật khẩu tạm (hiện 1 lần)", w=240, h=32); d.w([a.right(), b.left()])
    a = act(c10, 0, "Thêm nhân viên (vai trò)")
    b = d.pop(c[3] + 10, a.y, "Mật khẩu tạm (hiện 1 lần)", w=240, h=32); d.w([a.right(), b.left()])
    act(c11, 0, "Thêm / sửa gói, đang bán")
    act(c12, -19, "Nhập vòng tay (mã, model)")
    act(c12, 19, "Đánh dấu hỏng / thu hồi")
    a = act(c13, 0, "Giao cho… (chọn NV theo dõi)")
    d.text(a.cx, a.cy + 32, "(sự cố đang mở chuyển theo NV mới)", size=11)
    act(c14, 0, "Xuất CSV")
    act(c03, 0, "Đổi mật khẩu · Đăng xuất")
    return d.save()


FLOWS = [
    (flow_elder, "Hình E – Screen flow Chế độ NCT (E01–E04)"),
    (flow_family_1, "Hình F-1 – Screen flow Chế độ người thân: đăng nhập, tài khoản, hồ sơ NCT, gắn máy, hồ sơ y tế, camera, vòng tay (F01–F14)"),
    (flow_family_2, "Hình F-2 – Screen flow Chế độ người thân: gói & thanh toán, sự cố & phản hồi, thông báo (F15–F20)"),
    (flow_responder, "Hình R – Screen flow Chế độ nhân viên hiện trường (R01–R03)"),
    (flow_cms_1, "Hình C-1 – Screen flow Web CMS: Nhân viên theo dõi (C01, C03–C08)"),
    (flow_cms_2, "Hình C-2 – Screen flow Web CMS: Admin (C01–C03, C09–C14)"),
]

if __name__ == "__main__":
    for fn, cap in FLOWS: print(fn())
    print("\n".join(B.PROBLEMS) or "OK — không lỗi bố cục")
