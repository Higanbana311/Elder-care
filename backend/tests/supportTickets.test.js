// Test yêu cầu hỗ trợ (API #102–#107): luồng đúng, lỗi dữ liệu, lỗi quyền, mọi lần đổi trạng thái.
const mongoose = require('mongoose');
const argon2 = require('argon2');
const jwt = require('jsonwebtoken');

// FCM giả lập: không gửi push thật
jest.mock('../src/utils/push', () => ({ send: jest.fn(async () => []) }));
// Socket.IO giả lập: ghi lại sự kiện được gửi tới phòng nào
const mockEmitted = [];
jest.mock('socket.io', () => ({
  Server: class {
    of() {
      return { use() {}, on() {}, to: (room) => ({ emit: (event, data) => mockEmitted.push({ room, event, data }) }) };
    }
  },
}));
const push = require('../src/utils/push');
const socket = require('../src/socket');
const app = require('../src/app');
const { connectDb } = require('../src/config/db');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const SupportTicket = require('../src/models/SupportTicket.model');
const Notification = require('../src/models/Notification.model');

let server;
let baseUrl;

async function api(method, path, token, body) {
  const headers = { 'Content-Type': 'application/json' };
  if (token) headers.Authorization = 'Bearer ' + token;
  const res = await fetch(baseUrl + '/api/v1' + path, { method, headers, body: body && JSON.stringify(body) });
  const json = await res.json();
  return { status: res.status, data: json.data, error: json.error };
}

// Tạo tài khoản → trả token
async function createUser(phone, role, fullName) {
  const user = await User.create({ phone, role, passwordHash: await argon2.hash('Matkhau123') });
  await Profile.create({ userId: user._id, fullName });
  const ch = role === 'FAMILY' || role === 'RESPONDER' ? 'APP' : 'CMS';
  return jwt.sign({ sub: user.id, role, tv: 0, ch }, process.env.JWT_SECRET);
}

const sample = { category: 'TECHNICAL', title: 'Vòng tay mất kết nối', content: 'Mất kết nối từ sáng nay' };

// Người thân 1 tạo một yêu cầu → id
async function newTicket() {
  return (await api('POST', '/support-tickets', family1, sample)).data.id;
}

let family1, family2, monitor1, monitor2, admin, responder;
let elderId; // người già của người thân 1

beforeAll(async () => {
  await connectDb();
  await mongoose.connection.dropDatabase();
  socket.init(null); // dùng Socket.IO giả lập ở trên
  server = app.listen(0);
  baseUrl = 'http://localhost:' + server.address().port;
  family1 = await createUser('0913600001', 'FAMILY', 'Nguyễn Thân Một');
  family2 = await createUser('0913600002', 'FAMILY', 'Nguyễn Thân Hai');
  monitor1 = await createUser('0913600003', 'MONITOR', 'Trần Theo Dõi');
  monitor2 = await createUser('0913600004', 'MONITOR', 'Lê Theo Dõi');
  admin = await createUser('0913600005', 'ADMIN', 'Quản Trị');
  responder = await createUser('0913600006', 'RESPONDER', 'Hiện Trường');
  const elder = await api('POST', '/elders', family1, { fullName: 'Bà Lan', dob: '1945-01-01', address: '3 Lý Tự Trọng' });
  elderId = elder.data.id;
});

afterAll(async () => {
  server.close();
  await mongoose.disconnect();
});

beforeEach(async () => {
  await SupportTicket.deleteMany({});
  await Notification.deleteMany({});
  push.send.mockClear();
  mockEmitted.length = 0;
});

