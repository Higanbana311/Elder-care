// Bản đồ trang của CMS (FSD §3) và khung trang có menu trái (FSD §3.2).
import { Badge, Layout, Menu } from 'antd'
import { useCallback, useEffect, useRef, useState } from 'react'
import { BrowserRouter, Navigate, Outlet, Route, Routes, useLocation, useNavigate } from 'react-router'
import { callApi, getMe } from './api.js'
import { useSocketEvent } from './socket.js'
import C09UsersPage from './pages/admin/C09UsersPage.jsx'
import C10StaffPage from './pages/admin/C10StaffPage.jsx'
import C11PackagesPage from './pages/admin/C11PackagesPage.jsx'
import C12DevicesPage from './pages/admin/C12DevicesPage.jsx'
import WearableAlert from './pages/admin/WearableAlert.jsx'
import C14StatsPage from './pages/admin/C14StatsPage.jsx'
import C13AssignPage from './pages/admin/C13AssignPage.jsx'
import C16PasswordRequestsPage from './pages/admin/C16PasswordRequestsPage.jsx'
import C17PaymentsPage from './pages/admin/C17PaymentsPage.jsx'
import C18VouchersPage from './pages/admin/C18VouchersPage.jsx'
import C19ReviewsPage from './pages/admin/C19ReviewsPage.jsx'
import C01LoginPage from './pages/auth/C01LoginPage.jsx'
import C03AccountPage from './pages/auth/C03AccountPage.jsx'
import C04MonitorPage from './pages/monitor/C04MonitorPage.jsx'
import C05ElderPage from './pages/monitor/C05ElderPage.jsx'
import C06AlertsPage from './pages/monitor/C06AlertsPage.jsx'
import C07IncidentPage from './pages/monitor/C07IncidentPage.jsx'
import C08HistoryPage from './pages/monitor/C08HistoryPage.jsx'
import C21MedicationsPage from './pages/monitor/C21MedicationsPage.jsx'
import C20SupportPage from './pages/monitor/C20SupportPage.jsx'
import IncidentAlert from './pages/monitor/IncidentAlert.jsx'
import WearableChecksPage from './pages/monitor/WearableChecksPage.jsx'
import WearableReportAlert from './pages/monitor/WearableReportAlert.jsx'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Chưa đăng nhập */}
        <Route path="/login" element={<C01LoginPage />} />

        {/* Đã đăng nhập: có menu trái */}
        <Route element={<MainLayout />}>
          <Route path="/" element={<HomeRedirect />} />
          <Route path="/monitor" element={<C04MonitorPage />} />
          <Route path="/monitor/elders/:id" element={<C05ElderPage />} />
          <Route path="/alerts" element={<C06AlertsPage />} />
          <Route path="/monitor/devices" element={<WearableChecksPage />} />
          <Route path="/monitor/medications" element={<C21MedicationsPage />} />
          <Route path="/incidents/:id" element={<C07IncidentPage />} />
          <Route path="/history" element={<C08HistoryPage />} />
          <Route path="/support" element={<C20SupportPage />} />
          <Route path="/admin/users" element={<C09UsersPage />} />
          <Route path="/admin/staff" element={<C10StaffPage />} />
          <Route path="/admin/packages" element={<C11PackagesPage />} />
          <Route path="/admin/devices" element={<C12DevicesPage />} />
          <Route path="/admin/assign" element={<C13AssignPage />} />
          <Route path="/admin/stats" element={<C14StatsPage />} />
          <Route path="/admin/password-requests" element={<C16PasswordRequestsPage />} />
          <Route path="/admin/payments" element={<C17PaymentsPage />} />
          <Route path="/admin/vouchers" element={<C18VouchersPage />} />
          <Route path="/admin/reviews" element={<C19ReviewsPage />} />
          <Route path="/account" element={<C03AccountPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}

