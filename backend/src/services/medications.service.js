// Nghiệp vụ nhắc uống thuốc: người thân đặt lịch (#94–#98), máy NCT xem và xác nhận (#99, #100), NV theo dõi xem (#101).
// Việc tạo liều đúng giờ và đánh dấu bỏ liều nằm ở jobs/medicationReminder.js.
// Giờ uống luôn tính theo giờ Việt Nam (+07:00).
const mongoose = require('mongoose');
const C = require('../config/constants');
const Medication = require('../models/Medication.model');
const MedicationLog = require('../models/MedicationLog.model');
const Elder = require('../models/Elder.model');
const User = require('../models/User.model');
const Profile = require('../models/Profile.model');
const { AppError } = require('../utils/errors');
const { MEDICATION_LOG_STATUS } = require('../utils/enums');
const { canAccessElder } = require('../utils/access');
const { encrypt, decrypt } = require('../utils/crypto');
const check = require('../utils/validators');

const DAY = 86400e3;

// ---------- Ngày giờ Việt Nam ----------

// Thời điểm → ngày Việt Nam "YYYY-MM-DD"
const vnDate = (d) => new Date(d.getTime() + 7 * 3600e3).toISOString().slice(0, 10);

// Thời điểm → giờ Việt Nam "HH:mm"
const vnTime = (d) => new Date(d.getTime() + 7 * 3600e3).toISOString().slice(11, 16);

// Ngày "YYYY-MM-DD" + giờ "HH:mm" (giờ Việt Nam) → thời điểm
const vnMoment = (date, time) => new Date(`${date}T${time}:00+07:00`);

// ---------- Hàm phụ ----------

function requireFamily(user) {
  if (user.role !== 'FAMILY') throw new AppError('FORBIDDEN');
}

const toMedication = (m) => ({
  id: m.id,
  elderId: m.elderId.toString(),
  ...m.plain(),
  times: m.times,
  startDate: m.startDate,
  endDate: m.endDate || null,
  active: m.active,
  createdAt: m.createdAt,
});

const toLog = (l) => ({
  id: l.id,
  medicationId: l.medicationId.toString(),
  elderId: l.elderId.toString(),
  name: decrypt(l.nameEnc),
  dose: decrypt(l.doseEnc),
  scheduledAt: l.scheduledAt,
  status: l.status,
  takenAt: l.takenAt || null,
});

// Chữ bắt buộc, tối đa max ký tự
function shortText(v, max, message) {
  return typeof v === 'string' && v.trim() !== '' && v.trim().length <= max ? null : message;
}

// Ngày có thật dạng "YYYY-MM-DD" (được ở tương lai, khác check.dob)
function isDate(v) {
  if (typeof v !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(v)) return false;
  const d = new Date(v);
  return !isNaN(d) && d.toISOString().slice(0, 10) === v;
}

// Danh sách giờ uống: 1–6 giờ "HH:mm", không trùng
function checkTimes(v) {
  const ok = Array.isArray(v) && v.length >= 1 && v.length <= C.MEDICATION_MAX_TIMES && v.every((t) => /^([01]\d|2[0-3]):[0-5]\d$/.test(t));
  if (!ok) return `Chọn từ 1 đến ${C.MEDICATION_MAX_TIMES} giờ uống`;
  return new Set(v).size === v.length ? null : 'Giờ uống bị trùng';
}

// Kiểm dữ liệu form F25 rồi trả các trường để lưu (đã mã hóa)
function readInput({ name, dose, times, startDate, endDate, note } = {}) {
  check.throwIfInvalid({
    name: shortText(name, 100, 'Tên thuốc bắt buộc, tối đa 100 ký tự'),
    dose: shortText(dose, 100, 'Liều dùng bắt buộc, tối đa 100 ký tự'),
    times: checkTimes(times),
    startDate: isDate(startDate) ? null : 'Vui lòng chọn ngày bắt đầu',
    endDate: !endDate || (isDate(endDate) && (!isDate(startDate) || endDate >= startDate)) ? null : 'Ngày kết thúc phải từ ngày bắt đầu trở đi',
    note: check.text(note),
  });
  return {
    nameEnc: encrypt(name.trim()),
    doseEnc: encrypt(dose.trim()),
    noteEnc: note && note.trim() ? encrypt(note.trim()) : null,
    times: [...times].sort(),
    startDate,
    endDate: endDate || null,
  };
}

