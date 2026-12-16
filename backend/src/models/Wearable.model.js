// Collection wearables — kho vòng tay (LLD §1.7). Admin nhập kho (FR-63), người thân ghép cho NCT (FR-14).
const mongoose = require('mongoose');
const { WEARABLE_STATUS, WEARABLE_ATTACHED } = require('../utils/enums');

const wearableSchema = new mongoose.Schema(
  {
    code: { type: String, required: true, unique: true }, // in QR trên hộp, = tên quảng bá BLE
    model: { type: String, required: true },
    status: { type: String, enum: WEARABLE_STATUS, default: 'IN_STOCK' },
    elderId: { type: mongoose.Schema.Types.ObjectId, ref: 'Elder' }, // có khi ASSIGNED / PENDING_CHECK
    battery: { type: Number }, // 0–100
    worn: { type: Boolean },
    notWornSince: { type: Date }, // thời điểm bắt đầu tháo vòng (bản ghi worn=false đầu tiên của lần tháo này); đeo lại → xóa
    notWornAlertedAt: { type: Date }, // lần gần nhất hệ thống tự cảnh báo CMS vì tháo quá NOT_WORN_ALERT_HOURS
    notWornAlertCount: { type: Number }, // số lần đã cảnh báo trong lần tháo này (nhắc lại mỗi NOT_WORN_ALERT_HOURS)
    lastSeenAt: { type: Date },
    // NV đánh dấu "Đã khắc phục" (Chờ kiểm tra → ASSIGNED) lúc nào: job tính lại 24 giờ từ mốc này nếu vòng vẫn chưa có tín hiệu
    checkedAt: { type: Date },
    offlineNotified: { type: Boolean, default: false }, // QT-10
    lowBatteryNotifiedAt: { type: Date },
  },
  { timestamps: true },
);

// Mỗi NCT tối đa 1 vòng đang gắn (đang dùng hoặc chờ kiểm tra). Tên riêng để không đụng index cũ "elderId_1" (chỉ ASSIGNED) —
// scripts/migrate-wearable-status.js bỏ index cũ.
wearableSchema.index(
  { elderId: 1 },
  { name: 'elderId_attached_unique', unique: true, partialFilterExpression: { status: { $in: WEARABLE_ATTACHED } } },
);

module.exports = mongoose.model('Wearable', wearableSchema);
