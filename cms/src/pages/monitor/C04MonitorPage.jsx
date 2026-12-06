// SCR-C04 — Bảng theo dõi NCT (FR-40, FR-33) — NV theo dõi
// TODO(FR-40): bảng NCT + realtime Socket.IO. Hiện chỉ là trang trống.
import { Empty, Typography } from 'antd'

export default function C04MonitorPage() {
  return (
    <>
      <Typography.Title level={3}>Bảng theo dõi</Typography.Title>
      <Empty description="Không có dữ liệu" />
    </>
  )
}
