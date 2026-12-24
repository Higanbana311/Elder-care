// Nghiệp vụ gói & thanh toán: FR-20 xem gói, FR-21 đăng ký + thanh toán, FR-22 kích hoạt qua IPN.
// Lịch sử giao dịch: #115 (người thân, F27), #34 (chi tiết, F28), #116 (Admin, C17).
// api-spec #31–#37, LLD §4.5. Gói CHỈ kích hoạt khi IPN đúng chữ ký + đúng số tiền; trang trả về không đổi gì.
const crypto = require('node:crypto');
const mongoose = require('mongoose');
const C = require('../config/constants');
const Elder = require('../models/Elder.model');
const ServicePackage = require('../models/ServicePackage.model');
const Subscription = require('../models/Subscription.model');
const Payment = require('../models/Payment.model');
const PackageHistory = require('../models/PackageHistory.model');
const Profile = require('../models/Profile.model');
const User = require('../models/User.model');
const { AppError } = require('../utils/errors');
const { PROVIDERS, TIERS, PAYMENT_STATUS } = require('../utils/enums');
const { canAccessElder } = require('../utils/access');
const gateway = require('../utils/payGateway');
const check = require('../utils/validators');
const socket = require('../socket');
const notifications = require('./notifications.service');
const vouchers = require('./vouchers.service');

const DAY = 24 * 3600 * 1000;

// ---------- Hàm phụ ----------

function requireAdmin(user) {
  if (user.role !== 'ADMIN') throw new AppError('FORBIDDEN');
}

function requireFamily(user) {
  if (user.role !== 'FAMILY') throw new AppError('FORBIDDEN');
}

// Mã đơn gửi cổng: 20 ký tự [A-Z0-9] ngẫu nhiên (LLD §1.11)
function newOrderId() {
  const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
  return Array.from({ length: 20 }, () => chars[crypto.randomInt(chars.length)]).join('');
}

// Đơn chờ thanh toán tạo trước mốc này (15 phút trước) thì coi là hết hạn
function pendingDeadline() {
  return new Date(Date.now() - C.PAYMENT_PENDING_MINUTES * 60000);
}

// Trạng thái để HIỆN ra màn hình. Database không lưu EXPIRED: đơn PENDING quá 15 phút thì đổi thành EXPIRED lúc đọc.
// IPN tới muộn vẫn kích hoạt được gói (FR-22).
function paymentStatus(p) {
  if (p.status === 'PENDING' && p.createdAt < pendingDeadline()) return 'EXPIRED';
  return p.status;
}

// Điều kiện để TÌM đơn theo trạng thái người dùng chọn. Dùng cùng mốc 15 phút với paymentStatus() ở trên.
function statusFilter(status) {
  if (status === 'PENDING') return { status: 'PENDING', createdAt: { $gte: pendingDeadline() } };
  if (status === 'EXPIRED') return { status: 'PENDING', createdAt: { $lt: pendingDeadline() } };
  return { status }; // PAID, FAILED: tìm thẳng
}

// Bản ACTIVE chưa hết hạn có endDate muộn nhất (đang chạy hoặc đã mua nối tiếp) — QT-04
function latestActive(elderId, session) {
  return Subscription.findOne({ elderId, status: 'ACTIVE', endDate: { $gt: new Date() } })
    .sort({ endDate: -1 })
    .session(session || null);
}

const toPackage = (p) => ({
  id: p.id,
  name: p.name,
  tier: p.tier,
  durationDays: p.durationDays,
  price: p.price,
  description: p.description || null,
  active: p.active,
});

// Đơn chỉ lưu id của lần đăng ký, của NCT và của người mua. populate() = nhờ MongoDB lấy luôn thông tin đứng sau các id đó.
const PAYMENT_DETAILS = [
  { path: 'subscriptionId', populate: { path: 'packageId', select: 'name' } }, // loại gói, số ngày, tên gói
  { path: 'elderId', select: 'fullName' }, // chỉ lấy tên, không lấy dữ liệu sức khỏe
];

