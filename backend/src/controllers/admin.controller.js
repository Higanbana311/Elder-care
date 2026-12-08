// Controller CMS Admin: kiểm đăng nhập → gọi service (service kiểm vai trò ADMIN) → trả { data }.
const authService = require('../services/auth.service');
const adminService = require('../services/admin.service');

async function listUsers(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await adminService.listUsers(user, req.query) });
}

async function listElders(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await adminService.listElders(user, req.query) });
}

async function assign(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await adminService.assign(user, req.body) });
}

module.exports = { listUsers, listElders, assign };
