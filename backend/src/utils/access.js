// Quyền theo dữ liệu (QT-02, LLD §2.2). Service gọi ở đầu mỗi hàm có :id.
const mongoose = require('mongoose');
const Elder = require('../models/Elder.model');
const Incident = require('../models/Incident.model');
const { AppError } = require('./errors');

// Trả elder nếu user được xem / sửa, ngược lại throw NOT_FOUND / FORBIDDEN.
//   FAMILY : NCT do mình quản lý
//   MONITOR: NCT được giao cho mình hoặc chưa giao cho ai
//   ADMIN / RESPONDER bị chặn ở đây: Admin chỉ dùng /admin/* (không có dữ liệu sức khỏe — NFR-16; ngoại lệ duy nhất:
//   nhịp tim ở /admin/not-worn, notWorn.service tự kiểm quyền), NV hiện trường
//   chỉ thấy NCT qua nhiệm vụ của mình (#49 MissionDetail).
async function canAccessElder(user, elderId) {
  if (!mongoose.isValidObjectId(elderId)) throw new AppError('NOT_FOUND');
  const elder = await Elder.findOne({ _id: elderId, status: 'ACTIVE' });
  if (!elder) throw new AppError('NOT_FOUND');

  const me = user._id.toString();
  if (user.role === 'FAMILY' && elder.familyId.toString() === me) return elder;
  if (user.role === 'MONITOR' && (!elder.assignedTo || elder.assignedTo.toString() === me)) return elder;
  throw new AppError('FORBIDDEN');
}

// Trả { incident, elder } nếu user được xem sự cố (QT-02, LLD §2.2):
//   FAMILY : sự cố của NCT mình
//   MONITOR: người xử lý là mình hoặc chưa có, hoặc NCT đang giao cho mình (xem sự cố cũ — FR-45)
async function canAccessIncident(user, incidentId) {
  if (!mongoose.isValidObjectId(incidentId)) throw new AppError('NOT_FOUND');
  const incident = await Incident.findById(incidentId);
  if (!incident) throw new AppError('NOT_FOUND');
  const elder = await Elder.findById(incident.elderId);
  const me = user._id.toString();
  if (user.role === 'FAMILY' && elder.familyId.toString() === me) return { incident, elder };
  if (user.role === 'MONITOR') {
    const handler = incident.handledBy ? incident.handledBy.toString() : null;
    const assigned = elder.assignedTo ? elder.assignedTo.toString() : null;
    if (!handler || handler === me || assigned === me) return { incident, elder };
  }
  throw new AppError('FORBIDDEN');
}

module.exports = { canAccessElder, canAccessIncident };
