// Test lịch sử giao dịch: #115 (F27), #34 mở rộng (F28), #116 (C17).
// Đơn được ghi thẳng vào database để chọn sẵn trạng thái và giờ tạo; riêng test đầu mua gói qua API thật.
process.env.VNP_TMN_CODE = 'TESTTMN';
process.env.VNP_HASH_SECRET = 'vnp-test-secret';

const mongoose = require('mongoose');
const argon2 = require('argon2');
const app = require('../src/app');
const { connectDb } = require('../src/config/db');
const { vnpaySigned } = require('../src/utils/payGateway');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const Elder = require('../src/models/Elder.model');
const ServicePackage = require('../src/models/ServicePackage.model');
const Subscription = require('../src/models/Subscription.model');
const Payment = require('../src/models/Payment.model');

let server;
let baseUrl;

async function api(method, path, { body, token } = {}) {
  const headers = { 'Content-Type': 'application/json' };
  if (token) headers.Authorization = 'Bearer ' + token;
  const res = await fetch(baseUrl + path, { method, headers, body: body && JSON.stringify(body) });
  return { status: res.status, body: await res.json() };
}

async function loginAs(phone, role, fullName) {
  const user = await User.create({ phone, role, passwordHash: await argon2.hash('Matkhau123') });
  await Profile.create({ userId: user._id, fullName });
  const channel = role === 'ADMIN' ? 'CMS' : 'APP';
  const res = await api('POST', '/api/v1/auth/login', { body: { phone, password: 'Matkhau123', channel } });
  return { id: user._id, token: res.body.data.token };
}

let lan; // người thân 1
let nam; // người thân 2
let admin;
let elderOfLan;
let elderOfNam;
let basic30;

// Tạo 1 đơn của người thân, cách đây minutesAgo phút. createdAt phải ghi thẳng vì Mongoose không cho sửa.
async function makePayment(family, elderId, { orderId, minutesAgo, ...fields }) {
  const now = new Date();
  const sub = await Subscription.create({
    elderId,
    packageId: basic30._id,
    purchasedBy: family.id,
    tier: 'BASIC',
    durationDays: 30,
    amount: 99000,
    consent: { termsAt: now, cameraAt: now },
    // Đơn đã trả thì gói đã kích hoạt, giống sau khi IPN báo về
    ...(fields.status === 'PAID' && { status: 'ACTIVE', startDate: now, endDate: new Date(now.getTime() + 30 * 86400000) }),
  });
  const payment = await Payment.create({ subscriptionId: sub._id, elderId, userId: family.id, provider: 'VNPAY', orderId, amount: 99000, ...fields });
  await Payment.collection.updateOne({ _id: payment._id }, { $set: { createdAt: new Date(now - minutesAgo * 60000) } });
  return payment;
}

const listOf = (family, query = '') => api('GET', '/api/v1/payments' + query, { token: family.token });
const adminList = (query = '') => api('GET', '/api/v1/admin/payments' + query, { token: admin.token });
const orderIds = (res) => res.body.data.items.map((p) => p.orderId);

beforeAll(async () => {
  await connectDb();
  await mongoose.connection.dropDatabase();
  await Promise.all([User.syncIndexes(), Payment.syncIndexes()]);
  server = app.listen(0);
  baseUrl = 'http://localhost:' + server.address().port;
  lan = await loginAs('0912300001', 'FAMILY', 'Trần Thị Lan');
  nam = await loginAs('0912300002', 'FAMILY', 'Lê Văn Nam');
  admin = await loginAs('0912300003', 'ADMIN', 'Quản trị viên');
  const elderBody = { fullName: 'Lê Thị Tư', dob: '1950-05-05', address: 'Đà Nẵng' };
  elderOfLan = (await api('POST', '/api/v1/elders', { token: lan.token, body: elderBody })).body.data.id;
  elderOfNam = (await api('POST', '/api/v1/elders', { token: nam.token, body: { ...elderBody, fullName: 'Lê Văn Ba' } })).body.data.id;
  basic30 = await ServicePackage.create({ name: 'Basic 1 tháng', tier: 'BASIC', durationDays: 30, price: 99000 });

  // Lan có 5 đơn, mới nhất trước: CHO, SAT15, HETHAN, HONG, DATRA. Nam có 1 đơn đã trả.
  await makePayment(lan, elderOfLan, { orderId: 'LANCHO', minutesAgo: 1, provider: 'MOMO' });
  await makePayment(lan, elderOfLan, { orderId: 'LANSAT15', minutesAgo: 14 });
  await makePayment(lan, elderOfLan, { orderId: 'LANHETHAN', minutesAgo: 16 });
  await makePayment(lan, elderOfLan, { orderId: 'LANHONG', minutesAgo: 60, status: 'FAILED' });
  await makePayment(lan, elderOfLan, { orderId: 'LANDATRA', minutesAgo: 3 * 24 * 60, status: 'PAID', paidAt: new Date() });
  await makePayment(nam, elderOfNam, { orderId: 'NAMDATRA', minutesAgo: 30, status: 'PAID', paidAt: new Date(), amount: 199000 });
});

