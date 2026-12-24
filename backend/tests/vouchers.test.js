// Test mã giảm giá: #117 (F29), #118–#120 (C18), dùng mã lúc mua gói (#33) và lúc nhận IPN.
process.env.VNP_TMN_CODE = 'TESTTMN';
process.env.VNP_HASH_SECRET = 'vnp-test-secret';

const mongoose = require('mongoose');
const argon2 = require('argon2');
const app = require('../src/app');
const { connectDb } = require('../src/config/db');
const { vnpaySigned } = require('../src/utils/payGateway');
const { calcDiscount } = require('../src/services/vouchers.service');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const ServicePackage = require('../src/models/ServicePackage.model');
const Subscription = require('../src/models/Subscription.model');
const Payment = require('../src/models/Payment.model');
const Voucher = require('../src/models/Voucher.model');

const DAY = 24 * 3600 * 1000;
const inDays = (n) => new Date(Date.now() + n * DAY).toISOString();

let server;
let baseUrl;

async function api(method, path, { body, token } = {}) {
  const headers = { 'Content-Type': 'application/json' };
  if (token) headers.Authorization = 'Bearer ' + token;
  const res = await fetch(baseUrl + path, { method, headers, body: body && JSON.stringify(body) });
  return { status: res.status, body: await res.json() };
}

async function loginAs(phone, role) {
  const user = await User.create({ phone, role, passwordHash: await argon2.hash('Matkhau123') });
  await Profile.create({ userId: user._id, fullName: 'Người dùng thử' });
  const channel = role === 'ADMIN' ? 'CMS' : 'APP';
  const res = await api('POST', '/api/v1/auth/login', { body: { phone, password: 'Matkhau123', channel } });
  return res.body.data.token;
}

async function addElder(token, fullName) {
  const res = await api('POST', '/api/v1/elders', { token, body: { fullName, dob: '1950-05-05', address: 'Đà Nẵng' } });
  return res.body.data.id;
}

// Dữ liệu form C18 hợp lệ; truyền vào trường muốn đổi
const form = (fields = {}) => ({
  code: 'GIAM10',
  description: 'Giảm 10%',
  type: 'PERCENT',
  value: 10,
  minAmount: 0,
  startDate: inDays(-1),
  endDate: inDays(30),
  usageLimit: 5,
  active: true,
  ...fields,
});

let lan;
let nam;
let admin;
let elderOfLan;
let elderOfNam;
let basic30; // 99.000 đ

const create = (fields) => api('POST', '/api/v1/admin/vouchers', { token: admin, body: form(fields) });
const available = (token, pkg = basic30) => api('GET', '/api/v1/vouchers/available?packageId=' + pkg.id, { token });
const codes = (res) => res.body.data.map((v) => v.code);

beforeAll(async () => {
  await connectDb();
  await mongoose.connection.dropDatabase();
  await Promise.all([User.syncIndexes(), Payment.syncIndexes(), Voucher.syncIndexes()]);
  server = app.listen(0);
  baseUrl = 'http://localhost:' + server.address().port;
  lan = await loginAs('0912300001', 'FAMILY');
  nam = await loginAs('0912300002', 'FAMILY');
  admin = await loginAs('0912300003', 'ADMIN');
  elderOfLan = await addElder(lan, 'Lê Thị Tư');
  elderOfNam = await addElder(nam, 'Lê Văn Ba');
  basic30 = await ServicePackage.create({ name: 'Basic 1 tháng', tier: 'BASIC', durationDays: 30, price: 99000 });
});

beforeEach(async () => {
  await Promise.all([Voucher.deleteMany(), Payment.deleteMany(), Subscription.deleteMany()]);
});

afterAll(async () => {
  server.close();
  await mongoose.disconnect();
});

// ---------- Tính tiền giảm ----------

