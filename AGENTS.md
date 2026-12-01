# AGENTS.md — AI Agent 快速上手指南

> 面向在本仓库执行开发任务的 AI Agent。目标：读完本文件即可安全改代码、跑服务、做验证，不踩已知坑。
> 人类读者请看 [README.md](README.md)；详细接口见 [docs/API.md](docs/API.md)；部署见 [docs/DEPLOY.md](docs/DEPLOY.md)。

---

## 0. 30 秒速览

| 项 | 值 |
| --- | --- |
| 项目 | 星拍 StarPick —— 寄拍/赠拍履约平台（达人接单拍摄 → 商家审核 → 平台结算 → 同步社区） |
| 后端 | Python 3.11 · Django 4.2 · DRF · SimpleJWT · Celery + Redis |
| 前端 | Vue 3 · Vite 5 · Pinia（一套代码三端：接单 / 商家 / 管理） |
| 小程序 | 原生微信小程序（`miniprogram/`，对接同一后端） |
| 数据库 | 生产/Compose 用 MariaDB 10.11；**本地快速调试用 SQLite**（`backend/db.sqlite3`，已 gitignore） |
| 权威建表 | `python manage.py migrate`（`database/schema.sql` 仅作设计核对，不要与 migrate 混用） |
| 响应约定 | 全部 `{code: 0, message, data}`；错误 `code != 0` |
| 认证 | `Authorization: Bearer <access>`；Access 短时效 + Refresh |
| 仓库 | `git@github.com:1wu-davy-2/star-shoot.git`（全局已配 SSH key） |

**当前工作区约定**：项目实际在 `F:/workbuddy/jipai`（工作区映射 `G:/workbuddy/jipai` 是空的，勿在 G 盘找源码）。所有路径用绝对路径。

---

## 1. 目录地图 —— 改什么去哪里

```
jipai/
├── AGENTS.md                  ← 你正在读
├── README.md                  ← 仓库首页
├── docs/
│   ├── README.md              ← 详尽产品/业务文档（结构、启动、等级规则、报名门槛）
│   ├── API.md                 ← REST 接口清单与错误码
│   ├── DEPLOY.md              ← 部署运维
│   └── IMAGES.md              ← 图片存储方案
├── backend/                   ← Django 后端
│   ├── config/settings.py     ← 主配置（env 校验、CORS、JWT、Celery）
│   ├── config/settings_sqlite.py ← 本地 SQLite 调试配置（继承 settings）
│   ├── config/urls.py         ← 六个业务域挂载点 + health/ready/schema/docs
│   ├── common/                ← responses.py / exceptions.py / permissions.py / middleware.py
│   ├── apps/
│   │   ├── accounts/          ← 用户、资料、支付宝实名、等级、日常照
│   │   ├── tasks/             ← 任务、报名、订单、履约时间线、图片上传、域名常量
│   │   ├── community/         ← 帖子、评论、点赞
│   │   ├── wallet/            ← 钱包、流水、提现
│   │   ├── ops/               ← 公告、审计日志
│   │   └── chat/              ← 会话、消息、未读数、已读标记
│   └── apps/*/migrations/     ← 迁移（模型改动后必须生成并提交）
├── frontend/
│   ├── vite.config.js         ← 三端口/缓存目录/API 代理，见 §3.2
│   └── src/
│       ├── api/modules/       ← 按业务域拆分的 API 客户端（*.js）
│       ├── stores/            ← Pinia store（auth / tasks / user）
│       ├── views/mobile/      ← 接单端 20 页
│       ├── views/merchant/    ← 商家端（Dashboard / TaskPublish）
│       ├── views/admin/       ← 管理端（Overview / TaskReview / Notice / AuditLog）
│       └── components/        ← TabBar / StatusTag / AppButton / AppInput / EmptyState
├── miniprogram/               ← 原生微信小程序（10 页 + utils/api.js 等）
├── database/                  ← schema.sql / seed.sql（演示数据，账号见 §6）
├── docker-compose.yml         ← MariaDB + Redis + backend + frontend + celery
├── index.html / mobile/ / merchant/ / admin/  ← 静态高保真原型（非工程代码，勿改）
└── system-design.html         ← 系统设计 v1.0（需求基线）
```

**分层约定**（后端）：`views.py` 只解析请求/调 service/格式化响应；业务规则在 `services.py`；数据查询走 model/queryset，避免 N+1；多步写入用事务。

---

## 2. 启动服务

### 2.1 本地快速调试（SQLite，最常用）

