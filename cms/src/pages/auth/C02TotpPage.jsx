// SCR-C02 — Xác thực TOTP (FR-03) — chỉ Admin, mở từ C01 kèm mã tạm (tempToken).
// API #3 POST /auth/totp/setup (lần đầu: lấy mã QR) · #4 POST /auth/totp/verify (kiểm mã 6 số)
import { Button, Card, Input, Typography } from 'antd'
import { useEffect, useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router'
import { callApi, saveSession } from '../../api.js'

export default function C02TotpPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const tempToken = location.state?.tempToken
  const totpSetup = location.state?.totpSetup // true = Admin chưa bật TOTP → hiện mã QR

  const [qr, setQr] = useState(null) // { qrDataUrl, secret }
  const [code, setCode] = useState('')
  const [errorText, setErrorText] = useState(null)
  const [loading, setLoading] = useState(false)
  const [limited, setLimited] = useState(false)

  // Lần đầu: lấy mã QR để quét bằng Google Authenticator / Microsoft Authenticator
  useEffect(() => {
    if (!tempToken || !totpSetup) return
    callApi('POST', '/auth/totp/setup', null, tempToken)
      .then(setQr)
      .catch((e) => setErrorText(e.message))
  }, [tempToken, totpSetup])

  // LUỒNG TOTP:
  // Bước 1: Admin nhập đủ 6 số → tự gửi       → backend/src/routes/auth.routes.js  POST /totp/verify
  // Bước 2: đúng → nhận token thật → lưu → C09 (/admin/users)
  // Lỗi:   AUTH_TOTP_INVALID → báo lỗi, xóa ô để nhập lại; mã tạm hết hạn → api.js tự về C01
  async function verify(sixDigits) {
    setLoading(true)
    setErrorText(null)
    try {
      const data = await callApi('POST', '/auth/totp/verify', { code: sixDigits }, tempToken)
      saveSession(data.token, data.me)
      navigate('/')
    } catch (e) {
      setErrorText(e.message)
      setCode('')
      if (e.code === 'RATE_LIMITED') {
        setLimited(true) // khóa ô nhập 30 giây (FSD §2.2)
        setTimeout(() => setLimited(false), 30000)
      }
    }
    setLoading(false)
  }

  // Mở thẳng /totp (không qua C01) → về C01
  if (!tempToken) return <Navigate to="/login" replace />

  return (
    <div style={{ display: 'flex', justifyContent: 'center', paddingTop: 80 }}>
      <Card style={{ width: 440 }}>
        <Typography.Title level={3}>Xác thực hai bước</Typography.Title>

        {totpSetup && (
          <>
            <ol>
              <li>Cài Google Authenticator hoặc Microsoft Authenticator trên điện thoại.</li>
              <li>Quét mã QR dưới đây (hoặc nhập chuỗi bí mật).</li>
              <li>Nhập mã 6 số ứng dụng hiện ra.</li>
            </ol>
            {qr && (
              <div style={{ textAlign: 'center', marginBottom: 16 }}>
                <img src={qr.qrDataUrl} alt="Mã QR TOTP" width={200} height={200} />
                <Typography.Paragraph copyable code>
                  {qr.secret}
                </Typography.Paragraph>
              </div>
            )}
          </>
        )}

        <Typography.Paragraph>Nhập mã 6 số trong ứng dụng xác thực:</Typography.Paragraph>
        <Input.OTP
          length={6}
          value={code}
          disabled={loading || limited}
          onChange={(value) => {
            setCode(value)
            if (value.length === 6) verify(value) // đủ 6 số thì tự gửi
          }}
        />
        {errorText && (
          <Typography.Paragraph type="danger" style={{ marginTop: 12 }}>
            {errorText}
          </Typography.Paragraph>
        )}
        <Button type="link" onClick={() => navigate('/login')} style={{ paddingLeft: 0, marginTop: 8 }}>
          Quay lại đăng nhập
        </Button>
      </Card>
    </div>
  )
}