// Một đơn (đã populate PAYMENT_DETAILS) → PaymentItem trả cho F27, F28, C17
function toPaymentItem(p) {
  const sub = p.subscriptionId;
  const elder = p.elderId;
  return {
    id: p.id,
    orderId: p.orderId,
    elderId: p.populated('elderId').toString(), // id gốc, trước khi populate
    elderName: elder?.fullName ?? null, // ?. = không có elder thì thôi, không báo lỗi · ?? null = không có thì trả null
    packageName: sub?.packageId?.name ?? null,
    tier: sub?.tier ?? null,
    durationDays: sub?.durationDays ?? null,
    provider: p.provider,
    status: paymentStatus(p),
    originalAmount: p.originalAmount ?? p.amount, // đơn cũ chưa có originalAmount
    discount: p.discount ?? 0,
    amount: p.amount,
    voucherCode: p.voucherCode ?? null,
    createdAt: p.createdAt,
    paidAt: p.paidAt ?? null,
  };
}

// ---------- Dùng chung ----------

// QT-03: gói còn hiệu lực của NCT → Plan { tier, endDate, daysLeft } | null (LLD §3)
async function activePlan(elderId) {
  const now = new Date();
  const sub = await Subscription.findOne({ elderId, status: 'ACTIVE', startDate: { $lte: now }, endDate: { $gt: now } });
  if (!sub) return null;
  // Gói nối tiếp cùng loại tính chung vào hạn (QT-04) → endDate = hạn của bản muộn nhất
  const last = await latestActive(elderId);
  const endDate = last.endDate;
  return { tier: sub.tier, endDate, daysLeft: Math.ceil((endDate - now) / DAY) };
}

// QT-12: còn gói đang chạy hoặc đã trả tiền chờ tới lượt → không cho xóa NCT
async function hasPaidTime(elderId) {
  return !!(await latestActive(elderId));
}

// Kiểm form C11 (FR-62). editing = sửa: không nhận tier (loại gói cố định sau khi tạo)
function readPackageInput({ name, tier, durationDays, price, description, active } = {}, editing = false) {
  check.throwIfInvalid({
    name: typeof name === 'string' && name.trim().length >= 2 && name.trim().length <= 50 ? null : 'Tên gói từ 2–50 ký tự',
    tier: editing ? null : tier ? check.oneOf(tier, TIERS) : 'Vui lòng chọn loại gói',
    durationDays: Number.isInteger(durationDays) && durationDays >= 1 && durationDays <= 365 ? null : 'Thời hạn từ 1–365 ngày',
    price: check.money(price),
    description: check.text(description),
    active: typeof active === 'boolean' ? null : 'Vui lòng chọn đang bán / ngừng bán',
  });
  const data = { name: name.trim(), durationDays, price, description: description ? description.trim() : undefined, active };
  if (!editing) data.tier = tier;
  return data;
}

// ---------- API Admin (FR-62) ----------

// Đơn "đang dùng" = đã kích hoạt và đang trong hạn lúc này (đơn cộng dồn chưa tới ngày bắt đầu thì chưa tính).
// Dùng chung cho cột "Đang dùng" (#66) và danh sách NCT (#66b) để số đếm và danh sách luôn khớp.
const inUseFilter = (now) => ({ status: 'ACTIVE', startDate: { $lte: now }, endDate: { $gt: now } });

// #66 GET /admin/packages → Package[] + activeCount (số NCT đang dùng gói, C11)
async function adminListPackages(user) {
  requireAdmin(user);
  const [packages, counts] = await Promise.all([
    ServicePackage.find().sort({ active: -1, tier: 1, price: 1 }),
    Subscription.aggregate([{ $match: inUseFilter(new Date()) }, { $group: { _id: '$packageId', n: { $sum: 1 } } }]),
  ]);
  const countOf = new Map(counts.map((c) => [c._id.toString(), c.n]));
  return packages.map((p) => ({ ...toPackage(p), activeCount: countOf.get(p.id) || 0 }));
}

