// Controller hồ sơ y tế: kiểm đăng nhập → gọi service → trả { data }. Tệp (nếu có) do multer đặt ở req.file.
const authService = require('../services/auth.service');
const medicalRecordsService = require('../services/medicalRecords.service');

async function list(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await medicalRecordsService.list(user, req.params.id, req.query) });
}

async function create(req, res) {
  const { user } = await authService.checkLogin(req);
  res.status(201).json({ data: await medicalRecordsService.create(user, req.params.id, req.body, req.file) });
}

async function update(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await medicalRecordsService.update(user, req.params.id, req.body, req.file) });
}

async function remove(req, res) {
  const { user } = await authService.checkLogin(req);
  await medicalRecordsService.remove(user, req.params.id);
  res.status(204).end();
}

module.exports = { list, create, update, remove };
