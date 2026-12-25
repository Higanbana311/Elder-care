// Test nhắc uống thuốc (API #94–#101 + job medicationReminder). utils/push được giả lập, job nhận giờ giả.
const mongoose = require('mongoose');
const argon2 = require('argon2');
const jwt = require('jsonwebtoken');

jest.mock('../src/utils/push', () => ({ send: jest.fn(async () => []) }));
const push = require('../src/utils/push');
const app = require('../src/app');
const { connectDb } = require('../src/config/db');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const Elder = require('../src/models/Elder.model');
const Medication = require('../src/models/Medication.model');
const MedicationLog = require('../src/models/MedicationLog.model');
const Notification = require('../src/models/Notification.model');
const reminder = require('../src/jobs/medicationReminder');
const medicationsService = require('../src/services/medications.service');

let server;
let baseUrl;

async function api(method, path, { token, deviceKey, body } = {}) {
  const headers = {};
  if (token) headers.Authorization = 'Bearer ' + token;
  if (deviceKey) headers['X-Device-Key'] = deviceKey;
  if (body) headers['Content-Type'] = 'application/json';
  const res = await fetch(baseUrl + '/api/v1' + path, { method, headers, body: body && JSON.stringify(body) });
  const text = await res.text();
  return { status: res.status, body: text ? JSON.parse(text) : null };
}

async function createUser(phone, role) {
  const user = await User.create({ phone, role, passwordHash: await argon2.hash('Matkhau123'), fcmTokens: role === 'FAMILY' ? ['token-' + phone] : [] });
  await Profile.create({ userId: user._id, fullName: 'Người dùng ' + phone.slice(-2) });
  const token = jwt.sign({ sub: user.id, role, tv: 0, ch: role === 'MONITOR' ? 'CMS' : 'APP' }, process.env.JWT_SECRET);
  return { user, token };
}

// NCT mới + gắn máy NCT → { elderId, deviceKey }
async function elderWithDevice(token, fullName) {
  const elderId = (await api('POST', '/elders', { token, body: { fullName, dob: '1945-01-01', address: '3 Lý Tự Trọng', phone: '0912000009' } })).body.data.id;
  const code = (await api('POST', `/elders/${elderId}/pair-code`, { token })).body.data.code;
  const deviceKey = (await api('POST', '/device/pair', { body: { code } })).body.data.deviceKey;
  await api('PUT', '/device/push-token', { deviceKey, body: { fcmToken: 'token-may-' + elderId } });
  return { elderId, deviceKey };
}

const vn = (date, time) => new Date(`${date}T${time}:00+07:00`);
const input = (extra = {}) => ({ name: 'Amlodipin 5 mg', dose: '1 viên', times: ['20:00', '08:00'], startDate: '2026-01-10', endDate: null, note: 'Uống sau ăn', ...extra });

// Thêm thuốc rồi đặt lại lúc lưu (updatedAt) để job với giờ giả coi là đã lưu từ trước
async function addMedication(elderId, extra, savedAt = vn('2026-01-01', '00:00')) {
  const id = (await api('POST', `/elders/${elderId}/medications`, { token: fam, body: input(extra) })).body.data.id;
  await Medication.collection.updateOne({ _id: new mongoose.Types.ObjectId(id) }, { $set: { updatedAt: savedAt } });
  return id;
}
const pushesOf = (type) => push.send.mock.calls.filter(([, data]) => data.type === type);

let fam, otherFam, mon, otherMon, monitorUser, responder;

beforeAll(async () => {
  await connectDb();
  await mongoose.connection.dropDatabase();
  await Promise.all([User, MedicationLog].map((m) => m.syncIndexes()));
  server = app.listen(0);
  baseUrl = 'http://localhost:' + server.address().port;
  fam = (await createUser('0912900001', 'FAMILY')).token;
  otherFam = (await createUser('0912900002', 'FAMILY')).token;
  ({ user: monitorUser, token: mon } = await createUser('0912900003', 'MONITOR'));
  otherMon = (await createUser('0912900004', 'MONITOR')).token;
  responder = (await createUser('0912900005', 'RESPONDER')).token;
});

afterAll(async () => {
  server.close();
  await mongoose.disconnect();
});

