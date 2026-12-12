FROM node:24-alpine AS frontend-build
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --ignore-scripts
COPY frontend/ ./
RUN npm run build

FROM ghcr.io/astral-sh/uv:0.11.3 AS uv

FROM python:3.12-slim AS runtime
COPY --from=uv /uv /uvx /bin/
WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH=/app/backend

COPY pyproject.toml uv.lock ./
COPY vendor/ ./vendor/
RUN uv sync --locked --no-dev --no-install-project

COPY alembic.ini ./
COPY backend/ ./backend/
COPY frontend/ ./frontend/
COPY --from=frontend-build /build/frontend/dist ./frontend/dist

EXPOSE 8001
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8001} --workers 1 --proxy-headers --forwarded-allow-ips=${TRUSTED_PROXY_IPS:?TRUSTED_PROXY_IPS is required}"]