// Trang chủ theo vai trò: NV theo dõi → C04, Admin → C09
function HomeRedirect() {
  const me = getMe()
  return <Navigate to={me.role === 'ADMIN' ? '/admin/users' : '/monitor'} replace />
}

// Menu trái theo vai trò
const MENU = {
  MONITOR: [
    { key: '/monitor', label: 'Bảng theo dõi' },
    { key: '/alerts', label: 'Cảnh báo đang mở' },
    { key: '/monitor/devices', label: 'Thiết bị cần xử lý' },
    { key: '/history', label: 'Lịch sử sự cố' },
    { key: '/monitor/medications', label: 'Uống thuốc' },
    { key: '/support', label: 'Yêu cầu hỗ trợ' },
    { key: '/account', label: 'Tài khoản' },
  ],
  ADMIN: [
    { key: '/admin/users', label: 'Người dùng' },
    { key: '/admin/staff', label: 'Nhân viên' },
    { key: '/admin/packages', label: 'Gói dịch vụ' },
    { key: '/admin/devices', label: 'Thiết bị' },
    { key: '/admin/assign', label: 'Phân công' },
    { key: '/admin/stats', label: 'Báo cáo thống kê' },
    { key: '/admin/password-requests', label: 'Cấp lại mật khẩu' }, // Phần 1 — C16
    { key: '/admin/payments', label: 'Giao dịch' },
    { key: '/admin/vouchers', label: 'Mã giảm giá' },
    { key: '/admin/reviews', label: 'Đánh giá' },
    { key: '/account', label: 'Tài khoản' },
  ],
}

// Số đếm đỏ trên menu (FSD §3.2): NV theo dõi — sự cố đang mở (C06) · Admin — NCT chưa phân công (C13)
// + NCT không đeo vòng quá 12 giờ (Thiết bị). field = trường số đếm trong kết quả API; count(data) = tự đếm.
// NV theo dõi — Thiết bị cần xử lý: vòng Admin đã báo mà mình chưa điều người (OPEN / ACCEPTED).
const COUNTED = {
  MONITOR: [
    { key: '/alerts', path: '/incidents?status=open&size=1', field: 'total' },
    { key: '/monitor/devices', path: '/wearable-checks', count: (list) => list.filter((w) => w.report && w.report.status !== 'DISPATCHED').length },
    { key: '/support', path: '/support-tickets?status=NEW&size=1', field: 'total' },
  ],
  ADMIN: [
    { key: '/admin/assign', path: '/admin/elders?assigned=false&size=1', field: 'total' },
    { key: '/admin/devices', path: '/admin/not-worn', field: 'badge' }, // tháo quá 12 giờ + lâu không hoạt động → số đỏ ở "Thiết bị"
    { key: '/admin/devices', path: '/admin/cameras?approval=PENDING&size=1', count: (d) => d.counts.PENDING }, // + camera chờ duyệt
    { key: '/admin/password-requests', path: '/admin/password-requests?status=PENDING&size=1', field: 'total' }, // Phần 1 — C16: yêu cầu chờ
  ],
}

