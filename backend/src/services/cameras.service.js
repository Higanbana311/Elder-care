// Nghiệp vụ camera: FR-13 (người thân thêm / sửa / xóa; NV theo dõi được giao chỉ xem), FR-41 xem trực tiếp.
// Hai loại camera: RTSP (cùng mạng máy chủ) và IMOU (camera Wi-Fi qua cloud Imou, mạng nào cũng được — imou.service).
// api-spec #22–#26, #80. Địa chỉ RTSP có tài khoản camera nên mã hóa AES khi lưu và không bao giờ trả ra API.
// Xem trực tiếp: mỗi camera bật giám sát là một đường "cam_<id>" trên MediaMTX (khai khi thêm / sửa / xóa và lúc khởi động);
// #26 cấp token xem 5 phút; MediaMTX hỏi #80 mỗi lần có người đọc luồng.
// Duyệt: camera người thân thêm ở trạng thái Chờ duyệt; Admin duyệt / từ chối ở C12 (#72b). Chưa duyệt thì không khai MediaMTX,
// AI không phân tích, không xem trực tiếp. Sửa địa chỉ / serial của camera đã duyệt, hoặc sửa camera bị từ chối → chờ duyệt lại.
const mongoose = require('mongoose');
const jwt = require('jsonwebtoken');
const env = require('../config/env');
const mediamtx = require('../utils/mediamtx');
const C = require('../config/constants');
const Camera = require('../models/Camera.model');
const Elder = require('../models/Elder.model');
const Profile = require('../models/Profile.model');
const User = require('../models/User.model');
const { AppError } = require('../utils/errors');
const { canAccessElder } = require('../utils/access');
const { encrypt, decrypt } = require('../utils/crypto');
const Subscription = require('../models/Subscription.model');
const socket = require('../socket');
const notifications = require('./notifications.service');
const imou = require('./imou.service');
const imouLive = require('./imouLive.service');
const check = require('../utils/validators');

// ---------- Hàm phụ ----------

function requireFamily(user) {
  if (user.role !== 'FAMILY') throw new AppError('FORBIDDEN');
}

// Trạng thái duyệt: camera trước khi có bước duyệt không có trường → coi như đã duyệt
function approvalOf(cam) {
  return cam.approval || 'APPROVED';
}
// Điều kiện lọc camera đã duyệt (gồm camera cũ không có trường)
const APPROVED_FILTER = { approval: { $nin: ['PENDING', 'REJECTED'] } };

// Trạng thái hiển thị: tắt giám sát → DISABLED, còn lại theo dịch vụ AI báo (LLD §3)
function cameraState(cam) {
  return cam.enabled ? cam.status : 'DISABLED';
}

// Camera (api-spec §1.5) — không có rtspUrl. serial = số in trên camera (mã quản lí), camera cũ có thể null.
function toCamera(cam) {
  return {
    id: cam.id,
    elderId: cam.elderId.toString(),
    provider: cam.provider || 'RTSP',
    serial: cam.serial || null,
    name: cam.name,
    roomLocation: cam.roomLocation,
    enabled: cam.enabled,
    state: cameraState(cam),
    approval: approvalOf(cam),
    rejectReason: approvalOf(cam) === 'REJECTED' ? cam.rejectReason || null : null,
    lastSeenAt: cam.lastSeenAt || null,
  };
}

// Số serial: bỏ khoảng trắng, viết hoa (tem dán có thể in cách quãng)
function normalizeSerial(v) {
  return typeof v === 'string' ? v.replace(/\s/g, '').toUpperCase() : v;
}

