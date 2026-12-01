# 星拍 StarPick · REST API 清单

> 依据 `system-design.html` 第 6 节整理，并与 `backend/config/urls.py` 及各 App `urls.py` **实际路由对齐**。
> 统一前缀 `/api/v1/`，按业务域分为 `accounts`、`tasks`、`community`、`wallet`、`ops` 五组。JSON 请求 / 响应，JWT 鉴权。
>
> **说明**：本轮新增的资料完善（`accounts` 模卡 / 日常照 / 头像 / 收货地址 / 报名资格）、任务类目字典、`ops` 公告与审计日志等端点由多端并行开发提供，字段与错误码以**实际实现**为准；本文如与代码不一致，请以 `backend/apps/*/urls.py`、`views.py`、`serializers.py` 与 Swagger（`/api/schema/swagger-ui/`）为最终依据。

---

## 1. 通用约定

| 项目 | 说明 |
| --- | --- |
| Base URL | `http://<host>:8000/api/v1/` |
| 认证 | `Authorization: Bearer <access_token>`；Refresh 用 `POST /api/v1/accounts/auth/refresh` |
| 响应结构 | `{ "code": 0, "message": "ok", "data": { ... } }`，失败时 `code != 0` |
| 权限标识 | **公开** = `AllowAny`；**登录** = `IsAuthenticated`；**管理员** = `IsAdminRole` |
| 尾斜杠 | tasks / wallet 域同时兼容带与不带尾斜杠；accounts / community / ops 域按表内路径书写（ops 无尾斜杠） |
| 时间 | ISO 8601，如 `2026-11-29T10:00:00+08:00` |
| 金额 | 字符串十进制，单位元，如 `"88.00"` |

系统探针：`GET /health/` 与 `GET /api/v1/health/`（存活，公开）；`GET /ready/`（检查 MariaDB + Redis，就绪）。

业务状态值（与 `constants.py` 一致）：

- 任务类型 `ship` 寄拍 / `gift` 赠拍；任务状态 `draft / pending_review / recruiting / closed`
- 报名状态 `pending / accepted / rejected`
- 订单状态 `applied → selected → shipped → shooting → submitted → returning → completed`
- 社区频道 `recommend / fashion / beauty / accessory / experience`；可见范围 `public / private`
- 内容审核 `pending / approved / rejected`；提现 `pending / approved / rejected / paid`
- 用户角色 `talent` 达人 / `merchant` 商家 / `admin` 管理员；账号状态 `active / restricted / banned`

---

## 2. 认证 / 用户 / 实名（`/api/v1/accounts/`）

| 方法 | 路径 | 说明 | 认证 |
| --- | --- | --- | --- |
| POST | `/accounts/auth/register` | 手机号注册，短信验证码校验 | 公开 |
| POST | `/accounts/auth/login` | 手机号 + 密码登录，返回 Token 对 | 公开 |
| POST | `/accounts/auth/sms/send` | 发送短信验证码（频率限制） | 公开 |
| POST | `/accounts/auth/refresh` | Refresh Token 换取新 Access Token | 公开 |
| GET | `/accounts/me` | 当前用户信息、等级、完成单量 | 登录 |
| GET / PUT | `/accounts/me/profile` | **模卡资料**读取 / 更新（身高、体重、三围、年龄或年龄保密、用户类型、昵称、城市、风格） | 登录 |
| GET / POST | `/accounts/me/photos` | **日常照**列表 / 上传（至少 6 张、最多 20 张，服务端转 WebP） | 登录 |
| DELETE | `/accounts/me/photos/{id}` | 删除自己的日常照 | 登录 |
| GET | `/accounts/photos/{id}` | 公开读取日常照（WebP + ETag，长缓存） | 公开 |
| PUT | `/accounts/me/avatar` | 上传头像：居中裁切 400×400 WebP | 登录 |
| GET | `/accounts/avatars/{user_id}` | 公开读取用户头像（WebP + ETag） | 公开 |
| GET / PUT | `/accounts/me/address` | **收货地址**读取 / 更新（PUT 支持部分字段） | 登录 |
| GET | `/accounts/me/readiness` | **报名资格**：`{ ready, missing }`，`missing` 取值 `profile` / `photos` / `address` | 登录 |
| PUT | `/accounts/me/alipay` | **提交支付宝真实姓名、账号、手机号**（实名状态由后端置 `verified`） | 登录 |
| GET | `/accounts/levels` | 1-9 级规则与当前进度 | 登录 |