test('calcDiscount: giảm %, giảm tiền, làm tròn xuống, không thấp hơn 10.000 đ', () => {
  expect(calcDiscount({ type: 'PERCENT', value: 10 }, 99000)).toEqual({ discount: 9900, finalAmount: 89100 });
  expect(calcDiscount({ type: 'PERCENT', value: 15 }, 99990)).toEqual({ discount: 14998, finalAmount: 84992 }); // 14998,5 → 14998
  expect(calcDiscount({ type: 'AMOUNT', value: 20000 }, 99000)).toEqual({ discount: 20000, finalAmount: 79000 });
  expect(calcDiscount({ type: 'AMOUNT', value: 95000 }, 99000)).toEqual({ discount: 89000, finalAmount: 10000 }); // chạm mức thấp nhất
  expect(calcDiscount({ type: 'PERCENT', value: 50 }, 10000)).toBeNull(); // gói đã ở mức thấp nhất
  expect(calcDiscount({ type: 'AMOUNT', value: 1000 }, 5000)).toBeNull();
});

// ---------- C18: #118–#120 ----------

test('#119: tạo mã (chữ thường tự viết hoa), #118 trả đủ trường, trùng mã → VOUCHER_CODE_EXISTS', async () => {
  const res = await create({ code: ' giam10 ' });
  expect(res.status).toBe(201);
  expect(res.body.data).toMatchObject({ code: 'GIAM10', type: 'PERCENT', value: 10, usageLimit: 5, usedCount: 0, active: true });
  const list = await api('GET', '/api/v1/admin/vouchers', { token: admin });
  expect(list.body.data).toMatchObject({ total: 1, page: 1, size: 20 });
  expect(list.body.data.items[0]).toEqual(res.body.data);
  expect((await create()).body.error.code).toBe('VOUCHER_CODE_EXISTS');
});

test('#119: dữ liệu sai → VALIDATION_ERROR theo từng ô', async () => {
  const fieldsOf = (res) => (res.body.error.details || []).map((d) => d.field).sort();
  const bad = await create({ code: 'A-1', description: ' ', type: 'FREE', minAmount: -1, startDate: null, endDate: 'abc', usageLimit: 0, active: 'có' });
  expect(fieldsOf(bad)).toEqual(['active', 'code', 'description', 'endDate', 'minAmount', 'startDate', 'type', 'usageLimit']);
  expect(fieldsOf(await create({ value: 91 }))).toEqual(['value']);
  expect(fieldsOf(await create({ type: 'AMOUNT', value: 500 }))).toEqual(['value']);
  expect(fieldsOf(await create({ startDate: inDays(5), endDate: inDays(1) }))).toEqual(['endDate']);
  expect(await Voucher.countDocuments()).toBe(0);
});

test('#120: sửa điều kiện, tắt mã; gửi code khác thì bị bỏ qua; usedCount không sửa được', async () => {
  const { id } = (await create()).body.data;
  const put = (body, voucherId = id) => api('PUT', '/api/v1/admin/vouchers/' + voucherId, { token: admin, body });
  const res = await put(form({ code: 'KHAC99', value: 20, active: false, usedCount: 99 }));
  expect(res.body.data).toMatchObject({ code: 'GIAM10', value: 20, active: false, usedCount: 0 });
  expect((await put(form(), new mongoose.Types.ObjectId())).body.error.code).toBe('NOT_FOUND');
});

test('#118–#120: người thân → FORBIDDEN', async () => {
  const { id } = (await create()).body.data;
  expect((await api('GET', '/api/v1/admin/vouchers', { token: lan })).body.error.code).toBe('FORBIDDEN');
  expect((await api('POST', '/api/v1/admin/vouchers', { token: lan, body: form({ code: 'MOI1' }) })).body.error.code).toBe('FORBIDDEN');
  expect((await api('PUT', '/api/v1/admin/vouchers/' + id, { token: lan, body: form() })).body.error.code).toBe('FORBIDDEN');
});

// ---------- F29: #117 ----------