// Đếm lại khi đổi trang (vừa nhận / giao xong) và mỗi 30 giây (như C06) → { [key menu]: số }. Nhiều mục cùng key thì cộng dồn.
// Gom lượt: nhiều yêu cầu đếm dồn tới (loạt sự kiện socket, đổi trang liên tục…) chỉ thành 1 lượt gọi, cách lượt trước
// ít nhất MENU_MIN_GAP_MS và không chồng lượt đang chạy — tránh vượt giới hạn 300 lần gọi / phút / IP của backend.
const MENU_MIN_GAP_MS = 2000
function useMenuCount(role, pathname) {
  const [count, setCount] = useState({})
  const busy = useRef(false) // đang có lượt gọi
  const lastAt = useRef(0) // lúc lượt trước xong
  const timer = useRef(null) // lượt đã hẹn (chỉ một)

  const run = useCallback(() => {
    timer.current = null
    if (busy.current) {
      timer.current = setTimeout(run, MENU_MIN_GAP_MS) // lượt trước chưa xong → hẹn lại
      return
    }
    busy.current = true
    const list = COUNTED[role] ?? []
    Promise.all(list.map((c) => callApi('GET', c.path).then((d) => (c.count ? c.count(d) : d[c.field])).catch(() => 0)))
      .then((nums) => {
        const next = {}
        list.forEach((c, i) => (next[c.key] = (next[c.key] ?? 0) + (nums[i] || 0)))
        setCount(next)
      })
      .finally(() => {
        busy.current = false
        lastAt.current = Date.now()
      })
  }, [role])

  // Xin đếm lại: đã có lượt hẹn thì thôi; chưa đủ khoảng cách thì hẹn tới lúc đủ
  const load = useCallback(() => {
    if (timer.current) return
    timer.current = setTimeout(run, Math.max(0, lastAt.current + MENU_MIN_GAP_MS - Date.now()))
  }, [run])
  // Gỡ trang: huỷ lượt đã hẹn và xoá dấu "đã hẹn" (StrictMode gỡ rồi gắn lại — còn dấu thì không bao giờ đếm lại được)
  useEffect(
    () => () => {
      clearTimeout(timer.current)
      timer.current = null
    },
    [],
  )

  useEffect(load, [load, pathname])
  // Vòng tay đổi / Admin vừa báo → đếm lại ngay (không chờ 30 giây)
  useSocketEvent('wearable.updated', load)
  useSocketEvent('wearable.report', load)
  useSocketEvent('ticket.updated', load) // yêu cầu hỗ trợ vừa tạo / vừa có người nhận
  // Trang vừa đổi dữ liệu mà không đổi đường dẫn (VD giao NCT ở Phân công) → đếm lại ngay
  useEffect(() => {
    window.addEventListener('menu-count-refresh', load)
    return () => window.removeEventListener('menu-count-refresh', load)
  }, [load])
  useEffect(() => {
    const timer = setInterval(load, 30000)
    return () => clearInterval(timer)
  }, [load])
  return count
}

function MainLayout() {
  const me = getMe()
  const location = useLocation()
  const navigate = useNavigate()
  const count = useMenuCount(me?.role, location.pathname)

  // Chưa đăng nhập → C01
  if (!me) return <Navigate to="/login" replace />
  // Mật khẩu tạm: không bắt buộc đổi — vào mọi trang bình thường, trang Tài khoản có lời nhắc nên đổi

  return (
    // role-admin: bảng, nút, thẻ trạng thái có bộ màu riêng của Admin (index.css)
    <Layout style={{ minHeight: '100vh' }} className={me.role === 'ADMIN' ? 'role-admin' : undefined}>
      {/* NV theo dõi: âm báo + thông báo nổi khi có sự cố ở mọi trang (FR-43) */}
      {me.role === 'MONITOR' && <IncidentAlert />}
      {/* NV theo dõi: thông báo nổi khi Admin báo vòng tay cần kiểm tra (không âm báo) */}
      {me.role === 'MONITOR' && <WearableReportAlert />}
      {/* Admin: thông báo nổi khi NCT không đeo vòng quá 12 giờ */}
      {me.role === 'ADMIN' && <WearableAlert />}
      <Layout.Sider theme="light" width={220}>
        <div style={{ padding: 16, fontWeight: 'bold', fontSize: 18 }}>ElderCare</div>
        <Menu
          mode="inline"
          selectedKeys={[location.pathname]}
          items={MENU[me.role].map((item) =>
            count[item.key]
              ? { ...item, label: <span>{item.label} <Badge count={count[item.key]} size="small" /></span> }
              : item,
          )}
          onClick={(item) => navigate(item.key)}
        />
      </Layout.Sider>
      <Layout.Content style={{ padding: 24 }}>
        <Outlet />
      </Layout.Content>
    </Layout>
  )
}
