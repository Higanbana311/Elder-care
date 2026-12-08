// SCR-C04 — Bảng theo dõi NCT (FR-40, FR-33) — NV theo dõi
// API: #51 GET /monitor/elders · #52 POST /incidents (tạo sự cố). Tải lại khi có incident.* / elder.updated và mỗi 10 giây (CFG-04).
// shortcut: chưa có C05 (chi tiết NCT) nên nút "Tạo sự cố" đặt ở từng dòng. Chuyển nút sang C05 khi làm FR-41, FR-42.
import { App, Button, Form, Input, Modal, Table, Tag, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router'
import { callApi } from '../../api.js'
import { SOURCE_LABELS, STATUS_LABELS, TIER_LABELS, formatTime } from '../../labels.js'
import { useSocketEvent } from '../../socket.js'

const REFRESH_MS = 10000 // CFG-04

export default function C04MonitorPage() {
  const [elders, setElders] = useState(null) // null = đang tải
  const [q, setQ] = useState('')
  const [creating, setCreating] = useState(null) // NCT đang tạo sự cố
  const [saving, setSaving] = useState(false)
  const [form] = Form.useForm()
  const { message } = App.useApp()
  const navigate = useNavigate()

  const load = useCallback(() => {
    callApi('GET', '/monitor/elders')
      .then(setElders)
      .catch((e) => message.error(e.message))
  }, [message])

  useEffect(() => {
    load()
    const timer = setInterval(load, REFRESH_MS)
    return () => clearInterval(timer)
  }, [load])
  useSocketEvent('incident.new', load)
  useSocketEvent('incident.updated', load)
  useSocketEvent('elder.updated', load)

  // LUỒNG TẠO SỰ CỐ (BP: Real emergency? → Create incident):
  // Bước 1: nhập ghi chú → POST /incidents (nguồn Nhân viên, nhận xử lý luôn)
  // Bước 2: mở C07 của sự cố vừa tạo
  // Lỗi:   NCT vừa có sự cố mở (người khác / AI tạo trước) → mở sự cố đó
  async function createIncident({ note }) {
    setSaving(true)
    try {
      const inc = await callApi('POST', '/incidents', { elderId: creating.id, note })
      navigate(`/incidents/${inc.id}`)
    } catch (e) {
      const openId = e.details?.find((d) => d.incidentId)?.incidentId
      if (openId) {
        message.warning('Người cao tuổi này đang có sự cố mở')
        navigate(`/incidents/${openId}`)
      } else if (e.code === 'VALIDATION_ERROR') {
        form.setFields(e.formErrors())
      } else {
        message.error(e.message)
      }
    }
    setSaving(false)
  }

  const columns = [
    {
      title: 'Người cao tuổi',
      dataIndex: 'fullName',
      render: (name, e) => (
        <>
          {name} {!e.assigned && <Tag>Chưa phân công</Tag>}
        </>
      ),
    },
    { title: 'Tuổi', dataIndex: 'age', width: 70 },
    {
      title: 'Gói',
      dataIndex: 'plan',
      render: (p) => (p ? `${TIER_LABELS[p.tier]} · còn ${p.daysLeft} ngày` : <Tag>Hết gói</Tag>),
    },
    {
      title: 'Nhịp tim',
      dataIndex: 'latestHeartRate',
      // SpO2 chỉ "tham khảo", không tô đỏ (D-56); nhịp tim ngoài ngưỡng CFG-02 tô đỏ
      render: (hr) =>
        hr ? (
          <>
            <Typography.Text type={hr.abnormal ? 'danger' : undefined} strong={hr.abnormal}>{hr.bpm}</Typography.Text>
            {hr.spo2 && <Typography.Text type="secondary"> · SpO2 {hr.spo2}%</Typography.Text>}
          </>
        ) : (
          '—'
        ),
    },
    {
      title: 'Camera',
      dataIndex: 'cameraStates',
      render: (cams) => {
        if (cams.length === 0) return '—'
        const online = cams.filter((c) => c.state === 'ONLINE').length
        const offline = cams.some((c) => c.state === 'OFFLINE')
        return <Typography.Text type={offline ? 'danger' : undefined}>{`${online}/${cams.length} hoạt động`}</Typography.Text>
      },
    },
    {
      title: 'Vòng tay',
      dataIndex: 'wearableState',
      render: (s) =>
        s === 'ONLINE' ? 'Hoạt động' : s === 'OFFLINE' ? <Typography.Text type="danger">Mất kết nối</Typography.Text> : s === 'NEVER' ? 'Chưa kết nối' : '—',
    },
    {
      title: 'Máy NCT',
      dataIndex: 'deviceState',
      render: (s) => (s === 'ONLINE' ? 'Hoạt động' : s === 'OFFLINE' ? <Typography.Text type="danger">Mất kết nối</Typography.Text> : 'Chưa gắn'),
    },
    {
      title: 'Sự cố đang mở',
      dataIndex: 'openIncident',
      render: (inc, e) =>
        inc ? (
          <>
            <Tag color={inc.status === 'NEW' ? 'red' : 'orange'}>{STATUS_LABELS[inc.status]}</Tag>
            {SOURCE_LABELS[inc.source]} · {formatTime(inc.createdAt)}{' '}
            <Button size="small" type="primary" onClick={() => navigate(`/incidents/${inc.id}`)}>
              Xử lý
            </Button>
          </>
        ) : (
          <Button size="small" onClick={() => setCreating(e)}>
            Tạo sự cố
          </Button>
        ),
    },
  ]

  const keyword = q.trim().toLowerCase()
  return (
    <>
      <Typography.Title level={3}>Bảng theo dõi</Typography.Title>
      <Input.Search placeholder="Tìm theo tên" allowClear style={{ width: 280, marginBottom: 16 }} onChange={(e) => setQ(e.target.value)} />
      <Table
        rowKey="id"
        loading={elders === null}
        columns={columns}
        dataSource={(elders ?? []).filter((e) => e.fullName.toLowerCase().includes(keyword))}
        onRow={(e) => ({ style: e.openIncident ? { background: '#FDECEA' } : undefined })} // dòng có sự cố: nền đỏ nhạt
        pagination={false}
        locale={{ emptyText: 'Chưa có người cao tuổi nào được giao' }}
      />

      <Modal
        title={`Tạo sự cố — ${creating?.fullName ?? ''}`}
        open={!!creating}
        okText="Tạo và xử lý"
        cancelText="Hủy"
        okButtonProps={{ loading: saving }}
        onOk={() => form.submit()}
        onCancel={() => setCreating(null)}
        afterClose={() => form.resetFields()}
        destroyOnHidden
      >
        <Form form={form} layout="vertical" onFinish={createIncident}>
          <Form.Item name="note" label="Ghi chú" rules={[{ required: true, whitespace: true, message: 'Vui lòng nhập nội dung' }]}>
            <Input.TextArea rows={4} maxLength={1000} placeholder="Dấu hiệu bất thường bạn thấy" />
          </Form.Item>
        </Form>
      </Modal>
    </>
  )
}
