// Giá trị enum dùng chung (LLD §0). Model và service lấy từ đây, không gõ chuỗi tay ở nơi khác.

const ROLES = ['FAMILY', 'MONITOR', 'RESPONDER', 'ADMIN'];
const USER_STATUS = ['ACTIVE', 'LOCKED'];
const AVAILABILITY = ['AVAILABLE', 'BUSY']; // chỉ nhân viên hiện trường
const GENDERS = ['MALE', 'FEMALE', 'OTHER'];
const ELDER_STATUS = ['ACTIVE', 'DELETED']; // DELETED = xóa mềm (QT-12)
// shortcut: chỉ 4 nhóm ABO, chưa có Rh (Rh− rất hiếm ở VN, bệnh viện vẫn thử máu lại); thêm 'O-'… khi cần
const BLOOD_TYPES = ['A', 'B', 'AB', 'O'];
// Tiền sử bản thân của NCT: đủ 21 bệnh, tật trong bảng "Tiền sử bệnh" của Giấy khám sức khỏe (Mẫu số 03),
// theo đúng thứ tự trên giấy. Mục 22 "Bệnh khác" ghi chữ ở Elder.otherCondition.
const CONDITIONS = [
  'INJURY_5Y', // 1 Có bệnh hay bị thương trong 5 năm qua
  'NEURO', // 2 Bệnh thần kinh hay bị thương ở đầu
  'EYE', // 3 Bệnh mắt hoặc giảm thị lực
  'EAR', // 4 Bệnh ở tai, giảm sức nghe hoặc thăng bằng
  'HEART', // 5 Bệnh tim, nhồi máu cơ tim
  'PACEMAKER', // 6 Phẫu thuật can thiệp tim mạch (thay van, bắc cầu, máy tạo nhịp, stent)
  'HYPERTENSION', // 7 Tăng huyết áp
  'DYSPNEA', // 8 Khó thở
  'LUNG', // 9 Bệnh phổi, hen, khí phế thũng, viêm phế quản mạn
  'KIDNEY', // 10 Bệnh thận, lọc máu
  'ALCOHOL_ADDICTION', // 11 Nghiện rượu, bia
  'DIABETES', // 12 Đái tháo đường
  'MENTAL', // 13 Bệnh tâm thần
  'UNCONSCIOUS', // 14 Mất ý thức, rối loạn ý thức
  'FAINTING', // 15 Ngất, chóng mặt
  'DIGESTIVE', // 16 Bệnh tiêu hóa
  'SLEEP', // 17 Rối loạn giấc ngủ, ngừng thở khi ngủ, ngáy to
  'STROKE', // 18 Tai biến mạch máu não, liệt
  'SPINE', // 19 Bệnh, tổn thương cột sống
  'ALCOHOL', // 20 Sử dụng rượu thường xuyên
  'DRUGS', // 21 Sử dụng ma túy, chất gây nghiện
];
// Mã bệnh của bản cũ (gộp 2 mục) → mã mới; dữ liệu cũ đọc qua Elder.history()
const LEGACY_CONDITIONS = { NEURO_MENTAL: ['NEURO', 'MENTAL'], SENSORY: ['EYE', 'EAR'] };
// Phân loại sức khỏe theo quy định của Bộ Y tế: loại I (rất khỏe) … loại V (rất yếu) — phần Kết luận của Mẫu số 03
const HEALTH_CLASSES = ['I', 'II', 'III', 'IV', 'V'];
// Gói & thanh toán (FR-20..22)
const TIERS = ['BASIC', 'ADVANCED'];
const SUBSCRIPTION_STATUS = ['PENDING', 'ACTIVE', 'FAILED'];
const PROVIDERS = ['VNPAY', 'MOMO'];
const PAYMENT_STATUS = ['PENDING', 'PAID', 'FAILED']; // API trả thêm EXPIRED (tính khi đọc)
const VOUCHER_TYPES = ['PERCENT', 'AMOUNT']; // mã giảm giá: theo % hoặc theo số tiền
// Camera (FR-13, FR-33): dịch vụ AI báo; API trả thêm DISABLED khi tắt giám sát
const CAMERA_STATUS = ['ONLINE', 'OFFLINE'];
// Duyệt camera người thân thêm: chờ Admin duyệt → mới được giám sát / xem trực tiếp. Camera cũ (không có trường) coi như đã duyệt.
const CAMERA_APPROVAL = ['PENDING', 'APPROVED', 'REJECTED'];
// Vòng tay (FR-14, FR-63) — 5 trạng thái:
//   IN_STOCK (trong kho) → ASSIGNED (đang dùng, gắn NCT) → IN_STOCK (gỡ / thu hồi)
//   ASSIGNED quá PENDING_CHECK_AFTER_HOURS không có tín hiệu → PENDING_CHECK (chờ kiểm tra, VẪN gắn NCT) — job deviceMonitor
//   PENDING_CHECK → nhân viên cập nhật: ASSIGNED (đã khắc phục) | BROKEN | LOST (gỡ khỏi NCT)
//   IN_STOCK | ASSIGNED → BROKEN / LOST (Admin báo) → IN_STOCK (sửa xong / tìm thấy). Bỏ RETIRED (đã thanh lý) — 2026-12-14.
const WEARABLE_STATUS = ['IN_STOCK', 'ASSIGNED', 'PENDING_CHECK', 'BROKEN', 'LOST'];
// Trạng thái còn gắn với NCT (elderId) — tính cho ràng buộc "mỗi NCT 1 vòng"
const WEARABLE_ATTACHED = ['ASSIGNED', 'PENDING_CHECK'];
// Nhân viên (MONITOR / RESPONDER) cập nhật vòng đang PENDING_CHECK sang: đã khắc phục (đang dùng) · hỏng · mất
const WEARABLE_CHECK_RESULTS = ['ASSIGNED', 'BROKEN', 'LOST'];
// Admin báo nhân viên trực (wearable_reports): OPEN = Admin đã báo → ACCEPTED = NV theo dõi tiếp nhận
// → DISPATCHED = đã điều NV hiện trường → RESOLVED = vòng đã được cập nhật (đang dùng / hỏng / mất) hoặc gỡ khỏi NCT
const WEARABLE_REPORT_STATUS = ['OPEN', 'ACCEPTED', 'DISPATCHED', 'RESOLVED'];
// Lần báo chưa xử lý xong — mỗi vòng tối đa 1 (ràng buộc DB)
const WEARABLE_REPORT_ACTIVE = ['OPEN', 'ACCEPTED', 'DISPATCHED'];
// Nhật ký vòng tay (wearable_events) — mỗi lần đổi trạng thái 1 dòng: Admin nhập / sửa / đổi trạng thái; người thân ghép / gỡ;
// hệ thống tự chuyển chờ kiểm tra (AUTO_PENDING_CHECK) hoặc gỡ khi xóa NCT; nhân viên cập nhật sau kiểm tra (CHECK_*)
const WEARABLE_EVENTS = ['CREATE', 'EDIT_MODEL', 'PAIR', 'UNPAIR', 'RECALL', 'MARK_BROKEN', 'MARK_LOST', 'RESTOCK', 'FOUND', 'AUTO_PENDING_CHECK', 'CHECK_FIXED', 'CHECK_BROKEN', 'CHECK_LOST'];
// Sự cố (FR-30, FR-43, FR-44 — LLD §1.12, QT-09)
const INCIDENT_SOURCES = ['CAMERA', 'HEART_RATE', 'SOS', 'WEARABLE_FALL', 'MANUAL'];
const INCIDENT_STATUS = ['NEW', 'IN_PROGRESS', 'CLOSED'];
const INCIDENT_RESULTS = ['NO_ACTION', 'RESCUED', 'EXTERNAL', 'FAMILY_HANDLED', 'ELDER_OK'];
const FAMILY_RESPONSES = ['NEED_HELP', 'SELF_HANDLE'];
const EXTERNAL_UNITS = ['AMBULANCE_115', 'HOSPITAL', 'OTHER'];
const MEDIA_TYPES = ['IMAGE', 'VIDEO'];
const MEDIA_STATUS = ['UPLOADING', 'READY', 'FAILED'];
const MEDIA_SOURCES = ['CAMERA', 'RESPONDER']; // CAMERA: AI phát hiện; RESPONDER: NV hiện trường chụp lúc hoàn tất (FR-51)
// Loại thông báo (SRS §3.4)
const NOTIFICATION_TYPES = [
  'INCIDENT_NEW',
  'INCIDENT_DISPATCHED',
  'INCIDENT_CLOSED',
  'SOS_NO_PLAN',
  'MISSION_ASSIGNED',
  'MISSION_CANCELLED',
  'SUBSCRIPTION_ACTIVE',
  'DEVICE_OFFLINE',
  'WEARABLE_LOW_BATTERY',
  'WEARABLE_CHECK_ASSIGNED', // NV hiện trường: được điều đi kiểm tra vòng tay
  'WEARABLE_CHECK_CANCELLED', // NV hiện trường: bị huỷ điều / đổi người / vòng đã được xử lý
  'WEARABLE_CHECK_DONE', // người thân: vòng tay đã được kiểm tra xong
  'CAMERA_APPROVED', // người thân: Admin đã duyệt camera
  'CAMERA_REJECTED', // người thân: Admin từ chối camera (kèm lý do)
  'MEDICATION_MISSED', // người thân: NCT bỏ liều thuốc
  'SUPPORT_REPLIED', // người thân: trung tâm vừa trả lời yêu cầu hỗ trợ
  'SUPPORT_CLOSED', // người thân: trung tâm đã đóng yêu cầu hỗ trợ
  'REVIEW_RECEIVED', // NV hiện trường: người thân vừa đánh giá
];
// Nhiệm vụ cứu hộ (FR-51, FR-52, QT-08): Receive → Handle → Complete assignment
const MISSION_STATUS = ['ASSIGNED', 'HANDLING', 'COMPLETED', 'CANCELLED'];

