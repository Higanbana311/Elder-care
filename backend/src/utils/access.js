// Quyền theo dữ liệu (QT-02, LLD §2.2). Service gọi ở đầu mỗi hàm có :id.
const mongoose = require('mongoose');
const Elder = require('../models/Elder.model');
const { AppError } = require('./errors');

// Trả elder nếu user được xem / sửa, ngược lại throw NOT_FOUND / FORBIDDEN.
//   FAMILY : NCT do mình quản lý
//   MONITOR: NCT được giao cho mình hoặc chưa giao cho ai
// shortcut: ADMIN (health=false) và RESPONDER (nhiệm vụ đang chạy) chưa có — thêm khi làm nhóm admin / missions.
async function canAccessElder(user, elderId) {
  if (!mongoose.isValidObjectId(elderId)) throw new AppError('NOT_FOUND');
  const elder = await Elder.findOne({ _id: elderId, status: 'ACTIVE' });
  if (!elder) throw new AppError('NOT_FOUND');

  const me = user._id.toString();
  if (user.role === 'FAMILY' && elder.familyId.toString() === me) return elder;
  if (user.role === 'MONITOR' && (!elder.assignedTo || elder.assignedTo.toString() === me)) return elder;
  throw new AppError('FORBIDDEN');
}

module.exports = { canAccessElder };