beforeEach(async () => {
  await Promise.all([Medication.deleteMany(), MedicationLog.deleteMany(), Notification.deleteMany()]);
  push.send.mockClear();
});

describe('Lịch thuốc của người thân (#94–#97)', () => {
  let elderId;
  beforeAll(async () => ({ elderId } = await elderWithDevice(fam, 'Lịch Thuốc')));

  test('#95 thêm → xếp giờ tăng, lưu đúng các trường trong DB', async () => {
    const r = await api('POST', `/elders/${elderId}/medications`, { token: fam, body: input() });
    expect(r.status).toBe(201);
    expect(r.body.data).toMatchObject({ elderId, name: 'Amlodipin 5 mg', dose: '1 viên', note: 'Uống sau ăn', times: ['08:00', '20:00'], startDate: '2026-01-10', endDate: null, active: true });
    const raw = await Medication.collection.findOne({});
    expect(raw).toMatchObject({ name: 'Amlodipin 5 mg', dose: '1 viên', note: 'Uống sau ăn', times: ['08:00', '20:00'], active: true });
  });

  test('#95 dữ liệu sai → câu lỗi đúng từng ô', async () => {
    const r = await api('POST', `/elders/${elderId}/medications`, {
      token: fam,
      body: { name: ' ', dose: 'x'.repeat(101), times: ['25:00'], startDate: '2026-02-30', endDate: 'abc', note: 5 },
    });
    expect(r.status).toBe(400);
    expect(r.body.error.details.map((d) => d.field)).toEqual(['name', 'dose', 'times', 'startDate', 'endDate', 'note']);
    const cases = [{ times: [] }, { times: ['08:00', '08:00'] }, { times: ['01:00', '02:00', '03:00', '04:00', '05:00', '06:00', '07:00'] }, { endDate: '2026-01-09' }];
    for (const extra of cases) {
      const bad = await api('POST', `/elders/${elderId}/medications`, { token: fam, body: input(extra) });
      expect(bad.body.error.details.map((d) => d.field)).toEqual([Object.keys(extra)[0]]);
    }
    expect((await api('POST', `/elders/${elderId}/medications`, { token: fam })).body.error.code).toBe('VALIDATION_ERROR');
  });

  test('Quyền: người thân khác, NV hiện trường, chưa đăng nhập đều bị chặn; NV theo dõi chỉ xem', async () => {
    const id = await addMedication(elderId);
    for (const token of [otherFam, responder]) {
      expect((await api('GET', `/elders/${elderId}/medications`, { token })).body.error.code).toBe('FORBIDDEN');
      expect((await api('POST', `/elders/${elderId}/medications`, { token, body: input() })).body.error.code).toBe('FORBIDDEN');
      expect((await api('PUT', `/medications/${id}`, { token, body: input() })).body.error.code).toBe('FORBIDDEN');
      expect((await api('POST', `/medications/${id}/stop`, { token })).body.error.code).toBe('FORBIDDEN');
      expect((await api('GET', `/elders/${elderId}/medication-logs`, { token })).body.error.code).toBe('FORBIDDEN');
    }
    expect((await api('GET', `/elders/${elderId}/medications`, {})).status).toBe(401);
    expect((await api('GET', `/elders/${elderId}/medications`, { token: mon })).body.data).toHaveLength(1);
    expect((await api('POST', `/elders/${elderId}/medications`, { token: mon, body: input() })).body.error.code).toBe('FORBIDDEN');
    expect((await api('PUT', '/medications/khong-co', { token: fam, body: input() })).body.error.code).toBe('NOT_FOUND');
  });

  test('#96 sửa, #97 ngừng: bỏ liều đang chờ, giữ liều đã uống, ngừng rồi không sửa được; thuốc đang uống xếp trước', async () => {
    const id = await addMedication(elderId);
    const r = await api('PUT', `/medications/${id}`, { token: fam, body: input({ name: 'Metformin', times: ['19:00'], note: '' }) });
    expect(r.body.data).toMatchObject({ id, name: 'Metformin', times: ['19:00'], note: null });
    const base = { medicationId: id, elderId, name: 'x', dose: 'x' };
    await MedicationLog.create([{ ...base, scheduledAt: vn('2026-01-10', '19:00'), status: 'TAKEN' }, { ...base, scheduledAt: vn('2026-01-11', '19:00') }]);

    expect((await api('POST', `/medications/${id}/stop`, { token: fam })).body.data.active).toBe(false);
    expect((await MedicationLog.find()).map((l) => l.status)).toEqual(['TAKEN']);
    expect((await api('PUT', `/medications/${id}`, { token: fam, body: input() })).body.error.code).toBe('MEDICATION_STOPPED');

    await addMedication(elderId, { name: 'Đang uống' });
    const list = (await api('GET', `/elders/${elderId}/medications`, { token: fam })).body.data;
    expect(list.map((m) => [m.name, m.active])).toEqual([['Đang uống', true], ['Metformin', false]]);
  });
});

