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

  // CFG-01: hạn mã QR gắn máy NCT (FR-12)
  PAIR_CODE_MINUTES: 5,

  // CFG-05: máy NCT / vòng tay không gửi gì quá bao lâu thì coi là mất kết nối (QT-10)
  OFFLINE_AFTER_MINUTES: 2,

  // Máy NCT gọi API thì cập nhật lastSeenAt, nhưng chỉ khi bản cũ hơn chừng này giây (đỡ ghi DB — LLD §2.2)
  LAST_SEEN_WRITE_SECONDS: 30,

  // CFG-15: hạn URL có chữ ký để tải media (QT-16)
  MEDIA_URL_MINUTES: 60,

  // V-FILE: tệp hồ sơ y tế JPG / PNG / PDF ≤ 5 MB (FR-11)
  MEDICAL_FILE_MAX_BYTES: 5 * 1024 * 1024,
  MEDICAL_FILE_TYPES: ['image/jpeg', 'image/png', 'application/pdf'],

  // CFG-14: số camera tối đa của một NCT (FR-13)
  MAX_CAMERAS: 4,

  // Media sự cố (FR-30): tải Cloudinary lỗi thì thử lại sau chừng này giây, tối đa 3 lần (HLD)
  MEDIA_RETRY_SECONDS: 5,
  // Ảnh / clip AI gửi kèm phát hiện ngã (LLD §2.2 V-FILE)
  DETECTION_IMAGE_MAX_BYTES: 2 * 1024 * 1024,
  DETECTION_CLIP_MAX_BYTES: 20 * 1024 * 1024,

  // CFG-09: đơn thanh toán chờ IPN quá chừng này phút thì hiện là hết hạn (FR-21)
  PAYMENT_PENDING_MINUTES: 15,
};
