// /api/v1/admin — api-spec #59–#76, #116, #118–#120 (CMS Admin). Chỉ tài khoản ADMIN.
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

// #65 Chi tiết tài khoản (người thân kèm NCT đang quản lý, gói dịch vụ, thiết bị: máy NCT, vòng tay, camera)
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

// #116 Giao dịch (?q=mã đơn / SĐT / tên người mua&status=&provider=&from=&to=&page=&size=), kèm paidTotal
router.get('/payments', /* #swagger.tags = ['Admin'] */ controller.listPayments);

// #118 Mã giảm giá · #119 tạo · #120 sửa (không đổi chữ của mã)
router.get('/vouchers', /* #swagger.tags = ['Admin'] */ controller.listVouchers);
router.post(
  '/vouchers',
  // #swagger.tags = ['Admin']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { code: 'GIAM10', description: 'Giảm 10% dịp Tết', type: 'PERCENT', value: 10, minAmount: 0, startDate: '2026-12-01T00:00:00.000Z', endDate: '2027-01-31T00:00:00.000Z', usageLimit: 100, active: true } } } } */
  controller.createVoucher,
);
router.put(
  '/vouchers/:id',
  // #swagger.tags = ['Admin']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { description: 'Giảm 10% dịp Tết', type: 'PERCENT', value: 10, minAmount: 0, startDate: '2026-12-01T00:00:00.000Z', endDate: '2027-01-31T00:00:00.000Z', usageLimit: 100, active: true } } } } */
  controller.updateVoucher,
);

// #69 Kho vòng tay (?status=IN_STOCK|ASSIGNED|PENDING_CHECK|BROKEN|LOST&q=) · #70 nhập vòng
// #71 báo hỏng / báo mất / thu hồi / sửa xong / tìm thấy (vòng "Chờ kiểm tra" không đổi ở đây — nhân viên cập nhật)
// · #71c chi tiết + lịch sử trạng thái
router.get('/wearables', /* #swagger.tags = ['Admin'] */ controller.listWearables);
router.post(
  '/wearables',
  // #swagger.tags = ['Admin']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { code: 'EC-0001', model: 'nRF52840-MAX30102-MPU6050 v2' } } } } */
  controller.createWearable,
);
// #70b Nhập nhiều vòng từ file Excel (dryRun: true = chỉ kiểm tra, không lưu)
router.post(
  '/wearables/import',
  // #swagger.tags = ['Admin']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { dryRun: true, items: [{ row: 2, code: 'EC-0101', model: 'nRF52840-MAX30102-MPU6050 v2' }] } } } } */
  controller.importWearables,
);
router.put(
  '/wearables/:id',
  // #swagger.tags = ['Admin']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { action: 'MARK_LOST', note: 'Người thân báo rơi mất khi đi chợ 12/12' } } } } */
  controller.updateWearable,
);
router.get('/wearables/:id', /* #swagger.tags = ['Admin'] */ controller.wearableDetail);

// Vòng tay đang dùng (Thiết bị → Vòng tay → Đang dùng): mọi NCT có vòng, trạng thái đeo, tháo quá 12 giờ, NV phụ trách
router.get('/not-worn', /* #swagger.tags = ['Admin'] */ controller.listNotWorn);
// Biểu đồ nhịp tim 24 giờ (Thiết bị → Vòng tay → Đang dùng — chủ dự án cho Admin xem, ngoại lệ NFR-16)
router.get('/not-worn/:elderId/heart-rate', /* #swagger.tags = ['Admin'] */ controller.notWornHeartRate);

// Báo nhân viên trực (NV theo dõi được phân công cho NCT) về vòng đang "Chờ kiểm tra"; không báo lại khi chưa xử lý xong
router.post('/wearables/:id/report', /* #swagger.tags = ['Admin'] */ controller.reportWearable);
// Các lần đã báo nhân viên của một vòng (?wearableId=)
router.get('/wearable-reports', /* #swagger.tags = ['Admin'] */ controller.listWearableReports);

// #71b Sửa model vòng (mã vòng không đổi được)
router.patch(
  '/wearables/:id',
  // #swagger.tags = ['Admin']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { model: 'nRF52840-MAX30102-MPU6050 v3' } } } } */
  controller.updateWearableModel,
);

// #72 Camera của mọi NCT — chỉ xem (?q=&state=ONLINE|OFFLINE|DISABLED)
router.get('/cameras', /* #swagger.tags = ['Admin'] */ controller.listCameras);
// #72b Duyệt / từ chối camera người thân vừa thêm (reason bắt buộc khi REJECT)
router.post(
  '/cameras/:id/review',
  // #swagger.tags = ['Admin']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { action: 'REJECT', reason: 'Serial không khớp với camera đã bán' } } } } */
  controller.reviewCamera,
);

// #75 Thống kê (?from=&to=, mặc định 30 ngày) · #76 xuất CSV (&type=payments|incidents|missions)
router.get('/stats', /* #swagger.tags = ['Admin'] */ controller.stats);
router.get('/stats/export', /* #swagger.tags = ['Admin'] */ controller.exportStats);

// ---------- Phần 1: cấp lại mật khẩu (C16) ----------
// #109 Yêu cầu quên mật khẩu (?status=PENDING|DONE|REJECTED&page=&size=), mới nhất trước
router.get('/password-requests', /* #swagger.tags = ['Admin'] */ controller.listPasswordRequests);
// #110 Cấp mật khẩu tạm (hiện 1 lần) · #111 từ chối kèm lý do
router.post('/password-requests/:id/approve', /* #swagger.tags = ['Admin'] */ controller.approvePasswordRequest);
router.post(
  '/password-requests/:id/reject',
  // #swagger.tags = ['Admin']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { reason: 'Gọi lại không đúng chủ tài khoản' } } } } */
  controller.rejectPasswordRequest,
);

// #124 Đánh giá của người thân + điểm trung bình từng nhân viên (?responderId=&rating=&from=&to=&page=&size=)
router.get('/reviews', /* #swagger.tags = ['Admin'] */ controller.listReviews);

module.exports = router;
