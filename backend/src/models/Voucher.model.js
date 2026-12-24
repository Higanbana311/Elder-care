// Collection vouchers — mã giảm giá Admin tạo ở C18, người thân chọn ở F29
const mongoose = require('mongoose');
const { VOUCHER_TYPES } = require('../utils/enums');

const voucherSchema = new mongoose.Schema(
  {
    code: { type: String, required: true, unique: true }, // 4–20 ký tự A–Z, 0–9; tạo xong không sửa
    description: { type: String, required: true },
    type: { type: String, enum: VOUCHER_TYPES, required: true },
    value: { type: Number, required: true }, // PERCENT: 1–90 (%) · AMOUNT: số tiền giảm (VND)
    minAmount: { type: Number, default: 0 }, // giá gói tối thiểu để dùng được mã
    startDate: { type: Date, required: true },
    endDate: { type: Date, required: true },
    usageLimit: { type: Number, required: true }, // tổng số lượt
    usedCount: { type: Number, default: 0 }, // tăng khi đơn được thanh toán, không tăng lúc tạo đơn
    active: { type: Boolean, default: true }, // Admin tắt = false
  },
  { timestamps: true, collection: 'vouchers' },
);

module.exports = mongoose.model('Voucher', voucherSchema);
