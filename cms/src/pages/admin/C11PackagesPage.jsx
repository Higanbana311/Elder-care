// SCR-C11 — Gói dịch vụ (FR-62) — chỉ Admin
// API: #66 GET /admin/packages · #67 POST /admin/packages · #68 PUT /admin/packages/:id
//      #68b GET /admin/packages/:id/history (lịch sử tạo / sửa: ai, lúc nào, trường nào cũ → mới)
//      #66b GET /admin/packages/:id/subscribers (NCT đang dùng gói — bấm "N NCT" ở cột Đang dùng)
//
// Quy tắc nghiệp vụ:
//   - Không xóa gói (có thể đã có người mua) — chỉ tắt "Đang bán".
//   - Loại gói (Basic / Advanced) khóa sau khi tạo.
//   - Đổi giá không ảnh hưởng đơn cũ (giá đã chốt vào đơn lúc mua).
import { App, Button, Form, Input, InputNumber, Modal, Select, Space, Switch, Table, Tag, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { callApi } from '../../api.js'
import { TIER_LABELS, formatDate, formatTime } from '../../labels.js'

// ---------- Hàm định dạng ----------

// 99000 → "99.000 đ"
const formatMoney = (value) => value.toLocaleString('vi-VN') + ' đ'

// Ô nhập giá: hiện 99000 thành "99.000", đọc "99.000" về lại 99000
const addThousandDots = (value) => `${value}`.replace(/\B(?=(\d{3})+(?!\d))/g, '.')
const removeThousandDots = (text) => text.replace(/\./g, '')

// Danh sách chọn loại gói: [{ value: 'BASIC', label: 'Basic' }, ...]
const TIER_OPTIONS = Object.entries(TIER_LABELS).map(([value, label]) => ({ value, label }))

// Giá trị mặc định khi bấm "Thêm gói"
const NEW_PACKAGE_DEFAULTS = { active: true }

// ---------- Lịch sử chỉnh sửa ----------

// Tên trường hiển thị trong lịch sử ("vị trí" đã sửa)
const FIELD_LABELS = {
  name: 'Tên gói',
  tier: 'Loại gói',
  durationDays: 'Thời hạn',
  price: 'Giá',
  description: 'Mô tả',
  active: 'Trạng thái',
}

// Giá trị cũ / mới của một trường → chữ dễ đọc
function formatFieldValue(field, value) {
  if (value === null || value === undefined || value === '') return '(trống)'
  if (field === 'price') return formatMoney(value)
  if (field === 'durationDays') return `${value} ngày`
  if (field === 'tier') return TIER_LABELS[value] ?? value
  if (field === 'active') return value ? 'Đang bán' : 'Ngừng bán'
  return value
}

// Cột của bảng lịch sử
// ---------- NCT đang dùng gói ----------

// Cột của bảng "NCT đang dùng gói" (sắp hết hạn ở trên)
const SUBSCRIBER_COLUMNS = [
  {
    title: 'Người cao tuổi',
    dataIndex: 'elder',
    render: (elder) =>
      !elder ? (
        '—'
      ) : (
        <>
          {elder.fullName} {elder.deleted && <Tag>Đã xóa hồ sơ</Tag>}
        </>
      ),
  },
  { title: 'SĐT NCT', dataIndex: ['elder', 'phone'], render: (phone) => phone || '—' },
  { title: 'Người thân đã mua', dataIndex: ['buyer', 'fullName'], render: (name) => name || '—' },
  { title: 'SĐT người thân', dataIndex: ['buyer', 'phone'], render: (phone) => phone || '—' },
  { title: 'Bắt đầu', dataIndex: 'startDate', render: formatDate },
  { title: 'Hết hạn', dataIndex: 'endDate', render: formatDate },
  { title: 'Đã trả', dataIndex: 'amount', render: formatMoney },
]

const HISTORY_COLUMNS = [
  { title: 'Thời gian', dataIndex: 'at', width: 140, render: formatTime },
  { title: 'Người sửa', dataIndex: 'by', width: 150, render: (by) => by.fullName ?? '—' },
  {
    title: 'Thao tác',
    dataIndex: 'action',
    width: 90,
    render: (action) => (action === 'CREATE' ? <Tag color="blue">Tạo gói</Tag> : <Tag color="orange">Sửa</Tag>),
  },
  {
    title: 'Nội dung thay đổi',
    dataIndex: 'changes',
    render: (changes, item) => (
      <Space direction="vertical" size={2}>
        {changes.map(({ field, from, to }) => (
          <span key={field}>
            <b>{FIELD_LABELS[field] ?? field}:</b>{' '}
            {item.action === 'CREATE' ? (
              formatFieldValue(field, to)
            ) : (
              <>
                <Typography.Text delete type="secondary">
                  {formatFieldValue(field, from)}
                </Typography.Text>
                {' → '}
                {formatFieldValue(field, to)}
              </>
            )}
          </span>
        ))}
      </Space>
    ),
  },
]

export default function C11PackagesPage() {
  // ---------- Trạng thái của màn hình ----------
  const [packages, setPackages] = useState(null) // null = đang tải
  const [editingPackage, setEditingPackage] = useState(null) // null = form đóng · 'new' = thêm · object gói = đang sửa gói đó
  const [saving, setSaving] = useState(false) // true = đang lưu (nút Lưu hiện vòng xoay)
  const [historyPackage, setHistoryPackage] = useState(null) // gói đang xem lịch sử (null = đóng)
  const [history, setHistory] = useState(null) // null = đang tải
  const [subscribersPackage, setSubscribersPackage] = useState(null) // gói đang xem danh sách NCT (null = đóng)
  const [subscribers, setSubscribers] = useState(null) // null = đang tải
  const [form] = Form.useForm()
  const { message } = App.useApp()

  const isFormOpen = editingPackage !== null
  const isCreating = editingPackage === 'new'

  // ---------- Tải danh sách gói ----------
  const loadPackages = useCallback(() => {
    callApi('GET', '/admin/packages')
      .then(setPackages)
      .catch((error) => message.error(error.message))
  }, [message])

  // Tải 1 lần khi mở trang
  useEffect(() => {
    loadPackages()
  }, [loadPackages])

  // ---------- Mở / đóng form ----------
  function openCreateForm() {
    form.resetFields()
    form.setFieldsValue(NEW_PACKAGE_DEFAULTS)
    setEditingPackage('new')
  }

  function openEditForm(pkg) {
    form.resetFields()
    form.setFieldsValue(pkg) // điền sẵn thông tin gói đang sửa
    setEditingPackage(pkg)
  }

  function closeForm() {
    setEditingPackage(null)
  }

  // ---------- Xem lịch sử chỉnh sửa một gói ----------
  function openHistory(pkg) {
    setHistoryPackage(pkg)
    setHistory(null)
    callApi('GET', `/admin/packages/${pkg.id}/history`)
      .then(setHistory)
      .catch((error) => {
        message.error(error.message)
        setHistory([])
      })
  }

  // ---------- Xem NCT đang dùng một gói ----------
  function openSubscribers(pkg) {
    setSubscribersPackage(pkg)
    setSubscribers(null)
    callApi('GET', `/admin/packages/${pkg.id}/subscribers`)
      .then(setSubscribers)
      .catch((error) => {
        message.error(error.message)
        setSubscribers([])
      })
  }

  // ---------- Lưu (thêm mới hoặc sửa) ----------
  async function savePackage(values) {
    setSaving(true)
    try {
      if (isCreating) {
        await callApi('POST', '/admin/packages', values)
      } else {
        await callApi('PUT', `/admin/packages/${editingPackage.id}`, values)
      }
      message.success('Đã lưu')
      closeForm()
      loadPackages() // tải lại bảng để thấy thay đổi
    } catch (error) {
      if (error.details) {
        // Backend báo lỗi theo từng ô → hiện chữ đỏ ngay dưới ô đó
        form.setFields(error.formErrors())
      } else {
        message.error(error.message)
      }
    } finally {
      setSaving(false)
    }
  }

  // ---------- Các cột của bảng ----------
  const columns = [
    { title: 'Tên gói', dataIndex: 'name' },
    {
      title: 'Loại',
      dataIndex: 'tier',
      render: (tier) => <Tag color={tier === 'ADVANCED' ? 'purple' : 'cyan'}>{TIER_LABELS[tier]}</Tag>,
    },
    { title: 'Thời hạn', dataIndex: 'durationDays', render: (days) => `${days} ngày` },
    { title: 'Giá', dataIndex: 'price', render: formatMoney },
    // Số người già đang dùng gói (backend đếm, chỉ tính gói còn hiệu lực)
    {
      title: 'Đang dùng',
      dataIndex: 'activeCount',
      // Có NCT đang dùng → bấm để xem danh sách; 0 NCT → chữ thường
      render: (count, pkg) =>
        count > 0 ? (
          <Button type="link" style={{ padding: 0 }} onClick={() => openSubscribers(pkg)}>
            {count} NCT
          </Button>
        ) : (
          '0 NCT'
        ),
    },
    {
      title: 'Trạng thái',
      dataIndex: 'active',
      render: (active) => (active ? <Tag color="green">Đang bán</Tag> : <Tag>Ngừng bán</Tag>),
    },
    {
      title: '',
      width: 150,
      render: (_, pkg) => (
        <Space>
          <Button size="small" type="primary" onClick={() => openEditForm(pkg)}>
            Sửa
          </Button>
          <Button size="small" color="primary" variant="outlined" onClick={() => openHistory(pkg)}>
            Lịch sử
          </Button>
        </Space>
      ),
    },
  ]

  // ---------- Giao diện ----------
  return (
    <>
      <Typography.Title level={3}>Gói dịch vụ</Typography.Title>

      <Button type="primary" style={{ marginBottom: 16 }} onClick={openCreateForm}>
        Thêm gói
      </Button>

      <Table
        rowKey="id"
        loading={packages === null}
        columns={columns}
        dataSource={packages ?? []}
        pagination={false}
      />

      {/* Một form dùng chung cho cả Thêm và Sửa */}
      <Modal
        title={isCreating ? 'Thêm gói' : 'Sửa gói'}
        open={isFormOpen}
        okText="Lưu"
        cancelText="Hủy"
        okButtonProps={{ loading: saving }}
        onOk={() => form.submit()} // bấm Lưu → kiểm các ô → gọi savePackage
        onCancel={closeForm}
        forceRender
      >
        <Form form={form} layout="vertical" onFinish={savePackage}>
          <Form.Item
            name="name"
            label="Tên gói"
            rules={[{ required: true, min: 2, max: 50, message: 'Tên gói từ 2–50 ký tự' }]}
          >
            <Input />
          </Form.Item>

          {/* Loại gói chỉ chọn được khi thêm mới, khi sửa thì khóa */}
          <Form.Item name="tier" label="Loại gói" rules={[{ required: true, message: 'Vui lòng chọn loại gói' }]}>
            <Select disabled={!isCreating} options={TIER_OPTIONS} />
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
              formatter={addThousandDots}
              parser={removeThousandDots}
            />
          </Form.Item>

          <Form.Item name="description" label="Mô tả">
            <Input.TextArea rows={3} maxLength={1000} />
          </Form.Item>

          {/* Tắt = ngừng bán: app người thân không thấy gói nữa, người đã mua vẫn dùng tới hết hạn */}
          <Form.Item name="active" label="Đang bán" valuePropName="checked">
            <Switch />
          </Form.Item>
        </Form>
      </Modal>

      {/* NCT đang dùng gói: sắp hết hạn ở trên */}
      <Modal
        title={subscribersPackage ? `NCT đang dùng gói — ${subscribersPackage.name}` : 'NCT đang dùng gói'}
        open={subscribersPackage !== null}
        footer={null}
        width={960}
        onCancel={() => setSubscribersPackage(null)}
      >
        <Table
          rowKey="subscriptionId"
          size="small"
          loading={subscribers === null}
          columns={SUBSCRIBER_COLUMNS}
          dataSource={subscribers ?? []}
          pagination={{ pageSize: 10, hideOnSinglePage: true }}
          locale={{ emptyText: 'Hiện không có NCT nào đang dùng gói này' }}
        />
      </Modal>

      {/* Lịch sử chỉnh sửa: mới nhất ở trên */}
      <Modal
        title={historyPackage ? `Lịch sử chỉnh sửa — ${historyPackage.name}` : 'Lịch sử chỉnh sửa'}
        open={historyPackage !== null}
        footer={null}
        width={820}
        onCancel={() => setHistoryPackage(null)}
      >
        <Table
          rowKey="id"
          size="small"
          loading={history === null}
          columns={HISTORY_COLUMNS}
          dataSource={history ?? []}
          pagination={{ pageSize: 10, hideOnSinglePage: true }}
          locale={{ emptyText: 'Chưa có lịch sử chỉnh sửa' }}
        />
      </Modal>
    </>
  )
}
