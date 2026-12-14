// Đọc biến môi trường một chỗ. Nơi khác chỉ import từ file này, không đọc process.env trực tiếp.
// File .env được Node tự nạp (xem script "start" trong package.json).

function required(name) {
  const value = process.env[name];
  if (!value) throw new Error(`Thiếu biến môi trường ${name} (xem .env.example)`);
  return value;
}

const env = {
  PORT: Number(process.env.PORT) || 3000,
  MONGO_URI: process.env.MONGO_URI || 'mongodb://localhost:27017/eldercare?replicaSet=rs0&directConnection=true',
  JWT_SECRET: required('JWT_SECRET'),
  FIELD_ENC_KEY: required('FIELD_ENC_KEY'), // 64 ký tự hex = khóa AES 32 byte
  // Mã bí mật dịch vụ AI / MediaMTX gửi ở header X-Service-Token (/internal/*). Thiếu thì mọi API nội bộ bị từ chối.
  AI_SERVICE_TOKEN: process.env.AI_SERVICE_TOKEN || null,
  // Đường dẫn tệp JSON khóa dịch vụ Firebase (Project settings → Service accounts). Thiếu thì không gửi push (FR-55).
  FIREBASE_SERVICE_ACCOUNT: process.env.FIREBASE_SERVICE_ACCOUNT || null,
  CLOUDINARY_URL: process.env.CLOUDINARY_URL || null, // chỉ cần khi có tải tệp (FR-11, FR-30)

  // MediaMTX (FR-41): API điều khiển (khai đường RTSP cho từng camera) và máy chủ HLS. Thiếu thì không xem trực tiếp được.
  MEDIAMTX_API: process.env.MEDIAMTX_API || null, // vd http://localhost:9997
  MEDIAMTX_HLS: process.env.MEDIAMTX_HLS || null, // vd http://localhost:8888

  // Camera Wi-Fi Imou qua cloud (imou.service). Thiếu thì chỉ thêm được camera RTSP.
  IMOU_APP_ID: process.env.IMOU_APP_ID || null,
  IMOU_APP_SECRET: process.env.IMOU_APP_SECRET || null,
  IMOU_DATACENTER: process.env.IMOU_DATACENTER || 'sg', // sg = Đông Nam Á

  // Địa chỉ backend nhìn từ Internet (Tailscale Funnel) — cổng thanh toán gọi IPN / trả người dùng về đây
  PUBLIC_URL: process.env.PUBLIC_URL || 'http://localhost:3000',
  // Cổng thanh toán sandbox (FR-21). Thiếu khóa thì đăng ký gói qua cổng đó báo PAYMENT_GATEWAY_ERROR.
  VNP_TMN_CODE: process.env.VNP_TMN_CODE || null,
  VNP_HASH_SECRET: process.env.VNP_HASH_SECRET || null,
  VNP_URL: process.env.VNP_URL || 'https://sandbox.vnpayment.vn/paymentv2/vpcpay.html',
  MOMO_PARTNER_CODE: process.env.MOMO_PARTNER_CODE || null,
  MOMO_ACCESS_KEY: process.env.MOMO_ACCESS_KEY || null,
  MOMO_SECRET_KEY: process.env.MOMO_SECRET_KEY || null,
  MOMO_URL: process.env.MOMO_URL || 'https://test-payment.momo.vn/v2/gateway/api/create',
};

module.exports = env;
