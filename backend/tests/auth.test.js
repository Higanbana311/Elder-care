// Test API tài khoản (FR-01..05). MongoDB tạm do tests/global-setup.js bật.
const mongoose = require('mongoose');
const argon2 = require('argon2');
const { authenticator } = require('otplib');
const app = require('../src/app');
const { connectDb } = require('../src/config/db');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');

let server;
let baseUrl;

// Gọi API, trả { status, body }
async function api(method, path, { body, token } = {}) {
  const headers = { 'Content-Type': 'application/json' };
  if (token) headers.Authorization = 'Bearer ' + token;
  const res = await fetch(baseUrl + '/api/v1' + path, { method, headers, body: body && JSON.stringify(body) });
  const text = await res.text();
  return { status: res.status, body: text ? JSON.parse(text) : null };
}

// Tạo thẳng tài khoản trong DB (cho vai trò không tự đăng ký được)
async function createUser(phone, role, extra = {}) {
  const user = await User.create({ phone, role, passwordHash: await argon2.hash('Matkhau123'), ...extra });
  await Profile.create({ userId: user._id, fullName: 'Người dùng thử' });
  return user;
}

beforeAll(async () => {
  await connectDb();
  await mongoose.connection.dropDatabase();
  await User.syncIndexes(); // tạo lại chỉ mục unique phone sau khi xóa DB
  server = app.listen(0);
  baseUrl = 'http://localhost:' + server.address().port;
});

afterAll(async () => {
  server.close();
  await mongoose.disconnect();
});

const newFamily = { fullName: 'Nguyễn Văn An', dob: '1990-05-20', phone: '0912000001', password: 'Matkhau123', acceptTerms: true };

test('FR-01: đăng ký người thân → có token, vai trò FAMILY, có hồ sơ', async () => {
  const res = await api('POST', '/auth/register', { body: newFamily });
  expect(res.status).toBe(201);
  expect(res.body.data.token).toBeTruthy();
  expect(res.body.data.me).toMatchObject({ phone: '0912000001', role: 'FAMILY', fullName: 'Nguyễn Văn An', dob: '1990-05-20' });
});

test('FR-01: SĐT đã có → AUTH_PHONE_EXISTS, không tạo thêm bản ghi', async () => {
  const res = await api('POST', '/auth/register', { body: { ...newFamily, phone: '+84 912 000 001' } });
  expect(res.status).toBe(409);
  expect(res.body.error.code).toBe('AUTH_PHONE_EXISTS');
  expect(await User.countDocuments({ phone: '0912000001' })).toBe(1);
});

test('FR-01: dữ liệu sai → VALIDATION_ERROR có lỗi từng trường', async () => {
  const res = await api('POST', '/auth/register', {
    body: { fullName: 'A1', phone: '123', password: 'abc', acceptTerms: false },
  });
  expect(res.status).toBe(400);
  const fields = res.body.error.details.map((d) => d.field).sort();
  expect(fields).toEqual(['acceptTerms', 'fullName', 'password', 'phone']);
});

test('FR-02: người thân đăng nhập app được, đăng nhập CMS bị chặn', async () => {
  const app = await api('POST', '/auth/login', { body: { phone: '0912000001', password: 'Matkhau123', channel: 'APP' } });
  expect(app.status).toBe(200);
  expect(app.body.data.me.role).toBe('FAMILY');

  const cms = await api('POST', '/auth/login', { body: { phone: '0912000001', password: 'Matkhau123', channel: 'CMS' } });
  expect(cms.status).toBe(403);
  expect(cms.body.error.message).toBe('Tài khoản này dùng trên ứng dụng di động');
});

test('FR-02: sai mật khẩu 5 lần → khóa 15 phút, nhập đúng vẫn bị khóa', async () => {
  await createUser('0912000002', 'FAMILY');
  const wrong = { phone: '0912000002', password: 'SaiMatKhau1', channel: 'APP' };
  for (let i = 1; i <= 4; i++) {
    expect((await api('POST', '/auth/login', { body: wrong })).body.error.code).toBe('AUTH_INVALID');
  }
  const fifth = await api('POST', '/auth/login', { body: wrong });
  expect(fifth.status).toBe(423);
  expect(fifth.body.error.details.retryAfterMinutes).toBe(15);

  const right = await api('POST', '/auth/login', { body: { ...wrong, password: 'Matkhau123' } });
  expect(right.body.error.code).toBe('AUTH_TEMP_LOCKED');
});

test('FR-02: tài khoản bị khóa → AUTH_LOCKED', async () => {
  await createUser('0912000003', 'FAMILY', { status: 'LOCKED', lockReason: 'test' });
  const res = await api('POST', '/auth/login', { body: { phone: '0912000003', password: 'Matkhau123', channel: 'APP' } });
  expect(res.body.error.code).toBe('AUTH_LOCKED');
});

