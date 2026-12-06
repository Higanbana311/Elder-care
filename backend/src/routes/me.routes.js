// /api/v1/me — api-spec #6–#9
const express = require('express');
const controller = require('../controllers/auth.controller');
const { requireUser } = require('../middlewares/auth');
const { validate, rules } = require('../middlewares/validate');

const router = express.Router();

// #6 Xem tài khoản của mình
router.get('/', /* #swagger.tags = ['Me'] */ requireUser(), controller.getMe);

// #7 Sửa hồ sơ cá nhân
router.put(
  '/profile',
  // #swagger.tags = ['Me']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { fullName: 'Nguyen Van An', dob: '1990-05-20' } } } } */
  requireUser(),
  validate([rules.fullName(), rules.dob()]),
  controller.updateProfile,
);

// #8 Đổi mật khẩu
router.put(
  '/password',
  // #swagger.tags = ['Me']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { currentPassword: 'Demo12345', newPassword: 'Matkhau456' } } } } */
  requireUser(),
  validate([rules.password('currentPassword'), rules.newPassword('newPassword')]),
  controller.changePassword,
);

// #9 Lưu push token FCM (chỉ app)
router.put(
  '/push-token',
  // #swagger.tags = ['Me']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { fcmToken: 'token-fcm-cua-may' } } } } */
  requireUser('FAMILY', 'RESPONDER'),
  validate([rules.fcmToken()]),
  controller.setPushToken,
);

module.exports = router;
