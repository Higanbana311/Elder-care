// Tạo dữ liệu mẫu cho bản demo.
//   npm run seed        — thêm dữ liệu mẫu còn thiếu; chạy lại nhiều lần không sao (đã có thì bỏ qua)
//   npm run seed:reset  — XÓA SẠCH database rồi tạo lại từ đầu. Dừng backend trước, chạy xong mới bật lại
//                         (backend đang chạy có thể ghi vào collection vừa xóa trước khi seed tạo lại đúng kiểu).
// Mật khẩu mọi tài khoản mẫu: Demo12345
const argon2 = require('argon2');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const mongoose = require('mongoose');
const { connectDb } = require('../src/config/db');
const C = require('../src/config/constants');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const ServicePackage = require('../src/models/ServicePackage.model');
const Elder = require('../src/models/Elder.model');
const Subscription = require('../src/models/Subscription.model');
const Payment = require('../src/models/Payment.model');
const Wearable = require('../src/models/Wearable.model');
const eldersService = require('../src/services/elders.service');
const medicalRecordsService = require('../src/services/medicalRecords.service');
const wearablesService = require('../src/services/wearables.service');

const RESET = process.argv.includes('--reset');
const DAY = 86400000;

// Mật khẩu chung của tài khoản mẫu — chỉ dùng cho demo
const DEMO_PASSWORD = 'Demo12345';

// ---------- Tài khoản ----------
// 0900000001–04 giữ như cũ (tài liệu test dùng các số này). Số 05–09 là nhân viên thêm, 10–16 là người thân thêm.
const DEMO_USERS = [
  { phone: '0900000001', role: 'ADMIN', fullName: 'Quản trị viên' },
  { phone: '0900000002', role: 'MONITOR', fullName: 'Nhân viên theo dõi' },
  { phone: '0900000003', role: 'RESPONDER', fullName: 'Nhân viên hiện trường', availability: 'BUSY' },
  { phone: '0900000004', role: 'FAMILY', fullName: 'Người thân mẫu' },

  { phone: '0900000005', role: 'MONITOR', fullName: 'Lê Văn Minh' },
  { phone: '0900000006', role: 'MONITOR', fullName: 'Phạm Thu Trang' },
  { phone: '0900000007', role: 'RESPONDER', fullName: 'Võ Thành Nam', availability: 'AVAILABLE' },
  { phone: '0900000008', role: 'RESPONDER', fullName: 'Đặng Quốc Huy', availability: 'AVAILABLE' },
  { phone: '0900000009', role: 'RESPONDER', fullName: 'Bùi Văn Tâm', availability: 'BUSY' },

  { phone: '0900000010', role: 'FAMILY', fullName: 'Trần Văn Bình' },
  { phone: '0900000011', role: 'FAMILY', fullName: 'Lê Thị Thu' },
  { phone: '0900000012', role: 'FAMILY', fullName: 'Phạm Minh Tuấn' },
  { phone: '0900000013', role: 'FAMILY', fullName: 'Hoàng Thị Ngọc' },
  { phone: '0900000014', role: 'FAMILY', fullName: 'Đỗ Quang Vinh' }, // tài khoản mới, chưa thêm NCT
  { phone: '0900000015', role: 'FAMILY', fullName: 'Ngô Thị Hạnh' },
  { phone: '0900000016', role: 'FAMILY', fullName: 'Vũ Đức Long', status: 'LOCKED', lockReason: 'Tài khoản mẫu bị khóa (thử mở khóa ở CMS)' },
];

