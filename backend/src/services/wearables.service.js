// Nghiệp vụ vòng tay: người thân ghép / gỡ (FR-14: api-spec #27, #28), Admin quản lý kho (FR-63: #69–#71c),
// tự chuyển "Chờ kiểm tra", Admin báo nhân viên trực, nhân viên cập nhật sau kiểm tra.
// 5 trạng thái (utils/enums WEARABLE_STATUS): IN_STOCK · ASSIGNED · PENDING_CHECK · BROKEN · LOST.
// Mỗi lần đổi trạng thái ghi 1 dòng wearable_events (từ, sang, lý do, ghi chú, ai làm / hệ thống, lúc nào).
const mongoose = require('mongoose');
const C = require('../config/constants');
const Wearable = require('../models/Wearable.model');
const Elder = require('../models/Elder.model');
const User = require('../models/User.model');
const Profile = require('../models/Profile.model');
const WearableEvent = require('../models/WearableEvent.model');
const WearableReport = require('../models/WearableReport.model');
const { AppError } = require('../utils/errors');
const { WEARABLE_STATUS, WEARABLE_ATTACHED, WEARABLE_CHECK_RESULTS } = require('../utils/enums');
const { canAccessElder } = require('../utils/access');
const check = require('../utils/validators');
const billingService = require('./billing.service');
const notifications = require('./notifications.service');
const socket = require('../socket');

// Thao tác của Admin (#71): action → { từ trạng thái, sang trạng thái, ghi chú (lý do) bắt buộc? } (LLD §5.2)
//   ASSIGNED → IN_STOCK (thu hồi) · IN_STOCK | ASSIGNED → BROKEN / LOST (báo hỏng / mất, gỡ khỏi NCT)
//   BROKEN → IN_STOCK (sửa xong) · LOST → IN_STOCK (tìm thấy)
// PENDING_CHECK không có thao tác Admin đổi trạng thái — Admin chỉ "Báo nhân viên trực"; nhân viên cập nhật (staffUpdate).
const ACTIONS = {
  MARK_BROKEN: { from: ['IN_STOCK', 'ASSIGNED'], to: 'BROKEN', noteRequired: true },
  MARK_LOST: { from: ['IN_STOCK', 'ASSIGNED'], to: 'LOST', noteRequired: true },
  RECALL: { from: ['ASSIGNED'], to: 'IN_STOCK' },
  RESTOCK: { from: ['BROKEN'], to: 'IN_STOCK' },
  FOUND: { from: ['LOST'], to: 'IN_STOCK' },
};
// Nhân viên cập nhật vòng PENDING_CHECK: trạng thái mới → hành động ghi nhật ký
const CHECK_EVENTS = { ASSIGNED: 'CHECK_FIXED', BROKEN: 'CHECK_BROKEN', LOST: 'CHECK_LOST' };
const NOTE_MAX = 500;
const REASON_MAX = 200;
const PENDING_CHECK_MS = C.PENDING_CHECK_AFTER_HOURS * 3600e3;

function requireAdmin(user) {
  if (user.role !== 'ADMIN') throw new AppError('FORBIDDEN');
}

// Ghi 1 dòng lịch sử vòng tay. user trống = hệ thống. Lỗi ghi lịch sử không làm hỏng thao tác chính.
function logEvent(wearableId, action, { fromStatus, toStatus, elderId, reason, note, user } = {}) {
  return WearableEvent.create({
    wearableId,
    action,
    fromStatus: fromStatus || undefined,
    toStatus,
    elderId: elderId || undefined,
    reason: reason || undefined,
    note: note || undefined,
    by: user ? user._id : undefined,
  }).catch((err) => console.error('wearable_events:', err.message));
}

// "13/12/2026 10:30" theo giờ Việt Nam (nội dung báo nhân viên)
function vnTime(d) {
  if (!d) return 'chưa từng có tín hiệu';
  const v = new Date(new Date(d).getTime() + 7 * 3600e3); // giờ Việt Nam (UTC+7)
  const two = (n) => String(n).padStart(2, '0');
  return `${two(v.getUTCDate())}/${two(v.getUTCMonth() + 1)}/${v.getUTCFullYear()} ${two(v.getUTCHours())}:${two(v.getUTCMinutes())}`;
}

