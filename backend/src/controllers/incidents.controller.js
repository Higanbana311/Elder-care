// Controller sự cố: kiểm đăng nhập → gọi service → trả { data }. api-spec #38, #39, #52, #53, #57, #58, #81.
const authService = require('../services/auth.service');
const incidentsService = require('../services/incidents.service');

async function list(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await incidentsService.list(user, req.query) });
}

async function get(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await incidentsService.get(user, req.params.id) });
}

async function create(req, res) {
  const { user } = await authService.checkLogin(req);
  res.status(201).json({ data: await incidentsService.createManual(user, req.body) });
}

async function start(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await incidentsService.start(user, req.params.id) });
}

async function externalCall(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await incidentsService.recordExternal(user, req.params.id, req.body) });
}

async function close(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await incidentsService.close(user, req.params.id, req.body) });
}

async function familyResponse(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await incidentsService.familyRespond(user, req.params.id, req.body) });
}

module.exports = { list, get, create, start, externalCall, close, familyResponse };
