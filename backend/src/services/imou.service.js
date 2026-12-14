// Camera Wi-Fi Imou qua cloud của hãng (docs/PHUONG-AN-CAMERA-WIFI.md): camera ở nhà nào, Wi-Fi nào cũng được, không cần RTSP.
// Camera được gắn vào tài khoản nhà phát triển ElderCare bằng số serial (S/N trên tem) + mã thiết bị (Safety Code).
// Hình lấy qua link HLS của cloud Imou: MediaMTX kéo link này để CMS / app xem (FR-41), dịch vụ AI đọc để phát hiện ngã.
// appId / appSecret ở backend/.env (IMOU_APP_ID, IMOU_APP_SECRET, IMOU_DATACENTER), không commit.
const crypto = require('crypto');
const env = require('../config/env');
const { AppError } = require('../utils/errors');

let cachedToken = null; // { token, expiresAt }

function configured() {
  return Boolean(env.IMOU_APP_ID && env.IMOU_APP_SECRET);
}

// Chữ ký theo tài liệu Imou Open Platform: HMAC-SHA256 với khóa = sha256(appSecret)
function sign(time, nonce) {
  const key = crypto.createHash('sha256').update(env.IMOU_APP_SECRET).digest('hex');
  return crypto.createHmac('sha256', key).update(`time:${time},nonce:${nonce},appSecret:${env.IMOU_APP_SECRET}`).digest('base64');
}

// Lỗi của Imou: err.imouCode = mã lỗi của hãng
async function call(method, params = {}) {
  if (!configured()) throw Object.assign(new Error('Chưa cấu hình IMOU_APP_ID / IMOU_APP_SECRET'), { imouCode: 'CONFIG' });
  const time = Math.floor(Date.now() / 1000);
  const nonce = crypto.randomUUID();
  const res = await fetch(`https://openapi-${env.IMOU_DATACENTER}.easy4ip.com/openapi/${method}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ system: { ver: '1.0', appId: env.IMOU_APP_ID, sign: sign(time, nonce), time, nonce }, id: nonce, params }),
    signal: AbortSignal.timeout(15000),
  });
  const result = (await res.json().catch(() => ({}))).result || { code: 'HTTP' + res.status, msg: 'Phản hồi không hợp lệ' };
  if (result.code !== '0') throw Object.assign(new Error(`Imou ${method}: ${result.code} ${result.msg}`), { imouCode: result.code });
  return result.data || {};
}

// Token của tài khoản nhà phát triển, giữ đến 5 phút trước khi hết hạn
async function token() {
  if (cachedToken && cachedToken.expiresAt > Date.now()) return cachedToken.token;
  const { accessToken, expireTime } = await call('accessToken');
  cachedToken = { token: accessToken, expiresAt: Date.now() + (expireTime - 300) * 1000 };
  return accessToken;
}

async function withToken(method, params) {
  return call(method, { token: await token(), ...params });
}

// Gắn camera vào tài khoản ElderCare (F11). Đã gắn sẵn vào tài khoản này thì bỏ qua.
// Lỗi trả về theo ô của form để người nhà biết sửa chỗ nào.
async function bind(serial, code) {
  let state;
  try {
    state = await withToken('v2/device.bindstate.get', { deviceId: serial });
  } catch (err) {
    throw fieldError('serial', 'Không tìm thấy camera Imou có số serial này', err);
  }
  if (state.isBind && state.isMine) return;
  if (state.isBind) throw fieldError('serial', 'Camera đang thuộc tài khoản Imou Life khác. Hãy xóa camera trong app Imou Life rồi thử lại.');
  if (!code) throw fieldError('deviceCode', 'Nhập mã thiết bị (Safety Code) in dưới đáy camera');
  try {
    await withToken('bindDevice', { deviceId: serial, code });
  } catch (err) {
    throw fieldError('deviceCode', 'Mã thiết bị không đúng hoặc camera chưa kết nối Internet', err);
  }
}

function fieldError(field, message, cause) {
  if (cause) console.error(cause.message);
  return new AppError('VALIDATION_ERROR', { details: [{ field, message }] });
}

// Gỡ camera khỏi tài khoản ElderCare (xóa camera) để người nhà gắn lại vào Imou Life được. Lỗi chỉ ghi log.
async function unbind(serial) {
  try {
    await withToken('unBindDevice', { deviceId: serial });
  } catch (err) {
    console.error(err.message);
  }
}

// Camera có đang kết nối cloud Imou không
async function isOnline(serial) {
  const d = await withToken('deviceOnline', { deviceId: serial });
  return d.onLine === '1';
}

// Link HLS xem trực tiếp. Dùng luồng phụ (streamId 1, H.264 — luồng chính có thể là H.265, MediaMTX không đọc được)
// và link http (MediaMTX không bắt tay TLS được với máy chủ HLS của Imou).
async function liveUrl(serial) {
  let data;
  try {
    data = await withToken('bindDeviceLive', { deviceId: serial, channelId: '0', streamId: 1 });
  } catch (err) {
    if (err.imouCode !== 'LV1001') throw err; // đã tạo live trước đó → lấy lại
    data = await withToken('getLiveStreamInfo', { deviceId: serial, channelId: '0' });
  }
  const streams = data.streams || [];
  const pick =
    streams.find((s) => s.streamId === 1 && s.hls?.startsWith('http:')) ||
    streams.find((s) => s.streamId === 1) ||
    streams[0];
  if (!pick?.hls) throw new Error('Imou không trả link HLS cho ' + serial);
  return pick.hls;
}

// Lần đầu đọc link HLS, cloud Imou mất 10–15 giây để bật luồng (lâu hơn thời gian chờ 10 giây của MediaMTX).
// Gọi trước một lần để luồng sẵn sàng; lỗi bỏ qua (MediaMTX vẫn tự thử).
async function warmUp(url) {
  try {
    await (await fetch(url, { signal: AbortSignal.timeout(25000) })).text();
  } catch (err) {
    console.error('Imou HLS chưa sẵn sàng:', err.message);
  }
}

module.exports = { configured, bind, unbind, isOnline, liveUrl, warmUp };
