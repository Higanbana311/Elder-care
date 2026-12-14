// Nghiệp vụ nhịp tim (FR-31 thu + phát hiện bất thường, FR-42 xem). api-spec #29, #30, #46. LLD §1.8, §4.3.
// Phát hiện bằng quy tắc ngưỡng ở backend (không dùng AI). SpO2 chỉ lưu để hiển thị, không vào phát hiện (D-56).
const C = require('../config/constants');
const HeartRateReading = require('../models/HeartRateReading.model');
const Wearable = require('../models/Wearable.model');
const { AppError } = require('../utils/errors');
const { canAccessElder } = require('../utils/access');
const check = require('../utils/validators');
const billingService = require('./billing.service');
const incidentsService = require('./incidents.service');
const wearablesService = require('./wearables.service');
const notifications = require('./notifications.service');

// Khoảng biểu đồ → { thời lượng, đơn vị gộp của $dateTrunc } (LLD §1.8)
const RANGES = {
  '1h': { ms: 3600e3, unit: 'minute', binSize: 1 },
  '24h': { ms: 86400e3, unit: 'minute', binSize: 10 },
  '7d': { ms: 7 * 86400e3, unit: 'hour', binSize: 1 },
};

const outOfRange = (bpm) => bpm < C.HR_LOW || bpm > C.HR_HIGH;

// LLD §4.3 — hàm thuần: mọi bản ghi trong cửa sổ đều thấp → LOW, đều cao → HIGH; ít hơn minCount bản ghi → null
function isAbnormal(rows, { low = C.HR_LOW, high = C.HR_HIGH, minCount = C.HR_MIN_READINGS } = {}) {
  if (rows.length < minCount) return null;
  if (rows.every((r) => r.bpm < low)) return 'LOW';
  if (rows.every((r) => r.bpm > high)) return 'HIGH';
  return null;
}

// Xem nhịp tim (#29, #30): người thân / NV theo dõi xem được NCT, NCT có Advanced còn hiệu lực
async function elderWithAdvanced(user, elderId) {
  const elder = await canAccessElder(user, elderId);
  const plan = await billingService.activePlan(elder._id);
  if (!plan || plan.tier !== 'ADVANCED') throw new AppError('PLAN_REQUIRED');
  return elder;
}

// Bản ghi mới nhất của NCT → { bpm, spo2, time, abnormal } | null (dùng cả ở C04)
async function latestOf(elderId) {
  const r = await HeartRateReading.findOne({ 'meta.elderId': elderId }).sort({ time: -1 });
  return r ? { bpm: r.bpm, spo2: r.spo2 ?? null, time: r.time, abnormal: outOfRange(r.bpm) } : null;
}

// Đọc và kiểm từng bản ghi máy NCT gửi (api-spec #46)
function readReadings(readings) {
  const now = Date.now();
  const okReading = (r) => {
    const t = r && new Date(r.time).getTime();
    return (
      r &&
      // bpm null = vòng chưa đo được (chưa đeo, hoặc đeo nhưng chưa có số) — vẫn báo đeo / pin cho F14 "Chưa đeo" / "Đang đo"
      (r.bpm === null || (Number.isInteger(r.bpm) && r.bpm >= 20 && r.bpm <= 250)) &&
      (r.spo2 === null || r.spo2 === undefined || (Number.isInteger(r.spo2) && r.spo2 >= 70 && r.spo2 <= 100)) &&
      typeof r.worn === 'boolean' &&
      Number.isInteger(r.battery) && r.battery >= 0 && r.battery <= 100 &&
      !isNaN(t) && t <= now + 60e3 && t >= now - C.HR_MAX_AGE_MINUTES * 60e3 // cho lệch đồng hồ 1 phút
    );
  };
  const ok = Array.isArray(readings) && readings.length >= 1 && readings.length <= C.HR_MAX_READINGS && readings.every(okReading);
  check.throwIfInvalid({ readings: ok ? null : 'Dữ liệu nhịp tim không hợp lệ' });
  return readings
    .map((r) => ({ bpm: r.bpm, spo2: r.spo2 ?? null, worn: r.worn, battery: r.battery, time: new Date(r.time) }))
    .sort((a, b) => a.time - b.time);
}

// "YYYY-MM-DD" theo giờ Việt Nam — thông báo pin yếu tối đa 1 lần / ngày
const vnDay = (d) => new Date(d.getTime() + 7 * 3600e3).toISOString().slice(0, 10);

// ---------- API máy NCT ----------

