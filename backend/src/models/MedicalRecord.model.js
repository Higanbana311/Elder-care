// Collection medical_records — hồ sơ y tế của NCT, nhiều bản ghi / NCT (LLD §1.5)
const mongoose = require('mongoose');
const { MEDICAL_TYPES } = require('../utils/enums');

const medicalRecordSchema = new mongoose.Schema(
  {
    elderId: { type: mongoose.Schema.Types.ObjectId, ref: 'Elder', required: true },
    type: { type: String, enum: MEDICAL_TYPES, required: true },
    medicalHistory: { type: String, required: true }, // nội dung, đã mã hóa AES (NFR-13) — đọc bằng decrypt()
    recordDate: { type: Date, required: true }, // ngày ghi nhận
    // Tệp đính kèm trên Cloudinary (authenticated); null = không có tệp
    file: {
      type: { publicId: String, resourceType: String, format: String, bytes: Number, originalName: String },
      default: null,
    },
    createdBy: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true },
  },
  { timestamps: true, collection: 'medical_records' },
);

medicalRecordSchema.index({ elderId: 1, type: 1, recordDate: -1 });

module.exports = mongoose.model('MedicalRecord', medicalRecordSchema);
