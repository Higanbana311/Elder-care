// Tab "Đã xử lý" của trang Thiết bị cần xử lý — các lần Admin báo vòng "Chờ kiểm tra" đã xong, của NCT mình phụ trách.
// API: GET /wearable-checks/history?result=&from=&to=&page=&size= (mới xong trước). Tải lại khi socket wearable.updated.
// Bấm "+" ở đầu dòng (hoặc bấm vào dòng): các mốc Admin báo → tiếp nhận → điều nhân viên → cập nhật, kèm lý do / ghi chú.
import { App, DatePicker, Select, Space, Table, Tag, Timeline, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router'
import { callApi } from '../../api.js'
import { formatTime } from '../../labels.js'
import { useSocketEvent } from '../../socket.js'

const PAGE_SIZE = 20

// Kết quả → [nhãn, màu]. REMOVED = vòng bị gỡ khỏi NCT trước khi kiểm tra xong (resolution trống)
export const CHECK_RESULT = {
  ASSIGNED: ['Đã khắc phục', 'green'],
  BROKEN: ['Hỏng', 'volcano'],
  LOST: ['Mất', 'red'],
  REMOVED: ['Vòng đã gỡ khỏi NCT', 'default'],
}
const resultOf = (r) => CHECK_RESULT[r.resolution ?? 'REMOVED']

// "35 phút" / "2 giờ 5 phút" / "1 ngày 3 giờ" từ lúc Admin báo tới lúc xong
function duration(r) {
  const minutes = Math.round((new Date(r.resolvedAt) - new Date(r.createdAt)) / 60000)
  if (minutes < 60) return `${minutes} phút`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours} giờ ${minutes % 60} phút`
  return `${Math.floor(hours / 24)} ngày ${hours % 24} giờ`
}

// Các mốc xử lý của một lần báo
function Steps({ r }) {
  const items = [{ children: `${formatTime(r.createdAt)} — ${r.createdBy?.fullName ?? 'Admin'} báo: ${r.message}` }]
  if (r.acceptedAt) items.push({ children: `${formatTime(r.acceptedAt)} — ${r.monitor?.fullName ?? 'NV theo dõi'} tiếp nhận` })
  if (r.dispatchedAt && r.responder) items.push({ children: `${formatTime(r.dispatchedAt)} — điều ${r.responder.fullName} đến kiểm tra` })
  const [label, color] = resultOf(r)
  items.push({
    color: color === 'default' ? 'gray' : color,
    children: (
      <>
        {formatTime(r.resolvedAt)} — {r.resolvedBy ? `${r.resolvedBy.fullName} cập nhật: ` : ''}
        <Tag color={color}>{label}</Tag>
        {r.reason && (
          <div>
            <Typography.Text type="secondary">Lý do: </Typography.Text>
            {r.reason}
          </div>
        )}
        {r.note && (
          <div>
            <Typography.Text type="secondary">Ghi chú: </Typography.Text>
            {r.note}
          </div>
        )}
      </>
    ),
  })
  return <Timeline items={items} style={{ marginTop: 8, marginBottom: -16 }} />
}

export default function WearableCheckHistory() {
  const [filters, setFilters] = useState({ result: null, range: null })
  const [page, setPage] = useState(1)
  const [data, setData] = useState(null) // null = đang tải
  const { message } = App.useApp()

  const load = useCallback(() => {
    const q = new URLSearchParams({ page, size: PAGE_SIZE })
    if (filters.result) q.set('result', filters.result)
    if (filters.range) {
      q.set('from', filters.range[0].startOf('day').toISOString())
      q.set('to', filters.range[1].endOf('day').toISOString())
    }
    callApi('GET', '/wearable-checks/history?' + q)
      .then(setData)
      .catch((e) => {
        message.error(e.message)
        setData({ items: [], total: 0 })
      })
  }, [filters, page, message])

  useEffect(() => {
    setData(null)
    load()
  }, [load])
  useSocketEvent('wearable.updated', load) // NV hiện trường vừa cập nhật → dòng mới hiện ngay

  const change = (key) => (value) => {
    setFilters((f) => ({ ...f, [key]: value ?? null }))
    setPage(1)
  }

  const columns = [
    { title: 'Xong lúc', dataIndex: 'resolvedAt', render: formatTime, width: 130 },
    {
      title: 'Người cao tuổi',
      dataIndex: 'elder',
      render: (e) => (e.fullName ? <Link to={`/monitor/elders/${e.id}`}>{e.fullName}</Link> : '—'),
    },
    { title: 'Vòng tay', dataIndex: 'wearable', render: (w) => w.code ?? '—' },
    {
      title: 'Kết quả',
      render: (_, r) => {
        const [label, color] = resultOf(r)
        return <Tag color={color} style={{ whiteSpace: 'nowrap' }}>{label}</Tag>
      },
    },
    { title: 'Người cập nhật', dataIndex: 'resolvedBy', render: (u) => u?.fullName ?? 'Hệ thống' },
    { title: 'Nhân viên hiện trường', dataIndex: 'responder', render: (u) => u?.fullName ?? '—' },
    { title: 'Thời gian xử lý', render: (_, r) => duration(r) },
  ]

  return (
    <>
      <Space wrap style={{ marginBottom: 16 }}>
        <Select
          allowClear
          placeholder="Kết quả"
          style={{ width: 200 }}
          options={Object.entries(CHECK_RESULT).map(([value, [label]]) => ({ value, label }))}
          onChange={change('result')}
        />
        <DatePicker.RangePicker format="DD/MM/YYYY" onChange={change('range')} />
      </Space>
      <Table
        rowKey="id"
        loading={data === null}
        columns={columns}
        dataSource={data?.items ?? []}
        scroll={{ x: 820 }}
        expandable={{ expandedRowRender: (r) => <Steps r={r} />, expandRowByClick: true }}
        pagination={{ current: page, pageSize: PAGE_SIZE, total: data?.total ?? 0, onChange: setPage, showSizeChanger: false }}
        locale={{ emptyText: 'Chưa có lần kiểm tra vòng nào đã xong' }}
      />
    </>
  )
}
