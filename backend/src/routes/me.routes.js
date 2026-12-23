// /api/v1/me — api-spec #6–#9. Mọi API ở đây cần đăng nhập (controller gọi authService.checkLogin).
const express = require('express');
const controller = require('../controllers/auth.controller');

const router = express.Router();

// #6 Xem tài khoản của mình
router.get('/', /* #swagger.tags = ['Me'] */ controller.getMe);

// #7 Sửa hồ sơ cá nhân
router.put(
  '/profile',
  // #swagger.tags = ['Me']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { fullName: 'Nguyen Van An', dob: '1990-05-20' } } } } */
  controller.updateProfile,
);

// #8 Đổi mật khẩu
router.put(
  '/password',
  // #swagger.tags = ['Me']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { currentPassword: 'Demo12345', newPassword: 'Matkhau456' } } } } */
  controller.changePassword,
);

// #9 Lưu push token FCM (chỉ app)
router.put(
  '/push-token',
  // #swagger.tags = ['Me']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { fcmToken: 'token-fcm-cua-may' } } } } */
  controller.setPushToken,
);

// ---------- Phần 1 ----------
// #114 Lịch sử đăng nhập của mình (?page=&size=), mới nhất trước — mọi vai trò
router.get('/login-history', /* #swagger.tags = ['Me'] */ controller.loginHistory);

// #112 Cài đặt thông báo (người thân, NV hiện trường) · #113 lưu: muted = các nhóm TẮT push
router.get('/notification-settings', /* #swagger.tags = ['Me'] */ controller.getNotificationSettings);
router.put(
  '/notification-settings',
  // #swagger.tags = ['Me']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { muted: ['DEVICE'] } } } } */
  controller.updateNotificationSettings,
);

module.exports = router;
