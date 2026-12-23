FROM node:22-alpine AS web
WORKDIR /w
COPY frontend/ .
RUN npm install && npm run build
FROM python:3.12-slim AS app
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends iputils-ping
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn "psycopg[binary]"
COPY backend/ .
RUN DEBUG=1 python manage.py collectstatic --noinput
FROM nginx:alpine AS proxy
COPY --from=web /w/dist /usr/share/nginx/html
COPY --from=app /app/static_files /usr/share/nginx/html/static
COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf
