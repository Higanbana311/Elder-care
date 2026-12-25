// Test đánh giá sau sự cố: #121, #122 (người thân), #123 (NV hiện trường), #124 (Admin), thông báo REVIEW_RECEIVED.
const mongoose = require('mongoose');
const jwt = require('jsonwebtoken');

jest.mock('../src/utils/push', () => ({ send: jest.fn(async () => []) }));
const push = require('../src/utils/push');
const app = require('../src/app');
const { connectDb } = require('../src/config/db');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const Elder = require('../src/models/Elder.model');
const Incident = require('../src/models/Incident.model');
const RescueMission = require('../src/models/RescueMission.model');
const Notification = require('../src/models/Notification.model');
const Review = require('../src/models/Review.model');

let server;
let baseUrl;

async function api(method, path, { token, body } = {}) {
  const headers = { 'Content-Type': 'application/json' };
  if (token) headers.Authorization = 'Bearer ' + token;
  const res = await fetch(baseUrl + '/api/v1' + path, { method, headers, body: body && JSON.stringify(body) });
  return { status: res.status, body: await res.json() };
}

async function createUser(phone, role, fullName) {
  const user = await User.create({ phone, role, passwordHash: 'khong-dung-den' });
  await Profile.create({ userId: user._id, fullName });
  return user;
}
const tokenOf = (user, ch) => jwt.sign({ sub: user.id, role: user.role, tv: 0, ch }, process.env.JWT_SECRET);

let family, responder1, responder2, monitor, elder;
let famToken, otherToken, res1Token, res2Token, monToken, adminToken;

// Tạo thẳng trong database một sự cố đã cứu hộ xong + nhiệm vụ COMPLETED của nhân viên
async function rescuedIncident(responder) {
  const now = new Date();
  const incident = await Incident.create({ elderId: elder._id, source: 'SOS', status: 'CLOSED', result: 'RESCUED', closedAt: now });
  const mission = await RescueMission.create({
    incidentId: incident._id, elderId: elder._id, responderId: responder._id, assignedBy: monitor._id, status: 'COMPLETED', assignedAt: now, completedAt: now,
  });
  return { id: incident.id, missionId: mission.id };
}

const sendReview = (id, body, token = famToken) => api('POST', `/incidents/${id}/review`, { token, body });

beforeAll(async () => {
  await connectDb();
  await mongoose.connection.dropDatabase();
  await Promise.all([User, Incident, RescueMission, Review].map((m) => m.syncIndexes()));
  server = app.listen(0);
  baseUrl = 'http://localhost:' + server.address().port;
  family = await createUser('0912600001', 'FAMILY', 'Người Thân Một');
  const other = await createUser('0912600002', 'FAMILY', 'Người Thân Hai');
  responder1 = await createUser('0912600003', 'RESPONDER', 'Hiện trường Một');
  responder2 = await createUser('0912600004', 'RESPONDER', 'Hiện trường Hai');
  monitor = await createUser('0912600005', 'MONITOR', 'Nhân viên An');
  const admin = await createUser('0912600006', 'ADMIN', 'Quản Trị');
  [famToken, otherToken, res1Token, res2Token] = [family, other, responder1, responder2].map((u) => tokenOf(u, 'APP'));
  [monToken, adminToken] = [monitor, admin].map((u) => tokenOf(u, 'CMS'));
  elder = await Elder.create({ familyId: family._id, fullName: 'Bà Mai', dob: new Date('1945-01-01'), address: '7 Pasteur' });
});

beforeEach(async () => {
  await Promise.all([Incident, RescueMission, Review, Notification].map((m) => m.deleteMany({})));
  push.send.mockClear();
});

afterAll(async () => {
  server.close();
  await mongoose.disconnect();
});

test('#121 đúng → 201, backend tự lấy nhiệm vụ và nhân viên; #122 trước là null, sau trả đánh giá', async () => {
  const incident = await rescuedIncident(responder1);
  const before = await api('GET', `/incidents/${incident.id}/review`, { token: famToken });
  expect(before.status).toBe(200);
  expect(before.body.data).toBeNull();

  // Cố gửi kèm responderId của người khác → backend bỏ qua
  const res = await sendReview(incident.id, { rating: 5, comment: '  Đến nhanh  ', responderId: responder2.id });
  expect(res.status).toBe(201);
  expect(res.body.data).toEqual({
    id: expect.any(String), incidentId: incident.id, rating: 5, comment: 'Đến nhanh',
    elderName: 'Bà Mai', responderName: 'Hiện trường Một', createdAt: expect.any(String),
  });
  const saved = await Review.findOne({ incidentId: incident.id });
  expect(saved.missionId.toString()).toBe(incident.missionId);
  expect(saved.responderId.toString()).toBe(responder1.id);
  expect(saved.familyId.toString()).toBe(family.id);
  expect(saved.elderId.toString()).toBe(elder.id);
  expect((await api('GET', `/incidents/${incident.id}/review`, { token: famToken })).body.data).toEqual(res.body.data);
});

test('#121 nhiệm vụ đầu bị hủy, người thứ hai hoàn tất → chấm người đã hoàn tất', async () => {
  const incident = await rescuedIncident(responder2);
  await RescueMission.create({ incidentId: incident.id, elderId: elder._id, responderId: responder1._id, assignedBy: monitor._id, status: 'CANCELLED', assignedAt: new Date(0) });
  expect((await sendReview(incident.id, { rating: 4 })).body.data.responderName).toBe('Hiện trường Hai');
});

test('REVIEW_RECEIVED: lưu thông báo cho đúng nhân viên và gửi push, không có tên người thân', async () => {
  await User.updateOne({ _id: responder1._id }, { fcmTokens: ['token-1'] });
  const incident = await rescuedIncident(responder1);
  const review = (await sendReview(incident.id, { rating: 5 })).body.data;
  const list = await Notification.find({});
  expect(list).toHaveLength(1);
  expect(list[0].userId.toString()).toBe(responder1.id);
  expect(list[0].type).toBe('REVIEW_RECEIVED');
  expect(list[0].refId.toString()).toBe(review.id);
  expect(list[0].content).toBe('Bạn vừa nhận được một đánh giá mới.');
  expect(push.send.mock.calls[0][0]).toEqual(['token-1']);
  expect(push.send.mock.calls[0][1].type).toBe('REVIEW_RECEIVED');
});

test('#121 sự cố chưa đóng, hoặc đóng nhưng không phải cứu hộ → REVIEW_NOT_ALLOWED', async () => {
  const states = [
    { status: 'NEW' },
    { status: 'IN_PROGRESS' },
    ...['NO_ACTION', 'EXTERNAL', 'FAMILY_HANDLED', 'ELDER_OK'].map((result) => ({ status: 'CLOSED', result })),
  ];
  for (const state of states) {
    const incident = await Incident.create({ elderId: elder._id, source: 'SOS', ...state });
    const res = await sendReview(incident.id, { rating: 5 });
    expect(res.status).toBe(409);
    expect(res.body.error.code).toBe('REVIEW_NOT_ALLOWED');
    await Incident.deleteMany({}); // mỗi người già chỉ có 1 sự cố đang mở
  }
  expect(await Review.countDocuments()).toBe(0);
  expect(await Notification.countDocuments()).toBe(0);
});

test('#121, #122 người thân khác, nhân viên → 403; sự cố không có → 404; chưa đăng nhập → 401', async () => {
  const incident = await rescuedIncident(responder1);
  for (const token of [otherToken, res1Token, monToken, adminToken]) {
    expect((await sendReview(incident.id, { rating: 5 }, token)).status).toBe(403);
    expect((await api('GET', `/incidents/${incident.id}/review`, { token })).status).toBe(403);
  }
  expect((await sendReview(new mongoose.Types.ObjectId(), { rating: 5 })).status).toBe(404);
  expect((await sendReview(incident.id, { rating: 5 }, null)).status).toBe(401);
  expect(await Review.countDocuments()).toBe(0);
});

test('#121 đánh giá lần hai → REVIEW_EXISTS, giữ bản đầu; hai lần gửi cùng lúc chỉ một được', async () => {
  const first = await rescuedIncident(responder1);
  await sendReview(first.id, { rating: 5 });
  const again = await sendReview(first.id, { rating: 1 });
  expect(again.status).toBe(409);
  expect(again.body.error.code).toBe('REVIEW_EXISTS');
  expect((await Review.findOne({ incidentId: first.id })).rating).toBe(5);

  const second = await rescuedIncident(responder1);
  const both = await Promise.all([sendReview(second.id, { rating: 4 }), sendReview(second.id, { rating: 4 })]);
  expect(both.map((r) => r.status).sort()).toEqual([201, 409]);
  expect(await Notification.countDocuments()).toBe(2); // mỗi sự cố chỉ 1 thông báo
});