// Tìm thuốc theo id, kiểm người gọi là người thân của NCT đó
async function findMine(user, medicationId) {
  requireFamily(user);
  if (!mongoose.isValidObjectId(medicationId)) throw new AppError('NOT_FOUND');
  const medication = await Medication.findById(medicationId);
  if (!medication) throw new AppError('NOT_FOUND');
  await canAccessElder(user, medication.elderId);
  return medication;
}

// Ngày xem lịch sử: mặc định hôm nay → { $gte, $lt } để lọc scheduledAt
function readDay(date) {
  check.throwIfInvalid({ date: !date || isDate(date) ? null : 'Ngày không hợp lệ' });
  const start = vnMoment(date || vnDate(new Date()), '00:00');
  return { $gte: start, $lt: new Date(start.getTime() + DAY) };
}

// ---------- Dùng chung với job ----------

// Thuốc đang dùng và còn trong khoảng ngày uống của ngày `date`
function activeOn(date, filter = {}) {
  return Medication.find({ ...filter, active: true, startDate: { $lte: date }, $or: [{ endDate: null }, { endDate: { $gte: date } }] });
}

// Liều này đến giờ chưa: trong 30 phút vừa qua, và thuốc được lưu TRƯỚC giờ đó (thêm thuốc lúc 8:10 thì không nhắc giờ 8:00)
function isDue(medication, scheduledAt, now) {
  const age = now - scheduledAt;
  return age >= 0 && age < C.MEDICATION_MISSED_MINUTES * 60000 && scheduledAt >= medication.updatedAt;
}

// ---------- API người thân (NV theo dõi chỉ xem) ----------

// #94 GET /elders/:id/medications — đang uống trước, rồi mới thêm trước
async function list(user, elderId) {
  const elder = await canAccessElder(user, elderId);
  const medications = await Medication.find({ elderId: elder._id }).sort({ active: -1, createdAt: -1 });
  return medications.map(toMedication);
}

// #95 POST /elders/:id/medications
async function create(user, elderId, body) {
  requireFamily(user);
  const elder = await canAccessElder(user, elderId);
  const medication = await Medication.create({ ...readInput(body), elderId: elder._id, createdBy: user._id });
  return toMedication(medication);
}

// #96 PUT /medications/:id
async function update(user, medicationId, body) {
  const medication = await findMine(user, medicationId);
  if (!medication.active) throw new AppError('MEDICATION_STOPPED');
  medication.set(readInput(body));
  await medication.save();
  return toMedication(medication);
}

// #97 POST /medications/:id/stop — ngừng thuốc: giữ lịch sử, bỏ các liều đang chờ để khỏi báo "bỏ liều"
async function stop(user, medicationId) {
  const medication = await findMine(user, medicationId);
  medication.active = false;
  await medication.save();
  await MedicationLog.deleteMany({ medicationId: medication._id, status: 'PENDING' });
  return toMedication(medication);
}

// #98 GET /elders/:id/medication-logs?date=YYYY-MM-DD — lịch sử một ngày, theo giờ tăng
async function logs(user, elderId, { date } = {}) {
  const elder = await canAccessElder(user, elderId);
  const items = await MedicationLog.find({ elderId: elder._id, scheduledAt: readDay(date) }).sort({ scheduledAt: 1 });
  return items.map(toLog);
}

// ---------- API máy NCT ----------

