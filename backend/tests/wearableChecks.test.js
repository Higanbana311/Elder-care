// Test "Chờ kiểm tra": job 24 giờ tự chuyển (giữ NCT, kết nối lại vẫn giữ), Admin báo nhân viên trực (đúng NV được phân công,
// không báo lại khi chưa xử lý), API nhân viên cập nhật (đã khắc phục / hỏng / mất), chuyển trạng thái sai bị chặn, lịch sử.
const mongoose = require('mongoose');
const argon2 = require('argon2');
const jwt = require('jsonwebtoken');
const app = require('../src/app');
const { connectDb } = require('../src/config/db');
const C = require('../src/config/constants');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const Elder = require('../src/models/Elder.model');
const Wearable = require('../src/models/Wearable.model');
const WearableEvent = require('../src/models/WearableEvent.model');
const WearableReport = require('../src/models/WearableReport.model');
const Subscription = require('../src/models/Subscription.model');
const wearablesService = require('../src/services/wearables.service');
const heartRateService = require('../src/services/heartRate.service');
const deviceMonitor = require('../src/jobs/deviceMonitor');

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

async function createUser(phone, role, fullName) {
  const user = await User.create({ phone, role, passwordHash: await argon2.hash('Matkhau123') });
  await Profile.create({ userId: user._id, fullName });
  return user;
}
const tokenOf = (user, ch) => jwt.sign({ sub: user.id, role: user.role, tv: 0, ch }, process.env.JWT_SECRET);
const hoursAgo = (h) => new Date(Date.now() - h * 3600e3);

let admin, mon, mon2, resp, fam;
let monUser, famUser;
let elders, bands;

beforeAll(async () => {
  await connectDb();
  await mongoose.connection.dropDatabase();
  await Promise.all([User, Wearable, WearableReport].map((m) => m.syncIndexes()));
  server = app.listen(0);
  baseUrl = 'http://localhost:' + server.address().port;
  const adminUser = await createUser('0913000001', 'ADMIN', 'Quản trị');
  monUser = await createUser('0913000002', 'MONITOR', 'Theo dõi An');
  const mon2User = await createUser('0913000003', 'MONITOR', 'Theo dõi Bình');
  const respUser = await createUser('0913000004', 'RESPONDER', 'Hiện trường Cường');
  famUser = await createUser('0913000005', 'FAMILY', 'Người Thân');
  [admin, mon, mon2, resp, fam] = [
    tokenOf(adminUser, 'CMS'), tokenOf(monUser, 'CMS'), tokenOf(mon2User, 'CMS'), tokenOf(respUser, 'APP'), tokenOf(famUser, 'APP'),
  ];
  const mk = (fullName, assignedTo) => Elder.create({ fullName, dob: new Date('1945-01-01'), address: '1 Lê Lợi', familyId: famUser._id, assignedTo });
  elders = [await mk('Bà An', monUser._id), await mk('Ông Bình', monUser._id), await mk('Bà Cúc', null), await mk('Ông Dư', monUser._id), await mk('Bà Em', monUser._id)];
  bands = await Wearable.create([
    { code: 'EC-0400', model: 'v2', status: 'ASSIGNED', elderId: elders[0]._id, lastSeenAt: hoursAgo(25) }, // quá 24 giờ
    { code: 'EC-0401', model: 'v2', status: 'ASSIGNED', elderId: elders[1]._id, lastSeenAt: hoursAgo(23) }, // chưa tới
    { code: 'EC-0402', model: 'v2', status: 'ASSIGNED', elderId: elders[2]._id, lastSeenAt: hoursAgo(30) }, // NCT chưa phân công
    { code: 'EC-0403', model: 'v2', status: 'ASSIGNED', elderId: elders[3]._id, lastSeenAt: hoursAgo(48) },
    { code: 'EC-0404', model: 'v2', status: 'ASSIGNED', elderId: elders[4]._id }, // chưa từng có tín hiệu
  ]);
});

afterAll(async () => {
  server.close();
  await mongoose.disconnect();
});

const status = async (i) => (await Wearable.findById(bands[i]._id)).status;

