"""SDS — II. Code Designs, module 8–16 (health, homecare, admin, config, audit, jobs, notifications, files, ai)
theo HLD/LLD/api-spec v1.0.
Chạy: python -I -X utf8 build_sds_b.py [key ...] [--no-docx]
  → diagrams/sds_cls_<m>.png, sds_seq_<m>_<n>.png + parts/sds_2_code_b.docx"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sds_a_engine import C, main, ROOT

OUT = os.path.join(ROOT, "parts", "sds_2_code_b.docx")

# =====================================================================================
# 8. health
# =====================================================================================
HEALTH = dict(
    key="health", title="Hồ sơ sức khỏe & báo cáo tuần (module health)",
    intro=("Module `health` hiện thực UC-60 Hồ sơ sức khỏe, UC-61 Thẻ y tế khẩn cấp, UC-62 Báo cáo sức khỏe tuần tự động và UC-63 Nhận xét "
           "& phát hành báo cáo của chuyên viên (chỉ NCT Premium — PremiumGuard). Module sở hữu `health_profiles` và `weekly_reports`; "
           "đọc `vitals_hour`, `events` để tổng hợp số liệu tuần. Quyền xem dữ liệu sức khỏe trên Web CMS đi qua `HealthDataGuard` "
           "và `HealthAccessService.level()` (ASSIGNED / CASE_HANDLER / CASE_CONSULT); mọi lần xem ghi `access_logs`."),
    classes=[
        C("HealthController", "controller", "REST Chế độ người thân (FAM + PremiumGuard).",
          attrs=["- profiles: HealthProfileService", "- card: CardService", "- reports: WeeklyReportsService"],
          methods=[("+ getProfile(user: JwtUser, elderId: string): Promise<HealthProfileDto>",
                    "GET /elders/{id}/health-profile (#71). Ghi VIEW_HEALTH_PROFILE. Ngoại lệ: 403 PREMIUM_REQUIRED, 404 NOT_FOUND."),
                   ("+ updateProfile(user: JwtUser, elderId: string, dto: HealthProfileDto): Promise<HealthProfileDto>",
                    "PUT /elders/{id}/health-profile (#72) kèm version. Ngoại lệ: 400 VALIDATION_ERROR (version lệch)."),
                   ("+ card(user: JwtUser, elderId: string): Promise<EmergencyCard>", "GET /elders/{id}/card (#73) — thẻ y tế khẩn cấp."),
                   ("+ listReports(user: JwtUser, elderId: string, q: PageQuery): Promise<Page<WeeklyReportSummary>>",
                    "GET /elders/{id}/weekly-reports (#74) — chỉ báo cáo PUBLISHED."),
                   ("+ getReport(user: JwtUser, id: string): Promise<WeeklyReportDto>", "GET /weekly-reports/{id} (#75).")]),
        C("AdminHealthController", "controller", "REST Web CMS cho Chuyên viên y tế / Nhân viên theo dõi (HealthDataGuard).",
          attrs=["- profiles: HealthProfileService", "- reports: WeeklyReportsService"],
          methods=[("+ getProfile(cms: CmsJwtUser, elderId: string): Promise<HealthProfileDto>", "GET /admin/elders/{id}/health-profile (#100)."),
                   ("+ updateProfile(cms: CmsJwtUser, elderId: string, dto: HealthProfileDto): Promise<HealthProfileDto>",
                    "PUT /admin/elders/{id}/health-profile (#101) — chỉ SPECIALIST."),
                   ("+ listReports(cms: CmsJwtUser, q: ReportFilter): Promise<Page<WeeklyReportSummary>>",
                    "GET /admin/weekly-reports?status&mine (#103)."),
                   ("+ getReport(cms: CmsJwtUser, id: string): Promise<WeeklyReportDto>", "GET /admin/weekly-reports/{id} (#104)."),
                   ("+ comment(cms: CmsJwtUser, id: string, dto: CommentReportDto): Promise<WeeklyReportDto>",
                    "PUT /admin/weekly-reports/{id}/comment (#105). Ngoại lệ: 409 REPORT_ALREADY_PUBLISHED."),
                   ("+ publish(cms: CmsJwtUser, id: string): Promise<WeeklyReportDto>",
                    "POST /admin/weekly-reports/{id}/publish (#106). Ngoại lệ: 409 REPORT_ALREADY_PUBLISHED; VALIDATION_ERROR (chưa có nhận xét).")]),
        C("HealthDataGuard", "guard", "Guard quyền CMS-H cho mọi dữ liệu sức khỏe trên Web CMS (§6 LLD).",
          attrs=["- access: HealthAccessService"],
          methods=[("+ canActivate(ctx: ExecutionContext): Promise<boolean>",
                    "Gọi HealthAccessService.level(cmsUser, elderId); khác null → gắn req.healthAccess (kèm caseId khi theo ca). "
                    "Không cache phần theo ca. Ngoại lệ: 404 NOT_FOUND.")]),
        C("CardService", "service", "Dựng thẻ y tế khẩn cấp từ hồ sơ NCT + hồ sơ sức khỏe (UC-61).",
          attrs=["- profileModel: Model<HealthProfile>", "- elders: EldersService"],
          methods=[("+ get(elderId: string): Promise<EmergencyCard>",
                    "Giải mã medical, lấy họ tên, tuổi, nhóm máu, bệnh nền, dị ứng, thuốc đang dùng (medicationsNote), liên hệ SOS. "
                    "Ghi VIEW_EMERGENCY_CARD.")]),
        C("HealthProfileService", "service", "Đọc/ghi hồ sơ sức khỏe (1–1 với NCT), khóa lạc quan theo version.",
          attrs=["- profileModel: Model<HealthProfile>", "- audit: AuditService", "- push: PushService"],
          methods=[("+ get(elderId: string, viewer: Viewer): Promise<HealthProfileDto>",
                    "Giải mã medical (AES-256-GCM); ghi access_logs VIEW_HEALTH_PROFILE (gộp 5 phút)."),
                   ("+ update(elderId: string, dto: HealthProfileDto, actor: Actor): Promise<HealthProfileDto>",
                    "findOneAndUpdate theo {elderId, version}; tính isComplete; $inc version; updatedBy = USER | CMS. Lệch version → "
                    "VALIDATION_ERROR “Hồ sơ vừa được người khác cập nhật”. Chuyên viên sửa → NOTI HEALTH_PROFILE_UPDATED người thân.")]),
        C("WeeklyReportsService", "service", "Sinh, nhận xét, phát hành báo cáo sức khỏe tuần (FR-62, FR-63, R-16).",
          attrs=["- reportModel: Model<WeeklyReport>", "- jobs: JobsService", "- push: PushService"],
          methods=[("+ scheduleAll(weekStart: string): Promise<number>",
                    "Job WEEKLY_REPORT cha (CFG-30): mỗi NCT PREMIUM, ACTIVE → 1 job con WEEKLY_REPORT:{elderId}:{weekStart}."),
                   ("+ generate(elderId: string, weekStart: string): Promise<WeeklyReport>",
                    "Tổng hợp vitals_hour tuần này + tuần trước, events trong tuần → metrics, flags; upsert DRAFT ($setOnInsert, "
                    "specialistId = phân công hiện tại); hẹn REPORT_AUTOPUBLISH sau 72 giờ."),
                   ("+ listForFamily(elderId: string, q: PageQuery): Promise<Page<WeeklyReport>>", "Chỉ PUBLISHED, mới nhất trước."),
                   ("+ listForCms(cms: CmsJwtUser, filter: ReportFilter): Promise<Page<WeeklyReport>>", "Lọc status, mine (specialistId = me)."),
                   ("+ comment(specialist: CmsJwtUser, id: string, dto: CommentReportDto): Promise<WeeklyReport>",
                    "Ghi comment, recommendations (mã hóa), commentedAt/By khi còn DRAFT. Ngoại lệ: REPORT_ALREADY_PUBLISHED."),
                   ("+ publish(specialist: CmsJwtUser, id: string): Promise<WeeklyReport>",
                    "Cập nhật có điều kiện DRAFT + có comment → PUBLISHED; hủy job REPORT_AUTOPUBLISH; NOTI WEEKLY_REPORT mọi người thân."),
                   ("+ autoPublish(reportId: string): Promise<void>",
                    "Handler REPORT_AUTOPUBLISH: còn DRAFT → PUBLISHED, autoPublished = true, publishedBy = null; NOTI người thân + cảnh báo Admin."),
                   ("+ cancelDrafts(elderId: string): Promise<void>", "Hết Premium: DRAFT → CANCELLED, hủy REPORT_AUTOPUBLISH.")]),
        C("HealthAccessService", "service", "Tính mức quyền CMS-H của một tài khoản CMS với một NCT.",
          attrs=["- elderModel: Model<Elder>", "- caseModel: Model<IncidentCase>"],
          methods=[("+ level(cmsUser: CmsJwtUser, elderId: string): Promise<AccessLevel | null>",
                    "ASSIGNED (NCT PREMIUM và assignedStaffId/assignedSpecialistId = me) | CASE_HANDLER (ca isOpen có handlerId = me) | "
                    "CASE_CONSULT (ca isOpen có consultSpecialistId = me) | null. ADMIN luôn null (chỉ metadata).")]),
        C("CommentReportDto", "dto", "Dữ liệu `PUT /admin/weekly-reports/{id}/comment`.",
          fields=[("comment: string", "Bắt buộc, ≤ 2000 ký tự."), ("recommendations?: string[]", "≤ 10 mục, mỗi mục ≤ 300 ký tự.")]),
        C("HealthProfile", "schema", "Collection `health_profiles` (1–1 với elders).",
          fields=[("elderId: ObjectId", "unique."), ("medical: Encrypted", "🔒 {bloodType, heightCm, weightKg, chronicDiseases, allergies, "
                   "noKnownAllergy, medicationsNote, history, mobility, emergencyNote}."),
                  ("isComplete: boolean", "Đủ nhóm máu, bệnh nền, dị ứng."), ("version: number", "Tăng mỗi lần lưu."),
                  ("updatedBy: {type, id}", "USER | CMS.")]),
        C("WeeklyReport", "schema", "Collection `weekly_reports`.",
          fields=[("elderId, weekStart", "unique (elderId, weekStart)."), ("weekEnd: string", "YYYY-MM-DD."),
                  ("status: ReportStatus", "DRAFT | PUBLISHED | CANCELLED."), ("specialistId?: ObjectId", "Chuyên viên phụ trách."),
                  ("metrics: object", "hr, spo2, wornHoursPerDay, activeMinutesPerDay, incidents, breaches, prev…"),
                  ("flags: ReportFlag[]", "NO_DATA, LOW_WEAR, HR_TREND_UP, …"), ("comment?: Encrypted", "🔒 nhận xét."),
                  ("recommendations?: Encrypted", "🔒 ≤ 10."), ("publishedAt?, publishedBy?", "null khi tự phát hành."),
                  ("autoPublished: boolean", "R-16.")]),
    ],
    grid=[[None, "HealthController", "AdminHealthController", "HealthDataGuard"],
          ["CardService", "HealthProfileService", "WeeklyReportsService", "HealthAccessService"],
          [None, "HealthProfile", "WeeklyReport", "CommentReportDto"]],
    edges=[("HealthController", "HealthProfileService", "dep", "v"),
           ("AdminHealthController", "WeeklyReportsService", "dep", "v"),
           ("AdminHealthController", "HealthDataGuard", "dep", "h", dict(o=40)),
           ("HealthDataGuard", "HealthAccessService", "dep", "v"),
           ("HealthController", "CardService", "dep", "bt", dict(oa=-70, mo=32)),
           ("HealthController", "WeeklyReportsService", "dep", "bt", dict(oa=85, ob=-85, mo=20)),
           ("AdminHealthController", "HealthProfileService", "dep", "bt", dict(oa=-50, ob=50, mo=44)),
           ("HealthProfileService", "HealthProfile", "dep", "v"),
           ("CardService", "HealthProfile", "dep", "bt", dict(ob=-60)),
           ("WeeklyReportsService", "WeeklyReport", "dep", "v"),
           ("WeeklyReportsService", "CommentReportDto", "dep", "bt", dict(oa=70))],
    seqs=[
        ("Sinh báo cáo tuần → phát hành / tự phát hành sau 72 giờ (UC-62, UC-63)",
         "Theo CFG-30 (mặc định Thứ Hai 07:00), job WEEKLY_REPORT cha tạo một job con cho mỗi NCT Premium. Job con tổng hợp chỉ số "
         "từ vitals_hour và sự cố trong tuần, upsert báo cáo DRAFT (chạy lại không tạo trùng) và hẹn REPORT_AUTOPUBLISH sau 72 giờ. "
         "Chuyên viên y tế nhận xét rồi phát hành; nếu không ai phát hành, hệ thống tự phát hành với dòng “Chưa có nhận xét của chuyên viên”.",
         [("J", "Bộ hẹn giờ (jobs)", True), ("W", "WeeklyReportsService", False), ("VH", "VitalsHour", False),
          ("WR", "WeeklyReport", False), ("JS", "JobsService", False), ("PU", "PushService", False),
          ("AC", "AdminHealthController", False), ("SP", "Chuyên viên y tế", True)],
         [("m", "J", "W", "scheduleAll(weekStart)"), ("m", "W", "JS", "schedule(WEEKLY_REPORT con × NCT)"),
          ("m", "J", "W", "generate(elderId, weekStart)"), ("m", "W", "VH", "aggregate(tuần này, tuần trước)"),
          ("r", "VH", "W", "metrics"), ("s", "W", "tính flags"),
          ("m", "W", "WR", "updateOne(upsert DRAFT)"), ("m", "W", "JS", "schedule(REPORT_AUTOPUBLISH, +72 giờ)"),
          ("alt", "Chuyên viên phát hành"),
          ("m", "SP", "AC", "PUT …/comment"), ("m", "AC", "W", "comment(spc, id, dto)"), ("r", "AC", "SP", "200"),
          ("m", "SP", "AC", "POST …/publish"), ("m", "AC", "W", "publish(spc, id)"),
          ("m", "W", "WR", "findOneAndUpdate(→ PUBLISHED)"), ("m", "W", "JS", "cancel(REPORT_AUTOPUBLISH:id)"),
          ("m", "W", "PU", "noti(WEEKLY_REPORT)"), ("r", "W", "AC", "WeeklyReport"), ("r", "AC", "SP", "200 PUBLISHED"),
          ("else", "quá 72 giờ vẫn DRAFT"),
          ("m", "J", "W", "autoPublish(reportId)"), ("m", "W", "WR", "findOneAndUpdate(→ PUBLISHED, auto)"),
          ("m", "W", "PU", "noti(WEEKLY_REPORT) + cảnh báo Admin"), ("end",)]),
        ("Chuyên viên cập nhật hồ sơ sức khỏe — khóa lạc quan (UC-60)",
         "Người thân và Chuyên viên y tế phụ trách cùng sửa được hồ sơ sức khỏe. Mỗi lần lưu gửi kèm version đang xem; cập nhật có "
         "điều kiện theo version nên ai lưu sau trên bản cũ nhận lỗi và phải tải lại. Quyền CMS-H do HealthDataGuard kiểm tra trước.",
         [("SP", "Chuyên viên y tế", True), ("AC", "AdminHealthController", False), ("G", "HealthDataGuard", False),
          ("HA", "HealthAccessService", False), ("HS", "HealthProfileService", False), ("HP", "HealthProfile", False),
          ("AU", "AuditService", False)],
         [("m", "SP", "AC", "PUT /admin/elders/{id}/health-profile"), ("m", "AC", "G", "canActivate()"),
          ("m", "G", "HA", "level(cmsUser, elderId)"), ("r", "HA", "G", "ASSIGNED | null"), ("r", "G", "AC", "true (null → 404)"),
          ("m", "AC", "HS", "update(elderId, dto, actor)"),
          ("m", "HS", "HP", "findOneAndUpdate({ elderId, version })"), ("r", "HP", "HS", "doc | null"),
          ("alt", "null — version lệch"), ("r", "HS", "AC", "VALIDATION_ERROR"), ("r", "AC", "SP", "400 “Hồ sơ vừa được cập nhật”"),
          ("else", "thành công"), ("m", "HS", "AU", "log(EDIT_HEALTH_PROFILE)"), ("s", "HS", "NOTI HEALTH_PROFILE_UPDATED"),
          ("r", "HS", "AC", "HealthProfileDto"), ("r", "AC", "SP", "200"), ("end",)]),
    ],
    queries=[
        ("Sinh báo cáo DRAFT idempotent (unique elderId + weekStart)",
         "await this.reportModel.updateOne(\n"
         "  { elderId, weekStart },\n"
         "  { $setOnInsert: { weekEnd, status: 'DRAFT', metrics, flags, specialistId,\n"
         "                    autoPublished: false, generatedAt: new Date() } },\n"
         "  { upsert: true });"),
        ("Tổng hợp chỉ số tuần từ vitals_hour",
         "const [m] = await this.vitalsHourModel.aggregate([\n"
         "  { $match: { elderId, hour: { $gte: from, $lt: to } } },\n"
         "  { $group: { _id: null, hrAvg: { $avg: '$hrAvg' }, hrMin: { $min: '$hrMin' }, hrMax: { $max: '$hrMax' },\n"
         "              spo2Avg: { $avg: '$spo2Avg' }, spo2Min: { $min: '$spo2Min' },\n"
         "              worn: { $sum: '$wornMinutes' }, active: { $sum: '$activeMinutes' } } }]);"),
        ("Phát hành có điều kiện (bấm lặp vô hại)",
         "const r = await this.reportModel.findOneAndUpdate(\n"
         "  { _id: id, status: 'DRAFT', comment: { $ne: null } },\n"
         "  { $set: { status: 'PUBLISHED', publishedAt: new Date(), publishedBy: spcId } }, { new: true });\n"
         "// null → đã PUBLISHED: REPORT_ALREADY_PUBLISHED · chưa có comment: VALIDATION_ERROR"),
        ("Cập nhật hồ sơ sức khỏe theo version",
         "const doc = await this.profileModel.findOneAndUpdate(\n"
         "  { elderId, version: dto.version },\n"
         "  { $set: { medical: encrypt(dto.medical), isComplete, updatedBy: actor }, $inc: { version: 1 } },\n"
         "  { new: true });"),
        ("Chỉ mục", "health_profiles: { elderId: 1 } unique\n"
         "weekly_reports: { elderId: 1, weekStart: 1 } unique · { status: 1, specialistId: 1 }"),
    ],
)

# =====================================================================================
# 9. homecare
# =====================================================================================
HOMECARE = dict(
    key="homecare", title="Chăm sóc tại nhà (module homecare)",
    intro=("Module `homecare` hiện thực UC-70 Đặt lịch chăm sóc tại nhà, UC-71 Xếp lịch & phân công người đi, UC-72 Thực hiện, "
           "hoàn tất & hủy lượt chăm sóc và UC-73 Hạn mức lượt miễn phí & lượt trả phí. Mỗi NCT Premium có CFG-27 lượt miễn phí/tháng; vượt hạn "
           "mức thì người thân trả thêm qua VNPay/MoMo (module billing gọi lại `createFromPayment` khi IPN hợp lệ). Module sở hữu "
           "collection `home_visits`; giá lượt thêm lấy từ danh mục `CARE_SERVICE`."),
    classes=[
        C("HomeVisitsController", "controller", "REST Chế độ người thân (FAM + PremiumGuard, trừ #80).",
          attrs=["- visits: HomeVisitsService"],
          methods=[("+ list(user: JwtUser, elderId: string, q: PageQuery): Promise<Page<HomeVisit>>", "GET /elders/{id}/home-visits (#76)."),
                   ("+ quota(user: JwtUser, elderId: string, month: string): Promise<Quota>",
                    "GET /elders/{id}/home-visit-quota (#77) → {freePerMonth, used, remaining}."),
                   ("+ create(user: JwtUser, elderId: string, dto: CreateVisitDto): Promise<HomeVisit>",
                    "POST /elders/{id}/home-visits (#78). Ngoại lệ: 400 VISIT_LEAD_TIME, 409 VISIT_SESSION_DUPLICATE, 409 VISIT_QUOTA_EXCEEDED "
                    "{price, serviceName, month}."),
                   ("+ cancel(user: JwtUser, id: string, dto: CancelVisitDto): Promise<HomeVisit>",
                    "POST /home-visits/{id}/cancel (#79) {reason, acceptForfeit?}. Ngoại lệ: 409 VISIT_CANCEL_TOO_LATE."),
                   ("+ services(): Promise<CareService[]>", "GET /home-visit-services (#80) — dịch vụ + giá lượt thêm.")]),
        C("AdminHomeVisitsController", "controller", "REST Web CMS — lịch chăm sóc (#107–#109).",
          attrs=["- visits: HomeVisitsService"],
          methods=[("+ list(cms: CmsJwtUser, filter: VisitFilter): Promise<Page<HomeVisit>>",
                    "GET /admin/home-visits — Admin chỉ metadata (không note, result)."),
                   ("+ createByCenter(cms: CmsJwtUser, elderId: string, dto: CenterVisitDto): Promise<HomeVisit>",
                    "POST /admin/elders/{id}/home-visits — origin CENTER, không trừ lượt, không áp CFG-28."),
                   ("+ update(cms: CmsJwtUser, id: string, dto: UpdateVisitDto): Promise<HomeVisit>",
                    "PATCH /admin/home-visits/{id} — xếp lịch, đội CARE, trạng thái, kết quả.")]),
        C("CreateVisitDto", "dto", "Dữ liệu `POST /elders/{id}/home-visits`.",
          fields=[("serviceId: string", "catalog_items CARE_SERVICE, không ẩn."), ("scheduledDate: string", "YYYY-MM-DD, ≥ CFG-28 giờ, ≤ 60 ngày."),
                  ("slot: VisitSlot", "MORNING | AFTERNOON."), ("address?: string", "≤ 255, mặc định elders.address."),
                  ("note?: string", "≤ 500, mã hóa.")]),
        C("PaymentsService", "service", "Thuộc module billing — khi IPN đơn EXTRA_VISIT hợp lệ thì tạo lượt.",
          methods=[("+ applyPaid(payment: Payment, gatewayData: GatewayResult): Promise<void>",
                    "Trong transaction: payment PAID → HomeVisitsService.createFromPayment(payment, session).")]),
        C("ConfigService", "service", "Thuộc module config.",
          methods=[("+ get(key: string): ConfigValue", "Đọc CFG-27, CFG-28, CFG-29 từ cache RAM.")]),
        C("HomeVisitsService", "service", "Nghiệp vụ lượt chăm sóc tại nhà.",
          attrs=["- visitModel: Model<HomeVisit>", "- catalog: CatalogService", "- config: ConfigService", "- push: PushService"],
          methods=[("+ quota(elderId: string, monthKey: string): Promise<Quota>",
                    "Đếm lượt FAMILY miễn phí còn giữ quotaSlot trong tháng; remaining = CFG-27 − used."),
                   ("+ requestByFamily(userId: string, elderId: string, dto: CreateVisitDto): Promise<HomeVisit>",
                    "Kiểm tra lead time CFG-28, ≤ 60 ngày, trước premiumUntil; trong transaction chọn quotaSlot nhỏ nhất còn trống ≤ CFG-27, "
                    "ghi sessionKey. Hết slot → VISIT_QUOTA_EXCEEDED (kèm giá dịch vụ); trùng buổi → VISIT_SESSION_DUPLICATE."),
                   ("+ createFromPayment(payment: Payment, session: ClientSession): Promise<HomeVisit>",
                    "Tạo lượt FAMILY, paid = true, paymentId (unique), status REQUESTED từ payments.visitDraft; trùng buổi lúc IPN → "
                    "không tạo, refundDue = true."),
                   ("+ createByCenter(cmsUser: CmsJwtUser, elderId: string, dto: CenterVisitDto): Promise<HomeVisit>",
                    "origin CENTER, centerReason INCIDENT | REPORT | OTHER, không trừ lượt."),
                   ("+ updateByStaff(cmsUser: CmsJwtUser, id: string, dto: UpdateVisitDto): Promise<HomeVisit>",
                    "REQUESTED → SCHEDULED (cần scheduledAt + fieldTeamId) → IN_PROGRESS → COMPLETED (cần result) | CANCELLED; "
                    "NOTI VISIT_SCHEDULED / VISIT_COMPLETED / VISIT_CANCELLED."),
                   ("+ cancelByFamily(userId: string, id: string, opts: {reason, acceptForfeit}): Promise<HomeVisit>",
                    "≥ CFG-29 giờ: CANCELLED, $unset sessionKey + quotaSlot (lượt trả phí → refundDue). Muộn hơn: VISIT_CANCEL_TOO_LATE, "
                    "trừ khi acceptForfeit → quotaForfeited = true, giữ quotaSlot (R-04)."),
                   ("+ cancelForElder(elderId: string, reason: CancelCategory): Promise<void>",
                    "Hết Premium / xóa hồ sơ: hủy lượt REQUESTED, SCHEDULED; lượt trả phí → refundDue."),
                   ("+ services(): Promise<CareService[]>", "Danh mục CARE_SERVICE không ẩn, kèm giá.")]),
        C("CatalogService", "service", "Thuộc module admin — danh mục dùng chung.",
          methods=[("+ list(kind: CatalogKind): Promise<CatalogItem[]>", "Mục CARE_SERVICE: {price, durationMin, description}.")]),
        C("HomeVisit", "schema", "Collection `home_visits`.",
          fields=[("elderId: ObjectId", "idx (elderId, scheduledDate)."), ("origin: VisitOrigin", "FAMILY | CENTER."),
                  ("serviceId: ObjectId", "→ catalog_items."), ("scheduledDate, slot", "Ngày + buổi."),
                  ("sessionKey?: string", "unique partial (elderId, sessionKey)."), ("quotaSlot?: number", "unique partial (elderId, monthKey, quotaSlot)."),
                  ("monthKey: string", "YYYY-MM."), ("status: VisitStatus", "REQUESTED … COMPLETED | CANCELLED."),
                  ("paid: boolean", "Lượt trả phí."), ("paymentId?: ObjectId", "unique partial."),
                  ("note?, result?: Encrypted", "🔒."), ("quotaForfeited: boolean", "R-04.")]),
        C("PushService", "service", "Thuộc module notifications.",
          methods=[("+ noti(recipients: string[], category: NotiCategory, data: object): Promise<void>", "NOTI VISIT_* tới người thân.")]),
    ],
    grid=[["CreateVisitDto", "HomeVisitsController", "AdminHomeVisitsController", "PaymentsService"],
          ["ConfigService", "HomeVisitsService", "CatalogService", None],
          [None, "HomeVisit", "PushService", None]],
    edges=[("HomeVisitsController", "CreateVisitDto", "dep", "h", dict(o=40)),
           ("HomeVisitsController", "HomeVisitsService", "dep", "v"),
           ("AdminHomeVisitsController", "HomeVisitsService", "dep", "bt", dict(ob=50, mo=44)),
           ("PaymentsService", "HomeVisitsService", "dep", "bt", dict(ob=100, mo=22)),
           ("HomeVisitsService", "ConfigService", "dep", "h", dict(o=60)),
           ("HomeVisitsService", "CatalogService", "dep", "h", dict(o=60)),
           ("HomeVisitsService", "HomeVisit", "dep", "v"),
           ("HomeVisitsService", "PushService", "dep", "bt", dict(oa=80))],
    seqs=[
        ("Đặt lượt vượt hạn mức → thanh toán → tạo lượt (UC-70, UC-73)",
         "Người thân xem hạn mức tháng rồi đặt lịch. Khi đã dùng hết CFG-27 lượt miễn phí, việc chèn quotaSlot thất bại (unique index "
         "chặn cả trường hợp hai người thân bấm cùng lúc) và API trả VISIT_QUOTA_EXCEEDED kèm giá. Người thân đồng ý trả thêm: "
         "POST /payments (purpose EXTRA_VISIT) qua PaymentsController; khi IPN hợp lệ, PaymentsService tạo lượt trong cùng transaction.",
         [("F", "Người thân", True), ("C", "HomeVisitsController", False), ("S", "HomeVisitsService", False),
          ("HV", "HomeVisit", False), ("PS", "PaymentsService", False), ("G", "Cổng thanh toán", True)],
         [("m", "F", "C", "GET /elders/{id}/home-visit-quota"), ("m", "C", "S", "quota(elderId, monthKey)"),
          ("r", "S", "C", "{ used: 2, remaining: 0 }"), ("r", "C", "F", "200"),
          ("m", "F", "C", "POST /elders/{id}/home-visits"), ("m", "C", "S", "requestByFamily(userId, elderId, dto)"),
          ("s", "S", "kiểm tra CFG-28, 60 ngày"), ("m", "S", "HV", "distinct(quotaSlot, tháng)"), ("r", "HV", "S", "[1, 2]"),
          ("r", "S", "C", "VISIT_QUOTA_EXCEEDED"), ("r", "C", "F", "409 { price, serviceName }"),
          ("m", "F", "PS", "POST /payments { EXTRA_VISIT, visit }"), ("r", "PS", "F", "201 { paymentId, payUrl }"),
          ("m", "F", "G", "thanh toán"), ("m", "G", "PS", "IPN hợp lệ"),
          ("m", "PS", "S", "createFromPayment(payment, session)"),
          ("m", "S", "HV", "create({ FAMILY, paid: true, paymentId })"), ("r", "S", "PS", "visitId"),
          ("r", "PS", "G", "RspCode 00"), ("m", "F", "PS", "GET /payments/{id}"), ("r", "PS", "F", "{ PAID, visitId }")]),
        ("Người thân hủy lượt chăm sóc (UC-72)",
         "Hủy trước giờ hẹn ít nhất CFG-29 giờ thì lượt miễn phí được hoàn (bỏ quotaSlot); lượt trả phí được đánh dấu refundDue để Admin "
         "hoàn ngoài hệ thống. Hủy muộn hơn trả VISIT_CANCEL_TOO_LATE; nếu người thân xác nhận lại với acceptForfeit thì lượt vẫn bị tính.",
         [("F", "Người thân", True), ("C", "HomeVisitsController", False), ("S", "HomeVisitsService", False),
          ("HV", "HomeVisit", False), ("PU", "PushService", False)],
         [("m", "F", "C", "POST /home-visits/{id}/cancel"), ("m", "C", "S", "cancelByFamily(userId, id, opts)"),
          ("m", "S", "HV", "findById(id)"), ("r", "HV", "S", "visit"),
          ("alt", "còn ≥ CFG-29 giờ"), ("m", "S", "HV", "updateOne(CANCELLED, $unset quotaSlot)"),
          ("s", "S", "lượt trả phí → refundDue"), ("m", "S", "PU", "noti(VISIT_CANCELLED)"), ("r", "S", "C", "HomeVisit"),
          ("r", "C", "F", "200 CANCELLED"),
          ("else", "muộn, không acceptForfeit"), ("r", "S", "C", "VISIT_CANCEL_TOO_LATE"), ("r", "C", "F", "409 → hỏi “Vẫn hủy?”"),
          ("else", "muộn, acceptForfeit = true"), ("m", "S", "HV", "updateOne(CANCELLED, quotaForfeited)"),
          ("m", "S", "PU", "noti(VISIT_CANCELLED)"), ("r", "S", "C", "HomeVisit"), ("r", "C", "F", "200 CANCELLED"), ("end",)]),
    ],
    queries=[
        ("Hạn mức đã dùng trong tháng",
         "const used = await this.visitModel.countDocuments({\n"
         "  elderId, monthKey, origin: 'FAMILY', paid: false, quotaSlot: { $exists: true } });"),
        ("Chọn quotaSlot trống và tạo lượt (transaction; unique index chặn vượt hạn mức)",
         "const taken = await this.visitModel.distinct('quotaSlot',\n"
         "  { elderId, monthKey, quotaSlot: { $exists: true } }, { session });\n"
         "const slot = [...Array(cfg27).keys()].map(i => i + 1).find(s => !taken.includes(s));\n"
         "if (!slot) throw new AppError('VISIT_QUOTA_EXCEEDED', { price, serviceName, month: monthKey });\n"
         "await this.visitModel.create([{ ...dto, elderId, monthKey, origin: 'FAMILY', paid: false, quotaSlot: slot,\n"
         "  sessionKey: `${dto.scheduledDate}:${dto.slot}`, status: 'REQUESTED' }], { session });\n"
         "// E11000 sessionKey → VISIT_SESSION_DUPLICATE · E11000 quotaSlot → thử lại transaction"),
        ("Hủy đúng hạn — hoàn lượt miễn phí",
         "await this.visitModel.updateOne(\n"
         "  { _id: id, status: { $in: ['REQUESTED', 'SCHEDULED'] } },\n"
         "  { $set: { status: 'CANCELLED', cancelledAt: now, cancelledBy: { type: 'USER', id: userId },\n"
         "            cancelCategory: 'FAMILY', cancelReason: reason },\n"
         "    $unset: { sessionKey: '', quotaSlot: '' } });"),
        ("Chỉ mục", "home_visits: { elderId: 1, scheduledDate: -1 } · { elderId: 1, monthKey: 1, origin: 1, paid: 1 }\n"
         "  · { status: 1, scheduledDate: 1 } · { fieldTeamId: 1 }\n"
         "  · { elderId: 1, sessionKey: 1 } unique partial { sessionKey: { $exists: true } }\n"
         "  · { elderId: 1, monthKey: 1, quotaSlot: 1 } unique partial { quotaSlot: { $exists: true } }\n"
         "  · { paymentId: 1 } unique partial { paymentId: { $type: 'objectId' } }"),
    ],
)

# =====================================================================================
# 10. admin
# =====================================================================================
ADMIN = dict(
    key="admin", title="Quản trị Web CMS (module admin)",
    intro=("Module `admin` hiện thực các chức năng của Admin trên Web CMS: UC-80 Đăng nhập CMS & quản lý tài khoản nhân sự (3 vai trò), UC-81 Quản lý "
           "người dùng & hồ sơ NCT (chỉ metadata), UC-82 Phân công Nhân viên theo dõi & Chuyên viên y tế phụ trách, UC-86 Danh mục (dịch vụ chăm sóc, kết quả ca, khu vực), "
           "UC-88 Báo cáo thống kê. Module sở hữu `assignments`, `catalog_items` và chỉ gọi service đã export của module khác "
           "(auth, elders, incidents, health…). Mọi thao tác ghi `access_logs` với action ADMIN_*. AdminUsersService (khóa / đặt lại "
           "mật khẩu người thân) theo cùng mẫu với CmsUsersService nên không vẽ riêng."),
    classes=[
        C("AdminCmsUsersController", "controller", "REST `/admin/cms-users` (#110–#113), chỉ ADMIN.",
          attrs=["- cmsUsers: CmsUsersService"],
          methods=[("+ list(q: CmsUserFilter): Promise<Page<CmsUser>>", "GET — lọc role, status, q; kèm assignedCount."),
                   ("+ create(admin: CmsJwtUser, dto: CreateCmsUserDto): Promise<CreatedCmsUser>",
                    "POST → {cmsUser, temporaryPassword, totpUri} (hiển thị 1 lần). Ngoại lệ: VALIDATION_ERROR (email trùng)."),
                   ("+ update(admin: CmsJwtUser, id: string, dto: UpdateCmsUserDto): Promise<CmsUser>",
                    "PATCH {fullName?, phone?, status?}. Ngoại lệ: 409 LAST_ADMIN, 409 STAFF_HAS_OPEN_CASES, 403 FORBIDDEN (tự khóa mình)."),
                   ("+ resetPassword(admin: CmsJwtUser, id: string, dto: {resetTotp?}): Promise<TempCredential>",
                    "POST …/reset-password → {temporaryPassword, totpUri?}.")]),
        C("AdminEldersController", "controller", "REST `/admin/elders/*` (#117–#121).",
          attrs=["- elders: AdminEldersService", "- assignments: AssignmentsService"],
          methods=[("+ list(q: AdminElderFilter): Promise<Page<ElderMeta>>", "GET /admin/elders?plan&status&q&unassigned&needsBand."),
                   ("+ get(id: string): Promise<ElderMetaDetail>", "GET /admin/elders/{id} — members (SĐT che), subscription, recentPayments."),
                   ("+ removeMember(admin: CmsJwtUser, id: string, userId: string, dto: ReasonDto): Promise<void>",
                    "DELETE …/members/{userId} → 204 (ADMIN_REVOKE_LINK)."),
                   ("+ removeDevice(admin: CmsJwtUser, id: string): Promise<void>", "DELETE …/device → 204 (ADMIN_REVOKE_DEVICE)."),
                   ("+ assign(admin: CmsJwtUser, id: string, dto: AssignDto): Promise<AssignmentView>",
                    "PUT /admin/elders/{id}/assignment {staffId, specialistId}. Ngoại lệ: 403 PREMIUM_REQUIRED, 400 VALIDATION_ERROR.")]),
        C("AdminCatalogController", "controller", "REST `/admin/catalog` (#138–#140).",
          attrs=["- catalog: CatalogService"],
          methods=[("+ list(kind: CatalogKind): Promise<CatalogItem[]>", "GET — ADMIN; STAFF, SPECIALIST chỉ đọc."),
                   ("+ create(dto: CatalogDto): Promise<CatalogItem>", "POST. Ngoại lệ: 409 CATALOG_EXISTS."),
                   ("+ update(id: string, dto: Partial<CatalogDto>): Promise<CatalogItem>", "PATCH {name?, extra?, hidden?, sort?}.")]),
        C("AdminReportsController", "controller", "REST `/admin/reports` (#144–#145).",
          attrs=["- reports: ReportsService"],
          methods=[("+ get(q: ReportQuery): Promise<ReportData>", "GET ?type=OVERVIEW|INCIDENTS|CENTER|REVENUE|HOMECARE&from&to (≤ 366 ngày)."),
                   ("+ export(admin: CmsJwtUser, q: ReportQuery, res: Response): Promise<void>", "GET …/export → text/csv UTF-8 BOM.")]),
        C("CmsUsersService", "service", "Quản lý tài khoản Web CMS.",
          attrs=["- cmsUserModel: Model<CmsUser>", "- auth: AuthService", "- audit: AuditService"],
          methods=[("+ create(admin: CmsJwtUser, dto: CreateCmsUserDto): Promise<CreatedCmsUser>",
                    "Sinh mật khẩu tạm 12 ký tự + TOTP secret (mã hóa), mustChangePassword = true; ADMIN_CMS_USER_CREATE."),
                   ("+ update(admin: CmsJwtUser, id: string, dto: UpdateCmsUserDto): Promise<CmsUser>",
                    "Khóa: chặn tự khóa, LAST_ADMIN, STAFF còn ca isOpen (STAFF_HAS_OPEN_CASES, details.caseIds); khóa → onDuty = false, "
                    "AuthService.revokeAll(CMS, id); ADMIN_LOCK_USER / ADMIN_UNLOCK_USER."),
                   ("+ resetPassword(admin: CmsJwtUser, id: string, resetTotp: boolean): Promise<TempCredential>",
                    "Mật khẩu tạm mới, tùy chọn TOTP mới, revokeAll; ADMIN_RESET_PASSWORD.")]),
        C("AdminEldersService", "service", "Đọc metadata NCT cho Admin (không trường 🔒, không chỉ số, không media).",
          attrs=["- elderModel: Model<Elder>", "- links: LinksService", "- pairing: PairingService"],
          methods=[("+ list(filter: AdminElderFilter): Promise<Page<ElderMeta>>", "Kèm số người thân, thiết bị, camera, vòng, phân công."),
                   ("+ get(id: string): Promise<ElderMetaDetail>", "Chi tiết metadata."),
                   ("+ removeMember(admin: CmsJwtUser, elderId: string, userId: string, reason: string): Promise<void>",
                    "LinksService.remove(elderId, userId, by)."),
                   ("+ removeDevice(admin: CmsJwtUser, elderId: string): Promise<void>", "PairingService.revokeDevice(elderId, by).")]),
        C("CatalogService", "service", "Danh mục CARE_SERVICE, CASE_OUTCOME, AREA, CHRONIC_DISEASE.",
          attrs=["- itemModel: Model<CatalogItem>"],
          methods=[("+ list(kind: CatalogKind, includeHidden?: boolean): Promise<CatalogItem[]>", "Sắp theo sort, name."),
                   ("+ create(dto: CatalogDto): Promise<CatalogItem>",
                    "Kiểm tra extra theo kind (CARE_SERVICE.price 0–10.000.000). E11000 → CATALOG_EXISTS."),
                   ("+ update(id: string, dto: Partial<CatalogDto>): Promise<CatalogItem>", "Ẩn = hidden: true (không xóa).")]),
        C("ReportsService", "service", "Báo cáo thống kê FR-88 (aggregate trên events, incident_cases, payments, home_visits…).",
          attrs=["- audit: AuditService"],
          methods=[("+ build(type: ReportType, from: Date, to: Date): Promise<ReportData>", "Theo bảng type ở api-spec #144."),
                   ("+ exportCsv(admin: CmsJwtUser, type: ReportType, from: Date, to: Date): Promise<Readable>",
                    "CSV UTF-8 BOM; ghi EXPORT_REPORT.")]),
        C("AuthService", "service", "Thuộc module auth.",
          methods=[("+ revokeAll(ownerType: OwnerType, ownerId: string): Promise<void>", "Thu hồi mọi phiên khi khóa / đặt lại mật khẩu.")]),
        C("AssignmentsService", "service", "Phân công 1 Nhân viên theo dõi + 1 Chuyên viên y tế cho mỗi NCT Premium (D-33).",
          attrs=["- asgModel: Model<Assignment>", "- elderModel: Model<Elder>", "- push: PushService", "- audit: AuditService"],
          methods=[("+ assign(elderId: string, staffId: string, specialistId: string, by: string): Promise<AssignmentView>",
                    "NCT PREMIUM (không → PREMIUM_REQUIRED); staffId role STAFF, specialistId role SPECIALIST, cả hai ACTIVE. Transaction: "
                    "kết thúc bản ACTIVE (REPLACED), tạo bản mới, cập nhật elders.assigned*, chuyển báo cáo DRAFT sang chuyên viên mới; "
                    "ADMIN_ASSIGN; NOTI ASSIGNMENT_CHANGED."),
                   ("+ endForElder(elderId: string, reason: EndReason): Promise<void>",
                    "PREMIUM_EXPIRED | ELDER_DELETED → ENDED, elders.assigned* = null.")]),
        C("CatalogItem", "schema", "Collection `catalog_items`.",
          fields=[("kind: CatalogKind", "unique (kind, name) collation vi."), ("name: string", "≤ 100."),
                  ("extra?: object", "CARE_SERVICE {price, durationMin, description} · CASE_OUTCOME {outcome} · AREA {district, province}."),
                  ("hidden: boolean", "Ẩn khỏi danh sách chọn."), ("sort: number", "Thứ tự.")]),
        C("AuditService", "service", "Thuộc module audit.",
          methods=[("+ log(actor: Actor, action: AuditAction, target: Target, ctx: AuditCtx): Promise<void>", "Ghi ADMIN_*, EXPORT_REPORT.")]),
        C("Assignment", "schema", "Collection `assignments`.",
          fields=[("elderId: ObjectId", "unique partial {status: 'ACTIVE'}."), ("staffId: ObjectId", "cms_users STAFF."),
                  ("specialistId: ObjectId", "cms_users SPECIALIST."), ("status: string", "ACTIVE | ENDED."),
                  ("assignedAt, assignedBy", "Ngày, Admin."), ("endedAt?, endedReason?", "REPLACED | PREMIUM_EXPIRED | ELDER_DELETED.")]),
    ],
    grid=[["AdminCmsUsersController", "AdminEldersController", "AdminCatalogController", "AdminReportsController"],
          ["CmsUsersService", "AdminEldersService", "CatalogService", "ReportsService"],
          ["AuthService", "AssignmentsService", "CatalogItem", "AuditService"],
          [None, "Assignment", None, None]],
    edges=[("AdminCmsUsersController", "CmsUsersService", "dep", "v"),
           ("AdminEldersController", "AdminEldersService", "dep", "v"),
           ("AdminCatalogController", "CatalogService", "dep", "v"),
           ("AdminReportsController", "ReportsService", "dep", "v"),
           ("CmsUsersService", "AuthService", "dep", "v"),
           ("AdminEldersController", "AssignmentsService", "dep", "cor", dict(cx=("g", 0, 0), sa="l", sb="l", ya=40, yb=40)),
           ("AssignmentsService", "Assignment", "dep", "v"),
           ("CatalogService", "CatalogItem", "dep", "v"),
           ("ReportsService", "AuditService", "dep", "v")],
    seqs=[
        ("Phân công nhân viên & chuyên viên phụ trách (UC-82)",
         "Admin chọn Nhân viên theo dõi và Chuyên viên y tế cho một NCT Premium. Phân công cũ kết thúc (REPLACED) và bản mới được tạo "
         "trong cùng transaction với việc sao chép vào elders.assigned* (đọc nhanh cho bảng theo dõi) và chuyển báo cáo tuần DRAFT "
         "sang chuyên viên mới. Người thân nhận NOTI ASSIGNMENT_CHANGED.",
         [("A", "Admin", True), ("C", "AdminEldersController", False), ("S", "AssignmentsService", False),
          ("E", "Elder", False), ("AM", "Assignment", False), ("WR", "WeeklyReport", False), ("PU", "PushService", False)],
         [("m", "A", "C", "PUT /admin/elders/{id}/assignment"), ("m", "C", "S", "assign(elderId, staffId, spcId, by)"),
          ("m", "S", "E", "findById(elderId)"), ("r", "E", "S", "elder"), ("s", "S", "kiểm tra vai trò, ACTIVE"),
          ("alt", "plan ≠ PREMIUM"), ("r", "S", "C", "PREMIUM_REQUIRED"), ("r", "C", "A", "403"),
          ("else", "sai vai trò / bị khóa"), ("r", "S", "C", "VALIDATION_ERROR"), ("r", "C", "A", "400"),
          ("else", "hợp lệ (transaction)"), ("m", "S", "AM", "updateOne(ACTIVE → ENDED)"), ("m", "S", "AM", "create({ ACTIVE })"),
          ("m", "S", "E", "updateOne(assigned*)"), ("m", "S", "WR", "updateMany(DRAFT → spcId mới)"),
          ("m", "S", "PU", "noti(ASSIGNMENT_CHANGED)"), ("r", "S", "C", "{ staff, specialist }"), ("r", "C", "A", "200"), ("end",)]),
        ("Khóa tài khoản nhân sự CMS (UC-80)",
         "Admin khóa một tài khoản Web CMS. Hệ thống chặn khóa Admin đang hoạt động cuối cùng (LAST_ADMIN) và chặn khóa Nhân viên theo "
         "dõi còn ca chưa đóng (STAFF_HAS_OPEN_CASES, R-17). Khóa thành công thì tắt “Đang trực”, thu hồi mọi phiên và ghi nhật ký.",
         [("A", "Admin", True), ("C", "AdminCmsUsersController", False), ("S", "CmsUsersService", False),
          ("CU", "CmsUser", False), ("IC", "IncidentCase", False), ("AS", "AuthService", False), ("AU", "AuditService", False)],
         [("m", "A", "C", "PATCH /admin/cms-users/{id} {LOCKED}"), ("m", "C", "S", "update(admin, id, dto)"),
          ("m", "S", "CU", "countDocuments(ADMIN ACTIVE khác id)"), ("r", "CU", "S", "nAdmin"),
          ("m", "S", "IC", "find({ handlerId: id, isOpen })"), ("r", "IC", "S", "caseIds"),
          ("alt", "id là ADMIN và nAdmin = 0"), ("r", "S", "C", "LAST_ADMIN"), ("r", "C", "A", "409"),
          ("else", "STAFF còn ca mở"), ("r", "S", "C", "STAFF_HAS_OPEN_CASES"), ("r", "C", "A", "409 { caseIds }"),
          ("else", "hợp lệ"), ("m", "S", "CU", "updateOne(LOCKED, onDuty = false)"), ("m", "S", "AS", "revokeAll(CMS, id)"),
          ("m", "S", "AU", "log(ADMIN_LOCK_USER)"), ("r", "S", "C", "CmsUser"), ("r", "C", "A", "200"), ("end",)]),
    ],
    queries=[
        ("Đổi phân công trong một transaction",
         "await session.withTransaction(async () => {\n"
         "  await this.asgModel.updateOne({ elderId, status: 'ACTIVE' },\n"
         "    { $set: { status: 'ENDED', endedAt: now, endedReason: 'REPLACED' } }, { session });\n"
         "  await this.asgModel.create([{ elderId, staffId, specialistId, status: 'ACTIVE',\n"
         "    assignedAt: now, assignedBy: adminId }], { session });\n"
         "  await this.elderModel.updateOne({ _id: elderId },\n"
         "    { $set: { assignedStaffId: staffId, assignedSpecialistId: specialistId } }, { session });\n"
         "  await this.reportModel.updateMany({ elderId, status: 'DRAFT' }, { $set: { specialistId } }, { session });\n"
         "});"),
        ("Kiểm tra LAST_ADMIN và ca mở trước khi khóa",
         "const others = await this.cmsUserModel.countDocuments({ role: 'ADMIN', status: 'ACTIVE', _id: { $ne: id } });\n"
         "const open = await this.caseModel.find({ handlerId: id, isOpen: true }).select('_id').lean();"),
        ("Thêm mục danh mục (unique kind + name, collation vi)",
         "await this.itemModel.create({ kind, name, extra, hidden: false, sort });\n"
         "// E11000 → CATALOG_EXISTS (409)"),
        ("Chỉ mục", "assignments: { elderId: 1 } unique partial { status: 'ACTIVE' } · { staffId: 1, status: 1 }\n"
         "  · { specialistId: 1, status: 1 }\n"
         "catalog_items: { kind: 1, name: 1 } unique, collation { locale: 'vi', strength: 1 }"),
    ],
)

# =====================================================================================
# 11. config
# =====================================================================================
CONFIG = dict(
    key="config", title="Cấu hình tham số (module config)",
    intro=("Module `config` hiện thực UC-87 Cấu hình tham số: 31 tham số CFG-01..CFG-31 (đếm ngược “Tôi ổn”, chu kỳ chuông, ngưỡng "
           "chỉ số, hạn mức chăm sóc, thời điểm sinh báo cáo tuần…). Giá trị mặc định và miền giá trị nằm trong mã (`config.defaults.ts`); "
           "giá trị Admin đổi lưu ở `configs`, lịch sử ở `config_history`. ConfigService giữ cache RAM cho mọi module đọc; đổi tham số "
           "mà máy NCT dùng (CFG-01, 08..13, 15, 16, 19) thì đẩy SYNC scope=CONFIG tới mọi máy NCT."),
    classes=[
        C("AdminConfigController", "controller", "REST `/admin/configs` (#141–#143), chỉ ADMIN.",
          attrs=["- config: ConfigService"],
          methods=[("+ list(): Promise<ConfigView[]>", "GET → [{key, label, value, default, min, max, unit, updatedAt}]."),
                   ("+ update(admin: CmsJwtUser, dto: UpdateConfigDto): Promise<ConfigView[]>",
                    "PUT — tất cả hoặc không. Ngoại lệ: 400 CONFIG_OUT_OF_RANGE {key, min, max}."),
                   ("+ history(q: HistoryQuery): Promise<Page<ConfigHistory>>", "GET /admin/configs/history?key&from&to.")]),
        C("UpdateConfigDto", "dto", "Dữ liệu `PUT /admin/configs`.",
          fields=[("items: {key, value}[]", "key ∈ CFG-01..31; value theo kiểu của key."), ("reason: string", "5–500 ký tự.")]),
        C("ConfigDefaults", "constant", "`config.defaults.ts` — mặc định & miền giá trị theo hợp đồng CR-02 §7.",
          fields=[("[key]: {default, min, max, unit}", "Ví dụ CFG-01 {30, 10, 120, giây}; CFG-12 [min, max]; CFG-19 chuỗi SĐT; "
                   "CFG-30 {weekday, time}."), ("deviceKeys: string[]", "CFG-01, 08..13, 15, 16, 19 — key máy NCT dùng.")]),
        C("ConfigService", "service", "Đọc/ghi tham số, cache RAM.",
          attrs=["- configModel: Model<Config>", "- historyModel: Model<ConfigHistory>", "- cache: Map<string, ConfigValue>",
                 "- push: PushService", "- audit: AuditService"],
          methods=[("+ get(key: string): ConfigValue", "Từ cache; chưa có bản ghi → mặc định trong ConfigDefaults."),
                   ("+ getAll(): ConfigView[]", "31 tham số kèm default, min, max, unit."),
                   ("+ updateMany(items: ConfigItem[], reason: string, by: string): Promise<ConfigView[]>",
                    "Kiểm tra miền từng mục (CONFIG_OUT_OF_RANGE); transaction ghi configs + config_history; làm mới cache; "
                    "ADMIN_UPDATE_CONFIG; có key máy NCT → push SYNC scope=CONFIG.")]),
        C("PushService", "service", "Thuộc module notifications.",
          methods=[("+ toElder(deviceId: string, kind: PushKind, data: object): Promise<void>", "SYNC scope=CONFIG tới máy NCT.")]),
        C("Config", "schema", "Collection `configs`.",
          fields=[("key: string", "CFG-01..CFG-31, unique."), ("value: number | array | string | object", "Theo kiểu của key."),
                  ("updatedBy: ObjectId", "Admin."), ("updatedAt: Date", "")]),
        C("ConfigHistory", "schema", "Collection `config_history`.",
          fields=[("key: string", ""), ("oldValue, newValue", ""), ("reason: string", "≤ 500."), ("byCmsUserId: ObjectId", ""), ("at: Date", "")]),
        C("AuditService", "service", "Thuộc module audit.",
          methods=[("+ log(actor: Actor, action: AuditAction, target: Target, ctx: AuditCtx): Promise<void>", "ADMIN_UPDATE_CONFIG.")]),
    ],
    grid=[["UpdateConfigDto", "AdminConfigController", None],
          ["ConfigDefaults", "ConfigService", "PushService"],
          ["Config", "ConfigHistory", "AuditService"]],
    edges=[("AdminConfigController", "UpdateConfigDto", "dep", "h", dict(o=40)),
           ("AdminConfigController", "ConfigService", "dep", "v"),
           ("ConfigService", "ConfigDefaults", "dep", "h", dict(o=40)),
           ("ConfigService", "PushService", "dep", "h", dict(o=40)),
           ("ConfigService", "ConfigHistory", "dep", "v"),
           ("ConfigService", "Config", "dep", "bt", dict(oa=-80)),
           ("ConfigService", "AuditService", "dep", "bt", dict(oa=80))],
    seqs=[
        ("Admin sửa tham số cấu hình (UC-87)",
         "Admin sửa một hoặc nhiều tham số kèm lý do. Mọi mục được kiểm tra miền giá trị trước; một mục sai thì không mục nào được lưu. "
         "Lưu thành công: ghi lịch sử, làm mới cache RAM và — nếu có tham số máy NCT dùng — đẩy SYNC scope=CONFIG để máy NCT tải lại "
         "cấu hình (và ghi lại đặc tính config CFG-09/10 xuống vòng tay).",
         [("A", "Admin", True), ("C", "AdminConfigController", False), ("S", "ConfigService", False),
          ("D", "ConfigDefaults", False), ("CF", "Config", False), ("CH", "ConfigHistory", False), ("PU", "PushService", False)],
         [("m", "A", "C", "PUT /admin/configs { items, reason }"), ("m", "C", "S", "updateMany(items, reason, by)"),
          ("m", "S", "D", "miền giá trị từng key"), ("r", "D", "S", "{ min, max }"),
          ("alt", "có mục ngoài miền"), ("r", "S", "C", "CONFIG_OUT_OF_RANGE"), ("r", "C", "A", "400 { key, min, max }"),
          ("else", "hợp lệ (transaction)"), ("m", "S", "CF", "bulkWrite(updateOne upsert)"),
          ("m", "S", "CH", "insertMany(old, new, reason)"), ("s", "S", "làm mới cache, log ADMIN_UPDATE_CONFIG"),
          ("opt", "có key máy NCT"), ("m", "S", "PU", "toElder(*, SYNC scope=CONFIG)"), ("end",),
          ("r", "S", "C", "ConfigView[]"), ("r", "C", "A", "200"), ("end",)]),
    ],
    queries=[
        ("Ghi nhiều tham số trong một transaction",
         "await this.configModel.bulkWrite(items.map(i => ({ updateOne: {\n"
         "  filter: { key: i.key },\n"
         "  update: { $set: { value: i.value, updatedBy: by, updatedAt: now } }, upsert: true } })), { session });"),
        ("Ghi lịch sử thay đổi",
         "await this.historyModel.insertMany(items.map(i => ({ key: i.key, oldValue: this.cache.get(i.key),\n"
         "  newValue: i.value, reason, byCmsUserId: by, at: now })), { session });"),
        ("Tra lịch sử",
         "this.historyModel.find({ ...(key && { key }), at: { $gte: from, $lte: to } })\n"
         "  .sort({ at: -1 }).skip((page - 1) * size).limit(size);"),
        ("Chỉ mục", "configs: { key: 1 } unique\nconfig_history: { key: 1, at: -1 }"),
    ],
)

# =====================================================================================
# 12. audit
# =====================================================================================
AUDIT = dict(
    key="audit", title="Nhật ký truy cập dữ liệu (module audit)",
    intro=("Module `audit` hiện thực UC-89 Nhật ký truy cập dữ liệu: mọi lần xem/sửa dữ liệu nhạy cảm của NCT (hồ sơ sức khỏe, thẻ y tế, "
           "chỉ số, ảnh/clip, báo cáo tuần, camera trực tiếp, ca sự cố) và mọi thao tác quản trị ADMIN_* đều ghi vào `access_logs` "
           "(chỉ chèn, không có API sửa/xóa; TTL theo CFG-26). Người thân xem “Ai đã xem dữ liệu” 30 ngày (F-màn hồ sơ), Admin tra cứu "
           "toàn bộ trên Web CMS. Xem lặp cùng actor + action + đối tượng trong 5 phút chỉ ghi 1 bản."),
    classes=[
        C("ElderAccessLogController", "controller", "REST `GET /elders/{id}/access-logs` (#29), quyền FAM.",
          attrs=["- audit: AuditService"],
          methods=[("+ list(user: JwtUser, elderId: string): Promise<AccessLogView[]>",
                    "30 ngày gần nhất; người xem hiển thị theo vai trò + tên (actor đã ẩn danh → “Tài khoản đã xóa”).")]),
        C("AdminAuditController", "controller", "REST `GET /admin/access-logs` (#146), chỉ ADMIN.",
          attrs=["- audit: AuditService"],
          methods=[("+ search(q: AccessLogFilter): Promise<Page<AccessLog>>", "Lọc elderId, actorId, action, from, to.")]),
        C("HealthProfileService", "service", "Ví dụ nơi gọi — module health (tương tự LiveViewService, FilesService, CmsUsersService…).",
          methods=[("+ get(elderId: string, viewer: Viewer): Promise<HealthProfileDto>", "Gọi audit.log(VIEW_HEALTH_PROFILE).")]),
        C("AuditService", "service", "Ghi và tra cứu access_logs.",
          attrs=["- logModel: Model<AccessLog>", "- config: ConfigService"],
          methods=[("+ log(actor: Actor, action: AuditAction, target: Target, ctx: AuditCtx): Promise<void>",
                    "Gộp 5 phút: đã có bản cùng actor.id + action + target.id trong 5 phút → bỏ qua; ngược lại chèn {at, actor, action, "
                    "elderId, target, caseId, channel, ip, purgeAt = at + CFG-26 tháng}. Lỗi ghi log không chặn thao tác chính."),
                   ("+ search(filter: AccessLogFilter): Promise<Page<AccessLog>>", "Cho Admin, mới nhất trước."),
                   ("+ forElder(elderId: string, days: number): Promise<AccessLogView[]>", "Cho người thân (#29), days = 30.")]),
        C("AccessLog", "schema", "Collection `access_logs` (chỉ chèn).",
          fields=[("at: Date", "idx (elderId, at desc), (actor.id, at desc)."), ("actor: {type, id, role}", "USER | CMS | ELDER_DEVICE; id = null khi ẩn danh."),
                  ("action: AuditAction", "VIEW_* · EDIT_HEALTH_PROFILE · LIVE_VIEW · CASE_VIEW · EXPORT_REPORT · ADMIN_*."),
                  ("elderId?: ObjectId", ""), ("target: {dataType, id}", ""), ("caseId?: ObjectId", "Lý do truy cập theo ca."),
                  ("channel: string", "APP | CMS."), ("ip: string", ""), ("purgeAt: Date", "TTL = at + CFG-26.")]),
    ],
    grid=[["ElderAccessLogController", "AdminAuditController", "HealthProfileService"],
          [None, "AuditService", None],
          [None, "AccessLog", None]],
    edges=[("ElderAccessLogController", "AuditService", "dep", "bt", dict(ob=-70)),
           ("AdminAuditController", "AuditService", "dep", "v"),
           ("HealthProfileService", "AuditService", "dep", "bt", dict(ob=70)),
           ("AuditService", "AccessLog", "dep", "v")],
    seqs=[
        ("Ghi nhật ký khi xem dữ liệu sức khỏe — gộp 5 phút (UC-89)",
         "Chuyên viên y tế mở hồ sơ sức khỏe của NCT phụ trách. HealthProfileService ghi VIEW_HEALTH_PROFILE kèm caseId (nếu xem theo ca); "
         "AuditService bỏ qua nếu cùng người, cùng hành động, cùng đối tượng đã ghi trong 5 phút (tránh ghi theo mỗi lần làm mới màn hình).",
         [("SP", "Chuyên viên y tế", True), ("AC", "AdminHealthController", False), ("HS", "HealthProfileService", False),
          ("AS", "AuditService", False), ("AL", "AccessLog", False)],
         [("m", "SP", "AC", "GET /admin/elders/{id}/health-profile"), ("m", "AC", "HS", "get(elderId, viewer)"),
          ("m", "HS", "AS", "log(actor, VIEW_HEALTH_PROFILE, target, ctx)"),
          ("m", "AS", "AL", "findOne(cùng actor, action, target, 5 phút)"), ("r", "AL", "AS", "log | null"),
          ("opt", "null"), ("m", "AS", "AL", "insertOne({ …, purgeAt = at + CFG-26 })"), ("end",),
          ("r", "AS", "HS", "void"), ("r", "HS", "AC", "HealthProfileDto"), ("r", "AC", "SP", "200")]),
        ("Người thân xem “Ai đã xem dữ liệu” (UC-89)",
         "Người thân có quyền FAM xem danh sách 30 ngày gần nhất: ai (vai trò, tên), xem gì, lúc nào, theo ca nào.",
         [("F", "Người thân", True), ("C", "ElderAccessLogController", False), ("AS", "AuditService", False), ("AL", "AccessLog", False)],
         [("m", "F", "C", "GET /elders/{id}/access-logs"), ("m", "C", "AS", "forElder(elderId, 30)"),
          ("m", "AS", "AL", "find({ elderId, at ≥ now − 30 ngày })"), ("r", "AL", "AS", "logs"),
          ("s", "AS", "map actor → vai trò, tên"), ("r", "AS", "C", "AccessLogView[]"), ("r", "C", "F", "200")]),
    ],
    queries=[
        ("Gộp xem lặp trong 5 phút",
         "const dup = await this.logModel.exists({ 'actor.id': actor.id, action, 'target.id': target.id,\n"
         "  at: { $gte: new Date(Date.now() - 5 * 60_000) } });\n"
         "if (!dup) await this.logModel.create({ at: now, actor, action, elderId, target, caseId, channel, ip,\n"
         "  purgeAt: addMonths(now, cfg26) });"),
        ("Nhật ký 30 ngày cho người thân",
         "this.logModel.find({ elderId, at: { $gte: subDays(now, 30) } }).sort({ at: -1 }).limit(500).lean();"),
        ("Tra cứu cho Admin",
         "this.logModel.find(filter).sort({ at: -1 }).skip((page - 1) * size).limit(size).lean();"),
        ("Chỉ mục", "access_logs: { elderId: 1, at: -1 } · { 'actor.id': 1, at: -1 } · { purgeAt: 1 } TTL (expireAfterSeconds: 0)"),
    ],
)

# =====================================================================================
# 13. jobs
# =====================================================================================
JOBS = dict(
    key="jobs", title="Hẹn giờ bền vững (module jobs)",
    intro=("Module `jobs` là Bộ hẹn giờ (jobs) của hệ thống (ADR-03): mọi việc hẹn giờ — đếm ngược “Tôi ổn”, lặp chuông, leo thang ca, "
           "hết hạn Premium/đơn thanh toán, sinh và tự phát hành báo cáo tuần, kiểm tra camera/vòng tay/dịch vụ AI, gộp chỉ số theo giờ, "
           "dọn dữ liệu — được lưu thành bản ghi `jobs` (14 loại) để không mất khi khởi động lại. JobRunner quét mỗi 2 s, nhận job bằng "
           "cập nhật có điều kiện, gọi handler theo `type`; lỗi thì thử lại 30 s × attempts, tối đa 5 lần. Job cron do @nestjs/schedule "
           "sinh bản ghi lúc tới giờ. Handler luôn kiểm tra điều kiện trước nên chạy lặp vô hại."),
    classes=[
        C("CronScheduler", "component", "Các phương thức @Cron của @nestjs/schedule — sinh bản ghi job định kỳ lúc tới giờ.",
          attrs=["- jobs: JobsService", "- config: ConfigService"],
          methods=[("+ everyMinute(): Promise<void>", "CAMERA_CHECK, BAND_CHECK, AI_HEARTBEAT_CHECK."),
                   ("+ hourly(): Promise<void>", "VITALS_ROLLUP lúc phút :05."),
                   ("+ daily(): Promise<void>", "PURGE lúc 03:00."),
                   ("+ weekly(): Promise<void>", "WEEKLY_REPORT (cha) theo CFG-30 (mặc định Thứ Hai 07:00).")]),
        C("JobRunner", "component", "Bộ chạy job (@Interval 2000 ms).",
          attrs=["- jobModel: Model<Job>", "- handlers: JobHandlers"],
          methods=[("+ tick(): Promise<void>", "Lặp nhận và chạy tới khi hết việc, tối đa 50 job/lượt."),
                   ("- claim(): Promise<Job | null>",
                    "findOneAndUpdate {PENDING, runAt ≤ now} hoặc {RUNNING, lockedAt < now − 60 s} → RUNNING, lockedAt = now, $inc attempts; "
                    "sort runAt tăng."),
                   ("- finish(job: Job, err?: Error): Promise<void>",
                    "Thành công → DONE, purgeAt = +7 ngày. Lỗi: attempts < 5 → PENDING, runAt = now + 30 s × attempts; ngược lại FAILED, lastError.")]),
        C("JobHandlers", "component", "Registry type → handler (14 loại).",
          attrs=["- map: Map<JobType, JobHandler>"],
          methods=[("+ get(type: JobType): JobHandler", "Không có handler → lỗi cấu hình (job FAILED).")]),
        C("JobsService", "service", "API hẹn giờ cho các module.",
          attrs=["- jobModel: Model<Job>"],
          methods=[("+ schedule(type: JobType, runAt: Date, payload: object, dedupeKey?: string): Promise<void>",
                    "Có dedupeKey → upsert theo {dedupeKey, PENDING} (hẹn lại = thay runAt, payload); không có → chèn mới."),
                   ("+ cancel(dedupeKey: string): Promise<void>", "Job PENDING cùng khóa → CANCELLED, purgeAt = +7 ngày."),
                   ("+ reschedule(dedupeKey: string, runAt: Date): Promise<void>", "Đổi runAt của job PENDING.")]),
        C("Job", "schema", "Collection `jobs`.",
          fields=[("type: JobType", "COUNTDOWN_EXPIRE, ALARM_REPEAT, CASE_ESCALATE, … PURGE (14)."), ("runAt: Date", "idx (status, runAt)."),
                  ("payload: object", "Ví dụ {eventId} / {caseId} / {elderId}."), ("dedupeKey?: string", "unique partial {status: 'PENDING'}."),
                  ("status: JobStatus", "PENDING | RUNNING | DONE | CANCELLED | FAILED."), ("lockedAt?: Date", ""),
                  ("attempts: number", "≤ 5."), ("lastError?: string", "≤ 500."), ("purgeAt?: Date", "TTL.")]),
        C("JobHandler", "interface", "Hợp đồng chung của handler.",
          methods=[("+ handle(payload: object): Promise<void>", "Idempotent: kiểm tra điều kiện trước khi làm.")]),
        C("CountdownExpireHandler", "handler", "COUNTDOWN_EXPIRE:<eventId>.",
          attrs=["- events: EventsService"],
          methods=[("+ handle(p: {eventId}): Promise<void>", "EventsService.onCountdownExpire(eventId).")]),
        C("CaseEscalateHandler", "handler", "ESCALATE:<caseId>.",
          attrs=["- cases: CasesService"],
          methods=[("+ handle(p: {caseId}): Promise<void>", "CasesService.escalate(caseId) (quá CFG-18 chưa ai nhận).")]),
        C("PremiumExpireHandler", "handler", "PREMIUM_EXPIRE:<elderId>.",
          attrs=["- subs: SubscriptionsService"],
          methods=[("+ handle(p: {elderId}): Promise<void>", "SubscriptionsService.expire(elderId) — §4.9 LLD.")]),
    ],
    grid=[["CronScheduler", "JobRunner", "JobHandlers"],
          ["JobsService", "Job", "JobHandler"],
          ["CountdownExpireHandler", "CaseEscalateHandler", "PremiumExpireHandler"]],
    edges=[("CronScheduler", "JobsService", "dep", "v"),
           ("JobRunner", "Job", "dep", "v"),
           ("JobRunner", "JobHandlers", "assoc", "h", dict(o=40)),
           ("JobsService", "Job", "dep", "h", dict(o=40)),
           ("JobHandlers", "JobHandler", "agg", "v"),
           ("CountdownExpireHandler", "JobHandler", "real", "tb", dict(oa=0, ob=0, mo=30)),
           ("CaseEscalateHandler", "JobHandler", "real", "tb", dict(oa=0, ob=0, mo=30)),
           ("PremiumExpireHandler", "JobHandler", "real", "v")],
    seqs=[
        ("Bộ chạy job — nhận, chạy, thử lại (LLD §4.11)",
         "Mỗi 2 s JobRunner nhận job tới hạn bằng findOneAndUpdate có điều kiện (nhiều instance cũng không chạy trùng; job RUNNING quá "
         "60 s được nhận lại). Handler theo type xử lý payload; thành công → DONE, lỗi → hẹn lại 30 s × attempts, quá 5 lần → FAILED.",
         [("R", "JobRunner", False), ("JM", "Job", False), ("HR", "JobHandlers", False), ("H", "JobHandler", False)],
         [("loop", "mỗi 2 s, ≤ 50 job/lượt"),
          ("m", "R", "JM", "findOneAndUpdate(tới hạn → RUNNING, $inc attempts)"), ("r", "JM", "R", "job | null"),
          ("opt", "job ≠ null"),
          ("m", "R", "HR", "get(job.type)"), ("r", "HR", "R", "handler"),
          ("m", "R", "H", "handle(job.payload)"), ("r", "H", "R", "ok | error"),
          ("alt", "ok"), ("m", "R", "JM", "updateOne(DONE, purgeAt)"),
          ("else", "lỗi, attempts < 5"), ("m", "R", "JM", "updateOne(PENDING, runAt += 30 s × attempts)"),
          ("else", "lỗi, attempts = 5"), ("m", "R", "JM", "updateOne(FAILED, lastError)"), ("end",),
          ("end",), ("end",)]),
        ("Hẹn và hủy job theo dedupeKey",
         "Ví dụ đếm ngược “Tôi ổn”: EventsService hẹn COUNTDOWN_EXPIRE với khóa COUNTDOWN:<eventId>; NCT bấm “Tôi ổn” trước hạn thì "
         "hủy theo khóa. Index unique partial trên dedupeKey (chỉ job PENDING) bảo đảm mỗi khóa chỉ có một job chờ; hẹn lại = thay runAt.",
         [("ES", "EventsService", False), ("JS", "JobsService", False), ("JM", "Job", False), ("R", "JobRunner", False)],
         [("m", "ES", "JS", "schedule(COUNTDOWN_EXPIRE, runAt, {eventId}, key)"),
          ("m", "JS", "JM", "updateOne({ dedupeKey, PENDING }, upsert)"), ("r", "JS", "ES", "void"),
          ("alt", "NCT bấm “Tôi ổn” trước hạn"), ("m", "ES", "JS", "cancel('COUNTDOWN:' + id)"),
          ("m", "JS", "JM", "updateOne(PENDING → CANCELLED)"), ("r", "JS", "ES", "void"),
          ("else", "hết CFG-01"), ("m", "R", "JM", "nhận job (§4.11)"), ("m", "R", "ES", "onCountdownExpire(eventId)"), ("end",)]),
    ],
    queries=[
        ("Nhận job tới hạn (chống chạy trùng)",
         "const job = await this.jobModel.findOneAndUpdate(\n"
         "  { $or: [{ status: 'PENDING', runAt: { $lte: now } },\n"
         "          { status: 'RUNNING', lockedAt: { $lt: new Date(now.getTime() - 60_000) } }] },\n"
         "  { $set: { status: 'RUNNING', lockedAt: now }, $inc: { attempts: 1 } },\n"
         "  { sort: { runAt: 1 }, new: true });"),
        ("Hẹn job theo dedupeKey (thay nếu đã có job chờ)",
         "await this.jobModel.updateOne(\n"
         "  { dedupeKey, status: 'PENDING' },\n"
         "  { $set: { type, runAt, payload }, $setOnInsert: { attempts: 0 } },\n"
         "  { upsert: true });"),
        ("Hủy job theo khóa",
         "await this.jobModel.updateOne({ dedupeKey, status: 'PENDING' },\n"
         "  { $set: { status: 'CANCELLED', purgeAt: addDays(now, 7) } });"),
        ("Thử lại khi lỗi",
         "await this.jobModel.updateOne({ _id: job._id }, job.attempts < 5\n"
         "  ? { $set: { status: 'PENDING', runAt: new Date(Date.now() + 30_000 * job.attempts), lastError } }\n"
         "  : { $set: { status: 'FAILED', lastError, purgeAt: addDays(now, 7) } });"),
        ("Chỉ mục", "jobs: { status: 1, runAt: 1 } · { dedupeKey: 1 } unique partial { status: 'PENDING' }\n"
         "  · { purgeAt: 1 } TTL (expireAfterSeconds: 0)"),
    ],
)

# =====================================================================================
# 14. notifications
# =====================================================================================
NOTIFICATIONS = dict(
    key="notifications", title="Thông báo đẩy & realtime (module notifications)",
    intro=("Module `notifications` gửi push FCM (data-only, luôn có `audience` ELDER | FAMILY để một app hai chế độ định tuyến) và "
           "phát sự kiện Socket.IO cho Web CMS (namespace `/admin`) và màn tiến trình ca của người thân (namespace `/family`). Phục vụ "
           "UC-21 Phát báo động người thân & lặp chuông, UC-50 Ca trực & bảng theo dõi realtime, UC-56 Người thân theo dõi tiến trình ca sự cố và mọi NOTI. Module sở hữu `push_tokens`; "
           "token FCM do `PUT /me/push-token` (#10) và `PUT /elder/push-token` (#50) đăng ký."),
    classes=[
        C("PushService", "service", "Gửi FCM qua firebase-admin; timeout 5 s, lỗi tạm thử lại 2 lần (0,5 s, 2 s).",
          attrs=["- tokenModel: Model<PushToken>", "- fcm: Messaging"],
          methods=[("+ alarm(recipients: string[], data: AlarmData): Promise<SendResult>",
                    "kind ALARM, audience FAMILY, android.priority high (full-screen + chuông). Không có token → noRecipients = true."),
                   ("+ noti(recipients: string[], category: NotiCategory, data: object): Promise<void>",
                    "kind NOTI {category, title, body, elderId?, refId?} — title/body chỉ tên + loại việc, không giá trị y tế."),
                   ("+ toElder(deviceId: string, kind: PushKind, data: object): Promise<void>",
                    "COUNTDOWN, STATUS, SYNC, LIVE_VIEW, LIVE_WATCH, DEVICE_REVOKED tới máy NCT (audience ELDER)."),
                   ("+ registerToken(ownerType: OwnerType, ownerId: string, fcmToken: string, refreshTokenId?: string): Promise<void>",
                    "Upsert theo (fcmToken, ownerType)."),
                   ("+ removeToken(fcmToken: string): Promise<void>", "Khi FCM trả UNREGISTERED hoặc đăng xuất.")]),
        C("Messaging", "library", "firebase-admin `messaging()`.",
          methods=[("+ sendEachForMulticast(msg: MulticastMessage): Promise<BatchResponse>", "Gửi tới nhiều token, trả kết quả từng token.")]),
        C("RealtimeGateway", "gateway", "Socket.IO, path /api/v1/admin/ws; namespace /admin (JWT CMS) và /family (JWT người thân).",
          attrs=["- access: HealthAccessService", "- links: LinksService"],
          methods=[("+ handleConnection(socket: Socket): Promise<void>",
                    "Xác minh token lúc handshake; /admin tự vào phòng cms, admin, staff:onduty, user:<id> theo vai trò. Sai → connect_error UNAUTHENTICATED."),
                   ("+ onEldersSubscribe(socket: Socket, body: {elderIds}): Promise<Ack>",
                    "≤ 50 id; vào phòng elder:<id> cho id có CMS-H → ack {ok, granted[]}."),
                   ("+ onCaseSubscribe(socket: Socket, body: {caseId}): Promise<Ack>", "/admin: quyền xem ca · /family: FAM."),
                   ("+ emitToCms(room: string, event: string, payload: object): void", "case.created, case.updated, vitals.tick, band.status, elder.status."),
                   ("+ emitToFamily(caseId: string, payload: CaseProgress): void", "case.updated trong /family.")]),
        C("PushToken", "schema", "Collection `push_tokens`.",
          fields=[("fcmToken: string", "unique (fcmToken, ownerType)."), ("ownerType: OwnerType", "USER | ELDER_DEVICE."),
                  ("ownerId: ObjectId", "users / elder_devices."), ("refreshTokenId?: ObjectId", "Đăng xuất → xóa token USER của phiên.")]),
        C("HealthAccessService", "service", "Thuộc module health.",
          methods=[("+ level(cmsUser: CmsJwtUser, elderId: string): Promise<AccessLevel | null>", "Quyền vào phòng elder:<id>.")]),
        C("LinksService", "service", "Thuộc module elders.",
          methods=[("+ getAccess(userId: string, elderId: string): Promise<'FAM' | null>", "Quyền vào phòng case:<id> ở /family.")]),
    ],
    grid=[["PushService", "Messaging", "RealtimeGateway", None],
          ["PushToken", None, "HealthAccessService", "LinksService"]],
    edges=[("PushService", "Messaging", "dep", "h", dict(o=40)),
           ("PushService", "PushToken", "dep", "v"),
           ("RealtimeGateway", "HealthAccessService", "dep", "v"),
           ("RealtimeGateway", "LinksService", "dep", "bt", dict(oa=90))],
    seqs=[
        ("Gửi ALARM tới người thân và dọn token hỏng (UC-21)",
         "AlarmService gửi vòng chuông ALARM tới mọi thiết bị người thân. PushService lấy token USER, gửi multicast ưu tiên cao; "
         "token trả UNREGISTERED bị xóa, lỗi tạm thì thử lại. Gửi thất bại không chặn luồng — vòng ALARM_REPEAT kế tiếp gửi lại.",
         [("AS", "AlarmService", False), ("PS", "PushService", False), ("PT", "PushToken", False), ("FB", "Messaging", False)],
         [("m", "AS", "PS", "alarm(recipients, data)"), ("m", "PS", "PT", "find({ USER, ownerId ∈ recipients })"),
          ("r", "PT", "PS", "tokens"),
          ("alt", "không có token"), ("r", "PS", "AS", "{ noRecipients: true }"),
          ("else", "có token"), ("m", "PS", "FB", "sendEachForMulticast(ALARM, high)"), ("r", "FB", "PS", "responses[]"),
          ("loop", "mỗi phản hồi lỗi"),
          ("alt", "UNREGISTERED"), ("m", "PS", "PT", "deleteOne({ fcmToken })"),
          ("else", "UNAVAILABLE / INTERNAL"), ("s", "PS", "thử lại 0,5 s, 2 s"), ("end",), ("end",),
          ("r", "PS", "AS", "{ sent, failed }"), ("end",)]),
        ("Web CMS kết nối realtime và nhận chỉ số (UC-50, UC-41)",
         "Bảng theo dõi C02 kết nối namespace /admin, xin vào phòng elder:<id> của các NCT đang hiển thị; gateway chỉ cấp phòng cho NCT "
         "mà tài khoản có quyền CMS-H. Mỗi lô chỉ số (và mỗi latest 5 s khi có người xem) VitalsService phát vitals.tick vào phòng đó.",
         [("S", "Nhân viên theo dõi", True), ("G", "RealtimeGateway", False), ("HA", "HealthAccessService", False),
          ("VS", "VitalsService", False)],
         [("m", "S", "G", "connect /admin { auth.token }"), ("s", "G", "verify JWT, join cms, staff:onduty"),
          ("r", "G", "S", "connected"), ("m", "S", "G", "elders.subscribe { elderIds }"),
          ("loop", "mỗi elderId"), ("m", "G", "HA", "level(cmsUser, elderId)"), ("r", "HA", "G", "level | null"), ("end",),
          ("s", "G", "join elder:<id> được cấp"), ("r", "G", "S", "ack { ok, granted[] }"),
          ("m", "VS", "G", "emitToCms(elder:<id>, vitals.tick)"), ("m", "G", "S", "vitals.tick { hr, spo2, worn }")]),
    ],
    queries=[
        ("Token của người thân nhận ALARM / NOTI",
         "const tokens = await this.tokenModel.find({ ownerType: 'USER', ownerId: { $in: userIds } })\n"
         "  .select('fcmToken').lean();"),
        ("Đăng ký / đổi token",
         "await this.tokenModel.updateOne({ fcmToken, ownerType },\n"
         "  { $set: { ownerId, refreshTokenId } }, { upsert: true });"),
        ("Xóa token hỏng / khi đăng xuất",
         "await this.tokenModel.deleteMany({ fcmToken: { $in: deadTokens } });\n"
         "await this.tokenModel.deleteMany({ ownerType: 'USER', refreshTokenId: sid });"),
        ("Chỉ mục", "push_tokens: { fcmToken: 1, ownerType: 1 } unique · { ownerType: 1, ownerId: 1 }"),
    ],
)

# =====================================================================================
# 15. files
# =====================================================================================
FILES = dict(
    key="files", title="Lưu trữ ảnh/clip sự kiện (module files)",
    intro=("Module `files` lưu ảnh và clip sự kiện ngã từ Dịch vụ AI phát hiện ngã (UC-11) và phục vụ tải về có kiểm tra quyền "
           "(UC-23 Lịch sử sự kiện). Tệp mã hóa AES-256-GCM trên đĩa `/data/files/<yyyy>/<mm>/<uuid>.bin` (IV + tag ở đầu tệp), "
           "bản ghi ở collection `files`; quá CFG-07 ngày thì job PURGE xóa tệp rồi xóa bản ghi. Người thân cần quyền FAM, nhân sự CMS cần "
           "CMS-H; mọi lần xem ghi VIEW_EVENT_MEDIA."),
    classes=[
        C("FilesController", "controller", "REST `GET /files/{fileId}` (#44) — FAM hoặc CMS-H.",
          attrs=["- files: FilesService"],
          methods=[("+ download(viewer: Viewer, fileId: string, res: Response): Promise<void>",
                    "Stream đã giải mã, Content-Type theo mime. Ngoại lệ: 404 NOT_FOUND, 410 FILE_EXPIRED.")]),
        C("InternalFallController", "controller", "Thuộc module events — nhận multipart từ Dịch vụ AI.",
          attrs=["- files: FilesService", "- events: EventsService"],
          methods=[("+ fall(dto: AiFallDto, image: Buffer, clip: Buffer): Promise<EventResult>",
                    "Lưu ảnh + clip qua FilesService.save() rồi EventsService.createFall().")]),
        C("FilesService", "service", "Mã hóa / giải mã và kiểm soát truy cập tệp.",
          attrs=["- fileModel: Model<File>", "- key: Buffer (FILES_KEY)", "- links: LinksService", "- access: HealthAccessService",
                 "- audit: AuditService"],
          methods=[("+ save(stream: Readable, meta: FileMeta): Promise<string>",
                    "Kiểm tra magic bytes (JPEG / MP4) và kích thước (clip ≤ 20 MB); IV 12 byte ngẫu nhiên, AES-256-GCM; ghi tệp; "
                    "tạo bản ghi files với purgeAt = now + CFG-07 ngày, uploadedBy SYSTEM. Output: fileId."),
                   ("+ openDecrypted(fileId: string, viewer: Viewer): Promise<DecryptedFile>",
                    "Tìm bản ghi; kiểm tra quyền: USER → LinksService.getAccess = FAM, CMS → HealthAccessService.level ≠ null "
                    "(không có → NOT_FOUND); purgeAt ≤ now → FILE_EXPIRED; ghi VIEW_EVENT_MEDIA; trả stream giải mã + mime."),
                   ("+ delete(fileId: string): Promise<void>", "Job PURGE: xóa tệp trên đĩa rồi xóa bản ghi.")]),
        C("File", "schema", "Collection `files`.",
          fields=[("kind: FileKind", "EVENT_IMAGE | EVENT_CLIP."), ("elderId: ObjectId", "Kiểm tra quyền."), ("eventId?: ObjectId", ""),
                  ("mime: string", "Kiểm tra magic bytes."), ("sizeBytes: number", ""), ("storagePath: string", "/data/files/<yyyy>/<mm>/<uuid>.bin."),
                  ("purgeAt: Date", "createdAt + CFG-07."), ("uploadedBy: {type, id}", "SYSTEM.")]),
        C("LinksService", "service", "Thuộc module elders.",
          methods=[("+ getAccess(userId: string, elderId: string): Promise<'FAM' | null>", "Quyền người thân.")]),
        C("HealthAccessService", "service", "Thuộc module health.",
          methods=[("+ level(cmsUser: CmsJwtUser, elderId: string): Promise<AccessLevel | null>", "Quyền CMS-H.")]),
        C("AuditService", "service", "Thuộc module audit.",
          methods=[("+ log(actor: Actor, action: AuditAction, target: Target, ctx: AuditCtx): Promise<void>", "VIEW_EVENT_MEDIA.")]),
    ],
    grid=[["FilesController", "InternalFallController", None, None],
          ["FilesService", None, None, None],
          ["File", "LinksService", "HealthAccessService", "AuditService"]],
    edges=[("FilesController", "FilesService", "dep", "v"),
           ("InternalFallController", "FilesService", "dep", "bt", dict(ob=70)),
           ("FilesService", "File", "dep", "v"),
           ("FilesService", "LinksService", "dep", "bt", dict(oa=25, mo=14)),
           ("FilesService", "HealthAccessService", "dep", "bt", dict(oa=55, mo=30)),
           ("FilesService", "AuditService", "dep", "bt", dict(oa=85, mo=46))],
    seqs=[
        ("Lưu ảnh/clip từ Dịch vụ AI phát hiện ngã (UC-11)",
         "Dịch vụ AI gửi multipart gồm ảnh khoảnh khắc ngã và clip 10 s. Từng tệp được kiểm tra định dạng bằng magic bytes, mã hóa "
         "AES-256-GCM rồi ghi đĩa; bản ghi files mang purgeAt theo CFG-07. Sau đó sự kiện FALL nguồn CAMERA được tạo kèm id tệp.",
         [("AI", "Dịch vụ AI phát hiện ngã", True), ("IC", "InternalFallController", False), ("FS", "FilesService", False),
          ("D", "/data/files", False), ("FM", "File", False), ("ES", "EventsService", False)],
         [("m", "AI", "IC", "POST /internal/fall-events (multipart)"),
          ("loop", "image, clip"), ("m", "IC", "FS", "save(stream, meta)"), ("s", "FS", "magic bytes, AES-256-GCM"),
          ("m", "FS", "D", "ghi <uuid>.bin"), ("m", "FS", "FM", "create({ purgeAt: +CFG-07 })"), ("r", "FS", "IC", "fileId"), ("end",),
          ("m", "IC", "ES", "createFall(dto, files)"), ("r", "ES", "IC", "{ eventId, merged, status }"), ("r", "IC", "AI", "201")]),
        ("Tải ảnh/clip có kiểm tra quyền (UC-23)",
         "Người thân mở chi tiết sự kiện và tải ảnh/clip. FilesService kiểm tra quyền FAM (nhân sự CMS: CMS-H), hạn lưu trữ, rồi "
         "giải mã dạng stream. Không có quyền trả NOT_FOUND để không lộ sự tồn tại của tệp.",
         [("F", "Người thân", True), ("C", "FilesController", False), ("FS", "FilesService", False), ("FM", "File", False),
          ("LS", "LinksService", False), ("D", "/data/files", False), ("AU", "AuditService", False)],
         [("m", "F", "C", "GET /files/{fileId}"), ("m", "C", "FS", "openDecrypted(fileId, viewer)"),
          ("m", "FS", "FM", "findById(fileId)"), ("r", "FM", "FS", "file | null"),
          ("m", "FS", "LS", "getAccess(userId, elderId)"), ("r", "LS", "FS", "FAM | null"),
          ("alt", "không có tệp / không có quyền"), ("r", "FS", "C", "NOT_FOUND"), ("r", "C", "F", "404"),
          ("else", "purgeAt ≤ now"), ("r", "FS", "C", "FILE_EXPIRED"), ("r", "C", "F", "410"),
          ("else", "hợp lệ"), ("m", "FS", "D", "đọc + giải mã stream"), ("m", "FS", "AU", "log(VIEW_EVENT_MEDIA)"),
          ("r", "FS", "C", "stream, mime"), ("r", "C", "F", "200 image/jpeg | video/mp4"), ("end",)]),
    ],
    queries=[
        ("Tạo bản ghi tệp",
         "const f = await this.fileModel.create({ kind, elderId, eventId, mime, sizeBytes, storagePath,\n"
         "  purgeAt: addDays(now, cfg07), uploadedBy: { type: 'SYSTEM' } });"),
        ("Đọc bản ghi khi tải",
         "const f = await this.fileModel.findById(fileId).lean();"),
        ("Job PURGE — tệp quá hạn",
         "const old = await this.fileModel.find({ purgeAt: { $lte: now } }).limit(500).lean();\n"
         "for (const f of old) { await fs.rm(f.storagePath, { force: true }); }\n"
         "await this.fileModel.deleteMany({ _id: { $in: old.map(f => f._id) } });"),
        ("Chỉ mục", "files: { purgeAt: 1 } · { eventId: 1 } · { elderId: 1 }"),
    ],
)

# =====================================================================================
# 16. ai
# =====================================================================================
AI = dict(
    key="ai", title="Dịch vụ AI phát hiện ngã (dịch vụ ai — Python)",
    intro=("Dịch vụ `ai` (Python, chạy trên máy có GPU) là actor Dịch vụ AI phát hiện ngã của UC-11 Phát hiện ngã bằng camera (AI) và UC-14 "
           "Cảnh báo camera mất kết nối. Mỗi camera có một luồng đọc RTSP 5 fps vào bộ đệm vòng 10 s; YOLO26-pose suy luận theo lô trên "
           "GPU; luật ngã đánh giá chuỗi keypoints; khi ngã thì ghi clip 5 s trước + 5 s sau và gửi về backend qua API nội bộ "
           "(`X-Service-Token`). Lớp dưới đây tương ứng các tệp main.py, config_sync.py, camera_worker.py, detector.py, fall_rules.py, "
           "clip_writer.py, reporter.py (LLD §2.4); tên phương thức là thiết kế mức code của nhóm."),
    classes=[
        C("Main", "module", "main.py — vòng đời dịch vụ.",
          attrs=["- workers: dict[str, CameraWorker]", "- sync: ConfigSync", "- reporter: Reporter", "- detector: Detector"],
          methods=[("+ run() -> None", "Khởi tạo Detector (nạp model lên GPU), ConfigSync, Reporter; chạy vòng chính tới khi dừng."),
                   ("+ apply(cameras: list[CameraCfg], config: AiConfig) -> None",
                    "So danh sách: camera mới → tạo CameraWorker; camera bị bỏ / PAUSED / DISABLED → dừng worker; cập nhật ngưỡng.")]),
        C("ConfigSync", "module", "config_sync.py — đồng bộ danh sách camera.",
          attrs=["- interval: int = 30"],
          methods=[("+ poll() -> tuple[list[CameraCfg], AiConfig]",
                    "GET /internal/cameras mỗi 30 s → {config: {confidence, lieSeconds, mergeMinutes}, cameras: [{id, elderId, rtspUrl, status}]}.")]),
        C("Reporter", "module", "reporter.py — gọi API nội bộ backend.",
          attrs=["- base_url: str", "- service_token: str", "- pending: deque (≤ 5 phút)"],
          methods=[("+ fall_event(cam_id: str, detected_at: datetime, conf: float, image: bytes, clip: bytes) -> None",
                    "POST /internal/fall-events (multipart). Timeout 10 s, thử lại 1, 3, 9 s; vẫn lỗi → giữ RAM ≤ 5 phút. 409 CAM_PAUSED → bỏ."),
                   ("+ camera_status(statuses: list[CamStatus]) -> None", "POST /internal/camera-status mỗi 30 s."),
                   ("+ heartbeat() -> None", "POST /internal/heartbeat mỗi 30 s {sentAt, version, gpu, workers}.")]),
        C("Detector", "module", "detector.py — YOLO26-pose.",
          attrs=["- model: YOLO"],
          methods=[("+ infer(frames: list[Frame]) -> list[list[Pose]]", "Suy luận theo lô trên GPU, trả keypoints từng người từng khung.")]),
        C("CameraWorker", "module", "camera_worker.py — 1 luồng / camera.",
          attrs=["- cam: CameraCfg", "- buffer: RingBuffer (10 s)", "- last_frame_at: datetime"],
          methods=[("+ run() -> None", "Đọc RTSP, lấy mẫu 5 fps vào ring buffer; gửi khung cho Detector; đưa keypoints vào FallRules."),
                   ("+ on_fall(decision: FallDecision) -> None", "Chụp ảnh khoảnh khắc, gọi ClipWriter, Reporter.fall_event."),
                   ("+ status() -> CamStatus", "{id, streamOk, lastFrameAt} cho camera_status.")]),
        C("ClipWriter", "module", "clip_writer.py.",
          methods=[("+ write(before: list[Frame], after: list[Frame]) -> bytes", "5 s trước + 5 s sau → MP4 H.264 (≤ 20 MB).")]),
        C("FallRules", "module", "fall_rules.py — luật ngã (có test_fall_rules.py chạy trên keypoints ghi sẵn).",
          attrs=["- confidence: float (CFG-03)", "- lie_seconds: int (CFG-04)", "- tracks: dict"],
          methods=[("+ update(cam_id: str, poses: list[Pose], t: float) -> FallDecision | None",
                    "Đứng/ngồi → ngã: tốc độ hạ tâm thân lớn + trục thân gần ngang + nằm ≥ CFG-04 s; độ tin cậy ≥ CFG-03. "
                    "Trả {confidence, multiPerson, t} khi xác nhận.")]),
    ],
    grid=[["ConfigSync", "Main", "Reporter"],
          ["Detector", "CameraWorker", "ClipWriter"],
          [None, "FallRules", None]],
    edges=[("Main", "ConfigSync", "assoc", "h", dict(o=40)),
           ("Main", "Reporter", "assoc", "h", dict(o=40)),
           ("Main", "CameraWorker", "comp", "v"),
           ("CameraWorker", "Detector", "dep", "h", dict(o=40)),
           ("CameraWorker", "ClipWriter", "dep", "h", dict(o=40)),
           ("CameraWorker", "FallRules", "dep", "v"),
           ("CameraWorker", "Reporter", "dep", "tb", dict(oa=55, mo=30))],
    seqs=[
        ("Camera phát hiện ngã → gửi backend (UC-11)",
         "Mỗi khung (5 fps) đi qua Detector rồi FallRules. Khi luật xác nhận ngã (độ tin cậy ≥ CFG-03, nằm ≥ CFG-04 s), CameraWorker "
         "lấy ảnh và clip 10 s quanh thời điểm ngã, Reporter gửi POST /internal/fall-events; backend lưu tệp, gộp sự kiện theo CFG-05 "
         "và bắt đầu đếm ngược trên máy NCT. Lỗi mạng được thử lại 1, 3, 9 s và giữ trong RAM tối đa 5 phút.",
         [("CW", "CameraWorker", False), ("DT", "Detector", False), ("FR", "FallRules", False), ("CL", "ClipWriter", False),
          ("RP", "Reporter", False), ("BE", "InternalFallController", False)],
         [("loop", "mỗi khung 5 fps"), ("m", "CW", "DT", "infer(frames)"), ("r", "DT", "CW", "poses"),
          ("m", "CW", "FR", "update(cam_id, poses, t)"), ("r", "FR", "CW", "None | FallDecision"),
          ("opt", "FallDecision"), ("m", "CW", "CL", "write(5 s trước, 5 s sau)"), ("r", "CL", "CW", "clip.mp4"),
          ("m", "CW", "RP", "fall_event(cam, t, conf, image, clip)"), ("m", "RP", "BE", "POST /internal/fall-events"),
          ("alt", "201"), ("r", "BE", "RP", "{ eventId, merged, status }"),
          ("else", "409 CAM_PAUSED"), ("r", "BE", "RP", "409 → bỏ sự kiện"),
          ("else", "lỗi / timeout 10 s"), ("s", "RP", "thử lại 1, 3, 9 s; giữ RAM ≤ 5 phút"), ("end",),
          ("end",), ("end",)]),
        ("Đồng bộ cấu hình, trạng thái camera và heartbeat (UC-14)",
         "Mỗi 30 s dịch vụ ai lấy danh sách camera cần giám sát và tham số CFG-03/04/05, bật/tắt worker tương ứng; đồng thời báo trạng "
         "thái luồng từng camera và heartbeat. Backend dùng các mốc này cho job CAMERA_CHECK (CFG-06) và AI_HEARTBEAT_CHECK (quá 2 phút "
         "không có heartbeat → mọi camera OFFLINE, offlineReason = AI_DOWN).",
         [("M", "Main", False), ("CS", "ConfigSync", False), ("CW", "CameraWorker", False), ("RP", "Reporter", False),
          ("BE", "InternalCameraController", False)],
         [("loop", "mỗi 30 s"), ("m", "M", "CS", "poll()"), ("m", "CS", "BE", "GET /internal/cameras"),
          ("r", "BE", "CS", "{ config, cameras[] }"), ("r", "CS", "M", "cameras, config"),
          ("s", "M", "apply(cameras, config)"),
          ("m", "M", "CW", "status()"), ("r", "CW", "M", "CamStatus"),
          ("m", "M", "RP", "camera_status(list)"), ("m", "RP", "BE", "POST /internal/camera-status"), ("r", "BE", "RP", "204"),
          ("m", "M", "RP", "heartbeat()"), ("m", "RP", "BE", "POST /internal/heartbeat"), ("r", "BE", "RP", "204"), ("end",)]),
    ],
    queries=[
        ("Backend trả danh sách camera cho dịch vụ ai (GET /internal/cameras)",
         "const cams = await this.cameraModel.find(\n"
         "  { status: { $nin: ['PAUSED', 'DISABLED'] }, elderId: { $in: activeElderIds } })\n"
         "  .select('elderId rtspUrl status').lean();   // rtspUrl giải mã trước khi trả"),
        ("Ghi mốc khung hình cuối từ camera-status",
         "await this.cameraModel.bulkWrite(dto.cameras.filter(c => c.streamOk).map(c => ({ updateOne: {\n"
         "  filter: { _id: c.id }, update: { $max: { lastFrameAt: new Date(c.lastFrameAt) } } } })));"),
        ("AI_HEARTBEAT_CHECK — dịch vụ ai ngừng quá 2 phút",
         "if (now - lastHeartbeatAt > 120_000)\n"
         "  await this.cameraModel.updateMany({ status: 'ONLINE' },\n"
         "    { $set: { status: 'OFFLINE', offlineReason: 'AI_DOWN' } });"),
    ],
)

MODULES = [HEALTH, HOMECARE, ADMIN, CONFIG, AUDIT, JOBS, NOTIFICATIONS, FILES, AI]
main(MODULES, OUT, 8)
