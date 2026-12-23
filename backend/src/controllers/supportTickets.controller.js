// Controller yêu cầu hỗ trợ: kiểm đăng nhập → gọi service → trả { data }. API #102–#107.
const authService = require('../services/auth.service');
const supportTicketsService = require('../services/supportTickets.service');

async function create(req, res) {
  const { user } = await authService.checkLogin(req);
  res.status(201).json({ data: await supportTicketsService.create(user, req.body) });
}

async function list(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await supportTicketsService.list(user, req.query) });
}

async function get(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await supportTicketsService.get(user, req.params.id) });
}

async function addMessage(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await supportTicketsService.addMessage(user, req.params.id, req.body) });
}

async function accept(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await supportTicketsService.accept(user, req.params.id) });
}

async function close(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await supportTicketsService.close(user, req.params.id) });
}

module.exports = { create, list, get, addMessage, accept, close };
