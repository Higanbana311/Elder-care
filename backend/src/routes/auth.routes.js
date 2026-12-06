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
  // #swagger.tags = ['Auth']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { fullName: 'Nguyen Van An', dob: '1990-05-20', phone: '0912000002', password: 'Matkhau123', acceptTerms: true } } } } */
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
  // #swagger.tags = ['Auth']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { phone: '0900000002', password: 'Demo12345', channel: 'CMS' } } } } */
  validate([
    rules.phone(),
    rules.password('password'),
    body('channel', 'channel phải là APP hoặc CMS').isIn(['APP', 'CMS']),
  ]),
  controller.login,
);

// #3, #4 TOTP của Admin — dùng mã tạm từ bước đăng nhập
// Bấm Authorize, dán tempToken (không phải token) trước khi gọi 2 API này
router.post('/totp/setup', /* #swagger.tags = ['Auth'] */ requireTotpToken, controller.totpSetup);
router.post(
  '/totp/verify',
  // #swagger.tags = ['Auth']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { code: '123456' } } } } */
  requireTotpToken,
  validate([rules.totpCode()]),
  controller.totpVerify,
);

// #5 Đăng xuất
router.post('/logout', /* #swagger.tags = ['Auth'] */ requireUser(), validate([rules.fcmToken().optional()]), controller.logout);

module.exports = router;
