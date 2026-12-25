// Nghiệp vụ hồ sơ NCT: FR-10 quản lý hồ sơ, FR-12 gắn / gỡ máy NCT (phía người thân), FR-33 trạng thái thiết bị.
// api-spec #10–#17. Mỗi hàm tự kiểm vai trò + dữ liệu ở đầu hàm; sai thì throw AppError.
const C = require('../config/constants');
const Elder = require('../models/Elder.model');
const User = require('../models/User.model');
const Profile = require('../models/Profile.model');
const { AppError } = require('../utils/errors');
const { GENDERS, BLOOD_TYPES, CONDITIONS } = require('../utils/enums');
const { canAccessElder } = require('../utils/access');
const { sha256, randomToken, encrypt } = require('../utils/crypto');
const check = require('../utils/validators');
const medicalRecordsService = require('./medicalRecords.service');
const billingService = require('./billing.service');
const camerasService = require('./cameras.service');
const incidentsService = require('./incidents.service');
const wearablesService = require('./wearables.service');
const heartRateService = require('./heartRate.service');

// ---------- Hàm phụ ----------

// Chỉ người thân được thêm / sửa / xóa / gắn máy
function requireFamily(user) {
  if (user.role !== 'FAMILY') throw new AppError('FORBIDDEN');
}

// Máy NCT còn gửi tín hiệu trong CFG-05 thì ONLINE (QT-10)
function deviceState(lastSeenAt) {
  const limit = Date.now() - C.OFFLINE_AFTER_MINUTES * 60000;
  return lastSeenAt && lastSeenAt.getTime() > limit ? 'ONLINE' : 'OFFLINE';
}

// ElderSummary (api-spec §1.5) — thẻ ở F04. plan = billingService.activePlan(elder._id), openIncident từ incidentsService.openOf
function toSummary(elder, plan, openIncident = null) {
  return {
    id: elder.id,
    fullName: elder.fullName,
    age: check.ageFromDob(elder.dob),
    gender: elder.gender || null,
    plan,
    devicePaired: !!elder.device,
    openIncident,
    assigned: !!elder.assignedTo,
  };
}

// Elder (api-spec §1.5) — trang F06. cameras = camerasService.briefOfElder(elder._id), wearable = Wearable | null
function toElder(elder, plan, cameras = [], openIncident = null, wearable = null) {
  const d = elder.device;
  return {
    ...toSummary(elder, plan, openIncident),
    dob: elder.dob.toISOString().slice(0, 10),
    address: elder.address,
    phone: elder.phone || null,
    note: elder.note || null,
    idNumber: elder.idNumber(),
    bloodType: elder.bloodType || null,
    ...elder.history(),
    device: d ? { pairedAt: d.pairedAt, lastSeenAt: d.lastSeenAt, state: deviceState(d.lastSeenAt) } : null,
    wearable,
    cameras,
  };
}

// Chữ không bắt buộc: bỏ khoảng trắng 2 đầu, rỗng → null, có chữ → mã hóa AES (NFR-13)
function encryptText(v) {
  return typeof v === 'string' && v.trim() ? encrypt(v.trim()) : null;
}

