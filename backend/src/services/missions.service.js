// Nghiệp vụ nhiệm vụ cứu hộ: FR-44 (NV theo dõi điều / hủy), FR-50..53 (NV hiện trường). api-spec #47–#50, #54–#56. LLD §4.4.
// Ràng buộc "1 nhiệm vụ đang chạy / người / sự cố" nằm ở chỉ mục unique của RescueMission (QT-07).
// Thông báo sau khi lưu xong: MISSION_ASSIGNED / MISSION_CANCELLED (NV hiện trường), INCIDENT_DISPATCHED / INCIDENT_CLOSED
// (người thân, máy NCT). App R01 / R02 vẫn tự hỏi lại mỗi 10 giây phòng khi push chậm / chưa cấu hình Firebase.
const mongoose = require('mongoose');
const RescueMission = require('../models/RescueMission.model');
const Incident = require('../models/Incident.model');
const Elder = require('../models/Elder.model');
const User = require('../models/User.model');
const Profile = require('../models/Profile.model');
const Media = require('../models/Media.model');
const { AppError } = require('../utils/errors');
const { AVAILABILITY } = require('../utils/enums');
const { canAccessIncident } = require('../utils/access');
const media = require('../utils/media');
const check = require('../utils/validators');
const socket = require('../socket');
const authService = require('./auth.service');
const notifications = require('./notifications.service');

const RUNNING = ['ASSIGNED', 'HANDLING'];
// Trạng thái mới → trạng thái phải đang ở (đi đúng thứ tự, không bỏ bước — QT-08)
const PREVIOUS = { HANDLING: 'ASSIGNED', COMPLETED: 'HANDLING' };

// ---------- Hàm phụ ----------

function requireRole(user, role) {
  if (user.role !== role) throw new AppError('FORBIDDEN');
}

// Mission (api-spec §1.5) cho nhiều nhiệm vụ; tên + SĐT người liên quan lấy 1 lần
async function toMissions(missions) {
  const ids = missions.flatMap((m) => [m.responderId, m.assignedBy]);
  const [users, profiles] = await Promise.all([User.find({ _id: { $in: ids } }), Profile.find({ userId: { $in: ids } })]);
  const phone = new Map(users.map((u) => [u.id, u.phone]));
  const name = new Map(profiles.map((p) => [p.userId.toString(), p.fullName]));
  const person = (id) => ({ fullName: name.get(id.toString()) || null, phone: phone.get(id.toString()) || null });
  return missions.map((m) => ({
    id: m.id,
    incidentId: m.incidentId.toString(),
    status: m.status,
    responder: { id: m.responderId.toString(), ...person(m.responderId) },
    assignedBy: person(m.assignedBy),
    assignedAt: m.assignedAt,
    handlingAt: m.handlingAt || null,
    completedAt: m.completedAt || null,
    cancelledAt: m.cancelledAt || null,
    cancelledBy: m.cancelledBy || null,
    cancelReason: m.cancelReason || null,
    note: m.note || null,
  }));
}

// MissionDetail: + NCT (kèm nhóm máu, tiền sử bệnh, thuốc đang dùng), vị trí, nguồn sự cố cho R02
// + ảnh bằng chứng của chính NV này (source RESPONDER) cho R03 xem lại lịch sử (chỉ ảnh của mình, không lộ ảnh camera)
async function toDetail(mission) {
  const [[base], elder, incident, photo] = await Promise.all([
    toMissions([mission]),
    Elder.findById(mission.elderId),
    Incident.findById(mission.incidentId),
    Media.findOne({ incidentId: mission.incidentId, source: 'RESPONDER', status: 'READY' }).sort({ capturedAt: -1 }),
  ]);
  return {
    ...base,
    elder: {
      fullName: elder.fullName,
      age: check.ageFromDob(elder.dob),
      gender: elder.gender || null,
      address: elder.address,
      phone: elder.phone || null,
      bloodType: elder.bloodType || null,
      ...elder.history(),
    },
    location: incident.location || null,
    incidentSource: incident.source,
    photoUrl: photo ? media.signedUrl(photo) : null,
  };
}

async function findMission(missionId) {
  if (!mongoose.isValidObjectId(missionId)) throw new AppError('NOT_FOUND');
  const mission = await RescueMission.findById(missionId);
  if (!mission) throw new AppError('NOT_FOUND');
  return mission;
}

// Ghi một dòng vào lịch sử thao tác của sự cố
function timelineEntry(actorId, action, detail) {
  return { $push: { timeline: { at: new Date(), actorId, action, detail } } };
}

