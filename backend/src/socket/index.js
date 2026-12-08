// Socket.IO cho CMS (LLD §2.5, api-spec §4). Sự kiện chỉ báo "có thay đổi" — CMS gọi REST lấy chi tiết.
// Phòng: 'user:<id>' (mỗi tài khoản), 'monitors' (mọi NV theo dõi đang mở CMS — nhận sự cố NCT chưa phân công).
const { Server } = require('socket.io');
const authService = require('../services/auth.service');

let cms = null; // namespace /cms; null khi chưa init (Jest) → các hàm emit không làm gì

function init(httpServer) {
  const io = new Server(httpServer, { cors: { origin: true } });
  cms = io.of('/cms');

  // Kiểm token giống API: CMS gửi { auth: { token } } lúc kết nối
  cms.use(async (socket, next) => {
    try {
      const fakeReq = { headers: { authorization: 'Bearer ' + socket.handshake.auth.token }, method: 'GET', originalUrl: '/socket' };
      const { user } = await authService.checkLogin(fakeReq);
      if (!['MONITOR', 'ADMIN'].includes(user.role)) throw new Error('FORBIDDEN');
      socket.data.user = user;
      next();
    } catch {
      next(new Error('AUTH_TOKEN_INVALID'));
    }
  });

  cms.on('connection', (socket) => {
    const user = socket.data.user;
    socket.join('user:' + user.id);
    if (user.role === 'MONITOR') socket.join('monitors');
  });
}

// Phòng nhận tin của một sự cố / NCT: người xử lý, chưa có thì mọi NV theo dõi
function roomOf(userId) {
  return userId ? 'user:' + userId : 'monitors';
}

// Sự cố mới hoặc phát hiện mới gộp vào → âm báo ở CMS người xử lý (FR-43)
function emitIncidentNew(incident) {
  if (cms) cms.to(roomOf(incident.handledBy)).emit('incident.new', { incidentId: incident.id, elderId: incident.elderId.toString() });
}

// Sự cố đổi trạng thái. oldHandledBy: người xử lý cũ khi đổi phân công (cũng phải tải lại)
function emitIncidentUpdated(incident, oldHandledBy) {
  if (!cms) return;
  const payload = { incidentId: incident.id, elderId: incident.elderId.toString() };
  const rooms = [roomOf(incident.handledBy)];
  if (oldHandledBy !== undefined) rooms.push(roomOf(oldHandledBy));
  cms.to(rooms).emit('incident.updated', payload);
}

// Dòng NCT ở C04 đổi (trạng thái camera, phân công…). oldAssignedTo: người được giao cũ khi đổi phân công
function emitElderUpdated(elder, oldAssignedTo) {
  if (!cms) return;
  const rooms = [roomOf(elder.assignedTo)];
  if (oldAssignedTo !== undefined) rooms.push(roomOf(oldAssignedTo));
  cms.to(rooms).emit('elder.updated', { elderId: elder.id });
}

module.exports = { init, emitIncidentNew, emitIncidentUpdated, emitElderUpdated };
