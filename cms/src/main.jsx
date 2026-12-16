// Điểm bắt đầu của Web CMS
import { App as AntApp, ConfigProvider } from 'antd'
import viVN from 'antd/locale/vi_VN'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App.jsx'
import './index.css'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    {/* Màu chính theo design.md §2. Ô nhập / ô chọn (lọc, tìm kiếm): viền đậm hơn mặc định và bo góc 8px cho dễ thấy */}
    <ConfigProvider
      locale={viVN}
      theme={{
        token: { colorPrimary: '#0B6E79', colorError: '#B3261E' },
        components: {
          Input: { colorBorder: '#9AA5AE', borderRadius: 8, hoverBorderColor: '#0B6E79' },
          Select: { colorBorder: '#9AA5AE', borderRadius: 8, hoverBorderColor: '#0B6E79' },
          DatePicker: { colorBorder: '#9AA5AE', borderRadius: 8, hoverBorderColor: '#0B6E79' },
          Button: { borderRadius: 8 },
        },
      }}
    >
      {/* AntApp: cho các trang dùng message / modal qua App.useApp() */}
      <AntApp>
        <App />
      </AntApp>
    </ConfigProvider>
  </StrictMode>,
)
