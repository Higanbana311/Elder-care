// /api/v1/wearable-checks — nhân viên (NV theo dõi / NV hiện trường) kiểm tra vòng "Chờ kiểm tra" rồi cập nhật trạng thái.
// NV theo dõi: chỉ vòng của NCT được phân công cho mình. Màn hình cho nhân viên CHƯA làm (chỉ có API).
const express = require('express');
const controller = require('../controllers/wearableChecks.controller');

const router = express.Router();

// Vòng đang "Chờ kiểm tra" mình được xử lý (kèm NCT, lần cuối có tín hiệu, lần Admin báo đang mở)
router.get('/', /* #swagger.tags = ['WearableChecks'] */ controller.list);

// Cập nhật sau kiểm tra: ASSIGNED (đã khắc phục, giữ NCT) · BROKEN · LOST (gỡ khỏi NCT). Lý do bắt buộc, ghi chú tùy chọn.
router.put(
  '/:wearableId',
  // #swagger.tags = ['WearableChecks']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { status: 'ASSIGNED', reason: 'Vòng hết pin, đã sạc lại', note: 'Nhắc NCT sạc mỗi tối' } } } } */
  controller.update,
);

module.exports = router;
