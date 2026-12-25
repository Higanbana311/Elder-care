// Thêm dữ liệu mẫu cho các màn mới (F21–F33, R05, E05, C16–C21). Chạy SAU `npm run seed`.
//   node --env-file=.env scripts/seed-new-features.js
// Chỉ THÊM dòng mới cho tài khoản mẫu, không sửa và không xóa dòng cũ. Chạy lại nhiều lần không sao: đã có thì bỏ qua.
// Ghi thẳng vào database nên không gửi push tới điện thoại nào.
//
//   Phần 1: password_reset_requests, login_histories
//   Phần 2: medications, medication_logs
//   Phần 3: vouchers, payments (kèm subscriptions)
//   Phần 4: support_tickets
//   Phần 5: incidents + rescue_missions đã cứu hộ xong, reviews
//   Thông báo đi kèm: notifications
const crypto = require('node:crypto');
const mongoose = require('mongoose');
const { connectDb } = require('../src/config/db');
const C = require('../src/config/constants');
const User = require('../src/models/User.model');
const Profile = require('../src/models/Profile.model');
const Elder = require('../src/models/Elder.model');
const PasswordRequest = require('../src/models/PasswordRequest.model');
const LoginHistory = require('../src/models/LoginHistory.model');
const Medication = require('../src/models/Medication.model');
const MedicationLog = require('../src/models/MedicationLog.model');
const Voucher = require('../src/models/Voucher.model');
const ServicePackage = require('../src/models/ServicePackage.model');
const Subscription = require('../src/models/Subscription.model');
const Payment = require('../src/models/Payment.model');
const SupportTicket = require('../src/models/SupportTicket.model');
const Incident = require('../src/models/Incident.model');
const RescueMission = require('../src/models/RescueMission.model');
const Review = require('../src/models/Review.model');
const Notification = require('../src/models/Notification.model');
const { vnDate, vnMoment } = require('../src/services/medications.service');

const MINUTE = 60 * 1000;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;
const NOW = Date.now();

const DEMO_PHONE = /^09000000\d\d$/; // mọi tài khoản mẫu có số dạng 09000000xx
const HISTORY_DAYS = 7; // tạo lịch sử uống thuốc của 7 ngày gần nhất

// ---------- Dữ liệu mẫu ----------

// Phần 1. daysAgo = gửi cách đây mấy ngày
const PASSWORD_REQUESTS = [
  { phone: '0900000011', status: 'PENDING', daysAgo: 0.1 },
  { phone: '0900000009', status: 'PENDING', daysAgo: 0.5 },
  { phone: '0900000015', status: 'DONE', daysAgo: 6 },
  { phone: '0900000016', status: 'REJECTED', daysAgo: 4, rejectReason: 'Gọi 3 lần không liên lạc được để xác minh' },
];

// Phần 2. start, end = số ngày so với hôm nay (âm = đã qua, null = uống lâu dài)
const MEDICATIONS = [
  { elder: 'Nguyễn Thị Hoa', name: 'Amlodipin 5 mg', dose: '1 viên', times: ['08:00'], note: 'Uống sau ăn sáng', start: -30, end: null },
  { elder: 'Nguyễn Thị Hoa', name: 'Metformin 500 mg', dose: '1 viên', times: ['19:00'], note: 'Uống sau ăn tối', start: -30, end: null },
  { elder: 'Nguyễn Thị Hoa', name: 'Glucosamin 500 mg', dose: '1 viên', times: ['08:00', '19:00'], start: -20, end: null, stopped: true },
  { elder: 'Trần Văn Lộc', name: 'Aspirin 81 mg', dose: '1 viên', times: ['08:00'], note: 'Uống sau ăn, uống nhiều nước', start: -25, end: null },
  { elder: 'Trần Văn Lộc', name: 'Atorvastatin 10 mg', dose: '1 viên', times: ['21:00'], start: -25, end: null },
  { elder: 'Lê Văn Hùng', name: 'Clopidogrel 75 mg', dose: '1 viên', times: ['08:00'], start: -15, end: null },
  { elder: 'Phạm Thị Lan', name: 'Nước mắt nhân tạo', dose: '1 giọt mỗi mắt', times: ['08:00', '14:00', '20:00'], start: 3, end: 17 },
  { elder: 'Phạm Văn Đức', name: 'Seretide', dose: '1 lần xịt', times: ['07:00', '19:00'], note: 'Súc miệng sau khi xịt', start: -10, end: null },
  { elder: 'Hoàng Văn Thái', name: 'Insulin', dose: '1 mũi tiêm', times: ['06:30'], note: 'Tiêm trước bữa sáng', start: -12, end: null },
  { elder: 'Ngô Thị Sen', name: 'Canxi D3', dose: '1 viên', times: ['09:00'], start: -10, end: 20 },
];

