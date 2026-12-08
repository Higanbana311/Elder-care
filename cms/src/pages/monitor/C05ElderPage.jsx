// SCR-C05 — Chi tiết NCT (FR-40, FR-42, FR-11, FR-44) — NV theo dõi
// API: #12 GET /elders/:id (kèm người thân) · #18 GET /elders/:id/medical-records · #29 / #30 nhịp tim (Advanced)
// · #38 GET /incidents?elderId= (sự cố gần đây) · #52 POST /incidents (Tạo sự cố — BP: Real emergency? → Create incident).
// Nhịp tim mới nhất hỏi lại mỗi CFG-04 (10 giây); cả trang tải lại khi có incident.* / elder.updated của NCT này.
// shortcut: lưới camera chỉ hiện trạng thái, chưa có nút "Xem trực tiếp" — thêm khi làm FR-41 (#26).
import { App, Button, Card, Col, Descriptions, Empty, Form, Input, List, Modal, Row, Segmented, Space, Tag, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router'
import { callApi } from '../../api.js'
import { RESULT_LABELS, SOURCE_LABELS, STATUS_LABELS, TIER_LABELS, formatTime } from '../../labels.js'
import { useSocketEvent } from '../../socket.js'

const MEDICAL_LABELS = { CHRONIC: 'Bệnh nền', HISTORY: 'Tiền sử bệnh', ALLERGY: 'Dị ứng', MEDICATION: 'Thuốc đang dùng', OTHER: 'Khác' }
const CAMERA_STATE = { ONLINE: ['Hoạt động', 'green'], OFFLINE: ['Mất kết nối', 'red'], DISABLED: ['Tắt giám sát', 'default'] }
const BAND_STATE = { ONLINE: 'Hoạt động', OFFLINE: 'Mất kết nối', NEVER: 'Chưa kết nối' }
const PRIMARY = '#0B6E79'
const DANGER = '#B3261E'

// Đường nhịp tim trung bình + dải ngưỡng bình thường (SVG, một chuỗi nên không cần chú thích). Rê chuột lên điểm → số liệu.
function HeartRateChart({ points, low, high }) {
  const W = 600
  const H = 180
  const left = 32
  const right = 8
  const minY = Math.min(40, ...points.map((p) => p.min))
  const maxY = Math.max(150, ...points.map((p) => p.max))
  const y = (v) => H - ((v - minY) / (maxY - minY)) * H
  const x = (i) => left + (points.length === 1 ? (W - left - right) / 2 : (i * (W - left - right)) / (points.length - 1))
  const path = points.map((p, i) => `${i ? 'L' : 'M'}${x(i)},${y(p.avg)}`).join(' ')
  return (
    <svg viewBox={`0 0 ${W} ${H + 4}`} width="100%" role="img" aria-label={`Biểu đồ nhịp tim, ${points.length} điểm`}>
      <rect x={left} y={y(high)} width={W - left - right} height={y(low) - y(high)} fill={PRIMARY} opacity={0.08} />
      {[low, high].map((v) => (
        <g key={v}>
          <line x1={left} x2={W - right} y1={y(v)} y2={y(v)} stroke="#D9D9D9" />
          <text x={0} y={y(v) + 4} fontSize={11} fill="#5B6570">
            {v}
          </text>
        </g>
      ))}
      <path d={path} fill="none" stroke={PRIMARY} strokeWidth={2} strokeLinejoin="round" />
      {points.map((p, i) => {
        const out = p.avg < low || p.avg > high
        return (
          <g key={p.time}>
            {/* vùng rê chuột rộng hơn điểm vẽ */}
            <circle cx={x(i)} cy={y(p.avg)} r={8} fill="transparent">
              <title>{`${formatTime(p.time)} · TB ${p.avg} (thấp ${p.min}, cao ${p.max}) lần/phút`}</title>
            </circle>
            {out && <circle cx={x(i)} cy={y(p.avg)} r={4} fill={DANGER} pointerEvents="none" />}
          </g>
        )
      })}
    </svg>
  )
}

function HeartRateCard({ elderId }) {
  const [latest, setLatest] = useState(null)
  const [range, setRange] = useState('1h')
  const [chart, setChart] = useState(null)

  const loadLatest = useCallback(() => {
    callApi('GET', `/elders/${elderId}/heart-rate/latest`).then(setLatest).catch(() => {})
  }, [elderId])

  useEffect(() => {
    loadLatest()
    const timer = setInterval(loadLatest, 10000) // CFG-04
    return () => clearInterval(timer)
  }, [loadLatest])

  useEffect(() => {
    callApi('GET', `/elders/${elderId}/heart-rate?range=${range}`).then(setChart).catch(() => setChart(null))
  }, [elderId, range])

  const connected = latest?.wearable?.state === 'ONLINE'
  return (
    <Card
      title="Nhịp tim"
      style={{ marginBottom: 16 }}
      extra={<Segmented size="small" value={range} onChange={setRange} options={[{ value: '1h', label: '1 giờ' }, { value: '24h', label: '24 giờ' }]} />}
    >
      {latest?.bpm && connected ? (
        <Space align="baseline" size="middle" wrap>
          <Typography.Text style={{ fontSize: 40, fontWeight: 'bold', color: latest.abnormal ? DANGER : PRIMARY }}>{latest.bpm}</Typography.Text>
          <Typography.Text>lần/phút · {formatTime(latest.time)}</Typography.Text>
          {latest.spo2 && <Typography.Text type="secondary">SpO2 {latest.spo2} % · tham khảo</Typography.Text>}
        </Space>
      ) : (
        <Typography.Text type="secondary" style={{ fontSize: 20 }}>
          Chưa có dữ liệu{latest?.wearable ? ` · vòng tay ${BAND_STATE[latest.wearable.state].toLowerCase()}` : ' · chưa ghép vòng tay'}
        </Typography.Text>
      )}
      {chart?.points.length ? (
        <>
          <HeartRateChart points={chart.points} low={chart.low} high={chart.high} />
          <Typography.Text type={chart.outOfRangeCount ? 'danger' : 'secondary'}>
            Ngoài ngưỡng {chart.low}–{chart.high}: {chart.outOfRangeCount} lần
          </Typography.Text>
        </>
      ) : (
        <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="Chưa có dữ liệu trong khoảng này" />
      )}
    </Card>
  )
}

export default function C05ElderPage() {
  const { id } = useParams()
  const [elder, setElder] = useState(null)
  const [records, setRecords] = useState([])
  const [incidents, setIncidents] = useState([])
  const [creating, setCreating] = useState(false)
  const [saving, setSaving] = useState(false)
  const [form] = Form.useForm()
  const { message } = App.useApp()
  const navigate = useNavigate()

  const load = useCallback(async () => {
    try {
      const [e, r, inc] = await Promise.all([
        callApi('GET', `/elders/${id}`),
        callApi('GET', `/elders/${id}/medical-records`),
        callApi('GET', `/incidents?elderId=${id}&size=5`),
      ])
      setElder(e)
      setRecords(r)
      setIncidents(inc.items)
    } catch (err) {
      message.error(err.message)
    }
  }, [id, message])

  useEffect(() => {
    load()
  }, [load])

  // Chỉ tải lại khi sự kiện thuộc NCT đang xem
  const onEvent = useCallback((p) => p.elderId === id && load(), [id, load])
  useSocketEvent('incident.new', onEvent)
  useSocketEvent('incident.updated', onEvent)
  useSocketEvent('elder.updated', onEvent)

  // LUỒNG TẠO SỰ CỐ: nhập ghi chú → POST /incidents (nguồn Nhân viên, nhận xử lý luôn) → C07.
  // NCT vừa có sự cố mở (AI / người khác tạo trước) → mở sự cố đó.
  async function createIncident({ note }) {
    setSaving(true)
    try {
      const inc = await callApi('POST', '/incidents', { elderId: id, note })
      navigate(`/incidents/${inc.id}`)
    } catch (e) {
      const openId = e.details?.find?.((d) => d.incidentId)?.incidentId
      if (openId) {
        message.warning('Người cao tuổi này đang có sự cố mở')
        navigate(`/incidents/${openId}`)
      } else if (e.code === 'VALIDATION_ERROR') {
        form.setFields(e.formErrors())
      } else {
        message.error(e.message)
      }
    }
    setSaving(false)
  }

  if (!elder) return <Card loading />
  const advanced = elder.plan?.tier === 'ADVANCED'
  const open = elder.openIncident

  return (
    <>
      <Space style={{ marginBottom: 16, width: '100%', justifyContent: 'space-between' }} wrap>
        <Typography.Title level={3} style={{ margin: 0 }}>
          {elder.fullName} · {elder.age} tuổi{' '}
          {elder.plan ? <Tag color={advanced ? 'purple' : 'cyan'}>{TIER_LABELS[elder.plan.tier]}</Tag> : <Tag>Hết gói</Tag>}
        </Typography.Title>
        {open ? (
          <Button type="primary" danger onClick={() => navigate(`/incidents/${open.id}`)}>
            Sự cố đang mở: {SOURCE_LABELS[open.source]} · {STATUS_LABELS[open.status]}
          </Button>
        ) : (
          <Button type="primary" onClick={() => setCreating(true)}>
            Tạo sự cố
          </Button>
        )}
      </Space>

      <Row gutter={16}>
        {/* Cột trái: thông tin, người thân, gói, hồ sơ y tế */}
        <Col xs={24} lg={9}>
          <Card title="Người cao tuổi" style={{ marginBottom: 16 }}>
            <Descriptions column={1} size="small">
              <Descriptions.Item label="Địa chỉ">{elder.address}</Descriptions.Item>
              <Descriptions.Item label="SĐT">{elder.phone ? <a href={`tel:${elder.phone}`}>{elder.phone}</a> : '—'}</Descriptions.Item>
              <Descriptions.Item label="Người thân">
                {elder.family?.fullName ?? '—'}
                {elder.family?.phone && (
                  <>
                    {' · '}
                    <a href={`tel:${elder.family.phone}`}>{elder.family.phone}</a>
                  </>
                )}
              </Descriptions.Item>
              <Descriptions.Item label="Gói">
                {elder.plan ? `${TIER_LABELS[elder.plan.tier]} · đến ${new Date(elder.plan.endDate).toLocaleDateString('vi-VN')}` : 'Hết gói'}
              </Descriptions.Item>
              <Descriptions.Item label="Máy NCT">
                {elder.device ? (elder.device.state === 'ONLINE' ? 'Hoạt động' : <Typography.Text type="danger">Mất kết nối</Typography.Text>) : 'Chưa gắn'}
              </Descriptions.Item>
              {elder.wearable && (
                <Descriptions.Item label="Vòng tay">
                  {elder.wearable.state === 'OFFLINE' ? <Typography.Text type="danger">Mất kết nối</Typography.Text> : BAND_STATE[elder.wearable.state]}
                  {elder.wearable.battery !== null && ` · pin ${elder.wearable.battery}%`}
                  {elder.wearable.worn === false && ' · chưa đeo'}
                </Descriptions.Item>
              )}
              {elder.note && <Descriptions.Item label="Ghi chú">{elder.note}</Descriptions.Item>}
            </Descriptions>
          </Card>
          <Card title="Hồ sơ y tế" style={{ marginBottom: 16 }}>
            <List
              size="small"
              dataSource={records}
              locale={{ emptyText: 'Chưa có hồ sơ y tế' }}
              renderItem={(r) => (
                <List.Item extra={r.file && <a href={r.file.url} target="_blank" rel="noreferrer">Tệp</a>}>
                  <div>
                    <Typography.Text strong>{MEDICAL_LABELS[r.type]}:</Typography.Text> {r.medicalHistory}
                    <div style={{ color: '#5B6570', fontSize: 12 }}>{new Date(r.recordDate).toLocaleDateString('vi-VN')}</div>
                  </div>
                </List.Item>
              )}
            />
          </Card>
        </Col>

        {/* Cột phải: camera, nhịp tim, sự cố gần đây */}
        <Col xs={24} lg={15}>
          <Card title="Camera" style={{ marginBottom: 16 }}>
            {elder.cameras.length === 0 ? (
              <Typography.Text type="secondary">Chưa có camera</Typography.Text>
            ) : (
              <Space wrap>
                {elder.cameras.map((c) => (
                  <Tag key={c.id} color={CAMERA_STATE[c.state][1]}>
                    {c.name} · {CAMERA_STATE[c.state][0]}
                  </Tag>
                ))}
              </Space>
            )}
          </Card>
          {advanced ? (
            <HeartRateCard elderId={id} />
          ) : (
            <Card title="Nhịp tim" style={{ marginBottom: 16 }}>
              <Typography.Text type="secondary">Cần gói Advanced</Typography.Text>
            </Card>
          )}
          <Card title="Sự cố gần đây">
            <List
              size="small"
              dataSource={incidents}
              locale={{ emptyText: 'Chưa có sự cố' }}
              renderItem={(i) => (
                <List.Item style={{ cursor: 'pointer' }} onClick={() => navigate(`/incidents/${i.id}`)}>
                  {formatTime(i.createdAt)} · {i.sources.map((s) => SOURCE_LABELS[s]).join(', ')}{' '}
                  <Tag color={i.status === 'CLOSED' ? 'default' : 'red'}>{i.status === 'CLOSED' ? RESULT_LABELS[i.result] : STATUS_LABELS[i.status]}</Tag>
                </List.Item>
              )}
            />
          </Card>
        </Col>
      </Row>

      <Modal
        title={`Tạo sự cố — ${elder.fullName}`}
        open={creating}
        okText="Tạo và xử lý"
        cancelText="Hủy"
        okButtonProps={{ loading: saving }}
        onOk={() => form.submit()}
        onCancel={() => setCreating(false)}
        afterClose={() => form.resetFields()}
        forceRender
      >
        <Form form={form} layout="vertical" onFinish={createIncident}>
          <Form.Item name="note" label="Ghi chú" rules={[{ required: true, whitespace: true, message: 'Vui lòng nhập nội dung' }]}>
            <Input.TextArea rows={4} maxLength={1000} placeholder="Dấu hiệu bất thường bạn thấy" />
          </Form.Item>
        </Form>
      </Modal>
    </>
  )
}
