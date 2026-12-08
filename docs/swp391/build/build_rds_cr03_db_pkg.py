"""CR-03 v2.1: RDS §3.1 Database Design + §3.2 Code Packages theo LLD v2.1 (14 collection, backend Express chia lớp).
Vẽ diagrams/erd_cr03_*.png, pkg_cr03_*.png rồi thay toàn bộ phần 3.x trong out/ElderCare2_RDS_Document.docx
(từ sau "a. Database Schema" tới trước "II. Requirement Specifications"; giữ các tiêu đề).
Chạy: python -I -X utf8 build_rds_cr03_db_pkg.py"""
import os, sys, re, random, shutil, zipfile
sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/build")
from html import escape
from PIL import Image
import build_db_pkg as P   # chỉ dùng helper vẽ (new_canvas, rel, hzh, pkg, frame, dep, top, crop_save)

ROOT = P.ROOT
DOCX = ROOT + "/out/ElderCare2_RDS_Document.docx"
BACKUP = ROOT + "/out/ElderCare2_RDS_Document_before-db-pkg-v2.1.docx"

# ---------------------------------------------------------------- dữ liệu (LLD v2.1 §1)
S, E, I, B, D, O, OID = "String", "String(enum)", "Int32", "Boolean", "Date", "Object", "ObjectId"
G1, G2, G3 = "Tài khoản, NCT & thiết bị", "Gói & thanh toán", "Sự cố, cứu hộ & thông báo"
COLL = {
 "users": (G1, "auth, admin", "Tài khoản mọi vai trò (FAMILY, MONITOR, RESPONDER, ADMIN): SĐT đăng nhập, mật khẩu băm argon2id, trạng thái khóa, tokenVersion để thu hồi phiên, TOTP (Admin), Rảnh / Bận (nhân viên hiện trường), FCM token.", [
   ("phone", "String(10)", "nn"), ("passwordHash", S, "nn"), ("role", E, "nn"), ("status", E, "nn"), ("lockReason", S, "col"),
   ("tokenVersion", I, "nn"), ("mustChangePassword", B, "nn"), ("failedLogins", I, "nn"), ("lockedUntil", D, "col"),
   ("totpSecret", S, "col"), ("totpEnabled", B, "col"), ("availability", E, "col"), ("fcmTokens", "[String]", "nn"),
   ("termsAcceptedAt", D, "col"), ("termsVersion", S, "col")]),
 "profiles": (G1, "auth", "Hồ sơ cá nhân, 1–1 với tài khoản (ERD: User Has Profile).", [
   ("userId", OID, "fk", "users"), ("fullName", "String(100)", "nn"), ("dob", D, "col")]),
 "elders": (G1, "elders, device", "Hồ sơ NCT: thông tin, địa chỉ dùng cho cứu hộ, người thân quản lý (familyId), nhân viên theo dõi được giao (assignedTo), mã QR gắn máy và máy NCT đã gắn (device).", [
   ("fullName", "String(100)", "nn"), ("dob", D, "nn"), ("gender", E, "col"), ("address", "String(300)", "nn"),
   ("phone", "String(10)", "col"), ("note", S, "col"), ("familyId", OID, "fk", "users"), ("assignedTo", OID, "fknull", "users"),
   ("pairCodeHash", S, "col"), ("pairCodeExpiresAt", D, "col"), ("device", O, "col"), ("status", E, "nn"), ("deletedAt", D, "col")]),
 "medical_records": (G1, "medicalRecords", "Hồ sơ y tế, nhiều bản ghi / NCT; nội dung mã hóa AES-256-GCM, tệp đính kèm trên Cloudinary.", [
   ("elderId", OID, "fk", "elders"), ("type", E, "nn"), ("medicalHistory", S, "nn"), ("recordDate", D, "nn"), ("file", O, "col"),
   ("createdBy", OID, "fk", "users")]),
 "cameras": (G1, "cameras", "Camera IP của NCT: địa chỉ RTSP mã hóa, bật giám sát, trạng thái ONLINE / OFFLINE do dịch vụ AI báo.", [
   ("elderId", OID, "fk", "elders"), ("name", "String(50)", "nn"), ("roomLocation", "String(50)", "nn"), ("rtspUrl", S, "nn"),
   ("enabled", B, "nn"), ("status", E, "nn"), ("statusChangedAt", D, "col"), ("lastSeenAt", D, "col")]),
 "wearables": (G1, "wearables", "Kho vòng tay: mã vòng (= tên quảng bá BLE), trạng thái IN_STOCK / ASSIGNED / BROKEN, NCT đang đeo, pin, lần cuối có dữ liệu.", [
   ("code", "String(20)", "nn"), ("model", S, "nn"), ("status", E, "nn"), ("elderId", OID, "fknull", "elders"), ("battery", I, "col"),
   ("worn", B, "col"), ("lastSeenAt", D, "col"), ("offlineNotified", B, "nn"), ("lowBatteryNotifiedAt", D, "col")]),
 "heart_rate_readings": (G1, "heartRate", "Nhịp tim và SpO2 tham khảo (CR-05) theo thời gian (collection time-series, tự xóa sau 30 ngày — CFG-08); chỉ lưu bản ghi đang đeo.", [
   ("time", D, "nn"), ("meta.elderId", OID, "fk", "elders"), ("meta.wearableId", OID, "fk", "wearables"), ("bpm", I, "nn"), ("spo2", I, "col")]),
 "service_packages": (G2, "billing", "Gói dịch vụ do Admin định nghĩa: loại BASIC / ADVANCED, thời hạn, giá, đang bán.", [
   ("name", "String(50)", "nn"), ("tier", E, "nn"), ("durationDays", I, "nn"), ("price", I, "nn"), ("description", S, "col"), ("active", B, "nn")]),
 "subscriptions": (G2, "billing", "Đăng ký gói của NCT; chép loại, thời hạn, số tiền từ gói lúc mua; ngày bắt đầu / kết thúc đặt khi ACTIVE; thời điểm đồng ý điều khoản và cho xem camera.", [
   ("elderId", OID, "fk", "elders"), ("packageId", OID, "fk", "service_packages"), ("purchasedBy", OID, "fk", "users"),
   ("tier", E, "nn"), ("durationDays", I, "nn"), ("amount", I, "nn"), ("status", E, "nn"), ("startDate", D, "col"),
   ("endDate", D, "col"), ("consent", O, "nn")]),
 "payments": (G2, "billing", "Đơn thanh toán VNPay / MoMo, 1–1 với đăng ký: mã đơn, số tiền, trạng thái PENDING / PAID / FAILED, mã giao dịch cổng, nhật ký IPN.", [
   ("subscriptionId", OID, "fk", "subscriptions"), ("elderId", OID, "fk", "elders"), ("userId", OID, "fk", "users"),
   ("provider", E, "nn"), ("orderId", "String(20)", "nn"), ("amount", I, "nn"), ("status", E, "nn"), ("gatewayTxnId", S, "col"),
   ("paidAt", D, "col"), ("ipnLog", "[Object]", "col")]),
 "incidents": (G3, "incidents", "Sự cố của NCT từ camera, nhịp tim, SOS, ngã vòng tay hoặc nhân viên tạo; gộp nhiều phát hiện; trạng thái NEW / IN_PROGRESS / CLOSED, kết quả, phản hồi người thân, vị trí, chuỗi nhịp tim, gọi xe ngoài, dòng thời gian thao tác.", [
   ("elderId", OID, "fk", "elders"), ("source", E, "nn"), ("sources", "[Object]", "nn"), ("status", E, "nn"), ("result", E, "col"),
   ("familyResponse", E, "col"), ("familyRespondedAt", D, "col"), ("handledBy", OID, "fknull", "users"), ("location", O, "col"),
   ("heartRateSeries", "[Object]", "col"), ("externalCall", O, "col"), ("note", S, "col"), ("timeline", "[Object]", "nn"),
   ("startedAt", D, "col"), ("closedAt", D, "col")]),
 "media": (G3, "incidents", "Ảnh / clip của sự cố camera trên Cloudinary (authenticated), trạng thái tải UPLOADING / READY / FAILED.", [
   ("incidentId", OID, "fk", "incidents"), ("elderId", OID, "fk", "elders"), ("type", E, "nn"), ("status", E, "nn"),
   ("publicId", S, "col"), ("capturedAt", D, "nn")]),
 "rescue_missions": (G3, "missions", "Nhiệm vụ cứu hộ giao cho nhân viên hiện trường: ASSIGNED → HANDLING → COMPLETED hoặc CANCELLED (bởi nhân viên theo dõi / người thân), mốc giờ, lý do hủy.", [
   ("incidentId", OID, "fk", "incidents"), ("elderId", OID, "fk", "elders"), ("responderId", OID, "fk", "users"),
   ("assignedBy", OID, "fk", "users"), ("status", E, "nn"), ("assignedAt", D, "col"), ("handlingAt", D, "col"),
   ("completedAt", D, "col"), ("cancelledAt", D, "col"), ("cancelledBy", E, "col"), ("cancelReason", S, "col"), ("note", S, "col")]),
 "notifications": (G3, "notifications", "Thông báo đã gửi cho người thân / nhân viên hiện trường: loại, mã bản ghi liên quan, tiêu đề, nội dung không chứa dữ liệu cá nhân, thời điểm đọc.", [
   ("userId", OID, "fk", "users"), ("type", E, "nn"), ("refId", OID, "nn"), ("title", S, "nn"), ("content", S, "nn"), ("readAt", D, "col")]),
}
assert len(COLL) == 14
INDEXES = [
 ("users", "{ phone: 1 }", "{ unique: true }"), ("users", "{ role: 1, status: 1, availability: 1 }", ""),
 ("profiles", "{ userId: 1 }", "{ unique: true }"),
 ("elders", "{ familyId: 1, status: 1 }", ""), ("elders", "{ assignedTo: 1, status: 1 }", ""),
 ("elders", "{ pairCodeHash: 1 }", "{ sparse: true }"), ("elders", '{ "device.keyHash": 1 }', "{ unique: true, sparse: true }"),
 ("medical_records", "{ elderId: 1, type: 1, recordDate: -1 }", ""),
 ("cameras", "{ elderId: 1 }", ""),
 ("wearables", "{ code: 1 }", "{ unique: true }"),
 ("wearables", "{ elderId: 1 }", '{ unique: true, partialFilterExpression: { status: "ASSIGNED" } }'),
 ("heart_rate_readings", '{ "meta.elderId": 1, time: -1 }', ""),
 ("subscriptions", "{ elderId: 1, status: 1, endDate: -1 }", ""),
 ("payments", "{ subscriptionId: 1 }", "{ unique: true }"), ("payments", "{ orderId: 1 }", "{ unique: true }"),
 ("incidents", "{ elderId: 1 }", '{ unique: true, partialFilterExpression: { status: { $in: ["NEW", "IN_PROGRESS"] } } }'),
 ("incidents", "{ handledBy: 1, status: 1 }", ""), ("incidents", "{ elderId: 1, createdAt: -1 }", ""),
 ("incidents", "{ status: 1, createdAt: -1 }", ""),
 ("rescue_missions", "{ responderId: 1 }", '{ unique: true, partialFilterExpression: { status: { $in: ["ASSIGNED", "HANDLING"] } } }'),
 ("rescue_missions", "{ incidentId: 1 }", '{ unique: true, partialFilterExpression: { status: { $in: ["ASSIGNED", "HANDLING"] } } }'),
 ("rescue_missions", "{ responderId: 1, createdAt: -1 }", ""),
 ("notifications", "{ userId: 1, createdAt: -1 }", ""),
]
ENC = {"rtspUrl", "medicalHistory", "totpSecret"}

