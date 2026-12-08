// Nghiệp vụ CMS Admin. Hiện có: #59 danh sách tài khoản (C13 dùng để chọn NV theo dõi), FR-64 phân công NCT (#73, #74).
// shortcut: #60–#76 (tạo / khóa tài khoản, gói, thiết bị, thống kê) chưa có — thêm khi làm FR-60..63, FR-65.
const mongoose = require('mongoose');
const User = require('../models/User.model');
const Profile = require('../models/Profile.model');
const Elder = require('../models/Elder.model');
const Subscription = require('../models/Subscription.model');
const { AppError } = require('../utils/errors');
const { ROLES, USER_STATUS } = require('../utils/enums');
const check = require('../utils/validators');
const billingService = require('./billing.service');

// ---------- Hàm phụ ----------

function requireAdmin(user) {
  if (user.role !== 'ADMIN') throw new AppError('FORBIDDEN');
}

// Phân trang (api-spec §1.4): page ≥ 1, size mặc định 20, ≤ 100
function readPage({ page, size } = {}) {
  const p = page === undefined ? 1 : Number(page);
  const s = size === undefined ? 20 : Number(size);
  check.throwIfInvalid({
    page: Number.isInteger(p) && p >= 1 ? null : 'Trang phải là số nguyên ≥ 1',
    size: Number.isInteger(s) && s >= 1 && s <= 100 ? null : 'Cỡ trang từ 1–100',
  });
  return { page: p, size: s, skip: (p - 1) * s };
}

// Tìm theo chữ người dùng gõ: thoát ký tự đặc biệt của regex
function escapeRegex(text) {
  return text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

// Họ tên theo userId (một lần truy vấn cho cả trang)
async function namesOf(userIds) {
  const profiles = await Profile.find({ userId: { $in: userIds } });
  return new Map(profiles.map((p) => [p.userId.toString(), p]));
}

// ---------- API ----------

// #59 GET /admin/users?role=&q=&status= [P] → AdminUser (api-spec §1.5). q tìm theo SĐT hoặc họ tên.
// assignedCount chỉ có ở NV theo dõi (số NCT đang giao — C13 hiện khi chọn người nhận).
async function listUsers(user, query = {}) {
  requireAdmin(user);
  const { role, status, q } = query;
  check.throwIfInvalid({ role: check.oneOf(role || null, ROLES), status: check.oneOf(status || null, USER_STATUS) });
  const { page, size, skip } = readPage(query);

  const filter = {};
  if (role) filter.role = role;
  if (status) filter.status = status;
  if (q && q.trim()) {
    const re = new RegExp(escapeRegex(q.trim()), 'i');
    const byName = await Profile.find({ fullName: re }).distinct('userId');
    filter.$or = [{ phone: re }, { _id: { $in: byName } }];
  }

  const [users, total] = await Promise.all([
    User.find(filter).sort({ createdAt: -1 }).skip(skip).limit(size),
    User.countDocuments(filter),
  ]);
  const names = await namesOf(users.map((u) => u._id));
  const items = await Promise.all(
    users.map(async (u) => {
      const p = names.get(u.id);
      const item = {
        id: u.id,
        phone: u.phone,
        role: u.role,
        status: u.status,
        lockReason: u.lockReason || null,
        fullName: p ? p.fullName : null,
        dob: p && p.dob ? p.dob.toISOString().slice(0, 10) : null,
        createdAt: u.createdAt,
      };
      if (u.role === 'MONITOR') item.assignedCount = await Elder.countDocuments({ assignedTo: u._id, status: 'ACTIVE' });
      if (u.role === 'RESPONDER') item.availability = u.availability || null;
      return item;
    }),
  );
  return { items, page, size, total };
}

// #73 GET /admin/elders?assigned=false|true&monitorId= [P]
//   assigned=false: "Người cần phân công lại" (LLD §3, QT-14) — có gói còn hiệu lực và
//                   (chưa giao ai hoặc người được giao đã bị khóa)
//   assigned=true : đã giao cho một NV theo dõi (lọc thêm monitorId nếu có)
async function listElders(user, query = {}) {
  requireAdmin(user);
  const { assigned, monitorId } = query;
  check.throwIfInvalid({
    assigned: check.oneOf(assigned || null, ['true', 'false']),
    monitorId: !monitorId || mongoose.isValidObjectId(monitorId) ? null : 'Nhân viên không hợp lệ',
  });
  const { page, size, skip } = readPage(query);

  const lockedMonitors = await User.find({ role: 'MONITOR', status: 'LOCKED' }).distinct('_id');
  const filter = { status: 'ACTIVE' };
  if (assigned === 'false') {
    const now = new Date();
    filter._id = { $in: await Subscription.find({ status: 'ACTIVE', startDate: { $lte: now }, endDate: { $gt: now } }).distinct('elderId') };
    filter.$or = [{ assignedTo: null }, { assignedTo: { $in: lockedMonitors } }];
  } else if (assigned === 'true') {
    filter.assignedTo = monitorId ? monitorId : { $ne: null };
  } else if (monitorId) {
    filter.assignedTo = monitorId;
  }

  const [elders, total] = await Promise.all([
    Elder.find(filter).sort({ fullName: 1 }).skip(skip).limit(size),
    Elder.countDocuments(filter),
  ]);
  const monitorIds = elders.filter((e) => e.assignedTo).map((e) => e.assignedTo);
  const [monitors, names] = await Promise.all([User.find({ _id: { $in: monitorIds } }), namesOf(monitorIds)]);
  const statusOf = new Map(monitors.map((m) => [m.id, m.status]));

  const items = await Promise.all(
    elders.map(async (e) => {
      const plan = await billingService.activePlan(e._id);
      const mId = e.assignedTo ? e.assignedTo.toString() : null;
      const assignedTo = mId ? { id: mId, fullName: names.get(mId)?.fullName || null, status: statusOf.get(mId) || null } : null;
      return {
        id: e.id,
        fullName: e.fullName,
        age: check.ageFromDob(e.dob),
        plan,
        assignedTo,
        needsReassign: !!plan && (!assignedTo || assignedTo.status === 'LOCKED'),
      };
    }),
  );
  return { items, page, size, total };
}

// #74 PUT /admin/elders/assign { elderIds: [id] (1–100), monitorId } → { updated }
// Người nhận phải là NV theo dõi đang hoạt động (LLD §4.9).
// shortcut: chưa có incidents / Socket.IO nên chưa chuyển sự cố đang mở sang người mới (QT-06) và chưa phát
// incident.new / incident.updated / elder.updated — thêm khi làm FR-43, FR-44.
async function assign(user, { elderIds, monitorId } = {}) {
  requireAdmin(user);
  const idsOk = Array.isArray(elderIds) && elderIds.length >= 1 && elderIds.length <= 100 && elderIds.every((id) => mongoose.isValidObjectId(id));
  const monitor = mongoose.isValidObjectId(monitorId) ? await User.findOne({ _id: monitorId, role: 'MONITOR', status: 'ACTIVE' }) : null;
  check.throwIfInvalid({
    elderIds: idsOk ? null : 'Chọn từ 1 đến 100 người cao tuổi',
    monitorId: monitor ? null : 'Người nhận phải là nhân viên theo dõi đang hoạt động',
  });
  const result = await Elder.updateMany({ _id: { $in: elderIds }, status: 'ACTIVE' }, { assignedTo: monitor._id });
  return { updated: result.matchedCount };
}

module.exports = { listUsers, listElders, assign };