// Phần 3. Đủ các trường hợp: dùng được, hết lượt, chưa tới ngày, hết hạn, Admin đã tắt
const VOUCHERS = [
  { code: 'CHAOBAN', description: 'Giảm 20.000 đ cho khách mới', type: 'AMOUNT', value: 20000, minAmount: 0, usageLimit: 100, start: -90, end: 60 },
  { code: 'GIAM10', description: 'Giảm 10% cho mọi gói từ 150.000 đ', type: 'PERCENT', value: 10, minAmount: 150000, usageLimit: 50, start: -60, end: 30 },
  { code: 'BANDAU', description: 'Giảm 30.000 đ cho 1 khách đầu tiên (đã hết lượt)', type: 'AMOUNT', value: 30000, minAmount: 0, usageLimit: 1, start: -90, end: 30 },
  { code: 'TET2027', description: 'Mừng Tết: giảm 20% gói từ 250.000 đ (chưa tới ngày)', type: 'PERCENT', value: 20, minAmount: 250000, usageLimit: 200, start: 25, end: 55 },
  { code: 'HE2026', description: 'Khuyến mãi hè 2026 (đã hết hạn)', type: 'AMOUNT', value: 50000, minAmount: 200000, usageLimit: 30, start: -200, end: -115 },
  { code: 'THU15', description: 'Giảm 15% (Admin đã tắt)', type: 'PERCENT', value: 15, minAmount: 0, usageLimit: 100, start: -30, end: 30, active: false },
];

// Đơn mua gói. price = giá gói lúc mua; PAID thì gói đã chạy hết trước khi gói hiện tại bắt đầu
const PAYMENTS = [
  { elder: 'Trần Văn Lộc', pkg: 'Basic 1 tháng', price: 99000, discount: 20000, voucher: 'CHAOBAN', provider: 'VNPAY', status: 'PAID', daysAgo: 60 },
  { elder: 'Hoàng Văn Thái', pkg: 'Advanced 1 tháng', price: 199000, discount: 19900, voucher: 'GIAM10', provider: 'MOMO', status: 'PAID', daysAgo: 45 },
  { elder: 'Lê Văn Hùng', pkg: 'Basic 1 tháng', price: 99000, discount: 30000, voucher: 'BANDAU', provider: 'VNPAY', status: 'PAID', daysAgo: 50 },
  { elder: 'Nguyễn Thị Hoa', pkg: 'Advanced 1 tháng', price: 199000, discount: 0, provider: 'VNPAY', status: 'FAILED', daysAgo: 5 },
  { elder: 'Nguyễn Thị Hoa', pkg: 'Basic 1 tháng', price: 89000, discount: 0, provider: 'MOMO', status: 'PENDING', daysAgo: 3 }, // quá 15 phút → màn hình hiện "hết hạn"
];

