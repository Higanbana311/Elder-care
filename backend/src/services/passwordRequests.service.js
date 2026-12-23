// Quên mật khẩu (Phần 1): F21 (app) gửi yêu cầu → C16 (CMS, Admin) cấp mật khẩu tạm hoặc từ chối. API #108–#111.
// Luồng chính:
//   1. #108 người dùng nhập SĐT → tạo yêu cầu PENDING (chỉ FAMILY, RESPONDER). Luôn trả 204, không để lộ số nào có tài khoản.
//   2. #109 Admin xem danh sách yêu cầu, gọi điện xác minh người dùng.
//   3. #110 Admin bấm "Cấp mật khẩu tạm" → PENDING → DONE, đặt mật khẩu tạm bằng setTempPassword() của admin.service.
//      #111 hoặc bấm "Từ chối" kèm lý do → PENDING → REJECTED.
//   Đổi trạng thái bằng findOneAndUpdate({ status: 'PENDING' }) → hai Admin bấm cùng lúc chỉ một người được.
const mongoose = require('mongoose');
const User = require('../models/User.model');
const Profile = require('../models/Profile.model');
const PasswordRequest = require('../models/PasswordRequest.model');
const { AppError } = require('../utils/errors');
const { PASSWORD_REQUEST_STATUS } = require('../utils/enums');
const check = require('../utils/validators');
const adminService = require('./admin.service');

// Vai trò được gửi yêu cầu quên mật khẩu (tài khoản dùng app). NV theo dõi / Admin nhờ Admin khác đặt lại ở C10 (#64).
const REQUEST_ROLES = ['FAMILY', 'RESPONDER'];

// ---------- Hàm phụ ----------

function requireAdmin(user) {
  if (user.role !== 'ADMIN') throw new AppError('FORBIDDEN');
}

// Đổi một yêu cầu sang dạng trả cho CMS (C16). users / profiles = Map theo id chuỗi, đã lấy sẵn cho cả trang.
function toItem(r, users, profiles) {
  const u = users.get(r.userId.toString());
  const p = profiles.get(r.userId.toString());
  const admin = r.handledBy ? profiles.get(r.handledBy.toString()) : null;
  return {
    id: r.id,
    status: r.status,
    createdAt: r.createdAt,
    handledAt: r.handledAt || null,
    handledByName: admin ? admin.fullName : null,
    rejectReason: r.rejectReason || null,
    user: {
      id: r.userId.toString(),
      fullName: p ? p.fullName : null,
      phone: u ? u.phone : null,
      role: u ? u.role : null,
      status: u ? u.status : null,
    },
  };
}

// Lấy tài khoản + họ tên (người gửi yêu cầu và Admin đã xử lý) cho một loạt yêu cầu → 2 lần truy vấn cho cả trang
async function toItems(requests) {
  const userIds = requests.map((r) => r.userId);
  const allIds = [...userIds, ...requests.filter((r) => r.handledBy).map((r) => r.handledBy)];
  const [users, profiles] = await Promise.all([
    User.find({ _id: { $in: userIds } }),
    Profile.find({ userId: { $in: allIds } }),
  ]);
  const userMap = new Map(users.map((u) => [u.id, u]));
  const profileMap = new Map(profiles.map((p) => [p.userId.toString(), p]));
  return requests.map((r) => toItem(r, userMap, profileMap));
}

// Chuyển yêu cầu PENDING sang trạng thái mới. Không còn PENDING (Admin khác vừa xử lý) → REQUEST_ALREADY_HANDLED.
async function handle(user, requestId, changes) {
  if (!mongoose.isValidObjectId(requestId)) throw new AppError('NOT_FOUND');
  const request = await PasswordRequest.findOneAndUpdate(
    { _id: requestId, status: 'PENDING' },
    { $set: { ...changes, handledBy: user._id, handledAt: new Date() } },
    { new: true },
  );
  if (request) return request;
  if (await PasswordRequest.exists({ _id: requestId })) throw new AppError('REQUEST_ALREADY_HANDLED');
  throw new AppError('NOT_FOUND');
}

// ---------- API ----------

// #108 POST /auth/forgot-password { phone } → 204 (controller). Không cần đăng nhập.
// Số không có tài khoản, tài khoản nhân viên CMS, hoặc đang có yêu cầu chờ → không làm gì, vẫn 204 như số có tài khoản.
async function create({ phone } = {}) {
  phone = check.normalizePhone(phone);
  check.throwIfInvalid({ phone: check.phone(phone) });

  const user = await User.findOne({ phone });
  if (!user || !REQUEST_ROLES.includes(user.role)) return;
  if (await PasswordRequest.exists({ userId: user._id, status: 'PENDING' })) return;

  try {
    await PasswordRequest.create({ userId: user._id });
  } catch (err) {
    // 11000 = trùng index "mỗi người 1 yêu cầu chờ": bấm 2 lần cùng lúc, lần kia đã tạo rồi → coi như xong
    if (err.code !== 11000) throw err;
  }
}

// #109 GET /admin/password-requests?status=&page=&size= [P] → mới nhất trước
async function list(user, query = {}) {
  requireAdmin(user);
  const { status } = query;
  check.throwIfInvalid({ status: check.oneOf(status || null, PASSWORD_REQUEST_STATUS) });
  const { page, size, skip } = check.readPage(query);

  const filter = status ? { status } : {};
  const [requests, total] = await Promise.all([
    PasswordRequest.find(filter).sort({ createdAt: -1 }).skip(skip).limit(size),
    PasswordRequest.countDocuments(filter),
  ]);
  return { items: await toItems(requests), page, size, total };
}

// #110 POST /admin/password-requests/:id/approve → { tempPassword } (hiện 1 lần trên C16, không lưu ở đâu cả)
async function approve(user, requestId) {
  requireAdmin(user);
  const request = await handle(user, requestId, { status: 'DONE' });
  const target = await User.findById(request.userId);
  if (!target) throw new AppError('NOT_FOUND');
  return { tempPassword: await adminService.setTempPassword(target) };
}

// #111 POST /admin/password-requests/:id/reject { reason } (1–200 ký tự) → PasswordRequest
async function reject(user, requestId, { reason } = {}) {
  requireAdmin(user);
  check.throwIfInvalid({
    reason: typeof reason === 'string' && reason.trim() && reason.trim().length <= 200 ? null : 'Vui lòng nhập lý do (tối đa 200 ký tự)',
  });
  const request = await handle(user, requestId, { status: 'REJECTED', rejectReason: reason.trim() });
  const [item] = await toItems([request]);
  return item;
}

module.exports = { create, list, approve, reject };
