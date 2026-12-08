// Controller cho /elders: kiểm đăng nhập → gọi service → trả { data }.
const authService = require('../services/auth.service');
const eldersService = require('../services/elders.service');
const wearablesService = require('../services/wearables.service');
const heartRateService = require('../services/heartRate.service');

// #51 GET /monitor/elders
async function listForMonitor(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await eldersService.listForMonitor(user) });
}

async function list(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await eldersService.list(user) });
}

async function create(req, res) {
  const { user } = await authService.checkLogin(req);
  res.status(201).json({ data: await eldersService.create(user, req.body) });
}

async function get(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await eldersService.get(user, req.params.id) });
}

async function update(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await eldersService.update(user, req.params.id, req.body) });
}

async function remove(req, res) {
  const { user } = await authService.checkLogin(req);
  await eldersService.remove(user, req.params.id);
  res.status(204).end();
}

async function createPairCode(req, res) {
  const { user } = await authService.checkLogin(req);
  res.status(201).json({ data: await eldersService.createPairCode(user, req.params.id) });
}

async function pairStatus(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await eldersService.pairStatus(user, req.params.id, req.query) });
}

async function unpairDevice(req, res) {
  const { user } = await authService.checkLogin(req);
  await eldersService.unpairDevice(user, req.params.id);
  res.status(204).end();
}

// FR-14 ghép / gỡ vòng tay, FR-42 nhịp tim (#27–#30)
async function pairWearable(req, res) {
  const { user } = await authService.checkLogin(req);
  res.status(201).json({ data: await wearablesService.pair(user, req.params.id, req.body) });
}

async function unpairWearable(req, res) {
  const { user } = await authService.checkLogin(req);
  await wearablesService.unpair(user, req.params.id);
  res.status(204).end();
}

async function heartRateSeries(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await heartRateService.series(user, req.params.id, req.query) });
}

async function heartRateLatest(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await heartRateService.latest(user, req.params.id) });
}

module.exports = {
  listForMonitor, list, create, get, update, remove, createPairCode, pairStatus, unpairDevice,
  pairWearable, unpairWearable, heartRateSeries, heartRateLatest,
};