// Tải ảnh bằng chứng lên Cloudinary và chờ xong (LLD §4.4). Lỗi → MEDIA_UPLOAD_FAILED, nhiệm vụ giữ nguyên HANDLING để gửi lại.
async function uploadEvidencePhoto(photo, incidentId) {
  try {
    return await media.upload(photo.buffer, { folder: 'eldercare/incidents/' + incidentId });
  } catch (err) {
    console.error('Tải ảnh bằng chứng lỗi', err.message);
    throw new AppError('MEDIA_UPLOAD_FAILED');
  }
}

// ---------- Dùng chung với incidents.service ----------

// Nhiệm vụ của một sự cố, cũ trước (Incident.missions ở C07)
async function listOfIncident(incidentId) {
  return toMissions(await RescueMission.find({ incidentId }).sort({ assignedAt: 1 }));
}

// Nhiệm vụ mới nhất của mỗi sự cố → Map incidentId → { responderName, status } (cột "Nhiệm vụ" ở C06, IncidentSummary)
async function latestOf(incidentIds) {
  const missions = await RescueMission.find({ incidentId: { $in: incidentIds } }).sort({ assignedAt: 1 });
  const profiles = await Profile.find({ userId: { $in: missions.map((m) => m.responderId) } });
  const name = new Map(profiles.map((p) => [p.userId.toString(), p.fullName]));
  const latest = new Map();
  for (const m of missions) latest.set(m.incidentId.toString(), { responderName: name.get(m.responderId.toString()) || null, status: m.status });
  return latest;
}

// Nhiệm vụ đang chạy của sự cố (hoặc null) — chặn đóng sự cố khi còn người đang đi (QT-09)
function runningOf(incidentId) {
  return RescueMission.findOne({ incidentId, status: { $in: RUNNING } });
}

// ---------- API NV hiện trường ----------

// #47 PUT /responder/availability { availability } → Me. Còn nhiệm vụ đang chạy thì không sang Rảnh được (FR-50).
async function setAvailability(user, { availability } = {}) {
  requireRole(user, 'RESPONDER');
  check.throwIfInvalid({ availability: availability ? check.oneOf(availability, AVAILABILITY) : 'Vui lòng chọn trạng thái' });
  if (availability === 'AVAILABLE' && (await RescueMission.exists({ responderId: user._id, status: { $in: RUNNING } }))) {
    throw new AppError('RESPONDER_HAS_ACTIVE_MISSION');
  }
  user.availability = availability;
  await user.save();
  return authService.getMe(user);
}

// #48 GET /responder/missions?status=active|history
//   active : MissionDetail[] (0–1 phần tử) — R01
//   history: [P] nhiệm vụ đã xong / bị hủy, mới trước, kèm NCT (tên, địa chỉ) — R03
async function listForResponder(user, query = {}) {
  requireRole(user, 'RESPONDER');
  const status = query.status || 'active';
  check.throwIfInvalid({ status: check.oneOf(status, ['active', 'history']) });
  if (status === 'active') {
    const running = await RescueMission.find({ responderId: user._id, status: { $in: RUNNING } });
    return Promise.all(running.map(toDetail));
  }
  const { page, size, skip } = check.readPage(query);
  const filter = { responderId: user._id, status: { $in: ['COMPLETED', 'CANCELLED'] } };
  const [missions, total] = await Promise.all([
    RescueMission.find(filter).sort({ assignedAt: -1 }).skip(skip).limit(size),
    RescueMission.countDocuments(filter),
  ]);
  const elders = new Map((await Elder.find({ _id: { $in: missions.map((m) => m.elderId) } })).map((e) => [e.id, e]));
  const items = (await toMissions(missions)).map((m, i) => {
    const e = elders.get(missions[i].elderId.toString());
    return { ...m, elder: { fullName: e.fullName, address: e.address } };
  });
  return { items, page, size, total };
}

// #49 GET /missions/:id — NV hiện trường của nhiệm vụ, hoặc NV theo dõi xem được sự cố
async function get(user, missionId) {
  const mission = await findMission(missionId);
  if (user.role === 'RESPONDER') {
    if (!mission.responderId.equals(user._id)) throw new AppError('FORBIDDEN');
  } else if (user.role === 'MONITOR') {
    await canAccessIncident(user, mission.incidentId);
  } else {
    throw new AppError('FORBIDDEN');
  }
  return toDetail(mission);
}

