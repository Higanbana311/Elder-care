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
