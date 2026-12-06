// Đọc biến môi trường một chỗ. Nơi khác chỉ import từ file này, không đọc process.env trực tiếp.
// File .env được Node tự nạp (xem script "start" trong package.json).

const env = {
  PORT: Number(process.env.PORT) || 3000,
  MONGO_URI: process.env.MONGO_URI || 'mongodb://localhost:27017/eldercare?replicaSet=rs0&directConnection=true',
};

module.exports = env;
