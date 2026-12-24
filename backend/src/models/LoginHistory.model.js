// Collection login_histories — mỗi lần đăng nhập (đúng hoặc sai mật khẩu) của một tài khoản có thật ghi 1 dòng.
// Phần 1, API #114 (màn F23). auth.service.login() ghi qua loginHistory.service.record(); số không có tài khoản thì không ghi.
// Tự xóa sau LOGIN_HISTORY_DAYS ngày (TTL: MongoDB tự xóa dòng có createdAt cũ hơn mốc này).
const mongoose = require('mongoose');
const C = require('../config/constants');

const { ObjectId } = mongoose.Schema.Types;

const loginHistorySchema = new mongoose.Schema(
  {
    userId: { type: ObjectId, ref: 'User', required: true },
    channel: { type: String, enum: ['APP', 'CMS'], required: true }, // đăng nhập ở app hay Web CMS
    success: { type: Boolean, required: true }, // true = vào được; false = sai mật khẩu / tài khoản bị khóa / sai kênh
    ip: { type: String }, // địa chỉ IP của máy đăng nhập (req.ip)
  },
  { timestamps: true, collection: 'login_histories' },
);

// F23: lịch sử của một người, mới nhất trước
loginHistorySchema.index({ userId: 1, createdAt: -1 });
// TTL: tự xóa sau LOGIN_HISTORY_DAYS ngày
loginHistorySchema.index({ createdAt: 1 }, { expireAfterSeconds: C.LOGIN_HISTORY_DAYS * 24 * 3600 });

module.exports = mongoose.model('LoginHistory', loginHistorySchema);
