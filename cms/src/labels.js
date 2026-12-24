// Nhãn tiếng Việt cho giá trị enum của backend (dùng chung các trang sự cố)
export const SOURCE_LABELS = { CAMERA: 'Camera', HEART_RATE: 'Nhịp tim', SOS: 'SOS', WEARABLE_FALL: 'Ngã (vòng tay)', MANUAL: 'Nhân viên' }
export const STATUS_LABELS = { NEW: 'Mới', IN_PROGRESS: 'Đang xử lý', CLOSED: 'Đã đóng' }
export const RESULT_LABELS = { NO_ACTION: 'Không cần xử lý', RESCUED: 'Đã cứu hộ', EXTERNAL: 'Gọi xe bên ngoài', FAMILY_HANDLED: 'Người thân tự xử lý', ELDER_OK: 'NCT tự báo đã ổn' }
export const FAMILY_LABELS = { NEED_HELP: 'Cần trung tâm hỗ trợ', SELF_HANDLE: 'Tự xử lý được' }
export const UNIT_LABELS = { AMBULANCE_115: 'Cấp cứu 115', HOSPITAL: 'Bệnh viện', OTHER: 'Khác' }
export const MISSION_LABELS = { ASSIGNED: 'Đã giao', HANDLING: 'Đang xử lý', COMPLETED: 'Hoàn tất', CANCELLED: 'Đã hủy' }
export const DOSE_LABELS = { PENDING: 'Chờ uống', TAKEN: 'Đã uống', MISSED: 'Bỏ liều' } // liều thuốc (C21)
export const TIER_LABELS = { BASIC: 'Basic', ADVANCED: 'Advanced' }
export const TICKET_CATEGORY_LABELS = { TECHNICAL: 'Kỹ thuật', SERVICE: 'Dịch vụ', PAYMENT: 'Thanh toán', OTHER: 'Khác' }
// Giao dịch (C17)
export const PROVIDER_LABELS = { VNPAY: 'VNPay', MOMO: 'MoMo' }
export const PAYMENT_STATUS_LABELS = { PENDING: 'Chờ thanh toán', PAID: 'Đã thanh toán', FAILED: 'Không thành công', EXPIRED: 'Hết hạn' }
// Mã giảm giá (C18)
export const VOUCHER_TYPE_LABELS = { PERCENT: 'Theo phần trăm', AMOUNT: 'Theo số tiền' }
// Tiền sử bản thân theo bảng "Tiền sử bệnh" của Giấy khám sức khỏe Mẫu số 03 — trùng CONDITIONS ở backend
export const CONDITION_LABELS = {
  INJURY_5Y: 'Bệnh hoặc bị thương trong 5 năm qua',
  NEURO: 'Bệnh thần kinh, chấn thương đầu',
  EYE: 'Bệnh mắt, giảm thị lực',
  EAR: 'Bệnh tai, giảm nghe, mất thăng bằng',
  HEART: 'Bệnh tim, nhồi máu cơ tim',
  PACEMAKER: 'Đã can thiệp tim (stent, máy tạo nhịp, thay van)',
  HYPERTENSION: 'Tăng huyết áp',
  DYSPNEA: 'Khó thở',
  LUNG: 'Bệnh phổi, hen, viêm phế quản mạn',
  KIDNEY: 'Bệnh thận, lọc máu',
  ALCOHOL_ADDICTION: 'Nghiện rượu, bia',
  DIABETES: 'Đái tháo đường',
  MENTAL: 'Bệnh tâm thần',
  UNCONSCIOUS: 'Mất ý thức, rối loạn ý thức',
  FAINTING: 'Ngất, chóng mặt',
  DIGESTIVE: 'Bệnh tiêu hóa',
  SLEEP: 'Rối loạn giấc ngủ, ngưng thở khi ngủ',
  STROKE: 'Tai biến mạch máu não, liệt',
  SPINE: 'Bệnh, tổn thương cột sống',
  ALCOHOL: 'Uống rượu thường xuyên',
  DRUGS: 'Dùng chất gây nghiện',
}
// Ô chữ của một lần khám (Mẫu số 03 mục II–III) — trùng EXAM_TEXTS ở backend
export const EXAM_LABELS = {
  circulatory: 'Tuần hoàn',
  respiratory: 'Hô hấp',
  digestive: 'Tiêu hóa',
  urogenital: 'Thận - tiết niệu - sinh dục',
  endocrine: 'Nội tiết',
  musculoskeletal: 'Cơ - xương - khớp',
  neuro: 'Thần kinh',
  mental: 'Tâm thần',
  surgery: 'Ngoại khoa',
  skin: 'Da liễu',
  eye: 'Mắt',
  ent: 'Tai - mũi - họng',
  dental: 'Răng - hàm - mặt',
  bloodCount: 'Huyết học',
  glucose: 'Đường máu',
  urea: 'Urê',
  creatinine: 'Creatinin',
  got: 'ASAT (GOT)',
  gpt: 'ALAT (GPT)',
  urine: 'Nước tiểu',
  xray: 'X-quang tim phổi',
  otherTests: 'Cận lâm sàng khác',
}
// Phân loại sức khỏe theo Bộ Y tế
export const HEALTH_CLASS_LABELS = { I: 'Rất khỏe', II: 'Khỏe', III: 'Trung bình', IV: 'Yếu', V: 'Rất yếu' }
// Phần 1 — C16: trạng thái yêu cầu cấp lại mật khẩu
export const PASSWORD_REQUEST_LABELS = { PENDING: 'Chờ xử lý', DONE: 'Đã cấp mật khẩu tạm', REJECTED: 'Đã từ chối' }

// 99000 → "99.000 đ"
export const formatMoney = (value) => value.toLocaleString('vi-VN') + ' đ'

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
