// Thiết bị cần xử lý — NV theo dõi xử lý vòng tay "Chờ kiểm tra" của NCT mình phụ trách.
// Luồng: Admin "Báo nhân viên trực" → Tiếp nhận → Điều nhân viên hiện trường (đổi người / huỷ điều) → Cập nhật kết quả
// (Đã khắc phục / Hỏng / Mất). NV theo dõi tự cập nhật được, không cần cử người (vd gọi người thân, chỉ hết pin).
// API: GET /wearable-checks · GET /wearable-checks/responders · POST /wearable-checks/:id/accept | dispatch | cancel-dispatch
//      · PUT /wearable-checks/:id. Tải lại khi socket wearable.updated / wearable.report và mỗi 30 giây.
// Việc thiết bị không khẩn: không âm báo, không tô đỏ (đỏ dành cho sự cố).
// Tab "Đã xử lý" (WearableCheckHistory): các lần đã xong — vòng rời danh sách này khi nhân viên cập nhật kết quả.
import { Alert, App, Button, Form, Input, Modal, Radio, Space, Spin, Table, Tabs, Tag, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router'
import { callApi } from '../../api.js'
import { errorWithRetry } from '../../ErrorBlock.jsx'
import { formatTime } from '../../labels.js'
import { useSocketEvent } from '../../socket.js'
import WearableCheckHistory from './WearableCheckHistory.jsx'

// Trạng thái lần báo → [nhãn, màu]
const REPORT_STATUS = {
  OPEN: ['Admin vừa báo', 'red'],
  ACCEPTED: ['Đã tiếp nhận', 'gold'],
  DISPATCHED: ['Đã điều nhân viên', 'blue'],
}

// Kết quả kiểm tra → trạng thái vòng mới
const RESULTS = [
  { value: 'ASSIGNED', label: 'Đã khắc phục — vòng hoạt động lại (giữ cho người cao tuổi)' },
  { value: 'BROKEN', label: 'Hỏng — thu hồi vòng, gỡ khỏi người cao tuổi' },
  { value: 'LOST', label: 'Mất — gỡ khỏi người cao tuổi' },
]

const DIALOG_TITLES = { dispatch: 'Điều nhân viên hiện trường', result: 'Cập nhật kết quả kiểm tra' }

export default function WearableChecksPage() {
  const [items, setItems] = useState(null) // null = đang tải
  const [dialog, setDialog] = useState(null) // { type: 'dispatch' | 'result', band }
  const [responders, setResponders] = useState(null)
  const [busy, setBusy] = useState(false)
  const [form] = Form.useForm()
  const { message, modal } = App.useApp()

  const load = useCallback(() => {
    callApi('GET', '/wearable-checks')
      .then(setItems)
      .catch((e) => errorWithRetry(message, e, load))
  }, [message])

  useEffect(() => {
    load()
    const timer = setInterval(load, 30000)
    return () => clearInterval(timer)
  }, [load])
  useSocketEvent('wearable.updated', load)
  useSocketEvent('wearable.report', load)

  // Gọi API thao tác → thông báo + tải lại; lỗi theo ô thì hiện dưới ô của form đang mở
  async function act(path, body, done) {
    setBusy(true)
    try {
      await callApi(path.method, path.url, body)
      message.success(done)
      setDialog(null)
      load()
    } catch (e) {
      const fields = e.formErrors?.() ?? []
      if (dialog && fields.length) form.setFields(fields)
      else message.error(e.details?.[0]?.message ?? e.message)
    } finally {
      setBusy(false)
    }
  }

  function openDispatch(band) {
    setResponders(null)
    callApi('GET', '/wearable-checks/responders')
      .then(setResponders)
      .catch((e) => message.error(e.message))
    setDialog({ type: 'dispatch', band })
  }

  function accept(band) {
    act({ method: 'POST', url: `/wearable-checks/${band.id}/accept` }, undefined, `Đã tiếp nhận vòng ${band.code}`)
  }

  function cancelDispatch(band) {
    modal.confirm({
      title: `Huỷ điều ${band.report.responder?.fullName ?? ''}?`,
      content: 'Nhân viên hiện trường sẽ nhận thông báo đã huỷ. Vòng vẫn ở "Chờ kiểm tra".',
      okText: 'Huỷ điều',
      cancelText: 'Không',
      onOk: () => act({ method: 'POST', url: `/wearable-checks/${band.id}/cancel-dispatch` }, undefined, 'Đã huỷ điều'),
    })
  }

  function submit(values) {
    const band = dialog.band
    if (dialog.type === 'dispatch') {
      const name = responders?.find((r) => r.id === values.responderId)?.fullName
      return act({ method: 'POST', url: `/wearable-checks/${band.id}/dispatch` }, values, `Đã điều ${name ?? 'nhân viên hiện trường'}`)
    }
    return act({ method: 'PUT', url: `/wearable-checks/${band.id}` }, values, `Đã cập nhật vòng ${band.code}`)
  }

  const columns = [
    {
      title: 'Người cao tuổi',
      render: (_, w) =>
        w.elder ? (
          <>
            <Link to={`/monitor/elders/${w.elder.id}`}>{w.elder.fullName}</Link>
            <br />
            <Typography.Text type="secondary">{w.elder.address}</Typography.Text>
          </>
        ) : (
          '—'
        ),
    },
    { title: 'Vòng tay', dataIndex: 'code' },
    {
      title: 'Lần cuối có tín hiệu',
      dataIndex: 'lastSeenAt',
      render: (t) => (t ? formatTime(t) : 'Chưa từng có'),
    },
    { title: 'Pin', dataIndex: 'battery', render: (b) => (b == null ? '—' : `${b}%`) },
    {
      title: 'Người thân',
      render: (_, w) =>
        w.family ? (
          <>
            {w.family.fullName}
            <br />
            <Typography.Text copyable>{w.family.phone}</Typography.Text>
          </>
        ) : (
          '—'
        ),
    },
    {
      title: 'Xử lý',
      render: (_, w) => {
        if (!w.report) return <Tag>Chờ Admin báo</Tag>
        const [label, color] = REPORT_STATUS[w.report.status]
        return (
          <>
            <Tag color={color}>{label}</Tag>
            {w.report.responder && <div>{w.report.responder.fullName} · {w.report.responder.phone}</div>}
            <Typography.Text type="secondary">Admin báo {formatTime(w.report.createdAt)}</Typography.Text>
          </>
        )
      },
    },
    {
      title: '',
      render: (_, w) => {
        if (!w.report) return null // chưa được Admin báo → chưa thao tác
        const s = w.report.status
        return (
          <Space wrap>
            {s === 'OPEN' && (
              <Button type="primary" size="small" loading={busy} onClick={() => accept(w)}>
                Tiếp nhận
              </Button>
            )}
            <Button size="small" type={s === 'ACCEPTED' ? 'primary' : 'default'} onClick={() => openDispatch(w)}>
              {s === 'DISPATCHED' ? 'Đổi người' : 'Điều nhân viên'}
            </Button>
            {s === 'DISPATCHED' && (
              <Button size="small" danger onClick={() => cancelDispatch(w)}>
                Huỷ điều
              </Button>
            )}
            <Button size="small" onClick={() => setDialog({ type: 'result', band: w })}>
              Cập nhật kết quả
            </Button>
          </Space>
        )
      },
    },
  ]

  return (
    <>
      <Typography.Title level={3}>Thiết bị cần xử lý</Typography.Title>
      <Typography.Paragraph type="secondary">
        Vòng tay không có tín hiệu quá 24 giờ của người cao tuổi bạn phụ trách. Trong lúc chờ, người cao tuổi không có dữ liệu
        nhịp tim và phát hiện ngã từ vòng — nên gọi người thân trước, nhiều khi chỉ là hết pin.
      </Typography.Paragraph>
      <Tabs
        destroyOnHidden
        items={[
          {
            key: 'open',
            label: `Đang xử lý${items?.length ? ` (${items.length})` : ''}`,
            children: (
              <Table
                rowKey="id"
                loading={items === null}
                columns={columns}
                dataSource={items ?? []}
                pagination={false}
                locale={{ emptyText: 'Không có vòng tay nào cần xử lý' }}
              />
            ),
          },
          { key: 'done', label: 'Đã xử lý', children: <WearableCheckHistory /> },
        ]}
      />

      <Modal
        title={dialog && `${DIALOG_TITLES[dialog.type]} — vòng ${dialog.band.code}`}
        open={!!dialog}
        okText="Lưu"
        cancelText="Hủy"
        okButtonProps={{ loading: busy, disabled: dialog?.type === 'dispatch' && !responders?.length }}
        onOk={() => form.submit()}
        onCancel={() => setDialog(null)}
        afterClose={() => form.resetFields()}
        destroyOnHidden
      >
        <Form form={form} layout="vertical" onFinish={submit}>
          {dialog?.type === 'dispatch' &&
            (responders === null ? (
              <Spin />
            ) : responders.length === 0 ? (
              <Alert type="warning" message="Chưa có nhân viên hiện trường nào đang hoạt động" />
            ) : (
              <>
                <Alert
                  type="info"
                  style={{ marginBottom: 12 }}
                  message="Nhân viên vẫn ở trạng thái Rảnh / Bận như cũ — nhiệm vụ cứu hộ luôn được ưu tiên hơn kiểm tra vòng."
                />
                <Form.Item
                  name="responderId"
                  initialValue={dialog.band.report?.responder?.id}
                  rules={[{ required: true, message: 'Vui lòng chọn nhân viên hiện trường' }]}
                >
                  <Radio.Group>
                    <Space direction="vertical">
                      {responders.map((r) => (
                        <Radio key={r.id} value={r.id}>
                          {r.fullName} · {r.phone}{' '}
                          <Tag color={r.availability === 'AVAILABLE' ? 'green' : 'orange'}>{r.availability === 'AVAILABLE' ? 'Rảnh' : 'Bận'}</Tag>
                          {r.activeChecks > 0 && <Typography.Text type="secondary">đang có {r.activeChecks} vòng cần kiểm tra</Typography.Text>}
                        </Radio>
                      ))}
                    </Space>
                  </Radio.Group>
                </Form.Item>
              </>
            ))}
          {dialog?.type === 'result' && (
            <>
              {dialog.band.report?.status === 'DISPATCHED' && (
                <Alert
                  type="warning"
                  style={{ marginBottom: 12 }}
                  message={`Đang điều ${dialog.band.report.responder?.fullName ?? 'nhân viên hiện trường'}. Lưu kết quả sẽ báo họ không cần đến nữa.`}
                />
              )}
              <Form.Item name="status" label="Kết quả" rules={[{ required: true, message: 'Vui lòng chọn kết quả' }]}>
                <Radio.Group>
                  <Space direction="vertical">
                    {RESULTS.map((r) => (
                      <Radio key={r.value} value={r.value}>
                        {r.label}
                      </Radio>
                    ))}
                  </Space>
                </Radio.Group>
              </Form.Item>
              <Form.Item name="reason" label="Lý do" rules={[{ required: true, whitespace: true, message: 'Vui lòng nhập lý do' }]}>
                <Input maxLength={200} showCount placeholder="Vd: Vòng hết pin, người thân đã sạc lại" />
              </Form.Item>
              <Form.Item name="note" label="Ghi chú">
                <Input.TextArea maxLength={500} showCount rows={3} />
              </Form.Item>
            </>
          )}
        </Form>
      </Modal>
    </>
  )
}
