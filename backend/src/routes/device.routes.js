// /api/v1/device — api-spec #42–#46 (máy NCT). Trừ /pair, mọi API cần header X-Device-Key.
const express = require('express');
const controller = require('../controllers/device.controller');
const medications = require('../controllers/medications.controller');

const router = express.Router();

// #42 Máy NCT gửi mã vừa quét được từ QR (giới hạn 10 lần / IP / phút — xem app.js)
router.post(
  '/pair',
  // #swagger.tags = ['Device']
  // #swagger.security = []
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { code: 'ma-trong-qr' } } } } */
  controller.pair,
);

// #43 Thông tin cho màn hình chính máy NCT
router.get(
  '/me',
  // #swagger.tags = ['Device']
  // #swagger.security = [{ deviceKey: [] }]
  controller.me,
);

// #44 Lưu push token FCM của máy NCT
router.put(
  '/push-token',
  // #swagger.tags = ['Device']
  // #swagger.security = [{ deviceKey: [] }]
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { fcmToken: 'token-fcm-may-nct' } } } } */
  controller.setPushToken,
);

// #45 SOS (nút trên máy NCT / vòng tay) kèm vị trí GPS; cause=FALL khi vòng tay phát hiện ngã (cần Advanced)
router.post(
  '/sos',
  // #swagger.tags = ['Device']
  // #swagger.security = [{ deviceKey: [] }]
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { location: { lat: 10.7769, lng: 106.7009, accuracyM: 15, at: '2026-12-08T10:00:00Z' }, cause: 'SOS' } } } } */
  controller.sos,
);

// #46 Nhịp tim từ vòng tay (cần Advanced + vòng đã ghép); gửi bù tối đa 1200 bản ghi / 1 giờ
router.post(
  '/heart-rate',
  // #swagger.tags = ['Device']
  // #swagger.security = [{ deviceKey: [] }]
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { readings: [{ bpm: 78, spo2: 97, worn: true, battery: 85, time: '2026-12-08T10:00:00Z' }] } } } } */
  controller.heartRate,
);

// #93 NCT tự báo "Tôi ổn" — hủy sự cố đang mở của chính mình (mọi nguồn) (và nhiệm vụ đang chạy, nếu có)
router.post(
  '/incident/ok',
  // #swagger.tags = ['Device']
  // #swagger.security = [{ deviceKey: [] }]
  controller.ok,
);

// #99 Thuốc hôm nay (E05) · #100 NCT bấm "Đã uống"
router.get(
  '/medications/today',
  // #swagger.tags = ['Device']
  // #swagger.security = [{ deviceKey: [] }]
  medications.today,
);
router.post(
  '/medication-logs/:id/taken',
  // #swagger.tags = ['Device']
  // #swagger.security = [{ deviceKey: [] }]
  medications.markTaken,
);

module.exports = router;
