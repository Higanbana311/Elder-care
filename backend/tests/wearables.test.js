// Test vòng tay & nhịp tim: FR-14 ghép / gỡ (#27, #28), FR-31 nhận + phát hiện (#46), FR-42 xem (#29, #30),
// FR-33 trạng thái + báo mất kết nối (deviceMonitor), FR-34 ngã qua vòng (#45 cause=FALL).
const mongoose = require('mongoose');
const argon2 = require('argon2');
const jwt = require('jsonwebtoken');
const app = require('../src/app');
const { connectDb } = require('../src/config/db');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const Elder = require('../src/models/Elder.model');
const Subscription = require('../src/models/Subscription.model');
const Incident = require('../src/models/Incident.model');
const Wearable = require('../src/models/Wearable.model');
const Notification = require('../src/models/Notification.model');
const HeartRateReading = require('../src/models/HeartRateReading.model');
const { isAbnormal } = require('../src/services/heartRate.service');
const deviceMonitor = require('../src/jobs/deviceMonitor');
const notWorn = require('../src/services/notWorn.service');
const push = require('../src/utils/push');

jest.mock('../src/utils/push', () => ({ send: jest.fn(async () => []) }));

let server;
let baseUrl;

async function api(method, path, { token, body, deviceKey } = {}) {
  const headers = {};
  if (token) headers.Authorization = 'Bearer ' + token;
  if (deviceKey) headers['X-Device-Key'] = deviceKey;
  if (body) headers['Content-Type'] = 'application/json';
  const res = await fetch(baseUrl + '/api/v1' + path, { method, headers, body: body ? JSON.stringify(body) : undefined });
  const text = await res.text();
  return { status: res.status, body: text ? JSON.parse(text) : null };
}

async function createUser(phone, role, fullName) {
  const user = await User.create({ phone, role, passwordHash: await argon2.hash('Matkhau123') });
  await Profile.create({ userId: user._id, fullName });
  return user;
}
const tokenOf = (user, ch) => jwt.sign({ sub: user.id, role: user.role, tv: 0, ch }, process.env.JWT_SECRET);

async function givePlan(elderId, buyer, tier) {
  const now = Date.now();
  await Subscription.create({
    elderId, packageId: new mongoose.Types.ObjectId(), purchasedBy: buyer, tier, durationDays: 30, amount: 199000,
    status: 'ACTIVE', startDate: new Date(now - 3600e3), endDate: new Date(now + 30 * 86400e3), consent: { termsAt: new Date(), cameraAt: new Date() },
  });
}

// Bản ghi mỗi 10 giây, kết thúc ở "bây giờ"
const readings = (bpms, extra = {}) =>
  bpms.map((bpm, i) => ({ bpm, spo2: 97, worn: true, battery: 80, time: new Date(Date.now() - (bpms.length - 1 - i) * 10e3).toISOString(), ...extra }));

let familyUser, fam, mon, elderA, elderB, keyA;

beforeAll(async () => {
  await connectDb();
  await mongoose.connection.dropDatabase();
  await Promise.all([User, Wearable, Incident, HeartRateReading].map((m) => m.syncIndexes()));
  server = app.listen(0);
  baseUrl = 'http://localhost:' + server.address().port;
  familyUser = await createUser('0912700001', 'FAMILY', 'Người Thân');
  const monUser = await createUser('0912700002', 'MONITOR', 'Nhân viên An');
  [fam, mon] = [tokenOf(familyUser, 'APP'), tokenOf(monUser, 'CMS')];
  const mk = async (fullName) => (await api('POST', '/elders', { token: fam, body: { fullName, dob: '1945-01-01', address: '1 Lê Lợi' } })).body.data.id;
  [elderA, elderB] = [await mk('Bà An'), await mk('Ông Bình')];
  await givePlan(elderA, familyUser._id, 'ADVANCED');
  await givePlan(elderB, familyUser._id, 'BASIC');
  await Elder.updateMany({}, { assignedTo: monUser._id });
  const { code } = (await api('POST', `/elders/${elderA}/pair-code`, { token: fam })).body.data;
  keyA = (await api('POST', '/device/pair', { body: { code } })).body.data.deviceKey;
  await api('PUT', '/device/push-token', { deviceKey: keyA, body: { fcmToken: 'token-may-nct-A' } });
  await Wearable.create([{ code: 'EC-0001', model: 'v2' }, { code: 'EC-0002', model: 'v2' }, { code: 'EC-0003', model: 'v2', status: 'BROKEN' }]);
});

