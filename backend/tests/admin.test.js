// Test CMS Admin: tài khoản (FR-60, FR-61: #59–#65), gói (FR-62: #66–#68), thiết bị (FR-63: #69–#72), thống kê (FR-65: #75, #76).
const mongoose = require('mongoose');
const argon2 = require('argon2');
const jwt = require('jsonwebtoken');
const app = require('../src/app');
const { connectDb } = require('../src/config/db');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const Elder = require('../src/models/Elder.model');
const Subscription = require('../src/models/Subscription.model');
const Payment = require('../src/models/Payment.model');
const Camera = require('../src/models/Camera.model');
const Incident = require('../src/models/Incident.model');
const Wearable = require('../src/models/Wearable.model');
const ServicePackage = require('../src/models/ServicePackage.model');

let server;
let baseUrl;

async function api(method, path, { token, body } = {}) {
  const headers = {};
  if (token) headers.Authorization = 'Bearer ' + token;
  if (body) headers['Content-Type'] = 'application/json';
  const res = await fetch(baseUrl + '/api/v1' + path, { method, headers, body: body ? JSON.stringify(body) : undefined });
  const text = new TextDecoder('utf-8', { ignoreBOM: true }).decode(await res.arrayBuffer()); // giữ BOM của CSV
  const isJson = (res.headers.get('content-type') || '').includes('json');
  return { status: res.status, body: text && isJson ? JSON.parse(text) : text, headers: res.headers };
}

async function createUser(phone, role, fullName) {
  const user = await User.create({ phone, role, passwordHash: await argon2.hash('Matkhau123') });
  await Profile.create({ userId: user._id, fullName });
  return user;
}
const tokenOf = (user, ch) => jwt.sign({ sub: user.id, role: user.role, tv: user.tokenVersion, ch }, process.env.JWT_SECRET);

let adminUser, admin, famUser, fam, monUser, mon;

beforeAll(async () => {
  await connectDb();
  await mongoose.connection.dropDatabase();
  await Promise.all([User, Wearable, Incident].map((m) => m.syncIndexes()));
  server = app.listen(0);
  baseUrl = 'http://localhost:' + server.address().port;
  adminUser = await createUser('0912600001', 'ADMIN', 'Quản trị');
  famUser = await createUser('0912600002', 'FAMILY', 'Người Thân');
  monUser = await createUser('0912600003', 'MONITOR', 'Nhân viên An');
  [admin, fam, mon] = [tokenOf(adminUser, 'CMS'), tokenOf(famUser, 'APP'), tokenOf(monUser, 'CMS')];
});

afterAll(async () => {
  server.close();
  await mongoose.disconnect();
});

