// Nghiệp vụ yêu cầu hỗ trợ: API #102–#107. Màn F30, F31, F32 (người thân) và C20 (NV theo dõi).
//
// Luồng chính:
//   Bước 1: Người thân tạo yêu cầu → NEW, chưa ai nhận (handledBy trống).
//   Bước 2: Một NV theo dõi bấm "Nhận xử lý" → IN_PROGRESS, handledBy = người đó.
//   Bước 3: Hai bên nhắn qua lại, mỗi tin được $push vào mảng messages.
//   Bước 4: Người thân hoặc NV đã nhận đóng yêu cầu → CLOSED, không nhắn thêm được.
const mongoose = require('mongoose');
const SupportTicket = require('../models/SupportTicket.model');
const Elder = require('../models/Elder.model');
const Profile = require('../models/Profile.model');
const User = require('../models/User.model');
const { AppError } = require('../utils/errors');
const { TICKET_CATEGORIES, TICKET_STATUS } = require('../utils/enums');
const { canAccessElder } = require('../utils/access');
const check = require('../utils/validators');
const socket = require('../socket');
const notifications = require('./notifications.service');

// Thứ tự ưu tiên trên bảng C20: đang xử lý → mới → đã đóng
const STATUS_PRIORITY = ['IN_PROGRESS', 'NEW', 'CLOSED'];

// ---------- Hàm phụ ----------

// Tiêu đề: 5–100 ký tự (sau khi bỏ khoảng trắng 2 đầu)
function checkTitle(title) {
  const ok = typeof title === 'string' && title.trim().length >= 5 && title.trim().length <= 100;
  return ok ? null : 'Tiêu đề từ 5–100 ký tự';
}

// Họ tên theo userId → Map: id → họ tên
async function namesOf(userIds) {
  const profiles = await Profile.find({ userId: { $in: userIds.filter(Boolean) } });
  return new Map(profiles.map((p) => [p.userId.toString(), p.fullName]));
}

// Đổi nhiều yêu cầu thành TicketSummary (cho danh sách)
async function toSummaries(tickets) {
  const names = await namesOf(tickets.flatMap((t) => [t.familyId, t.handledBy]));
  const elders = await Elder.find({ _id: { $in: tickets.map((t) => t.elderId).filter(Boolean) } });
  const elderNames = new Map(elders.map((e) => [e.id, e.fullName]));
  return tickets.map((t) => ({
    id: t.id,
    category: t.category,
    title: t.title,
    status: t.status,
    elderName: t.elderId ? elderNames.get(t.elderId.toString()) || null : null,
    familyName: names.get(t.familyId.toString()) || null,
    handledByName: t.handledBy ? names.get(t.handledBy.toString()) || null : null,
    lastMessageAt: t.lastMessageAt,
    createdAt: t.createdAt,
  }));
}

// Đổi một yêu cầu thành Ticket = TicketSummary + số điện thoại người thân + tin nhắn
async function toTicket(ticket) {
  const [summary] = await toSummaries([ticket]);
  const family = await User.findById(ticket.familyId);
  const names = await namesOf(ticket.messages.map((m) => m.senderId));
  return {
    ...summary,
    familyPhone: family ? family.phone : null,
    closedAt: ticket.closedAt || null,
    messages: ticket.messages.map((m) => ({
      senderName: names.get(m.senderId.toString()) || null,
      senderRole: m.senderRole,
      content: m.content,
      at: m.at,
    })),
  };
}

// Tìm yêu cầu theo id, không có → NOT_FOUND
async function findTicket(ticketId) {
  if (!mongoose.isValidObjectId(ticketId)) throw new AppError('NOT_FOUND');
  const ticket = await SupportTicket.findById(ticketId);
  if (!ticket) throw new AppError('NOT_FOUND');
  return ticket;
}

// Quyền xem: người thân chủ yêu cầu; NV theo dõi khi chưa ai nhận hoặc chính mình đã nhận
async function findForView(user, ticketId) {
  const ticket = await findTicket(ticketId);
  if (user.role === 'FAMILY' && ticket.familyId.equals(user._id)) return ticket;
  if (user.role === 'MONITOR' && (!ticket.handledBy || ticket.handledBy.equals(user._id))) return ticket;
  throw new AppError('FORBIDDEN');
}

// Quyền nhắn tin / đóng: như quyền xem, nhưng NV theo dõi phải nhận xử lý trước
async function findForReply(user, ticketId) {
  const ticket = await findForView(user, ticketId);
  if (user.role === 'MONITOR' && !ticket.handledBy) throw new AppError('FORBIDDEN');
  return ticket;
}

// Báo cho bên còn lại SAU khi đã lưu: nhân viên làm → thông báo cho người thân; người thân làm → CMS tải lại
async function tellOtherSide(user, ticket, type) {
  if (user.role === 'MONITOR') await notifications.notify([ticket.familyId], type, ticket._id);
  else socket.emitTicketUpdated(ticket);
}

// ---------- API ----------

