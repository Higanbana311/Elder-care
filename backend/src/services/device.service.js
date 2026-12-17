// Nghiệp vụ máy NCT (điện thoại của người cao tuổi): FR-12 gắn máy bằng QR, FR-32 / FR-34 SOS và ngã, FR-31 gửi nhịp tim.
// api-spec #42–#46.
// Máy NCT không có tài khoản: xác thực bằng khóa thiết bị gửi trong header X-Device-Key.
const C = require('../config/constants');
const Elder = require('../models/Elder.model');
const { AppError } = require('../utils/errors');
const { sha256, randomToken } = require('../utils/crypto');
const check = require('../utils/validators');
const billingService = require('./billing.service');
const incidentsService = require('./incidents.service');
const missionsService = require('./missions.service');
const notifications = require('./notifications.service');
const wearablesService = require('./wearables.service');

// ---------- Kiểm máy NCT (controller gọi ở dòng đầu) ----------

// const elder = await deviceService.checkDevice(req);
// Khóa sai / máy đã bị gỡ / NCT đã xóa → DEVICE_KEY_INVALID (máy NCT quay về E01).
async function checkDevice(req) {
  const key = req.headers['x-device-key'];
  if (!key) throw new AppError('DEVICE_KEY_INVALID');
  const elder = await Elder.findOne({ 'device.keyHash': sha256(key), status: 'ACTIVE' });
  if (!elder) throw new AppError('DEVICE_KEY_INVALID');

  // Ghi nhận máy còn hoạt động (QT-10); chỉ ghi khi bản cũ hơn 30 giây cho đỡ tốn DB
  const lastSeen = elder.device.lastSeenAt ? elder.device.lastSeenAt.getTime() : 0;
  if (Date.now() - lastSeen > C.LAST_SEEN_WRITE_SECONDS * 1000) {
    elder.device.lastSeenAt = new Date();
    elder.device.offlineNotified = false;
    await elder.save();
  }
  return elder;
}

// ---------- API ----------

// #42 POST /device/pair — máy NCT quét QR ở E01 (LLD §4.1 bước 2)
// Một lệnh findOneAndUpdate: tìm mã còn hạn và xóa mã luôn → hai máy quét cùng lúc chỉ một máy được.
async function pair({ code } = {}) {
  check.throwIfInvalid({ code: typeof code === 'string' && code !== '' ? null : 'Thiếu mã gắn máy' });

  const key = randomToken(32);
  const now = new Date();
  const elder = await Elder.findOneAndUpdate(
    { pairCodeHash: sha256(code), pairCodeExpiresAt: { $gt: now }, status: 'ACTIVE' },
    {
      // Ghi đè device → khóa của máy cũ (nếu có) hết hiệu lực
      $set: { device: { keyHash: sha256(key), pairedAt: now, lastSeenAt: now, offlineNotified: false } },
      $unset: { pairCodeHash: 1, pairCodeExpiresAt: 1 },
    },
    { new: true },
  );
  if (!elder) throw new AppError('PAIR_CODE_INVALID');

  // Khóa thật chỉ trả 1 lần ở đây; máy NCT lưu vào bộ nhớ an toàn
  return { deviceKey: key, elder: { id: elder.id, fullName: elder.fullName } };
}

// Nhiệm vụ đang chạy của sự cố → { status } cho E04 ("Đang có người tới")
async function runningMission(incidentId) {
  const m = await missionsService.runningOf(incidentId);
  return m ? { status: m.status } : null;
}

// #43 GET /device/me — E03 gọi khi mở màn; dịch vụ nền gọi mỗi 60 giây.
// wearableCode: mã vòng đang gán (máy NCT quét BLE tên đó); wearable: trạng thái vòng cho dòng 3 của E03.
async function me(elder) {
  const open = (await incidentsService.openOf([elder._id])).get(elder.id);
  const band = await wearablesService.assignedOf(elder._id);
  return {
    elder: { id: elder.id, fullName: elder.fullName },
    plan: await billingService.activePlan(elder._id),
    wearableCode: band ? band.code : null,
    wearable: band ? wearablesService.toWearable(band) : null,
    openIncident: open ? { id: open.id, status: open.status, mission: await runningMission(open.id) } : null,
  };
}

// #44 PUT /device/push-token — E02 gửi push token FCM của máy NCT
async function setPushToken(elder, { fcmToken } = {}) {
  check.throwIfInvalid({ fcmToken: check.fcmToken(fcmToken) });
  elder.device.fcmToken = fcmToken;
  await elder.save();
}

// Vị trí GPS máy NCT gửi: null (không lấy được GPS) hoặc { lat, lng, accuracyM, at }
function readLocation(loc) {
  if (loc === null || loc === undefined) return null;
  const isNum = (v, min, max) => typeof v === 'number' && v >= min && v <= max;
  const ok =
    typeof loc === 'object' &&
    isNum(loc.lat, -90, 90) &&
    isNum(loc.lng, -180, 180) &&
    (loc.accuracyM === undefined || isNum(loc.accuracyM, 0, 100000)) &&
    (loc.at === undefined || !isNaN(new Date(loc.at)));
  if (!ok) check.throwIfInvalid({ location: 'Vị trí không hợp lệ' });
  return { lat: loc.lat, lng: loc.lng, accuracyM: loc.accuracyM ?? null, at: loc.at ? new Date(loc.at) : new Date() };
}

// #45 POST /device/sos { location, cause } → { incidentId | null, noPlan } (FR-32, FR-34)
//   cause SOS (mặc định): có gói → sự cố nguồn SOS có vị trí (hoặc gộp — QT-05); không gói → SOS_NO_PLAN tới người thân (QT-11)
//   cause FALL (vòng tay phát hiện ngã): cần Advanced còn hiệu lực, không có → PLAN_REQUIRED
async function sos(elder, { location, cause = 'SOS' } = {}) {
  check.throwIfInvalid({ cause: check.oneOf(cause, ['SOS', 'FALL']) });
  const loc = readLocation(location);
  if (cause === 'FALL') {
    const plan = await billingService.activePlan(elder._id);
    if (!plan || plan.tier !== 'ADVANCED') throw new AppError('PLAN_REQUIRED');
  }
  const { incident, noPlan } = await incidentsService.raise(elder._id, cause === 'FALL' ? 'WEARABLE_FALL' : 'SOS', { location: loc });
  if (noPlan) await notifications.notify([elder.familyId], 'SOS_NO_PLAN', elder._id, { elderId: elder._id });
  return { incidentId: incident ? incident.id : null, noPlan: !!noPlan };
}

// #93 POST /device/incident/ok — NCT tự báo "Tôi ổn", hủy sự cố đang mở của chính mình (mọi nguồn)
async function ok(elder) {
  await incidentsService.elderOk(elder._id);
}

module.exports = { checkDevice, pair, me, setPushToken, sos, ok };
