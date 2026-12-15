// Test sự cố: AI gửi phát hiện (FR-30, #77–#79), danh sách / chi tiết (#38, #39), xử lý (FR-44: #52, #53, #57, #58),
// bảng theo dõi (#51), đổi phân công chuyển sự cố (QT-06). Cloudinary giả lập.
const mongoose = require('mongoose');
const argon2 = require('argon2');
const jwt = require('jsonwebtoken');

jest.mock('../src/utils/media', () => ({
  ...jest.requireActual('../src/utils/media'),
  upload: jest.fn(async () => ({ publicId: 'eldercare/incidents/x/a', resourceType: 'image', format: 'jpg', bytes: 3 })),
  signedUrl: jest.fn((m) => 'https://signed.example/' + m.publicId),
}));
const app = require('../src/app');
const { connectDb } = require('../src/config/db');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const Elder = require('../src/models/Elder.model');
const Media = require('../src/models/Media.model');
const Subscription = require('../src/models/Subscription.model');
const Camera = require('../src/models/Camera.model');

let server;
let baseUrl;
const AI = { 'X-Service-Token': 'test-ai-token' };

async function api(method, path, { token, body, form, headers = {} } = {}) {
  const h = { ...headers };
  if (token) h.Authorization = 'Bearer ' + token;
  let payload;
  if (form) {
    payload = new FormData();
    for (const [k, v] of Object.entries(form)) v instanceof Blob ? payload.append(k, v, k === 'clip' ? 'c.mp4' : 'a.jpg') : payload.append(k, v);
  } else if (body) {
    h['Content-Type'] = 'application/json';
    payload = JSON.stringify(body);
  }
  const res = await fetch(baseUrl + '/api/v1' + path, { method, headers: h, body: payload });
  const text = await res.text();
  return { status: res.status, body: text ? JSON.parse(text) : null };
}

async function createUser(phone, role, fullName) {
  const user = await User.create({ phone, role, passwordHash: await argon2.hash('Matkhau123') });
  await Profile.create({ userId: user._id, fullName });
  return user;
}
const tokenOf = (user, ch) => jwt.sign({ sub: user.id, role: user.role, tv: 0, ch }, process.env.JWT_SECRET);

async function giveBasic(elderId, buyer) {
  const now = Date.now();
  await Subscription.create({
    elderId, packageId: new mongoose.Types.ObjectId(), purchasedBy: buyer, tier: 'BASIC', durationDays: 30, amount: 99000,
    status: 'ACTIVE', startDate: new Date(now - 3600e3), endDate: new Date(now + 30 * 86400e3), consent: { termsAt: new Date(), cameraAt: new Date() },
  });
}

const detection = (cameraId) => ({
  cameraId, detectedAt: new Date().toISOString(), confidence: '0.92',
  image: new Blob([Buffer.from([0xff, 0xd8, 0xff])], { type: 'image/jpeg' }),
  clip: new Blob([Buffer.from([0, 0, 0])], { type: 'video/mp4' }),
});

let fam, monA, monB, admin;
let elderX; // giao cho A, có gói, có camera
let elderY; // chưa phân công, có gói
let elderZ; // không có gói
let camX, camZ;

beforeAll(async () => {
  await connectDb();
  await mongoose.connection.dropDatabase();
  await Promise.all([User.syncIndexes(), require('../src/models/Incident.model').syncIndexes()]);
  server = app.listen(0);
  baseUrl = 'http://localhost:' + server.address().port;
  const family = await createUser('0912400001', 'FAMILY', 'Người Thân');
  const a = await createUser('0912400002', 'MONITOR', 'Nhân viên An');
  const b = await createUser('0912400003', 'MONITOR', 'Nhân viên Bình');
  const ad = await createUser('0912400004', 'ADMIN', 'Quản trị');
  [fam, monA, monB, admin] = [tokenOf(family, 'APP'), tokenOf(a, 'CMS'), tokenOf(b, 'CMS'), tokenOf(ad, 'CMS')];
  const mk = async (fullName) => (await api('POST', '/elders', { token: fam, body: { fullName, dob: '1945-01-01', address: '1 Lê Lợi' } })).body.data.id;
  [elderX, elderY, elderZ] = [await mk('Bà Xuân'), await mk('Ông Yên'), await mk('Cụ Zét')];
  await giveBasic(elderX, family._id);
  await giveBasic(elderY, family._id);
  await Elder.updateOne({ _id: elderX }, { assignedTo: a._id });
  const cam = (elderId) => api('POST', `/elders/${elderId}/cameras`, { token: fam, body: { serial: 'SN-' + elderId.slice(-8).toUpperCase(), name: 'Camera khách', roomLocation: 'Phòng khách', rtspUrl: 'rtsp://u:p@10.0.0.1/s' } });
  camX = (await cam(elderX)).body.data.id;
  camZ = (await cam(elderZ)).body.data.id;
  await Camera.updateMany({}, { approval: 'APPROVED' }); // Admin đã duyệt (luồng duyệt test ở cameras.test.js)
});

