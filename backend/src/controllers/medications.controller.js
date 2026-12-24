// Controller nhắc uống thuốc: kiểm đăng nhập (hoặc khóa máy NCT) → gọi service → trả { data }. API #94–#101.
const authService = require('../services/auth.service');
const deviceService = require('../services/device.service');
const medicationsService = require('../services/medications.service');

async function list(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await medicationsService.list(user, req.params.id) });
}

async function create(req, res) {
  const { user } = await authService.checkLogin(req);
  res.status(201).json({ data: await medicationsService.create(user, req.params.id, req.body) });
}

async function update(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await medicationsService.update(user, req.params.id, req.body) });
}

async function stop(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await medicationsService.stop(user, req.params.id) });
}

async function logs(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await medicationsService.logs(user, req.params.id, req.query) });
}

// Máy NCT: xác thực bằng khóa thiết bị
async function today(req, res) {
  const elder = await deviceService.checkDevice(req);
  res.json({ data: await medicationsService.today(elder) });
}

async function markTaken(req, res) {
  const elder = await deviceService.checkDevice(req);
  res.json({ data: await medicationsService.markTaken(elder, req.params.id) });
}

async function listForMonitor(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await medicationsService.listForMonitor(user, req.query) });
}

module.exports = { list, create, update, stop, logs, today, markTaken, listForMonitor };
