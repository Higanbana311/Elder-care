// Nghiệp vụ đánh giá sau sự cố: F33, F19 (người thân), R05 (nhân viên hiện trường), C19 (Admin). API #121–#124.
// Luồng chính:
//   Bước 1: Sự cố đóng với kết quả "Đã cứu hộ" → người thân chấm 1–5 sao (#121), mỗi sự cố 1 lần, không sửa được.
//   Bước 2: Lưu vào collection reviews → gửi thông báo REVIEW_RECEIVED cho nhân viên hiện trường.
//   Bước 3: Nhân viên xem đánh giá của mình (#123), Admin xem tổng hợp (#124).
const mongoose = require('mongoose');
const Review = require('../models/Review.model');
const RescueMission = require('../models/RescueMission.model');
const Elder = require('../models/Elder.model');
const Profile = require('../models/Profile.model');
const { AppError } = require('../utils/errors');
const { canAccessIncident } = require('../utils/access');
const check = require('../utils/validators');
const notifications = require('./notifications.service');

// ---------- Hàm phụ ----------

function requireRole(user, role) {
  if (user.role !== role) throw new AppError('FORBIDDEN');
}

// Số sao: số nguyên 1–5
function checkRating(v) {
  return Number.isInteger(v) && v >= 1 && v <= 5 ? null : 'Vui lòng chọn từ 1 đến 5 sao';
}

// Nhận xét: không bắt buộc, tối đa 500 ký tự
function checkComment(v) {
  if (v === undefined || v === null) return null;
  return typeof v === 'string' && v.trim().length <= 500 ? null : 'Nhận xét tối đa 500 ký tự';
}

// 4.25 → 4.3 (1 số lẻ)
function roundAverage(average) {
  return Math.round(average * 10) / 10;
}

// Họ tên theo userId → Map id → tên
async function namesOf(userIds) {
  const profiles = await Profile.find({ userId: { $in: userIds } });
  return new Map(profiles.map((p) => [p.userId.toString(), p.fullName]));
}

// Bản ghi trong database → Review trả cho app / CMS. Không có tên người thân.
async function toReviews(reviews) {
  const elders = await Elder.find({ _id: { $in: reviews.map((r) => r.elderId) } });
  const elderNames = new Map(elders.map((e) => [e.id, e.fullName]));
  const responderNames = await namesOf(reviews.map((r) => r.responderId));
  return reviews.map((r) => ({
    id: r.id,
    incidentId: r.incidentId.toString(),
    rating: r.rating,
    comment: r.comment || null,
    elderName: elderNames.get(r.elderId.toString()) || null,
    responderName: responderNames.get(r.responderId.toString()) || null,
    createdAt: r.createdAt,
  }));
}

// Điểm trung bình và số lượt của từng nhân viên → [{ _id: responderId, average, count }], điểm cao trước
function averageByResponder(filter) {
  return Review.aggregate([
    { $match: filter },
    { $group: { _id: '$responderId', average: { $avg: '$rating' }, count: { $sum: 1 } } },
    { $sort: { average: -1, count: -1 } },
  ]);
}

// ---------- Người thân ----------

// #121 POST /incidents/:id/review { rating, comment? } → 201 Review
async function create(user, incidentId, { rating, comment } = {}) {
  requireRole(user, 'FAMILY');
  check.throwIfInvalid({ rating: checkRating(rating), comment: checkComment(comment) });
  const { incident } = await canAccessIncident(user, incidentId); // sự cố của người thân khác → FORBIDDEN
  if (incident.status !== 'CLOSED' || incident.result !== 'RESCUED') throw new AppError('REVIEW_NOT_ALLOWED');

  // Ai được chấm điểm: người đã hoàn tất nhiệm vụ của sự cố này (app không gửi lên)
  const mission = await RescueMission.findOne({ incidentId: incident._id, status: 'COMPLETED' });
  if (!mission) throw new AppError('REVIEW_NOT_ALLOWED');

  let review;
  try {
    review = await Review.create({
      incidentId: incident._id,
      missionId: mission._id,
      elderId: incident.elderId,
      familyId: user._id,
      responderId: mission.responderId,
      rating,
      comment: comment?.trim() || undefined, // để trống → không lưu trường này
    });
  } catch (err) {
    // 11000 = trùng index unique incidentId: sự cố này đã có đánh giá
    if (err.code === 11000) throw new AppError('REVIEW_EXISTS');
    throw err;
  }
  await notifications.notify([review.responderId], 'REVIEW_RECEIVED', review._id);
  return (await toReviews([review]))[0];
}

// #122 GET /incidents/:id/review → Review, hoặc null khi chưa đánh giá
async function getOfIncident(user, incidentId) {
  requireRole(user, 'FAMILY');
  const { incident } = await canAccessIncident(user, incidentId);
  const review = await Review.findOne({ incidentId: incident._id });
  if (!review) return null;
  return (await toReviews([review]))[0];
}

// ---------- Nhân viên hiện trường ----------

// #123 GET /responder/reviews [P] → đánh giá của mình + average (null khi chưa có lượt nào), total
async function listMine(user, query = {}) {
  requireRole(user, 'RESPONDER');
  const { page, size, skip } = check.readPage(query);
  const filter = { responderId: user._id };
  const reviews = await Review.find(filter).sort({ createdAt: -1 }).skip(skip).limit(size);
  const total = await Review.countDocuments(filter);
  const [mine] = await averageByResponder(filter); // tính trên mọi đánh giá, không chỉ trang này
  return { items: await toReviews(reviews), page, size, total, average: mine ? roundAverage(mine.average) : null };
}

// ---------- Admin ----------

// #124 GET /admin/reviews?responderId=&rating=&from=&to= [P] → danh sách + summary từng nhân viên
async function adminList(user, query = {}) {
  requireRole(user, 'ADMIN');
  const { responderId, rating, from, to } = query;
  check.throwIfInvalid({
    responderId: !responderId || mongoose.isValidObjectId(responderId) ? null : 'Nhân viên không hợp lệ',
    rating: rating ? checkRating(Number(rating)) : null,
    from: from && isNaN(new Date(from)) ? 'Thời điểm không hợp lệ' : null,
    to: to && isNaN(new Date(to)) ? 'Thời điểm không hợp lệ' : null,
  });
  const { page, size, skip } = check.readPage(query);

  // summaryFilter: nhân viên + ngày. Không có số sao, vì lọc "1 sao" thì trung bình của ai cũng thành 1.
  const summaryFilter = {};
  if (responderId) summaryFilter.responderId = new mongoose.Types.ObjectId(responderId); // aggregate không tự đổi chuỗi sang ObjectId
  if (from || to) summaryFilter.createdAt = {};
  if (from) summaryFilter.createdAt.$gte = new Date(from);
  if (to) summaryFilter.createdAt.$lte = new Date(to);
  // listFilter: như trên, thêm số sao
  const listFilter = { ...summaryFilter };
  if (rating) listFilter.rating = Number(rating);

  const reviews = await Review.find(listFilter).sort({ createdAt: -1 }).skip(skip).limit(size);
  const total = await Review.countDocuments(listFilter);
  const groups = await averageByResponder(summaryFilter);
  const names = await namesOf(groups.map((g) => g._id));
  const summary = groups.map((g) => ({
    responderId: g._id.toString(),
    responderName: names.get(g._id.toString()) || null,
    average: roundAverage(g.average),
    count: g.count,
  }));
  return { items: await toReviews(reviews), page, size, total, summary };
}

module.exports = { create, getOfIncident, listMine, adminList };
