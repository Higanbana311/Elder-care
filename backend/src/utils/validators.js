// Luật kiểm dữ liệu dùng chung (SRS §3.2, V-xxx). Service gọi các hàm này rồi throwIfInvalid.
// Mỗi hàm check: đúng → null, sai → câu báo lỗi.
const C = require('../config/constants');
const { AppError } = require('./errors');

// V-PHONE: bỏ khoảng trắng, +84 → 0. Gọi trước khi kiểm và lưu.
function normalizePhone(v) {
  return typeof v === 'string' ? v.replace(/\s/g, '').replace(/^\+84/, '0') : v;
}

function phone(v) {
  const ok = typeof v === 'string' && /^0(3|5|7|8|9)[0-9]{8}$/.test(v);
  return ok ? null : 'Số điện thoại không hợp lệ';
}

// V-PASS: 8–32 ký tự, có chữ và số
function newPassword(v) {
  const ok = typeof v === 'string' && v.length >= 8 && v.length <= 32 && /[A-Za-z]/.test(v) && /[0-9]/.test(v);
  return ok ? null : 'Mật khẩu từ 8–32 ký tự, gồm cả chữ và số';
}

// Mật khẩu khi đăng nhập / mật khẩu hiện tại: chỉ cần có nhập
function password(v) {
  return typeof v === 'string' && v !== '' ? null : 'Vui lòng nhập mật khẩu';
}

// V-NAME: 2–100 ký tự (sau khi bỏ khoảng trắng 2 đầu), chỉ chữ cái (có dấu) và khoảng trắng
function fullName(v) {
  const ok = typeof v === 'string' && v.trim().length >= 2 && v.trim().length <= 100 && /^[\p{L} ]+$/u.test(v.trim());
  return ok ? null : 'Họ tên từ 2–100 ký tự, không chứa số hoặc ký tự đặc biệt';
}

// V-DOB (không bắt buộc): YYYY-MM-DD, ngày có thật, không ở tương lai
function dob(v) {
  if (!v) return null;
  const d = new Date(v);
  const ok = typeof v === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(v) && !isNaN(d) && d.toISOString().slice(0, 10) === v && d <= new Date();
  return ok ? null : 'Ngày sinh không hợp lệ';
}

// V-DOB của NCT: bắt buộc, như dob() và tuổi 50–120
function elderDob(v) {
  if (!v || dob(v)) return 'Ngày sinh không hợp lệ';
  const age = ageFromDob(new Date(v));
  return age >= 50 && age <= 120 ? null : 'Người cao tuổi phải từ 50 đến 120 tuổi';
}

// Tuổi tính tới hôm nay (giờ Việt Nam). dob lưu lúc 00:00 UTC của ngày sinh.
function ageFromDob(d) {
  const today = new Date(Date.now() + 7 * 3600 * 1000); // đổi sang giờ VN rồi đọc phần UTC
  let age = today.getUTCFullYear() - d.getUTCFullYear();
  const beforeBirthday =
    today.getUTCMonth() < d.getUTCMonth() || (today.getUTCMonth() === d.getUTCMonth() && today.getUTCDate() < d.getUTCDate());
  return beforeBirthday ? age - 1 : age;
}

// Địa chỉ NCT: bắt buộc, ≤ 300 ký tự (dùng cho cứu hộ — FR-10)
function address(v) {
  const ok = typeof v === 'string' && v.trim() !== '' && v.trim().length <= 300;
  return ok ? null : 'Địa chỉ bắt buộc, tối đa 300 ký tự';
}

// Số CCCD (12 số) / hộ chiếu / mã định danh: 6–20 chữ hoặc số (gọi sau khi bỏ khoảng trắng)
function idNumber(v) {
  return typeof v === 'string' && /^[A-Za-z0-9]{6,20}$/.test(v) ? null : 'Số CCCD / hộ chiếu không hợp lệ';
}

// V-TEXT (không bắt buộc): ≤ 1000 ký tự
function text(v) {
  if (v === undefined || v === null) return null;
  return typeof v === 'string' && v.trim().length <= 1000 ? null : 'Tối đa 1000 ký tự';
}

// V-TEXT bắt buộc: không rỗng (chỉ khoảng trắng coi là rỗng), ≤ 1000 ký tự
function requiredText(v) {
  if (typeof v !== 'string' || v.trim() === '') return 'Vui lòng nhập nội dung';
  return text(v);
}

// Ngày ghi nhận (không bắt buộc): YYYY-MM-DD, ngày có thật, không ở tương lai — cùng luật với dob()
function pastDate(v) {
  return dob(v) ? 'Ngày không hợp lệ' : null;
}

