// SCR-C17 — Giao dịch — chỉ Admin
// API: #116 GET /admin/payments?q=&status=&provider=&from=&to=&page=&size= → { items, page, size, total, paidTotal }
// Chỉ xem: không sửa, không hoàn tiền. Không có thông tin sức khỏe.
//
// Luồng chính:
//   Bước 1: Mở trang → tải 20 đơn mới nhất của mọi người mua.
//   Bước 2: Đổi một ô lọc → về trang 1, tải lại. Backend lọc và tính luôn tổng tiền.
//   Bước 3: "Đã thu" = tổng tiền các đơn "Đã thanh toán" theo bộ lọc (cả các trang khác), không phải tổng của trang đang xem.
import { App, DatePicker, Input, Select, Space, Table, Tag, Typography } from 'antd'
import { useEffect, useState } from 'react'
import { callApi } from '../../api.js'
import { PAYMENT_STATUS_LABELS, PROVIDER_LABELS, TIER_LABELS, formatMoney, formatTime } from '../../labels.js'

const PAGE_SIZE = 20
const STATUS_COLORS = { PENDING: 'orange', PAID: 'green', FAILED: 'red', EXPIRED: 'default' }
// { PAID: 'Đã thanh toán' } → [{ value: 'PAID', label: 'Đã thanh toán' }] cho ô chọn
const toOptions = (labels) => Object.entries(labels).map(([value, label]) => ({ value, label }))

// Các cột của bảng. dataIndex = tên trường backend trả về · render = cách vẽ ô đó (p = cả đơn)
const COLUMNS = [
  { title: 'Mã đơn', dataIndex: 'orderId', render: (id) => <Typography.Text copyable>{id}</Typography.Text> },
  {
    title: 'Người mua',
    dataIndex: 'buyerName',
    render: (name, p) => (
      <>
        {name ?? '—'}
        <br />
        <Typography.Text type="secondary">{p.buyerPhone ?? '—'}</Typography.Text>
      </>
    ),
  },
  {
    title: 'Gói',
    dataIndex: 'packageName',
    render: (name, p) => (
      <>
        {name ?? '—'}
        <br />
        <Typography.Text type="secondary">
          {TIER_LABELS[p.tier] ?? '—'} · {p.durationDays ?? '—'} ngày
        </Typography.Text>
      </>
    ),
  },
  { title: 'Phải trả', dataIndex: 'amount', align: 'right', render: (v) => <b>{formatMoney(v)}</b> },
  { title: 'Trạng thái', dataIndex: 'status', render: (s) => <Tag color={STATUS_COLORS[s]}>{PAYMENT_STATUS_LABELS[s]}</Tag> },
  { title: 'Tạo lúc', dataIndex: 'createdAt', render: formatTime },
  { title: 'Trả lúc', dataIndex: 'paidAt', render: formatTime },
  { title: 'Người cao tuổi', dataIndex: 'elderName', render: (name) => name ?? '—' },
  { title: 'Cổng', dataIndex: 'provider', render: (v) => PROVIDER_LABELS[v] },
  { title: 'Giá gốc', dataIndex: 'originalAmount', align: 'right', render: formatMoney },
  {
    title: 'Giảm',
    dataIndex: 'discount',
    align: 'right',
    render: (discount, p) =>
      discount > 0 ? (
        <>
          -{formatMoney(discount)}
          <br />
          <Typography.Text type="secondary">{p.voucherCode}</Typography.Text>
        </>
      ) : (
        '—'
      ),
  },
]

export default function C17PaymentsPage() {
  const [filters, setFilters] = useState({ q: null, status: null, provider: null, range: null })
  const [page, setPage] = useState(1)
  const [data, setData] = useState(null) // null = đang tải
  const { message } = App.useApp()

  // Tải lại mỗi khi đổi bộ lọc hoặc đổi trang
  useEffect(() => {
    const query = new URLSearchParams({ page, size: PAGE_SIZE })
    if (filters.q) query.set('q', filters.q)
    if (filters.status) query.set('status', filters.status)
    if (filters.provider) query.set('provider', filters.provider)
    if (filters.range) {
      query.set('from', filters.range[0].startOf('day').toISOString())
      query.set('to', filters.range[1].endOf('day').toISOString())
    }

    // Đổi bộ lọc nhanh thì có thể 2 lần gọi cùng chờ. old = true: lần gọi này đã cũ → bỏ kết quả, khỏi đè lên kết quả mới.
    let old = false
    callApi('GET', '/admin/payments?' + query)
      .then((result) => {
        if (!old) setData(result)
      })
      .catch((error) => {
        if (old) return
        message.error(error.message)
        setData({ items: [], total: 0, paidTotal: 0 })
      })
    // React chạy hàm này ngay trước lần gọi kế tiếp
    return () => {
      old = true
    }
  }, [filters, page, message])

  // Đổi một ô lọc → về trang 1. VD: changeFilter('status', 'PAID')
  function changeFilter(name, value) {
    setData(null)
    setFilters({ ...filters, [name]: value || null }) // giữ các ô khác, chỉ thay ô này
    setPage(1)
  }

  function changePage(newPage) {
    setData(null)
    setPage(newPage)
  }

  return (
    <>
      <Typography.Title level={3}>Giao dịch</Typography.Title>
      <Space wrap style={{ marginBottom: 16 }}>
        <Input.Search
          allowClear
          placeholder="Tìm mã đơn, SĐT hoặc tên người mua"
          style={{ width: 300 }}
          onSearch={(text) => changeFilter('q', text.trim())}
        />
        <Select
          allowClear
          placeholder="Trạng thái"
          style={{ width: 170 }}
          options={toOptions(PAYMENT_STATUS_LABELS)}
          onChange={(status) => changeFilter('status', status)}
        />
        <Select
          allowClear
          placeholder="Cổng thanh toán"
          style={{ width: 160 }}
          options={toOptions(PROVIDER_LABELS)}
          onChange={(provider) => changeFilter('provider', provider)}
        />
        <DatePicker.RangePicker format="DD/MM/YYYY" placeholder={['Từ ngày', 'Đến ngày']} onChange={(range) => changeFilter('range', range)} />
      </Space>

      <Typography.Paragraph>
        Đã thu: <b>{data ? formatMoney(data.paidTotal) : '…'}</b>{' '}
        <Typography.Text type="secondary">(các đơn đã thanh toán theo bộ lọc) · {data ? data.total : '…'} giao dịch</Typography.Text>
      </Typography.Paragraph>

      <Table
        rowKey="id"
        loading={data === null}
        columns={COLUMNS}
        dataSource={data?.items ?? []}
        scroll={{ x: 'max-content' }}
        pagination={{ current: page, pageSize: PAGE_SIZE, total: data?.total ?? 0, onChange: changePage, showSizeChanger: false }}
        locale={{ emptyText: 'Không có giao dịch nào' }}
      />
    </>
  )
}
