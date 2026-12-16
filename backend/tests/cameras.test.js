// Test camera (FR-13, api-spec #22–#25) và phân công NCT (FR-64, api-spec #59, #73, #74).
const mongoose = require('mongoose');
const argon2 = require('argon2');
const jwt = require('jsonwebtoken');
const app = require('../src/app');
const { connectDb } = require('../src/config/db');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const Camera = require('../src/models/Camera.model');
const Subscription = require('../src/models/Subscription.model');

let server;
let baseUrl;

async function api(method, path, { token, body } = {}) {
  const headers = {};
  if (token) headers.Authorization = 'Bearer ' + token;
  if (body) headers['Content-Type'] = 'application/json';
  const res = await fetch(baseUrl + '/api/v1' + path, { method, headers, body: body ? JSON.stringify(body) : undefined });
  const text = await res.text();
  return { status: res.status, body: text ? JSON.parse(text) : null };
}

async function createUser(phone, role, fullName = 'Người dùng thử') {
  const user = await User.create({ phone, role, passwordHash: await argon2.hash('Matkhau123') });
  await Profile.create({ userId: user._id, fullName });
  return user;
}

async function loginAs(phone, role) {
  await createUser(phone, role);
  const res = await api('POST', '/auth/login', { body: { phone, password: 'Matkhau123', channel: role === 'MONITOR' ? 'CMS' : 'APP' } });
  return res.body.data.token;
}

// Token Admin cho test: ký token CMS thẳng, không cần gọi /auth/login
function adminToken(user) {
  return jwt.sign({ sub: user.id, role: 'ADMIN', tv: 0, ch: 'CMS' }, process.env.JWT_SECRET);
}

// serial suy từ tên → mỗi tên một serial, sửa cùng tên giữ serial cũ
const serialOf = (name) => 'SN' + Buffer.from(name).toString('hex').slice(0, 20).toUpperCase();
const cam = (name, extra = {}) => ({ serial: serialOf(name), name, roomLocation: 'Phòng khách', rtspUrl: 'rtsp://admin:mk@192.168.1.10:554/s1', ...extra });

let familyA;
let familyB;
let monitorToken;
let elderId;

beforeAll(async () => {
  await connectDb();
  await mongoose.connection.dropDatabase();
  await User.syncIndexes();
  server = app.listen(0);
  baseUrl = 'http://localhost:' + server.address().port;
  familyA = await loginAs('0912300001', 'FAMILY');
  familyB = await loginAs('0912300002', 'FAMILY');
  monitorToken = await loginAs('0912300003', 'MONITOR');
  const res = await api('POST', '/elders', { token: familyA, body: { fullName: 'Lê Thị Tư', dob: '1944-02-02', address: '9 Nguyễn Huệ' } });
  elderId = res.body.data.id;
});

afterAll(async () => {
  server.close();
  await mongoose.disconnect();
});

// ---------- FR-13 camera ----------

test('FR-13: thêm camera sai từng ô → VALIDATION_ERROR', async () => {
  const res = await api('POST', `/elders/${elderId}/cameras`, { token: familyA, body: { serial: 'AB', name: 'A', roomLocation: '', rtspUrl: 'http://x', enabled: 'có' } });
  expect(res.status).toBe(400);
  expect(res.body.error.details.map((d) => d.field).sort()).toEqual(['enabled', 'name', 'roomLocation', 'rtspUrl', 'serial']);

  const noSerial = await api('POST', `/elders/${elderId}/cameras`, { token: familyA, body: { ...cam('Không serial'), serial: undefined } });
  expect(noSerial.status).toBe(400);
  expect(noSerial.body.error.details.map((d) => d.field)).toEqual(['serial']);
});

