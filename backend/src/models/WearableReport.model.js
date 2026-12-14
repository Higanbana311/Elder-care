// Collection wearable_reports — Admin báo nhân viên trực về vòng đang "Chờ kiểm tra" (PENDING_CHECK).
// Người nhận = NV theo dõi được Admin phân công cho NCT đó (Elder.assignedTo — FR-64), không tự chọn người khác.
// Nội dung: mã vòng, tên NCT, lần cuối có tín hiệu. OPEN đến khi nhân viên cập nhật vòng (PUT /wearable-checks/:id) → RESOLVED.
// Mỗi vòng tối đa 1 lần báo đang OPEN (không cho báo lại khi chưa xử lý xong — ràng buộc ở DB).
const mongoose = require('mongoose');
const { WEARABLE_REPORT_STATUS, WEARABLE_CHECK_RESULTS } = require('../utils/enums');

const { ObjectId } = mongoose.Schema.Types;

const wearableReportSchema = new mongoose.Schema(
  {
    wearableId: { type: ObjectId, ref: 'Wearable', required: true },
    elderId: { type: ObjectId, ref: 'Elder', required: true },
    monitorId: { type: ObjectId, ref: 'User', required: true }, // NV theo dõi phụ trách NCT lúc báo
    message: { type: String, required: true }, // "Vòng EC-0001 của Nguyễn Thị Hoa — lần cuối có tín hiệu 13/12/2026 10:30 ..."
    lastSeenAt: { type: Date }, // lần cuối vòng có tín hiệu (lúc báo)
    createdBy: { type: ObjectId, ref: 'User', required: true }, // Admin
    status: { type: String, enum: WEARABLE_REPORT_STATUS, default: 'OPEN' },
    resolvedAt: { type: Date },
    resolvedBy: { type: ObjectId, ref: 'User' }, // nhân viên cập nhật vòng
    resolution: { type: String, enum: WEARABLE_CHECK_RESULTS }, // vòng được cập nhật sang trạng thái nào
  },
  { timestamps: true, collection: 'wearable_reports' },
);

wearableReportSchema.index({ wearableId: 1 }, { name: 'wearableId_open_unique', unique: true, partialFilterExpression: { status: 'OPEN' } });
wearableReportSchema.index({ wearableId: 1, createdAt: -1 });
wearableReportSchema.index({ monitorId: 1, status: 1, createdAt: -1 });

module.exports = mongoose.model('WearableReport', wearableReportSchema);
