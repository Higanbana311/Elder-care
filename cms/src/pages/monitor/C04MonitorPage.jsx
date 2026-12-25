// SCR-C04 — Bảng theo dõi NCT (FR-40, FR-33) — NV theo dõi
// API: #51 GET /monitor/elders. Tải lại khi có incident.* / elder.updated và mỗi 3 giây (cả danh sách nên không theo CFG-04 = 1 giây).
// Chạm dòng → C05 (chi tiết NCT, nút "Tạo sự cố"); nút "Xử lý" ở dòng có sự cố → C07.
import { App, Button, Input, Table, Tag, Typography } from 'antd'
import { useCallback, useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router'
import { callApi } from '../../api.js'
import { errorWithRetry } from '../../ErrorBlock.jsx'
import { SOURCE_LABELS, STATUS_LABELS, formatTime } from '../../labels.js'
import PlanTag from '../../PlanTag.jsx'
import { useSocketEvent } from '../../socket.js'

const REFRESH_MS = 3000

export default function C04MonitorPage() {
  const [elders, setElders] = useState(null) // null = đang tải
  const [q, setQ] = useState('')
  const { message } = App.useApp()
  const navigate = useNavigate()
  const loading = useRef(false) // đang có lượt tải chưa xong

  const load = useCallback(() => {
    if (loading.current) return // không gọi chồng; lượt 3 giây kế tiếp sẽ lấy dữ liệu mới
    loading.current = true
    callApi('GET', '/monitor/elders')
      .then(setElders)
      .catch((e) => errorWithRetry(message, e, load))
      .finally(() => (loading.current = false))
  }, [message])

  useEffect(() => {
    load()
    const timer = setInterval(load, REFRESH_MS)
    return () => clearInterval(timer)
  }, [load])
  useSocketEvent('incident.new', load)
  useSocketEvent('incident.updated', load)
  useSocketEvent('elder.updated', load)
  useSocketEvent('wearable.updated', load) // vòng chuyển / thôi "Chờ kiểm tra"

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
      render: (p) => <PlanTag plan={p} />,
    },
    {
      title: 'Nhịp tim',
      dataIndex: 'latestHeartRate',
      // SpO2 chỉ hiển thị, không tô đỏ (D-56); nhịp tim ngoài ngưỡng CFG-02 tô đỏ
      render: (hr) =>
        hr ? (
          <>
            <Typography.Text type={hr.abnormal ? 'danger' : undefined} strong={hr.abnormal}>{hr.bpm}</Typography.Text>
            {hr.spo2 && <div style={{ fontSize: 12, color: '#5B6570', whiteSpace: 'nowrap' }}>SpO2 {hr.spo2}%</div>}
          </>
        ) : (
          '—'
        ),
    },
    {
      title: 'Camera',
      dataIndex: 'cameraStates',
      render: (all) => {
        const cams = all.filter((c) => !c.approval || c.approval === 'APPROVED') // camera chờ duyệt / bị từ chối chưa giám sát
        if (cams.length === 0) return '—'
        const online = cams.filter((c) => c.state === 'ONLINE').length
        const offline = cams.some((c) => c.state === 'OFFLINE')
        return <Typography.Text type={offline ? 'danger' : undefined}>{`${online}/${cams.length} hoạt động`}</Typography.Text>
      },
    },
    {
      title: 'Vòng tay',
      dataIndex: 'wearableState',
      render: (s, e) => (
        <>
          {s === 'ONLINE' ? 'Hoạt động' : s === 'OFFLINE' ? <Typography.Text type="danger">Mất kết nối</Typography.Text> : s === 'NEVER' ? 'Chưa kết nối' : '—'}
          {/* Vòng "Chờ kiểm tra": nhãn cam, bấm mở "Thiết bị cần xử lý" — không tô đỏ dòng (đỏ chỉ dành cho sự cố) */}
          {e.wearableStatus === 'PENDING_CHECK' && (
            <Tag
              color="orange"
              style={{ marginLeft: 8, cursor: 'pointer' }}
              onClick={(ev) => {
                ev.stopPropagation()
                navigate('/monitor/devices')
              }}
            >
              Chờ kiểm tra
            </Tag>
          )}
        </>
      ),
    },
    {
      title: 'Máy NCT',
      dataIndex: 'deviceState',
      render: (s) => (s === 'ONLINE' ? 'Hoạt động' : s === 'OFFLINE' ? <Typography.Text type="danger">Mất kết nối</Typography.Text> : 'Chưa gắn'),
    },
    {
      title: 'Sự cố đang mở',
      dataIndex: 'openIncident',
      render: (inc) =>
        inc ? (
          <>
            <Tag color={inc.status === 'NEW' ? 'red' : 'orange'}>{STATUS_LABELS[inc.status]}</Tag>
            {SOURCE_LABELS[inc.source]} · {formatTime(inc.createdAt)}{' '}
            <Button
              size="small"
              type="primary"
              onClick={(ev) => {
                ev.stopPropagation() // không mở C05 của dòng
                navigate(`/incidents/${inc.id}`)
              }}
            >
              Xử lý
            </Button>
          </>
        ) : (
          '—'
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
        onRow={(e) => ({
          onClick: () => navigate(`/monitor/elders/${e.id}`),
          style: { cursor: 'pointer', background: e.openIncident ? '#FDECEA' : undefined }, // dòng có sự cố: nền đỏ nhạt
        })}
        pagination={false}
        locale={{ emptyText: 'Chưa có người cao tuổi nào được giao' }}
      />

    </>
  )
}
