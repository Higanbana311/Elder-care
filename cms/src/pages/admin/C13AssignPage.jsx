// SCR-C13 — Phân công NCT (FR-64) — Admin
// API: #73 GET /admin/elders?assigned=false|true&monitorId= · #74 PUT /admin/elders/assign · #59 GET /admin/users?role=MONITOR
// Tab "Chưa phân công": NCT có gói còn hiệu lực, chưa giao ai hoặc người được giao đã bị khóa (QT-14).
// Tab "Đã phân công": lọc theo nhân viên. Chọn nhiều dòng → "Giao cho…" → chọn NV theo dõi → lưu.
// Tab + bộ lọc nằm trên đường dẫn (F5 / gửi link / quay lại vẫn đúng): /admin/assign = Chưa phân công,
// /admin/assign?assigned=true[&monitorId=…] = Đã phân công (lọc theo nhân viên).
// NCT được chọn có sự cố đang mở (hasOpenIncident) → hộp xác nhận "Sự cố đang mở của … sẽ chuyển sang {tên}" trước khi lưu.
import { App, Button, Modal, Select, Space, Table, Tabs, Tag, Typography } from 'antd'
import { useCallback, useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router'
import { PAGE_SIZE, callApi } from '../../api.js'
import { formatDate } from '../../labels.js'
import PlanTag from '../../PlanTag.jsx'


export default function C13AssignPage() {
  const [params, setParams] = useSearchParams()
  const tab = params.get('assigned') === 'true' ? 'true' : 'false' // giá trị ?assigned=
  const monitorId = tab === 'true' ? params.get('monitorId') : null // lọc ở tab "Đã phân công"
  const [page, setPage] = useState(1)
  const [result, setResult] = useState({ items: [], total: 0 })
  const [unassignedTotal, setUnassignedTotal] = useState(0)
  const [loading, setLoading] = useState(false)
  const [selected, setSelected] = useState([]) // id NCT đã chọn
  const [selectedRows, setSelectedRows] = useState([]) // dòng đã chọn (kể cả ở trang khác) — để biết sự cố đang mở
  const [monitors, setMonitors] = useState([]) // NV theo dõi đang hoạt động
  const [assignOpen, setAssignOpen] = useState(false)
  const [target, setTarget] = useState(null) // NV nhận
  const [saving, setSaving] = useState(false)
  const { message, modal } = App.useApp()

  // Tải bảng NCT theo tab + trang (#73); luôn cập nhật số đếm của tab "Chưa phân công".
  // Chỉ nhận kết quả của lần tải mới nhất: đổi tab nhanh thì kết quả tab cũ về sau không ghi đè bảng tab mới.
  const latest = useRef(0)
  const load = useCallback(async () => {
    const id = ++latest.current
    setLoading(true)
    try {
      let path = `/admin/elders?assigned=${tab}&page=${page}&size=${PAGE_SIZE}`
      if (tab === 'true' && monitorId) path += `&monitorId=${monitorId}`
      const [list, todo] = await Promise.all([callApi('GET', path), callApi('GET', '/admin/elders?assigned=false&size=1')])
      if (id !== latest.current) return
      setResult(list)
      setUnassignedTotal(todo.total)
    } catch (e) {
      if (id === latest.current) message.error(e.message)
    }
    if (id === latest.current) setLoading(false)
  }, [tab, page, monitorId, message])

  // Danh sách NV theo dõi đang hoạt động kèm số NCT đang giao (#59)
  const loadMonitors = useCallback(async () => {
    try {
      const data = await callApi('GET', '/admin/users?role=MONITOR&status=ACTIVE&size=100')
      setMonitors(data.items)
    } catch (e) {
      message.error(e.message)
    }
  }, [message])

  // Đổi tab / bộ lọc → bỏ dữ liệu của tab cũ ngay (cột của hai tab khác nhau), rồi tải lại
  useEffect(() => {
    setResult({ items: [], total: 0 })
  }, [tab, monitorId])

  useEffect(() => {
    load()
  }, [load])

  useEffect(() => {
    loadMonitors()
  }, [loadMonitors])

  // Đổi tab / bộ lọc = đổi đường dẫn (có lịch sử để bấm "Quay lại")
  function changeTab(key) {
    setParams(key === 'true' ? { assigned: 'true' } : {})
    setPage(1)
    select([], [])
  }
  function changeMonitor(id) {
    setParams(id ? { assigned: 'true', monitorId: id } : { assigned: 'true' })
    setPage(1)
  }

  function select(keys, rows) {
    setSelected(keys)
    setSelectedRows(rows)
  }

  // Bấm "Lưu": có NCT đang có sự cố mở → hỏi xác nhận trước (FSD SCR-C13), không thì giao luôn
  function confirmAssign() {
    const withIncident = selectedRows.filter((r) => r?.hasOpenIncident)
    if (withIncident.length === 0) return assign()
    const name = monitors.find((m) => m.id === target)?.fullName
    modal.confirm({
      title: 'Chuyển sự cố đang mở',
      content: `Sự cố đang mở của ${withIncident.map((r) => r.fullName).join(', ')} sẽ chuyển sang ${name}.`,
      okText: 'Giao',
      cancelText: 'Hủy',
      onOk: assign,
    })
  }

  // LUỒNG GIAO (C13):
  // Bước 1: chọn NCT ở bảng → "Giao cho…" → chọn NV theo dõi
  // Bước 2: PUT /admin/elders/assign { elderIds, monitorId }
  // Bước 3: tải lại bảng và số NCT đang giao của từng NV
  async function assign() {
    setSaving(true)
    try {
      const data = await callApi('PUT', '/admin/elders/assign', { elderIds: selected, monitorId: target })
      const name = monitors.find((m) => m.id === target)?.fullName ?? ''
      message.success(`Đã giao ${data.updated} người cao tuổi cho ${name} — xem ở tab "Đã phân công"`)
      window.dispatchEvent(new Event('menu-count-refresh')) // số đỏ "Phân công" trên menu đếm lại ngay
      setAssignOpen(false)
      setTarget(null)
      select([], [])
      load()
      loadMonitors()
    } catch (e) {
      message.error(e.details?.[0]?.message || e.message)
    }
    setSaving(false)
  }

  const columns = [
    { title: 'Người cao tuổi', dataIndex: 'fullName' },
    { title: 'Tuổi', dataIndex: 'age', width: 80 },
    {
      title: 'Gói',
      dataIndex: 'plan',
      render: (plan) => <PlanTag plan={plan} />,
    },
    {
      title: 'Ngày kích hoạt',
      dataIndex: 'activatedAt',
      render: formatDate,
    },
    tab === 'false'
      ? {
          title: 'Lý do',
          dataIndex: 'assignedTo',
          render: (a) => (a ? <Tag color="red">Nhân viên đã bị khóa ({a.fullName})</Tag> : <Tag color="blue">Mới kích hoạt</Tag>),
        }
      : {
          title: 'Nhân viên theo dõi',
          dataIndex: 'assignedTo',
          render: (a) =>
            a ? (
              <>
                {a.fullName ?? '—'} {a.status === 'LOCKED' && <Tag color="red">Đã khóa</Tag>}
              </>
            ) : (
              <Tag>Chưa phân công</Tag>
            ),
        },
  ]

  const table = (
    <>
      <Space style={{ marginBottom: 16 }}>
        {tab === 'true' && (
          <Select
            allowClear
            placeholder="Lọc theo nhân viên"
            style={{ width: 260 }}
            value={monitorId}
            onChange={(v) => changeMonitor(v ?? null)}
            options={monitors.map((m) => ({ value: m.id, label: m.fullName }))}
          />
        )}
        <Button type="primary" disabled={selected.length === 0} onClick={() => setAssignOpen(true)}>
          Giao cho… {selected.length > 0 && `(${selected.length})`}
        </Button>
      </Space>
      <Table
        rowKey="id"
        loading={loading}
        columns={columns}
        dataSource={result.items}
        rowSelection={{ selectedRowKeys: selected, onChange: select, preserveSelectedRowKeys: true }}
        pagination={{ current: page, pageSize: PAGE_SIZE, total: result.total, onChange: setPage, showSizeChanger: false }}
        locale={{ emptyText: tab === 'false' ? 'Không có người cao tuổi cần phân công' : 'Không có dữ liệu' }}
      />
    </>
  )

  return (
    <>
      <Typography.Title level={3}>Phân công người cao tuổi</Typography.Title>
      <Tabs
        activeKey={tab}
        onChange={changeTab}
        items={[
          { key: 'false', label: `Chưa phân công (${unassignedTotal})`, children: table },
          { key: 'true', label: 'Đã phân công', children: table },
        ]}
      />

      <Modal
        title={`Giao ${selected.length} người cao tuổi cho…`}
        open={assignOpen}
        okText="Lưu"
        cancelText="Hủy"
        okButtonProps={{ disabled: !target, loading: saving }}
        onOk={confirmAssign}
        onCancel={() => setAssignOpen(false)}
      >
        <Select
          showSearch
          optionFilterProp="label"
          placeholder="Chọn nhân viên theo dõi"
          style={{ width: '100%' }}
          value={target}
          onChange={setTarget}
          options={monitors.map((m) => ({ value: m.id, label: `${m.fullName} — đang giao ${m.assignedCount} NCT` }))}
        />
      </Modal>
    </>
  )
}