afterAll(async () => {
  server.close();
  await mongoose.disconnect();
});

test('isAbnormal: < 6 bản ghi → null; đều cao → HIGH; đều thấp → LOW; lẫn một bản ghi bình thường → null', () => {
  expect(isAbnormal([140, 140, 140, 140, 140].map((bpm) => ({ bpm })))).toBeNull();
  expect(isAbnormal(Array(12).fill({ bpm: 140 }))).toBe('HIGH');
  expect(isAbnormal(Array(12).fill({ bpm: 40 }))).toBe('LOW');
  expect(isAbnormal([...Array(11).fill({ bpm: 135 }), { bpm: 120 }])).toBeNull();
});

describe('FR-14 ghép / gỡ vòng tay', () => {
  test('AC: NCT gói Basic → PLAN_REQUIRED; mã sai / vòng hỏng → WEARABLE_NOT_AVAILABLE', async () => {
    expect((await api('POST', `/elders/${elderB}/wearable`, { token: fam, body: { wearableCode: 'EC-0002' } })).body.error.code).toBe('PLAN_REQUIRED');
    expect((await api('POST', `/elders/${elderA}/wearable`, { token: fam, body: { wearableCode: 'EC-9999' } })).body.error.code).toBe('WEARABLE_NOT_AVAILABLE');
    expect((await api('POST', `/elders/${elderA}/wearable`, { token: fam, body: { wearableCode: 'EC-0003' } })).body.error.code).toBe('WEARABLE_NOT_AVAILABLE');
  });

  test('ghép (mã không phân biệt hoa thường) → ASSIGNED, F06 và máy NCT thấy vòng; NCT đã có vòng → WEARABLE_NOT_AVAILABLE', async () => {
    push.send.mockClear();
    const res = await api('POST', `/elders/${elderA}/wearable`, { token: fam, body: { wearableCode: 'ec-0001' } });
    expect(res.status).toBe(201);
    expect(push.send).toHaveBeenCalledWith(['token-may-nct-A'], expect.objectContaining({ type: 'WEARABLE_CHANGED' })); // máy NCT nối ngay
    expect(res.body.data).toMatchObject({ code: 'EC-0001', status: 'ASSIGNED', state: 'NEVER' });
    expect((await api('GET', `/elders/${elderA}`, { token: fam })).body.data.wearable.code).toBe('EC-0001');
    expect((await api('GET', '/device/me', { deviceKey: keyA })).body.data.wearableCode).toBe('EC-0001');
    expect((await api('POST', `/elders/${elderA}/wearable`, { token: fam, body: { wearableCode: 'EC-0002' } })).body.error.code).toBe('WEARABLE_NOT_AVAILABLE');
  });
});