afterAll(async () => {
  server.close();
  await mongoose.disconnect();
});

// ---------- #115 (F27) ----------

test('#115: chỉ thấy đơn của mình, mới nhất trước, đủ trường PaymentItem', async () => {
  const res = await listOf(lan);
  expect(res.status).toBe(200);
  expect(orderIds(res)).toEqual(['LANCHO', 'LANSAT15', 'LANHETHAN', 'LANHONG', 'LANDATRA']);
  expect(res.body.data).toMatchObject({ page: 1, size: 20, total: 5 });
  expect(Object.keys(res.body.data.items[0]).sort()).toEqual(
    ['id', 'orderId', 'elderId', 'elderName', 'packageName', 'tier', 'durationDays', 'provider', 'status', 'originalAmount', 'discount', 'amount', 'voucherCode', 'createdAt', 'paidAt'].sort(),
  );
  expect(res.body.data.items[0]).toMatchObject({ elderName: 'Lê Thị Tư', packageName: 'Basic 1 tháng', tier: 'BASIC', durationDays: 30, provider: 'MOMO' });
  expect(orderIds(await listOf(nam))).toEqual(['NAMDATRA']);
});

test('#115: đơn chờ quá 15 phút là EXPIRED; lọc PENDING / EXPIRED khớp với trạng thái hiện ra', async () => {
  const all = (await listOf(lan)).body.data.items;
  for (const status of ['PENDING', 'EXPIRED', 'PAID', 'FAILED']) {
    const res = await listOf(lan, '?status=' + status);
    expect(orderIds(res)).toEqual(all.filter((p) => p.status === status).map((p) => p.orderId));
  }
  expect(orderIds(await listOf(lan, '?status=EXPIRED'))).toEqual(['LANHETHAN']);
  expect(orderIds(await listOf(lan, '?status=PENDING'))).toEqual(['LANCHO', 'LANSAT15']);
});

test('#115: phân trang và lọc theo người cao tuổi', async () => {
  const page2 = await listOf(lan, '?page=2&size=2');
  expect(orderIds(page2)).toEqual(['LANHETHAN', 'LANHONG']);
  expect(page2.body.data.total).toBe(5);
  expect((await listOf(lan, '?elderId=' + elderOfLan)).body.data.total).toBe(5);
  expect((await listOf(lan, '?elderId=' + elderOfNam)).body.data.total).toBe(0); // người già của người khác → không thấy đơn nào
});

test('#115: sai bộ lọc → VALIDATION_ERROR; Admin → FORBIDDEN; chưa đăng nhập → 401', async () => {
  const bad = await listOf(lan, '?status=ABC&elderId=1');
  expect(bad.body.error.code).toBe('VALIDATION_ERROR');
  expect(bad.body.error.details.map((d) => d.field).sort()).toEqual(['elderId', 'status']);
  expect((await listOf(admin)).body.error.code).toBe('FORBIDDEN');
  expect((await api('GET', '/api/v1/payments')).status).toBe(401);
});

// ---------- #34 mở rộng (F28, F17) ----------

test('#34: người tạo đơn xem được, người thân khác → FORBIDDEN', async () => {
  const p = await Payment.findOne({ orderId: 'LANDATRA' });
  const res = await api('GET', '/api/v1/payments/' + p.id, { token: lan.token });
  expect(res.body.data).toMatchObject({ orderId: 'LANDATRA', status: 'PAID', elderName: 'Lê Thị Tư', packageName: 'Basic 1 tháng' });
  // Trường cũ F17 đang dùng vẫn còn
  expect(res.body.data).toHaveProperty('subscriptionId', p.subscriptionId.toString());
  expect(new Date(res.body.data.planEndDate).getTime()).toBeGreaterThan(Date.now());
  expect((await api('GET', '/api/v1/payments/' + p.id, { token: nam.token })).body.error.code).toBe('FORBIDDEN');
});