describe('#102 tạo yêu cầu', () => {
  test('tạo đúng → 201, đủ trường, nội dung là tin đầu tiên', async () => {
    const res = await api('POST', '/support-tickets', family1, { ...sample, elderId });
    expect(res.status).toBe(201);
    expect(res.data).toEqual({
      id: expect.any(String),
      category: 'TECHNICAL',
      title: sample.title,
      status: 'NEW',
      elderName: 'Bà Lan',
      familyName: 'Nguyễn Thân Một',
      handledByName: null,
      lastMessageAt: expect.any(String),
      createdAt: expect.any(String),
      familyPhone: '0913600001',
      closedAt: null,
      messages: [{ senderName: 'Nguyễn Thân Một', senderRole: 'FAMILY', content: sample.content, at: expect.any(String) }],
    });
  });

  test('không chọn người già vẫn tạo được', async () => {
    const res = await api('POST', '/support-tickets', family1, sample);
    expect(res.status).toBe(201);
    expect(res.data.elderName).toBeNull();
  });

  test('thiếu dữ liệu → báo lỗi từng ô', async () => {
    const res = await api('POST', '/support-tickets', family1, { title: 'abc', content: '   ' });
    expect(res.status).toBe(400);
    expect(res.error.details.map((d) => d.field)).toEqual(['category', 'title', 'content']);
  });

  test('loại lạ, tiêu đề 101 ký tự, nội dung 1001 ký tự → lỗi', async () => {
    const res = await api('POST', '/support-tickets', family1, { category: 'ABC', title: 'a'.repeat(101), content: 'a'.repeat(1001) });
    expect(res.error.details.map((d) => d.field)).toEqual(['category', 'title', 'content']);
  });

  test('chọn người già của người khác → FORBIDDEN, không lưu gì', async () => {
    const res = await api('POST', '/support-tickets', family2, { ...sample, elderId });
    expect(res.error.code).toBe('FORBIDDEN');
    expect(await SupportTicket.countDocuments()).toBe(0);
  });

  test('nhân viên không tạo được; chưa đăng nhập → 401', async () => {
    expect((await api('POST', '/support-tickets', monitor1, sample)).error.code).toBe('FORBIDDEN');
    expect((await api('POST', '/support-tickets', null, sample)).status).toBe(401);
  });
});

describe('#103, #104 xem yêu cầu', () => {
  test('người thân khác không thấy và không xem được', async () => {
    const id = await newTicket();
    expect((await api('GET', '/support-tickets', family1)).data.total).toBe(1);
    expect((await api('GET', '/support-tickets', family2)).data.total).toBe(0);
    expect((await api('GET', '/support-tickets/' + id, family1)).status).toBe(200);
    expect((await api('GET', '/support-tickets/' + id, family2)).error.code).toBe('FORBIDDEN');
  });

  test('NV theo dõi thấy yêu cầu chưa ai nhận và của mình, không thấy của người khác', async () => {
    const id = await newTicket();
    await newTicket();
    await api('POST', `/support-tickets/${id}/accept`, monitor1);
    expect((await api('GET', '/support-tickets', monitor1)).data.total).toBe(2);
    expect((await api('GET', '/support-tickets', monitor2)).data.total).toBe(1);
    expect((await api('GET', '/support-tickets/' + id, monitor2)).error.code).toBe('FORBIDDEN');
  });

  test('lọc trạng thái, phân trang, tin mới nhất xếp trước', async () => {
    const first = await newTicket();
    const second = await newTicket();
    await api('POST', `/support-tickets/${first}/messages`, family1, { content: 'Nhắn thêm' });
    const all = (await api('GET', '/support-tickets', family1)).data;
    expect(all.items.map((t) => t.id)).toEqual([first, second]);
    expect(all.items[0].messages).toBeUndefined(); // danh sách không kèm tin nhắn
    const paged = (await api('GET', '/support-tickets?page=2&size=1', family1)).data;
    expect(paged).toMatchObject({ page: 2, size: 1, total: 2 });
    expect(paged.items.map((t) => t.id)).toEqual([second]);

    await api('POST', `/support-tickets/${first}/close`, family1);
    const closed = (await api('GET', '/support-tickets?status=CLOSED', family1)).data;
    expect(closed.items.map((t) => t.id)).toEqual([first]);
    expect((await api('GET', '/support-tickets?status=ABC', family1)).error.code).toBe('VALIDATION_ERROR');
  });

  test('NV theo dõi: đang xử lý → mới → đã đóng, kể cả khi sang trang; người thân vẫn theo tin mới nhất', async () => {
    await SupportTicket.deleteMany({});
    const working = await newTicket(); // cũ nhất nhưng ưu tiên cao nhất
    const oldNew = await newTicket();
    const newNew = await newTicket();
    const closed = await newTicket(); // mới nhất nhưng ưu tiên thấp nhất
    await api('POST', `/support-tickets/${working}/accept`, monitor1);
    await api('POST', `/support-tickets/${closed}/close`, family1);

    const ids = async (query, token) => (await api('GET', '/support-tickets' + query, token)).data.items.map((t) => t.id);
    expect(await ids('', monitor1)).toEqual([working, newNew, oldNew, closed]);
    expect(await ids('?page=1&size=2', monitor1)).toEqual([working, newNew]);
    expect(await ids('?page=2&size=2', monitor1)).toEqual([oldNew, closed]);
    expect(await ids('', family1)).toEqual([closed, newNew, oldNew, working]);
  });

  test('Admin và NV hiện trường bị chặn; id sai → NOT_FOUND', async () => {
    const id = await newTicket();
    expect((await api('GET', '/support-tickets', admin)).error.code).toBe('FORBIDDEN');
    expect((await api('GET', '/support-tickets', responder)).error.code).toBe('FORBIDDEN');
    expect((await api('GET', '/support-tickets/' + id, admin)).error.code).toBe('FORBIDDEN');
    expect((await api('GET', '/support-tickets/abc', family1)).error.code).toBe('NOT_FOUND');
    expect((await api('GET', '/support-tickets/' + new mongoose.Types.ObjectId(), family1)).error.code).toBe('NOT_FOUND');
  });
});

