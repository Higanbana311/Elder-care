// /api/v1/support-tickets — API #102–#107 (yêu cầu hỗ trợ). Mọi API cần đăng nhập.
const express = require('express');
const controller = require('../controllers/supportTickets.controller');

const router = express.Router();

// #102 Người thân tạo yêu cầu
router.post(
  '/',
  // #swagger.tags = ['SupportTickets']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { elderId: 'id-NCT', category: 'TECHNICAL', title: 'Vòng tay không kết nối', content: 'Vòng tay của mẹ tôi mất kết nối từ sáng nay' } } } } */
  controller.create,
);

// #103 Danh sách yêu cầu (?status=NEW|IN_PROGRESS|CLOSED&page=&size=)
router.get('/', /* #swagger.tags = ['SupportTickets'] */ controller.list);

// #104 Chi tiết yêu cầu kèm tin nhắn
router.get('/:id', /* #swagger.tags = ['SupportTickets'] */ controller.get);

// #105 Gửi thêm tin nhắn
router.post(
  '/:id/messages',
  // #swagger.tags = ['SupportTickets']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { content: 'Bạn thử tắt rồi bật lại vòng tay giúp tôi' } } } } */
  controller.addMessage,
);

// #106 NV theo dõi nhận xử lý (NEW → IN_PROGRESS)
router.post('/:id/accept', /* #swagger.tags = ['SupportTickets'] */ controller.accept);

// #107 Đóng yêu cầu
router.post('/:id/close', /* #swagger.tags = ['SupportTickets'] */ controller.close);

module.exports = router;
