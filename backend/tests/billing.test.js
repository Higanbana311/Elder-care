// Test gói & thanh toán (FR-20..22, api-spec #31–#37). Không gọi cổng thật: VNPay chỉ ký tại chỗ,
// IPN được ký bằng khóa test giống hệt cổng làm.
process.env.VNP_TMN_CODE = 'TESTTMN';
process.env.VNP_HASH_SECRET = 'vnp-test-secret';
process.env.MOMO_PARTNER_CODE = 'MOMOTEST';
process.env.MOMO_ACCESS_KEY = 'momo-access';
process.env.MOMO_SECRET_KEY = 'momo-secret';
process.env.MOMO_URL = 'http://127.0.0.1:9/khong-co'; // cổng MoMo "lỗi" → PAYMENT_GATEWAY_ERROR

const mongoose = require('mongoose');
const argon2 = require('argon2');
const app = require('../src/app');
const { connectDb } = require('../src/config/db');
const { vnpaySigned, hmac } = require('../src/utils/payGateway');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const ServicePackage = require('../src/models/ServicePackage.model');
const Subscription = require('../src/models/Subscription.model');
const Payment = require('../src/models/Payment.model');

let server;
let baseUrl;

async function api(method, path, { body, token } = {}) {
  const headers = { 'Content-Type': 'application/json' };
  if (token) headers.Authorization = 'Bearer ' + token;
  const res = await fetch(baseUrl + path, { method, headers, body: body && JSON.stringify(body) });
  const text = await res.text();
  let json = null;
  try {
    json = text ? JSON.parse(text) : null;
  } catch {
    json = text; // trang HTML #37
  }
  return { status: res.status, body: json };
}

async function loginAs(phone, role) {
  const user = await User.create({ phone, role, passwordHash: await argon2.hash('Matkhau123') });
  await Profile.create({ userId: user._id, fullName: 'Người dùng thử' });
  const res = await api('POST', '/api/v1/auth/login', { body: { phone, password: 'Matkhau123', channel: 'APP' } });
  return res.body.data.token;
}

// IPN VNPay như cổng gửi: amount tính bằng đồng
function vnpayIpn(orderId, amount, code = '00') {
  const query = vnpaySigned({
    vnp_TmnCode: 'TESTTMN',
    vnp_TxnRef: orderId,
    vnp_Amount: amount * 100,
    vnp_ResponseCode: code,
    vnp_TransactionStatus: code,
    vnp_TransactionNo: '14000001',
  });
  return api('GET', '/api/v1/payments/vnpay/ipn?' + query);
}

const DAY = 24 * 3600 * 1000;
let family;
let other;
let elderId;
let basic30;
let advanced30;

beforeAll(async () => {
  await connectDb();
  await mongoose.connection.dropDatabase();
  await Promise.all([User.syncIndexes(), Payment.syncIndexes()]);
  server = app.listen(0);
  baseUrl = 'http://localhost:' + server.address().port;
  family = await loginAs('0912300001', 'FAMILY');
  other = await loginAs('0912300002', 'FAMILY');
  const elder = await api('POST', '/api/v1/elders', { token: family, body: { fullName: 'Lê Thị Tư', dob: '1950-05-05', address: 'Đà Nẵng' } });
  elderId = elder.body.data.id;
  [basic30, advanced30] = await ServicePackage.create([
    { name: 'Basic 1 tháng', tier: 'BASIC', durationDays: 30, price: 99000 },
    { name: 'Advanced 1 tháng', tier: 'ADVANCED', durationDays: 30, price: 199000 },
    { name: 'Gói cũ', tier: 'BASIC', durationDays: 7, price: 10000, active: false },
  ]);
});

afterAll(async () => {
  server.close();
  await mongoose.disconnect();
});

const subscribe = (pkg, extra = {}) =>
  api('POST', `/api/v1/elders/${elderId}/subscriptions`, {
    token: family,
    body: { packageId: pkg.id, provider: 'VNPAY', acceptTerms: true, acceptCamera: true, ...extra },
  });

test('FR-20: chỉ hiện gói đang bán; NCT mới chưa có gói', async () => {
  const pk = await api('GET', '/api/v1/packages', { token: family });
  expect(pk.body.data.map((p) => p.name)).toEqual(['Advanced 1 tháng', 'Basic 1 tháng']);
  const subs = await api('GET', `/api/v1/elders/${elderId}/subscriptions`, { token: family });
  expect(subs.body.data).toMatchObject({ plan: null, items: [] });
});

