// SCR-C12 — Thiết bị (FR-63, FR-33) — Admin
// Tab Vòng tay: #69 GET /admin/wearables?status=&q= (kèm counts theo trạng thái) · #70 POST (nhập vòng)
//   · #71 PUT { action, note } (thu hồi / báo hỏng / báo mất / sửa xong / tìm thấy — menu Xử lý chỉ hiện thao tác hợp lệ)
//   · POST /admin/wearables/:id/report — "Báo nhân viên trực" cho vòng Chờ kiểm tra (người nhận = NV theo dõi được phân công,
//     chưa phân công → khoá + đường dẫn tới Phân công; đã báo chưa xử lý → khoá). Tự tải lại khi socket báo 'wearable.updated'.
//   · #71b PATCH { model } (sửa model, mã vòng không đổi) · #71c GET /:id (chi tiết + nhật ký + cách xử lý — WearableDetail)
//   · #70b POST /admin/wearables/import — nhập nhiều vòng từ file Excel (WearableImport: chọn file → kiểm tra → nhập)
// Tab Camera: #72 GET /admin/cameras?q=&state=&approval= — không có hình (QT-02). Camera người thân thêm phải được duyệt:
//   #72b POST /admin/cameras/:id/review { action: APPROVE | REJECT, reason } — Chờ duyệt lên đầu bảng, số chờ duyệt ở nhãn tab.
//   ?tab=cameras mở thẳng tab Camera (bấm số đỏ ở menu Thiết bị khi có camera chờ duyệt).
// Tab Vòng tay có 2 tab con: Kho vòng tay (bảng ở trên) · Đang dùng (WearablesInUse: giám sát đeo vòng, biểu đồ nhịp tim khi
// mở rộng dòng). ?view=bands mở thẳng tab Đang dùng (từ thông báo nổi WearableAlert).
import { App, Badge, Button, Dropdown, Form, Input, Modal, Select, Space, Table, Tabs, Tag, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import WearablesInUse from './WearablesInUse.jsx'
import WearableImport from './WearableImport.jsx'
import { PAGE_SIZE, callApi } from '../../api.js'
import { formatTime } from '../../labels.js'
import { useSocketEvent } from '../../socket.js'
import WearableDetail, { BAND_STATE, REPORT_STATUS, WEARABLE_STATUS, actionsOf, useWearableAction } from './WearableDetail.jsx'

const CAMERA_STATE = { ONLINE: ['Hoạt động', 'green'], OFFLINE: ['Mất kết nối', 'red'], DISABLED: ['Tắt giám sát', 'default'] }
const CAMERA_APPROVAL = { PENDING: ['Chờ duyệt', 'orange'], APPROVED: ['Đã duyệt', 'green'], REJECTED: ['Từ chối', 'red'] }
const tag = (map) => (v) => <Tag color={map[v][1]}>{map[v][0]}</Tag>
const options = (map) => Object.entries(map).map(([value, [label]]) => ({ value, label }))

// Bảng có ô tìm + lọc trạng thái + phân trang server; path = API danh sách, filterKey = tên tham số lọc
function useList(path, filterKey) {
  const [query, setQuery] = useState({ q: '', filter: null, page: 1 })
  const [data, setData] = useState(null)
  const { message } = App.useApp()

  const load = useCallback(() => {
    const p = new URLSearchParams({ page: query.page, size: PAGE_SIZE })
    if (query.q) p.set('q', query.q)
    if (query.filter) p.set(filterKey, query.filter)
    for (const [k, v] of Object.entries(query)) if (!['q', 'filter', 'page'].includes(k) && v) p.set(k, v) // bộ lọc thêm, vd approval
    callApi('GET', `${path}?${p}`)
      .then(setData)
      .catch((e) => message.error(e.message))
  }, [path, filterKey, query, message])

  useEffect(() => {
    load()
  }, [load])

  const set = (key) => (value) => setQuery((q) => ({ ...q, [key]: value ?? (key === 'q' ? '' : null), page: 1 }))
  const tableProps = {
    rowKey: 'id',
    loading: data === null,
    dataSource: data?.items ?? [],
    pagination: { current: query.page, pageSize: PAGE_SIZE, total: data?.total ?? 0, onChange: (page) => setQuery((q) => ({ ...q, page })), showSizeChanger: false },
  }
  return { load, set, tableProps, query, data }
}

function WearablesTab() {
  const { load, set, tableProps, query, data } = useList('/admin/wearables', 'status')
  const [detailId, setDetailId] = useState(null) // vòng đang xem chi tiết (null = đóng)
  const action = useWearableAction(load)
  useSocketEvent('wearable.updated', load) // job chờ kiểm tra / nhân viên cập nhật / Admin khác → bảng tự cập nhật
  const [adding, setAdding] = useState(false)
  const [importing, setImporting] = useState(false) // hộp nhập từ Excel
  const [saving, setSaving] = useState(false)
  const [form] = Form.useForm()
  const [editing, setEditing] = useState(null) // null = form sửa đóng · Wearable = đang sửa vòng đó
  const [savingEdit, setSavingEdit] = useState(false)
  const [editForm] = Form.useForm()
  const { message, modal } = App.useApp()

  // "Báo nhân viên trực" cho vòng Chờ kiểm tra — người nhận là NV theo dõi được phân công cho NCT (w.monitor)
  function reportStaff(w) {
    modal.confirm({
      title: `Báo nhân viên trực — vòng ${w.code}?`,
      content: `Gửi tới ${w.monitor.fullName}: vòng ${w.code} của ${w.elder?.fullName ?? ''}, lần cuối có tín hiệu ${w.lastSeenAt ? formatTime(w.lastSeenAt) : 'chưa có'}.`,
      okText: 'Báo nhân viên',
      cancelText: 'Hủy',
      onOk: () =>
        callApi('POST', `/admin/wearables/${w.id}/report`)
          .then(() => {
            message.success(`Đã báo ${w.monitor.fullName}`)
            load()
          })
          .catch((e) => message.error(e.details?.[0]?.message || e.message)),
    })
  }

  // Menu Xử lý: thao tác hợp lệ với trạng thái hiện tại; vòng Chờ kiểm tra chỉ có "Báo nhân viên trực"
  function menuItems(w) {
    if (w.status === 'PENDING_CHECK') {
      if (!w.monitor) {
        return [{ key: 'report', disabled: true, label: <span>Chưa phân công nhân viên theo dõi — <Link to="/admin/assign">Phân công</Link></span> }]
      }
      if (w.openReport) return [{ key: 'report', disabled: true, label: `Đã báo ${w.openReport.monitor?.fullName ?? ''} — ${REPORT_STATUS[w.openReport.status][0]}` }]
      return [{ key: 'report', label: 'Báo nhân viên trực' }]
    }
    return actionsOf(w.status).map(([key, a]) => ({ key, label: a.label, danger: a.danger }))
  }

  // Sửa model (#71b PATCH) — mã vòng chỉ hiện, không sửa được
  function openEdit(w) {
    editForm.setFieldsValue({ code: w.code, model: w.model })
    setEditing(w)
  }

  async function saveEdit({ model }) {
    setSavingEdit(true)
    try {
      await callApi('PATCH', `/admin/wearables/${editing.id}`, { model })
      message.success('Đã sửa model')
      setEditing(null)
      load()
    } catch (e) {
      if (e.details) editForm.setFields(e.formErrors())
      else message.error(e.message)
    } finally {
      setSavingEdit(false)
    }
  }

  async function add(values) {
    setSaving(true)
    try {
      await callApi('POST', '/admin/wearables', values)
      message.success('Đã nhập vòng tay')
      setAdding(false)
      form.resetFields()
      load()
    } catch (e) {
      if (e.details) form.setFields(e.formErrors())
      else message.error(e.message)
    }
    setSaving(false)
  }

  const columns = [
    {
      title: 'Mã vòng',
      dataIndex: 'code',
      render: (code, w) => (
        <Typography.Link onClick={() => setDetailId(w.id)}>{code}</Typography.Link>
      ),
    },
    { title: 'Model', dataIndex: 'model' },
    {
      title: 'Trạng thái',
      render: (_, w) => (
        <>
          {tag(WEARABLE_STATUS)(w.status)}
          {w.openReport && (
            <div>
              <Typography.Text type="secondary">
                Đã báo NV · {formatTime(w.openReport.createdAt)} · {REPORT_STATUS[w.openReport.status][0]}
                {w.openReport.responder ? ` (${w.openReport.responder.fullName})` : ''}
              </Typography.Text>
            </div>
          )}
        </>
      ),
    },
    { title: 'Người cao tuổi', dataIndex: 'elder', render: (e) => e?.fullName ?? '—' },
    {
      title: 'Nhân viên phụ trách', // NV theo dõi được phân công cho NCT — người sẽ nhận "Báo nhân viên trực"
      render: (_, w) =>
        !w.elder ? (
          '—'
        ) : w.monitor ? (
          <Link to={`/admin/assign?assigned=true&monitorId=${w.monitor.id}`}>{w.monitor.fullName}</Link>
        ) : (
          <Link to="/admin/assign">
            <Tag color="orange">Chưa phân công</Tag>
          </Link>
        ),
    },
    {
      title: 'Kết nối', // FR-33: trạng thái vòng + đang đeo
      render: (_, w) =>
        !['ASSIGNED', 'PENDING_CHECK'].includes(w.status) ? (
          '—'
        ) : (
          <>
            {tag(BAND_STATE)(w.state)}
            {w.state === 'ONLINE' && w.worn !== null && (w.worn ? 'Đang đeo' : 'Chưa đeo')}
          </>
        ),
    },
    { title: 'Pin', dataIndex: 'battery', render: (b) => (b === null ? '—' : `${b}%`) },
    { title: 'Lần cuối có dữ liệu', dataIndex: 'lastSeenAt', render: (t) => (t ? formatTime(t) : 'Chưa có') },
    {
      title: '',
      render: (_, w) => (
        <Space>
          <Button size="small" color="primary" variant="outlined" onClick={() => setDetailId(w.id)}>
            Chi tiết
          </Button>
          <Button size="small" type="primary" onClick={() => openEdit(w)}>
            Sửa
          </Button>
          {menuItems(w).length > 0 && (
            <Dropdown
              trigger={['click']}
              menu={{
                items: menuItems(w),
                onClick: ({ key }) => (key === 'report' ? reportStaff(w) : action.open(w, key)),
              }}
            >
              <Button size="small" color="primary" variant="outlined">
                Xử lý ▾
              </Button>
            </Dropdown>
          )}
        </Space>
      ),
    },
  ]

  const counts = data?.counts
  return (
    <>
      {/* Số vòng theo trạng thái (cả kho) — bấm để lọc; Hỏng / Mất là việc cần xử lý */}
      {counts && (
        <Space wrap style={{ marginBottom: 12 }}>
          {Object.entries(WEARABLE_STATUS).map(([s, [label, color]]) => (
            <Tag.CheckableTag key={s} checked={query.filter === s} onChange={(on) => set('filter')(on ? s : null)}>
              <Badge color={color === 'default' ? '#999' : color} text={`${label}: ${counts[s] ?? 0}`} />
            </Tag.CheckableTag>
          ))}
          {counts.BROKEN + counts.LOST > 0 && (
            <Typography.Text type="danger">{counts.BROKEN + counts.LOST} vòng hỏng / mất đang chờ xử lý</Typography.Text>
          )}
        </Space>
      )}
      <Space style={{ marginBottom: 16 }}>
        <Input.Search allowClear placeholder="Tìm mã vòng" style={{ width: 220 }} onSearch={(v) => set('q')(v.trim())} />
        <Select allowClear placeholder="Trạng thái" style={{ width: 160 }} options={options(WEARABLE_STATUS)} value={query.filter} onChange={set('filter')} />
        <Button type="primary" onClick={() => setAdding(true)}>
          Nhập vòng tay
        </Button>
        <Button onClick={() => setImporting(true)}>Nhập từ Excel</Button>
      </Space>
      <Table columns={columns} {...tableProps} locale={{ emptyText: 'Kho chưa có vòng tay' }} />
      {action.modal}
      <WearableImport open={importing} onClose={() => setImporting(false)} onImported={load} />
      <WearableDetail wearableId={detailId} onClose={() => setDetailId(null)} onChanged={load} />

      <Modal title="Nhập vòng tay" open={adding} okText="Lưu" cancelText="Hủy" okButtonProps={{ loading: saving }} onOk={() => form.submit()} onCancel={() => setAdding(false)}>
        <Form form={form} layout="vertical" onFinish={add}>
          <Form.Item name="code" label="Mã vòng (in trên hộp)" rules={[{ required: true, message: 'Vui lòng nhập mã vòng' }]}>
            <Input placeholder="EC-0001" />
          </Form.Item>
          <Form.Item name="model" label="Model" rules={[{ required: true, message: 'Vui lòng nhập model' }]}>
            <Input placeholder="nRF52840-MAX30102-MPU6050 v2" />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title={editing ? `Sửa vòng ${editing.code}` : 'Sửa vòng tay'}
        open={!!editing}
        okText="Lưu"
        cancelText="Hủy"
        okButtonProps={{ loading: savingEdit }}
        onOk={() => editForm.submit()}
        onCancel={() => setEditing(null)}
        forceRender
      >
        <Form form={editForm} layout="vertical" onFinish={saveEdit}>
          <Form.Item name="code" label="Mã vòng (in trên hộp, không sửa được)">
            <Input disabled />
          </Form.Item>
          <Form.Item name="model" label="Model" rules={[{ required: true, whitespace: true, max: 100, message: 'Model bắt buộc, tối đa 100 ký tự' }]}>
            <Input />
          </Form.Item>
        </Form>
      </Modal>
    </>
  )
}

// Duyệt camera người thân thêm. onChanged: báo trang (số chờ duyệt ở nhãn tab) và menu đếm lại.
function CamerasTab({ onChanged }) {
  const { load, set, tableProps, query } = useList('/admin/cameras', 'state')
  const [rejecting, setRejecting] = useState(null) // camera đang mở hộp từ chối
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(null) // id camera đang gửi
  const { message, modal } = App.useApp()

  async function review(c, action, why) {
    setBusy(c.id)
    try {
      await callApi('POST', `/admin/cameras/${c.id}/review`, { action, reason: why })
      message.success(action === 'APPROVE' ? `Đã duyệt camera "${c.name}"` : `Đã từ chối camera "${c.name}"`)
      setRejecting(null)
      setReason('')
      load()
      onChanged()
      window.dispatchEvent(new Event('menu-count-refresh')) // số đỏ "Thiết bị" trên menu
    } catch (e) {
      message.error(e.details?.[0]?.message || e.message)
    }
    setBusy(null)
  }

  function approve(c) {
    modal.confirm({
      title: `Duyệt camera "${c.name}"?`,
      content: `Camera của ${c.elder.fullName} sẽ bắt đầu được giám sát và xem trực tiếp được.`,
      okText: 'Duyệt',
      cancelText: 'Hủy',
      onOk: () => review(c, 'APPROVE'),
    })
  }

  const columns = [
    { title: 'Mã cam', dataIndex: 'serial', render: (s) => s ?? '—' },
    { title: 'Người cao tuổi', dataIndex: 'elder', render: (e) => e.fullName },
    {
      title: 'Người thân thêm',
      dataIndex: 'family',
      render: (f) =>
        f ? (
          <>
            {f.fullName ?? '—'}
            <br />
            <Typography.Text type="secondary">{f.phone}</Typography.Text>
          </>
        ) : (
          '—'
        ),
    },
    { title: 'Tên camera', dataIndex: 'name' },
    { title: 'Phòng', dataIndex: 'roomLocation' },
    { title: 'Loại', dataIndex: 'provider', render: (p) => (p === 'IMOU' ? 'Imou' : 'RTSP') },
    { title: 'Ngày thêm', dataIndex: 'createdAt', render: (t) => (t ? formatTime(t) : '—') },
    {
      title: 'Duyệt',
      dataIndex: 'approval',
      render: (a, c) => (
        <>
          {tag(CAMERA_APPROVAL)(a)}
          {a === 'REJECTED' && c.rejectReason && (
            <div>
              <Typography.Text type="secondary">{c.rejectReason}</Typography.Text>
            </div>
          )}
        </>
      ),
    },
    { title: 'Trạng thái', dataIndex: 'state', render: (s, c) => (c.approval === 'APPROVED' ? tag(CAMERA_STATE)(s) : '—') },
    { title: 'Hoạt động lần cuối', dataIndex: 'lastSeenAt', render: (t) => (t ? formatTime(t) : 'Chưa có') },
    {
      title: '',
      render: (_, c) =>
        c.approval === 'PENDING' && (
          <Space>
            <Button size="small" color="green" variant="solid" loading={busy === c.id} onClick={() => approve(c)}>
              Duyệt
            </Button>
            <Button size="small" color="danger" variant="solid" disabled={busy === c.id} onClick={() => setRejecting(c)}>
              Từ chối
            </Button>
          </Space>
        ),
    },
  ]
  return (
    <>
      <Space style={{ marginBottom: 16 }} wrap>
        <Input.Search allowClear placeholder="Tìm tên NCT, camera hoặc mã cam" style={{ width: 260 }} onSearch={(v) => set('q')(v.trim())} />
        <Select allowClear placeholder="Duyệt" style={{ width: 160 }} options={options(CAMERA_APPROVAL)} value={query.approval ?? null} onChange={set('approval')} />
        <Select allowClear placeholder="Trạng thái" style={{ width: 160 }} options={options(CAMERA_STATE)} onChange={set('filter')} />
      </Space>
      <Table columns={columns} {...tableProps} scroll={{ x: 'max-content' }} locale={{ emptyText: 'Chưa có camera' }} />

      <Modal
        title={rejecting ? `Từ chối camera "${rejecting.name}"` : 'Từ chối camera'}
        open={!!rejecting}
        okText="Từ chối"
        cancelText="Hủy"
        okButtonProps={{ danger: true, disabled: !reason.trim(), loading: !!busy }}
        onOk={() => review(rejecting, 'REJECT', reason.trim())}
        onCancel={() => {
          setRejecting(null)
          setReason('')
        }}
      >
        <Typography.Paragraph type="secondary">Người thân sẽ nhận thông báo kèm lý do, sửa lại thông tin camera rồi gửi duyệt lại.</Typography.Paragraph>
        <Input.TextArea
          placeholder="Lý do từ chối (bắt buộc), vd: Serial không khớp với camera đã bán"
          maxLength={200}
          showCount
          value={reason}
          onChange={(e) => setReason(e.target.value)}
        />
      </Modal>
    </>
  )
}

export default function C12DevicesPage() {
  const [params] = useSearchParams()
  const view = params.get('view') // bands = mở thẳng tab con Đang dùng (từ thông báo nổi); còn lại = Kho vòng tay
  const [pending, setPending] = useState(0) // số camera chờ duyệt (nhãn tab Camera)
  const loadPending = useCallback(() => {
    callApi('GET', '/admin/cameras?approval=PENDING&size=1')
      .then((d) => setPending(d.counts.PENDING))
      .catch(() => {})
  }, [])
  useEffect(loadPending, [loadPending])
  return (
    <>
      <Typography.Title level={3}>Thiết bị</Typography.Title>
      <Tabs
        destroyOnHidden
        key={params.get('tab') || 'wearables'} // đổi ?tab= khi đang ở trang → mở lại đúng tab
        defaultActiveKey={params.get('tab') === 'cameras' ? 'cameras' : 'wearables'}
        items={[
          {
            key: 'wearables',
            label: 'Vòng tay',
            children: (
              <Tabs
                key={view || 'stock'} // đổi ?view= khi đang ở trang → mở lại đúng tab con
                defaultActiveKey={view === 'bands' ? 'bands' : 'stock'}
                items={[
                  { key: 'stock', label: 'Kho vòng tay', children: <WearablesTab /> },
                  { key: 'bands', label: 'Đang dùng', children: <WearablesInUse /> },
                ]}
              />
            ),
          },
          {
            key: 'cameras',
            label: (
              <Badge count={pending} size="small" offset={[8, -2]}>
                Camera
              </Badge>
            ),
            children: <CamerasTab onChanged={loadPending} />,
          },
        ]}
      />
    </>
  )
}
