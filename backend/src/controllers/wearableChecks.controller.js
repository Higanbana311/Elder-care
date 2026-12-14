// Controller kiểm tra vòng tay của nhân viên (MONITOR / RESPONDER): kiểm đăng nhập → service (service kiểm vai trò) → { data }.
const authService = require('../services/auth.service');
const wearablesService = require('../services/wearables.service');

async function list(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await wearablesService.staffList(user) });
}

async function update(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await wearablesService.staffUpdate(user, req.params.wearableId, req.body) });
}

module.exports = { list, update };
