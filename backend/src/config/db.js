const mongoose = require('mongoose');
const env = require('./env');

async function connectDb() {
  await mongoose.connect(env.MONGO_URI);
  console.log('Đã kết nối MongoDB');
}

// true khi đang kết nối được tới MongoDB (dùng cho GET /health)
function isDbConnected() {
  return mongoose.connection.readyState === 1;
}

module.exports = { connectDb, isDbConnected };
