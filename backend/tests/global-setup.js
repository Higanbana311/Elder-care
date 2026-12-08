// Chạy 1 lần trước mọi test: bật MongoDB tạm trong bộ nhớ, dạng replica set (đăng ký cần transaction).
// Không phụ thuộc Mongo cài trên máy. Muốn dùng Mongo khác: đặt MONGO_URI_TEST.
const { MongoMemoryReplSet } = require('mongodb-memory-server');

module.exports = async () => {
  if (process.env.MONGO_URI_TEST) return;
  const replSet = await MongoMemoryReplSet.create({ replSet: { count: 1 } });
  globalThis.__MONGO_REPLSET__ = replSet; // để global-teardown.js tắt
  process.env.MONGO_URI_TEST = replSet.getUri('eldercare_test');
};
