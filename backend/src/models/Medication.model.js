// Collection medications — thuốc người thân đặt lịch nhắc cho NCT (F24, F25). Mỗi thuốc một bản.
// Khác ô "Đang điều trị" của hồ sơ (chữ tự do cho nhân viên cứu hộ đọc): ở đây có giờ uống để máy nhắc.
const mongoose = require('mongoose');

const medicationSchema = new mongoose.Schema(
  {
    elderId: { type: mongoose.Schema.Types.ObjectId, ref: 'Elder', required: true },
    // Dữ liệu sức khỏe → mã hóa như hồ sơ y tế (NFR-13): đuôi Enc = đã mã hóa, đọc bằng decrypt()
    nameEnc: { type: String, required: true }, // tên thuốc
    doseEnc: { type: String, required: true }, // liều mỗi lần, vd "1 viên"
    noteEnc: { type: String }, // ghi chú, vd "uống sau ăn"; trống = không có
    times: { type: [String], required: true }, // giờ uống "HH:mm" theo giờ Việt Nam, xếp tăng
    startDate: { type: String, required: true }, // "YYYY-MM-DD"
    endDate: { type: String, default: null }, // null = uống lâu dài
    active: { type: Boolean, default: true }, // bấm "Ngừng thuốc" → false, không xóa để còn lịch sử
    createdBy: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true },
  },
  { timestamps: true, collection: 'medications' },
);

medicationSchema.index({ elderId: 1, active: 1 });

module.exports = mongoose.model('Medication', medicationSchema);
