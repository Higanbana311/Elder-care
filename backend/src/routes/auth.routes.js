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

// #5 Đăng xuất
router.post('/logout', /* #swagger.tags = ['Auth'] */ controller.logout);

// #108 Quên mật khẩu: tạo yêu cầu chờ Admin cấp mật khẩu tạm (luôn 204; giới hạn 5 lần / IP / giờ — xem app.js)
router.post(
  '/forgot-password',
  // #swagger.tags = ['Auth']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { phone: '0900000004' } } } } */
  controller.forgotPassword,
);

module.exports = router;