// Wearable (api-spec §1.5). state: chưa từng gửi dữ liệu → NEVER, quá CFG-05 → OFFLINE
function toWearable(w) {
  const limit = Date.now() - C.OFFLINE_AFTER_MINUTES * 60000;
  return {
    id: w.id,
    code: w.code,
    model: w.model,
    status: w.status,
    battery: w.battery ?? null,
    worn: w.worn ?? null,
    lastSeenAt: w.lastSeenAt || null,
    state: !w.lastSeenAt ? 'NEVER' : w.lastSeenAt.getTime() > limit ? 'ONLINE' : 'OFFLINE',
  };
}

// Tên người dùng theo id → Map(id → fullName)
async function namesOf(ids) {
  const profiles = await Profile.find({ userId: { $in: [...new Set(ids.filter(Boolean).map(String))] } });
  return new Map(profiles.map((p) => [p.userId.toString(), p.fullName]));
}

// Wearable + elder (tên) + monitor (NV theo dõi phụ trách NCT = Elder.assignedTo) + openReport (lần báo nhân viên chưa xử lý)
async function withElders(list) {
  const elders = await Elder.find({ _id: { $in: list.map((w) => w.elderId).filter(Boolean) } });
  const elderOf = new Map(elders.map((e) => [e.id, e]));
  const reports = await WearableReport.find({ wearableId: { $in: list.map((w) => w._id) }, status: 'OPEN' });
  const reportOf = new Map(reports.map((r) => [r.wearableId.toString(), r]));
  const names = await namesOf([...elders.map((e) => e.assignedTo), ...reports.map((r) => r.monitorId)]);
  const who = (id) => (id ? { id: id.toString(), fullName: names.get(id.toString()) || null } : null);
  return list.map((w) => {
    const e = w.elderId ? elderOf.get(w.elderId.toString()) : null;
    const r = reportOf.get(w.id);
    return {
      ...toWearable(w),
      elder: w.elderId ? { id: w.elderId.toString(), fullName: e ? e.fullName : null } : null,
      monitor: e ? who(e.assignedTo) : null,
      openReport: r ? { id: r.id, createdAt: r.createdAt, monitor: who(r.monitorId) } : null,
    };
  });
}

// Báo các CMS Admin đang mở tải lại (bảng vòng tay, chi tiết)
function emitUpdated(wearableId) {
  socket.emitWearableUpdated(wearableId);
}

// ---------- Dùng chung ----------

// Vòng đang gắn với NCT (đang dùng hoặc chờ kiểm tra) — document hoặc null. Máy NCT vẫn gửi dữ liệu được khi chờ kiểm tra.
function assignedOf(elderId) {
  return Wearable.findOne({ elderId, status: { $in: WEARABLE_ATTACHED } });
}

// Gỡ vòng khỏi NCT, vòng về kho (người thân gỡ ở F13, NCT bị xóa — QT-12). Trả vòng (trước khi gỡ) hoặc null.
async function release(elderId, user) {
  const w = await Wearable.findOneAndUpdate(
    { elderId, status: { $in: WEARABLE_ATTACHED } },
    { $set: { status: 'IN_STOCK' }, $unset: { elderId: 1 } },
  );
  if (w) {
    await logEvent(w._id, 'UNPAIR', { fromStatus: w.status, toStatus: 'IN_STOCK', elderId, reason: user ? 'Người thân gỡ vòng' : 'Xóa hồ sơ NCT', user });
    await WearableReport.updateMany({ wearableId: w._id, status: 'OPEN' }, { $set: { status: 'RESOLVED', resolvedAt: new Date() } });
    emitUpdated(w._id);
  }
  return w;
}

// ---------- API người thân ----------

