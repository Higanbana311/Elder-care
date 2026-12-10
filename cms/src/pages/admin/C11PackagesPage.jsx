// SCR-C11 — Gói dịch vụ (FR-62) — chỉ Admin
// API: #66 GET /admin/packages · #67 POST /admin/packages · #68 PUT /admin/packages/:id
//
// Quy tắc nghiệp vụ:
//   - Không xóa gói (có thể đã có người mua) — chỉ tắt "Đang bán".
//   - Loại gói (Basic / Advanced) khóa sau khi tạo.
//   - Đổi giá không ảnh hưởng đơn cũ (giá đã chốt vào đơn lúc mua).
import { App, Button, Form, Input, InputNumber, Modal, Select, Switch, Table, Tag, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { callApi } from '../../api.js'
import { TIER_LABELS } from '../../labels.js'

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

export default function C11PackagesPage() {
  // ---------- Trạng thái của màn hình ----------
  const [packages, setPackages] = useState(null) // null = đang tải
  const [editingPackage, setEditingPackage] = useState(null) // null = form đóng · 'new' = thêm · object gói = đang sửa gói đó
  const [saving, setSaving] = useState(false) // true = đang lưu (nút Lưu hiện vòng xoay)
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
    { title: 'Đang dùng', dataIndex: 'activeCount', render: (count) => `${count} NCT` },
    {
      title: 'Trạng thái',
      dataIndex: 'active',
      render: (active) => (active ? <Tag color="green">Đang bán</Tag> : <Tag>Ngừng bán</Tag>),
    },
    {
      title: '',
      width: 80,
      render: (_, pkg) => (
        <Button size="small" onClick={() => openEditForm(pkg)}>
          Sửa
        </Button>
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
    </>
  )
}
