// Biểu đồ nhịp tim dùng chung: C05 (#29, theo khoảng giờ) và C07 (chuỗi lúc phát hiện sự cố — heartRateSeries của #39).
import { formatTime } from '../../labels.js'

const PRIMARY = '#0B6E79'
const DANGER = '#B3261E'

// Đường nhịp tim trung bình + dải ngưỡng bình thường (SVG, một chuỗi nên không cần chú thích). Rê chuột lên điểm → số liệu.
export default function HeartRateChart({ points, low, high }) {
  const W = 600
  const H = 180
  const left = 32
  const right = 8
  const minY = Math.min(40, ...points.map((p) => p.min))
  const maxY = Math.max(150, ...points.map((p) => p.max))
  const y = (v) => H - ((v - minY) / (maxY - minY)) * H
  const x = (i) => left + (points.length === 1 ? (W - left - right) / 2 : (i * (W - left - right)) / (points.length - 1))
  const path = points.map((p, i) => `${i ? 'L' : 'M'}${x(i)},${y(p.avg)}`).join(' ')
  return (
    <svg viewBox={`0 0 ${W} ${H + 4}`} width="100%" role="img" aria-label={`Biểu đồ nhịp tim, ${points.length} điểm`}>
      <rect x={left} y={y(high)} width={W - left - right} height={y(low) - y(high)} fill={PRIMARY} opacity={0.08} />
      {[low, high].map((v) => (
        <g key={v}>
          <line x1={left} x2={W - right} y1={y(v)} y2={y(v)} stroke="#D9D9D9" />
          <text x={0} y={y(v) + 4} fontSize={11} fill="#5B6570">
            {v}
          </text>
        </g>
      ))}
      <path d={path} fill="none" stroke={PRIMARY} strokeWidth={2} strokeLinejoin="round" />
      {points.map((p, i) => {
        const out = p.avg < low || p.avg > high
        return (
          <g key={p.time}>
            {/* vùng rê chuột rộng hơn điểm vẽ */}
            <circle cx={x(i)} cy={y(p.avg)} r={8} fill="transparent">
              <title>{`${formatTime(p.time)} · TB ${p.avg} (thấp ${p.min}, cao ${p.max}) lần/phút`}</title>
            </circle>
            {out && <circle cx={x(i)} cy={y(p.avg)} r={4} fill={DANGER} pointerEvents="none" />}
          </g>
        )
      })}
    </svg>
  )
}