describe('#106 nhận xử lý', () => {
  test('NEW → IN_PROGRESS, ghi người nhận; bấm lại không lỗi', async () => {
    const id = await newTicket();
    const res = await api('POST', `/support-tickets/${id}/accept`, monitor1);
    expect(res.data).toMatchObject({ status: 'IN_PROGRESS', handledByName: 'Trần Theo Dõi' });
    expect((await api('POST', `/support-tickets/${id}/accept`, monitor1)).status).toBe(200);
  });

  test('hai nhân viên nhận cùng lúc → chỉ một người được, người kia TICKET_TAKEN', async () => {
    const id = await newTicket();
    const results = await Promise.all([
      api('POST', `/support-tickets/${id}/accept`, monitor1),
      api('POST', `/support-tickets/${id}/accept`, monitor2),
    ]);
    expect(results.map((r) => r.status).sort()).toEqual([200, 409]);
    expect(results.find((r) => r.status === 409).error.code).toBe('TICKET_TAKEN');
  });

  test('người thân không nhận được; yêu cầu đã đóng → TICKET_CLOSED', async () => {
    const id = await newTicket();
    expect((await api('POST', `/support-tickets/${id}/accept`, family1)).error.code).toBe('FORBIDDEN');
    await api('POST', `/support-tickets/${id}/close`, family1);
    expect((await api('POST', `/support-tickets/${id}/accept`, monitor1)).error.code).toBe('TICKET_CLOSED');
  });
});

describe('#105 nhắn tin', () => {
  test('người thân nhắn được khi chưa ai nhận, nhân viên phải nhận trước', async () => {
    const id = await newTicket();
    expect((await api('POST', `/support-tickets/${id}/messages`, family1, { content: 'Thêm thông tin' })).status).toBe(200);
    expect((await api('POST', `/support-tickets/${id}/messages`, monitor1, { content: 'Chào bạn' })).error.code).toBe('FORBIDDEN');

    await api('POST', `/support-tickets/${id}/accept`, monitor1);
    const res = await api('POST', `/support-tickets/${id}/messages`, monitor1, { content: '  Chào bạn  ' });
    expect(res.data.messages).toHaveLength(3);
    expect(res.data.messages[2]).toMatchObject({ senderName: 'Trần Theo Dõi', senderRole: 'MONITOR', content: 'Chào bạn' });
    expect(res.data.lastMessageAt).toBe(res.data.messages[2].at);
  });

  test('nội dung trống → lỗi; người thân khác, nhân viên khác → FORBIDDEN', async () => {
    const id = await newTicket();
    await api('POST', `/support-tickets/${id}/accept`, monitor1);
    const path = `/support-tickets/${id}/messages`;
    expect((await api('POST', path, family1, { content: ' ' })).error.details[0].field).toBe('content');
    expect((await api('POST', path, family2, { content: 'Xin chào' })).error.code).toBe('FORBIDDEN');
    expect((await api('POST', path, monitor2, { content: 'Xin chào' })).error.code).toBe('FORBIDDEN');
  });

  test('đã đóng thì cả hai bên không nhắn được', async () => {
    const id = await newTicket();
    await api('POST', `/support-tickets/${id}/accept`, monitor1);
    await api('POST', `/support-tickets/${id}/close`, monitor1);
    expect((await api('POST', `/support-tickets/${id}/messages`, family1, { content: 'Hỏi thêm' })).error.code).toBe('TICKET_CLOSED');
    expect((await api('POST', `/support-tickets/${id}/messages`, monitor1, { content: 'Trả lời' })).error.code).toBe('TICKET_CLOSED');
    expect((await SupportTicket.findById(id)).messages).toHaveLength(1);
  });
});

