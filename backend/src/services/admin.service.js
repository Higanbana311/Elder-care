// Nghiệp vụ CMS Admin: tài khoản (FR-60, FR-61: #59–#65), phân công NCT (FR-64: #73, #74), thống kê (FR-65: #75, #76).
// Gói (#66–#68) ở billing.service, vòng tay (#69–#71) ở wearables.service, camera (#72) ở cameras.service.
const crypto = require('crypto');
const argon2 = require('argon2');
const mongoose = require('mongoose');
const User = require('../models/User.model');
const Profile = require('../models/Profile.model');
const Elder = require('../models/Elder.model');
const Subscription = require('../models/Subscription.model');
const Payment = require('../models/Payment.model');
const Incident = require('../models/Incident.model');
const RescueMission = require('../models/RescueMission.model');
const { AppError } = require('../utils/errors');
const { ROLES, USER_STATUS } = require('../utils/enums');
const check = require('../utils/validators');
const billingService = require('./billing.service');
const incidentsService = require('./incidents.service');
const wearablesService = require('./wearables.service');
const camerasService = require('./cameras.service');
const C = require('../config/constants');
const socket = require('../socket');

// ---------- Hàm phụ ----------

function requireAdmin(user) {
  if (user.role !== 'ADMIN') throw new AppError('FORBIDDEN');
}

// Họ tên theo userId (một lần truy vấn cho cả trang)
async function namesOf(userIds) {
  const profiles = await Profile.find({ userId: { $in: userIds } });
  return new Map(profiles.map((p) => [p.userId.toString(), p]));
}

const STAFF_ROLES = ['MONITOR', 'RESPONDER', 'ADMIN'];
// Bỏ chữ dễ nhầm (0/O, 1/l/I) để người dùng đọc lại mật khẩu tạm không sai
const TEMP_CHARS = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789';

// QT-13: mật khẩu tạm 12 ký tự, có cả chữ và số (đúng luật V-PASS)
function tempPassword() {
  for (;;) {
    const pw = Array.from({ length: 12 }, () => TEMP_CHARS[crypto.randomInt(TEMP_CHARS.length)]).join('');
    if (!check.newPassword(pw)) return pw;
  }
}

// AdminUser (api-spec §1.5). assignedCount: số NCT đang giao (NV theo dõi), availability: Rảnh / Bận + onMission (NV hiện trường)
async function toAdminUser(u, profile) {
  const item = {
    id: u.id,
    phone: u.phone,
    role: u.role,
    status: u.status,
    lockReason: u.lockReason || null,
    fullName: profile ? profile.fullName : null,
    dob: profile && profile.dob ? profile.dob.toISOString().slice(0, 10) : null,
    createdAt: u.createdAt,
  };
  if (u.role === 'MONITOR') item.assignedCount = await Elder.countDocuments({ assignedTo: u._id, status: 'ACTIVE' });
  if (u.role === 'RESPONDER') {
    // availability BUSY gộp 2 nghĩa: đang làm nhiệm vụ, hoặc chưa bật Rảnh (mới tạo / đã đăng xuất — FR-50).
    // onMission tách nghĩa đầu để C10 không ghi "Bận" cho người vừa được tạo.
    item.availability = u.availability || null;
    item.onMission = !!(await RescueMission.exists({ responderId: u._id, status: { $in: ['ASSIGNED', 'HANDLING'] } }));
  }
  if (u.role === 'FAMILY') {
    // Tên NCT người thân đang quản lý — hiện ngay trên bảng C09
    const elders = await Elder.find({ familyId: u._id, status: 'ACTIVE' }).sort({ fullName: 1 }).select('fullName');
    item.elderCount = elders.length;
    item.elders = elders.map((e) => ({ id: e.id, fullName: e.fullName }));
  }
  return item;
}

async function findUser(userId) {
  if (!mongoose.isValidObjectId(userId)) throw new AppError('NOT_FOUND');
  const target = await User.findById(userId);
  if (!target) throw new AppError('NOT_FOUND');
  return target;
}

