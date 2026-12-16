// Collection cameras — camera đặt tại nhà NCT (LLD §1.6). Hai loại:
//   RTSP: camera IP cùng mạng với máy chủ, lấy hình bằng rtspUrl
//   IMOU: camera Wi-Fi Imou ở bất kỳ mạng nào, lấy hình qua cloud Imou theo serial (imou.service)
const mongoose = require('mongoose');
const { CAMERA_STATUS, CAMERA_APPROVAL } = require('../utils/enums');

const cameraSchema = new mongoose.Schema(
  {
    elderId: { type: mongoose.Schema.Types.ObjectId, ref: 'Elder', required: true },
    provider: { type: String, enum: ['RTSP', 'IMOU'], default: 'RTSP' },
    serial: { type: String }, // số serial in trên camera, viết hoa — mã quản lí, không trùng toàn hệ thống. Camera cũ có thể chưa có
    name: { type: String, required: true }, // 2–50, không trùng trong cùng NCT (kiểm ở service)
    roomLocation: { type: String, required: true }, // vd "Phòng khách"
    rtspUrl: { type: String }, // chỉ loại RTSP (bắt buộc, kiểm ở service); đã mã hóa AES (có tài khoản camera) — không bao giờ trả ra API
    enabled: { type: Boolean, default: true }, // bật giám sát; tắt thì AI không phân tích
    status: { type: String, enum: CAMERA_STATUS, default: 'OFFLINE' }, // do dịch vụ AI báo (FR-33)
    statusChangedAt: { type: Date },
    // Admin duyệt camera người thân thêm (C12 → Camera). Chưa duyệt / bị từ chối: không khai MediaMTX, AI không phân tích,
    // không xem trực tiếp. Không có trường (camera trước khi có bước duyệt) = đã duyệt.
    approval: { type: String, enum: CAMERA_APPROVAL },
    rejectReason: { type: String }, // lý do từ chối, người thân thấy ở F10
    reviewedAt: { type: Date },
    reviewedBy: { type: mongoose.Schema.Types.ObjectId, ref: 'User' },
    lastSeenAt: { type: Date },
  },
  { timestamps: true },
);

cameraSchema.index({ elderId: 1 });
cameraSchema.index({ serial: 1 }, { unique: true, sparse: true });

module.exports = mongoose.model('Camera', cameraSchema);