# ---------------------------------------------------------------- vẽ ERD
RH = 21


def tbl(c, name, x, y, keep=None, w=240):
    fs = [("_id", OID, "pk")] + list(COLL[name][3])
    if keep is not None:
        fs = [f for f in fs if f[0] == "_id" or f[0] in keep]
    t = c.table(x, y, name, [(f[2], f"{f[0]} {f[1]}") for f in fs], w=w, gray=keep is not None)
    t.rows = {f[0]: y + 26 + i * RH + RH / 2 for i, f in enumerate(fs)}
    return t


ry = lambda t, f: t.rows[f]
L = lambda t, f: (t.x, ry(t, f))
R = lambda t, f: (t.x + t.w, ry(t, f))
X = [50, 380, 710]


def erd_1():
    c = P.new_canvas(1000, 1000)
    pr = tbl(c, "profiles", X[0], 40)
    us = tbl(c, "users", X[0], 200)
    el = tbl(c, "elders", X[1], 80)
    mr = tbl(c, "medical_records", X[1], 520)
    cam = tbl(c, "cameras", X[1], 760)
    we = tbl(c, "wearables", X[2], 80)
    hr = tbl(c, "heart_rate_readings", X[2], 380)
    P.rel(c, [(us.x + 60, pr.y + pr.h), (us.x + 60, us.y)], a="one", b="one")
    P.rel(c, [(us.x + us.w, ry(el, "familyId")), L(el, "familyId")])
    P.rel(c, [(us.x + us.w, ry(el, "assignedTo")), L(el, "assignedTo")], a="zone")
    P.rel(c, [(el.x + 60, el.y + el.h), (el.x + 60, mr.y)])
    P.rel(c, [(el.x + el.w - 20, el.y + el.h), (el.x + el.w - 20, 470), (el.x + el.w + 40, 470),
              (el.x + el.w + 40, ry(cam, "elderId")), R(cam, "elderId")])
    P.rel(c, [(el.x + el.w, ry(we, "elderId")), L(we, "elderId")], a="zone", b="zone")
    P.rel(c, [(we.x + 60, we.y + we.h), (we.x + 60, hr.y)])
    P.crop_save(c, "erd_cr03_1_account", 980, 1000)


