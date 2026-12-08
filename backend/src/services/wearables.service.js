// Nghiệp vụ vòng tay. Hiện có phần Admin (FR-63: api-spec #69–#71).
// shortcut: chưa có ghép / gỡ vòng của người thân (#27, #28) — thêm khi làm FR-14.
const mongoose = require('mongoose');
const C = require('../config/constants');
const Wearable = require('../models/Wearable.model');
const Elder = require('../models/Elder.model');
const { AppError } = require('../utils/errors');
const { WEARABLE_STATUS } = require('../utils/enums');
const check = require('../utils/validators');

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

// #70 POST /admin/wearables { code, model } → 201 Wearable. Mã viết hoa, 3–20 ký tự chữ / số / gạch ngang (≤ 20 byte BLE).
async function adminCreate(user, { code, model } = {}) {
  requireAdmin(user);
  const c = typeof code === 'string' ? code.trim().toUpperCase() : '';
  check.throwIfInvalid({
    code: /^[A-Z0-9-]{3,20}$/.test(c) ? null : 'Mã vòng 3–20 ký tự, chỉ chữ, số và dấu -',
    model: typeof model === 'string' && model.trim() && model.trim().length <= 100 ? null : 'Model bắt buộc, tối đa 100 ký tự',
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

module.exports = { toWearable, adminList, adminCreate, adminUpdate };