// #66b GET /admin/packages/:id/subscribers → NCT đang dùng gói (bấm "N NCT" ở C11), sắp hết hạn trước.
// Mỗi dòng: NCT (tên, SĐT), người thân đã mua (tên, SĐT), ngày bắt đầu / hết hạn, số tiền đã trả.
async function adminPackageSubscribers(user, packageId) {
  requireAdmin(user);
  if (!mongoose.isValidObjectId(packageId) || !(await ServicePackage.exists({ _id: packageId }))) throw new AppError('NOT_FOUND');
  const subs = await Subscription.find({ packageId, ...inUseFilter(new Date()) }).sort({ endDate: 1, _id: 1 });
  const elderIds = subs.map((s) => s.elderId);
  const buyerIds = [...new Set(subs.map((s) => s.purchasedBy.toString()))];
  const [elders, buyers, profiles] = await Promise.all([
    Elder.find({ _id: { $in: elderIds } }),
    User.find({ _id: { $in: buyerIds } }),
    Profile.find({ userId: { $in: buyerIds } }),
  ]);
  const elderOf = new Map(elders.map((e) => [e.id, e]));
  const phoneOf = new Map(buyers.map((u) => [u.id, u.phone]));
  const nameOf = new Map(profiles.map((p) => [p.userId.toString(), p.fullName]));
  return subs.map((s) => {
    const elder = elderOf.get(s.elderId.toString());
    const buyerId = s.purchasedBy.toString();
    return {
      subscriptionId: s.id,
      elder: elder ? { id: elder.id, fullName: elder.fullName, phone: elder.phone ?? null, deleted: !!elder.deletedAt } : null,
      buyer: { id: buyerId, fullName: nameOf.get(buyerId) ?? null, phone: phoneOf.get(buyerId) ?? null },
      startDate: s.startDate,
      endDate: s.endDate,
      amount: s.amount,
    };
  });
}

// Các trường gói được ghi vào lịch sử (thứ tự = thứ tự hiện trên C11)
const HISTORY_FIELDS = ['name', 'tier', 'durationDays', 'price', 'description', 'active'];

// So 2 bản gói → [{ field, from, to }] của các trường khác nhau. before = null khi tạo mới.
function diffPackage(before, after) {
  return HISTORY_FIELDS.map((field) => ({ field, from: before ? (before[field] ?? null) : null, to: after[field] ?? null })).filter(
    (c) => c.from !== c.to,
  );
}

// #67 POST /admin/packages { name, tier, durationDays, price, description?, active } → 201 Package
// Ghi lịch sử CREATE (mọi trường, giá trị cũ = null) cùng transaction với tạo gói.
async function adminCreatePackage(user, body) {
  requireAdmin(user);
  const input = readPackageInput(body);
  let pkg;
  await mongoose.connection.transaction(async (session) => {
    [pkg] = await ServicePackage.create([input], { session });
    await PackageHistory.create(
      [{ packageId: pkg._id, action: 'CREATE', changedBy: user._id, changes: diffPackage(null, pkg.toObject()) }],
      { session },
    );
  });
  return toPackage(pkg);
}

// #68 PUT /admin/packages/:id — như #67 trừ tier. Đơn cũ giữ số tiền riêng nên đổi giá không ảnh hưởng (FR-62).
// Có trường thay đổi → ghi lịch sử UPDATE (trường nào, cũ → mới) cùng transaction. Bấm Lưu mà không đổi gì → không ghi.
async function adminUpdatePackage(user, packageId, body) {
  requireAdmin(user);
  if (!mongoose.isValidObjectId(packageId)) throw new AppError('NOT_FOUND');
  const input = readPackageInput(body, true);
  let pkg;
  await mongoose.connection.transaction(async (session) => {
    pkg = await ServicePackage.findById(packageId).session(session);
    if (!pkg) throw new AppError('NOT_FOUND');
    const before = pkg.toObject();
    pkg.set(input);
    if (!body.description) pkg.description = undefined;
    const changes = diffPackage(before, pkg.toObject());
    if (!changes.length) return;
    await pkg.save({ session });
    await PackageHistory.create([{ packageId: pkg._id, action: 'UPDATE', changedBy: user._id, changes }], { session });
  });
  return toPackage(pkg);
}

// #68b GET /admin/packages/:id/history → [{ id, action, at, by: { id, fullName }, changes }] (mới nhất trước)
async function adminPackageHistory(user, packageId) {
  requireAdmin(user);
  if (!mongoose.isValidObjectId(packageId) || !(await ServicePackage.exists({ _id: packageId }))) throw new AppError('NOT_FOUND');
  const items = await PackageHistory.find({ packageId }).sort({ createdAt: -1, _id: -1 });
  const profiles = await Profile.find({ userId: { $in: [...new Set(items.map((h) => h.changedBy.toString()))] } });
  const nameOf = new Map(profiles.map((p) => [p.userId.toString(), p.fullName]));
  return items.map((h) => ({
    id: h.id,
    action: h.action,
    at: h.createdAt,
    by: { id: h.changedBy.toString(), fullName: nameOf.get(h.changedBy.toString()) || null },
    changes: h.changes.map(({ field, from, to }) => ({ field, from, to })),
  }));
}

