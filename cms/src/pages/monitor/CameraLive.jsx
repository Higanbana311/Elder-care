// Camera của một NCT + nút "Xem trực tiếp" (FR-41) — dùng ở C05 và C07 (D-44: NV theo dõi xem NCT được giao).
// API: #22 GET /elders/:id/cameras · #26 POST /cameras/:id/live → { hlsUrl, token, expiresAt } (phiên 5 phút, CFG-11).
// Phát bằng hls.js, gửi token ở header Authorization cho mọi yêu cầu HLS. Hết phiên → dừng, nút "Xem tiếp".
import Hls from 'hls.js'
import { Alert, App, Button, Modal, Space, Tag, Typography } from 'antd'
import { useCallback, useEffect, useRef, useState } from 'react'
import { callApi } from '../../api.js'

const CAMERA_STATE = { ONLINE: ['Hoạt động', 'green'], OFFLINE: ['Mất kết nối', 'red'], DISABLED: ['Tắt giám sát', 'default'] }

function Player({ camera }) {
  const video = useRef(null)
  const [session, setSession] = useState(null) // { url, token, expiresAt }
  const [error, setError] = useState(null)
  const [left, setLeft] = useState(0) // giây còn lại

  const start = useCallback(async () => {
    setError(null)
    try {
      const data = await callApi('POST', `/cameras/${camera.id}/live`)
      const u = new URL(data.hlsUrl)
      setSession({ url: u.pathname + u.search, token: data.token, expiresAt: new Date(data.expiresAt) }) // cùng địa chỉ với CMS
    } catch (e) {
      setSession(null)
      setError(e.message)
    }
  }, [camera.id])

  useEffect(() => {
    start()
  }, [start])

  // Gắn luồng vào thẻ video; hết hạn thì hủy
  useEffect(() => {
    if (!session || !video.current) return
    const tick = () => {
      const s = Math.max(0, Math.round((session.expiresAt - Date.now()) / 1000))
      setLeft(s)
      if (s === 0) setSession(null)
    }
    tick()
    const timer = setInterval(tick, 1000)
    if (!Hls.isSupported()) {
      // Safari phát HLS sẵn nhưng không gắn được header → dùng ?token trên URL
      video.current.src = session.url
      return () => clearInterval(timer)
    }
    const hls = new Hls({ xhrSetup: (xhr) => xhr.setRequestHeader('Authorization', 'Bearer ' + session.token) })
    hls.on(Hls.Events.ERROR, (_, d) => {
      if (d.fatal) setError('Không phát được luồng video. Camera có thể vừa mất kết nối.')
    })
    hls.loadSource(session.url)
    hls.attachMedia(video.current)
    return () => {
      clearInterval(timer)
      hls.destroy()
    }
  }, [session])

  if (error) {
    return <Alert type="error" showIcon message={error} action={<Button onClick={start}>Thử lại</Button>} />
  }
  if (!session) {
    return (
      <Space direction="vertical" align="center" style={{ width: '100%', padding: 32 }}>
        <Typography.Text>Phiên xem 5 phút đã hết.</Typography.Text>
        <Button type="primary" onClick={start}>
          Xem tiếp
        </Button>
      </Space>
    )
  }
  return (
    <>
      <video ref={video} autoPlay muted controls playsInline style={{ width: '100%', aspectRatio: '16 / 9', background: '#000' }} />
      <Typography.Text type="secondary">
        Còn {Math.floor(left / 60)}:{String(left % 60).padStart(2, '0')}
      </Typography.Text>
    </>
  )
}

export default function CameraLive({ elderId }) {
  const [cameras, setCameras] = useState(null)
  const [watching, setWatching] = useState(null)
  const { message } = App.useApp()

  useEffect(() => {
    callApi('GET', `/elders/${elderId}/cameras`)
      .then(setCameras)
      .catch((e) => message.error(e.message))
  }, [elderId, message])

  if (!cameras) return null
  if (cameras.length === 0) return <Typography.Text type="secondary">Chưa có camera</Typography.Text>
  return (
    <>
      <Space direction="vertical" style={{ width: '100%' }}>
        {cameras.map((c) => (
          <Space key={c.id} style={{ width: '100%', justifyContent: 'space-between' }}>
            <span>
              {c.name} <Typography.Text type="secondary">· {c.roomLocation}</Typography.Text>{' '}
              {c.approval && c.approval !== 'APPROVED' ? (
                <Tag color="orange">{c.approval === 'PENDING' ? 'Chờ Admin duyệt' : 'Bị từ chối'}</Tag>
              ) : (
                <Tag color={CAMERA_STATE[c.state][1]}>{CAMERA_STATE[c.state][0]}</Tag>
              )}
            </span>
            <Button size="small" type="primary" disabled={c.state !== 'ONLINE' || (c.approval && c.approval !== 'APPROVED')} onClick={() => setWatching(c)}>
              Xem trực tiếp
            </Button>
          </Space>
        ))}
      </Space>
      <Modal title={watching?.name} open={!!watching} footer={null} width={760} onCancel={() => setWatching(null)} destroyOnHidden>
        {watching && <Player camera={watching} />}
      </Modal>
    </>
  )
}
