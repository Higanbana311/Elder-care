// Tạo dữ liệu mẫu cho bản demo. Chạy: npm run seed
// Chạy lại nhiều lần không sao: tài khoản / gói đã có thì bỏ qua.
// Người thân (FAMILY) tự đăng ký trên app nên không tạo ở đây.
const argon2 = require('argon2');
const mongoose = require('mongoose');
const { connectDb } = require('../src/config/db');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const ServicePackage = require('../src/models/ServicePackage.model');

// Mật khẩu chung của tài khoản mẫu — chỉ dùng cho demo
const DEMO_PASSWORD = 'Demo12345';

const DEMO_USERS = [
  { phone: '0900000001', role: 'ADMIN', fullName: 'Quản trị viên' },
  { phone: '0900000002', role: 'MONITOR', fullName: 'Nhân viên theo dõi' },
  { phone: '0900000003', role: 'RESPONDER', fullName: 'Nhân viên hiện trường', availability: 'BUSY' },
];

// Gói bán mẫu (giá do nhóm đặt — BRD A-06). Admin sửa ở CMS (FR-62).
const DEMO_PACKAGES = [
  { name: 'Basic 1 tháng', tier: 'BASIC', durationDays: 30, price: 99000, description: 'Camera AI phát hiện ngã + SOS, trung tâm xử lý sự cố' },
  { name: 'Basic 3 tháng', tier: 'BASIC', durationDays: 90, price: 279000, description: 'Như Basic 1 tháng, rẻ hơn 6%' },
  { name: 'Advanced 1 tháng', tier: 'ADVANCED', durationDays: 30, price: 199000, description: 'Basic + vòng tay: nhịp tim, SpO2, phát hiện ngã, nút SOS' },
  { name: 'Advanced 3 tháng', tier: 'ADVANCED', durationDays: 90, price: 559000, description: 'Như Advanced 1 tháng, rẻ hơn 6%' },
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

  // Gói: chỉ tạo khi chưa có gói nào (không ghi đè gói Admin đã sửa)
  if ((await ServicePackage.countDocuments()) === 0) {
    await ServicePackage.insertMany(DEMO_PACKAGES);
    console.log(`Đã tạo ${DEMO_PACKAGES.length} gói dịch vụ mẫu`);
  } else {
    console.log('Bỏ qua gói dịch vụ: đã có');
  }

  await mongoose.disconnect();
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
