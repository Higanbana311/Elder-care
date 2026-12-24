// Nghiệp vụ nhắc uống thuốc (API #94–#101). Mỗi API là một hàm, theo đúng thứ tự số API.
//
// Có 2 bảng trong database:
//   medications     = lịch thuốc.  Ví dụ: "Amlodipin, uống lúc 08:00 mỗi ngày".
//   medication_logs = từng liều.   Ví dụ: "Amlodipin, 08:00 ngày 24/12: đã uống".
//
// Ai gọi:
//   Người thân (F24, F25, F26)  → list, create, update, stop, logs
//   Máy người già (E03, E05)    → today, markTaken
//   Nhân viên theo dõi (C21)    → listForMonitor
//
// Việc tạo liều khi đến giờ nằm ở file jobs/medicationReminder.js.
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

// ---------- Ngày giờ Việt Nam ----------
// Máy chủ lưu giờ quốc tế. Giờ Việt Nam = giờ quốc tế + 7 tiếng.

const ONE_HOUR = 60 * 60 * 1000; // tính bằng mili-giây
const ONE_DAY = 24 * ONE_HOUR;

// Thời điểm → ngày Việt Nam, ví dụ "2026-12-24"
function vnDate(moment) {
  const text = new Date(moment.getTime() + 7 * ONE_HOUR).toISOString(); // "2026-12-24T08:00:00.000Z"
  return text.slice(0, 10); // 10 ký tự đầu là ngày
}

// Thời điểm → giờ Việt Nam, ví dụ "08:00"
function vnTime(moment) {
  const text = new Date(moment.getTime() + 7 * ONE_HOUR).toISOString();
  return text.slice(11, 16); // ký tự 11 đến 15 là giờ:phút
}

// Ngày + giờ Việt Nam → thời điểm. Ví dụ ("2026-12-24", "08:00") → 8 giờ sáng ngày 24
function vnMoment(date, time) {
  return new Date(`${date}T${time}:00+07:00`);
}

// ---------- Đổi dữ liệu trong database thành dữ liệu trả cho app ----------
// Tên thuốc và liều được mã hóa trong database nên phải giải mã bằng decrypt().

function toMedication(medication) {
  return {
    id: medication.id,
    elderId: medication.elderId.toString(),
    name: decrypt(medication.nameEnc),
    dose: decrypt(medication.doseEnc),
    note: readNote(medication),
    times: medication.times,
    startDate: medication.startDate,
    endDate: medication.endDate || null,
    active: medication.active,
    createdAt: medication.createdAt,
  };
}

function toLog(log) {
  return {
    id: log.id,
    medicationId: log.medicationId.toString(),
    elderId: log.elderId.toString(),
    name: decrypt(log.nameEnc),
    dose: decrypt(log.doseEnc),
    scheduledAt: log.scheduledAt,
    status: log.status,
    takenAt: log.takenAt || null,
  };
}

// Ghi chú không bắt buộc: không có thì trả null
function readNote(medication) {
  if (!medication.noteEnc) return null;
  return decrypt(medication.noteEnc);
}

// ---------- Kiểm dữ liệu người dùng nhập ----------

// Có nhập chữ, và không quá 100 ký tự
function isShortText(value) {
  if (typeof value !== 'string') return false;
  const length = value.trim().length;
  return length >= 1 && length <= 100;
}

// Ngày có thật, viết dạng "2026-12-24". Ngày bịa như "2026-02-30" → false
function isDate(value) {
  if (typeof value !== 'string') return false;
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false; // phải đúng dạng 4 số - 2 số - 2 số
  const date = new Date(value);
  if (isNaN(date)) return false;
  return date.toISOString().slice(0, 10) === value; // 30/02 bị máy đổi thành 02/03 → khác chữ ban đầu
}

// Danh sách giờ uống. Đúng → null, sai → câu báo lỗi
function checkTimes(times) {
  const message = `Chọn từ 1 đến ${C.MEDICATION_MAX_TIMES} giờ uống`;
  if (!Array.isArray(times)) return message;
  if (times.length < 1 || times.length > C.MEDICATION_MAX_TIMES) return message;

  const seen = []; // các giờ đã xét, để phát hiện giờ trùng
  for (const time of times) {
    if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(time)) return message; // phải từ "00:00" đến "23:59"
    if (seen.includes(time)) return 'Giờ uống bị trùng';
    seen.push(time);
  }
  return null;
}

