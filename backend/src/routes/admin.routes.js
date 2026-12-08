// /api/v1/admin — api-spec #59, #73, #74 (CMS Admin). Chỉ tài khoản ADMIN.
const express = require('express');
const controller = require('../controllers/admin.controller');

const router = express.Router();

// #59 Danh sách tài khoản (?role=MONITOR&q=&status=&page=&size=) — NV theo dõi có assignedCount
router.get('/users', /* #swagger.tags = ['Admin'] */ controller.listUsers);

// #73 NCT theo phân công (?assigned=false = cần phân công lại; ?assigned=true&monitorId=)
router.get('/elders', /* #swagger.tags = ['Admin'] */ controller.listElders);

// #74 Giao nhiều NCT cho một NV theo dõi
router.put(
  '/elders/assign',
  // #swagger.tags = ['Admin']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { elderIds: ['id-NCT'], monitorId: 'id-NV-theo-dõi' } } } } */
  controller.assign,
);

module.exports = router;
