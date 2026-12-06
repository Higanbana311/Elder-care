// Đọc biến môi trường một chỗ. Nơi khác chỉ import từ file này, không đọc process.env trực tiếp.
// File .env được Node tự nạp (xem script "start" trong package.json).

function required(name) {
  const value = process.env[name];
  if (!value) throw new Error(`Thiếu biến môi trường ${name} (xem .env.example)`);
  return value;
}

const env = {
  PORT: Number(process.env.PORT) || 3000,
  MONGO_URI: process.env.MONGO_URI || 'mongodb://localhost:27017/eldercare?replicaSet=rs0&directConnection=true',
  JWT_SECRET: required('JWT_SECRET'),
  FIELD_ENC_KEY: required('FIELD_ENC_KEY'), // 64 ký tự hex = khóa AES 32 byte
};

module.exports = env;
