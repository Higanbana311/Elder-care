// Collection payments — đơn thanh toán của một lần đăng ký gói, 1–1 với subscriptions (LLD §1.11)
const mongoose = require('mongoose');
const { PROVIDERS, PAYMENT_STATUS } = require('../utils/enums');

const paymentSchema = new mongoose.Schema(
  {
    subscriptionId: { type: mongoose.Schema.Types.ObjectId, ref: 'Subscription', required: true, unique: true },
    elderId: { type: mongoose.Schema.Types.ObjectId, ref: 'Elder', required: true },
    userId: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true },
    provider: { type: String, enum: PROVIDERS, required: true },
    orderId: { type: String, required: true, unique: true }, // mã đơn gửi cổng, 20 ký tự [A-Z0-9]
    amount: { type: Number, required: true }, // VND, = subscriptions.amount: số phải trả thật (đã trừ giảm giá), đúng số gửi cổng
    originalAmount: { type: Number }, // giá gói trước khi giảm; đơn cũ không có → API trả bằng amount
    discount: { type: Number, default: 0 }, // số tiền được giảm
    voucherId: { type: mongoose.Schema.Types.ObjectId, ref: 'Voucher' }, // mã giảm giá đã dùng (trống = không dùng)
    voucherCode: { type: String }, // chép chữ của mã lúc mua
    status: { type: String, enum: PAYMENT_STATUS, default: 'PENDING' },
    gatewayTxnId: { type: String }, // vnp_TransactionNo / transId của MoMo
    paidAt: { type: Date },
    // Nhật ký IPN: chỉ kết quả, không lưu dữ liệu thẻ / ví
    ipnLog: { type: [{ _id: false, at: Date, ok: Boolean, code: String }], default: [] },
  },
  { timestamps: true },
);

module.exports = mongoose.model('Payment', paymentSchema);
