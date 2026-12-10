// Collection elders — hồ sơ NCT + máy NCT đã gắn (LLD §1.4)
const mongoose = require('mongoose');
const { GENDERS, ELDER_STATUS, BLOOD_TYPES } = require('../utils/enums');
const { decrypt } = require('../utils/crypto');

const elderSchema = new mongoose.Schema(
  {
    fullName: { type: String, required: true },
    dob: { type: Date, required: true },
    gender: { type: String, enum: GENDERS },
    address: { type: String, required: true }, // dùng cho cứu hộ
    phone: { type: String },
    note: { type: String }, // ghi chú người thân để lại cho trung tâm
    bloodType: { type: String, enum: BLOOD_TYPES }, // trống = chưa rõ
    conditions: { type: String }, // danh sách bệnh (CONDITIONS) nối bằng dấu phẩy, đã mã hóa AES (NFR-13) — đọc bằng conditionList()

    familyId: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true }, // người thân quản lý
    assignedTo: { type: mongoose.Schema.Types.ObjectId, ref: 'User' }, // NV theo dõi được giao (FR-64)

    // Mã QR gắn máy (FR-12): chỉ lưu bản băm SHA-256, hạn CFG-01
    pairCodeHash: { type: String },
    pairCodeExpiresAt: { type: Date },

    // Máy NCT đã gắn; null = chưa gắn. keyHash = SHA-256 của khóa thiết bị
    device: {
      type: {
        keyHash: String,
        fcmToken: String,
        pairedAt: Date,
        lastSeenAt: Date,
        offlineNotified: Boolean,
      },
      default: null,
    },

    status: { type: String, enum: ELDER_STATUS, default: 'ACTIVE' },
    deletedAt: { type: Date },
  },
  { timestamps: true },
);

// Danh sách bệnh đã giải mã, vd ['HYPERTENSION', 'DIABETES']; chưa khai thì []
elderSchema.methods.conditionList = function () {
  return this.conditions ? decrypt(this.conditions).split(',') : [];
};

elderSchema.index({ familyId: 1, status: 1 });
elderSchema.index({ assignedTo: 1, status: 1 });
elderSchema.index({ pairCodeHash: 1 }, { sparse: true });
elderSchema.index({ 'device.keyHash': 1 }, { unique: true, sparse: true });

module.exports = mongoose.model('Elder', elderSchema);
