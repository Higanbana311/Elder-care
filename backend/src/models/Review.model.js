// Collection reviews — người thân đánh giá nhân viên hiện trường sau một sự cố đã cứu hộ xong (F33, R05, C19)
const mongoose = require('mongoose');

const { ObjectId } = mongoose.Schema.Types;

const reviewSchema = new mongoose.Schema(
  {
    incidentId: { type: ObjectId, ref: 'Incident', required: true },
    missionId: { type: ObjectId, ref: 'RescueMission', required: true }, // nhiệm vụ COMPLETED của sự cố
    elderId: { type: ObjectId, ref: 'Elder', required: true },
    familyId: { type: ObjectId, ref: 'User', required: true }, // người thân đã chấm
    responderId: { type: ObjectId, ref: 'User', required: true }, // nhân viên hiện trường được chấm
    rating: { type: Number, required: true, min: 1, max: 5 }, // số sao, số nguyên
    comment: { type: String, maxlength: 500 }, // không bắt buộc
  },
  { timestamps: true, collection: 'reviews' },
);

reviewSchema.index({ incidentId: 1 }, { unique: true }); // mỗi sự cố 1 đánh giá: tạo lần hai → lỗi 11000
reviewSchema.index({ responderId: 1, createdAt: -1 }); // R05, C19

module.exports = mongoose.model('Review', reviewSchema);
