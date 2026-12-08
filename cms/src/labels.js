// Nhãn tiếng Việt cho giá trị enum của backend (dùng chung các trang sự cố)
export const SOURCE_LABELS = { CAMERA: 'Camera', HEART_RATE: 'Nhịp tim', SOS: 'SOS', WEARABLE_FALL: 'Ngã (vòng tay)', MANUAL: 'Nhân viên' }
export const STATUS_LABELS = { NEW: 'Mới', IN_PROGRESS: 'Đang xử lý', CLOSED: 'Đã đóng' }
export const RESULT_LABELS = { NO_ACTION: 'Không cần xử lý', RESCUED: 'Đã cứu hộ', EXTERNAL: 'Gọi xe bên ngoài', FAMILY_HANDLED: 'Người thân tự xử lý' }
export const FAMILY_LABELS = { NEED_HELP: 'Cần trung tâm hỗ trợ', SELF_HANDLE: 'Tự xử lý được' }
export const UNIT_LABELS = { AMBULANCE_115: 'Cấp cứu 115', HOSPITAL: 'Bệnh viện', OTHER: 'Khác' }
export const MISSION_LABELS = { ASSIGNED: 'Đã giao', HANDLING: 'Đang xử lý', COMPLETED: 'Hoàn tất', CANCELLED: 'Đã hủy' }
export const TIER_LABELS = { BASIC: 'Basic', ADVANCED: 'Advanced' }

// "08/12 10:05"
export function formatTime(iso) {
  return iso ? new Date(iso).toLocaleString('vi-VN', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }) : '—'
}