// ---------- NCT ----------
// family = SĐT người thân, monitor = SĐT NV theo dõi được giao (null = chưa phân công),
// plan = gói đã mua { pkg: tên gói, startedDaysAgo } (bỏ trống = chưa mua gói), records = hồ sơ y tế
const DEMO_ELDERS = [
  {
    family: '0900000004',
    monitor: '0900000002',
    data: {
      fullName: 'Nguyễn Thị Hoa',
      dob: '1948-03-15',
      gender: 'FEMALE',
      address: '12 Lê Lợi, Quận 1, TP.HCM',
      phone: '0912000009',
      note: 'Hay quên, đi lại chậm. Dị ứng penicillin',
      idNumber: '079148000123',
      bloodType: 'O',
      conditions: ['HYPERTENSION', 'DIABETES', 'FAINTING'],
      otherCondition: 'Thoái hóa khớp gối',
      familyHistory: 'Mẹ bị tai biến mạch máu não',
      treatment: 'Amlodipin 5 mg: 1 viên sáng · Metformin 500 mg: 1 viên sau ăn tối',
    },
    // Các lần khám mẫu theo Giấy khám sức khỏe Mẫu số 03 (ô số gửi dạng chuỗi như form F09)
    records: [
      {
        recordDate: '2026-05-12',
        place: 'Trạm y tế phường Bến Nghé',
        height: '152',
        weight: '55',
        pulse: '78',
        bpSys: '140',
        bpDia: '85',
        glucose: '7,6 mmol/L',
        conclusion: 'Tăng huyết áp, đái tháo đường type 2 đang điều trị',
        healthClass: 'III',
      },
      {
        recordDate: '2026-11-20',
        place: 'Bệnh viện Nhân dân 115',
        height: '152',
        weight: '54.5',
        pulse: '82',
        bpSys: '150',
        bpDia: '90',
        circulatory: 'Nhịp tim đều, không âm thổi',
        musculoskeletal: 'Thoái hóa khớp gối 2 bên',
        eye: 'Không kính: MP 6/10, MT 5/10',
        glucose: '8,2 mmol/L',
        creatinine: '98 µmol/L',
        xray: 'Tim phổi bình thường',
        conclusion: 'Tăng huyết áp độ 1, đái tháo đường type 2 kiểm soát chưa tốt',
        healthClass: 'III',
      },
    ],
  },
  {
    family: '0900000010',
    monitor: '0900000002',
    plan: { pkg: 'Advanced 3 tháng', startedDaysAgo: 20 },
    data: {
      fullName: 'Trần Văn Lộc',
      dob: '1945-08-02',
      gender: 'MALE',
      address: '45 Nguyễn Trãi, Quận 5, TP.HCM',
      phone: '0912000010',
      note: 'Sống một mình, con trai ghé buổi tối',
      bloodType: 'A',
      conditions: ['HEART', 'HYPERTENSION'],
      treatment: 'Aspirin 81 mg: 1 viên sáng',
    },
    records: [
      {
        recordDate: '2026-09-03',
        place: 'Bệnh viện Chợ Rẫy',
        height: '165',
        weight: '62',
        pulse: '88',
        bpSys: '145',
        bpDia: '88',
        circulatory: 'Rung nhĩ, đang theo dõi',
        conclusion: 'Bệnh tim thiếu máu cục bộ, tăng huyết áp',
        healthClass: 'IV',
      },
    ],
  },
  {
    family: '0900000011',
    monitor: '0900000005',
    plan: { pkg: 'Basic 1 tháng', startedDaysAgo: 10 },
    data: {
      fullName: 'Lê Văn Hùng',
      dob: '1950-01-20',
      gender: 'MALE',
      address: '8 Trần Hưng Đạo, Ninh Kiều, Cần Thơ',
      bloodType: 'B',
      conditions: ['STROKE'],
      otherCondition: 'Yếu nửa người trái sau tai biến 2024',
    },
  },
  {
    family: '0900000011',
    monitor: '0900000005',
    data: {
      fullName: 'Phạm Thị Lan',
      dob: '1953-06-11',
      gender: 'FEMALE',
      address: '8 Trần Hưng Đạo, Ninh Kiều, Cần Thơ',
      conditions: ['EYE', 'SLEEP'],
    },
  },
  {
    family: '0900000012',
    monitor: null, // có gói nhưng chưa phân công — hiện ở danh sách "chưa phân công" của mọi NV theo dõi
    plan: { pkg: 'Basic 3 tháng', startedDaysAgo: 3 },
    data: {
      fullName: 'Phạm Văn Đức',
      dob: '1942-12-25',
      gender: 'MALE',
      address: '102 Bạch Đằng, Hải Châu, Đà Nẵng',
      phone: '0912000012',
      bloodType: 'AB',
      conditions: ['LUNG', 'DYSPNEA'],
      treatment: 'Xịt Seretide sáng và tối',
    },
  },
  {
    family: '0900000013',
    monitor: '0900000006',
    plan: { pkg: 'Advanced 1 tháng', startedDaysAgo: 5 },
    data: {
      fullName: 'Hoàng Văn Thái',
      dob: '1947-04-30',
      gender: 'MALE',
      address: '23 Hàng Bài, Hoàn Kiếm, Hà Nội',
      bloodType: 'O',
      conditions: ['DIABETES', 'KIDNEY'],
      familyHistory: 'Bố bị đái tháo đường',
      treatment: 'Insulin tiêm trước bữa sáng',
    },
  },
  {
    family: '0900000015',
    monitor: '0900000005',
    plan: { pkg: 'Basic 1 tháng', startedDaysAgo: 40 }, // đã hết hạn 10 ngày — thử luồng gia hạn
    data: {
      fullName: 'Ngô Thị Sen',
      dob: '1940-09-09',
      gender: 'FEMALE',
      address: '5 Lý Thường Kiệt, TP. Huế',
      conditions: ['EAR', 'SPINE'],
    },
  },
];

