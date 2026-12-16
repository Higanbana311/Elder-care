// Xem trực tiếp camera Imou KHÔNG qua MediaMTX (FR-41): backend chuyển tiếp playlist HLS của cloud Imou và từng đoạn video.
// Người xem chỉ cần backend đang chạy — không phải bật MediaMTX. Camera RTSP vẫn đi qua MediaMTX (trình duyệt không đọc RTSP).
//
//   GET /live/imou/cam_<id>/index.m3u8?token=  → playlist của cloud, địa chỉ từng đoạn đổi thành seg?u=…&token=…
//   GET /live/imou/cam_<id>/seg?u=&token=      → tải đoạn .ts từ máy chủ Imou rồi chuyển nguyên cho trình phát
// Token = vé xem 5 phút của #26 (header "Authorization: Bearer" hoặc ?token). Chỉ chuyển tiếp tới máy chủ của Imou (chặn SSRF).
const { Readable, pipeline } = require('stream');
const Camera = require('../models/Camera.model');
const imou = require('./imou.service');

const IMOU_HOSTS = ['.imoulife.com', '.easy4ipcloud.com']; // máy chủ HLS / đoạn video của cloud Imou
const TIMEOUT = 20000;

const urls = new Map(); // id camera → link playlist cloud (link giữ được lâu; hết hạn thì lấy lại)

function isImouUrl(u) {
  try {
    const url = new URL(u);
    return (url.protocol === 'http:' || url.protocol === 'https:') && IMOU_HOSTS.some((h) => url.hostname.endsWith(h));
  } catch {
    return false;
  }
}

// Link playlist cloud của camera (refresh = bỏ link đã nhớ). Camera không phải Imou / đã tắt → null.
async function playlistUrl(cameraId, refresh = false) {
  if (!refresh && urls.has(cameraId)) return urls.get(cameraId);
  const cam = await Camera.findById(cameraId);
  if (!cam || cam.provider !== 'IMOU' || !cam.enabled) return null;
  const url = await imou.liveUrl(cam.serial);
  if (!isImouUrl(url)) throw new Error('Link HLS của Imou không thuộc máy chủ Imou: ' + new URL(url).hostname);
  urls.set(cameraId, url);
  return url;
}

// Đổi địa chỉ đoạn video / khoá trong playlist thành đường của backend (kèm token để trình phát nào cũng đọc được)
function rewrite(text, base, token) {
  const local = (uri) => {
    const abs = new URL(uri, base).href;
    return `seg?u=${Buffer.from(abs).toString('base64url')}&token=${encodeURIComponent(token)}`;
  };
  return text
    .split('\n')
    .map((line) => {
      const l = line.trim();
      if (!l) return line;
      if (!l.startsWith('#')) return local(l);
      return line.replace(/URI="([^"]+)"/g, (_, uri) => `URI="${local(uri)}"`); // #EXT-X-KEY, #EXT-X-MAP
    })
    .join('\n');
}

// Playlist đã đổi địa chỉ. Cloud báo lỗi (link hết hạn) → lấy link mới thử lại một lần. null = camera không xem được.
async function playlist(cameraId, token) {
  let url = await playlistUrl(cameraId);
  if (!url) return null;
  let res = await fetch(url, { signal: AbortSignal.timeout(TIMEOUT) }).catch(() => null);
  if (!res?.ok) {
    url = await playlistUrl(cameraId, true);
    if (!url) return null;
    res = await fetch(url, { signal: AbortSignal.timeout(TIMEOUT) });
  }
  if (!res.ok) throw new Error(`Cloud Imou trả ${res.status} cho playlist`);
  return rewrite(await res.text(), url, token);
}

// Chuyển nội dung fetch sang res. pipeline bắt lỗi giữa chừng (mạng đứt) — luồng lỗi không ai nghe sẽ làm SẬP cả backend.
// Người xem đóng trình phát → huỷ luôn kết nối tới máy chủ nguồn.
async function relay(url, res, fallbackType) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), TIMEOUT); // chỉ giới hạn lúc chờ máy chủ trả lời, không cắt lúc đang tải
  res.on('close', () => ctrl.abort());
  let upstream;
  try {
    upstream = await fetch(url, { signal: ctrl.signal });
  } finally {
    clearTimeout(timer);
  }
  res.status(upstream.status);
  res.set('content-type', upstream.headers.get('content-type') || fallbackType);
  res.set('cache-control', 'no-cache');
  if (!upstream.body) return res.end();
  pipeline(Readable.fromWeb(upstream.body), res, (err) => {
    if (err) ctrl.abort();
  });
}

// Chuyển một đoạn video từ máy chủ Imou sang res. u = địa chỉ gốc (base64url). Không phải máy chủ Imou → 400.
async function pipeSegment(u, res) {
  let target;
  try {
    target = Buffer.from(String(u || ''), 'base64url').toString();
  } catch {
    target = '';
  }
  if (!isImouUrl(target)) return res.status(400).end();
  return relay(target, res, 'video/mp2t');
}

module.exports = { relay, playlist, pipeSegment, playlistUrl, isImouUrl, rewrite, forget: (id) => urls.delete(id) };
