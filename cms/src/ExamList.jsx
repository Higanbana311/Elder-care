// Danh sách các lần khám sức khỏe của NCT (Mẫu số 03) cho C05, C07. records = MedicalRecord[] (api-spec §1.5), mới trước.
// Mỗi lần khám: ngày · nơi khám, phân loại sức khỏe, chỉ số chính (huyết áp đỏ khi ≥ 140/90), kết luận,
// các ô lâm sàng / cận lâm sàng đã nhập (thu gọn), link ảnh giấy khám.
import { Collapse, Descriptions, Empty, List, Space, Tag, Typography } from 'antd'
import { EXAM_LABELS, HEALTH_CLASS_LABELS, formatDate } from './labels.js'

const CLASS_COLORS = { I: 'green', II: 'green', III: 'orange', IV: 'red', V: 'red' }

export default function ExamList({ records }) {
  if (records.length === 0) return <Empty description="Chưa có lần khám nào" image={Empty.PRESENTED_IMAGE_SIMPLE} />
  return <List size="small" dataSource={records} renderItem={(r) => <List.Item style={{ display: 'block' }}><Exam r={r} /></List.Item>} />
}

function Exam({ r }) {
  const highBp = r.bpSys >= 140 || r.bpDia >= 90
  const details = Object.keys(EXAM_LABELS).filter((key) => r[key])
  return (
    <>
      <Space wrap>
        <Typography.Text strong>{formatDate(r.recordDate)}</Typography.Text>
        {r.place && <Typography.Text type="secondary">{r.place}</Typography.Text>}
        {r.healthClass && <Tag color={CLASS_COLORS[r.healthClass]}>{`Loại ${r.healthClass} · ${HEALTH_CLASS_LABELS[r.healthClass]}`}</Tag>}
        {r.file && (
          <a href={r.file.url} target="_blank" rel="noreferrer">
            Giấy khám
          </a>
        )}
      </Space>
      <div>
        {r.bpSys && r.bpDia && <Tag color={highBp ? 'red' : undefined}>{`HA ${r.bpSys}/${r.bpDia}`}</Tag>}
        {r.pulse && <Tag>{`Mạch ${r.pulse}`}</Tag>}
        {r.bmi && <Tag>{`BMI ${r.bmi}`}</Tag>}
        {r.height && <Tag>{`${r.height} cm`}</Tag>}
        {r.weight && <Tag>{`${r.weight} kg`}</Tag>}
      </div>
      {r.conclusion && <div style={{ marginTop: 4 }}>{r.conclusion}</div>}
      {details.length > 0 && (
        <Collapse
          ghost
          size="small"
          items={[
            {
              key: 'd',
              label: `Lâm sàng, cận lâm sàng (${details.length})`,
              children: (
                <Descriptions column={1} size="small">
                  {details.map((key) => (
                    <Descriptions.Item key={key} label={EXAM_LABELS[key]}>
                      {r[key]}
                    </Descriptions.Item>
                  ))}
                </Descriptions>
              ),
            },
          ]}
        />
      )}
    </>
  )
}
