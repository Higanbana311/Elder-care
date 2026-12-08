// Kết nối Socket.IO tới backend (namespace /cms — api-spec §4). Sự kiện chỉ báo "có thay đổi", trang tự gọi REST tải lại.
//   incident.new     { incidentId, elderId }  → âm báo + thông báo nổi (FR-43)
//   incident.updated { incidentId, elderId }  → tải lại C06 / C07
//   elder.updated    { elderId }              → tải lại C04
import { useEffect } from 'react'
import { io } from 'socket.io-client'

let socket = null

// Một kết nối dùng chung cho mọi trang; tạo khi cần, tự nối lại khi mất mạng (mặc định của socket.io-client)
function getSocket() {
  const token = localStorage.getItem('token')
  if (!socket && token) socket = io('/cms', { auth: { token } })
  return socket
}

// Đăng xuất → đóng kết nối
export function closeSocket() {
  socket?.disconnect()
  socket = null
}

// Gọi handler mỗi khi có sự kiện. handler nên bọc useCallback để không đăng ký lại liên tục.
export function useSocketEvent(event, handler) {
  useEffect(() => {
    const s = getSocket()
    if (!s) return
    s.on(event, handler)
    return () => s.off(event, handler)
  }, [event, handler])
}
