// SCR-C20 — Yêu cầu hỗ trợ của người thân — NV theo dõi
// API: #103 GET /support-tickets?status=&page=&size= · #104 GET /support-tickets/:id · #105 POST …/messages
//      · #106 POST …/accept · #107 POST …/close
//
// Luồng chính:
//   Bước 1: Mở trang → bảng gồm yêu cầu chưa ai nhận và yêu cầu mình đã nhận (server lọc quyền).
//           Thứ tự do server xếp: đang xử lý (nền xanh) → mới (nền đỏ) → đã đóng; cùng trạng thái thì tin mới nhất ở trên.
//   Bước 2: Chạm một dòng → Drawer bên phải có nội dung trao đổi.
//   Bước 3: Yêu cầu "Mới" → bấm "Nhận xử lý". Người khác nhận trước → báo câu TICKET_TAKEN, đóng Drawer.
//   Bước 4: Đã nhận → trả lời hoặc bấm "Đóng yêu cầu". Người thân nhận thông báo trên app.
//   Bước 5: Có sự kiện socket ticket.updated → tải lại bảng và Drawer đang mở, không cần tải lại trang.
import { App, Button, Card, Descriptions, Drawer, Input, Select, Space, Spin, Table, Tag, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { callApi } from '../../api.js'
import { STATUS_LABELS, TICKET_CATEGORY_LABELS, formatTime } from '../../labels.js'
import { useSocketEvent } from '../../socket.js'

const PAGE_SIZE = 20
const STATUS_COLORS = { NEW: 'red', IN_PROGRESS: 'blue', CLOSED: 'default' }
const ROW_COLORS = { NEW: '#FDECEA', IN_PROGRESS: '#E6F4FF' } // nền dòng: mới = đỏ nhạt (như C04), đang xử lý = xanh nhạt, đã đóng = không tô
const statusTag = (status) => <Tag color={STATUS_COLORS[status]}>{STATUS_LABELS[status]}</Tag>

export default function C20SupportPage() {
  // Bảng
  const [status, setStatus] = useState(null) // null = mọi trạng thái
  const [page, setPage] = useState(1)
  const [data, setData] = useState(null) // null = đang tải
  // Drawer
  const [openId, setOpenId] = useState(null) // id yêu cầu đang mở, null = Drawer đóng
  const [detail, setDetail] = useState(null) // yêu cầu tải về gần nhất
  const [reply, setReply] = useState('')
  const [busy, setBusy] = useState(false) // đang gửi thao tác → khóa nút
  const { message, modal } = App.useApp()

  // Bấm nhanh từ dòng A sang dòng B: chỉ hiện khi dữ liệu đúng là của dòng đang mở
  const ticket = detail?.id === openId ? detail : null

  // ---------- Tải dữ liệu ----------

  const loadList = useCallback(() => {
    const q = new URLSearchParams({ page, size: PAGE_SIZE })
    if (status) q.set('status', status)
    callApi('GET', '/support-tickets?' + q)
      .then(setData)
      .catch((e) => {
        message.error(e.message)
        setData((old) => old ?? { items: [], total: 0 })
      })
  }, [status, page, message])

  const loadTicket = useCallback(
    (id) => {
      callApi('GET', '/support-tickets/' + id)
        .then(setDetail)
        .catch((e) => {
          // Đang xem mà người khác nhận mất thì server trả FORBIDDEN → nói rõ lý do
          message.error(e.code === 'FORBIDDEN' ? 'Yêu cầu đã có nhân viên khác nhận' : e.message)
          setOpenId((current) => (current === id ? null : current)) // không xem được nữa → đóng Drawer
        })
    },
    [message],
  )

  useEffect(() => {
    loadList()
  }, [loadList])

  // Người thân vừa tạo / nhắn / đóng, hoặc nhân viên khác vừa nhận → tải lại
  const onUpdated = useCallback(
    ({ ticketId }) => {
      loadList()
      if (ticketId === openId) loadTicket(ticketId)
    },
    [loadList, loadTicket, openId],
  )
  useSocketEvent('ticket.updated', onUpdated)

  // ---------- Thao tác ----------

  function openTicket(id) {
    setOpenId(id)
    setReply('')
    loadTicket(id)
  }

  // Gọi một API thao tác của yêu cầu đang mở. action: 'accept' | 'messages' | 'close'
  async function act(action, body, done) {
    setBusy(true)
    try {
      setDetail(await callApi('POST', `/support-tickets/${openId}/${action}`, body))
      message.success(done)
      if (action === 'messages') setReply('')
    } catch (e) {
      message.error(e.details?.[0]?.message ?? e.message)
      if (e.code === 'TICKET_TAKEN') setOpenId(null)
      if (e.code === 'TICKET_CLOSED') loadTicket(openId)
    }
    setBusy(false)
    loadList()
  }

  function confirmClose() {
    modal.confirm({
      title: 'Đóng yêu cầu này?',
      content: 'Đóng rồi thì hai bên không nhắn thêm được. Người thân sẽ nhận thông báo.',
      okText: 'Đóng yêu cầu',
      cancelText: 'Hủy',
      onOk: () => act('close', undefined, 'Đã đóng yêu cầu'),
    })
  }

  // ---------- Giao diện ----------

  const columns = [
    { title: 'Tin mới nhất', dataIndex: 'lastMessageAt', render: formatTime, width: 160 },
    { title: 'Loại', dataIndex: 'category', render: (c) => TICKET_CATEGORY_LABELS[c] },
    { title: 'Tiêu đề', dataIndex: 'title' },
    { title: 'Người thân', dataIndex: 'familyName' },
    { title: 'Người cao tuổi', dataIndex: 'elderName', render: (name) => name ?? '—' },
    { title: 'Trạng thái', dataIndex: 'status', render: statusTag },
    { title: 'Người xử lý', dataIndex: 'handledByName', render: (name) => name ?? '—' },
  ]

  return (
    <>
      <Typography.Title level={3}>Yêu cầu hỗ trợ</Typography.Title>
      <Select
        allowClear
        placeholder="Trạng thái"
        style={{ width: 180, marginBottom: 16 }}
        options={Object.entries(STATUS_LABELS).map(([value, label]) => ({ value, label }))}
        onChange={(value) => {
          setStatus(value ?? null)
          setPage(1)
        }}
      />
      <Table
        rowKey="id"
        loading={data === null}
        columns={columns}
        dataSource={data?.items ?? []}
        pagination={{ current: page, pageSize: PAGE_SIZE, total: data?.total ?? 0, onChange: setPage, showSizeChanger: false }}
        onRow={(row) => ({ onClick: () => openTicket(row.id), style: { cursor: 'pointer', background: ROW_COLORS[row.status] } })}
        locale={{ emptyText: 'Chưa có yêu cầu nào' }}
      />

      <Drawer
        open={openId !== null}
        onClose={() => setOpenId(null)}
        width={520}
        title={ticket?.title ?? 'Yêu cầu hỗ trợ'}
        footer={ticket && footer()}
      >
        {ticket ? content() : <Spin />}
      </Drawer>
    </>
  )

  // Nội dung Drawer: thông tin chung rồi tới các tin nhắn, cũ trước mới sau
  function content() {
    return (
      <Space direction="vertical" style={{ width: '100%' }}>
        <Descriptions
          column={1}
          size="small"
          items={[
            { key: 'status', label: 'Trạng thái', children: statusTag(ticket.status) },
            { key: 'category', label: 'Loại', children: TICKET_CATEGORY_LABELS[ticket.category] },
            { key: 'family', label: 'Người thân', children: `${ticket.familyName ?? '—'} · ${ticket.familyPhone ?? '—'}` },
            { key: 'elder', label: 'Người cao tuổi', children: ticket.elderName ?? '—' },
            { key: 'handler', label: 'Người xử lý', children: ticket.handledByName ?? 'Chưa ai nhận' },
          ]}
        />
        {ticket.messages.map((m, index) => (
          <Card
            key={index}
            size="small"
            style={m.senderRole === 'MONITOR' ? { marginLeft: 48, background: '#ddeff1' } : { marginRight: 48 }}
          >
            <Typography.Text strong>{m.senderName ?? '—'}</Typography.Text>{' '}
            <Typography.Text type="secondary">{formatTime(m.at)}</Typography.Text>
            <div style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{m.content}</div>
          </Card>
        ))}
      </Space>
    )
  }

  // Chân Drawer theo trạng thái: Mới → nút nhận · Đang xử lý → ô trả lời + nút đóng · Đã đóng → một câu
  function footer() {
    if (ticket.status === 'NEW') {
      return (
        <Button type="primary" block loading={busy} onClick={() => act('accept', undefined, 'Đã nhận xử lý')}>
          Nhận xử lý
        </Button>
      )
    }
    if (ticket.status === 'CLOSED') {
      return <Typography.Text type="secondary">Đã đóng lúc {formatTime(ticket.closedAt)}</Typography.Text>
    }
    return (
      <Space direction="vertical" style={{ width: '100%' }}>
        <Input.TextArea
          value={reply}
          onChange={(e) => setReply(e.target.value)}
          placeholder="Nhập câu trả lời"
          maxLength={1000}
          autoSize={{ minRows: 3, maxRows: 8 }}
        />
        <Space>
          <Button type="primary" loading={busy} disabled={!reply.trim()} onClick={() => act('messages', { content: reply }, 'Đã gửi trả lời')}>
            Gửi trả lời
          </Button>
          <Button danger disabled={busy} onClick={confirmClose}>
            Đóng yêu cầu
          </Button>
        </Space>
      </Space>
    )
  }
}
