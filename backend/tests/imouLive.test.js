// Xem camera Imou thẳng qua backend, không cần MediaMTX (FR-41, imouLive.service): cloud Imou được giả lập.
jest.mock('../src/services/imou.service', () => ({
  configured: () => true,
  isOnline: jest.fn(async () => true),
  liveUrl: jest.fn(async () => 'http://cmgw-sg.easy4ipcloud.com:8888/iot/LCO/x/0/1/live.m3u8'),
  warmUp: jest.fn(async () => {}),
  bind: jest.fn(async () => {}),
  unbind: jest.fn(async () => {}),
}));
const mongoose = require('mongoose');
const argon2 = require('argon2');
const jwt = require('jsonwebtoken');
const app = require('../src/app');
const env = require('../src/config/env');
const { connectDb } = require('../src/config/db');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const Camera = require('../src/models/Camera.model');
const imou = require('../src/services/imou.service');
const imouLive = require('../src/services/imouLive.service');

const PLAYLIST = [
  '#EXTM3U',
  '#EXT-X-TARGETDURATION:2',
  '#EXTINF:2.000,',
  'http://mes502-online-sg4.imoulife.com:7084/trunkedts/live/SN_0_1_seg_0.ts?uid=abc==',
  '#EXTINF:2.000,',
  'seg_1.ts',
].join('\n');

// Giả lập cloud Imou; mọi địa chỉ khác (gọi tới server thử) đi fetch thật
const realFetch = global.fetch;
let cloudDown = 0; // số lần tới playlist trả 404 (link hết hạn)
global.fetch = jest.fn(async (url, opts) => {
  const u = String(url);
  if (u.startsWith('http://cmgw-sg.easy4ipcloud.com')) {
    if (cloudDown > 0) {
      cloudDown -= 1;
      return new Response('gone', { status: 404 });
    }
    return new Response(PLAYLIST, { headers: { 'content-type': 'application/vnd.apple.mpegurl' } });
  }
  if (u.includes('broken.imoulife.com')) {
    // máy chủ Imou gửi được một ít rồi đứt (mạng 4G chập chờn)
    const body = new ReadableStream({
      start(c) {
        c.enqueue(new TextEncoder().encode('TS'));
        setTimeout(() => c.error(new Error('ECONNRESET giả')), 50);
      },
    });
    return new Response(body, { headers: { 'content-type': 'video/mp2t' } });
  }
  if (u.includes('.imoulife.com') || u.includes('.easy4ipcloud.com')) return new Response('TSDATA', { headers: { 'content-type': 'video/mp2t' } });
  return realFetch(url, opts);
});

let server;
let baseUrl;
let family;
let other;
let camId;

async function api(method, path, { token, body } = {}) {
  const headers = {};
  if (token) headers.Authorization = 'Bearer ' + token;
  if (body) headers['Content-Type'] = 'application/json';
  const res = await fetch(baseUrl + '/api/v1' + path, { method, headers, body: body ? JSON.stringify(body) : undefined });
  const text = await res.text();
  return { status: res.status, body: text ? JSON.parse(text) : null };
}
const live = (path, headers = {}) => fetch(baseUrl + path, { headers });

async function login(phone) {
  const user = await User.create({ phone, role: 'FAMILY', passwordHash: await argon2.hash('Matkhau123') });
  await Profile.create({ userId: user._id, fullName: 'Người thân' });
  return (await api('POST', '/auth/login', { body: { phone, password: 'Matkhau123', channel: 'APP' } })).body.data.token;
}

beforeAll(async () => {
  await connectDb();
  await mongoose.connection.dropDatabase();
  await User.syncIndexes();
  server = app.listen(0);
  baseUrl = 'http://localhost:' + server.address().port;
  family = await login('0912400001');
  other = await login('0912400002');
  const elderId = (await api('POST', '/elders', { token: family, body: { fullName: 'Bà Năm', dob: '1944-02-02', address: '1 Lê Lợi' } })).body.data.id;
  camId = (await Camera.create({ elderId, provider: 'IMOU', serial: 'B5EC4CJPBV71C56', name: 'Cam phòng', roomLocation: 'Phòng ngủ', enabled: true, status: 'ONLINE' })).id;
});

afterAll(async () => {
  server.close();
  await mongoose.disconnect();
  global.fetch = realFetch;
});

test('camera Imou: vé xem trỏ /live/imou/..., không cần MediaMTX; người thân khác bị chặn; camera offline trên cloud → LIVE_NOT_AVAILABLE', async () => {
  const saved = env.MEDIAMTX_HLS;
  env.MEDIAMTX_HLS = null; // MediaMTX không chạy / không cấu hình
  try {
    const res = await api('POST', `/cameras/${camId}/live`, { token: family });
    expect(res.status).toBe(201);
    expect(res.body.data.hlsUrl).toContain(`/live/imou/cam_${camId}/index.m3u8?token=${res.body.data.token}`);
    expect(imou.warmUp).toHaveBeenCalled();
    expect((await api('POST', `/cameras/${camId}/live`, { token: other })).status).toBe(403);
    imou.isOnline.mockResolvedValueOnce(false);
    expect((await api('POST', `/cameras/${camId}/live`, { token: family })).body.error.code).toBe('LIVE_NOT_AVAILABLE');
    expect((await Camera.findById(camId)).status).toBe('OFFLINE');
  } finally {
    env.MEDIAMTX_HLS = saved;
  }
});

