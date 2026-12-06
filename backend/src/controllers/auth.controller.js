// Controller cho /auth và /me: đọc req → gọi service → trả { data }.
// Không cần try/catch: lỗi tự tới middlewares/error.js (Express 5).
const authService = require('../services/auth.service');

async function register(req, res) {
  const result = await authService.register(req.body);
  res.status(201).json({ data: result });
}

async function login(req, res) {
  const result = await authService.login(req.body);
  res.json({ data: result });
}

async function totpSetup(req, res) {
  const result = await authService.totpSetup(req.user);
  res.json({ data: result });
}

async function totpVerify(req, res) {
  const result = await authService.totpVerify(req.user, req.body);
  res.json({ data: result });
}

async function logout(req, res) {
  await authService.logout(req.user, req.body);
  res.status(204).end();
}

async function getMe(req, res) {
  const me = await authService.getMe(req.user);
  res.json({ data: me });
}

async function updateProfile(req, res) {
  const me = await authService.updateProfile(req.user, req.body);
  res.json({ data: me });
}

async function changePassword(req, res) {
  const result = await authService.changePassword(req.user, req.tokenChannel, req.body);
  res.json({ data: result });
}

async function setPushToken(req, res) {
  await authService.setPushToken(req.user, req.body);
  res.status(204).end();
}

module.exports = {
  register,
  login,
  totpSetup,
  totpVerify,
  logout,
  getMe,
  updateProfile,
  changePassword,
  setPushToken,
};