describe('job 24 giờ', () => {
  test('hằng số cấu hình 24 giờ; vòng không có tín hiệu quá 24 giờ → Chờ kiểm tra, vẫn gắn NCT; chưa tới / chưa từng có tín hiệu → giữ nguyên', async () => {
    expect(C.PENDING_CHECK_AFTER_HOURS).toBe(24);
    await deviceMonitor.checkOnce(); // job đã có, không tạo job mới
    expect(await status(0)).toBe('PENDING_CHECK');
    expect((await Wearable.findById(bands[0]._id)).elderId.toString()).toBe(elders[0].id);
    expect(await status(1)).toBe('ASSIGNED');
    expect(await status(2)).toBe('PENDING_CHECK');
    expect(await status(3)).toBe('PENDING_CHECK');
    expect(await status(4)).toBe('ASSIGNED');
    // Lịch sử: hệ thống (by trống), có lý do
    const ev = await WearableEvent.findOne({ wearableId: bands[0]._id, action: 'AUTO_PENDING_CHECK' });
    expect(ev).toMatchObject({ fromStatus: 'ASSIGNED', toStatus: 'PENDING_CHECK', by: undefined });
    expect(ev.reason).toMatch(/Không có tín hiệu quá 24 giờ/);
    // Chạy lại không chuyển / ghi lịch sử thêm
    expect(await wearablesService.autoPendingCheck()).toBe(0);
    expect(await WearableEvent.countDocuments({ wearableId: bands[0]._id, action: 'AUTO_PENDING_CHECK' })).toBe(1);
  });

  test('kết nối lại vẫn ở Chờ kiểm tra; vẫn tính là vòng đang gắn NCT (không ghép thêm vòng, ràng buộc DB)', async () => {
    const now = Date.now();
    await Subscription.create({
      elderId: elders[0]._id, packageId: new mongoose.Types.ObjectId(), purchasedBy: famUser._id, tier: 'ADVANCED', durationDays: 30, amount: 1,
      status: 'ACTIVE', startDate: new Date(now - 3600e3), endDate: new Date(now + 86400e3), consent: { termsAt: new Date() },
    });
    const elder = await Elder.findById(elders[0]._id);
    await heartRateService.ingest(elder, { readings: [{ bpm: 80, spo2: 97, worn: true, battery: 70, time: new Date().toISOString() }] });
    const b = await Wearable.findById(bands[0]._id);
    expect(b.status).toBe('PENDING_CHECK');
    expect(Date.now() - b.lastSeenAt.getTime()).toBeLessThan(60e3);
    await expect(Wearable.create({ code: 'EC-0499', model: 'v2', status: 'ASSIGNED', elderId: elders[0]._id })).rejects.toMatchObject({ code: 11000 });
  });
});

describe('Admin báo nhân viên trực', () => {
  test('bảng Admin có NV phụ trách; vòng Chờ kiểm tra không đổi được bằng thao tác Admin', async () => {
    const list = (await api('GET', '/admin/wearables?status=PENDING_CHECK', { token: admin })).body.data;
    expect(list.items.map((w) => [w.code, w.monitor?.fullName ?? null])).toEqual([['EC-0400', 'Theo dõi An'], ['EC-0402', null], ['EC-0403', 'Theo dõi An']]);
    for (const action of ['MARK_BROKEN', 'MARK_LOST', 'RECALL', 'RESTOCK', 'FOUND']) {
      expect((await api('PUT', `/admin/wearables/${bands[0].id}`, { token: admin, body: { action, note: 'x' } })).body.error.details[0].field).toBe('action');
    }
  });

  test('chỉ Admin; chỉ vòng Chờ kiểm tra; chưa phân công → lỗi; nội dung có mã vòng, tên NCT, lần cuối có tín hiệu; không báo lại khi chưa xử lý', async () => {
    const report = (i, token = admin) => api('POST', `/admin/wearables/${bands[i].id}/report`, { token });
    expect((await report(0, mon)).body.error.code).toBe('FORBIDDEN');
    expect((await report(1)).body.error.details[0].field).toBe('wearableId'); // đang dùng, chưa chờ kiểm tra
    expect((await report(2)).body.error.details).toEqual([{ field: 'monitor', message: 'Chưa phân công nhân viên theo dõi' }]);

    const res = await report(3);
    expect(res.status).toBe(201);
    expect(res.body.data).toMatchObject({ status: 'OPEN', monitor: { fullName: 'Theo dõi An' }, createdBy: { fullName: 'Quản trị' } });
    expect(res.body.data.message).toMatch(/EC-0403/);
    expect(res.body.data.message).toMatch(/Ông Dư/);
    expect(res.body.data.message).toMatch(/lần cuối có tín hiệu \d{2}\/\d{2}\/\d{4}/);
    expect((await report(3)).body.error.details[0].message).toBe('Đã báo nhân viên, đang chờ xử lý');
    const row = (await api('GET', '/admin/wearables?status=PENDING_CHECK', { token: admin })).body.data.items.find((w) => w.code === 'EC-0403');
    expect(row.openReport).toMatchObject({ monitor: { fullName: 'Theo dõi An' } });
  });
});

