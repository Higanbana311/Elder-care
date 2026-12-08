// Controller API nội bộ (dịch vụ AI): kiểm X-Service-Token → gọi service. api-spec #77–#79.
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

module.exports = { listCameras, detection, setCameraStatus };
