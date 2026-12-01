# 星拍 StarPick Django 后端镜像
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app

EXPOSE 8000

# 先收集静态文件再启动 Gunicorn；日志由 gunicorn.conf.py 输出到 stdout。
CMD ["sh", "-c", "python manage.py collectstatic --noinput && gunicorn config.wsgi:application -c gunicorn.conf.py"]
