// Controller cho /auth và /me: (kiểm đăng nhập) → gọi service → trả { data }.
// Không cần try/catch: service throw AppError, Express 5 tự chuyển tới hàm xử lý lỗi trong app.js.
const authService = require('../services/auth.service');
const passwordRequestsService = require('../services/passwordRequests.service');
const loginHistoryService = require('../services/loginHistory.service');
const notificationsService = require('../services/notifications.service');

async function register(req, res) {
  const result = await authService.register(req.body);
  res.status(201).json({ data: result });
}

async function login(req, res) {
  const result = await authService.login(req.body, req.ip); // req.ip: IP máy đăng nhập → ghi lịch sử (#114)
  res.json({ data: result });
}

async function logout(req, res) {
  const { user } = await authService.checkLogin(req);
  await authService.logout(user, req.body);
  res.status(204).end();
}

// #108 Không cần đăng nhập. Luôn 204 (số có tài khoản hay không đều trả như nhau)
async function forgotPassword(req, res) {
  await passwordRequestsService.create(req.body);
  res.status(204).end();
}

async function getMe(req, res) {
  const { user } = await authService.checkLogin(req);
  const me = await authService.getMe(user);
  res.json({ data: me });
}

async function updateProfile(req, res) {
  const { user } = await authService.checkLogin(req);
  const me = await authService.updateProfile(user, req.body);
  res.json({ data: me });
}

async function changePassword(req, res) {
  const { user, channel } = await authService.checkLogin(req);
  const result = await authService.changePassword(user, channel, req.body);
  res.json({ data: result });
}

async function setPushToken(req, res) {
  const { user } = await authService.checkLogin(req);
  await authService.setPushToken(user, req.body);
  res.status(204).end();
}

// #114 Lịch sử đăng nhập của chính mình (F23)
async function loginHistory(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await loginHistoryService.list(user, req.query) });
}

// #112 Xem cài đặt thông báo (F22)
async function getNotificationSettings(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await notificationsService.getSettings(user) });
}

// #113 Lưu cài đặt thông báo (F22)
async function updateNotificationSettings(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await notificationsService.updateSettings(user, req.body) });
}

module.exports = {
  register,
  login,
  logout,
  forgotPassword,
  getMe,
  updateProfile,
  changePassword,
  setPushToken,
  loginHistory,
  getNotificationSettings,
  updateNotificationSettings,
};
