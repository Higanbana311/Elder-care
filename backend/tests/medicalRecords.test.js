// Test hồ sơ y tế (FR-11, api-spec #18–#21). Cloudinary được giả lập: không gọi mạng.
const mongoose = require('mongoose');
const argon2 = require('argon2');

jest.mock('../src/utils/media', () => ({
  ...jest.requireActual('../src/utils/media'),
  upload: jest.fn(async () => ({ publicId: 'eldercare/medical/x/abc', resourceType: 'image', format: 'jpg', bytes: 3 })),
  signedUrl: jest.fn((f) => 'https://signed.example/' + f.publicId),
  destroy: jest.fn(async () => {}),
}));
const media = require('../src/utils/media');
const app = require('../src/app');
const { connectDb } = require('../src/config/db');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const Elder = require('../src/models/Elder.model');
const MedicalRecord = require('../src/models/MedicalRecord.model');

let server;
let baseUrl;

// Gọi API. form = object → gửi multipart (giá trị Blob = tệp); body = JSON.
async function api(method, path, { token, body, form } = {}) {
  const headers = {};
  if (token) headers.Authorization = 'Bearer ' + token;
  let payload;
  if (form) {
    payload = new FormData();
    for (const [k, v] of Object.entries(form)) v instanceof Blob ? payload.append(k, v, 'don-thuoc.jpg') : payload.append(k, v);
  } else if (body) {
    headers['Content-Type'] = 'application/json';
    payload = JSON.stringify(body);
  }
  const res = await fetch(baseUrl + '/api/v1' + path, { method, headers, body: payload });
  const text = await res.text();
  return { status: res.status, body: text ? JSON.parse(text) : null };
}

async function loginAs(phone, role) {
  const user = await User.create({ phone, role, passwordHash: await argon2.hash('Matkhau123') });
  await Profile.create({ userId: user._id, fullName: 'Người dùng thử' });
  const channel = role === 'MONITOR' ? 'CMS' : 'APP';
  const res = await api('POST', '/auth/login', { body: { phone, password: 'Matkhau123', channel } });
  return res.body.data.token;
}

const jpg = () => new Blob([Buffer.from([0xff, 0xd8, 0xff])], { type: 'image/jpeg' });

let familyA;
let familyB;
let monitor;
let elderId;
let recordId;

beforeAll(async () => {
  await connectDb();
  await mongoose.connection.dropDatabase();
  await User.syncIndexes();
  server = app.listen(0);
  baseUrl = 'http://localhost:' + server.address().port;
  familyA = await loginAs('0912200001', 'FAMILY');
  familyB = await loginAs('0912200002', 'FAMILY');
  monitor = await loginAs('0912200003', 'MONITOR');
  const res = await api('POST', '/elders', { token: familyA, body: { fullName: 'Trần Văn Ba', dob: '1945-01-01', address: '5 Hai Bà Trưng' } });
  elderId = res.body.data.id;
});

afterAll(async () => {
  server.close();
  await mongoose.disconnect();
});

test('FR-11: thêm thiếu loại / nội dung, ngày tương lai, tệp sai loại → VALIDATION_ERROR từng ô', async () => {
  const txt = new Blob(['abc'], { type: 'text/plain' });
  const res = await api('POST', `/elders/${elderId}/medical-records`, { token: familyA, form: { medicalHistory: '  ', recordDate: '2099-01-01', file: txt } });
  expect(res.status).toBe(400);
  expect(res.body.error.details.map((d) => d.field).sort()).toEqual(['file', 'medicalHistory', 'recordDate', 'type']);
  expect(media.upload).not.toHaveBeenCalled();
});

test('FR-11: tệp quá 5 MB → VALIDATION_ERROR ô file', async () => {
  const big = new Blob([Buffer.alloc(5 * 1024 * 1024 + 1)], { type: 'image/jpeg' });
  const res = await api('POST', `/elders/${elderId}/medical-records`, { token: familyA, form: { type: 'OTHER', medicalHistory: 'x', file: big } });
  expect(res.status).toBe(400);
  expect(res.body.error.details[0].field).toBe('file');
});

