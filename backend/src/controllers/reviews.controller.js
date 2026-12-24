// Controller đánh giá: kiểm đăng nhập → gọi service → trả { data }. API #121–#123 (#124 của Admin ở admin.controller.js).
const authService = require('../services/auth.service');
const reviewsService = require('../services/reviews.service');

async function create(req, res) {
  const { user } = await authService.checkLogin(req);
  res.status(201).json({ data: await reviewsService.create(user, req.params.id, req.body) });
}

async function getOfIncident(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await reviewsService.getOfIncident(user, req.params.id) });
}

async function listMine(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await reviewsService.listMine(user, req.query) });
}

module.exports = { create, getOfIncident, listMine };
