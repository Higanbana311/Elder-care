// Điểm bắt đầu của Web CMS
import { App as AntApp, ConfigProvider } from 'antd'
import viVN from 'antd/locale/vi_VN'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App.jsx'
import './index.css'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    {/* Màu chính theo design.md §2 */}
    <ConfigProvider locale={viVN} theme={{ token: { colorPrimary: '#0B6E79', colorError: '#B3261E' } }}>
      {/* AntApp: cho các trang dùng message / modal qua App.useApp() */}
      <AntApp>
        <App />
      </AntApp>
    </ConfigProvider>
  </StrictMode>,
)
