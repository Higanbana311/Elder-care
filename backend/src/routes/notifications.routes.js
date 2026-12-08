// /api/v1/notifications — api-spec #40, #41 (F20 — người thân, NV hiện trường)
const express = require('express');
const controller = require('../controllers/notifications.controller');

const router = express.Router();

// #40 Danh sách thông báo (?page=&size=), kèm unreadCount
router.get('/', /* #swagger.tags = ['Notifications'] */ controller.list);

// #41 Đánh dấu đã đọc (:id = "all" để đánh dấu tất cả)
router.put('/:id/read', /* #swagger.tags = ['Notifications'] */ controller.markRead);

module.exports = router;
