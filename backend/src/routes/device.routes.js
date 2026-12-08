// /api/v1/device — api-spec #42–#44 (máy NCT). Trừ /pair, mọi API cần header X-Device-Key.
const express = require('express');
const controller = require('../controllers/device.controller');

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

module.exports = router;
