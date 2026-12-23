// Test Phần 1 — tài khoản mở rộng: quên mật khẩu (#108–#111).
// Mỗi chức năng: luồng đúng, lỗi dữ liệu, lỗi quyền, mọi lần đổi trạng thái (PENDING → DONE, PENDING → REJECTED).
const mongoose = require('mongoose');
const argon2 = require('argon2');
const jwt = require('jsonwebtoken');
const app = require('../src/app');
const { connectDb } = require('../src/config/db');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const PasswordRequest = require('../src/models/PasswordRequest.model');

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
const tokenOf = (user, ch) => jwt.sign({ sub: user.id, role: user.role, tv: user.tokenVersion, ch }, process.env.JWT_SECRET);

let adminUser, admin, famUser, fam, resUser, monUser;

beforeAll(async () => {
  await connectDb();
  await mongoose.connection.dropDatabase();
  await Promise.all([User, PasswordRequest].map((m) => m.syncIndexes()));
  server = app.listen(0);
  baseUrl = 'http://localhost:' + server.address().port;
  adminUser = await createUser('0912700001', 'ADMIN', 'Quản trị');
  admin = tokenOf(adminUser, 'CMS');
  famUser = await createUser('0912700002', 'FAMILY', 'Người thân A');
  fam = tokenOf(famUser, 'APP');
  resUser = await createUser('0912700003', 'RESPONDER', 'Hiện trường B');
  monUser = await createUser('0912700004', 'MONITOR', 'Theo dõi C');
});

afterAll(async () => {
  server.close();
  await mongoose.disconnect();
});

beforeEach(async () => {
  await PasswordRequest.deleteMany({});
});

describe('#108 POST /auth/forgot-password', () => {
  test('số có tài khoản người thân → 204 và tạo 1 yêu cầu PENDING', async () => {
    const res = await api('POST', '/auth/forgot-password', { body: { phone: '0912 700 002' } });
    expect(res.status).toBe(204);
    const list = await PasswordRequest.find();
    expect(list).toHaveLength(1);
    expect(list[0].userId.equals(famUser._id)).toBe(true);
    expect(list[0].status).toBe('PENDING');
  });

  test('NV hiện trường cũng gửi được', async () => {
    expect((await api('POST', '/auth/forgot-password', { body: { phone: '0912700003' } })).status).toBe(204);
    expect(await PasswordRequest.countDocuments({ userId: resUser._id })).toBe(1);
  });

  test('số không có tài khoản → vẫn 204, không tạo gì', async () => {
    const res = await api('POST', '/auth/forgot-password', { body: { phone: '0912799999' } });
    expect(res.status).toBe(204);
    expect(await PasswordRequest.countDocuments()).toBe(0);
  });

  test('tài khoản CMS (NV theo dõi, Admin) → vẫn 204, không tạo gì', async () => {
    expect((await api('POST', '/auth/forgot-password', { body: { phone: '0912700004' } })).status).toBe(204);
    expect((await api('POST', '/auth/forgot-password', { body: { phone: '0912700001' } })).status).toBe(204);
    expect(await PasswordRequest.countDocuments()).toBe(0);
  });

  test('gửi lại khi đang có yêu cầu chờ → không tạo thêm', async () => {
    await api('POST', '/auth/forgot-password', { body: { phone: '0912700002' } });
    await api('POST', '/auth/forgot-password', { body: { phone: '0912700002' } });
    expect(await PasswordRequest.countDocuments({ userId: famUser._id })).toBe(1);
  });

  test('số điện thoại sai định dạng → VALIDATION_ERROR', async () => {
    const res = await api('POST', '/auth/forgot-password', { body: { phone: '123' } });
    expect(res.status).toBe(400);
    expect(res.body.error.code).toBe('VALIDATION_ERROR');
    expect(res.body.error.details[0].field).toBe('phone');
  });
});

