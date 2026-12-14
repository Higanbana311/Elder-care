// Cảnh báo "NCT không đeo vòng" toàn cục — chỉ gắn ở khung trang của Admin.
// Socket 'wearable.notWorn' { elderId } (backend báo khi NCT tháo vòng quá 12 giờ, rồi cứ 12 giờ báo lại nếu chưa đeo)
// → thông báo nổi góc phải (tên NCT, tháo từ lúc nào, NV phụ trách) + nút "Xem" mở Thiết bị → Vòng tay → Đang dùng.
// Không có âm báo: không phải sự cố khẩn cấp.
import { App, Button } from 'antd'
import { useCallback } from 'react'
import { useNavigate } from 'react-router'
import { callApi } from '../../api.js'
import { formatTime } from '../../labels.js'
import { useSocketEvent } from '../../socket.js'

export default function WearableAlert() {
  const { notification } = App.useApp()
  const navigate = useNavigate()

  const onNotWorn = useCallback(
    async ({ elderId }) => {
      const data = await callApi('GET', '/admin/not-worn').catch(() => null)
      const item = data?.items.find((i) => i.elder.id === elderId)
      if (!item) return // đã đeo lại
      const key = 'not-worn-' + elderId
      notification.info({
        key,
        message: `${item.elder.fullName} không đeo vòng quá ${data.alertHours} giờ`,
        description: `Tháo vòng từ ${formatTime(item.notWornSince)}. ${
          item.monitor ? `NV phụ trách: ${item.monitor.fullName}.` : 'NCT chưa phân công NV theo dõi.'
        }`,
        duration: 0,
        btn: (
          <Button
            type="primary"
            size="small"
            onClick={() => {
              notification.destroy(key)
              navigate('/admin/devices?view=bands')
            }}
          >
            Xem
          </Button>
        ),
      })
    },
    [notification, navigate],
  )
  useSocketEvent('wearable.notWorn', onNotWorn)
  return null
}
