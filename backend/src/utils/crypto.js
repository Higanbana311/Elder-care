// Mã hóa trường nhạy cảm (RTSP, hồ sơ y tế) bằng AES-256-GCM — LLD §0. Thêm băm SHA-256 và sinh mã ngẫu nhiên.
// Chuỗi lưu DB có dạng: v1:<iv>:<tag>:<ciphertext> (base64).
const crypto = require('node:crypto');
const env = require('../config/env');

const key = Buffer.from(env.FIELD_ENC_KEY, 'hex');

function encrypt(text) {
  const iv = crypto.randomBytes(12); // IV mới cho mỗi lần mã hóa
  const cipher = crypto.createCipheriv('aes-256-gcm', key, iv);
  const encrypted = Buffer.concat([cipher.update(text, 'utf8'), cipher.final()]);
  const tag = cipher.getAuthTag();
  return ['v1', iv.toString('base64'), tag.toString('base64'), encrypted.toString('base64')].join(':');
}

function decrypt(blob) {
  if (!blob.startsWith('v1:')) return blob; // dữ liệu cũ lưu trước khi có mã hóa → trả nguyên văn, không báo lỗi
  const [, iv, tag, encrypted] = blob.split(':');
  const decipher = crypto.createDecipheriv('aes-256-gcm', key, Buffer.from(iv, 'base64'));
  decipher.setAuthTag(Buffer.from(tag, 'base64'));
  return Buffer.concat([decipher.update(Buffer.from(encrypted, 'base64')), decipher.final()]).toString('utf8');
}

// Băm mã QR gắn máy / khóa thiết bị trước khi lưu DB (LLD §0: *Hash = SHA-256 hex)
function sha256(text) {
  return crypto.createHash('sha256').update(text).digest('hex');
}

// Chuỗi ngẫu nhiên an toàn, dạng base64url (dùng được trong URL / QR)
function randomToken(bytes) {
  return crypto.randomBytes(bytes).toString('base64url');
}

module.exports = { encrypt, decrypt, sha256, randomToken };
