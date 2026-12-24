// Nghiệp vụ mã giảm giá: #117 (F29 chọn mã), #118–#120 (C18 Admin quản lý).
// billing.service gọi 2 hàm ở đây: findUsable() lúc tạo đơn (#33) và markUsed() lúc đơn được thanh toán (IPN).
// File này KHÔNG require billing.service, để hai file không gọi vòng nhau.
const mongoose = require('mongoose');
const C = require('../config/constants');
const Voucher = require('../models/Voucher.model');
const ServicePackage = require('../models/ServicePackage.model');
const Payment = require('../models/Payment.model');
const { AppError } = require('../utils/errors');
const { VOUCHER_TYPES } = require('../utils/enums');
const check = require('../utils/validators');

// ---------- Hàm phụ ----------

function requireAdmin(user) {
  if (user.role !== 'ADMIN') throw new AppError('FORBIDDEN');
}

const toVoucher = (v) => ({
  id: v.id,
  code: v.code,
  description: v.description,
  type: v.type,
  value: v.value,
  minAmount: v.minAmount,
  startDate: v.startDate,
  endDate: v.endDate,
  usageLimit: v.usageLimit,
  usedCount: v.usedCount,
  active: v.active,
  createdAt: v.createdAt,
});

// Chữ người dùng gửi lên → dạng lưu trong database: bỏ khoảng trắng 2 đầu, viết hoa
const normalizeCode = (code) => (typeof code === 'string' ? code.trim().toUpperCase() : code);

// ---------- Tính tiền (chỗ duy nhất, #117 và #33 cùng dùng) ----------

// Gói giá price, dùng mã voucher → { discount, finalAmount }. Không giảm được đồng nào → null.
//   PERCENT: phần trăm của giá gói, làm tròn xuống đồng · AMOUNT: trừ thẳng số tiền
//   Số phải trả không thấp hơn MIN_PAY_AMOUNT: giảm quá tay thì chỉ giảm tới mức đó.
function calcDiscount(voucher, price) {
  const wanted = voucher.type === 'PERCENT' ? Math.floor((price * voucher.value) / 100) : voucher.value;
  const discount = Math.min(wanted, price - C.MIN_PAY_AMOUNT);
  if (discount <= 0) return null;
  return { discount, finalAmount: price - discount };
}

// Mã còn dùng được lúc này không: đang bật, trong thời hạn, còn lượt, gói đủ giá tối thiểu
function isOpen(voucher, price) {
  const now = new Date();
  return (
    voucher.active && voucher.startDate <= now && voucher.endDate >= now && voucher.usedCount < voucher.usageLimit && price >= voucher.minAmount
  );
}

// ---------- billing.service gọi ----------

// #33 tạo đơn: mã người mua gửi lên → { voucher, discount, finalAmount }. Không dùng được vì bất cứ lý do gì → VOUCHER_INVALID.
async function findUsable(user, code, price) {
  const voucher = typeof code === 'string' ? await Voucher.findOne({ code: normalizeCode(code) }) : null;
  if (!voucher || !isOpen(voucher, price)) throw new AppError('VOUCHER_INVALID');
  // Mỗi người dùng một mã 1 lần, chỉ tính đơn đã trả tiền
  if (await Payment.exists({ userId: user._id, voucherId: voucher._id, status: 'PAID' })) throw new AppError('VOUCHER_INVALID');
  const result = calcDiscount(voucher, price);
  if (!result) throw new AppError('VOUCHER_INVALID');
  return { voucher, ...result };
}

// IPN: đơn vừa thành PAID → tính 1 lượt. Chạy trong transaction của applyIpn().
async function markUsed(voucherId, session) {
  await Voucher.updateOne({ _id: voucherId }, { $inc: { usedCount: 1 } }, { session });
}

// ---------- API người thân ----------