def erd_2():
    c = P.new_canvas(1000, 720)
    el = tbl(c, "elders", X[0], 80, keep=["fullName", "familyId"])
    sb = tbl(c, "subscriptions", X[1], 80)
    sp = tbl(c, "service_packages", X[2], 80)
    pa = tbl(c, "payments", X[1], 420)
    P.rel(c, [(el.x + el.w, ry(sb, "elderId")), L(sb, "elderId")])
    P.rel(c, [(sp.x, ry(sb, "packageId")), R(sb, "packageId")])
    P.rel(c, [(sb.x + 80, sb.y + sb.h), (sb.x + 80, pa.y)], a="one", b="one")
    P.crop_save(c, "erd_cr03_2_billing", 980, 700)


def erd_3():
    c = P.new_canvas(1000, 720)
    el = tbl(c, "elders", X[0], 80, keep=["fullName", "familyId"])
    us = tbl(c, "users", X[0], 250, keep=["phone", "role", "status", "availability"])
    no = tbl(c, "notifications", X[0], 470)
    inc = tbl(c, "incidents", X[1], 80)
    me = tbl(c, "media", X[2], 80)
    rm = tbl(c, "rescue_missions", X[2], 320)
    P.rel(c, [(el.x + el.w, ry(inc, "elderId")), L(inc, "elderId")])
    P.rel(c, [(us.x + us.w, ry(inc, "handledBy")), L(inc, "handledBy")], a="zone")
    P.rel(c, [(us.x + 60, us.y + us.h), (us.x + 60, no.y)])
    P.rel(c, [R(us, "availability"), (us.x + us.w + 40, ry(us, "availability")), (us.x + us.w + 40, 500), (rm.x - 30, 500),
              (rm.x - 30, ry(rm, "responderId")), L(rm, "responderId")])
    P.rel(c, [(inc.x + inc.w, ry(me, "incidentId")), L(me, "incidentId")])
    P.rel(c, [(inc.x + inc.w, ry(rm, "incidentId")), L(rm, "incidentId")])
    P.crop_save(c, "erd_cr03_3_incident", 980, 700)


