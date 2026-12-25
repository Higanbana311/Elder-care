// /api/v1/incidents — api-spec #38, #39, #52, #53, #55, #57, #58, #81 (sự cố). Mọi API cần đăng nhập.
const express = require('express');
const controller = require('../controllers/incidents.controller');
const missions = require('../controllers/missions.controller');
const reviews = require('../controllers/reviews.controller');

const router = express.Router();

// #38 Danh sách sự cố (?status=open|NEW|IN_PROGRESS|CLOSED&elderId=&source=&result=&from=&to=&page=&size=)
router.get('/', /* #swagger.tags = ['Incidents'] */ controller.list);

// #52 NV theo dõi tạo sự cố (nguồn MANUAL, nhận xử lý luôn)
router.post(
  '/',
  // #swagger.tags = ['Incidents']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { elderId: 'id-NCT', note: 'Gọi điện không nghe máy, camera thấy nằm lâu' } } } } */
  controller.create,
);

// #39 Chi tiết sự cố
router.get('/:id', /* #swagger.tags = ['Incidents'] */ controller.get);

// #53 Nhận xử lý (NEW → IN_PROGRESS)
router.post('/:id/start', /* #swagger.tags = ['Incidents'] */ controller.start);

// #55 Điều nhân viên hiện trường
router.post(
  '/:id/missions',
  // #swagger.tags = ['Missions']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { responderId: 'id-NV-hiện-trường' } } } } */
  missions.dispatch,
);

// #57 Ghi nhận gọi xe bên ngoài → đóng sự cố
router.post(
  '/:id/external-call',
  // #swagger.tags = ['Incidents']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { unit: 'AMBULANCE_115', vehicleInfo: '51B-123.45', note: 'Xe tới sau 10 phút' } } } } */
  controller.externalCall,
);

// #58 Đóng — không cần xử lý
router.post(
  '/:id/close',
  // #swagger.tags = ['Incidents']
  /* #swagger.requestBody = { content: { 'application/json': { example: { note: 'Camera nhận nhầm, đã gọi xác nhận' } } } } */
  controller.close,
);

// #81 Người thân phản hồi: tự xử lý (đóng sự cố, hủy nhiệm vụ) / cần trung tâm hỗ trợ
router.post(
  '/:id/family-response',
  // #swagger.tags = ['Incidents']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { response: 'NEED_HELP' } } } } */
  controller.familyResponse,
);

// #121 Người thân đánh giá sự cố đã cứu hộ xong (mỗi sự cố 1 lần)
router.post(
  '/:id/review',
  // #swagger.tags = ['Reviews']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { rating: 5, comment: 'Đến nhanh, tận tình' } } } } */
  reviews.create,
);

// #122 Đánh giá của một sự cố (null = chưa đánh giá)
router.get('/:id/review', /* #swagger.tags = ['Reviews'] */ reviews.getOfIncident);

module.exports = router;
