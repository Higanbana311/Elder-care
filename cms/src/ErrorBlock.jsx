// Khối lỗi toàn trang (FSD §2.2): FORBIDDEN / NOT_FOUND → nút "Về trang chủ"; lỗi khác (mất mạng…) → nút "Thử lại".
import { Button, Result } from 'antd'
import { useNavigate } from 'react-router'

export default function ErrorBlock({ error, onRetry }) {
  const navigate = useNavigate()
  const gone = error.code === 'FORBIDDEN' || error.code === 'NOT_FOUND'
  return (
    <Result
      status={error.code === 'FORBIDDEN' ? '403' : gone ? '404' : 'warning'}
      title={error.message}
      extra={
        gone ? (
          <Button type="primary" onClick={() => navigate('/')}>
            Về trang chủ
          </Button>
        ) : (
          <Button onClick={onRetry}>Thử lại</Button>
        )
      }
    />
  )
}

// Tải bảng lỗi (mất mạng / 5xx) → toast có nút "Thử lại" (FSD §2.1). message lấy từ App.useApp().
export function errorWithRetry(message, error, retry) {
  message.error({
    key: 'load-error',
    duration: 8,
    content: (
      <>
        {error.message}{' '}
        <Button
          size="small"
          type="link"
          onClick={() => {
            message.destroy('load-error')
            retry()
          }}
        >
          Thử lại
        </Button>
      </>
    ),
  })
}
