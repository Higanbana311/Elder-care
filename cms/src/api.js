// Gọi backend. Mọi trang dùng hàm callApi() ở file này.
// Backend trả { data } khi thành công, { error: { code, message, details } } khi lỗi (api-spec §1.3).

import { closeSocket } from './socket.js'

// ----- Phiên đăng nhập: lưu trong localStorage của trình duyệt -----
export function saveSession(token, me) {
  localStorage.setItem('token', token)
  if (me) localStorage.setItem('me', JSON.stringify(me))
}

export function getMe() {
  const me = localStorage.getItem('me')
  return me ? JSON.parse(me) : null
}

export function clearSession() {
  localStorage.removeItem('token')
  localStorage.removeItem('me')
  closeSocket()
}

// ----- Lỗi trả về từ backend -----
export class ApiError extends Error {
  constructor(code, message, details) {
    super(message)
    this.code = code // vd: AUTH_INVALID
    this.details = details // VALIDATION_ERROR: [{ field, message }]
  }

  // Đổi thành dạng form.setFields() của Ant Design để hiện lỗi dưới từng ô
  formErrors() {
    if (!Array.isArray(this.details)) return []
    return this.details.map((d) => ({ name: d.field, errors: [d.message] }))
  }
}

// method: 'GET', 'POST', 'PUT'... Trả về phần "data" (null nếu 204).
// token: mặc định lấy token đã lưu; trang TOTP truyền mã tạm (tempToken) vào đây.
export async function callApi(method, path, body, token = localStorage.getItem('token')) {
  const headers = { 'Content-Type': 'application/json' }
  if (token) headers.Authorization = 'Bearer ' + token

  let res
  try {
    res = await fetch('/api/v1' + path, {
      method,
      headers,
      body: body ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError('NETWORK', 'Không có kết nối mạng. Vui lòng thử lại.')
  }

  if (res.status === 204) return null
  const json = await res.json().catch(() => null)
  if (res.ok) return json.data

  const err = json?.error
  if (!err) throw new ApiError('NETWORK', 'Không có kết nối mạng. Vui lòng thử lại.')

  // Lỗi chung (FSD §2.2)
  if (err.code === 'AUTH_TOKEN_INVALID') {
    // Phiên hết hạn / bị thu hồi → về trang đăng nhập C01
    clearSession()
    window.location.href = '/login'
  }
  if (err.code === 'PASSWORD_CHANGE_REQUIRED') {
    // Mật khẩu tạm → phải đổi mật khẩu ở C03 trước
    window.location.href = '/account'
  }
  throw new ApiError(err.code, err.message, err.details)
}
