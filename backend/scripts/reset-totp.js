// Admin mất điện thoại xác thực (FR-03): xóa TOTP để lần đăng nhập sau quét mã QR mới.
// Chạy: npm run reset-totp -- 0900000001
const mongoose = require('mongoose');
const { connectDb } = require('../src/config/db');
const User = require('../src/models/User.model');

async function main() {
  const phone = process.argv[2];
  if (!phone) throw new Error('Cách dùng: npm run reset-totp -- <SĐT admin>');

  await connectDb();
  const result = await User.updateOne(
    { phone, role: 'ADMIN' },
    { $unset: { totpSecret: 1 }, $set: { totpEnabled: false } },
  );
  console.log(result.matchedCount ? `Đã xóa TOTP của ${phone}` : `Không có admin SĐT ${phone}`);
  await mongoose.disconnect();
}

main().catch((err) => {
  console.error(err.message);
  process.exit(1);
});