describe('#109–#111 Admin xử lý yêu cầu', () => {
  async function newRequest(user = famUser) {
    return PasswordRequest.create({ userId: user._id });
  }

  test('chỉ Admin gọi được (người thân, NV theo dõi → FORBIDDEN)', async () => {
    const r = await newRequest();
    const mon = tokenOf(monUser, 'CMS');
    for (const token of [fam, mon]) {
      expect((await api('GET', '/admin/password-requests', { token })).body.error.code).toBe('FORBIDDEN');
      expect((await api('POST', `/admin/password-requests/${r.id}/approve`, { token })).status).toBe(403);
      expect((await api('POST', `/admin/password-requests/${r.id}/reject`, { token, body: { reason: 'x' } })).status).toBe(403);
    }
    expect((await PasswordRequest.findById(r._id)).status).toBe('PENDING');
  });

  test('#109 danh sách: lọc theo trạng thái, đủ trường, mới nhất trước', async () => {
    await newRequest(resUser);
    await newRequest(famUser);
    const res = await api('GET', '/admin/password-requests?status=PENDING', { token: admin });
    expect(res.status).toBe(200);
    expect(res.body.data.total).toBe(2);
    const first = res.body.data.items[0];
    expect(first.user).toEqual({ id: famUser.id, fullName: 'Người thân A', phone: '0912700002', role: 'FAMILY', status: 'ACTIVE' });
    expect(first).toMatchObject({ status: 'PENDING', handledAt: null, handledByName: null, rejectReason: null });
    expect((await api('GET', '/admin/password-requests?status=DONE', { token: admin })).body.data.total).toBe(0);
    expect((await api('GET', '/admin/password-requests?status=ABC', { token: admin })).body.error.code).toBe('VALIDATION_ERROR');
  });

  test('#110 cấp mật khẩu tạm: PENDING → DONE, đăng nhập được bằng mật khẩu tạm, mật khẩu không lưu trong yêu cầu', async () => {
    const r = await newRequest();
    const res = await api('POST', `/admin/password-requests/${r.id}/approve`, { token: admin });
    expect(res.status).toBe(200);
    const pw = res.body.data.tempPassword;
    expect(pw).toHaveLength(12);

    const saved = await PasswordRequest.findById(r._id).lean();
    expect(saved.status).toBe('DONE');
    expect(saved.handledBy.equals(adminUser._id)).toBe(true);
    expect(saved.handledAt).toBeTruthy();
    expect(JSON.stringify(saved)).not.toContain(pw);

    // Mật khẩu cũ hết dùng, mật khẩu tạm đăng nhập được; token cũ của người thân hết hiệu lực
    expect((await api('POST', '/auth/login', { body: { phone: '0912700002', password: 'Matkhau123', channel: 'APP' } })).status).toBe(401);
    const login = await api('POST', '/auth/login', { body: { phone: '0912700002', password: pw, channel: 'APP' } });
    expect(login.status).toBe(200);
    expect(login.body.data.me.mustChangePassword).toBe(true);
    expect((await api('GET', '/me', { token: fam })).body.error.code).toBe('AUTH_TOKEN_INVALID');

    const list = await api('GET', '/admin/password-requests?status=DONE', { token: admin });
    expect(list.body.data.items[0].handledByName).toBe('Quản trị');

    // Đặt lại mật khẩu cũ cho các test sau
    famUser = await User.findById(famUser._id);
    famUser.passwordHash = await argon2.hash('Matkhau123');
    await famUser.save();
    fam = tokenOf(famUser, 'APP');
  });

  test('#111 từ chối: PENDING → REJECTED, ghi lý do; thiếu lý do → VALIDATION_ERROR', async () => {
    const r = await newRequest();
    const bad = await api('POST', `/admin/password-requests/${r.id}/reject`, { token: admin, body: { reason: '  ' } });
    expect(bad.body.error.code).toBe('VALIDATION_ERROR');
    expect((await api('POST', `/admin/password-requests/${r.id}/reject`, { token: admin, body: { reason: 'x'.repeat(201) } })).status).toBe(400);

    const res = await api('POST', `/admin/password-requests/${r.id}/reject`, { token: admin, body: { reason: ' Không đúng chủ tài khoản ' } });
    expect(res.status).toBe(200);
    expect(res.body.data).toMatchObject({ id: r.id, status: 'REJECTED', rejectReason: 'Không đúng chủ tài khoản', handledByName: 'Quản trị' });
    expect(res.body.data.handledAt).toBeTruthy();
    // Bị từ chối xong thì gửi yêu cầu mới được
    await api('POST', '/auth/forgot-password', { body: { phone: '0912700002' } });
    expect(await PasswordRequest.countDocuments({ userId: famUser._id, status: 'PENDING' })).toBe(1);
  });

  test('yêu cầu đã xử lý → REQUEST_ALREADY_HANDLED; id không có → NOT_FOUND', async () => {
    const r = await newRequest();
    await api('POST', `/admin/password-requests/${r.id}/reject`, { token: admin, body: { reason: 'Sai người' } });
    const again = await api('POST', `/admin/password-requests/${r.id}/approve`, { token: admin });
    expect(again.status).toBe(409);
    expect(again.body.error.code).toBe('REQUEST_ALREADY_HANDLED');
    const missing = new mongoose.Types.ObjectId();
    expect((await api('POST', `/admin/password-requests/${missing}/approve`, { token: admin })).body.error.code).toBe('NOT_FOUND');
    expect((await api('POST', '/admin/password-requests/abc/approve', { token: admin })).body.error.code).toBe('NOT_FOUND');
  });

  test('hai Admin bấm cùng lúc → chỉ một người được', async () => {
    const r = await newRequest(resUser);
    const [a, b] = await Promise.all([
      api('POST', `/admin/password-requests/${r.id}/approve`, { token: admin }),
      api('POST', `/admin/password-requests/${r.id}/reject`, { token: admin, body: { reason: 'Trùng' } }),
    ]);
    expect([a.status, b.status].sort()).toEqual([200, 409]);
  });
});