test('FR-13: thêm camera → không trả rtspUrl, RTSP lưu mã hóa, trạng thái OFFLINE; trùng tên bị chặn', async () => {
  const res = await api('POST', `/elders/${elderId}/cameras`, { token: familyA, body: cam('Camera khách') });
  expect(res.status).toBe(201);
  expect(res.body.data).toMatchObject({ name: 'Camera khách', roomLocation: 'Phòng khách', enabled: true, state: 'OFFLINE', lastSeenAt: null });
  expect(res.body.data.rtspUrl).toBeUndefined();
  const saved = await Camera.findById(res.body.data.id);
  expect(saved.rtspUrl).toMatch(/^v1:/);

  const dup = await api('POST', `/elders/${elderId}/cameras`, { token: familyA, body: cam('Camera khách', { serial: 'KHAC-0001' }) });
  expect(dup.status).toBe(400);
  expect(dup.body.error.details.map((d) => d.field)).toEqual(['name']);
});

test('Serial: bỏ khoảng trắng + viết hoa khi lưu; trùng serial (kể cả NCT khác) bị chặn ở ô serial', async () => {
  const res = await api('POST', `/elders/${elderId}/cameras`, { token: familyA, body: cam('Cam serial', { serial: ' 9e0a bc12 ' }) });
  expect(res.status).toBe(201);
  expect(res.body.data.serial).toBe('9E0ABC12');

  const other = await api('POST', '/elders', { token: familyB, body: { fullName: 'Ngô Văn Năm', dob: '1945-05-05', address: '1 Lý Thường Kiệt' } });
  const dup = await api('POST', `/elders/${other.body.data.id}/cameras`, { token: familyB, body: cam('Cam nhà B', { serial: '9E0ABC12' }) });
  expect(dup.status).toBe(400);
  expect(dup.body.error.details).toEqual([{ field: 'serial', message: 'Số serial đã gắn với camera khác' }]);

  expect((await api('DELETE', `/cameras/${res.body.data.id}`, { token: familyA })).status).toBe(204);
});

test('FR-13: sửa bỏ trống rtspUrl giữ địa chỉ cũ; tắt giám sát → DISABLED; trang NCT có thẻ camera', async () => {
  const list = await api('GET', `/elders/${elderId}/cameras`, { token: familyA });
  const id = list.body.data[0].id;
  const before = (await Camera.findById(id)).rtspUrl;

  const res = await api('PUT', `/cameras/${id}`, { token: familyA, body: { serial: serialOf('Camera khách'), name: 'Camera khách', roomLocation: 'Phòng ngủ', rtspUrl: '', enabled: false } });
  expect(res.status).toBe(200);
  expect(res.body.data).toMatchObject({ roomLocation: 'Phòng ngủ', enabled: false, state: 'DISABLED' });
  expect((await Camera.findById(id)).rtspUrl).toBe(before);

  const elder = await api('GET', `/elders/${elderId}`, { token: familyA });
  expect(elder.body.data.cameras).toEqual([{ id, serial: serialOf('Camera khách'), name: 'Camera khách', state: 'DISABLED', approval: 'PENDING' }]);
});

test('FR-13: tối đa 4 camera → CAMERA_LIMIT', async () => {
  for (const n of ['Cam 2', 'Cam 3', 'Cam 4']) {
    expect((await api('POST', `/elders/${elderId}/cameras`, { token: familyA, body: cam(n) })).status).toBe(201);
  }
  const res = await api('POST', `/elders/${elderId}/cameras`, { token: familyA, body: cam('Cam 5') });
  expect(res.status).toBe(409);
  expect(res.body.error.code).toBe('CAMERA_LIMIT');
});

test('FR-13: người thân khác bị chặn; NV theo dõi xem được nhưng không sửa', async () => {
  const id = (await api('GET', `/elders/${elderId}/cameras`, { token: familyA })).body.data[0].id;
  expect((await api('GET', `/elders/${elderId}/cameras`, { token: familyB })).status).toBe(403);
  expect((await api('DELETE', `/cameras/${id}`, { token: familyB })).status).toBe(403);
  expect((await api('GET', `/elders/${elderId}/cameras`, { token: monitorToken })).status).toBe(200);
  expect((await api('PUT', `/cameras/${id}`, { token: monitorToken, body: cam('Đổi tên') })).status).toBe(403);
});