// Kiểm form F25. Ô nào sai thì ghi câu lỗi của ô đó, cuối cùng báo tất cả một lần.
function checkForm(form = {}) {
  const errors = {};
  if (!isShortText(form.name)) errors.name = 'Tên thuốc bắt buộc, tối đa 100 ký tự';
  if (!isShortText(form.dose)) errors.dose = 'Liều dùng bắt buộc, tối đa 100 ký tự';
  errors.times = checkTimes(form.times);
  if (!isDate(form.startDate)) errors.startDate = 'Vui lòng chọn ngày bắt đầu';

  // Ngày kết thúc bỏ trống = uống lâu dài. Có nhập thì phải là ngày thật và không trước ngày bắt đầu.
  if (form.endDate) {
    const beforeStart = isDate(form.startDate) && form.endDate < form.startDate;
    if (!isDate(form.endDate) || beforeStart) errors.endDate = 'Ngày kết thúc phải từ ngày bắt đầu trở đi';
  }
  errors.note = check.text(form.note);

  check.throwIfInvalid(errors); // có ít nhất một câu lỗi → dừng ở đây, app hiện chữ đỏ dưới từng ô
}

// Form F25 đã kiểm xong → các trường để lưu vào bảng medications
function formToFields(form) {
  let noteEnc = null;
  if (form.note && form.note.trim() !== '') noteEnc = encrypt(form.note.trim());

  return {
    nameEnc: encrypt(form.name.trim()),
    doseEnc: encrypt(form.dose.trim()),
    noteEnc,
    times: [...form.times].sort(), // giờ sớm đứng trước
    startDate: form.startDate,
    endDate: form.endDate || null,
  };
}

// ---------- Kiểm quyền ----------

// Chỉ người thân mới được thêm, sửa, ngừng thuốc
function requireFamily(user) {
  if (user.role !== 'FAMILY') throw new AppError('FORBIDDEN');
}

// Tìm một thuốc theo id, và kiểm thuốc đó đúng là của người già mà người thân này quản lý
async function findMyMedication(user, medicationId) {
  requireFamily(user);
  if (!mongoose.isValidObjectId(medicationId)) throw new AppError('NOT_FOUND');
  const medication = await Medication.findById(medicationId);
  if (!medication) throw new AppError('NOT_FOUND');
  await canAccessElder(user, medication.elderId); // không phải người già của mình → FORBIDDEN
  return medication;
}

// ---------- Hàm dùng chung với jobs/medicationReminder.js ----------

// Các thuốc phải uống trong ngày `date`: chưa ngừng, đã tới ngày bắt đầu, chưa qua ngày kết thúc.
// filter: điều kiện thêm, ví dụ chỉ lấy thuốc của một người già.
function findMedicationsOn(date, filter = {}) {
  return Medication.find({
    ...filter,
    active: true,
    startDate: { $lte: date }, // $lte: nhỏ hơn hoặc bằng
    $or: [{ endDate: null }, { endDate: { $gte: date } }], // uống lâu dài, HOẶC ngày kết thúc từ hôm nay trở đi
  });
}

// Bây giờ (now) có phải lúc nhắc liều `scheduledAt` không?
function isDue(medication, scheduledAt, now) {
  const minutesLate = (now - scheduledAt) / 60000; // trễ bao nhiêu phút so với giờ uống
  if (minutesLate < 0) return false; // chưa tới giờ
  if (minutesLate >= C.MEDICATION_MISSED_MINUTES) return false; // trễ quá 30 phút thì thôi
  if (scheduledAt < medication.updatedAt) return false; // thuốc lưu lúc 8:10 thì không nhắc giờ 8:00
  return true;
}

// ---------- Người thân ----------

// #94 GET /elders/:id/medications — danh sách thuốc (F24). Nhân viên theo dõi cũng xem được.
async function list(user, elderId) {
  const elder = await canAccessElder(user, elderId);
  // Thuốc đang uống xếp trước, thuốc đã ngừng xếp sau; cùng loại thì thuốc mới thêm xếp trước
  const medications = await Medication.find({ elderId: elder._id }).sort({ active: -1, createdAt: -1 });
  return medications.map(toMedication);
}

