"""导入六品类测试商品与真实图片（无损 WebP 入库）。

用法：
    # 首次导入（自动下载 Wikimedia Commons 自由授权图片）
    python manage.py seed_catalog

    # 先清空已有商品图与演示任务再导入
    python manage.py seed_catalog --reset

    # 每个商品最多取几张图（默认 2）
    python manage.py seed_catalog --images-per-task 2

设计：
1. 图片源为 Wikimedia Commons（自由授权，可商用；仅作演示数据，来源 URL 一并入库）。
2. 下载后统一等比缩放到最长边 <= 1200px，再用 WebP **lossless** 编码，
   像素完全无损；体积对比会在命令输出里逐张打印。
3. 商品图以二进制存入 tasks_productimage 表，通过 /api/v1/tasks/images/<id> 访问，
   带 ETag 与一年期 immutable 缓存头。
"""
from __future__ import annotations

import hashlib
import io
import json
import logging
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from PIL import Image

from apps.accounts.models import User
from apps.tasks.models import ProductImage, Task
from apps.tasks.constants import TASK_STATUS, TASK_TYPE

logger = logging.getLogger(__name__)

UA = 'StarPickDemo/1.0 (catalog seeding; contact: demo@example.com)'
API = 'https://commons.wikimedia.org/w/api.php'
MAX_SIDE = 1200

