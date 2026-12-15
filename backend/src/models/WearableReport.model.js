// Collection wearable_reports — Admin báo nhân viên trực về vòng đang "Chờ kiểm tra" (PENDING_CHECK), rồi NV theo dõi xử lý.
// Người nhận = NV theo dõi được Admin phân công cho NCT đó (Elder.assignedTo — FR-64), không tự chọn người khác.
// Nội dung: mã vòng, tên NCT, lần cuối có tín hiệu.
// Trạng thái: OPEN (Admin vừa báo) → ACCEPTED (NV theo dõi tiếp nhận) → DISPATCHED (điều NV hiện trường; đổi người / huỷ
// điều → về ACCEPTED) → RESOLVED (nhân viên cập nhật vòng qua PUT /wearable-checks/:id, hoặc vòng bị gỡ khỏi NCT).
// Mỗi vòng tối đa 1 lần báo chưa xong (OPEN | ACCEPTED | DISPATCHED) — ràng buộc ở DB.
// Điều NV hiện trường KHÔNG chuyển họ sang Bận: việc kiểm tra vòng không khẩn, họ vẫn nhận được nhiệm vụ cứu hộ.
const mongoose = require('mongoose');
const { WEARABLE_REPORT_STATUS, WEARABLE_REPORT_ACTIVE, WEARABLE_CHECK_RESULTS } = require('../utils/enums');

const { ObjectId } = mongoose.Schema.Types;

const wearableReportSchema = new mongoose.Schema(
  {
    wearableId: { type: ObjectId, ref: 'Wearable', required: true },
    elderId: { type: ObjectId, ref: 'Elder', required: true },
    monitorId: { type: ObjectId, ref: 'User', required: true }, // NV theo dõi phụ trách NCT lúc báo (đổi khi người khác tiếp nhận)
    message: { type: String, required: true }, // "Vòng EC-0001 của Nguyễn Thị Hoa — lần cuối có tín hiệu 13/12/2026 10:30 ..."
    lastSeenAt: { type: Date }, // lần cuối vòng có tín hiệu (lúc báo)
    createdBy: { type: ObjectId, ref: 'User', required: true }, // Admin
    status: { type: String, enum: WEARABLE_REPORT_STATUS, default: 'OPEN' },
    acceptedAt: { type: Date }, // NV theo dõi tiếp nhận
    responderId: { type: ObjectId, ref: 'User' }, // NV hiện trường đang được điều (chỉ khi DISPATCHED)
    dispatchedAt: { type: Date },
    dispatchedBy: { type: ObjectId, ref: 'User' },
    resolvedAt: { type: Date },
    resolvedBy: { type: ObjectId, ref: 'User' }, // nhân viên cập nhật vòng (trống = vòng bị gỡ khỏi NCT)
    resolution: { type: String, enum: WEARABLE_CHECK_RESULTS }, // vòng được cập nhật sang trạng thái nào
    reason: { type: String }, // lý do lúc cập nhật vòng (bản sao từ lịch sử vòng) — tab "Đã xử lý"
    note: { type: String }, // ghi chú lúc cập nhật vòng
  },
  { timestamps: true, collection: 'wearable_reports' },
);

wearableReportSchema.index(
  { wearableId: 1 },
  { name: 'wearableId_active_unique', unique: true, partialFilterExpression: { status: { $in: WEARABLE_REPORT_ACTIVE } } },
);
wearableReportSchema.index({ wearableId: 1, createdAt: -1 });
wearableReportSchema.index({ monitorId: 1, status: 1, createdAt: -1 });
wearableReportSchema.index({ responderId: 1, status: 1 });
wearableReportSchema.index({ status: 1, resolvedAt: -1 }); // tab "Đã xử lý" (GET /wearable-checks/history)

module.exports = mongoose.model('WearableReport', wearableReportSchema);
