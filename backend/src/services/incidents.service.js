// Nghiệp vụ sự cố: FR-30 (tạo từ phát hiện), FR-43 (báo CMS), FR-44 (xử lý), FR-45 (danh sách / chi tiết),
// FR-46 (người thân phản hồi). api-spec #38, #39, #52, #53, #57, #58, #81. raise() là CỬA DUY NHẤT tạo / gộp sự cố (LLD §4.2).
const mongoose = require('mongoose');
const C = require('../config/constants');
const Incident = require('../models/Incident.model');
const Media = require('../models/Media.model');
const Camera = require('../models/Camera.model');
const Elder = require('../models/Elder.model');
const Profile = require('../models/Profile.model');
const RescueMission = require('../models/RescueMission.model');
const User = require('../models/User.model');
const { AppError } = require('../utils/errors');
const { INCIDENT_STATUS, INCIDENT_SOURCES, INCIDENT_RESULTS, EXTERNAL_UNITS, FAMILY_RESPONSES } = require('../utils/enums');
const { canAccessElder, canAccessIncident } = require('../utils/access');
const media = require('../utils/media');
const check = require('../utils/validators');
const socket = require('../socket');
const billingService = require('./billing.service');
const medicalRecordsService = require('./medicalRecords.service');
const missionsService = require('./missions.service');
const notifications = require('./notifications.service');

const OPEN = ['NEW', 'IN_PROGRESS'];

// ---------- Hàm phụ ----------

function requireMonitor(user) {
  if (user.role !== 'MONITOR') throw new AppError('FORBIDDEN');
}

// Họ tên theo userId
async function namesOf(userIds) {
  const profiles = await Profile.find({ userId: { $in: userIds.filter(Boolean) } });
  return new Map(profiles.map((p) => [p.userId.toString(), p.fullName]));
}

// IncidentSummary (api-spec §1.5) cho nhiều sự cố, mỗi loại dữ liệu phụ chỉ 1 truy vấn
async function toSummaries(incidents) {
  const [elders, names, missions] = await Promise.all([
    Elder.find({ _id: { $in: incidents.map((i) => i.elderId) } }),
    namesOf(incidents.map((i) => i.handledBy)),
    missionsService.latestOf(incidents.map((i) => i._id)),
  ]);
  const elderName = new Map(elders.map((e) => [e.id, e.fullName]));
  return incidents.map((i) => {
    const handler = i.handledBy ? i.handledBy.toString() : null;
    return {
      id: i.id,
      elderId: i.elderId.toString(),
      elderName: elderName.get(i.elderId.toString()) || null,
      source: i.source,
      sources: [...new Set(i.sources.map((s) => s.source))],
      status: i.status,
      result: i.result || null,
      familyResponse: i.familyResponse || null,
      handledBy: handler ? { id: handler, fullName: names.get(handler) || null } : null,
      familyRespondedAt: i.familyRespondedAt || null,
      createdAt: i.createdAt,
      startedAt: i.startedAt || null,
      closedAt: i.closedAt || null,
      mission: missions.get(i.id) || null,
    };
  });
}