describe('#107 đóng yêu cầu', () => {
  test('nhân viên đã nhận đóng được, ghi closedAt và closedBy; đóng lần hai → TICKET_CLOSED', async () => {
    const id = await newTicket();
    await api('POST', `/support-tickets/${id}/accept`, monitor1);
    const res = await api('POST', `/support-tickets/${id}/close`, monitor1);
    expect(res.data).toMatchObject({ status: 'CLOSED', closedAt: expect.any(String) });
    const saved = await SupportTicket.findById(id);
    expect(saved.closedBy.equals(saved.handledBy)).toBe(true);
    expect((await api('POST', `/support-tickets/${id}/close`, monitor1)).error.code).toBe('TICKET_CLOSED');
  });

  test('người thân đóng được khi chưa ai nhận', async () => {
    const id = await newTicket();
    expect((await api('POST', `/support-tickets/${id}/close`, family1)).data.status).toBe('CLOSED');
  });

  test('nhân viên chưa nhận, nhân viên khác, người thân khác → FORBIDDEN', async () => {
    const id = await newTicket();
    expect((await api('POST', `/support-tickets/${id}/close`, monitor1)).error.code).toBe('FORBIDDEN');
    await api('POST', `/support-tickets/${id}/accept`, monitor1);
    expect((await api('POST', `/support-tickets/${id}/close`, monitor2)).error.code).toBe('FORBIDDEN');
    expect((await api('POST', `/support-tickets/${id}/close`, family2)).error.code).toBe('FORBIDDEN');
  });
});

describe('thông báo cho người thân', () => {
  test('nhân viên trả lời → SUPPORT_REPLIED, đóng → SUPPORT_CLOSED, đều mở đúng yêu cầu', async () => {
    await User.updateOne({ phone: '0913600001' }, { fcmTokens: ['token-nguoi-than'] });
    const id = await newTicket();
    await api('POST', `/support-tickets/${id}/accept`, monitor1);
    expect(await Notification.countDocuments()).toBe(0); // nhận xử lý thì chưa báo gì

    await api('POST', `/support-tickets/${id}/messages`, monitor1, { content: 'Chào bạn' });
    await api('POST', `/support-tickets/${id}/close`, monitor1);
    const { items } = (await api('GET', '/notifications', family1)).data; // mới nhất trước (F20)
    expect(items).toMatchObject([
      { type: 'SUPPORT_CLOSED', refId: id, content: 'Yêu cầu hỗ trợ đã được đóng.' },
      { type: 'SUPPORT_REPLIED', refId: id, content: 'Trung tâm vừa trả lời yêu cầu của bạn.' },
    ]);
    expect(push.send).toHaveBeenCalledTimes(2);
    expect(push.send.mock.calls[0][0]).toEqual(['token-nguoi-than']);
    expect(push.send.mock.calls[0][1]).toMatchObject({ type: 'SUPPORT_REPLIED', body: 'Trung tâm vừa trả lời yêu cầu của bạn.' });
  });

  test('người thân tự nhắn, tự đóng → không có thông báo', async () => {
    const id = await newTicket();
    await api('POST', `/support-tickets/${id}/messages`, family1, { content: 'Nhắn thêm' });
    await api('POST', `/support-tickets/${id}/close`, family1);
    expect(await Notification.countDocuments()).toBe(0);
    expect(push.send).not.toHaveBeenCalled();
  });

  test('thao tác bị lỗi → không báo gì', async () => {
    const id = await newTicket();
    mockEmitted.length = 0;
    await api('POST', `/support-tickets/${id}/messages`, monitor1, { content: 'Chưa nhận' });
    await api('POST', `/support-tickets/${id}/messages`, family2, { content: 'Người khác' });
    expect(await Notification.countDocuments()).toBe(0);
    expect(mockEmitted).toEqual([]);
  });
});

describe('sự kiện ticket.updated cho CMS', () => {
  test('chưa ai nhận → mọi NV theo dõi; đã nhận → chỉ người nhận', async () => {
    const id = await newTicket();
    await api('POST', `/support-tickets/${id}/messages`, family1, { content: 'Khi chưa ai nhận' });
    await api('POST', `/support-tickets/${id}/accept`, monitor1); // vừa nhận → vẫn báo mọi NV theo dõi
    await api('POST', `/support-tickets/${id}/messages`, family1, { content: 'Khi đã có người nhận' });
    await api('POST', `/support-tickets/${id}/close`, family1);

    const { handledBy } = await SupportTicket.findById(id);
    const mine = 'user:' + handledBy;
    expect(mockEmitted.map((e) => e.room)).toEqual(['monitors', 'monitors', 'monitors', mine, mine]);
    for (const e of mockEmitted) expect(e).toMatchObject({ event: 'ticket.updated', data: { ticketId: id } });
  });
});
