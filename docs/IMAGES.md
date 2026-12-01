# 商品图片方案（WebP 入库）

> 本文记录商品图片的采集、压缩、存储与访问方式，以及实测的体积数据。
> 全部数据来自本机真实运行，非估算。

## 1. 存储结构

图片以**二进制**形式直接存入 MariaDB / SQLite，不依赖对象存储。

表 `tasks_productimage`：

| 字段 | 类型 | 说明 |
|---|---|---|
| `task_id` | FK → tasks_task | 所属任务（商品） |
| `data` | BLOB / LONGBLOB | WebP 二进制 |
| `mime` | varchar(32) | 固定 `image/webp` |
| `width` / `height` | int | 像素尺寸 |
| `size_bytes` | int | 字节数（便于统计，不用查 LENGTH） |
| `sha256` | char(64) | 内容指纹，与 `task_id` 组成唯一约束做幂等 |
| `source_url` | varchar(500) | 原始图片地址（保留来源可追溯） |
| `alt` | varchar(200) | 图片说明 |
| `sort` | smallint | 同商品内排序 |

约束：`UniqueConstraint(task, sha256)`，同一张图重复导入不会产生脏数据。

## 2. 访问方式

```
GET /api/v1/tasks/images/{id}
```

- 公开访问（图片是公开素材），无需登录
- `Content-Type: image/webp`
- `ETag: "<sha256>"`，支持 `If-None-Match` 返回 304
- `Cache-Control: public, max-age=31536000, immutable`

任务接口额外返回三个字段，前端直接当 URL 用：

```json
{
  "cover_url": "/api/v1/tasks/images/44",
  "image_urls": ["/api/v1/tasks/images/44", "/api/v1/tasks/images/45"],
  "image_count": 2
}
```

## 3. 压缩策略

1. 等比缩放到最长边 ≤ **1200px**（LANCZOS 重采样）
2. WebP 编码，默认 **有损 q=85, method=4**
3. `--lossless` 可选无损模式（像素级无损）

### 实测对比（同一张 1112×? 的 JPEG 源图，801×1200）

| 编码模式 | 耗时 | 体积 | 相对原图 |
|---|---|---|---|
| 原始 JPEG | — | 555 KB | 100% |
| WebP 无损 (method=6) | 1.20s | 922 KB | **166%（更大）** |
| WebP 无损 (method=2) | 0.88s | 930 KB | 168% |
| WebP 有损 q82 (method=4) | 0.31s | 108 KB | **20%** |
| **WebP 有损 q85 (method=4)** | **0.30s** | **131 KB** | **24%** |
| WebP 有损 q90 (method=6) | 0.67s | 195 KB | 35% |

### 关键结论

**"无损 WebP 能减小图片体积" 对照片类素材不成立。** 因为 JPEG 本身就是有损压缩，已经丢弃了高频信息；无损 WebP 要保留每个像素，反而比 JPEG 大 60% 以上。

真正能减小体积的是**有损 WebP**：q85 时体积仅为原图 24%，肉眼几乎无法与无损区分，且编码速度快 4 倍。

因此本项目默认使用 **q85 有损**，`--lossless` 仅保留给需要像素级一致的场景（如设计稿存档）。

## 4. 批量导入命令

```bash
cd backend
export DJANGO_SETTINGS_MODULE=config.settings_sqlite

# 默认：有损 q85，每个商品最多 2 张图
python manage.py seed_catalog --reset --images-per-task 2

# 无损模式（体积更大、更慢）
python manage.py seed_catalog --reset --lossless

# 只导入前 3 个商品（调试）
python manage.py seed_catalog --max-tasks 3
```

命令行为：
- 按 18 个商品（六品类 × 3）逐个搜索图片
- 六个品类：`fashion` 服饰 / `beauty` 美妆 / `accessory` 饰品 / `bag` 箱包 / `digital` 数码 / `shoes` 鞋靴
- 文件名必须命中品类词（`dress` / `lipstick` / `earring` / `bag` / `watch` / `boot` 等），过滤掉猫狗、建筑、风景等无关图
- 严格过滤无结果时自动回退，保证每个商品至少有图
- 幂等：重复执行不会重复插入同一张图

## 5. 图片来源与合规

- 图源：**Wikimedia Commons**（自由授权素材，多数为 CC BY-SA / CC0 / Public Domain）
- 原始地址完整保存在 `source_url`，可追溯、可署名
- **仅用于演示/测试数据**，正式上线前应替换为客户自有商品图，或采购商业图库授权
- 若需署名，建议在商品详情页或站点"图片来源"页附上 `source_url`

## 6. 生产环境建议

数据库存图适合中小规模（单图 ≤ 200KB、总量 < 5GB）。若商品量增长，建议迁移到对象存储：

1. 保留 `sha256` 作为对象 key，图片存 MinIO / OSS
2. `tasks_productimage` 增加 `storage_key` 字段，`data` 置空
3. 读取端点改为 302 跳转到 CDN 签名 URL

现有接口 `GET /api/v1/tasks/images/{id}` 的对外契约不变，前端无需改动。
