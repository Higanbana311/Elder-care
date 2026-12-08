// Thông báo (FR-55, SRS §3.4, api-spec §5): lưu bản ghi + push FCM. api-spec #40, #41.
// Service khác gọi notify() / notifyDevice() SAU khi dữ liệu đã lưu; lỗi ở đây chỉ ghi log, không làm hỏng thao tác chính.
const mongoose = require('mongoose');
const Notification = require('../models/Notification.model');
const User = require('../models/User.model');
const Elder = require('../models/Elder.model');
const { AppError } = require('../utils/errors');
const check = require('../utils/validators');
const push = require('../utils/push');

// Câu chung theo loại (api-spec §5) — không tên, không chỉ số sức khỏe
const BODIES = {
  INCIDENT_NEW: 'Có sự cố cần bạn xác nhận. Mở ứng dụng để xem.',
  INCIDENT_DISPATCHED: 'Nhân viên hỗ trợ đang đến.',
  INCIDENT_CLOSED: 'Sự cố đã được xử lý xong.',
  SOS_NO_PLAN: 'Người thân của bạn vừa bấm SOS.',
  MISSION_ASSIGNED: 'Bạn có nhiệm vụ cứu hộ mới.',
  MISSION_CANCELLED: 'Nhiệm vụ đã bị hủy.',
  SUBSCRIPTION_ACTIVE: 'Gói dịch vụ đã được kích hoạt.',
  DEVICE_OFFLINE: 'Một thiết bị đã mất kết nối.',
  WEARABLE_LOW_BATTERY: 'Vòng tay sắp hết pin.',
};

const toNotification = (n) => ({
  id: n.id,
  type: n.type,
  refId: n.refId.toString(),
  title: n.title,
  content: n.content,
  readAt: n.readAt || null,
  createdAt: n.createdAt,
});

// ---------- Dùng chung ----------

// Gửi cho tài khoản (người thân / NV hiện trường): lưu bản ghi rồi push tới mọi máy của họ; token hỏng thì xóa
async function notify(userIds, type, refId) {
  try {
    const body = BODIES[type];
    await Notification.insertMany(userIds.map((userId) => ({ userId, type, refId, title: 'ElderCare', content: body })));
    const users = await User.find({ _id: { $in: userIds }, status: 'ACTIVE' });
    const bad = await push.send(users.flatMap((u) => u.fcmTokens), { type, id: refId, body });
    if (bad.length) await User.updateMany({ _id: { $in: userIds } }, { $pull: { fcmTokens: { $in: bad } } });
  } catch (err) {
    console.error('Gửi thông báo lỗi', type, err.message);
  }
}

// Gửi cho máy NCT (chỉ push, không lưu): INCIDENT_DISPATCHED → E04 "Người hỗ trợ đang đến", INCIDENT_CLOSED → về E03
async function notifyDevice(elderId, type, refId) {
  try {
    const elder = await Elder.findById(elderId);
    const token = elder && elder.device && elder.device.fcmToken;
    if (!token) return;
    const bad = await push.send([token], { type, id: refId, body: BODIES[type] });
    if (bad.length) await Elder.updateOne({ _id: elderId }, { $unset: { 'device.fcmToken': 1 } });
  } catch (err) {
    console.error('Gửi push máy NCT lỗi', type, err.message);
  }
}

// Người thân của NCT (để gọi notify)
async function familyOf(elderId) {
  const elder = await Elder.findById(elderId);
  return elder ? [elder.familyId] : [];
}

// ---------- API ----------

// #40 GET /notifications [P] — mới nhất trước, kèm unreadCount
async function list(user, query = {}) {
  if (!['FAMILY', 'RESPONDER'].includes(user.role)) throw new AppError('FORBIDDEN');
  const { page, size, skip } = check.readPage(query);
  const [items, total, unreadCount] = await Promise.all([
    Notification.find({ userId: user._id }).sort({ createdAt: -1 }).skip(skip).limit(size),
    Notification.countDocuments({ userId: user._id }),
    Notification.countDocuments({ userId: user._id, readAt: null }),
  ]);
  return { items: items.map(toNotification), page, size, total, unreadCount };
}

// #41 PUT /notifications/:id/read — id = "all" đánh dấu tất cả
async function markRead(user, id) {
  const filter = { userId: user._id, readAt: null };
  if (id !== 'all') {
    if (!mongoose.isValidObjectId(id)) throw new AppError('NOT_FOUND');
    filter._id = id;
  }
  await Notification.updateMany(filter, { readAt: new Date() });
}

module.exports = { notify, notifyDevice, familyOf, list, markRead };
