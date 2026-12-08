// /api/v1/internal — api-spec #77–#80. #77–#79: dịch vụ AI (header X-Service-Token). #80: hook xác thực của MediaMTX.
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

// #80 MediaMTX hỏi mỗi lần có người đọc luồng HLS → 200 { expireAt } / 401
router.post(
  '/live-auth',
  // #swagger.tags = ['Internal']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { action: 'read', path: 'cam_<id>', protocol: 'hls', token: '<token từ #26>', query: '' } } } } */
  controller.liveAuth,
);

module.exports = router;
