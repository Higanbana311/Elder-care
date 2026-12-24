// Hằng số nghiệp vụ (SRS §3.5, CFG-xx). Chưa dùng tới thì chưa thêm.

module.exports = {
  // CFG-10: sai mật khẩu liên tiếp bao nhiêu lần thì khóa tạm, khóa bao lâu
  LOGIN_MAX_FAILS: 5,
  LOGIN_LOCK_MINUTES: 15,

  // CFG-13: hạn phiên đăng nhập theo kênh
  TOKEN_EXPIRES: { APP: '30d', CMS: '12h' },

  // Phiên bản điều khoản người thân đồng ý khi đăng ký (FR-01)
  TERMS_VERSION: '1.0', // khớp "Phiên bản" trong termsText của app (F02) — đổi nội dung thì tăng cả hai

  // Số push token tối đa giữ cho một tài khoản (LLD users.fcmTokens)
  MAX_FCM_TOKENS: 5,

  // CFG-01: hạn mã QR gắn máy NCT (FR-12)
  PAIR_CODE_MINUTES: 5,

  // CFG-05: máy NCT / vòng tay không gửi gì quá bao lâu thì coi là mất kết nối (QT-10)
  OFFLINE_AFTER_MINUTES: 2,

  // Máy NCT gọi API thì cập nhật lastSeenAt, nhưng chỉ khi bản cũ hơn chừng này giây (đỡ ghi DB — LLD §2.2)
  LAST_SEEN_WRITE_SECONDS: 30,

  // CFG-11: một phiên xem camera trực tiếp tối đa 5 phút (FR-41)
  LIVE_MINUTES: 5,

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

  // Nhịp tim (FR-31): CFG-02 ngưỡng thấp / cao, CFG-03 cửa sổ phát hiện, cần ≥ 6 bản ghi đang đeo trong cửa sổ (LLD §4.3)
  HR_LOW: 45,
  HR_HIGH: 130,
  HR_WINDOW_MINUTES: 2,
  HR_MIN_READINGS: 6,
  // Mỗi lần gửi tối đa 1200 bản ghi (máy NCT gửi bù từng lô 300 — CFG-04 1 s), bản ghi không cũ hơn 1 giờ (api-spec #46)
  HR_MAX_READINGS: 1200,
  HR_MAX_AGE_MINUTES: 60,
  // CFG-08: giữ dữ liệu nhịp tim 30 ngày (TTL)
  HR_KEEP_DAYS: 30,
  // CFG-06: pin vòng tay yếu
  LOW_BATTERY_PERCENT: 20,
  // Vòng tay báo "không đeo" liên tục quá chừng này giờ → hệ thống tự cảnh báo Admin trên CMS;
  // vẫn chưa đeo thì cứ chừng ấy giờ cảnh báo lại
  NOT_WORN_ALERT_HOURS: 12,
  // Vòng đang dùng (ASSIGNED) không có tín hiệu (lastSeenAt) quá chừng này giờ → job tự chuyển PENDING_CHECK (chờ kiểm tra)
  PENDING_CHECK_AFTER_HOURS: 24,

  // CFG-09: đơn thanh toán chờ IPN quá chừng này phút thì hiện là hết hạn (FR-21)
  PAYMENT_PENDING_MINUTES: 15,

  // Nhắc uống thuốc: quá giờ uống bao nhiêu phút chưa bấm "Đã uống" thì tính là bỏ liều; mỗi thuốc tối đa mấy giờ uống / ngày
  MEDICATION_MISSED_MINUTES: 30,
  MEDICATION_MAX_TIMES: 6,
  // ---------- 21 màn mới (docs/prompts/QUY-UOC-CHUNG.md mục 6) ----------
  // Phần 1: lịch sử đăng nhập (login_histories) tự xóa sau chừng này ngày (TTL)
  LOGIN_HISTORY_DAYS: 90,
  // Số tiền phải trả thấp nhất sau khi dùng mã giảm giá (VND)
  MIN_PAY_AMOUNT: 10000,
};
