# 星拍前端 · 多阶段构建
# 与根目录 docker-compose.yml 约定一致：build arg VITE_API_BASE_URL 默认 /api/v1，镜像监听 80。
# ---------------------------------------------------------------------------
# 阶段一：Node 构建 Vite 产物
FROM node:20-alpine AS builder

WORKDIR /app

ARG VITE_API_BASE_URL=/api/v1
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}

# 先复制清单以利用 Docker 缓存；有 lock 文件则走 npm ci，否则 npm install
COPY package*.json ./
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi

COPY . .
RUN npm run build

# ---------------------------------------------------------------------------
# 阶段二：Nginx 托管静态产物并反代后端
FROM nginx:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
