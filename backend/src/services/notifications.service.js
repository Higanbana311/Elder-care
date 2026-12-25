// Thông báo (FR-55, SRS §3.4, api-spec §5): lưu bản ghi + push FCM. api-spec #40, #41.
// Service khác gọi notify() / notifyDevice() SAU khi dữ liệu đã lưu; lỗi ở đây chỉ ghi log, không làm hỏng thao tác chính.
const mongoose = require('mongoose');
const Notification = require('../models/Notification.model');
const User = require('../models/User.model');
const Elder = require('../models/Elder.model');
const { AppError } = require('../utils/errors');
const { NOTIFICATION_GROUPS } = require('../utils/enums');
const check = require('../utils/validators');
const push = require('../utils/push');

// Vai trò có màn cài đặt thông báo F22 (Phần 1, #112, #113)
const SETTINGS_ROLES = ['FAMILY', 'RESPONDER'];

// Nhóm (khóa của NOTIFICATION_GROUPS) chứa loại thông báo này; không thuộc nhóm nào → null (luôn gửi push)
function groupOf(type) {
  const found = Object.entries(NOTIFICATION_GROUPS).find(([, g]) => g.types.includes(type));
  return found ? found[0] : null;
}

// Các nhóm của một vai trò, kèm đang bật hay tắt với người này → { groups: [{ key, label, enabled }] }
function settingsOf(user) {
  const groups = Object.entries(NOTIFICATION_GROUPS)
    .filter(([, g]) => g.role === user.role)
    .map(([key, g]) => ({ key, label: g.label, enabled: !user.mutedNotifications.includes(key) }));
  return { groups };
}

// Câu push theo loại (api-spec §5) — hiện trên màn khóa, đi qua máy chủ Google: không tên, không chỉ số sức khỏe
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
  WEARABLE_CHANGED: 'Vòng tay vừa được cập nhật.', // chỉ gửi máy NCT: E03 hỏi lại server để nối / ngắt vòng ngay
  WEARABLE_CHECK_ASSIGNED: 'Bạn có vòng tay cần kiểm tra.',
  WEARABLE_CHECK_CANCELLED: 'Việc kiểm tra vòng tay đã được huỷ.',
  WEARABLE_CHECK_DONE: 'Vòng tay đã được kiểm tra.',
  CAMERA_APPROVED: 'Camera đã được duyệt.',
  CAMERA_REJECTED: 'Camera chưa được duyệt.',
  MEDICATION_DUE: 'Đến giờ uống thuốc.', // chỉ gửi máy NCT: mở E05
  MEDICATION_MISSED: 'Có liều thuốc chưa được uống.',
  SUPPORT_REPLIED: 'Trung tâm vừa trả lời yêu cầu của bạn.',
  SUPPORT_CLOSED: 'Yêu cầu hỗ trợ đã được đóng.',
  REVIEW_RECEIVED: 'Bạn vừa nhận được một đánh giá mới.',
};

// Kết quả kiểm tra vòng tay (WEARABLE_CHECK_DONE) — câu cho người thân
const CHECK_RESULT_TEXT = {
  ASSIGNED: 'đã được khắc phục, hoạt động lại bình thường',
  BROKEN: 'bị hỏng, trung tâm sẽ thu hồi và thay vòng khác',
  LOST: 'được ghi nhận là bị mất, trung tâm sẽ liên hệ để thay vòng khác',
};

