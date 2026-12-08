// Collection subscriptions — một lần đăng ký gói cho một NCT (LLD §1.10)
const mongoose = require('mongoose');
const { TIERS, SUBSCRIPTION_STATUS } = require('../utils/enums');

const subscriptionSchema = new mongoose.Schema(
  {
    elderId: { type: mongoose.Schema.Types.ObjectId, ref: 'Elder', required: true },
    packageId: { type: mongoose.Schema.Types.ObjectId, ref: 'ServicePackage', required: true },
    purchasedBy: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true },
    // Chép từ gói lúc mua: Admin sửa gói sau đó không ảnh hưởng (FR-62)
    tier: { type: String, enum: TIERS, required: true },
    durationDays: { type: Number, required: true },
    amount: { type: Number, required: true },
    status: { type: String, enum: SUBSCRIPTION_STATUS, default: 'PENDING' },
    // Đặt khi IPN kích hoạt (QT-04)
    startDate: { type: Date },
    endDate: { type: Date },
    // 2 ô đồng ý ở F16
    consent: { type: { termsAt: Date, cameraAt: Date }, required: true },
  },
  { timestamps: true },
);

subscriptionSchema.index({ elderId: 1, status: 1, endDate: -1 });

module.exports = mongoose.model('Subscription', subscriptionSchema);
