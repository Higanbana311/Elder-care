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
const { WEARABLE_STATUS, WEARABLE_ATTACHED, WEARABLE_CHECK_RESULTS, WEARABLE_REPORT_ACTIVE } = require('../utils/enums');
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
  const reports = await WearableReport.find({ wearableId: { $in: list.map((w) => w._id) }, status: { $in: WEARABLE_REPORT_ACTIVE } });
  const reportOf = new Map(reports.map((r) => [r.wearableId.toString(), r]));
  const names = await namesOf([...elders.map((e) => e.assignedTo), ...reports.flatMap((r) => [r.monitorId, r.responderId])]);
  const who = (id) => (id ? { id: id.toString(), fullName: names.get(id.toString()) || null } : null);
  return list.map((w) => {
    const e = w.elderId ? elderOf.get(w.elderId.toString()) : null;
    const r = reportOf.get(w.id);
    return {
      ...toWearable(w),
      elder: w.elderId ? { id: w.elderId.toString(), fullName: e ? e.fullName : null } : null,
      monitor: e ? who(e.assignedTo) : null,
      // status: OPEN (chờ NV tiếp nhận) · ACCEPTED (đã tiếp nhận) · DISPATCHED (đã điều NV hiện trường — responder)
      openReport: r ? { id: r.id, createdAt: r.createdAt, status: r.status, monitor: who(r.monitorId), responder: who(r.responderId) } : null,
    };
  });
}

// Báo các CMS Admin đang mở tải lại (bảng vòng tay, chi tiết) và CMS của NV theo dõi phụ trách NCT (C04, Thiết bị cần xử lý).
// elderId: NCT của vòng (truyền khi vòng vừa bị gỡ khỏi NCT); trống thì đọc từ vòng. Không chờ, lỗi chỉ ghi log.
function emitUpdated(wearableId, elderId) {
  (async () => {
    const eid = elderId || (await Wearable.findById(wearableId))?.elderId;
    const elder = eid ? await Elder.findById(eid) : null;
    socket.emitWearableUpdated(wearableId, elder?.assignedTo);
  })().catch((err) => console.error('wearable.updated:', err.message));
}