// Incident (api-spec §1.5). Người thân không nhận note, timeline, medicalRecords.
async function toIncident(user, incident, elder) {
  const [summary] = await toSummaries([incident]);
  const files = await Media.find({ incidentId: incident._id }).sort({ capturedAt: 1, type: 1 });
  const out = {
    ...summary,
    elder: {
      id: elder.id,
      fullName: elder.fullName,
      age: check.ageFromDob(elder.dob),
      address: elder.address,
      phone: elder.phone || null,
      bloodType: elder.bloodType || null,
      ...elder.history(),
    },
    location: incident.location || null,
    heartRateSeries: incident.heartRateSeries,
    heartRateLimits: { low: C.HR_LOW, high: C.HR_HIGH }, // CFG-02 — C07 vẽ dải bình thường quanh chuỗi
    externalCall: incident.externalCall || null,
    media: files.map((m) => ({ id: m.id, type: m.type, status: m.status, url: m.status === 'READY' ? media.signedUrl(m) : null })),
    missions: await missionsService.listOfIncident(incident._id),
  };
  if (user.role === 'FAMILY') {
    // Người thân không thấy ghi chú nội bộ (FR-45): nhiệm vụ chỉ còn tên NV hiện trường + mốc giờ, xe ngoài bỏ ghi chú
    const call = incident.externalCall;
    out.externalCall = call && { unit: call.unit, unitName: call.unitName || null, vehicleInfo: call.vehicleInfo || null };
    out.missions = out.missions.map((m) => ({
      id: m.id,
      status: m.status,
      responder: { id: m.responder.id, fullName: m.responder.fullName },
      assignedAt: m.assignedAt,
      handlingAt: m.handlingAt,
      completedAt: m.completedAt,
      cancelledAt: m.cancelledAt,
      cancelledBy: m.cancelledBy,
    }));
    return out;
  }

  const [actors, family, familyProfile] = await Promise.all([
    namesOf(incident.timeline.map((t) => t.actorId)),
    User.findById(elder.familyId),
    Profile.findOne({ userId: elder.familyId }),
  ]);
  out.family = { fullName: familyProfile ? familyProfile.fullName : null, phone: family ? family.phone : null }; // C07: gọi người thân
  out.note = incident.note || null;
  out.timeline = incident.timeline.map((t) => ({
    at: t.at,
    actor: t.actorId ? { fullName: actors.get(t.actorId.toString()) || null } : null,
    action: t.action,
    detail: t.detail || null,
  }));
  // NCT đã xóa / không còn giao cho mình thì không xem được hồ sơ y tế → bỏ qua, vẫn trả sự cố
  out.medicalRecords = await medicalRecordsService.list(user, elder.id).catch(() => []);
  return out;
}

// Sự cố để NV theo dõi thao tác: phải là người xử lý, hoặc sự cố chưa có người xử lý (bấm trước thành người xử lý — FR-44)
async function findForAction(user, incidentId) {
  requireMonitor(user);
  const { incident, elder } = await canAccessIncident(user, incidentId);
  if (incident.status === 'CLOSED') throw new AppError('INCIDENT_CLOSED');
  if (incident.handledBy && !incident.handledBy.equals(user._id)) throw new AppError('FORBIDDEN');
  return { incident, elder };
}

// Đổi trạng thái bằng MỘT lệnh có điều kiện: hai NV bấm cùng lúc thì chỉ một người thành công.
// fromStatus: trạng thái được phép đi; wrongStatusMessage: câu báo khi sự cố đang ở trạng thái khác.
// closing = true: đóng sự cố → còn nhiệm vụ cứu hộ đang chạy thì chặn (QT-09)
async function transition(user, incidentId, fromStatus, set, entry, wrongStatusMessage, closing = false) {
  await findForAction(user, incidentId);
  if (closing && (await missionsService.runningOf(incidentId))) throw new AppError('INCIDENT_HAS_ACTIVE_MISSION');
  const updated = await Incident.findOneAndUpdate(
    { _id: incidentId, status: { $in: fromStatus }, handledBy: { $in: [null, user._id] } },
    { $set: { ...set, handledBy: user._id }, $push: { timeline: { ...entry, at: new Date(), actorId: user._id } } },
    { new: true },
  );
  if (!updated) {
    await findForAction(user, incidentId); // người khác vừa nhận / vừa đóng → lỗi tương ứng
    throw new AppError('VALIDATION_ERROR', { details: [{ field: 'status', message: wrongStatusMessage }] });
  }
  socket.emitIncidentUpdated(updated);
  if (updated.status === 'CLOSED') await notifyClosed(updated);
  return toIncident(user, updated, await Elder.findById(updated.elderId));
}

// Tải ảnh / clip lên Cloudinary ở nền: thử 3 lần, cách nhau CFG (FR-30 ngoại lệ). Xong thì báo C07 tải lại.
async function uploadWithRetry(doc, buffer, incident) {
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      const saved = await media.upload(buffer, { folder: 'eldercare/incidents/' + doc.incidentId });
      doc.set({ ...saved, status: 'READY' });
      await doc.save();
      socket.emitIncidentUpdated(incident);
      return;
    } catch (err) {
      console.error(`Tải media sự cố lỗi (lần ${attempt}/3)`, err.message);
      if (attempt < 3) await new Promise((r) => setTimeout(r, C.MEDIA_RETRY_SECONDS * 1000));
    }
  }
  doc.status = 'FAILED';
  await doc.save();
}

// Sự cố đóng → báo người thân + máy NCT (máy NCT về E03)
async function notifyClosed(incident) {
  await notifications.notify(await notifications.familyOf(incident.elderId), 'INCIDENT_CLOSED', incident._id, { elderId: incident.elderId });
  await notifications.notifyDevice(incident.elderId, 'INCIDENT_CLOSED', incident._id);
}