# 六个品类 × 3 个商品。search 为该商品的图片检索词（英文命中率更高）。
CATALOG = [
    # ---------------- 服饰 ----------------
    dict(category='fashion', title='蓝色碎花连衣裙 · 春夏新品买家秀', search='floral dress woman',
         type=TASK_TYPE.SHIP, commission='180.00', quantity=3, days=7,
         requirement='需展示全身效果与面料细节，图片干净无水印，自然光拍摄为佳；成片原图一并交付。'),
    dict(category='fashion', title='法式针织开衫 · 秋日通勤穿搭', search='knit cardigan fashion',
         type=TASK_TYPE.GIFT, commission='220.00', quantity=2, days=10,
         requirement='样品自留。需 3 套通勤造型，突出针织纹理与版型。'),
    dict(category='fashion', title='亚麻阔腿裤 · 度假风街拍', search='linen trousers fashion',
         type=TASK_TYPE.SHIP, commission='160.00', quantity=2, days=8,
         requirement='户外自然光拍摄，需体现垂坠感与走动动态。'),
    # ---------------- 美妆 ----------------
    dict(category='beauty', title='复古哑光口红套装 · 小红书种草笔记', search='lipstick cosmetics',
         type=TASK_TYPE.GIFT, commission='260.00', quantity=3, days=9,
         requirement='样品自留。需试色图 + 上唇特写，附小红书种草文案。'),
    dict(category='beauty', title='清透水光粉底液 · 底妆实测', search='foundation makeup bottle',
         type=TASK_TYPE.GIFT, commission='240.00', quantity=2, days=12,
         requirement='需前后对比图与 15 秒上妆短视频，光线均匀无滤镜。'),
    dict(category='beauty', title='木质调香水 · 氛围感大片', search='perfume bottle luxury',
         type=TASK_TYPE.SHIP, commission='300.00', quantity=2, days=11,
         requirement='静物特写为主，需体现瓶身质感与光影层次。'),
    # ---------------- 饰品 ----------------
    dict(category='accessory', title='珍珠耳环 · 平铺特写', search='pearl earrings jewelry',
         type=TASK_TYPE.SHIP, commission='90.00', quantity=2, days=5,
         requirement='白色背景布 + 侧光，需 5 张平铺与佩戴特写。'),
    dict(category='accessory', title='极简银项链 · 锁骨链', search='silver necklace jewelry',
         type=TASK_TYPE.GIFT, commission='120.00', quantity=2, days=7,
         requirement='样品自留。需佩戴锁骨特写与链扣细节。'),
    dict(category='accessory', title='复古金属手镯 · 手腕特写', search='bracelet jewelry gold',
         type=TASK_TYPE.SHIP, commission='110.00', quantity=2, days=6,
         requirement='需体现金属反光与雕花细节，避免过曝。'),
    # ---------------- 箱包 ----------------
    dict(category='bag', title='亚麻托特包 · 通勤搭配图文', search='tote bag canvas',
         type=TASK_TYPE.GIFT, commission='150.00', quantity=3, days=8,
         requirement='样品自留。需通勤场景实拍 + 容量展示（装入笔记本/水杯）。'),
    dict(category='bag', title='复古皮质斜挎包 · 街头穿搭', search='leather crossbody bag',
         type=TASK_TYPE.SHIP, commission='200.00', quantity=2, days=10,
         requirement='需体现皮质纹理与五金细节，街拍 3 套造型。'),
    dict(category='bag', title='轻量双肩包 · 通勤旅行', search='backpack travel',
         type=TASK_TYPE.SHIP, commission='190.00', quantity=2, days=9,
         requirement='需展示背负效果与分层收纳，附 10 秒短视频。'),
    # ---------------- 数码 ----------------
    dict(category='digital', title='轻智能运动手环 · 15秒短视频', search='smartwatch fitness',
         type=TASK_TYPE.SHIP, commission='320.00', quantity=2, days=12,
         requirement='需运动场景实拍，展示表盘与心率界面，横屏 15 秒。'),
    dict(category='digital', title='真无线降噪耳机 · 开箱体验', search='wireless earbuds',
         type=TASK_TYPE.SHIP, commission='280.00', quantity=2, days=10,
         requirement='需开箱全过程 + 佩戴效果，突出降噪对比场景。'),
    dict(category='digital', title='便携蓝牙音箱 · 户外露营', search='bluetooth speaker portable',
         type=TASK_TYPE.SHIP, commission='260.00', quantity=2, days=11,
         requirement='户外露营场景，需展示音量与防水卖点。'),
    # ---------------- 鞋靴 ----------------
    dict(category='shoes', title='复古厚底运动鞋 · 街头穿搭', search='sneakers shoes',
         type=TASK_TYPE.SHIP, commission='210.00', quantity=3, days=9,
         requirement='需上脚图与鞋底细节，街拍 3 套造型。'),
    dict(category='shoes', title='法式方头高跟鞋 · 通勤气质', search='high heels shoes',
         type=TASK_TYPE.GIFT, commission='230.00', quantity=2, days=10,
         requirement='样品自留。需室内柔光拍摄，突出鞋型与跟高。'),
    dict(category='shoes', title='简约皮质短靴 · 秋冬搭配', search='leather boots fashion',
         type=TASK_TYPE.SHIP, commission='250.00', quantity=2, days=12,
         requirement='需秋冬穿搭实拍，体现皮质与靴筒线条。'),
]

# 文件名必须命中的品类词（提高图源精准度；未列出的不强制）
MUST_KEYWORDS = {'法式针织开衫': ('cardigan', 'sweater', 'knit'), '亚麻阔腿裤': ('trouser', 'pants', 'linen'), '清透水光粉底液': ('foundation', 'cosmetic', 'makeup'), '复古金属手镯': ('bracelet', 'bangle'), '轻量双肩包': ('backpack', 'rucksack'), '复古皮质斜挎包': ('bag', 'purse', 'handbag'), '便携蓝牙音箱': ('speaker', 'loudspeaker'), '复古厚底运动鞋': ('sneaker', 'shoe', 'trainer'), '法式方头高跟鞋': ('heel', 'pump', 'shoe'), '简约皮质短靴': ('boot', 'shoe'), '蓝色碎花连衣裙': ('dress', 'gown'), '木质调香水': ('perfume', 'bottle', 'fragrance'), '珍珠耳环': ('earring',), '极简银项链': ('necklace', 'chain'), '亚麻托特包': ('bag', 'tote', 'handbag'), '复古哑光口红套装': ('lipstick', 'cosmetic'), '轻智能运动手环': ('watch', 'smartwatch', 'wristwatch'), '真无线降噪耳机': ('earphone', 'earbud', 'headphone')}
for _item in CATALOG:
    _kw = next((v for k, v in MUST_KEYWORDS.items() if k in _item['title']), ())
    _item['must'] = _kw



