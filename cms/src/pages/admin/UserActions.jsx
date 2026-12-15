// Nút Khóa / Mở khóa / Đặt lại mật khẩu dùng chung cho C09 (người thân) và C10 (nhân viên).
// API: #62 POST /admin/users/:id/lock · #63 /unlock · #64 /reset-password. Mật khẩu tạm chỉ hiện 1 lần (QT-13).
import { Alert, App, Button, Input, Modal, Space, Tag, Typography } from 'antd'
import { useState } from 'react'
import { callApi } from '../../api.js'

export const statusTag = (s) => (s === 'ACTIVE' ? <Tag color="green">Hoạt động</Tag> : <Tag color="red">Đã khóa</Tag>)

// Hộp hiện mật khẩu tạm + nút sao chép (sau #60 tạo nhân viên và #64 đặt lại)
export function showTempPassword(modal, password) {
  modal.success({
    title: 'Mật khẩu tạm',
    content: (
      <>
        <Typography.Paragraph copyable={{ text: password }} style={{ fontSize: 20, fontFamily: 'monospace' }}>
          {password}
        </Typography.Paragraph>
        <Typography.Text type="secondary">Chỉ hiện một lần. Người dùng phải đổi mật khẩu ở lần đăng nhập đầu.</Typography.Text>
      </>
    ),
  })
}

export default function UserActions({ user, onChanged }) {
  const [lockOpen, setLockOpen] = useState(false)
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const { message, modal } = App.useApp()

  async function run(path, body, done) {
    setBusy(true)
    try {
      const data = await callApi('POST', `/admin/users/${user.id}/${path}`, body)
      done(data)
      onChanged()
    } catch (e) {
      message.error(e.details?.[0]?.message || e.message)
    }
    setBusy(false)
  }

  function lock() {
    run('lock', { reason }, () => {
      message.success('Đã khóa tài khoản')
      setLockOpen(false)
      setReason('')
    })
  }

  function resetPassword() {
    modal.confirm({
      title: `Đặt lại mật khẩu cho ${user.fullName}?`,
      content: 'Mọi phiên đăng nhập hiện tại sẽ bị đăng xuất.',
      okText: 'Đặt lại',
      cancelText: 'Hủy',
      onOk: () => run('reset-password', undefined, (data) => showTempPassword(modal, data.tempPassword)),
    })
  }

  return (
    <Space wrap onClick={(e) => e.stopPropagation()}>
      {user.status === 'ACTIVE' ? (
        <Button size="small" color="danger" variant="solid" onClick={() => setLockOpen(true)}>
          Khóa
        </Button>
      ) : (
        <Button size="small" color="green" variant="solid" loading={busy} onClick={() => run('unlock', undefined, () => message.success('Đã mở khóa'))}>
          Mở khóa
        </Button>
      )}
      <Button size="small" color="orange" variant="solid" onClick={resetPassword}>
        Đặt lại mật khẩu
      </Button>

      <Modal
        title={`Khóa tài khoản ${user.fullName}`}
        open={lockOpen}
        okText="Khóa"
        cancelText="Hủy"
        okButtonProps={{ danger: true, disabled: !reason.trim(), loading: busy }}
        onOk={lock}
        onCancel={() => setLockOpen(false)}
      >
        {user.assignedCount > 0 && (
          <Alert
            type="warning"
            showIcon
            style={{ marginBottom: 12 }}
            message={`Nhân viên đang phụ trách ${user.assignedCount} người cao tuổi. Sau khi khóa, hãy phân công lại ở mục Phân công.`}
          />
        )}
        <Input.TextArea
          placeholder="Lý do khóa (bắt buộc)"
          maxLength={200}
          showCount
          value={reason}
          onChange={(e) => setReason(e.target.value)}
        />
      </Modal>
    </Space>
  )
}
