# 星拍 StarPick

> 寄拍 / 赠拍履约平台。达人接单拍摄、商家审核派单、平台担保结算、订单完成后自动同步社区。
> **三端 Web + 原生微信小程序 + Django REST API**，一套后端覆盖全部客户端。

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-4.2-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Vue](https://img.shields.io/badge/Vue-3.5-42B883?logo=vue.js&logoColor=white)](https://vuejs.org/)
[![WeChat MiniProgram](https://img.shields.io/badge/微信小程序-原生-07C160?logo=wechat&logoColor=white)](https://developers.weixin.qq.com/miniprogram/dev/)

---

## ✨ 功能全景

| 端 | 入口 | 核心能力 |
| --- | --- | --- |
| **接单端（达人）** | `frontend/` 端口 8173 | 任务大厅与筛选、报名与资料预检、我的任务、订单详情、成片上传（图片/视频）、寄回单号、消息聊天、社区、钱包、等级成长、公告 |
| **商家端** | `frontend/` 端口 8174 | 数据概览、发布任务（含最小返图数/视频/参考图/平台链接）、达人沟通 |
| **管理端** | `frontend/` 端口 8175 | 任务审核、公告管理、审计日志、全局概览 |
| **微信小程序** | `miniprogram/` | 首页任务、任务详情（参考图放大/链接复制）、我的任务与订单详情、成片上传、消息聊天、个人中心 |
| **后端 API** | `/api/v1/` | 六域 REST：accounts / tasks / community / wallet / ops / chat，配套 Swagger 文档 |

**业务闭环**：注册登录 → 完善资料（基本信息 + 至少 6 张日常照 + 收货地址）→ 报名任务 → 商家派单发货 → 达人拍摄并提交成片 → 商家验收 → 达人寄回 → 平台结算 → 自动同步社区帖子。

---

## 🚀 快速开始

### 方式 A：Docker Compose（完整栈，推荐用于体验）

```bash
cp .env.example .env             # 填入真实密钥与密码
docker compose up -d --build
docker compose exec backend python manage.py migrate
docker compose exec -T mariadb mysql -u root -p"$MYSQL_ROOT_PASSWORD" starpick < database/seed.sql
```

访问：前端 `http://localhost:5173` · API `http://localhost:8000/api/v1/` · Swagger `http://localhost:8000/api/docs/`

### 方式 B：本机源码运行（SQLite 快速调试）

前置：Python 3.11+、Node.js 20+。

```bash
# 1. 后端（SQLite）
cd backend
DJANGO_SETTINGS_MODULE=config.settings_sqlite .venv/Scripts/python.exe manage.py migrate
DJANGO_SETTINGS_MODULE=config.settings_sqlite .venv/Scripts/python.exe manage.py runserver 127.0.0.1:8188 --noreload

# 2. 前端三端（另开终端）
cd frontend && npm install
VITE_PORT=8173 VITE_CACHE_DIR=.vite-8173 npm run dev    # 接单端
VITE_PORT=8174 VITE_CACHE_DIR=.vite-8174 npm run dev    # 商家端
VITE_PORT=8175 VITE_CACHE_DIR=.vite-8175 npm run dev    # 管理端
```

> ⚠️ 后端以 `--noreload` 运行，**修改后端代码后必须手动重启**；前端多实例务必使用不同的 `VITE_CACHE_DIR`。

### 测试账号

**Docker/seed.sql 数据**：管理员 `13800000000` / `Admin@123456`；商家 `13900000001`、达人 `13700000001` 等 / `Demo@123456`。

**本地 SQLite 调试库**：达人 `13800138000`、商家 `13900139000` / `Demo@123456`；管理员 `13700137000` / `Admin@123456`。

完整账号表见 [docs/README.md §5](docs/README.md)。

---

## 🏗️ 技术架构

```
┌──────────────┬──────────────┬──────────────┬────────────────┐
│  接单端 Vue   │  商家端 Vue   │  管理端 Vue   │  微信小程序原生  │
└──────┬───────┴──────┬───────┴──────┬───────┴────────┬───────┘
       └──────────────┼──────────────┼────────────────┘
                      │  /api/v1/ REST (JSON, JWT Bearer)
              ┌───────▼────────┐
              │ Django 4.2 DRF  │  accounts · tasks · community
              │  + SimpleJWT    │  wallet · ops · chat
              └───┬────────┬────┘
                  │        │
          ┌───────▼──┐  ┌──▼──────────┐
          │ MariaDB  │  │ Redis+Celery│  异步：自动发帖/等级重算/结算/通知
          └──────────┘  └─────────────┘
```

| 层次 | 技术 |
| --- | --- |
| 前端 | Vue 3 · Vite 5 · Pinia · Vue Router |
| 小程序 | 原生 WXML/WXSS，API 复用同一后端 |
| 后端 | Python 3.11 · Django 4.2 · DRF · SimpleJWT |
| 异步 | Celery 5 + Redis 7（worker / beat） |
| 数据库 | MariaDB 10.11（utf8mb4）；本地调试 SQLite |
| 存储 | Pillow 无损 WebP 入库；`UploadAsset` 支持图片/视频 |
| 文档 | drf-spectacular（OpenAPI / Swagger） |
| 部署 | Nginx + Gunicorn + Docker Compose |

权威建表以 `python manage.py migrate` 为准；`database/schema.sql` 仅供设计核对，不要与 migrate 混用。

---

## 📁 目录结构

```
jipai/
├── AGENTS.md             # AI Agent 快速上手（改代码前先读）
├── README.md             # 本文件
├── docs/                 # API / 部署 / 业务 / 图片 详解
├── backend/              # Django 工程（apps 六域 + common + config）
├── frontend/             # Vue 3 三端 SPA（src/views/{mobile,merchant,admin}）
├── miniprogram/          # 原生微信小程序（10 页 + utils）
├── database/             # schema.sql / seed.sql
├── docker-compose.yml    # 五服务编排
├── index.html, mobile/, merchant/, admin/   # 静态高保真原型（非工程代码）
└── system-design.html    # 系统设计 v1.0
```

---

## 🔌 API 与文档

- 接口清单与错误码：[docs/API.md](docs/API.md)
- 业务规则（等级 / 报名门槛 / 资料完善 / 运营配置）：[docs/README.md](docs/README.md)
- 部署运维：[docs/DEPLOY.md](docs/DEPLOY.md)
- 图片素材方案：[docs/IMAGES.md](docs/IMAGES.md)
- 运行时 Swagger：`http://<后端地址>/api/docs/`，OpenAPI schema：`/api/schema/`

统一响应格式：

```json
{ "code": 0, "message": "success", "data": { } }
```

---

## ✅ 验证与质量

```bash
# 后端
cd backend && .venv/Scripts/python.exe manage.py check

# 前端
cd frontend && npm run build

# 小程序（原生校验）
cd miniprogram && node --check utils/api.js

# 健康检查
curl http://127.0.0.1:8188/health/     # {"code":0,"data":{"status":"ok"}}
curl http://127.0.0.1:8188/ready/      # 依赖服务状态
```

本地验证记录见 [docs/README.md §9](docs/README.md)。

---

## ⚠️ 已知限制

- `miniprogram/project.config.json` 使用 `touristappid`，微信开发者工具打开前需替换为真实 AppID；本机 IDE 版本较旧（NW.js 不兼容），需升级到 Nightly 才能用 CLI。
- 小程序真机访问需后端 `ALLOWED_HOSTS` / `CORS_ALLOWED_ORIGINS` 放行局域网 IP，且手机与电脑同网段。
- 演示短信验证码输出到后端日志 / Redis，不实际发送短信。
- 等级阈值与权益为初版建议值，待业务方确认。

---

## 🤝 开发约定

面向 AI Agent 的操作手册、坑位速查与常见任务 Recipe 见 **[AGENTS.md](AGENTS.md)**。

- 后端遵守「views 薄 → services 承载业务 → models/queryset 访问数据」分层。
- 新增模型必须生成并提交迁移文件；密钥只能出现在 `.env`（已 gitignore），仓库仅保留 `.env.example` 占位。
- 提交前确认 `git status` 干净，且无测试数据库 / 依赖 / 调试产物被纳入。

---

**License**: 私有项目，仅供内部开发使用。
