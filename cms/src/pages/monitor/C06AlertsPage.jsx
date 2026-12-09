// SCR-C06 — Cảnh báo đang mở (FR-43) — NV theo dõi
// API: #38 GET /incidents?status=open. Tải lại khi có incident.new / incident.updated và mỗi 30 giây (dự phòng mất socket).
// Cột "Nhiệm vụ": nhiệm vụ mới nhất (IncidentSummary.mission) — tên NV hiện trường + trạng thái.
import { App, Button, Table, Tag, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router'
import { callApi } from '../../api.js'
import { errorWithRetry } from '../../ErrorBlock.jsx'
import { FAMILY_LABELS, MISSION_LABELS, SOURCE_LABELS, STATUS_LABELS, formatTime } from '../../labels.js'
import { useSocketEvent } from '../../socket.js'

export default function C06AlertsPage() {
  const [items, setItems] = useState(null) // null = đang tải
  const { message } = App.useApp()
  const navigate = useNavigate()

  const load = useCallback(() => {
    callApi('GET', '/incidents?status=open&size=100')
      .then((data) => setItems(data.items))
      .catch((e) => errorWithRetry(message, e, load))
  }, [message])

  useEffect(() => {
    load()
    const timer = setInterval(load, 30000)
    return () => clearInterval(timer)
  }, [load])
  useSocketEvent('incident.new', load)
  useSocketEvent('incident.updated', load)

  const columns = [
    { title: 'Thời gian', dataIndex: 'createdAt', render: formatTime, width: 120 },
    { title: 'Người cao tuổi', dataIndex: 'elderName' },
    { title: 'Nguồn', dataIndex: 'sources', render: (list) => list.map((s) => SOURCE_LABELS[s]).join(', ') },
    {
      title: 'Trạng thái',
      dataIndex: 'status',
      render: (s) => (
        <Tag color={s === 'NEW' ? 'red' : 'orange'} className={s === 'NEW' ? 'blink' : undefined}>
          {STATUS_LABELS[s]}
        </Tag>
      ),
    },
    { title: 'Người thân', dataIndex: 'familyResponse', render: (r) => FAMILY_LABELS[r] ?? 'Chưa trả lời' },
    { title: 'Nhiệm vụ', dataIndex: 'mission', render: (m) => (m ? `${m.responderName} · ${MISSION_LABELS[m.status]}` : '—') },
    {
      title: '',
      width: 90,
      render: (_, inc) => (
        <Button type="primary" onClick={() => navigate(`/incidents/${inc.id}`)}>
          Mở
        </Button>
      ),
    },
  ]

  return (
    <>
      <Typography.Title level={3}>Cảnh báo đang mở</Typography.Title>
      <Table
        rowKey="id"
        loading={items === null}
        columns={columns}
        dataSource={items ?? []}
        pagination={false}
        locale={{ emptyText: 'Không có sự cố đang mở' }}
      />
    </>
  )
}
