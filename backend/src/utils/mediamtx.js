// Gọi API điều khiển của MediaMTX (LLD §2.4): mỗi camera là một đường "cam_<id>" kéo RTSP của camera khi có người xem.
// Lỗi chỉ ghi log: MediaMTX tắt thì vẫn lưu được camera, chỉ không xem trực tiếp được (khởi động lại backend sẽ khai lại).
const env = require('../config/env');

async function call(method, path, body) {
  if (!env.MEDIAMTX_API) return;
  try {
    const res = await fetch(env.MEDIAMTX_API + path, {
      method,
      headers: body ? { 'Content-Type': 'application/json' } : {},
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!res.ok && res.status !== 404) console.error(`MediaMTX ${method} ${path} → ${res.status} ${await res.text()}`);
  } catch (err) {
    console.error(`Không gọi được MediaMTX (${path}):`, err.message);
  }
}

// Khai / cập nhật đường xem của camera. source: RTSP của camera hoặc link HLS của cloud Imou.
// sourceOnDemand: chỉ kéo hình khi có người xem (đỡ băng thông). Cloud Imou cần 10–20 giây mới có hình → chờ tối đa 30 giây.
// rtspTransport tcp: UDP hay rớt gói qua NAT / Docker và mạng gia đình.
function setPath(cameraId, source) {
  return call('POST', `/v3/config/paths/replace/cam_${cameraId}`, {
    source,
    sourceOnDemand: true,
    sourceOnDemandStartTimeout: source.startsWith('http') ? '30s' : '10s',
    rtspTransport: 'tcp',
  });
}

function removePath(cameraId) {
  return call('DELETE', `/v3/config/paths/delete/cam_${cameraId}`);
}

module.exports = { setPath, removePath };