// Kiểm và làm sạch dữ liệu form F05 (dùng cho cả thêm và sửa). Ô không bắt buộc gửi "" coi như bỏ trống.
// Các ô theo Giấy khám sức khỏe Mẫu số 03: phần hành chính + tiền sử bệnh.
function readElderInput(body = {}) {
  const { fullName, dob, gender, address, note, bloodType, conditions, otherCondition, familyHistory, treatment } = body;
  const phone = body.phone ? check.normalizePhone(body.phone) : null;
  const idNumber = typeof body.idNumber === 'string' ? body.idNumber.replace(/\s/g, '') : body.idNumber;
  check.throwIfInvalid({
    fullName: check.fullName(fullName),
    dob: check.elderDob(dob),
    gender: check.oneOf(gender || null, GENDERS),
    idNumber: idNumber ? check.idNumber(idNumber) : null,
    address: check.address(address),
    phone: phone ? check.phone(phone) : null,
    note: check.text(note),
    bloodType: check.oneOf(bloodType || null, BLOOD_TYPES),
    conditions: check.listOf(conditions, CONDITIONS),
    otherCondition: check.text(otherCondition),
    familyHistory: check.text(familyHistory),
    treatment: check.text(treatment),
  });
  return {
    fullName: fullName.trim(),
    dob,
    gender: gender || null,
    idNumberEnc: idNumber ? encrypt(idNumber) : null,
    address: address.trim(),
    phone,
    note: note && note.trim() ? note.trim() : null,
    bloodType: bloodType || null,
    conditions: conditions && conditions.length ? encrypt(conditions.join(',')) : null,
    otherCondition: encryptText(otherCondition),
    familyHistory: encryptText(familyHistory),
    treatment: encryptText(treatment),
  };
}

// Elder đầy đủ cho F06 / C05
async function fullElder(elder) {
  const [open, plan, cameras, band] = await Promise.all([
    incidentsService.openOf([elder._id]),
    billingService.activePlan(elder._id),
    camerasService.briefOfElder(elder._id),
    wearablesService.assignedOf(elder._id),
  ]);
  return toElder(elder, plan, cameras, open.get(elder.id) || null, band ? wearablesService.toWearable(band) : null);
}

// ---------- API ----------

// Có sự cố mở lên đầu, còn lại theo tên (danh sách đã xếp theo tên — sort giữ thứ tự cũ khi bằng nhau)
function openFirst(items) {
  return items.sort((a, b) => !!b.openIncident - !!a.openIncident);
}

// #10 GET /elders — NCT của người thân đang đăng nhập; có sự cố mở lên trước
async function list(user) {
  requireFamily(user);
  const elders = await Elder.find({ familyId: user._id, status: 'ACTIVE' }).sort({ fullName: 1 });
  const open = await incidentsService.openOf(elders.map((e) => e._id));
  const items = await Promise.all(elders.map(async (e) => toSummary(e, await billingService.activePlan(e._id), open.get(e.id) || null)));
  return openFirst(items);
}

// #51 GET /monitor/elders — C04: NCT giao cho mình + NCT có gói chưa phân công (FR-40)
async function listForMonitor(user) {
  if (user.role !== 'MONITOR') throw new AppError('FORBIDDEN');
  const elders = await Elder.find({ status: 'ACTIVE', $or: [{ assignedTo: user._id }, { assignedTo: null }] }).sort({ fullName: 1 });
  const open = await incidentsService.openOf(elders.map((e) => e._id));
  // Promise.all: hỏi database cho mọi NCT cùng lúc, không chờ xong người này mới sang người kia (thứ tự theo tên vẫn giữ nguyên)
  const items = await Promise.all(
    elders.map(async (e) => {
      const [plan, band, cameraStates] = await Promise.all([
        billingService.activePlan(e._id),
        wearablesService.assignedOf(e._id),
        camerasService.briefOfElder(e._id),
      ]);
      if (!e.assignedTo && !plan) return null; // NCT chưa phân công chỉ hiện khi có gói còn hiệu lực
      return {
        ...toSummary(e, plan, open.get(e.id) || null),
        latestHeartRate: band ? await heartRateService.latestOf(e._id) : null,
        deviceState: e.device ? deviceState(e.device.lastSeenAt) : null,
        wearableState: band ? wearablesService.toWearable(band).state : null,
        wearableStatus: band ? band.status : null, // ASSIGNED | PENDING_CHECK ("Chờ kiểm tra" — C04 hiện nhãn)
        cameraStates,
      };
    }),
  );
  return openFirst(items.filter(Boolean)); // bỏ các NCT trả null ở trên
}