// #27 POST /elders/:id/wearable { wearableCode } → 201 Wearable. Cần Advanced còn hiệu lực (FR-14).
// Lấy vòng bằng một lệnh có điều kiện (IN_STOCK → ASSIGNED): hai người cùng ghép một vòng chỉ một người được.
// NCT đang có vòng gắn (kể cả chờ kiểm tra) → không ghép thêm. Vòng hỏng / mất không ở IN_STOCK nên không ghép được.
async function pair(user, elderId, { wearableCode } = {}) {
  if (user.role !== 'FAMILY') throw new AppError('FORBIDDEN');
  const elder = await canAccessElder(user, elderId);
  check.throwIfInvalid({ wearableCode: typeof wearableCode === 'string' && wearableCode.trim() ? null : 'Vui lòng nhập mã vòng' });
  const plan = await billingService.activePlan(elder._id);
  if (!plan || plan.tier !== 'ADVANCED') throw new AppError('PLAN_REQUIRED');
  if (await assignedOf(elder._id)) throw new AppError('WEARABLE_NOT_AVAILABLE'); // mỗi NCT 1 vòng
  try {
    const w = await Wearable.findOneAndUpdate(
      { code: wearableCode.trim().toUpperCase(), status: 'IN_STOCK' },
      {
        $set: { status: 'ASSIGNED', elderId: elder._id, offlineNotified: false },
        $unset: { battery: 1, worn: 1, lastSeenAt: 1, lowBatteryNotifiedAt: 1, notWornSince: 1, notWornAlertedAt: 1, notWornAlertCount: 1 },
      },
      { new: true },
    );
    if (!w) throw new AppError('WEARABLE_NOT_AVAILABLE');
    await logEvent(w._id, 'PAIR', { fromStatus: 'IN_STOCK', toStatus: 'ASSIGNED', elderId: elder._id, reason: 'Người thân ghép vòng', user });
    emitUpdated(w._id);
    await notifications.notifyDevice(elder._id, 'WEARABLE_CHANGED', w._id); // máy NCT nối vòng ngay; push lỗi chỉ ghi log
    return toWearable(w);
  } catch (err) {
    if (err.code === 11000) throw new AppError('WEARABLE_NOT_AVAILABLE'); // NCT vừa được ghép vòng khác cùng lúc
    throw err;
  }
}

// #28 DELETE /elders/:id/wearable → 204. Vòng về kho (trung tâm thu hồi vật lý ngoài hệ thống).
async function unpair(user, elderId) {
  if (user.role !== 'FAMILY') throw new AppError('FORBIDDEN');
  const elder = await canAccessElder(user, elderId);
  const w = await release(elder._id, user);
  if (!w) throw new AppError('NOT_FOUND');
  await notifications.notifyDevice(elder._id, 'WEARABLE_CHANGED', w._id);
}

// ---------- Job (deviceMonitor, mỗi 60 s) ----------

// Vòng đang dùng không có tín hiệu (lastSeenAt) quá PENDING_CHECK_AFTER_HOURS → PENDING_CHECK, giữ elderId.
// Vòng chưa từng có tín hiệu (lastSeenAt trống) không xét. Cập nhật có điều kiện: hai lần chạy chồng nhau chỉ chuyển 1 lần.
// Trả số vòng vừa chuyển.
async function autoPendingCheck() {
  const cutoff = new Date(Date.now() - PENDING_CHECK_MS);
  const bands = await Wearable.find({ status: 'ASSIGNED', lastSeenAt: { $lt: cutoff } });
  let moved = 0;
  for (const b of bands) {
    const r = await Wearable.updateOne({ _id: b._id, status: 'ASSIGNED', lastSeenAt: { $lt: cutoff } }, { $set: { status: 'PENDING_CHECK' } });
    if (!r.modifiedCount) continue;
    moved++;
    await logEvent(b._id, 'AUTO_PENDING_CHECK', {
      fromStatus: 'ASSIGNED',
      toStatus: 'PENDING_CHECK',
      elderId: b.elderId,
      reason: `Không có tín hiệu quá ${C.PENDING_CHECK_AFTER_HOURS} giờ (lần cuối ${vnTime(b.lastSeenAt)})`,
    });
    emitUpdated(b._id);
  }
  return moved;
}