// #95 POST /elders/:id/medications — thêm thuốc (F25)
async function create(user, elderId, form) {
  requireFamily(user);
  const elder = await canAccessElder(user, elderId);
  checkForm(form);

  const fields = formToFields(form);
  const medication = await Medication.create({ ...fields, elderId: elder._id, createdBy: user._id });
  return toMedication(medication);
}

// #96 PUT /medications/:id — sửa thuốc (F25)
async function update(user, medicationId, form) {
  const medication = await findMyMedication(user, medicationId);
  if (!medication.active) throw new AppError('MEDICATION_STOPPED'); // đã ngừng thì không sửa được
  checkForm(form);

  medication.set(formToFields(form));
  await medication.save();
  return toMedication(medication);
}

// #97 POST /medications/:id/stop — bấm "Ngừng thuốc" (F24)
async function stop(user, medicationId) {
  const medication = await findMyMedication(user, medicationId);
  medication.active = false;
  await medication.save();
  // Xóa các liều đang chờ uống, để không báo "bỏ liều" nhầm. Liều đã uống / đã bỏ vẫn giữ làm lịch sử.
  await MedicationLog.deleteMany({ medicationId: medication._id, status: 'PENDING' });
  return toMedication(medication);
}

// Các liều có giờ uống nằm trong một ngày → điều kiện tìm trong database. Không gửi ngày = hôm nay.
function inDay(date) {
  if (date && !isDate(date)) check.throwIfInvalid({ date: 'Ngày không hợp lệ' });
  const start = vnMoment(date || vnDate(new Date()), '00:00');
  const end = new Date(start.getTime() + ONE_DAY);
  return { $gte: start, $lt: end }; // từ 00:00 hôm đó đến trước 00:00 hôm sau
}

// #98 GET /elders/:id/medication-logs?date=2026-12-24 — lịch sử uống một ngày (F26)
async function logs(user, elderId, { date } = {}) {
  const elder = await canAccessElder(user, elderId);
  const items = await MedicationLog.find({ elderId: elder._id, scheduledAt: inDay(date) }).sort({ scheduledAt: 1 });
  return items.map(toLog);
}

// ---------- Máy người già ----------

// #99 GET /device/medications/today — thuốc hôm nay (E05).
// Ghép 2 loại: liều ĐÃ tới giờ (có sẵn trong medication_logs) và liều CHƯA tới giờ (tính từ lịch thuốc).
async function today(elder, now = new Date()) {
  const date = vnDate(now);
  const startOfDay = vnMoment(date, '00:00');
  const medications = await findMedicationsOn(date, { elderId: elder._id });
  const items = [];

  // Bước 1: liều đã tới giờ của hôm nay. Lấy thêm liều còn chờ của tối qua (ví dụ 23:50) để qua nửa đêm vẫn bấm được.
  const doses = await MedicationLog.find({
    elderId: elder._id,
    $or: [{ scheduledAt: { $gte: startOfDay } }, { status: 'PENDING' }],
  });
  for (const dose of doses) {
    const medication = medications.find((m) => m.id === dose.medicationId.toString());
    items.push({
      logId: dose.id,
      medicationId: dose.medicationId.toString(),
      name: decrypt(dose.nameEnc),
      dose: decrypt(dose.doseEnc),
      note: medication ? readNote(medication) : null,
      status: dose.status, // PENDING, TAKEN hoặc MISSED
      at: dose.scheduledAt,
    });
  }

  // Bước 2: liều chưa tới giờ. Trạng thái UPCOMING chỉ để hiện trên màn hình, không lưu trong database.
  for (const medication of medications) {
    for (const time of medication.times) {
      const at = vnMoment(date, time);
      const alreadyAdded = items.some((item) => item.medicationId === medication.id && item.at.getTime() === at.getTime());
      if (alreadyAdded) continue; // đã có ở bước 1

      // isDue: vừa tới giờ nhưng job chưa kịp tạo liều (chờ tối đa 1 phút) → vẫn hiện
      if (at > now || isDue(medication, at, now)) {
        items.push({
          logId: null,
          medicationId: medication.id,
          name: decrypt(medication.nameEnc),
          dose: decrypt(medication.doseEnc),
          note: readNote(medication),
          status: 'UPCOMING',
          at,
        });
      }
    }
  }

  // Bước 3: xếp giờ sớm lên trước, rồi đổi thời điểm `at` thành chữ "08:00" cho app hiện
  items.sort((a, b) => a.at - b.at);
  for (const item of items) {
    item.time = vnTime(item.at);
    delete item.at;
  }
  return items;
}

