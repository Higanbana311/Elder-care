// Nhắc uống thuốc — chạy mỗi 60 giây, mỗi lượt làm 2 việc:
//   Việc 1 (createDueDoses): thuốc đến giờ → tạo 1 dòng medication_logs PENDING + push MEDICATION_DUE tới máy NCT.
//   Việc 2 (markMissedDoses): dòng PENDING quá MEDICATION_MISSED_MINUTES → MISSED + thông báo MEDICATION_MISSED cho người thân.
// Backend tắt vài phút rồi bật lại: việc 1 nhìn lại 30 phút vừa qua nên vẫn nhắc bù.
const C = require('../config/constants');
const Elder = require('../models/Elder.model');
const MedicationLog = require('../models/MedicationLog.model');
const { decrypt } = require('../utils/crypto');
const medicationsService = require('../services/medications.service');
const notifications = require('../services/notifications.service');

// Việc 1
async function createDueDoses(now) {
  const date = medicationsService.vnDate(now);
  const medications = await medicationsService.activeOn(date);
  const activeElders = new Set((await Elder.find({ _id: { $in: medications.map((m) => m.elderId) }, status: 'ACTIVE' }).distinct('_id')).map(String));

  const elderIds = new Set(); // NCT có liều mới → mỗi người 1 push, dù nhiều thuốc cùng giờ
  for (const m of medications) {
    if (!activeElders.has(m.elderId.toString())) continue;
    for (const time of m.times) {
      const scheduledAt = medicationsService.vnMoment(date, time);
      if (!medicationsService.isDue(m, scheduledAt, now)) continue;
      try {
        await MedicationLog.create({ medicationId: m._id, elderId: m.elderId, nameEnc: m.nameEnc, doseEnc: m.doseEnc, scheduledAt });
        elderIds.add(m.elderId.toString());
      } catch (err) {
        if (err.code !== 11000) throw err; // 11000 = liều này đã tạo ở lượt trước → bỏ qua
      }
    }
  }
  for (const elderId of elderIds) await notifications.notifyDevice(elderId, 'MEDICATION_DUE', elderId);
}

// Việc 2
async function markMissedDoses(now) {
  const cutoff = new Date(now.getTime() - C.MEDICATION_MISSED_MINUTES * 60000);
  const overdue = await MedicationLog.find({ status: 'PENDING', scheduledAt: { $lte: cutoff } }).sort({ scheduledAt: 1 });

  const missed = new Map(); // elderId → tên các thuốc bỏ liều, để gộp thành 1 thông báo
  for (const log of overdue) {
    // Có điều kiện PENDING: NCT vừa bấm "Đã uống" thì không đổi nữa
    const r = await MedicationLog.updateOne({ _id: log._id, status: 'PENDING' }, { status: 'MISSED' });
    if (!r.modifiedCount) continue;
    const elderId = log.elderId.toString();
    missed.set(elderId, [...(missed.get(elderId) || []), decrypt(log.nameEnc)]);
  }
  for (const [elderId, names] of missed) {
    const elder = await Elder.findOne({ _id: elderId, status: 'ACTIVE' });
    if (elder) await notifications.notify([elder.familyId], 'MEDICATION_MISSED', elder._id, { elderId: elder._id, medicine: names.join(', ') });
  }
}

// now: test truyền giờ giả
async function runOnce(now = new Date()) {
  await createDueDoses(now);
  await markMissedDoses(now);
}

function start() {
  setInterval(() => runOnce().catch((err) => console.error('medicationReminder lỗi:', err.message)), 60000);
}

module.exports = { runOnce, start };
