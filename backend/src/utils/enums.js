// Giá trị enum dùng chung (LLD §0). Model và service lấy từ đây, không gõ chuỗi tay ở nơi khác.

const ROLES = ['FAMILY', 'MONITOR', 'RESPONDER', 'ADMIN'];
const USER_STATUS = ['ACTIVE', 'LOCKED'];
const AVAILABILITY = ['AVAILABLE', 'BUSY']; // chỉ nhân viên hiện trường
const GENDERS = ['MALE', 'FEMALE', 'OTHER'];
const ELDER_STATUS = ['ACTIVE', 'DELETED']; // DELETED = xóa mềm (QT-12)
// Loại hồ sơ y tế (FR-11): bệnh nền · tiền sử bệnh · dị ứng · thuốc đang dùng · khác
// Gói & thanh toán (FR-20..22)
const TIERS = ['BASIC', 'ADVANCED'];
const SUBSCRIPTION_STATUS = ['PENDING', 'ACTIVE', 'FAILED'];
const PROVIDERS = ['VNPAY', 'MOMO'];
const PAYMENT_STATUS = ['PENDING', 'PAID', 'FAILED']; // API trả thêm EXPIRED (tính khi đọc)
const MEDICAL_TYPES = ['CHRONIC', 'HISTORY', 'ALLERGY', 'MEDICATION', 'OTHER'];
// Camera (FR-13, FR-33): dịch vụ AI báo; API trả thêm DISABLED khi tắt giám sát
const CAMERA_STATUS = ['ONLINE', 'OFFLINE'];

// Vai trò được đăng nhập ở mỗi kênh (FR-02)
const CHANNEL_ROLES = {
  APP: ['FAMILY', 'RESPONDER'],
  CMS: ['MONITOR', 'ADMIN'],
};

module.exports = { ROLES, USER_STATUS, AVAILABILITY, GENDERS, ELDER_STATUS, MEDICAL_TYPES, CAMERA_STATUS, TIERS, SUBSCRIPTION_STATUS, PROVIDERS, PAYMENT_STATUS, CHANNEL_ROLES };