describe('FR-60 / FR-61 tài khoản', () => {
  test('chỉ Admin gọi được', async () => {
    expect((await api('GET', '/admin/users', { token: mon })).status).toBe(403);
  });

  test('#60 tạo NV hiện trường → mật khẩu tạm 12 ký tự, đăng nhập app bị buộc đổi mật khẩu; trùng SĐT → AUTH_PHONE_EXISTS', async () => {
    const body = { role: 'RESPONDER', fullName: 'Trần Văn Cứu', phone: '0912 600 004' };
    expect((await api('POST', '/admin/users', { token: admin, body: { ...body, role: 'FAMILY' } })).body.error.details[0].field).toBe('role');
    const res = await api('POST', '/admin/users', { token: admin, body });
    expect(res.status).toBe(201);
    expect(res.body.data.user).toMatchObject({ phone: '0912600004', role: 'RESPONDER', fullName: 'Trần Văn Cứu', availability: 'BUSY', onMission: false });
    const pw = res.body.data.tempPassword;
    expect(pw).toMatch(/^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d]{12}$/);
    const login = await api('POST', '/auth/login', { body: { phone: '0912600004', password: pw, channel: 'APP' } });
    expect(login.body.data.me.mustChangePassword).toBe(true);
    expect((await api('GET', '/responder/missions', { token: login.body.data.token })).status).toBe(200); // không bắt buộc đổi mật khẩu tạm
    expect((await api('POST', '/admin/users', { token: admin, body })).body.error.code).toBe('AUTH_PHONE_EXISTS');
  });

  test('#59 lọc nhiều vai trò, tìm theo tên; NV theo dõi có assignedCount, người thân có elderCount', async () => {
    const staff = (await api('GET', '/admin/users?role=MONITOR,RESPONDER,ADMIN', { token: admin })).body.data;
    expect(staff.items.map((u) => u.role).sort()).toEqual(['ADMIN', 'MONITOR', 'RESPONDER']);
    expect(staff.items.find((u) => u.role === 'MONITOR').assignedCount).toBe(0);
    const found = (await api('GET', '/admin/users?q=thân', { token: admin })).body.data.items;
    expect(found).toHaveLength(1);
    expect(found[0]).toMatchObject({ role: 'FAMILY', elderCount: 0 });
  });

  test('#65 người thân kèm NCT đang quản lý, gói, thiết bị (máy NCT, vòng, camera); #59 bảng có tên NCT', async () => {
    await api('POST', '/elders', { token: fam, body: { fullName: 'Bà Hoa', dob: '1945-01-01', address: '1 Lê Lợi' } });
    let res = await api('GET', `/admin/users/${famUser.id}`, { token: admin });
    expect(res.body.data.elders).toEqual([
      { id: expect.any(String), fullName: 'Bà Hoa', address: '1 Lê Lợi', monitor: null, plan: null, subscriptions: [], devices: { phone: null, wearable: null, cameras: [] } },
    ]);

    // Có gói, máy NCT, vòng, camera, NV phụ trách → hiện đủ (không có nhịp tim / hồ sơ y tế)
    const elder = await Elder.findOne({ fullName: 'Bà Hoa' });
    const now = Date.now();
    const pkg = await ServicePackage.create({ name: 'Advanced 1 tháng', tier: 'ADVANCED', durationDays: 30, price: 199000 });
    await Subscription.create({ elderId: elder._id, packageId: pkg._id, purchasedBy: famUser._id, tier: 'ADVANCED', durationDays: 30, amount: 199000, status: 'ACTIVE', startDate: new Date(now - 86400e3), endDate: new Date(now + 29 * 86400e3), consent: { termsAt: new Date() } });
    await Elder.updateOne({ _id: elder._id }, { assignedTo: monUser._id, device: { keyHash: 'x', pairedAt: new Date(now - 3600e3), lastSeenAt: new Date() } });
    const band = await Wearable.create({ code: 'EC-0900', model: 'v2', status: 'ASSIGNED', elderId: elder._id, battery: 55, lastSeenAt: new Date() });
    await Camera.create({ elderId: elder._id, name: 'Cam ngủ', roomLocation: 'Phòng ngủ', rtspUrl: 'enc', enabled: true });
    res = await api('GET', `/admin/users/${famUser.id}`, { token: admin });
    const e = res.body.data.elders[0];
    expect(e).toMatchObject({
      monitor: { fullName: expect.any(String) },
      plan: { tier: 'ADVANCED', daysLeft: 29 },
      subscriptions: [{ packageName: 'Advanced 1 tháng', tier: 'ADVANCED', amount: 199000, status: 'ACTIVE' }],
      devices: { phone: { state: 'ONLINE' }, wearable: { code: 'EC-0900', battery: 55, state: 'ONLINE' }, cameras: [{ name: 'Cam ngủ' }] },
    });
    expect(JSON.stringify(e)).not.toMatch(/bpm|rtsp|conditions|bloodType/);
    expect((await api('GET', '/admin/users?role=FAMILY', { token: admin })).body.data.items.find((u) => u.id === famUser.id).elders).toEqual([{ id: elder.id, fullName: 'Bà Hoa' }]);

    // Trả lại như trước test cho các test sau
    await Promise.all([Wearable.deleteOne({ _id: band._id }), Camera.deleteMany({ elderId: elder._id }), Subscription.deleteMany({ elderId: elder._id }), ServicePackage.deleteOne({ _id: pkg._id })]);
    await Elder.updateOne({ _id: elder._id }, { $unset: { assignedTo: 1 }, device: null });
  });

  test('#62 khóa: thiếu lý do → lỗi; khóa → phiên cũ hết hiệu lực, đăng nhập AUTH_LOCKED; #63 mở khóa', async () => {
    expect((await api('POST', `/admin/users/${famUser.id}/lock`, { token: admin, body: {} })).body.error.details[0].field).toBe('reason');
    const res = await api('POST', `/admin/users/${famUser.id}/lock`, { token: admin, body: { reason: 'Vi phạm điều khoản' } });
    expect(res.body.data).toMatchObject({ status: 'LOCKED', lockReason: 'Vi phạm điều khoản' });
    expect((await api('GET', '/me', { token: fam })).status).toBe(401);
    const login = await api('POST', '/auth/login', { body: { phone: '0912600002', password: 'Matkhau123', channel: 'APP' } });
    expect(login.body.error.code).toBe('AUTH_LOCKED');
    expect((await api('POST', `/admin/users/${famUser.id}/unlock`, { token: admin })).body.data).toMatchObject({ status: 'ACTIVE', lockReason: null });
    fam = tokenOf(await User.findById(famUser._id), 'APP');
  });

  test('#62 không tự khóa mình, không khóa Admin ACTIVE cuối cùng', async () => {
    expect((await api('POST', `/admin/users/${adminUser.id}/lock`, { token: admin, body: { reason: 'x' } })).status).toBe(403);
    const other = await createUser('0912600005', 'ADMIN', 'Quản trị Hai');
    await User.updateOne({ _id: adminUser._id }, { status: 'LOCKED' }); // chỉ còn "other" ACTIVE
    expect((await api('POST', `/admin/users/${other.id}/lock`, { token: tokenOf(other, 'CMS'), body: { reason: 'x' } })).status).toBe(403);
    await User.updateOne({ _id: adminUser._id }, { status: 'ACTIVE' });
    expect((await api('POST', `/admin/users/${other.id}/lock`, { token: admin, body: { reason: 'Thôi việc' } })).body.data.status).toBe('LOCKED');
  });

  test('#64 đặt lại mật khẩu: mật khẩu cũ hết dùng, mật khẩu tạm đăng nhập được; #61 sửa họ tên chỉ cho nhân viên', async () => {
    const { tempPassword } = (await api('POST', `/admin/users/${monUser.id}/reset-password`, { token: admin })).body.data;
    expect((await api('GET', '/me', { token: mon })).status).toBe(401);
    expect((await api('POST', '/auth/login', { body: { phone: '0912600003', password: 'Matkhau123', channel: 'CMS' } })).status).toBe(401);
    expect((await api('POST', '/auth/login', { body: { phone: '0912600003', password: tempPassword, channel: 'CMS' } })).status).toBe(200);
    expect((await api('PUT', `/admin/users/${monUser.id}`, { token: admin, body: { fullName: 'Nhân viên Ân' } })).body.data.fullName).toBe('Nhân viên Ân');
    expect((await api('PUT', `/admin/users/${famUser.id}`, { token: admin, body: { fullName: 'Ai Đó' } })).status).toBe(403);
  });
});