afterAll(async () => {
  server.close();
  await mongoose.disconnect();
});

describe('API nội bộ cho AI', () => {
  test('#77 thiếu / sai X-Service-Token → 401', async () => {
    expect((await api('GET', '/internal/cameras')).status).toBe(401);
    expect((await api('GET', '/internal/cameras', { headers: { 'X-Service-Token': 'sai' } })).status).toBe(401);
  });

  test('#77 chỉ trả camera bật giám sát của NCT có gói, kèm RTSP thật', async () => {
    const res = await api('GET', '/internal/cameras', { headers: AI });
    expect(res.body.data).toEqual([{ id: camX, elderId: elderX, serial: 'SN-' + elderX.slice(-8).toUpperCase(), rtspUrl: 'rtsp://u:p@10.0.0.1/s' }]);
  });

  test('#79 báo ONLINE → trạng thái camera đổi', async () => {
    expect((await api('PUT', `/internal/cameras/${camX}/status`, { headers: AI, body: { status: 'ONLINE' } })).status).toBe(204);
    const cams = await api('GET', `/elders/${elderX}/cameras`, { token: fam });
    expect(cams.body.data[0].state).toBe('ONLINE');
  });

  test('#78 sai dữ liệu → VALIDATION_ERROR; NCT không có gói → incidentId null', async () => {
    const bad = await api('POST', '/internal/detections', { headers: AI, form: { cameraId: 'x', confidence: '2' } });
    expect(bad.body.error.details.map((d) => d.field).sort()).toEqual(['cameraId', 'confidence', 'detectedAt', 'image']);
    const res = await api('POST', '/internal/detections', { headers: AI, form: detection(camZ) });
    expect(res.status).toBe(201);
    expect(res.body.data).toEqual({ incidentId: null });
  });
});

