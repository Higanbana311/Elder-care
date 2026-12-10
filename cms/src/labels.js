// Nhãn tiếng Việt cho giá trị enum của backend (dùng chung các trang sự cố)
export const SOURCE_LABELS = { CAMERA: 'Camera', HEART_RATE: 'Nhịp tim', SOS: 'SOS', WEARABLE_FALL: 'Ngã (vòng tay)', MANUAL: 'Nhân viên' }
export const STATUS_LABELS = { NEW: 'Mới', IN_PROGRESS: 'Đang xử lý', CLOSED: 'Đã đóng' }
export const RESULT_LABELS = { NO_ACTION: 'Không cần xử lý', RESCUED: 'Đã cứu hộ', EXTERNAL: 'Gọi xe bên ngoài', FAMILY_HANDLED: 'Người thân tự xử lý' }
export const FAMILY_LABELS = { NEED_HELP: 'Cần trung tâm hỗ trợ', SELF_HANDLE: 'Tự xử lý được' }
export const UNIT_LABELS = { AMBULANCE_115: 'Cấp cứu 115', HOSPITAL: 'Bệnh viện', OTHER: 'Khác' }
export const MISSION_LABELS = { ASSIGNED: 'Đã giao', HANDLING: 'Đang xử lý', COMPLETED: 'Hoàn tất', CANCELLED: 'Đã hủy' }
export const TIER_LABELS = { BASIC: 'Basic', ADVANCED: 'Advanced' }
export const MEDICAL_LABELS = { CHRONIC: 'Bệnh nền', HISTORY: 'Tiền sử bệnh', ALLERGY: 'Dị ứng', MEDICATION: 'Thuốc đang dùng', CHECKUP: 'Kết quả khám sức khỏe', OTHER: 'Khác' }
// Danh sách bệnh tick sẵn của NCT (theo Giấy khám sức khỏe Mẫu số 03) — trùng CONDITIONS ở backend
export const CONDITION_LABELS = {
  HYPERTENSION: 'Tăng huyết áp',
  HEART: 'Bệnh tim mạch',
  PACEMAKER: 'Máy tạo nhịp, stent, mổ tim',
  DIABETES: 'Đái tháo đường',
  STROKE: 'Tai biến, liệt',
  FAINTING: 'Ngất, chóng mặt, mất ý thức',
  LUNG: 'Hen, bệnh phổi, khó thở',
  KIDNEY: 'Bệnh thận, lọc máu',
  NEURO_MENTAL: 'Thần kinh, tâm thần, sa sút trí tuệ',
  SPINE: 'Bệnh cột sống',
  SENSORY: 'Giảm thị lực, thính lực, thăng bằng',
}

const two = (n) => String(n).padStart(2, '0')

// "08/12/2026 10:05" — giờ trên máy (FSD §2.3: dd/MM/yyyy HH:mm)
export function formatTime(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  return `${formatDate(iso)} ${two(d.getHours())}:${two(d.getMinutes())}`
}

// "08/12/2026"
export function formatDate(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  return `${two(d.getDate())}/${two(d.getMonth() + 1)}/${d.getFullYear()}`
}