// ---------- API Admin ----------

// #69 GET /admin/wearables?status=&q= [P] → Wearable + elder + monitor (NV phụ trách) + openReport;
// counts = số vòng theo từng trạng thái (cả kho, không theo bộ lọc). q tìm theo mã vòng.
async function adminList(user, query = {}) {
  requireAdmin(user);
  const { status, q } = query;
  check.throwIfInvalid({ status: check.oneOf(status || null, WEARABLE_STATUS) });
  const { page, size, skip } = check.readPage(query);
  const filter = {};
  if (status) filter.status = status;
  if (q && q.trim()) filter.code = new RegExp(check.escapeRegex(q.trim()), 'i');
  const [list, total, grouped] = await Promise.all([
    Wearable.find(filter).sort({ code: 1 }).skip(skip).limit(size),
    Wearable.countDocuments(filter),
    Wearable.aggregate([{ $group: { _id: '$status', n: { $sum: 1 } } }]),
  ]);
  const counts = Object.fromEntries(WEARABLE_STATUS.map((s) => [s, 0]));
  for (const g of grouped) if (g._id in counts) counts[g._id] = g.n;
  return { items: await withElders(list), page, size, total, counts };
}

// Model vòng: bắt buộc, tối đa 100 ký tự (dùng cho nhập vòng #70 và sửa model #71b)
function modelError(model) {
  return typeof model === 'string' && model.trim() && model.trim().length <= 100 ? null : 'Model bắt buộc, tối đa 100 ký tự';
}

// #70 POST /admin/wearables { code, model } → 201 Wearable. Mã viết hoa, 3–20 ký tự chữ / số / gạch ngang (≤ 20 byte BLE).
async function adminCreate(user, { code, model } = {}) {
  requireAdmin(user);
  const c = typeof code === 'string' ? code.trim().toUpperCase() : '';
  check.throwIfInvalid({
    code: /^[A-Z0-9-]{3,20}$/.test(c) ? null : 'Mã vòng 3–20 ký tự, chỉ chữ, số và dấu -',
    model: modelError(model),
  });
  try {
    const w = await Wearable.create({ code: c, model: model.trim() });
    await logEvent(w._id, 'CREATE', { toStatus: 'IN_STOCK', reason: 'Nhập kho', note: `Model: ${w.model}`, user });
    return toWearable(w);
  } catch (err) {
    if (err.code !== 11000) throw err;
    throw new AppError('VALIDATION_ERROR', { details: [{ field: 'code', message: 'Mã vòng đã có trong kho' }] });
  }
}

// Chuỗi tùy chọn / bắt buộc ≤ max ký tự → lỗi hoặc null
function textError(v, { required, max, label }) {
  if (v !== undefined && v !== null && typeof v !== 'string') return `${label} không hợp lệ`;
  const t = (v || '').trim();
  if (t.length > max) return `${label} tối đa ${max} ký tự`;
  if (required && !t) return `Vui lòng nhập ${label.toLowerCase()}`;
  return null;
}