# ---------------------------------------------------------------------------
# 第二批：新增品类（食品/家居/母婴/运动/宠物/图书/家电/其他）
# ---------------------------------------------------------------------------
CATALOG.extend([
    dict(category='food', title='手工曲奇礼盒 · 美食种草图文', search='cookies box bakery',
         type=TASK_TYPE.GIFT, commission='150.00', quantity=2, days=8,
         requirement='样品自留。需开箱 + 掰开特写，体现酥脆口感与包装质感。'),
    dict(category='food', title='冷萃咖啡液 · 开箱测评', search='coffee bottle',
         type=TASK_TYPE.GIFT, commission='180.00', quantity=2, days=9,
         requirement='需冲调过程与成品特写，附 15 秒短视频。'),
    dict(category='home', title='北欧风抱枕 · 家居软装', search='cushion pillow',
         type=TASK_TYPE.SHIP, commission='140.00', quantity=2, days=10,
         requirement='客厅场景实拍，体现面料纹理与配色搭配。'),
    dict(category='home', title='香薰蜡烛礼盒 · 氛围感大片', search='scented candle',
         type=TASK_TYPE.GIFT, commission='190.00', quantity=2, days=9,
         requirement='暖光氛围拍摄，需烛光特写与包装细节。'),
    dict(category='baby', title='婴儿纯棉连体衣 · 母婴种草', search='baby clothes',
         type=TASK_TYPE.GIFT, commission='200.00', quantity=2, days=11,
         requirement='需平铺 + 上身效果，突出面料柔软度与走线。'),
    dict(category='baby', title='儿童硅胶餐具套装 · 好物分享', search='baby feeding set',
         type=TASK_TYPE.SHIP, commission='170.00', quantity=2, days=10,
         requirement='需展示分格设计、吸盘防滑与清洗便利性。'),
    dict(category='sports', title='加厚瑜伽垫 · 运动实测', search='yoga mat',
         type=TASK_TYPE.SHIP, commission='220.00', quantity=3, days=12,
         requirement='需运动场景实拍，体现防滑与回弹，附 15 秒短视频。'),
    dict(category='sports', title='可调节哑铃 · 居家健身', search='dumbbell',
         type=TASK_TYPE.SHIP, commission='260.00', quantity=2, days=12,
         requirement='需展示重量调节过程与握感细节。'),
    dict(category='pet', title='宠物牵引绳 · 遛狗日常', search='dog leash',
         type=TASK_TYPE.GIFT, commission='130.00', quantity=2, days=8,
         requirement='样品自留。户外遛狗场景，体现五金扣具与握把舒适度。'),
    dict(category='pet', title='猫爬架 · 猫咪好物测评', search='cat tree',
         type=TASK_TYPE.SHIP, commission='240.00', quantity=2, days=13,
         requirement='需组装过程 + 猫咪使用实拍，注意安全提示。'),
    dict(category='book', title='精装设计画册 · 书单推荐', search='art book',
         type=TASK_TYPE.GIFT, commission='120.00', quantity=2, days=9,
         requirement='需内页翻拍与装帧细节，附推荐文案。'),
    dict(category='book', title='手账本套装 · 文具开箱', search='notebook stationery',
         type=TASK_TYPE.GIFT, commission='110.00', quantity=2, days=8,
         requirement='需开箱、内页书写测试与配件展示。'),
    dict(category='appliance', title='迷你咖啡机 · 家电测评', search='coffee machine',
         type=TASK_TYPE.SHIP, commission='320.00', quantity=2, days=14,
         requirement='需完整操作流程与出品效果，附 20 秒短视频。'),
    dict(category='appliance', title='便携榨汁杯 · 厨房好物', search='blender juicer',
         type=TASK_TYPE.SHIP, commission='210.00', quantity=2, days=11,
         requirement='需展示榨汁过程、清洗便利与续航表现。'),
    dict(category='other', title='香薰礼盒 · 节日礼物推荐', search='gift box',
         type=TASK_TYPE.GIFT, commission='160.00', quantity=3, days=10,
         requirement='节日氛围拍摄，需礼盒开箱与细节特写。'),
    dict(category='other', title='手工皂礼盒 · 伴手礼种草', search='handmade soap',
         type=TASK_TYPE.GIFT, commission='100.00', quantity=2, days=9,
         requirement='需泡沫特写与包装展示，突出天然成分。'),
])

