// Collection wearables — kho vòng tay (LLD §1.7). Admin nhập kho (FR-63), người thân ghép cho NCT (FR-14).
const mongoose = require('mongoose');
const { WEARABLE_STATUS } = require('../utils/enums');

const wearableSchema = new mongoose.Schema(
  {
    code: { type: String, required: true, unique: true }, // in QR trên hộp, = tên quảng bá BLE
    model: { type: String, required: true },
    status: { type: String, enum: WEARABLE_STATUS, default: 'IN_STOCK' },
    elderId: { type: mongoose.Schema.Types.ObjectId, ref: 'Elder' }, // có khi ASSIGNED
    battery: { type: Number }, // 0–100
    worn: { type: Boolean },
    lastSeenAt: { type: Date },
    offlineNotified: { type: Boolean, default: false }, // QT-10
    lowBatteryNotifiedAt: { type: Date },
  },
  { timestamps: true },
);

// Mỗi NCT tối đa 1 vòng đang gán
wearableSchema.index({ elderId: 1 }, { unique: true, partialFilterExpression: { status: 'ASSIGNED' } });

module.exports = mongoose.model('Wearable', wearableSchema);