async function adminUserOf(target) {
  return toAdminUser(target, await Profile.findOne({ userId: target._id }));
}

// Đặt mật khẩu tạm + buộc đổi + đăng xuất mọi máy (QT-13, QT-14). Trả mật khẩu tạm để hiện 1 lần.
async function setTempPassword(target) {
  const pw = tempPassword();
  target.set({ passwordHash: await argon2.hash(pw), mustChangePassword: true, failedLogins: 0, lockedUntil: undefined });
  target.tokenVersion += 1;
  await target.save();
  return pw;
}

// Số giây ở phân vị p (0–1) của dãy đã xếp tăng; dãy rỗng → null
function percentile(sorted, p) {
  return sorted.length ? sorted[Math.min(sorted.length - 1, Math.ceil(p * sorted.length) - 1)] : null;
}

function avgP90(seconds) {
  const sorted = [...seconds].sort((a, b) => a - b);
  const avg = sorted.length ? Math.round(sorted.reduce((a, b) => a + b, 0) / sorted.length) : null;
  return { avgSec: avg, p90Sec: percentile(sorted, 0.9) };
}

const secondsBetween = (a, b) => Math.round((b - a) / 1000);

// Ngày theo giờ Việt Nam "YYYY-MM-DD" (biểu đồ doanh thu theo ngày)
const vnDay = (d) => new Date(d.getTime() + 7 * 3600e3).toISOString().slice(0, 10);

// from / to của báo cáo: mặc định 30 ngày gần nhất
function readRange({ from, to } = {}) {
  check.throwIfInvalid({
    from: from && isNaN(new Date(from)) ? 'Thời điểm không hợp lệ' : null,
    to: to && isNaN(new Date(to)) ? 'Thời điểm không hợp lệ' : null,
  });
  const end = to ? new Date(to) : new Date();
  const start = from ? new Date(from) : new Date(end.getTime() - 30 * 86400e3);
  check.throwIfInvalid({ from: start <= end ? null : 'Ngày bắt đầu phải trước ngày kết thúc' });
  return { start, end };
}

// ---------- API ----------

// #59 GET /admin/users?role=&q=&status= [P] → AdminUser. role nhận nhiều giá trị cách bằng dấu phẩy (C10:
// MONITOR,RESPONDER,ADMIN). q tìm theo SĐT hoặc họ tên.
async function listUsers(user, query = {}) {
  requireAdmin(user);
  const { status, q } = query;
  const roles = query.role ? String(query.role).split(',') : [];
  check.throwIfInvalid({
    role: roles.every((r) => ROLES.includes(r)) ? null : 'Giá trị không hợp lệ',
    status: check.oneOf(status || null, USER_STATUS),
  });
  const { page, size, skip } = check.readPage(query);

  const filter = {};
  if (roles.length) filter.role = { $in: roles };
  if (status) filter.status = status;
  if (q && q.trim()) {
    const re = new RegExp(check.escapeRegex(q.trim()), 'i');
    const byName = await Profile.find({ fullName: re }).distinct('userId');
    filter.$or = [{ phone: re }, { _id: { $in: byName } }];
  }

  const [users, total] = await Promise.all([
    User.find(filter).sort({ createdAt: -1 }).skip(skip).limit(size),
    User.countDocuments(filter),
  ]);
  const names = await namesOf(users.map((u) => u._id));
  const items = await Promise.all(users.map((u) => toAdminUser(u, names.get(u.id))));
  return { items, page, size, total };
}

// Máy NCT (điện thoại đã quét QR): null = chưa gắn
function phoneOf(elder) {
  const d = elder.device;
  if (!d) return null;
  const online = d.lastSeenAt && d.lastSeenAt.getTime() > Date.now() - C.OFFLINE_AFTER_MINUTES * 60000;
  return { pairedAt: d.pairedAt || null, lastSeenAt: d.lastSeenAt || null, state: online ? 'ONLINE' : 'OFFLINE' };
}

