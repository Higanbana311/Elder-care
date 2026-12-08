// Collection cameras — camera IP đặt tại nhà NCT (LLD §1.6)
const mongoose = require('mongoose');
const { CAMERA_STATUS } = require('../utils/enums');

const cameraSchema = new mongoose.Schema(
  {
    elderId: { type: mongoose.Schema.Types.ObjectId, ref: 'Elder', required: true },
    name: { type: String, required: true }, // 2–50, không trùng trong cùng NCT (kiểm ở service)
    roomLocation: { type: String, required: true }, // vd "Phòng khách"
    rtspUrl: { type: String, required: true }, // đã mã hóa AES (có tài khoản camera) — không bao giờ trả ra API
    enabled: { type: Boolean, default: true }, // bật giám sát; tắt thì AI không phân tích
    status: { type: String, enum: CAMERA_STATUS, default: 'OFFLINE' }, // do dịch vụ AI báo (FR-33)
    statusChangedAt: { type: Date },
    lastSeenAt: { type: Date },
  },
  { timestamps: true },
);

cameraSchema.index({ elderId: 1 });

module.exports = mongoose.model('Camera', cameraSchema);
