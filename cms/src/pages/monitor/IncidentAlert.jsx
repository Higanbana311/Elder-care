// Cảnh báo sự cố toàn cục (FSD SCR-C06 "Cảnh báo toàn cục", FR-43) — gắn ở khung trang của NV theo dõi.
// incident.new → thông báo nổi góc phải (tên NCT, nguồn, nút "Mở") + âm báo lặp mỗi 2 giây
// tới khi sự cố chuyển IN_PROGRESS hoặc nhân viên mở C07. Tab đang ẩn → thông báo trình duyệt.
import { App, Button } from 'antd'
import { useCallback, useEffect, useRef } from 'react'
import { useLocation, useNavigate } from 'react-router'
import { callApi } from '../../api.js'
import { SOURCE_LABELS, formatTime } from '../../labels.js'
import { useSocketEvent } from '../../socket.js'

// Tiếng "bíp" bằng Web Audio, không cần tệp âm thanh. Trình duyệt chỉ cho phát sau lần bấm đầu tiên trên trang.
let audio = null
function beep() {
  audio ??= new AudioContext()
  const osc = audio.createOscillator()
  const gain = audio.createGain()
  osc.frequency.value = 880
  gain.gain.value = 0.2
  osc.connect(gain).connect(audio.destination)
  osc.start()
  osc.stop(audio.currentTime + 0.4)
}

export default function IncidentAlert() {
  const ringing = useRef(new Set()) // id sự cố NEW đang kêu
  const { notification } = App.useApp()
  const navigate = useNavigate()
  const location = useLocation()

  // Âm báo lặp khi còn sự cố đang kêu; xin quyền thông báo trình duyệt một lần
  useEffect(() => {
    if ('Notification' in window && Notification.permission === 'default') Notification.requestPermission()
    const timer = setInterval(() => ringing.current.size > 0 && beep(), 2000)
    return () => clearInterval(timer)
  }, [])

  // Mở C07 của sự cố nào thì tắt chuông sự cố đó
  useEffect(() => {
    const id = location.pathname.match(/^\/incidents\/(\w+)/)?.[1]
    if (id) {
      ringing.current.delete(id)
      notification.destroy(id)
    }
  }, [location.pathname, notification])

  const onNew = useCallback(
    async ({ incidentId }) => {
      const inc = await callApi('GET', `/incidents/${incidentId}`).catch(() => null)
      if (!inc) return
      beep()
      // Đang mở đúng C07 của sự cố này (phát hiện mới gộp vào) → kêu 1 tiếng, không lặp, không hiện thông báo nổi (FSD SCR-C06)
      if (window.location.pathname === `/incidents/${incidentId}`) return
      if (inc.status === 'NEW') ringing.current.add(incidentId)
      const title = `Sự cố: ${inc.elderName}`
      const description = `${SOURCE_LABELS[inc.source]} · ${formatTime(inc.createdAt)}`
      notification.warning({
        key: incidentId,
        message: title,
        description,
        duration: 0,
        actions: (
          <Button type="primary" onClick={() => navigate(`/incidents/${incidentId}`)}>
            Mở
          </Button>
        ),
      })
      if (document.hidden && 'Notification' in window && Notification.permission === 'granted') {
        new Notification(title, { body: description })
      }
    },
    [notification, navigate],
  )

  // Sự cố đổi trạng thái (đã nhận / đã đóng / chuyển cho người khác) → hết NEW thì tắt chuông
  const onUpdated = useCallback(async ({ incidentId }) => {
    if (!ringing.current.has(incidentId)) return
    const inc = await callApi('GET', `/incidents/${incidentId}`).catch(() => null)
    if (!inc || inc.status !== 'NEW') ringing.current.delete(incidentId)
  }, [])

  useSocketEvent('incident.new', onNew)
  useSocketEvent('incident.updated', onUpdated)
  return null
}
