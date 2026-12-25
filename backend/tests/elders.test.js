// Test hồ sơ NCT (FR-10) và gắn máy NCT (FR-12). MongoDB tạm do tests/global-setup.js bật.
const mongoose = require('mongoose');
const argon2 = require('argon2');
const app = require('../src/app');
const { connectDb } = require('../src/config/db');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const Elder = require('../src/models/Elder.model');
const { encrypt } = require('../src/utils/crypto');

let server;
let baseUrl;

// Gọi API, trả { status, body }. token = Bearer người dùng, deviceKey = khóa máy NCT
async function api(method, path, { body, token, deviceKey } = {}) {
  const headers = { 'Content-Type': 'application/json' };
  if (token) headers.Authorization = 'Bearer ' + token;
  if (deviceKey) headers['X-Device-Key'] = deviceKey;
  const res = await fetch(baseUrl + '/api/v1' + path, { method, headers, body: body && JSON.stringify(body) });
  const text = await res.text();
  return { status: res.status, body: text ? JSON.parse(text) : null };
}

// Tạo tài khoản trong DB rồi đăng nhập, trả token
async function loginAs(phone, role) {
  const user = await User.create({ phone, role, passwordHash: await argon2.hash('Matkhau123') });
  await Profile.create({ userId: user._id, fullName: 'Người dùng thử' });
  const channel = role === 'MONITOR' ? 'CMS' : 'APP';
  const res = await api('POST', '/auth/login', { body: { phone, password: 'Matkhau123', channel } });
  return res.body.data.token;
}

const hoa = { fullName: 'Nguyễn Thị Hoa', dob: '1948-03-15', gender: 'FEMALE', address: '12 Lê Lợi, Quận 1', phone: '', note: '' };

let familyA;
let familyB;
let monitor;
let elderId;

beforeAll(async () => {
  await connectDb();
  await mongoose.connection.dropDatabase();
  await User.syncIndexes();
  await Elder.syncIndexes();
  server = app.listen(0);
  baseUrl = 'http://localhost:' + server.address().port;
  familyA = await loginAs('0912100001', 'FAMILY');
  familyB = await loginAs('0912100002', 'FAMILY');
  monitor = await loginAs('0912100003', 'MONITOR');
});

afterAll(async () => {
  server.close();
  await mongoose.disconnect();
});

test('FR-10: thêm NCT sai dữ liệu → VALIDATION_ERROR từng trường', async () => {
  const res = await api('POST', '/elders', { token: familyA, body: { fullName: 'A', dob: '2010-01-01', gender: 'X', address: '' } });
  expect(res.status).toBe(400);
  expect(res.body.error.details.map((d) => d.field).sort()).toEqual(['address', 'dob', 'fullName', 'gender']);
});

test('FR-10: thêm NCT → 201, ô trống bỏ qua, tính tuổi, chưa gắn máy', async () => {
  const res = await api('POST', '/elders', { token: familyA, body: hoa });
  expect(res.status).toBe(201);
  expect(res.body.data).toMatchObject({ fullName: 'Nguyễn Thị Hoa', dob: '1948-03-15', phone: null, note: null, devicePaired: false, device: null, plan: null });
  expect(res.body.data.age).toBeGreaterThanOrEqual(77);
  elderId = res.body.data.id;
});

test('FR-10: danh sách chỉ có NCT của mình', async () => {
  expect((await api('GET', '/elders', { token: familyA })).body.data).toHaveLength(1);
  expect((await api('GET', '/elders', { token: familyB })).body.data).toHaveLength(0);
});

test('QT-02: người thân khác không xem / sửa được → FORBIDDEN; NV theo dõi xem được NCT chưa phân công', async () => {
  expect((await api('GET', '/elders/' + elderId, { token: familyB })).body.error.code).toBe('FORBIDDEN');
  expect((await api('PUT', '/elders/' + elderId, { token: familyB, body: hoa })).body.error.code).toBe('FORBIDDEN');
  const forMonitor = await api('GET', '/elders/' + elderId, { token: monitor });
  expect(forMonitor.status).toBe(200);
  expect(forMonitor.body.data.family).toEqual({ fullName: expect.any(String), phone: expect.stringMatching(/^0\d{9}$/) });
  expect((await api('GET', '/elders/' + elderId, { token: familyA })).body.data.family).toBeUndefined();
  expect((await api('POST', '/elders', { token: monitor, body: hoa })).body.error.code).toBe('FORBIDDEN');
  expect((await api('GET', '/elders/abc', { token: familyA })).body.error.code).toBe('NOT_FOUND');
});

test('FR-10: sửa NCT', async () => {
  const res = await api('PUT', '/elders/' + elderId, { token: familyA, body: { ...hoa, phone: '+84 912 000 009' } });
  expect(res.status).toBe(200);
  expect(res.body.data.phone).toBe('0912000009');
});

