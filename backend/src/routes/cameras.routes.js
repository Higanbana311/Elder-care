// /api/v1/cameras — api-spec #24, #25 (sửa / xóa một camera). #22, #23 nằm ở elders.routes.
const express = require('express');
const controller = require('../controllers/cameras.controller');

const router = express.Router();

// #24 Sửa camera (rtspUrl bỏ trống = giữ địa chỉ cũ)
router.put(
  '/:id',
  // #swagger.tags = ['Cameras']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { name: 'Camera phòng khách', roomLocation: 'Phòng khách', rtspUrl: '', enabled: false } } } } */
  controller.update,
);

// #25 Xóa camera
router.delete('/:id', /* #swagger.tags = ['Cameras'] */ controller.remove);

// #26 Xem trực tiếp: cấp token xem 5 phút (CFG-11) + đường HLS. Camera mất kết nối → LIVE_NOT_AVAILABLE
router.post('/:id/live', /* #swagger.tags = ['Cameras'] */ controller.startLive);

module.exports = router;
