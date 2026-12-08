// /api/v1/elders — api-spec #10–#17 (hồ sơ NCT, gắn máy NCT). Mọi API cần đăng nhập.
const express = require('express');
const controller = require('../controllers/elders.controller');

const router = express.Router();

// #10 Danh sách NCT của người thân
router.get('/', /* #swagger.tags = ['Elders'] */ controller.list);

// #11 Thêm NCT
router.post(
  '/',
  // #swagger.tags = ['Elders']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { fullName: 'Nguyễn Thị Hoa', dob: '1948-03-15', gender: 'FEMALE', address: '12 Lê Lợi, Quận 1, TP.HCM', phone: '0912000009', note: 'Hay quên, đi lại chậm' } } } } */
  controller.create,
);

// #12 Xem một NCT (người thân hoặc NV theo dõi được giao)
router.get('/:id', /* #swagger.tags = ['Elders'] */ controller.get);

// #13 Sửa NCT (gửi đủ các trường như #11)
router.put(
  '/:id',
  // #swagger.tags = ['Elders']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { fullName: 'Nguyễn Thị Hoa', dob: '1948-03-15', gender: 'FEMALE', address: '12 Lê Lợi, Quận 1, TP.HCM', phone: '0912000009', note: 'Hay quên, đi lại chậm' } } } } */
  controller.update,
);

// #14 Xóa NCT (xóa mềm)
router.delete('/:id', /* #swagger.tags = ['Elders'] */ controller.remove);

// #15 Tạo mã QR gắn máy NCT
router.post('/:id/pair-code', /* #swagger.tags = ['Elders'] */ controller.createPairCode);

// #16 Máy NCT đã quét QR chưa (?since=<thời điểm tạo mã>)
router.get('/:id/pair-status', /* #swagger.tags = ['Elders'] */ controller.pairStatus);

// #17 Gỡ máy NCT
router.delete('/:id/device', /* #swagger.tags = ['Elders'] */ controller.unpairDevice);

module.exports = router;
