// Collection wearable_events — lịch sử trạng thái một vòng tay (C12 → Chi tiết): mỗi lần đổi trạng thái 1 dòng — từ, sang,
// lý do, ghi chú, ai làm (by trống = hệ thống), lúc nào. Chỉ thêm, không sửa / xóa.
const mongoose = require('mongoose');
const { WEARABLE_STATUS, WEARABLE_EVENTS } = require('../utils/enums');

const wearableEventSchema = new mongoose.Schema(
  {
    wearableId: { type: mongoose.Schema.Types.ObjectId, ref: 'Wearable', required: true },
    action: { type: String, enum: WEARABLE_EVENTS, required: true },
    fromStatus: { type: String, enum: [...WEARABLE_STATUS, 'RETIRED'] }, // CREATE: không có; RETIRED: dòng chuyển đổi dữ liệu cũ
    toStatus: { type: String, enum: WEARABLE_STATUS, required: true },
    elderId: { type: mongoose.Schema.Types.ObjectId, ref: 'Elder' }, // NCT đang đeo lúc xảy ra (để biết hỏng / mất ở nhà ai)
    reason: { type: String }, // lý do đổi trạng thái (bắt buộc khi nhân viên cập nhật sau kiểm tra; hệ thống tự ghi)
    note: { type: String }, // ghi chú thêm
    by: { type: mongoose.Schema.Types.ObjectId, ref: 'User' }, // không có = hệ thống (job chờ kiểm tra, gỡ khi xóa NCT)
  },
  { timestamps: { createdAt: true, updatedAt: false }, collection: 'wearable_events' },
);

wearableEventSchema.index({ wearableId: 1, createdAt: -1 });

module.exports = mongoose.model('WearableEvent', wearableEventSchema);