test('FR-13: xóa camera → 204, xóa lại → 404', async () => {
  const id = (await api('GET', `/elders/${elderId}/cameras`, { token: familyA })).body.data[3].id;
  expect((await api('DELETE', `/cameras/${id}`, { token: familyA })).status).toBe(204);
  expect((await api('DELETE', `/cameras/${id}`, { token: familyA })).status).toBe(404);
});

// ---------- FR-64 phân công ----------

describe('FR-64 phân công NCT', () => {
  let admin;
  let monA;
  let monB;
  let paidElder;
  let freeElder;

  beforeAll(async () => {
    admin = adminToken(await createUser('0912300010', 'ADMIN', 'Quản trị'));
    monA = await createUser('0912300011', 'MONITOR', 'Nhân viên An');
    monB = await createUser('0912300012', 'MONITOR', 'Nhân viên Bình');
    paidElder = (await api('POST', '/elders', { token: familyA, body: { fullName: 'Có Gói', dob: '1950-01-01', address: 'HN' } })).body.data.id;
    freeElder = (await api('POST', '/elders', { token: familyA, body: { fullName: 'Chưa Gói', dob: '1950-01-01', address: 'HN' } })).body.data.id;
    const now = Date.now();
    await Subscription.create({
      elderId: paidElder, packageId: new mongoose.Types.ObjectId(), purchasedBy: monA._id, tier: 'BASIC', durationDays: 30,
      amount: 99000, status: 'ACTIVE', startDate: new Date(now - 86400000), endDate: new Date(now + 29 * 86400000),
      consent: { termsAt: new Date(), cameraAt: new Date() },
    });
  });

  test('không phải Admin → FORBIDDEN', async () => {
    expect((await api('GET', '/admin/elders', { token: monitorToken })).status).toBe(403);
    expect((await api('PUT', '/admin/elders/assign', { token: familyA, body: {} })).status).toBe(403);
  });

  test('tab "Chưa phân công" chỉ có NCT còn gói và chưa giao', async () => {
    const res = await api('GET', '/admin/elders?assigned=false', { token: admin });
    expect(res.status).toBe(200);
    expect(res.body.data).toMatchObject({ page: 1, size: 20, total: 1 });
    expect(res.body.data.items[0]).toMatchObject({ id: paidElder, plan: { tier: 'BASIC' }, assignedTo: null, needsReassign: true });
  });

  test('giao cho người không phải NV theo dõi đang hoạt động / danh sách rỗng → VALIDATION_ERROR', async () => {
    const res = await api('PUT', '/admin/elders/assign', { token: admin, body: { elderIds: [], monitorId: (await User.findOne({ role: 'FAMILY' })).id } });
    expect(res.status).toBe(400);
    expect(res.body.error.details.map((d) => d.field).sort()).toEqual(['elderIds', 'monitorId']);
  });

  test('giao → hết ở "Chưa phân công", hiện ở "Đã phân công" của người đó, assignedCount tăng', async () => {
    const res = await api('PUT', '/admin/elders/assign', { token: admin, body: { elderIds: [paidElder, freeElder], monitorId: monA.id } });
    expect(res.body.data).toEqual({ updated: 2 });
    expect((await api('GET', '/admin/elders?assigned=false', { token: admin })).body.data.total).toBe(0);
    const mine = await api('GET', `/admin/elders?assigned=true&monitorId=${monA.id}`, { token: admin });
    expect(mine.body.data.items.map((e) => e.fullName)).toEqual(['Chưa Gói', 'Có Gói']);
    expect(mine.body.data.items[1].assignedTo).toEqual({ id: monA.id, fullName: 'Nhân viên An', status: 'ACTIVE' });
    expect(mine.body.data.items[1].activatedAt).not.toBeNull(); // C13 cột ngày kích hoạt
    expect(mine.body.data.items[0].activatedAt).toBeNull(); // chưa có gói

    const users = await api('GET', '/admin/users?role=MONITOR&status=ACTIVE&q=an', { token: admin });
    expect(users.body.data.items).toEqual([expect.objectContaining({ id: monA.id, fullName: 'Nhân viên An', assignedCount: 2 })]);
  });

  test('QT-14: NV được giao bị khóa → NCT còn gói quay lại "Chưa phân công"; giao lại được', async () => {
    await User.updateOne({ _id: monA._id }, { status: 'LOCKED' });
    const res = await api('GET', '/admin/elders?assigned=false', { token: admin });
    expect(res.body.data.items).toEqual([expect.objectContaining({ id: paidElder, needsReassign: true, assignedTo: expect.objectContaining({ status: 'LOCKED' }) })]);

    const again = await api('PUT', '/admin/elders/assign', { token: admin, body: { elderIds: [paidElder], monitorId: monB.id } });
    expect(again.body.data).toEqual({ updated: 1 });
    expect((await api('GET', '/admin/elders?assigned=false', { token: admin })).body.data.total).toBe(0);
  });
});