```bash
# 后端 8188（注意 --noreload：改代码必须手动重启进程！）
cd F:/workbuddy/jipai/backend
DJANGO_SETTINGS_MODULE=config.settings_sqlite .venv/Scripts/python.exe manage.py runserver 127.0.0.1:8188 --noreload

# 迁移（模型改动后）
DJANGO_SETTINGS_MODULE=config.settings_sqlite .venv/Scripts/python.exe manage.py makemigrations <app>
DJANGO_SETTINGS_MODULE=config.settings_sqlite .venv/Scripts/python.exe manage.py migrate

# 前端三端（同一份代码，不同端口）
cd F:/workbuddy/jipai/frontend
VITE_PORT=8173 VITE_CACHE_DIR=.vite-8173 VITE_API_TARGET=http://127.0.0.1:8188 npm run dev   # 接单端
VITE_PORT=8174 VITE_CACHE_DIR=.vite-8174 VITE_API_TARGET=http://127.0.0.1:8188 npm run dev   # 商家端
VITE_PORT=8175 VITE_CACHE_DIR=.vite-8175 VITE_API_TARGET=http://127.0.0.1:8188 npm run dev   # 管理端
```

> ⚠️ **最大的坑**：后端用 `--noreload` 启动。改了后端代码不重启，前端会一直拿到旧的 404/405/500。现象：浏览器报 405、404 或新端点不存在，但 `manage.py check` 正常。解决：停掉旧 runserver 进程再启动。

### 2.2 Docker 完整栈（MariaDB + Redis + Celery）

```bash
cd F:/workbuddy/jipai
cp .env.example .env        # 填入真实密钥/密码，.env 已 gitignore
docker compose up -d --build
docker compose exec backend python manage.py migrate
docker compose exec -T mariadb mysql -u root -p"$MYSQL_ROOT_PASSWORD" starpick < database/seed.sql
# 前端 http://localhost:5173 ；API http://localhost:8000/api/v1/ ；Swagger /api/docs/
```

### 2.3 编译检查

```bash
cd backend && .venv/Scripts/python.exe -m py_compile apps/*/*.py && DJANGO_SETTINGS_MODULE=config.settings_sqlite .venv/Scripts/python.exe manage.py check
cd frontend && npm run build        # 必须 0 error
cd miniprogram && for f in $(find . -path ./node_modules -prune -o -name '*.js' -print); do node --check "$f"; done
```

---

## 3. 关键约定（必须遵守）

### 3.1 后端

- **统一响应**：成功 `success(data=..., message=...)` → `{code:0, message:"success", data:...}`；失败 `BizError` / `error(..., status=...)`。
- **认证**：`permission_classes = [IsAuthenticated]`；用 `request.user` 取当前用户，禁止信任客户端传来的 user_id。
- **Domain 常量**：状态枚举放各 app 的 `constants.py`，不要散落字面量。
- **序列化器边界**：所有输入经 Serializer 校验；`read_only_fields` 明确声明；关联对象用 `select_related` / `prefetch_related`。
- **迁移**：模型改动 → `makemigrations` → 迁移文件**一并提交**；不要手写迁移改已应用的历史。
- **上传**：图片/视频走 `POST /api/v1/tasks/uploads`（`UploadAsset` 模型），sha256 幂等；图片转无损 WebP，视频 ≤20MB。

### 3.2 前端

- API 前缀统一走 `src/api/modules/*.js`，组件内**不要**硬编码 URL。
- `__API_BASE_URL__` 由 vite.config.js 注入；多实例并行务必带 `VITE_CACHE_DIR`，否则 `.vite` 锁冲突。
- 页面三态：`loading` / `empty` / `error`（error 带重试），见已有页面的写法。
- 4xx 不重试、5xx 可重试；错误文案映射到 `toast`。
- **吸顶**：首页/各页头部用单个 sticky 容器包裹（如 `.home-fixed`），不要把 head/cats/filters 分别 sticky —— 分片 sticky 会因高度差互相遮挡。
- 底栏统一用 `<TabBar />` 组件（5 tab：首页/任务/消息/社区/我的），不要各页手写 nav。

### 3.3 微信小程序

- 原生 WXML/WXSS，**禁止** `?.` `??` 箭头函数、函数调用、`document`/`window`/`fetch`。复杂计算放页面 JS 的 data。
- `app.json` 必须保留 `lazyCodeLoading: "requiredComponents"`；tabBar 的 pagePath 必须在 pages 中。
- `utils/api.js` 中 `BASE_URL` 默认 `http://192.168.189.211:8188`（局域网 IP）；真机访问需后端 `ALLOWED_HOSTS` / `CORS_ALLOWED_ORIGINS` 放行该 IP。
- `project.config.json` 的 appid 仍是 `touristappid`，IDE 打开前需换真实 AppID（见 README 已知限制）。

---

## 4. 常见任务 Recipe

