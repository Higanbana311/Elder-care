// Collection medical_records — hồ sơ y tế của NCT: mỗi bản ghi là một lần khám sức khỏe theo Giấy khám sức khỏe
// Mẫu số 03 (thể lực, lâm sàng, cận lâm sàng, kết luận). Nhiều bản ghi / NCT (LLD §1.5)
const mongoose = require('mongoose');

const medicalRecordSchema = new mongoose.Schema(
  {
    elderId: { type: mongoose.Schema.Types.ObjectId, ref: 'Elder', required: true },
    recordDate: { type: Date, required: true }, // ngày khám
    // Kết quả khám: JSON các trường ở medicalRecords.service (EXAM_NUMBERS, EXAM_TEXTS), đã mã hóa AES (NFR-13)
    exam: { type: String, required: true },
    // Ảnh / PDF giấy khám trên Cloudinary (authenticated); null = không có tệp
    file: {
      type: { publicId: String, resourceType: String, format: String, bytes: Number, originalName: String },
      default: null,
    },
    createdBy: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true },
  },
  { timestamps: true, collection: 'medical_records' },
);

medicalRecordSchema.index({ elderId: 1, recordDate: -1 });

module.exports = mongoose.model('MedicalRecord', medicalRecordSchema);
