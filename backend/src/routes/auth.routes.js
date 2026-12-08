// /api/v1/auth — api-spec #1–#5. Route chỉ nối đường dẫn → controller; kiểm dữ liệu / token nằm trong service.
const express = require('express');
const controller = require('../controllers/auth.controller');

const router = express.Router();

// #1 Đăng ký người thân (giới hạn 5 lần / IP / giờ — xem app.js)
router.post(
  '/register',
  // #swagger.tags = ['Auth']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { fullName: 'Nguyen Van An', dob: '1990-05-20', phone: '0912000002', password: 'Matkhau123', acceptTerms: true } } } } */
  controller.register,
);

// #2 Đăng nhập (app hoặc CMS)
router.post(
  '/login',
  // #swagger.tags = ['Auth']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { phone: '0900000002', password: 'Demo12345', channel: 'CMS' } } } } */
  controller.login,
);

// #3, #4 TOTP của Admin — dùng mã tạm từ bước đăng nhập
// Bấm Authorize, dán tempToken (không phải token) trước khi gọi 2 API này
router.post('/totp/setup', /* #swagger.tags = ['Auth'] */ controller.totpSetup);
router.post(
  '/totp/verify',
  // #swagger.tags = ['Auth']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { code: '123456' } } } } */
  controller.totpVerify,
);

// #5 Đăng xuất
router.post('/logout', /* #swagger.tags = ['Auth'] */ controller.logout);

module.exports = router;
