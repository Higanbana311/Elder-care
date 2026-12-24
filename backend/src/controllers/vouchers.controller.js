// Controller mã giảm giá cho người thân: kiểm đăng nhập → gọi service → trả { data }. #118–#120 nằm ở admin.controller.
const authService = require('../services/auth.service');
const vouchersService = require('../services/vouchers.service');

async function listAvailable(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await vouchersService.listAvailable(user, req.query) });
}

module.exports = { listAvailable };
