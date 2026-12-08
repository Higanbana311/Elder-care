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

// Khai / cập nhật đường xem của camera. sourceOnDemand: chỉ kéo RTSP khi có người xem (đỡ băng thông).
// rtspTransport tcp: UDP hay rớt gói qua NAT / Docker và mạng gia đình.
function setPath(cameraId, rtspUrl) {
  return call('POST', `/v3/config/paths/replace/cam_${cameraId}`, { source: rtspUrl, sourceOnDemand: true, rtspTransport: 'tcp' });
}

function removePath(cameraId) {
  return call('DELETE', `/v3/config/paths/delete/cam_${cameraId}`);
}

module.exports = { setPath, removePath };
