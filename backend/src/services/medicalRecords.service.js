// Nghiệp vụ hồ sơ y tế: FR-11 (người thân thêm / sửa / xóa; NV theo dõi được giao chỉ xem — FR-42).
// Mỗi bản ghi = một lần khám sức khỏe theo Giấy khám sức khỏe Mẫu số 03 (mục I–IV).
// api-spec #18–#21. Kết quả khám mã hóa AES khi lưu (NFR-13); tệp trên Cloudinary, trả URL có chữ ký (QT-16).
const mongoose = require('mongoose');
const MedicalRecord = require('../models/MedicalRecord.model');
const { AppError } = require('../utils/errors');
const { HEALTH_CLASSES } = require('../utils/enums');
const { canAccessElder } = require('../utils/access');
const { encrypt, decrypt } = require('../utils/crypto');
const media = require('../utils/media');
const check = require('../utils/validators');

// ---------- Hàm phụ ----------

function requireFamily(user) {
  if (user.role !== 'FAMILY') throw new AppError('FORBIDDEN');
}

// I. Khám thể lực: ô số và khoảng hợp lệ
const EXAM_NUMBERS = {
  height: [50, 250], // chiều cao, cm
  weight: [20, 250], // cân nặng, kg
  pulse: [20, 250], // mạch, lần/phút
  bpSys: [50, 300], // huyết áp tâm thu, mmHg
  bpDia: [30, 200], // huyết áp tâm trương, mmHg
};
// Ô chữ (không bắt buộc, ≤ 1000 ký tự)
const EXAM_TEXTS = [
  'place', // nơi khám
  // II. Khám lâm sàng
  'circulatory', // tuần hoàn
  'respiratory', // hô hấp
  'digestive', // tiêu hóa
  'urogenital', // thận - tiết niệu - sinh dục
  'endocrine', // nội tiết
  'musculoskeletal', // cơ - xương - khớp
  'neuro', // thần kinh
  'mental', // tâm thần
  'surgery', // ngoại khoa
  'skin', // da liễu
  'eye', // mắt: thị lực, bệnh về mắt
  'ent', // tai - mũi - họng
  'dental', // răng - hàm - mặt
  // III. Khám cận lâm sàng
  'bloodCount', // huyết học (tổng phân tích tế bào máu)
  'glucose', // đường máu
  'urea',
  'creatinine',
  'got', // ASAT (GOT)
  'gpt', // ALAT (GPT)
  'urine', // xét nghiệm nước tiểu
  'xray', // X-quang tim phổi
  'otherTests', // cận lâm sàng khác
  // IV. Kết luận
  'conclusion', // tình trạng sức khỏe, bệnh tật
];

// BMI = cân nặng / (chiều cao m)², làm tròn 1 số lẻ
function bmiOf({ height, weight }) {
  return height && weight ? Math.round((weight / (height / 100) ** 2) * 10) / 10 : null;
}

function readExam(r) {
  if (r.exam) return JSON.parse(decrypt(r.exam));
  // shortcut: bản ghi tạo trước khi đổi sang Mẫu số 03 chỉ có 1 đoạn chữ → hiện ở Kết luận; bỏ khi DB hết bản cũ
  const legacy = r.get('medicalHistory');
  return legacy ? { conclusion: decrypt(legacy) } : {};
}

// MedicalRecord (api-spec §1.5): mọi trường kết quả đều có mặt, ô bỏ trống = null; bmi tính sẵn
function toRecord(r) {
  const exam = readExam(r);
  const out = { id: r.id, elderId: r.elderId.toString(), recordDate: r.recordDate.toISOString().slice(0, 10) };
  for (const key of [...Object.keys(EXAM_NUMBERS), ...EXAM_TEXTS, 'healthClass']) out[key] = exam[key] ?? null;
  out.bmi = bmiOf(exam);
  out.file = r.file
    ? { url: media.signedUrl(r.file), format: r.file.format, bytes: r.file.bytes, originalName: r.file.originalName }
    : null;
  out.createdAt = r.createdAt;
  return out;
}

