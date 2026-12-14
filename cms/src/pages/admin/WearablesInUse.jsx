// SCR-C12 — Thiết bị → Vòng tay → Đang dùng (Admin): mọi NCT đang có vòng gán — đang đeo / đang tháo / chưa có dữ liệu.
// API: GET /admin/not-worn (danh sách) · GET /admin/not-worn/:elderId/heart-rate (biểu đồ khi mở rộng dòng)
// Tháo vòng quá 12 giờ → hệ thống TỰ cảnh báo Admin (thông báo nổi — WearableAlert, dòng tô đỏ lên đầu, số đỏ ở mục Thiết bị);
// vẫn chưa đeo thì cứ 12 giờ cảnh báo lại; cột Tình trạng hiện đã cảnh báo lúc nào / mấy lần. NCT đeo lại → "Đang đeo".
// Không gửi người thân / máy NCT. Gồm cả vòng "Chờ kiểm tra" (không có tín hiệu quá 24 giờ, vẫn gắn NCT — lên đầu, số đỏ);
// báo nhân viên trực / đổi trạng thái vòng làm ở tab Kho vòng tay (menu Xử lý). Tự tải lại khi socket báo 'wearable.updated'.
// Mở rộng dòng: thông tin NCT + thiết bị đeo liên kết + biểu đồ nhịp tim 24 giờ (đang tháo: trước lúc tháo; còn lại: tới lần
// cuối có dữ liệu) — chủ dự án cho Admin xem biểu đồ này (ngoại lệ NFR-16). Tải lại mỗi 60 giây và khi socket báo 'wearable.notWorn'.
import { Alert, App, Col, Descriptions, Empty, Row, Space, Spin, Table, Tag, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { callApi } from '../../api.js'
import { formatTime } from '../../labels.js'
import { useSocketEvent } from '../../socket.js'
import HeartRateChart from '../monitor/HeartRateChart.jsx'
import PlanTag from '../../PlanTag.jsx'

const BAND_STATE = { ONLINE: ['Đang kết nối', 'green'], OFFLINE: ['Mất kết nối', 'red'], NEVER: ['Chưa kết nối', 'default'] }
const GENDER = { MALE: 'Nam', FEMALE: 'Nữ', OTHER: 'Khác' }
const WEAR = { WORN: ['Đang đeo', 'green'], NOT_WORN: ['Đang tháo', 'orange'], UNKNOWN: ['Chưa có dữ liệu', 'default'] }

// "14 giờ" / "2 ngày 3 giờ"
function duration(hours) {
  if (hours < 1) return 'dưới 1 giờ'
  const d = Math.floor(hours / 24)
  const h = hours % 24
  return d ? `${d} ngày${h ? ` ${h} giờ` : ''}` : `${h} giờ`
}

const tel = (phone) => (phone ? <a href={`tel:${phone}`}>{phone}</a> : <Typography.Text type="secondary">Chưa có SĐT</Typography.Text>)
// "82 tuổi · Nữ"
const ageLine = (e) => [e.age != null && `${e.age} tuổi`, GENDER[e.gender]].filter(Boolean).join(' · ')
const stateTag = (s) => <Tag color={BAND_STATE[s][1]}>{BAND_STATE[s][0]}</Tag>

// Thông tin NCT + thiết bị đeo liên kết (vòng tay và máy NCT nhận dữ liệu từ vòng) — không có hồ sơ y tế
function ElderAndDevice({ item }) {
  const { elder: e, wearable: w } = item
  return (
    <Row gutter={16}>
      <Col xs={24} lg={12}>
        <Descriptions title="Người cao tuổi" bordered size="small" column={1}>
          <Descriptions.Item label="Họ tên">{e.fullName}</Descriptions.Item>
          <Descriptions.Item label="Tuổi / giới tính">{ageLine(e) || '—'}</Descriptions.Item>
          <Descriptions.Item label="SĐT">{tel(e.phone)}</Descriptions.Item>
          <Descriptions.Item label="Địa chỉ">{e.address}</Descriptions.Item>
          <Descriptions.Item label="Người thân">
            {item.family.fullName ?? '—'} · {tel(item.family.phone)}
          </Descriptions.Item>
          <Descriptions.Item label="NV phụ trách">{item.monitor?.fullName ?? <Tag color="orange">Chưa phân công</Tag>}</Descriptions.Item>
          <Descriptions.Item label="Gói dịch vụ">
            <PlanTag plan={e.plan} />
          </Descriptions.Item>
        </Descriptions>
      </Col>
      <Col xs={24} lg={12}>
        <Descriptions title="Thiết bị đeo liên kết" bordered size="small" column={1}>
          <Descriptions.Item label="Mã vòng">{w.code}</Descriptions.Item>
          <Descriptions.Item label="Model">{w.model}</Descriptions.Item>
          <Descriptions.Item label="Ghép cho NCT">{w.pairedAt ? formatTime(w.pairedAt) : 'Không rõ (ghép trước khi có nhật ký)'}</Descriptions.Item>
          <Descriptions.Item label="Kết nối">{stateTag(w.state)}</Descriptions.Item>
          <Descriptions.Item label="Đeo vòng">
            <Tag color={WEAR[item.wear][1]}>{WEAR[item.wear][0]}</Tag>
          </Descriptions.Item>
          <Descriptions.Item label="Pin">{w.battery == null ? '—' : `${w.battery}%`}</Descriptions.Item>
          <Descriptions.Item label="Lần cuối có dữ liệu">{w.lastSeenAt ? formatTime(w.lastSeenAt) : 'Chưa có'}</Descriptions.Item>
          <Descriptions.Item label="Máy NCT (nhận BLE)">
            {e.device ? (
              <>
                {stateTag(e.device.state)} lần cuối {formatTime(e.device.lastSeenAt)}
              </>
            ) : (
              <Typography.Text type="secondary">Chưa gắn máy</Typography.Text>
            )}
          </Descriptions.Item>
        </Descriptions>
      </Col>
    </Row>
  )
}

// Phần mở rộng của dòng: thông tin NCT + vòng, biểu đồ nhịp tim 24 giờ
function RowDetail({ item }) {
  const [chart, setChart] = useState(null)
  const [error, setError] = useState(null)
  useEffect(() => {
    callApi('GET', `/admin/not-worn/${item.elder.id}/heart-rate`)
      .then(setChart)
      .catch((e) => setError(e.message))
  }, [item.elder.id])

  return (
    <Space direction="vertical" style={{ width: '100%' }} size={16}>
      <ElderAndDevice item={item} />
      <div>
        <Typography.Text strong>{chart?.beforeRemoval ? 'Nhịp tim 24 giờ trước khi tháo vòng' : 'Nhịp tim 24 giờ gần nhất'}</Typography.Text>
        {chart && (
          <Typography.Text type="secondary">
            {' '}
            ({formatTime(chart.from)} – {formatTime(chart.to)}
            {chart.outOfRangeCount > 0 && `, ${chart.outOfRangeCount} lần đo ngoài ngưỡng ${chart.low}–${chart.high}`})
          </Typography.Text>
        )}
        {error ? (
          <Alert type="warning" message={error} />
        ) : !chart ? (
          <div>
            <Spin />
          </div>
        ) : chart.points.length === 0 ? (
          <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="Không có số đo trong khoảng này" />
        ) : (
          <div style={{ maxWidth: 720 }}>
            <HeartRateChart points={chart.points} low={chart.low} high={chart.high} />
          </div>
        )}
      </div>
    </Space>
  )
}

export default function WearablesInUse() {
  const [data, setData] = useState(null)
  const { message } = App.useApp()

  const load = useCallback(() => {
    callApi('GET', '/admin/not-worn')
      .then(setData)
      .catch((e) => message.error(e.message))
  }, [message])

  useEffect(() => {
    load()
    const timer = setInterval(load, 60000)
    return () => clearInterval(timer)
  }, [load])
  useSocketEvent('wearable.notWorn', load)
  useSocketEvent('wearable.updated', load) // vòng đổi trạng thái (job chờ kiểm tra, nhân viên cập nhật, Admin)

  const hours = data?.alertHours ?? 12
  const columns = [
    {
      title: 'Người cao tuổi',
      render: (_, i) => (
        <>
          <b>{i.elder.fullName}</b>
          <br />
          <Typography.Text type="secondary">{ageLine(i.elder)}</Typography.Text>
          <div>
            <PlanTag plan={i.elder.plan} />
          </div>
        </>
      ),
    },
    { title: 'NV phụ trách', render: (_, i) => i.monitor?.fullName ?? <Tag color="orange">Chưa phân công</Tag> },
    {
      title: 'Đeo vòng',
      render: (_, i) => {
        if (i.wear === 'WORN') return <Tag color="green">Đang đeo</Tag>
        if (i.wear === 'UNKNOWN') return <Tag>Chưa có dữ liệu</Tag>
        if (!i.notWornSince) return <Tag color="orange">Đang tháo</Tag>
        return (
          <>
            <Tag color={i.overdue ? 'red' : 'orange'}>Tháo {duration(i.notWornHours)}</Tag>
            <br />
            <Typography.Text type="secondary">từ {formatTime(i.notWornSince)}</Typography.Text>
          </>
        )
      },
    },
    {
      title: 'Số điện thoại',
      render: (_, i) => (
        <Space direction="vertical" size={0}>
          <span>NCT: {tel(i.elder.phone)}</span>
          <span>
            Người thân{i.family.fullName ? ` (${i.family.fullName})` : ''}: {tel(i.family.phone)}
          </span>
        </Space>
      ),
    },
    {
      title: 'Vòng tay',
      render: (_, i) => (
        <>
          <b>{i.wearable.code}</b> {stateTag(i.wearable.state)}
          <br />
          <Typography.Text type="secondary">
            {i.wearable.model} · Pin {i.wearable.battery ?? '—'}%
          </Typography.Text>
          {i.wearable.status === 'PENDING_CHECK' && (
            <div>
              <Tag color="gold">Chờ kiểm tra</Tag>
            </div>
          )}
        </>
      ),
    },
    {
      title: 'Tình trạng',
      render: (_, i) =>
        i.overdue ? (
          <>
            <Tag color="red">Quá {hours} giờ chưa đeo</Tag>
            {i.alertedAt && (
              <div>
                <Typography.Text type="secondary">
                  Hệ thống đã cảnh báo {formatTime(i.alertedAt)}
                  {i.alertCount > 1 && ` (lần ${i.alertCount})`}
                </Typography.Text>
              </div>
            )}
          </>
        ) : i.notWornSince ? (
          <Tag>Chưa quá {hours} giờ</Tag>
        ) : (
          '—'
        ),
    },
  ]

  return (
    <>
      <Alert
        style={{ marginBottom: 16 }}
        type={data?.badge ? 'warning' : 'info'}
        showIcon
        message={
          data?.badge
            ? [
                data.overdueCount && `${data.overdueCount} người cao tuổi không đeo vòng quá ${hours} giờ`,
                data.pendingCheckCount && `${data.pendingCheckCount} vòng chờ kiểm tra (quá ${data.pendingCheckHours} giờ không có tín hiệu)`,
              ]
                .filter(Boolean)
                .join(' · ')
            : 'Không có vòng nào cần chú ý.'
        }
        description={`Tháo vòng quá ${hours} giờ: hệ thống tự cảnh báo Admin, cứ ${hours} giờ nhắc lại. Vòng "Chờ kiểm tra" → tab Kho vòng tay, menu Xử lý → "Báo nhân viên trực".`}
      />
      <Table
        rowKey={(i) => i.elder.id}
        loading={data === null}
        columns={columns}
        dataSource={data?.items ?? []}
        pagination={false}
        rowClassName={(i) => (i.overdue || i.wearable.status === 'PENDING_CHECK' ? 'row-danger' : '')}
        expandable={{ expandedRowRender: (i) => <RowDetail item={i} /> }}
        locale={{ emptyText: 'Chưa có người cao tuổi nào đang dùng vòng tay' }}
      />
    </>
  )
}