// ---------- Dùng chung với service khác ----------

// LLD §4.2 — tạo sự cố mới hoặc gộp vào sự cố đang mở của NCT (QT-05). Người xử lý = NV được giao lúc tạo (QT-06).
// payload: { at, cameraId, confidence, location, series }. Không có gói còn hiệu lực → không tạo (QT-11).
// series: chuỗi nhịp tim lúc phát hiện (nguồn HEART_RATE) — lưu vào heartRateSeries.
async function raise(elderId, source, { at = new Date(), cameraId, confidence, location, series } = {}) {
  if (!(await billingService.activePlan(elderId))) return { incident: null, noPlan: true };
  const entry = { source, at, cameraId, confidence };
  const merge = { $push: { sources: entry, timeline: { at: new Date(), action: 'MERGED', detail: source } } };
  if (location) merge.$set = { location };
  if (series) merge.$set = { ...merge.$set, heartRateSeries: series };

  // Nhịp tim vẫn bất thường mỗi lần máy NCT gửi (CFG-04): sự cố mở đã có nguồn HEART_RATE thì chỉ cập nhật chuỗi, không báo lại
  if (source === 'HEART_RATE') {
    const known = await Incident.findOneAndUpdate(
      { elderId, status: { $in: OPEN }, 'sources.source': 'HEART_RATE' },
      { $set: { heartRateSeries: series || [] } },
      { new: true },
    );
    if (known) return { incident: known, created: false };
  }

  // Gộp nếu đang có sự cố mở; không có thì tạo. Hai phát hiện cùng lúc: lần tạo sau lỗi trùng khóa (11000) → vòng sau gộp.
  for (let attempt = 0; attempt < 3; attempt++) {
    const merged = await Incident.findOneAndUpdate({ elderId, status: { $in: OPEN } }, merge, { new: true });
    if (merged) {
      socket.emitIncidentNew(merged); // vẫn báo để NV chú ý (QT-05)
      return { incident: merged, created: false };
    }
    try {
      const elder = await Elder.findById(elderId);
      const incident = await Incident.create({
        elderId,
        source,
        sources: [entry],
        handledBy: elder.assignedTo || null,
        location: location || null,
        heartRateSeries: series || [],
        timeline: [{ at: new Date(), action: 'CREATED', detail: source }],
      });
      socket.emitIncidentNew(incident);
      await notifications.notify([elder.familyId], 'INCIDENT_NEW', incident._id, { elderId }); // chỉ khi tạo mới (SRS §3.4)
      return { incident, created: true };
    } catch (err) {
      if (err.code !== 11000) throw err;
    }
  }
  throw new Error('Không tạo / gộp được sự cố cho NCT ' + elderId);
}

// Lưu ảnh / clip bằng chứng: tạo bản ghi UPLOADING rồi tải nền (không chờ) — LLD §4.2.
// source mặc định CAMERA (phát hiện AI); NV hiện trường chụp lúc hoàn tất nhiệm vụ thì truyền RESPONDER (FR-51).
async function saveEvidence(incident, files, capturedAt, source = 'CAMERA') {
  for (const [type, file] of [['IMAGE', files.image], ['VIDEO', files.clip]]) {
    if (!file) continue;
    const doc = await Media.create({ incidentId: incident._id, elderId: incident.elderId, type, capturedAt, source });
    uploadWithRetry(doc, file.buffer, incident); // cố ý không await
  }
}

// Sự cố đang mở của nhiều NCT → Map elderId → { id, status, source, createdAt } (ElderSummary.openIncident)
async function openOf(elderIds) {
  const open = await Incident.find({ elderId: { $in: elderIds }, status: { $in: OPEN } });
  const missions = await missionsService.latestOf(open.map((i) => i._id)); // F06: dòng nhiệm vụ cứu hộ trên thẻ sự cố
  return new Map(
    open.map((i) => [
      i.elderId.toString(),
      { id: i.id, status: i.status, source: i.source, createdAt: i.createdAt, mission: missions.get(i.id) || null },
    ]),
  );
}

