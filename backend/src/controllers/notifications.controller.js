// Controller thông báo: kiểm đăng nhập → gọi service. api-spec #40, #41.
const authService = require('../services/auth.service');
const notificationsService = require('../services/notifications.service');

async function list(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await notificationsService.list(user, req.query) });
}

async function markRead(req, res) {
  const { user } = await authService.checkLogin(req);
  await notificationsService.markRead(user, req.params.id);
  res.status(204).end();
}

module.exports = { list, markRead };