// Dịch vụ + thiết bị của một NCT cho C09 — không có dữ liệu sức khỏe (FR-60):
//   plan (gói đang chạy), subscriptions (5 lần mua gần nhất: gói, loại, số tiền, trạng thái, hạn),
//   monitor (NV theo dõi phụ trách), devices: phone (máy NCT), wearable (vòng đang gán), cameras.
async function elderServices(e, names) {
  const [plan, subs, band, cameras] = await Promise.all([
    billingService.activePlan(e._id),
    Subscription.find({ elderId: e._id }).sort({ createdAt: -1 }).limit(5).populate('packageId', 'name'),
    wearablesService.assignedOf(e._id),
    camerasService.briefOfElder(e._id),
  ]);
  return {
    id: e.id,
    fullName: e.fullName,
    address: e.address,
    monitor: e.assignedTo ? { id: e.assignedTo.toString(), fullName: names.get(e.assignedTo.toString())?.fullName || null } : null,
    plan,
    subscriptions: subs.map((s) => ({
      id: s.id,
      packageName: s.packageId ? s.packageId.name : null,
      tier: s.tier,
      amount: s.amount,
      status: s.status,
      startDate: s.startDate || null,
      endDate: s.endDate || null,
      createdAt: s.createdAt,
    })),
    devices: {
      phone: phoneOf(e),
      wearable: band ? { ...wearablesService.toWearable(band) } : null,
      cameras,
    },
  };
}

// #65 GET /admin/users/:id → AdminUser; người thân kèm elders: NCT đang quản lý + gói dịch vụ + thiết bị
// (elderServices ở trên — không có dữ liệu sức khỏe, FR-60)
async function getUser(user, userId) {
  requireAdmin(user);
  const target = await findUser(userId);
  const out = await adminUserOf(target);
  if (target.role === 'FAMILY') {
    const elders = await Elder.find({ familyId: target._id, status: 'ACTIVE' }).sort({ fullName: 1 });
    const names = await namesOf(elders.map((e) => e.assignedTo).filter(Boolean));
    out.elders = await Promise.all(elders.map((e) => elderServices(e, names)));
  }
  return out;
}

// #60 POST /admin/users { role, fullName, phone } → { user, tempPassword } — tạo nhân viên (FR-61, QT-13)
async function createUser(user, { role, fullName, phone } = {}) {
  requireAdmin(user);
  phone = check.normalizePhone(phone);
  check.throwIfInvalid({
    role: role ? check.oneOf(role, STAFF_ROLES) : 'Vui lòng chọn vai trò',
    fullName: check.fullName(fullName),
    phone: check.phone(phone),
  });
  if (await User.exists({ phone })) throw new AppError('AUTH_PHONE_EXISTS');
  const pw = tempPassword();
  let created;
  try {
    created = await User.create({
      phone,
      role,
      passwordHash: await argon2.hash(pw),
      mustChangePassword: true,
      availability: role === 'RESPONDER' ? 'BUSY' : undefined, // NV hiện trường tự bật Rảnh khi sẵn sàng
    });
  } catch (err) {
    if (err.code === 11000) throw new AppError('AUTH_PHONE_EXISTS'); // hai Admin tạo cùng SĐT cùng lúc
    throw err;
  }
  const profile = await Profile.create({ userId: created._id, fullName: fullName.trim() });
  return { user: await toAdminUser(created, profile), tempPassword: pw };
}

// #61 PUT /admin/users/:id { fullName } — sửa họ tên nhân viên (người thân tự sửa ở F03)
async function updateUser(user, userId, { fullName } = {}) {
  requireAdmin(user);
  const target = await findUser(userId);
  if (!STAFF_ROLES.includes(target.role)) throw new AppError('FORBIDDEN');
  check.throwIfInvalid({ fullName: check.fullName(fullName) });
  await Profile.updateOne({ userId: target._id }, { fullName: fullName.trim() }, { upsert: true });
  return adminUserOf(target);
}