describe('FR-41 xem trực tiếp (#26, #80)', () => {
  let camId;
  const hook = (body) => api('POST', '/internal/live-auth', { body });

  beforeAll(async () => {
    camId = (await api('POST', `/elders/${elderId}/cameras`, { token: familyA, body: cam('Camera xem thử') })).body.data.id;
    expect((await api('POST', `/cameras/${camId}/live`, { token: familyA })).body.error.code).toBe('CAMERA_NOT_APPROVED'); // chưa duyệt
    await Camera.updateOne({ _id: camId }, { approval: 'APPROVED' });
  });

  test('camera OFFLINE → LIVE_NOT_AVAILABLE; người thân khác → FORBIDDEN', async () => {
    expect((await api('POST', `/cameras/${camId}/live`, { token: familyA })).body.error.code).toBe('LIVE_NOT_AVAILABLE');
    expect((await api('POST', `/cameras/${camId}/live`, { token: familyB })).status).toBe(403);
  });

  test('camera ONLINE → token 5 phút; MediaMTX hỏi đúng đường → 200 + expireAt; sai đường / không phải read / không token → 401', async () => {
    await Camera.updateOne({ _id: camId }, { status: 'ONLINE' });
    const res = await api('POST', `/cameras/${camId}/live`, { token: monitorToken });
    expect(res.status).toBe(201);
    const { hlsUrl, token, expiresAt } = res.body.data;
    expect(hlsUrl).toContain(`/live/cam_${camId}/index.m3u8?token=${token}`);
    expect(new Date(expiresAt) - Date.now()).toBeGreaterThan(4 * 60e3);

    const ok = await hook({ action: 'read', path: `cam_${camId}`, protocol: 'hls', token });
    expect(ok.status).toBe(200);
    expect(new Date(ok.body.expireAt).getTime()).toBe(new Date(expiresAt).getTime());
    expect((await hook({ action: 'read', path: `cam_${camId}`, query: `token=${token}` })).status).toBe(200); // token trên URL
    expect((await hook({ action: 'read', path: 'cam_khac', token })).status).toBe(401);
    expect((await hook({ action: 'publish', path: `cam_${camId}`, token })).status).toBe(401);
    expect((await hook({ action: 'read', path: `cam_${camId}` })).status).toBe(401);
  });

  test('AC: token xem đã hết hạn → MediaMTX bị từ chối', async () => {
    const old = jwt.sign({ purpose: 'live', cam: camId, exp: Math.floor(Date.now() / 1000) - 10 }, process.env.JWT_SECRET);
    expect((await hook({ action: 'read', path: `cam_${camId}`, token: old })).status).toBe(401);
    const login = jwt.sign({ sub: camId, role: 'FAMILY', tv: 0, ch: 'APP' }, process.env.JWT_SECRET); // token đăng nhập không dùng xem được
    expect((await hook({ action: 'read', path: `cam_${camId}`, token: login })).status).toBe(401);
  });

  test('tắt giám sát → LIVE_NOT_AVAILABLE', async () => {
    await api('PUT', `/cameras/${camId}`, { token: familyA, body: { ...cam('Camera xem thử'), rtspUrl: '', enabled: false } });
    expect((await api('POST', `/cameras/${camId}/live`, { token: familyA })).body.error.code).toBe('LIVE_NOT_AVAILABLE');
  });
});

