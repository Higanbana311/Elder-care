// SCR-C01 — Đăng nhập CMS (FR-02, FR-04). API #2 POST /auth/login (channel = CMS)
import { App, Button, Card, Form, Input, Typography } from 'antd'
import { useState } from 'react'
import { useNavigate } from 'react-router'
import { callApi, saveSession } from '../../api.js'

// Hằng số CFG-16: SĐT hỗ trợ (số mẫu bản demo)
const SUPPORT_PHONE = '1900 0000'

export default function C01LoginPage() {
  const [form] = Form.useForm()
  const [loading, setLoading] = useState(false)
  const [errorText, setErrorText] = useState(null) // dòng đỏ dưới nút
  const navigate = useNavigate()
  const { modal, message } = App.useApp()
  const [limited, setLimited] = useState(false) // RATE_LIMITED → khóa nút 30 giây (FSD §2.2)

  // LUỒNG ĐĂNG NHẬP (CMS):
  // Bước 1: gửi SĐT + mật khẩu                   → backend/src/routes/auth.routes.js  POST /login
  // Bước 2a: NV theo dõi → nhận token → lưu → C04 (/monitor)
  // Bước 2b: Admin → nhận mã tạm (tempToken) → sang C02 nhập mã TOTP
  async function login(values) {
    setLoading(true)
    setErrorText(null)
    try {
      const data = await callApi('POST', '/auth/login', { ...values, channel: 'CMS' })
      if (data.totpRequired) {
        navigate('/totp', { state: { tempToken: data.tempToken, totpSetup: data.totpSetup } })
      } else {
        saveSession(data.token, data.me)
        navigate('/')
      }
    } catch (e) {
      if (e.code === 'VALIDATION_ERROR') form.setFields(e.formErrors())
      else if (e.code === 'RATE_LIMITED') {
        message.error(e.message)
        setLimited(true)
        setTimeout(() => setLimited(false), 30000)
      } else setErrorText(e.message) // AUTH_INVALID, AUTH_TEMP_LOCKED, AUTH_LOCKED, FORBIDDEN, mất mạng
    }
    setLoading(false)
  }

  // FR-04: không có tự khôi phục mật khẩu, phải gọi trung tâm
  function showForgotPassword() {
    modal.info({
      title: 'Quên mật khẩu',
      content: (
        <>
          <p>Vui lòng liên hệ trung tâm ElderCare để đặt lại mật khẩu.</p>
          <a href={'tel:' + SUPPORT_PHONE.replaceAll(' ', '')} style={{ fontSize: 24 }}>
            {SUPPORT_PHONE}
          </a>
        </>
      ),
    })
  }

  return (
    <div style={{ display: 'flex', justifyContent: 'center', paddingTop: 100 }}>
      <Card style={{ width: 400 }}>
        <Typography.Title level={3}>ElderCare CMS</Typography.Title>
        <Form form={form} layout="vertical" onFinish={login}>
          <Form.Item name="phone" label="Số điện thoại" rules={[{ required: true, message: 'Nhập số điện thoại' }]}>
            <Input autoFocus />
          </Form.Item>
          <Form.Item name="password" label="Mật khẩu" rules={[{ required: true, message: 'Nhập mật khẩu' }]}>
            <Input.Password />
          </Form.Item>
          <Button type="primary" htmlType="submit" block loading={loading} disabled={limited}>
            Đăng nhập
          </Button>
          {errorText && <Typography.Text type="danger">{errorText}</Typography.Text>}
        </Form>
        <Button type="link" onClick={showForgotPassword} style={{ paddingLeft: 0, marginTop: 8 }}>
          Quên mật khẩu
        </Button>
      </Card>
    </div>
  )
}
