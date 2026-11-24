# syntax=docker/dockerfile:1
# CI builds the same complete frontend/backend image used by Render.
# Keep the image build in sync with every production UI change.
FROM node:20-alpine AS frontend-build
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
ENV VITE_API_BASE_URL=/api
RUN npm run build

FROM python:3.12-slim AS backend
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PORT=8000 DJANGO_DEBUG=False
WORKDIR /app/backend
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt ./requirements.txt
RUN pip install --upgrade pip && pip install -r requirements.txt
COPY backend/ ./
COPY --from=frontend-build /app/frontend/dist/ ./frontend_dist/
RUN mkdir -p /app/backend/media /app/backend/staticfiles && useradd --system --create-home app && chown -R app:app /app/backend
USER app
EXPOSE 8000
CMD ["sh", "-c", "if [ -n \"$PROSPIRA_BOOTSTRAP_ADMIN_USERNAME\" ] || [ -n \"$PROSPIRA_BOOTSTRAP_ADMIN_EMAIL\" ] || [ -n \"$PROSPIRA_BOOTSTRAP_ADMIN_PASSWORD\" ]; then python manage.py bootstrap_admin || exit 1; unset PROSPIRA_BOOTSTRAP_ADMIN_USERNAME PROSPIRA_BOOTSTRAP_ADMIN_EMAIL PROSPIRA_BOOTSTRAP_ADMIN_PASSWORD; fi; exec gunicorn --bind 0.0.0.0:${PORT:-8000} --workers 1 --threads 4 --timeout 60 --graceful-timeout 30 --access-logfile - --error-logfile - --max-requests 1000 --max-requests-jitter 100 config.wsgi:application"]
