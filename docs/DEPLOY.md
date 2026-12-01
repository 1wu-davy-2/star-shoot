# 星拍 StarPick · 部署与运维说明

## 1. 部署架构

```
Internet
   │  HTTPS :443
   ▼
Nginx（静态资源 + 反向代理 + 限流）
   ├── /            → frontend 容器（Vue 3 构建产物，Nginx 托管）
   ├── /api/        → backend 容器（Gunicorn + Django 4.2）
   └── /media/      → backend 容器（或对象存储 OSS / MinIO）
                         │
        ┌────────────────┼─────────────────┐
        ▼                ▼                 ▼
   MariaDB 10.11     Redis 7          Celery
   （业务数据 / 事务） （缓存/验证码/Broker） worker + beat
                                          （自动发帖 / 结算 / 通知）
```

`docker-compose.yml` 编排 6 个服务：`mariadb`、`redis`、`backend`、`frontend`、`celery_worker`、`celery_beat`。

---

## 2. 快速部署

```bash
# 1. 克隆项目并进入根目录
cd jipai

# 2. 准备环境变量：新建根目录 .env，按 docs/README.md 第 4 节表格填写（不要提交到 Git）
touch .env
vim .env

# 3. 构建并后台启动所有服务
docker compose up -d --build

# 4. 数据库迁移（首次部署 / 每次版本升级后）
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py collectstatic --noinput

# 5. 创建超级管理员（生产环境必做）
docker compose exec backend python manage.py createsuperuser

# 6. 验证
docker compose ps
docker compose logs -f backend celery_worker
curl -k https://<domain>/api/v1/health/
```

> 演示数据script `database/seed.sql` **仅限演示环境**执行，生产环境禁止导入。
> 若使用 Django ORM 迁移建表，`database/schema.sql` 用于评审与裸库初始化，二者需保持一致。

---

## 3. 服务与端口

| 服务 | 镜像 / 构建 | 宿主端口 | 说明 |
| --- | --- | --- | --- |
| `mariadb` | `mariadb:10.11` | `3306` | 业务主库，数据卷 `db_data` 持久化 |
| `redis` | `redis:7-alpine` | `6379` | 缓存 + Celery Broker，AOF 持久化 |
| `backend` | `build: ./backend` | `8000` | Gunicorn 承载 Django，静态卷 `static_data`、媒体卷 `media_data` |
| `frontend` | `build: ./frontend`（`frontend/Dockerfile` + `frontend/nginx.conf`） | `5173`（生产可改 `80/443`） | Vite 构建产物由 Nginx 托管，并反向代理 `/api`、`/media` |
| `celery_worker` | `build: ./backend` | — | 异步任务执行，依赖 backend / redis / mariadb 健康 |
| `celery_beat` | `build: ./backend` | — | 定时任务调度，依赖 backend / redis 健康 |

依赖关系：`backend` 等待 `mariadb`、`redis` 健康检查通过；`celery_worker` / `celery_beat` 等待 `backend` 健康；`frontend` 等待 `backend` 启动。

---

## 4. 环境变量

在根目录 `.env` 配置，Docker Compose 通过 `env_file` 注入。完整说明见 `docs/README.md` 第 4 节。生产环境重点：

- `DJANGO_DEBUG=0`、`DJANGO_SECRET_KEY` 与 `JWT_SECRET_KEY` 必须为**不同**的随机强密钥（缺 `JWT_SECRET_KEY` 会直接 RuntimeError）；
- `DJANGO_ALLOWED_HOSTS` 与 `CORS_ALLOWED_ORIGINS` 填写正式域名；
- 数据库 / Redis 密码与 `DJANGO_SECRET_KEY` 至少 32 位随机字符；
- `CELERY_BROKER_URL` / `CELERY_RESULT_BACKEND` 使用不同 Redis DB 编号；
- 短信、OSS 凭据走环境变量，不得硬编码。

生成密钥：

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
openssl rand -base64 48
```

---

## 5. Nginx 配置要点

生产建议：用宿主机 Nginx 统一处理 HTTPS，容器 Nginx 只负责静态托管与内部代理（或统一在 `frontend` 容器配置 443）。

```nginx
upstream starpick_api { server backend:8000 max_fails=3 fail_timeout=30s; }

server {
    listen 80;
    server_name example.com www.example.com;
    return 301 https://$host$request_uri;   # 强制 HTTPS
}