// Bộ lọc của C17 → điều kiện tìm trong MongoDB. Mỗi ô lọc có giá trị thì thêm một điều kiện, đơn phải thỏa TẤT CẢ ($and).
async function adminPaymentFilter({ q, status, provider, from, to }) {
  const conditions = [{}]; // {} = mọi đơn (chưa lọc gì)

  if (q && q.trim()) {
    // Ô tìm kiếm: khớp mã đơn, HOẶC SĐT người mua, HOẶC tên người mua ('i' = không phân biệt hoa thường)
    const text = new RegExp(check.escapeRegex(q.trim()), 'i');
    const idsByPhone = await User.find({ phone: text }).distinct('_id');
    const idsByName = await Profile.find({ fullName: text }).distinct('userId');
    conditions.push({ $or: [{ orderId: text }, { userId: { $in: idsByPhone } }, { userId: { $in: idsByName } }] });
  }
  if (status) conditions.push(statusFilter(status));
  if (provider) conditions.push({ provider });
  if (from) conditions.push({ createdAt: { $gte: new Date(from) } }); // tạo từ ngày này
  if (to) conditions.push({ createdAt: { $lte: new Date(to) } }); // tới ngày này

  return { $and: conditions };
}

// Tổng tiền các đơn ĐÃ TRẢ theo bộ lọc, tính trên mọi trang. MongoDB tự cộng, không phải tải hết đơn về.
async function sumPaid(filter) {
  const [result] = await Payment.aggregate([
    { $match: { $and: [filter, { status: 'PAID' }] } }, // chọn đơn
    { $group: { _id: null, sum: { $sum: '$amount' } } }, // cộng cột amount
  ]);
  return result ? result.sum : 0; // không có đơn nào → 0
}

// #116 GET /admin/payments [P] — q (mã đơn / SĐT / tên người mua), status, provider, from, to (theo giờ tạo đơn); mới trước (C17)
async function adminListPayments(user, query = {}) {
  // Bước 1: chỉ Admin, bộ lọc phải hợp lệ
  requireAdmin(user);
  const { status, provider, from, to } = query;
  check.throwIfInvalid({
    status: check.oneOf(status || null, [...PAYMENT_STATUS, 'EXPIRED']),
    provider: check.oneOf(provider || null, PROVIDERS),
    from: from && isNaN(new Date(from)) ? 'Thời điểm không hợp lệ' : null,
    to: to && isNaN(new Date(to)) ? 'Thời điểm không hợp lệ' : null,
  });
  const { page, size, skip } = check.readPage(query);

  // Bước 2: lấy đơn của trang này, đếm tổng số đơn, cộng tổng tiền (3 việc chạy cùng lúc)
  const filter = await adminPaymentFilter(query);
  const [payments, total, paidTotal] = await Promise.all([
    Payment.find(filter).sort({ createdAt: -1, _id: -1 }).skip(skip).limit(size).populate(PAYMENT_DETAILS).populate('userId', 'phone'),
    Payment.countDocuments(filter),
    sumPaid(filter),
  ]);

  // Bước 3: tên người mua nằm ở collection profiles → lấy một lần cho cả trang
  const profiles = await Profile.find({ userId: { $in: payments.map((p) => p.populated('userId')) } });

  // Bước 4: ghép tên và SĐT người mua vào từng đơn
  const items = payments.map((p) => {
    const buyerId = p.populated('userId').toString();
    const profile = profiles.find((x) => x.userId.toString() === buyerId);
    return { ...toPaymentItem(p), buyerName: profile?.fullName ?? null, buyerPhone: p.userId?.phone ?? null };
  });
  return { items, page, size, total, paidTotal };
}

// ---------- API người thân ----------

// #31 GET /packages — gói đang bán, theo loại rồi giá
async function listPackages(user) {
  requireFamily(user);
  const packages = await ServicePackage.find({ active: true }).sort({ tier: 1, price: 1 });
  return packages.map(toPackage);
}

