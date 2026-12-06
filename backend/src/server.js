// Điểm khởi động: kết nối MongoDB rồi mở cổng.
const env = require('./config/env');
const { connectDb } = require('./config/db');
const app = require('./app');

async function start() {
  try {
    await connectDb();
  } catch (err) {
    console.error('Không kết nối được MongoDB:', err.message);
    process.exit(1);
  }

  app.listen(env.PORT, () => {
    console.log(`Backend chạy tại http://localhost:${env.PORT}`);
  });
}

start();
