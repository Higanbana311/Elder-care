// /api/v1/medications — #96, #97 (sửa / ngừng một thuốc). #94, #95, #98 nằm ở elders.routes; #99, #100 ở device.routes; #101 ở monitor.routes.
const express = require('express');
const controller = require('../controllers/medications.controller');

const router = express.Router();

// #96 Sửa thuốc (gửi đủ các trường như #95)
router.put(
  '/:id',
  // #swagger.tags = ['Medications']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { name: 'Amlodipin 5 mg', dose: '1 viên', times: ['08:00', '20:00'], startDate: '2026-12-24', endDate: null, note: 'Uống sau ăn' } } } } */
  controller.update,
);

// #97 Ngừng thuốc
router.post('/:id/stop', /* #swagger.tags = ['Medications'] */ controller.stop);

module.exports = router;
