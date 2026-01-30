# 智能客服系统 - 前端

基于 React + TypeScript + Vite + Ant Design 的现代化前端应用。

## 技术栈

- **React 18**: 最新版本的React框架
- **TypeScript**: 类型安全的JavaScript超集
- **Vite**: 快速的前端构建工具
- **Ant Design**: 企业级UI组件库
- **Axios**: HTTP客户端
- **React Router**: 路由管理

## 开发指南

### 安装依赖

```bash
npm install
```

### 启动开发服务器

```bash
npm run dev
```

访问 http://localhost:3000

### 构建生产版本

```bash
npm run build
```

### 运行测试

```bash
npm test
```

## 项目结构

```
frontend/
├── src/
│   ├── components/      # React组件
│   ├── pages/          # 页面组件
│   │   ├── ChatPage.tsx         # 聊天页面
│   │   ├── KnowledgePage.tsx    # 知识库管理页面
│   │   └── AdminPage.tsx        # 管理员页面
│   ├── services/       # API服务
│   │   ├── api.ts              # REST API
│   │   └── websocket.ts        # WebSocket服务
│   ├── App.tsx         # 主应用组件
│   └── main.tsx        # 应用入口
├── public/             # 静态资源
├── index.html          # HTML模板
├── vite.config.ts      # Vite配置
├── tsconfig.json       # TypeScript配置
└── package.json        # 项目配置
```

## 环境变量

创建 `.env` 文件并配置以下变量：

```bash
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
VITE_APP_NAME=智能客服系统
VITE_ENABLE_GRAPHRAG=true
```

## 功能特性

- 实时对话界面
- 知识库管理
- 用户管理
- 系统监控
- 响应式设计
- 暗色模式支持

## 开发注意事项

1. 使用TypeScript编写所有新代码
2. 遵循React Hooks最佳实践
3. 使用Ant Design组件保持UI一致性
4. 所有API调用应使用services/api.ts中的方法
5. WebSocket通信使用services/websocket.ts

## 部署

### Docker部署

```bash
docker build -t intelligent-cs-frontend .
docker run -p 3000:80 intelligent-cs-frontend
```

### 使用Docker Compose

```bash
docker-compose up -d frontend
```

