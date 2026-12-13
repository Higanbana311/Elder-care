// Nghiệp vụ vòng tay: người thân ghép / gỡ (FR-14: api-spec #27, #28), Admin quản lý kho (FR-63: #69–#71).
const mongoose = require('mongoose');
const C = require('../config/constants');
const Wearable = require('../models/Wearable.model');
const Elder = require('../models/Elder.model');
const { AppError } = require('../utils/errors');
const { WEARABLE_STATUS } = require('../utils/enums');
const { canAccessElder } = require('../utils/access');
const check = require('../utils/validators');
const billingService = require('./billing.service');

// action → { từ trạng thái, sang trạng thái } (LLD §5.2: IN_STOCK → ASSIGNED → IN_STOCK; mọi trạng thái → BROKEN)
const ACTIONS = {
  MARK_BROKEN: { from: ['IN_STOCK', 'ASSIGNED'], to: 'BROKEN' },
  RECALL: { from: ['ASSIGNED'], to: 'IN_STOCK' },
  RESTOCK: { from: ['BROKEN'], to: 'IN_STOCK' },
};

function requireAdmin(user) {
  if (user.role !== 'ADMIN') throw new AppError('FORBIDDEN');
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

async function withElders(list) {
  const elders = await Elder.find({ _id: { $in: list.map((w) => w.elderId).filter(Boolean) } });
  const name = new Map(elders.map((e) => [e.id, e.fullName]));
  return list.map((w) => {
    const id = w.elderId ? w.elderId.toString() : null;
    return { ...toWearable(w), elder: id ? { id, fullName: name.get(id) || null } : null };
  });
}

// ---------- Dùng chung ----------

// Vòng đang gán cho NCT (document) hoặc null
function assignedOf(elderId) {
  return Wearable.findOne({ elderId, status: 'ASSIGNED' });
}

// Gỡ vòng khỏi NCT, vòng về kho (người thân gỡ ở F13, NCT bị xóa — QT-12)
function release(elderId) {
  return Wearable.findOneAndUpdate({ elderId, status: 'ASSIGNED' }, { $set: { status: 'IN_STOCK' }, $unset: { elderId: 1 } });
}

// ---------- API người thân ----------

// #27 POST /elders/:id/wearable { wearableCode } → 201 Wearable. Cần Advanced còn hiệu lực (FR-14).
// Lấy vòng bằng một lệnh có điều kiện (IN_STOCK → ASSIGNED): hai người cùng ghép một vòng chỉ một người được.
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
      { $set: { status: 'ASSIGNED', elderId: elder._id, offlineNotified: false }, $unset: { battery: 1, worn: 1, lastSeenAt: 1, lowBatteryNotifiedAt: 1 } },
      { new: true },
    );
    if (!w) throw new AppError('WEARABLE_NOT_AVAILABLE');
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
  if (!(await release(elder._id))) throw new AppError('NOT_FOUND');
}

// ---------- API Admin ----------

// #69 GET /admin/wearables?status=&q= [P] → Wearable + elder. q tìm theo mã vòng.
async function adminList(user, query = {}) {
  requireAdmin(user);
  const { status, q } = query;
  check.throwIfInvalid({ status: check.oneOf(status || null, WEARABLE_STATUS) });
  const { page, size, skip } = check.readPage(query);
  const filter = {};
  if (status) filter.status = status;
  if (q && q.trim()) filter.code = new RegExp(check.escapeRegex(q.trim()), 'i');
  const [list, total] = await Promise.all([
    Wearable.find(filter).sort({ code: 1 }).skip(skip).limit(size),
    Wearable.countDocuments(filter),
  ]);
  return { items: await withElders(list), page, size, total };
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
    return toWearable(await Wearable.create({ code: c, model: model.trim() }));
  } catch (err) {
    if (err.code !== 11000) throw err;
    throw new AppError('VALIDATION_ERROR', { details: [{ field: 'code', message: 'Mã vòng đã có trong kho' }] });
  }
}

// #71 PUT /admin/wearables/:id { action: MARK_BROKEN|RECALL|RESTOCK } → Wearable.
// Đánh dấu hỏng / thu hồi đều gỡ khỏi NCT. Cập nhật có điều kiện: trạng thái vừa đổi → VALIDATION_ERROR.
async function adminUpdate(user, wearableId, { action } = {}) {
  requireAdmin(user);
  check.throwIfInvalid({ action: action ? check.oneOf(action, Object.keys(ACTIONS)) : 'Vui lòng chọn thao tác' });
  if (!mongoose.isValidObjectId(wearableId)) throw new AppError('NOT_FOUND');
  const { from, to } = ACTIONS[action];
  const updated = await Wearable.findOneAndUpdate(
    { _id: wearableId, status: { $in: from } },
    { $set: { status: to }, $unset: { elderId: 1 } },
    { new: true },
  );
  if (!updated) {
    if (!(await Wearable.exists({ _id: wearableId }))) throw new AppError('NOT_FOUND');
    throw new AppError('VALIDATION_ERROR', { details: [{ field: 'action', message: 'Vòng tay không ở trạng thái phù hợp' }] });
  }
  return (await withElders([updated]))[0];
}

// #71b PATCH /admin/wearables/:id { model } → Wearable. Chỉ sửa model (nhập sai lúc nhập kho);
// mã vòng không đổi được vì in trên hộp và là tên quảng bá BLE. Sửa được ở mọi trạng thái, không gỡ khỏi NCT.
async function adminUpdateModel(user, wearableId, { model } = {}) {
  requireAdmin(user);
  check.throwIfInvalid({ model: modelError(model) });
  if (!mongoose.isValidObjectId(wearableId)) throw new AppError('NOT_FOUND');
  const updated = await Wearable.findByIdAndUpdate(wearableId, { $set: { model: model.trim() } }, { new: true });
  if (!updated) throw new AppError('NOT_FOUND');
  return (await withElders([updated]))[0];
}

module.exports = { toWearable, assignedOf, release, pair, unpair, adminList, adminCreate, adminUpdate, adminUpdateModel };
