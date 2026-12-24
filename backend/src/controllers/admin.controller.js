// Controller CMS Admin: kiểm đăng nhập → gọi service (service kiểm vai trò ADMIN) → trả { data }.
const authService = require('../services/auth.service');
const adminService = require('../services/admin.service');
const billingService = require('../services/billing.service');
const vouchersService = require('../services/vouchers.service');
const wearablesService = require('../services/wearables.service');
const camerasService = require('../services/cameras.service');
const notWornService = require('../services/notWorn.service');
const passwordRequestsService = require('../services/passwordRequests.service');
const reviewsService = require('../services/reviews.service');

// Mọi API Admin cùng một khuôn: kiểm đăng nhập → gọi fn(user, req) → { data }
function handle(fn, status = 200) {
  return async (req, res) => {
    const { user } = await authService.checkLogin(req);
    res.status(status).json({ data: await fn(user, req) });
  };
}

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

// #76 CSV có BOM để Excel đọc đúng tiếng Việt
async function exportStats(req, res) {
  const { user } = await authService.checkLogin(req);
  const { filename, csv } = await adminService.exportCsv(user, req.query);
  res.set({ 'Content-Type': 'text/csv; charset=utf-8', 'Content-Disposition': `attachment; filename="${filename}"` });
  res.send('\uFEFF' + csv);
}

module.exports = {
  listUsers,
  listElders,
  assign,
  getUser: handle((u, req) => adminService.getUser(u, req.params.id)),
  createUser: handle((u, req) => adminService.createUser(u, req.body), 201),
  updateUser: handle((u, req) => adminService.updateUser(u, req.params.id, req.body)),
  lock: handle((u, req) => adminService.lock(u, req.params.id, req.body)),
  unlock: handle((u, req) => adminService.unlock(u, req.params.id)),
  resetPassword: handle((u, req) => adminService.resetPassword(u, req.params.id)),
  listPackages: handle((u) => billingService.adminListPackages(u)),
  createPackage: handle((u, req) => billingService.adminCreatePackage(u, req.body), 201),
  updatePackage: handle((u, req) => billingService.adminUpdatePackage(u, req.params.id, req.body)),
  packageHistory: handle((u, req) => billingService.adminPackageHistory(u, req.params.id)),
  packageSubscribers: handle((u, req) => billingService.adminPackageSubscribers(u, req.params.id)),
  listPayments: handle((u, req) => billingService.adminListPayments(u, req.query)),
  listVouchers: handle((u, req) => vouchersService.adminList(u, req.query)),
  createVoucher: handle((u, req) => vouchersService.adminCreate(u, req.body), 201),
  updateVoucher: handle((u, req) => vouchersService.adminUpdate(u, req.params.id, req.body)),
  listWearables: handle((u, req) => wearablesService.adminList(u, req.query)),
  createWearable: handle((u, req) => wearablesService.adminCreate(u, req.body), 201),
  importWearables: handle((u, req) => wearablesService.adminImport(u, req.body)),
  updateWearable: handle((u, req) => wearablesService.adminUpdate(u, req.params.id, req.body)),
  wearableDetail: handle((u, req) => wearablesService.adminDetail(u, req.params.id)),
  listNotWorn: handle((u) => notWornService.list(u)),
  notWornHeartRate: handle((u, req) => notWornService.heartRate(u, req.params.elderId)),
  reportWearable: handle((u, req) => wearablesService.adminReport(u, req.params.id), 201),
  listWearableReports: handle((u, req) => wearablesService.adminReports(u, req.query)),
  updateWearableModel: handle((u, req) => wearablesService.adminUpdateModel(u, req.params.id, req.body)),
  listCameras: handle((u, req) => camerasService.adminList(u, req.query)),
  reviewCamera: handle((u, req) => camerasService.adminReview(u, req.params.id, req.body)),
  listReviews: handle((u, req) => reviewsService.adminList(u, req.query)),
  stats: handle((u, req) => adminService.stats(u, req.query)),
  exportStats,
  // Phần 1: cấp lại mật khẩu (#109–#111)
  listPasswordRequests: handle((u, req) => passwordRequestsService.list(u, req.query)),
  approvePasswordRequest: handle((u, req) => passwordRequestsService.approve(u, req.params.id)),
  rejectPasswordRequest: handle((u, req) => passwordRequestsService.reject(u, req.params.id, req.body)),
};