describe('API nhân viên cập nhật', () => {
  const put = (i, body, token) => api('PUT', `/wearable-checks/${bands[i].id}`, { token, body });

  test('danh sách: NV theo dõi chỉ thấy vòng NCT của mình; NV hiện trường thấy tất cả; người thân / Admin không dùng được', async () => {
    expect((await api('GET', '/wearable-checks', { token: mon })).body.data.map((w) => w.code)).toEqual(['EC-0403', 'EC-0400']);
    expect((await api('GET', '/wearable-checks', { token: mon2 })).body.data).toEqual([]);
    expect((await api('GET', '/wearable-checks', { token: resp })).body.data.map((w) => w.code).sort()).toEqual(['EC-0400', 'EC-0402', 'EC-0403']);
    const mine = (await api('GET', '/wearable-checks', { token: mon })).body.data.find((w) => w.code === 'EC-0403');
    expect(mine).toMatchObject({ elder: { fullName: 'Ông Dư', address: '1 Lê Lợi' }, report: { message: expect.stringMatching(/EC-0403/) } });
    expect((await api('GET', '/wearable-checks', { token: fam })).body.error.code).toBe('FORBIDDEN');
    expect((await api('GET', '/wearable-checks', { token: admin })).body.error.code).toBe('FORBIDDEN');
  });

  test('chuyển sai bị chặn: thiếu lý do, trạng thái lạ, NV theo dõi khác, vòng không chờ kiểm tra', async () => {
    expect((await put(3, { status: 'ASSIGNED' }, mon)).body.error.details).toEqual([{ field: 'reason', message: 'Vui lòng nhập lý do' }]);
    expect((await put(3, { status: 'IN_STOCK', reason: 'x' }, mon)).body.error.details[0].field).toBe('status');
    expect((await put(3, { status: 'ASSIGNED', reason: 'x'.repeat(201) }, mon)).body.error.details[0].field).toBe('reason');
    expect((await put(3, { status: 'ASSIGNED', reason: 'x' }, mon2)).body.error.code).toBe('FORBIDDEN');
    expect((await put(1, { status: 'BROKEN', reason: 'x' }, resp)).body.error.details[0].field).toBe('status'); // đang dùng
    expect((await put(3, { status: 'ASSIGNED', reason: 'x' }, fam)).body.error.code).toBe('FORBIDDEN');
    expect(await status(3)).toBe('PENDING_CHECK');
  });

  test('đã khắc phục → Đang dùng (giữ NCT), lần báo → đã xử lý, lịch sử có lý do + người làm; Admin báo lại được lần sau', async () => {
    const res = await put(3, { status: 'ASSIGNED', reason: '  Vòng hết pin, đã sạc  ', note: 'Nhắc sạc mỗi tối' }, mon);
    expect(res.status).toBe(200);
    expect(res.body.data).toMatchObject({ code: 'EC-0403', status: 'ASSIGNED' });
    expect((await Wearable.findById(bands[3]._id)).elderId.toString()).toBe(elders[3].id);
    expect(await WearableReport.findOne({ wearableId: bands[3]._id })).toMatchObject({ status: 'RESOLVED', resolution: 'ASSIGNED' });
    const detail = (await api('GET', `/admin/wearables/${bands[3].id}`, { token: admin })).body.data;
    expect(detail.history[0]).toMatchObject({
      action: 'CHECK_FIXED', fromStatus: 'PENDING_CHECK', toStatus: 'ASSIGNED', reason: 'Vòng hết pin, đã sạc', note: 'Nhắc sạc mỗi tối', by: { fullName: 'Theo dõi An' },
    });
    expect(detail.history[1]).toMatchObject({ action: 'AUTO_PENDING_CHECK', by: null });
    // Lịch sử báo của vòng
    const reports = (await api('GET', `/admin/wearable-reports?wearableId=${bands[3].id}`, { token: admin })).body.data;
    expect(reports[0]).toMatchObject({ status: 'RESOLVED', resolution: 'ASSIGNED', resolvedBy: { fullName: 'Theo dõi An' } });
  });

  test('hỏng (NV theo dõi) / mất (NV hiện trường) → gỡ khỏi NCT; NCT ghép được vòng khác', async () => {
    expect((await put(0, { status: 'BROKEN', reason: 'Vỡ cảm biến' }, mon)).body.data.status).toBe('BROKEN');
    expect((await Wearable.findById(bands[0]._id)).elderId).toBeUndefined();
    expect((await put(2, { status: 'LOST', reason: 'Người thân báo mất' }, resp)).body.data.status).toBe('LOST');
    expect((await Wearable.findById(bands[2]._id)).elderId).toBeUndefined();
    // Admin: vòng hỏng / mất có thao tác hợp lệ của Admin (sửa xong / tìm thấy)
    expect((await api('PUT', `/admin/wearables/${bands[0].id}`, { token: admin, body: { action: 'RESTOCK' } })).body.data.status).toBe('IN_STOCK');
    await expect(Wearable.create({ code: 'EC-0498', model: 'v2', status: 'ASSIGNED', elderId: elders[0]._id })).resolves.toBeTruthy();
  });
});
