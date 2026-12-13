// Test SOS (FR-32, FR-34, api-spec #45) và thông báo (FR-55, #40, #41, push FCM). utils/push được giả lập.
const mongoose = require('mongoose');
const argon2 = require('argon2');
const jwt = require('jsonwebtoken');

jest.mock('../src/utils/push', () => ({ send: jest.fn(async () => []) }));
// Cloudinary giả lập: tải ảnh bằng chứng (FR-51) xong ngay, không chờ thử lại thật khi thiếu CLOUDINARY_URL
jest.mock('../src/utils/media', () => ({
  ...jest.requireActual('../src/utils/media'),
  upload: jest.fn(async () => ({ publicId: 'eldercare/incidents/x/a', resourceType: 'image', format: 'jpg', bytes: 3 })),
  signedUrl: jest.fn((m) => 'https://signed.example/' + m.publicId),
}));
const push = require('../src/utils/push');
const app = require('../src/app');
const { connectDb } = require('../src/config/db');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const Elder = require('../src/models/Elder.model');
const Subscription = require('../src/models/Subscription.model');
const Incident = require('../src/models/Incident.model');
const RescueMission = require('../src/models/RescueMission.model');

let server;
let baseUrl;

// photo: ảnh bằng chứng (multipart) khi hoàn tất nhiệm vụ (FR-51)
async function api(method, path, { token, body, deviceKey, photo } = {}) {
  const headers = {};
  if (token) headers.Authorization = 'Bearer ' + token;
  if (deviceKey) headers['X-Device-Key'] = deviceKey;
  let payload;
  if (photo) {
    const form = new FormData();
    for (const [k, v] of Object.entries(body || {})) form.append(k, v);
    form.append('photo', new Blob([Buffer.from([0xff, 0xd8, 0xff])], { type: 'image/jpeg' }), 'evidence.jpg');
    payload = form;
  } else if (body) {
    headers['Content-Type'] = 'application/json';
    payload = JSON.stringify(body);
  }
  const res = await fetch(baseUrl + '/api/v1' + path, { method, headers, body: payload });
  const text = await res.text();
  return { status: res.status, body: text ? JSON.parse(text) : null };
}

async function createUser(phone, role, extra = {}) {
  const user = await User.create({ phone, role, passwordHash: await argon2.hash('Matkhau123'), ...extra });
  await Profile.create({ userId: user._id, fullName: 'Người dùng ' + phone.slice(-2) });
  return user;
}
const tokenOf = (user, ch) => jwt.sign({ sub: user.id, role: user.role, tv: 0, ch }, process.env.JWT_SECRET);

async function giveplan(elderId, buyer, tier) {
  const now = Date.now();
  await Subscription.create({
    elderId, packageId: new mongoose.Types.ObjectId(), purchasedBy: buyer, tier, durationDays: 30, amount: 99000, status: 'ACTIVE',
    startDate: new Date(now - 3600e3), endDate: new Date(now + 30 * 86400e3), consent: { termsAt: new Date(), cameraAt: new Date() },
  });
}

// NCT mới + gắn máy NCT → { elderId, deviceKey }
async function elderWithDevice(fullName) {
  const elderId = (await api('POST', '/elders', { token: fam, body: { fullName, dob: '1945-01-01', address: '3 Lý Tự Trọng' } })).body.data.id;
  const code = (await api('POST', `/elders/${elderId}/pair-code`, { token: fam })).body.data.code;
  const deviceKey = (await api('POST', '/device/pair', { body: { code } })).body.data.deviceKey;
  await api('PUT', '/device/push-token', { deviceKey, body: { fcmToken: 'token-may-nct-' + fullName } });
  return { elderId, deviceKey };
}

let family, fam, monitor, mon, responder, res;
const location = { lat: 10.7769, lng: 106.7009, accuracyM: 12, at: new Date().toISOString() };

