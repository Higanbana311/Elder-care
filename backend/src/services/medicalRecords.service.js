// Nghiệp vụ hồ sơ y tế: FR-11 (người thân thêm / sửa / xóa; NV theo dõi được giao chỉ xem — FR-42).
// api-spec #18–#21. Nội dung mã hóa AES khi lưu (NFR-13); tệp trên Cloudinary, trả URL có chữ ký (QT-16).
const mongoose = require('mongoose');
const MedicalRecord = require('../models/MedicalRecord.model');
const { AppError } = require('../utils/errors');
const { MEDICAL_TYPES } = require('../utils/enums');
const { canAccessElder } = require('../utils/access');
const { encrypt, decrypt } = require('../utils/crypto');
const media = require('../utils/media');
const check = require('../utils/validators');

// ---------- Hàm phụ ----------

function requireFamily(user) {
  if (user.role !== 'FAMILY') throw new AppError('FORBIDDEN');
}

// MedicalRecord (api-spec §1.5)
function toRecord(r) {
  return {
    id: r.id,
    elderId: r.elderId.toString(),
    type: r.type,
    medicalHistory: decrypt(r.medicalHistory),
    recordDate: r.recordDate.toISOString().slice(0, 10),
    file: r.file
      ? { url: media.signedUrl(r.file), format: r.file.format, bytes: r.file.bytes, originalName: r.file.originalName }
      : null,
    createdAt: r.createdAt,
  };
}

// Kiểm form F09 (multipart nên mọi trường là chuỗi). Ngày ghi nhận bỏ trống = hôm nay.
function readInput({ type, medicalHistory, recordDate } = {}, file) {
  check.throwIfInvalid({
    type: type ? check.oneOf(type, MEDICAL_TYPES) : 'Vui lòng chọn loại',
    medicalHistory: check.requiredText(medicalHistory),
    recordDate: check.pastDate(recordDate || null),
    file: check.medicalFile(file),
  });
  return {
    type,
    medicalHistory: encrypt(medicalHistory.trim()),
    recordDate: recordDate || new Date().toISOString().slice(0, 10),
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

// #18 GET /elders/:id/medical-records?type= — người thân hoặc NV theo dõi được giao; ngày ghi nhận mới trước
async function list(user, elderId, { type } = {}) {
  check.throwIfInvalid({ type: check.oneOf(type || null, MEDICAL_TYPES) });
  const elder = await canAccessElder(user, elderId);
  const filter = { elderId: elder._id };
  if (type) filter.type = type;
  const records = await MedicalRecord.find(filter).sort({ recordDate: -1, createdAt: -1 });
  return records.map(toRecord);
}

// #19 POST /elders/:id/medical-records (multipart: type, medicalHistory, recordDate?, file?)
async function create(user, elderId, body, file) {
  requireFamily(user);
  const elder = await canAccessElder(user, elderId);
  const data = readInput(body, file);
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
  record.set(readInput(body, file));
  const oldFile = record.file && (file || body.removeFile === 'true') ? record.file : null;
  const saved = file ? await uploadFile(file, record.elderId.toString()) : null;
  if (file || body.removeFile === 'true') record.file = saved;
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