test('FR-03: Admin đăng nhập phải qua TOTP', async () => {
  await createUser('0912000004', 'ADMIN');
  const login = await api('POST', '/auth/login', { body: { phone: '0912000004', password: 'Matkhau123', channel: 'CMS' } });
  expect(login.body.data).toMatchObject({ totpRequired: true, totpSetup: true });
  const tempToken = login.body.data.tempToken;

  // Mã tạm không dùng được cho API thường
  expect((await api('GET', '/me', { token: tempToken })).body.error.code).toBe('AUTH_TOKEN_INVALID');

  const setup = await api('POST', '/auth/totp/setup', { token: tempToken });
  expect(setup.body.data.qrDataUrl).toMatch(/^data:image\/png;base64,/);
  const secret = setup.body.data.secret;

  const wrong = await api('POST', '/auth/totp/verify', { token: tempToken, body: { code: '000000' } });
  expect(wrong.body.error.code).toBe('AUTH_TOTP_INVALID');

  const ok = await api('POST', '/auth/totp/verify', { token: tempToken, body: { code: authenticator.generate(secret) } });
  expect(ok.status).toBe(200);
  expect((await api('GET', '/me', { token: ok.body.data.token })).body.data.role).toBe('ADMIN');

  // Đã bật TOTP thì không cho setup lại
  expect((await api('POST', '/auth/totp/setup', { token: tempToken })).status).toBe(403);
});

test('CFG-10: TOTP sai tính dồn qua các lần đăng nhập lại → khóa tạm', async () => {
  const admin = await createUser('0912000015', 'ADMIN');
  admin.totpSecret = require('../src/utils/crypto').encrypt(authenticator.generateSecret());
  admin.totpEnabled = true;
  await admin.save();
  const login = () => api('POST', '/auth/login', { body: { phone: '0912000015', password: 'Matkhau123', channel: 'CMS' } });
  const wrongCode = async () => {
    const tempToken = (await login()).body.data.tempToken;
    return (await api('POST', '/auth/totp/verify', { token: tempToken, body: { code: '000000' } })).body.error.code;
  };
  for (let i = 0; i < 4; i++) expect(await wrongCode()).toBe('AUTH_TOTP_INVALID'); // mỗi lần đăng nhập lại, sai 1 mã
  expect(await wrongCode()).toBe('AUTH_TEMP_LOCKED');
  expect((await login()).body.error.code).toBe('AUTH_TEMP_LOCKED');
});

test('FR-04: đổi mật khẩu → token cũ hết hiệu lực, token mới dùng được', async () => {
  const login = await api('POST', '/auth/login', { body: { phone: '0912000001', password: 'Matkhau123', channel: 'APP' } });
  const oldToken = login.body.data.token;

  const wrong = await api('PUT', '/me/password', { token: oldToken, body: { currentPassword: 'Sai12345', newPassword: 'Moi123456' } });
  expect(wrong.body.error.code).toBe('AUTH_WRONG_PASSWORD');

  const same = await api('PUT', '/me/password', { token: oldToken, body: { currentPassword: 'Matkhau123', newPassword: 'Matkhau123' } });
  expect(same.body.error.code).toBe('VALIDATION_ERROR');

  const ok = await api('PUT', '/me/password', { token: oldToken, body: { currentPassword: 'Matkhau123', newPassword: 'Moi123456' } });
  expect(ok.status).toBe(200);
  expect((await api('GET', '/me', { token: oldToken })).body.error.code).toBe('AUTH_TOKEN_INVALID');
  expect((await api('GET', '/me', { token: ok.body.data.token })).status).toBe(200);
});

test('QT-13: còn cờ phải đổi mật khẩu → chỉ gọi được /me, đổi mật khẩu, đăng xuất', async () => {
  await createUser('0912000005', 'RESPONDER', { mustChangePassword: true, availability: 'BUSY' });
  const login = await api('POST', '/auth/login', { body: { phone: '0912000005', password: 'Matkhau123', channel: 'APP' } });
  const token = login.body.data.token;

  expect((await api('GET', '/me', { token })).body.data.availability).toBe('BUSY');
  const blocked = await api('PUT', '/me/profile', { token, body: { fullName: 'Tên Mới' } });
  expect(blocked.body.error.code).toBe('PASSWORD_CHANGE_REQUIRED');
});

test('FR-05 + push token + đăng xuất', async () => {
  const login = await api('POST', '/auth/login', { body: { phone: '0912000001', password: 'Moi123456', channel: 'APP' } });
  const token = login.body.data.token;

  const profile = await api('PUT', '/me/profile', { token, body: { fullName: 'Trần Thị Bình' } });
  expect(profile.body.data).toMatchObject({ fullName: 'Trần Thị Bình', dob: null });

  for (let i = 1; i <= 6; i++) {
    expect((await api('PUT', '/me/push-token', { token, body: { fcmToken: 'tok' + i } })).status).toBe(204);
  }
  const user = await User.findOne({ phone: '0912000001' });
  expect(user.fcmTokens).toEqual(['tok2', 'tok3', 'tok4', 'tok5', 'tok6']); // giữ 5 token mới nhất

  expect((await api('POST', '/auth/logout', { token, body: { fcmToken: 'tok6' } })).status).toBe(204);
  expect((await User.findOne({ phone: '0912000001' })).fcmTokens).not.toContain('tok6');
  expect((await api('GET', '/me', { token })).body.error.code).toBe('AUTH_TOKEN_INVALID');
});
