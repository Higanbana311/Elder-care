// Giả dịch vụ AI báo "phát hiện ngã" ở một camera — dùng để demo / thử CMS khi chưa chạy dịch vụ ai/ (FR-30).
// Gọi #78 POST /internal/detections của backend đang chạy, kèm X-Service-Token = AI_SERVICE_TOKEN trong .env.
// Ảnh gửi là ảnh JPG 1×1 điểm ảnh; không có CLOUDINARY_URL thì media sẽ "tải lỗi" nhưng sự cố vẫn được tạo.
// Chạy: npm run fake-detection <cameraId>     (cameraId xem ở F10 / GET /elders/:id/cameras)
const env = require('../src/config/env');

// JPG trắng 1×1 nhỏ nhất (base64)
const TINY_JPG =
  '/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////wgALCAABAAEBAREA/8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPxA=';

async function main() {
  const [cameraId] = process.argv.slice(2);
  if (!cameraId) throw new Error('Thiếu cameraId. Ví dụ: npm run fake-detection 6b17805187571c4446a496fe');
  if (!env.AI_SERVICE_TOKEN) throw new Error('Thiếu AI_SERVICE_TOKEN trong .env');

  const form = new FormData();
  form.append('cameraId', cameraId);
  form.append('detectedAt', new Date().toISOString());
  form.append('confidence', '0.9');
  form.append('image', new Blob([Buffer.from(TINY_JPG, 'base64')], { type: 'image/jpeg' }), 'nga.jpg');

  const res = await fetch(`http://localhost:${env.PORT}/api/v1/internal/detections`, {
    method: 'POST',
    headers: { 'X-Service-Token': env.AI_SERVICE_TOKEN },
    body: form,
  });
  console.log(res.status, await res.text());
}

main().catch((err) => {
  console.error(err.message);
  process.exit(1);
});
