// Bảng mã lỗi — chép nguyên SRS §3.6. Thêm / sửa mã thì sửa SRS trước rồi sửa bảng này.
// Câu có {n} hoặc {...} thì service tự truyền message riêng khi throw.
const ERRORS = {
  VALIDATION_ERROR: { status: 400, message: 'Dữ liệu không hợp lệ' },
  AUTH_INVALID: { status: 401, message: 'Số điện thoại hoặc mật khẩu không đúng' },
  AUTH_TOKEN_INVALID: { status: 401, message: 'Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.' },
  DEVICE_KEY_INVALID: { status: 401, message: 'Máy chưa được gắn hoặc đã bị gỡ' },
  AUTH_TEMP_LOCKED: { status: 423, message: 'Bạn đã nhập sai quá nhiều lần. Vui lòng thử lại sau {n} phút.' },
  AUTH_LOCKED: { status: 423, message: 'Tài khoản đã bị khóa. Vui lòng liên hệ quản trị viên.' },
  PASSWORD_CHANGE_REQUIRED: { status: 403, message: 'Bạn cần đổi mật khẩu trước khi tiếp tục' },
  AUTH_WRONG_PASSWORD: { status: 400, message: 'Mật khẩu hiện tại không đúng' },
  FORBIDDEN: { status: 403, message: 'Bạn không có quyền thực hiện thao tác này' },
  NOT_FOUND: { status: 404, message: 'Không tìm thấy dữ liệu' },
  AUTH_PHONE_EXISTS: { status: 409, message: 'Số điện thoại đã được đăng ký' },
  PAIR_CODE_INVALID: { status: 400, message: 'Mã QR đã hết hạn hoặc đã được dùng. Vui lòng tạo mã mới.' },
  CAMERA_LIMIT: { status: 409, message: 'Mỗi người cao tuổi tối đa 4 camera' },
  WEARABLE_NOT_AVAILABLE: { status: 409, message: 'Mã vòng tay không đúng hoặc vòng đã được dùng' },
  PLAN_REQUIRED: { status: 403, message: 'Tính năng cần gói Advanced còn hiệu lực' },
  PACKAGE_INACTIVE: { status: 409, message: 'Gói này đã ngừng bán' },
  SUBSCRIPTION_TIER_CONFLICT: { status: 409, message: 'Gói hiện tại còn hạn. Chỉ gia hạn được cùng loại gói.' },
  VOUCHER_INVALID: { status: 409, message: 'Mã giảm giá không dùng được cho đơn này' },
  VOUCHER_CODE_EXISTS: { status: 409, message: 'Mã giảm giá đã tồn tại' },
  ELDER_HAS_ACTIVE_SUBSCRIPTION: { status: 409, message: 'Không thể xóa khi còn gói hiệu lực hoặc sự cố đang mở' },
  RESPONDER_NOT_AVAILABLE: { status: 409, message: 'Nhân viên hiện trường không còn rảnh. Vui lòng chọn người khác.' },
  INCIDENT_CLOSED: { status: 409, message: 'Sự cố đã đóng' },
  INCIDENT_HAS_ACTIVE_MISSION: { status: 409, message: 'Sự cố còn nhiệm vụ cứu hộ đang chạy. Hãy hủy nhiệm vụ trước.' },
  MISSION_INVALID_TRANSITION: { status: 409, message: 'Không thể chuyển sang trạng thái này' },
  RESPONDER_HAS_ACTIVE_MISSION: { status: 409, message: 'Bạn đang có nhiệm vụ chưa hoàn tất' },
  LIVE_NOT_AVAILABLE: { status: 409, message: 'Camera đang mất kết nối' },
  CAMERA_NOT_APPROVED: { status: 409, message: 'Camera chưa được Admin duyệt' },
  MEDICATION_STOPPED: { status: 409, message: 'Thuốc này đã ngừng' },
  MEDICATION_LOG_CLOSED: { status: 409, message: 'Đã quá giờ xác nhận liều này' },
  TICKET_CLOSED: { status: 409, message: 'Yêu cầu đã đóng' },
  TICKET_TAKEN: { status: 409, message: 'Yêu cầu đã có nhân viên khác nhận' },
  RATE_LIMITED: { status: 429, message: 'Bạn thao tác quá nhanh. Vui lòng thử lại sau.' },
  PAYMENT_GATEWAY_ERROR: { status: 502, message: 'Cổng thanh toán đang lỗi. Vui lòng thử lại.' },
  MEDIA_UPLOAD_FAILED: { status: 502, message: 'Chưa tải được ảnh lên. Vui lòng thử lại.' },
  // Phần 1: Admin bấm duyệt / từ chối yêu cầu cấp lại mật khẩu mà người khác đã xử lý trước (#110, #111)
  REQUEST_ALREADY_HANDLED: { status: 409, message: 'Yêu cầu này đã được xử lý' },
  REVIEW_NOT_ALLOWED: { status: 409, message: 'Chỉ đánh giá được sự cố đã cứu hộ xong' },
  REVIEW_EXISTS: { status: 409, message: 'Bạn đã đánh giá sự cố này' },
  INTERNAL_ERROR: { status: 500, message: 'Hệ thống đang gặp sự cố. Vui lòng thử lại sau.' },
};

// Lỗi nghiệp vụ. Cách dùng trong service:
//   throw new AppError('NOT_FOUND');
//   throw new AppError('AUTH_TEMP_LOCKED', { message: 'Bạn đã nhập sai quá nhiều lần. Vui lòng thử lại sau 15 phút.' });
//   throw new AppError('VALIDATION_ERROR', { details: [{ field: 'phone', message: 'Số điện thoại không hợp lệ' }] });
class AppError extends Error {
  constructor(code, { message, details } = {}) {
    const info = ERRORS[code];
    if (!info) throw new Error('Mã lỗi không có trong bảng ERRORS: ' + code);
    super(message || info.message);
    this.code = code;
    this.status = info.status;
    this.details = details;
  }
}

module.exports = { ERRORS, AppError };