// QT-06: Admin đổi phân công → sự cố đang mở của các NCT đó chuyển sang người mới (LLD §4.9)
async function reassignOpen(elderIds, monitorId, actorId) {
  const open = await Incident.find({ elderId: { $in: elderIds }, status: { $in: OPEN } });
  for (const incident of open) {
    const old = incident.handledBy || null;
    if (old && old.equals(monitorId)) continue;
    incident.handledBy = monitorId;
    incident.timeline.push({ at: new Date(), actorId, action: 'REASSIGNED' });
    await incident.save();
    socket.emitIncidentNew(incident); // người mới: âm báo
    socket.emitIncidentUpdated(incident, old); // người cũ: sự cố biến mất khỏi C06
  }
}

// ---------- API ----------

// #78 POST /internal/detections (multipart: cameraId, detectedAt, confidence, image JPG ≤ 2 MB, clip MP4 ≤ 20 MB)
// → { incidentId | null } (null khi NCT hết gói — QT-11). Ảnh / clip tải nền, không bắt AI chờ.
async function handleDetection({ cameraId, detectedAt, confidence } = {}, files = {}) {
  const image = files.image && files.image[0];
  const clip = files.clip && files.clip[0];
  const conf = Number(confidence);
  check.throwIfInvalid({
    cameraId: mongoose.isValidObjectId(cameraId) ? null : 'Camera không hợp lệ',
    detectedAt: detectedAt && !isNaN(new Date(detectedAt)) ? null : 'Thời điểm không hợp lệ',
    confidence: conf >= 0 && conf <= 1 ? null : 'Độ tin cậy từ 0 đến 1',
    image: image && image.mimetype === 'image/jpeg' && image.size <= C.DETECTION_IMAGE_MAX_BYTES ? null : 'Ảnh JPG ≤ 2 MB bắt buộc',
    clip: !clip || clip.mimetype === 'video/mp4' ? null : 'Clip phải là MP4',
  });
  const cam = await Camera.findById(cameraId);
  if (!cam) throw new AppError('NOT_FOUND');
  const at = new Date(detectedAt);
  const { incident } = await raise(cam.elderId, 'CAMERA', { at, cameraId: cam._id, confidence: conf });
  if (!incident) return { incidentId: null };
  await saveEvidence(incident, { image, clip }, at);
  return { incidentId: incident.id };
}

// #38 GET /incidents [P] — elderId, status (NEW|IN_PROGRESS|CLOSED|open), source, result, from, to; mới trước
//   FAMILY : sự cố NCT của mình · MONITOR: mình xử lý, chưa có người xử lý, hoặc NCT đang giao cho mình
async function list(user, query = {}) {
  const { elderId, status, source, result, from, to } = query;
  check.throwIfInvalid({
    elderId: !elderId || mongoose.isValidObjectId(elderId) ? null : 'Người cao tuổi không hợp lệ',
    status: check.oneOf(status || null, [...INCIDENT_STATUS, 'open']),
    source: check.oneOf(source || null, INCIDENT_SOURCES),
    result: check.oneOf(result || null, INCIDENT_RESULTS),
    from: from && isNaN(new Date(from)) ? 'Thời điểm không hợp lệ' : null,
    to: to && isNaN(new Date(to)) ? 'Thời điểm không hợp lệ' : null,
  });
  const { page, size, skip } = check.readPage(query);

  const conds = [];
  if (user.role === 'FAMILY') {
    conds.push({ elderId: { $in: await Elder.find({ familyId: user._id }).distinct('_id') } });
  } else if (user.role === 'MONITOR') {
    const mine = await Elder.find({ assignedTo: user._id }).distinct('_id');
    conds.push({ $or: [{ handledBy: user._id }, { handledBy: null }, { elderId: { $in: mine } }] });
  } else {
    throw new AppError('FORBIDDEN');
  }
  if (elderId) conds.push({ elderId });
  if (status) conds.push({ status: status === 'open' ? { $in: OPEN } : status });
  if (source) conds.push({ 'sources.source': source });
  if (result) conds.push({ result });
  if (from) conds.push({ createdAt: { $gte: new Date(from) } });
  if (to) conds.push({ createdAt: { $lte: new Date(to) } });

  const filter = { $and: conds };
  const [incidents, total] = await Promise.all([
    Incident.find(filter).sort({ createdAt: -1 }).skip(skip).limit(size),
    Incident.countDocuments(filter),
  ]);
  return { items: await toSummaries(incidents), page, size, total };
}

// #39 GET /incidents/:id
async function get(user, incidentId) {
  const { incident, elder } = await canAccessIncident(user, incidentId);
  return toIncident(user, incident, elder);
}

