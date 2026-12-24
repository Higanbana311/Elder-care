// /api/v1/vouchers — #117 mã giảm giá người thân dùng được. API Admin (#118–#120) nằm ở admin.routes.
const express = require('express');
const controller = require('../controllers/vouchers.controller');

const router = express.Router();

// #117 Mã dùng được cho một gói (?packageId=)
router.get('/available', /* #swagger.tags = ['Billing'] */ controller.listAvailable);

module.exports = router;
