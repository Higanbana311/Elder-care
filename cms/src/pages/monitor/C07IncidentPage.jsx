// SCR-C07 — Xử lý sự cố (FR-44) — NV theo dõi
// API: #39 GET /incidents/:id · #53 start · #54 responders/available · #55 missions · #56 missions/:id/cancel
//      · #57 external-call · #58 close. Tải lại khi có incident.updated của sự cố này.
// Nút theo trạng thái (FSD SCR-C07): NEW → Xử lý, Đóng · IN_PROGRESS không có nhiệm vụ chạy → Điều NV hiện trường,
// Gọi xe bên ngoài, Đóng · IN_PROGRESS có nhiệm vụ chạy → Hủy nhiệm vụ · CLOSED → chỉ xem.
// Bằng chứng: ảnh / clip, vị trí, biểu đồ nhịp tim lúc phát hiện (heartRateSeries — nguồn nhịp tim); camera trực tiếp (FR-41).
import { Alert, App, Button, Card, Col, Collapse, Descriptions, Empty, Form, Image, Input, Modal, Radio, Row, Select, Space, Spin, Tag, Timeline, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { useParams } from 'react-router'
import { callApi } from '../../api.js'
import { CONDITION_LABELS, FAMILY_LABELS, MEDICAL_LABELS, MISSION_LABELS, RESULT_LABELS, SOURCE_LABELS, STATUS_LABELS, UNIT_LABELS, formatTime } from '../../labels.js'
import { useSocketEvent } from '../../socket.js'
import ErrorBlock from '../../ErrorBlock.jsx'
import CameraLive from './CameraLive.jsx'
import HeartRateChart from './HeartRateChart.jsx'

const ACTION_LABELS = {
  CREATED: 'Tạo sự cố',
  MERGED: 'Phát hiện thêm',
  STARTED: 'Nhận xử lý',
  REASSIGNED: 'Chuyển người xử lý',
  DISPATCHED: 'Điều nhân viên hiện trường',
  MISSION_STATUS: 'Nhân viên hiện trường cập nhật',
  MISSION_CANCELLED: 'Hủy nhiệm vụ',
  EXTERNAL_CALL: 'Gọi xe bên ngoài',
  CLOSED: 'Đóng sự cố',
  FAMILY_RESPONSE: 'Người thân trả lời',
}
const DIALOG_TITLES = {
  close: 'Đóng — không cần xử lý',
  external: 'Ghi nhận gọi xe bên ngoài',
  dispatch: 'Điều nhân viên hiện trường',
  cancel: 'Hủy nhiệm vụ',
}

export default function C07IncidentPage() {
  const { id } = useParams()
  const [inc, setInc] = useState(null)
  const [error, setError] = useState(null)
  const [dialog, setDialog] = useState(null) // 'close' | 'external' | 'dispatch' | 'cancel'
  const [responders, setResponders] = useState(null) // NV hiện trường đang Rảnh (hộp điều người)
  const [busy, setBusy] = useState(false)
  const [form] = Form.useForm()
  const { message } = App.useApp()

  const load = useCallback(() => {
    callApi('GET', `/incidents/${id}`)
      .then(setInc)
      .then(() => setError(null))
      .catch(setError)
  }, [id])

  useEffect(load, [load])
  const onUpdated = useCallback((e) => e.incidentId === id && load(), [id, load])
  useSocketEvent('incident.updated', onUpdated)
  useSocketEvent('incident.new', onUpdated) // phát hiện mới gộp vào sự cố này

  // Gọi một hành động (path tính từ /api/v1); lỗi trạng thái (người khác vừa nhận / vừa đóng) → báo và tải lại
  async function act(path, body) {
    setBusy(true)
    try {
      await callApi('POST', path, body)
      setDialog(null)
      message.success('Đã cập nhật')
    } catch (e) {
      if (e.code === 'VALIDATION_ERROR' && dialog && Array.isArray(e.details)) form.setFields(e.formErrors())
      else message.error(e.details?.[0]?.message || e.message)
      if (e.code === 'RESPONDER_NOT_AVAILABLE') loadResponders() // người đó vừa được người khác điều
    }
    load()
    setBusy(false)
  }

  // Hộp "Điều nhân viên hiện trường": tải danh sách NV đang Rảnh (#54)
  function loadResponders() {
    setResponders(null)
    callApi('GET', '/responders/available')
      .then(setResponders)
      .catch((e) => message.error(e.message))
  }

  function openDialog(name) {
    if (name === 'dispatch') loadResponders()
    setDialog(name)
  }

  // Gửi form của hộp đang mở
  function submit(values) {
    if (dialog === 'dispatch') return act(`/incidents/${id}/missions`, values)
    if (dialog === 'cancel') return act(`/missions/${running.id}/cancel`, values)
    return act(`/incidents/${id}/${dialog === 'external' ? 'external-call' : 'close'}`, values)
  }

  if (error && !inc) return <ErrorBlock error={error} onRetry={load} />
  if (!inc) return <Spin />

  const open = inc.status !== 'CLOSED'
  const running = inc.missions.find((m) => m.status === 'ASSIGNED' || m.status === 'HANDLING') // nhiệm vụ đang chạy
  const images = inc.media.filter((m) => m.type === 'IMAGE')
  const videos = inc.media.filter((m) => m.type === 'VIDEO')

  return (
    <>
      <Typography.Title level={3}>
        Sự cố — {inc.elder.fullName}{' '}
        <Tag color={inc.status === 'NEW' ? 'red' : inc.status === 'IN_PROGRESS' ? 'orange' : 'default'}>{STATUS_LABELS[inc.status]}</Tag>
      </Typography.Title>
      {open && !inc.familyResponse && (
        <Alert type="warning" showIcon style={{ marginBottom: 16 }} message="Người thân chưa trả lời — cân nhắc gọi điện cho người thân trước khi điều phối" />
      )}
      {open && inc.familyResponse === 'NEED_HELP' && (
        <Alert type="error" showIcon style={{ marginBottom: 16 }} message={`Người thân cần hỗ trợ (trả lời lúc ${formatTime(inc.familyRespondedAt)})`} />
      )}
      {inc.result === 'FAMILY_HANDLED' && (
        <Alert type="info" showIcon style={{ marginBottom: 16 }} message={`Người thân đã tự xử lý lúc ${formatTime(inc.familyRespondedAt)}`} />
      )}

      <Row gutter={16}>
        {/* Trái — Thông tin NCT */}
        <Col xs={24} lg={8}>
          <Card title="Người cao tuổi" style={{ marginBottom: 16 }}>
            <Descriptions column={1} size="small">
              <Descriptions.Item label="Họ tên">{inc.elder.fullName}</Descriptions.Item>
              <Descriptions.Item label="Tuổi">{inc.elder.age}</Descriptions.Item>
              <Descriptions.Item label="Địa chỉ">{inc.elder.address}</Descriptions.Item>
              <Descriptions.Item label="SĐT">{inc.elder.phone ? <a href={`tel:${inc.elder.phone}`}>{inc.elder.phone}</a> : '—'}</Descriptions.Item>
              <Descriptions.Item label="Nhóm máu">{inc.elder.bloodType ?? 'Chưa rõ'}</Descriptions.Item>
              <Descriptions.Item label="Bệnh">
                {inc.elder.conditions.length === 0 ? '—' : inc.elder.conditions.map((c) => <Tag key={c} color="red">{CONDITION_LABELS[c]}</Tag>)}
              </Descriptions.Item>
              <Descriptions.Item label="Người thân">
                {inc.family.fullName}
                {inc.family.phone && (
                  <>
                    {' · '}
                    <a href={`tel:${inc.family.phone}`} style={{ fontSize: 18, fontWeight: 'bold', whiteSpace: 'nowrap' }}>
                      {inc.family.phone}
                    </a>
                  </>
                )}
              </Descriptions.Item>
            </Descriptions>
          </Card>
          <Card title="Hồ sơ y tế">
            {inc.medicalRecords.length === 0 ? (
              <Empty description="Chưa có hồ sơ y tế" image={Empty.PRESENTED_IMAGE_SIMPLE} />
            ) : (
              // Thu gọn theo loại (FSD SCR-C07); dị ứng + bệnh nền mở sẵn vì cần nhất khi xử lý
              <Collapse
                size="small"
                defaultActiveKey={['ALLERGY', 'CHRONIC']}
                items={Object.keys(MEDICAL_LABELS)
                  .map((type) => [type, inc.medicalRecords.filter((r) => r.type === type)])
                  .filter(([, list]) => list.length > 0)
                  .map(([type, list]) => ({
                    key: type,
                    label: `${MEDICAL_LABELS[type]} (${list.length})`,
                    children: list.map((r) => <p key={r.id}>{r.medicalHistory}</p>),
                  }))}
              />
            )}
          </Card>
        </Col>

        {/* Giữa — Camera trực tiếp (FR-41) + Bằng chứng */}
        <Col xs={24} lg={8}>
          <Card title="Camera" style={{ marginBottom: 16 }}>
            <CameraLive elderId={inc.elder.id} />
          </Card>
          <Card title="Bằng chứng" style={{ marginBottom: 16 }}>
            <p>
              {inc.sources.map((s) => SOURCE_LABELS[s]).join(', ')} · {formatTime(inc.createdAt)}
            </p>
            {inc.media.length === 0 && !inc.location && !inc.heartRateSeries?.length && <Typography.Text type="secondary">Không có ảnh / vị trí</Typography.Text>}
            {[...images, ...videos].map((m) =>
              m.status !== 'READY' ? (
                <p key={m.id}>
                  {m.type === 'IMAGE' ? 'Ảnh' : 'Clip'}: {m.status === 'UPLOADING' ? 'đang tải…' : 'tải lỗi'}
                </p>
              ) : m.type === 'IMAGE' ? (
                <Image key={m.id} src={m.url} alt="Ảnh lúc phát hiện" style={{ marginBottom: 8 }} />
              ) : (
                <video key={m.id} src={m.url} controls style={{ width: '100%' }} />
              ),
            )}
            {inc.location && (
              <p>
                Vị trí:{' '}
                <a href={`https://www.google.com/maps?q=${inc.location.lat},${inc.location.lng}`} target="_blank" rel="noreferrer">
                  Mở bản đồ
                </a>{' '}
                (±{inc.location.accuracyM} m)
              </p>
            )}
            {inc.heartRateSeries?.length > 0 && (
              <>
                <p style={{ marginBottom: 4 }}>
                  Nhịp tim lúc phát hiện: {Math.min(...inc.heartRateSeries.map((r) => r.bpm))}–
                  {Math.max(...inc.heartRateSeries.map((r) => r.bpm))} lần/phút
                </p>
                <HeartRateChart
                  points={inc.heartRateSeries.map((r) => ({ time: r.time, avg: r.bpm, min: r.bpm, max: r.bpm }))}
                  low={inc.heartRateLimits.low}
                  high={inc.heartRateLimits.high}
                />
              </>
            )}
          </Card>
        </Col>

        {/* Phải — Hành động */}
        <Col xs={24} lg={8}>
          <Card title="Xử lý" style={{ marginBottom: 16 }}>
            <Descriptions column={1} size="small">
              <Descriptions.Item label="Người xử lý">{inc.handledBy?.fullName ?? 'Chưa có'}</Descriptions.Item>
              <Descriptions.Item label="Người thân">{FAMILY_LABELS[inc.familyResponse] ?? 'Chưa trả lời'}</Descriptions.Item>
              <Descriptions.Item label="Nhiệm vụ">
                {inc.missions.length === 0
                  ? 'Chưa có'
                  : (() => {
                      const m = running ?? inc.missions.at(-1)
                      return (
                        <div>
                          {m.responder.fullName} (<a href={`tel:${m.responder.phone}`}>{m.responder.phone}</a>) ·{' '}
                          <Tag color={running ? 'blue' : undefined}>{MISSION_LABELS[m.status]}</Tag>
                          <div style={{ color: '#5B6570' }}>
                            Giao {formatTime(m.assignedAt)}
                            {m.handlingAt && ` · bắt đầu ${formatTime(m.handlingAt)}`}
                            {m.completedAt && ` · xong ${formatTime(m.completedAt)}`}
                            {m.cancelReason && ` · hủy: ${m.cancelReason}`}
                          </div>
                        </div>
                      )
                    })()}
              </Descriptions.Item>
              {inc.result && <Descriptions.Item label="Kết quả">{RESULT_LABELS[inc.result]}</Descriptions.Item>}
              {inc.externalCall && (
                <Descriptions.Item label="Xe bên ngoài">
                  {inc.externalCall.unitName ?? UNIT_LABELS[inc.externalCall.unit]} {inc.externalCall.vehicleInfo ?? ''}
                </Descriptions.Item>
              )}
            </Descriptions>
            {open && (
              <Space wrap style={{ marginTop: 16 }}>
                {inc.status === 'NEW' && (
                  <Button type="primary" loading={busy} onClick={() => act(`/incidents/${id}/start`)}>
                    Xử lý
                  </Button>
                )}
                {inc.status === 'IN_PROGRESS' && !running && (
                  <>
                    <Button type="primary" onClick={() => openDialog('dispatch')}>
                      Điều nhân viên hiện trường
                    </Button>
                    <Button onClick={() => openDialog('external')}>Ghi nhận gọi xe bên ngoài</Button>
                  </>
                )}
                {running ? (
                  <Button danger onClick={() => openDialog('cancel')}>
                    Hủy nhiệm vụ
                  </Button>
                ) : (
                  <Button onClick={() => openDialog('close')}>Đóng — không cần xử lý</Button>
                )}
              </Space>
            )}
          </Card>
          <Card title="Lịch sử thao tác">
            <Timeline
              items={inc.timeline.map((t) => ({
                children: (
                  <>
                    <b>{ACTION_LABELS[t.action] ?? t.action}</b> · {formatTime(t.at)}
                    {t.actor && ` · ${t.actor.fullName}`}
                    {t.detail && <div style={{ color: '#5B6570' }}>{SOURCE_LABELS[t.detail] ?? UNIT_LABELS[t.detail] ?? MISSION_LABELS[t.detail] ?? RESULT_LABELS[t.detail] ?? FAMILY_LABELS[t.detail] ?? t.detail}</div>}
                  </>
                ),
              }))}
            />
          </Card>
        </Col>
      </Row>

      <Modal
        title={DIALOG_TITLES[dialog]}
        open={!!dialog}
        okText="Lưu"
        cancelText="Hủy"
        okButtonProps={{ loading: busy, disabled: dialog === 'dispatch' && !responders?.length }}
        onOk={() => form.submit()}
        onCancel={() => setDialog(null)}
        afterClose={() => form.resetFields()}
        destroyOnHidden
      >
        <Form form={form} layout="vertical" onFinish={submit}>
          {dialog === 'dispatch' &&
            (responders === null ? (
              <Spin />
            ) : responders.length === 0 ? (
              <Alert
                type="warning"
                message="Không có nhân viên hiện trường rảnh — hãy gọi xe bên ngoài"
                action={<Button onClick={() => setDialog('external')}>Ghi nhận gọi xe bên ngoài</Button>}
              />
            ) : (
              <Form.Item name="responderId" rules={[{ required: true, message: 'Vui lòng chọn nhân viên hiện trường' }]}>
                <Radio.Group>
                  <Space direction="vertical">
                    {responders.map((r) => (
                      <Radio key={r.id} value={r.id}>
                        {r.fullName} · {r.phone}
                      </Radio>
                    ))}
                  </Space>
                </Radio.Group>
              </Form.Item>
            ))}
          {dialog === 'cancel' && (
            <Form.Item name="reason" label="Lý do" rules={[{ required: true, whitespace: true, message: 'Vui lòng nhập lý do' }]}>
              <Input.TextArea rows={3} maxLength={500} />
            </Form.Item>
          )}
          {dialog === 'external' && (
            <>
              <Form.Item name="unit" label="Đơn vị" rules={[{ required: true, message: 'Vui lòng chọn đơn vị' }]}>
                <Select options={Object.entries(UNIT_LABELS).map(([value, label]) => ({ value, label }))} />
              </Form.Item>
              {/* "Khác" → ô ghi tên đơn vị (FSD SCR-C07) */}
              <Form.Item noStyle dependencies={['unit']}>
                {({ getFieldValue }) =>
                  getFieldValue('unit') === 'OTHER' && (
                    <Form.Item name="unitName" label="Tên đơn vị" rules={[{ required: true, whitespace: true, message: 'Nhập tên đơn vị' }]}>
                      <Input maxLength={100} />
                    </Form.Item>
                  )
                }
              </Form.Item>
              <Form.Item name="vehicleInfo" label="Thông tin xe / biển số">
                <Input maxLength={100} />
              </Form.Item>
            </>
          )}
          {(dialog === 'close' || dialog === 'external') && (
            <Form.Item name="note" label="Ghi chú">
              <Input.TextArea rows={3} maxLength={1000} placeholder={dialog === 'external' ? 'Ghi chú nội bộ (không bắt buộc)' : 'Lý do đóng (không bắt buộc)'} />
            </Form.Item>
          )}
        </Form>
      </Modal>
    </>
  )
}
