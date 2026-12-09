// Collection incidents — sự cố của NCT (LLD §1.12). Mỗi NCT tối đa 1 sự cố đang mở (chỉ mục unique bên dưới).
const mongoose = require('mongoose');
const { INCIDENT_SOURCES, INCIDENT_STATUS, INCIDENT_RESULTS, FAMILY_RESPONSES, EXTERNAL_UNITS } = require('../utils/enums');

const { ObjectId } = mongoose.Schema.Types;

const incidentSchema = new mongoose.Schema(
  {
    elderId: { type: ObjectId, ref: 'Elder', required: true },
    source: { type: String, enum: INCIDENT_SOURCES, required: true }, // nguồn đầu tiên
    // Mọi phát hiện gộp vào sự cố này (QT-05)
    sources: {
      type: [{ _id: false, source: { type: String, enum: INCIDENT_SOURCES }, at: Date, cameraId: ObjectId, confidence: Number }],
      default: [],
    },
    status: { type: String, enum: INCIDENT_STATUS, default: 'NEW' },
    result: { type: String, enum: INCIDENT_RESULTS }, // có khi CLOSED
    familyResponse: { type: String, enum: FAMILY_RESPONSES }, // trống = người thân chưa trả lời (QT-17)
    familyRespondedAt: { type: Date },
    handledBy: { type: ObjectId, ref: 'User' }, // NV theo dõi xử lý (QT-06); trống = chưa phân công
    location: { type: { _id: false, lat: Number, lng: Number, accuracyM: Number, at: Date }, default: null }, // SOS / ngã vòng tay
    heartRateSeries: { type: [{ _id: false, bpm: Number, time: Date }], default: [] },
    externalCall: { type: { _id: false, unit: { type: String, enum: EXTERNAL_UNITS }, unitName: String, vehicleInfo: String, note: String }, default: null },
    note: { type: String }, // ghi chú nội bộ, người thân không thấy
    // Lịch sử thao tác: CREATED, MERGED, STARTED, REASSIGNED, EXTERNAL_CALL, CLOSED…
    timeline: {
      type: [{ _id: false, at: Date, actorId: { type: ObjectId, ref: 'User' }, action: String, detail: String }],
      default: [],
    },
    startedAt: { type: Date },
    closedAt: { type: Date },
  },
  { timestamps: true },
);

// Một sự cố mở / NCT: hai phát hiện đến cùng lúc thì lần tạo thứ hai lỗi 11000 → service chuyển sang gộp (LLD §4.2)
incidentSchema.index({ elderId: 1 }, { unique: true, partialFilterExpression: { status: { $in: ['NEW', 'IN_PROGRESS'] } } });
incidentSchema.index({ handledBy: 1, status: 1 });
incidentSchema.index({ elderId: 1, createdAt: -1 });
incidentSchema.index({ status: 1, createdAt: -1 });

module.exports = mongoose.model('Incident', incidentSchema);