// #62 POST /admin/users/:id/lock { reason } — mọi phiên hết hiệu lực ngay (QT-14). Không tự khóa mình,
// không khóa Admin ACTIVE cuối cùng. NV theo dõi bị khóa → NCT của họ hiện ở "cần phân công lại" (#73).
async function lock(user, userId, { reason } = {}) {
  requireAdmin(user);
  check.throwIfInvalid({
    reason: typeof reason === 'string' && reason.trim() && reason.trim().length <= 200 ? null : 'Vui lòng nhập lý do (tối đa 200 ký tự)',
  });
  const target = await findUser(userId);
  if (target._id.equals(user._id)) throw new AppError('FORBIDDEN', { message: 'Không thể tự khóa tài khoản của mình' });
  if (target.role === 'ADMIN' && target.status === 'ACTIVE' && (await User.countDocuments({ role: 'ADMIN', status: 'ACTIVE' })) <= 1) {
    throw new AppError('FORBIDDEN', { message: 'Phải còn ít nhất một quản trị viên đang hoạt động' });
  }
  target.set({ status: 'LOCKED', lockReason: reason.trim(), fcmTokens: [] });
  target.tokenVersion += 1;
  await target.save();
  return adminUserOf(target);
}

// #63 POST /admin/users/:id/unlock
async function unlock(user, userId) {
  requireAdmin(user);
  const target = await findUser(userId);
  target.set({ status: 'ACTIVE', lockReason: undefined, failedLogins: 0, lockedUntil: undefined });
  await target.save();
  return adminUserOf(target);
}

// #64 POST /admin/users/:id/reset-password → { tempPassword } (QT-13: hiện 1 lần, buộc đổi khi đăng nhập)
async function resetPassword(user, userId) {
  requireAdmin(user);
  return { tempPassword: await setTempPassword(await findUser(userId)) };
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
  const { page, size, skip } = check.readPage(query);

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
  const elderIds = elders.map((e) => e._id);
  const now = new Date();
  const [monitors, names, openIds, currentSubs] = await Promise.all([
    User.find({ _id: { $in: monitorIds } }),
    namesOf(monitorIds),
    Incident.find({ elderId: { $in: elderIds }, status: { $in: ['NEW', 'IN_PROGRESS'] } }).distinct('elderId'),
    Subscription.find({ elderId: { $in: elderIds }, status: 'ACTIVE', startDate: { $lte: now }, endDate: { $gt: now } }),
  ]);
  const activatedAt = new Map(currentSubs.map((s) => [s.elderId.toString(), s.startDate])); // C13 cột "Ngày kích hoạt"
  const statusOf = new Map(monitors.map((m) => [m.id, m.status]));
  const withOpenIncident = new Set(openIds.map(String)); // C13 hỏi xác nhận trước khi chuyển sự cố đang mở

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
        hasOpenIncident: withOpenIncident.has(e.id),
        activatedAt: activatedAt.get(e.id) || null,
      };
    }),
  );
  return { items, page, size, total };
}

// #74 PUT /admin/elders/assign { elderIds: [id] (1–100), monitorId } → { updated }
// Người nhận phải là NV theo dõi đang hoạt động (LLD §4.9).
// Sự cố đang mở của các NCT chuyển sang người mới (QT-06); CMS người cũ và người mới tải lại C04.
async function assign(user, { elderIds, monitorId } = {}) {
  requireAdmin(user);
  const idsOk = Array.isArray(elderIds) && elderIds.length >= 1 && elderIds.length <= 100 && elderIds.every((id) => mongoose.isValidObjectId(id));
  const monitor = mongoose.isValidObjectId(monitorId) ? await User.findOne({ _id: monitorId, role: 'MONITOR', status: 'ACTIVE' }) : null;
  check.throwIfInvalid({
    elderIds: idsOk ? null : 'Chọn từ 1 đến 100 người cao tuổi',
    monitorId: monitor ? null : 'Người nhận phải là nhân viên theo dõi đang hoạt động',
  });
  const elders = await Elder.find({ _id: { $in: elderIds }, status: 'ACTIVE' });
  const ids = elders.map((e) => e._id);
  await Elder.updateMany({ _id: { $in: ids } }, { assignedTo: monitor._id });
  await incidentsService.reassignOpen(ids, monitor._id, user._id);
  for (const e of elders) socket.emitElderUpdated({ id: e.id, assignedTo: monitor._id }, e.assignedTo || null);
  return { updated: elders.length };
}