// Phần 4. messages: [ai nhắn, nội dung]; F = người thân, M = nhân viên theo dõi. Mỗi tin cách nhau 20 phút
const TICKETS = [
  {
    family: '0900000004', elder: 'Nguyễn Thị Hoa', category: 'TECHNICAL', title: 'Chưa gắn được điện thoại của mẹ', status: 'IN_PROGRESS', monitor: '0900000002', daysAgo: 1,
    messages: [
      ['F', 'Tôi quét mã QR trên máy của mẹ nhưng app báo mã hết hạn. Nhờ trung tâm hướng dẫn.'],
      ['M', 'Chào anh/chị, mã QR chỉ dùng được trong 5 phút. Anh/chị mở lại màn gắn máy để lấy mã mới rồi quét ngay giúp em.'],
      ['F', 'Cảm ơn, tối nay tôi về nhà mẹ sẽ thử lại.'],
    ],
  },
  {
    family: '0900000004', elder: 'Nguyễn Thị Hoa', category: 'SERVICE', title: 'Gói Basic và Advanced khác nhau thế nào', status: 'CLOSED', monitor: '0900000002', daysAgo: 8,
    messages: [
      ['F', 'Mẹ tôi hay chóng mặt thì nên mua gói nào?'],
      ['M', 'Dạ gói Advanced có thêm vòng tay theo dõi nhịp tim và phát hiện ngã, phù hợp với trường hợp của bác.'],
    ],
  },
  {
    family: '0900000010', elder: 'Trần Văn Lộc', category: 'PAYMENT', title: 'Đã trừ tiền nhưng chưa thấy gói', status: 'CLOSED', monitor: '0900000002', daysAgo: 12,
    messages: [
      ['F', 'Ngân hàng đã trừ tiền mà app vẫn hiện chờ thanh toán.'],
      ['M', 'Dạ cổng thanh toán báo về hơi chậm. Anh kéo màn hình xuống để tải lại giúp em.'],
      ['F', 'Đã thấy gói rồi, cảm ơn trung tâm.'],
    ],
  },
  {
    family: '0900000013', elder: 'Hoàng Văn Thái', category: 'TECHNICAL', title: 'Vòng tay hay mất kết nối ban đêm', status: 'IN_PROGRESS', monitor: '0900000006', daysAgo: 2,
    messages: [
      ['F', 'Khoảng 11 giờ đêm là app báo vòng tay mất kết nối.'],
      ['M', 'Chị kiểm tra giúp em điện thoại của bác có để gần giường không, và máy có bật chế độ tiết kiệm pin không ạ.'],
    ],
  },
  {
    family: '0900000011', elder: 'Lê Văn Hùng', category: 'SERVICE', title: 'Muốn chuyển sang gói Advanced', status: 'NEW', daysAgo: 0.3,
    messages: [['F', 'Bố tôi đang dùng gói Basic, giờ muốn có thêm vòng tay thì phải làm sao?']],
  },
  {
    family: '0900000012', elder: 'Phạm Văn Đức', category: 'OTHER', title: 'Đổi địa chỉ nhà của bố', status: 'NEW', daysAgo: 0.6,
    messages: [['F', 'Tháng sau bố tôi chuyển sang ở với em gái, tôi cần báo lại những gì cho trung tâm?']],
  },
];