// Kiểm form F11. cam = camera đang sửa (null khi thêm). Loại camera chọn lúc thêm, không đổi được.
// RTSP: rtspUrl bắt buộc khi thêm, sửa bỏ trống = giữ địa chỉ cũ. IMOU: không có rtspUrl; serial không đổi được (đã gắn cloud).
// Trùng tên trong cùng NCT → lỗi ở ô name; serial đã gắn với camera khác (của bất kỳ NCT nào) → lỗi ở ô serial (api-spec #23).
// Trả { data, deviceCode } — deviceCode (Safety Code của camera Imou) chỉ dùng để gắn, không lưu.
async function readInput({ provider, serial, deviceCode, name, roomLocation, rtspUrl, enabled } = {}, elderId, cam = null) {
  serial = normalizeSerial(serial);
  const kind = cam ? cam.provider || 'RTSP' : provider || 'RTSP';
  const sameName =
    typeof name === 'string' &&
    (await Camera.exists({ elderId, name: name.trim(), _id: { $ne: cam?._id } }));
  const badSerial = check.cameraSerial(serial);
  const sameSerial = !badSerial && (await Camera.exists({ serial, _id: { $ne: cam?._id } }));
  let providerError = check.oneOf(kind, ['RTSP', 'IMOU']);
  if (!providerError && cam && provider && provider !== kind) providerError = 'Không đổi được loại camera. Hãy xóa và thêm lại.';
  if (!providerError && !cam && kind === 'IMOU' && !imou.configured()) providerError = 'Máy chủ chưa cấu hình camera Imou';
  let serialError = badSerial || (sameSerial ? 'Số serial đã gắn với camera khác' : null);
  if (!serialError && cam && kind === 'IMOU' && serial !== cam.serial) serialError = 'Không đổi được serial của camera Imou. Hãy xóa và thêm lại.';
  check.throwIfInvalid({
    provider: providerError,
    serial: serialError,
    name: check.cameraName(name) || (sameName ? 'Tên camera đã có' : null),
    roomLocation: check.roomLocation(roomLocation),
    rtspUrl: kind === 'IMOU' || (cam && !rtspUrl) ? null : check.rtspUrl(rtspUrl),
    enabled: enabled === undefined || typeof enabled === 'boolean' ? null : 'Giá trị không hợp lệ',
  });
  const data = { provider: kind, serial, name: name.trim(), roomLocation: roomLocation.trim() };
  if (kind === 'RTSP' && rtspUrl) data.rtspUrl = encrypt(rtspUrl.trim());
  if (enabled !== undefined) data.enabled = enabled;
  return { data, deviceCode: typeof deviceCode === 'string' ? deviceCode.trim() : '' };
}

// Hai người thêm cùng serial cùng lúc: index unique chặn bản thứ hai → báo như trùng serial
async function saveCamera(cam) {
  try {
    await cam.save();
  } catch (err) {
    if (err.code === 11000) check.throwIfInvalid({ serial: 'Số serial đã gắn với camera khác' });
    throw err;
  }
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
  const { data, deviceCode } = await readInput(body, elder._id);
  const cam = new Camera({ ...data, elderId: elder._id, approval: 'PENDING' }); // chờ Admin duyệt
  if (cam.provider === 'IMOU') {
    await imou.bind(cam.serial, deviceCode); // gắn vào tài khoản ElderCare trên cloud Imou
    if (await imou.isOnline(cam.serial).catch(() => false)) Object.assign(cam, { status: 'ONLINE', lastSeenAt: new Date(), statusChangedAt: new Date() });
  }
  await saveCamera(cam);
  await syncPath(cam);
  return toCamera(cam);
}

// #24 PUT /cameras/:id — như #23 (serial bắt buộc), rtspUrl bỏ trống = giữ địa chỉ cũ, enabled bỏ trống = giữ
async function update(user, cameraId, body) {
  requireFamily(user);
  const cam = await findCamera(user, cameraId);
  const { data } = await readInput(body, cam.elderId, cam);
  // Đổi nguồn hình (địa chỉ RTSP / serial) của camera đã duyệt, hoặc sửa lại camera bị từ chối → gửi duyệt lại
  const sourceChanged = Boolean(data.rtspUrl) || (data.serial || null) !== (cam.serial || null);
  if (approvalOf(cam) === 'REJECTED' || (approvalOf(cam) === 'APPROVED' && sourceChanged)) {
    Object.assign(data, { approval: 'PENDING', rejectReason: undefined, reviewedAt: undefined, reviewedBy: undefined });
  }
  cam.set(data);
  await saveCamera(cam);
  await syncPath(cam);
  return toCamera(cam);
}

