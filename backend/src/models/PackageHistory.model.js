// Collection package_histories — lịch sử tạo / sửa gói dịch vụ trên C11 (FR-62).
// Mỗi lần Admin tạo hoặc sửa gói = 1 bản: ai sửa, lúc nào, sửa trường nào (giá trị cũ → mới). Chỉ thêm, không sửa / xóa.
const mongoose = require('mongoose');

const changeSchema = new mongoose.Schema(
  {
    field: { type: String, required: true }, // name | tier | durationDays | price | description | active
    from: { type: mongoose.Schema.Types.Mixed, default: null }, // CREATE: luôn null
    to: { type: mongoose.Schema.Types.Mixed, default: null },
  },
  { _id: false },
);

const packageHistorySchema = new mongoose.Schema(
  {
    packageId: { type: mongoose.Schema.Types.ObjectId, ref: 'ServicePackage', required: true },
    action: { type: String, enum: ['CREATE', 'UPDATE'], required: true },
    changedBy: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true }, // Admin thực hiện
    changes: { type: [changeSchema], default: [] },
  },
  { timestamps: { createdAt: true, updatedAt: false }, collection: 'package_histories' },
);

packageHistorySchema.index({ packageId: 1, createdAt: -1 });

module.exports = mongoose.model('PackageHistory', packageHistorySchema);
