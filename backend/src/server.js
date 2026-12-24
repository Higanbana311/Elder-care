// Điểm khởi động: kết nối MongoDB rồi mở cổng.
const env = require('./config/env');
const { connectDb } = require('./config/db');
const app = require('./app');
const socket = require('./socket');
const deviceMonitor = require('./jobs/deviceMonitor');
const medicationReminder = require('./jobs/medicationReminder');
const camerasService = require('./services/cameras.service');
require('dns').setServers(['8.8.8.8', '1.1.1.1']);
async function start() {
  try {
    await connectDb();
  } catch (err) {
    console.error('Không kết nối được MongoDB:', err.message);
    process.exit(1);
  }

  const server = app.listen(env.PORT, () => {
    console.log(`Backend chạy tại http://localhost:${env.PORT}`);
  });
  socket.init(server); // Socket.IO /cms dùng chung cổng với API
  deviceMonitor.start(); // FR-33: báo mất kết nối vòng tay / máy NCT
  medicationReminder.start(); // nhắc uống thuốc, đánh dấu bỏ liều
  camerasService.syncLivePaths(); // FR-41: khai lại đường xem trực tiếp trên MediaMTX
}

start();