describe('Job nhắc thuốc', () => {
  let elderId;
  beforeAll(async () => ({ elderId } = await elderWithDevice(fam, 'Bà Hoa')));

  test('Đến giờ → 1 liều PENDING + 1 push máy NCT; chạy lại không tạo trùng, không push lại', async () => {
    await addMedication(elderId);
    await reminder.runOnce(vn('2026-01-10', '07:59'));
    expect(await MedicationLog.countDocuments()).toBe(0);

    await reminder.runOnce(vn('2026-01-10', '08:00'));
    await reminder.runOnce(vn('2026-01-10', '08:01'));
    const logs = await MedicationLog.find();
    expect(logs).toHaveLength(1);
    expect(logs[0]).toMatchObject({ status: 'PENDING', scheduledAt: vn('2026-01-10', '08:00') });
    expect(pushesOf('MEDICATION_DUE')).toHaveLength(1);
    const [tokens, data] = pushesOf('MEDICATION_DUE')[0];
    expect(tokens).toEqual(['token-may-' + elderId]);
    expect(data.body).toBe('Đến giờ uống thuốc.'); // không có tên thuốc trên màn khóa
  });

  test('Hai lượt job chạy cùng lúc (2 backend) vẫn chỉ 1 liều', async () => {
    await addMedication(elderId);
    await Promise.all([reminder.runOnce(vn('2026-01-10', '08:00')), reminder.runOnce(vn('2026-01-10', '08:00'))]);
    expect(await MedicationLog.countDocuments()).toBe(1);
    expect(pushesOf('MEDICATION_DUE')).toHaveLength(1);
  });

  test('Nhiều thuốc cùng giờ → mỗi thuốc 1 liều nhưng chỉ 1 push', async () => {
    await addMedication(elderId);
    await addMedication(elderId, { name: 'Metformin' });
    await reminder.runOnce(vn('2026-01-10', '08:00'));
    expect(await MedicationLog.countDocuments()).toBe(2);
    expect(pushesOf('MEDICATION_DUE')).toHaveLength(1);
  });

  test('Không nhắc: chưa tới ngày bắt đầu, đã hết ngày, đã ngừng, thuốc lưu sau giờ uống', async () => {
    await addMedication(elderId, { startDate: '2026-01-11' });
    await addMedication(elderId, { startDate: '2026-01-01', endDate: '2026-01-09' });
    const stopped = await addMedication(elderId);
    await api('POST', `/medications/${stopped}/stop`, { token: fam });
    await addMedication(elderId, {}, vn('2026-01-10', '08:10')); // lưu lúc 8:10
    await reminder.runOnce(vn('2026-01-10', '08:15'));
    expect(await MedicationLog.countDocuments()).toBe(0);
    // Ngày cuối vẫn nhắc
    await addMedication(elderId, { startDate: '2026-01-01', endDate: '2026-01-10' });
    await reminder.runOnce(vn('2026-01-10', '08:15'));
    expect(await MedicationLog.countDocuments()).toBe(1);
  });

  test('Backend tắt rồi bật lại trong 30 phút → vẫn nhắc bù; quá 30 phút → thôi', async () => {
    await addMedication(elderId);
    await reminder.runOnce(vn('2026-01-10', '08:30'));
    expect(await MedicationLog.countDocuments()).toBe(0);
    await reminder.runOnce(vn('2026-01-10', '08:29'));
    expect(await MedicationLog.countDocuments()).toBe(1);
  });

  test('Quá 30 phút chưa bấm → MISSED, người thân nhận đúng 1 thông báo gộp tên thuốc', async () => {
    await addMedication(elderId);
    await addMedication(elderId, { name: 'Metformin' });
    await reminder.runOnce(vn('2026-01-10', '08:00'));
    await reminder.runOnce(vn('2026-01-10', '08:29'));
    expect(await MedicationLog.countDocuments({ status: 'MISSED' })).toBe(0);
    await reminder.runOnce(vn('2026-01-10', '08:30'));
    await reminder.runOnce(vn('2026-01-10', '08:31'));
    expect(await MedicationLog.countDocuments({ status: 'MISSED' })).toBe(2);
    const list = await Notification.find({ type: 'MEDICATION_MISSED' });
    expect(list).toHaveLength(1);
    expect(list[0].refId.toString()).toBe(elderId);
    expect(list[0].content).toMatch(/^Bà Hoa chưa uống: (Amlodipin 5 mg, Metformin|Metformin, Amlodipin 5 mg)\.$/);
    expect(pushesOf('MEDICATION_MISSED')[0][1].body).toBe('Có liều thuốc chưa được uống.');
  });

  test('Đã uống → không thành MISSED; sửa thuốc sau đó không đổi lịch sử', async () => {
    const id = await addMedication(elderId);
    await reminder.runOnce(vn('2026-01-10', '08:00'));
    await MedicationLog.updateMany({}, { status: 'TAKEN', takenAt: vn('2026-01-10', '08:05') });
    await api('PUT', `/medications/${id}`, { token: fam, body: input({ name: 'Tên mới' }) });
    await reminder.runOnce(vn('2026-01-10', '09:00'));
    const logs = (await api('GET', `/elders/${elderId}/medication-logs?date=2026-01-10`, { token: fam })).body.data;
    expect(logs).toEqual([expect.objectContaining({ name: 'Amlodipin 5 mg', dose: '1 viên', status: 'TAKEN', takenAt: '2026-01-10T01:05:00.000Z' })]);
    expect(await Notification.countDocuments()).toBe(0);
  });

  test('NCT đã xóa → không nhắc, không báo', async () => {
    const gone = await elderWithDevice(fam, 'Đã Xóa');
    await addMedication(gone.elderId);
    await reminder.runOnce(vn('2026-01-10', '08:00'));
    await Elder.updateOne({ _id: gone.elderId }, { status: 'DELETED' });
    await reminder.runOnce(vn('2026-01-10', '20:00'));
    expect(await MedicationLog.countDocuments()).toBe(1); // chỉ liều 8:00 trước khi xóa
    expect(await Notification.countDocuments()).toBe(0);
  });
});