// #52 POST /incidents { elderId, note } — NV theo dõi tạo sự cố khi thấy bất thường (nguồn MANUAL, nhận luôn)
async function createManual(user, { elderId, note } = {}) {
  requireMonitor(user);
  check.throwIfInvalid({ note: check.requiredText(note) });
  const elder = await canAccessElder(user, elderId);
  const now = new Date();
  try {
    const incident = await Incident.create({
      elderId: elder._id,
      source: 'MANUAL',
      sources: [{ source: 'MANUAL', at: now }],
      status: 'IN_PROGRESS',
      handledBy: user._id,
      startedAt: now,
      note: note.trim(),
      timeline: [{ at: now, actorId: user._id, action: 'CREATED', detail: note.trim() }],
    });
    socket.emitIncidentUpdated(incident);
    await notifications.notify([elder.familyId], 'INCIDENT_NEW', incident._id, { elderId: elder._id });
    return toIncident(user, incident, elder);
  } catch (err) {
    if (err.code !== 11000) throw err;
    const open = await Incident.findOne({ elderId: elder._id, status: { $in: OPEN } });
    throw new AppError('VALIDATION_ERROR', { details: [{ field: 'elderId', message: 'NCT đang có sự cố mở', incidentId: open && open.id }] });
  }
}

// #53 POST /incidents/:id/start — "Xử lý": NEW → IN_PROGRESS, người bấm thành người xử lý; tắt âm báo ở CMS
async function start(user, incidentId) {
  const { incident, elder } = await findForAction(user, incidentId);
  if (incident.status === 'IN_PROGRESS') return toIncident(user, incident, elder); // đã nhận rồi → trả bản hiện tại
  return transition(user, incidentId, ['NEW'], { status: 'IN_PROGRESS', startedAt: new Date() }, { action: 'STARTED' }, 'Sự cố đã được nhận');
}

// #57 POST /incidents/:id/external-call { unit, vehicleInfo?, note? } — gọi xe bên ngoài → CLOSED EXTERNAL
async function recordExternal(user, incidentId, { unit, unitName, vehicleInfo, note } = {}) {
  const nameOk = typeof unitName === 'string' && unitName.trim().length >= 1 && unitName.trim().length <= 100;
  check.throwIfInvalid({
    unit: unit ? check.oneOf(unit, EXTERNAL_UNITS) : 'Vui lòng chọn đơn vị',
    unitName: unit === 'OTHER' && !nameOk ? 'Nhập tên đơn vị (tối đa 100 ký tự)' : null, // FSD C07: "ô chữ khi Khác"
    vehicleInfo: vehicleInfo && (typeof vehicleInfo !== 'string' || vehicleInfo.trim().length > 100) ? 'Tối đa 100 ký tự' : null,
    note: check.text(note),
  });
  const externalCall = {
    unit,
    unitName: unit === 'OTHER' ? unitName.trim() : undefined,
    vehicleInfo: vehicleInfo ? vehicleInfo.trim() : undefined,
    note: note ? note.trim() : undefined,
  };
  const set = { status: 'CLOSED', result: 'EXTERNAL', closedAt: new Date(), externalCall };
  return transition(user, incidentId, ['IN_PROGRESS'], set, { action: 'EXTERNAL_CALL', detail: unit }, 'Hãy bấm "Xử lý" trước', true);
}

// #58 POST /incidents/:id/close { note? } — "Đóng — không cần xử lý" (báo nhầm), từ NEW hoặc IN_PROGRESS
async function close(user, incidentId, { note } = {}) {
  check.throwIfInvalid({ note: check.text(note) });
  const set = { status: 'CLOSED', result: 'NO_ACTION', closedAt: new Date() };
  return transition(user, incidentId, OPEN, set, { action: 'CLOSED', detail: note ? note.trim() : undefined }, 'Sự cố đã đóng', true);
}