# ---------------------------------------------------------------- vẽ package
def pkg_system():
    c = P.new_canvas(1220, 740)
    pk, dep, top = P.pkg, P.dep, P.top
    band = pk(c, 20, 200, "eldercare_band")
    P.frame(c, 220, 10, 690, 320, "mobile_app (Flutter, 1 APK)")
    eld = pk(c, 240, 60, "elder_mode")
    fam = pk(c, 470, 60, "family_mode")
    res = pk(c, 700, 60, "responder_mode")
    bg = pk(c, 240, 200, "background")
    sh = pk(c, 470, 200, "shared")
    cms = pk(c, 1000, 60, "cms_web")
    fcm = pk(c, 20, 430, "fcm")
    be = pk(c, 470, 430, "backend", w=200)
    ai = pk(c, 760, 430, "ai_service")
    mtx = pk(c, 1000, 430, "mediamtx")
    db = pk(c, 250, 600, "mongo_db")
    cl = pk(c, 470, 600, "cloudinary")
    pay = pk(c, 690, 600, "vnpay_momo")
    cam = pk(c, 1000, 600, "ip_camera")
    dep(c, [(bg.x, bg.cy), (band.x + band.w, bg.cy)])
    dep(c, [(bg.x + bg.w, bg.cy), (sh.x, bg.cy)])
    dep(c, [(300, eld.y + eld.h), top(bg, 300)])
    dep(c, [(380, eld.y + eld.h), (380, 175), (530, 175), top(sh, 530)])
    dep(c, [(590, fam.y + fam.h), top(sh, 590)])
    dep(c, [(780, res.y + res.h), (780, 175), (620, 175), top(sh, 620)])
    dep(c, [(555, sh.y + sh.h), top(be, 555)])
    dep(c, [(490, sh.y + sh.h), (490, 380), (105, 380), top(fcm, 105)])
    dep(c, [(1020, cms.y + cms.h), (1020, 380), (620, 380), top(be, 620)])
    dep(c, [(1160, cms.y + cms.h), top(mtx, 1160)])
    dep(c, [(1060, mtx.y - 20), (1060, 400), (640, 400), top(be, 640)])
    dep(c, [(ai.x, ai.cy), (be.x + be.w, ai.cy)])
    dep(c, [(845, ai.y + ai.h), (845, 560), (1060, 560), top(cam, 1060)])
    dep(c, [(1120, mtx.y + mtx.h), top(cam, 1120)])
    dep(c, [(be.x, be.cy), (fcm.x + fcm.w, be.cy)])
    dep(c, [(480, be.y + be.h), (480, 560), (335, 560), top(db, 335)])
    dep(c, [(555, be.y + be.h), top(cl, 555)])
    dep(c, [(650, be.y + be.h), (650, 560), (775, 560), top(pay, 775)])
    P.crop_save(c, "pkg_cr03_1_system", 1200, 700)


def pkg_backend():
    c = P.new_canvas(1330, 740)
    pk, dep, top = P.pkg, P.dep, P.top
    ro = pk(c, 420, 20, "routes")
    ap = pk(c, 700, 20, "app.js")
    co = pk(c, 420, 170, "controllers")
    jb = pk(c, 80, 170, "jobs")
    sv = pk(c, 420, 320, "services")
    so = pk(c, 700, 170, "socket")
    ut = pk(c, 700, 320, "utils")
    mo = pk(c, 420, 470, "models")
    cf = pk(c, 80, 470, "config")
    db = pk(c, 420, 620, "mongo_db")
    ext = [pk(c, x, 620, n, w=150) for x, n in zip([640, 820, 1000, 1170], ["fcm", "cloudinary", "vnpay_momo", "mediamtx"])]
    dep(c, [(ap.x, ap.cy), (ro.x + ro.w, ap.cy)])
    dep(c, [(ro.cx, ro.y + ro.h), top(co, ro.cx)])
    dep(c, [(co.cx, co.y + co.h), top(sv, co.cx)])
    dep(c, [(sv.cx, sv.y + sv.h), top(mo, sv.cx)])
    dep(c, [(mo.cx, mo.y + mo.h), top(db, mo.cx)])
    dep(c, [(sv.x + sv.w, sv.cy - 15), (650, sv.cy - 15), (650, so.cy), (so.x, so.cy)])
    dep(c, [(sv.x + sv.w, sv.cy + 15), (ut.x, sv.cy + 15)])
    dep(c, [(jb.cx, jb.y + jb.h), (jb.cx, sv.cy), (sv.x, sv.cy)])
    for e in ext:
        dep(c, [(ut.cx, ut.y + ut.h), (ut.cx, 570), (e.cx, 570), top(e, e.cx)])
    c.text(cf.cx, cf.y + cf.h + 22, "(env, db, constants CFG-01..15, swagger — dùng chung)", 11, italic=True)
    P.crop_save(c, "pkg_cr03_2_backend", 1330, 725)


