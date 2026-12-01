# 星拍 StarPick · 前端工程

Vue 3 + Vite 5 + Vue Router 4 + Pinia + Axios 搭建的多端前端工程。

- 接单端 H5：`/m`（移动端，390px 基准）
- 商家端 Web：`/merchant`
- 管理端 Web：`/admin`

## 环境与依赖

- Node.js 18+
- npm 9+

## 安装与启动

```bash
cd frontend

# 安装依赖
npm install

# 复制环境变量示例（按需修改）
cp .env.example .env.local

# 启动开发服务器（默认 http://127.0.0.1:5173）
npm run dev

# 生产构建
npm run build

# 本地预览构建产物
npm run preview
```

## Docker 部署

根目录 `docker-compose.yml` 已编排 frontend 服务（构建上下文 `./frontend`，监听容器 80 端口，宿主默认映射 5173）。本目录提供配套文件：

- `Dockerfile`：Node 20 多阶段构建 Vite → Nginx 1.27 托管 `dist`，支持 build arg `VITE_API_BASE_URL`（默认 `/api/v1`）。
- `nginx.conf`：`/api`、`/media` 反代到 `backend:8000`，Vue Router history 模式 `try_files` 回退，静态资源长缓存。
- `.dockerignore`：排除 `node_modules/` 与 `dist/`。

```bash
# 在仓库根目录执行（需先按 docs/README.md 配置根 .env）
docker compose up -d --build frontend

# 单独调整宿主端口
FRONTEND_HOST_PORT=8080 docker compose up -d frontend
```

## 环境变量

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `VITE_API_BASE_URL` | `/api/v1` | API 基础路径。开发期保留相对路径，由 Vite proxy 转发到 `http://127.0.0.1:8000`；生产由 Nginx 反代后端。 |

如需直连后端绕过 proxy，可设为 `http://127.0.0.1:8000/api/v1`（需后端配置 CORS）。

## 目录结构

```
frontend/
├── index.html
├── package.json
├── vite.config.js
├── .env.example
├── src/
│   ├── main.js
│   ├── App.vue                  # 全局 SVG 图标雪碧图 + 全局 Toast
│   ├── styles/tokens.css        # 设计令牌、reset、通用类
│   ├── api/
│   │   ├── client.js            # Axios 封装：JWT 注入 / 统一解包 / 401 续期 / 重试
│   │   └── modules/             # auth / user / tasks / community / wallet
│   ├── router/index.js          # 三端路由分组与登录守卫
│   ├── stores/                  # auth / user / tasks（Pinia）
│   ├── components/              # AppButton / AppInput / StatusTag / EmptyState
│   └── views/
│       ├── mobile/              # 接单端 10 页
│       ├── merchant/            # 商家端数据概览
│       └── admin/               # 管理端平台总览
```

## 后端对接约定

- API 前缀：`/api/v1/`，后端按业务域二次挂载：accounts(`/accounts/*`)、tasks(`/tasks/*`)、community(`/community/*`)、wallet(`/wallet/*`)。各 API 模块已按此对齐（例如任务大厅为 `/api/v1/tasks/tasks`，当前用户为 `/api/v1/accounts/me`）。
- 统一响应：`{ "code": 0, "message": "ok", "data": ... }`，`code` 为 `0` 或 `200` 视为成功，拦截器直接返回 `data`。
- 认证：`Authorization: Bearer <access_token>`；401 自动调用 `POST /api/v1/accounts/auth/refresh` 续期并重放原请求，续期失败跳转 `/m/login`。
- 重试策略：4xx 不重试；5xx 最多 3 次指数退避（500ms / 1000ms / 2000ms）；网络断开给离线提示。写操作可通过 `config.skipRetry: true` 关闭重试。
- **Token 存储待改进**：当前 access/refresh token 临时存 localStorage（联调用）；生产需改为 access token 仅存内存、refresh token 由后端写入 httpOnly + Secure Cookie，详见 `src/api/client.js` 顶部说明。
- 枚举值以 `src/constants/enums.js` 为准，与后端对齐：角色 `talent/merchant/admin`；任务类型 `ship/gift`；任务类目 `fashion/beauty/accessory/experience`；订单状态 `applied→selected→shipped→shooting→submitted→returning→completed`；社区频道 `recommend/fashion/beauty/accessory/experience`；提现状态 `pending/approved/rejected/paid`。请求用英文枚举值，页面展示统一走 label 映射。注册角色固定传 `talent`。

## 演示说明

后端尚未联调时，页面内置演示数据与占位交互。登录页提供「演示账号一键进入」按钮，可注入本地 token 直接访问 `/m`、`/merchant`、`/admin` 下需要登录的页面。标注 `TODO` 的位置为后续接口对接点。

## 视觉规范

设计令牌集中在 `src/styles/tokens.css`：品牌紫 `#4F46C7`、佣金橙 `#E8603C`、成功绿 `#0E9F6E`、文字 `#1A1D29 / #4A5163 / #8A92A4`、背景 `#F7F8FA`、边框 `#E6E9F0`、圆角 10–12px、弱阴影。图标统一使用 SVG 线性图标（全局 sprite），不使用 emoji 作图标、不使用大面积渐变。