describe('Máy NCT (#99, #100)', () => {
  let elderId, deviceKey, elder;
  beforeAll(async () => {
    ({ elderId, deviceKey } = await elderWithDevice(fam, 'Máy Người Già'));
    elder = await Elder.findById(elderId);
  });

  test('#99 gộp liều đã tới giờ và giờ sắp tới, theo giờ tăng; giờ đã qua lúc chưa thêm thuốc thì không hiện', async () => {
    await addMedication(elderId, { times: ['08:00', '12:00', '20:00'] });
    await addMedication(elderId, { name: 'Thêm trưa', times: ['07:00', '21:00'] }, vn('2026-01-10', '11:00'));
    await reminder.runOnce(vn('2026-01-10', '08:00'));
    await reminder.runOnce(vn('2026-01-10', '12:00'));
    const items = await medicationsService.today(elder, vn('2026-01-10', '12:05'));
    expect(items.map((i) => [i.time, i.name, i.status])).toEqual([
      ['08:00', 'Amlodipin 5 mg', 'MISSED'],
      ['12:00', 'Amlodipin 5 mg', 'PENDING'],
      ['20:00', 'Amlodipin 5 mg', 'UPCOMING'],
      ['21:00', 'Thêm trưa', 'UPCOMING'],
    ]);
    expect(items[1]).toMatchObject({ dose: '1 viên', note: 'Uống sau ăn', logId: expect.any(String) });
    expect(items[2].logId).toBeNull();
  });

  test('#99 vừa tới giờ, job chưa chạy → vẫn hiện; qua nửa đêm liều 23:50 còn chờ vẫn hiện', async () => {
    await addMedication(elderId, { times: ['23:50'] });
    expect((await medicationsService.today(elder, vn('2026-01-10', '23:50'))).map((i) => i.status)).toEqual(['UPCOMING']);
    await reminder.runOnce(vn('2026-01-10', '23:50'));
    const items = await medicationsService.today(elder, vn('2026-01-11', '00:05'));
    expect(items.map((i) => [i.time, i.status])).toEqual([['23:50', 'PENDING'], ['23:50', 'UPCOMING']]);
  });

  test('#100 bấm "Đã uống" → TAKEN; bấm lại không lỗi; quá giờ → MEDICATION_LOG_CLOSED; máy khác không bấm được', async () => {
    await addMedication(elderId);
    await reminder.runOnce(vn('2026-01-10', '08:00'));
    const log = await MedicationLog.findOne();
    const path = `/device/medication-logs/${log.id}/taken`;

    const other = await elderWithDevice(fam, 'Máy Khác');
    expect((await api('POST', path, { deviceKey: other.deviceKey })).body.error.code).toBe('NOT_FOUND');
    expect((await api('POST', path)).body.error.code).toBe('DEVICE_KEY_INVALID');

    const r = await api('POST', path, { deviceKey });
    expect(r.status).toBe(200);
    expect(r.body.data).toMatchObject({ id: log.id, status: 'TAKEN', takenAt: expect.any(String) });
    expect((await api('POST', path, { deviceKey })).body.data.takenAt).toBe(r.body.data.takenAt);

    await MedicationLog.updateOne({ _id: log._id }, { status: 'MISSED' });
    expect((await api('POST', path, { deviceKey })).body.error.code).toBe('MEDICATION_LOG_CLOSED');
    expect((await api('POST', '/device/medication-logs/abc/taken', { deviceKey })).body.error.code).toBe('NOT_FOUND');
  });

  test('#99 qua HTTP cần khóa thiết bị', async () => {
    expect((await api('GET', '/device/medications/today')).body.error.code).toBe('DEVICE_KEY_INVALID');
    expect((await api('GET', '/device/medications/today', { deviceKey })).body.data).toEqual([]);
  });
});