test('#117: chỉ trả mã dùng được cho gói đó, giảm nhiều nhất trước', async () => {
  await create({ code: 'GIAM10' });
  await create({ code: 'BOT20K', type: 'AMOUNT', value: 20000 });
  await create({ code: 'DATAT', active: false });
  await create({ code: 'HETHAN', startDate: inDays(-9), endDate: inDays(-1) });
  await create({ code: 'CHUATOI', startDate: inDays(1), endDate: inDays(9) });
  await create({ code: 'GOILON', minAmount: 200000 });
  await create({ code: 'HETLUOT', usageLimit: 1 });
  await Voucher.updateOne({ code: 'HETLUOT' }, { usedCount: 1 });

  const res = await available(lan);
  expect(codes(res)).toEqual(['BOT20K', 'GIAM10']);
  expect(res.body.data[0]).toMatchObject({ discount: 20000, finalAmount: 79000 });
  expect(Object.keys(res.body.data[0]).sort()).toEqual(['code', 'description', 'discount', 'endDate', 'finalAmount']);
});

test('#117: thiếu gói → VALIDATION_ERROR; gói ngừng bán → PACKAGE_INACTIVE; Admin → FORBIDDEN', async () => {
  expect((await api('GET', '/api/v1/vouchers/available', { token: lan })).body.error.code).toBe('VALIDATION_ERROR');
  const old = await ServicePackage.create({ name: 'Gói cũ', tier: 'BASIC', durationDays: 7, price: 50000, active: false });
  expect((await available(lan, old)).body.error.code).toBe('PACKAGE_INACTIVE');
  expect((await available(admin)).body.error.code).toBe('FORBIDDEN');
});

// ---------- Mua gói bằng mã (#33) và IPN ----------

const buy = (token, elderId, voucherCode, provider = 'VNPAY') =>
  api('POST', `/api/v1/elders/${elderId}/subscriptions`, {
    token,
    body: { packageId: basic30.id, provider, acceptTerms: true, acceptCamera: true, voucherCode },
  });

const usedCountOf = async (code) => (await Voucher.findOne({ code })).usedCount;

// Giả VNPay báo kết quả cho đơn (chữ ký đúng); success = false: khách hủy
async function vnpayIpn(orderId, amount, success = true) {
  const query = vnpaySigned({
    vnp_TxnRef: orderId,
    vnp_Amount: amount * 100,
    vnp_ResponseCode: success ? '00' : '24',
    vnp_TransactionStatus: success ? '00' : '02',
    vnp_TransactionNo: '123',
  });
  return (await api('GET', '/api/v1/payments/vnpay/ipn?' + query)).body;
}

// Mua bằng mã rồi trả tiền xong
async function buyAndPay(token, elderId, code) {
  const { paymentId } = (await buy(token, elderId, code)).body.data;
  const payment = await Payment.findById(paymentId);
  await vnpayIpn(payment.orderId, payment.amount);
  return payment;
}

test('#33: mua có mã → đơn, gói và link cổng đều theo số tiền sau giảm; chưa trả thì chưa tính lượt', async () => {
  await create();
  const res = await buy(lan, elderOfLan, 'giam10');
  expect(res.status).toBe(201);
  const payment = await Payment.findById(res.body.data.paymentId);
  expect(payment).toMatchObject({ originalAmount: 99000, discount: 9900, amount: 89100, voucherCode: 'GIAM10' });
  expect((await Subscription.findById(payment.subscriptionId)).amount).toBe(89100);
  expect(new URL(res.body.data.payUrl).searchParams.get('vnp_Amount')).toBe('8910000');
  expect(await usedCountOf('GIAM10')).toBe(0);
});

test('#33: số tiền app tự gửi lên bị bỏ qua; không có mã thì trả nguyên giá', async () => {
  const res = await api('POST', `/api/v1/elders/${elderOfLan}/subscriptions`, {
    token: lan,
    body: { packageId: basic30.id, provider: 'VNPAY', acceptTerms: true, acceptCamera: true, amount: 1, discount: 98999 },
  });
  const payment = await Payment.findById(res.body.data.paymentId);
  expect(payment).toMatchObject({ originalAmount: 99000, discount: 0, amount: 99000, voucherCode: null, voucherId: null });
});

