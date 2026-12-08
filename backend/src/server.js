// Điểm khởi động: kết nối MongoDB rồi mở cổng.
const env = require('./config/env');
const { connectDb } = require('./config/db');
const app = require('./app');
const socket = require('./socket');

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
}

start();
