// /api/v1/packages — api-spec #31 (gói đang bán). #32, #33 nằm ở elders.routes.
const express = require('express');
const controller = require('../controllers/billing.controller');

const router = express.Router();

// #31 Gói đang bán
router.get('/', /* #swagger.tags = ['Billing'] */ controller.listPackages);

module.exports = router;
