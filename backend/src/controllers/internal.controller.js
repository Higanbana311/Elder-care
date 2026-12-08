// Controller API nội bộ: dịch vụ AI (#77–#79, kiểm X-Service-Token) và hook xác thực của MediaMTX (#80).
const authService = require('../services/auth.service');
const camerasService = require('../services/cameras.service');
const incidentsService = require('../services/incidents.service');

async function listCameras(req, res) {
  authService.checkServiceToken(req);
  res.json({ data: await camerasService.listForAi() });
}

async function detection(req, res) {
  authService.checkServiceToken(req);
  res.status(201).json({ data: await incidentsService.handleDetection(req.body, req.files) });
}

async function setCameraStatus(req, res) {
  authService.checkServiceToken(req);
  await camerasService.setStatus(req.params.id, req.body);
  res.status(204).end();
}

// #80 MediaMTX không gửi được header riêng nên không kiểm X-Service-Token; hook chỉ trả lời token xem có hợp lệ không.
// Không dùng khuôn { data }: MediaMTX đọc mã 200 / 401 và { expireAt } (api-spec §1.3).
function liveAuth(req, res) {
  const ok = camerasService.liveAuth(req.body);
  if (ok) res.json(ok);
  else res.status(401).end();
}

module.exports = { listCameras, detection, setCameraStatus, liveAuth };
