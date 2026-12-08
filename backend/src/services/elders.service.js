// Nghiệp vụ hồ sơ NCT: FR-10 quản lý hồ sơ, FR-12 gắn / gỡ máy NCT (phía người thân).
// api-spec #10–#17. Mỗi hàm tự kiểm vai trò + dữ liệu ở đầu hàm; sai thì throw AppError.
const C = require('../config/constants');
const Elder = require('../models/Elder.model');
const { AppError } = require('../utils/errors');
const { GENDERS } = require('../utils/enums');
const { canAccessElder } = require('../utils/access');
const { sha256, randomToken } = require('../utils/crypto');
const check = require('../utils/validators');
const medicalRecordsService = require('./medicalRecords.service');
const billingService = require('./billing.service');
const camerasService = require('./cameras.service');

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

// ElderSummary (api-spec §1.5) — thẻ ở F04. plan = billingService.activePlan(elder._id)
// shortcut: openIncident luôn null vì chưa có nhóm incidents — nối vào khi làm nhóm đó.
function toSummary(elder, plan) {
  return {
    id: elder.id,
    fullName: elder.fullName,
    age: check.ageFromDob(elder.dob),
    gender: elder.gender || null,
    plan,
    devicePaired: !!elder.device,
    openIncident: null,
    assigned: !!elder.assignedTo,
  };
}

// Elder (api-spec §1.5) — trang F06. cameras = camerasService.briefOfElder(elder._id)
// shortcut: wearable luôn null vì chưa có nhóm wearables.
function toElder(elder, plan, cameras = []) {
  const d = elder.device;
  return {
    ...toSummary(elder, plan),
    dob: elder.dob.toISOString().slice(0, 10),
    address: elder.address,
    phone: elder.phone || null,
    note: elder.note || null,
    device: d ? { pairedAt: d.pairedAt, lastSeenAt: d.lastSeenAt, state: deviceState(d.lastSeenAt) } : null,
    wearable: null,
    cameras,
  };
}

// Kiểm và làm sạch dữ liệu form F05 (dùng cho cả thêm và sửa). Ô không bắt buộc gửi "" coi như bỏ trống.
function readElderInput({ fullName, dob, gender, address, phone, note } = {}) {
  phone = phone ? check.normalizePhone(phone) : null;
  check.throwIfInvalid({
    fullName: check.fullName(fullName),
    dob: check.elderDob(dob),
    gender: check.oneOf(gender || null, GENDERS),
    address: check.address(address),
    phone: phone ? check.phone(phone) : null,
    note: check.text(note),
  });
  return {
    fullName: fullName.trim(),
    dob,
    gender: gender || null,
    address: address.trim(),
    phone,
    note: note && note.trim() ? note.trim() : null,
  };
}

// ---------- API ----------

// #10 GET /elders — NCT của người thân đang đăng nhập
// shortcut: api-spec muốn NCT có sự cố mở lên trước; chưa có incidents nên chỉ xếp theo tên.
async function list(user) {
  requireFamily(user);
  const elders = await Elder.find({ familyId: user._id, status: 'ACTIVE' }).sort({ fullName: 1 });
  return Promise.all(elders.map(async (e) => toSummary(e, await billingService.activePlan(e._id))));
}

// #11 POST /elders
async function create(user, body) {
  requireFamily(user);
  const data = readElderInput(body);
  const elder = await Elder.create({ ...data, familyId: user._id });
  return toElder(elder, null);
}

// #12 GET /elders/:id — người thân của NCT hoặc NV theo dõi được giao
async function get(user, elderId) {
  const elder = await canAccessElder(user, elderId);
  return toElder(elder, await billingService.activePlan(elder._id), await camerasService.briefOfElder(elder._id));
}

// #13 PUT /elders/:id
async function update(user, elderId, body) {
  requireFamily(user);
  const elder = await canAccessElder(user, elderId);
  elder.set(readElderInput(body));
  await elder.save();
  return toElder(elder, await billingService.activePlan(elder._id), await camerasService.briefOfElder(elder._id));
}

// #14 DELETE /elders/:id — xóa mềm (QT-12): còn gói (đang chạy hoặc đã mua nối tiếp) thì chặn;
// gỡ máy NCT, xóa camera và hồ sơ y tế, hồ sơ chuyển DELETED.
// shortcut: chưa chặn "sự cố mở" và chưa trả vòng tay về kho — thêm khi làm nhóm incidents, wearables.
async function remove(user, elderId) {
  requireFamily(user);
  const elder = await canAccessElder(user, elderId);
  if (await billingService.hasPaidTime(elder._id)) throw new AppError('ELDER_HAS_ACTIVE_SUBSCRIPTION');
  elder.status = 'DELETED';
  elder.deletedAt = new Date();
  elder.device = null;
  elder.pairCodeHash = undefined;
  elder.pairCodeExpiresAt = undefined;
  await elder.save();
  await camerasService.removeAllOfElder(elder._id);
  await medicalRecordsService.removeAllOfElder(elder._id);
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

module.exports = { list, create, get, update, remove, createPairCode, pairStatus, unpairDevice };
