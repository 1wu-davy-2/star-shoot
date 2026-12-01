"""图片处理：上传文件统一转 WebP 后二进制入库。

两套用途：
- ``to_webp``：日常照，等比缩放到最长边 <= 1200px，有损 q=85；
- ``to_square_webp``：头像，居中裁成正方形并输出固定 400x400，q=88。

所有函数返回 ``(data, width, height)``，失败时抛 ``ValueError``，
由调用方转成统一的校验错误响应。
"""

import io

from PIL import Image, ImageOps, UnidentifiedImageError

# 单张原图大小上限，避免超大文件拖垮内存
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


def _load(raw: bytes) -> Image.Image:
    if not raw:
        raise ValueError('文件内容为空')
    if len(raw) > MAX_UPLOAD_BYTES:
        raise ValueError('图片不能超过 10MB')
    try:
        img = Image.open(io.BytesIO(raw))
        img.load()
    except (UnidentifiedImageError, OSError):
        raise ValueError('不是有效的图片文件')
    # 手机照片常带 EXIF 方向，先摆正再裁切/缩放
    return ImageOps.exif_transpose(img)


def to_webp(raw: bytes, max_side: int = 1200, quality: int = 85):
    """等比缩放后编码为有损 WebP，返回 (bytes, width, height)。"""
    img = _load(raw)
    if img.mode not in ('RGB', 'RGBA'):
        img = img.convert('RGB')
    if max(img.size) > max_side:
        img.thumbnail((max_side, max_side), Image.LANCZOS)
        # thumbnail 可能留下 P/RGBA 之外的 mode，统一再规整一次
        if img.mode not in ('RGB', 'RGBA'):
            img = img.convert('RGB')
    buf = io.BytesIO()
    img.save(buf, format='WEBP', quality=quality, method=6)
    return buf.getvalue(), img.width, img.height


def to_square_webp(raw: bytes, size: int = 400, quality: int = 88):
    """居中裁成正方形并缩放到 size x size，返回 (bytes, width, height)。"""
    img = _load(raw).convert('RGB')
    side = min(img.size)
    left = (img.width - side) // 2
    top = (img.height - side) // 2
    img = img.crop((left, top, left + side, top + side))
    img = img.resize((size, size), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format='WEBP', quality=quality, method=6)
    return buf.getvalue(), img.width, img.height
