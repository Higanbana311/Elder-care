// Hằng số nghiệp vụ (SRS §3.5, CFG-xx). Chưa dùng tới thì chưa thêm.

module.exports = {
  // CFG-10: sai mật khẩu / mã TOTP liên tiếp bao nhiêu lần thì khóa tạm, khóa bao lâu
  LOGIN_MAX_FAILS: 5,
  LOGIN_LOCK_MINUTES: 15,

  // CFG-13: hạn phiên đăng nhập theo kênh
  TOKEN_EXPIRES: { APP: '30d', CMS: '12h' },
  // Mã tạm sau bước mật khẩu của Admin, dùng để nhập TOTP (FR-03)
  TOTP_TEMP_TOKEN_EXPIRES: '5m',

  // Phiên bản điều khoản người thân đồng ý khi đăng ký (FR-01)
  TERMS_VERSION: '1.0',

  // Số push token tối đa giữ cho một tài khoản (LLD users.fcmTokens)
  MAX_FCM_TOKENS: 5,
};
