// Tạo dữ liệu mẫu cho bản demo. Chạy: npm run seed
// Chạy lại nhiều lần không sao: tài khoản đã có thì bỏ qua.
// Người thân (FAMILY) tự đăng ký trên app nên không tạo ở đây.
const argon2 = require('argon2');
const mongoose = require('mongoose');
const { connectDb } = require('../src/config/db');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');

// Mật khẩu chung của tài khoản mẫu — chỉ dùng cho demo
const DEMO_PASSWORD = 'Demo12345';

const DEMO_USERS = [
  { phone: '0900000001', role: 'ADMIN', fullName: 'Quản trị viên' },
  { phone: '0900000002', role: 'MONITOR', fullName: 'Nhân viên theo dõi' },
  { phone: '0900000003', role: 'RESPONDER', fullName: 'Nhân viên hiện trường', availability: 'BUSY' },
];

async function main() {
  await connectDb();
  const passwordHash = await argon2.hash(DEMO_PASSWORD);

  for (const item of DEMO_USERS) {
    const existing = await User.findOne({ phone: item.phone });
    if (existing) {
      console.log(`Bỏ qua ${item.phone} (${item.role}): đã có`);
      continue;
    }
    const user = await User.create({
      phone: item.phone,
      passwordHash,
      role: item.role,
      availability: item.availability,
    });
    await Profile.create({ userId: user._id, fullName: item.fullName });
    console.log(`Đã tạo ${item.phone} (${item.role}), mật khẩu ${DEMO_PASSWORD}`);
  }

  await mongoose.disconnect();
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