// Gói bán mẫu (giá do nhóm đặt — BRD A-06). Admin sửa ở CMS (FR-62).
const DEMO_PACKAGES = [
  { name: 'Basic 1 tháng', tier: 'BASIC', durationDays: 30, price: 99000, description: 'Camera AI phát hiện ngã + SOS, trung tâm xử lý sự cố' },
  { name: 'Basic 3 tháng', tier: 'BASIC', durationDays: 90, price: 279000, description: 'Như Basic 1 tháng, rẻ hơn 6%' },
  { name: 'Advanced 1 tháng', tier: 'ADVANCED', durationDays: 30, price: 199000, description: 'Basic + vòng tay: nhịp tim, SpO2, phát hiện ngã, nút SOS' },
  { name: 'Advanced 3 tháng', tier: 'ADVANCED', durationDays: 90, price: 559000, description: 'Như Advanced 1 tháng, rẻ hơn 6%' },
];

// Kho vòng tay (FR-63): EC-0001 là vòng thật đang nạp firmware (BAND_CODE trong firmware/band/band.ino), còn lại để thử
const DEMO_WEARABLES = [
  { code: 'EC-0001', model: 'SuperMini nRF52840 (vòng thật)' },
  { code: 'EC-0101', model: 'nRF52840-MAX30102-MPU6050 v2' },
  { code: 'EC-0102', model: 'nRF52840-MAX30102-MPU6050 v2' },
  { code: 'DEMO-1', model: 'ElderCare Band v1' },
  { code: 'DEMO-2', model: 'ElderCare Band v1' },
  { code: 'DEMO-3', model: 'ElderCare Band v1' },
];

// ---------- Hàm phụ ----------

// Xóa sạch database, rồi tạo lại mọi collection (time-series nhịp tim phải tạo đúng kiểu) và index theo model
async function resetDatabase() {
  const models = fs.readdirSync(path.join(__dirname, '../src/models')).map((f) => require(`../src/models/${f}`));
  await Promise.all(models.map((m) => m.init())); // chờ autoCreate / autoIndex lúc kết nối chạy xong rồi mới xóa
  // Xóa từng collection (tài khoản Atlas readWrite không có quyền dropDatabase). Xóa collection time-series thì
  // system.buckets.* của nó đi theo.
  const db = mongoose.connection.db;
  const names = (await db.listCollections({}, { nameOnly: true }).toArray()).map((c) => c.name).filter((n) => !n.startsWith('system.'));
  for (const n of names) await db.dropCollection(n);
  console.log(`Đã xóa sạch ${names.length} collection của database "${db.databaseName}"`);
  for (const m of models) {
    await m.createCollection();
    await m.createIndexes();
  }
  console.log(`Đã tạo lại ${models.length} collection kèm index`);
}

