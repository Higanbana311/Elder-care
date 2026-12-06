// /api/v1/auth — api-spec #1–#5
const express = require('express');
const controller = require('../controllers/auth.controller');
const { requireUser, requireTotpToken } = require('../middlewares/auth');
const { validate, rules, body } = require('../middlewares/validate');
const { registerLimiter } = require('../middlewares/rateLimit');

const router = express.Router();

// #1 Đăng ký người thân
router.post(
  '/register',
  registerLimiter,
  validate([
    rules.fullName(),
    rules.dob(),
    rules.phone(),
    rules.newPassword('password'),
    body('acceptTerms', 'Bạn cần đồng ý Điều khoản sử dụng').custom((v) => v === true),
  ]),
  controller.register,
);

// #2 Đăng nhập (app hoặc CMS)
router.post(
  '/login',
  validate([
    rules.phone(),
    rules.password('password'),
    body('channel', 'channel phải là APP hoặc CMS').isIn(['APP', 'CMS']),
  ]),
  controller.login,
);

// #3, #4 TOTP của Admin — dùng mã tạm từ bước đăng nhập
router.post('/totp/setup', requireTotpToken, controller.totpSetup);
router.post('/totp/verify', requireTotpToken, validate([rules.totpCode()]), controller.totpVerify);

// #5 Đăng xuất
router.post('/logout', requireUser(), validate([rules.fcmToken().optional()]), controller.logout);

module.exports = router;
