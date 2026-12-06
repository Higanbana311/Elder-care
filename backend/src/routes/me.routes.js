// /api/v1/me — api-spec #6–#9
const express = require('express');
const controller = require('../controllers/auth.controller');
const { requireUser } = require('../middlewares/auth');
const { validate, rules } = require('../middlewares/validate');

const router = express.Router();

// #6 Xem tài khoản của mình
router.get('/', requireUser(), controller.getMe);

// #7 Sửa hồ sơ cá nhân
router.put('/profile', requireUser(), validate([rules.fullName(), rules.dob()]), controller.updateProfile);

// #8 Đổi mật khẩu
router.put(
  '/password',
  requireUser(),
  validate([rules.password('currentPassword'), rules.newPassword('newPassword')]),
  controller.changePassword,
);

// #9 Lưu push token FCM (chỉ app)
router.put('/push-token', requireUser('FAMILY', 'RESPONDER'), validate([rules.fcmToken()]), controller.setPushToken);

module.exports = router;