// #99 GET /device/medications/today → [{ logId, medicationId, name, dose, note, time, status }] theo giờ tăng
// Liều đã đến giờ lấy từ medication_logs; giờ chưa tới thì tính từ lịch thuốc (status UPCOMING, logId null).
async function today(elder, now = new Date()) {
  const date = vnDate(now);
  const start = vnMoment(date, '00:00');
  const [medications, doses] = await Promise.all([
    activeOn(date, { elderId: elder._id }),
    // Kèm liều còn chờ của tối hôm trước (vd 23:50) để qua nửa đêm vẫn bấm được
    MedicationLog.find({ elderId: elder._id, $or: [{ scheduledAt: { $gte: start, $lt: new Date(start.getTime() + DAY) } }, { status: 'PENDING' }] }),
  ]);

  const notes = new Map(medications.map((m) => [m.id, m.plain().note]));
  const items = doses.map((l) => {
    const log = toLog(l);
    return { at: l.scheduledAt, logId: log.id, medicationId: log.medicationId, name: log.name, dose: log.dose, note: notes.get(log.medicationId) || null, status: log.status };
  });

  const created = new Set(doses.map((l) => l.medicationId + '|' + l.scheduledAt.getTime()));
  for (const m of medications) {
    for (const time of m.times) {
      const at = vnMoment(date, time);
      if (created.has(m.id + '|' + at.getTime())) continue;
      // Giờ đã qua mà không có liều (thuốc vừa thêm) thì không hiện; vừa đến giờ, job chưa kịp chạy thì vẫn hiện "sắp tới"
      if (at > now || isDue(m, at, now)) items.push({ at, logId: null, medicationId: m.id, ...m.plain(), status: 'UPCOMING' });
    }
  }
  return items.sort((a, b) => a.at - b.at).map(({ at, ...item }) => ({ ...item, time: vnTime(at) }));
}

// #100 POST /device/medication-logs/:id/taken — NCT bấm "Đã uống": PENDING → TAKEN
async function markTaken(elder, logId) {
  if (!mongoose.isValidObjectId(logId)) throw new AppError('NOT_FOUND');
  // Một lệnh có điều kiện: job đổi sang MISSED cùng lúc thì chỉ một bên thắng
  const log = await MedicationLog.findOneAndUpdate(
    { _id: logId, elderId: elder._id, status: 'PENDING' },
    { status: 'TAKEN', takenAt: new Date() },
    { new: true },
  );
  if (log) return toLog(log);
  const current = await MedicationLog.findOne({ _id: logId, elderId: elder._id });
  if (!current) throw new AppError('NOT_FOUND');
  if (current.status === 'MISSED') throw new AppError('MEDICATION_LOG_CLOSED');
  return toLog(current); // bấm hai lần → trả bản đã lưu
}

// ---------- API NV theo dõi ----------

// #101 GET /monitor/medication-logs?date=&status=&elderId= [P] — C21: NCT giao cho mình hoặc chưa giao cho ai
async function listForMonitor(user, query = {}) {
  if (user.role !== 'MONITOR') throw new AppError('FORBIDDEN');
  const { date, status, elderId } = query;
  check.throwIfInvalid({
    status: check.oneOf(status || null, MEDICATION_LOG_STATUS),
    elderId: !elderId || mongoose.isValidObjectId(elderId) ? null : 'Người cao tuổi không hợp lệ',
  });
  const { page, size, skip } = check.readPage(query);

  const elders = await Elder.find({ status: 'ACTIVE', $or: [{ assignedTo: user._id }, { assignedTo: null }] });
  const mine = elders.filter((e) => !elderId || e.id === elderId);
  const filter = { elderId: { $in: mine.map((e) => e._id) }, scheduledAt: readDay(date) };
  if (status) filter.status = status;
  const [items, total] = await Promise.all([
    MedicationLog.find(filter).sort({ scheduledAt: -1 }).skip(skip).limit(size),
    MedicationLog.countDocuments(filter),
  ]);

  // Tên + SĐT của NCT và người thân để nhân viên gọi điện
  const familyIds = mine.map((e) => e.familyId);
  const [families, profiles] = await Promise.all([User.find({ _id: { $in: familyIds } }), Profile.find({ userId: { $in: familyIds } })]);
  const elderOf = new Map(mine.map((e) => [e.id, e]));
  const phoneOf = new Map(families.map((u) => [u.id, u.phone]));
  const nameOf = new Map(profiles.map((p) => [p.userId.toString(), p.fullName]));
  return {
    items: items.map((l) => {
      const elder = elderOf.get(l.elderId.toString());
      const familyId = elder.familyId.toString();
      return {
        ...toLog(l),
        elderName: elder.fullName,
        elderPhone: elder.phone || null,
        familyName: nameOf.get(familyId) || null,
        familyPhone: phoneOf.get(familyId) || null,
      };
    }),
    page,
    size,
    total,
  };
}

module.exports = { list, create, update, stop, logs, today, markTaken, listForMonitor, activeOn, isDue, vnDate, vnMoment };
