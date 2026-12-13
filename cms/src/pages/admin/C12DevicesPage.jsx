// SCR-C12 — Thiết bị (FR-63, FR-33) — Admin
// Tab Vòng tay: #69 GET /admin/wearables?status=&q= · #70 POST (nhập vòng) · #71 PUT { action } (hỏng / thu hồi / nhập lại kho)
//   · #71b PATCH { model } (sửa model, mã vòng không đổi)
// Tab Camera: #72 GET /admin/cameras?q=&state= — chỉ xem, không có hình (QT-02).
import { App, Button, Form, Input, Modal, Select, Space, Table, Tabs, Tag, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { callApi } from '../../api.js'
import { formatTime } from '../../labels.js'

const WEARABLE_STATUS = { IN_STOCK: ['Trong kho', 'blue'], ASSIGNED: ['Đang dùng', 'green'], BROKEN: ['Hỏng', 'red'] }
const BAND_STATE = { ONLINE: ['Đang kết nối', 'green'], OFFLINE: ['Mất kết nối', 'red'], NEVER: ['Chưa kết nối', 'default'] }
const CAMERA_STATE = { ONLINE: ['Hoạt động', 'green'], OFFLINE: ['Mất kết nối', 'red'], DISABLED: ['Tắt giám sát', 'default'] }
const tag = (map) => (v) => <Tag color={map[v][1]}>{map[v][0]}</Tag>
const options = (map) => Object.entries(map).map(([value, [label]]) => ({ value, label }))

// Bảng có ô tìm + lọc trạng thái + phân trang server; path = API danh sách, filterKey = tên tham số lọc
function useList(path, filterKey) {
  const [query, setQuery] = useState({ q: '', filter: null, page: 1 })
  const [data, setData] = useState(null)
  const { message } = App.useApp()

  const load = useCallback(() => {
    const p = new URLSearchParams({ page: query.page })
    if (query.q) p.set('q', query.q)
    if (query.filter) p.set(filterKey, query.filter)
    callApi('GET', `${path}?${p}`)
      .then(setData)
      .catch((e) => message.error(e.message))
  }, [path, filterKey, query, message])

  useEffect(() => {
    load()
  }, [load])

  const set = (key) => (value) => setQuery((q) => ({ ...q, [key]: value ?? (key === 'q' ? '' : null), page: 1 }))
  const tableProps = {
    rowKey: 'id',
    loading: data === null,
    dataSource: data?.items ?? [],
    pagination: { current: query.page, pageSize: 20, total: data?.total ?? 0, onChange: (page) => setQuery((q) => ({ ...q, page })), showSizeChanger: false },
  }
  return { load, set, tableProps }
}

function WearablesTab() {
  const { load, set, tableProps } = useList('/admin/wearables', 'status')
  const [adding, setAdding] = useState(false)
  const [saving, setSaving] = useState(false)
  const [form] = Form.useForm()
  const [editing, setEditing] = useState(null) // null = form sửa đóng · Wearable = đang sửa vòng đó
  const [savingEdit, setSavingEdit] = useState(false)
  const [editForm] = Form.useForm()
  const { message, modal } = App.useApp()

  // Sửa model (#71b PATCH) — mã vòng chỉ hiện, không sửa được
  function openEdit(w) {
    editForm.setFieldsValue({ code: w.code, model: w.model })
    setEditing(w)
  }

  async function saveEdit({ model }) {
    setSavingEdit(true)
    try {
      await callApi('PATCH', `/admin/wearables/${editing.id}`, { model })
      message.success('Đã sửa model')
      setEditing(null)
      load()
    } catch (e) {
      if (e.details) editForm.setFields(e.formErrors())
      else message.error(e.message)
    } finally {
      setSavingEdit(false)
    }
  }

  async function add(values) {
    setSaving(true)
    try {
      await callApi('POST', '/admin/wearables', values)
      message.success('Đã nhập vòng tay')
      setAdding(false)
      form.resetFields()
      load()
    } catch (e) {
      if (e.details) form.setFields(e.formErrors())
      else message.error(e.message)
    }
    setSaving(false)
  }

  function act(w, action, title) {
    modal.confirm({
      title: `${title} vòng ${w.code}?`,
      content: w.elder ? `Vòng sẽ được gỡ khỏi ${w.elder.fullName}.` : undefined,
      okText: title,
      cancelText: 'Hủy',
      okButtonProps: { danger: action === 'MARK_BROKEN' },
      onOk: () =>
        callApi('PUT', `/admin/wearables/${w.id}`, { action })
          .then(load)
          .catch((e) => message.error(e.details?.[0]?.message || e.message)),
    })
  }

  const columns = [
    { title: 'Mã vòng', dataIndex: 'code' },
    { title: 'Model', dataIndex: 'model' },
    { title: 'Trạng thái', dataIndex: 'status', render: tag(WEARABLE_STATUS) },
    { title: 'Người cao tuổi', dataIndex: 'elder', render: (e) => e?.fullName ?? '—' },
    {
      title: 'Kết nối', // FR-33: trạng thái vòng + đang đeo
      render: (_, w) =>
        w.status !== 'ASSIGNED' ? (
          '—'
        ) : (
          <>
            {tag(BAND_STATE)(w.state)}
            {w.state === 'ONLINE' && w.worn !== null && (w.worn ? 'Đang đeo' : 'Chưa đeo')}
          </>
        ),
    },
    { title: 'Pin', dataIndex: 'battery', render: (b) => (b === null ? '—' : `${b}%`) },
    { title: 'Lần cuối có dữ liệu', dataIndex: 'lastSeenAt', render: (t) => (t ? formatTime(t) : 'Chưa có') },
    {
      title: '',
      render: (_, w) => (
        <Space>
          <Button size="small" onClick={() => openEdit(w)}>
            Sửa
          </Button>
          {w.status === 'ASSIGNED' && (
            <Button size="small" onClick={() => act(w, 'RECALL', 'Thu hồi')}>
              Thu hồi
            </Button>
          )}
          {w.status !== 'BROKEN' ? (
            <Button size="small" danger onClick={() => act(w, 'MARK_BROKEN', 'Đánh dấu hỏng')}>
              Đánh dấu hỏng
            </Button>
          ) : (
            <Button size="small" onClick={() => act(w, 'RESTOCK', 'Nhập lại kho')}>
              Nhập lại kho
            </Button>
          )}
        </Space>
      ),
    },
  ]

  return (
    <>
      <Space style={{ marginBottom: 16 }}>
        <Input.Search allowClear placeholder="Tìm mã vòng" style={{ width: 220 }} onSearch={(v) => set('q')(v.trim())} />
        <Select allowClear placeholder="Trạng thái" style={{ width: 160 }} options={options(WEARABLE_STATUS)} onChange={set('filter')} />
        <Button type="primary" onClick={() => setAdding(true)}>
          Nhập vòng tay
        </Button>
      </Space>
      <Table columns={columns} {...tableProps} locale={{ emptyText: 'Kho chưa có vòng tay' }} />

      <Modal title="Nhập vòng tay" open={adding} okText="Lưu" cancelText="Hủy" okButtonProps={{ loading: saving }} onOk={() => form.submit()} onCancel={() => setAdding(false)}>
        <Form form={form} layout="vertical" onFinish={add}>
          <Form.Item name="code" label="Mã vòng (in trên hộp)" rules={[{ required: true, message: 'Vui lòng nhập mã vòng' }]}>
            <Input placeholder="EC-0001" />
          </Form.Item>
          <Form.Item name="model" label="Model" rules={[{ required: true, message: 'Vui lòng nhập model' }]}>
            <Input placeholder="nRF52840-MAX30102-MPU6050 v2" />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title={editing ? `Sửa vòng ${editing.code}` : 'Sửa vòng tay'}
        open={!!editing}
        okText="Lưu"
        cancelText="Hủy"
        okButtonProps={{ loading: savingEdit }}
        onOk={() => editForm.submit()}
        onCancel={() => setEditing(null)}
        forceRender
      >
        <Form form={editForm} layout="vertical" onFinish={saveEdit}>
          <Form.Item name="code" label="Mã vòng (in trên hộp, không sửa được)">
            <Input disabled />
          </Form.Item>
          <Form.Item name="model" label="Model" rules={[{ required: true, whitespace: true, max: 100, message: 'Model bắt buộc, tối đa 100 ký tự' }]}>
            <Input />
          </Form.Item>
        </Form>
      </Modal>
    </>
  )
}

function CamerasTab() {
  const { set, tableProps } = useList('/admin/cameras', 'state')
  const columns = [
    { title: 'Người cao tuổi', dataIndex: 'elder', render: (e) => e.fullName },
    { title: 'Tên camera', dataIndex: 'name' },
    { title: 'Phòng', dataIndex: 'roomLocation' },
    { title: 'Trạng thái', dataIndex: 'state', render: tag(CAMERA_STATE) },
    { title: 'Hoạt động lần cuối', dataIndex: 'lastSeenAt', render: (t) => (t ? formatTime(t) : 'Chưa có') },
  ]
  return (
    <>
      <Space style={{ marginBottom: 16 }}>
        <Input.Search allowClear placeholder="Tìm tên NCT hoặc camera" style={{ width: 260 }} onSearch={(v) => set('q')(v.trim())} />
        <Select allowClear placeholder="Trạng thái" style={{ width: 160 }} options={options(CAMERA_STATE)} onChange={set('filter')} />
      </Space>
      <Table columns={columns} {...tableProps} locale={{ emptyText: 'Chưa có camera' }} />
    </>
  )
}

export default function C12DevicesPage() {
  return (
    <>
      <Typography.Title level={3}>Thiết bị</Typography.Title>
      <Tabs
        destroyOnHidden
        items={[
          { key: 'wearables', label: 'Vòng tay', children: <WearablesTab /> },
          { key: 'cameras', label: 'Camera', children: <CamerasTab /> },
        ]}
      />
    </>
  )
}