// Phần 5. Sự cố đã cứu hộ xong. rating trống = chưa đánh giá, để thử màn F33
const RESCUES = [
  { elder: 'Nguyễn Thị Hoa', source: 'MANUAL', responder: '0900000007', daysAgo: 2, note: 'Bác bị choáng khi đứng dậy, đã đo huyết áp và ở lại theo dõi 30 phút' },
  { elder: 'Nguyễn Thị Hoa', source: 'MANUAL', responder: '0900000008', daysAgo: 9, note: 'Bác trượt chân ở bếp, trầy nhẹ đầu gối, đã sơ cứu', rating: 5, comment: 'Anh đến rất nhanh, nói chuyện nhẹ nhàng với mẹ tôi.' },
  { elder: 'Trần Văn Lộc', source: 'WEARABLE_FALL', responder: '0900000007', daysAgo: 6, note: 'Bác ngã trong nhà tắm, không gãy xương, đã đưa về giường nghỉ', rating: 5, comment: 'Rất yên tâm vì có người tới ngay khi tôi đang đi làm.' },
  { elder: 'Trần Văn Lộc', source: 'SOS', responder: '0900000003', daysAgo: 15, note: 'Bác đau ngực nhẹ, đã đo mạch và gọi người nhà về', rating: 4, comment: 'Xử lý tốt, chỉ là đến hơi lâu do kẹt xe.' },
  { elder: 'Lê Văn Hùng', source: 'CAMERA', responder: '0900000009', daysAgo: 7, note: 'Bác ngã khi vịn ghế, đã đỡ dậy, tay chân cử động bình thường', rating: 3, comment: 'Có giúp bố tôi nhưng chưa gọi báo lại cho gia đình.' },
  { elder: 'Phạm Văn Đức', source: 'SOS', responder: '0900000008', daysAgo: 4, note: 'Bác khó thở, đã hỗ trợ dùng thuốc xịt, thở lại bình thường', rating: 5 },
  { elder: 'Hoàng Văn Thái', source: 'WEARABLE_FALL', responder: '0900000003', daysAgo: 3, note: 'Bác hạ đường huyết, đã cho uống nước đường và theo dõi', rating: 4, comment: 'Nhân viên có kinh nghiệm, dặn dò kỹ.' },
  { elder: 'Nguyễn Thị Hồng', source: 'SOS', responder: '0900000009', daysAgo: 5, note: 'Bác bấm nhầm nhưng cửa bị kẹt, đã giúp mở cửa', rating: 5, comment: 'Nhiệt tình, vui vẻ.' },
];

// ---------- Hàm phụ ----------

const ago = (days) => new Date(NOW - days * DAY);

const findUser = (phone) => User.findOne({ phone });

// Tìm người già mẫu theo tên. Chỉ nhận người của tài khoản mẫu, để không đụng dữ liệu của người dùng thật
async function findElder(fullName) {
  for (const elder of await Elder.find({ fullName, status: 'ACTIVE' })) {
    if (await User.exists({ _id: elder.familyId, phone: DEMO_PHONE })) return elder;
  }
  console.log(`  Không thấy người già mẫu "${fullName}" → bỏ qua`);
  return null;
}

// Lưu một thông báo cũ (không gửi push). Quá 2 ngày thì coi như đã đọc
async function addNotification(userId, type, refId, content, at) {
  const readAt = NOW - at.getTime() > 2 * DAY ? new Date(at.getTime() + HOUR) : undefined;
  await Notification.create({ userId, type, refId, title: 'ElderCare', content, readAt, createdAt: at });
}

// ---------- Phần 1 ----------

async function seedPasswordRequests() {
  const admin = await findUser('0900000001');
  let count = 0;
  for (const item of PASSWORD_REQUESTS) {
    const user = await findUser(item.phone);
    if (!user || (await PasswordRequest.exists({ userId: user._id }))) continue;
    const createdAt = ago(item.daysAgo);
    const handled = item.status !== 'PENDING';
    await PasswordRequest.create({
      userId: user._id,
      status: item.status,
      handledBy: handled ? admin._id : undefined,
      handledAt: handled ? new Date(createdAt.getTime() + 2 * HOUR) : undefined,
      rejectReason: item.rejectReason,
      createdAt,
    });
    count += 1;
  }
  console.log(`Phần 1: thêm ${count} yêu cầu cấp lại mật khẩu`);
}

// Mỗi người thân / nhân viên hiện trường mẫu 6 lần đăng nhập, trong đó 1 lần sai mật khẩu
async function seedLoginHistories() {
  const ip = '192.168.1.20'; // địa chỉ của dữ liệu mẫu, cũng dùng để biết người này đã được thêm chưa
  const users = await User.find({ phone: DEMO_PHONE, role: { $in: ['FAMILY', 'RESPONDER'] }, status: 'ACTIVE' });
  let count = 0;
  for (const user of users) {
    if (await LoginHistory.exists({ userId: user._id, ip })) continue;
    for (const daysAgo of [1.2, 3.5, 3.501, 6.1, 9.4, 13.3]) {
      await LoginHistory.create({ userId: user._id, channel: 'APP', success: daysAgo !== 3.501, ip, createdAt: ago(daysAgo) });
      count += 1;
    }
  }
  console.log(`Phần 1: thêm ${count} dòng lịch sử đăng nhập`);
}

