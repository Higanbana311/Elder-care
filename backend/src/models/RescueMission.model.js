// Collection rescue_missions — nhiệm vụ cứu hộ giao cho NV hiện trường (LLD §1.14)
const mongoose = require('mongoose');
const { MISSION_STATUS } = require('../utils/enums');

const { ObjectId } = mongoose.Schema.Types;

const missionSchema = new mongoose.Schema(
  {
    incidentId: { type: ObjectId, ref: 'Incident', required: true },
    elderId: { type: ObjectId, ref: 'Elder', required: true },
    responderId: { type: ObjectId, ref: 'User', required: true }, // NV hiện trường
    assignedBy: { type: ObjectId, ref: 'User', required: true }, // NV theo dõi điều người
    status: { type: String, enum: MISSION_STATUS, default: 'ASSIGNED' },
    assignedAt: { type: Date, required: true },
    handlingAt: { type: Date },
    completedAt: { type: Date },
    cancelledAt: { type: Date },
    cancelledBy: { type: String, enum: ['MONITOR', 'FAMILY', 'ELDER'] },
    cancelReason: { type: String },
    note: { type: String }, // ghi chú khi hoàn tất
  },
  { timestamps: true, collection: 'rescue_missions' },
);

// Ràng buộc ở DB thay cho code (QT-07): 1 nhiệm vụ đang chạy / NV hiện trường và / sự cố
const running = { partialFilterExpression: { status: { $in: ['ASSIGNED', 'HANDLING'] } }, unique: true };
missionSchema.index({ responderId: 1 }, running);
missionSchema.index({ incidentId: 1 }, running);
missionSchema.index({ responderId: 1, createdAt: -1 }); // R01, R03
missionSchema.index({ incidentId: 1, assignedAt: 1 }); // nhiệm vụ của một sự cố (C07)

module.exports = mongoose.model('RescueMission', missionSchema);
