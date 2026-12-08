// SCR-C07 — Xử lý sự cố (FR-44) — NV theo dõi
// API: #39 GET /incidents/:id · #53 start · #57 external-call · #58 close. Tải lại khi có incident.updated của sự cố này.
// Nút theo trạng thái: NEW → Xử lý, Đóng · IN_PROGRESS → Ghi nhận gọi xe bên ngoài, Đóng · CLOSED → chỉ xem.
// shortcut: chưa có "Điều nhân viên hiện trường" / "Hủy nhiệm vụ" (#54–#56), camera trực tiếp (FR-41), biểu đồ nhịp tim
//           (FR-31) — thêm khi làm các nhóm đó.
import { Alert, App, Button, Card, Col, Descriptions, Empty, Form, Image, Input, List, Modal, Row, Select, Space, Spin, Tag, Timeline, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { useParams } from 'react-router'
import { callApi } from '../../api.js'
import { FAMILY_LABELS, RESULT_LABELS, SOURCE_LABELS, STATUS_LABELS, UNIT_LABELS, formatTime } from '../../labels.js'
import { useSocketEvent } from '../../socket.js'

const MEDICAL_LABELS = { CHRONIC: 'Bệnh nền', HISTORY: 'Tiền sử bệnh', ALLERGY: 'Dị ứng', MEDICATION: 'Thuốc đang dùng', OTHER: 'Khác' }
const ACTION_LABELS = {
  CREATED: 'Tạo sự cố',
  MERGED: 'Phát hiện thêm',
  STARTED: 'Nhận xử lý',
  REASSIGNED: 'Chuyển người xử lý',
  EXTERNAL_CALL: 'Gọi xe bên ngoài',
  CLOSED: 'Đóng — không cần xử lý',
}

export default function C07IncidentPage() {
  const { id } = useParams()
  const [inc, setInc] = useState(null)
  const [error, setError] = useState(null)
  const [dialog, setDialog] = useState(null) // 'close' | 'external'
  const [busy, setBusy] = useState(false)
  const [form] = Form.useForm()
  const { message } = App.useApp()

  const load = useCallback(() => {
    callApi('GET', `/incidents/${id}`)
      .then(setInc)
      .catch((e) => setError(e.message))
  }, [id])

  useEffect(load, [load])
  const onUpdated = useCallback((e) => e.incidentId === id && load(), [id, load])
  useSocketEvent('incident.updated', onUpdated)
  useSocketEvent('incident.new', onUpdated) // phát hiện mới gộp vào sự cố này

  // Gọi một hành động; lỗi trạng thái (người khác vừa nhận / vừa đóng) → báo và tải lại
  async function act(path, body) {
    setBusy(true)
    try {
      setInc(await callApi('POST', `/incidents/${id}/${path}`, body))
      setDialog(null)
      message.success('Đã cập nhật')
    } catch (e) {
      if (e.code === 'VALIDATION_ERROR' && dialog) form.setFields(e.formErrors())
      else {
        message.error(e.details?.[0]?.message || e.message)
        load()
      }
    }
    setBusy(false)
  }

  if (error) return <Alert type="error" message={error} />
  if (!inc) return <Spin />

  const open = inc.status !== 'CLOSED'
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
            </Descriptions>
          </Card>
          <Card title="Hồ sơ y tế">
            {inc.medicalRecords.length === 0 ? (
              <Empty description="Chưa có hồ sơ y tế" image={Empty.PRESENTED_IMAGE_SIMPLE} />
            ) : (
              <List
                size="small"
                dataSource={inc.medicalRecords}
                renderItem={(r) => (
                  <List.Item>
                    <Typography.Text strong>{MEDICAL_LABELS[r.type]}:</Typography.Text>&nbsp;{r.medicalHistory}
                  </List.Item>
                )}
              />
            )}
          </Card>
        </Col>

        {/* Giữa — Bằng chứng */}
        <Col xs={24} lg={8}>
          <Card title="Bằng chứng" style={{ marginBottom: 16 }}>
            <p>
              {inc.sources.map((s) => SOURCE_LABELS[s]).join(', ')} · {formatTime(inc.createdAt)}
            </p>
            {inc.media.length === 0 && !inc.location && <Typography.Text type="secondary">Không có ảnh / vị trí</Typography.Text>}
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
          </Card>
        </Col>

        {/* Phải — Hành động */}
        <Col xs={24} lg={8}>
          <Card title="Xử lý" style={{ marginBottom: 16 }}>
            <Descriptions column={1} size="small">
              <Descriptions.Item label="Người xử lý">{inc.handledBy?.fullName ?? 'Chưa có'}</Descriptions.Item>
              <Descriptions.Item label="Người thân">{FAMILY_LABELS[inc.familyResponse] ?? 'Chưa trả lời'}</Descriptions.Item>
              <Descriptions.Item label="Nhiệm vụ">Chưa có</Descriptions.Item>
              {inc.result && <Descriptions.Item label="Kết quả">{RESULT_LABELS[inc.result]}</Descriptions.Item>}
              {inc.externalCall && (
                <Descriptions.Item label="Xe bên ngoài">
                  {UNIT_LABELS[inc.externalCall.unit]} {inc.externalCall.vehicleInfo ?? ''}
                </Descriptions.Item>
              )}
            </Descriptions>
            {open && (
              <Space wrap style={{ marginTop: 16 }}>
                {inc.status === 'NEW' && (
                  <Button type="primary" loading={busy} onClick={() => act('start')}>
                    Xử lý
                  </Button>
                )}
                {inc.status === 'IN_PROGRESS' && (
                  <Button type="primary" onClick={() => setDialog('external')}>
                    Ghi nhận gọi xe bên ngoài
                  </Button>
                )}
                <Button onClick={() => setDialog('close')}>Đóng — không cần xử lý</Button>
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
                    {t.detail && <div style={{ color: '#5B6570' }}>{SOURCE_LABELS[t.detail] ?? UNIT_LABELS[t.detail] ?? t.detail}</div>}
                  </>
                ),
              }))}
            />
          </Card>
        </Col>
      </Row>

      <Modal
        title={dialog === 'external' ? 'Ghi nhận gọi xe bên ngoài' : 'Đóng — không cần xử lý'}
        open={!!dialog}
        okText="Lưu"
        cancelText="Hủy"
        okButtonProps={{ loading: busy }}
        onOk={() => form.submit()}
        onCancel={() => setDialog(null)}
        afterClose={() => form.resetFields()}
        destroyOnHidden
      >
        <Form form={form} layout="vertical" onFinish={(v) => act(dialog === 'external' ? 'external-call' : 'close', v)}>
          {dialog === 'external' && (
            <>
              <Form.Item name="unit" label="Đơn vị" rules={[{ required: true, message: 'Vui lòng chọn đơn vị' }]}>
                <Select options={Object.entries(UNIT_LABELS).map(([value, label]) => ({ value, label }))} />
              </Form.Item>
              <Form.Item name="vehicleInfo" label="Thông tin xe / biển số">
                <Input maxLength={100} />
              </Form.Item>
            </>
          )}
          <Form.Item name="note" label="Ghi chú">
            <Input.TextArea rows={3} maxLength={1000} placeholder={dialog === 'external' ? 'Đơn vị "Khác": ghi tên đơn vị ở đây' : 'Lý do đóng (không bắt buộc)'} />
          </Form.Item>
        </Form>
      </Modal>
    </>
  )
}
