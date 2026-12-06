// SCR-C09 — Người dùng (FR-60) — Admin
// TODO(FR-60): bảng người dùng, khóa / mở khóa, đặt lại mật khẩu. Hiện chỉ là trang trống.
import { Empty, Typography } from 'antd'

export default function C09UsersPage() {
  return (
    <>
      <Typography.Title level={3}>Người dùng</Typography.Title>
      <Empty description="Không có dữ liệu" />
    </>
  )
}