> 注册示例：`{ "phone": "13700000001", "password": "Demo@123456", "sms_code": "123456", "role": "talent" }`
> 提现接口强制校验 `accounts_alipayaccount.status = verified`，未实名不予受理。
>
> **字段说明（并行开发，以实际实现为准）**
>
> - 模卡读取：`nickname / gender / city / style / avatar / height_cm / weight_kg / age / age_hidden / bust_cm / waist_cm / hip_cm / user_type / user_type_display`；更新时身高 120–220cm、体重 30–200kg、年龄 18–70 岁（或 `age_hidden=true`），三围 50–150cm，暂缺字段可传 `null`。
> - 日常照：列表返回 `{ count, min_required: 6, max_allowed: 20, items: [{ id, url, width, height, size_bytes, sort, created_at }] }`；上传为 `multipart/form-data` 字段 `file`。
> - 收货地址：`receiver_name / phone / province / city / district / detail / is_default`。
> - 支付宝实名：`real_name`、`alipay_account`、`phone`；`status`（`pending / verified / rejected`）与 `verified_at` 为只读。


---

## 3. 任务 / 报名 / 订单（`/api/v1/tasks/`）

| 方法 | 路径 | 说明 | 认证 |
| --- | --- | --- | --- |
| GET | `/tasks/categories` | **任务类目字典**（公开，返回 `[{ value, label }]`，供筛选与发布表单渲染） | 公开 |
| GET | `/tasks/images/{id}` | 商品图片读取（WebP / ETag，长缓存） | 公开 |
| GET | `/tasks/tasks` | 任务大厅，支持分类 / 类型 / 状态筛选 | 登录 |
| POST | `/tasks/tasks` | 发布寄拍 / 赠拍任务（默认 `pending_review`） | 登录（商家） |
| GET | `/tasks/tasks/{id}` | 任务详情 | 登录 |
| POST | `/tasks/tasks/{id}/apply` | **报名接单**：先校验资料完整度，再校验等级与每日报名上限 | 登录（达人） |
| GET | `/tasks/applications` | 报名列表，按状态筛选 | 登录（商家） |
| POST | `/tasks/applications/{id}/accept` | 通过报名并派单，生成订单 | 登录（商家） |
| POST | `/tasks/applications/{id}/reject` | 拒绝报名 | 登录（商家） |
| GET | `/tasks/orders` | 我的订单，按状态筛选 | 登录 |
| GET | `/tasks/orders/{id}` | 订单详情（含履历） | 登录（相关方） |
| POST | `/tasks/orders/{id}/ship` | 商家填写发货单号 → `shipped` | 登录（商家） |
| POST | `/tasks/orders/{id}/start-shooting` | 开始拍摄 → `shooting` | 登录（达人） |
| POST | `/tasks/orders/{id}/submit` | **提交成片 → `submitted`（待审核）** | 登录（达人） |
| POST | `/tasks/orders/{id}/mark-returned` | 标记寄回 → `returning` | 登录（达人） |
| POST | `/tasks/orders/{id}/complete` | 确认完成 → `completed`，触发结算与自动发帖 | 登录（商家） |

订单状态流转必须遵循 `ORDER_TRANSITIONS`，非法跳转会被拒绝；每次流转写入 `tasks_ordertimeline`。

> **报名前置条件（达人）**：报名前先调用 `GET /accounts/me/readiness`，`ready=true` 才可报名。后端在 `POST /tasks/tasks/{id}/apply` 内同样强校验，资料不全返回 HTTP 400：
>
> ```json
> { "code": "PROFILE_INCOMPLETE", "message": "请先完善达人资料后再报名", "data": { "missing": ["photos", "address"] } }
> ```
>
> `missing` 按 `profile → photos → address` 顺序给出，前端据此引导补全（模卡 / 日常照 ≥ 6 张 / 收货地址）。该 code 为字符串业务码，与下文数字错误码表并存。


---

## 4. 社区（`/api/v1/community/`）

