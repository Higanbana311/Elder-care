// Collection media — ảnh / clip bằng chứng của sự cố camera (LLD §1.13). Tệp trên Cloudinary (authenticated).
const mongoose = require('mongoose');
const { MEDIA_TYPES, MEDIA_STATUS, MEDIA_SOURCES } = require('../utils/enums');

const mediaSchema = new mongoose.Schema(
  {
    incidentId: { type: mongoose.Schema.Types.ObjectId, ref: 'Incident', required: true },
    elderId: { type: mongoose.Schema.Types.ObjectId, ref: 'Elder', required: true },
    type: { type: String, enum: MEDIA_TYPES, required: true },
    status: { type: String, enum: MEDIA_STATUS, default: 'UPLOADING' }, // tải nền, xong → READY, lỗi 3 lần → FAILED
    source: { type: String, enum: MEDIA_SOURCES, default: 'CAMERA' },
    // Có khi READY — đủ để ký URL (utils/media.js signedUrl)
    publicId: { type: String },
    resourceType: { type: String },
    format: { type: String },
    capturedAt: { type: Date, required: true },
  },
  { timestamps: true, collection: 'media' },
);

mediaSchema.index({ incidentId: 1 });

module.exports = mongoose.model('Media', mediaSchema);