describe('FR-30 / FR-43 / FR-44 sự cố', () => {
  let incidentId;

  test('#78 tạo sự cố NEW, người xử lý = NV được giao; ảnh + clip tải nền xong READY', async () => {
    const res = await api('POST', '/internal/detections', { headers: AI, form: detection(camX) });
    incidentId = res.body.data.incidentId;
    expect(incidentId).toBeTruthy();
    for (let i = 0; i < 50 && (await Media.countDocuments({ incidentId, status: 'READY' })) < 2; i++) await new Promise((r) => setTimeout(r, 20));
    const detail = await api('GET', `/incidents/${incidentId}`, { token: monA });
    expect(detail.body.data).toMatchObject({ status: 'NEW', source: 'CAMERA', handledBy: { fullName: 'Nhân viên An' }, elder: { fullName: 'Bà Xuân' } });
    expect(detail.body.data.media.map((m) => [m.type, m.status])).toEqual([['IMAGE', 'READY'], ['VIDEO', 'READY']]);
    expect(detail.body.data.timeline[0].action).toBe('CREATED');
  });

  test('QT-05: phát hiện thứ hai gộp vào sự cố đang mở', async () => {
    const res = await api('POST', '/internal/detections', { headers: AI, form: detection(camX) });
    expect(res.body.data.incidentId).toBe(incidentId);
    const detail = await api('GET', `/incidents/${incidentId}`, { token: monA });
    expect(detail.body.data.timeline.map((t) => t.action)).toEqual(['CREATED', 'MERGED']);
  });

  test('quyền: B không xem / nhận được; người thân xem nhưng không có timeline, note', async () => {
    expect((await api('GET', `/incidents/${incidentId}`, { token: monB })).status).toBe(403);
    expect((await api('POST', `/incidents/${incidentId}/start`, { token: monB })).status).toBe(403);
    expect((await api('GET', '/incidents?status=open', { token: monB })).body.data.total).toBe(0);
    const forFamily = await api('GET', `/incidents/${incidentId}`, { token: fam });
    expect(forFamily.status).toBe(200);
    expect(forFamily.body.data.timeline).toBeUndefined();
    expect(forFamily.body.data.medicalRecords).toBeUndefined();
    expect(forFamily.body.data.family).toBeUndefined();
    const forMonitor = await api('GET', `/incidents/${incidentId}`, { token: monA });
    expect(forMonitor.body.data.family).toEqual({ fullName: 'Người Thân', phone: '0912400001' }); // C07 gọi người thân
  });

  test('#51 bảng theo dõi của A: NCT có sự cố lên đầu, có NCT chưa phân công có gói, không có NCT không gói', async () => {
    const res = await api('GET', '/monitor/elders', { token: monA });
    expect(res.body.data.map((e) => e.fullName)).toEqual(['Bà Xuân', 'Ông Yên']);
    expect(res.body.data[0].openIncident).toMatchObject({ id: incidentId, status: 'NEW', source: 'CAMERA' });
    expect(res.body.data[0].cameraStates).toEqual([{ id: camX, serial: 'SN-' + elderX.slice(-8).toUpperCase(), name: 'Camera khách', state: 'ONLINE', approval: 'APPROVED' }]);
  });

  test('#57 khi còn NEW → lỗi; #53 nhận → IN_PROGRESS', async () => {
    const early = await api('POST', `/incidents/${incidentId}/external-call`, { token: monA, body: { unit: 'HOSPITAL' } });
    expect(early.status).toBe(400);
    const res = await api('POST', `/incidents/${incidentId}/start`, { token: monA });
    expect(res.body.data).toMatchObject({ status: 'IN_PROGRESS' });
    expect(res.body.data.startedAt).toBeTruthy();
  });

  test('#57 thiếu đơn vị → VALIDATION_ERROR; đủ → CLOSED EXTERNAL; thao tác tiếp → INCIDENT_CLOSED', async () => {
    expect((await api('POST', `/incidents/${incidentId}/external-call`, { token: monA, body: {} })).body.error.details[0].field).toBe('unit');
    const noName = await api('POST', `/incidents/${incidentId}/external-call`, { token: monA, body: { unit: 'OTHER' } });
    expect(noName.body.error.details[0].field).toBe('unitName'); // "Khác" phải ghi tên đơn vị
    const res = await api('POST', `/incidents/${incidentId}/external-call`, { token: monA, body: { unit: 'AMBULANCE_115', vehicleInfo: '51B-123.45' } });
    expect(res.body.data).toMatchObject({ status: 'CLOSED', result: 'EXTERNAL', externalCall: { unit: 'AMBULANCE_115', vehicleInfo: '51B-123.45' } });
    const again = await api('POST', `/incidents/${incidentId}/close`, { token: monA, body: {} });
    expect(again.status).toBe(409);
    expect(again.body.error.code).toBe('INCIDENT_CLOSED');
  });

  test('NCT chưa phân công: ai bấm "Xử lý" trước thành người xử lý, người sau bị chặn', async () => {
    const res = await api('POST', '/incidents', { token: monB, body: { elderId: elderY, note: 'Gọi không nghe máy' } });
    expect(res.status).toBe(201);
    expect(res.body.data).toMatchObject({ source: 'MANUAL', status: 'IN_PROGRESS', handledBy: { fullName: 'Nhân viên Bình' }, note: 'Gọi không nghe máy' });
    const dup = await api('POST', '/incidents', { token: monA, body: { elderId: elderY, note: 'Lần hai' } });
    expect(dup.body.error.details[0]).toMatchObject({ field: 'elderId', incidentId: res.body.data.id });
    expect((await api('POST', `/incidents/${res.body.data.id}/close`, { token: monA, body: {} })).status).toBe(403);
    const closed = await api('POST', `/incidents/${res.body.data.id}/close`, { token: monB, body: { note: 'Đã gọi được' } });
    expect(closed.body.data).toMatchObject({ status: 'CLOSED', result: 'NO_ACTION' });
  });

  test('QT-06: Admin giao NCT cho B → sự cố đang mở chuyển sang B', async () => {
    const created = await api('POST', '/internal/detections', { headers: AI, form: detection(camX) });
    const id = created.body.data.incidentId;
    expect(id).not.toBe(incidentId); // sự cố cũ đã đóng → tạo mới
    const bUser = await User.findOne({ phone: '0912400003' });
    const listed = await api('GET', '/admin/elders?assigned=true', { token: admin });
    expect(listed.body.data.items.find((e) => e.id === elderX).hasOpenIncident).toBe(true); // C13 hỏi xác nhận
    expect((await api('PUT', '/admin/elders/assign', { token: admin, body: { elderIds: [elderX], monitorId: bUser.id } })).body.data).toEqual({ updated: 1 });
    const detail = await api('GET', `/incidents/${id}`, { token: monB });
    expect(detail.body.data.handledBy.fullName).toBe('Nhân viên Bình');
    expect(detail.body.data.timeline.map((t) => t.action)).toEqual(['CREATED', 'REASSIGNED']);
    expect((await api('POST', `/incidents/${id}/start`, { token: monA })).status).toBe(403);
  });

  test('QT-12: NCT có sự cố mở không xóa được', async () => {
    await Subscription.deleteMany({ elderId: elderX });
    const res = await api('DELETE', `/elders/${elderX}`, { token: fam });
    expect(res.body.error.code).toBe('ELDER_HAS_ACTIVE_SUBSCRIPTION');
  });

  test('#38 người thân thấy mọi sự cố NCT của mình, lọc theo trạng thái', async () => {
    const all = await api('GET', '/incidents', { token: fam });
    expect(all.body.data.total).toBe(3);
    const closed = await api('GET', '/incidents?status=CLOSED', { token: fam });
    expect(closed.body.data.items.map((i) => i.result).sort()).toEqual(['EXTERNAL', 'NO_ACTION']);
  });
});
