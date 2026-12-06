// SCR-C03 — Tài khoản (FR-04, FR-05)
// API: #6 GET /me · #7 PUT /me/profile · #8 PUT /me/password · #5 POST /auth/logout
// Tài khoản đang dùng mật khẩu tạm (mustChangePassword, QT-13) → chỉ hiện form đổi mật khẩu.
import { App, Button, Card, Descriptions, Form, Input, Spin, Typography } from 'antd'
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router'
import { callApi, clearSession, saveSession } from '../../api.js'

const ROLE_LABELS = { ADMIN: 'Quản trị viên', MONITOR: 'Nhân viên theo dõi' }

export default function C03AccountPage() {
  const [me, setMe] = useState(null) // null = đang tải
  const [profileForm] = Form.useForm()
  const [passwordForm] = Form.useForm()
  const [savingProfile, setSavingProfile] = useState(false)
  const [savingPassword, setSavingPassword] = useState(false)
  const { message, modal } = App.useApp()
  const navigate = useNavigate()

  // Tải thông tin tài khoản (#6)
  useEffect(() => {
    callApi('GET', '/me')
      .then((data) => {
        setMe(data)
        profileForm.setFieldsValue({ fullName: data.fullName, dob: data.dob })
      })
      .catch((e) => message.error(e.message))
  }, [profileForm, message])

  // Lưu hồ sơ (#7)
  async function saveProfile(values) {
    setSavingProfile(true)
    try {
      const data = await callApi('PUT', '/me/profile', { fullName: values.fullName, dob: values.dob || undefined })
      setMe(data)
      saveSession(localStorage.getItem('token'), data)
      message.success('Đã lưu hồ sơ')
    } catch (e) {
      if (e.code === 'VALIDATION_ERROR') profileForm.setFields(e.formErrors())
      else message.error(e.message)
    }
    setSavingProfile(false)
  }

  // Đổi mật khẩu (#8). Backend trả token mới, các phiên khác hết hiệu lực (QT-14).
  async function changePassword(values) {
    setSavingPassword(true)
    try {
      const data = await callApi('PUT', '/me/password', {
        currentPassword: values.currentPassword,
        newPassword: values.newPassword,
      })
      const wasForced = me.mustChangePassword
      const newMe = { ...me, mustChangePassword: false }
      saveSession(data.token, newMe)
      setMe(newMe)
      passwordForm.resetFields()
      message.success('Đã đổi mật khẩu')
      if (wasForced) navigate('/') // đổi xong mật khẩu tạm → vào trang chủ
    } catch (e) {
      if (e.code === 'VALIDATION_ERROR') passwordForm.setFields(e.formErrors())
      else if (e.code === 'AUTH_WRONG_PASSWORD') passwordForm.setFields([{ name: 'currentPassword', errors: [e.message] }])
      else message.error(e.message)
    }
    setSavingPassword(false)
  }

  // Đăng xuất (#5): hỏi xác nhận → gọi API → xóa phiên → C01
  function logout() {
    modal.confirm({
      title: 'Đăng xuất',
      content: 'Bạn có chắc muốn đăng xuất?',
      okText: 'Đăng xuất',
      cancelText: 'Hủy',
      onOk: async () => {
        try {
          await callApi('POST', '/auth/logout', {})
        } catch {
          // Lỗi mạng vẫn cho đăng xuất trên trình duyệt
        }
        clearSession()
        navigate('/login')
      },
    })
  }

  if (!me) return <Spin />

  const passwordCard = (
    <Card title="Đổi mật khẩu" style={{ maxWidth: 480, marginBottom: 24 }}>
      {me.mustChangePassword && (
        <Typography.Paragraph type="warning">
          Bạn đang dùng mật khẩu tạm. Vui lòng đổi mật khẩu để tiếp tục.
        </Typography.Paragraph>
      )}
      <Form form={passwordForm} layout="vertical" onFinish={changePassword}>
        <Form.Item name="currentPassword" label="Mật khẩu hiện tại" rules={[{ required: true, message: 'Nhập mật khẩu hiện tại' }]}>
          <Input.Password />
        </Form.Item>
        <Form.Item
          name="newPassword"
          label="Mật khẩu mới"
          dependencies={['currentPassword']}
          rules={[
            { required: true, message: 'Nhập mật khẩu mới' },
            ({ getFieldValue }) => ({
              validator: (_, value) =>
                value && value === getFieldValue('currentPassword')
                  ? Promise.reject(new Error('Mật khẩu mới phải khác mật khẩu hiện tại'))
                  : Promise.resolve(),
            }),
          ]}
        >
          <Input.Password />
        </Form.Item>
        <Form.Item
          name="confirm"
          label="Nhập lại mật khẩu mới"
          dependencies={['newPassword']}
          rules={[
            { required: true, message: 'Nhập lại mật khẩu mới' },
            ({ getFieldValue }) => ({
              validator: (_, value) =>
                value === getFieldValue('newPassword')
                  ? Promise.resolve()
                  : Promise.reject(new Error('Mật khẩu nhập lại không khớp')),
            }),
          ]}
        >
          <Input.Password />
        </Form.Item>
        <Button type="primary" htmlType="submit" loading={savingPassword}>
          Đổi mật khẩu
        </Button>
      </Form>
    </Card>
  )

  // Mật khẩu tạm: chỉ có form đổi mật khẩu
  if (me.mustChangePassword) return passwordCard

  return (
    <>
      <Typography.Title level={3}>Tài khoản</Typography.Title>

      <Card title="Hồ sơ cá nhân" style={{ maxWidth: 480, marginBottom: 24 }}>
        <Descriptions column={1} style={{ marginBottom: 16 }}>
          <Descriptions.Item label="Số điện thoại">{me.phone}</Descriptions.Item>
          <Descriptions.Item label="Vai trò">{ROLE_LABELS[me.role] || me.role}</Descriptions.Item>
        </Descriptions>
        <Form form={profileForm} layout="vertical" onFinish={saveProfile}>
          <Form.Item name="fullName" label="Họ tên" rules={[{ required: true, message: 'Nhập họ tên' }]}>
            <Input />
          </Form.Item>
          <Form.Item name="dob" label="Ngày sinh">
            <Input type="date" />
          </Form.Item>
          <Button type="primary" htmlType="submit" loading={savingProfile}>
            Lưu
          </Button>
        </Form>
      </Card>

      {passwordCard}

      <Button danger onClick={logout}>
        Đăng xuất
      </Button>
    </>
  )
}