test('FR-21: thiếu đồng ý / cổng sai → VALIDATION_ERROR; người thân khác → FORBIDDEN; gói ngừng bán → PACKAGE_INACTIVE', async () => {
  const bad = await subscribe(basic30, { provider: 'ZALO', acceptTerms: false, acceptCamera: undefined });
  expect(bad.body.error.details.map((d) => d.field).sort()).toEqual(['acceptCamera', 'acceptTerms', 'provider']);
  const forb = await api('POST', `/api/v1/elders/${elderId}/subscriptions`, { token: other, body: { packageId: basic30.id, provider: 'VNPAY', acceptTerms: true, acceptCamera: true } });
  expect(forb.body.error.code).toBe('FORBIDDEN');
  const old = await ServicePackage.findOne({ active: false });
  expect((await subscribe(old)).body.error.code).toBe('PACKAGE_INACTIVE');
});

test('FR-21: cổng MoMo lỗi → PAYMENT_GATEWAY_ERROR, đăng ký và đơn FAILED', async () => {
  const res = await subscribe(basic30, { provider: 'MOMO' });
  expect(res.status).toBe(502);
  expect(res.body.error.code).toBe('PAYMENT_GATEWAY_ERROR');
  expect(await Payment.countDocuments({ status: 'FAILED' })).toBe(1);
  expect(await Subscription.countDocuments({ status: 'FAILED' })).toBe(1);
});

let order1;
test('FR-21: đăng ký VNPay → link sandbox có chữ ký, đơn PENDING', async () => {
  const res = await subscribe(basic30);
  expect(res.status).toBe(201);
  const url = new URL(res.body.data.payUrl);
  expect(url.origin).toBe('https://sandbox.vnpayment.vn');
  expect(url.searchParams.get('vnp_Amount')).toBe('9900000');
  expect(url.searchParams.get('vnp_SecureHash')).toMatch(/^[0-9a-f]{128}$/);
  order1 = { orderId: url.searchParams.get('vnp_TxnRef'), paymentId: res.body.data.paymentId };
  expect(order1.orderId).toMatch(/^[A-Z0-9]{20}$/);
  const pay = await api('GET', '/api/v1/payments/' + order1.paymentId, { token: family });
  expect(pay.body.data).toMatchObject({ status: 'PENDING', provider: 'VNPAY', amount: 99000 });
  // Trang trả về không đổi gì
  const ret = await api('GET', '/api/v1/payments/return?vnp_TxnRef=' + order1.orderId);
  expect(ret.body).toContain('eldercare://payment-result?paymentId=' + order1.paymentId);
  expect((await Payment.findById(order1.paymentId)).status).toBe('PENDING');
});

test('FR-22: IPN sai chữ ký → 97; sai số tiền → 04; đơn vẫn PENDING', async () => {
  const forged = await api('GET', `/api/v1/payments/vnpay/ipn?vnp_TxnRef=${order1.orderId}&vnp_Amount=9900000&vnp_ResponseCode=00&vnp_TransactionStatus=00&vnp_SecureHash=abc`);
  expect(forged.body.RspCode).toBe('97');
  expect((await vnpayIpn(order1.orderId, 1000)).body.RspCode).toBe('04');
  expect((await vnpayIpn('KHONGCODONNAY', 99000)).body.RspCode).toBe('01');
  expect((await Payment.findById(order1.paymentId)).status).toBe('PENDING');
});

test('FR-22: IPN hợp lệ gửi 2 lần → chỉ kích hoạt 1 lần; NCT có gói Basic 30 ngày', async () => {
  expect((await vnpayIpn(order1.orderId, 99000)).body.RspCode).toBe('00');
  expect((await vnpayIpn(order1.orderId, 99000)).body.RspCode).toBe('02');
  const pay = await api('GET', '/api/v1/payments/' + order1.paymentId, { token: family });
  expect(pay.body.data.status).toBe('PAID');
  expect(new Date(pay.body.data.planEndDate) - Date.now()).toBeGreaterThan(29 * 86400e3); // F17 "hiệu lực đến"
  const elder = await api('GET', '/api/v1/elders/' + elderId, { token: family });
  expect(elder.body.data.plan).toMatchObject({ tier: 'BASIC', daysLeft: 30 });
  expect(await Subscription.countDocuments({ status: 'ACTIVE' })).toBe(1);
});