// #50 PUT /missions/:id/status { status: HANDLING|COMPLETED, note? } + tệp photo khi COMPLETED — LLD §4.4
// Hoàn tất: bắt buộc 1 ảnh bằng chứng (FR-52), tải ảnh lên xong rồi mới ghi DB. Cùng transaction: lưu ảnh, NV về Rảnh,
// sự cố CLOSED RESCUED (QT-08) → không có nhiệm vụ COMPLETED mà thiếu ảnh.
async function updateStatus(user, missionId, { status, note } = {}, photo) {
  requireRole(user, 'RESPONDER');
  const results = {
    status: status ? check.oneOf(status, Object.keys(PREVIOUS)) : 'Vui lòng chọn trạng thái',
    note: check.text(note),
  };
  if (status === 'COMPLETED') results.photo = check.evidencePhoto(photo);
  check.throwIfInvalid(results);
  const mission = await findMission(missionId);
  if (!mission.responderId.equals(user._id)) throw new AppError('FORBIDDEN');
  // Sai bước thì báo ngay, khỏi tải ảnh; transaction bên dưới vẫn kiểm lại vì nhiệm vụ có thể bị hủy trong lúc tải
  if (mission.status !== PREVIOUS[status]) throw new AppError('MISSION_INVALID_TRANSITION', { details: { current: mission.status } });

  const now = new Date();
  const saved = status === 'COMPLETED' ? await uploadEvidencePhoto(photo, mission.incidentId) : null;
  let updated;
  const save = async (session) => {
    const set = { status, [status === 'HANDLING' ? 'handlingAt' : 'completedAt']: now };
    if (status === 'COMPLETED' && note && note.trim()) set.note = note.trim();
    updated = await RescueMission.findOneAndUpdate({ _id: mission._id, status: PREVIOUS[status] }, set, { new: true, session });
    if (!updated) return;
    await Incident.updateOne({ _id: mission.incidentId }, timelineEntry(user._id, 'MISSION_STATUS', status), { session });
    if (status === 'COMPLETED') {
      await User.updateOne({ _id: user._id }, { availability: 'AVAILABLE' }, { session });
      await Incident.updateOne(
        { _id: mission.incidentId, status: { $ne: 'CLOSED' } },
        { status: 'CLOSED', result: 'RESCUED', closedAt: now, ...timelineEntry(null, 'CLOSED', 'RESCUED') },
        { session },
      );
      await Media.create(
        [{ ...saved, incidentId: mission.incidentId, elderId: mission.elderId, type: 'IMAGE', status: 'READY', capturedAt: now, source: 'RESPONDER' }],
        { session },
      );
    }
  };
  try {
    await mongoose.connection.transaction(save);
  } catch (err) {
    if (saved) await media.destroy(saved); // ghi DB lỗi → không để tệp mồ côi
    throw err;
  }
  if (!updated) {
    if (saved) await media.destroy(saved);
    // Bỏ bước hoặc nhiệm vụ đã bị hủy → app đọc details.current ("Nhiệm vụ đã bị hủy" khi CANCELLED)
    const current = (await RescueMission.findById(mission._id)).status;
    throw new AppError('MISSION_INVALID_TRANSITION', { details: { current } });
  }
  const incident = await Incident.findById(mission.incidentId);
  socket.emitIncidentUpdated(incident);
  if (status === 'COMPLETED') {
    await notifications.notify(await notifications.familyOf(incident.elderId), 'INCIDENT_CLOSED', incident._id, { elderId: incident.elderId });
    await notifications.notifyDevice(incident.elderId, 'INCIDENT_CLOSED', incident._id);
  }
  return toDetail(updated);
}

// ---------- API NV theo dõi ----------

// #54 GET /responders/available — NV hiện trường đang hoạt động và Rảnh (hộp "Điều nhân viên hiện trường" ở C07)
async function listAvailable(user) {
  requireRole(user, 'MONITOR');
  const users = await User.find({ role: 'RESPONDER', status: 'ACTIVE', availability: 'AVAILABLE' });
  const names = new Map((await Profile.find({ userId: { $in: users.map((u) => u._id) } })).map((p) => [p.userId.toString(), p.fullName]));
  return users.map((u) => ({ id: u.id, fullName: names.get(u.id) || null, phone: u.phone }));
}

