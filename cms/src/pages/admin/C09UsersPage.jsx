// SCR-C09 — Người dùng (FR-60) — Admin
// API: #59 GET /admin/users?role=FAMILY&q=&status= · #65 GET /admin/users/:id · #62–#64 (UserActions)
// Bảng người thân (kèm tên NCT đang quản lý); chạm dòng → ngăn kéo phải: hồ sơ, rồi mỗi NCT một thẻ — NV phụ trách,
// gói dịch vụ, thiết bị (máy NCT, vòng tay, camera) — FamilyElderCard. Không có dữ liệu sức khỏe.
import { App, Descriptions, Drawer, Input, Select, Space, Table, Tag, Typography } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { PAGE_SIZE, callApi } from '../../api.js'
import { formatTime } from '../../labels.js'
import FamilyElderCard from './FamilyElderCard.jsx'
import UserActions, { statusTag } from './UserActions.jsx'

export default function C09UsersPage() {
  const [q, setQ] = useState('')
  const [status, setStatus] = useState(null)
  const [page, setPage] = useState(1)
  const [data, setData] = useState(null) // null = đang tải
  const [detail, setDetail] = useState(null) // người đang mở ở ngăn kéo
  const { message } = App.useApp()

  const load = useCallback(() => {
    const query = new URLSearchParams({ role: 'FAMILY', page, size: PAGE_SIZE })
    if (q) query.set('q', q)
    if (status) query.set('status', status)
    callApi('GET', '/admin/users?' + query)
      .then(setData)
      .catch((e) => message.error(e.message))
  }, [q, status, page, message])

  useEffect(() => {
    load()
  }, [load])

  const openDetail = useCallback(
    (id) =>
      callApi('GET', `/admin/users/${id}`)
        .then(setDetail)
        .catch((e) => message.error(e.message)),
    [message],
  )

  // Sau khi khóa / mở khóa: tải lại bảng và ngăn kéo
  function changed() {
    load()
    if (detail) openDetail(detail.id)
  }

  const columns = [
    { title: 'Họ tên', dataIndex: 'fullName', width: '22%', ellipsis: true },
    { title: 'SĐT', dataIndex: 'phone', width: '16%' },
    { title: 'Ngày đăng ký', dataIndex: 'createdAt', width: '16%', render: (d) => new Date(d).toLocaleDateString('vi-VN') },
    {
      title: 'NCT đang quản lý',
      dataIndex: 'elders',
      width: '30%',
      render: (elders) =>
        elders?.length ? (
          <Space size={[0, 4]} wrap>
            {elders.map((e) => (
              <Tag key={e.id}>{e.fullName}</Tag>
            ))}
          </Space>
        ) : (
          <Typography.Text type="secondary">Chưa có</Typography.Text>
        ),
    },
    { title: 'Trạng thái', dataIndex: 'status', width: '16%', render: statusTag },
  ]

  return (
    <>
      <Typography.Title level={3}>Người dùng</Typography.Title>
      <Space style={{ marginBottom: 16 }}>
        <Input.Search
          allowClear
          placeholder="Tìm theo tên hoặc SĐT"
          style={{ width: 280 }}
          onSearch={(v) => {
            setQ(v.trim())
            setPage(1)
          }}
        />
        <Select
          allowClear
          placeholder="Trạng thái"
          style={{ width: 160 }}
          options={[
            { value: 'ACTIVE', label: 'Hoạt động' },
            { value: 'LOCKED', label: 'Đã khóa' },
          ]}
          onChange={(v) => {
            setStatus(v ?? null)
            setPage(1)
          }}
        />
      </Space>
      <Table
        rowKey="id"
        tableLayout="fixed"
        loading={data === null}
        columns={columns}
        dataSource={data?.items ?? []}
        pagination={{ current: page, pageSize: PAGE_SIZE, total: data?.total ?? 0, onChange: setPage, showSizeChanger: false }}
        onRow={(u) => ({ onClick: () => openDetail(u.id), style: { cursor: 'pointer' } })}
        locale={{ emptyText: 'Chưa có người dùng' }}
      />

      <Drawer title={detail?.fullName} open={!!detail} width={720} onClose={() => setDetail(null)}>
        {detail && (
          <>
            <Descriptions column={1} size="small" style={{ marginBottom: 16 }}>
              <Descriptions.Item label="SĐT">{detail.phone}</Descriptions.Item>
              <Descriptions.Item label="Ngày sinh">{detail.dob ? new Date(detail.dob).toLocaleDateString('vi-VN') : '—'}</Descriptions.Item>
              <Descriptions.Item label="Ngày đăng ký">{formatTime(detail.createdAt)}</Descriptions.Item>
              <Descriptions.Item label="Trạng thái">{statusTag(detail.status)}</Descriptions.Item>
              {detail.lockReason && <Descriptions.Item label="Lý do khóa">{detail.lockReason}</Descriptions.Item>}
            </Descriptions>
            <UserActions user={detail} onChanged={changed} />
            <Typography.Title level={5} style={{ marginTop: 24 }}>
              Người cao tuổi đang quản lý ({detail.elders.length})
            </Typography.Title>
            {detail.elders.length === 0 ? (
              <Typography.Text type="secondary">Chưa có người cao tuổi</Typography.Text>
            ) : (
              detail.elders.map((e) => <FamilyElderCard key={e.id} elder={e} />)
            )}
          </>
        )}
      </Drawer>
    </>
  )
}