describe('FR-31 / FR-42 nhịp tim', () => {
  test('#46 dữ liệu sai → VALIDATION_ERROR; chỉ lưu bản ghi đang đeo; vòng cập nhật pin / đeo', async () => {
    const bad = await api('POST', '/device/heart-rate', { deviceKey: keyA, body: { readings: [{ bpm: 10, worn: true, battery: 80, time: new Date() }] } });
    expect(bad.body.error.code).toBe('VALIDATION_ERROR');
    const old = await api('POST', '/device/heart-rate', { deviceKey: keyA, body: { readings: readings([80], { time: new Date(Date.now() - 2 * 3600e3).toISOString() }) } });
    expect(old.body.error.code).toBe('VALIDATION_ERROR');
    const res = await api('POST', '/device/heart-rate', { deviceKey: keyA, body: { readings: [...readings([80, 82]), ...readings([90], { worn: false, battery: 79 })] } });
    expect(res.body.data).toEqual({ accepted: 2 });
    expect(await Wearable.findOne({ code: 'EC-0001' })).toMatchObject({ worn: false, battery: 79 });
    // bpm null (vòng chưa đo được): nhận nhưng không lưu, vòng vẫn cập nhật đeo / pin
    const noBpm = await api('POST', '/device/heart-rate', { deviceKey: keyA, body: { readings: [{ bpm: null, spo2: null, worn: false, battery: 70, time: new Date() }] } });
    expect(noBpm.body.data).toEqual({ accepted: 0 });
    expect(await Wearable.findOne({ code: 'EC-0001' })).toMatchObject({ worn: false, battery: 70 });
    const wornNoBpm = await api('POST', '/device/heart-rate', { deviceKey: keyA, body: { readings: [{ bpm: null, worn: true, battery: 69, time: new Date() }] } });
    expect(wornNoBpm.body.data).toEqual({ accepted: 0 });
    expect(await Wearable.findOne({ code: 'EC-0001' })).toMatchObject({ worn: true, battery: 69 });
  });

  test('AC: 135 trong 2 phút nhưng có 1 bản ghi 120 → không có sự cố', async () => {
    await HeartRateReading.deleteMany({});
    await api('POST', '/device/heart-rate', { deviceKey: keyA, body: { readings: readings([...Array(11).fill(135), 120]) } });
    expect(await Incident.countDocuments({ elderId: elderA })).toBe(0);
  });

  test('AC: 140 liên tục 2 phút → 1 sự cố HEART_RATE có chuỗi nhịp tim; gửi tiếp vẫn cao → không thêm sự cố / không báo lại', async () => {
    await HeartRateReading.deleteMany({});
    await api('POST', '/device/heart-rate', { deviceKey: keyA, body: { readings: readings(Array(12).fill(140)) } });
    const incidents = await Incident.find({ elderId: elderA });
    expect(incidents).toHaveLength(1);
    expect(incidents[0]).toMatchObject({ source: 'HEART_RATE', status: 'NEW' });
    expect(incidents[0].heartRateSeries).toHaveLength(12);
    const notifCount = await Notification.countDocuments({ type: 'INCIDENT_NEW' });
    await api('POST', '/device/heart-rate', { deviceKey: keyA, body: { readings: readings([141]) } });
    expect(await Incident.countDocuments({ elderId: elderA })).toBe(1);
    expect((await Incident.findById(incidents[0]._id)).sources).toHaveLength(1);
    expect(await Notification.countDocuments({ type: 'INCIDENT_NEW' })).toBe(notifCount);
  });

  test('#30 mới nhất (SpO2 tham khảo, abnormal theo ngưỡng) + #29 biểu đồ 1 giờ; NV theo dõi xem được; Basic → PLAN_REQUIRED', async () => {
    const latest = (await api('GET', `/elders/${elderA}/heart-rate/latest`, { token: mon })).body.data;
    expect(latest).toMatchObject({ bpm: 141, spo2: 97, abnormal: true, wearable: { code: 'EC-0001', state: 'ONLINE' } });
    const s = (await api('GET', `/elders/${elderA}/heart-rate?range=1h`, { token: fam })).body.data;
    expect(s).toMatchObject({ low: 45, high: 130, outOfRangeCount: 13 });
    expect(s.points.length).toBeGreaterThanOrEqual(1);
    expect(s.points.every((p) => p.min <= p.avg && p.avg <= p.max)).toBe(true);
    expect((await api('GET', `/elders/${elderA}/heart-rate?range=2d`, { token: fam })).status).toBe(400);
    expect((await api('GET', `/elders/${elderB}/heart-rate/latest`, { token: fam })).body.error.code).toBe('PLAN_REQUIRED');
    const board = (await api('GET', '/monitor/elders', { token: mon })).body.data.find((e) => e.id === elderA);
    expect(board).toMatchObject({ latestHeartRate: { bpm: 141 }, wearableState: 'ONLINE' });
  });

  test('pin < 20 % → WEARABLE_LOW_BATTERY tới người thân 1 lần / ngày', async () => {
    await api('POST', '/device/heart-rate', { deviceKey: keyA, body: { readings: readings([80], { battery: 15 }) } });
    await api('POST', '/device/heart-rate', { deviceKey: keyA, body: { readings: readings([80], { battery: 14 }) } });
    expect(await Notification.countDocuments({ type: 'WEARABLE_LOW_BATTERY', userId: familyUser._id })).toBe(1);
  });
});

test('FR-34: ngã qua vòng gộp vào sự cố đang mở, cập nhật vị trí', async () => {
  const res = await api('POST', '/device/sos', { deviceKey: keyA, body: { cause: 'FALL', location: { lat: 10.77, lng: 106.7 } } });
  const incident = await Incident.findById(res.body.data.incidentId);
  expect(incident.sources.map((s) => s.source)).toEqual(['HEART_RATE', 'WEARABLE_FALL']);
  expect(incident.location.lat).toBe(10.77);
});