// #25 DELETE /cameras/:id
async function remove(user, cameraId) {
  requireFamily(user);
  const cam = await findCamera(user, cameraId);
  await cam.deleteOne();
  await syncPath({ id: cam.id, provider: cam.provider, enabled: false }); // RTSP: gỡ đường MediaMTX; Imou: quên link cloud
  if (cam.provider === 'IMOU') await imou.unbind(cam.serial); // người nhà gắn lại vào Imou Life được
}

// Thẻ camera trong trang NCT (Elder.cameras ở api-spec §1.5)
async function briefOfElder(elderId) {
  const cams = await Camera.find({ elderId }).sort({ createdAt: 1 });
  return cams.map((c) => ({ id: c.id, serial: c.serial || null, name: c.name, state: cameraState(c), approval: approvalOf(c) }));
}

// QT-12: xóa hồ sơ NCT thì xóa luôn camera (gọi từ elders.service)
async function removeAllOfElder(elderId) {
  const cams = await Camera.find({ elderId });
  await Camera.deleteMany({ elderId });
  for (const c of cams) {
    await syncPath({ id: c.id, provider: c.provider, enabled: false });
    if (c.provider === 'IMOU') await imou.unbind(c.serial);
  }
}

// ---------- Xem trực tiếp (FR-41) ----------

// Nguồn hình của camera: RTSP → địa chỉ đã lưu; IMOU → link HLS của cloud Imou (lấy mới mỗi lần, link có hạn dùng)
async function streamUrl(cam) {
  return cam.provider === 'IMOU' ? imou.liveUrl(cam.serial) : decrypt(cam.rtspUrl);
}

