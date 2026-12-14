// SCR-C12 — chi tiết một vòng tay (FR-63) — Admin
// #71c GET /admin/wearables/:id (thông tin + lần báo hỏng / mất gần nhất + nhật ký) · #71 PUT { action, note } (xử lý)
// 5 trạng thái: Trong kho ⇄ Đang dùng → (24 giờ không tín hiệu) Chờ kiểm tra → nhân viên cập nhật; Hỏng / Mất → Trong kho.
import { Alert, App, Button, Descriptions, Drawer, Form, Input, Modal, Space, Spin, Tag, Timeline, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { callApi } from '../../api.js'
import { formatTime } from '../../labels.js'
import { useSocketEvent } from '../../socket.js'

// Trạng thái lần báo nhân viên trực → [nhãn, màu]
export const REPORT_STATUS = {
  OPEN: ['Chờ NV tiếp nhận', 'gold'],
  ACCEPTED: ['NV đã tiếp nhận', 'gold'],
  DISPATCHED: ['Đã điều NV hiện trường', 'blue'],
  RESOLVED: ['Đã xử lý', 'green'],
}

export const WEARABLE_STATUS = {
  IN_STOCK: ['Trong kho', 'blue'],
  ASSIGNED: ['Đang dùng', 'green'],
  BROKEN: ['Hỏng', 'red'],
  PENDING_CHECK: ['Chờ kiểm tra', 'gold'],
  LOST: ['Mất', 'orange'],
}
export const BAND_STATE = { ONLINE: ['Đang kết nối', 'green'], OFFLINE: ['Mất kết nối', 'red'], NEVER: ['Chưa kết nối', 'default'] }
export const statusTag = (s) => <Tag color={WEARABLE_STATUS[s][1]}>{WEARABLE_STATUS[s][0]}</Tag>

// Thao tác #71: nhãn nút, trạng thái được làm, có bắt ghi chú không, gợi ý ghi chú, nút đỏ hay không
export const ACTIONS = {
  RECALL: { label: 'Thu hồi', from: ['ASSIGNED'], hint: 'VD: Hết hạn gói, người thân trả vòng' },
  MARK_BROKEN: { label: 'Báo hỏng', from: ['IN_STOCK', 'ASSIGNED'], required: true, danger: true, hint: 'Hỏng gì? VD: không sạc được, vỡ mặt, cảm biến đo sai' },
  MARK_LOST: { label: 'Báo mất', from: ['IN_STOCK', 'ASSIGNED'], required: true, danger: true, hint: 'Mất ở đâu, khi nào, ai báo? VD: người thân báo rơi khi đi chợ ngày 12/12' },
  RESTOCK: { label: 'Đã sửa, nhập lại kho', from: ['BROKEN'], hint: 'Đã sửa gì? VD: thay pin, hàn lại chân sạc' },
  FOUND: { label: 'Đã tìm thấy, nhập lại kho', from: ['LOST'], hint: 'Tìm thấy ở đâu, tình trạng vòng' },
}
export const actionsOf = (status) => Object.entries(ACTIONS).filter(([, a]) => a.from.includes(status))

// Nhãn nhật ký
const EVENT_LABELS = {
  CREATE: 'Nhập kho',
  EDIT_MODEL: 'Sửa model',
  PAIR: 'Người thân ghép cho NCT',
  UNPAIR: 'Gỡ khỏi NCT',
  RECALL: 'Thu hồi',
  MARK_BROKEN: 'Báo hỏng',
  MARK_LOST: 'Báo mất',
  RESTOCK: 'Sửa xong, nhập lại kho',
  FOUND: 'Tìm thấy, nhập lại kho',
  AUTO_PENDING_CHECK: 'Hệ thống chuyển chờ kiểm tra',
  CHECK_FIXED: 'Nhân viên: đã khắc phục',
  CHECK_BROKEN: 'Nhân viên: hỏng',
  CHECK_LOST: 'Nhân viên: mất',
}
const EVENT_COLORS = { MARK_BROKEN: 'red', MARK_LOST: 'orange', AUTO_PENDING_CHECK: 'gold', CHECK_BROKEN: 'red', CHECK_LOST: 'orange', CHECK_FIXED: 'green', RESTOCK: 'green', FOUND: 'green', PAIR: 'blue' }

// Cách xử lý theo trạng thái — quy trình của trung tâm, hiện ở đầu màn chi tiết
const GUIDE = {
  BROKEN: {
    type: 'error',
    title: 'Vòng đang hỏng — cách xử lý',
    steps: [
      'Vòng đã được gỡ khỏi NCT, không ai ghép được. Báo người thân ghép vòng khác (gói Advanced vẫn còn hiệu lực).',
      'Hẹn nhận lại vòng hỏng từ nhà NCT (nếu vòng chưa về trung tâm).',
      'Kiểm tra: sạc pin, nạp lại firmware, chạy self-test (MAX30102, MPU6500, nút SOS, BLE).',
      'Sửa được → bấm "Đã sửa, nhập lại kho".',
    ],
  },
  LOST: {
    type: 'warning',
    title: 'Vòng bị mất — cách xử lý',
    steps: [
      'Vòng đã được gỡ khỏi NCT: dữ liệu từ vòng này không còn được nhận, không báo mất kết nối nữa.',
      'Liên hệ người thân để tìm lại (ở nhà, nơi NCT hay đến); hỏi lần cuối thấy vòng — xem "Lần cuối có dữ liệu".',
      'Báo người thân ghép vòng khác cho NCT để không gián đoạn theo dõi nhịp tim, SpO2, ngã, SOS.',
      'Tìm thấy → bấm "Đã tìm thấy, nhập lại kho" (kiểm tra vòng trước khi giao lại).',
    ],
  },
  PENDING_CHECK: {
    type: 'warning',
    title: 'Vòng chờ kiểm tra — cách xử lý',
    steps: [
      'Vòng không có tín hiệu quá 24 giờ; vẫn gắn với NCT.',
      'Bấm "Báo nhân viên trực" (menu Xử lý) để báo NV theo dõi được phân công cho NCT.',
      'Nhân viên kiểm tra rồi cập nhật: đã khắc phục / hỏng / mất — trang tự cập nhật.',
    ],
  },
}

// Hộp thoại thao tác #71 có ô ghi chú. Gọi onDone(wearable mới) khi xong.
export function useWearableAction(onDone) {
  const [pending, setPending] = useState(null) // { w, action }
  const [saving, setSaving] = useState(false)
  const [form] = Form.useForm()
  const { message } = App.useApp()

  const open = (w, action) => {
    form.resetFields()
    setPending({ w, action })
  }

  async function submit({ note }) {
    setSaving(true)
    try {
      const updated = await callApi('PUT', `/admin/wearables/${pending.w.id}`, { action: pending.action, note: note?.trim() || undefined })
      // Báo hỏng / mất vòng đang có người đeo → backend tự báo NV theo dõi phụ trách
      message.success(`${ACTIONS[pending.action].label}: ${pending.w.code}`)
      setPending(null)
      onDone?.(updated)
    } catch (e) {
      if (e.details) form.setFields(e.formErrors())
      else message.error(e.message)
    } finally {
      setSaving(false)
    }
  }

  const a = pending && ACTIONS[pending.action]
  const modal = (
    <Modal
      title={a ? `${a.label} — vòng ${pending.w.code}` : ''}
      open={!!pending}
      okText={a?.label}
      cancelText="Hủy"
      okButtonProps={{ loading: saving, danger: a?.danger }}
      onOk={() => form.submit()}
      onCancel={() => setPending(null)}
      forceRender
    >
      {pending?.w.elder && ['RECALL', 'MARK_BROKEN', 'MARK_LOST'].includes(pending.action) && (
        <Alert style={{ marginBottom: 12 }} type="warning" showIcon message={`Vòng sẽ được gỡ khỏi ${pending.w.elder.fullName}. Nhớ báo người thân ghép vòng khác.`} />
      )}
      <Form form={form} layout="vertical" onFinish={submit}>
        <Form.Item
          name="note"
          label={a?.required ? 'Ghi chú (bắt buộc)' : 'Ghi chú'}
          rules={[
            { required: !!a?.required, whitespace: true, message: 'Vui lòng ghi rõ tình trạng / lý do' },
            { max: 500, message: 'Ghi chú tối đa 500 ký tự' },
          ]}
        >
          <Input.TextArea rows={3} placeholder={a?.hint} showCount maxLength={500} />
        </Form.Item>
      </Form>
    </Modal>
  )
  return { open, modal }
}

// Drawer chi tiết vòng. wearableId = null → đóng. onChanged: báo bảng tải lại khi trạng thái đổi.
export default function WearableDetail({ wearableId, onClose, onChanged }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [reports, setReports] = useState([]) // các lần Admin báo NV theo dõi về vòng này (mới trước)
  const { message } = App.useApp()

  const load = useCallback(() => {
    if (!wearableId) return
    setError(null)
    callApi('GET', `/admin/wearables/${wearableId}`)
      .then(setData)
      .catch((e) => {
        setError(e.message)
        message.error(e.message)
      })
    callApi('GET', `/admin/wearable-reports?wearableId=${wearableId}`)
      .then(setReports)
      .catch(() => setReports([]))
  }, [wearableId, message])

  useEffect(() => {
    setData(null)
    setReports([])
    load()
  }, [load])
  // Trạng thái vòng đổi (job chờ kiểm tra, nhân viên cập nhật, Admin khác) → tải lại lịch sử
  const onUpdated = useCallback(({ wearableId: id }) => id === wearableId && load(), [wearableId, load])
  useSocketEvent('wearable.updated', onUpdated)

  const action = useWearableAction(() => {
    load()
    onChanged?.()
  })

  const w = data
  const guide = w && GUIDE[w.status]

  return (
    <Drawer title={w ? `Vòng tay ${w.code}` : 'Chi tiết vòng tay'} width={640} open={!!wearableId} onClose={onClose} destroyOnHidden>
      {!w ? (
        error ? <Alert type="error" message={error} /> : <Spin />
      ) : (
        <Space direction="vertical" size={16} style={{ width: '100%' }}>
          {guide && (
            <Alert
              type={guide.type}
              showIcon
              message={guide.title}
              description={
                <>
                  {w.issue && (
                    <p style={{ margin: '0 0 8px' }}>
                      <b>{WEARABLE_STATUS[w.issue.type][0]}</b> từ {formatTime(w.issue.at)}
                      {w.issue.by?.fullName && ` bởi ${w.issue.by.fullName}`}
                      {w.issue.elder && ` — đang đeo: ${w.issue.elder.fullName}`}
                      {w.issue.reason && (
                        <>
                          <br />
                          <i>“{w.issue.reason}”</i>
                        </>
                      )}
                    </p>
                  )}
                  <ol style={{ margin: 0, paddingLeft: 20 }}>
                    {guide.steps.map((s) => (
                      <li key={s}>{s}</li>
                    ))}
                  </ol>
                </>
              }
            />
          )}

          <Descriptions bordered size="small" column={1}>
            <Descriptions.Item label="Mã vòng">{w.code}</Descriptions.Item>
            <Descriptions.Item label="Model">{w.model}</Descriptions.Item>
            <Descriptions.Item label="Trạng thái">{statusTag(w.status)}</Descriptions.Item>
            <Descriptions.Item label="Người cao tuổi">{w.elder?.fullName ?? '—'}</Descriptions.Item>
            {w.status === 'ASSIGNED' && (
              <Descriptions.Item label="Kết nối">
                <Tag color={BAND_STATE[w.state][1]}>{BAND_STATE[w.state][0]}</Tag>
                {w.state === 'ONLINE' && w.worn !== null && (w.worn ? 'Đang đeo' : 'Chưa đeo')}
              </Descriptions.Item>
            )}
            <Descriptions.Item label="Pin">{w.battery === null ? '—' : `${w.battery}%`}</Descriptions.Item>
            <Descriptions.Item label="Lần cuối có dữ liệu">{w.lastSeenAt ? formatTime(w.lastSeenAt) : 'Chưa có'}</Descriptions.Item>
            <Descriptions.Item label="Ngày nhập kho">{formatTime(w.createdAt)}</Descriptions.Item>
            <Descriptions.Item label="Cập nhật lần cuối">{formatTime(w.updatedAt)}</Descriptions.Item>
          </Descriptions>

          {actionsOf(w.status).length > 0 && (
            <Space wrap>
              {actionsOf(w.status).map(([key, a]) => (
                <Button key={key} danger={a.danger} type={key === 'RESTOCK' || key === 'FOUND' ? 'primary' : 'default'} onClick={() => action.open(w, key)}>
                  {a.label}
                </Button>
              ))}
            </Space>
          )}

          {/* Các lần đã báo NV theo dõi phụ trách NCT — trạng thái xử lý do NV theo dõi cập nhật (Thiết bị cần xử lý) */}
          {reports.length > 0 && (
            <div>
              <Typography.Title level={5}>Đã báo nhân viên trực</Typography.Title>
              <Timeline
                items={reports.map((r) => ({
                  key: r.id,
                  color: REPORT_STATUS[r.status][1],
                  children: (
                    <>
                      <Tag color={REPORT_STATUS[r.status][1]}>{REPORT_STATUS[r.status][0]}</Tag>
                      <Typography.Text type="secondary">
                        {formatTime(r.createdAt)} · {r.createdBy.fullName}
                      </Typography.Text>
                      <div>
                        Gửi tới: {r.monitor.fullName} ({r.monitor.phone})
                      </div>
                      {r.responder && (
                        <div>
                          NV hiện trường: {r.responder.fullName} ({r.responder.phone}) · {formatTime(r.dispatchedAt)}
                        </div>
                      )}
                      <Typography.Text italic>{r.message}</Typography.Text>
                    </>
                  ),
                }))}
              />
            </div>
          )}

          <div>
            <Typography.Title level={5}>Nhật ký vòng tay</Typography.Title>
            {w.history.length === 0 ? (
              <Typography.Text type="secondary">Chưa có nhật ký (vòng nhập trước khi có tính năng này).</Typography.Text>
            ) : (
              <Timeline
                items={w.history.map((h) => ({
                  key: h.id,
                  color: EVENT_COLORS[h.action] ?? 'blue',
                  children: (
                    <>
                      <b>{EVENT_LABELS[h.action] ?? h.action}</b>{' '}
                      <Typography.Text type="secondary">
                        {formatTime(h.at)}
                        {h.by?.fullName ? ` · ${h.by.fullName}` : h.by ? '' : ' · Hệ thống'}
                      </Typography.Text>
                      <div>
                        {h.fromStatus && h.fromStatus !== h.toStatus && (
                          <>
                            {statusTag(h.fromStatus)}→ {statusTag(h.toStatus)}
                          </>
                        )}
                        {h.elder && <span>NCT: {h.elder.fullName}</span>}
                      </div>
                      {h.reason && <div>Lý do: {h.reason}</div>}
                      {h.note && <Typography.Text italic>{h.note}</Typography.Text>}
                    </>
                  ),
                }))}
              />
            )}
          </div>
        </Space>
      )}
      {action.modal}
    </Drawer>
  )
}