beforeAll(async () => {
  await connectDb();
  await mongoose.connection.dropDatabase();
  await Promise.all([User, Incident, RescueMission].map((m) => m.syncIndexes()));
  server = app.listen(0);
  baseUrl = 'http://localhost:' + server.address().port;
  family = await createUser('0912600001', 'FAMILY', { fcmTokens: ['token-nguoi-than', 'token-hong'] });
  monitor = await createUser('0912600002', 'MONITOR');
  responder = await createUser('0912600003', 'RESPONDER', { availability: 'AVAILABLE', fcmTokens: ['token-hien-truong'] });
  [fam, mon, res] = [tokenOf(family, 'APP'), tokenOf(monitor, 'CMS'), tokenOf(responder, 'APP')];
});

afterAll(async () => {
  server.close();
  await mongoose.disconnect();
});

beforeEach(() => push.send.mockClear());

test('#45 không gói → không tạo sự cố, noPlan, người thân nhận SOS_NO_PLAN (lưu + push)', async () => {
  const { elderId, deviceKey } = await elderWithDevice('Không Gói');
  const r = await api('POST', '/device/sos', { deviceKey, body: { location } });
  expect(r.status).toBe(201);
  expect(r.body.data).toEqual({ incidentId: null, noPlan: true });
  expect(await Incident.countDocuments({ elderId })).toBe(0);
  expect(push.send).toHaveBeenCalledWith(['token-nguoi-than', 'token-hong'], expect.objectContaining({ type: 'SOS_NO_PLAN', id: expect.anything() }));
  const list = await api('GET', '/notifications', { token: fam });
  expect(list.body.data.items[0]).toMatchObject({ type: 'SOS_NO_PLAN', refId: elderId, readAt: null });
  // Trong app ghi rõ NCT nào; push ra màn khóa vẫn là câu chung, không tên (api-spec §5)
  expect(list.body.data.items[0].content).toContain('Không Gói vừa bấm SOS');
  expect(push.send.mock.calls.at(-1)[1].body).toBe('Người thân của bạn vừa bấm SOS.');
});

test('#45 sai vị trí / cause → VALIDATION_ERROR; thiếu khóa thiết bị → DEVICE_KEY_INVALID', async () => {
  const { deviceKey } = await elderWithDevice('Sai Dữ Liệu');
  const bad = await api('POST', '/device/sos', { deviceKey, body: { location: { lat: 200, lng: 0 }, cause: 'KHAC' } });
  expect(bad.body.error.details.map((d) => d.field).sort()).toEqual(['cause']);
  const badLoc = await api('POST', '/device/sos', { deviceKey, body: { location: { lat: 200, lng: 0 } } });
  expect(badLoc.body.error.details[0].field).toBe('location');
  expect((await api('POST', '/device/sos', { body: {} })).body.error.code).toBe('DEVICE_KEY_INVALID');
});