// ---------- Phần 2 ----------

async function seedMedications() {
  let medicationCount = 0;
  let logCount = 0;
  for (const item of MEDICATIONS) {
    const elder = await findElder(item.elder);
    if (!elder || (await Medication.exists({ elderId: elder._id, name: item.name }))) continue;
    const medication = await Medication.create({
      elderId: elder._id,
      name: item.name,
      dose: item.dose,
      note: item.note,
      times: item.times,
      startDate: vnDate(ago(-item.start)),
      endDate: item.end === null ? null : vnDate(ago(-item.end)),
      active: !item.stopped,
      createdBy: elder.familyId,
      createdAt: ago(Math.max(-item.start, 1)), // thêm từ trước, để job nhắc bình thường các giờ sắp tới
    });
    medicationCount += 1;
    logCount += await seedDoses(elder, medication);
  }
  console.log(`Phần 2: thêm ${medicationCount} thuốc, ${logCount} liều đã qua`);
}

// Các liều của 7 ngày gần nhất: cứ 5 liều thì 1 liều bị bỏ, còn lại đã uống
async function seedDoses(elder, medication) {
  let count = 0;
  for (let day = HISTORY_DAYS; day >= 0; day -= 1) {
    const date = vnDate(ago(day));
    if (date < medication.startDate) continue;
    if (medication.endDate && date > medication.endDate) continue;
    if (!medication.active && day < 3) continue; // thuốc đã ngừng cách đây 3 ngày

    for (const time of medication.times) {
      const scheduledAt = vnMoment(date, time);
      // Giờ chưa tới, hoặc mới qua chưa đủ 30 phút: để job medicationReminder tự tạo
      if (NOW - scheduledAt.getTime() < C.MEDICATION_MISSED_MINUTES * MINUTE) continue;

      count += 1;
      const missed = count % 5 === 0;
      await MedicationLog.create({
        medicationId: medication._id,
        elderId: elder._id,
        name: medication.name,
        dose: medication.dose,
        scheduledAt,
        status: missed ? 'MISSED' : 'TAKEN',
        takenAt: missed ? undefined : new Date(scheduledAt.getTime() + (count % 4) * 5 * MINUTE + 2 * MINUTE),
        createdAt: scheduledAt,
      });
      if (missed) {
        const at = new Date(scheduledAt.getTime() + C.MEDICATION_MISSED_MINUTES * MINUTE);
        await addNotification(elder.familyId, 'MEDICATION_MISSED', elder._id, `${elder.fullName} chưa uống: ${medication.name}.`, at);
      }
    }
  }
  return count;
}

// ---------- Phần 3 ----------

async function seedVouchers() {
  let count = 0;
  for (const { start, end, ...voucher } of VOUCHERS) {
    if (await Voucher.exists({ code: voucher.code })) continue;
    await Voucher.create({ ...voucher, startDate: ago(-start), endDate: ago(-end) });
    count += 1;
  }
  console.log(`Phần 3: thêm ${count} mã giảm giá`);
}

const newOrderId = () => crypto.randomBytes(10).toString('hex').toUpperCase(); // 20 ký tự như đơn thật
const newTxnId = () => String(14000000 + crypto.randomInt(1000000));

