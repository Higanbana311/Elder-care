// Tạo dữ liệu mẫu cho bản demo. Chạy: npm run seed
// Chạy lại nhiều lần không sao: tài khoản / gói đã có thì bỏ qua.
// Có 1 người thân mẫu kèm 1 NCT (nhóm máu, danh sách bệnh, hồ sơ y tế) để thử F06, F08, C05, C07, R02.
const argon2 = require('argon2');
const mongoose = require('mongoose');
const { connectDb } = require('../src/config/db');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const ServicePackage = require('../src/models/ServicePackage.model');
const Elder = require('../src/models/Elder.model');
const eldersService = require('../src/services/elders.service');
const medicalRecordsService = require('../src/services/medicalRecords.service');

// Mật khẩu chung của tài khoản mẫu — chỉ dùng cho demo
const DEMO_PASSWORD = 'Demo12345';

const DEMO_USERS = [
  { phone: '0900000001', role: 'ADMIN', fullName: 'Quản trị viên' },
  { phone: '0900000002', role: 'MONITOR', fullName: 'Nhân viên theo dõi' },
  { phone: '0900000003', role: 'RESPONDER', fullName: 'Nhân viên hiện trường', availability: 'BUSY' },
  { phone: '0900000004', role: 'FAMILY', fullName: 'Người thân mẫu' },
];

// NCT mẫu của người thân 0900000004, giao cho NV theo dõi 0900000002
const DEMO_ELDER = {
  fullName: 'Nguyễn Thị Hoa',
  dob: '1948-03-15',
  gender: 'FEMALE',
  address: '12 Lê Lợi, Quận 1, TP.HCM',
  phone: '0912000009',
  note: 'Hay quên, đi lại chậm',
  bloodType: 'O',
  conditions: ['HYPERTENSION', 'DIABETES', 'FAINTING'],
};
const DEMO_RECORDS = [
  { type: 'ALLERGY', medicalHistory: 'Dị ứng penicillin: nổi mẩn, khó thở', recordDate: '2020-05-10' },
  { type: 'CHRONIC', medicalHistory: 'Tăng huyết áp từ 2015, đái tháo đường type 2 từ 2018', recordDate: '2018-09-01' },
  { type: 'MEDICATION', medicalHistory: 'Amlodipin 5 mg: 1 viên sáng · Metformin 500 mg: 1 viên sau ăn tối', recordDate: '2026-11-20' },
  {
    type: 'CHECKUP',
    medicalHistory: 'Khám định kỳ: huyết áp 150/90 mmHg, mạch 82, BMI 23,5, đường máu 8,2 mmol/L. Phân loại sức khỏe: loại III',
    recordDate: '2026-11-20',
  },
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

  // NCT mẫu: chỉ tạo khi người thân mẫu chưa có NCT nào
  const family = await User.findOne({ phone: '0900000004' });
  if (await Elder.exists({ familyId: family._id })) {
    console.log('Bỏ qua NCT mẫu: đã có');
  } else {
    const elder = await eldersService.create(family, DEMO_ELDER);
    for (const r of DEMO_RECORDS) await medicalRecordsService.create(family, elder.id, r, null);
    const monitor = await User.findOne({ phone: '0900000002' });
    await Elder.updateOne({ _id: elder.id }, { assignedTo: monitor._id });
    console.log(`Đã tạo NCT mẫu ${DEMO_ELDER.fullName} + ${DEMO_RECORDS.length} hồ sơ y tế, giao cho 0900000002`);
  }

  await mongoose.disconnect();
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
