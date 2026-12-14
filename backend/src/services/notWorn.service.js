// CMS Admin — Thiết bị → Vòng tay → Đang dùng: mọi NCT đang dùng vòng (đang đeo / đang tháo / chưa có dữ liệu)
// và theo dõi NCT không đeo vòng. Chỉ Admin (NV theo dõi / NV hiện trường không có phần này).
// Máy NCT gửi worn=false → heartRate.ingest ghi mốc wearables.notWornSince. Quá NOT_WORN_ALERT_HOURS:
//   - hệ thống TỰ cảnh báo Admin trên CMS: socket 'wearable.notWorn' → thông báo nổi + dòng tô đỏ;
//   - vẫn chưa đeo thì cứ mỗi NOT_WORN_ALERT_HOURS cảnh báo lại (notWornAlertedAt = lần gần nhất, notWornAlertCount = số lần);
//   - không gửi gì cho người thân / máy NCT; không có bước ghi liên lạc thủ công (chủ dự án chốt 2026-12-14).
// NCT đeo lại → mốc + số lần cảnh báo bị xóa, dòng về "Đang đeo".
// Bảng gồm cả vòng "Chờ kiểm tra" (vẫn gắn NCT); xử lý vòng (báo nhân viên trực, hỏng / mất) ở tab Kho vòng tay.
// Mở rộng dòng có biểu đồ nhịp tim 24 giờ (đang tháo: trước lúc tháo; còn lại: tới lần cuối có dữ liệu) — không có cột lần đo cuối.
// Chủ dự án chốt 2026-12-13: Admin cũng xem nhịp tim ở trang này — ngoại lệ của NFR-16 ("Admin không xem dữ liệu sức khỏe").
const mongoose = require('mongoose');
const C = require('../config/constants');
const Elder = require('../models/Elder.model');
const User = require('../models/User.model');
const Profile = require('../models/Profile.model');
const Wearable = require('../models/Wearable.model');
const WearableEvent = require('../models/WearableEvent.model');
const { AppError } = require('../utils/errors');
const { WEARABLE_ATTACHED } = require('../utils/enums');
const check = require('../utils/validators');
const wearablesService = require('./wearables.service');
const heartRateService = require('./heartRate.service');
const billingService = require('./billing.service');

const ALERT_MS = C.NOT_WORN_ALERT_HOURS * 3600e3;

// GET /admin/not-worn → { alertHours, overdueCount, items } — mọi NCT đang có vòng gán.
// Mỗi dòng: elder (tên, tuổi, giới tính, SĐT, địa chỉ, gói đang chạy, máy NCT), family (tên, SĐT),
// wearable (+ model, pairedAt = lần người thân ghép gần nhất theo wearable_events, null nếu ghép trước khi có nhật ký), wear (WORN | NOT_WORN | UNKNOWN = chưa có dữ liệu),
// notWornSince (null khi đang đeo / không rõ), notWornHours, overdue (tháo quá ngưỡng),
// alertedAt / alertCount (hệ thống đã tự cảnh báo lúc nào, mấy lần), monitor (NV phụ trách, null = chưa phân công).
// Trả thêm pendingCheckCount (vòng chờ kiểm tra), badge = tháo quá ngưỡng + chờ kiểm tra (số đỏ ở mục Thiết bị).
// Xếp: tháo quá ngưỡng → đang tháo (lâu trước) → còn lại theo tên.
async function list(user) {
  if (user.role !== 'ADMIN') throw new AppError('FORBIDDEN');
  const elders = await Elder.find({ status: 'ACTIVE' });
  const bands = await Wearable.find({ status: { $in: WEARABLE_ATTACHED }, elderId: { $in: elders.map((e) => e._id) } });
  const elderOf = new Map(elders.map((e) => [e.id, e]));
  const familyIds = [...new Set(bands.map((b) => elderOf.get(b.elderId.toString()).familyId.toString()))];
  const monitorIds = bands.map((b) => elderOf.get(b.elderId.toString()).assignedTo).filter(Boolean).map(String);
  const people = [...familyIds, ...monitorIds];
  const [families, profiles] = await Promise.all([User.find({ _id: { $in: familyIds } }), Profile.find({ userId: { $in: people } })]);
  const phoneOf = new Map(families.map((u) => [u.id, u.phone]));
  const names = new Map(profiles.map((p) => [p.userId.toString(), p.fullName]));

  const plans = new Map(await Promise.all(bands.map(async (b) => [b.elderId.toString(), await billingService.activePlan(b.elderId)])));
  const pairs = await WearableEvent.aggregate([
    { $match: { wearableId: { $in: bands.map((b) => b._id) }, action: 'PAIR' } },
    { $group: { _id: '$wearableId', at: { $max: '$createdAt' } } },
  ]);
  const pairedAt = new Map(pairs.map((x) => [x._id.toString(), x.at]));
  const now = Date.now();
  const items = bands.map((b) => {
    const e = elderOf.get(b.elderId.toString());
    const famId = e.familyId.toString();
    const since = b.notWornSince || null;
    return {
      elder: {
        id: e.id,
        fullName: e.fullName,
        age: check.ageFromDob(e.dob),
        gender: e.gender || null,
        phone: e.phone || null,
        address: e.address,
        assigned: !!e.assignedTo,
        plan: plans.get(e.id) || null,
        // Máy NCT (điện thoại đã quét QR, nhận BLE từ vòng rồi gửi lên): null = chưa gắn
        device: e.device
          ? {
              pairedAt: e.device.pairedAt || null,
              lastSeenAt: e.device.lastSeenAt || null,
              state: e.device.lastSeenAt && e.device.lastSeenAt.getTime() > Date.now() - C.OFFLINE_AFTER_MINUTES * 60000 ? 'ONLINE' : 'OFFLINE',
            }
          : null,
      },
      family: { fullName: names.get(famId) || null, phone: phoneOf.get(famId) || null },
      monitor: e.assignedTo ? { id: e.assignedTo.toString(), fullName: names.get(e.assignedTo.toString()) || null } : null,
      wearable: { ...wearablesService.toWearable(b), pairedAt: pairedAt.get(b.id) || null },
      // worn=false mà chưa có mốc (vòng báo tháo trước khi có tính năng này) → vẫn là đang tháo, không rõ từ lúc nào
      wear: since || b.worn === false ? 'NOT_WORN' : b.worn === true ? 'WORN' : 'UNKNOWN',
      notWornSince: since,
      notWornHours: since ? Math.floor((now - since.getTime()) / 3600e3) : null,
      overdue: !!since && now - since.getTime() >= ALERT_MS,
      alertedAt: since ? b.notWornAlertedAt || null : null,
      alertCount: since ? b.notWornAlertCount || 0 : 0,
    };
  });
  const rank = { NOT_WORN: 0, UNKNOWN: 1, WORN: 2 };
  items.sort(
    (a, b) =>
      b.overdue - a.overdue ||
      (b.wearable.status === 'PENDING_CHECK') - (a.wearable.status === 'PENDING_CHECK') ||
      rank[a.wear] - rank[b.wear] ||
      (a.notWornSince && b.notWornSince ? new Date(a.notWornSince) - new Date(b.notWornSince) : 0) ||
      a.elder.fullName.localeCompare(b.elder.fullName, 'vi'),
  );
  const overdueCount = items.filter((i) => i.overdue).length;
  const pendingCheckCount = items.filter((i) => i.wearable.status === 'PENDING_CHECK').length;
  // Số đỏ ở mục Thiết bị: tháo quá ngưỡng + chờ kiểm tra
  return { alertHours: C.NOT_WORN_ALERT_HOURS, pendingCheckHours: C.PENDING_CHECK_AFTER_HOURS, overdueCount, pendingCheckCount, badge: overdueCount + pendingCheckCount, items };
}

