// /api/v1/admin — api-spec #59–#76 (CMS Admin). Chỉ tài khoản ADMIN.
const express = require('express');
const controller = require('../controllers/admin.controller');

const router = express.Router();

// #59 Danh sách tài khoản (?role=MONITOR&q=&status=&page=&size=) — NV theo dõi có assignedCount
router.get('/users', /* #swagger.tags = ['Admin'] */ controller.listUsers);

// #73 NCT theo phân công (?assigned=false = cần phân công lại; ?assigned=true&monitorId=)
router.get('/elders', /* #swagger.tags = ['Admin'] */ controller.listElders);

// #74 Giao nhiều NCT cho một NV theo dõi
router.put(
  '/elders/assign',
  // #swagger.tags = ['Admin']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { elderIds: ['id-NCT'], monitorId: 'id-NV-theo-dõi' } } } } */
  controller.assign,
);

// #65 Chi tiết tài khoản (người thân kèm danh sách NCT)
router.get('/users/:id', /* #swagger.tags = ['Admin'] */ controller.getUser);

// #60 Tạo nhân viên → mật khẩu tạm (hiện 1 lần)
router.post(
  '/users',
  // #swagger.tags = ['Admin']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { role: 'RESPONDER', fullName: 'Trần Văn Cứu', phone: '0912345678' } } } } */
  controller.createUser,
);

// #61 Sửa họ tên nhân viên
router.put(
  '/users/:id',
  // #swagger.tags = ['Admin']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { fullName: 'Trần Văn Cứu' } } } } */
  controller.updateUser,
);

// #62 Khóa (mọi phiên hết hiệu lực)
router.post(
  '/users/:id/lock',
  // #swagger.tags = ['Admin']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { reason: 'Nghỉ việc' } } } } */
  controller.lock,
);

// #63 Mở khóa
router.post('/users/:id/unlock', /* #swagger.tags = ['Admin'] */ controller.unlock);

// #64 Đặt lại mật khẩu → mật khẩu tạm
router.post('/users/:id/reset-password', /* #swagger.tags = ['Admin'] */ controller.resetPassword);

// #66 Gói dịch vụ (cả ngừng bán) · #67 tạo · #68 sửa (không đổi loại)
router.get('/packages', /* #swagger.tags = ['Admin'] */ controller.listPackages);
router.post(
  '/packages',
  // #swagger.tags = ['Admin']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { name: 'Basic 1 tháng', tier: 'BASIC', durationDays: 30, price: 99000, description: 'Camera + SOS', active: true } } } } */
  controller.createPackage,
);
router.put(
  '/packages/:id',
  // #swagger.tags = ['Admin']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { name: 'Basic 1 tháng', durationDays: 30, price: 109000, active: true } } } } */
  controller.updatePackage,
);
// #68b Lịch sử tạo / sửa một gói (ai sửa, lúc nào, trường nào cũ → mới), mới nhất trước
router.get('/packages/:id/history', /* #swagger.tags = ['Admin'] */ controller.packageHistory);
// #66b NCT đang dùng gói (bấm "N NCT" ở C11), sắp hết hạn trước
router.get('/packages/:id/subscribers', /* #swagger.tags = ['Admin'] */ controller.packageSubscribers);

// #69 Kho vòng tay (?status=IN_STOCK|ASSIGNED|BROKEN&q=) · #70 nhập vòng · #71 hỏng / thu hồi / nhập lại kho
router.get('/wearables', /* #swagger.tags = ['Admin'] */ controller.listWearables);
router.post(
  '/wearables',
  // #swagger.tags = ['Admin']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { code: 'EC-0001', model: 'nRF52840-MAX30102-MPU6050 v2' } } } } */
  controller.createWearable,
);
router.put(
  '/wearables/:id',
  // #swagger.tags = ['Admin']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { action: 'MARK_BROKEN' } } } } */
  controller.updateWearable,
);
// #71b Sửa model vòng (mã vòng không đổi được)
router.patch(
  '/wearables/:id',
  // #swagger.tags = ['Admin']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { model: 'nRF52840-MAX30102-MPU6050 v3' } } } } */
  controller.updateWearableModel,
);

// #72 Camera của mọi NCT — chỉ xem (?q=&state=ONLINE|OFFLINE|DISABLED)
router.get('/cameras', /* #swagger.tags = ['Admin'] */ controller.listCameras);

// #75 Thống kê (?from=&to=, mặc định 30 ngày) · #76 xuất CSV (&type=payments|incidents|missions)
router.get('/stats', /* #swagger.tags = ['Admin'] */ controller.stats);
router.get('/stats/export', /* #swagger.tags = ['Admin'] */ controller.exportStats);

module.exports = router;
