// Chạy 1 lần sau mọi test: tắt MongoDB tạm.
module.exports = async () => {
  await globalThis.__MONGO_REPLSET__?.stop();
};
