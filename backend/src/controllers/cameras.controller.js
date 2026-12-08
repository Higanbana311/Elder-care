// Controller camera: kiểm đăng nhập → gọi service → trả { data }.
const authService = require('../services/auth.service');
const camerasService = require('../services/cameras.service');

async function list(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await camerasService.list(user, req.params.id) });
}

async function create(req, res) {
  const { user } = await authService.checkLogin(req);
  res.status(201).json({ data: await camerasService.create(user, req.params.id, req.body) });
}

async function update(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await camerasService.update(user, req.params.id, req.body) });
}

async function remove(req, res) {
  const { user } = await authService.checkLogin(req);
  await camerasService.remove(user, req.params.id);
  res.status(204).end();
}

async function startLive(req, res) {
  const { user } = await authService.checkLogin(req);
  res.status(201).json({ data: await camerasService.startLive(user, req.params.id) });
}

module.exports = { list, create, update, remove, startLive };