describe('NCT có gói Basic', () => {
  let elderId;
  let deviceKey;
  let incidentId;

  beforeAll(async () => {
    ({ elderId, deviceKey } = await elderWithDevice('Có Gói'));
    await giveplan(elderId, family._id, 'BASIC');
  });

  test('FR-34: ngã vòng tay khi chỉ có Basic → PLAN_REQUIRED, không tạo sự cố', async () => {
    const r = await api('POST', '/device/sos', { deviceKey, body: { location, cause: 'FALL' } });
    expect(r.status).toBe(403);
    expect(r.body.error.code).toBe('PLAN_REQUIRED');
    expect(await Incident.countDocuments({ elderId })).toBe(0);
  });

  test('#45 có gói → sự cố SOS có vị trí, người thân nhận INCIDENT_NEW; bấm lần 2 → gộp, cập nhật vị trí, không báo người thân lại', async () => {
    const r = await api('POST', '/device/sos', { deviceKey, body: { location: null } });
    incidentId = r.body.data.incidentId;
    expect(r.body.data.noPlan).toBe(false);
    expect(push.send).toHaveBeenCalledWith(['token-nguoi-than', 'token-hong'], expect.objectContaining({ type: 'INCIDENT_NEW', id: expect.anything() }));
    push.send.mockClear();
    const again = await api('POST', '/device/sos', { deviceKey, body: { location } });
    expect(again.body.data.incidentId).toBe(incidentId);
    expect(push.send).not.toHaveBeenCalled();
    const inc = await api('GET', `/incidents/${incidentId}`, { token: mon });
    expect(inc.body.data).toMatchObject({ source: 'SOS', location: { lat: 10.7769, lng: 106.7009, accuracyM: 12 } });
  });

  test('điều người → NV hiện trường MISSION_ASSIGNED, người thân + máy NCT INCIDENT_DISPATCHED; token hỏng bị xóa', async () => {
    push.send.mockImplementation(async (tokens) => tokens.filter((t) => t === 'token-hong'));
    await api('POST', `/incidents/${incidentId}/start`, { token: mon });
    const m = await api('POST', `/incidents/${incidentId}/missions`, { token: mon, body: { responderId: responder.id } });
    push.send.mockImplementation(async () => []);
    const sent = push.send.mock.calls.map(([tokens, msg]) => [msg.type, tokens]);
    expect(sent).toEqual(
      expect.arrayContaining([
        ['MISSION_ASSIGNED', ['token-hien-truong']],
        ['INCIDENT_DISPATCHED', ['token-nguoi-than', 'token-hong']],
        ['INCIDENT_DISPATCHED', ['token-may-nct-Có Gói']],
      ]),
    );
    expect((await User.findById(family._id)).fcmTokens).toEqual(['token-nguoi-than']);
    expect((await api('GET', '/device/me', { deviceKey })).body.data.openIncident).toMatchObject({ id: incidentId, mission: { status: 'ASSIGNED' } });

    // Hoàn tất → INCIDENT_CLOSED tới người thân + máy NCT
    push.send.mockClear();
    await api('PUT', `/missions/${m.body.data.id}/status`, { token: res, body: { status: 'HANDLING' } });
    await api('PUT', `/missions/${m.body.data.id}/status`, { token: res, body: { status: 'COMPLETED' }, photo: true });
    expect(push.send.mock.calls.map(([tokens, msg]) => [msg.type, tokens])).toEqual([
      ['INCIDENT_CLOSED', ['token-nguoi-than']],
      ['INCIDENT_CLOSED', ['token-may-nct-Có Gói']],
    ]);
    expect((await api('GET', '/device/me', { deviceKey })).body.data.openIncident).toBeNull();
  });

  test('#40 NV hiện trường thấy MISSION_ASSIGNED; NV theo dõi không có danh sách thông báo', async () => {
    const r = await api('GET', '/notifications', { token: res });
    expect(r.body.data.items.map((n) => n.type)).toEqual(['MISSION_ASSIGNED']);
    expect((await api('GET', '/notifications', { token: mon })).status).toBe(403);
  });
});

test('#41 đánh dấu một / tất cả đã đọc; không đụng thông báo người khác', async () => {
  const before = (await api('GET', '/notifications', { token: fam })).body.data;
  expect(before.unreadCount).toBe(before.total);
  const first = before.items[0].id;
  expect((await api('PUT', `/notifications/${first}/read`, { token: fam })).status).toBe(204);
  expect((await api('GET', '/notifications', { token: fam })).body.data.unreadCount).toBe(before.total - 1);
  await api('PUT', `/notifications/${first}/read`, { token: res }); // của người khác → không đổi gì
  expect((await api('PUT', '/notifications/all/read', { token: fam })).status).toBe(204);
  expect((await api('GET', '/notifications', { token: fam })).body.data.unreadCount).toBe(0);
  expect((await api('GET', '/notifications', { token: res })).body.data.unreadCount).toBe(1);
});
