// Chuyển dữ liệu vòng tay khi bỏ trạng thái "Đã thanh lý" (RETIRED) và thêm "Chờ kiểm tra" (PENDING_CHECK) — 2026-12-14.
// Chạy 1 lần: node --env-file=.env scripts/migrate-wearable-status.js   (chạy lại nhiều lần không sao)
//   1. Vòng RETIRED → BROKEN, ghi 1 dòng lịch sử (không xóa vòng nào).
//   2. Bỏ index cũ "elderId_1" (chỉ ràng buộc ASSIGNED), tạo index mới "elderId_attached_unique" (ASSIGNED + PENDING_CHECK)
//      và index "wearableId_active_unique" của wearable_reports (mỗi vòng 1 lần báo chưa xong: OPEN | ACCEPTED | DISPATCHED;
//      bỏ index cũ "wearableId_open_unique" chỉ tính OPEN).
const mongoose = require('mongoose');
const { connectDb } = require('../src/config/db');
const Wearable = require('../src/models/Wearable.model');
const WearableEvent = require('../src/models/WearableEvent.model');
const WearableReport = require('../src/models/WearableReport.model');

async function main() {
  await connectDb();
  const col = mongoose.connection.collection('wearables');

  // 1. RETIRED → BROKEN (đi thẳng qua collection vì enum mới không còn RETIRED)
  const retired = await col.find({ status: 'RETIRED' }).toArray();
  for (const w of retired) {
    const r = await col.updateOne({ _id: w._id, status: 'RETIRED' }, { $set: { status: 'BROKEN' } });
    if (r.modifiedCount) {
      await WearableEvent.create({
        wearableId: w._id,
        action: 'MARK_BROKEN',
        fromStatus: 'RETIRED',
        toStatus: 'BROKEN',
        reason: 'Bỏ trạng thái "Đã thanh lý" — chuyển sang Hỏng',
      });
    }
  }
  console.log(`Đã chuyển ${retired.length} vòng "Đã thanh lý" sang "Hỏng"`);

  // 2. Index
  const indexes = await col.indexes();
  if (indexes.some((i) => i.name === 'elderId_1')) {
    await col.dropIndex('elderId_1');
    console.log('Đã bỏ index cũ elderId_1');
  }
  const reports = mongoose.connection.collection('wearable_reports');
  if ((await reports.indexExists('wearableId_open_unique').catch(() => false))) {
    await reports.dropIndex('wearableId_open_unique');
    console.log('Đã bỏ index cũ wearableId_open_unique');
  }
  await Wearable.createIndexes();
  await WearableReport.createIndexes();
  console.log('Đã tạo index elderId_attached_unique, wearableId_active_unique');

  await mongoose.disconnect();
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