// #11 POST /elders
async function create(user, body) {
  requireFamily(user);
  const data = readElderInput(body);
  const elder = await Elder.create({ ...data, familyId: user._id });
  return toElder(elder, null);
}

// #12 GET /elders/:id — người thân của NCT hoặc NV theo dõi được giao.
// NV theo dõi nhận thêm family { fullName, phone } để gọi điện cho người thân (C05).
async function get(user, elderId) {
  const elder = await canAccessElder(user, elderId);
  const out = await fullElder(elder);
  if (user.role === 'MONITOR') {
    const [family, profile] = await Promise.all([User.findById(elder.familyId), Profile.findOne({ userId: elder.familyId })]);
    out.family = { fullName: profile ? profile.fullName : null, phone: family ? family.phone : null };
  }
  return out;
}

// #13 PUT /elders/:id
async function update(user, elderId, body) {
  requireFamily(user);
  const elder = await canAccessElder(user, elderId);
  elder.set(readElderInput(body));
  await elder.save();
  return fullElder(elder);
}

// #14 DELETE /elders/:id — xóa mềm (QT-12): còn gói (đang chạy hoặc đã mua nối tiếp) thì chặn;
// gỡ máy NCT, xóa camera và hồ sơ y tế, trả vòng tay về kho, hồ sơ chuyển DELETED.
async function remove(user, elderId) {
  requireFamily(user);
  const elder = await canAccessElder(user, elderId);
  const hasOpenIncident = (await incidentsService.openOf([elder._id])).size > 0;
  if (hasOpenIncident || (await billingService.hasPaidTime(elder._id))) throw new AppError('ELDER_HAS_ACTIVE_SUBSCRIPTION');
  elder.status = 'DELETED';
  elder.deletedAt = new Date();
  elder.device = null;
  elder.pairCodeHash = undefined;
  elder.pairCodeExpiresAt = undefined;
  await elder.save();
  await camerasService.removeAllOfElder(elder._id);
  await medicalRecordsService.removeAllOfElder(elder._id);
  await wearablesService.release(elder._id, user); // vòng về kho
}

// #15 POST /elders/:id/pair-code — tạo mã QR mới, mã cũ mất hiệu lực (LLD §4.1 bước 1)
async function createPairCode(user, elderId) {
  requireFamily(user);
  const elder = await canAccessElder(user, elderId);
  const code = randomToken(16);
  const expiresAt = new Date(Date.now() + C.PAIR_CODE_MINUTES * 60000);
  elder.pairCodeHash = sha256(code); // DB chỉ giữ bản băm, mã thật chỉ trả 1 lần ở đây
  elder.pairCodeExpiresAt = expiresAt;
  await elder.save();
  return { code, qrText: 'eldercare://pair?code=' + code, expiresAt };
}

// #16 GET /elders/:id/pair-status?since=<ISO> — F07 hỏi mỗi 2 giây xem máy NCT đã quét chưa
// since = lúc tạo mã; máy gắn sau thời điểm đó mới tính là "vừa gắn" (LLD §4.1 bước 3)
async function pairStatus(user, elderId, { since } = {}) {
  requireFamily(user);
  const sinceDate = since ? new Date(since) : new Date(0);
  if (isNaN(sinceDate)) check.throwIfInvalid({ since: 'Thời điểm không hợp lệ' });
  const elder = await canAccessElder(user, elderId);
  const pairedAt = elder.device ? elder.device.pairedAt : null;
  return { paired: !!pairedAt && pairedAt > sinceDate, pairedAt };
}

// #17 DELETE /elders/:id/device — gỡ máy NCT; máy cũ gọi API kế tiếp sẽ nhận DEVICE_KEY_INVALID
async function unpairDevice(user, elderId) {
  requireFamily(user);
  const elder = await canAccessElder(user, elderId);
  elder.device = null;
  await elder.save();
}

module.exports = { listForMonitor, list, create, get, update, remove, createPairCode, pairStatus, unpairDevice };
