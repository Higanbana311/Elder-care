// /api/v1/medical-records — api-spec #20, #21 (sửa / xóa một bản ghi hồ sơ y tế). #18, #19 nằm ở elders.routes.
const express = require('express');
const controller = require('../controllers/medicalRecords.controller');
const { uploadOne } = require('../utils/media');

const router = express.Router();

// #20 Sửa bản ghi (multipart như #19; removeFile=true để bỏ tệp)
router.put(
  '/:id',
  uploadOne('file'),
  // #swagger.tags = ['Medical records']
  /* #swagger.requestBody = { required: true, content: { 'multipart/form-data': { schema: { type: 'object', properties: { recordDate: { type: 'string', example: '2026-11-20' }, place: { type: 'string', example: 'BV Nhân dân 115' }, height: { type: 'string', example: '155' }, weight: { type: 'string', example: '56,5' }, pulse: { type: 'string', example: '82' }, bpSys: { type: 'string', example: '150' }, bpDia: { type: 'string', example: '90' }, glucose: { type: 'string', example: '8,2 mmol/L' }, conclusion: { type: 'string', example: 'Tăng huyết áp, đái tháo đường type 2' }, healthClass: { type: 'string', enum: ['I', 'II', 'III', 'IV', 'V'], example: 'III' }, file: { type: 'string', format: 'binary' } } } } } } */
  controller.update,
);

// #21 Xóa bản ghi (xóa cả tệp)
router.delete('/:id', /* #swagger.tags = ['Medical records'] */ controller.remove);

module.exports = router;