// Câu lưu trong danh sách thông báo (F20 — phải đăng nhập mới xem): ghi rõ NCT nào, thiết bị nào.
// d = { name: tên NCT, device: 'Vòng tay' | 'Điện thoại' | 'Camera "…"', battery, medicine: tên thuốc }
const CONTENTS = {
  INCIDENT_NEW: (d) => `Có sự cố với ${d.name}. Mở để xem và xác nhận.`,
  INCIDENT_DISPATCHED: (d) => `Nhân viên hỗ trợ đang đến chỗ ${d.name}.`,
  INCIDENT_CLOSED: (d) => `Sự cố của ${d.name} đã được xử lý xong.`,
  SOS_NO_PLAN: (d) => `${d.name} vừa bấm SOS. Chưa có gói dịch vụ nên trung tâm không nhận được, hãy liên lạc ngay.`,
  MISSION_ASSIGNED: (d) => `Nhiệm vụ cứu hộ mới: ${d.name}.`,
  MISSION_CANCELLED: (d) => `Nhiệm vụ cứu hộ cho ${d.name} đã bị hủy.`,
  SUBSCRIPTION_ACTIVE: (d) => `Gói dịch vụ của ${d.name} đã được kích hoạt.`,
  DEVICE_OFFLINE: (d) => `${d.device} của ${d.name} đã mất kết nối.`,
  WEARABLE_LOW_BATTERY: (d) => `Vòng tay của ${d.name} sắp hết pin (còn ${d.battery}%).`,
  WEARABLE_CHECK_ASSIGNED: (d) => `Kiểm tra ${d.device || 'vòng tay'} của ${d.name}.`,
  WEARABLE_CHECK_CANCELLED: (d) => `Việc kiểm tra vòng tay của ${d.name} đã huỷ hoặc đã được xử lý.`,
  WEARABLE_CHECK_DONE: (d) => `Vòng tay của ${d.name} ${CHECK_RESULT_TEXT[d.result] || 'đã được kiểm tra'}.`,
  CAMERA_APPROVED: (d) => `Camera "${d.device}" của ${d.name} đã được duyệt, bắt đầu giám sát.`,
  CAMERA_REJECTED: (d) => `Camera "${d.device}" của ${d.name} bị từ chối: ${d.reason}`,
  MEDICATION_MISSED: (d) => `${d.name} chưa uống: ${d.medicine}.`,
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

// Gửi cho tài khoản (người thân / NV hiện trường): lưu bản ghi rồi push tới mọi máy của họ; token hỏng thì xóa.
// about = { elderId, device?, battery? } → câu lưu trong app có tên NCT (CONTENTS); push vẫn dùng câu chung (BODIES).
async function notify(userIds, type, refId, about = null) {
  try {
    const body = BODIES[type];
    const elder = about && (await Elder.findById(about.elderId));
    const content = elder ? CONTENTS[type]({ ...about, name: elder.fullName }) : body;
    await Notification.insertMany(userIds.map((userId) => ({ userId, type, refId, title: 'ElderCare', content })));
    // Phần 1 (F22): bỏ push với người đã tắt nhóm của loại này. Bản ghi ở trên vẫn lưu → vẫn thấy ở F20.
    // Loại không thuộc nhóm nào (sự cố, SOS, nhiệm vụ…) → group = null → luôn gửi.
    const group = groupOf(type);
    const filter = { _id: { $in: userIds }, status: 'ACTIVE' };
    if (group) filter.mutedNotifications = { $ne: group };
    const users = await User.find(filter);
    const bad = await push.send(users.flatMap((u) => u.fcmTokens), { type, id: refId, body });
    if (bad.length) await User.updateMany({ _id: { $in: userIds } }, { $pull: { fcmTokens: { $in: bad } } });
  } catch (err) {
    console.error('Gửi thông báo lỗi', type, err.message);
  }
}

// Gửi cho máy NCT (chỉ push, không lưu): INCIDENT_DISPATCHED → E04 "Người hỗ trợ đang đến", INCIDENT_CLOSED → về E03,
// WEARABLE_CHANGED → E03 nối vòng mới ghép / ngắt vòng vừa gỡ ngay, không chờ lượt hỏi 60 giây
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

// ---------- Phần 1: cài đặt thông báo (F22) ----------

// #112 GET /me/notification-settings → { groups: [{ key, label, enabled }] }, chỉ nhóm của vai trò mình
async function getSettings(user) {
  if (!SETTINGS_ROLES.includes(user.role)) throw new AppError('FORBIDDEN');
  return settingsOf(user);
}

// #113 PUT /me/notification-settings { muted: ['DEVICE'] } → như #112. muted = danh sách nhóm TẮT (gửi [] = bật hết).
// Chỉ nhận nhóm của vai trò mình. Sự cố, SOS, nhiệm vụ không thuộc nhóm nào nên không tắt được.
async function updateSettings(user, { muted } = {}) {
  if (!SETTINGS_ROLES.includes(user.role)) throw new AppError('FORBIDDEN');
  const allowed = Object.keys(NOTIFICATION_GROUPS).filter((key) => NOTIFICATION_GROUPS[key].role === user.role);
  check.throwIfInvalid({ muted: Array.isArray(muted) ? check.listOf(muted, allowed) : 'Danh sách nhóm tắt không hợp lệ' });
  user.mutedNotifications = muted;
  await user.save();
  return settingsOf(user);
}

module.exports = { notify, notifyDevice, familyOf, list, markRead, getSettings, updateSettings };
