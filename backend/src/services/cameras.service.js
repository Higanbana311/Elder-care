// Nghiệp vụ camera: FR-13 (người thân thêm / sửa / xóa; NV theo dõi được giao chỉ xem), FR-41 xem trực tiếp.
// api-spec #22–#26, #80. Địa chỉ RTSP có tài khoản camera nên mã hóa AES khi lưu và không bao giờ trả ra API.
// Xem trực tiếp: mỗi camera bật giám sát là một đường "cam_<id>" trên MediaMTX (khai khi thêm / sửa / xóa và lúc khởi động);
// #26 cấp token xem 5 phút; MediaMTX hỏi #80 mỗi lần có người đọc luồng.
const mongoose = require('mongoose');
const jwt = require('jsonwebtoken');
const env = require('../config/env');
const mediamtx = require('../utils/mediamtx');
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
  await syncPath(cam);
  return toCamera(cam);
}

// #24 PUT /cameras/:id — như #23, rtspUrl bỏ trống = giữ địa chỉ cũ, enabled bỏ trống = giữ
async function update(user, cameraId, body) {
  requireFamily(user);
  const cam = await findCamera(user, cameraId);
  cam.set(await readInput(body, cam.elderId, { cameraId: cam._id, keepRtsp: true }));
  await cam.save();
  await syncPath(cam);
  return toCamera(cam);
}

// #25 DELETE /cameras/:id
async function remove(user, cameraId) {
  requireFamily(user);
  const cam = await findCamera(user, cameraId);
  await cam.deleteOne();
  await mediamtx.removePath(cam.id);
}

// Thẻ camera trong trang NCT (Elder.cameras ở api-spec §1.5)
async function briefOfElder(elderId) {
  const cams = await Camera.find({ elderId }).sort({ createdAt: 1 });
  return cams.map((c) => ({ id: c.id, name: c.name, state: cameraState(c) }));
}

// QT-12: xóa hồ sơ NCT thì xóa luôn camera (gọi từ elders.service)
async function removeAllOfElder(elderId) {
  const cams = await Camera.find({ elderId });
  await Camera.deleteMany({ elderId });
  for (const c of cams) await mediamtx.removePath(c.id);
}

// ---------- Xem trực tiếp (FR-41) ----------

// Camera bật giám sát → khai đường trên MediaMTX; tắt → gỡ (không ai xem được camera đã tắt)
function syncPath(cam) {
  return cam.enabled ? mediamtx.setPath(cam.id, decrypt(cam.rtspUrl)) : mediamtx.removePath(cam.id);
}

// Lúc khởi động backend: khai lại mọi camera (MediaMTX không lưu cấu hình qua API khi khởi động lại)
async function syncLivePaths() {
  if (!env.MEDIAMTX_API) return;
  for (const cam of await Camera.find()) {
    try {
      await syncPath(cam);
    } catch (err) {
      // một camera hỏng dữ liệu (vd thiếu rtspUrl) không được làm sập cả backend lúc khởi động
      console.error('Không khai được đường xem camera', cam.id, err.message);
    }
  }
}

// #26 POST /cameras/:id/live → { hlsUrl, token, expiresAt } (LLD §4.7, CFG-11).
// Người thân của NCT hoặc NV theo dõi được giao (canAccessElder chặn Admin — QT-02). Camera phải bật và ONLINE.
// Trình phát gửi token ở header "Authorization: Bearer" cho mọi yêu cầu HLS (URL đoạn video không mang theo ?token).
async function startLive(user, cameraId) {
  const cam = await findCamera(user, cameraId);
  if (!env.MEDIAMTX_HLS || !cam.enabled || cam.status !== 'ONLINE') throw new AppError('LIVE_NOT_AVAILABLE');
  const token = jwt.sign({ purpose: 'live', cam: cam.id }, env.JWT_SECRET, { expiresIn: C.LIVE_MINUTES * 60 });
  return {
    hlsUrl: `${env.PUBLIC_URL}/live/cam_${cam.id}/index.m3u8?token=${token}`,
    token,
    expiresAt: new Date(jwt.decode(token).exp * 1000),
  };
}

// #80 POST /internal/live-auth — MediaMTX hỏi mỗi lần có người đọc luồng (body: action, path, token, query…).
// Chỉ cho đọc (read) đúng đường của token còn hạn → { expireAt } để MediaMTX tự cắt phiên khi hết 5 phút; sai → null (401).
function liveAuth({ action, path, token, query } = {}) {
  if (action !== 'read') return null;
  const t = token || new URLSearchParams(query || '').get('token');
  try {
    const p = jwt.verify(t || '', env.JWT_SECRET);
    if (p.purpose !== 'live' || path !== 'cam_' + p.cam) return null;
    return { expireAt: new Date(p.exp * 1000).toISOString() };
  } catch {
    return null;
  }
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
  if (status === 'OFFLINE') await notifications.notify([elder.familyId], 'DEVICE_OFFLINE', elder._id, { elderId: elder._id, device: `Camera "${cam.name}"` });
}

// #72 GET /admin/cameras?q=&state= [P] — Admin chỉ xem (FR-63, QT-02: không có luồng hình). q tìm theo tên NCT / tên camera.
async function adminList(user, query = {}) {
  if (user.role !== 'ADMIN') throw new AppError('FORBIDDEN');
  const { q, state } = query;
  check.throwIfInvalid({ state: check.oneOf(state || null, ['ONLINE', 'OFFLINE', 'DISABLED']) });
  const { page, size, skip } = check.readPage(query);
  const conds = [];
  if (state === 'DISABLED') conds.push({ enabled: false });
  else if (state) conds.push({ enabled: true, status: state });
  if (q && q.trim()) {
    const re = new RegExp(check.escapeRegex(q.trim()), 'i');
    conds.push({ $or: [{ name: re }, { elderId: { $in: await Elder.find({ fullName: re }).distinct('_id') } }] });
  }
  const filter = conds.length ? { $and: conds } : {};
  const [cams, total] = await Promise.all([Camera.find(filter).sort({ createdAt: -1 }).skip(skip).limit(size), Camera.countDocuments(filter)]);
  const name = new Map((await Elder.find({ _id: { $in: cams.map((c) => c.elderId) } })).map((e) => [e.id, e.fullName]));
  const items = cams.map((c) => ({
    id: c.id,
    name: c.name,
    roomLocation: c.roomLocation,
    state: cameraState(c),
    lastSeenAt: c.lastSeenAt || null,
    elder: { id: c.elderId.toString(), fullName: name.get(c.elderId.toString()) || null },
  }));
  return { items, page, size, total };
}

module.exports = { list, create, update, remove, briefOfElder, removeAllOfElder, syncLivePaths, startLive, liveAuth, listForAi, setStatus, adminList };