test('Đơn cũ không có originalAmount → trả bằng amount, discount 0, voucherCode null', async () => {
  const p = await Payment.findOne({ orderId: 'LANDATRA' });
  await Payment.collection.updateOne({ _id: p._id }, { $unset: { originalAmount: '', discount: '' } });
  const expected = { originalAmount: 99000, discount: 0, amount: 99000, voucherCode: null };
  expect((await api('GET', '/api/v1/payments/' + p.id, { token: lan.token })).body.data).toMatchObject(expected);
  expect((await listOf(lan, '?status=PAID')).body.data.items[0]).toMatchObject(expected);
});

test('Hồ sơ người cao tuổi đã xóa → người tạo đơn vẫn xem được đơn cũ', async () => {
  await Elder.updateOne({ _id: elderOfNam }, { status: 'DELETED' });
  const p = await Payment.findOne({ orderId: 'NAMDATRA' });
  const res = await api('GET', '/api/v1/payments/' + p.id, { token: nam.token });
  expect(res.body.data).toMatchObject({ orderId: 'NAMDATRA', elderName: 'Lê Văn Ba' });
});

// ---------- #116 (C17) ----------

test('#116: Admin thấy đơn của mọi người kèm tên, SĐT người mua; paidTotal cộng các đơn PAID', async () => {
  const res = await adminList();
  expect(res.body.data).toMatchObject({ total: 6, paidTotal: 99000 + 199000 });
  expect(res.body.data.items.find((p) => p.orderId === 'NAMDATRA')).toMatchObject({ buyerName: 'Lê Văn Nam', buyerPhone: '0912300002' });
  // paidTotal tính cả các trang khác, không chỉ trang đang xem
  expect((await adminList('?size=1')).body.data.paidTotal).toBe(298000);
});

test('#116: tìm theo mã đơn, SĐT, tên; lọc trạng thái, cổng, khoảng ngày', async () => {
  expect(orderIds(await adminList('?q=namda'))).toEqual(['NAMDATRA']);
  expect((await adminList('?q=0912300001')).body.data).toMatchObject({ total: 5, paidTotal: 99000 });
  expect(orderIds(await adminList('?q=' + encodeURIComponent('văn nam')))).toEqual(['NAMDATRA']);
  expect(orderIds(await adminList('?status=EXPIRED'))).toEqual(['LANHETHAN']);
  expect((await adminList('?status=EXPIRED')).body.data.paidTotal).toBe(0);
  expect(orderIds(await adminList('?provider=MOMO'))).toEqual(['LANCHO']);
  const yesterday = new Date(Date.now() - 24 * 3600 * 1000).toISOString();
  expect(orderIds(await adminList('?to=' + yesterday))).toEqual(['LANDATRA']);
  expect((await adminList('?from=' + yesterday)).body.data).toMatchObject({ total: 5, paidTotal: 199000 });
  // Lọc trạng thái và ngày cùng lúc: hai điều kiện đều về createdAt, không được đè nhau
  expect(orderIds(await adminList(`?status=EXPIRED&to=${yesterday}`))).toEqual([]);
});

test('#116: người thân → FORBIDDEN; bộ lọc sai → VALIDATION_ERROR', async () => {
  expect((await api('GET', '/api/v1/admin/payments', { token: lan.token })).body.error.code).toBe('FORBIDDEN');
  const bad = await adminList('?status=ABC&provider=ZALO&from=abc');
  expect(bad.body.error.details.map((d) => d.field).sort()).toEqual(['from', 'provider', 'status']);
});

// ---------- Mua gói thật qua API ----------

test('Mua gói qua API: đơn lưu originalAmount, IPN báo về thì lịch sử chuyển từ PENDING sang PAID', async () => {
  const res = await api('POST', `/api/v1/elders/${elderOfLan}/subscriptions`, {
    token: lan.token,
    body: { packageId: basic30.id, provider: 'VNPAY', acceptTerms: true, acceptCamera: true },
  });
  const { paymentId, payUrl } = res.body.data;
  expect(await Payment.findById(paymentId)).toMatchObject({ originalAmount: 99000, discount: 0, amount: 99000 });
  expect((await listOf(lan)).body.data.items[0]).toMatchObject({ id: paymentId, status: 'PENDING', paidAt: null });

  const orderId = new URL(payUrl).searchParams.get('vnp_TxnRef');
  const ipn = vnpaySigned({ vnp_TmnCode: 'TESTTMN', vnp_TxnRef: orderId, vnp_Amount: 9900000, vnp_ResponseCode: '00', vnp_TransactionStatus: '00', vnp_TransactionNo: '1' });
  expect((await api('GET', '/api/v1/payments/vnpay/ipn?' + ipn)).body.RspCode).toBe('00');

  const item = (await listOf(lan)).body.data.items[0];
  expect(item).toMatchObject({ id: paymentId, status: 'PAID' });
  expect(item.paidAt).not.toBeNull();
});
