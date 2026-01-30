import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import App from './App';
import './index.css';

// 主题配置
const theme = {
  token: {
    colorPrimary: '#667eea',
    colorInfo: '#667eea',
    colorSuccess: '#52c41a',
    colorWarning: '#faad14',
    colorError: '#ff4d4f',
    fontSize: 14,
    borderRadius: 8,
  },
  components: {
    Layout: {
      headerBg: '#001529',
      headerHeight: 64,
    },
    Menu: {
      darkItemBg: '#001529',
      darkItemSelectedBg: '#667eea',
    },
  },
};

const root = ReactDOM.createRoot(
  document.getElementById('root') as HTMLElement
);

root.render(
  <React.StrictMode>
    <BrowserRouter>
      <ConfigProvider theme={theme} locale={zhCN}>
        <App />
      </ConfigProvider>
    </BrowserRouter>
  </React.StrictMode>
);

// 性能监控
if (process.env.NODE_ENV === 'production') {
  // 注册service worker（可选）
  if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
      // 可以在这里添加service worker注册逻辑
    });
  }
  
  // 错误监控
  window.addEventListener('error', (event) => {
    console.error('全局错误:', event.error);
  });
  
  window.addEventListener('unhandledrejection', (event) => {
    console.error('未处理的Promise拒绝:', event.reason);
  });
}