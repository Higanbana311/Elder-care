// Giá trị enum dùng chung (LLD §0). Model và service lấy từ đây, không gõ chuỗi tay ở nơi khác.

const ROLES = ['FAMILY', 'MONITOR', 'RESPONDER', 'ADMIN'];
const USER_STATUS = ['ACTIVE', 'LOCKED'];
const AVAILABILITY = ['AVAILABLE', 'BUSY']; // chỉ nhân viên hiện trường
const GENDERS = ['MALE', 'FEMALE', 'OTHER'];
const ELDER_STATUS = ['ACTIVE', 'DELETED']; // DELETED = xóa mềm (QT-12)
// shortcut: chỉ 4 nhóm ABO, chưa có Rh (Rh− rất hiếm ở VN, bệnh viện vẫn thử máu lại); thêm 'O-'… khi cần
const BLOOD_TYPES = ['A', 'B', 'AB', 'O'];
// Danh sách bệnh tick sẵn của NCT, lấy từ phần "Tiền sử bản thân" của Giấy khám sức khỏe (Mẫu số 03);
// chỉ giữ bệnh cứu hộ cần biết. Bệnh khác ghi ở hồ sơ y tế.
const CONDITIONS = [
  'HYPERTENSION', // Tăng huyết áp
  'HEART', // Bệnh tim mạch
  'PACEMAKER', // Đặt máy tạo nhịp, stent, phẫu thuật tim
  'DIABETES', // Đái tháo đường
  'STROKE', // Tai biến mạch máu não, liệt
  'FAINTING', // Ngất, chóng mặt, mất ý thức
  'LUNG', // Hen, bệnh phổi, khó thở
  'KIDNEY', // Bệnh thận, lọc máu
  'NEURO_MENTAL', // Bệnh thần kinh, tâm thần, sa sút trí tuệ
  'SPINE', // Bệnh cột sống
  'SENSORY', // Giảm thị lực, thính lực, thăng bằng
];
// Loại hồ sơ y tế (FR-11): bệnh nền · tiền sử bệnh · dị ứng · thuốc đang dùng · kết quả khám sức khỏe · khác
// Gói & thanh toán (FR-20..22)
const TIERS = ['BASIC', 'ADVANCED'];
const SUBSCRIPTION_STATUS = ['PENDING', 'ACTIVE', 'FAILED'];
const PROVIDERS = ['VNPAY', 'MOMO'];
const PAYMENT_STATUS = ['PENDING', 'PAID', 'FAILED']; // API trả thêm EXPIRED (tính khi đọc)
const MEDICAL_TYPES = ['CHRONIC', 'HISTORY', 'ALLERGY', 'MEDICATION', 'CHECKUP', 'OTHER'];
// Camera (FR-13, FR-33): dịch vụ AI báo; API trả thêm DISABLED khi tắt giám sát
const CAMERA_STATUS = ['ONLINE', 'OFFLINE'];
// Vòng tay (FR-14, FR-63): trong kho → đã gán NCT → thu hồi về kho; mọi trạng thái → hỏng
const WEARABLE_STATUS = ['IN_STOCK', 'ASSIGNED', 'BROKEN'];
// Sự cố (FR-30, FR-43, FR-44 — LLD §1.12, QT-09)
const INCIDENT_SOURCES = ['CAMERA', 'HEART_RATE', 'SOS', 'WEARABLE_FALL', 'MANUAL'];
const INCIDENT_STATUS = ['NEW', 'IN_PROGRESS', 'CLOSED'];
const INCIDENT_RESULTS = ['NO_ACTION', 'RESCUED', 'EXTERNAL', 'FAMILY_HANDLED'];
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
];
// Nhiệm vụ cứu hộ (FR-51, FR-52, QT-08): Receive → Handle → Complete assignment
const MISSION_STATUS = ['ASSIGNED', 'HANDLING', 'COMPLETED', 'CANCELLED'];

// Vai trò được đăng nhập ở mỗi kênh (FR-02)
const CHANNEL_ROLES = {
  APP: ['FAMILY', 'RESPONDER'],
  CMS: ['MONITOR', 'ADMIN'],
};

module.exports = { ROLES, USER_STATUS, AVAILABILITY, GENDERS, ELDER_STATUS, BLOOD_TYPES, CONDITIONS, MEDICAL_TYPES, CAMERA_STATUS, WEARABLE_STATUS, INCIDENT_SOURCES, INCIDENT_STATUS, INCIDENT_RESULTS, FAMILY_RESPONSES, EXTERNAL_UNITS, MEDIA_TYPES, MEDIA_STATUS, MEDIA_SOURCES, MISSION_STATUS, NOTIFICATION_TYPES, TIERS, SUBSCRIPTION_STATUS, PROVIDERS, PAYMENT_STATUS, CHANNEL_ROLES };
