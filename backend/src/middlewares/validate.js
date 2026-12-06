// Kiểm tra dữ liệu gửi lên bằng express-validator (LLD §2.2). Luật theo SRS §3.2 (V-xxx).
const { body, validationResult, matchedData } = require('express-validator');
const { AppError } = require('../utils/errors');

// Cách dùng trên route: router.post('/login', validate([rules.phone(), rules.password('password')]), controller.login)
// Sai → VALIDATION_ERROR, details = [{ field, message }].
// Đúng → req.body chỉ còn các trường đã khai trong rules (trường lạ bị bỏ).
function validate(ruleList) {
  return [
    ...ruleList,
    (req, res, next) => {
      const result = validationResult(req);
      if (!result.isEmpty()) {
        const details = result.array({ onlyFirstError: true }).map((e) => ({ field: e.path, message: e.msg }));
        throw new AppError('VALIDATION_ERROR', { details });
      }
      req.body = matchedData(req, { locations: ['body'] });
      next();
    },
  ];
}

// Luật dùng chung. Mỗi hàm trả về một luật cho một trường của body.
// body(field, message): message dùng chung cho mọi bước kiểm trong chuỗi.
const rules = {
  // V-PHONE: bỏ khoảng trắng, +84 → 0, rồi kiểm 10 số
  phone: (field = 'phone') =>
    body(field, 'Số điện thoại không hợp lệ')
      .customSanitizer((v) => (typeof v === 'string' ? v.replace(/\s/g, '').replace(/^\+84/, '0') : v))
      .matches(/^0(3|5|7|8|9)[0-9]{8}$/),

  // V-PASS: 8–32 ký tự, có chữ và số
  newPassword: (field) =>
    body(field, 'Mật khẩu từ 8–32 ký tự, gồm cả chữ và số')
      .isString()
      .isLength({ min: 8, max: 32 })
      .matches(/[A-Za-z]/)
      .matches(/[0-9]/),

  // Mật khẩu khi đăng nhập / mật khẩu hiện tại: chỉ cần có nhập
  password: (field) => body(field, 'Vui lòng nhập mật khẩu').isString().notEmpty(),

  // V-NAME: 2–100 ký tự, chỉ chữ cái (có dấu) và khoảng trắng
  fullName: (field = 'fullName') =>
    body(field, 'Họ tên từ 2–100 ký tự, không chứa số hoặc ký tự đặc biệt')
      .isString()
      .trim()
      .isLength({ min: 2, max: 100 })
      .matches(/^[\p{L} ]+$/u),

  // V-DOB (không bắt buộc): YYYY-MM-DD, không ở tương lai
  dob: (field = 'dob') =>
    body(field, 'Ngày sinh không hợp lệ')
      .optional({ values: 'falsy' })
      .isISO8601({ strict: true })
      .matches(/^\d{4}-\d{2}-\d{2}$/)
      .custom((v) => new Date(v) <= new Date()),

  // V-TOTP: 6 chữ số
  totpCode: (field = 'code') => body(field, 'Mã xác thực gồm 6 chữ số').matches(/^\d{6}$/),

  // Push token FCM
  fcmToken: (field = 'fcmToken') =>
    body(field, 'fcmToken không hợp lệ').isString().isLength({ min: 1, max: 4096 }),
};

module.exports = { validate, rules, body };
