"""SDS v2.1 (CR-03) — II. Code Designs, nhóm 7–12: billing, incidents, missions, notify, admin, internal (+ dịch vụ AI).
Nguồn: LLD v2.1.1 §1–§4, api-spec v2.1.1, SRS v2.1. Dựng bằng build_sds_cr03.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sds_a_engine import C
from sds_cr03_mods_a import R, ACCESS, CRYPTO, BILLING, INCIDENTS, NOTIFY

SOCKET = lambda *m: R("SocketHub", "socket", "socket/index.js", methods=[(s, "") for s in m])

# =====================================================================================
# 7. billing
# =====================================================================================
BILLING_M = dict(
    key="billing", title="Gói dịch vụ & thanh toán VNPay / MoMo (nhóm billing)",
    intro=("Nhóm `billing` hiện thực FR-20 Xem gói và lịch sử đăng ký, FR-21 Đăng ký gói Basic / Advanced (cả hai trả phí), FR-22 "
           "Kích hoạt gói qua IPN của VNPay / MoMo (sandbox) và FR-62 Admin quản lý gói. Hàm `activePlan(elderId)` là định nghĩa duy "
           "nhất của \"gói còn hiệu lực\" (QT-03), dùng ở toàn hệ thống. Đăng ký chép loại / thời hạn / số tiền từ gói lúc mua; gia "
           "hạn chỉ cùng loại và cộng dồn từ endDate muộn nhất (QT-04). IPN xử lý idempotent bằng cập nhật có điều kiện trong "
           "transaction. File: routes/billing.routes.js, routes/payments.routes.js, controllers/billing.controller.js, "
           "controllers/payments.controller.js, services/billing.service.js, utils/payment/vnpay.js, utils/payment/momo.js, "
           "models/ServicePackage.model.js, models/Subscription.model.js, models/Payment.model.js."),
    classes=[
        C("BillingRoutes", "routes", "routes/billing.routes.js (#31–#33) + routes/payments.routes.js (#34–#37); #66–#68 khai ở admin.routes.js.",
          fields=[("GET /packages", "#31 · requireUser('FAMILY') → listPackages."),
                  ("GET /elders/:id/subscriptions", "#32 · FAMILY → listSubscriptions."),
                  ("POST /elders/:id/subscriptions", "#33 · FAMILY · validate(acceptTerms, acceptCamera = true) → subscribe."),
                  ("GET /payments/:id", "#34 · FAMILY → getPayment (F17 hỏi mỗi 2 s ≤ 60 s)."),
                  ("GET /payments/vnpay/ipn", "#35 · GW (chữ ký trong tham số) → vnpayIpn."),
                  ("POST /payments/momo/ipn", "#36 · GW → momoIpn."),
                  ("GET /payments/return", "#37 · PUB → trang HTML \"Quay lại ứng dụng\", không đổi dữ liệu.")]),
        C("BillingController", "controller", "controllers/billing.controller.js.",
          methods=[("+ listPackages(req, res): Promise<void>", "#31 → Package[] (active, theo tier, price)."),
                   ("+ listSubscriptions(req, res): Promise<void>", "#32 → {plan, nextStartDate, items: Subscription[]}."),
                   ("+ subscribe(req, res): Promise<void>", "#33 → 201 {subscriptionId, paymentId, payUrl, startDate}."),
                   ("+ getPayment(req, res): Promise<void>", "#34 → Payment (status EXPIRED tính khi đọc).")]),
        C("PaymentsController", "controller", "controllers/payments.controller.js — không dùng envelope {data} (api-spec §1.3).",
          methods=[("+ vnpayIpn(req, res): Promise<void>", "#35 → 200 {RspCode, Message}."),
                   ("+ momoIpn(req, res): Promise<void>", "#36 → 204 (đã xử lý / trùng) hoặc 400 (sai chữ ký / số tiền)."),
                   ("+ returnPage(req, res): void", "#37 → HTML có link eldercare://payment-result?paymentId=….")]),
        C("BillingService", "service", "services/billing.service.js.",
          methods=[("+ activePlan(elderId: string): Promise<Plan | null>",
                    "subscriptions {elderId, ACTIVE, startDate ≤ now < endDate} → {tier, endDate, daysLeft = ceil((endDate − now) / 1 ngày)} | null."),
                   ("+ latestEndDate(elderId: string): Promise<Date | null>", "endDate lớn nhất của bản ACTIVE chưa hết (QT-04)."),
                   ("+ listPackages(): Promise<Package[]>", "service_packages active = true."),
                   ("+ listSubscriptions(user: User, elderId: string): Promise<SubscriptionList>",
                    "canAccessElder; $lookup payments (provider, status) và service_packages (name); nextStartDate = latestEndDate ?? hôm nay."),
                   ("+ subscribe(user: User, elderId: string, dto: SubscribeDto): Promise<SubscribeResult>",
                    "Gói inactive → PACKAGE_INACTIVE; có gói khác loại → SUBSCRIPTION_TIER_CONFLICT; tạo subscriptions + payments PENDING (orderId 20 ký tự "
                    "[A-Z0-9]); createPayUrl lỗi → cả hai FAILED, PAYMENT_GATEWAY_ERROR."),
                   ("+ getPayment(user: User, id: string): Promise<Payment>", "PENDING quá CFG-09 (15 phút) → trả EXPIRED."),
                   ("+ handleVnpayIpn(query: object): Promise<{RspCode, Message}>", "97 sai chữ ký · 01 không thấy đơn · 04 sai số tiền · 02 đã xử lý · 00 xác nhận."),
                   ("+ handleMomoIpn(body: object): Promise<number>", "Như VNPay; trả 204 / 400."),
                   ("- confirmPaid(orderId: string, txnId: string): Promise<boolean>",
                    "withTransaction: Payment PENDING → PAID (modifiedCount = 0 → đã xử lý); Subscription → ACTIVE, startDate = max(now, latestEndDate), "
                    "endDate = start + durationDays. Sau commit: SUBSCRIPTION_ACTIVE, emitElderUpdated (C13)."),
                   ("+ adminList · adminCreate · adminUpdate(…)", "#66–#68 — không đổi tier khi gói đã có người mua.")]),
        C("VnpayUtil", "util", "utils/payment/vnpay.js — VNPay sandbox 2.1.0.",
          methods=[("+ createPayUrl(p: {orderId, amount, ipAddr}): string", "vnp_Amount = amount × 100; ký HMAC-SHA512 trên tham số vnp_* đã sắp xếp."),
                   ("+ verify(query: object): boolean", "Tính lại HMAC-SHA512 (bỏ vnp_SecureHash) và so sánh.")]),
        C("MomoUtil", "util", "utils/payment/momo.js — MoMo sandbox, captureWallet.",
          methods=[("+ createPayUrl(p: {orderId, amount}): Promise<string>", "POST /v2/gateway/api/create, chữ ký HMAC-SHA256 → payUrl."),
                   ("+ verify(body: object): boolean", "HMAC-SHA256 theo thứ tự trường chuẩn MoMo.")]),
        C("ServicePackage", "model", "models/ServicePackage.model.js — collection service_packages (LLD §1.9).",
          fields=[("name: String", "2–50."), ("tier: BASIC | ADVANCED", ""), ("durationDays: Number", "1–365."),
                  ("price: Number", "VND, V-MONEY."), ("description: String", "Tùy chọn."), ("active: Boolean", "Đang bán.")]),
        C("Subscription", "model", "models/Subscription.model.js — collection subscriptions (LLD §1.10).",
          fields=[("elderId · packageId · purchasedBy: ObjectId", ""), ("tier · durationDays · amount", "Chép từ gói lúc mua."),
                  ("status: PENDING | ACTIVE | FAILED", ""), ("startDate · endDate: Date", "Đặt khi ACTIVE."),
                  ("consent: {termsAt, cameraAt}", "2 ô đồng ý ở F16.")]),
        C("Payment", "model", "models/Payment.model.js — collection payments (LLD §1.11).",
          fields=[("subscriptionId: ObjectId", "unique (1–1)."), ("elderId · userId: ObjectId", "Lọc / thống kê."),
                  ("provider: VNPAY | MOMO", ""), ("orderId: String", "unique, 20 ký tự."), ("amount: Number", "= subscription.amount."),
                  ("status: PENDING | PAID | FAILED", "EXPIRED tính khi đọc."), ("gatewayTxnId · paidAt", ""),
                  ("ipnLog: [{at, ok, code}]", "Không lưu dữ liệu thẻ / ví.")]),
    ],
    grid=[[None, "BillingRoutes", None],
          ["BillingController", None, "PaymentsController"],
          ["VnpayUtil", "BillingService", "MomoUtil"],
          ["ServicePackage", "Subscription", "Payment"]],
    edges=[("BillingRoutes", "BillingController", "dep", "bt", dict(oa=-30)), ("BillingRoutes", "PaymentsController", "dep", "bt", dict(oa=30)),
           ("BillingController", "BillingService", "dep", "bt", dict(ob=-30)), ("PaymentsController", "BillingService", "dep", "bt", dict(ob=30)),
           ("BillingService", "VnpayUtil", "dep", "h"), ("BillingService", "MomoUtil", "dep", "h"),
           ("BillingService", "Subscription", "dep", "v"), ("BillingService", "ServicePackage", "dep", "bt", dict(oa=-40)),
           ("BillingService", "Payment", "dep", "bt", dict(oa=40))],
    seqs=[
        ("Đăng ký gói và tạo giao dịch (FR-21, QT-04)",
         "Người thân chọn gói ở F16, tick 2 ô đồng ý, chọn VNPay hoặc MoMo. Backend chỉ tạo đơn PENDING và trả payUrl; gói chỉ kích "
         "hoạt khi IPN báo thành công (sequence 7.2). App mở trang cổng rồi F17 hỏi GET /payments/:id.",
         [("U", "Người thân", True), ("C", "BillingController", False), ("S", "BillingService", False), ("P", "ServicePackage", False),
          ("SB", "Subscription", False), ("PM", "Payment", False), ("G", "VnpayUtil", False)],
         [("m", "U", "C", "POST /elders/:id/subscriptions { packageId, provider, … }"), ("m", "C", "S", "subscribe(user, elderId, dto)"),
          ("s", "S", "canAccessElder(user, elderId)"), ("m", "S", "P", "findById(packageId)"), ("r", "P", "S", "package"),
          ("s", "S", "plan = activePlan(elderId)"),
          ("alt", "package.active = false"), ("r", "S", "C", "PACKAGE_INACTIVE"), ("r", "C", "U", "409"),
          ("else", "plan ≠ null và plan.tier ≠ package.tier"), ("r", "S", "C", "SUBSCRIPTION_TIER_CONFLICT"), ("r", "C", "U", "409"),
          ("else", "hợp lệ"),
          ("s", "S", "startDate = max(now, latestEndDate)"),
          ("m", "S", "SB", "create({ status: PENDING, tier, durationDays, amount, consent })"),
          ("m", "S", "PM", "create({ provider, orderId, amount, status: PENDING })"),
          ("m", "S", "G", "createPayUrl({ orderId, amount, ipAddr })"), ("r", "G", "S", "payUrl"),
          ("r", "S", "C", "{ subscriptionId, paymentId, payUrl, startDate }"), ("r", "C", "U", "201 → mở cổng, F17"), ("end",)]),
        ("Xử lý IPN VNPay (FR-22)",
         "VNPay gọi server-to-server. Mọi nhánh trả 200 kèm RspCode. Cập nhật Payment có điều kiện status = PENDING nên IPN gửi lặp "
         "chỉ kích hoạt gói một lần; gói và thanh toán đổi trong cùng transaction.",
         [("GW", "VNPay", True), ("PC", "PaymentsController", False), ("S", "BillingService", False), ("V", "VnpayUtil", False),
          ("PM", "Payment", False), ("SB", "Subscription", False), ("N", "NotificationsService", False)],
         [("m", "GW", "PC", "GET /payments/vnpay/ipn?vnp_*"), ("m", "PC", "S", "handleVnpayIpn(query)"),
          ("m", "S", "V", "verify(query)"), ("r", "V", "S", "true | false"),
          ("alt", "sai chữ ký"), ("r", "S", "PC", "{ RspCode: '97' }"),
          ("else", "không thấy đơn / lệch số tiền"), ("r", "S", "PC", "{ RspCode: '01' | '04' }"),
          ("else", "cổng báo thất bại"),
          ("m", "S", "PM", "updateOne({ orderId, PENDING }, { FAILED }) + subscription FAILED"), ("r", "S", "PC", "{ RspCode: '00' }"),
          ("else", "thanh toán thành công"),
          ("m", "S", "PM", "updateOne({ orderId, status: PENDING }, { PAID, paidAt, gatewayTxnId })"), ("r", "PM", "S", "modifiedCount"),
          ("s", "S", "modifiedCount = 0 → đã xử lý → '02'"),
          ("m", "S", "SB", "updateOne({ ACTIVE, startDate, endDate = start + durationDays })"),
          ("m", "S", "N", "sau commit: notify([userId], SUBSCRIPTION_ACTIVE)"),
          ("r", "S", "PC", "{ RspCode: '00' }"), ("end",),
          ("r", "PC", "GW", "200 { RspCode, Message }")]),
    ],
    queries=[
        ("Gói còn hiệu lực — định nghĩa duy nhất (QT-03, index { elderId, status, endDate })",
         "async function activePlan(elderId) {\n"
         "  const now = new Date();\n"
         "  const s = await Subscription.findOne({ elderId, status: 'ACTIVE', startDate: { $lte: now }, endDate: { $gt: now } })\n"
         "    .sort({ endDate: -1 }).lean();\n"
         "  return s && { tier: s.tier, endDate: s.endDate, daysLeft: Math.ceil((s.endDate - now) / 86_400_000) };\n"
         "}"),
        ("Ngày bắt đầu khi cộng dồn (QT-04)",
         "const last = await Subscription.findOne({ elderId, status: 'ACTIVE', endDate: { $gt: new Date() } })\n"
         "  .sort({ endDate: -1 }).select('endDate').lean();\n"
         "const startDate = last ? last.endDate : new Date();"),
        ("IPN thành công — idempotent trong transaction",
         "await mongoose.connection.transaction(async (session) => {\n"
         "  const r = await Payment.updateOne({ orderId, status: 'PENDING' },\n"
         "    { $set: { status: 'PAID', paidAt: new Date(), gatewayTxnId } }, { session });\n"
         "  if (r.modifiedCount === 0) { done = false; return; }        // IPN lặp → '02'\n"
         "  const start = (await latestEndDate(elderId)) ?? new Date();\n"
         "  await Subscription.updateOne({ _id: subscriptionId }, { $set: { status: 'ACTIVE', startDate: start,\n"
         "    endDate: new Date(start.getTime() + durationDays * 86_400_000) } }, { session });\n"
         "});"),
        ("Lịch sử đăng ký kèm cổng / trạng thái thanh toán (F15)",
         "Subscription.aggregate([{ $match: { elderId } }, { $sort: { createdAt: -1 } },\n"
         "  { $lookup: { from: 'payments', localField: '_id', foreignField: 'subscriptionId', as: 'payment' } },\n"
         "  { $lookup: { from: 'service_packages', localField: 'packageId', foreignField: '_id', as: 'pkg' } }]);"),
        ("Chỉ mục", "subscriptions: { elderId: 1, status: 1, endDate: -1 }\npayments: { subscriptionId: 1 } unique · { orderId: 1 } unique"),
    ],
)

# =====================================================================================
# 8. incidents
# =====================================================================================
INCIDENTS_M = dict(
    key="incidents", title="Sự cố & xử lý ở trung tâm (nhóm incidents)",
    intro=("Nhóm `incidents` hiện thực FR-43 Nhận cảnh báo realtime, FR-44 Xử lý sự cố (nhận xử lý, tạo sự cố thủ công, gọi xe ngoài, "
           "đóng), FR-45 Lịch sử sự cố và FR-46 Phản hồi của người thân (QT-17). Hàm `raise()` là cửa duy nhất tạo / gộp sự cố từ "
           "camera, nhịp tim, SOS, ngã vòng tay (QT-05, QT-11); unique partial index `{elderId}` khi status mở bảo đảm mỗi NCT chỉ một sự cố mở. "
           "Ảnh / clip camera lưu ở `media`, tải lên Cloudinary nền sau khi trả 201. Thay đổi phát qua Socket.IO tới CMS. File: "
           "routes/incidents.routes.js, controllers/incidents.controller.js, services/incidents.service.js, models/Incident.model.js, "
           "models/Media.model.js."),
    classes=[
        C("IncidentsRoutes", "routes", "routes/incidents.routes.js.",
          fields=[("GET /incidents · GET /incidents/:id", "#38, #39 · requireUser('FAMILY', 'MONITOR') → list, get."),
                  ("POST /incidents/:id/family-response", "#81 · FAMILY → familyRespond."),
                  ("POST /incidents", "#52 · requireUser('MONITOR') · validate(note bắt buộc) → createManual."),
                  ("POST /incidents/:id/start", "#53 · MONITOR → start."),
                  ("POST /incidents/:id/external-call", "#57 · MONITOR → recordExternal."),
                  ("POST /incidents/:id/close", "#58 · MONITOR → close.")]),
        C("IncidentsController", "controller", "controllers/incidents.controller.js — lọc trường theo vai trò (người thân không nhận note, timeline, medicalRecords).",
          methods=[("+ list(req, res): Promise<void>", "#38 → Page<IncidentSummary>."), ("+ get(req, res): Promise<void>", "#39 → Incident."),
                   ("+ familyRespond(req, res): Promise<void>", "#81 → Incident."),
                   ("+ createManual · start · recordExternal · close(req, res)", "#52, #53, #57, #58 → Incident.")]),
        C("IncidentsService", "service", "services/incidents.service.js (LLD §4.2, §4.4).",
          methods=[("+ raise(elderId: string, source: Source, payload: object): Promise<Incident | {noPlan}>",
                    "Không có gói → SOS: SOS_NO_PLAN cho người thân, trả {created: false, noPlan: true}. Có sự cố mở → gộp ($push sources, timeline MERGED; "
                    "SOS / WEARABLE_FALL cập nhật location; HEART_RATE đã có thì chỉ cập nhật heartRateSeries). Chưa có → create NEW, handledBy = elder.assignedTo; E11000 → "
                    "quay lại gộp; push INCIDENT_NEW người thân. Luôn emitIncidentNew."),
                   ("+ list(user: User, q: IncidentQuery): Promise<Page<IncidentSummary>>",
                    "FAMILY: NCT của mình; MONITOR: handledBy = mình, chưa phân công, và sự cố cũ của NCT đang giao cho mình; status = open → NEW | IN_PROGRESS."),
                   ("+ get(user: User, id: string): Promise<Incident>",
                    "canAccessIncident; ghép elder, media (URL ký CFG-15), missions; MONITOR thêm timeline, note, medicalRecords."),
                   ("+ createManual(user: User, dto: {elderId, note}): Promise<Incident>",
                    "Có sự cố mở → VALIDATION_ERROR (details.incidentId); tạo MANUAL, IN_PROGRESS, handledBy = user, startedAt; push INCIDENT_NEW người thân."),
                   ("+ start(user: User, id: string): Promise<Incident>",
                    "findOneAndUpdate({NEW, handledBy ∈ {user, null}}, {IN_PROGRESS, handledBy: user, startedAt}) → null: INCIDENT_CLOSED / FORBIDDEN."),
                   ("+ recordExternal(user: User, id: string, dto: ExternalCall): Promise<Incident>",
                    "Còn nhiệm vụ đang chạy → INCIDENT_HAS_ACTIVE_MISSION; CLOSED, result EXTERNAL; push INCIDENT_CLOSED (D-55)."),
                   ("+ close(user: User, id: string, note?: string): Promise<Incident>", "Cho cả NEW và IN_PROGRESS (FR-44); CLOSED, NO_ACTION; push INCIDENT_CLOSED."),
                   ("+ familyRespond(user: User, id: string, response: NEED_HELP | SELF_HANDLE): Promise<Incident>",
                    "QT-17: NEED_HELP ghi một lần; SELF_HANDLE trong transaction đóng FAMILY_HANDLED, hủy nhiệm vụ đang chạy (cancelledBy FAMILY), NV hiện trường → AVAILABLE."),
                   ("+ reassign(elderIds: string[], monitorId: string): Promise<void>", "Dùng cho admin.assign (FR-64): sự cố mở chuyển handledBy, timeline REASSIGNED."),
                   ("+ uploadWithRetry(media: Media, buffer: Buffer): Promise<void>", "3 lần, cách 5 s → READY + publicId hoặc FAILED (không chặn response).")]),
        C("Incident", "model", "models/Incident.model.js — collection incidents (LLD §1.12).",
          fields=[("elderId: ObjectId", "unique partial khi NEW | IN_PROGRESS."), ("source · sources[]", "CAMERA | HEART_RATE | SOS | WEARABLE_FALL | MANUAL; mọi phát hiện gộp."),
                  ("status: NEW | IN_PROGRESS | CLOSED", "QT-09."), ("result: NO_ACTION | RESCUED | EXTERNAL | FAMILY_HANDLED", ""),
                  ("familyResponse: NEED_HELP | SELF_HANDLE | null · familyRespondedAt", "QT-17."),
                  ("handledBy: ObjectId | null", "→ users MONITOR (QT-06)."), ("location · heartRateSeries · externalCall", ""),
                  ("note · timeline[]", "Chỉ trung tâm thấy."), ("startedAt · closedAt", "Thống kê FR-65.")]),
        C("Media", "model", "models/Media.model.js — collection media (LLD §1.13).",
          fields=[("incidentId · elderId: ObjectId", ""), ("type: IMAGE | VIDEO", ""), ("status: UPLOADING | READY | FAILED", ""),
                  ("publicId: String", "eldercare/incidents/<incidentId>."), ("capturedAt: Date", "")]),
        ACCESS("+ canAccessIncident(user, incidentId)"),
        SOCKET("+ emitIncidentNew(incident)", "+ emitIncidentUpdated(incident)"),
        BILLING("+ activePlan(elderId)"),
        NOTIFY("+ notify(userIds, type, refId)", "+ notifyDevice(elder, type, refId)"),
        R("RescueMission", "model", "models/RescueMission.model.js", fields=[("status: ASSIGNED | HANDLING | …", "")]),
    ],
    grid=[[None, "IncidentsRoutes", None],
          ["BillingService", "IncidentsController", "NotificationsService"],
          ["AccessUtil", "IncidentsService", "SocketHub"],
          ["Media", "Incident", "RescueMission"]],
    edges=[("IncidentsRoutes", "IncidentsController", "dep", "v"), ("IncidentsController", "IncidentsService", "dep", "v"),
           ("IncidentsService", "AccessUtil", "dep", "h"), ("IncidentsService", "SocketHub", "dep", "h"),
           ("IncidentsService", "Incident", "dep", "v"), ("IncidentsService", "Media", "dep", "bt", dict(oa=-40)),
           ("IncidentsService", "RescueMission", "dep", "bt", dict(oa=40)),
           ("IncidentsService", "BillingService", "dep", "tb", dict(oa=-40)),
           ("IncidentsService", "NotificationsService", "dep", "tb", dict(oa=40))],
    seqs=[
        ("raise — tạo hoặc gộp sự cố (QT-05, QT-11)",
         "Gọi từ /internal/detections (camera), heartRate.ingest và device.sos. Hai nguồn đến cùng lúc: lệnh create thứ hai vấp unique "
         "partial index (E11000) và chuyển sang nhánh gộp. Người thân chỉ nhận INCIDENT_NEW khi sự cố được tạo mới.",
         [("X", "Nguồn phát hiện", True), ("S", "IncidentsService", False), ("B", "BillingService", False), ("I", "Incident", False),
          ("N", "NotificationsService", False), ("SK", "SocketHub", False)],
         [("m", "X", "S", "raise(elderId, source, payload)"), ("m", "S", "B", "activePlan(elderId)"), ("r", "B", "S", "plan | null"),
          ("alt", "plan = null"),
          ("m", "S", "N", "source = SOS → notify([familyId], SOS_NO_PLAN)"), ("r", "S", "X", "{ created: false, noPlan: true }"),
          ("else", "có gói"),
          ("m", "S", "I", "findOne({ elderId, status: NEW | IN_PROGRESS })"), ("r", "I", "S", "open | null"),
          ("alt", "có sự cố mở"),
          ("m", "S", "I", "updateOne($push sources, timeline MERGED)"),
          ("else", "chưa có"),
          ("m", "S", "I", "create({ source, status: NEW, handledBy: assignedTo })"),
          ("s", "S", "E11000 → quay lại nhánh gộp"),
          ("m", "S", "N", "notify([familyId], INCIDENT_NEW, incidentId)"), ("end",),
          ("m", "S", "SK", "emitIncidentNew(incident)"), ("r", "S", "X", "incident"), ("end",)]),
        ("Nhân viên theo dõi nhận xử lý sự cố (FR-44)",
         "Bấm \"Xử lý\" ở C07. Một lệnh cập nhật có điều kiện: chỉ người được giao hoặc bất kỳ ai khi chưa phân công; hai người bấm "
         "cùng lúc thì người sau nhận FORBIDDEN (HLD SA-03).",
         [("U", "NV theo dõi", True), ("C", "IncidentsController", False), ("S", "IncidentsService", False), ("I", "Incident", False),
          ("SK", "SocketHub", False)],
         [("m", "U", "C", "POST /incidents/:id/start"), ("m", "C", "S", "start(user, id)"),
          ("m", "S", "I", "findOneAndUpdate({ NEW, handledBy ∈ {user, null} }, { IN_PROGRESS, startedAt })"), ("r", "I", "S", "incident | null"),
          ("alt", "null"),
          ("m", "S", "I", "findById(id).select('status')"), ("r", "I", "S", "status"),
          ("r", "S", "C", "INCIDENT_CLOSED | FORBIDDEN"), ("r", "C", "U", "409 / 403"),
          ("else", "thành công"),
          ("m", "S", "SK", "emitIncidentUpdated(incident)"),
          ("r", "S", "C", "Incident"), ("r", "C", "U", "200 → C07 hiện Điều người / Gọi xe / Đóng"), ("end",)]),
        ("Người thân phản hồi sự cố (FR-46, QT-17)",
         "F19 hiện 2 nút sau khi nhận push INCIDENT_NEW. Nhân viên theo dõi không phải chờ câu trả lời; nếu người thân chọn \"Tôi tự "
         "xử lý được\" sau khi đã điều người thì nhiệm vụ bị hủy và nhân viên hiện trường nhận MISSION_CANCELLED.",
         [("U", "Người thân", True), ("C", "IncidentsController", False), ("S", "IncidentsService", False), ("I", "Incident", False),
          ("M", "RescueMission", False), ("US", "User", False), ("N", "NotificationsService", False)],
         [("m", "U", "C", "POST /incidents/:id/family-response { response }"), ("m", "C", "S", "familyRespond(user, id, response)"),
          ("s", "S", "canAccessIncident(user, id)"),
          ("alt", "NEED_HELP"),
          ("m", "S", "I", "findOneAndUpdate({ ≠ CLOSED, familyResponse: null }, { familyResponse })"),
          ("r", "I", "S", "incident | null (đã trả lời → trả bản hiện tại)"),
          ("else", "SELF_HANDLE (withTransaction)"),
          ("m", "S", "I", "findOneAndUpdate({ ≠ CLOSED }, { CLOSED, FAMILY_HANDLED })"),
          ("m", "S", "M", "findOneAndUpdate({ ASSIGNED | HANDLING }, { CANCELLED, FAMILY })"), ("r", "M", "S", "mission | null"),
          ("m", "S", "US", "updateOne({ _id: responderId }, { AVAILABLE })"),
          ("m", "S", "N", "sau commit: MISSION_CANCELLED, notifyDevice INCIDENT_CLOSED"), ("end",),
          ("s", "S", "socket.emitIncidentUpdated(incident)"),
          ("r", "S", "C", "Incident"), ("r", "C", "U", "200 → F19")]),
    ],
    queries=[
        ("Danh sách sự cố của nhân viên theo dõi (FR-45, phân trang)",
         "const mine = await Elder.distinct('_id', { assignedTo: user._id });\n"
         "const filter = { $or: [{ handledBy: user._id }, { handledBy: null }, { elderId: { $in: mine } }],\n"
         "  ...(q.status === 'open' ? { status: { $in: ['NEW', 'IN_PROGRESS'] } } : q.status && { status: q.status }) };\n"
         "const items = await Incident.find(filter).sort({ createdAt: -1 }).skip((page - 1) * size).limit(size).lean();"),
        ("Tạo sự cố — unique partial index chặn sự cố mở thứ hai",
         "try {\n"
         "  incident = await Incident.create({ elderId, source, sources: [entry], status: 'NEW',\n"
         "    handledBy: elder.assignedTo ?? null, timeline: [{ at: now, actorId: null, action: 'CREATED' }] });\n"
         "} catch (e) {\n"
         "  if (e.code !== 11000) throw e;\n"
         "  incident = await merge(elderId, entry, payload);   // nguồn khác vừa tạo trước\n"
         "}"),
        ("Đóng sự cố — không cho đóng khi còn nhiệm vụ đang chạy",
         "if (await RescueMission.exists({ incidentId: id, status: { $in: ['ASSIGNED', 'HANDLING'] } }))\n"
         "  throw new AppError('INCIDENT_HAS_ACTIVE_MISSION');\n"
         "const inc = await Incident.findOneAndUpdate({ _id: id, status: { $ne: 'CLOSED' }, handledBy: user._id },\n"
         "  { $set: { status: 'CLOSED', result: 'NO_ACTION', closedAt: now },\n"
         "    $push: { timeline: { at: now, actorId: user._id, action: 'CLOSED', detail: note } } }, { new: true });\n"
         "if (!inc) throw new AppError('INCIDENT_CLOSED');"),
        ("Chỉ mục", "incidents: { elderId: 1 } unique partial { status: { $in: ['NEW', 'IN_PROGRESS'] } } ·\n"
                    "           { handledBy: 1, status: 1 } · { elderId: 1, createdAt: -1 } · { status: 1, createdAt: -1 }"),
    ],
)

# =====================================================================================
# 9. missions
# =====================================================================================
MISSIONS = dict(
    key="missions", title="Nhiệm vụ cứu hộ & nhân viên hiện trường (nhóm missions)",
    intro=("Nhóm `missions` hiện thực phần điều người của FR-44 (danh sách nhân viên hiện trường rảnh, giao, hủy nhiệm vụ) và FR-50 "
           "Rảnh / Bận, FR-51 Xem nhiệm vụ, FR-52 Cập nhật nhiệm vụ ASSIGNED → HANDLING → COMPLETED, FR-53 Lịch sử của nhân viên "
           "hiện trường (Chế độ nhân viên hiện trường R01–R03 trong app). Ràng buộc đồng thời nằm ở DB: chuyển AVAILABLE → BUSY bằng "
           "một lệnh có điều kiện (QT-07) và hai unique partial index trên rescue_missions (một nhiệm vụ đang chạy / người và / sự cố). "
           "File: routes/missions.routes.js, controllers/missions.controller.js, services/missions.service.js, models/RescueMission.model.js."),
    classes=[
        C("MissionsRoutes", "routes", "routes/missions.routes.js.",
          fields=[("PUT /responder/availability", "#47 · requireUser('RESPONDER') → setAvailability."),
                  ("GET /responder/missions", "#48 · RESPONDER → listForResponder (?status=active|history)."),
                  ("GET /missions/:id", "#49 · requireUser('RESPONDER', 'MONITOR') → get."),
                  ("PUT /missions/:id/status", "#50 · RESPONDER → updateStatus."),
                  ("GET /responders/available", "#54 · requireUser('MONITOR') → listAvailable."),
                  ("POST /incidents/:id/missions", "#55 · MONITOR → dispatch."),
                  ("POST /missions/:id/cancel", "#56 · MONITOR · validate(reason 1–500) → cancel.")]),
        C("MissionsController", "controller", "controllers/missions.controller.js.",
          methods=[("+ setAvailability(req, res): Promise<void>", "#47 → Me."),
                   ("+ listForResponder(req, res): Promise<void>", "#48 → active: MissionDetail[] (0–1) · history: Page<Mission>."),
                   ("+ get(req, res) · updateStatus(req, res): Promise<void>", "#49, #50 → MissionDetail."),
                   ("+ listAvailable(req, res): Promise<void>", "#54 → [{id, fullName, phone}]."),
                   ("+ dispatch(req, res) · cancel(req, res): Promise<void>", "#55 → 201 Mission · #56 → Mission.")]),
        C("MissionsService", "service", "services/missions.service.js (LLD §4.4).",
          methods=[("+ setAvailability(user: User, a: AVAILABLE | BUSY): Promise<Me>", "Sang AVAILABLE khi còn nhiệm vụ đang chạy → RESPONDER_HAS_ACTIVE_MISSION."),
                   ("+ listAvailable(): Promise<Responder[]>", "users RESPONDER, ACTIVE, AVAILABLE + profiles.fullName."),
                   ("+ dispatch(user: User, incidentId: string, responderId: string): Promise<Mission>",
                    "withTransaction: sự cố IN_PROGRESS và handledBy = user (khác → INCIDENT_CLOSED / FORBIDDEN); responder AVAILABLE → BUSY có điều kiện (null → "
                    "RESPONDER_NOT_AVAILABLE); create ASSIGNED (E11000 → INCIDENT_HAS_ACTIVE_MISSION); timeline DISPATCHED. Sau commit: MISSION_ASSIGNED, "
                    "INCIDENT_DISPATCHED (người thân + máy NCT), emitIncidentUpdated."),
                   ("+ cancel(user: User, id: string, reason: string): Promise<Mission>",
                    "Chỉ MONITOR là handledBy; ASSIGNED | HANDLING → CANCELLED (cancelledBy MONITOR), responder → AVAILABLE, MISSION_CANCELLED; khác → MISSION_INVALID_TRANSITION."),
                   ("+ updateStatus(user: User, id: string, status: HANDLING | COMPLETED, note?: string): Promise<MissionDetail>",
                    "Bảng chuyển {ASSIGNED: HANDLING, HANDLING: COMPLETED}; sai → MISSION_INVALID_TRANSITION {current}. COMPLETED: responder AVAILABLE, sự cố CLOSED "
                    "RESCUED (cùng transaction); push INCIDENT_CLOSED."),
                   ("+ listForResponder(user: User, status: 'active' | 'history', page): Promise<…>", "Theo index { responderId, createdAt }."),
                   ("+ get(user: User, id: string): Promise<MissionDetail>",
                    "canAccessMission; ghép elder (địa chỉ, SĐT), location, medicalNotes chỉ ALLERGY / CHRONIC (giải mã).")]),
        C("RescueMission", "model", "models/RescueMission.model.js — collection rescue_missions (LLD §1.14).",
          fields=[("incidentId · elderId: ObjectId", "Incident 1–N theo thời gian."), ("responderId: ObjectId", "→ users RESPONDER."),
                  ("assignedBy: ObjectId", "→ users MONITOR."), ("status: ASSIGNED | HANDLING | COMPLETED | CANCELLED", "QT-08."),
                  ("assignedAt · handlingAt · completedAt · cancelledAt", ""), ("cancelledBy: MONITOR | FAMILY · cancelReason", ""),
                  ("note: String", "Ghi chú khi hoàn tất.")]),
        ACCESS("+ canAccessMission(user, missionId)"),
        NOTIFY("+ notify(userIds, type, refId)", "+ notifyDevice(elder, type, refId)"),
        R("User", "model", "models/User.model.js", fields=[("availability: AVAILABLE | BUSY", "")]),
        R("Incident", "model", "models/Incident.model.js", fields=[("status · handledBy · timeline", "")]),
    ],
    grid=[[None, "MissionsRoutes", None],
          [None, "MissionsController", None],
          ["AccessUtil", "MissionsService", "NotificationsService"],
          ["User", "RescueMission", "Incident"]],
    edges=[("MissionsRoutes", "MissionsController", "dep", "v"), ("MissionsController", "MissionsService", "dep", "v"),
           ("MissionsService", "AccessUtil", "dep", "h"), ("MissionsService", "NotificationsService", "dep", "h"),
           ("MissionsService", "RescueMission", "dep", "v"), ("MissionsService", "User", "dep", "bt", dict(oa=-40)),
           ("MissionsService", "Incident", "dep", "bt", dict(oa=40))],
    seqs=[
        ("Điều nhân viên hiện trường (FR-44, QT-07)",
         "NV theo dõi chọn người ở C07 (danh sách #54). Cả ba bước nằm trong một transaction: nếu tạo nhiệm vụ vấp index "
         "\"một nhiệm vụ đang chạy / sự cố\" thì việc chuyển người sang BUSY cũng bị hoàn tác.",
         [("U", "NV theo dõi", True), ("C", "MissionsController", False), ("S", "MissionsService", False), ("I", "Incident", False),
          ("US", "User", False), ("M", "RescueMission", False), ("N", "NotificationsService", False)],
         [("m", "U", "C", "POST /incidents/:id/missions { responderId }"), ("m", "C", "S", "dispatch(user, incidentId, responderId)"),
          ("s", "S", "session.withTransaction()"),
          ("m", "S", "I", "findOne({ _id, status: IN_PROGRESS, handledBy: user })"), ("r", "I", "S", "incident | null"),
          ("alt", "null"), ("r", "S", "C", "INCIDENT_CLOSED | FORBIDDEN"), ("r", "C", "U", "409 / 403"),
          ("else", "sự cố hợp lệ"),
          ("m", "S", "US", "findOneAndUpdate({ RESPONDER, ACTIVE, AVAILABLE }, { BUSY })"), ("r", "US", "S", "responder | null"),
          ("s", "S", "null → RESPONDER_NOT_AVAILABLE (409)"),
          ("m", "S", "M", "create({ incidentId, responderId, assignedBy, ASSIGNED })"),
          ("s", "S", "E11000 → INCIDENT_HAS_ACTIVE_MISSION, hủy transaction"),
          ("m", "S", "I", "updateOne($push timeline DISPATCHED)"),
          ("m", "S", "N", "sau commit: MISSION_ASSIGNED, INCIDENT_DISPATCHED"),
          ("r", "S", "C", "Mission"), ("r", "C", "U", "201 → C07"), ("end",)]),
        ("Nhân viên hiện trường cập nhật nhiệm vụ (FR-52, QT-08)",
         "R02 có một nút theo trạng thái: \"Bắt đầu xử lý\" (ASSIGNED → HANDLING) rồi \"Hoàn tất\" (HANDLING → COMPLETED). Nhiệm vụ đã bị "
         "hủy thì cập nhật có điều kiện trả null và app hiện \"Nhiệm vụ đã bị hủy\".",
         [("R", "NV hiện trường", True), ("C", "MissionsController", False), ("S", "MissionsService", False), ("M", "RescueMission", False),
          ("US", "User", False), ("I", "Incident", False), ("N", "NotificationsService", False)],
         [("m", "R", "C", "PUT /missions/:id/status { status, note? }"), ("m", "C", "S", "updateStatus(user, id, status, note)"),
          ("m", "S", "M", "findOneAndUpdate({ _id, responderId: user, status: prev(status) }, { status, …At })"),
          ("r", "M", "S", "mission | null"),
          ("alt", "null"), ("r", "S", "C", "MISSION_INVALID_TRANSITION { current }"), ("r", "C", "R", "409"),
          ("else", "status = HANDLING"), ("r", "S", "C", "MissionDetail"), ("r", "C", "R", "200 → R02"),
          ("else", "status = COMPLETED (cùng transaction)"),
          ("m", "S", "US", "updateOne({ availability: AVAILABLE })"),
          ("m", "S", "I", "updateOne({ CLOSED, result: RESCUED, closedAt })"),
          ("m", "S", "N", "sau commit: INCIDENT_CLOSED (người thân + máy NCT)"),
          ("r", "S", "C", "MissionDetail"), ("r", "C", "R", "200 → R01"), ("end",)]),
    ],
    queries=[
        ("Giữ người: AVAILABLE → BUSY bằng một lệnh có điều kiện (QT-07)",
         "const r = await User.findOneAndUpdate(\n"
         "  { _id: responderId, role: 'RESPONDER', status: 'ACTIVE', availability: 'AVAILABLE' },\n"
         "  { $set: { availability: 'BUSY' } }, { session, new: true });\n"
         "if (!r) throw new AppError('RESPONDER_NOT_AVAILABLE');"),
        ("Chuyển trạng thái nhiệm vụ đúng thứ tự",
         "const PREV = { HANDLING: 'ASSIGNED', COMPLETED: 'HANDLING' };\n"
         "const m = await RescueMission.findOneAndUpdate({ _id: id, responderId: user._id, status: PREV[status] },\n"
         "  { $set: { status, [status === 'HANDLING' ? 'handlingAt' : 'completedAt']: now, ...(note && { note }) } },\n"
         "  { new: true, session });"),
        ("Nhân viên hiện trường rảnh kèm họ tên (index { role, status, availability })",
         "User.aggregate([{ $match: { role: 'RESPONDER', status: 'ACTIVE', availability: 'AVAILABLE' } },\n"
         "  { $lookup: { from: 'profiles', localField: '_id', foreignField: 'userId', as: 'p' } },\n"
         "  { $project: { phone: 1, fullName: { $first: '$p.fullName' } } }]);"),
        ("Chỉ mục (ràng buộc ở DB thay cho code)",
         "rescue_missions: { responderId: 1 } unique partial { status: { $in: ['ASSIGNED', 'HANDLING'] } }\n"
         "                 { incidentId: 1 }  unique partial { status: { $in: ['ASSIGNED', 'HANDLING'] } }\n"
         "                 { responderId: 1, createdAt: -1 }"),
    ],
)

# =====================================================================================
# 10. notify
# =====================================================================================
NOTIFY_M = dict(
    key="notify", title="Thông báo, realtime & giám sát thiết bị (nhóm notifications, socket, jobs)",
    intro=("Nhóm này gom các cơ chế phát tin: FR-55 Thông báo trong app (collection `notifications` + push FCM qua một hàm "
           "`utils/push.js` — D-50), FR-43 realtime cho Web CMS (Socket.IO namespace /cms, phòng user:<id> và monitors) và FR-33 "
           "báo mất kết nối vòng tay / máy NCT bằng `jobs/deviceMonitor.js` — việc định kỳ duy nhất của hệ thống (60 s). Push chỉ mang "
           "type + mã, câu chung không chứa PII (QT-15). File: routes/notifications.routes.js, controllers/notifications.controller.js, "
           "services/notifications.service.js, utils/push.js, socket/index.js, jobs/deviceMonitor.js, models/Notification.model.js."),
    classes=[
        C("NotificationsRoutes", "routes", "routes/notifications.routes.js (#40, #41).",
          fields=[("GET /notifications", "#40 · requireUser('FAMILY', 'RESPONDER') → list (phân trang, kèm unreadCount)."),
                  ("PUT /notifications/:id/read", "#41 · FAMILY, RESPONDER → markRead (id = all: đánh dấu tất cả).")]),
        C("NotificationsController", "controller", "controllers/notifications.controller.js.",
          methods=[("+ list(req, res): Promise<void>", "#40 → {items, page, size, total, unreadCount}."), ("+ markRead(req, res): Promise<void>", "#41 → 204.")]),
        C("NotificationsService", "service", "services/notifications.service.js — mọi service gọi vào đây để báo người dùng app.",
          methods=[("+ notify(userIds: string[], type: NotiType, refId: string): Promise<void>",
                    "title / content = câu chung theo type (api-spec §5); insertMany notifications; lấy fcmTokens → push.send; $pull token hỏng. Lỗi FCM chỉ ghi log."),
                   ("+ notifyDevice(elder: Elder, type: NotiType, refId: string): Promise<void>",
                    "Push tới elder.device.fcmToken (INCIDENT_DISPATCHED, INCIDENT_CLOSED); không lưu bản ghi (máy NCT không có hộp thư)."),
                   ("+ notifyFamilyOfElder(elderId: string, type: NotiType): Promise<void>", "Tìm familyId của NCT → notify([familyId], type, elderId)."),
                   ("+ list(user: User, page: number, size: number): Promise<Page<Notification>>", "Mới trước + unreadCount."),
                   ("+ markRead(user: User, id: string | 'all'): Promise<void>", "readAt = now; chỉ bản ghi của user.")]),
        C("PushUtil", "util", "utils/push.js — một hàm, không retry, không hàng đợi (D-50).",
          methods=[("+ send(tokens: string[], msg: {type, id, title}): Promise<string[]>",
                    "admin.messaging().sendEachForMulticast({tokens, notification: {title, body}, data: {type, id}, android: {priority: 'high'}}); "
                    "trả danh sách token lỗi registration-token-not-registered.")]),
        C("SocketHub", "socket", "socket/index.js — Socket.IO namespace /cms (api-spec §4); CMS chỉ nhận, không gửi sự kiện.",
          methods=[("+ init(httpServer: Server): void", "io.of('/cms').use(kiểm token như requireUser('MONITOR', 'ADMIN')); khi kết nối join user:<id>, MONITOR thêm monitors."),
                   ("+ emitIncidentNew(incident: Incident): void", "'incident.new' {incidentId, elderId} → handledBy ? user:<handledBy> : monitors."),
                   ("+ emitIncidentUpdated(incident: Incident, oldHandler?: string): void", "'incident.updated' như trên + phòng người xử lý cũ khi đổi phân công."),
                   ("+ emitElderUpdated(elder: Elder): void", "'elder.updated' {elderId} → assignedTo ? user:<assignedTo> : monitors.")]),
        C("DeviceMonitorJob", "job", "jobs/deviceMonitor.js — setInterval 60 s, khởi động trong server.js (LLD §4.8).",
          methods=[("+ start(): void", "setInterval(tick, 60_000)."),
                   ("- tick(): Promise<void>",
                    "Vòng tay ASSIGNED và máy NCT có lastSeenAt cũ hơn CFG-05 (2 phút), offlineNotified = false → notifyFamilyOfElder(DEVICE_OFFLINE), "
                    "đặt offlineNotified = true. Camera không qua job (cameras.setStatus báo ngay).")]),
        C("Notification", "model", "models/Notification.model.js — collection notifications (LLD §1.15).",
          fields=[("userId: ObjectId", "Người thân / NV hiện trường."), ("type: NotiType", "SRS §3.4."),
                  ("refId: ObjectId", "incidentId / missionId / elderId / subscriptionId."), ("title · content: String", "Không PII (QT-15)."),
                  ("readAt: Date | null", "")]),
        R("User", "model", "models/User.model.js", fields=[("fcmTokens: [String]", "")]),
    ],
    grid=[[None, "NotificationsRoutes", "DeviceMonitorJob"],
          [None, "NotificationsController", None],
          ["PushUtil", "NotificationsService", "SocketHub"],
          ["Notification", "User", None]],
    edges=[("NotificationsRoutes", "NotificationsController", "dep", "v"), ("NotificationsController", "NotificationsService", "dep", "v"),
           ("DeviceMonitorJob", "NotificationsService", "dep", "bt", dict(ob=40)),
           ("NotificationsService", "PushUtil", "dep", "h"), ("NotificationsService", "User", "dep", "v"),
           ("NotificationsService", "Notification", "dep", "bt", dict(oa=-40)),
           ("SocketHub", "User", "dep", "bt", dict(ob=40))],
    seqs=[
        ("Gửi thông báo cho người dùng app (notify)",
         "Mọi service (incidents, missions, billing, cameras, heartRate, deviceMonitor) gọi notify sau khi transaction đã commit. Bản ghi "
         "lưu trước để màn F20 / hộp thư luôn có dữ liệu kể cả khi FCM lỗi; token FCM đã hủy được dọn khỏi users.",
         [("X", "Service gọi", True), ("N", "NotificationsService", False), ("NM", "Notification", False), ("US", "User", False),
          ("P", "PushUtil", False), ("F", "FCM", False)],
         [("m", "X", "N", "notify(userIds, type, refId)"), ("s", "N", "title, content = câu chung theo type"),
          ("m", "N", "NM", "insertMany([{ userId, type, refId, title, content }])"),
          ("m", "N", "US", "find({ _id: { $in: userIds } }).select('fcmTokens')"), ("r", "US", "N", "tokens"),
          ("m", "N", "P", "send(tokens, { type, id: refId, title })"),
          ("m", "P", "F", "sendEachForMulticast({ tokens, notification, data })"), ("r", "F", "P", "responses[]"),
          ("r", "P", "N", "badTokens"),
          ("opt", "có token hỏng"), ("m", "N", "US", "updateMany({ $pull: { fcmTokens: { $in: badTokens } } })"), ("end",),
          ("r", "N", "X", "void (lỗi FCM không chặn nghiệp vụ)")]),
        ("Phát hiện vòng tay / máy NCT mất kết nối (FR-33, QT-10)",
         "Trạng thái ONLINE / OFFLINE tính khi đọc từ lastSeenAt; job chỉ lo bắn DEVICE_OFFLINE đúng một lần cho mỗi lần mất kết nối. "
         "Có dữ liệu mới (heart-rate, GET /device/me) thì cờ offlineNotified được đặt lại false.",
         [("J", "DeviceMonitorJob", False), ("W", "Wearable", False), ("E", "Elder", False), ("N", "NotificationsService", False)],
         [("loop", "mỗi 60 s"),
          ("m", "J", "W", "find({ ASSIGNED, lastSeenAt < now − CFG-05, offlineNotified: false })"), ("r", "W", "J", "bands[]"),
          ("m", "J", "N", "notifyFamilyOfElder(elderId, DEVICE_OFFLINE)"), ("m", "J", "W", "updateOne({ offlineNotified: true })"),
          ("m", "J", "E", "find({ device.lastSeenAt < cutoff, device.offlineNotified: false })"), ("r", "E", "J", "elders[]"),
          ("m", "J", "N", "notifyFamilyOfElder(elderId, DEVICE_OFFLINE)"), ("m", "J", "E", "updateOne({ 'device.offlineNotified': true })"),
          ("end",)]),
    ],
    queries=[
        ("Hộp thư thông báo + số chưa đọc (index { userId, createdAt })",
         "const [items, total, unreadCount] = await Promise.all([\n"
         "  Notification.find({ userId }).sort({ createdAt: -1 }).skip((page - 1) * size).limit(size).lean(),\n"
         "  Notification.countDocuments({ userId }),\n"
         "  Notification.countDocuments({ userId, readAt: null })]);"),
        ("Đánh dấu tất cả đã đọc", "await Notification.updateMany({ userId, readAt: null }, { $set: { readAt: new Date() } });"),
        ("Phòng Socket.IO và phát sự kiện",
         "io.of('/cms').use(verifyCmsToken).on('connection', (s) => {\n"
         "  s.join('user:' + s.user._id);\n"
         "  if (s.user.role === 'MONITOR') s.join('monitors');\n"
         "});\n"
         "const emitIncidentNew = (inc) => io.of('/cms').to(inc.handledBy ? 'user:' + inc.handledBy : 'monitors')\n"
         "  .emit('incident.new', { incidentId: inc._id, elderId: inc.elderId });"),
        ("Chỉ mục", "notifications: { userId: 1, createdAt: -1 }"),
    ],
)

# =====================================================================================
# 11. admin
# =====================================================================================
ADMIN = dict(
    key="admin", title="Quản trị Web CMS (nhóm admin)",
    intro=("Nhóm `admin` hiện thực các chức năng của Admin trên Web CMS: FR-60 Xem / khóa tài khoản người thân, FR-61 Quản lý tài "
           "khoản nhân sự (nhân viên theo dõi, nhân viên hiện trường, Admin — mật khẩu tạm 12 ký tự hiện một lần, QT-13), FR-62 Gói "
           "dịch vụ (gọi billing), FR-63 Kho vòng tay và danh sách camera (gọi wearables, cameras), FR-64 Phân công NCT cho nhân viên "
           "theo dõi (QT-06, QT-14) và FR-65 Thống kê / xuất CSV. Admin không xem camera, nhịp tim, hồ sơ y tế (QT-02). Mọi route "
           "requireUser('ADMIN'). File: routes/admin.routes.js, controllers/admin.controller.js, services/admin.service.js."),
    classes=[
        C("AdminRoutes", "routes", "routes/admin.routes.js (#59–#76), mọi route requireUser('ADMIN').",
          fields=[("GET · POST /admin/users · GET · PUT /admin/users/:id", "#59, #60, #65, #61 → listUsers, createUser, getUser, updateUser."),
                  ("POST /admin/users/:id/lock · unlock · reset-password", "#62–#64."),
                  ("GET · POST /admin/packages · PUT /admin/packages/:id", "#66–#68 → BillingService.admin*."),
                  ("GET · POST /admin/wearables · PUT /admin/wearables/:id", "#69–#71 → WearablesService.admin*."),
                  ("GET /admin/cameras", "#72 → listCameras (không có luồng xem)."),
                  ("GET /admin/elders · PUT /admin/elders/assign", "#73, #74 → listElders, assign."),
                  ("GET /admin/stats · GET /admin/stats/export", "#75, #76 → stats, exportCsv.")]),
        C("AdminController", "controller", "controllers/admin.controller.js — gọi AdminService; gói và vòng tay gọi thẳng service sở hữu.",
          methods=[("+ listUsers · getUser · createUser · updateUser(req, res)", "#59, #65, #60, #61."),
                   ("+ lock · unlock · resetPassword(req, res)", "#62–#64."),
                   ("+ packages · wearables · listCameras(req, res)", "#66–#72."),
                   ("+ listElders · assign(req, res)", "#73, #74."),
                   ("+ stats · exportCsv(req, res)", "#75 → JSON · #76 → text/csv; charset=utf-8 có BOM.")]),
        C("AdminService", "service", "services/admin.service.js.",
          methods=[("+ listUsers(q: {role, q, status, page, size}): Promise<Page<AdminUser>>", "users + profiles; MONITOR kèm assignedCount, RESPONDER kèm availability."),
                   ("+ createUser(dto: {role, fullName, phone}): Promise<{user, tempPassword}>",
                    "role ∈ MONITOR | RESPONDER | ADMIN; mật khẩu tạm 12 ký tự, mustChangePassword = true; RESPONDER availability BUSY; trùng SĐT → AUTH_PHONE_EXISTS."),
                   ("+ updateUser(id: string, dto: {fullName}): Promise<AdminUser>", "Chỉ đổi họ tên (profiles)."),
                   ("+ lock(admin: User, id: string, reason: string): Promise<AdminUser>",
                    "Tự khóa mình / Admin ACTIVE cuối cùng → FORBIDDEN; status LOCKED, lockReason, tokenVersion++; NV hiện trường đang có nhiệm vụ vẫn khóa."),
                   ("+ unlock(id: string): Promise<AdminUser>", "status ACTIVE, failedLogins 0."),
                   ("+ resetPassword(id: string): Promise<{tempPassword}>", "QT-13; tokenVersion++."),
                   ("+ listElders(q: {assigned, monitorId, page}): Promise<Page<AdminElder>>",
                    "assigned = false: assignedTo rỗng hoặc trỏ MONITOR LOCKED, và activePlan ≠ null (needsReassign)."),
                   ("+ assign(elderIds: string[], monitorId: string): Promise<{updated}>",
                    "Người nhận phải MONITOR ACTIVE (khác → VALIDATION_ERROR); Elder.updateMany assignedTo; incidents.reassign; socket incident.new / updated, elder.updated."),
                   ("+ stats(from: Date, to: Date): Promise<Stats>",
                    "families, elders, activePlans; revenue theo ngày / tier / cổng; incidents bySource, byResult (gồm FAMILY_HANDLED); timeToStart, timeToClose "
                    "(avg, p90); missions."),
                   ("+ exportCsv(from, to, type: payments | incidents | missions): Promise<string>", "CSV UTF-8 có BOM cho Excel.")]),
        BILLING("+ adminList()", "+ adminCreate(dto)", "+ adminUpdate(id, dto)"),
        R("WearablesService", "service", "services/wearables.service.js", methods=[("+ adminList(q)", ""), ("+ adminCreate(dto)", ""), ("+ adminUpdate(id, action)", "")]),
        INCIDENTS("+ reassign(elderIds, monitorId)"),
        SOCKET("+ emitElderUpdated(elder)"),
        R("User", "model", "models/User.model.js", fields=[("role · status · tokenVersion", "")]),
        R("Elder", "model", "models/Elder.model.js", fields=[("assignedTo: ObjectId | null", "")]),
        R("Payment", "model", "models/Payment.model.js", fields=[("status · amount · paidAt", "")]),
    ],
    grid=[[None, "AdminRoutes", None],
          ["BillingService", "AdminController", "WearablesService"],
          ["IncidentsService", "AdminService", "SocketHub"],
          ["User", "Elder", "Payment"]],
    edges=[("AdminRoutes", "AdminController", "dep", "v"), ("AdminController", "BillingService", "dep", "h"),
           ("AdminController", "WearablesService", "dep", "h"), ("AdminController", "AdminService", "dep", "v"),
           ("AdminService", "IncidentsService", "dep", "h"), ("AdminService", "SocketHub", "dep", "h"),
           ("AdminService", "Elder", "dep", "v"), ("AdminService", "User", "dep", "bt", dict(oa=-40)),
           ("AdminService", "Payment", "dep", "bt", dict(oa=40))],
    seqs=[
        ("Tạo tài khoản nhân sự (FR-61, QT-13)",
         "Admin tạo nhân viên theo dõi, nhân viên hiện trường hoặc Admin ở C10. Mật khẩu tạm chỉ hiện một lần; người dùng phải đổi "
         "mật khẩu ở lần đăng nhập đầu (mọi API khác trả PASSWORD_CHANGE_REQUIRED).",
         [("U", "Admin", True), ("C", "AdminController", False), ("S", "AdminService", False), ("US", "User", False), ("P", "Profile", False)],
         [("m", "U", "C", "POST /admin/users { role, fullName, phone }"), ("m", "C", "S", "createUser(dto)"),
          ("s", "S", "tempPassword = 12 ký tự ngẫu nhiên; argon2.hash()"),
          ("m", "S", "US", "create({ phone, role, ACTIVE, mustChangePassword: true })"), ("r", "US", "S", "user | E11000"),
          ("alt", "E11000 phone"), ("r", "S", "C", "AUTH_PHONE_EXISTS"), ("r", "C", "U", "409"),
          ("else", "tạo được"),
          ("m", "S", "P", "create({ userId, fullName })"),
          ("r", "S", "C", "{ user, tempPassword }"), ("r", "C", "U", "201 → C10 hiện mật khẩu tạm một lần"), ("end",)]),
        ("Đổi phân công NCT (FR-64, QT-06)",
         "Admin chọn nhiều NCT ở C13 (mặc định lọc \"cần phân công lại\") và giao cho một nhân viên theo dõi. Sự cố đang mở của các NCT "
         "đó chuyển sang người mới; CMS của người cũ và người mới cùng được cập nhật realtime.",
         [("U", "Admin", True), ("C", "AdminController", False), ("S", "AdminService", False), ("US", "User", False), ("E", "Elder", False),
          ("IS", "IncidentsService", False), ("SK", "SocketHub", False)],
         [("m", "U", "C", "PUT /admin/elders/assign { elderIds, monitorId }"), ("m", "C", "S", "assign(elderIds, monitorId)"),
          ("m", "S", "US", "findOne({ _id: monitorId, role: MONITOR, status: ACTIVE })"), ("r", "US", "S", "monitor | null"),
          ("alt", "null"), ("r", "S", "C", "VALIDATION_ERROR"), ("r", "C", "U", "400"),
          ("else", "hợp lệ"),
          ("m", "S", "E", "updateMany({ _id: { $in: elderIds } }, { assignedTo: monitorId })"), ("r", "E", "S", "modifiedCount"),
          ("m", "S", "IS", "reassign(elderIds, monitorId)"),
          ("m", "S", "SK", "incident.new → người mới · incident.updated → người cũ · elder.updated"),
          ("r", "S", "C", "{ updated: n }"), ("r", "C", "U", "200 → C13"), ("end",)]),
    ],
    queries=[
        ("Khóa tài khoản — chặn tự khóa và khóa Admin cuối cùng (QT-14)",
         "if (String(target._id) === String(admin._id)) throw new AppError('FORBIDDEN');\n"
         "if (target.role === 'ADMIN' && (await User.countDocuments({ role: 'ADMIN', status: 'ACTIVE' })) <= 1)\n"
         "  throw new AppError('FORBIDDEN');\n"
         "await User.updateOne({ _id: target._id }, { $set: { status: 'LOCKED', lockReason: reason }, $inc: { tokenVersion: 1 } });"),
        ("NCT cần phân công lại (#73 assigned=false)",
         "const locked = await User.distinct('_id', { role: 'MONITOR', status: 'LOCKED' });\n"
         "const elders = await Elder.find({ status: 'ACTIVE', $or: [{ assignedTo: null }, { assignedTo: { $in: locked } }] }).lean();\n"
         "// giữ NCT có billingService.activePlan(elderId) ≠ null"),
        ("Chuyển sự cố đang mở sang người mới (QT-06)",
         "await Incident.updateMany({ elderId: { $in: elderIds }, status: { $in: ['NEW', 'IN_PROGRESS'] } },\n"
         "  { $set: { handledBy: monitorId }, $push: { timeline: { at: now, actorId: admin._id, action: 'REASSIGNED' } } });"),
        ("Doanh thu theo ngày (giờ Việt Nam)",
         "Payment.aggregate([{ $match: { status: 'PAID', paidAt: { $gte: from, $lt: to } } },\n"
         "  { $group: { _id: { $dateToString: { format: '%Y-%m-%d', date: '$paidAt', timezone: '+07:00' } },\n"
         "              amount: { $sum: '$amount' } } }, { $sort: { _id: 1 } }]);"),
        ("Thời gian từ lúc phát hiện tới lúc nhận xử lý",
         "Incident.aggregate([{ $match: { createdAt: { $gte: from, $lt: to }, startedAt: { $ne: null } } },\n"
         "  { $project: { sec: { $divide: [{ $subtract: ['$startedAt', '$createdAt'] }, 1000] } } },\n"
         "  { $group: { _id: null, avgSec: { $avg: '$sec' }, all: { $push: '$sec' } } }]);   // p90 tính trong JS"),
    ],
)

# =====================================================================================
# 12. internal + ai
# =====================================================================================
INTERNAL = dict(
    key="internal", title="API nội bộ & dịch vụ AI phát hiện ngã (nhóm internal, dịch vụ ai — Python)",
    intro=("Nhóm `internal` là các endpoint #77–#80 chỉ mở trên listener riêng cổng 3001 trong mạng Docker (Funnel chỉ map cổng 3000 và "
           "/live — LLD §6): dịch vụ AI lấy danh sách camera, gửi phát hiện ngã kèm ảnh + clip (FR-30), báo trạng thái camera (FR-33); "
           "MediaMTX hỏi quyền xem luồng (FR-41). Dịch vụ `ai` (Python 3.12, YOLO26-pose + OpenCV, chạy GPU RTX 5060 Ti) đọc RTSP mỗi "
           "camera một luồng, suy luận tư thế mỗi 0,2 s; nằm với độ tin cậy ≥ 0,6 liên tục ≥ 10 s (CFG-07) thì gửi phát hiện rồi nghỉ "
           "60 s với camera đó. File: routes/internal.routes.js, controllers/internal.controller.js; ai/main.py, ai/camera_worker.py, "
           "ai/detector.py, ai/backend_client.py."),
    classes=[
        C("InternalRoutes", "routes", "routes/internal.routes.js — gắn vào internalApp.listen(3001) trong server.js, không có tiền tố /api/v1.",
          fields=[("GET /internal/cameras", "#77 · requireService → listCameras."),
                  ("POST /internal/detections", "#78 · requireService · upload.detectionFiles → detections."),
                  ("PUT /internal/cameras/:id/status", "#79 · requireService → setCameraStatus."),
                  ("POST /internal/live-auth", "#80 · MediaMTX (mạng Docker) → liveAuth; trả 200 / 401 rỗng.")]),
        C("InternalController", "controller", "controllers/internal.controller.js.",
          methods=[("+ listCameras(req, res): Promise<void>", "#77 → [{id, elderId, rtspUrl}] = CamerasService.listForAi()."),
                   ("+ detections(req, res): Promise<void>",
                    "#78: raise(elderId, 'CAMERA', {cameraId, confidence}); không có gói → 201 {incidentId: null}; có → tạo 2 media UPLOADING, trả 201 rồi "
                    "uploadWithRetry ảnh và clip (không chờ)."),
                   ("+ setCameraStatus(req, res): Promise<void>", "#79 → CamerasService.setStatus → 204."),
                   ("+ liveAuth(req, res): void", "#80: action = read, jwt.verify(token) purpose = live, path = cam_<cam> → 200; còn lại 401.")]),
        C("CameraManager", "python", "ai/main.py — vòng điều phối của dịch vụ AI.",
          methods=[("+ sync(): None", "Mỗi 60 s gọi BackendClient.get_cameras(); camera mới → tạo CameraWorker (thread); camera bị bỏ / đổi RTSP → dừng worker."),
                   ("+ run_forever(): None", "Nạp model YOLO26-pose một lần lên GPU, chia sẻ cho mọi worker.")]),
        C("CameraWorker", "python", "ai/camera_worker.py — một luồng / camera.",
          methods=[("+ run(): None",
                    "cv2.VideoCapture(rtsp); bộ đệm vòng 10 s khung hình; mỗi 0,2 s gọi detector; luồng đứt > 30 s → put_status(OFFLINE), nối lại → ONLINE."),
                   ("- on_fall(frames: list, confidence: float): None", "Ghi JPG khung rõ nhất + clip MP4 10 s → post_detection; nghỉ 60 s với camera này.")]),
        C("PoseFallDetector", "python", "ai/detector.py — YOLO26-pose.",
          methods=[("+ detect(frame: ndarray) -> (bool, float)", "Tư thế nằm: trục thân gần ngang và hông gần sàn; trả (lying, confidence)."),
                   ("+ update(lying: bool, conf: float, t: float) -> bool", "True khi lying với conf ≥ 0,6 kéo dài ≥ 10 s (CFG-07).")]),
        C("BackendClient", "python", "ai/backend_client.py — gọi http://backend:3001 kèm header X-Service-Token.",
          methods=[("+ get_cameras() -> list", "GET /internal/cameras."),
                   ("+ post_detection(camera_id, detected_at, confidence, jpg, mp4) -> None", "POST /internal/detections multipart; thử lại 3 lần, mỗi 5 s."),
                   ("+ put_status(camera_id, status) -> None", "PUT /internal/cameras/:id/status.")]),
        R("CamerasService", "service", "services/cameras.service.js", methods=[("+ listForAi()", ""), ("+ setStatus(id, status)", "")]),
        INCIDENTS("+ raise(elderId, source, payload)", "+ uploadWithRetry(media, buffer)"),
        R("Media", "model", "models/Media.model.js", fields=[("status: UPLOADING | READY | FAILED", "")]),
    ],
    grid=[["CameraManager", "CameraWorker", "PoseFallDetector"],
          ["BackendClient", None, None],
          ["InternalRoutes", "InternalController", "CamerasService"],
          ["Media", "IncidentsService", None]],
    edges=[("CameraManager", "CameraWorker", "comp", "h"), ("CameraWorker", "PoseFallDetector", "dep", "h"),
           ("CameraManager", "BackendClient", "dep", "v"), ("CameraWorker", "BackendClient", "dep", "bt", dict(ob=40)),
           ("BackendClient", "InternalRoutes", "dep", "v", dict(label="HTTP :3001")), ("InternalRoutes", "InternalController", "dep", "h"),
           ("InternalController", "CamerasService", "dep", "h"), ("InternalController", "IncidentsService", "dep", "v"),
           ("InternalController", "Media", "dep", "bt", dict(oa=-40))],
    seqs=[
        ("Phát hiện ngã từ camera (FR-30)",
         "Dịch vụ AI xác nhận ngã rồi gửi một lần kèm ảnh và clip. Backend tạo / gộp sự cố, tạo 2 bản media UPLOADING và trả 201 ngay; "
         "tải lên Cloudinary chạy nền (3 lần, cách 5 s). Backend khởi động lại giữa chừng thì media kẹt UPLOADING — chấp nhận ở bản demo.",
         [("W", "CameraWorker", False), ("D", "PoseFallDetector", False), ("BC", "BackendClient", False), ("IC", "InternalController", False),
          ("IS", "IncidentsService", False), ("M", "Media", False), ("CL", "Cloudinary", False)],
         [("loop", "mỗi 0,2 s"),
          ("m", "W", "D", "detect(frame) · update(lying, conf, t)"), ("r", "D", "W", "fall: bool"), ("end",),
          ("opt", "nằm, conf ≥ 0,6 liên tục ≥ 10 s"),
          ("s", "W", "ghi JPG + clip MP4 10 s"),
          ("m", "W", "BC", "post_detection(cameraId, image, clip)"),
          ("m", "BC", "IC", "POST /internal/detections (X-Service-Token)"),
          ("m", "IC", "IS", "raise(elderId, 'CAMERA', { cameraId, confidence })"), ("r", "IS", "IC", "incident | { noPlan }"),
          ("m", "IC", "M", "insertMany([IMAGE, VIDEO] UPLOADING)"),
          ("r", "IC", "BC", "201 { incidentId | null }"),
          ("m", "IC", "IS", "uploadWithRetry(media, buffer) — không chờ"),
          ("m", "IS", "CL", "upload (≤ 3 lần, cách 5 s)"), ("r", "CL", "IS", "public_id"),
          ("m", "IS", "M", "updateOne({ READY, publicId } | { FAILED })"),
          ("s", "W", "nghỉ 60 s với camera này"), ("end",)]),
        ("Đồng bộ camera và báo trạng thái (FR-30, FR-33)",
         "AI chỉ nhận camera đang bật của NCT có gói còn hiệu lực (QT-11), nên hết gói là ngừng phân tích ở lần đồng bộ kế. Camera "
         "chuyển ONLINE → OFFLINE thì người thân nhận DEVICE_OFFLINE ngay.",
         [("CM", "CameraManager", False), ("BC", "BackendClient", False), ("IC", "InternalController", False), ("CS", "CamerasService", False),
          ("N", "NotificationsService", False)],
         [("loop", "mỗi 60 s"),
          ("m", "CM", "BC", "get_cameras()"), ("m", "BC", "IC", "GET /internal/cameras"), ("m", "IC", "CS", "listForAi()"),
          ("r", "CS", "IC", "[{ id, elderId, rtspUrl }]"), ("r", "IC", "BC", "200"), ("r", "BC", "CM", "cameras"),
          ("s", "CM", "mở worker mới, dừng worker camera đã bỏ"), ("end",),
          ("opt", "luồng đứt > 30 s hoặc nối lại"),
          ("m", "CM", "BC", "put_status(cameraId, OFFLINE | ONLINE)"), ("m", "BC", "IC", "PUT /internal/cameras/:id/status"),
          ("m", "IC", "CS", "setStatus(id, status)"),
          ("m", "CS", "N", "ONLINE → OFFLINE: notifyFamilyOfElder(DEVICE_OFFLINE)"),
          ("r", "IC", "BC", "204"), ("end",)]),
    ],
    queries=[
        ("Tạo 2 bản media chờ tải (sau raise)",
         "const media = await Media.insertMany([\n"
         "  { incidentId, elderId, type: 'IMAGE', status: 'UPLOADING', capturedAt: detectedAt },\n"
         "  { incidentId, elderId, type: 'VIDEO', status: 'UPLOADING', capturedAt: detectedAt }]);"),
        ("Tải lên Cloudinary nền, thử lại 3 lần",
         "async function uploadWithRetry(m, buffer) {\n"
         "  for (let i = 0; i < 3; i++) {\n"
         "    try {\n"
         "      const publicId = await mediaUtil.upload(buffer, { folder: `eldercare/incidents/${m.incidentId}`,\n"
         "        resourceType: m.type === 'IMAGE' ? 'image' : 'video' });\n"
         "      return Media.updateOne({ _id: m._id }, { $set: { status: 'READY', publicId } });\n"
         "    } catch { await sleep(5000); }\n"
         "  }\n"
         "  await Media.updateOne({ _id: m._id }, { $set: { status: 'FAILED' } });\n"
         "}"),
        ("Kiểm quyền xem luồng cho MediaMTX (#80)",
         "const { action, path, query } = req.body;\n"
         "try {\n"
         "  const p = jwt.verify(new URLSearchParams(query).get('token'), env.JWT_SECRET);\n"
         "  res.sendStatus(action === 'read' && p.purpose === 'live' && path === `cam_${p.cam}` ? 200 : 401);\n"
         "} catch { res.sendStatus(401); }"),
        ("Chỉ mục", "Không thêm chỉ mục riêng — dùng chỉ mục của cameras, subscriptions, incidents (mục 5, 7, 8)"),
    ],
)

MODULES = [BILLING_M, INCIDENTS_M, MISSIONS, NOTIFY_M, ADMIN, INTERNAL]