// V-FILE: JPG / PNG / PDF ≤ 5 MB. f = tệp multer (không có tệp → hợp lệ). Cỡ tệp multer đã chặn, kiểm lại cho chắc.
function medicalFile(f) {
  if (!f) return null;
  const ok = C.MEDICAL_FILE_TYPES.includes(f.mimetype) && f.size <= C.MEDICAL_FILE_MAX_BYTES;
  return ok ? null : 'Tệp phải là JPG, PNG hoặc PDF và không quá 5 MB';
}

// V-EVIDENCE: NV hiện trường hoàn tất nhiệm vụ phải chụp 1 ảnh JPG / PNG ≤ 5 MB làm bằng chứng (FR-51)
function evidencePhoto(f) {
  if (!f) return 'Vui lòng chụp ảnh bằng chứng trước khi hoàn tất';
  const ok = ['image/jpeg', 'image/png'].includes(f.mimetype) && f.size <= C.MEDICAL_FILE_MAX_BYTES;
  return ok ? null : 'Ảnh phải là JPG hoặc PNG và không quá 5 MB';
}

// Tên camera: 2–50 ký tự (FR-13)
function cameraName(v) {
  return typeof v === 'string' && v.trim().length >= 2 && v.trim().length <= 50 ? null : 'Tên camera từ 2–50 ký tự';
}

// Số serial in trên camera (mã quản lí): 6–32 ký tự, chỉ chữ, số và dấu "-" (gọi sau khi bỏ khoảng trắng, viết hoa)
function cameraSerial(v) {
  return typeof v === 'string' && /^[A-Z0-9-]{6,32}$/.test(v) ? null : 'Số serial 6–32 ký tự, chỉ gồm chữ, số và dấu -';
}

// Vị trí phòng: bắt buộc, ≤ 50 ký tự (FR-13)
function roomLocation(v) {
  return typeof v === 'string' && v.trim() !== '' && v.trim().length <= 50 ? null : 'Vị trí phòng bắt buộc, tối đa 50 ký tự';
}

// V-RTSP: bắt đầu rtsp://, ≤ 300 ký tự
function rtspUrl(v) {
  return typeof v === 'string' && /^rtsp:\/\/\S+$/.test(v.trim()) && v.trim().length <= 300 ? null : 'Địa chỉ RTSP không hợp lệ';
}

// Giá trị phải nằm trong danh sách (enum). Không bắt buộc.
function oneOf(v, list) {
  if (v === undefined || v === null) return null;
  return list.includes(v) ? null : 'Giá trị không hợp lệ';
}

// Mảng các giá trị trong list, không trùng (không gửi = bỏ trống)
function listOf(v, list) {
  if (v === undefined || v === null) return null;
  const ok = Array.isArray(v) && v.every((x) => list.includes(x)) && new Set(v).size === v.length;
  return ok ? null : 'Giá trị không hợp lệ';
}

// Push token FCM
function fcmToken(v) {
  return typeof v === 'string' && v.length >= 1 && v.length <= 4096 ? null : 'fcmToken không hợp lệ';
}

// V-MONEY: số nguyên 1.000–100.000.000 (VND)
function money(v) {
  return Number.isInteger(v) && v >= 1000 && v <= 100000000 ? null : 'Số tiền từ 1.000 đến 100.000.000 đ';
}

// Tìm theo chữ người dùng gõ: thoát ký tự đặc biệt của regex
function escapeRegex(text) {
  return text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

// Phân trang (api-spec §1.4): page ≥ 1, size mặc định 20, ≤ 100
function readPage({ page, size } = {}) {
  const p = page === undefined ? 1 : Number(page);
  const s = size === undefined ? 20 : Number(size);
  throwIfInvalid({
    page: Number.isInteger(p) && p >= 1 ? null : 'Trang phải là số nguyên ≥ 1',
    size: Number.isInteger(s) && s >= 1 && s <= 100 ? null : 'Cỡ trang từ 1–100',
  });
  return { page: p, size: s, skip: (p - 1) * s };
}

// Nhận { tênTrường: kếtQuảCheck }. Có trường sai → VALIDATION_ERROR, details = [{ field, message }].
// Ví dụ: throwIfInvalid({ phone: check.phone(phone), password: check.password(password) });
function throwIfInvalid(results) {
  const details = Object.entries(results)
    .filter(([, message]) => message)
    .map(([field, message]) => ({ field, message }));
  if (details.length > 0) throw new AppError('VALIDATION_ERROR', { details });
}

module.exports = {
  normalizePhone,
  phone,
  newPassword,
  password,
  fullName,
  dob,
  elderDob,
  ageFromDob,
  address,
  idNumber,
  text,
  requiredText,
  pastDate,
  medicalFile,
  evidencePhoto,
  cameraName,
  cameraSerial,
  roomLocation,
  rtspUrl,
  oneOf,
  listOf,
  fcmToken,
  money,
  escapeRegex,
  throwIfInvalid,
  readPage,
};
