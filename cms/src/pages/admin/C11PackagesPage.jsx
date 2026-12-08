// SCR-C11 — Gói dịch vụ (FR-62) — Admin
// API: #66 GET /admin/packages · #67 POST /admin/packages · #68 PUT /admin/packages/:id
// Không xóa gói (có thể đã có người mua) — chỉ ngừng bán. Loại gói khóa khi sửa. Đổi giá không ảnh hưởng đơn cũ.
import { App, Button, Form, Input, InputNumber, Modal, Select, Switch, Table, Tag, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { callApi } from '../../api.js'
import { TIER_LABELS } from '../../labels.js'

const money = (v) => v.toLocaleString('vi-VN') + ' đ'

export default function C11PackagesPage() {
  const [items, setItems] = useState(null) // null = đang tải
  const [editing, setEditing] = useState(null) // null | 'new' | Package
  const [saving, setSaving] = useState(false)
  const [form] = Form.useForm()
  const { message } = App.useApp()

  const load = useCallback(() => {
    callApi('GET', '/admin/packages')
      .then(setItems)
      .catch((e) => message.error(e.message))
  }, [message])

  useEffect(() => {
    load()
  }, [load])

  function open(pkg) {
    form.resetFields()
    form.setFieldsValue(pkg === 'new' ? { active: true } : pkg)
    setEditing(pkg)
  }

  async function save(values) {
    setSaving(true)
    try {
      if (editing === 'new') await callApi('POST', '/admin/packages', values)
      else await callApi('PUT', `/admin/packages/${editing.id}`, values)
      message.success('Đã lưu')
      setEditing(null)
      load()
    } catch (e) {
      if (e.details) form.setFields(e.formErrors())
      else message.error(e.message)
    }
    setSaving(false)
  }

  const columns = [
    { title: 'Tên gói', dataIndex: 'name' },
    { title: 'Loại', dataIndex: 'tier', render: (t) => <Tag color={t === 'ADVANCED' ? 'purple' : 'cyan'}>{TIER_LABELS[t]}</Tag> },
    { title: 'Thời hạn', dataIndex: 'durationDays', render: (d) => `${d} ngày` },
    { title: 'Giá', dataIndex: 'price', render: money },
    { title: 'Đang dùng', dataIndex: 'activeCount', render: (n) => `${n} NCT` },
    { title: 'Trạng thái', dataIndex: 'active', render: (a) => (a ? <Tag color="green">Đang bán</Tag> : <Tag>Ngừng bán</Tag>) },
    {
      title: '',
      width: 80,
      render: (_, p) => (
        <Button size="small" onClick={() => open(p)}>
          Sửa
        </Button>
      ),
    },
  ]

  return (
    <>
      <Typography.Title level={3}>Gói dịch vụ</Typography.Title>
      <Button type="primary" style={{ marginBottom: 16 }} onClick={() => open('new')}>
        Thêm gói
      </Button>
      <Table rowKey="id" loading={items === null} columns={columns} dataSource={items ?? []} pagination={false} />

      <Modal
        title={editing === 'new' ? 'Thêm gói' : 'Sửa gói'}
        open={!!editing}
        okText="Lưu"
        cancelText="Hủy"
        okButtonProps={{ loading: saving }}
        onOk={() => form.submit()}
        onCancel={() => setEditing(null)}
        forceRender
      >
        <Form form={form} layout="vertical" onFinish={save}>
          <Form.Item name="name" label="Tên gói" rules={[{ required: true, min: 2, max: 50, message: 'Tên gói từ 2–50 ký tự' }]}>
            <Input />
          </Form.Item>
          <Form.Item name="tier" label="Loại gói" rules={[{ required: true, message: 'Vui lòng chọn loại gói' }]}>
            <Select disabled={editing !== 'new'} options={Object.entries(TIER_LABELS).map(([value, label]) => ({ value, label }))} />
          </Form.Item>
          <Form.Item name="durationDays" label="Thời hạn (ngày)" rules={[{ required: true, message: 'Vui lòng nhập thời hạn' }]}>
            <InputNumber min={1} max={365} precision={0} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="price" label="Giá (đ)" rules={[{ required: true, message: 'Vui lòng nhập giá' }]}>
            <InputNumber
              min={1000}
              max={100000000}
              step={1000}
              precision={0}
              style={{ width: '100%' }}
              formatter={(v) => `${v}`.replace(/\B(?=(\d{3})+(?!\d))/g, '.')}
              parser={(v) => v.replace(/\./g, '')}
            />
          </Form.Item>
          <Form.Item name="description" label="Mô tả">
            <Input.TextArea rows={3} maxLength={1000} />
          </Form.Item>
          <Form.Item name="active" label="Đang bán" valuePropName="checked">
            <Switch />
          </Form.Item>
        </Form>
      </Modal>
    </>
  )
}