// Mỗi đơn = 1 subscription + 1 payment, giống lúc người thân bấm mua ở F16
async function seedPayments() {
  let count = 0;
  for (const item of PAYMENTS) {
    const elder = await findElder(item.elder);
    const pkg = await ServicePackage.findOne({ name: item.pkg });
    if (!elder || !pkg) continue;
    // originalAmount chỉ có ở đơn kiểu mới → dùng để biết đơn mẫu này đã thêm chưa
    if (await Payment.exists({ elderId: elder._id, status: item.status, originalAmount: item.price })) continue;

    const voucher = item.voucher ? await Voucher.findOne({ code: item.voucher }) : null;
    const createdAt = ago(item.daysAgo);
    const paid = item.status === 'PAID';
    const amount = item.price - item.discount;
    const subscription = await Subscription.create({
      elderId: elder._id,
      packageId: pkg._id,
      purchasedBy: elder.familyId,
      tier: pkg.tier,
      durationDays: pkg.durationDays,
      amount,
      status: paid ? 'ACTIVE' : item.status,
      startDate: paid ? createdAt : undefined,
      endDate: paid ? new Date(createdAt.getTime() + pkg.durationDays * DAY) : undefined,
      consent: { termsAt: createdAt, cameraAt: createdAt },
      createdAt,
    });
    await Payment.create({
      subscriptionId: subscription._id,
      elderId: elder._id,
      userId: elder.familyId,
      provider: item.provider,
      orderId: newOrderId(),
      amount,
      originalAmount: item.price,
      discount: item.discount,
      voucherId: voucher ? voucher._id : undefined,
      voucherCode: voucher ? voucher.code : undefined,
      status: item.status,
      gatewayTxnId: paid ? newTxnId() : undefined,
      paidAt: paid ? new Date(createdAt.getTime() + 2 * MINUTE) : undefined,
      createdAt,
    });
    if (paid && voucher) await Voucher.updateOne({ _id: voucher._id }, { $inc: { usedCount: 1 } });
    count += 1;
  }
  console.log(`Phần 3: thêm ${count} đơn thanh toán`);
}

// Gói đang chạy của tài khoản mẫu mà chưa có đơn thanh toán → thêm đơn đã trả tiền, đúng số tiền của gói
async function seedMissingPayments() {
  const families = await User.find({ phone: DEMO_PHONE, role: 'FAMILY' });
  const subscriptions = await Subscription.find({ purchasedBy: { $in: families.map((f) => f._id) }, status: 'ACTIVE' });
  let count = 0;
  for (const subscription of subscriptions) {
    if (await Payment.exists({ subscriptionId: subscription._id })) continue;
    await Payment.create({
      subscriptionId: subscription._id,
      elderId: subscription.elderId,
      userId: subscription.purchasedBy,
      provider: 'VNPAY',
      orderId: newOrderId(),
      amount: subscription.amount,
      originalAmount: subscription.amount,
      status: 'PAID',
      gatewayTxnId: newTxnId(),
      paidAt: subscription.startDate,
      createdAt: subscription.startDate,
    });
    count += 1;
  }
  console.log(`Phần 3: thêm ${count} đơn cho các gói đang chạy mà thiếu đơn`);
}

// ---------- Phần 4 ----------

async function seedTickets() {
  let count = 0;
  for (const item of TICKETS) {
    const family = await findUser(item.family);
    const elder = await findElder(item.elder);
    if (!family || !elder || (await SupportTicket.exists({ familyId: family._id, title: item.title }))) continue;
    const monitor = item.monitor ? await findUser(item.monitor) : null;
    const createdAt = ago(item.daysAgo);

    const messages = item.messages.map(([who, content], i) => ({
      senderId: who === 'F' ? family._id : monitor._id,
      senderRole: who === 'F' ? 'FAMILY' : 'MONITOR',
      content,
      at: new Date(createdAt.getTime() + i * 20 * MINUTE),
    }));
    const lastMessageAt = messages[messages.length - 1].at;
    const closedAt = item.status === 'CLOSED' ? new Date(lastMessageAt.getTime() + HOUR) : undefined;

    const ticket = await SupportTicket.create({
      familyId: family._id,
      elderId: elder._id,
      category: item.category,
      title: item.title,
      status: item.status,
      handledBy: monitor ? monitor._id : undefined,
      messages,
      lastMessageAt,
      closedAt,
      closedBy: closedAt ? monitor._id : undefined,
      createdAt,
    });
    for (const message of messages.filter((m) => m.senderRole === 'MONITOR')) {
      await addNotification(family._id, 'SUPPORT_REPLIED', ticket._id, 'Trung tâm vừa trả lời yêu cầu của bạn.', message.at);
    }
    if (closedAt) await addNotification(family._id, 'SUPPORT_CLOSED', ticket._id, 'Yêu cầu hỗ trợ đã được đóng.', closedAt);
    count += 1;
  }
  console.log(`Phần 4: thêm ${count} yêu cầu hỗ trợ`);
}

