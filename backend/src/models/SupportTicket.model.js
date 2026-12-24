// Collection support_tickets — yêu cầu hỗ trợ của người thân (F30, F31, F32, C20).
// Trạng thái: NEW (vừa tạo, chưa ai nhận) → IN_PROGRESS (một NV theo dõi đã nhận) → CLOSED (đã đóng).
// Người thân có thể đóng ngay từ NEW. Tin nhắn nằm luôn trong mảng messages, tin đầu là nội dung lúc tạo.
const mongoose = require('mongoose');
const { TICKET_CATEGORIES, TICKET_STATUS, ROLES } = require('../utils/enums');

const { ObjectId } = mongoose.Schema.Types;

const messageSchema = new mongoose.Schema(
  {
    senderId: { type: ObjectId, ref: 'User', required: true },
    senderRole: { type: String, enum: ROLES, required: true }, // FAMILY hoặc MONITOR
    content: { type: String, required: true }, // 1–1000 ký tự
    at: { type: Date, required: true },
  },
  { _id: false },
);

const supportTicketSchema = new mongoose.Schema(
  {
    familyId: { type: ObjectId, ref: 'User', required: true }, // người thân tạo yêu cầu
    elderId: { type: ObjectId, ref: 'Elder' }, // người già liên quan, không bắt buộc
    category: { type: String, enum: TICKET_CATEGORIES, required: true },
    title: { type: String, required: true }, // 5–100 ký tự
    status: { type: String, enum: TICKET_STATUS, default: 'NEW', required: true },
    handledBy: { type: ObjectId, ref: 'User' }, // NV theo dõi đã nhận; trống = chưa ai nhận
    messages: { type: [messageSchema], required: true },
    lastMessageAt: { type: Date, required: true }, // để xếp yêu cầu vừa có tin lên đầu
    closedAt: { type: Date },
    closedBy: { type: ObjectId, ref: 'User' },
  },
  { timestamps: true, collection: 'support_tickets' },
);

supportTicketSchema.index({ familyId: 1, lastMessageAt: -1 }); // danh sách của người thân (F30)
supportTicketSchema.index({ status: 1, handledBy: 1, lastMessageAt: -1 }); // danh sách của NV theo dõi (C20)

module.exports = mongoose.model('SupportTicket', supportTicketSchema);
