// SCR-C21 — Tình hình uống thuốc (nhắc uống thuốc) — NV theo dõi
// API: #101 GET /monitor/medication-logs?date=&status=&elderId=&page=&size= · #51 GET /monitor/elders (bộ lọc NCT).
//
// Luồng chính:
//   Bước 1: Mở trang → các liều của hôm nay, mới nhất trước (NCT giao cho mình hoặc chưa giao cho ai — server lọc quyền).
//   Bước 2: Đổi ngày / trạng thái / NCT → tải lại từ trang 1.
//   Bước 3: Thấy "Bỏ liều" → bấm số điện thoại để gọi NCT hoặc người thân.
import { App, Button, DatePicker, Select, Space, Table, Tag, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router'
import { callApi } from '../../api.js'
import { DOSE_LABELS, formatTime } from '../../labels.js'

const PAGE_SIZE = 20
const DOSE_COLORS = { PENDING: 'gold', TAKEN: 'green', MISSED: 'red' }

const phoneLink = (phone) => (phone ? <a href={`tel:${phone}`}>{phone}</a> : '—')

export default function C21MedicationsPage() {
  const [filters, setFilters] = useState({ date: null, status: null, elderId: null }) // date null = hôm nay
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

  const load = useCallback(() => {
    const q = new URLSearchParams({ page, size: PAGE_SIZE })
    for (const [key, value] of Object.entries(filters)) if (value) q.set(key, value)
    callApi('GET', '/monitor/medication-logs?' + q)
      .then(setData)
      .catch((e) => {
        message.error(e.message) // bấm "Tải lại" để thử lại
        setData({ items: [], total: 0 })
      })
  }, [filters, page, message])
  useEffect(load, [load])

  const change = (key) => (value) => {
    setFilters((f) => ({ ...f, [key]: value ?? null }))
    setPage(1)
    setData(null)
  }

  const columns = [
    { title: 'Giờ uống', dataIndex: 'scheduledAt', render: formatTime, width: 150 },
    { title: 'Người cao tuổi', dataIndex: 'elderName', render: (name, l) => <a onClick={() => navigate(`/monitor/elders/${l.elderId}`)}>{name}</a> },
    { title: 'Thuốc', render: (_, l) => `${l.name} · ${l.dose}` },
    { title: 'Trạng thái', dataIndex: 'status', render: (s) => <Tag color={DOSE_COLORS[s]}>{DOSE_LABELS[s]}</Tag> },
    { title: 'Uống lúc', dataIndex: 'takenAt', render: formatTime, width: 150 },
    { title: 'SĐT người cao tuổi', dataIndex: 'elderPhone', render: phoneLink },
    { title: 'Người thân', render: (_, l) => <>{l.familyName ?? '—'} · {phoneLink(l.familyPhone)}</> },
  ]

  return (
    <>
      <Typography.Title level={3}>Uống thuốc</Typography.Title>
      <Space wrap style={{ marginBottom: 16 }}>
        <DatePicker placeholder="Hôm nay" format="DD/MM/YYYY" onChange={(d) => change('date')(d?.format('YYYY-MM-DD'))} />
        <Select allowClear placeholder="Trạng thái" style={{ width: 160 }} options={Object.entries(DOSE_LABELS).map(([value, label]) => ({ value, label }))} onChange={change('status')} />
        <Select allowClear showSearch optionFilterProp="label" placeholder="Người cao tuổi" style={{ width: 200 }} options={elders} onChange={change('elderId')} />
        <Button onClick={load}>Tải lại</Button>
      </Space>
      <Table
        rowKey="id"
        loading={data === null}
        columns={columns}
        dataSource={data?.items ?? []}
        scroll={{ x: 'max-content' }}
        pagination={{ current: page, pageSize: PAGE_SIZE, total: data?.total ?? 0, onChange: setPage, showSizeChanger: false }}
        locale={{ emptyText: 'Không có liều thuốc nào' }}
      />
    </>
  )
}
