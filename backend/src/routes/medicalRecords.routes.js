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
  /* #swagger.requestBody = { required: true, content: { 'multipart/form-data': { schema: { type: 'object', required: ['type', 'medicalHistory'], properties: { type: { type: 'string', enum: ['CHRONIC', 'HISTORY', 'ALLERGY', 'MEDICATION', 'CHECKUP', 'OTHER'], example: 'ALLERGY' }, medicalHistory: { type: 'string', example: 'Dị ứng penicillin' }, recordDate: { type: 'string', example: '2026-12-01' }, removeFile: { type: 'string', example: 'false' }, file: { type: 'string', format: 'binary' } } } } } } */
  controller.update,
);

// #21 Xóa bản ghi (xóa cả tệp)
router.delete('/:id', /* #swagger.tags = ['Medical records'] */ controller.remove);

module.exports = router;