// #71 PUT /admin/wearables/:id { action, note? } → Wearable.
//   action: MARK_BROKEN | MARK_LOST | RECALL | RESTOCK | FOUND (bảng ACTIONS); note ≤ 500 ký tự, bắt buộc với MARK_BROKEN / MARK_LOST
//   (ghi vào lịch sử làm lý do). Báo hỏng / mất / thu hồi đều gỡ khỏi NCT.
// Thao tác không hợp lệ với trạng thái hiện tại (kể cả mọi thao tác khi PENDING_CHECK) → VALIDATION_ERROR ô action.
async function adminUpdate(user, wearableId, { action, note } = {}) {
  requireAdmin(user);
  check.throwIfInvalid({ action: action ? check.oneOf(action, Object.keys(ACTIONS)) : 'Vui lòng chọn thao tác' });
  check.throwIfInvalid({ note: textError(note, { required: ACTIONS[action].noteRequired, max: NOTE_MAX, label: 'Lý do' }) });
  const { from, to } = ACTIONS[action];
  if (!mongoose.isValidObjectId(wearableId)) throw new AppError('NOT_FOUND');
  const before = await Wearable.findOneAndUpdate({ _id: wearableId, status: { $in: from } }, { $set: { status: to }, $unset: { elderId: 1 } });
  if (!before) {
    if (!(await Wearable.exists({ _id: wearableId }))) throw new AppError('NOT_FOUND');
    throw new AppError('VALIDATION_ERROR', { details: [{ field: 'action', message: 'Vòng tay không ở trạng thái phù hợp' }] });
  }
  await logEvent(before._id, action, { fromStatus: before.status, toStatus: to, elderId: before.elderId, reason: (note || '').trim(), user });
  emitUpdated(before._id);
  return (await withElders([await Wearable.findById(before._id)]))[0];
}

// POST /admin/wearables/:id/report → 201 Report — "Báo nhân viên trực" cho vòng đang PENDING_CHECK.
// Người nhận = NV theo dõi được phân công cho NCT (Elder.assignedTo); chưa phân công → VALIDATION_ERROR ô monitor.
// Đã báo mà chưa xử lý xong (còn bản OPEN) → VALIDATION_ERROR ô wearableId. Nội dung: mã vòng, tên NCT, lần cuối có tín hiệu.
// Đẩy socket 'wearable.report' tới NV đó (CMS của NV chưa có màn hiển thị) và tới Admin.
async function adminReport(user, wearableId) {
  requireAdmin(user);
  if (!mongoose.isValidObjectId(wearableId)) throw new AppError('NOT_FOUND');
  const band = await Wearable.findById(wearableId);
  if (!band) throw new AppError('NOT_FOUND');
  if (band.status !== 'PENDING_CHECK') {
    throw new AppError('VALIDATION_ERROR', { details: [{ field: 'wearableId', message: 'Chỉ báo nhân viên khi vòng đang "Chờ kiểm tra"' }] });
  }
  const elder = await Elder.findById(band.elderId);
  if (!elder || !elder.assignedTo) {
    throw new AppError('VALIDATION_ERROR', { details: [{ field: 'monitor', message: 'Chưa phân công nhân viên theo dõi' }] });
  }
  const message = `Vòng ${band.code} của ${elder.fullName} cần kiểm tra — lần cuối có tín hiệu ${vnTime(band.lastSeenAt)}.`;
  let r;
  try {
    r = await WearableReport.create({
      wearableId: band._id,
      elderId: elder._id,
      monitorId: elder.assignedTo,
      message,
      lastSeenAt: band.lastSeenAt || undefined,
      createdBy: user._id,
    });
  } catch (err) {
    if (err.code !== 11000) throw err;
    throw new AppError('VALIDATION_ERROR', { details: [{ field: 'wearableId', message: 'Đã báo nhân viên, đang chờ xử lý' }] });
  }
  socket.emitWearableReport(r);
  emitUpdated(band._id);
  return (await toReports([r]))[0];
}

// Report trả về: nội dung, người nhận, người báo, trạng thái xử lý
async function toReports(reports) {
  const ids = reports.flatMap((r) => [r.monitorId, r.createdBy, r.resolvedBy]).filter(Boolean).map(String);
  const [users, names] = await Promise.all([User.find({ _id: { $in: ids } }), namesOf(ids)]);
  const phone = new Map(users.map((u) => [u.id, u.phone]));
  const who = (id) => (id ? { id: id.toString(), fullName: names.get(id.toString()) || null, phone: phone.get(id.toString()) || null } : null);
  return reports.map((r) => ({
    id: r.id,
    wearableId: r.wearableId.toString(),
    elderId: r.elderId.toString(),
    message: r.message,
    lastSeenAt: r.lastSeenAt || null,
    status: r.status,
    monitor: who(r.monitorId),
    createdBy: who(r.createdBy),
    createdAt: r.createdAt,
    resolvedAt: r.resolvedAt || null,
    resolvedBy: who(r.resolvedBy),
    resolution: r.resolution || null,
  }));
}