describe('NV theo dõi (#101)', () => {
  test('Thấy NCT giao cho mình + chưa giao; lọc ngày, trạng thái, NCT; vai trò khác bị chặn', async () => {
    const a = await elderWithDevice(fam, 'Của Tôi');
    const b = await elderWithDevice(fam, 'Chưa Giao');
    await Elder.updateOne({ _id: a.elderId }, { assignedTo: monitorUser._id });
    await addMedication(a.elderId);
    await addMedication(b.elderId);
    await reminder.runOnce(vn('2026-01-10', '08:00'));
    await MedicationLog.updateOne({ elderId: b.elderId }, { status: 'MISSED' });

    const get = (q, token = mon) => api('GET', '/monitor/medication-logs?' + q, { token });
    const all = (await get('date=2026-01-10')).body.data;
    expect(all.total).toBe(2);
    expect(all.items.find((i) => i.elderId === a.elderId)).toMatchObject({
      elderName: 'Của Tôi', elderPhone: '0912000009', familyName: 'Người dùng 01', familyPhone: '0912900001', name: 'Amlodipin 5 mg', status: 'PENDING',
    });
    expect((await get('date=2026-01-10&status=MISSED')).body.data.items.map((i) => i.elderName)).toEqual(['Chưa Giao']);
    expect((await get('date=2026-01-10&elderId=' + a.elderId)).body.data.total).toBe(1);
    expect((await get('date=2026-01-11')).body.data.total).toBe(0);
    // NV theo dõi khác không thấy NCT đã giao cho người khác, kể cả khi lọc đích danh
    expect((await get('date=2026-01-10', otherMon)).body.data.items.map((i) => i.elderName)).toEqual(['Chưa Giao']);
    expect((await get('date=2026-01-10&elderId=' + a.elderId, otherMon)).body.data.total).toBe(0);
    expect((await get('date=sai')).body.error.details[0].field).toBe('date');
    expect((await get('status=LA')).body.error.details[0].field).toBe('status');
    expect((await get('', fam)).body.error.code).toBe('FORBIDDEN');
  });
});
