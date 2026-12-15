// /api/v1/wearable-checks — nhân viên kiểm tra vòng "Chờ kiểm tra" rồi cập nhật trạng thái.
// Luồng: Admin báo (OPEN) → NV theo dõi tiếp nhận (ACCEPTED) → điều NV hiện trường (DISPATCHED) → cập nhật vòng (RESOLVED).
// NV theo dõi: vòng của NCT được phân công cho mình (CMS "Thiết bị cần xử lý"). NV hiện trường: vòng được điều cho mình (app R04).
const express = require('express');
const controller = require('../controllers/wearableChecks.controller');

const router = express.Router();

// Vòng đang "Chờ kiểm tra" mình được xử lý (kèm NCT, người thân, lần cuối có tín hiệu, lần báo chưa xong + NV hiện trường)
router.get('/', /* #swagger.tags = ['WearableChecks'] */ controller.list);

// Lần báo đã xong (tab "Đã xử lý"): NV theo dõi — NCT mình phụ trách; NV hiện trường — vòng mình đã cập nhật.
// ?result=ASSIGNED|BROKEN|LOST|REMOVED &from= &to= (lúc xong) &page= &size= → { items, page, size, total }
router.get('/history', /* #swagger.tags = ['WearableChecks'] */ controller.history);

// NV theo dõi: danh sách NV hiện trường để điều (Rảnh trước, kèm số vòng đang được điều cho họ)
router.get('/responders', /* #swagger.tags = ['WearableChecks'] */ controller.responders);

// NV theo dõi: tiếp nhận lần Admin báo (OPEN → ACCEPTED)
router.post('/:wearableId/accept', /* #swagger.tags = ['WearableChecks'] */ controller.accept);

// NV theo dõi: điều / đổi NV hiện trường (→ DISPATCHED, push cho NV hiện trường). Không chuyển họ sang Bận.
router.post(
  '/:wearableId/dispatch',
  // #swagger.tags = ['WearableChecks']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { responderId: '6650a1b2c3d4e5f6a7b8c9d0' } } } } */
  controller.dispatch,
);

// NV theo dõi: huỷ điều (DISPATCHED → ACCEPTED, báo NV hiện trường)
router.post('/:wearableId/cancel-dispatch', /* #swagger.tags = ['WearableChecks'] */ controller.cancelDispatch);

// Cập nhật sau kiểm tra: ASSIGNED (đã khắc phục, giữ NCT) · BROKEN · LOST (gỡ khỏi NCT). Lý do bắt buộc, ghi chú tùy chọn.
// NV theo dõi phụ trách: luôn được; NV hiện trường: chỉ vòng đang được điều cho mình.
router.put(
  '/:wearableId',
  // #swagger.tags = ['WearableChecks']
  /* #swagger.requestBody = { required: true, content: { 'application/json': { example: { status: 'ASSIGNED', reason: 'Vòng hết pin, đã sạc lại', note: 'Nhắc NCT sạc mỗi tối' } } } } */
  controller.update,
);

module.exports = router;