describe('FR-62 gói dịch vụ', () => {
  let pkgId;
  test('#67 kiểm dữ liệu; tạo → hiện ở F15', async () => {
    const bad = await api('POST', '/admin/packages', { token: admin, body: { name: 'A', tier: 'X', durationDays: 0, price: 500 } });
    expect(bad.body.error.details.map((d) => d.field).sort()).toEqual(['active', 'durationDays', 'name', 'price', 'tier']);
    const res = await api('POST', '/admin/packages', {
      token: admin,
      body: { name: 'Basic 1 tháng', tier: 'BASIC', durationDays: 30, price: 99000, description: 'Camera + SOS', active: true },
    });
    expect(res.status).toBe(201);
    pkgId = res.body.data.id;
    expect((await api('GET', '/packages', { token: fam })).body.data.map((p) => p.id)).toContain(pkgId);
  });

  test('#68 sửa không đổi được loại; ngừng bán → biến khỏi F15, đăng ký mới PACKAGE_INACTIVE; #66 vẫn thấy kèm activeCount', async () => {
    const res = await api('PUT', `/admin/packages/${pkgId}`, {
      token: admin,
      body: { name: 'Basic 1 tháng', tier: 'ADVANCED', durationDays: 30, price: 109000, active: false },
    });
    expect(res.body.data).toMatchObject({ tier: 'BASIC', price: 109000, active: false, description: null });
    expect((await api('GET', '/packages', { token: fam })).body.data).toHaveLength(0);
    const elderId = (await api('GET', '/elders', { token: fam })).body.data[0].id;
    const sub = await api('POST', `/elders/${elderId}/subscriptions`, { token: fam, body: { packageId: pkgId, provider: 'VNPAY', acceptTerms: true, acceptCamera: true } });
    expect(sub.body.error.code).toBe('PACKAGE_INACTIVE');
    expect((await api('GET', '/admin/packages', { token: admin })).body.data).toEqual([expect.objectContaining({ id: pkgId, activeCount: 0 })]);
  });

  test('#68b lịch sử: ai sửa, lúc nào, trường nào cũ → mới; lưu không đổi gì → không ghi; sai id → NOT_FOUND; chỉ Admin', async () => {
    const res = await api('GET', `/admin/packages/${pkgId}/history`, { token: admin });
    expect(res.status).toBe(200);
    const [update, create] = res.body.data; // mới nhất trước

    // Lần sửa ở #68: giá, mô tả (xóa), trạng thái. Loại gói gửi ADVANCED nhưng bị bỏ qua → không có trong lịch sử
    expect(update).toMatchObject({ action: 'UPDATE', by: { id: adminUser.id, fullName: 'Quản trị' } });
    expect(update.changes).toEqual([
      { field: 'price', from: 99000, to: 109000 },
      { field: 'description', from: 'Camera + SOS', to: null },
      { field: 'active', from: true, to: false },
    ]);
    expect(Date.now() - new Date(update.at).getTime()).toBeLessThan(60_000);

    // Lần tạo ở #67: đủ các trường, giá trị cũ null
    expect(create).toMatchObject({ action: 'CREATE', by: { fullName: 'Quản trị' } });
    expect(create.changes.map((c) => c.field)).toEqual(['name', 'tier', 'durationDays', 'price', 'description', 'active']);
    expect(create.changes.every((c) => c.from === null)).toBe(true);

    // Bấm Lưu mà không đổi gì → không thêm bản ghi
    await api('PUT', `/admin/packages/${pkgId}`, { token: admin, body: { name: 'Basic 1 tháng', durationDays: 30, price: 109000, active: false } });
    expect((await api('GET', `/admin/packages/${pkgId}/history`, { token: admin })).body.data).toHaveLength(2);

    // Sửa tên → thêm 1 bản ở đầu, chỉ có trường name
    await api('PUT', `/admin/packages/${pkgId}`, { token: admin, body: { name: 'Basic tháng', durationDays: 30, price: 109000, active: false } });
    const after = (await api('GET', `/admin/packages/${pkgId}/history`, { token: admin })).body.data;
    expect(after).toHaveLength(3);
    expect(after[0].changes).toEqual([{ field: 'name', from: 'Basic 1 tháng', to: 'Basic tháng' }]);

    // Sửa sai dữ liệu → không đổi gói, không ghi lịch sử
    await api('PUT', `/admin/packages/${pkgId}`, { token: admin, body: { name: 'B', durationDays: 30, price: 109000, active: false } });
    expect((await api('GET', `/admin/packages/${pkgId}/history`, { token: admin })).body.data).toHaveLength(3);

    // Sai id / không tồn tại → NOT_FOUND; không phải Admin → FORBIDDEN
    expect((await api('GET', '/admin/packages/abc/history', { token: admin })).body.error.code).toBe('NOT_FOUND');
    const missing = new mongoose.Types.ObjectId().toString();
    expect((await api('GET', `/admin/packages/${missing}/history`, { token: admin })).body.error.code).toBe('NOT_FOUND');
    expect((await api('GET', `/admin/packages/${pkgId}/history`, { token: fam })).body.error.code).toBe('FORBIDDEN');
  });

  test('#66b NCT đang dùng gói: chỉ đơn đang trong hạn, khớp activeCount, sắp hết hạn trước; sai id → NOT_FOUND; chỉ Admin', async () => {
    const hoa = await Elder.findOne({ fullName: 'Bà Hoa' });
    const lan = await Elder.create({ fullName: 'Ông Lan', dob: new Date('1940-05-05'), address: '2 Lê Lợi', phone: '0912600009', familyId: famUser._id });
    const now = Date.now();
    const day = 86400e3;
    const mk = (elder, status, startOffsetDays, endOffsetDays, packageId = pkgId) =>
      Subscription.create({
        elderId: elder._id, packageId, purchasedBy: famUser._id, tier: 'BASIC', durationDays: 30, amount: 109000, status,
        startDate: new Date(now + startOffsetDays * day), endDate: new Date(now + endOffsetDays * day), consent: { termsAt: new Date(), cameraAt: new Date() },
      });
    const subs = await Promise.all([
      mk(hoa, 'ACTIVE', -5, 25), // đang dùng, hết hạn sau 25 ngày
      mk(lan, 'ACTIVE', -20, 10), // đang dùng, hết hạn sau 10 ngày → đứng đầu
      mk(hoa, 'ACTIVE', 25, 55), // cộng dồn, chưa tới ngày bắt đầu → không tính
      mk(lan, 'ACTIVE', -60, -30), // đã hết hạn → không tính
      mk(lan, 'PENDING', -1, 29), // chưa thanh toán → không tính
      mk(lan, 'ACTIVE', -1, 29, new mongoose.Types.ObjectId()), // gói khác → không tính
    ]);

    const res = await api('GET', `/admin/packages/${pkgId}/subscribers`, { token: admin });
    expect(res.status).toBe(200);
    expect(res.body.data).toEqual([
      {
        subscriptionId: subs[1].id,
        elder: { id: lan.id, fullName: 'Ông Lan', phone: '0912600009', deleted: false },
        buyer: { id: famUser.id, fullName: 'Người Thân', phone: '0912600002' },
        startDate: subs[1].startDate.toISOString(),
        endDate: subs[1].endDate.toISOString(),
        amount: 109000,
      },
      expect.objectContaining({ subscriptionId: subs[0].id, elder: expect.objectContaining({ fullName: 'Bà Hoa', phone: null }) }),
    ]);
    // Số "N NCT" ở bảng gói khớp với danh sách
    const pkg = (await api('GET', '/admin/packages', { token: admin })).body.data.find((p) => p.id === pkgId);
    expect(pkg.activeCount).toBe(2);

    // Sai id / không tồn tại → NOT_FOUND; không phải Admin → FORBIDDEN
    expect((await api('GET', '/admin/packages/abc/subscribers', { token: admin })).body.error.code).toBe('NOT_FOUND');
    const missing = new mongoose.Types.ObjectId().toString();
    expect((await api('GET', `/admin/packages/${missing}/subscribers`, { token: admin })).body.error.code).toBe('NOT_FOUND');
    expect((await api('GET', `/admin/packages/${pkgId}/subscribers`, { token: fam })).body.error.code).toBe('FORBIDDEN');

    // Dọn dữ liệu để các test sau (thống kê, thiết bị) không bị ảnh hưởng
    await Subscription.deleteMany({ _id: { $in: subs.map((s) => s._id) } });
    await Elder.deleteOne({ _id: lan._id });
  });
});