// #102 POST /support-tickets { elderId?, category, title, content } — người thân tạo yêu cầu
async function create(user, { elderId, category, title, content } = {}) {
  if (user.role !== 'FAMILY') throw new AppError('FORBIDDEN');
  check.throwIfInvalid({
    category: category ? check.oneOf(category, TICKET_CATEGORIES) : 'Vui lòng chọn loại yêu cầu',
    title: checkTitle(title),
    content: check.requiredText(content),
  });
  if (elderId) await canAccessElder(user, elderId); // người già của người khác → FORBIDDEN

  const now = new Date();
  const ticket = await SupportTicket.create({
    familyId: user._id,
    elderId: elderId || undefined,
    category,
    title: title.trim(),
    messages: [{ senderId: user._id, senderRole: user.role, content: content.trim(), at: now }],
    lastMessageAt: now,
  });
  socket.emitTicketUpdated(ticket);
  return toTicket(ticket);
}

// #103 GET /support-tickets?status= [P]
// Người thân (F30): tin mới nhất xếp trước. NV theo dõi (C20): theo STATUS_PRIORITY, cùng trạng thái thì tin mới nhất trước.
async function list(user, query = {}) {
  const { status } = query;
  const filter = {};
  if (user.role === 'FAMILY') filter.familyId = user._id;
  else if (user.role === 'MONITOR') filter.handledBy = { $in: [null, user._id] }; // chưa ai nhận + mình đã nhận
  else throw new AppError('FORBIDDEN');

  check.throwIfInvalid({ status: check.oneOf(status || null, TICKET_STATUS) });
  if (status) filter.status = status;
  const { page, size, skip } = check.readPage(query);

  // priority = vị trí của status trong STATUS_PRIORITY (0, 1, 2). Phải xếp ở đây, trước khi cắt trang:
  // xếp trên trình duyệt thì yêu cầu ưu tiên đang nằm ở trang 2 không lên được trang 1.
  const rows = await SupportTicket.aggregate([
    { $match: filter },
    { $addFields: { priority: { $indexOfArray: [STATUS_PRIORITY, '$status'] } } },
    { $sort: user.role === 'MONITOR' ? { priority: 1, lastMessageAt: -1 } : { lastMessageAt: -1 } },
    { $skip: skip },
    { $limit: size },
  ]);
  const tickets = rows.map((row) => SupportTicket.hydrate(row)); // aggregate trả object thường → đổi lại thành document
  const total = await SupportTicket.countDocuments(filter);
  return { items: await toSummaries(tickets), page, size, total };
}

// #104 GET /support-tickets/:id
async function get(user, ticketId) {
  return toTicket(await findForView(user, ticketId));
}

// #105 POST /support-tickets/:id/messages { content } — thêm một tin nhắn
async function addMessage(user, ticketId, { content } = {}) {
  await findForReply(user, ticketId);
  check.throwIfInvalid({ content: check.requiredText(content) });

  const now = new Date();
  // Điều kiện status nằm ngay trong lệnh ghi: vừa bị đóng thì không thêm được tin
  const updated = await SupportTicket.findOneAndUpdate(
    { _id: ticketId, status: { $ne: 'CLOSED' } },
    {
      $push: { messages: { senderId: user._id, senderRole: user.role, content: content.trim(), at: now } },
      $set: { lastMessageAt: now },
    },
    { new: true },
  );
  if (!updated) throw new AppError('TICKET_CLOSED');
  await tellOtherSide(user, updated, 'SUPPORT_REPLIED');
  return toTicket(updated);
}

// #106 POST /support-tickets/:id/accept — "Nhận xử lý": NEW → IN_PROGRESS
async function accept(user, ticketId) {
  if (user.role !== 'MONITOR') throw new AppError('FORBIDDEN');
  const ticket = await findTicket(ticketId);

  // Một lệnh có điều kiện: hai NV bấm cùng lúc thì chỉ người đầu tiên còn thấy status = NEW
  const updated = await SupportTicket.findOneAndUpdate(
    { _id: ticket._id, status: 'NEW' },
    { $set: { status: 'IN_PROGRESS', handledBy: user._id } },
    { new: true },
  );
  if (updated) {
    socket.emitTicketUpdated(updated, true);
    return toTicket(updated);
  }

  // Không đổi được → đọc lại để biết vì sao
  const current = await findTicket(ticketId);
  if (current.handledBy && !current.handledBy.equals(user._id)) throw new AppError('TICKET_TAKEN');
  if (current.status === 'CLOSED') throw new AppError('TICKET_CLOSED');
  return toTicket(current); // chính mình đã nhận rồi (bấm hai lần)
}

// #107 POST /support-tickets/:id/close — người thân chủ yêu cầu hoặc NV đã nhận
async function close(user, ticketId) {
  await findForReply(user, ticketId);
  const updated = await SupportTicket.findOneAndUpdate(
    { _id: ticketId, status: { $ne: 'CLOSED' } },
    { $set: { status: 'CLOSED', closedAt: new Date(), closedBy: user._id } },
    { new: true },
  );
  if (!updated) throw new AppError('TICKET_CLOSED');
  await tellOtherSide(user, updated, 'SUPPORT_CLOSED');
  return toTicket(updated);
}

module.exports = { create, list, get, addMessage, accept, close };
