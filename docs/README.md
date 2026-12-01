# 星拍 StarPick 寄拍平台

前后端分离的寄拍 / 赠拍履约平台：达人接单拍摄、商家审核派单、平台担保结算、订单完成后自动同步社区。

> 当前仓库根目录的 `index.html`、`merchant/`、`mobile/`、`admin/` 为静态高保真原型；`backend/`、`frontend/` 为工程化实现目录。

---

## 1. 项目结构

```
jipai/
├── index.html                 # 原型：接单端入口
├── merchant/                  # 原型：商家端
├── mobile/                    # 原型：接单端 H5
├── admin/                     # 原型：管理端
├── system-design.html         # 系统设计 v1.0（需求基线）
├── backend/                   # Django 4.2 + DRF 后端
│   ├── manage.py
│   ├── config/                # 工程配置（settings / urls / celery / wsgi / asgi）
│   ├── accounts/              # 用户、资料、支付宝实名、等级
│   ├── tasks/                 # 任务、报名、订单、履约时间线
│   ├── community/             # 帖子、评论、点赞
│   ├── wallet/                # 钱包、流水、提现
│   ├── ops/                   # 公告、审计日志（修改日志）
│   ├── common/                # 公共响应、异常、权限、工具
│   └── requirements.txt
├── frontend/                  # Vue 3 + Vite 前端
│   ├── src/
│   ├── index.html
│   ├── vite.config.js
│   ├── Dockerfile / nginx.conf    # 容器化：Nginx 托管 dist 并反代 /api
│   └── package.json
├── database/
│   ├── schema.sql             # MariaDB 10.11 参考 DDL（18 张表，含 2 张 M2M 关联表）
│   └── seed.sql               # 演示数据：1-9 级配置 + 商家/达人/任务/帖子
├── docs/
│   ├── README.md              # 本文件
│   ├── API.md                 # REST API 清单
│   └── DEPLOY.md              # 部署运维说明
└── docker-compose.yml         # 本地 / 生产编排：MariaDB + Redis + 后端 + 前端 + Celery
```

数据库表前缀映射：`accounts_*`、`tasks_*`、`community_*`、`wallet_*`、`ops_*`，分别对应五个 Django App。

---

## 2. 技术栈

| 层次 | 技术 |
| --- | --- |
| 前端 | Vue 3 + Vite + Pinia |
| 后端 | Python 3.11 + Django 4.2 + Django REST Framework |
| 认证 | SimpleJWT（Access 短时效 + Refresh 服务端存储） |
| 异步任务 | Celery 5 + Redis 7（自动发帖、等级重算、结算、通知） |
| 接口文档 | drf-spectacular（OpenAPI / Swagger） |
| 数据库 | MariaDB 10.11（utf8mb4） |
| 缓存 | Redis 7（会话、验证码、限流、缓存） |
| 对象存储 | MinIO（本地）/ 阿里云 OSS（生产） |
| 部署 | Nginx + Gunicorn + Docker Compose |

---

## 3. 本地启动

### 3.1 方式 A：Docker Compose（推荐）

```bash
# 1. 在项目根目录创建 .env（参考第 4 节变量表，填入本机密码与密钥）
touch .env

# 2. 启动全部服务（MariaDB / Redis / backend / frontend / celery worker / celery beat）
docker compose up -d --build

# 3. 查看服务状态
docker compose ps

# 4. 首次初始化数据库（在 backend 容器内执行）
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py loaddata   # 或：见下方 SQL 导入
```

导入演示数据：

```bash
docker compose exec -T mariadb mysql -u root -p"${MYSQL_ROOT_PASSWORD}" starpick < database/seed.sql
```

访问地址：

- 前端：<http://localhost:5173>
- 后端 API：<http://localhost:8000/api/v1/>
- Swagger 文档：<http://localhost:8000/api/schema/swagger-ui/>

### 3.2 方式 B：本机源码运行

前置条件：Python 3.11+、Node.js 20+、MariaDB 10.11+、Redis 7+。

```bash
# 1. 建库并导入结构（seed.sql 可选，仅演示环境执行）
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS starpick DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
mysql -u root -p starpick < database/schema.sql
mysql -u root -p starpick < database/seed.sql    # 仅演示环境

# 2. 后端
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
cd backend
python manage.py migrate
python manage.py runserver 0.0.0.0:8000

# 3. Celery（另开终端，仍需在 backend 目录且激活虚拟环境）
celery -A config worker -l info -P gevent
celery -A config beat -l info

# 4. 前端（另开终端）
cd frontend
npm install
npm run dev            # 默认 http://localhost:5173
```

