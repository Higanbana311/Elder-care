// /api/v1/internal — api-spec #77–#79. Chỉ dịch vụ AI gọi, kèm header X-Service-Token.
const express = require('express');
const controller = require('../controllers/internal.controller');
const { uploadDetection } = require('../utils/media');

const router = express.Router();

// #77 Camera cần phân tích (có rtspUrl thật)
router.get('/cameras', /* #swagger.tags = ['Internal'] #swagger.security = [{ serviceToken: [] }] */ controller.listCameras);

// #78 AI phát hiện ngã → tạo / gộp sự cố (multipart: cameraId, detectedAt, confidence, image, clip)
router.post(
  '/detections',
  uploadDetection,
  // #swagger.tags = ['Internal']
  // #swagger.security = [{ serviceToken: [] }]
  /* #swagger.requestBody = { required: true, content: { 'multipart/form-data': { schema: { type: 'object', required: ['cameraId', 'detectedAt', 'confidence', 'image'], properties: { cameraId: { type: 'string' }, detectedAt: { type: 'string', example: '2026-12-08T10:00:00Z' }, confidence: { type: 'number', example: 0.91 }, image: { type: 'string', format: 'binary' }, clip: { type: 'string', format: 'binary' } } } } } } */
  controller.detection,
);

// #79 AI báo trạng thái luồng camera
router.put(
  '/cameras/:id/status',
  // #swagger.tags = ['Internal']
  // #swagger.security = [{ serviceToken: [] }]
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { status: 'ONLINE' } } } } */
  controller.setCameraStatus,
);

module.exports = router;
