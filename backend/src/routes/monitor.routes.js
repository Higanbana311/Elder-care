// /api/v1/monitor — api-spec #51 (bảng theo dõi C04 của NV theo dõi)
const express = require('express');
const elders = require('../controllers/elders.controller');
const medications = require('../controllers/medications.controller');

const router = express.Router();

// #51 NCT giao cho mình + NCT có gói chưa phân công; có sự cố mở lên đầu
router.get('/elders', /* #swagger.tags = ['Monitor'] */ elders.listForMonitor);

// #101 Tình hình uống thuốc (?date=&status=&elderId=&page=&size=) — C21
router.get('/medication-logs', /* #swagger.tags = ['Monitor'] */ medications.listForMonitor);

module.exports = router;
