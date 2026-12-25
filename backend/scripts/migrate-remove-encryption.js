// Chuyển dữ liệu cũ khi bỏ mã hóa ở thuốc, hồ sơ người già, hồ sơ y tế — 2026-12-25. Địa chỉ camera vẫn mã hóa, không đụng tới.
// Dừng backend trước, chạy xong mới bật bản code mới (chạy lại nhiều lần không sao: dòng đã chuyển thì bỏ qua).
//   Xem trước, không ghi gì:  node --env-file=.env scripts/migrate-remove-encryption.js --thu
//   Chuyển thật:              node --env-file=.env scripts/migrate-remove-encryption.js
// Bước 1: đọc và giải mã TẤT CẢ. Một dòng không giải mã được (sai FIELD_ENC_KEY) → báo lỗi, dừng, chưa ghi gì.
// Bước 2: ghi từng dòng.
const mongoose = require('mongoose');
const { connectDb } = require('../src/config/db');
const { decrypt } = require('../src/utils/crypto');

const ONLY_CHECK = process.argv.includes('--thu');

const isEncrypted = (value) => typeof value === 'string' && value.startsWith('v1:');
const open = (value) => (isEncrypted(value) ? decrypt(value) : value);

// Mỗi hàm nhận một dòng cũ → { $set, $unset } để sửa

// nameEnc → name, doseEnc → dose, noteEnc → note
function changeMedication(row) {
  const set = {};
  const unset = {};
  for (const field of ['name', 'dose', 'note']) {
    const oldField = field + 'Enc';
    if (!(oldField in row)) continue;
    if (row[oldField]) set[field] = open(row[oldField]);
    unset[oldField] = 1;
  }
  return { set, unset };
}

// idNumberEnc → idNumber; conditions: chuỗi "A,B" → danh sách ['A', 'B']; các ô chữ: giải mã tại chỗ
function changeElder(row) {
  const set = {};
  const unset = {};
  if ('idNumberEnc' in row) {
    set.idNumber = open(row.idNumberEnc);
    unset.idNumberEnc = 1;
  }
  if (!Array.isArray(row.conditions)) set.conditions = row.conditions ? open(row.conditions).split(',') : [];
  for (const field of ['otherCondition', 'familyHistory', 'treatment']) {
    if (isEncrypted(row[field])) set[field] = open(row[field]);
  }
  return { set, unset };
}

// exam: chuỗi mã hóa → object. Bản rất cũ chỉ có medicalHistory (một đoạn chữ) → đưa vào Kết luận
function changeRecord(row) {
  const set = {};
  const unset = {};
  if (typeof row.exam === 'string') set.exam = JSON.parse(open(row.exam));
  if ('medicalHistory' in row) {
    if (!row.exam && row.medicalHistory) set.exam = { conclusion: open(row.medicalHistory) };
    unset.medicalHistory = 1;
  }
  return { set, unset };
}

const JOBS = [
  ['medications', changeMedication],
  ['medication_logs', changeMedication],
  ['elders', changeElder],
  ['medical_records', changeRecord],
];

async function main() {
  await connectDb();
  const db = mongoose.connection.db;
  console.log(`Database: ${db.databaseName}${ONLY_CHECK ? ' (chỉ xem trước)' : ''}`);

  // Bước 1: chuẩn bị mọi thay đổi, chưa ghi
  const changes = [];
  for (const [name, change] of JOBS) {
    const rows = await db.collection(name).find().toArray();
    let count = 0;
    for (const row of rows) {
      const { set, unset } = change(row);
      const update = {};
      if (Object.keys(set).length) update.$set = set;
      if (Object.keys(unset).length) update.$unset = unset;
      if (!Object.keys(update).length) continue;
      changes.push({ name, id: row._id, update });
      count += 1;
    }
    console.log(`${name}: ${rows.length} dòng, cần chuyển ${count}`);
  }

  // Bước 2: ghi
  if (!ONLY_CHECK) {
    for (const { name, id, update } of changes) await db.collection(name).updateOne({ _id: id }, update);
    console.log(`Đã chuyển ${changes.length} dòng`);
  }
  await mongoose.disconnect();
}

main().catch((err) => {
  console.error('DỪNG, chưa chuyển hết:', err.message);
  process.exit(1);
});
