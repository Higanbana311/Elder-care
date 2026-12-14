// SCR-C09 — thẻ một NCT trong ngăn kéo người thân (FR-60, #65): NV phụ trách, gói dịch vụ đang chạy + 5 lần mua gần nhất,
// thiết bị liên quan (máy NCT, vòng tay, camera). Không có dữ liệu sức khỏe.
import { Card, Descriptions, Space, Table, Tag, Typography } from 'antd'
import { Link } from 'react-router'
import { TIER_LABELS, formatDate, formatTime } from '../../labels.js'
import PlanTag from '../../PlanTag.jsx'

const STATE = { ONLINE: ['Đang kết nối', 'green'], OFFLINE: ['Mất kết nối', 'red'], NEVER: ['Chưa kết nối', 'default'], DISABLED: ['Tắt giám sát', 'default'] }
const BAND_STATUS = { IN_STOCK: 'Trong kho', ASSIGNED: 'Đang dùng', PENDING_CHECK: 'Chờ kiểm tra', BROKEN: 'Hỏng', LOST: 'Mất' }
const SUB_STATUS = { PENDING: ['Chờ thanh toán', 'gold'], ACTIVE: ['Đã thanh toán', 'green'], FAILED: ['Thất bại', 'red'] }

const stateTag = (s) => <Tag color={STATE[s][1]}>{STATE[s][0]}</Tag>
const money = (v) => v.toLocaleString('vi-VN') + ' đ'

const SUB_COLUMNS = [
  { title: 'Gói', render: (_, s) => s.packageName ?? TIER_LABELS[s.tier] },
  { title: 'Số tiền', dataIndex: 'amount', render: money },
  { title: 'Trạng thái', dataIndex: 'status', render: (v) => <Tag color={SUB_STATUS[v][1]}>{SUB_STATUS[v][0]}</Tag> },
  { title: 'Hiệu lực', render: (_, s) => (s.startDate ? `${formatDate(s.startDate)} – ${formatDate(s.endDate)}` : '—') },
  { title: 'Ngày mua', dataIndex: 'createdAt', render: formatTime },
]

export default function FamilyElderCard({ elder }) {
  const { phone, wearable, cameras } = elder.devices
  return (
    <Card
      size="small"
      title={elder.fullName}
      extra={<PlanTag plan={elder.plan} />}
      style={{ marginBottom: 16 }}
    >
      <Typography.Text type="secondary">{elder.address}</Typography.Text>
      <div style={{ margin: '4px 0 12px' }}>
        NV theo dõi phụ trách: {elder.monitor?.fullName ?? <Tag color="orange">Chưa phân công</Tag>}
      </div>

      <Typography.Text strong>Thiết bị</Typography.Text>
      <Descriptions bordered size="small" column={1} style={{ margin: '8px 0 16px' }}>
        <Descriptions.Item label="Máy NCT">
          {phone ? (
            <Space size={4} wrap>
              {stateTag(phone.state)}
              <span>gắn {formatDate(phone.pairedAt)}</span>
              <Typography.Text type="secondary">· lần cuối {formatTime(phone.lastSeenAt)}</Typography.Text>
            </Space>
          ) : (
            <Typography.Text type="secondary">Chưa gắn máy</Typography.Text>
          )}
        </Descriptions.Item>
        <Descriptions.Item label="Vòng tay">
          {wearable ? (
            <Space size={4} wrap>
              <Link to={`/admin/devices`}>{wearable.code}</Link>
              <Typography.Text type="secondary">{wearable.model}</Typography.Text>
              <Tag>{BAND_STATUS[wearable.status]}</Tag>
              {stateTag(wearable.state)}
              {wearable.battery !== null && <span>Pin {wearable.battery}%</span>}
              {wearable.worn === false && <Tag color="orange">Đang tháo</Tag>}
            </Space>
          ) : (
            <Typography.Text type="secondary">Chưa ghép vòng</Typography.Text>
          )}
        </Descriptions.Item>
        <Descriptions.Item label={`Camera (${cameras.length})`}>
          {cameras.length ? (
            <Space direction="vertical" size={2}>
              {cameras.map((c) => (
                <span key={c.id}>
                  {c.name} {stateTag(c.state)}
                </span>
              ))}
            </Space>
          ) : (
            <Typography.Text type="secondary">Chưa có camera</Typography.Text>
          )}
        </Descriptions.Item>
      </Descriptions>

      <Typography.Text strong>Gói dịch vụ đã mua</Typography.Text>
      <Table
        style={{ marginTop: 8 }}
        size="small"
        rowKey="id"
        columns={SUB_COLUMNS}
        dataSource={elder.subscriptions}
        pagination={false}
        locale={{ emptyText: 'Chưa mua gói nào' }}
      />
    </Card>
  )
}
