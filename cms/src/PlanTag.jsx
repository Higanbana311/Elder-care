// Nhãn gói (FSD §2.3): xám "Chưa có gói" · teal "Basic · đến dd/MM/yyyy" · tím "Advanced · đến dd/MM/yyyy" ·
// còn ≤ 7 ngày → vàng "… còn {n} ngày". plan = Plan của api-spec ({ tier, endDate, daysLeft }) hoặc null.
import { Tag } from 'antd'
import { TIER_LABELS, formatDate } from './labels.js'

export default function PlanTag({ plan }) {
  if (!plan) return <Tag>Chưa có gói</Tag>
  const name = TIER_LABELS[plan.tier]
  if (plan.daysLeft <= 7) return <Tag color="gold">{`${name} · còn ${plan.daysLeft} ngày`}</Tag>
  return <Tag color={plan.tier === 'ADVANCED' ? 'purple' : 'cyan'}>{`${name} · đến ${formatDate(plan.endDate)}`}</Tag>
}
