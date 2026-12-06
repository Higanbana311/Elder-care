// Kiểm tra đăng nhập (HLD §7.1, LLD §2.2).
const jwt = require('jsonwebtoken');
const env = require('../config/env');
const User = require('../models/User.model');
const { AppError } = require('../utils/errors');

// Khi tài khoản còn cờ "phải đổi mật khẩu" (QT-13) thì chỉ được gọi các API này
const ALLOWED_WHEN_MUST_CHANGE = ['GET /api/v1/me', 'PUT /api/v1/me/password', 'POST /api/v1/auth/logout'];

// Đọc "Authorization: Bearer <token>" và giải mã. Sai / hết hạn → AUTH_TOKEN_INVALID
function readToken(req) {
  const header = req.headers.authorization || '';
  const token = header.startsWith('Bearer ') ? header.slice(7) : null;
  if (!token) throw new AppError('AUTH_TOKEN_INVALID');
  try {
    return jwt.verify(token, env.JWT_SECRET);
  } catch {
    throw new AppError('AUTH_TOKEN_INVALID');
  }
}

// Cách dùng: router.get('/', requireUser(), ...)            → mọi vai trò đã đăng nhập
//           router.get('/', requireUser('FAMILY'), ...)     → chỉ người thân
// Gắn req.user (document User) và req.tokenChannel ('APP' | 'CMS').
function requireUser(...roles) {
  return async (req, res, next) => {
    const payload = readToken(req);
    if (payload.purpose) throw new AppError('AUTH_TOKEN_INVALID'); // mã tạm TOTP không dùng được ở đây

    const user = await User.findById(payload.sub);
    if (!user || user.tokenVersion !== payload.tv) throw new AppError('AUTH_TOKEN_INVALID');
    if (user.status === 'LOCKED') throw new AppError('AUTH_LOCKED');
    if (roles.length > 0 && !roles.includes(user.role)) throw new AppError('FORBIDDEN');

    const api = req.method + ' ' + req.originalUrl.split('?')[0];
    if (user.mustChangePassword && !ALLOWED_WHEN_MUST_CHANGE.includes(api)) {
      throw new AppError('PASSWORD_CHANGE_REQUIRED');
    }

    req.user = user;
    req.tokenChannel = payload.ch;
    next();
  };
}

// Chỉ cho 2 API TOTP: nhận mã tạm (purpose 'totp') cấp sau bước mật khẩu của Admin (FR-03)
async function requireTotpToken(req, res, next) {
  const payload = readToken(req);
  if (payload.purpose !== 'totp') throw new AppError('AUTH_TOKEN_INVALID');

  const user = await User.findById(payload.sub);
  if (!user || user.role !== 'ADMIN') throw new AppError('AUTH_TOKEN_INVALID');
  if (user.status === 'LOCKED') throw new AppError('AUTH_LOCKED');

  req.user = user;
  next();
}

module.exports = { requireUser, requireTotpToken };
