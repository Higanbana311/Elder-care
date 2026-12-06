// Nghiệp vụ tài khoản: FR-01 đăng ký, FR-02 đăng nhập / đăng xuất, FR-03 TOTP, FR-04 đổi mật khẩu, FR-05 hồ sơ.
// Trình tự theo LLD §4.6.
const argon2 = require('argon2');
const jwt = require('jsonwebtoken');
const mongoose = require('mongoose');
const QRCode = require('qrcode');
const { authenticator } = require('otplib');

const env = require('../config/env');
const C = require('../config/constants');
const User = require('../models/User.model');
const Profile = require('../models/Profile.model');
const { AppError } = require('../utils/errors');
const { CHANNEL_ROLES } = require('../utils/enums');
const { encrypt, decrypt } = require('../utils/crypto');

authenticator.options = { window: 1 }; // cho lệch ±1 bước 30 giây (FR-03)

// ---------- Hàm phụ ----------

// Token đăng nhập: { sub, role, tv, ch } — hạn theo kênh (CFG-13)
function signToken(user, channel) {
  const payload = { sub: user.id, role: user.role, tv: user.tokenVersion, ch: channel };
  return jwt.sign(payload, env.JWT_SECRET, { expiresIn: C.TOKEN_EXPIRES[channel] });
}

// Đối tượng "Me" trả cho app / CMS (api-spec §1.5)
async function buildMe(user) {
  const profile = await Profile.findOne({ userId: user._id });
  const me = {
    id: user.id,
    phone: user.phone,
    role: user.role,
    status: user.status,
    mustChangePassword: user.mustChangePassword,
    fullName: profile ? profile.fullName : null,
    dob: profile && profile.dob ? profile.dob.toISOString().slice(0, 10) : null,
  };
  if (user.role === 'RESPONDER') me.availability = user.availability;
  return me;
}

// Đang bị khóa tạm (CFG-10) → AUTH_TEMP_LOCKED, báo còn bao nhiêu phút
function checkTempLock(user) {
  if (user.lockedUntil && user.lockedUntil > new Date()) {
    const minutes = Math.ceil((user.lockedUntil - new Date()) / 60000);
    throw new AppError('AUTH_TEMP_LOCKED', {
      message: `Bạn đã nhập sai quá nhiều lần. Vui lòng thử lại sau ${minutes} phút.`,
      details: { retryAfterMinutes: minutes },
    });
  }
}

// Ghi nhận một lần nhập sai (mật khẩu hoặc TOTP). Đủ CFG-10 lần thì khóa tạm.
// errorCode là lỗi trả về khi chưa tới ngưỡng khóa.
async function recordFailure(user, errorCode) {
  user.failedLogins += 1;
  if (user.failedLogins >= C.LOGIN_MAX_FAILS) {
    user.failedLogins = 0;
    user.lockedUntil = new Date(Date.now() + C.LOGIN_LOCK_MINUTES * 60000);
    await user.save();
    checkTempLock(user); // luôn throw AUTH_TEMP_LOCKED
  }
  await user.save();
  throw new AppError(errorCode);
}

// ---------- API ----------

// #1 POST /auth/register — chỉ người thân tự đăng ký (QT-01)
async function register({ fullName, dob, phone, password }) {
  const existing = await User.findOne({ phone });
  if (existing) throw new AppError('AUTH_PHONE_EXISTS');

  const passwordHash = await argon2.hash(password);
  let user;
  // Tạo user + profile trong 1 transaction: lỗi giữa chừng thì không còn bản ghi nào
  await mongoose.connection.transaction(async (session) => {
    [user] = await User.create(
      [{ phone, passwordHash, role: 'FAMILY', termsAcceptedAt: new Date(), termsVersion: C.TERMS_VERSION }],
      { session },
    );
    await Profile.create([{ userId: user._id, fullName, dob: dob || null }], { session });
  });

  return { token: signToken(user, 'APP'), me: await buildMe(user) };
}