> **建表权威来源：`python manage.py migrate`**。`database/schema.sql` 与 `backend/apps/*/models.py` 逐列对齐（含 AbstractUser 的 `email` 及 `accounts_user_groups` / `accounts_user_user_permissions` 多对多表），作为设计评审与裸库核对参考；手工执行本脚本与 `migrate` 不可混用（重复建表会失败），生产与本地开发请统一走 `migrate`。若后续模型变更，请同步更新本目录 SQL。
> 环境变量分两处：Docker Compose 读取**根目录 `.env`**（变量见下表）；源码运行时可参考 `backend/.env.example` 在 `backend/` 下创建 `.env`。角色存储值为 `talent`（达人）/ `merchant`（商家）/ `admin`（管理员）。

---

## 4. 环境变量

在项目根目录 `.env` 中配置（Docker Compose 与后端共用）。**所有密钥仅使用占位，严禁提交真实值。**

| 变量 | 示例 / 说明 |
| --- | --- |
| `MYSQL_ROOT_PASSWORD` | MariaDB root 密码 |
| `MYSQL_DATABASE` | 默认 `starpick` |
| `MYSQL_USER` | 应用数据库用户 |
| `MYSQL_PASSWORD` | 应用数据库密码 |
| `REDIS_PASSWORD` | Redis 访问密码 |
| `DJANGO_SECRET_KEY` | Django `SECRET_KEY`，生产环境必须随机生成 |
| `JWT_SECRET_KEY` | **独立必需密钥**，JWT 签名用，不能与 `DJANGO_SECRET_KEY` 相同 |
| `DJANGO_SETTINGS_MODULE` | 默认 `config.settings`，可指向 `config.settings.production` |
| `DJANGO_DEBUG` | `0` / `1`，生产必须为 `0` |
| `DJANGO_ALLOWED_HOSTS` | 逗号分隔域名，如 `localhost,api.example.com` |
| `DB_HOST` / `DB_PORT` | `mariadb` / `3306`（源码运行时为 `127.0.0.1`） |
| `REDIS_HOST` / `REDIS_PORT` | `redis` / `6379` |
| `CELERY_BROKER_URL` | `redis://:${REDIS_PASSWORD}@redis:6379/1` |
| `CELERY_RESULT_BACKEND` | `redis://:${REDIS_PASSWORD}@redis:6379/2` |
| `JWT_ACCESS_TOKEN_LIFETIME` | Access Token 分钟数，建议 `15` |
| `JWT_REFRESH_TOKEN_LIFETIME` | Refresh Token 天数，建议 `7` |
| `SMS_PROVIDER` / `SMS_ACCESS_KEY` / `SMS_SECRET` | 短信服务配置（待客户确认） |
| `OSS_ENDPOINT` / `OSS_BUCKET` / `OSS_ACCESS_KEY` / `OSS_SECRET` | 对象存储配置 |
| `MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD` | 本地 MinIO 凭据 |
| `CORS_ALLOWED_ORIGINS` | 前端源，如 `http://localhost:5173` |

> Redis 密码若含 `@`、`:`、`/`、`#` 等 URI 保留字符，必须先 URL 编码再拼接；`CELERY_BROKER_URL` / `CELERY_RESULT_BACKEND` 会覆盖由 `REDIS_URL` 派生的值，三者应指向同一 Redis 实例（DB 编号可不同）。

生成安全密钥示例：

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

---

## 5. 测试账号

以下账号来自 `database/seed.sql`，**全部为虚构演示数据**。

| 角色 | 手机号 | 用户名 | 密码 | 等级 / 说明 |
| --- | --- | --- | --- | --- |
| 管理员 | `13800000000` | `admin` | `Admin@123456` | 超级管理员，可访问管理端 |
| 商家 | `13900000001` | `merchant_yanyu` | `Demo@123456` | 烟雨楼台服饰旗舰店，已审核 |
| 商家 | `13900000002` | `merchant_starpick` | `Demo@123456` | 星拍美妆官方店，已审核 |
| 达人 | `13700000001` | `yingtao` | `Demo@123456` | 樱桃小丸子，Lv3 熟练（28 单） |
| 达人 | `13700000002` | `tianxin` | `Demo@123456` | 甜心小柚子，Lv5 资深（62 单） |
| 达人 | `13700000003` | `xingqiu` | `Demo@123456` | 星球漫游者，Lv2 试用（9 单） |

短信验证码在演示环境固定输出至后端日志 / Redis，不实际发送短信。

---

## 6. 等级规则速查

按累计完成订单数自动升级，只升不降；等级影响报名上限与佣金加成。

| 等级 | 名称 | 完成单量 | 每日报名 | 佣金加成 |
| --- | --- | --- | --- | --- |
| Lv1 | 新人 | 0 - 4 | 3 次 | — |
| Lv2 | 试用 | 5 - 14 | 5 次 | +2% |
| Lv3 | 熟练 | 15 - 29 | 8 次 | +4% |
| Lv4 | 骨干 | 30 - 49 | 不限 | +6% |
| Lv5 | 资深 | 50 - 79 | 不限 | +8% |
| Lv6 | 金牌 | 80 - 119 | 不限 | +10% |
| Lv7 | 钻石 | 120 - 179 | 不限 | +12% |
| Lv8 | 皇冠 | 180 - 259 | 不限 | +15% |
| Lv9 | 殿堂 | 260+ | 不限 | +18% |

