// SCR-C21 — Uống thuốc (nhắc uống thuốc) — nhân viên theo dõi
//
// Trang chỉ để xem: hôm nay ai đã uống, ai bỏ liều. Thấy "Bỏ liều" thì bấm số điện thoại để gọi.
//
// Gọi API nào:
//   Mở trang, đổi ô lọc, đổi trang, bấm "Tải lại" → #101 GET /monitor/medication-logs?date=&status=&elderId=&page=&size=
//   Danh sách tên trong ô lọc "Người cao tuổi"    → #51  GET /monitor/elders
//
// Máy chủ chỉ trả người cao tuổi giao cho mình hoặc chưa giao cho ai.
import { App, Button, DatePicker, Select, Space, Table, Tag, Typography } from 'antd'
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router'
import { callApi } from '../../api.js'
import { DOSE_LABELS, formatTime } from '../../labels.js'

const PAGE_SIZE = 20 // số dòng mỗi trang
const STATUS_COLORS = { PENDING: 'gold', TAKEN: 'green', MISSED: 'red' }
const STATUS_OPTIONS = [
  { value: 'PENDING', label: DOSE_LABELS.PENDING },
  { value: 'TAKEN', label: DOSE_LABELS.TAKEN },
  { value: 'MISSED', label: DOSE_LABELS.MISSED },
]

export default function C21MedicationsPage() {
  // ---------- Các ô lọc ----------
  const [date, setDate] = useState('') // "2026-12-24", để trống = hôm nay
  const [status, setStatus] = useState('') // PENDING, TAKEN, MISSED, để trống = tất cả
  const [elderId, setElderId] = useState('') // để trống = mọi người
  const [page, setPage] = useState(1)
  const [reloadCount, setReloadCount] = useState(0) // bấm "Tải lại" thì tăng 1 → bảng tải lại

  // ---------- Dữ liệu máy chủ trả về ----------
  const [loading, setLoading] = useState(true)
  const [doses, setDoses] = useState([]) // các liều của trang đang xem
  const [total, setTotal] = useState(0) // tổng số liều của mọi trang
  const [elders, setElders] = useState([]) // tên cho ô lọc "Người cao tuổi"

  const { message } = App.useApp()
  const navigate = useNavigate()

  // Chạy một lần khi mở trang: lấy danh sách người cao tuổi cho ô lọc
  useEffect(() => {
    callApi('GET', '/monitor/elders')
      .then((list) => setElders(list))
      .catch((error) => message.error(error.message))
  }, [message])

  // Tải bảng. Tự chạy lại mỗi khi một giá trị trong [ ... ] ở cuối thay đổi.
  useEffect(() => {
    let old = false // true = người dùng đã đổi ô lọc khác → bỏ kết quả của lần gọi này
    const query = new URLSearchParams({ date, status, elderId, page, size: PAGE_SIZE })
    callApi('GET', '/monitor/medication-logs?' + query)
      .then((result) => {
        if (old) return
        setDoses(result.items)
        setTotal(result.total)
        setLoading(false)
      })
      .catch((error) => {
        if (old) return
        message.error(error.message)
        setDoses([]) // lỗi thì để bảng trống, không giữ số liệu cũ
        setTotal(0)
        setLoading(false)
      })
    return () => {
      old = true
    }
  }, [date, status, elderId, page, reloadCount, message])

  // ---------- Đổi ô lọc: hiện vòng xoay, về trang 1 ----------

  function changeDate(day) {
    setLoading(true)
    setPage(1)
    setDate(day ? day.format('YYYY-MM-DD') : '') // bấm dấu x để xóa ngày → day là null
  }

  function changeStatus(value) {
    setLoading(true)
    setPage(1)
    setStatus(value || '')
  }

  function changeElder(value) {
    setLoading(true)
    setPage(1)
    setElderId(value || '')
  }

  function changePage(newPage) {
    setLoading(true)
    setPage(newPage)
  }

  function reload() {
    setLoading(true)
    setReloadCount(reloadCount + 1)
  }

  // ---------- Các cột của bảng (dose = một liều) ----------
  const columns = [
    { title: 'Giờ uống', render: (dose) => formatTime(dose.scheduledAt) },
    {
      title: 'Người cao tuổi',
      render: (dose) => (
        <>
          <a onClick={() => navigate('/monitor/elders/' + dose.elderId)}>{dose.elderName}</a>
          <br />
          <a href={'tel:' + dose.elderPhone}>{dose.elderPhone}</a>
        </>
      ),
    },
    { title: 'Thuốc', render: (dose) => dose.name + ' · ' + dose.dose },
    { title: 'Trạng thái', render: (dose) => <Tag color={STATUS_COLORS[dose.status]}>{DOSE_LABELS[dose.status]}</Tag> },
    { title: 'Uống lúc', render: (dose) => formatTime(dose.takenAt) },
    {
      title: 'Người thân',
      render: (dose) => (
        <>
          {dose.familyName}
          <br />
          <a href={'tel:' + dose.familyPhone}>{dose.familyPhone}</a>
        </>
      ),
    },
  ]

  return (
    <>
      <Typography.Title level={3}>Uống thuốc</Typography.Title>

      <Space wrap style={{ marginBottom: 16 }}>
        <DatePicker placeholder="Hôm nay" format="DD/MM/YYYY" onChange={changeDate} />
        <Select allowClear placeholder="Trạng thái" style={{ width: 160 }} options={STATUS_OPTIONS} onChange={changeStatus} />
        <Select
          allowClear
          showSearch // gõ tên để tìm
          optionFilterProp="label"
          placeholder="Người cao tuổi"
          style={{ width: 200 }}
          options={elders.map((elder) => ({ value: elder.id, label: elder.fullName }))}
          onChange={changeElder}
        />
        <Button onClick={reload}>Tải lại</Button>
      </Space>

      <Table
        rowKey="id"
        loading={loading}
        columns={columns}
        dataSource={doses}
        pagination={{ current: page, pageSize: PAGE_SIZE, total, onChange: changePage, showSizeChanger: false }}
        locale={{ emptyText: 'Không có liều thuốc nào' }}
      />
    </>
  )
}