// #2 POST /auth/login
async function login({ phone, password, channel }) {
  const user = await User.findOne({ phone });
  if (!user) throw new AppError('AUTH_INVALID');

  checkTempLock(user); // đang khóa tạm thì nhập đúng cũng không vào được
  const ok = await argon2.verify(user.passwordHash, password);
  if (!ok) await recordFailure(user, 'AUTH_INVALID');

  if (user.status === 'LOCKED') throw new AppError('AUTH_LOCKED');

  if (!CHANNEL_ROLES[channel].includes(user.role)) {
    const message = channel === 'APP' ? 'Tài khoản này dùng trên Web CMS' : 'Tài khoản này dùng trên ứng dụng di động';
    throw new AppError('FORBIDDEN', { message });
  }

  user.failedLogins = 0;
  user.lockedUntil = null;
  await user.save();

  // Admin phải qua bước TOTP: trả mã tạm 5 phút thay vì token thật (FR-03)
  if (user.role === 'ADMIN') {
    const tempToken = jwt.sign({ sub: user.id, purpose: 'totp' }, env.JWT_SECRET, {
      expiresIn: C.TOTP_TEMP_TOKEN_EXPIRES,
    });
    return { totpRequired: true, totpSetup: !user.totpEnabled, tempToken };
  }

  return { token: signToken(user, channel), me: await buildMe(user) };
}

// #3 POST /auth/totp/setup — chỉ lần đầu (Admin chưa bật TOTP)
async function totpSetup(user) {
  if (user.totpEnabled) throw new AppError('FORBIDDEN');

  const secret = authenticator.generateSecret();
  user.totpSecret = encrypt(secret);
  await user.save();

  const otpauthUrl = authenticator.keyuri(user.phone, 'ElderCare', secret);
  const qrDataUrl = await QRCode.toDataURL(otpauthUrl);
  return { otpauthUrl, qrDataUrl, secret };
}

// #4 POST /auth/totp/verify
async function totpVerify(user, { code }) {
  if (!user.totpSecret) throw new AppError('FORBIDDEN'); // chưa gọi setup

  checkTempLock(user);
  const ok = authenticator.verify({ token: code, secret: decrypt(user.totpSecret) });
  if (!ok) await recordFailure(user, 'AUTH_TOTP_INVALID');

  user.totpEnabled = true;
  user.failedLogins = 0;
  await user.save();
  return { token: signToken(user, 'CMS'), me: await buildMe(user) };
}

// #5 POST /auth/logout — thu hồi mọi phiên (QT-14)
async function logout(user, { fcmToken }) {
  if (fcmToken) user.fcmTokens = user.fcmTokens.filter((t) => t !== fcmToken);
  user.tokenVersion += 1;
  if (user.role === 'RESPONDER') user.availability = 'BUSY';
  await user.save();
}

// #6 GET /me
async function getMe(user) {
  return buildMe(user);
}

// #7 PUT /me/profile
async function updateProfile(user, { fullName, dob }) {
  await Profile.updateOne({ userId: user._id }, { fullName, dob: dob || null });
  return buildMe(user);
}

// #8 PUT /me/password — trả token mới, các phiên khác hết hiệu lực
async function changePassword(user, channel, { currentPassword, newPassword }) {
  checkTempLock(user);
  const ok = await argon2.verify(user.passwordHash, currentPassword);
  if (!ok) await recordFailure(user, 'AUTH_WRONG_PASSWORD');

  if (currentPassword === newPassword) {
    throw new AppError('VALIDATION_ERROR', {
      details: [{ field: 'newPassword', message: 'Mật khẩu mới phải khác mật khẩu hiện tại' }],
    });
  }

  user.passwordHash = await argon2.hash(newPassword);
  user.mustChangePassword = false;
  user.failedLogins = 0;
  user.tokenVersion += 1;
  await user.save();
  return { token: signToken(user, channel) };
}

// #9 PUT /me/push-token — giữ tối đa 5 token, mới nhất ở cuối
async function setPushToken(user, { fcmToken }) {
  const others = user.fcmTokens.filter((t) => t !== fcmToken);
  user.fcmTokens = [...others, fcmToken].slice(-C.MAX_FCM_TOKENS);
  await user.save();
}

module.exports = {
  register,
  login,
  totpSetup,
  totpVerify,
  logout,
  getMe,
  updateProfile,
  changePassword,
  setPushToken,
};