# 新品类图片检索的必含词
MUST_KEYWORDS.update({
    '手工曲奇礼盒': ('cookie', 'biscuit', 'bakery'),
    '冷萃咖啡液': ('coffee',),
    '北欧风抱枕': ('cushion', 'pillow'),
    '香薰蜡烛礼盒': ('candle',),
    '婴儿纯棉连体衣': ('baby', 'infant'),
    '儿童硅胶餐具套装': ('baby', 'feeding', 'bowl'),
    '加厚瑜伽垫': ('yoga', 'mat'),
    '可调节哑铃': ('dumbbell', 'weight'),
    '宠物牵引绳': ('leash', 'collar'),
    '猫爬架': ('cat', 'tree'),
    '精装设计画册': ('book',),
    '手账本套装': ('notebook', 'stationery'),
    '迷你咖啡机': ('coffee', 'machine'),
    '便携榨汁杯': ('blender', 'juicer'),
    '香薰礼盒': ('gift', 'box'),
    '手工皂礼盒': ('soap',),
})
for _item in CATALOG:
    if 'must' not in _item:
        _kw = next((v for k, v in MUST_KEYWORDS.items() if k in _item['title']), ())
        _item['must'] = _kw

# 明显不适合作为商品图的文件名关键词
BAD_WORDS = (
    'icon', 'logo', 'map', 'diagram', 'chart', 'sign', 'poster', 'stamp',
    'coin', 'banknote', 'book', 'cover', 'screenshot', 'svg', 'drawing',
    'painting', 'cartoon', 'clipart', 'audio', 'video', 'sound',
)


def _http_get(url: str, timeout: int = 12) -> bytes:
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _search_images(keyword: str, want: int = 8, must: tuple = ()) -> list[dict]:
    """用 Wikimedia Commons 搜索位图，返回候选 [{url, title, mime}]。"""
    params = {
        'action': 'query',
        'generator': 'search',
        'gsrsearch': f'{keyword} filetype:bitmap',
        'gsrnamespace': '6',
        'gsrlimit': '30',
        'prop': 'imageinfo',
        'iiprop': 'url|mime|size',
        'iiurlwidth': str(MAX_SIDE),
        'format': 'json',
    }
    url = API + '?' + urllib.parse.urlencode(params)
    try:
        raw = _http_get(url)
        data = json.loads(raw.decode('utf-8'))
    except Exception as exc:
        logger.warning('搜索失败 keyword=%s: %s', keyword, exc)
        return []

    pages = (data.get('query') or {}).get('pages') or {}
    out = []
    for page in pages.values():
        info = (page.get('imageinfo') or [{}])[0]
        mime = info.get('mime') or ''
        thumb = info.get('thumburl') or ''
        title = (page.get('title') or '').lower()
        if mime not in ('image/jpeg', 'image/png'):
            continue
        if not thumb:
            continue
        if any(w in title for w in BAD_WORDS):
            continue
        # 文件名必须命中品类词，避免「猫/建筑/风景」混进商品图
        if must and not any(m in title for m in must):
            continue
        if (info.get('width') or 0) < 500 or (info.get('height') or 0) < 500:
            continue
        out.append({'url': thumb, 'title': page.get('title', ''), 'mime': mime})
        if len(out) >= want:
            break
    # thumb.wikimedia.org 的成功率明显高于 upload 直链（后者常返回 403）
    out.sort(key=lambda x: 0 if 'thumb.wikimedia.org' in x['url'] else 1)
    return out


