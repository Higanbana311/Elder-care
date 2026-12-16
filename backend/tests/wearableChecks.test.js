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
const Notification = require('../src/models/Notification.model');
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

  test('danh sách: NV theo dõi chỉ thấy vòng NCT của mình; NV hiện trường chỉ thấy vòng được điều cho mình; người thân / Admin không dùng được', async () => {
    expect((await api('GET', '/wearable-checks', { token: mon })).body.data.map((w) => w.code)).toEqual(['EC-0403', 'EC-0400']);
    expect((await api('GET', '/wearable-checks', { token: mon2 })).body.data).toEqual([]);
    expect((await api('GET', '/wearable-checks', { token: resp })).body.data).toEqual([]); // chưa được điều vòng nào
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
    expect((await put(1, { status: 'BROKEN', reason: 'x' }, resp)).body.error.code).toBe('FORBIDDEN'); // NV hiện trường chưa được điều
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

  test('vừa khắc phục mà vòng chưa gửi dữ liệu lại → job không đẩy về Chờ kiểm tra; quá 24 giờ kể từ lúc khắc phục mới chuyển', async () => {
    // EC-0403: lastSeenAt 48 giờ trước, vừa được đánh dấu khắc phục ở test trên
    expect(await wearablesService.autoPendingCheck()).toBe(0);
    expect(await status(3)).toBe('ASSIGNED');
    await Wearable.updateOne({ _id: bands[3]._id }, { $set: { checkedAt: hoursAgo(25) } });
    expect(await wearablesService.autoPendingCheck()).toBe(1);
    expect(await status(3)).toBe('PENDING_CHECK');
  });

  test('hỏng (NV theo dõi) → gỡ khỏi NCT, NCT ghép được vòng khác; NV hiện trường chưa được điều thì không cập nhật được', async () => {
    expect((await put(0, { status: 'BROKEN', reason: 'Vỡ cảm biến' }, mon)).body.data.status).toBe('BROKEN');
    expect((await Wearable.findById(bands[0]._id)).elderId).toBeUndefined();
    expect((await put(2, { status: 'LOST', reason: 'Người thân báo mất' }, resp)).body.error.code).toBe('FORBIDDEN');
    expect(await status(2)).toBe('PENDING_CHECK');
    // Admin: vòng hỏng / mất có thao tác hợp lệ của Admin (sửa xong / tìm thấy)
    expect((await api('PUT', `/admin/wearables/${bands[0].id}`, { token: admin, body: { action: 'RESTOCK' } })).body.data.status).toBe('IN_STOCK');
    await expect(Wearable.create({ code: 'EC-0498', model: 'v2', status: 'ASSIGNED', elderId: elders[0]._id })).resolves.toBeTruthy();
  });
});

