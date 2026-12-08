// Nghiệp vụ camera: FR-13 (người thân thêm / sửa / xóa; NV theo dõi được giao chỉ xem). api-spec #22–#25.
// Địa chỉ RTSP có tài khoản camera nên mã hóa AES khi lưu và không bao giờ trả ra API.
// shortcut: chưa khai / gỡ đường xem trực tiếp trên MediaMTX (utils/mediamtx.js) — thêm khi làm FR-41 (#26).
const mongoose = require('mongoose');
const C = require('../config/constants');
const Camera = require('../models/Camera.model');
const Elder = require('../models/Elder.model');
const { AppError } = require('../utils/errors');
const { canAccessElder } = require('../utils/access');
const { encrypt, decrypt } = require('../utils/crypto');
const Subscription = require('../models/Subscription.model');
const socket = require('../socket');
const notifications = require('./notifications.service');
const check = require('../utils/validators');

// ---------- Hàm phụ ----------

function requireFamily(user) {
  if (user.role !== 'FAMILY') throw new AppError('FORBIDDEN');
}

// Trạng thái hiển thị: tắt giám sát → DISABLED, còn lại theo dịch vụ AI báo (LLD §3)
function cameraState(cam) {
  return cam.enabled ? cam.status : 'DISABLED';
}

// Camera (api-spec §1.5) — không có rtspUrl
function toCamera(cam) {
  return {
    id: cam.id,
    elderId: cam.elderId.toString(),
    name: cam.name,
    roomLocation: cam.roomLocation,
    enabled: cam.enabled,
    state: cameraState(cam),
    lastSeenAt: cam.lastSeenAt || null,
  };
}

// Kiểm form F11. keepRtsp = đang sửa: rtspUrl bỏ trống thì giữ địa chỉ cũ.
// Trùng tên trong cùng NCT → lỗi ở ô name (api-spec #23).
async function readInput({ name, roomLocation, rtspUrl, enabled } = {}, elderId, { cameraId, keepRtsp } = {}) {
  const sameName =
    typeof name === 'string' &&
    (await Camera.exists({ elderId, name: name.trim(), _id: { $ne: cameraId } }));
  check.throwIfInvalid({
    name: check.cameraName(name) || (sameName ? 'Tên camera đã có' : null),
    roomLocation: check.roomLocation(roomLocation),
    rtspUrl: keepRtsp && !rtspUrl ? null : check.rtspUrl(rtspUrl),
    enabled: enabled === undefined || typeof enabled === 'boolean' ? null : 'Giá trị không hợp lệ',
  });
  const data = { name: name.trim(), roomLocation: roomLocation.trim() };
  if (rtspUrl) data.rtspUrl = encrypt(rtspUrl.trim());
  if (enabled !== undefined) data.enabled = enabled;
  return data;
}

// Camera + kiểm quyền theo NCT của camera
async function findCamera(user, cameraId) {
  if (!mongoose.isValidObjectId(cameraId)) throw new AppError('NOT_FOUND');
  const cam = await Camera.findById(cameraId);
  if (!cam) throw new AppError('NOT_FOUND');
  await canAccessElder(user, cam.elderId);
  return cam;
}

// ---------- API ----------

// #22 GET /elders/:id/cameras — người thân hoặc NV theo dõi được giao
async function list(user, elderId) {
  const elder = await canAccessElder(user, elderId);
  const cams = await Camera.find({ elderId: elder._id }).sort({ createdAt: 1 });
  return cams.map(toCamera);
}

// #23 POST /elders/:id/cameras — tối đa CFG-14 camera / NCT. Không thử kết nối khi lưu (dịch vụ AI báo trạng thái sau).
async function create(user, elderId, body) {
  requireFamily(user);
  const elder = await canAccessElder(user, elderId);
  if ((await Camera.countDocuments({ elderId: elder._id })) >= C.MAX_CAMERAS) throw new AppError('CAMERA_LIMIT');
  const data = await readInput(body, elder._id);
  const cam = await Camera.create({ ...data, elderId: elder._id });
  return toCamera(cam);
}

// #24 PUT /cameras/:id — như #23, rtspUrl bỏ trống = giữ địa chỉ cũ, enabled bỏ trống = giữ
async function update(user, cameraId, body) {
  requireFamily(user);
  const cam = await findCamera(user, cameraId);
  cam.set(await readInput(body, cam.elderId, { cameraId: cam._id, keepRtsp: true }));
  await cam.save();
  return toCamera(cam);
}

// #25 DELETE /cameras/:id
async function remove(user, cameraId) {
  requireFamily(user);
  const cam = await findCamera(user, cameraId);
  await cam.deleteOne();
}

// Thẻ camera trong trang NCT (Elder.cameras ở api-spec §1.5)
async function briefOfElder(elderId) {
  const cams = await Camera.find({ elderId }).sort({ createdAt: 1 });
  return cams.map((c) => ({ id: c.id, name: c.name, state: cameraState(c) }));
}

// QT-12: xóa hồ sơ NCT thì xóa luôn camera (gọi từ elders.service)
async function removeAllOfElder(elderId) {
  await Camera.deleteMany({ elderId });
}

// ---------- API nội bộ cho dịch vụ AI ----------

// #77 GET /internal/cameras — camera bật giám sát của NCT có gói còn hiệu lực (QT-11). AI gọi mỗi 60 giây.
async function listForAi() {
  const now = new Date();
  const paid = await Subscription.find({ status: 'ACTIVE', startDate: { $lte: now }, endDate: { $gt: now } }).distinct('elderId');
  const cams = await Camera.find({ enabled: true, elderId: { $in: paid } });
  return cams.map((c) => ({ id: c.id, elderId: c.elderId.toString(), rtspUrl: decrypt(c.rtspUrl) }));
}

// #79 PUT /internal/cameras/:id/status { status } — AI báo đọc được / mất luồng RTSP (FR-33)
// ONLINE → OFFLINE thì push DEVICE_OFFLINE tới người thân (QT-10, mỗi lần chuyển 1 lần)
async function setStatus(cameraId, { status } = {}) {
  check.throwIfInvalid({ status: status ? check.oneOf(status, ['ONLINE', 'OFFLINE']) : 'Thiếu trạng thái' });
  if (!mongoose.isValidObjectId(cameraId)) throw new AppError('NOT_FOUND');
  const cam = await Camera.findById(cameraId);
  if (!cam) throw new AppError('NOT_FOUND');
  const now = new Date();
  if (status === 'ONLINE') cam.lastSeenAt = now;
  const changed = cam.status !== status;
  if (changed) {
    cam.status = status;
    cam.statusChangedAt = now;
  }
  await cam.save();
  if (!changed) return;
  const elder = await Elder.findById(cam.elderId);
  socket.emitElderUpdated(elder); // dòng C04 đổi trạng thái camera
  if (status === 'OFFLINE') await notifications.notify([elder.familyId], 'DEVICE_OFFLINE', elder._id);
}

module.exports = { list, create, update, remove, briefOfElder, removeAllOfElder, listForAi, setStatus };