test('FR-33: vòng / máy NCT quá 2 phút không gửi → DEVICE_OFFLINE 1 lần; gửi lại rồi mất tiếp → báo lần nữa', async () => {
  const old = new Date(Date.now() - 5 * 60e3);
  await Wearable.updateOne({ code: 'EC-0001' }, { lastSeenAt: old });
  await Elder.updateOne({ _id: elderA }, { 'device.lastSeenAt': old });
  await deviceMonitor.checkOnce();
  await deviceMonitor.checkOnce();
  expect(await Notification.countDocuments({ type: 'DEVICE_OFFLINE' })).toBe(2); // 1 vòng + 1 máy NCT
  await api('POST', '/device/heart-rate', { deviceKey: keyA, body: { readings: readings([80]) } }); // máy + vòng gửi lại
  await Wearable.updateOne({ code: 'EC-0001' }, { lastSeenAt: old });
  await deviceMonitor.checkOnce();
  expect(await Notification.countDocuments({ type: 'DEVICE_OFFLINE' })).toBe(3);
});

describe('Admin — vòng tay đang dùng: NCT không đeo vòng quá 12 giờ → hệ thống tự cảnh báo Admin', () => {
  let admin;
  beforeAll(async () => {
    admin = tokenOf(await createUser('0912700009', 'ADMIN', 'Quản trị'), 'CMS');
  });
  const band = () => Wearable.findOne({ code: 'EC-0001' });
  const send = (rows) => api('POST', '/device/heart-rate', { deviceKey: keyA, body: { readings: rows } });
  const ago = (min) => new Date(Date.now() - min * 60e3).toISOString();
  const row = (worn, min) => ({ bpm: 80, spo2: 97, worn, battery: 80, time: ago(min) });

  test('mốc tháo vòng: = bản ghi tháo đầu tiên; gửi tiếp vẫn tháo → giữ mốc; đeo lại → xóa; đeo rồi tháo trong 1 lần gửi → mốc mới', async () => {
    await send([row(true, 30), row(false, 20), row(false, 15)]);
    const first = (await band()).notWornSince;
    expect(Math.round((Date.now() - first) / 60e3)).toBe(20);
    await send([row(false, 10)]);
    expect((await band()).notWornSince).toEqual(first);
    await send([row(true, 5)]);
    expect((await band()).notWornSince).toBeUndefined();
    await send([row(false, 4), row(true, 3), row(false, 2), row(false, 1)]);
    expect(Math.round((Date.now() - (await band()).notWornSince) / 60e3)).toBe(2);

    // Bảng không còn nhịp tim lần đo cuối; biểu đồ 24 giờ kết thúc ở lúc tháo vòng
    const item = (await api('GET', '/admin/not-worn', { token: admin })).body.data.items[0];
    expect(item).not.toHaveProperty('latestHeartRate');
    const chart = (await api('GET', `/admin/not-worn/${elderA}/heart-rate`, { token: admin })).body.data;
    expect(chart).toMatchObject({ low: 45, high: 130, beforeRemoval: true, to: (await band()).notWornSince.toISOString() });
    expect(chart.points.length).toBeGreaterThan(0);
    expect(chart.points.every((pt) => new Date(pt.time) <= new Date(chart.to))).toBe(true);
    expect((await api('GET', `/admin/not-worn/${elderA}/heart-rate`, { token: fam })).body.error.code).toBe('FORBIDDEN');
  });

  test('bảng: chưa quá 12 giờ → chưa cảnh báo; quá 12 giờ → hệ thống tự cảnh báo Admin (lên đầu, số đỏ), 12 giờ sau vẫn chưa đeo → cảnh báo lại; đeo lại → hết', async () => {
    let data = (await api('GET', '/admin/not-worn', { token: admin })).body.data;
    expect(data).toMatchObject({ alertHours: 12, overdueCount: 0 });
    expect(data.items[0]).toMatchObject({ elder: { fullName: 'Bà An' }, family: { fullName: 'Người Thân', phone: '0912700001' }, wear: 'NOT_WORN', overdue: false, alertedAt: null, alertCount: 0 });
    expect(data.items[0]).not.toHaveProperty('contacts');
    // Thông tin NCT + vòng liên kết: tuổi, gói, máy NCT, model, ngày ghép (từ nhật ký PAIR)
    expect(data.items[0].elder).toMatchObject({ age: expect.any(Number), plan: { tier: 'ADVANCED' }, device: { state: expect.any(String) } });
    expect(data.items[0].wearable).toMatchObject({ code: 'EC-0001', model: 'v2', pairedAt: expect.any(String) });
    expect((await notWorn.dueAlerts()).length).toBe(0); // chưa quá 12 giờ → chưa cảnh báo

    // Quá 12 giờ → job cảnh báo đúng 1 lần, bảng hiện đã cảnh báo lúc nào / mấy lần
    await Wearable.updateOne({ code: 'EC-0001' }, { notWornSince: new Date(Date.now() - 13 * 3600e3), $unset: { notWornAlertedAt: 1, notWornAlertCount: 1 } });
    expect((await notWorn.dueAlerts()).length).toBe(1);
    expect((await notWorn.dueAlerts()).length).toBe(0);
    data = (await api('GET', '/admin/not-worn', { token: admin })).body.data;
    expect(data).toMatchObject({ overdueCount: 1 });
    expect(data.items[0]).toMatchObject({ overdue: true, notWornHours: 13, alertedAt: expect.any(String), alertCount: 1 });

    // Lần cảnh báo gần nhất đã 12 giờ mà vẫn chưa đeo → cảnh báo lại, đếm lần 2
    await Wearable.updateOne({ code: 'EC-0001' }, { notWornAlertedAt: new Date(Date.now() - 12.5 * 3600e3) });
    expect((await notWorn.dueAlerts()).length).toBe(1);
    expect((await Wearable.findOne({ code: 'EC-0001' })).notWornAlertCount).toBe(2);

    // Không còn API ghi liên lạc thủ công
    // NV theo dõi không có phần này: không có đường /monitor/not-worn
    expect((await api('GET', '/monitor/not-worn', { token: mon })).status).toBe(404);

    // Admin xem mọi NCT, kèm NV phụ trách; NV theo dõi không dùng được /admin/not-worn
    const adm = (await api('GET', '/admin/not-worn', { token: admin })).body.data;
    expect(adm).toMatchObject({ overdueCount: 1, items: [{ elder: { fullName: 'Bà An' }, monitor: { fullName: 'Nhân viên An' }, overdue: true, alertCount: 2 }] });
    expect((await api('GET', '/admin/not-worn', { token: mon })).body.error.code).toBe('FORBIDDEN');
    // Admin xem nhịp tim ở trang này (chủ dự án chốt, ngoại lệ NFR-16); NV theo dõi không dùng đường /admin
    expect((await api('GET', `/admin/not-worn/${elderA}/heart-rate`, { token: admin })).status).toBe(200);
    expect((await api('GET', `/admin/not-worn/${elderA}/heart-rate`, { token: mon })).body.error.code).toBe('FORBIDDEN');
    expect((await api('GET', '/admin/not-worn/abc/heart-rate', { token: admin })).body.error.code).toBe('NOT_FOUND');

    // Đeo lại → vẫn ở bảng nhưng là "Đang đeo", mốc + số lần cảnh báo bị xóa
    await send([row(true, 0)]);
    data = (await api('GET', '/admin/not-worn', { token: admin })).body.data;
    expect(data).toMatchObject({ overdueCount: 0, items: [{ wear: 'WORN', notWornSince: null, notWornHours: null, overdue: false, alertedAt: null, alertCount: 0 }] });
    expect(await Wearable.findOne({ code: 'EC-0001' })).toMatchObject({ notWornAlertedAt: undefined, notWornAlertCount: undefined });
    // Đang đeo → biểu đồ 24 giờ tới lần cuối có dữ liệu
    expect((await api('GET', `/admin/not-worn/${elderA}/heart-rate`, { token: admin })).body.data).toMatchObject({ beforeRemoval: false });
    expect((await api('GET', '/admin/not-worn', { token: fam })).body.error.code).toBe('FORBIDDEN');
  });
});

test('FR-14 gỡ vòng → IN_STOCK, máy NCT không còn mã vòng, gửi nhịp tim → WEARABLE_NOT_AVAILABLE', async () => {
  push.send.mockClear();
  expect((await api('DELETE', `/elders/${elderA}/wearable`, { token: fam })).status).toBe(204);
  expect(push.send).toHaveBeenCalledWith(['token-may-nct-A'], expect.objectContaining({ type: 'WEARABLE_CHANGED' }));
  expect(await Wearable.findOne({ code: 'EC-0001' })).toMatchObject({ status: 'IN_STOCK', elderId: undefined });
  expect((await api('GET', '/device/me', { deviceKey: keyA })).body.data.wearableCode).toBeNull();
  expect((await api('POST', '/device/heart-rate', { deviceKey: keyA, body: { readings: readings([80]) } })).body.error.code).toBe('WEARABLE_NOT_AVAILABLE');
  expect((await api('DELETE', `/elders/${elderA}/wearable`, { token: fam })).status).toBe(404);
});
