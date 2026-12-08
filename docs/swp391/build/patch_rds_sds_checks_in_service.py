"""2026-12-07: chủ dự án bỏ thư mục kiểm tra riêng của backend cho dễ đọc — kiểm token (authService.checkLogin / checkTotpToken /
checkServiceToken, deviceService.checkDevice), dữ liệu (utils/validators.js, check.throwIfInvalid) và vai trò đều nằm trong service,
báo lỗi bằng throw AppError; rate limit + hàm xử lý lỗi duy nhất ở app.js; luồng route → controller → service → model.
Theo LLD §2.1/§2.2/§2.5/§5.1, HLD §7.1/§7.3, techstack (T-02, validate input, RT-18).
Vá tại chỗ document.xml của RDS và SDS (như CR-04, CR-05), thay hình vẽ lại, thêm dòng Record of Changes, footer RDS v2.4, xuất PDF.
Hình vẽ lại trước bằng: build_rds_cr03_db_pkg.pkg_backend() và sds_a_engine.render(MA, only=["auth", "device", "records"]).
Bản trước: out/<tên>_before-checks.docx. Chạy: python -I -X utf8 patch_rds_sds_checks_in_service.py
Cột "cũ" bên dưới là chữ của bản trước nên còn tên hàm / thư mục cũ; script sinh (build_*, sds_cr03_mods_*) đã sửa theo cột "mới"."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from docxpatch import W
import patch_rds_sds_cr05_band as P   # dùng lại swap_images và quy trình zip → PDF

OUT = P.OUT
P.IMAGES = {
    "rds": {"word/media/cr03_pkg_cr03_2_backend.png": "pkg_cr03_2_backend.png"},
    "sds": {"word/media/image7.png": "pkg_cr03_2_backend.png", "word/media/image11.png": "sds_cls_auth.png",
            "word/media/image17.png": "sds_cls_device.png", "word/media/image20.png": "sds_cls_records.png"},
}

# (cũ, mới) — đoạn có ở cả RDS và SDS: package backend, quy ước đặt tên
COMMON = [
    ("— gọi một chiều routes → middlewares → controllers → services → models",
     "— gọi một chiều routes → controllers → services → models; app.js gắn routes, rate limit và hàm xử lý lỗi"),
    ("16 file x.routes.js: khai báo endpoint, gắn middleware, gọi controller.",
     "16 file x.routes.js: chỉ nối đường dẫn → controller; route có tệp gắn fileUpload (multer, utils/media.js)."),
    ("x.controller.js: đọc req, gọi service, trả { data }; không gọi model.",
     "x.controller.js: dòng đầu kiểm đăng nhập (authService.checkLogin, deviceService.checkDevice), gọi service, trả { data }; không gọi model."),
    ("admin): nghiệp vụ, transaction.", "admin): kiểm dữ liệu (check.throwIfInvalid) và vai trò (throw AppError), nghiệp vụ, transaction."),
    ("enums, errors (AppError), crypto,", "enums, errors (AppError), validators (luật V-xxx), crypto,"),
    ("media (Cloudinary), mediamtx,", "media (Cloudinary, multer), mediamtx,"),
    ("routes/ middlewares/ controllers/ services/ models/;", "routes/ controllers/ services/ models/;"),
    ("gọi một chiều route → middleware → controller → service → model.",
     "gọi một chiều route → controller → service → model; kiểm token, dữ liệu, vai trò nằm trong service (không có thư mục kiểm riêng)."),
    ("lỗi nghiệp vụ throw new AppError(code), error.js trả envelope lỗi chuẩn;",
     "lỗi nghiệp vụ throw new AppError(code), hàm xử lý lỗi cuối app.js trả envelope lỗi chuẩn;"),
]
APP_ROW = ("app.js", "Tạo Express app: rate limit (express-rate-limit), gắn 16 file routes, hàm xử lý lỗi duy nhất đổi AppError thành envelope lỗi chuẩn.")

RDS_TEXT = [
    ("Middleware requireUser (JWT + tokenVersion, trạng thái, bắt buộc đổi mật khẩu), requireDevice (khóa thiết bị máy NCT, lưu băm), "
     "requireService (token nội bộ,",
     "Hàm kiểm trong service, controller gọi ở dòng đầu: checkLogin (JWT + tokenVersion, trạng thái, bắt buộc đổi mật khẩu; vai trò do "
     "service kiểm), checkDevice (khóa thiết bị máy NCT, lưu băm), checkServiceToken (token nội bộ,"),
    ("một middleware lỗi chuyển AppError", "một hàm xử lý lỗi cuối app.js chuyển AppError"),
    ("// requireDevice: X-Device-Key → NCT", "// deviceService.checkDevice: X-Device-Key → NCT", None),   # 2 khối code
]

# SDS II. Code Designs — cột quyền của các lớp *Routes ghi như api-spec (vai trò / DEV / SVC); script sinh: sds_cr03_mods_a.py, _b.py
ROUTES = [
    ("#1 · PUB · rate limit 5 / IP / giờ · validate(registerRules) → register.", "#1 · PUB · rate limit 5 / IP / giờ (app.js) → register."),
    ("#2 · PUB · validate(loginRules) → login.", "#2 · PUB → login."),
    ("#3 · Bearer tempToken (purpose = totp) → totpSetup.", "#3 · checkTotpToken (tempToken purpose = totp) → totpSetup."),
    ("#4 · Bearer tempToken · validate(V-TOTP) → totpVerify.", "#4 · checkTotpToken → totpVerify."),
    ("#5 · requireUser() → logout.", "#5 · mọi vai trò → logout."),
    ("#6, #7 · requireUser() → getMe, updateProfile.", "#6, #7 · mọi vai trò → getMe, updateProfile."),
    ("#8 · requireUser() (được gọi cả khi mustChangePassword) → changePassword.",
     "#8 · mọi vai trò (được gọi cả khi mustChangePassword) → changePassword."),
    ("#9 · requireUser('FAMILY', 'RESPONDER') → setPushToken.", "#9 · FAMILY, RESPONDER → setPushToken."),
    ("#10, #11 · requireUser('FAMILY') → list, create.", "#10, #11 · FAMILY → list, create."),
    ("#12 · requireUser('FAMILY', 'MONITOR') → get.", "#12 · FAMILY, MONITOR → get."),
    ("#13, #14 · requireUser('FAMILY') → update, remove.", "#13, #14 · FAMILY → update, remove."),
    ("#51 · requireUser('MONITOR') → listForMonitor.", "#51 · MONITOR → listForMonitor."),
    ("#43 · requireDevice → me.", "#43 · DEV → me."),
    ("#44 · requireDevice → setPushToken.", "#44 · DEV → setPushToken."),
    ("#45 · requireDevice · validate(cause SOS | FALL, mặc định SOS) → sos.", "#45 · DEV → sos (service kiểm cause SOS | FALL, mặc định SOS)."),
    ("#46 · requireDevice · validate(≤ 360 bản ghi; spo2 70–100 hoặc null) → heartRate.",
     "#46 · DEV → heartRate (service kiểm ≤ 360 bản ghi; spo2 70–100 hoặc null)."),
    ("#18 · requireUser('FAMILY', 'MONITOR') → list (?type=).", "#18 · FAMILY, MONITOR → list (?type=)."),
    ("#19 · FAMILY · upload.single('file') · validate → create.", "#19 · FAMILY · fileUpload.single('file') → create (service kiểm V-FILE, dữ liệu)."),
    ("#20 · FAMILY · upload.single('file') → update", "#20 · FAMILY · fileUpload.single('file') → update"),
    ("#22 · requireUser('FAMILY', 'MONITOR') → list.", "#22 · FAMILY, MONITOR → list."),
    ("#23 · FAMILY · validate(V-RTSP, tên 2–50) → create.", "#23 · FAMILY → create (service kiểm V-RTSP, tên 2–50)."),
    ("#26 · requireUser('FAMILY', 'MONITOR') → startLive.", "#26 · FAMILY, MONITOR → startLive."),
    ("#27 · requireUser('FAMILY') → WearablesController.pair.", "#27 · FAMILY → WearablesController.pair."),
    ("#29 · requireUser('FAMILY', 'MONITOR') → HeartRateController.series", "#29 · FAMILY, MONITOR → HeartRateController.series"),
    ("#31 · requireUser('FAMILY') → listPackages.", "#31 · FAMILY → listPackages."),
    ("#33 · FAMILY · validate(acceptTerms, acceptCamera = true) → subscribe.", "#33 · FAMILY → subscribe (service kiểm acceptTerms, acceptCamera = true)."),
    ("#38, #39 · requireUser('FAMILY', 'MONITOR') → list, get.", "#38, #39 · FAMILY, MONITOR → list, get."),
    ("#52 · requireUser('MONITOR') · validate(note bắt buộc) → createManual.", "#52 · MONITOR → createManual (service kiểm note bắt buộc)."),
    ("#47 · requireUser('RESPONDER') → setAvailability.", "#47 · RESPONDER → setAvailability."),
    ("#49 · requireUser('RESPONDER', 'MONITOR') → get.", "#49 · RESPONDER, MONITOR → get."),
    ("#54 · requireUser('MONITOR') → listAvailable.", "#54 · MONITOR → listAvailable."),
    ("#56 · MONITOR · validate(reason 1–500) → cancel.", "#56 · MONITOR → cancel (service kiểm reason 1–500)."),
    ("#40 · requireUser('FAMILY', 'RESPONDER') → list", "#40 · FAMILY, RESPONDER → list"),
    ("#77 · requireService → listCameras.", "#77 · SVC (authService.checkServiceToken) → listCameras."),
    ("#78 · requireService · upload.detectionFiles → detections.", "#78 · SVC · fileUpload.fields([image, clip]) → detections."),
    ("#79 · requireService → setCameraStatus.", "#79 · SVC → setCameraStatus."),
]

# SDS — mô tả nhóm / lớp (chữ trong docx: dấu ` của script đã bỏ)
SDS_TEXT = ROUTES + [
    ("Nhóm cũng cung cấp các middleware dùng chung cho mọi route: requireUser(...roles) (JWT), requireDevice (khóa máy NCT), "
     "requireService (dịch vụ AI) và bộ xử lý lỗi error.js đổi AppError(code) thành envelope lỗi theo SRS §3.6. File: routes/auth.routes.js, "
     "routes/me.routes.js, middlewares/auth.js, middlewares/error.js, controllers/auth.controller.js, services/auth.service.js, utils/crypto.js,",
     "Nhóm cũng cung cấp các hàm kiểm dùng chung, controller gọi ở dòng đầu (không có thư mục kiểm riêng): authService.checkLogin(req) "
     "(JWT → {user, channel}; vai trò do từng service kiểm, sai → FORBIDDEN), authService.checkTotpToken(req) (mã tạm TOTP của Admin), "
     "authService.checkServiceToken(req) (dịch vụ AI); khóa máy NCT do deviceService.checkDevice(req) kiểm (nhóm device). Dữ liệu vào kiểm "
     "ở đầu hàm service bằng check.throwIfInvalid({...}) (utils/validators.js, luật V-xxx). Rate limit và hàm xử lý lỗi duy nhất đổi "
     "AppError(code) thành envelope lỗi theo SRS §3.6 nằm trong app.js. File: routes/auth.routes.js, routes/me.routes.js, app.js, "
     "controllers/auth.controller.js, services/auth.service.js, utils/validators.js, utils/crypto.js,"),
    ("khai báo endpoint #1–#9 (api-spec §2.1), gắn middleware rồi gọi AuthController.",
     "khai báo endpoint #1–#9 (api-spec §2.1), chỉ nối đường dẫn → AuthController. Cột mô tả ghi quyền theo api-spec: controller gọi "
     "authService.checkLogin(req) ở dòng đầu, service kiểm vai trò (sai → FORBIDDEN)."),
    ("Hằng số dùng chung cho error.js và test.", "Hằng số dùng chung cho app.js và test."),
    ("totpSetup(tempToken: string): Promise<{otpauthUrl, qrDataUrl, secret}>", "totpSetup(user: User): Promise<{otpauthUrl, qrDataUrl, secret}>"),
    ("totpVerify(tempToken: string, code: string): Promise<{token, me}>", "totpVerify(user: User, code: string): Promise<{token, me}>"),
    ("controllers/device.controller.js — req.elder do requireDevice gắn.",
     "controllers/device.controller.js — dòng đầu gọi deviceService.checkDevice(req) lấy elder (trừ #42)."),
    ("Xác thực máy NCT (requireDevice, index unique sparse device.keyHash)", "Xác thực máy NCT (deviceService.checkDevice, index unique sparse device.keyHash)"),
    ("routes/medicalRecords.routes.js, middlewares/upload.js, controllers/", "routes/medicalRecords.routes.js, controllers/"),
    ("io.of('/cms').use(kiểm token như requireUser('MONITOR', 'ADMIN'));",
     "io.of('/cms').use(kiểm token giống authService.checkLogin + vai trò MONITOR / ADMIN);"),
    ("Mọi route requireUser('ADMIN').", "Mọi API chỉ cho ADMIN (checkLogin + service kiểm vai trò)."),
    ("routes/admin.routes.js (#59–#76), mọi route requireUser('ADMIN').", "routes/admin.routes.js (#59–#76), mọi API chỉ cho ADMIN."),
]

# phương thức mới thêm cuối bảng của lớp (sau dòng anchor, đánh số tiếp)
NEW_METHODS = {
    "AuthService": ("signToken(user: User, channel: 'APP' | 'CMS'): string", 10, [
        ("checkLogin(req: Request): Promise<{user, channel}>",
         "Controller gọi ở dòng đầu mọi API cần đăng nhập. Đọc Bearer JWT {sub, role, tv, ch} → User.findById(sub); kiểm status = ACTIVE, "
         "tv = tokenVersion. mustChangePassword → chỉ cho PUT /me/password, POST /auth/logout, GET /me. Vai trò do từng service tự kiểm "
         "(FORBIDDEN). Lỗi: AUTH_TOKEN_INVALID, AUTH_LOCKED, PASSWORD_CHANGE_REQUIRED."),
        ("checkTotpToken(req: Request): Promise<User>",
         "#3, #4: chỉ nhận mã tạm purpose = totp (5 phút) của ADMIN. Lỗi: AUTH_TOKEN_INVALID, AUTH_LOCKED."),
        ("checkServiceToken(req: Request): void",
         "#77–#79: so X-Service-Token với AI_SERVICE_TOKEN bằng crypto.timingSafeEqual. Lỗi: AUTH_TOKEN_INVALID.")]),
    "DeviceService": ("heartRate(elder: Elder, readings: Reading[]): Promise<{accepted}>", 6, [
        ("checkDevice(req: Request): Promise<Elder>",
         "Controller gọi ở dòng đầu #43–#46. X-Device-Key → sha256 → Elder.findOne({'device.keyHash', status: ACTIVE}); cập nhật "
         "device.lastSeenAt nếu cũ hơn 30 s (đặt lại offlineNotified = false). Lỗi: DEVICE_KEY_INVALID.")]),
    "MediaUtil": ("destroy(publicId: string, resourceType: string): Promise<void>", 4, [
        ("fileUpload: Multer",
         "multer({storage: memoryStorage()}) gắn trên route có tệp: fileUpload.single('file') (#19, #20), fileUpload.fields([image, clip]) "
         "(#78); tệp nằm trong RAM rồi đẩy thẳng lên Cloudinary. Service kiểm V-FILE: hồ sơ JPG / PNG / PDF ≤ 5 MB; detections ảnh JPG "
         "≤ 2 MB + clip MP4 ≤ 20 MB → sai: VALIDATION_ERROR.")]),
}

ROC = ("Bỏ thư mục kiểm riêng của backend (07/12/2026): kiểm token, dữ liệu (utils/validators.js), vai trò nằm trong service; rate "
       "limit và hàm xử lý lỗi ở app.js; package backend, quy ước đặt tên")
RDS_ROC = ["V2.4", "07/12/2026", "M", "SA", ROC + ", chức năng không UI (xác thực, lỗi). Theo HLD §7.1/§7.3, LLD §2.1/§2.2, techstack"]
SDS_ROC = ["07/12/2026", "M", "SA", ROC + "; lớp AuthService (checkLogin, checkTotpToken, checkServiceToken), DeviceService.checkDevice, "
           "MediaUtil.fileUpload, lớp App thay lớp lỗi cũ, cột quyền các lớp *Routes; vẽ lại class diagram auth, device, records. Theo LLD §2.1/§2.2/§2.5"]


def reps(d, pairs):
    for old, new, *n in pairs: d.rep(old, new, *n)


def common(d):
    reps(d, COMMON)
    p = d.find("middlewares")   # ô Package của dòng gói cũ
    assert sum(1 for q in d.pars() if P.ptext(q) == "middlewares") == 1
    d.set_row(next(p.iterancestors(W + "tr")), [None, *APP_ROW])


def drop_class(d, name, next_name):
    """Bỏ mục «name Class» (tiêu đề, mô tả, bảng) tới trước mục next_name."""
    for e in d.block(f"{name} Class", f"{next_name} Class"): d.body.remove(e)


def add_methods(d):
    for cls, (anchor, no, rows) in NEW_METHODS.items():
        for i, (sig, desc) in enumerate(rows):
            d.add_row(anchor, [f"{no + i:02d}", sig, desc], after=f"{cls} Class")
            anchor = sig


def rds(d):
    common(d)
    reps(d, RDS_TEXT)
    d.add_row("V2.3", RDS_ROC)


def sds(d):
    common(d)
    reps(d, SDS_TEXT)
    drop_class(d, "AuthMiddleware", "ErrorMiddleware")
    drop_class(d, "UploadMiddleware", "MedicalRecordsController")
    d.set_text(d.find("ErrorMiddleware Class"), "App Class")
    d.set_text(d.find("«middleware» – middlewares/error.js — middleware lỗi cuối chuỗi của app.js."),
               "«app» – app.js — tạo Express app: rate limit (API chung 300 / phút / IP, đăng ký 5 / giờ / IP), gắn routes, hàm xử lý "
               "lỗi duy nhất cuối chuỗi.")
    add_methods(d)
    anchor = next(P.ptext(p) for p in d.pars() if P.ptext(p).startswith("CR-05 (D-56..D-58): vòng tay thêm SpO2"))
    d.add_row(anchor, SDS_ROC)


def patch(name, fn, kind):
    """Như P.patch nhưng vá từ bản _before-checks và footer RDS v2.3 → v2.4."""
    import shutil, subprocess, zipfile
    src, dst = f"{OUT}/{name[:-5]}_before-checks.docx", f"{OUT}/{name}"
    if not os.path.exists(src): shutil.copy(dst, src)   # luôn vá từ bản trước → chạy lại an toàn
    zin = zipfile.ZipFile(src)
    files = {i.filename: zin.read(i) for i in zin.infolist()}
    d = P.Doc(files["word/document.xml"])
    fn(d)
    files["word/document.xml"] = P.swap_images(files, d.bytes(), P.IMAGES[kind])
    if kind == "rds":
        for n in files:
            if n.startswith("word/footer"):
                files[n] = files[n].decode("utf8").replace("ElderCare-RDS_v2.3", "ElderCare-RDS_v2.4").encode("utf8")
    tmp = dst + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for i in zin.infolist(): zout.writestr(i, files[i.filename])
    zin.close()
    shutil.move(tmp, dst)
    subprocess.run([P.SOFFICE, "--headless", "--convert-to", "pdf", "--outdir", OUT, dst], check=True, capture_output=True)
    print("ok", dst)


if __name__ == "__main__":
    patch("ElderCare2_RDS_Document.docx", rds, "rds")
    patch("ElderCare3_SDS_Document.docx", sds, "sds")
