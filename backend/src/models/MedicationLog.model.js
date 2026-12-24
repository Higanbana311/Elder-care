// Collection medication_logs — lịch sử uống thuốc: mỗi liều một dòng.
// Job medicationReminder tạo dòng PENDING khi đến giờ → NCT bấm "Đã uống" (TAKEN), hoặc quá giờ (MISSED).
const mongoose = require('mongoose');
const { MEDICATION_LOG_STATUS } = require('../utils/enums');

const medicationLogSchema = new mongoose.Schema(
  {
    medicationId: { type: mongoose.Schema.Types.ObjectId, ref: 'Medication', required: true },
    elderId: { type: mongoose.Schema.Types.ObjectId, ref: 'Elder', required: true },
    // Chép từ thuốc lúc tạo (đã mã hóa): sửa thuốc sau đó không làm đổi lịch sử
    nameEnc: { type: String, required: true },
    doseEnc: { type: String, required: true },
    scheduledAt: { type: Date, required: true }, // thời điểm phải uống
    status: { type: String, enum: MEDICATION_LOG_STATUS, default: 'PENDING' },
    takenAt: { type: Date }, // có khi TAKEN
  },
  { timestamps: true, collection: 'medication_logs' },
);

// Mỗi thuốc mỗi giờ chỉ 1 liều: job chạy lại (hoặc 2 backend cùng chạy) thì lần tạo thứ hai lỗi 11000 → bỏ qua
medicationLogSchema.index({ medicationId: 1, scheduledAt: 1 }, { unique: true });
medicationLogSchema.index({ elderId: 1, scheduledAt: -1 });
medicationLogSchema.index({ status: 1, scheduledAt: 1 });

module.exports = mongoose.model('MedicationLog', medicationLogSchema);
