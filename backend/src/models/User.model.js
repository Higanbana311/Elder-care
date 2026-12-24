// Collection users — tài khoản mọi vai trò (LLD §1.2)
const mongoose = require('mongoose');
const { ROLES, USER_STATUS, AVAILABILITY } = require('../utils/enums');

const userSchema = new mongoose.Schema(
  {
    phone: { type: String, required: true, unique: true },
    passwordHash: { type: String, required: true },
    role: { type: String, enum: ROLES, required: true },
    status: { type: String, enum: USER_STATUS, default: 'ACTIVE' },
    lockReason: { type: String },

    // Tăng số này thì mọi token cũ hết hiệu lực (QT-14)
    tokenVersion: { type: Number, default: 0 },
    mustChangePassword: { type: Boolean, default: false },

    // Khóa tạm khi sai nhiều lần (CFG-10)
    failedLogins: { type: Number, default: 0 },
    lockedUntil: { type: Date },

    // Chỉ RESPONDER
    availability: { type: String, enum: AVAILABILITY },

    fcmTokens: { type: [String], default: [] },

    // Phần 1 (F22, #112, #113): các nhóm thông báo người dùng đã tắt (khóa của NOTIFICATION_GROUPS, vd 'DEVICE').
    // Tắt chỉ ngừng push, thông báo vẫn lưu và thấy ở F20.
    mutedNotifications: { type: [String], default: [] },

    // Chỉ FAMILY (FR-01)
    termsAcceptedAt: { type: Date },
    termsVersion: { type: String },
  },
  { timestamps: true },
);

userSchema.index({ role: 1, status: 1, availability: 1 });

module.exports = mongoose.model('User', userSchema);
