// Controller nhiệm vụ cứu hộ: kiểm đăng nhập → gọi service → trả { data }. api-spec #47–#50, #54–#56.
const authService = require('../services/auth.service');
const missionsService = require('../services/missions.service');

async function setAvailability(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await missionsService.setAvailability(user, req.body) });
}

async function listMine(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await missionsService.listForResponder(user, req.query) });
}

async function get(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await missionsService.get(user, req.params.id) });
}

async function updateStatus(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await missionsService.updateStatus(user, req.params.id, req.body, req.file) });
}

async function listAvailable(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await missionsService.listAvailable(user) });
}

async function dispatch(req, res) {
  const { user } = await authService.checkLogin(req);
  res.status(201).json({ data: await missionsService.dispatch(user, req.params.id, req.body) });
}

async function cancel(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await missionsService.cancel(user, req.params.id, req.body) });
}

module.exports = { setAvailability, listMine, get, updateStatus, listAvailable, dispatch, cancel };