// Báo NV hiện trường đang được điều (nếu có) rằng việc kiểm tra vòng đã thôi giao cho họ
function notifyCancelled(report, elderId) {
  if (!report?.responderId) return null;
  return notifications.notify([report.responderId], 'WEARABLE_CHECK_CANCELLED', report._id, { elderId });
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
    const active = await WearableReport.findOneAndUpdate(
      { wearableId: w._id, status: { $in: WEARABLE_REPORT_ACTIVE } },
      { $set: { status: 'RESOLVED', resolvedAt: new Date(), reason: user ? 'Người thân gỡ vòng' : 'Xóa hồ sơ NCT' } },
    );
    await notifyCancelled(active, elderId);
    emitUpdated(w._id, elderId);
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
        $unset: { battery: 1, worn: 1, lastSeenAt: 1, checkedAt: 1, lowBatteryNotifiedAt: 1, notWornSince: 1, notWornAlertedAt: 1, notWornAlertCount: 1 },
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
// Vòng chưa từng có tín hiệu (lastSeenAt trống) không xét. NV vừa đánh dấu "Đã khắc phục" (checkedAt) → đợi thêm
// PENDING_CHECK_AFTER_HOURS tính từ lúc đó (vd hết pin, người thân đang sạc), không chuyển lại ngay ở lượt job kế.
// Cập nhật có điều kiện: hai lần chạy chồng nhau chỉ chuyển 1 lần. Trả số vòng vừa chuyển.
async function autoPendingCheck() {
  const cutoff = new Date(Date.now() - PENDING_CHECK_MS);
  const due = { status: 'ASSIGNED', lastSeenAt: { $lt: cutoff }, $or: [{ checkedAt: null }, { checkedAt: { $lt: cutoff } }] };
  const bands = await Wearable.find(due);
  let moved = 0;
  for (const b of bands) {
    const r = await Wearable.updateOne({ _id: b._id, ...due }, { $set: { status: 'PENDING_CHECK' } });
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

// #70b POST /admin/wearables/import { items: [{ row?, code, model }], dryRun? } — nhập nhiều vòng từ file Excel (CMS đọc file).
//   Kiểm từng dòng: mã đúng mẫu, model bắt buộc, không trùng trong file, chưa có trong kho. dryRun = chỉ kiểm, không lưu
//   (CMS xem trước). Dòng lỗi bỏ qua, dòng hợp lệ vẫn nhập. Tối đa IMPORT_MAX dòng một lần.
//   → { items: [{ row, code, model, ok, created, error }], valid, invalid, created }
const IMPORT_MAX = 500;
async function adminImport(user, { items, dryRun } = {}) {
  requireAdmin(user);
  if (!Array.isArray(items) || items.length === 0 || items.length > IMPORT_MAX) {
    throw new AppError('VALIDATION_ERROR', { details: [{ field: 'items', message: `File cần có 1–${IMPORT_MAX} dòng vòng tay` }] });
  }
  const rows = items.map((it, i) => {
    const code = typeof it?.code === 'string' || typeof it?.code === 'number' ? String(it.code).trim().toUpperCase() : '';
    const model = typeof it?.model === 'string' || typeof it?.model === 'number' ? String(it.model).trim() : '';
    let error = null;
    if (!code) error = 'Thiếu mã vòng';
    else if (!/^[A-Z0-9-]{3,20}$/.test(code)) error = 'Mã vòng 3–20 ký tự, chỉ chữ, số và dấu -';
    else if (modelError(model)) error = modelError(model);
    return { row: Number.isInteger(it?.row) ? it.row : i + 1, code, model, error };
  });
  // Trùng trong file: dòng sau báo lỗi, dòng đầu vẫn nhập
  const seen = new Map();
  for (const r of rows) {
    if (r.error) continue;
    if (seen.has(r.code)) r.error = `Trùng mã với dòng ${seen.get(r.code)} trong file`;
    else seen.set(r.code, r.row);
  }
  const existing = new Set(await Wearable.find({ code: { $in: [...seen.keys()] } }).distinct('code'));
  for (const r of rows) if (!r.error && existing.has(r.code)) r.error = 'Mã vòng đã có trong kho';

  let created = 0;
  let lastId = null;
  for (const r of rows) {
    r.created = false;
    if (r.error || dryRun) continue;
    try {
      lastId = (await adminCreate(user, { code: r.code, model: r.model })).id;
      r.created = true;
      created++;
    } catch (err) {
      r.error = err.details?.[0]?.message || err.message; // vd vừa có người nhập cùng mã
    }
  }
  if (lastId) socket.emitWearableUpdated(lastId); // bảng kho của Admin khác tự tải lại (vòng mới chưa gán NCT)
  const out = rows.map((r) => ({ row: r.row, code: r.code, model: r.model, ok: !r.error, created: r.created, error: r.error }));
  const valid = out.filter((r) => r.ok).length;
  return { items: out, valid, invalid: out.length - valid, created };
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
  emitUpdated(before._id, before.elderId);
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
  const ids = reports.flatMap((r) => [r.monitorId, r.createdBy, r.resolvedBy, r.responderId]).filter(Boolean).map(String);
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
    acceptedAt: r.acceptedAt || null,
    responder: who(r.responderId),
    dispatchedAt: r.dispatchedAt || null,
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
// Luồng: Admin báo (OPEN) → NV theo dõi phụ trách NCT tiếp nhận (ACCEPTED) → điều NV hiện trường (DISPATCHED)
// → NV hiện trường (hoặc NV theo dõi tự xử lý, vd gọi người thân biết chỉ hết pin) cập nhật vòng → RESOLVED.
// MONITOR: chỉ vòng của NCT được phân công cho mình (Elder.assignedTo).
// RESPONDER: chỉ vòng đang được điều cho mình. Điều đi không chuyển NV hiện trường sang Bận (cứu hộ vẫn ưu tiên).

function requireStaff(user) {
  if (!['MONITOR', 'RESPONDER'].includes(user.role)) throw new AppError('FORBIDDEN');
}

function requireMonitor(user) {
  if (user.role !== 'MONITOR') throw new AppError('FORBIDDEN');
}

const reportError = (message) => new AppError('VALIDATION_ERROR', { details: [{ field: 'report', message }] });

// Vòng PENDING_CHECK của NCT do NV theo dõi này phụ trách + lần báo chưa xong (có thể null) → { band, elder, report }
async function monitorBand(user, wearableId) {
  requireMonitor(user);
  if (!mongoose.isValidObjectId(wearableId)) throw new AppError('NOT_FOUND');
  const band = await Wearable.findById(wearableId);
  if (!band) throw new AppError('NOT_FOUND');
  const elder = band.elderId ? await Elder.findById(band.elderId) : null;
  if (!elder || String(elder.assignedTo) !== user.id) throw new AppError('FORBIDDEN');
  if (band.status !== 'PENDING_CHECK') {
    throw new AppError('VALIDATION_ERROR', { details: [{ field: 'status', message: 'Vòng không ở trạng thái "Chờ kiểm tra"' }] });
  }
  const report = await WearableReport.findOne({ wearableId: band._id, status: { $in: WEARABLE_REPORT_ACTIVE } });
  return { band, elder, report };
}

// GET /wearable-checks → vòng đang PENDING_CHECK mình được xử lý (NV theo dõi: cũ nhất trước):
// mã, pin, lần cuối có tín hiệu, NCT (tên, địa chỉ, SĐT), người thân (tên, SĐT), lần báo chưa xong (trạng thái, NV hiện trường)
async function staffList(user) {
  requireStaff(user);
  let bands;
  let reports;
  if (user.role === 'RESPONDER') {
    reports = await WearableReport.find({ responderId: user._id, status: 'DISPATCHED' });
    bands = await Wearable.find({ _id: { $in: reports.map((r) => r.wearableId) }, status: 'PENDING_CHECK' }).sort({ lastSeenAt: 1 });
  } else {
    const mine = await Elder.find({ assignedTo: user._id }).distinct('_id');
    bands = await Wearable.find({ status: 'PENDING_CHECK', elderId: { $in: mine } }).sort({ lastSeenAt: 1 });
    reports = await WearableReport.find({ wearableId: { $in: bands.map((b) => b._id) }, status: { $in: WEARABLE_REPORT_ACTIVE } });
  }
  const elders = await Elder.find({ _id: { $in: bands.map((b) => b.elderId) } });
  const elderOf = new Map(elders.map((e) => [e.id, e]));
  const families = await User.find({ _id: { $in: elders.map((e) => e.familyId).filter(Boolean) } });
  const familyPhone = new Map(families.map((f) => [f.id, f.phone]));
  const reportOf = new Map(reports.map((r) => [r.wearableId.toString(), r]));
  const ids = [...reports.flatMap((r) => [r.responderId, r.monitorId]), ...elders.map((e) => e.familyId)];
  const names = await namesOf(ids);
  const responderPhone = new Map((await User.find({ _id: { $in: reports.map((r) => r.responderId).filter(Boolean) } })).map((u) => [u.id, u.phone]));
  const who = (id, phones) => (id ? { id: id.toString(), fullName: names.get(id.toString()) || null, phone: phones.get(id.toString()) || null } : null);
  return bands.map((b) => {
    const e = elderOf.get(String(b.elderId));
    const r = reportOf.get(b.id);
    return {
      ...toWearable(b),
      elder: e ? { id: e.id, fullName: e.fullName, address: e.address, phone: e.phone || null } : null,
      family: e ? who(e.familyId, familyPhone) : null,
      report: r
        ? {
            id: r.id,
            message: r.message,
            status: r.status,
            createdAt: r.createdAt,
            acceptedAt: r.acceptedAt || null,
            dispatchedAt: r.dispatchedAt || null,
            responder: who(r.responderId, responderPhone),
          }
        : null,
    };
  });
}

// GET /wearable-checks/history?result=&from=&to=&page=&size= → { items, page, size, total } — tab "Đã xử lý" (mới xong trước).
// NV theo dõi: lần báo đã xong của NCT mình phụ trách hoặc mình đã nhận. NV hiện trường: lần mình đã cập nhật vòng.
// result: ASSIGNED / BROKEN / LOST, hoặc REMOVED = vòng bị gỡ khỏi NCT trước khi kiểm tra xong (người thân gỡ, xóa NCT).
// from / to lọc theo lúc xong.
async function staffHistory(user, query = {}) {
  requireStaff(user);
  const { result, from, to } = query;
  check.throwIfInvalid({
    result: check.oneOf(result || null, [...WEARABLE_CHECK_RESULTS, 'REMOVED']),
    from: from && isNaN(new Date(from)) ? 'Thời điểm không hợp lệ' : null,
    to: to && isNaN(new Date(to)) ? 'Thời điểm không hợp lệ' : null,
  });
  const { page, size, skip } = check.readPage(query);
  const conds = [{ status: 'RESOLVED' }];
  if (user.role === 'RESPONDER') {
    conds.push({ resolvedBy: user._id });
  } else {
    const mine = await Elder.find({ assignedTo: user._id }).distinct('_id');
    conds.push({ $or: [{ elderId: { $in: mine } }, { monitorId: user._id }] });
  }
  if (result) conds.push({ resolution: result === 'REMOVED' ? null : result });
  if (from) conds.push({ resolvedAt: { $gte: new Date(from) } });
  if (to) conds.push({ resolvedAt: { $lte: new Date(to) } });
  const filter = { $and: conds };
  const [reports, total] = await Promise.all([
    WearableReport.find(filter).sort({ resolvedAt: -1 }).skip(skip).limit(size),
    WearableReport.countDocuments(filter),
  ]);
  const [bands, elders, base] = await Promise.all([
    Wearable.find({ _id: { $in: reports.map((r) => r.wearableId) } }),
    Elder.find({ _id: { $in: reports.map((r) => r.elderId) } }),
    toReports(reports),
  ]);
  const codeOf = new Map(bands.map((b) => [b.id, b.code]));
  const elderOf = new Map(elders.map((e) => [e.id, e.fullName]));
  const items = await Promise.all(
    reports.map(async (r, i) => {
      let { reason, note } = r;
      if (reason === undefined && r.resolvedAt) {
        // Lần báo xong trước khi có trường reason: lấy từ lịch sử vòng ghi cùng lúc
        const t = r.resolvedAt.getTime();
        const ev = await WearableEvent.findOne({ wearableId: r.wearableId, createdAt: { $gte: new Date(t - 5000), $lte: new Date(t + 5000) } }).sort({ createdAt: -1 });
        ({ reason, note } = ev || {});
      }
      return {
        ...base[i],
        wearable: { id: r.wearableId.toString(), code: codeOf.get(r.wearableId.toString()) || null },
        elder: { id: r.elderId.toString(), fullName: elderOf.get(r.elderId.toString()) || null },
        reason: reason || null,
        note: note || null,
      };
    }),
  );
  return { items, page, size, total };
}

// GET /wearable-checks/responders → NV hiện trường đang hoạt động (Rảnh trước) + số vòng đang được điều cho họ — hộp chọn ở CMS
async function staffResponders(user) {
  requireMonitor(user);
  const users = await User.find({ role: 'RESPONDER', status: 'ACTIVE' });
  const names = await namesOf(users.map((u) => u._id));
  const counts = await WearableReport.aggregate([
    { $match: { status: 'DISPATCHED', responderId: { $in: users.map((u) => u._id) } } },
    { $group: { _id: '$responderId', n: { $sum: 1 } } },
  ]);
  const countOf = new Map(counts.map((c) => [c._id.toString(), c.n]));
  return users
    .map((u) => ({ id: u.id, fullName: names.get(u.id) || null, phone: u.phone, availability: u.availability || 'AVAILABLE', activeChecks: countOf.get(u.id) || 0 }))
    .sort((a, b) => (a.availability === 'AVAILABLE' ? 0 : 1) - (b.availability === 'AVAILABLE' ? 0 : 1) || a.activeChecks - b.activeChecks);
}

// POST /wearable-checks/:wearableId/accept → Report. Chỉ NV theo dõi phụ trách; lần báo phải đang OPEN (Admin đã báo).
async function staffAccept(user, wearableId) {
  const { band, report } = await monitorBand(user, wearableId);
  if (!report) throw reportError('Admin chưa báo nhân viên trực cho vòng này');
  const updated = await WearableReport.findOneAndUpdate(
    { _id: report._id, status: 'OPEN' },
    { $set: { status: 'ACCEPTED', acceptedAt: new Date(), monitorId: user._id } },
    { new: true },
  );
  if (!updated) throw reportError('Đã tiếp nhận rồi');
  emitUpdated(band._id);
  return (await toReports([updated]))[0];
}

// POST /wearable-checks/:wearableId/dispatch { responderId } → Report. Điều (hoặc đổi) NV hiện trường; chưa tiếp nhận thì
// tự tiếp nhận luôn. Không đổi Rảnh / Bận của NV hiện trường. Đổi người → báo người cũ đã huỷ.
async function staffDispatch(user, wearableId, { responderId } = {}) {
  check.throwIfInvalid({ responderId: mongoose.isValidObjectId(responderId) ? null : 'Vui lòng chọn nhân viên hiện trường' });
  const { band, elder, report } = await monitorBand(user, wearableId);
  if (!report) throw reportError('Admin chưa báo nhân viên trực cho vòng này');
  const responder = await User.findOne({ _id: responderId, role: 'RESPONDER', status: 'ACTIVE' });
  if (!responder) throw new AppError('VALIDATION_ERROR', { details: [{ field: 'responderId', message: 'Nhân viên hiện trường không hợp lệ' }] });
  if (report.status === 'DISPATCHED' && report.responderId.equals(responder._id)) throw reportError('Đã điều nhân viên này rồi');
  const now = new Date();
  const updated = await WearableReport.findOneAndUpdate(
    { _id: report._id, status: report.status, responderId: report.responderId ?? null },
    {
      $set: {
        status: 'DISPATCHED',
        responderId: responder._id,
        dispatchedAt: now,
        dispatchedBy: user._id,
        monitorId: user._id,
        acceptedAt: report.acceptedAt || now,
      },
    },
    { new: true },
  );
  if (!updated) throw reportError('Lần báo vừa thay đổi, hãy tải lại');
  await notifyCancelled(report, elder._id); // người cũ (nếu đổi người)
  await notifications.notify([responder._id], 'WEARABLE_CHECK_ASSIGNED', updated._id, { elderId: elder._id, device: `Vòng ${band.code}` });
  emitUpdated(band._id);
  return (await toReports([updated]))[0];
}

// POST /wearable-checks/:wearableId/cancel-dispatch → Report. Huỷ điều: DISPATCHED → ACCEPTED, báo NV hiện trường.
async function staffCancelDispatch(user, wearableId) {
  const { band, elder, report } = await monitorBand(user, wearableId);
  if (!report || report.status !== 'DISPATCHED') throw reportError('Chưa điều nhân viên hiện trường');
  const updated = await WearableReport.findOneAndUpdate(
    { _id: report._id, status: 'DISPATCHED', responderId: report.responderId },
    { $set: { status: 'ACCEPTED' }, $unset: { responderId: 1, dispatchedAt: 1, dispatchedBy: 1 } },
    { new: true },
  );
  if (!updated) throw reportError('Lần báo vừa thay đổi, hãy tải lại');
  await notifyCancelled(report, elder._id);
  emitUpdated(band._id);
  return (await toReports([updated]))[0];
}

// PUT /wearable-checks/:wearableId { status: ASSIGNED | BROKEN | LOST, reason, note? } → Wearable
// Chỉ từ PENDING_CHECK: ASSIGNED = đã khắc phục (giữ NCT); BROKEN / LOST = gỡ khỏi NCT. reason bắt buộc (≤ 200), note ≤ 500.
// NV theo dõi phụ trách: luôn được (tự xử lý không cần cử người). NV hiện trường: chỉ vòng đang được điều cho mình.
// Đóng lần báo chưa xong (RESOLVED), ghi lịch sử, báo Admin + NV theo dõi tải lại, báo người thân; NV theo dõi tự đóng
// khi đã điều người → báo NV hiện trường đã huỷ.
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
  const report = await WearableReport.findOne({ wearableId: band._id, status: { $in: WEARABLE_REPORT_ACTIVE } });
  if (user.role === 'MONITOR') {
    const elder = band.elderId ? await Elder.findById(band.elderId) : null;
    if (!elder || String(elder.assignedTo) !== user.id) throw new AppError('FORBIDDEN');
  } else if (!report || report.status !== 'DISPATCHED' || !report.responderId.equals(user._id)) {
    throw new AppError('FORBIDDEN');
  }
  // Đã khắc phục: ghi checkedAt để job 24 giờ không đẩy vòng về Chờ kiểm tra khi vòng chưa kịp gửi dữ liệu lại
  const update = status === 'ASSIGNED' ? { $set: { status, checkedAt: new Date() } } : { $set: { status }, $unset: { elderId: 1, checkedAt: 1 } };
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
    { wearableId: before._id, status: { $in: WEARABLE_REPORT_ACTIVE } },
    { $set: { status: 'RESOLVED', resolvedAt: new Date(), resolvedBy: user._id, resolution: status, reason: reason.trim(), note: (note || '').trim() } },
  );
  if (report && user.role === 'MONITOR') await notifyCancelled(report, before.elderId);
  const elder = await Elder.findById(before.elderId);
  if (elder?.familyId) {
    await notifications.notify([elder.familyId], 'WEARABLE_CHECK_DONE', elder._id, { elderId: elder._id, result: status }); // refId = NCT → F06
  }
  emitUpdated(before._id, before.elderId);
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
  adminImport,
  adminUpdate,
  adminReport,
  adminReports,
  adminDetail,
  adminUpdateModel,
  staffList,
  staffHistory,
  staffUpdate,
  staffResponders,
  staffAccept,
  staffDispatch,
  staffCancelDispatch,
};