describe('FR-63 thiết bị', () => {
  test('#70 nhập vòng (mã viết hoa), trùng mã → lỗi ô code; #69 lọc theo trạng thái', async () => {
    const res = await api('POST', '/admin/wearables', { token: admin, body: { code: 'ec-0001', model: 'nRF52840 v2' } });
    expect(res.body.data).toMatchObject({ code: 'EC-0001', status: 'IN_STOCK', state: 'NEVER' });
    expect((await api('POST', '/admin/wearables', { token: admin, body: { code: 'EC-0001', model: 'x' } })).body.error.details[0].field).toBe('code');
    expect((await api('GET', '/admin/wearables?status=BROKEN', { token: admin })).body.data.total).toBe(0);
  });

  test('#70b nhập từ file: dryRun chỉ kiểm; lỗi từng dòng (mẫu mã, thiếu model, trùng trong file, đã có trong kho); dòng hợp lệ vẫn nhập', async () => {
    const items = [
      { row: 2, code: 'ec-0201', model: 'nRF52840 v2' },
      { row: 3, code: 'EC 0202', model: 'nRF52840 v2' },
      { row: 4, code: 'EC-0203', model: '' },
      { row: 5, code: 'EC-0201', model: 'nRF52840 v2' },
      { row: 6, code: 'EC-0001', model: 'nRF52840 v2' }, // đã nhập ở test #70
      { row: 7, code: 'EC-0204', model: 'nRF52840 v3' },
    ];
    const check = await api('POST', '/admin/wearables/import', { token: admin, body: { items, dryRun: true } });
    expect(check.body.data).toMatchObject({ valid: 2, invalid: 4, created: 0 });
    expect(check.body.data.items.map((r) => [r.row, r.ok])).toEqual([[2, true], [3, false], [4, false], [5, false], [6, false], [7, true]]);
    expect(check.body.data.items[3].error).toBe('Trùng mã với dòng 2 trong file');
    expect(check.body.data.items[4].error).toBe('Mã vòng đã có trong kho');
    expect((await api('GET', '/admin/wearables?q=EC-020', { token: admin })).body.data.total).toBe(0);

    const res = await api('POST', '/admin/wearables/import', { token: admin, body: { items } });
    expect(res.body.data).toMatchObject({ valid: 2, invalid: 4, created: 2 });
    expect((await api('GET', '/admin/wearables?q=EC-020', { token: admin })).body.data.items.map((w) => w.code).sort()).toEqual(['EC-0201', 'EC-0204']);
    expect((await api('POST', '/admin/wearables/import', { token: admin, body: { items: [] } })).body.error.details[0].field).toBe('items');
    expect((await api('POST', '/admin/wearables/import', { token: fam, body: { items } })).status).toBe(403);
  });

  test('#71 thu hồi vòng đang gán → IN_STOCK, gỡ NCT; hỏng → BROKEN; thu hồi vòng hỏng → lỗi; nhập lại kho', async () => {
    const elder = await Elder.findOne();
    const w = await Wearable.findOneAndUpdate({ code: 'EC-0001' }, { status: 'ASSIGNED', elderId: elder._id }, { new: true });
    expect((await api('GET', '/admin/wearables', { token: admin })).body.data.items[0].elder.fullName).toBe('Bà Hoa');
    expect((await api('PUT', `/admin/wearables/${w.id}`, { token: admin, body: { action: 'RECALL' } })).body.data).toMatchObject({ status: 'IN_STOCK', elder: null });
    expect((await api('PUT', `/admin/wearables/${w.id}`, { token: admin, body: { action: 'MARK_BROKEN', note: 'Không sạc được' } })).body.data.status).toBe('BROKEN');
    expect((await api('PUT', `/admin/wearables/${w.id}`, { token: admin, body: { action: 'RECALL' } })).body.error.code).toBe('VALIDATION_ERROR');
    expect((await api('PUT', `/admin/wearables/${w.id}`, { token: admin, body: { action: 'RESTOCK' } })).body.data.status).toBe('IN_STOCK');
  });

  test('#71 báo mất (cần lý do) → LOST, gỡ NCT; tìm thấy → kho; báo hỏng → sửa xong → kho; không còn thanh lý; #69 counts 5 trạng thái', async () => {
    const elder = await Elder.findOne();
    const w = await Wearable.findOneAndUpdate({ code: 'EC-0001' }, { status: 'ASSIGNED', elderId: elder._id }, { new: true });
    const put = (body) => api('PUT', `/admin/wearables/${w.id}`, { token: admin, body });

    // Thiếu lý do / quá dài → lỗi ô note, vòng không đổi
    expect((await put({ action: 'MARK_LOST' })).body.error.details).toEqual([{ field: 'note', message: 'Vui lòng nhập lý do' }]);
    expect((await put({ action: 'MARK_LOST', note: 'x'.repeat(501) })).body.error.details[0].field).toBe('note');
    expect((await Wearable.findById(w.id)).status).toBe('ASSIGNED');

    expect((await put({ action: 'MARK_LOST', note: '  Rơi khi đi chợ  ' })).body.data).toMatchObject({ status: 'LOST', elder: null });
    expect((await put({ action: 'RESTOCK' })).body.error.code).toBe('VALIDATION_ERROR'); // nhập lại kho chỉ cho vòng hỏng
    expect((await put({ action: 'FOUND' })).body.data.status).toBe('IN_STOCK');
    expect((await put({ action: 'MARK_BROKEN', note: 'Vỡ màn, không sạc được' })).body.data.status).toBe('BROKEN');
    expect((await put({ action: 'RETIRE', note: 'x' })).body.error.details[0].field).toBe('action'); // không còn thanh lý
    expect((await put({ action: 'RESTOCK' })).body.data.status).toBe('IN_STOCK');

    const list = (await api('GET', '/admin/wearables', { token: admin })).body.data;
    expect(Object.keys(list.counts)).toEqual(['IN_STOCK', 'ASSIGNED', 'PENDING_CHECK', 'BROKEN', 'LOST']);
    expect((await api('GET', '/admin/wearables?status=RETIRED', { token: admin })).body.error.code).toBe('VALIDATION_ERROR');

    // #71c lịch sử: từ → sang, lý do, ai làm, lúc nào (mới nhất trước)
    const detail = (await api('GET', `/admin/wearables/${w.id}`, { token: admin })).body.data;
    expect(detail.history.slice(0, 5).map((h) => [h.action, h.fromStatus, h.toStatus])).toEqual([
      ['RESTOCK', 'BROKEN', 'IN_STOCK'],
      ['MARK_BROKEN', 'IN_STOCK', 'BROKEN'],
      ['FOUND', 'LOST', 'IN_STOCK'],
      ['MARK_LOST', 'ASSIGNED', 'LOST'],
      ...detail.history.slice(4, 5).map((h) => [h.action, h.fromStatus, h.toStatus]),
    ]);
    expect(detail.history[3]).toMatchObject({ reason: 'Rơi khi đi chợ', elder: { fullName: 'Bà Hoa' }, by: { fullName: expect.any(String) }, at: expect.any(String) });
    expect((await api('GET', '/admin/wearables/abc', { token: admin })).body.error.code).toBe('NOT_FOUND');
    expect((await api('GET', `/admin/wearables/${w.id}`, { token: fam })).body.error.code).toBe('FORBIDDEN');
  });

  test('#71b sửa model: giữ mã, trạng thái và NCT; model rỗng / quá dài → lỗi ô model; sai id → NOT_FOUND; chỉ Admin', async () => {
    const elder = await Elder.findOne();
    const w = await Wearable.findOneAndUpdate({ code: 'EC-0001' }, { status: 'ASSIGNED', elderId: elder._id }, { new: true });

    // Sửa model của vòng đang gán: chỉ model đổi (đã cắt khoảng trắng), gửi kèm code cũng không đổi mã
    const res = await api('PATCH', `/admin/wearables/${w.id}`, { token: admin, body: { model: '  nRF52840 v3  ', code: 'EC-9999' } });
    expect(res.status).toBe(200);
    expect(res.body.data).toMatchObject({ id: w.id, code: 'EC-0001', model: 'nRF52840 v3', status: 'ASSIGNED', elder: { fullName: 'Bà Hoa' } });
    expect(await Wearable.findById(w.id).lean()).toMatchObject({ code: 'EC-0001', model: 'nRF52840 v3', status: 'ASSIGNED' });

    // Model không hợp lệ → VALIDATION_ERROR ở ô model, dữ liệu giữ nguyên
    for (const model of [undefined, '   ', 'x'.repeat(101), 123]) {
      const bad = await api('PATCH', `/admin/wearables/${w.id}`, { token: admin, body: { model } });
      expect(bad.status).toBe(400);
      expect(bad.body.error.details).toEqual([{ field: 'model', message: 'Model bắt buộc, tối đa 100 ký tự' }]);
    }
    expect((await Wearable.findById(w.id).lean()).model).toBe('nRF52840 v3');

    // Id sai định dạng / không tồn tại → NOT_FOUND
    expect((await api('PATCH', '/admin/wearables/abc', { token: admin, body: { model: 'v4' } })).body.error.code).toBe('NOT_FOUND');
    const missing = new mongoose.Types.ObjectId().toString();
    expect((await api('PATCH', `/admin/wearables/${missing}`, { token: admin, body: { model: 'v4' } })).body.error.code).toBe('NOT_FOUND');

    // Không phải Admin → FORBIDDEN; chưa đăng nhập → 401
    expect((await api('PATCH', `/admin/wearables/${w.id}`, { token: fam, body: { model: 'v4' } })).body.error.code).toBe('FORBIDDEN');
    expect((await api('PATCH', `/admin/wearables/${w.id}`, { body: { model: 'v4' } })).status).toBe(401);

    await Wearable.updateOne({ _id: w.id }, { status: 'IN_STOCK', $unset: { elderId: 1 } }); // trả về như trước test
  });

  test('#72 camera của mọi NCT, không có RTSP; lọc DISABLED, tìm theo tên NCT', async () => {
    const elder = await Elder.findOne();
    await Camera.create({ elderId: elder._id, name: 'Cam khách', roomLocation: 'Phòng khách', rtspUrl: 'enc', enabled: false });
    const res = (await api('GET', '/admin/cameras?state=DISABLED&q=hoa', { token: admin })).body.data;
    // Camera tạo trước khi có bước duyệt (không có trường approval) → coi như đã duyệt; kèm người thân đã thêm
    expect(res.items).toEqual([
      expect.objectContaining({ provider: 'RTSP', serial: null, name: 'Cam khách', roomLocation: 'Phòng khách', state: 'DISABLED', lastSeenAt: null, approval: 'APPROVED', rejectReason: null, elder: { id: elder.id, fullName: 'Bà Hoa' }, family: expect.objectContaining({ id: elder.familyId.toString() }) }),
    ]);
    expect(res.counts).toEqual({ PENDING: 0 });
    expect((await api('GET', '/admin/cameras?state=ONLINE', { token: admin })).body.data.total).toBe(0);
  });
});