describe('NV theo dõi điều NV hiện trường kiểm tra vòng', () => {
  let resp2, resp2User, respUser, cBands, cElders;
  const post = (i, action, token, body) => api('POST', `/wearable-checks/${cBands[i].id}/${action}`, { token, body });
  const put = (i, body, token) => api('PUT', `/wearable-checks/${cBands[i].id}`, { token, body });
  const reportOf = (i) => WearableReport.findOne({ wearableId: cBands[i]._id }).sort({ createdAt: -1 });
  const notes = (user, type) => Notification.countDocuments({ userId: user._id, type });

  beforeAll(async () => {
    respUser = await User.findOne({ phone: '0913000004' });
    resp2User = await createUser('0913000006', 'RESPONDER', 'Hiện trường Dũng');
    resp2 = tokenOf(resp2User, 'APP');
    const mk = (fullName) => Elder.create({ fullName, dob: new Date('1945-01-01'), address: '9 Trần Phú', familyId: famUser._id, assignedTo: monUser._id });
    cElders = [await mk('Ông Giáp'), await mk('Bà Hạnh'), await mk('Ông Ích')];
    cBands = await Wearable.create(cElders.map((e, i) => ({ code: `EC-050${i}`, model: 'v2', status: 'PENDING_CHECK', elderId: e._id, lastSeenAt: hoursAgo(30) })));
  });

  test('chưa có lần Admin báo → không tiếp nhận / điều được; vòng vẫn hiện trong danh sách NV theo dõi', async () => {
    expect((await post(0, 'accept', mon)).body.error.details).toEqual([{ field: 'report', message: 'Admin chưa báo nhân viên trực cho vòng này' }]);
    expect((await post(0, 'dispatch', mon, { responderId: respUser.id })).body.error.details[0].field).toBe('report');
    const row = (await api('GET', '/wearable-checks', { token: mon })).body.data.find((w) => w.code === 'EC-0500');
    expect(row).toMatchObject({ report: null, family: { fullName: 'Người Thân', phone: '0913000005' } });
  });

  test('tiếp nhận: chỉ NV theo dõi phụ trách; OPEN → ACCEPTED; không tiếp nhận 2 lần', async () => {
    for (const i of [0, 1, 2]) expect((await api('POST', `/admin/wearables/${cBands[i].id}/report`, { token: admin })).status).toBe(201);
    expect((await post(0, 'accept', mon2)).body.error.code).toBe('FORBIDDEN');
    expect((await post(0, 'accept', resp)).body.error.code).toBe('FORBIDDEN');
    const res = await post(0, 'accept', mon);
    expect(res.status).toBe(200);
    expect(res.body.data).toMatchObject({ status: 'ACCEPTED', monitor: { fullName: 'Theo dõi An' } });
    expect(res.body.data.acceptedAt).toBeTruthy();
    expect((await post(0, 'accept', mon)).body.error.details[0].message).toBe('Đã tiếp nhận rồi');
    // Admin thấy trạng thái lần báo
    const row = (await api('GET', '/admin/wearables?status=PENDING_CHECK', { token: admin })).body.data.items.find((w) => w.code === 'EC-0500');
    expect(row.openReport).toMatchObject({ status: 'ACCEPTED' });
  });

  test('danh sách NV hiện trường để điều: chỉ NV theo dõi; có Rảnh / Bận và số vòng đang được điều', async () => {
    const list = (await api('GET', '/wearable-checks/responders', { token: mon })).body.data;
    expect(list.map((r) => r.fullName).sort()).toEqual(['Hiện trường Cường', 'Hiện trường Dũng']);
    expect(list[0]).toMatchObject({ availability: 'AVAILABLE', activeChecks: 0 });
    expect((await api('GET', '/wearable-checks/responders', { token: resp })).body.error.code).toBe('FORBIDDEN');
  });

  test('điều: người không hợp lệ bị chặn; điều thành công → DISPATCHED, push NV hiện trường, KHÔNG chuyển Bận; NV hiện trường thấy vòng', async () => {
    expect((await post(0, 'dispatch', mon, { responderId: 'x' })).body.error.details[0].field).toBe('responderId');
    expect((await post(0, 'dispatch', mon, { responderId: monUser.id })).body.error.details[0].field).toBe('responderId');
    expect((await post(0, 'dispatch', mon2, { responderId: respUser.id })).body.error.code).toBe('FORBIDDEN');
    const res = await post(0, 'dispatch', mon, { responderId: respUser.id });
    expect(res.body.data).toMatchObject({ status: 'DISPATCHED', responder: { fullName: 'Hiện trường Cường' } });
    expect((await User.findById(respUser._id)).availability).not.toBe('BUSY');
    expect(await notes(respUser, 'WEARABLE_CHECK_ASSIGNED')).toBe(1);
    expect((await Notification.findOne({ userId: respUser._id, type: 'WEARABLE_CHECK_ASSIGNED' })).content).toBe('Kiểm tra Vòng EC-0500 của Ông Giáp.');
    const mine = (await api('GET', '/wearable-checks', { token: resp })).body.data;
    expect(mine.map((w) => w.code)).toEqual(['EC-0500']);
    expect(mine[0]).toMatchObject({ elder: { fullName: 'Ông Giáp', address: '9 Trần Phú' }, report: { status: 'DISPATCHED' } });
    expect((await api('GET', '/wearable-checks', { token: resp2 })).body.data).toEqual([]);
    expect((await post(0, 'dispatch', mon, { responderId: respUser.id })).body.error.details[0].message).toBe('Đã điều nhân viên này rồi');
    // Điều thẳng từ OPEN (chưa bấm tiếp nhận) → tự tiếp nhận
    const direct = await post(1, 'dispatch', mon, { responderId: resp2User.id });
    expect(direct.body.data.status).toBe('DISPATCHED');
    expect(direct.body.data.acceptedAt).toBeTruthy();
  });

  test('đổi người → người cũ nhận "đã huỷ", không cập nhật được nữa; huỷ điều → về ACCEPTED', async () => {
    expect((await post(0, 'dispatch', mon, { responderId: resp2User.id })).body.data.responder.fullName).toBe('Hiện trường Dũng');
    expect(await notes(respUser, 'WEARABLE_CHECK_CANCELLED')).toBe(1);
    expect((await api('GET', '/wearable-checks', { token: resp })).body.data).toEqual([]);
    expect((await put(0, { status: 'ASSIGNED', reason: 'x' }, resp)).body.error.code).toBe('FORBIDDEN');

    const res = await post(0, 'cancel-dispatch', mon);
    expect(res.body.data).toMatchObject({ status: 'ACCEPTED', responder: null });
    expect(await notes(resp2User, 'WEARABLE_CHECK_CANCELLED')).toBe(1);
    expect((await post(0, 'cancel-dispatch', mon)).body.error.details[0].message).toBe('Chưa điều nhân viên hiện trường');
  });

  test('NV hiện trường cập nhật "Mất" → gỡ khỏi NCT, lần báo RESOLVED, người thân được báo', async () => {
    await post(0, 'dispatch', mon, { responderId: respUser.id });
    const res = await put(0, { status: 'LOST', reason: 'Không tìm thấy vòng ở nhà' }, resp);
    expect(res.body.data.status).toBe('LOST');
    expect((await Wearable.findById(cBands[0]._id)).elderId).toBeUndefined();
    expect(await reportOf(0)).toMatchObject({ status: 'RESOLVED', resolution: 'LOST' });
    expect(String((await reportOf(0)).resolvedBy)).toBe(respUser.id);
    const n = await Notification.findOne({ userId: famUser._id, type: 'WEARABLE_CHECK_DONE' }).sort({ createdAt: -1 });
    expect(n.content).toMatch(/Ông Giáp .*bị mất/);
    expect((await api('GET', '/wearable-checks', { token: resp })).body.data).toEqual([]);
  });

  test('NV theo dõi tự đóng khi đã điều người (gọi người thân, chỉ hết pin) → NV hiện trường nhận "đã huỷ"', async () => {
    const before = await notes(resp2User, 'WEARABLE_CHECK_CANCELLED');
    const res = await put(1, { status: 'ASSIGNED', reason: 'Người thân sạc lại, vòng đã có tín hiệu' }, mon);
    expect(res.body.data.status).toBe('ASSIGNED');
    expect(await reportOf(1)).toMatchObject({ status: 'RESOLVED', resolution: 'ASSIGNED' });
    expect(await notes(resp2User, 'WEARABLE_CHECK_CANCELLED')).toBe(before + 1);
  });

  test('người thân gỡ vòng khi đang điều → lần báo RESOLVED, NV hiện trường nhận "đã huỷ"', async () => {
    await post(2, 'dispatch', mon, { responderId: respUser.id });
    const before = await notes(respUser, 'WEARABLE_CHECK_CANCELLED');
    await wearablesService.release(cElders[2]._id, famUser);
    expect((await reportOf(2)).status).toBe('RESOLVED');
    expect(await notes(respUser, 'WEARABLE_CHECK_CANCELLED')).toBe(before + 1);
    expect((await post(2, 'cancel-dispatch', mon)).body.error.code).toBe('FORBIDDEN'); // vòng không còn gắn NCT
  });

  test('tab "Đã xử lý": NV theo dõi thấy các lần đã xong (mới trước) kèm mã vòng, NCT, kết quả, lý do; lọc theo kết quả; NV hiện trường chỉ thấy lần mình cập nhật', async () => {
    const hist = (token, q = '') => api('GET', '/wearable-checks/history' + q, { token });
    const res = await hist(mon);
    expect(res.status).toBe(200);
    const codes = res.body.data.items.map((r) => r.wearable.code);
    expect(codes.slice(0, 3)).toEqual(['EC-0502', 'EC-0501', 'EC-0500']); // mới xong trước
    const lost = res.body.data.items.find((r) => r.wearable.code === 'EC-0500');
    expect(lost).toMatchObject({
      status: 'RESOLVED', resolution: 'LOST', reason: 'Không tìm thấy vòng ở nhà', elder: { fullName: 'Ông Giáp' },
      resolvedBy: { fullName: 'Hiện trường Cường' }, responder: { fullName: 'Hiện trường Cường' },
    });
    expect(lost.createdAt && lost.acceptedAt && lost.dispatchedAt && lost.resolvedAt).toBeTruthy();
    expect(res.body.data.items.find((r) => r.wearable.code === 'EC-0502')).toMatchObject({ resolution: null, reason: 'Người thân gỡ vòng' });
    expect(res.body.data.total).toBeGreaterThanOrEqual(3);
    // lọc
    expect((await hist(mon, '?result=LOST')).body.data.items.map((r) => r.wearable.code)).toEqual(['EC-0500']);
    expect((await hist(mon, '?result=REMOVED')).body.data.items.map((r) => r.wearable.code)).toEqual(['EC-0502']);
    expect((await hist(mon, '?from=2100-01-01')).body.data.items).toEqual([]);
    expect((await hist(mon, '?result=x')).body.error.details[0].field).toBe('result');
    expect((await hist(mon, '?size=1')).body.data).toMatchObject({ size: 1, page: 1 });
    // NV theo dõi khác: không có NCT nào → trống; NV hiện trường Dũng bị huỷ ở EC-0501 (NV theo dõi tự đóng) → không thấy
    expect((await hist(mon2)).body.data.items).toEqual([]);
    expect((await hist(resp)).body.data.items.map((r) => r.wearable.code)).toEqual(['EC-0500']);
    expect((await hist(resp2)).body.data.items).toEqual([]);
    expect((await hist(fam)).body.error.code).toBe('FORBIDDEN');
  });
});
