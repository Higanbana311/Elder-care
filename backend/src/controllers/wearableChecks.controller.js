// Controller kiểm tra vòng tay của nhân viên (MONITOR / RESPONDER): kiểm đăng nhập → service (service kiểm vai trò) → { data }.
const authService = require('../services/auth.service');
const wearablesService = require('../services/wearables.service');

async function list(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await wearablesService.staffList(user) });
}

async function history(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await wearablesService.staffHistory(user, req.query) });
}

async function responders(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await wearablesService.staffResponders(user) });
}

async function accept(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await wearablesService.staffAccept(user, req.params.wearableId) });
}

async function dispatch(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await wearablesService.staffDispatch(user, req.params.wearableId, req.body) });
}

async function cancelDispatch(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await wearablesService.staffCancelDispatch(user, req.params.wearableId) });
}

async function update(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await wearablesService.staffUpdate(user, req.params.wearableId, req.body) });
}

module.exports = { list, history, responders, accept, dispatch, cancelDispatch, update };