// #32 GET /elders/:id/subscriptions → { plan, nextStartDate, items } (mới trước)
async function listSubscriptions(user, elderId) {
  requireFamily(user);
  const elder = await canAccessElder(user, elderId);
  const [plan, last, subs] = await Promise.all([
    activePlan(elder._id),
    latestActive(elder._id),
    Subscription.find({ elderId: elder._id }).sort({ createdAt: -1 }).populate('packageId', 'name'),
  ]);
  const payments = await Payment.find({ subscriptionId: { $in: subs.map((s) => s._id) } });
  const paymentOf = new Map(payments.map((p) => [p.subscriptionId.toString(), p]));
  return {
    plan,
    nextStartDate: last ? last.endDate : new Date(),
    items: subs.map((s) => {
      const p = paymentOf.get(s.id);
      return {
        id: s.id,
        elderId: s.elderId.toString(),
        packageId: s.populated('packageId').toString(),
        packageName: s.packageId ? s.packageId.name : null,
        tier: s.tier,
        durationDays: s.durationDays,
        amount: s.amount,
        status: s.status,
        startDate: s.startDate || null,
        endDate: s.endDate || null,
        createdAt: s.createdAt,
        payment: p ? { provider: p.provider, status: paymentStatus(p) } : null,
      };
    }),
  };
}

// #33 POST /elders/:id/subscriptions { packageId, provider, acceptTerms, acceptCamera, voucherCode? } → link thanh toán
async function subscribe(user, elderId, { packageId, provider, acceptTerms, acceptCamera, voucherCode } = {}, ip) {
  // Bước 1: kiểm người mua và dữ liệu gửi lên
  requireFamily(user);
  const elder = await canAccessElder(user, elderId);
  check.throwIfInvalid({
    packageId: mongoose.isValidObjectId(packageId) ? null : 'Vui lòng chọn gói',
    provider: provider ? check.oneOf(provider, PROVIDERS) : 'Vui lòng chọn cổng thanh toán',
    acceptTerms: acceptTerms === true ? null : 'Bạn cần đồng ý Điều khoản dịch vụ',
    acceptCamera: acceptCamera === true ? null : 'Bạn cần cho phép trung tâm xem camera và dữ liệu sức khỏe',
  });

  // Bước 2: gói còn bán không, có trùng loại với gói đang dùng không
  const pkg = await ServicePackage.findById(packageId);
  if (!pkg || !pkg.active) throw new AppError('PACKAGE_INACTIVE');
  const last = await latestActive(elder._id);
  if (last && last.tier !== pkg.tier) throw new AppError('SUBSCRIPTION_TIER_CONFLICT'); // QT-04

  // Bước 3: tính số phải trả. App chỉ gửi chữ của mã, tiền luôn do backend tính. Mã không dùng được → VOUCHER_INVALID.
  let voucher = null;
  let discount = 0;
  if (voucherCode) {
    voucher = await vouchers.findUsable(user, voucherCode, pkg.price);
    discount = vouchers.calcDiscount(voucher, pkg.price);
  }
  const amount = pkg.price - discount; // số gửi cổng và so với IPN

  // Bước 4: ghi lần đăng ký (subscriptions) và đơn thanh toán (payments), cả hai đang PENDING
  const now = new Date();
  const sub = await Subscription.create({
    elderId: elder._id,
    packageId: pkg._id,
    purchasedBy: user._id,
    tier: pkg.tier,
    durationDays: pkg.durationDays,
    amount,
    consent: { termsAt: now, cameraAt: now },
  });
  const payment = await Payment.create({
    subscriptionId: sub._id,
    elderId: elder._id,
    userId: user._id,
    provider,
    orderId: newOrderId(),
    originalAmount: pkg.price,
    discount,
    voucherId: voucher?._id ?? null, // không dùng mã → null
    voucherCode: voucher?.code ?? null,
    amount,
  });

  // Bước 5: xin link trang thanh toán của cổng. Cổng lỗi → đánh dấu đơn thất bại.
  let payUrl;
  try {
    payUrl = provider === 'VNPAY' ? gateway.vnpayPayUrl(payment, ip) : await gateway.momoPayUrl(payment);
  } catch (err) {
    console.error('Tạo giao dịch', provider, 'lỗi:', err.message);
    await Promise.all([sub.updateOne({ status: 'FAILED' }), payment.updateOne({ status: 'FAILED' })]);
    throw new AppError('PAYMENT_GATEWAY_ERROR');
  }
  // startDate dự kiến để hiện ở F16; ngày thật tính lúc IPN tới
  return { subscriptionId: sub.id, paymentId: payment.id, payUrl, startDate: last ? last.endDate : now };
}

