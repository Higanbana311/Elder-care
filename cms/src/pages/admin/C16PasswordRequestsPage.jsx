// SCR-C16 — Cấp lại mật khẩu (Phần 1) — Admin
// API: #109 GET /admin/password-requests?status=&page=&size= · #110 POST /admin/password-requests/:id/approve
//      · #111 POST /admin/password-requests/:id/reject { reason }
//
// Mở từ: menu trái "Cấp lại mật khẩu" (số đỏ = số yêu cầu đang chờ — App.jsx COUNTED).
//
// Luồng chính:
//   Bước 1: Mở trang → tải các yêu cầu "Chờ xử lý" (người dùng gửi từ màn F21 trên app), mới nhất trước.
//   Bước 2: Admin gọi điện cho số trong bảng để xác minh đúng chủ tài khoản.
//   Bước 3a: Đúng người → bấm "Cấp mật khẩu tạm" → hỏi lại → gọi #110 → hiện mật khẩu tạm đúng 1 lần (showTempPassword)
//            để đọc cho người dùng. Mọi máy đang đăng nhập tài khoản đó bị đăng xuất.
//   Bước 3b: Không đúng người → bấm "Từ chối" → nhập lý do (1–200 ký tự) → gọi #111.
//   Xong → tải lại bảng + số đỏ trên menu. Admin khác đã xử lý trước → báo "Yêu cầu này đã được xử lý" rồi tải lại.
//   Đổi bộ lọc trạng thái để xem các yêu cầu đã cấp / đã từ chối (ai xử lý, lúc nào, lý do).
import { App, Button, Input, Modal, Select, Space, Table, Tag, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { callApi } from '../../api.js'
import { PASSWORD_REQUEST_LABELS, formatTime } from '../../labels.js'
import { showTempPassword, statusTag } from './UserActions.jsx'

const PAGE_SIZE = 20
const ROLE_LABELS = { FAMILY: 'Người thân', RESPONDER: 'Nhân viên hiện trường' }
const STATUS_COLORS = { PENDING: 'orange', DONE: 'green', REJECTED: 'red' }
const STATUS_OPTIONS = Object.entries(PASSWORD_REQUEST_LABELS).map(([value, label]) => ({ value, label }))

export default function C16PasswordRequestsPage() {
  const [status, setStatus] = useState('PENDING') // bộ lọc; null = tất cả
  const [page, setPage] = useState(1)
  const [data, setData] = useState(null) // { items, total }; null = đang tải
  const [rejecting, setRejecting] = useState(null) // yêu cầu đang mở hộp "Từ chối"
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const { message, modal } = App.useApp()

  // Bước 1: tải bảng (#109). Chạy khi mở trang, đổi bộ lọc / trang, và sau mỗi lần xử lý.
  const load = useCallback(() => {
    const q = new URLSearchParams({ page, size: PAGE_SIZE })
    if (status) q.set('status', status)
    // Không xóa bảng cũ trước khi tải (chỉ lần đầu data = null mới hiện vòng xoay) → bảng không nháy khi bấm "Tải lại"
    callApi('GET', '/admin/password-requests?' + q)
      .then(setData)
      .catch((e) => {
        message.error(e.message)
        setData({ items: [], total: 0 })
      })
  }, [status, page, message])

  useEffect(load, [load])

  // Xử lý xong (hoặc người khác đã xử lý) → tải lại bảng + số đỏ trên menu
  function afterHandled() {
    load()
    window.dispatchEvent(new Event('menu-count-refresh'))
  }

  // Bước 3a: cấp mật khẩu tạm (#110)
  function approve(request) {
    modal.confirm({
      title: `Cấp mật khẩu tạm cho ${request.user.fullName}?`,
      content: 'Chỉ cấp khi đã gọi điện xác minh đúng chủ tài khoản. Mọi máy đang đăng nhập tài khoản này sẽ bị đăng xuất.',
      okText: 'Cấp mật khẩu tạm',
      cancelText: 'Hủy',
      onOk: async () => {
        try {
          const result = await callApi('POST', `/admin/password-requests/${request.id}/approve`)
          showTempPassword(modal, result.tempPassword) // hiện 1 lần, không lưu ở đâu
        } catch (e) {
          message.error(e.message) // REQUEST_ALREADY_HANDLED: Admin khác vừa xử lý
        }
        afterHandled()
      },
    })
  }

  // Bước 3b: từ chối kèm lý do (#111)
  async function reject() {
    setBusy(true)
    try {
      await callApi('POST', `/admin/password-requests/${rejecting.id}/reject`, { reason })
      message.success('Đã từ chối yêu cầu')
      setRejecting(null)
      setReason('')
    } catch (e) {
      message.error(e.details?.[0]?.message || e.message)
      if (e.code === 'REQUEST_ALREADY_HANDLED') setRejecting(null)
    }
    setBusy(false)
    afterHandled()
  }

  const columns = [
    { title: 'Gửi lúc', dataIndex: 'createdAt', render: formatTime, width: 140 },
    { title: 'Họ tên', render: (_, r) => r.user.fullName ?? '—' },
    { title: 'Số điện thoại', render: (_, r) => r.user.phone ?? '—' },
    { title: 'Vai trò', render: (_, r) => ROLE_LABELS[r.user.role] ?? r.user.role },
    { title: 'Tài khoản', render: (_, r) => (r.user.status ? statusTag(r.user.status) : '—') },
    { title: 'Trạng thái', dataIndex: 'status', render: (s) => <Tag color={STATUS_COLORS[s]}>{PASSWORD_REQUEST_LABELS[s]}</Tag> },
    {
      title: 'Xử lý',
      render: (_, r) =>
        r.status === 'PENDING' ? (
          <Space wrap>
            <Button size="small" type="primary" onClick={() => approve(r)}>
              Cấp mật khẩu tạm
            </Button>
            <Button size="small" danger onClick={() => setRejecting(r)}>
              Từ chối
            </Button>
          </Space>
        ) : (
          <>
            <div>
              {r.handledByName ?? '—'} · {formatTime(r.handledAt)}
            </div>
            {r.rejectReason && <Typography.Text type="secondary">Lý do: {r.rejectReason}</Typography.Text>}
          </>
        ),
    },
  ]

  return (
    <>
      <Typography.Title level={3}>Cấp lại mật khẩu</Typography.Title>
      <Typography.Paragraph type="secondary">
        Người dùng quên mật khẩu gửi yêu cầu từ ứng dụng. Hãy gọi điện xác minh đúng chủ tài khoản trước khi cấp mật khẩu tạm.
      </Typography.Paragraph>
      <Space wrap style={{ marginBottom: 16 }}>
        <Select
          allowClear
          placeholder="Tất cả trạng thái"
          style={{ width: 180 }}
          value={status}
          options={STATUS_OPTIONS}
          onChange={(value) => {
            setStatus(value ?? null)
            setPage(1)
          }}
        />
        <Button onClick={load}>Tải lại</Button>
      </Space>
      <Table
        rowKey="id"
        loading={data === null}
        columns={columns}
        dataSource={data?.items ?? []}
        scroll={{ x: 'max-content' }} // màn hẹp: bảng cuộn ngang, không cắt mất cột "Xử lý"
        pagination={{ current: page, pageSize: PAGE_SIZE, total: data?.total ?? 0, onChange: setPage, showSizeChanger: false }}
        locale={{ emptyText: status === 'PENDING' ? 'Không có yêu cầu nào đang chờ' : 'Chưa có yêu cầu nào' }}
      />

      <Modal
        title={`Từ chối yêu cầu của ${rejecting?.user.fullName ?? ''}`}
        open={rejecting !== null}
        okText="Từ chối"
        cancelText="Hủy"
        okButtonProps={{ danger: true, disabled: !reason.trim(), loading: busy }}
        onOk={reject}
        onCancel={() => {
          setRejecting(null)
          setReason('')
        }}
      >
        <Input.TextArea
          rows={3}
          maxLength={200}
          showCount
          placeholder="Lý do từ chối (vd: gọi lại không đúng chủ tài khoản)"
          value={reason}
          onChange={(e) => setReason(e.target.value)}
        />
      </Modal>
    </>
  )
}