// GET /admin/wearable-reports?wearableId= → các lần báo nhân viên của một vòng (mới trước)
async function adminReports(user, { wearableId } = {}) {
  requireAdmin(user);
  if (!mongoose.isValidObjectId(wearableId)) throw new AppError('NOT_FOUND');
  return toReports(await WearableReport.find({ wearableId }).sort({ createdAt: -1 }).limit(100));
}

// #71c GET /admin/wearables/:id → Wearable + elder + monitor + openReport + createdAt + issue + history (mới nhất trước).
// history: mỗi lần đổi trạng thái — từ, sang, lý do, ghi chú, ai làm (null = hệ thống), lúc nào.
// issue: lần báo hỏng / mất / chuyển chờ kiểm tra gần nhất khi vòng đang ở trạng thái đó.
async function adminDetail(user, wearableId) {
  requireAdmin(user);
  if (!mongoose.isValidObjectId(wearableId)) throw new AppError('NOT_FOUND');
  const w = await Wearable.findById(wearableId);
  if (!w) throw new AppError('NOT_FOUND');
  const events = await WearableEvent.find({ wearableId: w._id }).sort({ createdAt: -1, _id: -1 });
  const ids = (key) => [...new Set(events.filter((e) => e[key]).map((e) => e[key].toString()))];
  const [userName, elders] = await Promise.all([namesOf(ids('by')), Elder.find({ _id: { $in: ids('elderId') } })]);
  const elderName = new Map(elders.map((e) => [e.id, e.fullName]));
  const ref = (id, names) => (id ? { id: id.toString(), fullName: names.get(id.toString()) || null } : null);
  const history = events.map((e) => ({
    id: e.id,
    action: e.action,
    fromStatus: e.fromStatus || null,
    toStatus: e.toStatus,
    at: e.createdAt,
    by: ref(e.by, userName), // null = hệ thống
    elder: ref(e.elderId, elderName),
    reason: e.reason || null,
    note: e.note || null,
  }));
  const report = ['BROKEN', 'LOST', 'PENDING_CHECK'].includes(w.status) ? history.find((h) => h.toStatus === w.status && h.fromStatus !== w.status) : null;
  return {
    ...(await withElders([w]))[0],
    createdAt: w.createdAt,
    updatedAt: w.updatedAt,
    issue: report ? { type: w.status, at: report.at, reason: report.reason || report.note, elder: report.elder, by: report.by } : null,
    history,
  };
}

// #71b PATCH /admin/wearables/:id { model } → Wearable. Chỉ sửa model (nhập sai lúc nhập kho);
// mã vòng không đổi được vì in trên hộp và là tên quảng bá BLE. Sửa được ở mọi trạng thái, không gỡ khỏi NCT.
async function adminUpdateModel(user, wearableId, { model } = {}) {
  requireAdmin(user);
  check.throwIfInvalid({ model: modelError(model) });
  if (!mongoose.isValidObjectId(wearableId)) throw new AppError('NOT_FOUND');
  const before = await Wearable.findByIdAndUpdate(wearableId, { $set: { model: model.trim() } });
  if (!before) throw new AppError('NOT_FOUND');
  if (before.model !== model.trim()) {
    await logEvent(before._id, 'EDIT_MODEL', {
      fromStatus: before.status,
      toStatus: before.status,
      elderId: before.elderId,
      reason: 'Sửa model',
      note: `${before.model} → ${model.trim()}`,
      user,
    });
  }
  return (await withElders([await Wearable.findById(before._id)]))[0];
}

// ---------- API nhân viên (MONITOR / RESPONDER) — kiểm tra vòng "Chờ kiểm tra" ----------
// MONITOR: chỉ vòng của NCT được phân công cho mình (Elder.assignedTo). RESPONDER: mọi vòng chờ kiểm tra.

