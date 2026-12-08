// SCR-C14 — Báo cáo thống kê (FR-65) — Admin
// API: #75 GET /admin/stats?from=&to= (mặc định 30 ngày) · #76 GET /admin/stats/export?type=payments|incidents|missions (CSV)
// Biểu đồ cột chồng tự vẽ bằng div (không thêm thư viện). Màu: 4 ô đầu bảng màu phân loại của skill dataviz, đã chạy
// validate_palette (đạt; vài màu dưới 3:1 so với nền trắng → mỗi biểu đồ có chế độ "Bảng" để đọc số).
import { App, Button, Card, Col, DatePicker, Dropdown, Row, Segmented, Space, Statistic, Table, Typography } from 'antd'
import { useEffect, useState } from 'react'
import { callApi } from '../../api.js'
import { RESULT_LABELS, SOURCE_LABELS, TIER_LABELS } from '../../labels.js'

const COLORS = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac']
const money = (v) => v.toLocaleString('vi-VN') + ' đ'
const minutes = (sec) => (sec === null ? '—' : sec < 60 ? `${sec} giây` : `${Math.round(sec / 60)} phút`)
const percent = (r) => (r === null ? '—' : `${Math.round(r * 100)}%`)

// Cột chồng: rows = [{ label, values: { key: số } }], series = [{ key, label }]. Rê chuột lên đoạn → số liệu.
function StackedBars({ rows, series, format = String }) {
  const max = Math.max(1, ...rows.map((r) => series.reduce((a, s) => a + (r.values[s.key] || 0), 0)))
  const col = { flex: 1, minWidth: 6, maxWidth: rows.length <= 10 ? 80 : 48 }
  return (
    <>
      <Space wrap size="middle" style={{ marginBottom: 8 }}>
        {series.map((s, i) => (
          <Space key={s.key} size={4} style={{ whiteSpace: 'nowrap' }}>
            <span style={{ display: 'inline-block', width: 10, height: 10, borderRadius: 2, background: COLORS[i] }} />
            <span>{s.label}</span>
          </Space>
        ))}
      </Space>
      <div style={{ display: 'flex', alignItems: 'flex-end', gap: 4, height: 180, borderBottom: '1px solid #d9d9d9' }}>
        {rows.map((r) => {
          const top = series.findLast((s) => r.values[s.key])?.key // chỉ đoạn trên cùng bo góc
          return (
            <div key={r.label} style={{ ...col, display: 'flex', flexDirection: 'column-reverse', gap: 2 }}>
              {series.map((s, i) =>
                r.values[s.key] ? (
                  <div
                    key={s.key}
                    title={`${r.label} · ${s.label}: ${format(r.values[s.key])}`}
                    style={{ height: (r.values[s.key] / max) * 170, background: COLORS[i], borderRadius: s.key === top ? '4px 4px 0 0' : 0 }}
                  />
                ) : null,
              )}
            </div>
          )
        })}
      </div>
      <div style={{ display: 'flex', gap: 4, fontSize: 12, color: '#5B6570' }}>
        {rows.map((r, i) => (
          // Nhiều cột (theo ngày) thì chỉ ghi nhãn cách quãng cho khỏi chồng chữ
          <div key={r.label} style={{ ...col, textAlign: 'center', whiteSpace: 'nowrap' }}>
            {rows.length <= 10 || i % Math.ceil(rows.length / 8) === 0 ? r.label : ''}
          </div>
        ))}
      </div>
    </>
  )
}

// Thẻ có công tắc Biểu đồ / Bảng (bảng = cách đọc số liệu không phụ thuộc màu)
function ChartCard({ title, rows, series, format, empty }) {
  const [view, setView] = useState('chart')
  const columns = [
    { title: '', dataIndex: 'label' },
    ...series.map((s) => ({ title: s.label, render: (_, r) => format(r.values[s.key] || 0) })),
  ]
  return (
    <Card title={title} extra={<Segmented size="small" value={view} onChange={setView} options={[{ value: 'chart', label: 'Biểu đồ' }, { value: 'table', label: 'Bảng' }]} />}>
      {rows.length === 0 ? (
        <Typography.Text type="secondary">{empty}</Typography.Text>
      ) : view === 'chart' ? (
        <StackedBars rows={rows} series={series} format={format} />
      ) : (
        <Table size="small" rowKey="label" columns={columns} dataSource={rows} pagination={false} scroll={{ y: 240 }} />
      )}
    </Card>
  )
}

// Mọi ngày trong kỳ (giờ VN), ngày không có doanh thu = 0 → trục thời gian đều (#75 chỉ trả ngày có tiền)
function everyDay(s) {
  const paid = new Map(s.revenue.byDay.map((d) => [d.date, d]))
  const vn = (t) => new Date(new Date(t).getTime() + 7 * 3600e3).toISOString().slice(0, 10)
  const out = []
  for (let t = new Date(vn(s.from)).getTime(); t <= new Date(vn(s.to)).getTime(); t += 86400e3) {
    const date = new Date(t).toISOString().slice(0, 10)
    out.push({ label: date.slice(8, 10) + '/' + date.slice(5, 7), values: paid.get(date) ?? {} })
  }
  return out
}