// Kiểm form F09 (multipart nên mọi trường là chuỗi, ô trống gửi ""). Ngày khám bỏ trống = hôm nay.
// hasFile = bản ghi sẽ có tệp sau khi lưu; không có tệp thì phải nhập ít nhất một kết quả.
function readInput(body = {}, file, hasFile) {
  const errors = {
    recordDate: check.pastDate(body.recordDate || null),
    file: check.medicalFile(file),
    healthClass: check.oneOf(body.healthClass || null, HEALTH_CLASSES),
  };
  const exam = {};
  for (const [key, [min, max]] of Object.entries(EXAM_NUMBERS)) {
    const raw = body[key];
    if (raw === undefined || raw === null || raw === '') continue;
    const n = Number(String(raw).replace(',', '.')); // người Việt hay gõ 52,5
    if (Number.isFinite(n) && n >= min && n <= max) exam[key] = n;
    else errors[key] = `Nhập số từ ${min} đến ${max}`;
  }
  for (const key of EXAM_TEXTS) {
    errors[key] = check.text(body[key]);
    if (typeof body[key] === 'string' && body[key].trim()) exam[key] = body[key].trim();
  }
  if (body.healthClass) exam.healthClass = body.healthClass;
  const hasResult = Object.keys(exam).some((key) => key !== 'place');
  if (!hasResult && !hasFile) errors.exam = 'Nhập ít nhất một kết quả khám hoặc đính kèm ảnh giấy khám';
  check.throwIfInvalid(errors);
  return {
    exam: encrypt(JSON.stringify(exam)),
    recordDate: body.recordDate || new Date().toISOString().slice(0, 10),
  };
}

// Tải tệp lên trước khi ghi DB (LLD §3); thư mục theo NCT
async function uploadFile(file, elderId) {
  const saved = await media.upload(file.buffer, { folder: 'eldercare/medical/' + elderId });
  return { ...saved, originalName: file.originalname };
}

// Bản ghi + kiểm quyền theo NCT của bản ghi
async function findRecord(user, recordId) {
  if (!mongoose.isValidObjectId(recordId)) throw new AppError('NOT_FOUND');
  const record = await MedicalRecord.findById(recordId);
  if (!record) throw new AppError('NOT_FOUND');
  await canAccessElder(user, record.elderId);
  return record;
}

// ---------- API ----------

// #18 GET /elders/:id/medical-records — người thân hoặc NV theo dõi được giao; lần khám mới trước
async function list(user, elderId) {
  const elder = await canAccessElder(user, elderId);
  const records = await MedicalRecord.find({ elderId: elder._id }).sort({ recordDate: -1, createdAt: -1 });
  return records.map(toRecord);
}

// #19 POST /elders/:id/medical-records (multipart: recordDate?, các ô kết quả khám, file?)
async function create(user, elderId, body, file) {
  requireFamily(user);
  const elder = await canAccessElder(user, elderId);
  const data = readInput(body, file, !!file);
  const saved = file ? await uploadFile(file, elder.id) : null;
  try {
    const record = await MedicalRecord.create({ ...data, elderId: elder._id, file: saved, createdBy: user._id });
    return toRecord(record);
  } catch (err) {
    if (saved) await media.destroy(saved); // ghi DB lỗi → không để tệp mồ côi
    throw err;
  }
}

// #20 PUT /medical-records/:id — gửi đủ trường như #19; file mới thay tệp cũ, removeFile=true bỏ tệp
async function update(user, recordId, body = {}, file) {
  requireFamily(user);
  const record = await findRecord(user, recordId);
  const dropFile = body.removeFile === 'true';
  record.set(readInput(body, file, !!file || (!!record.file && !dropFile)));
  const oldFile = record.file && (file || dropFile) ? record.file : null;
  const saved = file ? await uploadFile(file, record.elderId.toString()) : null;
  if (file || dropFile) record.file = saved;
  try {
    await record.save();
  } catch (err) {
    if (saved) await media.destroy(saved);
    throw err;
  }
  if (oldFile) await media.destroy(oldFile); // xóa tệp cũ sau khi DB đã đổi
  return toRecord(record);
}

// #21 DELETE /medical-records/:id — xóa bản ghi rồi xóa tệp
async function remove(user, recordId) {
  requireFamily(user);
  const record = await findRecord(user, recordId);
  await record.deleteOne();
  if (record.file) await media.destroy(record.file);
}

// QT-12: xóa hồ sơ NCT thì xóa luôn hồ sơ y tế (gọi từ elders.service)
async function removeAllOfElder(elderId) {
  const records = await MedicalRecord.find({ elderId });
  await MedicalRecord.deleteMany({ elderId });
  for (const r of records) if (r.file) await media.destroy(r.file);
}

module.exports = { list, create, update, remove, removeAllOfElder };
