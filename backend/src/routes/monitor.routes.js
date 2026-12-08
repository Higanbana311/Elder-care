// /api/v1/monitor — api-spec #51 (bảng theo dõi C04 của NV theo dõi)
const express = require('express');
const elders = require('../controllers/elders.controller');

const router = express.Router();

// #51 NCT giao cho mình + NCT có gói chưa phân công; có sự cố mở lên đầu
router.get('/elders', /* #swagger.tags = ['Monitor'] */ elders.listForMonitor);

module.exports = router;