# ---------------------------------------------------------------- nội dung tài liệu
FIG_ERD = [("erd_cr03_1_account", "Hình: ERD nhóm 1 – " + G1 + " (users, profiles, elders, medical_records, cameras, wearables, heart_rate_readings)"),
           ("erd_cr03_2_billing", "Hình: ERD nhóm 2 – " + G2 + " (service_packages, subscriptions, payments)"),
           ("erd_cr03_3_incident", "Hình: ERD nhóm 3 – " + G3 + " (incidents, media, rescue_missions, notifications)")]
FIG_PKG = [("pkg_cr03_1_system", "Hình: Package diagram tổng thể hệ thống ElderCare — mũi tên nét đứt = phụ thuộc (gọi / dùng); app và CMS phát luồng HLS từ mediamtx"),
           ("pkg_cr03_2_backend", "Hình: Package diagram backend Express (backend/src) — gọi một chiều routes → controllers → services → models; app.js gắn routes, rate limit và hàm xử lý lỗi")]
DB_INTRO = ("CSDL vận hành là MongoDB 8 (chạy trên MongoDB Atlas M0, replica set có sẵn để dùng transaction), gồm 14 collection; mỗi \"table\" trong tài liệu này "
            "là một collection. Sơ đồ tách 3 hình theo nhóm nghiệp vụ; collection thuộc nhóm khác vẽ thu gọn (đầu bảng màu xám, chỉ "
            "khóa và vài trường) để nối quan hệ. ERD khái niệm của nhóm ở mục 2.5; các chỗ đã chuẩn hóa so với ERD khái niệm ghi ở LLD §1.1 (E-1..E-8).")
DB_LEGEND = [
    "Ký hiệu: chìa khóa vàng = khóa chính _id; thoi đỏ đặc = khóa ngoại (ObjectId tham chiếu) bắt buộc; thoi đỏ rỗng = khóa ngoại "
    "tùy chọn; thoi xanh đặc = trường bắt buộc; thoi rỗng = trường tùy chọn.",
    "Quan hệ chân chim nét đứt: hai vạch = đúng một; vòng tròn + vạch = 0..1; vòng tròn + chân chim = 0..nhiều. Chỉ vẽ quan hệ chính; "
    "các khóa chép lại để lọc nhanh (medical_records.createdBy, heart_rate_readings.meta.elderId, subscriptions.purchasedBy, "
    "payments.elderId / userId, media.elderId, rescue_missions.elderId / assignedBy) có dấu khóa ngoại nhưng không vẽ đường; "
    "notifications.refId trỏ nhiều loại bản ghi nên không là khóa ngoại.",
    "Kiểu dữ liệu theo Mongoose: ObjectId; String(n) = chuỗi tối đa n ký tự; String(enum) = mã trạng thái viết hoa; Int32; Boolean; "
    "Date (UTC); Object = tài liệu con; [ ] = mảng.",
    "Mọi collection có thêm createdAt, updatedAt (Mongoose timestamps), trừ heart_rate_readings — không vẽ trong sơ đồ. Trường "
    "rtspUrl, medicalHistory, totpSecret được mã hóa AES-256-GCM trước khi lưu.",
]
SQL_INTRO = ("Lệnh khởi tạo tương đương DDL viết bằng MongoDB shell (mongosh); backend khai báo cùng các chỉ mục này trong schema "
             "Mongoose (schema.index(...)). Các unique index một phần là ràng buộc ở DB thay cho kiểm tra trong code: một sự cố mở / NCT, "
             "một nhiệm vụ đang chạy / nhân viên hiện trường và / sự cố, một vòng tay / NCT.")
PKG_INTRO = ("Hệ thống gồm một app Flutter (1 APK, ba chế độ NCT / người thân / nhân viên hiện trường), Web CMS React cho 2 vai trò, "
             "backend Express 5 + JavaScript chia theo lớp (HLD ADR-19), dịch vụ AI Python và MediaMTX, triển khai bằng Docker Compose. "
             "Hình 1 là tổng thể hệ thống, hình 2 là cấu trúc backend; chi tiết từng package ở bảng Package descriptions.")