export default function C14StatsPage() {
  const [range, setRange] = useState(null) // null = 30 ngày gần nhất (mặc định ở server)
  const [stats, setStats] = useState(null)
  const { message } = App.useApp()

  const query = () => (range ? `from=${range[0].startOf('day').toISOString()}&to=${range[1].endOf('day').toISOString()}` : '')

  useEffect(() => {
    callApi('GET', '/admin/stats?' + query())
      .then(setStats)
      .catch((e) => message.error(e.message))
    // eslint-disable-next-line react-hooks/exhaustive-deps -- query() chỉ phụ thuộc range
  }, [range, message])

  // #76 trả tệp CSV, không phải JSON → tự fetch rồi tải về
  async function exportCsv({ key }) {
    const res = await fetch(`/api/v1/admin/stats/export?type=${key}&${query()}`, {
      headers: { Authorization: 'Bearer ' + localStorage.getItem('token') },
    })
    if (!res.ok) return message.error('Không xuất được tệp')
    const name = /filename="(.+)"/.exec(res.headers.get('Content-Disposition'))?.[1] || `${key}.csv`
    const a = document.createElement('a')
    a.href = URL.createObjectURL(await res.blob())
    a.download = name
    a.click()
    URL.revokeObjectURL(a.href)
  }

  const s = stats
  const days = s ? everyDay(s) : []
  const sourceRows = s ? Object.entries(s.incidents.bySourceResult).map(([src, values]) => ({ label: SOURCE_LABELS[src], values })) : []
  const resultSeries = [...Object.keys(RESULT_LABELS), 'OPEN'].map((key) => ({ key, label: RESULT_LABELS[key] ?? 'Chưa đóng' }))
  const timeRows = s
    ? [
        { key: 'start', label: 'Tạo → nhận xử lý', ...s.timeToStart },
        { key: 'close', label: 'Tạo → đóng', ...s.timeToClose },
        { key: 'mission', label: 'Giao nhiệm vụ → hoàn tất', avgSec: s.missions.avgCompleteSec, p90Sec: s.missions.p90CompleteSec },
      ]
    : []

  return (
    <>
      <Typography.Title level={3}>Báo cáo thống kê</Typography.Title>
      <Space style={{ marginBottom: 16 }}>
        <DatePicker.RangePicker format="DD/MM/YYYY" placeholder={['30 ngày gần nhất', '']} onChange={setRange} />
        <Dropdown
          menu={{
            onClick: exportCsv,
            items: [
              { key: 'payments', label: 'Thanh toán' },
              { key: 'incidents', label: 'Sự cố' },
              { key: 'missions', label: 'Nhiệm vụ cứu hộ' },
            ],
          }}
        >
          <Button>Xuất CSV</Button>
        </Dropdown>
      </Space>

      {!s ? (
        <Card loading />
      ) : (
        <Space direction="vertical" size="middle" style={{ width: '100%' }}>
          <Row gutter={[16, 16]}>
            <Col xs={12} lg={4}><Card><Statistic title="Người thân" value={s.families} /></Card></Col>
            <Col xs={12} lg={4}><Card><Statistic title="Người cao tuổi" value={s.elders} /></Card></Col>
            <Col xs={12} lg={4}><Card><Statistic title="Gói Basic đang hiệu lực" value={s.activePlans.BASIC} /></Card></Col>
            <Col xs={12} lg={4}><Card><Statistic title="Gói Advanced đang hiệu lực" value={s.activePlans.ADVANCED} /></Card></Col>
            <Col xs={24} lg={8}>
              <Card>
                <Statistic title="Doanh thu trong kỳ" value={money(s.revenue.total)} />
                <Typography.Text type="secondary">
                  VNPay {money(s.revenue.byProvider.VNPAY)} · MoMo {money(s.revenue.byProvider.MOMO)}
                </Typography.Text>
              </Card>
            </Col>
          </Row>

          <ChartCard
            title="Doanh thu theo ngày"
            rows={days}
            series={['BASIC', 'ADVANCED'].map((t) => ({ key: t, label: TIER_LABELS[t] }))}
            format={money}
            empty="Chưa có doanh thu trong kỳ"
          />

          <ChartCard title={`Sự cố theo nguồn và kết quả (${s.incidents.total})`} rows={sourceRows} series={resultSeries} format={String} empty="Chưa có sự cố trong kỳ" />

          <Row gutter={16}>
            <Col xs={24} lg={12}>
              <Card title="Thời gian xử lý">
                <Table
                  size="small"
                  rowKey="key"
                  pagination={false}
                  dataSource={timeRows}
                  columns={[
                    { title: '', dataIndex: 'label' },
                    { title: 'Trung bình', dataIndex: 'avgSec', render: minutes },
                    { title: 'P90', dataIndex: 'p90Sec', render: minutes },
                  ]}
                />
              </Card>
            </Col>
            <Col xs={24} lg={12}>
              <Card title="Tỷ lệ & nhiệm vụ">
                <Row gutter={16}>
                  <Col span={12}><Statistic title="Đóng — không cần xử lý (báo nhầm)" value={percent(s.incidents.noActionRate)} /></Col>
                  <Col span={12}><Statistic title="Người thân tự xử lý" value={percent(s.incidents.familyHandledRate)} /></Col>
                  <Col span={8} style={{ marginTop: 16 }}><Statistic title="Nhiệm vụ cứu hộ" value={s.missions.count} /></Col>
                  <Col span={8} style={{ marginTop: 16 }}><Statistic title="Hoàn tất" value={s.missions.completed} /></Col>
                  <Col span={8} style={{ marginTop: 16 }}><Statistic title="Bị hủy" value={s.missions.cancelled} /></Col>
                </Row>
              </Card>
            </Col>
          </Row>
        </Space>
      )}
    </>
  )
}
