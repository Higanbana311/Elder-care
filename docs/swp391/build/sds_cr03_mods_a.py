"""SDS v2.1 (CR-03) — II. Code Designs, nhóm 1–6: auth, elders, device, records, cameras, wearables.
Nguồn: LLD v2.1.1 §1–§4, api-spec v2.1.1, SRS v2.1 (QT, CFG, mã lỗi). Dựng bằng build_sds_cr03.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sds_a_engine import C


def R(name, st, desc, methods=(), fields=()):
    """Lớp thuộc nhóm khác: vẽ trong class diagram để thấy phụ thuộc, không lặp bảng đặc tả."""
    c = C(name, st, desc, methods=methods, fields=fields)
    c["ref"] = True
    return c


# lớp tham chiếu dùng lại nhiều nhóm (chỉ ghi hàm được gọi)
ACCESS = lambda *m: R("AccessUtil", "util", "utils/access.js", methods=[(s, "") for s in m])
CRYPTO = lambda *m: R("CryptoUtil", "util", "utils/crypto.js", methods=[(s, "") for s in m])
BILLING = lambda *m: R("BillingService", "service", "services/billing.service.js", methods=[(s, "") for s in m])
INCIDENTS = lambda *m: R("IncidentsService", "service", "services/incidents.service.js", methods=[(s, "") for s in m])
NOTIFY = lambda *m: R("NotificationsService", "service", "services/notifications.service.js", methods=[(s, "") for s in m])

# =====================================================================================
# 1. auth
# =====================================================================================
AUTH = dict(
    key="auth", title="Tài khoản & xác thực (nhóm auth, me)",
    intro=("Nhóm `auth` hiện thực FR-01 Đăng ký người thân, FR-02 Đăng nhập / đăng xuất, FR-03 TOTP cho Admin, FR-04 Đổi mật khẩu và "
           "FR-05 Hồ sơ cá nhân cho cả app (người thân, nhân viên hiện trường) lẫn Web CMS (nhân viên theo dõi, Admin). Mọi vai trò "
           "nằm chung collection `users` (QT-01), hồ sơ cá nhân ở `profiles` (1–1). "
           "Nhóm cũng cung cấp các hàm kiểm dùng chung, controller gọi ở dòng đầu (không có thư mục kiểm riêng): "
           "authService.checkLogin(req) (JWT → {user, channel}; vai trò do từng service kiểm, sai → FORBIDDEN), "
           "authService.checkTotpToken(req) (mã tạm TOTP của Admin), authService.checkServiceToken(req) (dịch vụ AI); khóa máy NCT "
           "do deviceService.checkDevice(req) kiểm (nhóm device). Dữ liệu vào kiểm ở đầu hàm service bằng "
           "check.throwIfInvalid({...}) (utils/validators.js, luật V-xxx). Rate limit và hàm xử lý lỗi duy nhất đổi AppError(code) "
           "thành envelope lỗi theo SRS §3.6 nằm trong app.js. File: routes/auth.routes.js, routes/me.routes.js, app.js, "
           "controllers/auth.controller.js, services/auth.service.js, utils/validators.js, utils/crypto.js, "
           "utils/errors.js, models/User.model.js, models/Profile.model.js."),
    classes=[
        C("AuthRoutes", "routes", "routes/auth.routes.js + routes/me.routes.js — khai báo endpoint #1–#9 (api-spec §2.1), chỉ nối đường dẫn → AuthController. Cột mô tả ghi quyền theo api-spec: controller gọi authService.checkLogin(req) ở dòng đầu, service kiểm vai trò (sai → FORBIDDEN).",
          fields=[("POST /auth/register", "#1 · PUB · rate limit 5 / IP / giờ (app.js) → register."),
                  ("POST /auth/login", "#2 · PUB → login."),
                  ("POST /auth/totp/setup", "#3 · checkTotpToken (tempToken purpose = totp) → totpSetup."),
                  ("POST /auth/totp/verify", "#4 · checkTotpToken → totpVerify."),
                  ("POST /auth/logout", "#5 · mọi vai trò → logout."),
                  ("GET /me · PUT /me/profile", "#6, #7 · mọi vai trò → getMe, updateProfile."),
                  ("PUT /me/password", "#8 · mọi vai trò (được gọi cả khi mustChangePassword) → changePassword."),
                  ("PUT /me/push-token", "#9 · FAMILY, RESPONDER → setPushToken.")]),
        C("App", "app", "app.js — tạo Express app: rate limit (API chung 300 / phút / IP, đăng ký 5 / giờ / IP), gắn routes, hàm xử lý "
          "lỗi duy nhất cuối chuỗi.",
          methods=[("+ errorHandler(err: Error, req: Request, res: Response, next: Function): void",
                    "AppError → tra bảng ERRORS (HTTP + message SRS §3.6) → res.status(http).json({error: {code, message, details}}). "
                    "Lỗi lạ → INTERNAL_ERROR 500, ghi log stack (không ghi body / PII).")]),
        C("AppError", "util", "utils/errors.js — lỗi nghiệp vụ có mã; bảng ERRORS chép nguyên SRS §3.6.",
          fields=[("code: string", "Mã lỗi, vd RESPONDER_NOT_AVAILABLE."), ("details?: object", "Thông tin thêm, vd {retryAfterMinutes}, [{field, message}]."),
                  ("ERRORS: Record<code, {http, message}>", "Hằng số dùng chung cho app.js và test.")]),
        C("AuthController", "controller", "controllers/auth.controller.js — đọc req, gọi AuthService, trả {data}; không gọi model.",
          methods=[("+ register(req, res): Promise<void>", "#1 → 201 {token, me}."),
                   ("+ login(req, res): Promise<void>", "#2 → {token, me} hoặc {totpRequired, totpSetup, tempToken} (Admin)."),
                   ("+ totpSetup(req, res): Promise<void>", "#3 → {otpauthUrl, qrDataUrl, secret}."),
                   ("+ totpVerify(req, res): Promise<void>", "#4 → {token, me}."),
                   ("+ logout(req, res): Promise<void>", "#5 → 204."),
                   ("+ getMe(req, res) · updateProfile(req, res): Promise<void>", "#6, #7 → Me."),
                   ("+ changePassword(req, res): Promise<void>", "#8 → {token} (token mới cho phiên hiện tại)."),
                   ("+ setPushToken(req, res): Promise<void>", "#9 → 204.")]),
        C("AuthService", "service", "services/auth.service.js — nghiệp vụ tài khoản (LLD §4.6). JWT ký bằng jsonwebtoken: app 30 ngày, CMS 12 giờ (CFG-13), tạm TOTP 5 phút.",
          methods=[("+ register(dto: RegisterDto): Promise<{token, me}>",
                    "Chuẩn hóa SĐT, argon2.hash(password); withTransaction tạo users (FAMILY, ACTIVE, termsAcceptedAt, termsVersion) + profiles. "
                    "E11000 phone → AUTH_PHONE_EXISTS."),
                   ("+ login(dto: {phone, password, channel}): Promise<LoginResult>",
                    "Không thấy / sai mật khẩu → failedLogins++, tới CFG-10 (5 lần) → lockedUntil = now + 15 phút → AUTH_TEMP_LOCKED; LOCKED → "
                    "AUTH_LOCKED; kênh sai vai trò (FAMILY/RESPONDER ↔ APP, MONITOR/ADMIN ↔ CMS) → FORBIDDEN. ADMIN → tempToken; còn lại ký token."),
                   ("+ totpSetup(user: User): Promise<{otpauthUrl, qrDataUrl, secret}>",
                    "Chỉ khi totpEnabled = false: authenticator.generateSecret(), lưu totpSecret 🔒, trả QR (qrcode.toDataURL). Khác → FORBIDDEN."),
                   ("+ totpVerify(user: User, code: string): Promise<{token, me}>",
                    "authenticator.verify({token: code, secret}) window 1; sai → AUTH_TOTP_INVALID (+ failedLogins); đúng → totpEnabled = true, ký token CMS."),
                   ("+ logout(user: User, fcmToken?: string): Promise<void>", "$pull fcmTokens, tokenVersion++; RESPONDER → availability = BUSY."),
                   ("+ changePassword(user: User, current: string, next: string): Promise<{token}>",
                    "Sai mật khẩu hiện tại → AUTH_WRONG_PASSWORD (tính vào CFG-10); next ≠ cũ; lưu hash, mustChangePassword = false, tokenVersion++, ký token mới."),
                   ("+ updateProfile(user: User, dto: {fullName, dob?}): Promise<Me>", "Profile.updateOne({userId})."),
                   ("+ setPushToken(user: User, fcmToken: string): Promise<void>", "$pull rồi $push fcmToken, $slice −5 (≤ 5 token, mới nhất cuối)."),
                   ("- signToken(user: User, channel: 'APP' | 'CMS'): string", "jwt.sign({sub, role, tv: tokenVersion, ch}, JWT_SECRET, {expiresIn: '30d' | '12h'})."),
                   ("+ checkLogin(req: Request): Promise<{user, channel}>",
                    "Controller gọi ở dòng đầu mọi API cần đăng nhập. Đọc Bearer JWT {sub, role, tv, ch} → User.findById(sub); kiểm status = "
                    "ACTIVE, tv = tokenVersion. mustChangePassword → chỉ cho PUT /me/password, POST /auth/logout, GET /me. Vai trò do từng "
                    "service tự kiểm (FORBIDDEN). Lỗi: AUTH_TOKEN_INVALID, AUTH_LOCKED, PASSWORD_CHANGE_REQUIRED."),
                   ("+ checkTotpToken(req: Request): Promise<User>",
                    "#3, #4: chỉ nhận mã tạm purpose = totp (5 phút) của ADMIN. Lỗi: AUTH_TOKEN_INVALID, AUTH_LOCKED."),
                   ("+ checkServiceToken(req: Request): void",
                    "#77–#79: so X-Service-Token với AI_SERVICE_TOKEN bằng crypto.timingSafeEqual. Lỗi: AUTH_TOKEN_INVALID.")]),
        C("CryptoUtil", "util", "utils/crypto.js — mã hóa trường 🔒 và sinh mã ngẫu nhiên (LLD §2.4).",
          methods=[("+ encrypt(text: string): string", "AES-256-GCM với FIELD_ENC_KEY, IV 12 byte mới → 'v1:<iv>:<tag>:<ciphertext>'."),
                   ("+ decrypt(blob: string): string", "Ngược lại encrypt; sai tag → throw (dữ liệu bị sửa)."),
                   ("+ sha256(text: string): string", "Băm mã QR, khóa thiết bị."),
                   ("+ randomToken(bytes: number): string", "crypto.randomBytes → base64url (mã QR 16 byte, khóa máy 32 byte).")]),
        C("User", "model", "models/User.model.js — collection users (LLD §1.2).",
          fields=[("phone: String", "unique, V-PHONE."), ("passwordHash: String", "argon2id."),
                  ("role: FAMILY | MONITOR | RESPONDER | ADMIN", "Không đổi (QT-01)."), ("status: ACTIVE | LOCKED", "lockReason khi khóa."),
                  ("tokenVersion: Number", "Tăng để thu hồi phiên (QT-14)."), ("mustChangePassword: Boolean", "QT-13."),
                  ("failedLogins: Number · lockedUntil: Date", "CFG-10."), ("totpSecret 🔒 · totpEnabled", "Chỉ ADMIN."),
                  ("availability: AVAILABLE | BUSY", "Chỉ RESPONDER."), ("fcmTokens: [String]", "≤ 5."),
                  ("termsAcceptedAt · termsVersion", "Chỉ FAMILY.")]),
        C("Profile", "model", "models/Profile.model.js — collection profiles, 1–1 với users.",
          fields=[("userId: ObjectId", "unique → users."), ("fullName: String", "V-NAME."), ("dob: Date", "V-DOB, tùy chọn.")]),
    ],
    grid=[["AuthRoutes", None, "App"],
          ["AuthController", None, "AppError"],
          ["AuthService", "CryptoUtil", None],
          ["User", "Profile", None]],
    edges=[("App", "AuthRoutes", "dep", "h"), ("AuthRoutes", "AuthController", "dep", "v"),
           ("AuthController", "AuthService", "dep", "v"), ("AuthService", "CryptoUtil", "dep", "h"),
           ("AuthService", "User", "dep", "v"), ("AuthService", "Profile", "dep", "bt", dict(oa=40)),
           ("App", "AppError", "dep", "v")],
    seqs=[
        ("Đăng nhập app / Web CMS (FR-02)",
         "Một endpoint cho mọi vai trò; channel cho biết app hay CMS. Admin không nhận token ngay mà nhận tempToken 5 phút để qua bước "
         "TOTP (sequence 1.2). Đếm sai theo CFG-10, khóa tạm 15 phút.",
         [("U", "Người dùng", True), ("C", "AuthController", False), ("S", "AuthService", False), ("M", "User", False)],
         [("m", "U", "C", "POST /auth/login {phone, password, channel}"), ("m", "C", "S", "login(dto)"),
          ("m", "S", "M", "findOne({ phone })"), ("r", "M", "S", "user | null"),
          ("alt", "không thấy / lockedUntil > now / sai mật khẩu"),
          ("m", "S", "M", "updateOne($inc failedLogins; đủ 5 → lockedUntil)"),
          ("r", "S", "C", "AppError AUTH_INVALID | AUTH_TEMP_LOCKED"), ("r", "C", "U", "401 / 423"),
          ("else", "status = LOCKED hoặc sai kênh"),
          ("r", "S", "C", "AUTH_LOCKED | FORBIDDEN"), ("r", "C", "U", "423 / 403"),
          ("else", "role = ADMIN"),
          ("s", "S", "jwt.sign({ sub, purpose: 'totp' }, 5m)"),
          ("r", "S", "C", "{ totpRequired, totpSetup, tempToken }"), ("r", "C", "U", "200 → C02 nhập mã TOTP"),
          ("else", "hợp lệ"),
          ("m", "S", "M", "updateOne({ failedLogins: 0, lockedUntil: null })"),
          ("s", "S", "signToken(user, channel)"),
          ("r", "S", "C", "{ token, me }"), ("r", "C", "U", "200 → màn hình theo vai trò"), ("end",)]),
        ("Admin thiết lập và xác minh TOTP (FR-03)",
         "Lần đầu Admin quét QR bằng Google Authenticator; các lần sau chỉ nhập mã 6 số. Mã sai tính vào bộ đếm CFG-10.",
         [("U", "Admin", True), ("C", "AuthController", False), ("S", "AuthService", False), ("K", "CryptoUtil", False), ("M", "User", False)],
         [("opt", "totpEnabled = false (lần đầu)"),
          ("m", "U", "C", "POST /auth/totp/setup (Bearer tempToken)"), ("m", "C", "S", "totpSetup(tempToken)"),
          ("s", "S", "authenticator.generateSecret()"), ("m", "S", "K", "encrypt(secret)"), ("m", "S", "M", "updateOne({ totpSecret })"),
          ("r", "S", "C", "{ otpauthUrl, qrDataUrl, secret }"), ("r", "C", "U", "C02 hiện QR"), ("end",),
          ("m", "U", "C", "POST /auth/totp/verify { code }"), ("m", "C", "S", "totpVerify(tempToken, code)"),
          ("s", "S", "jwt.verify(tempToken) — purpose = totp"), ("m", "S", "M", "findById(sub)"), ("m", "S", "K", "decrypt(totpSecret)"),
          ("alt", "authenticator.verify() = false"),
          ("m", "S", "M", "updateOne($inc failedLogins)"), ("r", "S", "C", "AUTH_TOTP_INVALID"), ("r", "C", "U", "401"),
          ("else", "đúng"),
          ("m", "S", "M", "updateOne({ totpEnabled: true, failedLogins: 0 })"),
          ("r", "S", "C", "{ token (12 giờ), me }"), ("r", "C", "U", "200 → C09 Người dùng"), ("end",)]),
    ],
    queries=[
        ("Tìm tài khoản khi đăng nhập (index unique phone)", "const user = await User.findOne({ phone: normalizePhone(phone) });"),
        ("Đăng nhập sai — tăng bộ đếm, khóa tạm khi đủ CFG-10",
         "const u = await User.findOneAndUpdate({ _id: user._id }, { $inc: { failedLogins: 1 } }, { new: true });\n"
         "if (u.failedLogins >= CFG.LOGIN_MAX_FAILS)\n"
         "  await User.updateOne({ _id: u._id },\n"
         "    { $set: { failedLogins: 0, lockedUntil: new Date(Date.now() + CFG.LOGIN_LOCK_MS) } });"),
        ("Đăng ký: tạo users + profiles trong một transaction",
         "await mongoose.connection.transaction(async (session) => {\n"
         "  const [u] = await User.create([{ phone, passwordHash, role: 'FAMILY', status: 'ACTIVE',\n"
         "    termsAcceptedAt: new Date(), termsVersion }], { session });\n"
         "  await Profile.create([{ userId: u._id, fullName, dob }], { session });\n"
         "});"),
        ("Đổi mật khẩu / khóa / đăng xuất — thu hồi mọi phiên (QT-14)",
         "await User.updateOne({ _id: user._id }, { $set: { passwordHash, mustChangePassword: false }, $inc: { tokenVersion: 1 } });"),
        ("Chỉ mục", "users: { phone: 1 } unique · { role: 1, status: 1, availability: 1 }\nprofiles: { userId: 1 } unique"),
    ],
)

# =====================================================================================
# 2. elders
# =====================================================================================
ELDERS = dict(
    key="elders", title="Hồ sơ người cao tuổi (nhóm elders)",
    intro=("Nhóm `elders` hiện thực FR-10 Quản lý hồ sơ NCT, phần phía người thân của FR-12 Gắn máy NCT (tạo mã QR, chờ gắn, gỡ máy) "
           "và FR-40 Danh sách NCT của nhân viên theo dõi (C04). Sở hữu collection `elders`; mọi hàm có `:id` gọi "
           "`canAccessElder()` trước (QT-02). Xóa hồ sơ theo QT-12: chỉ khi không còn gói hiệu lực và không có sự cố mở. File: "
           "routes/elders.routes.js, routes/monitor.routes.js, controllers/elders.controller.js, services/elders.service.js, "
           "utils/access.js, models/Elder.model.js."),
    classes=[
        C("EldersRoutes", "routes", "routes/elders.routes.js (#10–#17) + routes/monitor.routes.js (#51).",
          fields=[("GET /elders · POST /elders", "#10, #11 · FAMILY → list, create."),
                  ("GET /elders/:id", "#12 · FAMILY, MONITOR → get."),
                  ("PUT /elders/:id · DELETE /elders/:id", "#13, #14 · FAMILY → update, remove."),
                  ("POST /elders/:id/pair-code", "#15 · FAMILY → createPairCode."),
                  ("GET /elders/:id/pair-status", "#16 · FAMILY → pairStatus (F07 hỏi mỗi 2 s)."),
                  ("DELETE /elders/:id/device", "#17 · FAMILY → unpairDevice."),
                  ("GET /monitor/elders", "#51 · MONITOR → listForMonitor.")]),
        C("EldersController", "controller", "controllers/elders.controller.js.",
          methods=[("+ list · create · get · update · remove(req, res)", "#10–#14 → ElderSummary[] / Elder / 204."),
                   ("+ createPairCode(req, res): Promise<void>", "#15 → 201 {code, qrText: 'eldercare://pair?code=…', expiresAt}."),
                   ("+ pairStatus(req, res): Promise<void>", "#16 → {paired, pairedAt}."),
                   ("+ unpairDevice(req, res): Promise<void>", "#17 → 204."),
                   ("+ listForMonitor(req, res): Promise<void>", "#51 → ElderSummary + trạng thái thiết bị, nhịp tim mới nhất.")]),
        C("EldersService", "service", "services/elders.service.js — nghiệp vụ hồ sơ NCT và máy NCT phía người thân.",
          methods=[("+ list(user: User): Promise<ElderSummary[]>", "NCT có familyId = user, status ACTIVE; NCT có sự cố mở lên trước, rồi theo tên."),
                   ("+ create(user: User, dto: ElderDto): Promise<Elder>", "V-NAME, V-DOB (50–120 tuổi), address ≤ 300; familyId = user._id, status ACTIVE."),
                   ("+ get(user: User, id: string): Promise<Elder>", "canAccessElder; ghép plan (activePlan), device.state, wearable, cameras (LLD §3)."),
                   ("+ update(user: User, id: string, dto: ElderDto): Promise<Elder>", "Cập nhật các trường của #11; emitElderUpdated."),
                   ("+ remove(user: User, id: string): Promise<void>",
                    "QT-12: activePlan ≠ null hoặc có sự cố mở → ELDER_HAS_ACTIVE_SUBSCRIPTION. withTransaction: xóa camera, hồ sơ y tế, vòng tay → IN_STOCK, "
                    "status = DELETED, device = null. Sau commit: mediamtx.removePath, media.destroy tệp y tế."),
                   ("+ createPairCode(user: User, id: string): Promise<{code, expiresAt}>",
                    "code = randomToken(16); lưu pairCodeHash = sha256(code), pairCodeExpiresAt = now + CFG-01 (5 phút); ghi đè → mã cũ mất hiệu lực."),
                   ("+ pairStatus(user: User, id: string, since: Date): Promise<{paired, pairedAt}>", "paired = device?.pairedAt > since."),
                   ("+ unpairDevice(user: User, id: string): Promise<void>", "device = null → máy cũ nhận DEVICE_KEY_INVALID ở lần gọi kế."),
                   ("+ listForMonitor(user: User): Promise<MonitorElder[]>",
                    "NCT assignedTo = user hoặc null (QT-02); bỏ NCT chưa phân công không có gói; ghép nhịp tim mới nhất, trạng thái thiết bị, sự cố mở.")]),
        C("AccessUtil", "util", "utils/access.js — phân quyền theo dữ liệu (QT-02), gọi ở đầu mọi service có :id.",
          methods=[("+ canAccessElder(user: User, elderId: string, opts?: {health}): Promise<Elder>",
                    "FAMILY: familyId = user; MONITOR: assignedTo = user hoặc null; ADMIN: chỉ khi health = false; RESPONDER: NCT của nhiệm vụ đang chạy. "
                    "Không thấy / DELETED → NOT_FOUND; sai quan hệ → FORBIDDEN."),
                   ("+ canAccessIncident(user: User, incidentId: string): Promise<Incident>", "Theo NCT của sự cố; MONITOR thêm handledBy = user hoặc null."),
                   ("+ canAccessMission(user: User, missionId: string): Promise<RescueMission>", "RESPONDER: responderId = user; MONITOR: qua sự cố.")]),
        BILLING("+ activePlan(elderId)"),
        R("HeartRateService", "service", "services/heartRate.service.js", methods=[("+ latest(elderId)", "")]),
        CRYPTO("+ randomToken(bytes)", "+ sha256(text)"),
        C("Elder", "model", "models/Elder.model.js — collection elders (LLD §1.4).",
          fields=[("fullName · dob · gender", "V-NAME, V-DOB; MALE | FEMALE | OTHER."), ("address: String", "≤ 300, dùng cho cứu hộ."),
                  ("phone · note", "Tùy chọn."), ("familyId: ObjectId", "→ users FAMILY (Manages)."),
                  ("assignedTo: ObjectId | null", "→ users MONITOR (Assign_to)."), ("pairCodeHash · pairCodeExpiresAt", "Mã QR gắn máy (FR-12)."),
                  ("device: {keyHash, fcmToken, pairedAt, lastSeenAt, offlineNotified} | null", "Máy NCT đã gắn."),
                  ("status: ACTIVE | DELETED · deletedAt", "QT-12.")]),
    ],
    grid=[[None, "EldersRoutes", None],
          [None, "EldersController", None],
          ["AccessUtil", "EldersService", "BillingService"],
          ["CryptoUtil", "Elder", "HeartRateService"]],
    edges=[("EldersRoutes", "EldersController", "dep", "v"), ("EldersController", "EldersService", "dep", "v"),
           ("EldersService", "AccessUtil", "dep", "h"), ("EldersService", "BillingService", "dep", "h"),
           ("EldersService", "Elder", "dep", "v"), ("EldersService", "CryptoUtil", "dep", "bt", dict(oa=-40)),
           ("EldersService", "HeartRateService", "dep", "bt", dict(oa=40))],
    seqs=[
        ("Xóa hồ sơ NCT (FR-10, QT-12)",
         "Người thân xóa hồ sơ ở F05. Hồ sơ không xóa cứng mà chuyển DELETED để giữ lịch sử sự cố, thanh toán, thống kê; dữ liệu thiết bị "
         "và hồ sơ y tế bị xóa trong cùng transaction, tệp Cloudinary và path MediaMTX dọn sau khi commit.",
         [("U", "Người thân", True), ("C", "EldersController", False), ("S", "EldersService", False), ("A", "AccessUtil", False),
          ("B", "BillingService", False), ("I", "Incident", False), ("E", "Elder", False)],
         [("m", "U", "C", "DELETE /elders/:id"), ("m", "C", "S", "remove(user, id)"),
          ("m", "S", "A", "canAccessElder(user, id)"), ("r", "A", "S", "elder"),
          ("m", "S", "B", "activePlan(id)"), ("r", "B", "S", "plan | null"),
          ("m", "S", "I", "exists({ elderId, status: NEW | IN_PROGRESS })"), ("r", "I", "S", "true | false"),
          ("alt", "còn gói hoặc có sự cố mở"),
          ("r", "S", "C", "ELDER_HAS_ACTIVE_SUBSCRIPTION"), ("r", "C", "U", "409"),
          ("else", "được xóa"),
          ("s", "S", "withTransaction: xóa camera, hồ sơ y tế; vòng tay → IN_STOCK"),
          ("m", "S", "E", "updateOne({ status: DELETED, deletedAt, device: null })"),
          ("s", "S", "sau commit: mediamtx.removePath, media.destroy"),
          ("r", "S", "C", "ok"), ("r", "C", "U", "204 → F04"), ("end",)]),
        ("Danh sách NCT của nhân viên theo dõi (FR-40)",
         "C04 hiện NCT được giao cho mình và NCT có gói nhưng chưa phân công; NCT có sự cố mở lên đầu. Trạng thái thiết bị tính khi đọc "
         "(LLD §3). Cập nhật realtime qua sự kiện elder.updated / incident.new.",
         [("U", "NV theo dõi", True), ("C", "EldersController", False), ("S", "EldersService", False), ("E", "Elder", False),
          ("B", "BillingService", False), ("H", "HeartRateService", False), ("I", "Incident", False)],
         [("m", "U", "C", "GET /monitor/elders"), ("m", "C", "S", "listForMonitor(user)"),
          ("m", "S", "E", "find({ status: ACTIVE, assignedTo: { $in: [user, null] } })"), ("r", "E", "S", "elders[]"),
          ("loop", "mỗi NCT"),
          ("m", "S", "B", "activePlan(elderId)"), ("r", "B", "S", "plan | null"),
          ("m", "S", "H", "latest(elderId)"), ("r", "H", "S", "{ bpm, time, abnormal } | null"),
          ("m", "S", "I", "findOne({ elderId, status mở })"), ("r", "I", "S", "openIncident | null"), ("end",),
          ("s", "S", "bỏ NCT chưa giao không có gói; tính deviceState"),
          ("r", "S", "C", "MonitorElder[]"), ("r", "C", "U", "200 → C04")]),
    ],
    queries=[
        ("Danh sách NCT của người thân (index { familyId, status })",
         "const elders = await Elder.find({ familyId: user._id, status: 'ACTIVE' }).sort({ fullName: 1 }).lean();"),
        ("NCT cho nhân viên theo dõi: được giao hoặc chưa phân công (index { assignedTo, status })",
         "const elders = await Elder.find({ status: 'ACTIVE', assignedTo: { $in: [user._id, null] } }).lean();"),
        ("Tạo mã QR gắn máy — ghi đè mã cũ",
         "const code = randomToken(16);\n"
         "await Elder.updateOne({ _id: elder._id },\n"
         "  { $set: { pairCodeHash: sha256(code), pairCodeExpiresAt: new Date(Date.now() + CFG.PAIR_CODE_TTL_MS) } });"),
        ("Xóa hồ sơ (QT-12) — phần ghi trong transaction",
         "await mongoose.connection.transaction(async (session) => {\n"
         "  await Camera.deleteMany({ elderId }, { session });\n"
         "  await MedicalRecord.deleteMany({ elderId }, { session });\n"
         "  await Wearable.updateOne({ elderId, status: 'ASSIGNED' }, { $set: { status: 'IN_STOCK', elderId: null } }, { session });\n"
         "  await Elder.updateOne({ _id: elderId }, { $set: { status: 'DELETED', deletedAt: new Date(), device: null } }, { session });\n"
         "});"),
        ("Chỉ mục", "elders: { familyId: 1, status: 1 } · { assignedTo: 1, status: 1 } · { pairCodeHash: 1 } sparse ·\n"
                    "        { 'device.keyHash': 1 } unique sparse"),
    ],
)

# =====================================================================================
# 3. device
# =====================================================================================
DEVICE = dict(
    key="device", title="Máy người cao tuổi (nhóm device)",
    intro=("Nhóm `device` phục vụ Chế độ NCT trên máy NCT (không đăng nhập, xác thực bằng khóa thiết bị 256 bit — header "
           "X-Device-Key): FR-12 gắn máy bằng mã QR, FR-14 nhận mã vòng tay cần kết nối, FR-31 gửi nhịp tim (kèm SpO2) theo lô, FR-32 SOS (nút E03 hoặc nút trên vòng tay), "
           "FR-34 cảnh báo ngã từ vòng tay (CR-05), FR-33 báo máy còn sống (GET /device/me mỗi 60 s). Phía app là dịch vụ nền `elder_service.dart` (foreground service). Nhóm "
           "không sở hữu collection riêng — ghi trường `elders.device` và gọi heartRate, incidents. File: routes/device.routes.js, "
           "controllers/device.controller.js, services/device.service.js; app: apps/mobile/lib/elder_mode/background/elder_service.dart."),
    classes=[
        C("DeviceRoutes", "routes", "routes/device.routes.js (#42–#46).",
          fields=[("POST /device/pair", "#42 · PUB · rate limit 10 / IP / phút → pair."),
                  ("GET /device/me", "#43 · DEV → me."),
                  ("PUT /device/push-token", "#44 · DEV → setPushToken."),
                  ("POST /device/sos", "#45 · DEV → sos (service kiểm cause SOS | FALL, mặc định SOS)."),
                  ("POST /device/heart-rate", "#46 · DEV → heartRate (service kiểm ≤ 360 bản ghi; spo2 70–100 hoặc null).")]),
        C("DeviceController", "controller", "controllers/device.controller.js — dòng đầu gọi deviceService.checkDevice(req) lấy elder (trừ #42).",
          methods=[("+ pair(req, res): Promise<void>", "#42 → 201 {deviceKey, elder: {id, fullName}}."),
                   ("+ me(req, res): Promise<void>", "#43 → {elder, plan, wearableCode, openIncident}."),
                   ("+ setPushToken(req, res): Promise<void>", "#44 → 204."),
                   ("+ sos(req, res): Promise<void>", "#45 {location, cause} → 201 {incidentId | null, noPlan}; FALL không có Advanced → 403 PLAN_REQUIRED."),
                   ("+ heartRate(req, res): Promise<void>", "#46 → {accepted: n}.")]),
        C("DeviceService", "service", "services/device.service.js.",
          methods=[("+ pair(code: string): Promise<{deviceKey, elder}>",
                    "key = randomToken(32); Elder.findOneAndUpdate({pairCodeHash: sha256(code), pairCodeExpiresAt > now, ACTIVE}, {device: {keyHash: sha256(key), "
                    "pairedAt, lastSeenAt, offlineNotified: false}, $unset mã}) → null → PAIR_CODE_INVALID. Ghi đè device = máy cũ mất hiệu lực."),
                   ("+ me(elder: Elder): Promise<DeviceMe>",
                    "Song song: activePlan, vòng tay ASSIGNED (code), sự cố mở + nhiệm vụ đang chạy. App dùng wearableCode để quét BLE EC-<code>."),
                   ("+ setPushToken(elder: Elder, fcmToken: string): Promise<void>", "device.fcmToken = fcmToken (máy NCT nhận INCIDENT_DISPATCHED / CLOSED)."),
                   ("+ sos(elder: Elder, location?: Location, cause?: 'SOS' | 'FALL'): Promise<{incidentId, noPlan}>",
                    "cause = FALL (FR-34): activePlan.tier ≠ ADVANCED → PLAN_REQUIRED (QT-11), có → incidents.raise(elderId, 'WEARABLE_FALL', {location}); "
                    "cause = SOS (mặc định) → incidents.raise(elderId, 'SOS', {location})."),
                   ("+ heartRate(elder: Elder, readings: Reading[]): Promise<{accepted}>",
                    "time không ở tương lai, không cũ hơn 1 giờ → heartRate.ingest(elder, readings)."),
                   ("+ checkDevice(req: Request): Promise<Elder>",
                    "Controller gọi ở dòng đầu #43–#46. X-Device-Key → sha256 → Elder.findOne({'device.keyHash', status: ACTIVE}); cập nhật "
                    "device.lastSeenAt nếu cũ hơn 30 s (đặt lại offlineNotified = false). Lỗi: DEVICE_KEY_INVALID.")]),
        C("ElderBackgroundService", "flutter", "elder_mode/background/elder_service.dart — foreground service trên máy NCT (LLD §2.7).",
          methods=[("+ tick(): Future<void>", "Mỗi 60 s GET /device/me; DEVICE_KEY_INVALID → xóa deviceKey, về E01; có wearableCode → đảm bảo đang nối BLE."),
                   ("+ connectBand(code: String): Future<void>", "Quét BLE tên EC-<code>, đọc đặc tính wearableCode để xác nhận, bật notify Heart Rate 0x2A37 + wornState + spo2 (4ec10004), "
                    "sosButton (4ec10005), fallAlert (4ec10006) của dịch vụ riêng 4ec10001-1a2b-4c3d-9e8f-0c1d2e3f4a5b."),
                   ("+ onReading(bpm: int, spo2: int?, worn: bool): void", "Mỗi CFG-04 (10 s) thêm {bpm, spo2, worn, battery, time} vào đệm RAM ≤ 360 bản ghi "
                    "(spo2 = 0 từ vòng → null); pin đọc mỗi 5 phút."),
                   ("+ flush(): Future<void>", "POST /device/heart-rate gửi cả đệm; thành công → xóa đệm; PLAN_REQUIRED → bỏ đệm, ngừng tới lần tick kế."),
                   ("+ onBandAlert(kind: String): Future<void>",
                    "sosButton (giữ CFG-12) → như giữ nút SOS ở E03: lấy GPS ≤ 10 s, POST /device/sos {location}, mở E04; fallAlert → "
                    "POST /device/sos {location, cause: 'FALL'}, E04 \"Phát hiện ngã — đã báo trung tâm\"; PLAN_REQUIRED → bỏ, không mở E04; "
                    "mất mạng → thử lại mỗi 10 s.")]),
        R("HeartRateService", "service", "services/heartRate.service.js", methods=[("+ ingest(elder, readings)", "")]),
        INCIDENTS("+ raise(elderId, source, payload)"),
        CRYPTO("+ randomToken(bytes)", "+ sha256(text)"),
        R("Elder", "model", "models/Elder.model.js", fields=[("device: {keyHash, fcmToken, pairedAt, lastSeenAt, offlineNotified}", "")]),
        BILLING("+ activePlan(elderId)"),
    ],
    grid=[["ElderBackgroundService", "DeviceRoutes", None],
          [None, "DeviceController", None],
          ["HeartRateService", "DeviceService", "IncidentsService"],
          ["CryptoUtil", "Elder", "BillingService"]],
    edges=[("ElderBackgroundService", "DeviceRoutes", "dep", "h", dict(label="HTTPS")),
           ("DeviceRoutes", "DeviceController", "dep", "v"), ("DeviceController", "DeviceService", "dep", "v"),
           ("DeviceService", "HeartRateService", "dep", "h"), ("DeviceService", "IncidentsService", "dep", "h"),
           ("DeviceService", "Elder", "dep", "v"), ("DeviceService", "CryptoUtil", "dep", "bt", dict(oa=-40)),
           ("DeviceService", "BillingService", "dep", "bt", dict(oa=40))],
    seqs=[
        ("Gắn máy NCT bằng mã QR (FR-12)",
         "Người thân tạo mã ở F07 (hạn CFG-01 = 5 phút, dùng 1 lần); máy NCT quét ở E01. Backend chỉ lưu SHA-256 của mã và của khóa "
         "thiết bị; khóa thật chỉ trả về máy NCT một lần và lưu trong flutter_secure_storage.",
         [("F", "Người thân", True), ("D", "Máy NCT", True), ("EC", "EldersController", False), ("DC", "DeviceController", False),
          ("ES", "EldersService", False), ("DS", "DeviceService", False), ("E", "Elder", False)],
         [("m", "F", "EC", "POST /elders/:id/pair-code"), ("m", "EC", "ES", "createPairCode(user, id)"),
          ("m", "ES", "E", "updateOne({ pairCodeHash, pairCodeExpiresAt })"), ("r", "ES", "EC", "{ code, expiresAt }"),
          ("r", "EC", "F", "201 → F07 hiện QR"),
          ("m", "D", "DC", "POST /device/pair { code } (E01 quét QR)"), ("m", "DC", "DS", "pair(code)"),
          ("s", "DS", "key = randomToken(32)"),
          ("m", "DS", "E", "findOneAndUpdate({ pairCodeHash, hạn > now }, { device })"), ("r", "E", "DS", "elder | null"),
          ("alt", "null — mã sai / hết hạn / đã dùng"),
          ("r", "DS", "DC", "PAIR_CODE_INVALID"), ("r", "DC", "D", "400 → E01 báo tạo mã mới"),
          ("else", "gắn thành công"),
          ("r", "DS", "DC", "{ deviceKey, elder }"), ("r", "DC", "D", "201 → lưu khóa, E02"), ("end",),
          ("loop", "mỗi 2 s tới khi paired"),
          ("m", "F", "EC", "GET /elders/:id/pair-status?since"), ("r", "EC", "F", "{ paired, pairedAt }"), ("end",)]),
        ("NCT bấm SOS / vòng tay báo ngã (FR-32, FR-34, QT-11)",
         "Giữ nút SOS CFG-12 (3 giây) ở E03 hoặc trên vòng tay (sosButton) → cause = SOS; vòng tay báo fallAlert → cause = FALL (CR-05). "
         "SOS: có gói còn hiệu lực → tạo hoặc gộp sự cố, báo trung tâm; không có gói → chỉ push SOS_NO_PLAN cho người thân và E04 đọc "
         "\"Đã báo người thân\". FALL: cần Advanced (không có → PLAN_REQUIRED, máy NCT bỏ), tạo sự cố nguồn WEARABLE_FALL ngay, không hủy được.",
         [("D", "Máy NCT", True), ("DC", "DeviceController", False), ("DS", "DeviceService", False), ("IS", "IncidentsService", False),
          ("B", "BillingService", False), ("N", "NotificationsService", False), ("I", "Incident", False)],
         [("m", "D", "DC", "POST /device/sos { location, cause }"), ("m", "DC", "DS", "sos(req.elder, location, cause)"),
          ("opt", "cause = FALL"), ("m", "DS", "B", "activePlan(elderId)"), ("r", "B", "DS", "plan"),
          ("r", "DS", "DC", "plan.tier ≠ ADVANCED → PLAN_REQUIRED"), ("r", "DC", "D", "403 → bỏ cảnh báo ngã"), ("end",),
          ("m", "DS", "IS", "raise(elderId, FALL ? 'WEARABLE_FALL' : 'SOS', { location })"), ("m", "IS", "B", "activePlan(elderId)"), ("r", "B", "IS", "plan | null"),
          ("alt", "plan = null"),
          ("m", "IS", "N", "notify([familyId], SOS_NO_PLAN, elderId)"), ("r", "IS", "DS", "{ created: false, noPlan: true }"),
          ("else", "có gói"),
          ("m", "IS", "I", "gộp vào sự cố mở | create({ source, status: NEW })"),
          ("m", "IS", "N", "notify([familyId], INCIDENT_NEW) — chỉ khi tạo mới"),
          ("s", "IS", "socket.emitIncidentNew(incident)"), ("r", "IS", "DS", "incident"), ("end",),
          ("r", "DS", "DC", "{ incidentId | null, noPlan }"), ("r", "DC", "D", "201 → E04")]),
    ],
    queries=[
        ("Xác thực máy NCT (deviceService.checkDevice, index unique sparse device.keyHash)",
         "const elder = await Elder.findOne({ 'device.keyHash': sha256(req.get('X-Device-Key')), status: 'ACTIVE' });"),
        ("Cập nhật lastSeenAt tối đa 30 s / lần (đặt lại cờ đã báo mất kết nối)",
         "await Elder.updateOne({ _id: elder._id, 'device.lastSeenAt': { $lt: new Date(Date.now() - 30_000) } },\n"
         "  { $set: { 'device.lastSeenAt': new Date(), 'device.offlineNotified': false } });"),
        ("GET /device/me — gói, mã vòng tay, sự cố mở và nhiệm vụ đang chạy",
         "const [plan, band, open] = await Promise.all([\n"
         "  billingService.activePlan(elder._id),\n"
         "  Wearable.findOne({ elderId: elder._id, status: 'ASSIGNED' }).select('code').lean(),\n"
         "  Incident.findOne({ elderId: elder._id, status: { $in: ['NEW', 'IN_PROGRESS'] } }).select('status').lean()]);\n"
         "const mission = open && await RescueMission.findOne({ incidentId: open._id,\n"
         "  status: { $in: ['ASSIGNED', 'HANDLING'] } }).select('status').lean();"),
        ("Gắn máy — một lệnh cập nhật có điều kiện (mã dùng 1 lần)",
         "const elder = await Elder.findOneAndUpdate(\n"
         "  { pairCodeHash: sha256(code), pairCodeExpiresAt: { $gt: new Date() }, status: 'ACTIVE' },\n"
         "  { $set: { device: { keyHash: sha256(key), pairedAt: now, lastSeenAt: now, offlineNotified: false } },\n"
         "    $unset: { pairCodeHash: 1, pairCodeExpiresAt: 1 } }, { new: true });\n"
         "if (!elder) throw new AppError('PAIR_CODE_INVALID');"),
    ],
)

# =====================================================================================
# 4. records
# =====================================================================================
RECORDS = dict(
    key="records", title="Hồ sơ y tế (nhóm medicalRecords)",
    intro=("Nhóm `medicalRecords` hiện thực FR-11 Hồ sơ y tế của NCT (bệnh nền, tiền sử, dị ứng, thuốc đang dùng, khác) và phần xem "
           "của FR-42 cho nhân viên theo dõi. Nội dung `medicalHistory` mã hóa AES-256-GCM; tệp đính kèm (ảnh / PDF ≤ 5 MB) lưu "
           "Cloudinary chế độ authenticated, API chỉ trả URL có chữ ký hạn CFG-15 (QT-16). Admin không xem được (QT-02). File: "
           "routes/medicalRecords.routes.js, controllers/medicalRecords.controller.js, "
           "services/medicalRecords.service.js, utils/media.js, models/MedicalRecord.model.js."),
    classes=[
        C("MedicalRecordsRoutes", "routes", "routes/medicalRecords.routes.js (#18–#21).",
          fields=[("GET /elders/:id/medical-records", "#18 · FAMILY, MONITOR → list (?type=)."),
                  ("POST /elders/:id/medical-records", "#19 · FAMILY · fileUpload.single('file') → create (service kiểm V-FILE, dữ liệu)."),
                  ("PUT /medical-records/:id", "#20 · FAMILY · fileUpload.single('file') → update (removeFile = true để bỏ tệp)."),
                  ("DELETE /medical-records/:id", "#21 · FAMILY → remove.")]),
        C("MedicalRecordsController", "controller", "controllers/medicalRecords.controller.js.",
          methods=[("+ list(req, res): Promise<void>", "#18 → MedicalRecord[]."), ("+ create(req, res): Promise<void>", "#19 → 201 MedicalRecord."),
                   ("+ update(req, res): Promise<void>", "#20 → MedicalRecord."), ("+ remove(req, res): Promise<void>", "#21 → 204.")]),
        C("MedicalRecordsService", "service", "services/medicalRecords.service.js — tải tệp lên Cloudinary trước khi ghi DB; xóa DB trước rồi mới xóa tệp.",
          methods=[("+ list(user: User, elderId: string, type?: RecordType): Promise<MedicalRecord[]>",
                    "canAccessElder(…, {health: true}); find theo loại, recordDate mới trước; decrypt medicalHistory; ký URL tệp."),
                   ("+ create(user: User, elderId: string, dto: RecordDto, file?: Buffer): Promise<MedicalRecord>",
                    "recordDate không ở tương lai; có file → media.upload(folder eldercare/records/<elderId>); encrypt(medicalHistory); create({createdBy: user})."),
                   ("+ update(user: User, id: string, dto: RecordDto, file?: Buffer): Promise<MedicalRecord>",
                    "Tệp mới / removeFile → cập nhật DB rồi media.destroy tệp cũ."),
                   ("+ remove(user: User, id: string): Promise<void>", "findOneAndDelete → media.destroy(publicId) nếu có tệp."),
                   ("+ removeAllOfElder(elderId: string, session): Promise<string[]>", "Dùng cho elders.remove (QT-12); trả danh sách publicId để xóa sau commit."),
                   ("- toDto(doc: MedicalRecordDoc): MedicalRecord", "decrypt + file.url = media.signedUrl(publicId, resourceType, format).")]),
        C("MediaUtil", "util", "utils/media.js — bọc Cloudinary SDK (LLD §2.4).",
          methods=[("+ upload(buffer: Buffer, opts: {folder, resourceType}): Promise<string>", "upload_stream({type: 'authenticated'}) → publicId."),
                   ("+ signedUrl(publicId: string, resourceType: string, format: string): string",
                    "cloudinary.utils.private_download_url(…, {type: 'authenticated', expires_at: now + CFG-15 (1 giờ)})."),
                   ("+ destroy(publicId: string, resourceType: string): Promise<void>", "uploader.destroy; lỗi chỉ ghi log."),
                   ("+ fileUpload: Multer",
                    "multer({storage: memoryStorage()}) gắn trên route có tệp: fileUpload.single('file') (#19, #20), "
                    "fileUpload.fields([image, clip]) (#78); tệp nằm trong RAM rồi đẩy thẳng lên Cloudinary. Service kiểm V-FILE: hồ sơ JPG / "
                    "PNG / PDF ≤ 5 MB; detections ảnh JPG ≤ 2 MB + clip MP4 ≤ 20 MB → sai: VALIDATION_ERROR.")]),
        ACCESS("+ canAccessElder(user, elderId, opts)"),
        CRYPTO("+ encrypt(text)", "+ decrypt(blob)"),
        C("MedicalRecord", "model", "models/MedicalRecord.model.js — collection medical_records (LLD §1.5).",
          fields=[("elderId: ObjectId", "→ elders."), ("type: CHRONIC | HISTORY | ALLERGY | MEDICATION | OTHER", ""),
                  ("medicalHistory 🔒: String", "V-TEXT, mã hóa."), ("recordDate: Date", "Không ở tương lai."),
                  ("file: {publicId, resourceType, format, bytes, originalName} | null", "Cloudinary authenticated."),
                  ("createdBy: ObjectId", "→ users.")]),
    ],
    grid=[[None, "MedicalRecordsRoutes", "MediaUtil"],
          [None, "MedicalRecordsController", None],
          ["AccessUtil", "MedicalRecordsService", None],
          ["CryptoUtil", "MedicalRecord", None]],
    edges=[("MedicalRecordsRoutes", "MediaUtil", "dep", "h"), ("MedicalRecordsRoutes", "MedicalRecordsController", "dep", "v"),
           ("MedicalRecordsController", "MedicalRecordsService", "dep", "v"), ("MedicalRecordsService", "AccessUtil", "dep", "h"),
           ("MedicalRecordsService", "MediaUtil", "dep", "cor", dict(sa="r", cx=("g", 1, 0), yb=70)), ("MedicalRecordsService", "MedicalRecord", "dep", "v"),
           ("MedicalRecordsService", "CryptoUtil", "dep", "bt", dict(oa=-40))],
    seqs=[
        ("Thêm hồ sơ y tế có tệp đính kèm (FR-11)",
         "Người thân thêm bản ghi ở F09. Tệp được multer giữ trong RAM, đẩy lên Cloudinary trước; chỉ khi có publicId mới ghi DB. "
         "Nội dung mã hóa trong service; API trả URL tải có chữ ký 1 giờ.",
         [("U", "Người thân", True), ("C", "MedicalRecordsController", False), ("S", "MedicalRecordsService", False),
          ("A", "AccessUtil", False), ("M", "MediaUtil", False), ("CL", "Cloudinary", False), ("R", "MedicalRecord", False)],
         [("m", "U", "C", "POST /elders/:id/medical-records (multipart)"), ("m", "C", "S", "create(user, elderId, dto, file)"),
          ("m", "S", "A", "canAccessElder(user, elderId, { health: true })"), ("r", "A", "S", "elder"),
          ("opt", "có tệp"),
          ("m", "S", "M", "upload(buffer, { folder, resourceType })"), ("m", "M", "CL", "upload_stream({ type: 'authenticated' })"),
          ("r", "CL", "M", "public_id"), ("r", "M", "S", "publicId"), ("end",),
          ("s", "S", "encrypt(medicalHistory)"),
          ("m", "S", "R", "create({ elderId, type, medicalHistory, recordDate, file, createdBy })"), ("r", "R", "S", "record"),
          ("m", "S", "M", "signedUrl(publicId) — hạn CFG-15"), ("r", "M", "S", "url"),
          ("r", "S", "C", "MedicalRecord"), ("r", "C", "U", "201 → F09")]),
    ],
    queries=[
        ("Danh sách theo loại, mới trước (index { elderId, type, recordDate })",
         "const rows = await MedicalRecord.find({ elderId, ...(type && { type }) }).sort({ type: 1, recordDate: -1 }).lean();\n"
         "return rows.map(toDto);   // decrypt + signedUrl"),
        ("Xóa bản ghi rồi xóa tệp Cloudinary",
         "const r = await MedicalRecord.findOneAndDelete({ _id: id });\n"
         "if (r?.file) await media.destroy(r.file.publicId, r.file.resourceType);"),
        ("Bỏ tệp khi sửa (removeFile = true)",
         "const old = await MedicalRecord.findByIdAndUpdate(id, { $set: { file: null } });   // trả bản trước khi sửa\n"
         "if (old.file) await media.destroy(old.file.publicId, old.file.resourceType);"),
        ("Chỉ mục", "medical_records: { elderId: 1, type: 1, recordDate: -1 }"),
    ],
)

# =====================================================================================
# 5. cameras
# =====================================================================================
CAMERAS = dict(
    key="cameras", title="Camera & xem trực tiếp (nhóm cameras)",
    intro=("Nhóm `cameras` hiện thực FR-13 Quản lý camera IP của NCT (tối đa CFG-14 = 4 camera), FR-41 Xem trực tiếp qua MediaMTX "
           "(RTSP → HLS, phiên tối đa CFG-11 = 5 phút) và phần camera của FR-33 (trạng thái ONLINE / OFFLINE do dịch vụ AI báo). "
           "Địa chỉ RTSP gồm tài khoản camera nên mã hóa 🔒 và không bao giờ trả ra API; mỗi camera là một path cam_<id> khai qua "
           "API MediaMTX. File: routes/cameras.routes.js, controllers/cameras.controller.js, services/cameras.service.js, "
           "utils/mediamtx.js, models/Camera.model.js."),
    classes=[
        C("CamerasRoutes", "routes", "routes/cameras.routes.js (#22–#26).",
          fields=[("GET /elders/:id/cameras", "#22 · FAMILY, MONITOR → list."),
                  ("POST /elders/:id/cameras", "#23 · FAMILY → create (service kiểm V-RTSP, tên 2–50)."),
                  ("PUT /cameras/:id · DELETE /cameras/:id", "#24, #25 · FAMILY → update, remove."),
                  ("POST /cameras/:id/live", "#26 · FAMILY, MONITOR → startLive.")]),
        C("CamerasController", "controller", "controllers/cameras.controller.js.",
          methods=[("+ list · create · update · remove(req, res)", "#22–#25 → Camera[] / Camera / 204."),
                   ("+ startLive(req, res): Promise<void>", "#26 → 201 {hlsUrl, expiresAt}.")]),
        C("CamerasService", "service", "services/cameras.service.js.",
          methods=[("+ list(user: User, elderId: string): Promise<Camera[]>", "canAccessElder(…, {health: true}); state = enabled ? status : DISABLED."),
                   ("+ create(user: User, elderId: string, dto: CameraDto): Promise<Camera>",
                    "countDocuments ≥ CFG-14 → CAMERA_LIMIT; trùng tên trong NCT → VALIDATION_ERROR; encrypt(rtspUrl); status OFFLINE; mediamtx.setPath."),
                   ("+ update(user: User, id: string, dto: CameraDto): Promise<Camera>", "rtspUrl rỗng = giữ; đổi RTSP / bật tắt → setPath / removePath."),
                   ("+ remove(user: User, id: string): Promise<void>", "deleteOne → mediamtx.removePath."),
                   ("+ startLive(user: User, id: string): Promise<{hlsUrl, expiresAt}>",
                    "canAccessElder(…, {health: true}) (ADMIN → FORBIDDEN); enabled && ONLINE, khác → LIVE_NOT_AVAILABLE; token = jwt.sign({purpose: 'live', cam}, CFG-11)."),
                   ("+ listForAi(): Promise<{id, elderId, rtspUrl}[]>", "Camera enabled của NCT có gói còn hiệu lực (QT-11); decrypt rtspUrl — chỉ cho /internal."),
                   ("+ setStatus(id: string, status: ONLINE | OFFLINE): Promise<void>",
                    "Cập nhật khi khác trạng thái cũ; ONLINE → OFFLINE → notifyFamilyOfElder(DEVICE_OFFLINE) ngay (không qua job)."),
                   ("+ syncLivePaths(): Promise<void>", "Lúc khởi động server: setPath cho mọi camera enabled.")]),
        C("MediamtxUtil", "util", "utils/mediamtx.js — gọi Control API của MediaMTX trong mạng Docker; lỗi chỉ ghi log (xem trực tiếp hỏng không chặn lưu camera).",
          methods=[("+ setPath(cameraId: string, rtspUrl: string): Promise<void>",
                    "POST {MEDIAMTX_API}/v3/config/paths/replace/cam_<id> body {source: rtspUrl, sourceOnDemand: true}."),
                   ("+ removePath(cameraId: string): Promise<void>", "DELETE …/v3/config/paths/delete/cam_<id>.")]),
        ACCESS("+ canAccessElder(user, elderId, opts)"),
        CRYPTO("+ encrypt(text)", "+ decrypt(blob)"),
        NOTIFY("+ notifyFamilyOfElder(elderId, type)"),
        C("Camera", "model", "models/Camera.model.js — collection cameras (LLD §1.6).",
          fields=[("elderId: ObjectId", "→ elders (Installed_for)."), ("name: String", "2–50, không trùng trong NCT."),
                  ("roomLocation: String", "≤ 50."), ("rtspUrl 🔒: String", "V-RTSP, không trả ra API."),
                  ("enabled: Boolean", "Bật giám sát."), ("status: ONLINE | OFFLINE", "Do ai báo, mặc định OFFLINE."),
                  ("statusChangedAt · lastSeenAt: Date", "")]),
    ],
    grid=[[None, "CamerasRoutes", None],
          [None, "CamerasController", None],
          ["AccessUtil", "CamerasService", "MediamtxUtil"],
          ["CryptoUtil", "Camera", "NotificationsService"]],
    edges=[("CamerasRoutes", "CamerasController", "dep", "v"), ("CamerasController", "CamerasService", "dep", "v"),
           ("CamerasService", "AccessUtil", "dep", "h"), ("CamerasService", "MediamtxUtil", "dep", "h"),
           ("CamerasService", "Camera", "dep", "v"), ("CamerasService", "CryptoUtil", "dep", "bt", dict(oa=-40)),
           ("CamerasService", "NotificationsService", "dep", "bt", dict(oa=40))],
    seqs=[
        ("Thêm camera (FR-13)",
         "Người thân thêm camera ở F11. Backend không thử kết nối khi lưu; dịch vụ AI lấy danh sách camera mỗi 60 s và báo ONLINE / "
         "OFFLINE. Path MediaMTX được khai ngay để xem trực tiếp được khi camera lên.",
         [("U", "Người thân", True), ("C", "CamerasController", False), ("S", "CamerasService", False), ("K", "Camera", False),
          ("X", "MediamtxUtil", False), ("MM", "MediaMTX", False)],
         [("m", "U", "C", "POST /elders/:id/cameras { name, roomLocation, rtspUrl }"), ("m", "C", "S", "create(user, elderId, dto)"),
          ("s", "S", "canAccessElder(user, elderId)"),
          ("m", "S", "K", "countDocuments({ elderId }) · exists({ elderId, name })"), ("r", "K", "S", "n, trùng tên?"),
          ("alt", "n ≥ CFG-14"), ("r", "S", "C", "CAMERA_LIMIT"), ("r", "C", "U", "409"),
          ("else", "trùng tên"), ("r", "S", "C", "VALIDATION_ERROR"), ("r", "C", "U", "400"),
          ("else", "hợp lệ"),
          ("m", "S", "K", "create({ rtspUrl: encrypt(rtspUrl), status: OFFLINE })"), ("r", "K", "S", "camera"),
          ("m", "S", "X", "setPath(cameraId, rtspUrl)"), ("m", "X", "MM", "POST /v3/config/paths/replace/cam_<id>"),
          ("r", "MM", "X", "200 (lỗi chỉ ghi log)"),
          ("r", "S", "C", "Camera (không có rtspUrl)"), ("r", "C", "U", "201 → F10"), ("end",)]),
        ("Xem trực tiếp camera (FR-41)",
         "Người thân (F12) hoặc nhân viên theo dõi (C05, C07) xin token xem 5 phút; app / CMS mở luồng HLS từ MediaMTX. MediaMTX hỏi "
         "backend /internal/live-auth ở mỗi yêu cầu, nên hết CFG-11 là luồng dừng.",
         [("U", "Người xem", True), ("C", "CamerasController", False), ("S", "CamerasService", False), ("K", "Camera", False),
          ("MM", "MediaMTX", False), ("IC", "InternalController", False)],
         [("m", "U", "C", "POST /cameras/:id/live"), ("m", "C", "S", "startLive(user, id)"),
          ("m", "S", "K", "findById(id)"), ("r", "K", "S", "camera"),
          ("s", "S", "canAccessElder(…, { health: true })"),
          ("alt", "enabled = false hoặc status ≠ ONLINE"), ("r", "S", "C", "LIVE_NOT_AVAILABLE"), ("r", "C", "U", "409"),
          ("else", "sẵn sàng"),
          ("s", "S", "jwt.sign({ purpose: 'live', cam: id }, CFG-11)"),
          ("r", "S", "C", "{ hlsUrl, expiresAt }"), ("r", "C", "U", "201"),
          ("m", "U", "MM", "GET /live/cam_<id>/index.m3u8?token="),
          ("m", "MM", "IC", "POST /internal/live-auth { action, path, query }"),
          ("s", "IC", "jwt.verify — purpose = live, path = cam_<id>"),
          ("r", "IC", "MM", "200 | 401"), ("r", "MM", "U", "luồng HLS"), ("end",)]),
    ],
    queries=[
        ("Danh sách camera — không bao giờ đọc rtspUrl (index { elderId })",
         "const cams = await Camera.find({ elderId }).select('-rtspUrl').lean();"),
        ("Camera cho dịch vụ AI: chỉ NCT có gói còn hiệu lực (QT-11)",
         "const now = new Date();\n"
         "const elderIds = await Subscription.distinct('elderId',\n"
         "  { status: 'ACTIVE', startDate: { $lte: now }, endDate: { $gt: now } });\n"
         "const cams = await Camera.find({ elderId: { $in: elderIds }, enabled: true }).lean();\n"
         "return cams.map((c) => ({ id: c._id, elderId: c.elderId, rtspUrl: decrypt(c.rtspUrl) }));"),
        ("Đổi trạng thái do AI báo — chỉ báo khi ONLINE → OFFLINE",
         "const prev = await Camera.findOneAndUpdate({ _id: id, status: { $ne: status } },\n"
         "  { $set: { status, statusChangedAt: now, lastSeenAt: now } });   // trả bản trước khi sửa\n"
         "if (prev && status === 'OFFLINE') await notificationsService.notifyFamilyOfElder(prev.elderId, 'DEVICE_OFFLINE');"),
        ("Chỉ mục", "cameras: { elderId: 1 } — giới hạn CFG-14 kiểm bằng countDocuments trong service"),
    ],
)

# =====================================================================================
# 6. wearables + heartRate
# =====================================================================================
WEARABLES = dict(
    key="wearables", title="Vòng tay & nhịp tim (nhóm wearables, heartRate)",
    intro=("Nhóm `wearables` hiện thực FR-14 Ghép / gỡ vòng tay ElderCare (nRF52840 + MAX30102 + MPU6050) cho NCT và phần kho vòng tay của "
           "FR-63 (Admin, mục 11); nhóm `heartRate` hiện thực FR-31 Nhận nhịp tim và phát hiện bất thường, FR-42 Biểu đồ / chỉ số mới "
           "nhất (kèm SpO2 tham khảo — chỉ hiển thị, không ngưỡng, không tạo sự cố — D-56). Cả hai cần gói Advanced còn hiệu lực (QT-11, PLAN_REQUIRED). Nhịp tim lưu ở collection time-series "
           "`heart_rate_readings` tự xóa sau CFG-08 (30 ngày); ngưỡng CFG-02 (< 45 / > 130) liên tục CFG-03 (2 phút) thì gọi "
           "incidents.raise(HEART_RATE). File: routes/wearables.routes.js, routes/heartRate.routes.js, controllers/wearables.controller.js, "
           "controllers/heartRate.controller.js, services/wearables.service.js, services/heartRate.service.js (kèm heartRate.test.js), "
           "models/Wearable.model.js, models/HeartRateReading.model.js."),
    classes=[
        C("WearablesRoutes", "routes", "routes/wearables.routes.js (#27, #28) + routes/heartRate.routes.js (#29, #30).",
          fields=[("POST /elders/:id/wearable", "#27 · FAMILY → WearablesController.pair."),
                  ("DELETE /elders/:id/wearable", "#28 · FAMILY → unpair."),
                  ("GET /elders/:id/heart-rate", "#29 · FAMILY, MONITOR → HeartRateController.series (?range=1h|24h|7d)."),
                  ("GET /elders/:id/heart-rate/latest", "#30 · FAMILY, MONITOR → latest.")]),
        C("WearablesController", "controller", "controllers/wearables.controller.js.",
          methods=[("+ pair(req, res): Promise<void>", "#27 → 201 Wearable."), ("+ unpair(req, res): Promise<void>", "#28 → 204.")]),
        C("HeartRateController", "controller", "controllers/heartRate.controller.js.",
          methods=[("+ series(req, res): Promise<void>", "#29 → {points: [{time, avg, min, max}], outOfRangeCount, low: 45, high: 130}."),
                   ("+ latest(req, res): Promise<void>", "#30 → {bpm, spo2, time, abnormal, wearable} | {bpm: null}.")]),
        C("WearablesService", "service", "services/wearables.service.js.",
          methods=[("+ pair(user: User, elderId: string, code: string): Promise<Wearable>",
                    "canAccessElder; activePlan.tier ≠ ADVANCED → PLAN_REQUIRED; findOneAndUpdate({code, status: IN_STOCK}, {ASSIGNED, elderId}) → null "
                    "hoặc E11000 (NCT đã có vòng) → WEARABLE_NOT_AVAILABLE."),
                   ("+ unpair(user: User, elderId: string): Promise<void>", "Vòng ASSIGNED của NCT → IN_STOCK, xóa elderId, battery, worn, lastSeenAt."),
                   ("+ adminList(q: {status, q, page, size}): Promise<Page<Wearable>>", "#69 — kèm elder {id, fullName}."),
                   ("+ adminCreate(dto: {code, model}): Promise<Wearable>", "#70 — status IN_STOCK; trùng mã → VALIDATION_ERROR."),
                   ("+ adminUpdate(id: string, action: MARK_BROKEN | RECALL | RESTOCK): Promise<Wearable>",
                    "#71 — RECALL gỡ khỏi NCT → IN_STOCK; RESTOCK: BROKEN → IN_STOCK; MARK_BROKEN mọi trạng thái → BROKEN (gỡ elderId).")]),
        C("HeartRateService", "service", "services/heartRate.service.js — nhận dữ liệu từ máy NCT và đọc cho biểu đồ.",
          methods=[("+ ingest(elder: Elder, readings: Reading[]): Promise<{accepted}>",
                    "plan.tier ≠ ADVANCED → PLAN_REQUIRED; không có vòng ASSIGNED → WEARABLE_NOT_AVAILABLE; insertMany bản worn = true (kèm spo2, null khi vòng chưa đo); cập nhật vòng "
                    "{battery, worn, lastSeenAt, offlineNotified: false}; pin < CFG-06 và chưa báo hôm nay → WEARABLE_LOW_BATTERY; isAbnormal → raise."),
                   ("+ series(user: User, elderId: string, range: '1h' | '24h' | '7d'): Promise<Series>",
                    "Advanced; $group theo $dateTrunc phút / 10 phút / giờ; outOfRangeCount."),
                   ("+ latest(elderId: string): Promise<Latest | null>", "Bản ghi mới nhất (bpm, spo2) + abnormal theo ngưỡng CFG-02 (chỉ xét bpm)."),
                   ("+ isAbnormal(rows: {bpm}[], opts?: {low, high, minCount}): 'LOW' | 'HIGH' | null",
                    "Hàm thuần (có heartRate.test.js): < minCount (6 bản ghi ≈ 2 phút × CFG-04) → null; mọi bpm < 45 → LOW; mọi bpm > 130 → HIGH.")]),
        BILLING("+ activePlan(elderId)"),
        INCIDENTS("+ raise(elderId, source, payload)"),
        C("Wearable", "model", "models/Wearable.model.js — collection wearables (LLD §1.7).",
          fields=[("code: String", "unique, EC-0001… = tên quảng bá BLE."), ("model: String", "vd nRF52840-MAX30102 v1."),
                  ("status: IN_STOCK | ASSIGNED | BROKEN", ""), ("elderId: ObjectId | null", "unique partial khi ASSIGNED."),
                  ("battery · worn · lastSeenAt", "Từ bản ghi mới nhất."), ("offlineNotified · lowBatteryNotifiedAt", "QT-10, CFG-06.")]),
        C("HeartRateReading", "model", "models/HeartRateReading.model.js — collection time-series heart_rate_readings (LLD §1.8), không có createdAt / updatedAt.",
          fields=[("time: Date", "timeField — thời điểm đo thật."), ("meta: {elderId, wearableId}", "metaField."),
                  ("bpm: Number", "20–250; chỉ lưu khi đang đeo."),
                  ("spo2: Number | null", "70–100 % hoặc null (vòng chưa đo được); chỉ hiển thị nhãn \"tham khảo\", không ngưỡng (D-56, CR-05).")]),
    ],
    grid=[[None, "WearablesRoutes", None],
          ["WearablesController", None, "HeartRateController"],
          ["WearablesService", "BillingService", "HeartRateService"],
          ["Wearable", "IncidentsService", "HeartRateReading"]],
    edges=[("WearablesRoutes", "WearablesController", "dep", "bt", dict(oa=-30)), ("WearablesRoutes", "HeartRateController", "dep", "bt", dict(oa=30)),
           ("WearablesController", "WearablesService", "dep", "v"), ("HeartRateController", "HeartRateService", "dep", "v"),
           ("WearablesService", "BillingService", "dep", "h"), ("HeartRateService", "BillingService", "dep", "h"),
           ("WearablesService", "Wearable", "dep", "v"), ("HeartRateService", "HeartRateReading", "dep", "v"),
           ("HeartRateService", "IncidentsService", "dep", "bt", dict(oa=-40))],
    seqs=[
        ("Ghép vòng tay cho NCT (FR-14)",
         "Người thân nhập hoặc quét mã in trên hộp vòng ở F13. Một lệnh cập nhật có điều kiện chuyển vòng IN_STOCK → ASSIGNED; "
         "unique partial index { elderId } bảo đảm mỗi NCT một vòng. Máy NCT nhận wearableCode ở lần GET /device/me kế tiếp và tự nối BLE.",
         [("U", "Người thân", True), ("C", "WearablesController", False), ("S", "WearablesService", False), ("B", "BillingService", False),
          ("W", "Wearable", False)],
         [("m", "U", "C", "POST /elders/:id/wearable { wearableCode }"), ("m", "C", "S", "pair(user, elderId, code)"),
          ("s", "S", "canAccessElder(user, elderId)"), ("m", "S", "B", "activePlan(elderId)"), ("r", "B", "S", "plan"),
          ("alt", "plan.tier ≠ ADVANCED"), ("r", "S", "C", "PLAN_REQUIRED"), ("r", "C", "U", "403"),
          ("else", "Advanced"),
          ("m", "S", "W", "findOneAndUpdate({ code, status: IN_STOCK }, { ASSIGNED, elderId })"), ("r", "W", "S", "wearable | null | E11000"),
          ("s", "S", "null / E11000 → WEARABLE_NOT_AVAILABLE (409)"),
          ("r", "S", "C", "Wearable"), ("r", "C", "U", "201 → F13"), ("end",)]),
        ("Nhận nhịp tim và phát hiện bất thường (FR-31)",
         "Dịch vụ nền máy NCT gửi đệm mỗi CFG-04 (gửi bù khi mất mạng, ≤ 360 bản ghi). Chỉ bản ghi đang đeo được lưu. Bất thường là "
         "toàn bộ bản ghi trong CFG-03 gần nhất cùng dưới 45 hoặc cùng trên 130.",
         [("D", "Máy NCT", True), ("DC", "DeviceController", False), ("H", "HeartRateService", False), ("B", "BillingService", False),
          ("W", "Wearable", False), ("HR", "HeartRateReading", False), ("IS", "IncidentsService", False)],
         [("m", "D", "DC", "POST /device/heart-rate { readings[] }"), ("m", "DC", "H", "ingest(elder, readings)"),
          ("m", "H", "B", "activePlan(elderId)"), ("r", "B", "H", "plan"),
          ("alt", "plan.tier ≠ ADVANCED"), ("r", "H", "DC", "PLAN_REQUIRED"), ("r", "DC", "D", "403 → bỏ đệm"),
          ("else", "Advanced"),
          ("m", "H", "W", "findOne({ elderId, status: ASSIGNED })"), ("r", "W", "H", "wearable"),
          ("m", "H", "HR", "insertMany(bản ghi worn = true, kèm spo2)"),
          ("m", "H", "W", "updateOne({ battery, worn, lastSeenAt, offlineNotified: false })"),
          ("s", "H", "pin < CFG-06, chưa báo hôm nay → WEARABLE_LOW_BATTERY"),
          ("m", "H", "HR", "find({ meta.elderId, time ≥ now − CFG-03 })"), ("r", "HR", "H", "rows"),
          ("s", "H", "isAbnormal(rows) → LOW | HIGH | null"),
          ("opt", "LOW hoặc HIGH"),
          ("m", "H", "IS", "raise(elderId, 'HEART_RATE', { series: rows })"), ("end",),
          ("r", "H", "DC", "{ accepted: n }"), ("r", "DC", "D", "200 → xóa đệm"), ("end",)]),
    ],
    queries=[
        ("Ghép vòng — một lệnh có điều kiện (index unique code + unique partial elderId)",
         "const w = await Wearable.findOneAndUpdate({ code, status: 'IN_STOCK' },\n"
         "  { $set: { status: 'ASSIGNED', elderId, offlineNotified: false } }, { new: true })\n"
         "  .catch((e) => { if (e.code === 11000) return null; throw e; });\n"
         "if (!w) throw new AppError('WEARABLE_NOT_AVAILABLE');"),
        ("Biểu đồ 24 giờ — gộp 10 phút (index { meta.elderId, time })",
         "await HeartRateReading.aggregate([\n"
         "  { $match: { 'meta.elderId': elderId, time: { $gte: from } } },\n"
         "  { $group: { _id: { $dateTrunc: { date: '$time', unit: 'minute', binSize: 10 } },\n"
         "              avg: { $avg: '$bpm' }, min: { $min: '$bpm' }, max: { $max: '$bpm' } } },\n"
         "  { $sort: { _id: 1 } }]);"),
        ("Quy tắc bất thường — hàm thuần, kiểm bằng heartRate.test.js",
         "function isAbnormal(rows, { low = 45, high = 130, minCount = 6 } = {}) {\n"
         "  if (rows.length < minCount) return null;\n"
         "  if (rows.every((r) => r.bpm < low)) return 'LOW';\n"
         "  if (rows.every((r) => r.bpm > high)) return 'HIGH';\n"
         "  return null;\n"
         "}"),
        ("Tạo collection time-series (một lần, scripts/seed.js)",
         "db.createCollection('heart_rate_readings', { timeseries: { timeField: 'time', metaField: 'meta',\n"
         "  granularity: 'seconds' }, expireAfterSeconds: 2592000 });   // CFG-08 = 30 ngày"),
        ("Chỉ mục", "wearables: { code: 1 } unique · { elderId: 1 } unique partial { status: 'ASSIGNED' }\n"
                    "heart_rate_readings: { 'meta.elderId': 1, time: -1 }"),
    ],
)

MODULES = [AUTH, ELDERS, DEVICE, RECORDS, CAMERAS, WEARABLES]
