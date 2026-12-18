// Test nhiệm vụ cứu hộ: FR-44 điều / hủy (#54–#56), FR-50..53 NV hiện trường (#47–#50), QT-07..09.
const mongoose = require('mongoose');
const argon2 = require('argon2');
const jwt = require('jsonwebtoken');

// Cloudinary giả lập: tải ảnh bằng chứng (FR-51) xong ngay, không chờ thử lại thật khi thiếu CLOUDINARY_URL
jest.mock('../src/utils/media', () => ({
  ...jest.requireActual('../src/utils/media'),
  upload: jest.fn(async () => ({ publicId: 'eldercare/incidents/x/a', resourceType: 'image', format: 'jpg', bytes: 3 })),
  signedUrl: jest.fn((m) => 'https://signed.example/' + m.publicId),
  destroy: jest.fn(async () => {}),
}));
const media = require('../src/utils/media');
const app = require('../src/app');
const { connectDb } = require('../src/config/db');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const Elder = require('../src/models/Elder.model');
const Subscription = require('../src/models/Subscription.model');
const Incident = require('../src/models/Incident.model');
const RescueMission = require('../src/models/RescueMission.model');
const Media = require('../src/models/Media.model');

let server;
let baseUrl;

// photo: ảnh bằng chứng (multipart) khi hoàn tất nhiệm vụ (FR-51)
async function api(method, path, { token, body, photo } = {}) {
  const headers = {};
  if (token) headers.Authorization = 'Bearer ' + token;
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

async function createUser(phone, role, fullName, extra = {}) {
  const user = await User.create({ phone, role, passwordHash: await argon2.hash('Matkhau123'), ...extra });
  await Profile.create({ userId: user._id, fullName });
  return user;
}
const tokenOf = (user, ch) => jwt.sign({ sub: user.id, role: user.role, tv: 0, ch }, process.env.JWT_SECRET);

let fam, monA, monB, res1, res2, res1User, elderId;

// Sự cố của NCT đã được A nhận (IN_PROGRESS)
async function openIncident() {
  const created = await api('POST', '/incidents', { token: monA, body: { elderId, note: 'Ngã trong nhà tắm' } });
  return created.body.data.id;
}

beforeAll(async () => {
  await connectDb();
  await mongoose.connection.dropDatabase();
  await Promise.all([User, Incident, RescueMission].map((m) => m.syncIndexes()));
  server = app.listen(0);
  baseUrl = 'http://localhost:' + server.address().port;
  const family = await createUser('0912500001', 'FAMILY', 'Người Thân');
  const a = await createUser('0912500002', 'MONITOR', 'Nhân viên An');
  const b = await createUser('0912500003', 'MONITOR', 'Nhân viên Bình');
  res1User = await createUser('0912500004', 'RESPONDER', 'Hiện trường Một', { availability: 'BUSY' });
  const r2 = await createUser('0912500005', 'RESPONDER', 'Hiện trường Hai', { availability: 'AVAILABLE' });
  [fam, monA, monB, res1, res2] = [tokenOf(family, 'APP'), tokenOf(a, 'CMS'), tokenOf(b, 'CMS'), tokenOf(res1User, 'APP'), tokenOf(r2, 'APP')];
  elderId = (await api('POST', '/elders', { token: fam, body: { fullName: 'Bà Mai', dob: '1945-01-01', address: '7 Pasteur', bloodType: 'B', conditions: ['STROKE'], treatment: 'Aspirin 81 mg' } })).body.data.id;
  await Elder.updateOne({ _id: elderId }, { assignedTo: a._id });
  const now = Date.now();
  await Subscription.create({
    elderId, packageId: new mongoose.Types.ObjectId(), purchasedBy: family._id, tier: 'BASIC', durationDays: 30, amount: 99000,
    status: 'ACTIVE', startDate: new Date(now - 3600e3), endDate: new Date(now + 30 * 86400e3), consent: { termsAt: new Date(), cameraAt: new Date() },
  });
});

afterAll(async () => {
  server.close();
  await mongoose.disconnect();
});

test('FR-50: NV hiện trường bật Rảnh → có trong danh sách điều người; NV theo dõi không đổi được Rảnh / Bận', async () => {
  expect((await api('GET', '/responders/available', { token: monA })).body.data.map((r) => r.fullName)).toEqual(['Hiện trường Hai']);
  const me = await api('PUT', '/responder/availability', { token: res1, body: { availability: 'AVAILABLE' } });
  expect(me.body.data).toMatchObject({ role: 'RESPONDER', availability: 'AVAILABLE' });
  expect((await api('GET', '/responders/available', { token: monA })).body.data).toHaveLength(2);
  expect((await api('PUT', '/responder/availability', { token: monA, body: { availability: 'AVAILABLE' } })).status).toBe(403);
});

describe('một vòng cứu hộ đầy đủ', () => {
  let incidentId;
  let missionId;

  test('#55 điều người: sự cố chưa nhận / không phải người xử lý → chặn', async () => {
    incidentId = await openIncident();
    expect((await api('POST', `/incidents/${incidentId}/missions`, { token: monB, body: { responderId: res1User.id } })).status).toBe(403);
    expect((await api('POST', `/incidents/${incidentId}/missions`, { token: monA, body: {} })).body.error.details[0].field).toBe('responderId');
  });

  test('#55 điều người → ASSIGNED, NV hiện trường thành Bận, sự cố có nhiệm vụ + DISPATCHED', async () => {
    const res = await api('POST', `/incidents/${incidentId}/missions`, { token: monA, body: { responderId: res1User.id } });
    expect(res.status).toBe(201);
    expect(res.body.data).toMatchObject({ status: 'ASSIGNED', responder: { fullName: 'Hiện trường Một', phone: '0912500004' }, assignedBy: { fullName: 'Nhân viên An' } });
    missionId = res.body.data.id;
    expect((await User.findById(res1User._id)).availability).toBe('BUSY');
    const inc = await api('GET', `/incidents/${incidentId}`, { token: monA });
    expect(inc.body.data.missions.map((m) => m.status)).toEqual(['ASSIGNED']);
    expect(inc.body.data.timeline.map((t) => t.action)).toEqual(['CREATED', 'DISPATCHED']);
    const open = await api('GET', '/incidents?status=open', { token: monA }); // cột "Nhiệm vụ" ở C06
    expect(open.body.data.items.find((i) => i.id === incidentId).mission).toEqual({ responderName: 'Hiện trường Một', status: 'ASSIGNED' });
    const elderId = (await Incident.findById(incidentId)).elderId;
    const card = (await api('GET', `/elders/${elderId}`, { token: fam })).body.data.openIncident; // F06 thẻ sự cố
    expect(card.mission).toEqual({ responderName: 'Hiện trường Một', status: 'ASSIGNED' });
  });

  test('QT-07: điều thêm người khi đã có nhiệm vụ chạy → INCIDENT_HAS_ACTIVE_MISSION, người kia vẫn Rảnh; đóng sự cố bị chặn', async () => {
    const res = await api('POST', `/incidents/${incidentId}/missions`, { token: monA, body: { responderId: (await User.findOne({ phone: '0912500005' })).id } });
    expect(res.body.error.code).toBe('INCIDENT_HAS_ACTIVE_MISSION');
    expect((await User.findOne({ phone: '0912500005' })).availability).toBe('AVAILABLE');
    expect((await api('POST', `/incidents/${incidentId}/close`, { token: monA, body: {} })).body.error.code).toBe('INCIDENT_HAS_ACTIVE_MISSION');
  });

  test('QT-07: điều người đang Bận → RESPONDER_NOT_AVAILABLE', async () => {
    const other = await openIncidentOfNewElder();
    const res = await api('POST', `/incidents/${other}/missions`, { token: monA, body: { responderId: res1User.id } });
    expect(res.body.error.code).toBe('RESPONDER_NOT_AVAILABLE');
  });

  test('FR-51: R01 thấy nhiệm vụ đang chạy kèm địa chỉ, ghi chú y tế; người khác không xem được', async () => {
    const active = await api('GET', '/responder/missions?status=active', { token: res1 });
    expect(active.body.data).toHaveLength(1);
    expect(active.body.data[0]).toMatchObject({ id: missionId, elder: { fullName: 'Bà Mai', address: '7 Pasteur', bloodType: 'B', conditions: ['STROKE'], treatment: 'Aspirin 81 mg' }, incidentSource: 'MANUAL' });
    expect((await api('GET', `/missions/${missionId}`, { token: res2 })).status).toBe(403);
    expect((await api('GET', `/missions/${missionId}`, { token: monA })).status).toBe(200);
  });

  test('FR-50: còn nhiệm vụ → không sang Rảnh được', async () => {
    const res = await api('PUT', '/responder/availability', { token: res1, body: { availability: 'AVAILABLE' } });
    expect(res.body.error.code).toBe('RESPONDER_HAS_ACTIVE_MISSION');
  });

  test('FR-52: Hoàn tất không kèm ảnh bằng chứng → lỗi', async () => {
    const res = await api('PUT', `/missions/${missionId}/status`, { token: res1, body: { status: 'COMPLETED' } });
    expect(res.body.error.details[0].field).toBe('photo');
  });

  test('FR-52: bỏ bước (ASSIGNED → COMPLETED) → MISSION_INVALID_TRANSITION kèm trạng thái hiện tại', async () => {
    const res = await api('PUT', `/missions/${missionId}/status`, { token: res1, body: { status: 'COMPLETED' }, photo: true });
    expect(res.status).toBe(409);
    expect(res.body.error).toMatchObject({ code: 'MISSION_INVALID_TRANSITION', details: { current: 'ASSIGNED' } });
  });

  test('FR-52: Bắt đầu xử lý → HANDLING', async () => {
    expect((await api('PUT', `/missions/${missionId}/status`, { token: res1, body: { status: 'HANDLING' } })).body.data.status).toBe('HANDLING');
  });

  test('FR-52: tải ảnh lỗi → MEDIA_UPLOAD_FAILED, nhiệm vụ vẫn HANDLING, sự cố chưa đóng, NV vẫn Bận, không lưu ảnh', async () => {
    media.upload.mockRejectedValueOnce(new Error('Cloudinary lỗi'));
    const res = await api('PUT', `/missions/${missionId}/status`, { token: res1, body: { status: 'COMPLETED' }, photo: true });
    expect(res.status).toBe(502);
    expect(res.body.error.code).toBe('MEDIA_UPLOAD_FAILED');
    expect((await RescueMission.findById(missionId)).status).toBe('HANDLING');
    expect((await Incident.findById(incidentId)).status).toBe('IN_PROGRESS');
    expect((await User.findById(res1User._id)).availability).toBe('BUSY');
    expect(await Media.countDocuments({ incidentId })).toBe(0);
  });

  test('FR-52: gửi lại kèm ảnh bằng chứng → sự cố CLOSED RESCUED, NV về Rảnh, có ảnh, R03 có lịch sử', async () => {
    const done = await api('PUT', `/missions/${missionId}/status`, { token: res1, body: { status: 'COMPLETED', note: 'Đã sơ cứu' }, photo: true });
    expect(done.body.data).toMatchObject({ status: 'COMPLETED', note: 'Đã sơ cứu', photoUrl: 'https://signed.example/eldercare/incidents/x/a' });
    const photos = await Media.find({ incidentId });
    expect(photos).toHaveLength(1);
    expect(photos[0]).toMatchObject({ status: 'READY', source: 'RESPONDER' });
    expect((await User.findById(res1User._id)).availability).toBe('AVAILABLE');
    const inc = await api('GET', `/incidents/${incidentId}`, { token: monA });
    expect(inc.body.data).toMatchObject({ status: 'CLOSED', result: 'RESCUED' });
    expect(inc.body.data.timeline.map((t) => t.action)).toEqual(['CREATED', 'DISPATCHED', 'MISSION_STATUS', 'MISSION_STATUS', 'CLOSED']);
    const history = await api('GET', '/responder/missions?status=history', { token: res1 });
    expect(history.body.data).toMatchObject({ total: 1, items: [{ id: missionId, status: 'COMPLETED', elder: { fullName: 'Bà Mai' } }] });
  });
});

// NCT mới (có gói, giao cho A) + sự cố A đã nhận — để thử lỗi không đụng sự cố chính
let extraCount = 0;
async function openIncidentOfNewElder() {
  extraCount += 1;
  const id = (await api('POST', '/elders', { token: fam, body: { fullName: 'Ông Phụ ' + 'ABCDEFGH'[extraCount], dob: '1946-01-01', address: 'HN' } })).body.data.id;
  const elder = await Elder.findById(id);
  await Elder.updateOne({ _id: id }, { assignedTo: (await User.findOne({ phone: '0912500002' }))._id });
  const now = Date.now();
  await Subscription.create({
    elderId: id, packageId: new mongoose.Types.ObjectId(), purchasedBy: elder.familyId, tier: 'BASIC', durationDays: 30, amount: 99000,
    status: 'ACTIVE', startDate: new Date(now - 3600e3), endDate: new Date(now + 30 * 86400e3), consent: { termsAt: new Date(), cameraAt: new Date() },
  });
  return (await api('POST', '/incidents', { token: monA, body: { elderId: id, note: 'Thử' } })).body.data.id;
}

test('#56 hủy nhiệm vụ: thiếu lý do → lỗi; hủy → CANCELLED, NV về Rảnh; NV hiện trường bấm tiếp → MISSION_INVALID_TRANSITION (CANCELLED)', async () => {
  const incidentId = await openIncidentOfNewElder();
  const mission = (await api('POST', `/incidents/${incidentId}/missions`, { token: monA, body: { responderId: res1User.id } })).body.data;
  expect((await api('POST', `/missions/${mission.id}/cancel`, { token: monA, body: { reason: ' ' } })).body.error.details[0].field).toBe('reason');
  expect((await api('POST', `/missions/${mission.id}/cancel`, { token: monB, body: { reason: 'x' } })).status).toBe(403);
  const res = await api('POST', `/missions/${mission.id}/cancel`, { token: monA, body: { reason: 'Người thân đưa đi viện' } });
  expect(res.body.data).toMatchObject({ status: 'CANCELLED', cancelledBy: 'MONITOR', cancelReason: 'Người thân đưa đi viện' });
  expect((await User.findById(res1User._id)).availability).toBe('AVAILABLE');
  const late = await api('PUT', `/missions/${mission.id}/status`, { token: res1, body: { status: 'HANDLING' } });
  expect(late.body.error.details).toEqual({ current: 'CANCELLED' });
  // Sau khi hủy, sự cố đóng được
  expect((await api('POST', `/incidents/${incidentId}/close`, { token: monA, body: {} })).body.data.result).toBe('NO_ACTION');
});

test('FR-52: nhiệm vụ bị hủy trong lúc đang tải ảnh → MISSION_INVALID_TRANSITION (CANCELLED), xóa ảnh vừa tải', async () => {
  const incidentId = await openIncidentOfNewElder();
  const responderId = (await User.findOne({ phone: '0912500005' })).id;
  const missionId = (await api('POST', `/incidents/${incidentId}/missions`, { token: monA, body: { responderId } })).body.data.id;
  await api('PUT', `/missions/${missionId}/status`, { token: res2, body: { status: 'HANDLING' } });
  media.destroy.mockClear();
  const saved = { publicId: 'eldercare/incidents/x/huy', resourceType: 'image', format: 'jpg', bytes: 3 };
  media.upload.mockImplementationOnce(async () => {
    expect((await api('POST', `/missions/${missionId}/cancel`, { token: monA, body: { reason: 'Báo nhầm' } })).status).toBe(200);
    return saved;
  });
  const res = await api('PUT', `/missions/${missionId}/status`, { token: res2, body: { status: 'COMPLETED' }, photo: true });
  expect(res.status).toBe(409);
  expect(res.body.error).toMatchObject({ code: 'MISSION_INVALID_TRANSITION', details: { current: 'CANCELLED' } });
  expect(media.destroy).toHaveBeenCalledWith(saved);
  expect(await Media.countDocuments({ incidentId })).toBe(0);
});

test('QT-07: hai NV theo dõi điều cùng một người cùng lúc → chỉ 1 thành công', async () => {
  const [i1, i2] = [await openIncidentOfNewElder(), await openIncidentOfNewElder()];
  const results = await Promise.all([
    api('POST', `/incidents/${i1}/missions`, { token: monA, body: { responderId: res1User.id } }),
    api('POST', `/incidents/${i2}/missions`, { token: monA, body: { responderId: res1User.id } }),
  ]);
  expect(results.map((r) => r.status).sort()).toEqual([201, 409]);
  expect(results.find((r) => r.status === 409).body.error.code).toBe('RESPONDER_NOT_AVAILABLE');
});

describe('FR-46 người thân phản hồi sự cố (#81)', () => {
  test('NEED_HELP: lưu một lần, gửi lại trả bản hiện tại; sai giá trị / NV theo dõi gửi → lỗi', async () => {
    const incidentId = await openIncidentOfNewElder();
    expect((await api('POST', `/incidents/${incidentId}/family-response`, { token: fam, body: { response: 'X' } })).body.error.code).toBe('VALIDATION_ERROR');
    expect((await api('POST', `/incidents/${incidentId}/family-response`, { token: monA, body: { response: 'NEED_HELP' } })).status).toBe(403);
    const first = await api('POST', `/incidents/${incidentId}/family-response`, { token: fam, body: { response: 'NEED_HELP' } });
    expect(first.body.data).toMatchObject({ familyResponse: 'NEED_HELP', status: 'IN_PROGRESS' });
    const again = await api('POST', `/incidents/${incidentId}/family-response`, { token: fam, body: { response: 'NEED_HELP' } });
    expect(again.body.data.familyRespondedAt).toBe(first.body.data.familyRespondedAt);
    // C07 thấy dòng "Người thân trả lời" trong lịch sử thao tác
    const forMonitor = (await api('GET', `/incidents/${incidentId}`, { token: monA })).body.data;
    expect(forMonitor.timeline.filter((t) => t.action === 'FAMILY_RESPONSE')).toHaveLength(1);
  });

  test('SELF_HANDLE khi nhiệm vụ ASSIGNED → nhiệm vụ CANCELLED (FAMILY), NV hiện trường về Rảnh, sự cố CLOSED FAMILY_HANDLED; gửi lại → INCIDENT_CLOSED', async () => {
    const res3 = await createUser('0912500006', 'RESPONDER', 'Hiện trường Ba', { availability: 'AVAILABLE' });
    const incidentId = await openIncidentOfNewElder();
    await api('POST', `/incidents/${incidentId}/family-response`, { token: fam, body: { response: 'NEED_HELP' } });
    const mission = (await api('POST', `/incidents/${incidentId}/missions`, { token: monA, body: { responderId: res3.id } })).body.data;
    expect((await User.findById(res3._id)).availability).toBe('BUSY');
    const res = await api('POST', `/incidents/${incidentId}/family-response`, { token: fam, body: { response: 'SELF_HANDLE' } });
    expect(res.body.data).toMatchObject({ status: 'CLOSED', result: 'FAMILY_HANDLED', familyResponse: 'SELF_HANDLE' });
    expect(res.body.data.timeline).toBeUndefined(); // người thân không thấy lịch sử nội bộ
    expect(res.body.data.missions[0]).toMatchObject({ id: mission.id, status: 'CANCELLED', cancelledBy: 'FAMILY', responder: { fullName: 'Hiện trường Ba' } });
    // FR-45: người thân không nhận ghi chú / lý do hủy / người điều phối / SĐT nhân viên
    for (const key of ['note', 'cancelReason', 'assignedBy']) expect(res.body.data.missions[0][key]).toBeUndefined();
    expect(res.body.data.missions[0].responder.phone).toBeUndefined();
    const forMonitor = (await api('GET', `/incidents/${incidentId}`, { token: monA })).body.data;
    expect(forMonitor.missions[0]).toMatchObject({ cancelReason: 'Người thân tự xử lý', assignedBy: { fullName: 'Nhân viên An' } });
    expect((await User.findById(res3._id)).availability).toBe('AVAILABLE');
    expect((await api('POST', `/incidents/${incidentId}/family-response`, { token: fam, body: { response: 'NEED_HELP' } })).body.error.code).toBe('INCIDENT_CLOSED');
    // FR-45: lịch sử của người thân lọc theo kết quả
    const history = (await api('GET', '/incidents?status=CLOSED&result=FAMILY_HANDLED', { token: fam })).body.data;
    expect(history.items.map((i) => i.id)).toContain(incidentId);
  });

  test('SELF_HANDLE khi chưa ai nhận (NEW, không có nhiệm vụ) → đóng luôn', async () => {
    const id = (await api('POST', '/elders', { token: fam, body: { fullName: 'Ông Tư', dob: '1940-01-01', address: '9 Hai Bà Trưng' } })).body.data.id;
    const elder = await Elder.findById(id);
    const now = Date.now();
    await Subscription.create({
      elderId: id, packageId: new mongoose.Types.ObjectId(), purchasedBy: elder.familyId, tier: 'BASIC', durationDays: 30, amount: 99000,
      status: 'ACTIVE', startDate: new Date(now - 3600e3), endDate: new Date(now + 30 * 86400e3), consent: { termsAt: new Date(), cameraAt: new Date() },
    });
    const incident = await Incident.create({ elderId: id, source: 'SOS', sources: [{ source: 'SOS', at: new Date() }] });
    const res = await api('POST', `/incidents/${incident.id}/family-response`, { token: fam, body: { response: 'SELF_HANDLE' } });
    expect(res.body.data).toMatchObject({ status: 'CLOSED', result: 'FAMILY_HANDLED', missions: [] });
  });
});
