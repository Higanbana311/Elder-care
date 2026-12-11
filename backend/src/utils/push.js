// Gửi push FCM — MỘT hàm duy nhất (D-50, api-spec §5). Tin chỉ có type + mã bản ghi, không dữ liệu cá nhân (QT-15).
// Bật khi .env có FIREBASE_SERVICE_ACCOUNT (đường dẫn tệp JSON khóa dịch vụ Firebase); thiếu thì bỏ qua, không lỗi.
const fs = require('node:fs');
const env = require('../config/env');

let messaging = null; // tạo lần đầu cần gửi
function getMessaging() {
  if (!messaging && env.FIREBASE_SERVICE_ACCOUNT) {
    const admin = require('firebase-admin');
    const account = JSON.parse(fs.readFileSync(env.FIREBASE_SERVICE_ACCOUNT, 'utf8'));
    admin.initializeApp({ credential: admin.credential.cert(account) });
    messaging = admin.messaging();
  }
  return messaging;
}

// Kênh Android theo loại (FSD §2.5; kênh tạo ở app MainActivity.kt): SOS / sự cố mới → kênh báo động (chuông báo thức + rung),
// nhiệm vụ ưu tiên cao có âm riêng
const CHANNELS = { INCIDENT_NEW: 'sos', SOS_NO_PLAN: 'sos', MISSION_ASSIGNED: 'mission' };

// tokens: push token FCM của các máy nhận. Trả danh sách token đã hỏng (máy gỡ app…) để nơi gọi xóa đi.
async function send(tokens, { type, id, body }) {
  const fcm = getMessaging();
  if (!fcm || tokens.length === 0) return [];
  try {
    const res = await fcm.sendEachForMulticast({
      tokens,
      notification: { title: CHANNELS[type] === 'sos' ? '🚨 SOS KHẨN CẤP' : 'ElderCare', body },
      data: { type, id: String(id) },
      android: { priority: 'high', notification: { channelId: CHANNELS[type] || 'general', visibility: 'public' } },
    });
    return tokens.filter((t, i) => res.responses[i].error?.code === 'messaging/registration-token-not-registered');
  } catch (err) {
    console.error('Gửi push lỗi', err.message); // FCM lỗi vẫn giữ bản ghi thông báo (FR-55)
    return [];
  }
}

module.exports = { send };