// Số liệu thô của kỳ báo cáo (dùng chung cho #75 và #76)
async function periodData(start, end) {
  const [payments, incidents, missions] = await Promise.all([
    Payment.find({ status: 'PAID', paidAt: { $gte: start, $lte: end } }).sort({ paidAt: 1 }),
    Incident.find({ createdAt: { $gte: start, $lte: end } }).sort({ createdAt: 1 }),
    RescueMission.find({ assignedAt: { $gte: start, $lte: end } }).sort({ assignedAt: 1 }),
  ]);
  const subs = await Subscription.find({ _id: { $in: payments.map((p) => p.subscriptionId) } });
  const tierOf = new Map(subs.map((s) => [s.id, s.tier]));
  return { payments: payments.map((p) => ({ p, tier: tierOf.get(p.subscriptionId.toString()) })), incidents, missions };
}

// #75 GET /admin/stats?from=&to= (mặc định 30 ngày) — FR-65
// shortcut: đọc hết bản ghi của kỳ rồi tính trong JS — đủ cho quy mô đồ án; chuyển sang aggregate khi dữ liệu lớn.
async function stats(user, query = {}) {
  requireAdmin(user);
  const { start, end } = readRange(query);
  const now = new Date();
  const [families, elders, active, { payments, incidents, missions }] = await Promise.all([
    User.countDocuments({ role: 'FAMILY' }),
    Elder.countDocuments({ status: 'ACTIVE' }),
    Subscription.aggregate([
      { $match: { status: 'ACTIVE', startDate: { $lte: now }, endDate: { $gt: now } } },
      { $group: { _id: { elderId: '$elderId', tier: '$tier' } } }, // 1 NCT gia hạn trước vẫn tính 1
      { $group: { _id: '$_id.tier', n: { $sum: 1 } } },
    ]),
    periodData(start, end),
  ]);

  const revenue = { total: 0, byDay: [], byTier: { BASIC: 0, ADVANCED: 0 }, byProvider: { VNPAY: 0, MOMO: 0 } };
  const days = new Map();
  for (const { p, tier } of payments) {
    revenue.total += p.amount;
    revenue.byTier[tier] += p.amount;
    revenue.byProvider[p.provider] += p.amount;
    const key = vnDay(p.paidAt);
    if (!days.has(key)) days.set(key, { date: key, amount: 0, BASIC: 0, ADVANCED: 0 });
    const d = days.get(key);
    d.amount += p.amount;
    d[tier] += p.amount;
  }
  revenue.byDay = [...days.values()];

  const bySource = {};
  const byResult = {};
  const bySourceResult = {}; // C14: cột theo nguồn chồng theo kết quả; sự cố chưa đóng tính vào OPEN
  for (const i of incidents) {
    bySource[i.source] = (bySource[i.source] || 0) + 1;
    if (i.result) byResult[i.result] = (byResult[i.result] || 0) + 1;
    const cell = (bySourceResult[i.source] ||= {});
    cell[i.result || 'OPEN'] = (cell[i.result || 'OPEN'] || 0) + 1;
  }
  const closed = incidents.filter((i) => i.status === 'CLOSED').length;
  const rate = (n) => (closed ? Math.round(((n || 0) / closed) * 1000) / 1000 : null);
  const completed = missions.filter((m) => m.status === 'COMPLETED');
  const toComplete = avgP90(completed.map((m) => secondsBetween(m.assignedAt, m.completedAt)));

  return {
    from: start,
    to: end,
    families,
    elders,
    activePlans: Object.fromEntries(['BASIC', 'ADVANCED'].map((t) => [t, active.find((a) => a._id === t)?.n || 0])),
    revenue,
    incidents: { total: incidents.length, bySource, byResult, bySourceResult, noActionRate: rate(byResult.NO_ACTION), familyHandledRate: rate(byResult.FAMILY_HANDLED) },
    timeToStart: avgP90(incidents.filter((i) => i.startedAt).map((i) => secondsBetween(i.createdAt, i.startedAt))),
    timeToClose: avgP90(incidents.filter((i) => i.closedAt).map((i) => secondsBetween(i.createdAt, i.closedAt))),
    missions: {
      count: missions.length,
      completed: completed.length,
      cancelled: missions.filter((m) => m.status === 'CANCELLED').length,
      avgCompleteSec: toComplete.avgSec,
      p90CompleteSec: toComplete.p90Sec,
    },
  };
}