| 任务 | 步骤 |
| --- | --- |
| 新增后端端点 | `apps/<domain>/views.py` 加 APIView → `urls.py` 注册 → 需要输入则写 Serializer → `manage.py check` → **重启后端** → curl 冒烟 |
| 新增前端页面 | `views/<端>/XxxView.vue` → `router/index.js` 注册（path/name/component/meta）→ 需要 API 则加 `api/modules/*.js` → `npm run build` → 浏览器验证 |
| 改数据模型 | 改 `models.py` → `makemigrations` → `migrate` → 同步 `database/schema.sql` → 提交迁移文件 |
| 加聊天功能 | 后端 `apps/chat/`（Conversation + Message），端点见 `apps/chat/urls.py`；前端 `MessagesView` / `ChatDetailView`（4s 轮询 `after_id` 增量）；未读数由 `GET /chat/unread-count` 提供 |
| 加上传 | `POST /tasks/uploads`（multipart: file + kind），返回 `{id,url,type}`；前端 `tasksApi.uploadAsset()` |
| 加商家可配置项 | Task 模型字段 → `TaskSerializer` 输出 + `TaskCreateSerializer` 可写/校验 → 商家端 `TaskPublishView.vue` 表单 → 达人端 `TaskDetailView` / `OrderDetailView` 展示 |
| 生成小程序页 | `miniprogram/pages/<name>/` 四个同名文件 → `app.json.pages` 注册 → JS 里预计算所有展示字段 → 静态校验（标签配平/禁用 API） |

---

## 5. 验证清单（交付前逐项确认）

1. **编译**：`manage.py check` 0 issues；`npm run build` 0 error；小程序 JS `node --check` 全过。
2. **重启**：改过后端代码？确认已重启 8188 进程。
3. **冒烟**：用 `rest_framework.test.APIClient` 或 curl 验证新端点（登录 → 业务接口 → 断言 status + data）。
4. **UI**：浏览器（Playwright 或手工）验证正常态/空态/错误态；检查 console 无 500 / Vue warn。
5. **Git**：`git status` 干净；`git ls-files | grep -E "db.sqlite|node_modules|\.venv|\.playwright"` 应无输出；提交后 `git push`。

---

## 6. 测试账号（两套，别混用）

**A. `database/seed.sql`（Docker / MariaDB 演示数据，文档权威）**

| 角色 | 手机号 | 密码 |
| --- | --- | --- |
| 管理员 | `13800000000` | `Admin@123456` |
| 商家 | `13900000001` / `13900000002` | `Demo@123456` |
| 达人 | `13700000001` / `13700000002` / `13700000003` | `Demo@123456` |

**B. 本地 SQLite 调试库（当前 `backend/db.sqlite3`，已 gitignore）**

| 角色 | 手机号 | 密码 |
| --- | --- | --- |
| 达人 | `13800138000` | `Demo@123456` |
| 商家 | `13900139000` | `Demo@123456` |
| 管理员 | `13700137000` | `Admin@123456` |

登录端点：`POST /api/v1/accounts/auth/login`，body `{phone, password}` → `data.access`。

---

## 7. 已知坑速查

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| 新端点 404 / 老端点 405 | 后端 `--noreload` 未重启 | 停掉 8188 进程重新 runserver |
| `GET /me/alipay` 405 | 同上，运行的是旧代码 | 重启后端 |
| 分类栏被搜索栏遮挡一半 | 多段独立 sticky，top 值与实际高度不符 | 用单个 sticky 容器包裹整块 |
| Vite 端口串台 / 锁冲突 | 多实例共用 `.vite` 缓存 | 每个实例设不同 `VITE_CACHE_DIR` |
| `TypeError: unhashable type: 'dict_items'` | Django ORM `filter(**{...}.items())` | 用 `filter(**{field: False})` |
| `Identifier already declared` (SFC) | 脚本重复插入代码 | 插入前检查锚点，构建后立即修复 |
| 小程序 WXML 报错 | 用了函数调用或浏览器 API | 计算移到 JS data |
| MCP 工具报 `Unknown MCP connectionId` | connector-proxy 断连 | 稍后重试；静态校验/本地命令仍可用 |
| 微信开发者工具 CLI 不兼容 | 本机 IDE 版本旧（`nw_runtime_incompatible`） | 升级到 Nightly；`touristappid` 需换真实 AppID |

---

## 8. 文档索引

- `README.md` — 仓库首页、功能全景、快速开始
- `docs/README.md` — 业务详解（等级规则、报名门槛、资料完善、运营配置）
- `docs/API.md` — 全量 REST 接口与错误码
- `docs/DEPLOY.md` — 部署与运维
- `docs/IMAGES.md` — 图片/素材存储方案
- `system-design.html` — 系统设计基线（浏览器中打开）

提交规范：`git add -A && git commit -m "feat/fix: ..." && git push`（SSH key 已全局配置）。