// #115 GET /payments [P] — elderId, status; đơn do chính người thân này tạo, mới nhất trước (F27)
async function listPayments(user, query = {}) {
  requireFamily(user);
  const { elderId, status } = query;
  check.throwIfInvalid({
    elderId: !elderId || mongoose.isValidObjectId(elderId) ? null : 'Người cao tuổi không hợp lệ',
    status: check.oneOf(status || null, [...PAYMENT_STATUS, 'EXPIRED']),
  });
  const { page, size, skip } = check.readPage(query);

  const filter = { $and: [{ userId: user._id }] }; // luôn chỉ đơn của mình
  if (elderId) filter.$and.push({ elderId });
  if (status) filter.$and.push(statusFilter(status));

  const [payments, total] = await Promise.all([
    Payment.find(filter).sort({ createdAt: -1, _id: -1 }).skip(skip).limit(size).populate(PAYMENT_DETAILS),
    Payment.countDocuments(filter),
  ]);
  return { items: payments.map(toPaymentItem), page, size, total };
}

// #34 GET /payments/:id — F17 hỏi mỗi 2 giây, F28 xem chi tiết. Chỉ người tạo đơn xem được.
// Kiểm theo người tạo đơn (không theo hồ sơ NCT) để vẫn xem được đơn cũ khi hồ sơ NCT đã xóa.
async function getPayment(user, paymentId) {
  requireFamily(user);
  if (!mongoose.isValidObjectId(paymentId)) throw new AppError('NOT_FOUND');
  const payment = await Payment.findById(paymentId).populate(PAYMENT_DETAILS);
  if (!payment) throw new AppError('NOT_FOUND');
  if (payment.userId.toString() !== user.id) throw new AppError('FORBIDDEN');
  return {
    ...toPaymentItem(payment),
    subscriptionId: payment.populated('subscriptionId').toString(),
    planEndDate: payment.status === 'PAID' ? payment.subscriptionId.endDate : null, // F17: "… hiệu lực đến dd/MM/yyyy"
  };
}

// ---------- IPN (cổng gọi, không đăng nhập) ----------