test('playlist: cần vé đúng camera; đoạn video đổi thành seg?u=…&token= (kể cả địa chỉ tương đối)', async () => {
  const token = (await api('POST', `/cameras/${camId}/live`, { token: family })).body.data.token;
  expect((await live(`/live/imou/cam_${camId}/index.m3u8`)).status).toBe(401);
  const wrong = jwt.sign({ purpose: 'live', cam: new mongoose.Types.ObjectId().toString() }, process.env.JWT_SECRET, { expiresIn: 60 });
  expect((await live(`/live/imou/cam_${camId}/index.m3u8?token=${wrong}`)).status).toBe(401);
  expect((await live(`/live/imou/cam_${camId}/index.m3u8?token=${family}`)).status).toBe(401); // token đăng nhập không phải vé xem

  const res = await live(`/live/imou/cam_${camId}/index.m3u8`, { Authorization: 'Bearer ' + token });
  expect(res.status).toBe(200);
  expect(res.headers.get('content-type')).toContain('mpegurl');
  const lines = (await res.text()).split('\n').filter((l) => l && !l.startsWith('#'));
  expect(lines).toHaveLength(2);
  const urls = lines.map((l) => Buffer.from(new URL(l, 'http://x/').searchParams.get('u'), 'base64url').toString());
  expect(urls).toEqual([
    'http://mes502-online-sg4.imoulife.com:7084/trunkedts/live/SN_0_1_seg_0.ts?uid=abc==',
    'http://cmgw-sg.easy4ipcloud.com:8888/iot/LCO/x/0/1/seg_1.ts',
  ]);
  for (const l of lines) expect(new URL(l, 'http://x/').searchParams.get('token')).toBe(token);

  // đoạn video: chuyển nguyên nội dung từ máy chủ Imou
  const seg = await live(`/live/imou/cam_${camId}/${lines[0]}`);
  expect(seg.status).toBe(200);
  expect(await seg.text()).toBe('TSDATA');
});

test('đoạn video: chỉ chuyển tới máy chủ Imou (chặn địa chỉ khác); thiếu vé → 401', async () => {
  const token = (await api('POST', `/cameras/${camId}/live`, { token: family })).body.data.token;
  const evil = Buffer.from('http://169.254.169.254/latest/meta-data').toString('base64url');
  expect((await live(`/live/imou/cam_${camId}/seg?u=${evil}&token=${token}`)).status).toBe(400);
  expect((await live(`/live/imou/cam_${camId}/seg?u=@@@&token=${token}`)).status).toBe(400);
  const ok = Buffer.from('http://a.imoulife.com/x.ts').toString('base64url');
  expect((await live(`/live/imou/cam_${camId}/seg?u=${ok}`)).status).toBe(401);
  expect(imouLive.isImouUrl('http://evilimoulife.com/x')).toBe(false);
  expect(imouLive.isImouUrl('file:///etc/passwd')).toBe(false);
});

test('link cloud hết hạn → backend lấy link mới và thử lại một lần; camera RTSP không đi đường này', async () => {
  const token = (await api('POST', `/cameras/${camId}/live`, { token: family })).body.data.token;
  const calls = imou.liveUrl.mock.calls.length;
  cloudDown = 1;
  const res = await live(`/live/imou/cam_${camId}/index.m3u8?token=${token}`);
  expect(res.status).toBe(200);
  expect(imou.liveUrl.mock.calls.length).toBe(calls + 1);

  await Camera.updateOne({ _id: camId }, { provider: 'RTSP' });
  imouLive.forget(camId);
  expect((await live(`/live/imou/cam_${camId}/index.m3u8?token=${token}`)).status).toBe(404);
  await Camera.updateOne({ _id: camId }, { provider: 'IMOU' });
});

test('đoạn video bị đứt giữa chừng → backend KHÔNG sập, vẫn trả lời yêu cầu sau', async () => {
  const token = (await api('POST', `/cameras/${camId}/live`, { token: family })).body.data.token;
  const u = Buffer.from('http://broken.imoulife.com/x.ts').toString('base64url');
  await live(`/live/imou/cam_${camId}/seg?u=${u}&token=${token}`).then((r) => r.text()).catch(() => null);
  await new Promise((r) => setTimeout(r, 200));
  const res = await live(`/live/imou/cam_${camId}/index.m3u8?token=${token}`);
  expect(res.status).toBe(200);
});