// Camera RTSP bật giám sát và đã duyệt → khai đường trên MediaMTX; tắt / chưa duyệt → gỡ (không ai xem được).
// Camera Imou không đi qua MediaMTX (imouLive.service) → chỉ quên link cloud đã nhớ (máy không chạy MediaMTX vẫn xem được).
async function syncPath(cam) {
  if (cam.provider === 'IMOU') return imouLive.forget(cam.id);
  if (!cam.enabled || approvalOf(cam) !== 'APPROVED') return mediamtx.removePath(cam.id);
  try {
    await mediamtx.setPath(cam.id, await streamUrl(cam));
  } catch (err) {
    console.error(`Không khai được đường xem camera ${cam.id}:`, err.message);
  }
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
// Camera Imou: hỏi cloud xem camera có online không (cập nhật trạng thái luôn), lấy link HLS mới rồi xem thẳng qua backend
// (/live/imou/..., không cần MediaMTX). Camera RTSP: qua MediaMTX (/live/cam_<id>/...), cần MEDIAMTX_HLS.
async function startLive(user, cameraId) {
  const cam = await findCamera(user, cameraId);
  if (approvalOf(cam) !== 'APPROVED') throw new AppError('CAMERA_NOT_APPROVED');
  if (!cam.enabled) throw new AppError('LIVE_NOT_AVAILABLE');
  let path;
  if (cam.provider === 'IMOU') {
    const online = await imou.isOnline(cam.serial).catch(() => false);
    await setStatus(cam.id, { status: online ? 'ONLINE' : 'OFFLINE' });
    if (!online) throw new AppError('LIVE_NOT_AVAILABLE');
    const url = await imouLive.playlistUrl(cam.id, true).catch(() => null);
    if (!url) throw new AppError('LIVE_NOT_AVAILABLE');
    await imou.warmUp(url); // bật luồng trên cloud trước, trình phát không bị hết giờ chờ
    path = `imou/cam_${cam.id}`;
  } else {
    if (!env.MEDIAMTX_HLS || cam.status !== 'ONLINE') throw new AppError('LIVE_NOT_AVAILABLE');
    path = `cam_${cam.id}`;
  }
  const token = jwt.sign({ purpose: 'live', cam: cam.id }, env.JWT_SECRET, { expiresIn: C.LIVE_MINUTES * 60 });
  return {
    hlsUrl: `${env.PUBLIC_URL}/live/${path}/index.m3u8?token=${token}`,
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

// #77 GET /internal/cameras — camera bật giám sát, đã duyệt, của NCT có gói còn hiệu lực (QT-11). AI gọi mỗi 60 giây.
async function listForAi() {
  const now = new Date();
  const paid = await Subscription.find({ status: 'ACTIVE', startDate: { $lte: now }, endDate: { $gt: now } }).distinct('elderId');
  const cams = await Camera.find({ enabled: true, elderId: { $in: paid }, ...APPROVED_FILTER });
  // rtspUrl = địa chỉ đọc hình (camera Imou: link HLS của cloud, OpenCV đọc được như RTSP). Không lấy được link → bỏ qua lượt này.
  const items = await Promise.all(
    cams.map(async (c) => {
      const url = await streamUrl(c).catch((err) => console.error(err.message));
      return url && { id: c.id, elderId: c.elderId.toString(), serial: c.serial || null, rtspUrl: url };
    }),
  );
  return items.filter(Boolean);
}

// Camera Imou không cần dịch vụ AI để biết online: deviceMonitor gọi mỗi 60 giây, hỏi cloud Imou rồi báo như #79
async function refreshImouStatus() {
  if (!imou.configured()) return;
  for (const cam of await Camera.find({ provider: 'IMOU', enabled: true })) {
    const online = await imou.isOnline(cam.serial).catch(() => null);
    if (online !== null) await setStatus(cam.id, { status: online ? 'ONLINE' : 'OFFLINE' });
  }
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

// #72 GET /admin/cameras?q=&state=&approval= [P] — Admin xem (FR-63, QT-02: không có luồng hình) và duyệt. q tìm theo tên NCT /
// tên camera / serial. Chờ duyệt lên đầu. Kèm người thân đã thêm (để liên hệ khi cần) và counts.PENDING (số trên tab Camera).
async function adminList(user, query = {}) {
  if (user.role !== 'ADMIN') throw new AppError('FORBIDDEN');
  const { q, state, approval } = query;
  check.throwIfInvalid({
    state: check.oneOf(state || null, ['ONLINE', 'OFFLINE', 'DISABLED']),
    approval: check.oneOf(approval || null, ['PENDING', 'APPROVED', 'REJECTED']),
  });
  const { page, size, skip } = check.readPage(query);
  const conds = [];
  if (state === 'DISABLED') conds.push({ enabled: false });
  else if (state) conds.push({ enabled: true, status: state });
  if (approval === 'APPROVED') conds.push(APPROVED_FILTER);
  else if (approval) conds.push({ approval });
  if (q && q.trim()) {
    const re = new RegExp(check.escapeRegex(q.trim()), 'i');
    conds.push({ $or: [{ name: re }, { serial: re }, { elderId: { $in: await Elder.find({ fullName: re }).distinct('_id') } }] });
  }
  const filter = conds.length ? { $and: conds } : {};
  // Chờ duyệt lên đầu (aggregate để sắp theo trường tính), rồi mới nhất trước
  const [ids, total, pending] = await Promise.all([
    Camera.aggregate([
      { $match: filter },
      { $addFields: { pendingFirst: { $cond: [{ $eq: ['$approval', 'PENDING'] }, 0, 1] } } },
      { $sort: { pendingFirst: 1, createdAt: -1 } },
      { $skip: skip },
      { $limit: size },
      { $project: { _id: 1 } },
    ]),
    Camera.countDocuments(filter),
    Camera.countDocuments({ approval: 'PENDING' }),
  ]);
  const byId = new Map((await Camera.find({ _id: { $in: ids.map((d) => d._id) } })).map((c) => [c.id, c]));
  const cams = ids.map((d) => byId.get(d._id.toString())).filter(Boolean);
  const elders = await Elder.find({ _id: { $in: cams.map((c) => c.elderId) } });
  const name = new Map(elders.map((e) => [e.id, e.fullName]));
  const familyIds = elders.map((e) => e.familyId);
  const [profiles, users] = await Promise.all([Profile.find({ userId: { $in: familyIds } }), User.find({ _id: { $in: familyIds } })]);
  const famName = new Map(profiles.map((p) => [p.userId.toString(), p.fullName]));
  const famPhone = new Map(users.map((u) => [u.id, u.phone]));
  const familyOf = new Map(elders.map((e) => [e.id, { id: e.familyId.toString(), fullName: famName.get(e.familyId.toString()) || null, phone: famPhone.get(e.familyId.toString()) || null }]));
  const items = cams.map((c) => ({
    id: c.id,
    provider: c.provider || 'RTSP',
    serial: c.serial || null,
    name: c.name,
    roomLocation: c.roomLocation,
    state: cameraState(c),
    lastSeenAt: c.lastSeenAt || null,
    approval: approvalOf(c),
    rejectReason: c.rejectReason || null,
    reviewedAt: c.reviewedAt || null,
    createdAt: c.createdAt,
    elder: { id: c.elderId.toString(), fullName: name.get(c.elderId.toString()) || null },
    family: familyOf.get(c.elderId.toString()) || null,
  }));
  return { items, page, size, total, counts: { PENDING: pending } };
}

// #72b POST /admin/cameras/:id/review { action: APPROVE | REJECT, reason? } → camera như #72.
// Chỉ camera đang Chờ duyệt. Từ chối cần lý do (≤ 200 ký tự, người thân thấy ở F10). Duyệt xong → khai MediaMTX, AI bắt đầu
// phân tích ở lượt hỏi kế. Báo người thân (CAMERA_APPROVED / CAMERA_REJECTED).
async function adminReview(user, cameraId, { action, reason } = {}) {
  if (user.role !== 'ADMIN') throw new AppError('FORBIDDEN');
  if (!mongoose.isValidObjectId(cameraId)) throw new AppError('NOT_FOUND');
  const cam = await Camera.findById(cameraId);
  if (!cam) throw new AppError('NOT_FOUND');
  const why = typeof reason === 'string' ? reason.trim() : '';
  check.throwIfInvalid({
    action: check.oneOf(action || null, ['APPROVE', 'REJECT']) || (action ? null : 'Thiếu thao tác') || (approvalOf(cam) === 'PENDING' ? null : 'Camera không ở trạng thái chờ duyệt'),
    reason: action !== 'REJECT' ? null : !why ? 'Vui lòng nhập lý do từ chối' : why.length > 200 ? 'Lý do tối đa 200 ký tự' : null,
  });
  const approved = action === 'APPROVE';
  cam.set({ approval: approved ? 'APPROVED' : 'REJECTED', rejectReason: approved ? undefined : why, reviewedAt: new Date(), reviewedBy: user.id });
  await cam.save();
  await syncPath(cam);
  const elder = await Elder.findById(cam.elderId);
  if (elder) {
    socket.emitElderUpdated(elder);
    await notifications.notify([elder.familyId], approved ? 'CAMERA_APPROVED' : 'CAMERA_REJECTED', elder._id, { elderId: elder._id, device: cam.name, reason: why });
  }
  return toCamera(cam);
}

module.exports = { list, create, update, remove, briefOfElder, removeAllOfElder, syncLivePaths, startLive, liveAuth, listForAi, setStatus, refreshImouStatus, adminList, adminReview };
