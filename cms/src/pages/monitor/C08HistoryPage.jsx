// SCR-C08 — Lịch sử sự cố (FR-45) — NV theo dõi
// API: #38 GET /incidents?status=CLOSED&elderId=&source=&result=&from=&to=&page=&size= · #51 GET /monitor/elders (bộ lọc NCT).
// Server lọc quyền: sự cố mình xử lý + sự cố cũ của NCT đang giao cho mình. Chạm dòng → C07 (chỉ đọc vì đã đóng).
import { App, DatePicker, Select, Space, Table, Typography } from 'antd'
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router'
import { callApi } from '../../api.js'
import { RESULT_LABELS, SOURCE_LABELS, formatTime } from '../../labels.js'

const PAGE_SIZE = 20
const options = (labels) => Object.entries(labels).map(([value, label]) => ({ value, label }))

// "35 phút" / "2 giờ 5 phút" từ lúc phát hiện tới lúc đóng
function duration(inc) {
  const minutes = Math.round((new Date(inc.closedAt) - new Date(inc.createdAt)) / 60000)
  return minutes < 60 ? `${minutes} phút` : `${Math.floor(minutes / 60)} giờ ${minutes % 60} phút`
}

export default function C08HistoryPage() {
  const [filters, setFilters] = useState({ elderId: null, source: null, result: null, range: null })
  const [page, setPage] = useState(1)
  const [data, setData] = useState(null) // null = đang tải
  const [elders, setElders] = useState([])
  const { message } = App.useApp()
  const navigate = useNavigate()

  useEffect(() => {
    callApi('GET', '/monitor/elders')
      .then((list) => setElders(list.map((e) => ({ value: e.id, label: e.fullName }))))
      .catch((e) => message.error(e.message))
  }, [message])

  useEffect(() => {
    const q = new URLSearchParams({ status: 'CLOSED', page, size: PAGE_SIZE })
    if (filters.elderId) q.set('elderId', filters.elderId)
    if (filters.source) q.set('source', filters.source)
    if (filters.result) q.set('result', filters.result)
    if (filters.range) {
      q.set('from', filters.range[0].startOf('day').toISOString())
      q.set('to', filters.range[1].endOf('day').toISOString())
    }
    setData(null)
    callApi('GET', '/incidents?' + q)
      .then(setData)
      .catch((e) => {
        message.error(e.message)
        setData({ items: [], total: 0 })
      })
  }, [filters, page, message])

  const change = (key) => (value) => {
    setFilters((f) => ({ ...f, [key]: value ?? null }))
    setPage(1)
  }

  const columns = [
    { title: 'Thời gian', dataIndex: 'createdAt', render: formatTime, width: 120 },
    { title: 'Người cao tuổi', dataIndex: 'elderName' },
    { title: 'Nguồn', dataIndex: 'sources', render: (list) => list.map((s) => SOURCE_LABELS[s]).join(', ') },
    { title: 'Kết quả', dataIndex: 'result', render: (r) => RESULT_LABELS[r] ?? '—' },
    { title: 'Thời gian xử lý', render: (_, inc) => duration(inc) },
    { title: 'Người xử lý', dataIndex: 'handledBy', render: (h) => h?.fullName ?? '—' },
  ]

  return (
    <>
      <Typography.Title level={3}>Lịch sử sự cố</Typography.Title>
      <Space wrap style={{ marginBottom: 16 }}>
        <Select allowClear showSearch optionFilterProp="label" placeholder="Người cao tuổi" style={{ width: 200 }} options={elders} onChange={change('elderId')} />
        <Select allowClear placeholder="Nguồn" style={{ width: 160 }} options={options(SOURCE_LABELS)} onChange={change('source')} />
        <Select allowClear placeholder="Kết quả" style={{ width: 180 }} options={options(RESULT_LABELS)} onChange={change('result')} />
        <DatePicker.RangePicker format="DD/MM/YYYY" onChange={change('range')} />
      </Space>
      <Table
        rowKey="id"
        loading={data === null}
        columns={columns}
        dataSource={data?.items ?? []}
        pagination={{ current: page, pageSize: PAGE_SIZE, total: data?.total ?? 0, onChange: setPage, showSizeChanger: false }}
        onRow={(inc) => ({ onClick: () => navigate(`/incidents/${inc.id}`), style: { cursor: 'pointer' } })}
        locale={{ emptyText: 'Chưa có sự cố đã đóng' }}
      />
    </>
  )
}