// #117 GET /vouchers/available?packageId= → [{ code, description, discount, finalAmount, endDate }], giảm nhiều nhất trước
async function listAvailable(user, { packageId } = {}) {
  if (user.role !== 'FAMILY') throw new AppError('FORBIDDEN');
  check.throwIfInvalid({ packageId: mongoose.isValidObjectId(packageId) ? null : 'Vui lòng chọn gói' });
  const pkg = await ServicePackage.findById(packageId);
  if (!pkg || !pkg.active) throw new AppError('PACKAGE_INACTIVE');

  const vouchers = await Voucher.find({ active: true, endDate: { $gte: new Date() } });
  const usedIds = await Payment.find({ userId: user._id, status: 'PAID', voucherId: { $ne: null } }).distinct('voucherId');
  const used = new Set(usedIds.map((id) => id.toString()));

  const result = [];
  for (const v of vouchers) {
    if (!isOpen(v, pkg.price) || used.has(v.id)) continue;
    const money = calcDiscount(v, pkg.price);
    if (money) result.push({ code: v.code, description: v.description, ...money, endDate: v.endDate });
  }
  return result.sort((a, b) => b.discount - a.discount);
}

// ---------- API Admin (C18) ----------

// Kiểm form C18. editing = sửa: không nhận code (chữ của mã cố định sau khi tạo)
function readInput(body = {}, editing = false) {
  const { description, type, value, startDate, endDate, usageLimit } = body;
  const code = normalizeCode(body.code);
  const minAmount = body.minAmount ?? 0;
  const active = body.active ?? true;
  const start = new Date(startDate);
  const end = new Date(endDate);
  const badDate = (raw, d) => (!raw || isNaN(d) ? 'Vui lòng chọn ngày' : null);

  let valueError = null;
  if (type === 'PERCENT') valueError = Number.isInteger(value) && value >= 1 && value <= 90 ? null : 'Phần trăm giảm từ 1 đến 90';
  if (type === 'AMOUNT') valueError = check.money(value);

  check.throwIfInvalid({
    code: editing || (typeof code === 'string' && /^[A-Z0-9]{4,20}$/.test(code)) ? null : 'Mã từ 4–20 ký tự, chỉ gồm chữ không dấu và số',
    description:
      typeof description === 'string' && description.trim().length >= 1 && description.trim().length <= 200 ? null : 'Mô tả từ 1–200 ký tự',
    type: type ? check.oneOf(type, VOUCHER_TYPES) : 'Vui lòng chọn kiểu giảm',
    value: valueError,
    minAmount: Number.isInteger(minAmount) && minAmount >= 0 && minAmount <= 100000000 ? null : 'Giá gói tối thiểu từ 0 đến 100.000.000 đ',
    startDate: badDate(startDate, start),
    endDate: badDate(endDate, end) || (start < end || isNaN(start) ? null : 'Ngày kết thúc phải sau ngày bắt đầu'),
    usageLimit: Number.isInteger(usageLimit) && usageLimit >= 1 ? null : 'Số lượt phải là số nguyên từ 1',
    active: typeof active === 'boolean' ? null : 'Vui lòng chọn bật / tắt',
  });

  const data = { description: description.trim(), type, value, minAmount, startDate: start, endDate: end, usageLimit, active };
  if (!editing) data.code = code;
  return data;
}

// #118 GET /admin/vouchers [P] → Voucher, mới nhất trước
async function adminList(user, query = {}) {
  requireAdmin(user);
  const { page, size, skip } = check.readPage(query);
  const [vouchers, total] = await Promise.all([
    Voucher.find().sort({ createdAt: -1, _id: -1 }).skip(skip).limit(size),
    Voucher.countDocuments(),
  ]);
  return { items: vouchers.map(toVoucher), page, size, total };
}

// #119 POST /admin/vouchers → 201 Voucher. Trùng chữ của mã → VOUCHER_CODE_EXISTS
async function adminCreate(user, body) {
  requireAdmin(user);
  const input = readInput(body);
  try {
    return toVoucher(await Voucher.create(input));
  } catch (err) {
    if (err.code === 11000) throw new AppError('VOUCHER_CODE_EXISTS'); // code là unique: MongoDB báo trùng bằng lỗi 11000
    throw err;
  }
}

// #120 PUT /admin/vouchers/:id — như #119 trừ code. Đơn đã tạo giữ số giảm riêng nên sửa mã không ảnh hưởng.
async function adminUpdate(user, voucherId, body) {
  requireAdmin(user);
  if (!mongoose.isValidObjectId(voucherId)) throw new AppError('NOT_FOUND');
  const input = readInput(body, true);
  const voucher = await Voucher.findByIdAndUpdate(voucherId, input, { returnDocument: 'after' });
  if (!voucher) throw new AppError('NOT_FOUND');
  return toVoucher(voucher);
}

module.exports = { calcDiscount, findUsable, markUsed, listAvailable, adminList, adminCreate, adminUpdate };