test('QT-04: đang Basic → mua Advanced bị SUBSCRIPTION_TIER_CONFLICT; mua Basic thì nối tiếp sau hạn cũ', async () => {
  expect((await subscribe(advanced30)).body.error.code).toBe('SUBSCRIPTION_TIER_CONFLICT');
  const first = await Subscription.findOne({ status: 'ACTIVE' });
  const res = await subscribe(basic30);
  expect(new Date(res.body.data.startDate).getTime()).toBe(first.endDate.getTime());
  const orderId = new URL(res.body.data.payUrl).searchParams.get('vnp_TxnRef');
  await vnpayIpn(orderId, 99000);
  const second = await Subscription.findOne({ status: 'ACTIVE', _id: { $ne: first._id } });
  expect(second.startDate.getTime()).toBe(first.endDate.getTime());
  expect(second.endDate.getTime() - second.startDate.getTime()).toBe(30 * DAY);
  // Gói hiện tại tính tới hạn của bản nối tiếp: còn 60 ngày
  const subs = await api('GET', `/api/v1/elders/${elderId}/subscriptions`, { token: family });
  expect(subs.body.data.plan.daysLeft).toBe(60);
  expect(subs.body.data.items[0]).toMatchObject({ packageName: 'Basic 1 tháng', status: 'ACTIVE', payment: { provider: 'VNPAY', status: 'PAID' } });
});

test('FR-22: cổng báo thất bại → đơn FAILED; IPN thành công tới sau không ghi đè thành PAID', async () => {
  const res = await subscribe(basic30);
  const orderId = new URL(res.body.data.payUrl).searchParams.get('vnp_TxnRef');
  expect((await vnpayIpn(orderId, 99000, '24')).body.RspCode).toBe('00');
  expect((await api('GET', '/api/v1/payments/' + res.body.data.paymentId, { token: family })).body.data.status).toBe('FAILED');
  expect((await vnpayIpn(orderId, 99000)).body.RspCode).toBe('02');
  expect((await Subscription.findById(res.body.data.subscriptionId)).status).toBe('FAILED');
});

test('FR-22: đơn PENDING quá 15 phút hiện EXPIRED; IPN tới muộn vẫn kích hoạt', async () => {
  const res = await subscribe(basic30);
  await Payment.collection.updateOne({ _id: new mongoose.Types.ObjectId(res.body.data.paymentId) }, { $set: { createdAt: new Date(Date.now() - 16 * 60000) } });
  expect((await api('GET', '/api/v1/payments/' + res.body.data.paymentId, { token: family })).body.data.status).toBe('EXPIRED');
  const orderId = new URL(res.body.data.payUrl).searchParams.get('vnp_TxnRef');
  expect((await vnpayIpn(orderId, 99000)).body.RspCode).toBe('00');
  expect((await Subscription.findById(res.body.data.subscriptionId)).status).toBe('ACTIVE');
});

test('FR-22: IPN MoMo đúng chữ ký → 204 và kích hoạt; sai chữ ký → 400', async () => {
  const sub = await Subscription.create({ elderId, packageId: basic30._id, purchasedBy: new mongoose.Types.ObjectId(), tier: 'BASIC', durationDays: 30, amount: 99000, consent: { termsAt: new Date(), cameraAt: new Date() } });
  await Payment.create({ subscriptionId: sub._id, elderId, userId: sub.purchasedBy, provider: 'MOMO', orderId: 'MOMOORDER00000000001', amount: 99000 });
  const b = { partnerCode: 'MOMOTEST', orderId: 'MOMOORDER00000000001', requestId: 'MOMOORDER00000000001', amount: 99000, orderInfo: 'x', orderType: 'momo_wallet', transId: 123, resultCode: 0, message: 'Thành công.', payType: 'qr', responseTime: 1, extraData: '' };
  const raw = `accessKey=momo-access&amount=${b.amount}&extraData=&message=${b.message}&orderId=${b.orderId}&orderInfo=x&orderType=momo_wallet&partnerCode=MOMOTEST&payType=qr&requestId=${b.requestId}&responseTime=1&resultCode=0&transId=123`;
  expect((await api('POST', '/api/v1/payments/momo/ipn', { body: { ...b, signature: 'sai' } })).status).toBe(400);
  expect((await api('POST', '/api/v1/payments/momo/ipn', { body: { ...b, signature: hmac('sha256', 'momo-secret', raw) } })).status).toBe(204);
  expect((await Subscription.findById(sub._id)).status).toBe('ACTIVE');
});

test('QT-12: NCT còn gói → không xóa được (ELDER_HAS_ACTIVE_SUBSCRIPTION)', async () => {
  const res = await api('DELETE', '/api/v1/elders/' + elderId, { token: family });
  expect(res.body.error.code).toBe('ELDER_HAS_ACTIVE_SUBSCRIPTION');
});
