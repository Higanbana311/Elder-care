// /api/v1/payments — api-spec #34–#37, #115 (lịch sử giao dịch, trạng thái đơn, IPN VNPay / MoMo, trang trả về).
const express = require('express');
const controller = require('../controllers/billing.controller');

const router = express.Router();

// #115 Lịch sử giao dịch của người thân (?elderId=&status=PENDING|PAID|FAILED|EXPIRED&page=&size=)
router.get('/', /* #swagger.tags = ['Billing'] */ controller.listPayments);

// #35 IPN VNPay (VNPay gọi, khai URL này ở trang merchant). Trả { RspCode, Message }.
router.get(
  '/vnpay/ipn',
  // #swagger.tags = ['Billing']
  // #swagger.security = []
  controller.vnpayIpn,
);

// #36 IPN MoMo (MoMo gọi). 204 đã nhận · 400 sai chữ ký / số tiền.
router.post(
  '/momo/ipn',
  // #swagger.tags = ['Billing']
  // #swagger.security = []
  controller.momoIpn,
);

// #37 Trang trả về sau khi thanh toán — chỉ hiện nút "Quay lại ứng dụng", không đổi dữ liệu
router.get(
  '/return',
  // #swagger.tags = ['Billing']
  // #swagger.security = []
  controller.returnPage,
);

// #34 Trạng thái đơn (F17 hỏi mỗi 2 giây) và chi tiết giao dịch (F28). Đặt sau các đường dẫn cố định ở trên.
router.get('/:id', /* #swagger.tags = ['Billing'] */ controller.getPayment);

module.exports = router;