PKG_ROWS = [("Tổng thể hệ thống", [
    ("mobile_app", "App ElderCare (Flutter, Android, apps/mobile, 1 APK): chọn chế độ khi mở theo khóa thiết bị (máy NCT) hoặc vai trò của phiên đăng nhập."),
    ("elder_mode", "Chế độ NCT (E01–E04): quét QR gắn máy, kiểm tra quyền, nút SOS, trạng thái trợ giúp có giọng nói."),
    ("family_mode", "Chế độ người thân (F04–F19): hồ sơ NCT, gắn máy, hồ sơ y tế, camera, vòng tay, nhịp tim, gói & thanh toán, sự cố & phản hồi."),
    ("responder_mode", "Chế độ nhân viên hiện trường (R01–R03): Rảnh / Bận, nhiệm vụ, cập nhật Bắt đầu xử lý → Hoàn tất, lịch sử."),
    ("background", "Dịch vụ nền máy NCT (flutter_foreground_task): kết nối BLE vòng tay, gửi nhịp tim theo lô, đệm khi mất mạng."),
    ("shared", "Dùng chung: api_client (Dio, gắn token / khóa thiết bị, đổi mã lỗi thành câu hiển thị), push (FCM), session (secure storage), màn F01–F03, F20."),
    ("cms_web", "Web CMS (React + Vite + Ant Design) cho nhân viên theo dõi và Admin; realtime qua Socket.IO namespace /cms."),
    ("backend", "Express 5 + JavaScript, Mongoose 8: REST cổng 3000 (qua Funnel), /internal cổng 3001 chỉ trong mạng Docker, Socket.IO, Swagger /api/docs, deviceMonitor 60 s."),
    ("ai_service", "Python 3.12 + YOLO26-pose + OpenCV: đọc RTSP, phát hiện ngã, gửi ảnh + clip, báo trạng thái camera qua /internal."),
    ("mediamtx", "MediaMTX: chuyển RTSP → HLS cho xem trực tiếp (path cam_<id> do backend khai), hỏi backend live-auth mỗi lần mở luồng."),
    ("eldercare_band", "Firmware vòng tay (nRF52840 + MAX30102, firmware/band): BLE GATT nhịp tim, pin, trạng thái đeo, mã vòng."),
    ("mongo_db", "MongoDB 8 trên MongoDB Atlas M0, 14 collection (mục 3.1)."),
    ("cloudinary", "Lưu ảnh / clip sự cố và tệp hồ sơ y tế (authenticated, URL có chữ ký 1 giờ)."),
    ("fcm", "Firebase Cloud Messaging: push tới app người thân, nhân viên hiện trường, máy NCT."),
    ("vnpay_momo", "Cổng thanh toán (sandbox): tạo giao dịch, IPN server-to-server."),
    ("ip_camera", "Camera IP tại nhà NCT, cung cấp luồng RTSP.")]),
  ("Backend (backend/src)", [
    ("routes", "16 file x.routes.js: chỉ nối đường dẫn → controller; route có tệp gắn fileUpload (multer, utils/media.js)."),
    ("app.js", "Tạo Express app: rate limit (express-rate-limit), gắn 16 file routes, hàm xử lý lỗi duy nhất đổi AppError thành envelope lỗi chuẩn."),
    ("controllers", "x.controller.js: dòng đầu kiểm đăng nhập (authService.checkLogin, deviceService.checkDevice), gọi service, trả { data }; không gọi model."),
    ("services", "x.service.js theo nhóm nghiệp vụ (auth, elders, device, medicalRecords, cameras, wearables, heartRate, billing, incidents, missions, notifications, admin): kiểm dữ liệu (check.throwIfInvalid) và vai trò (throw AppError), nghiệp vụ, transaction."),
    ("models", "14 model Mongoose (User, Profile, Elder, MedicalRecord, Camera, Wearable, HeartRateReading, ServicePackage, Subscription, Payment, Incident, Media, RescueMission, Notification)."),
    ("socket", "socket/index.js: namespace /cms, room user:<id> / monitors, emitIncidentNew / emitIncidentUpdated / emitElderUpdated."),
    ("jobs", "jobs/deviceMonitor.js: setInterval 60 s — việc định kỳ duy nhất."),
    ("utils", "enums, errors (AppError), validators (luật V-xxx), crypto, access (canAccessElder / Incident / Mission), push (FCM), media (Cloudinary, multer), mediamtx, payment/vnpay, payment/momo."),
    ("config", "env, db, constants (CFG-01..15), swagger — dùng chung mọi lớp.")])]
NAMING = [
    "Backend chia theo lớp (HLD ADR-19): routes/ controllers/ services/ models/; tên file theo nhóm nghiệp vụ "
    "(x.routes.js, x.controller.js, x.service.js, Model.model.js); gọi một chiều route → controller → service → model; kiểm token, "
    "dữ liệu, vai trò nằm trong service (không có thư mục kiểm riêng).",
    "Service nhóm A cần ghi collection của nhóm B thì gọi hàm service B; lỗi nghiệp vụ throw new AppError(code), hàm xử lý lỗi cuối "
    "app.js trả envelope lỗi chuẩn; Swagger tự sinh ở /api/docs.",
    "Collection đặt tên snake_case số nhiều tiếng Anh; trường camelCase; khóa _id: ObjectId, tham chiếu <thucThe>Id; giá trị enum "
    "là mã tiếng Anh viết hoa (NEW, IN_PROGRESS, PAID…) khai một lần ở utils/enums.js.",
    "App ở apps/mobile (1 APK): lib/elder_mode, lib/family_mode, lib/responder_mode, lib/shared, dịch vụ nền trong elder_mode/background; "
    "định dạng dart format + flutter_lints.",
    "CMS ở cms/ (React + Vite + Ant Design); dịch vụ AI ở ai/ (Python); firmware vòng tay ở firmware/band/; docker-compose "
    "(backend, ai, mediamtx; CSDL ở MongoDB Atlas) ở deploy/.",
]