| 方法 | 路径 | 说明 | 认证 |
| --- | --- | --- | --- |
| GET | `/community/posts` | 信息流：仅 `visibility=public` 且 `content_status=approved`；支持 `category`、`ordering` 参数 | 公开 |
| POST | `/community/posts` | 手动发帖 | 登录 |
| GET | `/community/posts/{id}` | 帖子详情 | 公开 |
| POST | `/community/posts/{id}/like` | **点赞 / 取消点赞（切换）** | 登录 |
| GET | `/community/posts/{id}/comments` | 评论列表，支持楼中楼 | 公开 |
| POST | `/community/posts/{id}/comments` | 发表评论；`parent_id` 非空为回复 | 登录 |
| GET | `/community/my/posts` | 我发布的帖子 | 登录 |

风控：关键词过滤 + 图片鉴黄 + 人工复审；命中敏感词进入 `pending`，不对外展示。

---

## 5. 资金 / 结算（`/api/v1/wallet/`）

| 方法 | 路径 | 说明 | 认证 |
| --- | --- | --- | --- |
| GET | `/wallet/` | 钱包概览：可用余额、冻结金额、累计收入 | 登录 |
| GET | `/wallet/transactions` | 资金流水，按类型 / 时间筛选 | 登录 |
| GET | `/wallet/withdrawals` | 我的提现记录 | 登录 |
| POST | `/wallet/withdrawals` | 申请提现（校验实名与可用余额） | 登录（已实名） |
| POST | `/wallet/withdrawals/{id}/approve` | 审核通过提现单 | 管理员 |
| POST | `/wallet/withdrawals/{id}/reject` | 驳回提现单 | 管理员 |

流水类型：`commission_in` 佣金收入 / `withdraw` 提现 / `platform_fee` 服务费 / `refund` 退款。

---

## 6. 运营支撑：公告 / 审计日志（`/api/v1/ops/`）

> 该域为并行开发新增，路径统一**不带尾斜杠**；返回仍遵循 `{code, message, data}`，列表统一分页结构 `{ items, total, page, page_size, has_more }`。

### 6.1 公告

| 方法 | 路径 | 说明 | 认证 |
| --- | --- | --- | --- |
| GET | `/ops/notices` | 公告列表：管理员默认返回全部（含停用），其他角色仅返回 `is_active=true`；支持 `all=1`（仅管理员，优先于 `is_active`）、`is_active=0/1`、`level`、`page`、`page_size` | 公开 / 登录 |
| POST | `/ops/notices` | 发布公告 | 管理员 |
| GET | `/ops/notices/{id}` | 公告详情（管理员可见停用项） | 公开 / 登录 |
| PUT | `/ops/notices/{id}` | 编辑公告（支持部分字段，可传 `is_active` 实现停用 / 启用） | 管理员 |
| DELETE | `/ops/notices/{id}` | 删除公告（软删除：置 `is_active=false` 保留历史，并写入审计） | 管理员 |

公告字段：

| 字段 | 说明 |
| --- | --- |
| `id` | 主键 |
| `title` / `content` | 标题 / 正文，均必填（去空格后非空） |
| `level` | `info` 普通 / `warning` 提醒 / `important` 重要；`level_display` 为中文名 |
| `is_pinned` | 是否置顶（列表按置顶 + 发布时间倒序） |
| `is_active` | 是否生效（管理端停用后前台不再展示） |
| `published_at` | 发布时间，缺省取创建时间 |
| `created_by_id` / `created_by_name` | 发布人 |

> 发布 / 编辑 / 删除会写入审计日志（`target_type=notice`）。`DELETE` 为**软删除**（置 `is_active=false` 保留历史并留痕），「重新上架」只能用 `PUT/PATCH { "is_active": true }`。管理端取全量时建议显式 `?all=1&page_size=20`，避免依赖默认行为。
> 失败响应的 `code` 为**字符串形式的状态码**（如 `"404"`、`"403"`），前端判断成功请用 `Number(code) === 0`。

### 6.2 审计日志（修改日志）

| 方法 | 路径 | 说明 | 认证 |
| --- | --- | --- | --- |
| GET | `/ops/audit-logs` | 日志查询，按下述条件过滤并分页 | 管理员 |
| GET | `/ops/audit-logs/{id}` | 单条日志详情 | 管理员 |

查询参数：

| 参数 | 说明 |
| --- | --- |
| `target_type` | 对象类型：`task` / `application` / `order` / `notice` / `user` |
| `action` | 动作：`create` / `update` / `delete` / `review` / `approve` / `reject` / `login` / `other` |
| `keyword` | 摘要模糊匹配 |
| `actor` | 操作人（姓名 / 用户名模糊匹配） |
| `date_from` / `date_to` | 日期范围，支持 `YYYY-MM-DD` 或 ISO 时间；`date_to` 按当日 23:59:59 包含 |
| `page` / `page_size` | 分页，默认 20 条 / 页，上限 100 |

