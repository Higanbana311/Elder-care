// Lịch sử đăng nhập (Phần 1): ghi mỗi lần đăng nhập, xem lại ở F23. API #114.
// Luồng chính:
//   1. auth.service.login() kiểm mật khẩu xong thì gọi record() → ghi 1 dòng login_histories (đúng hay sai đều ghi).
//      Ghi lỗi (DB chập chờn…) chỉ in log, KHÔNG làm hỏng việc đăng nhập.
//   2. #114 GET /me/login-history → người dùng xem lịch sử của chính mình, mới nhất trước.
const LoginHistory = require('../models/LoginHistory.model');
const check = require('../utils/validators');

// Ghi 1 lần đăng nhập. Không throw: lỗi chỉ ghi log để người dùng vẫn đăng nhập được.
async function record(user, channel, success, ip) {
  try {
    await LoginHistory.create({ userId: user._id, channel, success, ip: ip || undefined });
  } catch (err) {
    console.error('Ghi lịch sử đăng nhập lỗi', err.message);
  }
}

// #114 GET /me/login-history?page=&size= [P] → { id, channel, success, ip, createdAt }. Mọi vai trò, chỉ xem của mình.
async function list(user, query = {}) {
  const { page, size, skip } = check.readPage(query);
  const filter = { userId: user._id };
  const [rows, total] = await Promise.all([
    // _id xếp phụ: hai lần đăng nhập cùng một mili-giây vẫn ra đúng thứ tự (id tạo sau lớn hơn)
    LoginHistory.find(filter).sort({ createdAt: -1, _id: -1 }).skip(skip).limit(size),
    LoginHistory.countDocuments(filter),
  ]);
  const items = rows.map((r) => ({ id: r.id, channel: r.channel, success: r.success, ip: r.ip || null, createdAt: r.createdAt }));
  return { items, page, size, total };
}

module.exports = { record, list };
