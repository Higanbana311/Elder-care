// Việc chạy ngầm: nhắc uống thuốc. Cứ 60 giây máy chủ tự chạy runOnce() một lần, làm 2 việc:
//   Việc 1 — createDueDoses:  thuốc tới giờ   → thêm 1 dòng PENDING (chờ uống) + gửi thông báo tới máy người già.
//   Việc 2 — markMissedDoses: quá 30 phút chưa bấm "Đã uống" → đổi thành MISSED (bỏ liều) + báo cho người thân.
// server.js gọi start() lúc bật máy chủ.
const C = require('../config/constants');
const Elder = require('../models/Elder.model');
const MedicationLog = require('../models/MedicationLog.model');
const { decrypt } = require('../utils/crypto');
const { findMedicationsOn, isDue, vnDate, vnMoment } = require('../services/medications.service');
const notifications = require('../services/notifications.service');

// ---------- Việc 1: tạo liều khi tới giờ ----------

async function createDueDoses(now) {
  const date = vnDate(now); // hôm nay
  const medications = await findMedicationsOn(date);
  const elderIds = []; // những người già vừa có liều mới

  for (const medication of medications) {
    for (const time of medication.times) {
      const scheduledAt = vnMoment(date, time);
      if (!isDue(medication, scheduledAt, now)) continue; // chưa tới lúc nhắc

      const created = await createDose(medication, scheduledAt);
      const elderId = medication.elderId.toString();
      if (created && !elderIds.includes(elderId)) elderIds.push(elderId);
    }
  }

  // Mỗi người già chỉ 1 thông báo, dù có nhiều thuốc cùng giờ
  for (const elderId of elderIds) {
    await notifications.notifyDevice(elderId, 'MEDICATION_DUE', elderId);
  }
}

// Thêm 1 dòng vào medication_logs. Trả true nếu vừa thêm, false nếu không cần thêm.
async function createDose(medication, scheduledAt) {
  const elder = await Elder.findOne({ _id: medication.elderId, status: 'ACTIVE' });
  if (!elder) return false; // hồ sơ người già đã xóa

  try {
    await MedicationLog.create({
      medicationId: medication._id,
      elderId: medication.elderId,
      nameEnc: medication.nameEnc, // chép tên và liều sang đây: sau này sửa thuốc cũng không đổi lịch sử
      doseEnc: medication.doseEnc,
      scheduledAt,
    });
    return true;
  } catch (err) {
    // 11000 = database báo "dòng này có rồi" (liều đã tạo ở phút trước) → bỏ qua
    if (err.code === 11000) return false;
    throw err;
  }
}

// ---------- Việc 2: đánh dấu bỏ liều ----------

async function markMissedDoses(now) {
  // Giờ uống trước mốc này (30 phút trước) mà vẫn PENDING là bỏ liều
  const deadline = new Date(now.getTime() - C.MEDICATION_MISSED_MINUTES * 60000);
  const lateDoses = await MedicationLog.find({ status: 'PENDING', scheduledAt: { $lte: deadline } }).sort({ scheduledAt: 1 });

  // Gom tên thuốc theo từng người già. Ví dụ: { 'id của bà Hoa': ['Amlodipin', 'Metformin'] }
  const missedNames = {};
  for (const dose of lateDoses) {
    // Chỉ đổi khi vẫn còn PENDING: người già có thể vừa bấm "Đã uống" đúng lúc này
    const result = await MedicationLog.updateOne({ _id: dose._id, status: 'PENDING' }, { status: 'MISSED' });
    if (result.modifiedCount === 0) continue;

    const elderId = dose.elderId.toString();
    if (!missedNames[elderId]) missedNames[elderId] = [];
    missedNames[elderId].push(decrypt(dose.nameEnc));
  }

  // Mỗi người già bỏ liều → 1 thông báo cho người thân, ghi đủ tên các thuốc
  for (const elderId of Object.keys(missedNames)) {
    const elder = await Elder.findOne({ _id: elderId, status: 'ACTIVE' });
    if (!elder) continue;
    const medicine = missedNames[elderId].join(', ');
    await notifications.notify([elder.familyId], 'MEDICATION_MISSED', elder._id, { elderId: elder._id, medicine });
  }
}

// ---------- Chạy ----------

// now: giờ hiện tại. File test truyền giờ giả vào đây.
async function runOnce(now = new Date()) {
  await createDueDoses(now);
  await markMissedDoses(now);
}

function start() {
  setInterval(() => {
    runOnce().catch((err) => console.error('medicationReminder lỗi:', err.message));
  }, 60000); // 60000 mili-giây = 60 giây
}

module.exports = { runOnce, start };
