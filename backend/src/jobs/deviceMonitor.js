// Việc định kỳ duy nhất (LLD §4.8, FR-33, QT-10): mỗi 60 giây tìm vòng tay / máy NCT vừa quá CFG-05 không gửi gì
// → báo DEVICE_OFFLINE tới người thân MỘT lần; khi thiết bị gửi lại, nơi nhận dữ liệu đặt offlineNotified = false.
// Camera không qua đây: dịch vụ AI báo đổi trạng thái thì cameras.setStatus báo ngay.
const C = require('../config/constants');
const Wearable = require('../models/Wearable.model');
const Elder = require('../models/Elder.model');
const notifications = require('../services/notifications.service');

async function checkOnce() {
  const cutoff = new Date(Date.now() - C.OFFLINE_AFTER_MINUTES * 60000);

  // Đánh dấu trước rồi mới báo: hai lần chạy chồng nhau cũng chỉ báo 1 lần
  const bands = await Wearable.find({ status: 'ASSIGNED', lastSeenAt: { $lt: cutoff }, offlineNotified: { $ne: true } });
  for (const b of bands) {
    const r = await Wearable.updateOne({ _id: b._id, offlineNotified: { $ne: true } }, { offlineNotified: true });
    if (r.modifiedCount) await notifications.notify(await notifications.familyOf(b.elderId), 'DEVICE_OFFLINE', b.elderId, { elderId: b.elderId, device: 'Vòng tay' });
  }

  const elders = await Elder.find({ status: 'ACTIVE', 'device.lastSeenAt': { $lt: cutoff }, 'device.offlineNotified': { $ne: true } });
  for (const e of elders) {
    const r = await Elder.updateOne({ _id: e._id, 'device.offlineNotified': { $ne: true } }, { 'device.offlineNotified': true });
    if (r.modifiedCount) await notifications.notify([e.familyId], 'DEVICE_OFFLINE', e._id, { elderId: e._id, device: 'Điện thoại' });
  }
}

function start() {
  setInterval(() => checkOnce().catch((err) => console.error('deviceMonitor lỗi:', err.message)), 60000);
}

module.exports = { checkOnce, start };
