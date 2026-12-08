// Collection heart_rate_readings — time-series nhịp tim từ vòng tay (LLD §1.8). Tự xóa sau CFG-08 (TTL).
const mongoose = require('mongoose');
const C = require('../config/constants');

const readingSchema = new mongoose.Schema(
  {
    time: { type: Date, required: true }, // thời điểm đo thật (máy NCT gửi bù giữ nguyên)
    meta: { elderId: { type: mongoose.Schema.Types.ObjectId, required: true }, wearableId: mongoose.Schema.Types.ObjectId },
    bpm: { type: Number, required: true }, // chỉ lưu bản ghi đang đeo
    spo2: { type: Number, default: null }, // chỉ hiển thị "tham khảo", không vào phát hiện (D-56)
  },
  {
    collection: 'heart_rate_readings',
    versionKey: false,
    timeseries: { timeField: 'time', metaField: 'meta', granularity: 'seconds' },
    expireAfterSeconds: C.HR_KEEP_DAYS * 86400,
  },
);

readingSchema.index({ 'meta.elderId': 1, time: -1 });

module.exports = mongoose.model('HeartRateReading', readingSchema);