// Liều thuốc (medication_logs): chờ uống → đã uống | bỏ liều
const MEDICATION_LOG_STATUS = ['PENDING', 'TAKEN', 'MISSED'];
// Yêu cầu hỗ trợ (F30–F32, C20): NEW → IN_PROGRESS (NV theo dõi đã nhận) → CLOSED
const TICKET_CATEGORIES = ['TECHNICAL', 'SERVICE', 'PAYMENT', 'OTHER'];
const TICKET_STATUS = ['NEW', 'IN_PROGRESS', 'CLOSED'];

// Vai trò được đăng nhập ở mỗi kênh (FR-02)
const CHANNEL_ROLES = {
  APP: ['FAMILY', 'RESPONDER'],
  CMS: ['MONITOR', 'ADMIN'],
};

// ---------- 21 màn mới (docs/prompts/QUY-UOC-CHUNG.md mục 6) ----------
// Phần 1
// Yêu cầu cấp lại mật khẩu (F21 → C16): PENDING chờ Admin gọi xác minh → DONE (đã cấp mật khẩu tạm) | REJECTED (từ chối)
const PASSWORD_REQUEST_STATUS = ['PENDING', 'DONE', 'REJECTED'];
// Nhóm thông báo tắt được ở F22. Loại không nằm trong nhóm nào thì luôn gửi push.
const NOTIFICATION_GROUPS = {
  DEVICE: { label: 'Thiết bị', role: 'FAMILY', types: ['DEVICE_OFFLINE', 'WEARABLE_LOW_BATTERY', 'WEARABLE_CHECK_DONE', 'CAMERA_APPROVED', 'CAMERA_REJECTED'] },
  MEDICATION: { label: 'Nhắc uống thuốc', role: 'FAMILY', types: ['MEDICATION_MISSED'] },
  PACKAGE: { label: 'Gói dịch vụ', role: 'FAMILY', types: ['SUBSCRIPTION_ACTIVE'] },
  SUPPORT: { label: 'Yêu cầu hỗ trợ', role: 'FAMILY', types: ['SUPPORT_REPLIED', 'SUPPORT_CLOSED'] },
  REVIEW: { label: 'Đánh giá', role: 'RESPONDER', types: ['REVIEW_RECEIVED'] },
};

module.exports = { ROLES, USER_STATUS, AVAILABILITY, GENDERS, ELDER_STATUS, BLOOD_TYPES, CONDITIONS, LEGACY_CONDITIONS, HEALTH_CLASSES, CAMERA_STATUS, CAMERA_APPROVAL, WEARABLE_STATUS, WEARABLE_ATTACHED, WEARABLE_CHECK_RESULTS, WEARABLE_EVENTS, WEARABLE_REPORT_STATUS, WEARABLE_REPORT_ACTIVE, INCIDENT_SOURCES, INCIDENT_STATUS, INCIDENT_RESULTS, FAMILY_RESPONSES, EXTERNAL_UNITS, MEDIA_TYPES, MEDIA_STATUS, MEDIA_SOURCES, MISSION_STATUS, NOTIFICATION_TYPES, TIERS, SUBSCRIPTION_STATUS, PROVIDERS, PAYMENT_STATUS, MEDICATION_LOG_STATUS, CHANNEL_ROLES, TICKET_CATEGORIES, TICKET_STATUS, PASSWORD_REQUEST_STATUS, NOTIFICATION_GROUPS, VOUCHER_TYPES };
