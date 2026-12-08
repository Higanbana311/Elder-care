// /api/v1/responder — api-spec #47, #48 (app NV hiện trường: Rảnh / Bận, nhiệm vụ của mình)
const express = require('express');
const controller = require('../controllers/missions.controller');

const router = express.Router();

// #47 Đổi Rảnh / Bận
router.put(
  '/availability',
  // #swagger.tags = ['Missions']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { availability: 'AVAILABLE' } } } } */
  controller.setAvailability,
);

// #48 Nhiệm vụ đang chạy (?status=active) hoặc lịch sử (?status=history&page=&size=)
router.get('/missions', /* #swagger.tags = ['Missions'] */ controller.listMine);

module.exports = router;