// Một ô CSV: có dấu phẩy / ngoặc kép / xuống dòng thì bọc ngoặc kép. Ô bắt đầu bằng = + - @ thêm ' để Excel không chạy công thức.
function csvCell(v) {
  if (v === null || v === undefined) return '';
  let s = v instanceof Date ? v.toISOString() : String(v);
  if (/^[=+\-@]/.test(s)) s = "'" + s;
  return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
}

// #76 GET /admin/stats/export?from=&to=&type=payments|incidents|missions → { filename, csv } (controller gửi text/csv có BOM)
async function exportCsv(user, query = {}) {
  requireAdmin(user);
  const type = query.type || 'payments';
  check.throwIfInvalid({ type: check.oneOf(type, ['payments', 'incidents', 'missions']) });
  const { start, end } = readRange(query);
  const { payments, incidents, missions } = await periodData(start, end);
  const elderIds = [...incidents, ...missions].map((x) => x.elderId).concat(payments.map(({ p }) => p.elderId));
  const elderName = new Map((await Elder.find({ _id: { $in: elderIds } })).map((e) => [e.id, e.fullName]));
  const nameOf = (id) => elderName.get(id.toString()) || '';

  const tables = {
    payments: [
      ['Mã đơn', 'Thời điểm thanh toán', 'Người cao tuổi', 'Loại gói', 'Cổng', 'Số tiền'],
      ...payments.map(({ p, tier }) => [p.orderId, p.paidAt, nameOf(p.elderId), tier, p.provider, p.amount]),
    ],
    incidents: [
      ['Mã sự cố', 'Tạo lúc', 'Người cao tuổi', 'Nguồn', 'Trạng thái', 'Kết quả', 'Nhận xử lý lúc', 'Đóng lúc', 'Người thân'],
      ...incidents.map((i) => [i.id, i.createdAt, nameOf(i.elderId), i.source, i.status, i.result, i.startedAt, i.closedAt, i.familyResponse]),
    ],
    missions: [
      ['Mã nhiệm vụ', 'Giao lúc', 'Người cao tuổi', 'Trạng thái', 'Hoàn tất lúc', 'Hủy lúc', 'Hủy bởi', 'Lý do hủy'],
      ...missions.map((m) => [m.id, m.assignedAt, nameOf(m.elderId), m.status, m.completedAt, m.cancelledAt, m.cancelledBy, m.cancelReason]),
    ],
  };
  const csv = tables[type].map((row) => row.map(csvCell).join(',')).join('\r\n');
  return { filename: `eldercare-${type}-${vnDay(start)}-${vnDay(end)}.csv`, csv };
}

// setTempPassword: passwordRequests.service dùng lại khi Admin duyệt yêu cầu quên mật khẩu (#110)
module.exports = { listUsers, getUser, createUser, updateUser, lock, unlock, resetPassword, listElders, assign, stats, exportCsv, setTempPassword };