日志字段：`id`、`actor_id`（可能为 `null`，如系统操作）、`actor_name`（字符串，已脱敏，用户删除后仍可追溯；可能为空串）、`action`（含 `action_display` 中文名）、`target_type`、`target_id`（**字符串**，如 `"12"`）、`summary`、`changes`（JSON，见下）、`ip`、`user_agent`、`created_at`。

`changes` 存在两种结构，同表共存，前端需双形态渲染：

| 来源 | 结构 | 示例 |
| --- | --- | --- |
| 公告（ops 域） | `{ before, after }`，仅含真正变化的字段 | `{"before":{"is_pinned":false},"after":{"is_pinned":true}}`；新建为 `{"after":{...}}`；无变化 / 删除为 `{}` |
| 任务 / 报名 / 订单（tasks 域） | 平铺 key-value，无嵌套 | 发布任务 `{"title":"...","category":"fashion","status":"recruiting"}`；审核 `{"approved":true,"status":"recruiting","task_id":12}`；发货 `{"ship_no":"SF123","ship_company":"顺丰","status":"shipped"}` |

> `action` 仅接受上表 8 个值，非法值被忽略（等同不过滤）；`actor` 传纯数字按 `actor_id` 精确匹配，否则按 `actor_name` 模糊匹配；非法日期同样被忽略而不报错。列表按 `-created_at, -id` 排序（同秒多条时顺序稳定）。当前来源与动作的常见组合：`notice→create|update|delete`、`task→create|approve|reject`、`application→approve|reject`、`order→update`（发货复用 `update`，无独立 `ship` 动作）。

---

## 7. 设计稿简化路径与实际路由对照

`system-design.html` 第 6 节给出的简化路径与当前实现的对应关系如下（便于前端按设计稿对照）：

| 设计稿路径 | 实际路径 |
| --- | --- |
| `POST /auth/register` | `POST /api/v1/accounts/auth/register` |
| `POST /auth/login` | `POST /api/v1/accounts/auth/login` |
| `POST /auth/sms/send` | `POST /api/v1/accounts/auth/sms/send` |
| `GET /me` | `GET /api/v1/accounts/me` |
| `PUT /me/alipay` | `PUT /api/v1/accounts/me/alipay` |
| `GET /levels` | `GET /api/v1/accounts/levels` |
| `GET /tasks` | `GET /api/v1/tasks/tasks` |
| `POST /tasks/{id}/apply` | `POST /api/v1/tasks/tasks/{id}/apply` |
| `GET /orders` | `GET /api/v1/tasks/orders` |
| `POST /orders/{id}/submit` | `POST /api/v1/tasks/orders/{id}/submit` |
| `POST /community/posts` | `POST /api/v1/community/posts` |
| `GET /community/posts` | `GET /api/v1/community/posts` |
| `POST /community/posts/{id}/like` | `POST /api/v1/community/posts/{id}/like` |

设计稿规划但当前尚未实现的端点（如 `POST /auth/logout`、`POST /auth/password/reset`、管理端审核接口、商家充值 / 账单、评论删除、帖子编辑删除等）保留为后续迭代范围，未列入上表。

---

## 8. 错误码约定

| code | HTTP | 含义 |
| --- | --- | --- |
| 0 | 200 / 201 | 成功 |
| 40001 | 400 | 参数校验失败 |
| 40101 | 401 | 未登录或 Token 失效 |
| 40301 | 403 | 权限不足 / 角色不符 |
| 40302 | 403 | 未完成支付宝实名 |
| 40401 | 404 | 资源不存在 |
| 40901 | 409 | 重复报名 / 重复点赞 / 非法状态流转 |
| 42901 | 429 | 请求过于频繁 |
| 50001 | 500 | 服务内部错误 |

字符串业务码（与上表数字码并存，均在 `code` 字段返回）：

| code | HTTP | 含义 |
| --- | --- | --- |
| `PROFILE_INCOMPLETE` | 400 | 达人资料不完整，`data.missing` 给出缺项 `profile` / `photos` / `address` |
| `PHOTO_NOT_FOUND` | 404 | 日常照不存在或不属于当前用户 |
| `AVATAR_NOT_FOUND` | 404 | 头像不存在 |