test('FR-10: tiền sử bệnh theo Mẫu số 03 — lưu mã hóa, sai giá trị báo lỗi, gửi rỗng thì xóa', async () => {
  const bad = await api('PUT', '/elders/' + elderId, { token: familyA, body: { ...hoa, bloodType: 'C', conditions: ['HEART', 'HEART'], idNumber: '12' } });
  expect(bad.body.error.details.map((d) => d.field).sort()).toEqual(['bloodType', 'conditions', 'idNumber']);

  const history = { otherCondition: 'Thoái hóa khớp gối', familyHistory: 'Mẹ bị tai biến', treatment: 'Amlodipin 5 mg' };
  const res = await api('PUT', '/elders/' + elderId, {
    token: familyA,
    body: { ...hoa, bloodType: 'O', idNumber: '0791 4800 0123', conditions: ['HYPERTENSION', 'PACEMAKER'], ...history },
  });
  expect(res.body.data).toMatchObject({ bloodType: 'O', idNumber: '079148000123', conditions: ['HYPERTENSION', 'PACEMAKER'], ...history });
  const raw = await Elder.findById(elderId).lean();
  for (const f of ['conditions', 'idNumberEnc', 'otherCondition', 'familyHistory', 'treatment']) expect(raw[f]).toMatch(/^v1:/); // NFR-13

  const cleared = await api('PUT', '/elders/' + elderId, {
    token: familyA,
    body: { ...hoa, bloodType: '', idNumber: '', conditions: [], otherCondition: ' ', familyHistory: '', treatment: '' },
  });
  expect(cleared.body.data).toMatchObject({ bloodType: null, idNumber: null, conditions: [], otherCondition: null, familyHistory: null, treatment: null });
});

test('FR-10: mã bệnh bản cũ (gộp 2 mục) đọc ra mã mới', async () => {
  await Elder.updateOne({ _id: elderId }, { conditions: encrypt('SENSORY,NEURO_MENTAL,EYE') });
  const res = await api('GET', '/elders/' + elderId, { token: familyA });
  expect(res.body.data.conditions).toEqual(['EYE', 'EAR', 'NEURO', 'MENTAL']);
});

test('Hồ sơ cũ lưu trước khi có mã hóa: vẫn mở được, hiện nguyên văn', async () => {
  await Elder.updateOne({ _id: elderId }, { otherCondition: 'Thoái hóa khớp', treatment: 'Aspirin 81 mg: 1 viên sáng' });
  const res = await api('GET', '/elders/' + elderId, { token: familyA });
  expect(res.status).toBe(200);
  expect(res.body.data).toMatchObject({ otherCondition: 'Thoái hóa khớp', treatment: 'Aspirin 81 mg: 1 viên sáng' });
});

test('FR-12: tạo mã → máy NCT quét → có khóa thiết bị, F07 thấy đã gắn, mã không dùng lại được', async () => {
  const codeRes = await api('POST', `/elders/${elderId}/pair-code`, { token: familyA });
  expect(codeRes.status).toBe(201);
  const { code, qrText, expiresAt } = codeRes.body.data;
  expect(qrText).toBe('eldercare://pair?code=' + code);
  const since = new Date(new Date(expiresAt) - 5 * 60000).toISOString();

  expect((await api('GET', `/elders/${elderId}/pair-status?since=${since}`, { token: familyA })).body.data.paired).toBe(false);

  const pairRes = await api('POST', '/device/pair', { body: { code } });
  expect(pairRes.status).toBe(201);
  expect(pairRes.body.data.elder).toEqual({ id: elderId, fullName: 'Nguyễn Thị Hoa' });
  const key = pairRes.body.data.deviceKey;

  expect((await api('GET', `/elders/${elderId}/pair-status?since=${since}`, { token: familyA })).body.data.paired).toBe(true);
  expect((await api('POST', '/device/pair', { body: { code } })).body.error.code).toBe('PAIR_CODE_INVALID');

  const me = await api('GET', '/device/me', { deviceKey: key });
  expect(me.body.data.elder.fullName).toBe('Nguyễn Thị Hoa');
  expect((await api('PUT', '/device/push-token', { deviceKey: key, body: { fcmToken: 'tok' } })).status).toBe(204);

  const elder = await api('GET', '/elders/' + elderId, { token: familyA });
  expect(elder.body.data.device.state).toBe('ONLINE');
  expect(await Elder.countDocuments({ 'device.keyHash': key })).toBe(0); // DB chỉ giữ bản băm
});

test('FR-12 AC: mã quá hạn CFG-01 → PAIR_CODE_INVALID', async () => {
  const { code } = (await api('POST', `/elders/${elderId}/pair-code`, { token: familyA })).body.data;
  await Elder.updateOne({ _id: elderId }, { pairCodeExpiresAt: new Date(Date.now() - 1000) });
  expect((await api('POST', '/device/pair', { body: { code } })).body.error.code).toBe('PAIR_CODE_INVALID');
});

test('FR-12 AC: gắn máy mới → máy cũ DEVICE_KEY_INVALID; gỡ máy → máy mới cũng hết hiệu lực', async () => {
  const pairOnce = async () => {
    const { code } = (await api('POST', `/elders/${elderId}/pair-code`, { token: familyA })).body.data;
    return (await api('POST', '/device/pair', { body: { code } })).body.data.deviceKey;
  };
  const oldKey = await pairOnce();
  const newKey = await pairOnce();
  expect((await api('GET', '/device/me', { deviceKey: oldKey })).body.error.code).toBe('DEVICE_KEY_INVALID');
  expect((await api('GET', '/device/me', { deviceKey: newKey })).status).toBe(200);

  expect((await api('DELETE', `/elders/${elderId}/device`, { token: familyA })).status).toBe(204);
  expect((await api('GET', '/device/me', { deviceKey: newKey })).body.error.code).toBe('DEVICE_KEY_INVALID');
});

test('FR-10: xóa NCT → biến khỏi danh sách, xem lại → NOT_FOUND', async () => {
  expect((await api('DELETE', '/elders/' + elderId, { token: familyA })).status).toBe(204);
  expect((await api('GET', '/elders', { token: familyA })).body.data).toHaveLength(0);
  expect((await api('GET', '/elders/' + elderId, { token: familyA })).body.error.code).toBe('NOT_FOUND');
  expect((await Elder.findById(elderId)).status).toBe('DELETED'); // xóa mềm
});
