// SCR-C10 — Nhân viên (FR-61) — Admin
// API: #59 GET /admin/users?role=MONITOR,RESPONDER,ADMIN · #60 POST /admin/users · #61 PUT /admin/users/:id · #62–#64 (UserActions)
// Cột thêm: số NCT được giao (NV theo dõi), Rảnh / Đang làm nhiệm vụ / Chưa sẵn sàng (NV hiện trường). Tạo xong → hộp mật khẩu tạm (QT-13).
import { App, Button, Form, Input, Modal, Select, Space, Table, Tag, Tooltip, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { PAGE_SIZE, callApi } from '../../api.js'
import UserActions, { showTempPassword, statusTag } from './UserActions.jsx'

// NV hiện trường: Rảnh (bật trong app, điều được) · Đang làm nhiệm vụ · Chưa sẵn sàng (mới tạo / chưa bật Rảnh / đã đăng xuất).
// Mới tạo luôn "Chưa sẵn sàng" cho tới khi người đó đăng nhập app và bật Rảnh — để trung tâm không điều người chưa sẵn sàng.
function responderTag(u) {
  if (u.availability === 'AVAILABLE') return <Tag color="green">Rảnh</Tag>
  if (u.onMission) return <Tag color="orange">Đang làm nhiệm vụ</Tag>
  return (
    <Tooltip title="Chưa bật Rảnh trong app (mới tạo hoặc đã đăng xuất) — chưa điều đi cứu hộ được">
      <Tag>Chưa sẵn sàng</Tag>
    </Tooltip>
  )
}

const ROLE_LABELS = { MONITOR: 'Nhân viên theo dõi', RESPONDER: 'Nhân viên hiện trường', ADMIN: 'Quản trị viên' }

export default function C10StaffPage() {
  const [role, setRole] = useState(null)
  const [page, setPage] = useState(1)
  const [data, setData] = useState(null) // null = đang tải
  const [editing, setEditing] = useState(null) // null | 'new' | AdminUser (sửa họ tên)
  const [saving, setSaving] = useState(false)
  const [form] = Form.useForm()
  const { message, modal } = App.useApp()

  const load = useCallback(() => {
    callApi('GET', `/admin/users?role=${role ?? 'MONITOR,RESPONDER,ADMIN'}&page=${page}&size=${PAGE_SIZE}`)
      .then(setData)
      .catch((e) => message.error(e.message))
  }, [role, page, message])

  useEffect(() => {
    load()
  }, [load])

  function open(target) {
    form.resetFields()
    if (target !== 'new') form.setFieldsValue({ fullName: target.fullName })
    setEditing(target)
  }

  async function save(values) {
    setSaving(true)
    try {
      if (editing === 'new') {
        const data = await callApi('POST', '/admin/users', values)
        showTempPassword(modal, data.tempPassword)
      } else {
        await callApi('PUT', `/admin/users/${editing.id}`, { fullName: values.fullName })
        message.success('Đã lưu')
      }
      setEditing(null)
      load()
    } catch (e) {
      if (e.code === 'AUTH_PHONE_EXISTS') form.setFields([{ name: 'phone', errors: [e.message] }])
      else if (e.details) form.setFields(e.formErrors())
      else message.error(e.message)
    }
    setSaving(false)
  }

  const columns = [
    { title: 'Họ tên', dataIndex: 'fullName' },
    { title: 'SĐT', dataIndex: 'phone' },
    { title: 'Vai trò', dataIndex: 'role', render: (r) => ROLE_LABELS[r] },
    { title: 'Trạng thái', dataIndex: 'status', render: statusTag },
    {
      title: 'Phụ trách',
      render: (_, u) =>
        u.role === 'MONITOR' ? (
          `${u.assignedCount} NCT`
        ) : u.role === 'RESPONDER' ? (
          responderTag(u)
        ) : (
          '—'
        ),
    },
    {
      title: '',
      render: (_, u) => (
        <Space wrap>
          <Button size="small" type="primary" onClick={() => open(u)}>
            Sửa
          </Button>
          <UserActions user={u} onChanged={load} />
        </Space>
      ),
    },
  ]

  return (
    <>
      <Typography.Title level={3}>Nhân viên</Typography.Title>
      <Space style={{ marginBottom: 16 }}>
        <Select
          allowClear
          placeholder="Vai trò"
          style={{ width: 220 }}
          options={Object.entries(ROLE_LABELS).map(([value, label]) => ({ value, label }))}
          onChange={(v) => {
            setRole(v ?? null)
            setPage(1)
          }}
        />
        <Button type="primary" onClick={() => open('new')}>
          Thêm nhân viên
        </Button>
      </Space>
      <Table
        rowKey="id"
        loading={data === null}
        columns={columns}
        dataSource={data?.items ?? []}
        scroll={{ x: 'max-content' }}
        pagination={{ current: page, pageSize: PAGE_SIZE, total: data?.total ?? 0, onChange: setPage, showSizeChanger: false }}
      />

      <Modal
        title={editing === 'new' ? 'Thêm nhân viên' : 'Sửa họ tên'}
        open={!!editing}
        okText="Lưu"
        cancelText="Hủy"
        okButtonProps={{ loading: saving }}
        onOk={() => form.submit()}
        onCancel={() => setEditing(null)}
        forceRender
      >
        <Form form={form} layout="vertical" onFinish={save}>
          {editing === 'new' && (
            <Form.Item name="role" label="Vai trò" rules={[{ required: true, message: 'Vui lòng chọn vai trò' }]}>
              <Select options={Object.entries(ROLE_LABELS).map(([value, label]) => ({ value, label }))} />
            </Form.Item>
          )}
          <Form.Item name="fullName" label="Họ tên" rules={[{ required: true, message: 'Vui lòng nhập họ tên' }]}>
            <Input maxLength={100} />
          </Form.Item>
          {editing === 'new' && (
            <Form.Item name="phone" label="Số điện thoại" rules={[{ required: true, message: 'Vui lòng nhập số điện thoại' }]}>
              <Input />
            </Form.Item>
          )}
        </Form>
      </Modal>
    </>
  )
}
