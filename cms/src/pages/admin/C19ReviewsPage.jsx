// SCR-C19 — Tổng hợp đánh giá — Admin
// API: #124 GET /admin/reviews?responderId=&rating=&from=&to=&page=&size= · #59 GET /admin/users?role=RESPONDER (bộ lọc nhân viên)
//
// Luồng chính:
//   Bước 1: Mở trang → tải danh sách nhân viên hiện trường cho ô lọc, và tải đánh giá trang 1.
//   Bước 2: Bảng trên: điểm trung bình + số lượt của từng nhân viên (summary). Tính theo nhân viên và ngày đang lọc,
//           không theo số sao: lọc "1 sao" thì trung bình của ai cũng thành 1.
//   Bước 3: Bảng dưới: từng đánh giá, mới nhất trước. Đổi bộ lọc → về trang 1, tải lại.
//   Bước 4: Lỗi → thông báo, bảng trống.
import { App, DatePicker, Rate, Select, Space, Table, Typography } from 'antd'
import { useEffect, useState } from 'react'
import { callApi } from '../../api.js'
import { formatTime } from '../../labels.js'

const PAGE_SIZE = 20
const RATING_OPTIONS = [5, 4, 3, 2, 1].map((n) => ({ value: n, label: `${n} sao` }))

const SUMMARY_COLUMNS = [
  { title: 'Nhân viên hiện trường', dataIndex: 'responderName' },
  { title: 'Điểm trung bình', dataIndex: 'average', render: (n) => `${n} / 5` },
  { title: 'Số lượt đánh giá', dataIndex: 'count' },
]

const REVIEW_COLUMNS = [
  { title: 'Thời gian', dataIndex: 'createdAt', render: formatTime, width: 150 },
  { title: 'Nhân viên hiện trường', dataIndex: 'responderName' },
  { title: 'Người cao tuổi', dataIndex: 'elderName' },
  { title: 'Số sao', dataIndex: 'rating', render: (n) => <Rate disabled value={n} />, width: 170 },
  { title: 'Nhận xét', dataIndex: 'comment', render: (text) => text ?? '—' },
]

export default function C19ReviewsPage() {
  const [filters, setFilters] = useState({ responderId: null, rating: null, range: null })
  const [page, setPage] = useState(1)
  const [data, setData] = useState(null) // { items, total, summary } · null = đang tải
  const [responders, setResponders] = useState([]) // lựa chọn của ô lọc nhân viên
  const { message } = App.useApp()

  useEffect(() => {
    callApi('GET', '/admin/users?role=RESPONDER&size=100')
      .then((d) => setResponders(d.items.map((u) => ({ value: u.id, label: u.fullName }))))
      .catch((e) => message.error(e.message))
  }, [message])

  useEffect(() => {
    const q = new URLSearchParams({ page, size: PAGE_SIZE })
    if (filters.responderId) q.set('responderId', filters.responderId)
    if (filters.rating) q.set('rating', filters.rating)
    if (filters.range) {
      q.set('from', filters.range[0].startOf('day').toISOString())
      q.set('to', filters.range[1].endOf('day').toISOString())
    }
    setData(null)
    callApi('GET', '/admin/reviews?' + q)
      .then(setData)
      .catch((e) => {
        message.error(e.message)
        setData({ items: [], total: 0, summary: [] })
      })
  }, [filters, page, message])

  // Đổi một bộ lọc → về trang 1. Bấm dấu x để bỏ lọc thì value = undefined / null.
  const change = (key) => (value) => {
    setFilters((f) => ({ ...f, [key]: value ?? null }))
    setPage(1)
  }

  return (
    <>
      <Typography.Title level={3}>Đánh giá</Typography.Title>
      <Space wrap style={{ marginBottom: 16 }}>
        <Select allowClear showSearch optionFilterProp="label" placeholder="Nhân viên" style={{ width: 220 }} options={responders} onChange={change('responderId')} />
        <Select allowClear placeholder="Số sao" style={{ width: 120 }} options={RATING_OPTIONS} onChange={change('rating')} />
        <DatePicker.RangePicker format="DD/MM/YYYY" onChange={change('range')} />
      </Space>

      <Typography.Title level={5}>Điểm trung bình từng nhân viên</Typography.Title>
      <Table
        rowKey="responderId"
        size="small"
        loading={data === null}
        columns={SUMMARY_COLUMNS}
        dataSource={data?.summary ?? []}
        pagination={false}
        style={{ marginBottom: 24 }}
        locale={{ emptyText: 'Chưa có đánh giá' }}
      />

      <Typography.Title level={5}>Danh sách đánh giá</Typography.Title>
      <Table
        rowKey="id"
        loading={data === null}
        columns={REVIEW_COLUMNS}
        dataSource={data?.items ?? []}
        pagination={{ current: page, pageSize: PAGE_SIZE, total: data?.total ?? 0, onChange: setPage, showSizeChanger: false }}
        locale={{ emptyText: 'Chưa có đánh giá' }}
      />
    </>
  )
}