test('FR-11: thêm "Dị ứng: penicillin" kèm ảnh → 201, nội dung mã hóa trong DB, trả URL có chữ ký', async () => {
  const res = await api('POST', `/elders/${elderId}/medical-records`, {
    token: familyA,
    form: { type: 'ALLERGY', medicalHistory: 'Dị ứng penicillin', recordDate: '2026-11-20', file: jpg() },
  });
  expect(res.status).toBe(201);
  expect(res.body.data).toMatchObject({
    type: 'ALLERGY',
    medicalHistory: 'Dị ứng penicillin',
    recordDate: '2026-11-20',
    file: { url: 'https://signed.example/eldercare/medical/x/abc', format: 'jpg', originalName: 'don-thuoc.jpg' },
  });
  recordId = res.body.data.id;
  const raw = await MedicalRecord.findById(recordId).lean();
  expect(raw.medicalHistory).toMatch(/^v1:/); // NFR-13
});

test('FR-11: bỏ trống ngày ghi nhận = hôm nay; danh sách mới trước, lọc theo loại', async () => {
  const res = await api('POST', `/elders/${elderId}/medical-records`, { token: familyA, form: { type: 'CHRONIC', medicalHistory: 'Tiểu đường type 2' } });
  expect(res.body.data.recordDate).toBe(new Date().toISOString().slice(0, 10));
  expect(res.body.data.file).toBeNull();
  const all = await api('GET', `/elders/${elderId}/medical-records`, { token: familyA });
  expect(all.body.data.map((r) => r.type)).toEqual(['CHRONIC', 'ALLERGY']);
  const allergy = await api('GET', `/elders/${elderId}/medical-records?type=ALLERGY`, { token: familyA });
  expect(allergy.body.data).toHaveLength(1);
});

test('QT-02: NV theo dõi xem được (NCT chưa giao) nhưng không sửa; người thân khác bị chặn', async () => {
  expect((await api('GET', `/elders/${elderId}/medical-records`, { token: monitor })).body.data).toHaveLength(2);
  expect((await api('POST', `/elders/${elderId}/medical-records`, { token: monitor, form: { type: 'OTHER', medicalHistory: 'x' } })).body.error.code).toBe('FORBIDDEN');
  expect((await api('GET', `/elders/${elderId}/medical-records`, { token: familyB })).body.error.code).toBe('FORBIDDEN');
  expect((await api('DELETE', `/medical-records/${recordId}`, { token: familyB })).body.error.code).toBe('FORBIDDEN');
  expect((await api('DELETE', '/medical-records/abc', { token: familyA })).body.error.code).toBe('NOT_FOUND');
});

test('FR-11: sửa nội dung giữ tệp; removeFile=true bỏ tệp và xóa trên Cloudinary', async () => {
  media.destroy.mockClear();
  const kept = await api('PUT', `/medical-records/${recordId}`, { token: familyA, form: { type: 'ALLERGY', medicalHistory: 'Dị ứng penicillin, aspirin' } });
  expect(kept.body.data.medicalHistory).toBe('Dị ứng penicillin, aspirin');
  expect(kept.body.data.file).not.toBeNull();
  expect(media.destroy).not.toHaveBeenCalled();

  const removed = await api('PUT', `/medical-records/${recordId}`, { token: familyA, form: { type: 'ALLERGY', medicalHistory: 'Dị ứng penicillin', removeFile: 'true' } });
  expect(removed.body.data.file).toBeNull();
  expect(media.destroy).toHaveBeenCalledWith(expect.objectContaining({ publicId: 'eldercare/medical/x/abc' }));
});

test('FR-11: xóa bản ghi → 204; QT-12: xóa NCT xóa luôn hồ sơ y tế', async () => {
  expect((await api('DELETE', `/medical-records/${recordId}`, { token: familyA })).status).toBe(204);
  expect((await api('GET', `/elders/${elderId}/medical-records`, { token: familyA })).body.data).toHaveLength(1);
  expect((await api('DELETE', `/elders/${elderId}`, { token: familyA })).status).toBe(204);
  expect(await MedicalRecord.countDocuments({ elderId })).toBe(0);
});
