// /api/v1/missions — api-spec #49, #50, #56 (một nhiệm vụ cứu hộ)
const express = require('express');
const controller = require('../controllers/missions.controller');

const router = express.Router();

// #49 Chi tiết nhiệm vụ (NV hiện trường của nhiệm vụ / NV theo dõi)
router.get('/:id', /* #swagger.tags = ['Missions'] */ controller.get);

// #50 NV hiện trường: Bắt đầu xử lý (HANDLING) → Hoàn tất (COMPLETED)
router.put(
  '/:id/status',
  // #swagger.tags = ['Missions']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { status: 'HANDLING' } } } } */
  controller.updateStatus,
);

// #56 NV theo dõi hủy nhiệm vụ
router.post(
  '/:id/cancel',
  // #swagger.tags = ['Missions']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { reason: 'Người thân đã đưa đi viện' } } } } */
  controller.cancel,
);

module.exports = router;
