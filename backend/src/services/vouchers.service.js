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

// Chữ người dùng gửi lên → dạng lưu trong database: bỏ khoảng trắng 2 đầu, viết hoa. Không phải chữ → rỗng (mã sai)
const normalizeCode = (code) => (typeof code === 'string' ? code.trim().toUpperCase() : '');

// ---------- Tính tiền và kiểm mã (#117 và #33 cùng dùng nên hai nơi luôn ra cùng kết quả) ----------

// Gói giá price dùng mã này được giảm bao nhiêu đồng. 0 = không giảm được.
function calcDiscount(voucher, price) {
  let discount = voucher.value; // AMOUNT: giảm thẳng số tiền
  if (voucher.type === 'PERCENT') discount = Math.floor((price * voucher.value) / 100); // làm tròn xuống đồng

  const maxDiscount = price - C.MIN_PAY_AMOUNT; // người mua luôn phải trả ít nhất 10.000 đ
  if (maxDiscount <= 0) return 0;
  return Math.min(discount, maxDiscount);
}

// Mã dùng được cho gói giá price lúc này không. Vướng một điều kiện là không được.
function isUsable(voucher, price) {
  const now = new Date();
  if (!voucher.active) return false; // Admin đã tắt
  if (now < voucher.startDate) return false; // chưa tới ngày
  if (now > voucher.endDate) return false; // hết hạn
  if (voucher.usedCount >= voucher.usageLimit) return false; // hết lượt
  if (price < voucher.minAmount) return false; // gói chưa đủ giá tối thiểu
  return calcDiscount(voucher, price) > 0;
}

// Id các mã người này đã dùng (chỉ tính đơn đã trả tiền). Mỗi người dùng một mã 1 lần.
async function usedVoucherIds(user) {
  const ids = await Payment.find({ userId: user._id, status: 'PAID' }).distinct('voucherId');
  return ids.map(String);
}

// ---------- billing.service gọi ----------

// #33 tạo đơn: chữ của mã → voucher dùng được. Không dùng được vì bất cứ lý do gì → VOUCHER_INVALID.
async function findUsable(user, code, price) {
  const voucher = await Voucher.findOne({ code: normalizeCode(code) });
  if (!voucher || !isUsable(voucher, price)) throw new AppError('VOUCHER_INVALID');

  const usedIds = await usedVoucherIds(user);
  if (usedIds.includes(voucher.id)) throw new AppError('VOUCHER_INVALID');
  return voucher;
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

  // Giữ lại mã còn dùng được và người này chưa dùng
  const vouchers = await Voucher.find({ active: true });
  const usedIds = await usedVoucherIds(user);
  const usable = vouchers.filter((v) => isUsable(v, pkg.price) && !usedIds.includes(v.id));

  // Tính sẵn tiền cho F29 hiện, giảm nhiều nhất đứng đầu
  const result = usable.map((v) => {
    const discount = calcDiscount(v, pkg.price);
    return { code: v.code, description: v.description, discount, finalAmount: pkg.price - discount, endDate: v.endDate };
  });
  return result.sort((a, b) => b.discount - a.discount);
}

// ---------- API Admin (C18) ----------

// Số nguyên nằm trong khoảng min..max
const isIntBetween = (n, min, max) => Number.isInteger(n) && n >= min && n <= max;

// Kiểm form C18, trả về dữ liệu sạch để lưu. Ô nào sai thì ghi câu lỗi vào errors, cuối hàm báo tất cả một lần.
// editing = true (sửa): bỏ qua code, vì chữ của mã cố định sau khi tạo.
function readInput(body = {}, editing = false) {
  const { type, value, usageLimit, minAmount = 0, active = true } = body; // không gửi minAmount, active → lấy mặc định
  const code = normalizeCode(body.code);
  const description = typeof body.description === 'string' ? body.description.trim() : '';
  const startDate = new Date(body.startDate || NaN); // thiếu ngày → "ngày không hợp lệ"
  const endDate = new Date(body.endDate || NaN);

  const errors = {};
  if (!editing && !/^[A-Z0-9]{4,20}$/.test(code)) errors.code = 'Mã từ 4–20 ký tự, chỉ gồm chữ không dấu và số';
  if (description.length < 1 || description.length > 200) errors.description = 'Mô tả từ 1–200 ký tự';

  if (!VOUCHER_TYPES.includes(type)) errors.type = 'Vui lòng chọn kiểu giảm';
  if (type === 'PERCENT' && !isIntBetween(value, 1, 90)) errors.value = 'Phần trăm giảm từ 1 đến 90';
  if (type === 'AMOUNT') errors.value = check.money(value); // hàm có sẵn: đúng → null, sai → câu lỗi

  if (!isIntBetween(minAmount, 0, 100000000)) errors.minAmount = 'Giá gói tối thiểu từ 0 đến 100.000.000 đ';
  if (!isIntBetween(usageLimit, 1, Infinity)) errors.usageLimit = 'Số lượt phải là số nguyên từ 1';
  if (typeof active !== 'boolean') errors.active = 'Vui lòng chọn bật / tắt';

  if (isNaN(startDate)) errors.startDate = 'Vui lòng chọn ngày';
  if (isNaN(endDate)) errors.endDate = 'Vui lòng chọn ngày';
  if (endDate <= startDate) errors.endDate = 'Ngày kết thúc phải sau ngày bắt đầu';

  check.throwIfInvalid(errors); // có câu lỗi nào → VALIDATION_ERROR, dừng ở đây

  const data = { description, type, value, minAmount, startDate, endDate, usageLimit, active };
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