// GET /admin/not-worn/:elderId/heart-rate
//   → { points, outOfRangeCount, low, high, from, to, beforeRemoval } — biểu đồ 24 giờ kết thúc ở: lúc tháo vòng (đang tháo,
//   beforeRemoval = true), lần cuối vòng gửi dữ liệu (mất kết nối), hoặc bây giờ. NCT chưa có vòng → VALIDATION_ERROR.
async function heartRate(user, elderId) {
  if (user.role !== 'ADMIN') throw new AppError('FORBIDDEN');
  if (!mongoose.isValidObjectId(elderId)) throw new AppError('NOT_FOUND');
  const elder = await Elder.findOne({ _id: elderId, status: 'ACTIVE' });
  if (!elder) throw new AppError('NOT_FOUND');
  const band = await wearablesService.assignedOf(elder._id);
  if (!band) throw new AppError('VALIDATION_ERROR', { details: [{ field: 'elderId', message: 'NCT chưa có vòng' }] });
  const to = band.notWornSince || band.lastSeenAt || new Date();
  return {
    ...(await heartRateService.seriesOf(elder._id, '24h', to)),
    from: new Date(to.getTime() - 86400e3),
    to,
    beforeRemoval: !!band.notWornSince,
  };
}

// deviceMonitor gọi mỗi 60 s: vòng tháo quá ngưỡng mà chưa cảnh báo, hoặc lần cảnh báo gần nhất đã quá ngưỡng (vẫn chưa đeo)
// → đánh dấu (lúc này, +1 lần) rồi trả danh sách để báo Admin trên CMS. Cập nhật có điều kiện: hai lần chạy chồng nhau chỉ báo 1 lần.
async function dueAlerts() {
  const cutoff = new Date(Date.now() - ALERT_MS);
  const due = { $or: [{ notWornAlertedAt: { $exists: false } }, { notWornAlertedAt: { $lte: cutoff } }] };
  const bands = await Wearable.find({ status: 'ASSIGNED', notWornSince: { $lte: cutoff }, ...due });
  const out = [];
  for (const b of bands) {
    const r = await Wearable.updateOne({ _id: b._id, ...due }, { $set: { notWornAlertedAt: new Date() }, $inc: { notWornAlertCount: 1 } });
    if (r.modifiedCount) out.push(b);
  }
  return out;
}

module.exports = { list, heartRate, dueAlerts };
