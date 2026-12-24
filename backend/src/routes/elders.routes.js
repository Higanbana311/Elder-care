// /api/v1/elders — api-spec #10–#19, #22, #23, #32, #33 (hồ sơ NCT, gắn máy NCT, hồ sơ y tế, camera, gói của NCT). Mọi API cần đăng nhập.
const express = require('express');
const controller = require('../controllers/elders.controller');
const medicalRecords = require('../controllers/medicalRecords.controller');
const billing = require('../controllers/billing.controller');
const cameras = require('../controllers/cameras.controller');
const medications = require('../controllers/medications.controller');
const { uploadOne } = require('../utils/media');

const router = express.Router();

// #10 Danh sách NCT của người thân
router.get('/', /* #swagger.tags = ['Elders'] */ controller.list);

// #11 Thêm NCT
router.post(
  '/',
  // #swagger.tags = ['Elders']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { fullName: 'Nguyễn Thị Hoa', dob: '1948-03-15', gender: 'FEMALE', address: '12 Lê Lợi, Quận 1, TP.HCM', phone: '0912000009', note: 'Hay quên, đi lại chậm', bloodType: 'O', idNumber: '079148000123', conditions: ['HYPERTENSION', 'DIABETES'], otherCondition: 'Thoái hóa khớp gối', familyHistory: 'Mẹ bị tai biến', treatment: 'Amlodipin 5 mg, 1 viên sáng' } } } } */
  controller.create,
);

// #12 Xem một NCT (người thân hoặc NV theo dõi được giao)
router.get('/:id', /* #swagger.tags = ['Elders'] */ controller.get);

// #13 Sửa NCT (gửi đủ các trường như #11)
router.put(
  '/:id',
  // #swagger.tags = ['Elders']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { fullName: 'Nguyễn Thị Hoa', dob: '1948-03-15', gender: 'FEMALE', address: '12 Lê Lợi, Quận 1, TP.HCM', phone: '0912000009', note: 'Hay quên, đi lại chậm', bloodType: 'O', idNumber: '079148000123', conditions: ['HYPERTENSION', 'DIABETES'], otherCondition: 'Thoái hóa khớp gối', familyHistory: 'Mẹ bị tai biến', treatment: 'Amlodipin 5 mg, 1 viên sáng' } } } } */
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

// #18 Hồ sơ y tế của NCT (?type=ALLERGY…) — người thân hoặc NV theo dõi được giao
router.get('/:id/medical-records', /* #swagger.tags = ['Medical records'] */ medicalRecords.list);

// #19 Thêm hồ sơ y tế (multipart, tệp JPG / PNG / PDF ≤ 5 MB không bắt buộc)
router.post(
  '/:id/medical-records',
  uploadOne('file'),
  // #swagger.tags = ['Medical records']
  /* #swagger.requestBody = { required: true, content: { 'multipart/form-data': { schema: { type: 'object', properties: { recordDate: { type: 'string', example: '2026-11-20' }, place: { type: 'string', example: 'BV Nhân dân 115' }, height: { type: 'string', example: '155' }, weight: { type: 'string', example: '56,5' }, pulse: { type: 'string', example: '82' }, bpSys: { type: 'string', example: '150' }, bpDia: { type: 'string', example: '90' }, glucose: { type: 'string', example: '8,2 mmol/L' }, conclusion: { type: 'string', example: 'Tăng huyết áp, đái tháo đường type 2' }, healthClass: { type: 'string', enum: ['I', 'II', 'III', 'IV', 'V'], example: 'III' }, file: { type: 'string', format: 'binary' } } } } } } */
  medicalRecords.create,
);

// #22 Camera của NCT — người thân hoặc NV theo dõi được giao
router.get('/:id/cameras', /* #swagger.tags = ['Cameras'] */ cameras.list);

// #23 Thêm camera (tối đa 4 / NCT)
router.post(
  '/:id/cameras',
  // #swagger.tags = ['Cameras']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { name: 'Camera phòng khách', roomLocation: 'Phòng khách', rtspUrl: 'rtsp://admin:matkhau@192.168.1.10:554/stream1', enabled: true } } } } */
  cameras.create,
);

// #27 Ghép vòng tay (cần Advanced) · #28 gỡ vòng tay (vòng về kho)
router.post(
  '/:id/wearable',
  // #swagger.tags = ['Wearables']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { wearableCode: 'EC-0001' } } } } */
  controller.pairWearable,
);
router.delete('/:id/wearable', /* #swagger.tags = ['Wearables'] */ controller.unpairWearable);

// #29 Biểu đồ nhịp tim (?range=1h|24h|7d) · #30 nhịp tim mới nhất + trạng thái vòng (cần Advanced)
router.get('/:id/heart-rate', /* #swagger.tags = ['Wearables'] */ controller.heartRateSeries);
router.get('/:id/heart-rate/latest', /* #swagger.tags = ['Wearables'] */ controller.heartRateLatest);

// #32 Gói hiện tại + lịch sử đăng ký gói của NCT
router.get('/:id/subscriptions', /* #swagger.tags = ['Billing'] */ billing.listSubscriptions);

// #33 Đăng ký gói → trả link trang thanh toán (payUrl)
router.post(
  '/:id/subscriptions',
  // #swagger.tags = ['Billing']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { packageId: 'id-gói', provider: 'VNPAY', acceptTerms: true, acceptCamera: true, voucherCode: 'GIAM10' } } } } */
  billing.subscribe,
);

// #94 Thuốc của NCT · #95 thêm thuốc · #98 lịch sử uống một ngày (?date=YYYY-MM-DD)
router.get('/:id/medications', /* #swagger.tags = ['Medications'] */ medications.list);
router.post(
  '/:id/medications',
  // #swagger.tags = ['Medications']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { name: 'Amlodipin 5 mg', dose: '1 viên', times: ['08:00'], startDate: '2026-12-24', endDate: null, note: 'Uống sau ăn' } } } } */
  medications.create,
);
router.get('/:id/medication-logs', /* #swagger.tags = ['Medications'] */ medications.logs);

module.exports = router;