test('#121 số sao sai hoặc nhận xét quá 500 ký tự → VALIDATION_ERROR đúng ô', async () => {
  const incident = await rescuedIncident(responder1);
  for (const rating of [undefined, null, 0, 6, 4.5, '5']) {
    const res = await sendReview(incident.id, { rating });
    expect(res.status).toBe(400);
    expect(res.body.error.details[0].field).toBe('rating');
  }
  const long = await sendReview(incident.id, { rating: 5, comment: 'a'.repeat(501) });
  expect(long.body.error.details[0].field).toBe('comment');
  expect((await sendReview(incident.id, { rating: 5, comment: 'a'.repeat(500) })).status).toBe(201);
});

test('#123 đánh giá của mình: trung bình 1 số lẻ trên mọi trang, mới nhất trước, không có tên người thân', async () => {
  expect((await api('GET', '/responder/reviews', { token: res1Token })).body.data).toEqual({ items: [], page: 1, size: 20, total: 0, average: null });
  for (const rating of [5, 4, 4]) await sendReview((await rescuedIncident(responder1)).id, { rating });
  await sendReview((await rescuedIncident(responder2)).id, { rating: 1 });

  const res = await api('GET', '/responder/reviews?size=2', { token: res1Token });
  expect(res.body.data).toMatchObject({ page: 1, size: 2, total: 3, average: 4.3 }); // 13 / 3 = 4,33
  expect(res.body.data.items.map((r) => r.rating)).toEqual([4, 4]);
  expect(JSON.stringify(res.body)).not.toContain('Người Thân');
  expect(JSON.stringify(res.body)).not.toContain(family.id);
  expect((await api('GET', '/responder/reviews', { token: res2Token })).body.data.average).toBe(1);
  expect((await api('GET', '/responder/reviews', { token: famToken })).status).toBe(403);
});

test('#124 Admin: lọc nhân viên, số sao, ngày; summary không đổi theo số sao', async () => {
  for (const rating of [5, 4]) await sendReview((await rescuedIncident(responder1)).id, { rating });
  const old = (await sendReview((await rescuedIncident(responder2)).id, { rating: 2 })).body.data;
  await Review.collection.updateOne({ _id: new mongoose.Types.ObjectId(old.id) }, { $set: { createdAt: new Date('2026-01-10T03:00:00Z') } });
  const get = async (q = '') => (await api('GET', '/admin/reviews' + q, { token: adminToken })).body.data;
  const one = { responderId: responder1.id, responderName: 'Hiện trường Một', average: 4.5, count: 2 };
  const two = { responderId: responder2.id, responderName: 'Hiện trường Hai', average: 2, count: 1 };

  const all = await get();
  expect(all).toMatchObject({ page: 1, size: 20, total: 3 });
  expect(all.items.map((r) => r.rating)).toEqual([4, 5, 2]);
  expect(all.summary).toEqual([one, two]);

  const byStar = await get('?rating=5');
  expect(byStar.items.map((r) => r.rating)).toEqual([5]);
  expect(byStar.summary).toEqual([one, two]);

  const byResponder = await get('?responderId=' + responder1.id);
  expect(byResponder.total).toBe(2);
  expect(byResponder.summary).toEqual([one]);

  const byDate = await get('?from=2026-01-01T00:00:00Z&to=2026-01-31T00:00:00Z');
  expect(byDate.items.map((r) => r.id)).toEqual([old.id]);
  expect(byDate.summary).toEqual([two]);
});

test('#124 bộ lọc sai → 400; không phải Admin → 403', async () => {
  for (const q of ['rating=6', 'rating=abc', 'responderId=abc', 'from=abc', 'to=abc']) {
    const res = await api('GET', '/admin/reviews?' + q, { token: adminToken });
    expect(res.status).toBe(400);
    expect(res.body.error.details[0].field).toBe(q.split('=')[0]);
  }
  for (const token of [famToken, res1Token, monToken]) expect((await api('GET', '/admin/reviews', { token })).status).toBe(403);
});