// #55 POST /incidents/:id/missions { responderId } → 201 Mission — LLD §4.4
// Một transaction: giữ NV (AVAILABLE → BUSY có điều kiện) + tạo nhiệm vụ. Hai NV theo dõi điều cùng một người → người sau
// nhận RESPONDER_NOT_AVAILABLE; sự cố đã có nhiệm vụ chạy → lỗi trùng khóa → INCIDENT_HAS_ACTIVE_MISSION (NV được trả lại).
async function dispatch(user, incidentId, { responderId } = {}) {
  requireRole(user, 'MONITOR');
  check.throwIfInvalid({ responderId: mongoose.isValidObjectId(responderId) ? null : 'Vui lòng chọn nhân viên hiện trường' });
  const { incident } = await canAccessIncident(user, incidentId);
  if (incident.status === 'CLOSED') throw new AppError('INCIDENT_CLOSED');
  if (!incident.handledBy || !incident.handledBy.equals(user._id)) throw new AppError('FORBIDDEN');
  if (incident.status !== 'IN_PROGRESS') {
    throw new AppError('VALIDATION_ERROR', { details: [{ field: 'status', message: 'Hãy bấm "Xử lý" trước' }] });
  }

  let mission;
  try {
    await mongoose.connection.transaction(async (session) => {
      const responder = await User.findOneAndUpdate(
        { _id: responderId, role: 'RESPONDER', status: 'ACTIVE', availability: 'AVAILABLE' },
        { availability: 'BUSY' },
        { session },
      );
      if (!responder) throw new AppError('RESPONDER_NOT_AVAILABLE');
      const name = (await Profile.findOne({ userId: responder._id }))?.fullName;
      const stillOpen = await Incident.findOneAndUpdate({ _id: incident._id, status: 'IN_PROGRESS' }, timelineEntry(user._id, 'DISPATCHED', name), { session });
      if (!stillOpen) throw new AppError('INCIDENT_CLOSED'); // vừa bị đóng (người thân tự xử lý…)
      [mission] = await RescueMission.create(
        [{ incidentId: incident._id, elderId: incident.elderId, responderId: responder._id, assignedBy: user._id, assignedAt: new Date() }],
        { session },
      );
    });
  } catch (err) {
    if (err.code === 11000) throw new AppError('INCIDENT_HAS_ACTIVE_MISSION');
    throw err;
  }
  socket.emitIncidentUpdated(incident);
  await notifications.notify([mission.responderId], 'MISSION_ASSIGNED', mission._id, { elderId: incident.elderId });
  await notifications.notify(await notifications.familyOf(incident.elderId), 'INCIDENT_DISPATCHED', incident._id, { elderId: incident.elderId });
  await notifications.notifyDevice(incident.elderId, 'INCIDENT_DISPATCHED', incident._id);
  return (await toMissions([mission]))[0];
}

// #56 POST /missions/:id/cancel { reason } — chỉ người xử lý của sự cố; NV hiện trường về Rảnh (QT-08)
async function cancel(user, missionId, { reason } = {}) {
  requireRole(user, 'MONITOR');
  check.throwIfInvalid({
    reason: typeof reason === 'string' && reason.trim() && reason.trim().length <= 500 ? null : 'Vui lòng nhập lý do (tối đa 500 ký tự)',
  });
  const mission = await findMission(missionId);
  const { incident } = await canAccessIncident(user, mission.incidentId);
  if (!incident.handledBy || !incident.handledBy.equals(user._id)) throw new AppError('FORBIDDEN');

  let updated;
  await mongoose.connection.transaction(async (session) => {
    updated = await RescueMission.findOneAndUpdate(
      { _id: mission._id, status: { $in: RUNNING } },
      { status: 'CANCELLED', cancelledAt: new Date(), cancelledBy: 'MONITOR', cancelReason: reason.trim() },
      { new: true, session },
    );
    if (!updated) return;
    await User.updateOne({ _id: mission.responderId }, { availability: 'AVAILABLE' }, { session });
    await Incident.updateOne({ _id: incident._id }, timelineEntry(user._id, 'MISSION_CANCELLED', reason.trim()), { session });
  });
  if (!updated) throw new AppError('MISSION_INVALID_TRANSITION', { details: { current: (await RescueMission.findById(mission._id)).status } });
  socket.emitIncidentUpdated(incident);
  await notifications.notify([updated.responderId], 'MISSION_CANCELLED', updated._id, { elderId: incident.elderId });
  return (await toMissions([updated]))[0];
}

module.exports = { listOfIncident, latestOf, runningOf, setAvailability, listForResponder, get, updateStatus, listAvailable, dispatch, cancel };