// Xử lý chung cho 2 cổng sau khi đã kiểm chữ ký. Trả 'PAID' | 'DUPLICATE' | 'FAILED' | 'NOT_FOUND' | 'BAD_AMOUNT'.
async function applyIpn({ orderId, amount, success, txnId }) {
  // Bước 1: tìm đơn, số tiền cổng báo phải đúng bằng số phải trả
  const payment = await Payment.findOne({ orderId });
  if (!payment) return 'NOT_FOUND';
  if (amount !== payment.amount) {
    console.warn('IPN sai số tiền', orderId, amount, '≠', payment.amount);
    await payment.updateOne({ $push: { ipnLog: { at: new Date(), ok: false, code: 'BAD_AMOUNT' } } });
    return 'BAD_AMOUNT';
  }

  // Bước 2: khách hủy / trả lỗi → đơn FAILED
  if (!success) {
    // Chỉ đổi đơn còn PENDING; đơn đã PAID không bị IPN thất bại tới sau ghi đè
    const r = await Payment.updateOne(
      { _id: payment._id, status: 'PENDING' },
      { status: 'FAILED', $push: { ipnLog: { at: new Date(), ok: false, code: 'GATEWAY_FAILED' } } },
    );
    if (r.modifiedCount) await Subscription.updateOne({ _id: payment.subscriptionId }, { status: 'FAILED' });
    return r.modifiedCount ? 'FAILED' : 'DUPLICATE';
  }

  // Bước 3: trả thành công. Transaction = các lần ghi bên trong cùng thành công, hoặc cùng bị hủy.
  // 1 transaction: đơn PAID (có điều kiện PENDING → IPN gửi lại không kích hoạt lần 2) + gói ACTIVE.
  // Đơn PENDING quá CFG-09 (hiện "hết hạn") vẫn kích hoạt được (FR-22).
  let result = 'DUPLICATE';
  await mongoose.connection.transaction(async (session) => {
    result = 'DUPLICATE';
    // 3a. Đơn PENDING → PAID
    const r = await Payment.updateOne(
      { _id: payment._id, status: 'PENDING' },
      { status: 'PAID', paidAt: new Date(), gatewayTxnId: txnId, $push: { ipnLog: { at: new Date(), ok: true, code: 'PAID' } } },
      { session },
    );
    if (r.modifiedCount === 0) return;
    // 3b. Đơn có dùng mã giảm giá → tính 1 lượt. IPN gửi lại đã dừng ở dòng trên nên không tính 2 lần.
    if (payment.voucherId) await vouchers.markUsed(payment.voucherId, session);
    // 3c. Kích hoạt gói: còn gói cũ thì nối tiếp sau ngày hết hạn, không thì bắt đầu từ bây giờ
    const sub = await Subscription.findById(payment.subscriptionId).session(session);
    // Ghi vào hồ sơ NCT để 2 IPN của cùng NCT chạy song song đụng nhau → Mongo cho 1 cái chạy lại,
    // tránh 2 gói nối tiếp cùng lấy một ngày bắt đầu.
    await Elder.updateOne({ _id: sub.elderId }, { $currentDate: { updatedAt: true } }, { session });
    const last = await latestActive(sub.elderId, session);
    const start = last && last.endDate > new Date() ? last.endDate : new Date();
    sub.status = 'ACTIVE';
    sub.startDate = start;
    sub.endDate = new Date(start.getTime() + sub.durationDays * DAY);
    await sub.save({ session });
    result = 'PAID';
  });
  // Bước 4: ghi xong mới báo cho người thân và cập nhật CMS
  if (result === 'PAID') {
    const sub = await Subscription.findById(payment.subscriptionId);
    await notifications.notify(await notifications.familyOf(sub.elderId), 'SUBSCRIPTION_ACTIVE', sub.elderId, { elderId: sub.elderId });
    socket.emitElderUpdated(await Elder.findById(sub.elderId)); // NCT có gói → có thể hiện ở C13 / C04
  }
  return result;
}

// #35 GET /payments/vnpay/ipn → { RspCode, Message } theo chuẩn VNPay
async function handleVnpayIpn(query) {
  const ipn = gateway.vnpayVerify(query);
  if (!ipn.ok) {
    console.warn('IPN VNPay sai chữ ký', query.vnp_TxnRef);
    return { RspCode: '97', Message: 'Invalid signature' };
  }
  const result = await applyIpn(ipn);
  const codes = {
    PAID: ['00', 'Confirm Success'],
    FAILED: ['00', 'Confirm Success'],
    DUPLICATE: ['02', 'Order already confirmed'],
    NOT_FOUND: ['01', 'Order not found'],
    BAD_AMOUNT: ['04', 'Invalid amount'],
  };
  return { RspCode: codes[result][0], Message: codes[result][1] };
}

// #36 POST /payments/momo/ipn → HTTP 204 (đã nhận / trùng) hoặc 400 (sai chữ ký / số tiền / không thấy đơn)
async function handleMomoIpn(body) {
  const ipn = gateway.momoVerify(body);
  if (!ipn.ok) {
    console.warn('IPN MoMo sai chữ ký', body && body.orderId);
    return 400;
  }
  const result = await applyIpn(ipn);
  return result === 'BAD_AMOUNT' || result === 'NOT_FOUND' ? 400 : 204;
}

// #37 GET /payments/return — chỉ để tìm paymentId cho nút "Quay lại ứng dụng"; không đổi dữ liệu
async function paymentIdForReturn(query) {
  const orderId = query.vnp_TxnRef || query.orderId;
  if (typeof orderId !== 'string') return null;
  const payment = await Payment.findOne({ orderId }, { _id: 1 });
  return payment ? payment.id : null;
}

module.exports = {
  activePlan,
  hasPaidTime,
  listPackages,
  listSubscriptions,
  subscribe,
  listPayments,
  getPayment,
  handleVnpayIpn,
  handleMomoIpn,
  paymentIdForReturn,
  adminListPackages,
  adminCreatePackage,
  adminUpdatePackage,
  adminPackageHistory,
  adminPackageSubscribers,
  adminListPayments,
};
