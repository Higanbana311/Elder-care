// Collection notifications — thông báo của người thân / NV hiện trường (LLD §1.15). Máy NCT chỉ nhận push, không lưu.
const mongoose = require('mongoose');
const { NOTIFICATION_TYPES } = require('../utils/enums');

const notificationSchema = new mongoose.Schema(
  {
    userId: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true },
    type: { type: String, enum: NOTIFICATION_TYPES, required: true },
    refId: { type: mongoose.Schema.Types.ObjectId, required: true }, // incidentId / missionId / elderId
    title: { type: String, required: true },
    content: { type: String, required: true }, // câu chung, không dữ liệu cá nhân (QT-15)
    readAt: { type: Date },
  },
  { timestamps: true },
);

notificationSchema.index({ userId: 1, createdAt: -1 });

module.exports = mongoose.model('Notification', notificationSchema);