describe('FR-65 thống kê', () => {
  beforeAll(async () => {
    const elder = await Elder.findOne();
    const now = Date.now();
    const mk = async (tier, amount, provider, hoursAgo) => {
      const sub = await Subscription.create({
        elderId: elder._id, packageId: new mongoose.Types.ObjectId(), purchasedBy: famUser._id, tier, durationDays: 30, amount,
        status: 'ACTIVE', startDate: new Date(now - 3600e3), endDate: new Date(now + 30 * 86400e3), consent: { termsAt: new Date(), cameraAt: new Date() },
      });
      await Payment.create({
        subscriptionId: sub._id, elderId: elder._id, userId: famUser._id, provider, orderId: 'O' + sub.id.slice(-12), amount,
        status: 'PAID', paidAt: new Date(now - hoursAgo * 3600e3),
      });
    };
    await mk('BASIC', 99000, 'VNPAY', 1);
    await mk('BASIC', 99000, 'MOMO', 2);
    await mk('ADVANCED', 199000, 'VNPAY', 3);
    const t0 = new Date(now - 3600e3);
    await Incident.create([
      { elderId: elder._id, source: 'SOS', status: 'CLOSED', result: 'NO_ACTION', createdAt: t0, startedAt: new Date(t0.getTime() + 60e3), closedAt: new Date(t0.getTime() + 600e3) },
      { elderId: new mongoose.Types.ObjectId(), source: 'CAMERA', status: 'CLOSED', result: 'FAMILY_HANDLED', createdAt: t0, closedAt: new Date(t0.getTime() + 120e3) },
    ]);
  });

  test('#75 AC: 3 đơn PAID trong kỳ → doanh thu = tổng 3 đơn; tách loại / cổng; sự cố, tỷ lệ, thời gian xử lý', async () => {
    const s = (await api('GET', '/admin/stats', { token: admin })).body.data;
    expect(s.revenue).toMatchObject({ total: 397000, byTier: { BASIC: 198000, ADVANCED: 199000 }, byProvider: { VNPAY: 298000, MOMO: 99000 } });
    expect(s.revenue.byDay.reduce((a, d) => a + d.amount, 0)).toBe(397000);
    expect(s.activePlans).toEqual({ BASIC: 1, ADVANCED: 1 });
    expect(s.incidents).toMatchObject({ total: 2, bySource: { SOS: 1, CAMERA: 1 }, bySourceResult: { SOS: { NO_ACTION: 1 }, CAMERA: { FAMILY_HANDLED: 1 } }, noActionRate: 0.5, familyHandledRate: 0.5 });
    expect(s.timeToStart).toEqual({ avgSec: 60, p90Sec: 60 });
    expect(s.timeToClose).toEqual({ avgSec: 360, p90Sec: 600 });
    expect(s.missions).toMatchObject({ count: 0, avgCompleteSec: null });
  });

  test('#75 kỳ không có dữ liệu → doanh thu 0; from sau to → lỗi', async () => {
    const old = (await api('GET', '/admin/stats?from=2020-01-01&to=2020-01-31', { token: admin })).body.data;
    expect(old.revenue.total).toBe(0);
    expect((await api('GET', '/admin/stats?from=2020-02-01&to=2020-01-01', { token: admin })).status).toBe(400);
  });

  test('#76 CSV có BOM, tiêu đề tiếng Việt, đủ dòng', async () => {
    const res = await api('GET', '/admin/stats/export?type=payments', { token: admin });
    expect(res.headers.get('content-type')).toContain('text/csv');
    expect(res.body.charCodeAt(0)).toBe(0xfeff);
    const lines = res.body.slice(1).split('\r\n');
    expect(lines[0]).toBe('Mã đơn,Thời điểm thanh toán,Người cao tuổi,Loại gói,Cổng,Số tiền');
    expect(lines).toHaveLength(4);
  });
});