def idx_text(name):
    out = []
    for c, k, o in INDEXES:
        if c != name: continue
        tags = [t for t, s in (("unique", "unique"), ("một phần", "partialFilterExpression"), ("sparse", "sparse")) if s in o]
        out.append(k.strip("{} ").replace(": 1", "").replace(": -1", " desc").replace('"', "") + (f" ({', '.join(tags)})" if tags else ""))
    if name == "heart_rate_readings":
        out.append("time-series (timeField time, metaField meta), TTL 30 ngày")
    return "; ".join(out) if out else "chỉ _id"


def table_items():
    groups = []
    for gi, g in enumerate((G1, G2, G3), 1):
        items = []
        for n, (gg, mod, desc, fs) in COLL.items():
            if gg != g: continue
            fks = [f"{f[0]} (→ {f[3]})" + ("" if f[2] == "fk" else ", tùy chọn") for f in fs if f[2] in ("fk", "fknull")]
            items.append((n, [f"{desc} Nhóm service: {mod}.",
                              "- Fields: " + ", ".join(f[0] + (" (mã hóa)" if f[0] in ENC else "") for f in fs),
                              "- Primary keys: _id",
                              "- Foreign keys: " + ("; ".join(fks) if fks else "không có"),
                              "- Indexes: " + idx_text(n)]))
        groups.append((f"Nhóm {gi} – {g}", items))
    return groups


def sql_lines():
    out = ['// Collection time-series cho nhịp tim (CFG-08 = 30 ngày)',
           'db.createCollection("heart_rate_readings", { timeseries: { timeField: "time", metaField: "meta",',
           '  granularity: "seconds" }, expireAfterSeconds: 2592000 })', ""]
    for g in (G1, G2, G3):
        out.append(f"// {g}")
        for c, k, o in INDEXES:
            if COLL[c][0] == g:
                out.append(f"db.{c}.createIndex({k}" + (f", {o})" if o else ")"))
        out.append("")
    out += ["// Ví dụ truy vấn Mongoose dùng các chỉ mục trên",
            "User.findOneAndUpdate({ _id: responderId, role: 'RESPONDER', availability: 'AVAILABLE', status: 'ACTIVE' },",
            "  { $set: { availability: 'BUSY' } }, { session })  // điều người: người trước thắng",
            "Payment.updateOne({ orderId, status: 'PENDING' }, { $set: { status: 'PAID', paidAt: new Date(), gatewayTxnId } },",
            "  { session })  // IPN idempotent: modifiedCount = 1 mới kích hoạt gói",
            "Incident.create({ elderId, source, status: 'NEW', ... })  // trùng khóa (đã có sự cố mở) → gộp vào sự cố cũ"]
    return out


# ---------------------------------------------------------------- ghép docx
def text_of(b): return "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", b))
T = r'(<w:t xml:space="preserve">)[^<]*(</w:t>)'