// ---------- Phần 5 ----------

// Sự cố → điều nhân viên → cứu hộ xong → người thân đánh giá
async function seedRescues() {
  let rescueCount = 0;
  let reviewCount = 0;
  for (const item of RESCUES) {
    const elder = await findElder(item.elder);
    const responder = await findUser(item.responder);
    if (!elder || !responder || (await RescueMission.exists({ elderId: elder._id, note: item.note }))) continue;
    const responderProfile = await Profile.findOne({ userId: responder._id });
    const monitorId = elder.assignedTo || (await findUser('0900000002'))._id;

    // Các mốc giờ của sự cố: phút thứ 0 tạo, 1 nhận, 3 điều người, 10 bắt đầu xử lý, 40 xong
    const createdAt = ago(item.daysAgo);
    const after = (minutes) => new Date(createdAt.getTime() + minutes * MINUTE);
    const manual = item.source === 'MANUAL'; // nhân viên theo dõi tự tạo

    const incident = await Incident.create({
      elderId: elder._id,
      source: item.source,
      sources: [{ source: item.source, at: createdAt }],
      status: 'CLOSED',
      result: 'RESCUED',
      handledBy: monitorId,
      timeline: [
        { at: createdAt, actorId: manual ? monitorId : undefined, action: 'CREATED', detail: manual ? 'Người nhà gọi báo cho trung tâm' : item.source },
        { at: after(1), actorId: monitorId, action: 'STARTED' },
        { at: after(3), actorId: monitorId, action: 'DISPATCHED', detail: responderProfile.fullName },
        { at: after(10), actorId: responder._id, action: 'MISSION_STATUS', detail: 'HANDLING' },
        { at: after(40), actorId: responder._id, action: 'MISSION_STATUS', detail: 'COMPLETED' },
        { at: after(40), action: 'CLOSED', detail: 'RESCUED' },
      ],
      startedAt: after(1),
      closedAt: after(40),
      createdAt,
    });
    const mission = await RescueMission.create({
      incidentId: incident._id,
      elderId: elder._id,
      responderId: responder._id,
      assignedBy: monitorId,
      status: 'COMPLETED',
      assignedAt: after(3),
      handlingAt: after(10),
      completedAt: after(40),
      note: item.note,
      createdAt: after(3),
    });
    rescueCount += 1;

    if (!item.rating) continue; // để trống cho người dùng tự đánh giá thử
    const review = await Review.create({
      incidentId: incident._id,
      missionId: mission._id,
      elderId: elder._id,
      familyId: elder.familyId,
      responderId: responder._id,
      rating: item.rating,
      comment: item.comment,
      createdAt: after(120),
    });
    await addNotification(responder._id, 'REVIEW_RECEIVED', review._id, 'Bạn vừa nhận được một đánh giá mới.', after(120));
    reviewCount += 1;
  }
  console.log(`Phần 5: thêm ${rescueCount} sự cố đã cứu hộ, ${reviewCount} đánh giá`);
}

// ---------- Chạy ----------

async function main() {
  await connectDb();
  console.log(`Database: ${mongoose.connection.db.databaseName}`);
  await seedPasswordRequests();
  await seedLoginHistories();
  await seedMedications();
  await seedVouchers();
  await seedPayments();
  await seedMissingPayments();
  await seedTickets();
  await seedRescues();
  console.log('Xong.');
  await mongoose.disconnect();
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