server {
    listen 443 ssl http2;
    server_name example.com www.example.com;

    ssl_certificate     /etc/letsencrypt/live/example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/example.com/privkey.pem;
    ssl_protocols       TLSv1.2 TLSv1.3;
    ssl_ciphers         HIGH:!aNULL:!MD5;
    ssl_session_cache   shared:SSL:10m;
    ssl_session_timeout 10m;

    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Content-Type-Options nosniff;
    add_header X-Frame-Options SAMEORIGIN;
    add_header Referrer-Policy strict-origin-when-cross-origin;

    client_max_body_size 20m;               # 成片 / 商品图上传
    gzip on;
    gzip_types text/css application/javascript application/json image/svg+xml;

    # 前端静态产物
    location / {
        root /usr/share/nginx/html;
        try_files $uri $uri/ /index.html;   # Vue Router history 模式
    }
    location ~* \.(js|css|png|jpg|webp|ico)$ {
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    # API 反向代理
    location /api/ {
        proxy_pass http://starpick_api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 60s;
    }

    # 用户上传媒体
    location /media/ {
        proxy_pass http://starpick_api;
    }

    # 健康检查（限流白名单）
    location = /api/v1/health/ {
        proxy_pass http://starpick_api;
        access_log off;
    }
}
```

要点：API 与静态同域可规避跨域；WebSocket / SSE（如接入通知）需额外设置 `Upgrade` 头；上传大图时调大 `client_max_body_size` 与 `proxy_request_buffering off`。

---

## 6. Gunicorn 配置要点

后端 Dockerfile 已固定使用 `gunicorn.conf.py`，无需在 Compose 覆盖启动命令：

```bash
# backend/Dockerfile 中的 CMD
python manage.py collectstatic --noinput && \
gunicorn config.wsgi:application -c gunicorn.conf.py
```

`gunicorn.conf.py` 要点：默认绑定 `0.0.0.0:8000`（`GUNICORN_BIND` 可覆盖）、`worker_class = gthread`、`threads = 2`、`timeout = 120`、日志输出到 stdout（便于容器采集）；worker 数由 `WEB_CONCURRENCY` 或 CPU 核数决定，容器环境建议显式设置 `WEB_CONCURRENCY=2~4` 并压测调整。

- 发布前执行 `python manage.py collectstatic --noinput`、`migrate --check`；
- Django `ALLOWED_HOSTS` 需包含容器服务名 `backend` 与正式域名；
- 存活探针 `GET /api/v1/health/`（不查库），就绪探针 `GET /ready/`（检查 MariaDB + Redis），Compose 默认使用前者。

---

## 7. HTTPS

1. 使用 Let's Encrypt + certbot 申请证书：
   ```bash
   certbot certonly --nginx -d example.com -d www.example.com
   ```
2. Nginx 配置 80 → 443 强制跳转，开启 TLSv1.2/1.3、HSTS、安全响应头（见第 5 节）。
3. 自动续期：宿主机 cron 每月执行 `certbot renew --quiet --deploy-hook "docker compose restart frontend"`，并在续期后 `nginx -t && nginx -s reload`。
4. 证书私钥权限 `600`，不要挂载进业务镜像；`.env` 中不存放证书内容。
5. 移动端 H5 与小程序要求 HTTPS，接口与图片域名均需纳入证书。

---

## 8. 备份与恢复

| 对象 | 方式 | 频率建议 |
| --- | --- | --- |
| MariaDB | `mariadb-dump` 全量 + binlog 增量 | 每日全量，保留 14 天；binlog 保留 7 天 |
| Redis | AOF（`appendonly yes`）+ 每日 RDB 快照 | 每日 |
| 媒体 / 对象存储 | MinIO 版本控制或 OSS 跨区域复制 | 实时 |
| 配置 / 代码 | Git 仓库 + 镜像标签 | 每次发布 |
| 密钥 / .env | 密钥管理服务（KMS / Vault） | 变更时更新 |

备份示例：

```bash
# 全量备份（容器内执行，输出到挂载卷）
docker compose exec -T mariadb \
  mariadb-dump -u root -p"${MYSQL_ROOT_PASSWORD}" --single-transaction \
  --routines --triggers starpick > backup/starpick_$(date +%F).sql

# 恢复
docker compose exec -T mariadb \
  mariadb -u root -p"${MYSQL_ROOT_PASSWORD}" starpick < backup/starpick_2026-11-29.sql

# Redis 手动快照
docker compose exec redis redis-cli -a "$REDIS_PASSWORD" BGSAVE
```

注意：

- 备份文件加密存储并异地保存，定期做**恢复演练**；
- 提现与资金流水属于关键数据，建议单独审计日志归档；
- 执行 `migrate` 前先备份，升级失败可回滚代码与数据库快照。

---

## 9. 监控与日志

- **健康检查**：`GET /api/v1/health/`（不依赖外部服务），Docker Compose `healthcheck` 已配置；外部探针可访问 `https://<domain>/api/v1/health/`。
- **日志**：Gunicorn / Django / Celery 统一输出 stdout，由 `docker compose logs` 或日志采集（ELK / Loki）收集；按天轮转，保留 30 天。
- **指标**：Cadvisor + Prometheus + Grafana 采集容器 CPU / 内存 / 磁盘 / 网络；业务指标关注任务报名转化率、订单状态分布、提现处理时长。
- **异常告警**：接入 Sentry 捕获后端异常；Celery 任务失败率、队列长度、MariaDB 慢查询、Redis 命中率设阈值告警。
- **关键日志留痕**：订单状态流转（`tasks_ordertimeline`）、资金流水（`wallet_transaction`）、等级快照、提现审核，均落库可追溯。
- **限流**：短信发送、报名、登录接口在 Nginx 与 Django 两层限流（DRF throttling）。

---

## 10. 安全加固清单

- [ ] `DJANGO_DEBUG=0`，`SECRET_KEY` 随机且定期轮换；
- [ ] 关闭数据库端口对公网暴露（仅内网访问，compose 中端口映射按环境调整）；
- [ ] Redis 设置密码并绑定内网，禁用危险命令；
- [ ] 容器以非 root 用户运行，镜像定期更新系统依赖；
- [ ] 上传图片走对象存储直传签名，后端不解析不可信文件；
- [ ] 实名与支付宝账号、身份证号加密存储，日志脱敏；
- [ ] 接口权限校验：商家仅能操作本人任务 / 订单，管理员接口独立分组；
- [ ] 定期 `pip-audit` / `npm audit` 检查依赖漏洞。

---

## 11. 常用运维命令

```bash
docker compose up -d --build                 # 构建并启动
docker compose down                          # 停止并移除容器（保留数据卷）
docker compose down -v                       # Stop 并删除数据卷（危险，谨慎）
docker compose logs -f backend celery_worker # 跟踪日志
docker compose restart backend               # 重启后端
docker compose exec backend python manage.py migrate --check
docker compose exec backend python manage.py showmigrations
docker compose exec backend python manage.py shell
docker compose exec mariadb mariadb -u root -p starpick
docker compose exec redis redis-cli -a "$REDIS_PASSWORD"
```
