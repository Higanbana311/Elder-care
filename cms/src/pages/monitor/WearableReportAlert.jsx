// Thông báo nổi khi Admin "Báo nhân viên trực" về vòng tay "Chờ kiểm tra" — gắn ở khung trang của NV theo dõi.
// Socket 'wearable.report' { message } (gửi cho NV theo dõi phụ trách NCT) → thông báo góc phải + nút "Xem" mở
// "Thiết bị cần xử lý". Không âm báo: không phải sự cố khẩn cấp.
import { App, Button } from 'antd'
import { useCallback } from 'react'
import { useNavigate } from 'react-router'
import { useSocketEvent } from '../../socket.js'

export default function WearableReportAlert() {
  const { notification } = App.useApp()
  const navigate = useNavigate()

  const onReport = useCallback(
    ({ reportId, message }) => {
      const key = 'wearable-report-' + reportId
      notification.warning({
        key,
        message: 'Admin báo vòng tay cần kiểm tra',
        description: message,
        duration: 0,
        actions: (
          <Button
            type="primary"
            size="small"
            onClick={() => {
              notification.destroy(key)
              navigate('/monitor/devices')
            }}
          >
            Xem
          </Button>
        ),
      })
    },
    [notification, navigate],
  )
  useSocketEvent('wearable.report', onReport)
  return null
}