// #81 POST /incidents/:id/family-response { response: NEED_HELP|SELF_HANDLE } — người thân trả lời (FR-46, QT-17, LLD §4.4)
//   NEED_HELP  : lưu một lần; đã trả lời rồi → trả bản hiện tại (không lỗi). NV theo dõi thấy "Người thân cần hỗ trợ".
//   SELF_HANDLE: một transaction đóng sự cố FAMILY_HANDLED + hủy nhiệm vụ đang chạy, NV hiện trường về Rảnh.
async function familyRespond(user, incidentId, { response } = {}) {
  if (user.role !== 'FAMILY') throw new AppError('FORBIDDEN');
  check.throwIfInvalid({ response: response ? check.oneOf(response, FAMILY_RESPONSES) : 'Vui lòng chọn phản hồi' });
  const { incident, elder } = await canAccessIncident(user, incidentId);
  if (incident.status === 'CLOSED') throw new AppError('INCIDENT_CLOSED');
  const now = new Date();
  const entry = { $push: { timeline: { at: now, actorId: user._id, action: 'FAMILY_RESPONSE', detail: response } } };

  if (response === 'NEED_HELP') {
    const updated = await Incident.findOneAndUpdate(
      { _id: incident._id, status: { $ne: 'CLOSED' }, familyResponse: null },
      { $set: { familyResponse: response, familyRespondedAt: now }, ...entry },
      { new: true },
    );
    if (!updated) {
      const current = await Incident.findById(incident._id);
      if (current.status === 'CLOSED') throw new AppError('INCIDENT_CLOSED');
      return toIncident(user, current, elder); // đã trả lời rồi
    }
    socket.emitIncidentUpdated(updated);
    return toIncident(user, updated, elder);
  }

  let updated;
  let mission;
  await mongoose.connection.transaction(async (session) => {
    updated = await Incident.findOneAndUpdate(
      { _id: incident._id, status: { $ne: 'CLOSED' } },
      { $set: { status: 'CLOSED', result: 'FAMILY_HANDLED', familyResponse: response, familyRespondedAt: now, closedAt: now }, ...entry },
      { new: true, session },
    );
    if (!updated) return;
    mission = await RescueMission.findOneAndUpdate(
      { incidentId: incident._id, status: { $in: ['ASSIGNED', 'HANDLING'] } },
      { status: 'CANCELLED', cancelledAt: now, cancelledBy: 'FAMILY', cancelReason: 'Người thân tự xử lý' },
      { new: true, session },
    );
    if (mission) await User.updateOne({ _id: mission.responderId }, { availability: 'AVAILABLE' }, { session });
  });
  if (!updated) throw new AppError('INCIDENT_CLOSED');
  socket.emitIncidentUpdated(updated);
  if (mission) await notifications.notify([mission.responderId], 'MISSION_CANCELLED', mission._id, { elderId: updated.elderId });
  await notifications.notifyDevice(updated.elderId, 'INCIDENT_CLOSED', updated._id);
  return toIncident(user, updated, elder);
}

// Máy NCT tự báo "Tôi ổn": hủy hẳn sự cố đang mở của chính mình + nhiệm vụ đang chạy (nếu có), NV hiện trường về Rảnh.
// Giống nhánh SELF_HANDLE của familyRespond nhưng do chính NCT bấm, không cần canAccessIncident (NCT chỉ đụng sự cố của mình).
async function elderOk(elderId) {
  const open = (await openOf([elderId])).get(elderId.toString());
  if (!open) throw new AppError('INCIDENT_CLOSED');
  const now = new Date();
  let updated;
  let mission;
  await mongoose.connection.transaction(async (session) => {
    updated = await Incident.findOneAndUpdate(
      { _id: open.id, status: { $ne: 'CLOSED' } },
      { $set: { status: 'CLOSED', result: 'ELDER_OK', closedAt: now }, $push: { timeline: { at: now, action: 'ELDER_OK' } } },
      { new: true, session },
    );
    if (!updated) return;
    mission = await RescueMission.findOneAndUpdate(
      { incidentId: updated._id, status: { $in: ['ASSIGNED', 'HANDLING'] } },
      { status: 'CANCELLED', cancelledAt: now, cancelledBy: 'ELDER', cancelReason: 'NCT tự báo đã ổn' },
      { new: true, session },
    );
    if (mission) await User.updateOne({ _id: mission.responderId }, { availability: 'AVAILABLE' }, { session });
  });
  if (!updated) throw new AppError('INCIDENT_CLOSED');
  socket.emitIncidentUpdated(updated);
  if (mission) await notifications.notify([mission.responderId], 'MISSION_CANCELLED', mission._id, { elderId });
  await notifications.notify(await notifications.familyOf(elderId), 'INCIDENT_CLOSED', updated._id, { elderId });
}

module.exports = { notifyClosed, raise, saveEvidence, openOf, reassignOpen, handleDetection, list, get, createManual, start, recordExternal, close, familyRespond, elderOk };
