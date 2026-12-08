// Giả VNPay báo "đã trả tiền" cho một đơn — dùng khi chưa có / không vào được sandbox VNPay (techstack RT-16).
// Ký bằng VNP_HASH_SECRET trong .env rồi gọi IPN #35 của backend đang chạy, đúng như VNPay gọi.
// Chạy: npm run fake-ipn <orderId> [fail]     (orderId xem trong collection payments hoặc trong payUrl: vnp_TxnRef)
const env = require('../src/config/env');
const { vnpaySigned } = require('../src/utils/payGateway');
const mongoose = require('mongoose');
const { connectDb } = require('../src/config/db');
const Payment = require('../src/models/Payment.model');

async function main() {
  const [orderId, fail] = process.argv.slice(2);
  if (!orderId) throw new Error('Thiếu orderId. Ví dụ: npm run fake-ipn ABCD1234EFGH5678IJKL');
  if (!env.VNP_HASH_SECRET) throw new Error('Thiếu VNP_HASH_SECRET trong .env');

  await connectDb();
  const payment = await Payment.findOne({ orderId });
  await mongoose.disconnect();
  if (!payment) throw new Error('Không thấy đơn ' + orderId);

  const code = fail ? '24' : '00'; // 24 = khách hủy giao dịch
  const query = vnpaySigned({
    vnp_TmnCode: env.VNP_TMN_CODE || 'FAKE',
    vnp_TxnRef: orderId,
    vnp_Amount: payment.amount * 100,
    vnp_ResponseCode: code,
    vnp_TransactionStatus: code,
    vnp_TransactionNo: String(Date.now()),
  });
  const res = await fetch(`http://localhost:${env.PORT}/api/v1/payments/vnpay/ipn?${query}`);
  console.log('Backend trả:', await res.text());
}

main().catch((err) => {
  console.error(err.message);
  process.exit(1);
});