def splice():
    if not os.path.exists(BACKUP): shutil.copyfile(DOCX, BACKUP)  # chạy lại: luôn ghép từ bản trước 3.x
    zin = zipfile.ZipFile(BACKUP)
    files = {n: zin.read(n) for n in zin.namelist()}
    x = files["word/document.xml"].decode("utf8")
    rels = files["word/_rels/document.xml.rels"].decode("utf8")
    used = set(re.findall(r'w14:paraId="([0-9A-F]{8})"', x))
    rnd = random.Random(31)

    def pid(m):
        while True:
            v = "%08X" % rnd.randrange(1, 0x7FFFFFFF)
            if v not in used: used.add(v); return f'w14:paraId="{v}"'
    fresh = lambda s: re.sub(r'w14:paraId="[0-9A-F]{8}"', pid, s)

    def put(xml, *vals):
        vals = list(vals); n = len(re.findall(T, xml)); vals += [""] * (n - len(vals)); it = iter(vals)
        return fresh(re.sub(T, lambda m: m.group(1) + escape(next(it)) + m.group(2), xml))

    blocks = list(re.finditer(r"<w:p[ >].*?</w:p>|<w:p/>|<w:tbl>.*?</w:tbl>", x, flags=re.S))
    bt = [m.group() for m in blocks]
    i0 = next(i for i, b in enumerate(bt) if text_of(b) == "a. Database Schema")
    i1 = next(i for i, b in enumerate(bt) if text_of(b) == "II. Requirement Specifications")
    reg = bt[i0 + 1:i1]
    find = lambda f: next(b for b in reg if f(b))
    p_norm = find(lambda b: text_of(b).startswith("CSDL vận hành"))
    p_bul = find(lambda b: text_of(b).startswith("Ký hiệu:"))
    p_img = find(lambda b: "<w:drawing>" in b)
    p_cap = find(lambda b: text_of(b).startswith("Hình: ERD"))
    h_desc = find(lambda b: text_of(b) == "b. Table Descriptions")
    t_desc = find(lambda b: b.startswith("<w:tbl>") and text_of(b).startswith("NoTable"))
    p_empty = find(lambda b: b.startswith("<w:p") and not text_of(b) and "<w:drawing>" not in b)
    p_bold = find(lambda b: text_of(b) == "SQL Commands")
    p_code = find(lambda b: text_of(b).startswith("// Collection"))
    h_pkg = find(lambda b: text_of(b) == "3.2 Code Packages")
    p_pkgt = find(lambda b: text_of(b) == "Package descriptions")
    t_pkg = find(lambda b: b.startswith("<w:tbl>") and text_of(b).startswith("NoPackage"))
    p_conv = find(lambda b: text_of(b).startswith("Quy ước đặt tên"))
    p_sqli = find(lambda b: text_of(b).startswith("Lệnh khởi tạo"))
    p_pkgi = find(lambda b: text_of(b).startswith("Hệ thống theo kiến trúc"))
    p_nb = find(lambda b: text_of(b).startswith("Backend chia module"))

    old_rids = re.findall(r'r:embed="(rId\d+)"', "".join(reg))
    nid = max(int(v) for v in re.findall(r'Id="rId(\d+)"', rels)) + 1
    docpr = max(int(v) for v in re.findall(r'<wp:docPr id="(\d+)"', x)) + 1

    def image(stem, cap):
        nonlocal nid, docpr, rels
        png = f"{P.DIA}/{stem}.png"
        w, h = Image.open(png).size
        cx = 5760000; cy = int(cx * h / w)
        if cy > 8100000: cy = 8100000; cx = int(cy * w / h)
        rid, media = f"rId{nid}", f"media/cr03_{stem}.png"; nid += 1
        files["word/" + media] = open(png, "rb").read()
        rels = rels.replace("</Relationships>", f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="{media}"/></Relationships>')
        b = re.sub(r'r:embed="rId\d+"', f'r:embed="{rid}"', p_img)
        b = re.sub(r'cx="\d+" cy="\d+"', f'cx="{cx}" cy="{cy}"', b)
        b = re.sub(r'<wp:docPr id="\d+" name="[^"]*"', f'<wp:docPr id="{docpr}" name="cr03_{stem}.png"', b)
        b = re.sub(r'<pic:cNvPr id="0" name="[^"]*"', f'<pic:cNvPr id="0" name="cr03_{stem}.png"', b)
        docpr += 1
        return [fresh(b), put(p_cap, cap)]

    def group_table(tmpl, groups):
        rows = re.findall(r"<w:tr[ >].*?</w:tr>", tmpl, flags=re.S)
        head, r_grp = tmpl[:tmpl.index("<w:tr")], next(r for r in rows if "gridSpan" in r)
        r_item = next(r for r in rows[1:] if "gridSpan" not in r)
        tcs = re.findall(r"<w:tc>.*?</w:tc>", r_item, flags=re.S)
        tr_open = r_item[:r_item.index("<w:tc>")]
        p3 = re.search(r"<w:p[ >].*?</w:p>", tcs[2], flags=re.S).group()
        tc3_open = tcs[2][:tcs[2].index("<w:p")]
        out, k = [rows[0]], 0
        for g, items in groups:
            out.append(put(r_grp, g))
            for name, lines in items:
                k += 1
                lines = lines if isinstance(lines, list) else [lines]
                out.append(tr_open + put(tcs[0], f"{k:02d}") + put(tcs[1], name)
                           + tc3_open + "".join(put(p3, ln) for ln in lines) + "</w:tc></w:tr>")
        return fresh(head + "".join(out) + "</w:tbl>")

    out = [put(p_norm, DB_INTRO)] + [put(p_bul, t) for t in DB_LEGEND]
    for stem, cap in FIG_ERD: out += image(stem, cap)
    out += [h_desc, group_table(t_desc, table_items()), fresh(p_empty), put(p_bold, "SQL Commands"), put(p_sqli, SQL_INTRO)]
    out += [put(p_code, ln) for ln in sql_lines()]
    out += [h_pkg, put(p_pkgi, PKG_INTRO)]
    for stem, cap in FIG_PKG: out += image(stem, cap)
    out += [put(p_pkgt, "Package descriptions"), group_table(t_pkg, [(g, [(n, d) for n, d in it]) for g, it in PKG_ROWS]),
            fresh(p_empty), put(p_conv, "Quy ước đặt tên package / class:")] + [put(p_nb, t) for t in NAMING]

    x = x[:blocks[i0 + 1].start()] + "".join(out) + x[blocks[i1 - 1].end():]
    for rid in old_rids:
        if f'r:embed="{rid}"' in x: continue
        m = re.search(rf'<Relationship Id="{rid}" [^>]*Target="([^"]+)"/>', rels)
        if m:
            rels = rels.replace(m.group(0), "")
            if m.group(1) not in rels: files.pop("word/" + m.group(1), None)
    files["word/document.xml"] = x.encode("utf8")
    files["word/_rels/document.xml.rels"] = rels.encode("utf8")
    with zipfile.ZipFile(DOCX, "w", zipfile.ZIP_DEFLATED) as zo:
        for n in zin.namelist():
            if n in files: zo.writestr(n, files.pop(n))
        for n, v in files.items(): zo.writestr(n, v)
    print("spliced 3.x; removed", len(old_rids), "old images")


if __name__ == "__main__":
    arg = sys.argv[1:] or ["draw", "doc"]
    if "draw" in arg:
        erd_1(); erd_2(); erd_3(); pkg_system(); pkg_backend()
    if "doc" in arg:
        splice()
