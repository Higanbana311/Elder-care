// Collection medications — thuốc người thân đặt lịch nhắc cho NCT (F24, F25). Mỗi thuốc một bản.
// Khác ô "Đang điều trị" của hồ sơ (chữ tự do cho nhân viên cứu hộ đọc): ở đây có giờ uống để máy nhắc.
const mongoose = require('mongoose');
const { decrypt } = require('../utils/crypto');

const medicationSchema = new mongoose.Schema(
  {
    elderId: { type: mongoose.Schema.Types.ObjectId, ref: 'Elder', required: true },
    // Dữ liệu sức khỏe → mã hóa AES như hồ sơ y tế (NFR-13). Đọc bằng plain() bên dưới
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

// Các ô đã giải mã: { name, dose, note }
medicationSchema.methods.plain = function () {
  return { name: decrypt(this.nameEnc), dose: decrypt(this.doseEnc), note: this.noteEnc ? decrypt(this.noteEnc) : null };
};

medicationSchema.index({ elderId: 1, active: 1 });

module.exports = mongoose.model('Medication', medicationSchema);
