// Luật kiểm dữ liệu dùng chung (SRS §3.2, V-xxx). Service gọi các hàm này rồi throwIfInvalid.
// Mỗi hàm check: đúng → null, sai → câu báo lỗi.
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

// V-TOTP: 6 chữ số
function totpCode(v) {
  return typeof v === 'string' && /^\d{6}$/.test(v) ? null : 'Mã xác thực gồm 6 chữ số';
}

// Push token FCM
function fcmToken(v) {
  return typeof v === 'string' && v.length >= 1 && v.length <= 4096 ? null : 'fcmToken không hợp lệ';
}

// Nhận { tênTrường: kếtQuảCheck }. Có trường sai → VALIDATION_ERROR, details = [{ field, message }].
// Ví dụ: throwIfInvalid({ phone: check.phone(phone), password: check.password(password) });
function throwIfInvalid(results) {
  const details = Object.entries(results)
    .filter(([, message]) => message)
    .map(([field, message]) => ({ field, message }));
  if (details.length > 0) throw new AppError('VALIDATION_ERROR', { details });
}

module.exports = { normalizePhone, phone, newPassword, password, fullName, dob, totpCode, fcmToken, throwIfInvalid };