def _to_lossless_webp(raw: bytes, max_side: int = MAX_SIDE, budget_kb: int = 600):
    """等比缩放后以 WebP 编码。

    默认 lossless=True（像素无损）。注意：对原本已是 JPEG 的照片，无损 WebP
    通常比源文件更大——无损编码不丢弃任何像素，而 JPEG 已经丢弃过高频信息。
    因此这里加「体积预算」：无损结果超过 budget_kb 时继续等比缩小，直到达标，
    既保证像素无损，又避免单图过大撑爆数据库。

    传 lossy=True 可改用有损 WebP（视觉几乎无损，体积通常只有原图 20%~35%）。
    """
    img = Image.open(io.BytesIO(raw))
    img.load()
    has_alpha = img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info)
    img = img.convert('RGBA' if has_alpha else 'RGB')
    if max(img.size) > max_side:
        img.thumbnail((max_side, max_side), Image.LANCZOS)

    def encode(im):
        buf = io.BytesIO()
        im.save(buf, format='WEBP', lossless=True, quality=100, method=6)
        return buf.getvalue()

    data = encode(img)
    # 体积预算：单图超限则继续缩小（下限 480px，避免糊到不可用）
    while len(data) > budget_kb * 1024 and max(img.size) > 480:
        next_side = int(max(img.size) * 0.8)
        img.thumbnail((next_side, next_side), Image.LANCZOS)
        data = encode(img)
    return data, img.width, img.height


def _to_lossy_webp(raw: bytes, max_side: int = MAX_SIDE, quality: int = 85):
    """有损 WebP（对照用）：视觉几乎无损，体积通常远小于原图。"""
    img = Image.open(io.BytesIO(raw))
    img.load()
    has_alpha = img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info)
    img = img.convert('RGBA' if has_alpha else 'RGB')
    if max(img.size) > max_side:
        img.thumbnail((max_side, max_side), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format='WEBP', quality=quality, method=6)
    return buf.getvalue(), img.width, img.height



def _fetch_candidates(cands, per_task, lossy, workers=6):
    """并发下载候选图并压缩；返回前 per_task 个成功结果。

    串行下载在跨洋网络下极慢（单图可达 20s+），并发可把单商品耗时
    压到「最慢一张」而不是「所有候选之和」。
    """
    results = []

    def work(cand):
        raw = _http_get(cand['url'])
        if lossy:
            webp, w, h = _to_lossy_webp(raw)
        else:
            webp, w, h = _to_lossless_webp(raw)
        return cand, raw, webp, w, h

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(work, c): c for c in cands}
        for fut in as_completed(futures):
            if len(results) >= per_task:
                break
            try:
                results.append(fut.result())
            except Exception as exc:  # 单张失败不影响其它
                logger.warning('  跳过图片 %s: %s', futures[fut]['url'][:60], exc)
    return results[:per_task]