完整配置见 `database/seed.sql` 的 `accounts_userlevel` 插入语句。等级阈值与权益为初版建议值，待客户确认。

---

## 7. 资料完善、报名门槛与运营配置

> 本节对应的接口由多端并行开发提供，字段与错误码以实际实现为准（详见 `docs/API.md`）。

### 7.1 资料完善流程（两步）

达人首次登录后，需完成「两步」资料完善才具备报名资格：

| 步骤 | 内容 | 接口 |
| --- | --- | --- |
| 第一步 · 模卡资料 | 身高（120–220cm）、体重（30–200kg）、三围（50–150cm）、年龄（18–70，或勾选保密）、用户类型；可补充昵称、城市、风格、头像 | `PUT /accounts/me/profile`、`PUT /accounts/me/avatar` |
| 第二步 · 日常照 + 收货地址 | 日常照至少 6 张（最多 20 张，服务端统一转 WebP）；收货地址含收货人、电话、详细地址 | `POST /accounts/me/photos`、`PUT /accounts/me/address` |

随时可调用 `GET /accounts/me/readiness` 获取 `{ ready, missing }`，`missing` 按 `profile → photos → address` 顺序给出，前端据此逐步引导；资料可分批保存，不要求一次填完。

### 7.2 报名前置条件

`POST /tasks/tasks/{id}/apply` 的校验顺序为：任务状态（`recruiting`）→ 截止时间 → 非本人任务 → 未重复报名 → 名额未满 → 每日报名上限 → **资料完整度**。

资料不完整时返回 HTTP 400：

```json
{ "code": "PROFILE_INCOMPLETE", "message": "请先完善达人资料后再报名", "data": { "missing": ["photos"] } }
```

前端应捕获该业务码，跳转到资料完善页并定位到缺失项，而不是笼统提示「报名失败」。判定口径统一收敛在 `accounts` 域（`apps/accounts/services.py`），任务域只消费结果，避免两处规则漂移。

### 7.3 公告与审计

| 能力 | 说明 |
| --- | --- |
| 公告读取 | `GET /api/v1/ops/notices` 公开，仅返回 `is_active=true`，置顶优先、发布时间倒序；级别 `info / warning / important` |
| 公告管理 | 管理员可发布、编辑、停用/启用、删除；管理员视角默认可见停用公告 |
| 修改日志 | 所有关键写操作（任务、报名、订单、公告、用户等）由后端 `log_change` 落库；管理员通过 `GET /api/v1/ops/audit-logs` 按对象类型 / 动作 / 关键词 / 日期检索，`changes` 字段保留 `before` / `after` 快照 |
| 管理端入口 | 管理端 `/admin/overview` 页面内切换「平台总览 / 公告管理 / 修改日志」，不新增路由 |

---

## 8. 相关文档

- 系统设计基线：`system-design.html`
- 数据库结构：`database/schema.sql`
- 演示数据：`database/seed.sql`
- API 清单：`docs/API.md`
- 部署运维：`docs/DEPLOY.md`
- 商品图片方案（WebP 压缩与入库）：`docs/IMAGES.md`

---

## 9. 本地验证记录（2026-11-29）

在开发机（Windows / Python 3.13 / Node 22）上完成以下真实验证，非纸面检查：

| 验证项 | 命令 | 结果 |
|---|---|---|
| Django 系统检查 | `python manage.py check` | `System check identified no issues` |
| 数据库迁移 | `python manage.py migrate` | 全部迁移应用成功（含 accounts/tasks/community/wallet） |
| API 冒烟 | 登录 → `/me` → `/levels` → `/tasks` → `/posts` → `/wallet` | 全部 HTTP 200，统一 `{code,message,data}` |
| 端到端履约 | 发布 → 报名 → 派单 → 发货 → 拍摄 → 提交 → 寄回 → 完成 | 全部 200，`OrderTimeline` 7 步完整留痕 |
| 自动发帖 | 订单完成触发 `order_completed` | `CommunityPost` 自动生成，`is_auto=True`、`visibility=public` |
| 佣金结算 | 同上 | `Wallet.balance` 入账 180.00，`Transaction` 记录 `commission_in` |
| 等级累加 | 同上 | `completed_orders` +1，幂等重复发送不重复累加 |
| 前端构建 | `npm run build` | 0 error，产物在 `frontend/dist/` |
| 前后端联调 | Vite `/api` 代理 → Django | 登录成功跳转 `/m/home`，任务列表真实加载 |

> 本地验证使用 `config/settings_sqlite.py`（SQLite + Celery eager + 内存缓存），
> 生产/联调请使用 `config.settings`（MariaDB + Redis + Celery worker）。
