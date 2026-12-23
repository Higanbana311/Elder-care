// Collection password_reset_requests — yêu cầu cấp lại mật khẩu (Phần 1, API #108–#111).
// Luồng: người dùng nhập SĐT ở F21 (#108) → tạo 1 dòng PENDING → Admin ở C16 gọi điện xác minh rồi
//   bấm "Cấp mật khẩu tạm" (#110: PENDING → DONE) hoặc "Từ chối" (#111: PENDING → REJECTED, ghi rejectReason).
// KHÔNG BAO GIỜ lưu mật khẩu tạm ở đây: mật khẩu chỉ hiện 1 lần trên C16, trong DB chỉ còn bản băm ở users.passwordHash.
const mongoose = require('mongoose');
const { PASSWORD_REQUEST_STATUS } = require('../utils/enums');

const { ObjectId } = mongoose.Schema.Types;

const passwordRequestSchema = new mongoose.Schema(
  {
    userId: { type: ObjectId, ref: 'User', required: true }, // tài khoản quên mật khẩu (chỉ FAMILY, RESPONDER)
    status: { type: String, enum: PASSWORD_REQUEST_STATUS, required: true, default: 'PENDING' },
    handledBy: { type: ObjectId, ref: 'User' }, // Admin đã xử lý
    handledAt: { type: Date },
    rejectReason: { type: String }, // chỉ có khi REJECTED
  },
  { timestamps: true, collection: 'password_reset_requests' },
);

// Mỗi người tối đa 1 yêu cầu đang chờ (bấm 2 lần cùng lúc thì DB chặn lần thứ hai)
passwordRequestSchema.index(
  { userId: 1 },
  { name: 'userId_pending_unique', unique: true, partialFilterExpression: { status: 'PENDING' } },
);
// C16 lọc theo trạng thái, mới nhất trước
passwordRequestSchema.index({ status: 1, createdAt: -1 });

module.exports = mongoose.model('PasswordRequest', passwordRequestSchema);