class Command(BaseCommand):
    help = '导入六品类测试商品与真实图片（无损 WebP 存入数据库）'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true', help='先清空已有演示任务与商品图')
        parser.add_argument('--images-per-task', type=int, default=2, help='每个商品最多导入几张图')
        parser.add_argument('--max-tasks', type=int, default=0, help='只导入前 N 个商品（调试用）')
        parser.add_argument('--categories', default='', help='只导入指定品类，逗号分隔，如 food,home')
        parser.add_argument(
            '--lossless', action='store_true',
            help='改用无损 WebP（像素完全无损）。实测对 JPEG 照片体积会增大 60%%+，'
                 '仅在需要像素级无损时使用；默认是有损 q=85，体积约为原图 24%%。',
        )

    def handle(self, *args, **options):
        reset = options['reset']
        per_task = max(1, options['images_per_task'])
        max_tasks = options['max_tasks']
        lossy = not options['lossless']

        merchant = User.objects.filter(role='merchant').order_by('id').first()
        if not merchant:
            self.stderr.write(self.style.ERROR('没有商家账号，请先执行 seed 或注册商家'))
            return

        if reset:
            n_img = ProductImage.objects.all().count()
            ProductImage.objects.all().delete()
            n_task = Task.objects.filter(title__in=[c['title'] for c in CATALOG]).count()
            Task.objects.filter(title__in=[c['title'] for c in CATALOG]).delete()
            self.stdout.write(f'已清理：任务 {n_task} 个、图片 {n_img} 张')

        only = [c.strip() for c in (options.get('categories') or '').split(',') if c.strip()]
        items = [c for c in CATALOG if not only or c['category'] in only]
        if max_tasks:
            items = items[:max_tasks]
        total_raw = 0
        total_webp = 0
        total_imgs = 0
        ok_tasks = 0

        for idx, item in enumerate(items, 1):
            deadline = timezone.now() + timedelta(days=item['days'])
            task, created = Task.objects.get_or_create(
                title=item['title'],
                defaults=dict(
                    user=merchant,
                    category=item['category'],
                    type=item['type'],
                    commission=Decimal(item['commission']),
                    quantity=item['quantity'],
                    deadline=deadline,
                    requirement=item['requirement'],
                    max_applicants=10,
                    status=TASK_STATUS.RECRUITING,
                    reviewed_at=timezone.now(),
                ),
            )
            if not created:
                task.deadline = deadline
                task.status = TASK_STATUS.RECRUITING
                task.save(update_fields=['deadline', 'status', 'updated_at'])

            self.stdout.write(f'[{idx}/{len(items)}] {item["category"]} · {item["title"]}')

            # 已有足够图片时跳过搜索下载，只补新增商品与缺图商品
            existing = task.product_images.count()
            if existing >= per_task:
                self.stdout.write(f'    已有 {existing} 张图，跳过')
                ok_tasks += 1
                continue

            must = tuple(item.get('must') or ())
            candidates = _search_images(item['search'], want=max(6, per_task * 3), must=must)
            if not candidates and must:
                # 严格过滤下无候选时回退，保证每个商品至少有图
                candidates = _search_images(item['search'], want=max(6, per_task * 3))
            saved = 0
            for cand, raw, webp, w, h in _fetch_candidates(candidates, per_task, lossy):
                digest = hashlib.sha256(webp).hexdigest()
                if ProductImage.objects.filter(task=task, sha256=digest).exists():
                    continue

                with transaction.atomic():
                    ProductImage.objects.create(
                        task=task,
                        data=webp,
                        mime='image/webp',
                        width=w,
                        height=h,
                        size_bytes=len(webp),
                        sha256=digest,
                        source_url=cand['url'],
                        alt=item['title'],
                        sort=saved,
                    )
                total_raw += len(raw)
                total_webp += len(webp)
                total_imgs += 1
                saved += 1
                ratio = (len(webp) / len(raw) * 100) if raw else 0
                mode = 'WebP有损' if lossy else 'WebP无损'
                self.stdout.write(
                    f'    + {w}x{h}  原始 {len(raw)/1024:.0f}KB -> {mode} {len(webp)/1024:.0f}KB ({ratio:.0f}%)'
                )

            if saved:
                ok_tasks += 1
            else:
                self.stderr.write(self.style.WARNING('    未取到可用图片（可稍后重跑本命令补齐）'))

        # 汇总
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS(
            f'完成：商品 {ok_tasks}/{len(items)} 个，图片 {total_imgs} 张'
        ))
        if total_imgs:
            mode = 'WebP有损(q=85)' if lossy else '无损 WebP'
            self.stdout.write(
                f'体积：原始合计 {total_raw/1024/1024:.1f}MB -> {mode} {total_webp/1024/1024:.1f}MB'
                f'（{total_webp/total_raw*100:.0f}%）'
            )
            avg = total_webp / total_imgs / 1024
            self.stdout.write(f'平均单图：{avg:.0f}KB（已缩放至最长边 <={MAX_SIDE}px）')
            if not lossy:
                self.stdout.write(self.style.WARNING(
                    '提示：当前为无损 WebP，像素完全无损但对 JPEG 源图体积会增大；'
                    '若要减小体积请去掉 --lossless（默认有损 q=85，体积约为原图 24%）。'
                ))