test('#33: mã giảm quá tay → vẫn phải trả 10.000 đ', async () => {
  await create({ code: 'BOT95K', type: 'AMOUNT', value: 95000 });
  const res = await buy(lan, elderOfLan, 'BOT95K');
  expect(await Payment.findById(res.body.data.paymentId)).toMatchObject({ discount: 89000, amount: 10000 });
});

test('#33: mã sai, tắt, hết hạn, chưa tới ngày, gói chưa đủ giá, hết lượt → VOUCHER_INVALID, không tạo đơn', async () => {
  await create({ code: 'DATAT', active: false });
  await create({ code: 'HETHAN', startDate: inDays(-9), endDate: inDays(-1) });
  await create({ code: 'CHUATOI', startDate: inDays(1), endDate: inDays(9) });
  await create({ code: 'GOILON', minAmount: 200000 });
  await create({ code: 'HETLUOT', usageLimit: 1 });
  await Voucher.updateOne({ code: 'HETLUOT' }, { usedCount: 1 });
  for (const code of ['KHONGCO', 'DATAT', 'HETHAN', 'CHUATOI', 'GOILON', 'HETLUOT', { $ne: null }]) {
    const res = await buy(lan, elderOfLan, code);
    expect([code, res.status, res.body.error?.code]).toEqual([code, 409, 'VOUCHER_INVALID']);
  }
  expect(await Payment.countDocuments()).toBe(0);
  expect(await Subscription.countDocuments()).toBe(0);
});

test('IPN: đúng số tiền sau giảm → PAID, tính 1 lượt; IPN gửi lại (kể cả cùng lúc) không tính thêm', async () => {
  await create();
  const { paymentId } = (await buy(lan, elderOfLan, 'GIAM10')).body.data;
  const { orderId } = await Payment.findById(paymentId);

  expect((await vnpayIpn(orderId, 99000)).RspCode).toBe('04'); // giá gốc = sai số tiền
  expect(await usedCountOf('GIAM10')).toBe(0);

  await Promise.all([vnpayIpn(orderId, 89100), vnpayIpn(orderId, 89100)]);
  await vnpayIpn(orderId, 89100);
  expect((await Payment.findById(paymentId)).status).toBe('PAID');
  expect(await usedCountOf('GIAM10')).toBe(1);
});

test('IPN thất bại → không tính lượt, người mua dùng lại mã được', async () => {
  await create();
  const { paymentId } = (await buy(lan, elderOfLan, 'GIAM10')).body.data;
  await vnpayIpn((await Payment.findById(paymentId)).orderId, 89100, false);
  expect((await Payment.findById(paymentId)).status).toBe('FAILED');
  expect(await usedCountOf('GIAM10')).toBe(0);
  expect((await buy(lan, elderOfLan, 'GIAM10')).status).toBe(201);
});

test('Mỗi người dùng một mã 1 lần: Lan đã trả tiền → không dùng lại được, Nam vẫn dùng được', async () => {
  await create();
  await buyAndPay(lan, elderOfLan, 'GIAM10');
  expect((await buy(lan, elderOfLan, 'GIAM10')).body.error.code).toBe('VOUCHER_INVALID');
  expect(codes(await available(lan))).toEqual([]);
  expect(codes(await available(nam))).toEqual(['GIAM10']);
  expect((await buy(nam, elderOfNam, 'GIAM10')).status).toBe(201);
});

test('Hết lượt sau khi có người trả tiền; Admin sửa mã không đổi số tiền của đơn đã tạo', async () => {
  const { id } = (await create({ usageLimit: 1 })).body.data;
  const payment = await buyAndPay(lan, elderOfLan, 'GIAM10');
  expect((await buy(nam, elderOfNam, 'GIAM10')).body.error.code).toBe('VOUCHER_INVALID');
  await api('PUT', '/api/v1/admin/vouchers/' + id, { token: admin, body: form({ value: 50 }) });
  const detail = await api('GET', '/api/v1/payments/' + payment.id, { token: lan });
  expect(detail.body.data).toMatchObject({ status: 'PAID', discount: 9900, amount: 89100, voucherCode: 'GIAM10' });
});