async function seedUsers(passwordHash) {
  for (const item of DEMO_USERS) {
    if (await User.exists({ phone: item.phone })) {
      console.log(`Bỏ qua ${item.phone} (${item.role}): đã có`);
      continue;
    }
    const user = await User.create({
      phone: item.phone,
      passwordHash,
      role: item.role,
      availability: item.availability,
      status: item.status,
      lockReason: item.lockReason,
      ...(item.role === 'FAMILY' && { termsAcceptedAt: new Date(), termsVersion: C.TERMS_VERSION }),
    });
    await Profile.create({ userId: user._id, fullName: item.fullName });
    console.log(`Đã tạo ${item.phone} (${item.role}) ${item.fullName}`);
  }
}

// Gói đã thanh toán: subscription ACTIVE + payment PAID (giống sau khi IPN báo thành công)
async function seedPlan(elder, family, plan) {
  const pkg = await ServicePackage.findOne({ name: plan.pkg });
  if (!pkg) {
    console.log(`  Không thấy gói "${plan.pkg}" (Admin đã đổi tên?) — bỏ qua gói của ${elder.fullName}`);
    return;
  }
  const startDate = new Date(Date.now() - plan.startedDaysAgo * DAY);
  const sub = await Subscription.create({
    elderId: elder._id,
    packageId: pkg._id,
    purchasedBy: family._id,
    tier: pkg.tier,
    durationDays: pkg.durationDays,
    amount: pkg.price,
    status: 'ACTIVE',
    startDate,
    endDate: new Date(startDate.getTime() + pkg.durationDays * DAY),
    consent: { termsAt: startDate, cameraAt: startDate },
  });
  await Payment.create({
    subscriptionId: sub._id,
    elderId: elder._id,
    userId: family._id,
    provider: 'VNPAY',
    orderId: crypto.randomBytes(10).toString('hex').toUpperCase(),
    amount: pkg.price,
    status: 'PAID',
    gatewayTxnId: String(14000000 + crypto.randomInt(1000000)),
    paidAt: startDate,
  });
}

// NCT mẫu: mỗi người thân chỉ tạo khi chưa có NCT cùng tên
async function seedElders() {
  for (const item of DEMO_ELDERS) {
    const family = await User.findOne({ phone: item.family });
    if (await Elder.exists({ familyId: family._id, fullName: item.data.fullName })) {
      console.log(`Bỏ qua NCT ${item.data.fullName}: đã có`);
      continue;
    }
    const created = await eldersService.create(family, item.data);
    for (const r of item.records || []) await medicalRecordsService.create(family, created.id, r, null);
    const elder = await Elder.findById(created.id);
    if (item.monitor) {
      const monitor = await User.findOne({ phone: item.monitor });
      await Elder.updateOne({ _id: elder._id }, { assignedTo: monitor._id });
    }
    if (item.plan) await seedPlan(elder, family, item.plan);
    const parts = [`người thân ${item.family}`, item.monitor ? `giao ${item.monitor}` : 'chưa phân công'];
    if (item.plan) parts.push(item.plan.pkg);
    if (item.records) parts.push(`${item.records.length} hồ sơ y tế`);
    console.log(`Đã tạo NCT ${item.data.fullName} (${parts.join(', ')})`);
  }
}

async function seedWearables() {
  const admin = await User.findOne({ phone: '0900000001' });
  let created = 0;
  for (const w of DEMO_WEARABLES) {
    if (await Wearable.exists({ code: w.code })) continue;
    await wearablesService.adminCreate(admin, w);
    created += 1;
  }
  console.log(created ? `Đã nhập kho ${created} vòng tay mẫu` : 'Bỏ qua vòng tay: đã có');
}

async function main() {
  await connectDb();
  if (RESET) await resetDatabase();

  await seedUsers(await argon2.hash(DEMO_PASSWORD));

  // Gói: chỉ tạo khi chưa có gói nào (không ghi đè gói Admin đã sửa)
  if ((await ServicePackage.countDocuments()) === 0) {
    await ServicePackage.insertMany(DEMO_PACKAGES);
    console.log(`Đã tạo ${DEMO_PACKAGES.length} gói dịch vụ mẫu`);
  } else {
    console.log('Bỏ qua gói dịch vụ: đã có');
  }

  await seedElders();
  await seedWearables();

  console.log(`Xong. Mật khẩu mọi tài khoản mẫu: ${DEMO_PASSWORD}`);
  await mongoose.disconnect();
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