// #100 POST /device/medication-logs/:id/taken — người già bấm "Đã uống" (E05)
async function markTaken(elder, logId) {
  if (!mongoose.isValidObjectId(logId)) throw new AppError('NOT_FOUND');

  // Chỉ đổi khi liều còn đang chờ (PENDING). Tìm và đổi trong cùng một lệnh để không đụng với job đang đổi sang MISSED.
  const updated = await MedicationLog.findOneAndUpdate(
    { _id: logId, elderId: elder._id, status: 'PENDING' }, // tìm dòng này
    { status: 'TAKEN', takenAt: new Date() }, // đổi thành thế này
    { new: true }, // trả về dòng sau khi đổi
  );
  if (updated) return toLog(updated);

  // Không đổi được → xem vì sao
  const log = await MedicationLog.findOne({ _id: logId, elderId: elder._id });
  if (!log) throw new AppError('NOT_FOUND'); // không có liều này, hoặc là của người khác
  if (log.status === 'MISSED') throw new AppError('MEDICATION_LOG_CLOSED'); // đã quá 30 phút
  return toLog(log); // đã uống rồi, bấm lần hai → giữ giờ uống lần đầu
}

// ---------- Nhân viên theo dõi ----------

// #101 GET /monitor/medication-logs?date=&status=&elderId=&page=&size= — bảng uống thuốc (C21)
async function listForMonitor(user, query = {}) {
  if (user.role !== 'MONITOR') throw new AppError('FORBIDDEN');

  // Bước 1: kiểm các ô lọc
  const { date, status, elderId } = query;
  const errors = {};
  if (status) errors.status = check.oneOf(status, MEDICATION_LOG_STATUS);
  if (elderId && !mongoose.isValidObjectId(elderId)) errors.elderId = 'Người cao tuổi không hợp lệ';
  check.throwIfInvalid(errors);
  const { page, size, skip } = check.readPage(query);

  // Bước 2: những người già nhân viên này được xem = giao cho mình, hoặc chưa giao cho ai
  const elderFilter = { status: 'ACTIVE', assignedTo: { $in: [user._id, null] } };
  if (elderId) elderFilter._id = elderId;
  const elders = await Elder.find(elderFilter);

  // Bước 3: các liều của những người già đó, giờ mới nhất trước
  const logFilter = { elderId: { $in: elders.map((elder) => elder._id) }, scheduledAt: inDay(date) };
  if (status) logFilter.status = status;
  const doses = await MedicationLog.find(logFilter).sort({ scheduledAt: -1 }).skip(skip).limit(size);
  const total = await MedicationLog.countDocuments(logFilter);

  // Bước 4: lấy số điện thoại (bảng users) và họ tên (bảng profiles) của người thân
  const familyIds = elders.map((elder) => elder.familyId);
  const users = await User.find({ _id: { $in: familyIds } });
  const profiles = await Profile.find({ userId: { $in: familyIds } });

  // Bước 5: ghép tên và số điện thoại vào từng liều, để nhân viên gọi điện
  const items = [];
  for (const dose of doses) {
    const elder = elders.find((e) => e.id === dose.elderId.toString());
    const family = users.find((u) => u.id === elder.familyId.toString());
    const profile = profiles.find((p) => p.userId.toString() === elder.familyId.toString());
    items.push({
      ...toLog(dose),
      elderName: elder.fullName,
      elderPhone: elder.phone || null,
      familyName: profile ? profile.fullName : null,
      familyPhone: family ? family.phone : null,
    });
  }
  return { items, page, size, total };
}

module.exports = { list, create, update, stop, logs, today, markTaken, listForMonitor, findMedicationsOn, isDue, vnDate, vnMoment };
