// SCR-C18 — Mã giảm giá — chỉ Admin
// API: #118 GET /admin/vouchers?page= · #119 POST /admin/vouchers · #120 PUT /admin/vouchers/:id
//
// Quy tắc nghiệp vụ:
//   - Chữ của mã khóa sau khi tạo. Không xóa mã (đơn cũ còn trỏ tới), chỉ tắt "Đang bật".
//   - "Đã dùng" chỉ tăng khi đơn được thanh toán; Admin không sửa được số này.
//   - Sửa mã không ảnh hưởng đơn đã tạo (số giảm đã chép vào đơn).
import { App, Button, Form, Input, InputNumber, Modal, Select, Switch, Table, Tag, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { callApi } from '../../api.js'
import { VOUCHER_TYPE_LABELS, formatDate, formatMoney } from '../../labels.js'

const PAGE_SIZE = 20
const TYPE_OPTIONS = Object.entries(VOUCHER_TYPE_LABELS).map(([value, label]) => ({ value, label }))

// Giá trị mặc định khi bấm "Thêm mã"
const NEW_VOUCHER_DEFAULTS = { type: 'PERCENT', minAmount: 0, usageLimit: 100, active: true }

// Ô nhập tiền: hiện 99000 thành "99.000", đọc "99.000" về lại 99000
const addThousandDots = (value) => `${value}`.replace(/\B(?=(\d{3})+(?!\d))/g, '.')
const removeThousandDots = (text) => text.replace(/\./g, '')

// ---------- Ngày: ô <input type="date"> dùng chữ "2026-12-24", API dùng giờ ISO ----------

// Giờ ISO → "2026-12-24" theo giờ trên máy
function toDateInput(iso) {
  const d = new Date(iso)
  const two = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}`
}
// Ngày bắt đầu tính từ 0 giờ, ngày kết thúc tính tới hết ngày
const startOfDay = (day) => new Date(day + 'T00:00:00').toISOString()
const endOfDay = (day) => new Date(day + 'T23:59:59').toISOString()

// Vì sao người thân (không) thấy mã này ở F29
function statusTag(voucher) {
  const now = new Date()
  if (!voucher.active) return <Tag>Đã tắt</Tag>
  if (new Date(voucher.endDate) < now) return <Tag>Hết hạn</Tag>
  if (voucher.usedCount >= voucher.usageLimit) return <Tag color="orange">Hết lượt</Tag>
  if (new Date(voucher.startDate) > now) return <Tag color="blue">Chưa tới ngày</Tag>
  return <Tag color="green">Đang dùng được</Tag>
}

export default function C18VouchersPage() {
  // ---------- Trạng thái của màn hình ----------
  const [page, setPage] = useState(1)
  const [data, setData] = useState(null) // null = đang tải
  const [editing, setEditing] = useState(null) // null = form đóng · 'new' = thêm · object mã = đang sửa mã đó
  const [saving, setSaving] = useState(false)
  const [form] = Form.useForm()
  const type = Form.useWatch('type', form) // kiểu giảm đang chọn trong form → đổi ô "Mức giảm"
  const { message } = App.useApp()

  const isCreating = editing === 'new'

  // ---------- Tải danh sách ----------
  const load = useCallback(() => {
    callApi('GET', `/admin/vouchers?page=${page}&size=${PAGE_SIZE}`)
      .then(setData)
      .catch((error) => {
        message.error(error.message)
        setData((old) => old ?? { items: [], total: 0 }) // đang có bảng thì giữ lại, chưa có thì hiện bảng trống
      })
  }, [page, message])

  // Tải khi mở trang và khi đổi trang
  useEffect(() => {
    load()
  }, [load])

  // ---------- Mở form ----------
  function openCreateForm() {
    form.resetFields()
    form.setFieldsValue(NEW_VOUCHER_DEFAULTS)
    setEditing('new')
  }

  function openEditForm(voucher) {
    form.resetFields()
    form.setFieldsValue({ ...voucher, startDate: toDateInput(voucher.startDate), endDate: toDateInput(voucher.endDate) })
    setEditing(voucher)
  }

  // ---------- Lưu (thêm mới hoặc sửa) ----------
  async function save(values) {
    const body = { ...values, startDate: startOfDay(values.startDate), endDate: endOfDay(values.endDate) }
    setSaving(true)
    try {
      if (isCreating) {
        await callApi('POST', '/admin/vouchers', body)
      } else {
        delete body.code // chữ của mã không sửa được
        await callApi('PUT', `/admin/vouchers/${editing.id}`, body)
      }
      message.success('Đã lưu')
      setEditing(null)
      load() // tải lại bảng để thấy thay đổi
    } catch (error) {
      if (error.code === 'VOUCHER_CODE_EXISTS') {
        form.setFields([{ name: 'code', errors: [error.message] }])
      } else if (error.details) {
        form.setFields(error.formErrors()) // backend báo lỗi theo từng ô
      } else {
        message.error(error.message)
      }
    } finally {
      setSaving(false)
    }
  }

  // ---------- Các cột của bảng ----------
  const columns = [
    { title: 'Mã', dataIndex: 'code', render: (code) => <b>{code}</b> },
    { title: 'Mô tả', dataIndex: 'description', width: 220 },
    { title: 'Mức giảm', dataIndex: 'value', render: (value, v) => (v.type === 'PERCENT' ? `${value}%` : formatMoney(value)) },
    { title: 'Đã dùng', dataIndex: 'usedCount', render: (used, v) => `${used} / ${v.usageLimit}` },
    { title: 'Trạng thái', render: (_, v) => statusTag(v) },
    { title: 'Thời hạn', render: (_, v) => `${formatDate(v.startDate)} – ${formatDate(v.endDate)}` },
    { title: 'Giá gói tối thiểu', dataIndex: 'minAmount', render: (min) => (min > 0 ? formatMoney(min) : 'Mọi gói') },
    {
      title: '',
      render: (_, v) => (
        <Button size="small" type="primary" onClick={() => openEditForm(v)}>
          Sửa
        </Button>
      ),
    },
  ]

  // ---------- Giao diện ----------
  return (
    <>
      <Typography.Title level={3}>Mã giảm giá</Typography.Title>

      <Button type="primary" style={{ marginBottom: 16 }} onClick={openCreateForm}>
        Thêm mã
      </Button>

      <Table
        rowKey="id"
        loading={data === null}
        columns={columns}
        dataSource={data?.items ?? []}
        scroll={{ x: 'max-content' }}
        pagination={{ current: page, pageSize: PAGE_SIZE, total: data?.total ?? 0, onChange: setPage, showSizeChanger: false }}
        locale={{ emptyText: 'Chưa có mã giảm giá nào' }}
      />

      {/* Một form dùng chung cho cả Thêm và Sửa */}
      <Modal
        title={isCreating ? 'Thêm mã giảm giá' : 'Sửa mã giảm giá'}
        open={editing !== null}
        okText="Lưu"
        cancelText="Hủy"
        okButtonProps={{ loading: saving }}
        onOk={() => form.submit()} // bấm Lưu → kiểm các ô → gọi save
        onCancel={() => setEditing(null)}
        forceRender
      >
        <Form form={form} layout="vertical" onFinish={save}>
          {/* Chữ của mã chỉ nhập khi thêm mới, tự viết hoa */}
          <Form.Item
            name="code"
            label="Mã"
            normalize={(text) => text.toUpperCase()}
            rules={[{ required: true, pattern: /^[A-Z0-9]{4,20}$/, message: 'Mã từ 4–20 ký tự, chỉ gồm chữ không dấu và số' }]}
          >
            <Input disabled={!isCreating} maxLength={20} placeholder="VD: GIAM10" />
          </Form.Item>

          <Form.Item name="description" label="Mô tả" rules={[{ required: true, whitespace: true, message: 'Mô tả từ 1–200 ký tự' }]}>
            <Input maxLength={200} placeholder="VD: Giảm 10% dịp Tết" />
          </Form.Item>

          {/* Đổi kiểu giảm → xóa mức giảm cũ, vì 10 (%) và 10 (đ) khác hẳn nhau */}
          <Form.Item name="type" label="Kiểu giảm" rules={[{ required: true, message: 'Vui lòng chọn kiểu giảm' }]}>
            <Select options={TYPE_OPTIONS} onChange={() => form.setFieldsValue({ value: null })} />
          </Form.Item>

          <Form.Item
            name="value"
            label={type === 'AMOUNT' ? 'Mức giảm (đ)' : 'Mức giảm (%)'}
            rules={[{ required: true, message: 'Vui lòng nhập mức giảm' }]}
          >
            <InputNumber
              min={type === 'AMOUNT' ? 1000 : 1}
              max={type === 'AMOUNT' ? 100000000 : 90}
              precision={0}
              style={{ width: '100%' }}
              formatter={addThousandDots}
              parser={removeThousandDots}
            />
          </Form.Item>

          <Form.Item name="minAmount" label="Giá gói tối thiểu (đ), 0 = mọi gói" rules={[{ required: true, message: 'Vui lòng nhập giá gói tối thiểu' }]}>
            <InputNumber min={0} max={100000000} step={1000} precision={0} style={{ width: '100%' }} formatter={addThousandDots} parser={removeThousandDots} />
          </Form.Item>

          <Form.Item name="startDate" label="Ngày bắt đầu" rules={[{ required: true, message: 'Vui lòng chọn ngày' }]}>
            <Input type="date" />
          </Form.Item>

          <Form.Item name="endDate" label="Ngày kết thúc (dùng được hết ngày này)" rules={[{ required: true, message: 'Vui lòng chọn ngày' }]}>
            <Input type="date" />
          </Form.Item>

          <Form.Item name="usageLimit" label="Tổng số lượt" rules={[{ required: true, message: 'Vui lòng nhập số lượt' }]}>
            <InputNumber min={1} precision={0} style={{ width: '100%' }} />
          </Form.Item>

          {/* Tắt = người thân không thấy mã nữa; đơn đã tạo giữ nguyên số giảm */}
          <Form.Item name="active" label="Đang bật" valuePropName="checked">
            <Switch />
          </Form.Item>
        </Form>
      </Modal>
    </>
  )
}