// #46 POST /device/heart-rate { readings: [{bpm, spo2, worn, battery, time}] } → { accepted } — LLD §4.3
async function ingest(elder, { readings } = {}) {
  const rows = readReadings(readings);
  const plan = await billingService.activePlan(elder._id);
  if (!plan || plan.tier !== 'ADVANCED') throw new AppError('PLAN_REQUIRED');
  const band = await wearablesService.assignedOf(elder._id);
  if (!band) throw new AppError('WEARABLE_NOT_AVAILABLE');

  // 1. Chỉ lưu bản ghi đang đeo và có nhịp tim (FR-31)
  const worn = rows.filter((r) => r.worn && r.bpm !== null);
  if (worn.length) {
    await HeartRateReading.insertMany(worn.map((r) => ({ time: r.time, meta: { elderId: elder._id, wearableId: band._id }, bpm: r.bpm, spo2: r.spo2 })));
  }

  // 2. Trạng thái vòng theo bản ghi mới nhất; pin yếu → báo người thân 1 lần / ngày
  const last = rows[rows.length - 1];
  const set = { battery: last.battery, worn: last.worn, lastSeenAt: last.time, offlineNotified: false };
  const unset = {};
  // Mốc bắt đầu tháo vòng: lần tháo tiếp diễn từ lần gửi trước thì giữ mốc cũ, ngược lại = bản ghi tháo đầu tiên
  // sau bản ghi đang đeo cuối cùng của lần gửi này. Đang đeo → xóa mốc (hết cảnh báo không đeo).
  if (last.worn) {
    Object.assign(unset, { notWornSince: 1, notWornAlertedAt: 1, notWornAlertCount: 1 });
  } else {
    const lastWornIdx = rows.map((r) => r.worn).lastIndexOf(true);
    if (lastWornIdx >= 0 || !band.notWornSince) {
      set.notWornSince = rows[lastWornIdx + 1].time;
      Object.assign(unset, { notWornAlertedAt: 1, notWornAlertCount: 1 });
    }
  }
  const lowBattery = last.battery < C.LOW_BATTERY_PERCENT && (!band.lowBatteryNotifiedAt || vnDay(band.lowBatteryNotifiedAt) !== vnDay(new Date()));
  if (lowBattery) set.lowBatteryNotifiedAt = new Date();
  await Wearable.updateOne({ _id: band._id }, { $set: set, $unset: unset });
  if (lowBattery) await notifications.notify([elder.familyId], 'WEARABLE_LOW_BATTERY', elder._id, { elderId: elder._id, battery: last.battery });

  // 3. Phát hiện: mọi bản ghi đang đeo trong CFG-03 tính tới bản mới nhất của lần gửi này
  if (worn.length) {
    const end = worn[worn.length - 1].time;
    const window = await HeartRateReading.find({
      'meta.elderId': elder._id,
      time: { $gt: new Date(end.getTime() - C.HR_WINDOW_MINUTES * 60e3), $lte: end },
    }).sort({ time: 1 });
    if (isAbnormal(window)) {
      await incidentsService.raise(elder._id, 'HEART_RATE', { series: window.map((r) => ({ bpm: r.bpm, time: r.time })) });
    }
  }
  return { accepted: worn.length };
}

// ---------- API người thân / NV theo dõi ----------

// #29 GET /elders/:id/heart-rate?range=1h|24h|7d → { points: [{time, avg, min, max}], outOfRangeCount, low, high }
async function series(user, elderId, { range = '1h' } = {}) {
  check.throwIfInvalid({ range: check.oneOf(range, Object.keys(RANGES)) });
  const elder = await elderWithAdvanced(user, elderId);
  return seriesOf(elder._id, range);
}

// Biểu đồ của một NCT trong khoảng range tính lùi từ end (mặc định bây giờ) — không kiểm quyền, nơi gọi tự kiểm.
// Trang "Thiết bị vòng tay" dùng end = lúc tháo vòng (lúc không đeo không có bản ghi).
async function seriesOf(elderId, range, end = new Date()) {
  const { ms, unit, binSize } = RANGES[range];
  const match = { 'meta.elderId': elderId, time: { $gte: new Date(end.getTime() - ms), $lte: end } };
  const [points, outOfRangeCount] = await Promise.all([
    HeartRateReading.aggregate([
      { $match: match },
      { $group: { _id: { $dateTrunc: { date: '$time', unit, binSize } }, avg: { $avg: '$bpm' }, min: { $min: '$bpm' }, max: { $max: '$bpm' } } },
      { $sort: { _id: 1 } },
    ]),
    HeartRateReading.countDocuments({ ...match, $or: [{ bpm: { $lt: C.HR_LOW } }, { bpm: { $gt: C.HR_HIGH } }] }),
  ]);
  return {
    points: points.map((p) => ({ time: p._id, avg: Math.round(p.avg), min: p.min, max: p.max })),
    outOfRangeCount,
    low: C.HR_LOW,
    high: C.HR_HIGH,
  };
}

// #30 GET /elders/:id/heart-rate/latest → { bpm, spo2, time, abnormal, wearable } hoặc { bpm: null, wearable }
async function latest(user, elderId) {
  const elder = await elderWithAdvanced(user, elderId);
  const band = await wearablesService.assignedOf(elder._id);
  const wearable = band ? wearablesService.toWearable(band) : null;
  return { ...((await latestOf(elder._id)) || { bpm: null }), wearable };
}

module.exports = { isAbnormal, latestOf, ingest, series, seriesOf, latest };