describe('Duyệt camera (#72, #72b)', () => {
  let admin;
  let id;
  const review = (body, token = admin) => api('POST', `/admin/cameras/${id}/review`, { token, body });

  beforeAll(async () => {
    admin = adminToken(await createUser('0912300020', 'ADMIN', 'Quản trị duyệt'));
    await Camera.deleteMany({ elderId }); // tránh giới hạn 4 camera / NCT
    id = (await api('POST', `/elders/${elderId}/cameras`, { token: familyA, body: cam('Camera duyệt') })).body.data.id;
  });

  test('người thân thêm → Chờ duyệt, Admin thấy đầu bảng kèm người thân, counts.PENDING; chỉ Admin duyệt được', async () => {
    expect((await api('GET', `/elders/${elderId}/cameras`, { token: familyA })).body.data[0]).toMatchObject({ id, approval: 'PENDING', rejectReason: null });
    const list = (await api('GET', '/admin/cameras?approval=PENDING', { token: admin })).body.data;
    expect(list.counts.PENDING).toBe(1);
    expect(list.items).toEqual([expect.objectContaining({ id, approval: 'PENDING', family: expect.objectContaining({ phone: expect.any(String) }) })]);
    expect((await review({ action: 'APPROVE' }, familyA)).status).toBe(403);
  });

  test('từ chối cần lý do; từ chối → REJECTED + báo người thân; sửa lại → Chờ duyệt lại', async () => {
    expect((await review({ action: 'REJECT' })).body.error.details[0].field).toBe('reason');
    expect((await review({ action: 'XYZ' })).body.error.details[0].field).toBe('action');
    const res = await review({ action: 'REJECT', reason: 'Serial không khớp' });
    expect(res.body.data).toMatchObject({ approval: 'REJECTED', rejectReason: 'Serial không khớp' });
    const notes = (await api('GET', '/notifications', { token: familyA })).body.data.items;
    expect(notes[0]).toMatchObject({ type: 'CAMERA_REJECTED', content: expect.stringContaining('Serial không khớp') });
    expect((await review({ action: 'APPROVE' })).body.error.details[0].field).toBe('action'); // không còn chờ duyệt

    const again = await api('PUT', `/cameras/${id}`, { token: familyA, body: { ...cam('Camera duyệt'), rtspUrl: '' } });
    expect(again.body.data).toMatchObject({ approval: 'PENDING', rejectReason: null });
  });

  test('duyệt → APPROVED, xem trực tiếp được; đổi tên giữ duyệt, đổi địa chỉ RTSP → chờ duyệt lại', async () => {
    expect((await review({ action: 'APPROVE' })).body.data).toMatchObject({ approval: 'APPROVED' });
    expect((await api('GET', '/notifications', { token: familyA })).body.data.items[0].type).toBe('CAMERA_APPROVED');
    await Camera.updateOne({ _id: id }, { status: 'ONLINE' });
    expect((await api('POST', `/cameras/${id}/live`, { token: familyA })).status).toBe(201);

    const renamed = await api('PUT', `/cameras/${id}`, { token: familyA, body: { ...cam('Camera duyệt'), name: 'Camera duyệt 2', rtspUrl: '' } });
    expect(renamed.body.data.approval).toBe('APPROVED');
    const moved = await api('PUT', `/cameras/${id}`, { token: familyA, body: { ...cam('Camera duyệt'), name: 'Camera duyệt 2', rtspUrl: 'rtsp://admin:mk@192.168.1.11:554/s1' } });
    expect(moved.body.data.approval).toBe('PENDING');
    expect((await api('POST', `/cameras/${id}/live`, { token: familyA })).body.error.code).toBe('CAMERA_NOT_APPROVED');
  });
});