function requireStaff(user) {
  if (!['MONITOR', 'RESPONDER'].includes(user.role)) throw new AppError('FORBIDDEN');
}

// GET /wearable-checks → vòng đang PENDING_CHECK mình được xử lý: mã, NCT (tên, địa chỉ, SĐT), lần cuối có tín hiệu, lần báo đang mở
async function staffList(user) {
  requireStaff(user);
  let bands = await Wearable.find({ status: 'PENDING_CHECK' }).sort({ lastSeenAt: 1 });
  const elders = await Elder.find({ _id: { $in: bands.map((b) => b.elderId) } });
  const elderOf = new Map(elders.map((e) => [e.id, e]));
  if (user.role === 'MONITOR') bands = bands.filter((b) => String(elderOf.get(String(b.elderId))?.assignedTo) === user.id);
  const reports = await WearableReport.find({ wearableId: { $in: bands.map((b) => b._id) }, status: 'OPEN' });
  const reportOf = new Map(reports.map((r) => [r.wearableId.toString(), r]));
  return bands.map((b) => {
    const e = elderOf.get(String(b.elderId));
    const r = reportOf.get(b.id);
    return {
      ...toWearable(b),
      elder: e ? { id: e.id, fullName: e.fullName, address: e.address, phone: e.phone || null } : null,
      report: r ? { id: r.id, message: r.message, createdAt: r.createdAt } : null,
    };
  });
}

// PUT /wearable-checks/:wearableId { status: ASSIGNED | BROKEN | LOST, reason, note? } → Wearable
// Chỉ từ PENDING_CHECK: ASSIGNED = đã khắc phục (giữ NCT); BROKEN / LOST = gỡ khỏi NCT. reason bắt buộc (≤ 200), note ≤ 500.
// Đóng lần báo đang mở (RESOLVED). Ghi lịch sử, báo Admin tải lại (socket 'wearable.updated').
async function staffUpdate(user, wearableId, { status, reason, note } = {}) {
  requireStaff(user);
  check.throwIfInvalid({
    status: status ? check.oneOf(status, WEARABLE_CHECK_RESULTS) : 'Vui lòng chọn trạng thái mới',
    reason: textError(reason, { required: true, max: REASON_MAX, label: 'Lý do' }),
    note: textError(note, { required: false, max: NOTE_MAX, label: 'Ghi chú' }),
  });
  if (!mongoose.isValidObjectId(wearableId)) throw new AppError('NOT_FOUND');
  const band = await Wearable.findById(wearableId);
  if (!band) throw new AppError('NOT_FOUND');
  if (user.role === 'MONITOR') {
    const elder = band.elderId ? await Elder.findById(band.elderId) : null;
    if (!elder || String(elder.assignedTo) !== user.id) throw new AppError('FORBIDDEN');
  }
  const update = status === 'ASSIGNED' ? { $set: { status } } : { $set: { status }, $unset: { elderId: 1 } };
  const before = await Wearable.findOneAndUpdate({ _id: band._id, status: 'PENDING_CHECK' }, update);
  if (!before) throw new AppError('VALIDATION_ERROR', { details: [{ field: 'status', message: 'Vòng không ở trạng thái "Chờ kiểm tra"' }] });
  await logEvent(before._id, CHECK_EVENTS[status], {
    fromStatus: 'PENDING_CHECK',
    toStatus: status,
    elderId: before.elderId,
    reason: reason.trim(),
    note: (note || '').trim(),
    user,
  });
  await WearableReport.updateMany(
    { wearableId: before._id, status: 'OPEN' },
    { $set: { status: 'RESOLVED', resolvedAt: new Date(), resolvedBy: user._id, resolution: status } },
  );
  emitUpdated(before._id);
  return toWearable(await Wearable.findById(before._id));
}

module.exports = {
  toWearable,
  assignedOf,
  release,
  pair,
  unpair,
  autoPendingCheck,
  adminList,
  adminCreate,
  adminUpdate,
  adminReport,
  adminReports,
  adminDetail,
  adminUpdateModel,
  staffList,
  staffUpdate,
};
