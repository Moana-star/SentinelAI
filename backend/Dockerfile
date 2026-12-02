# Build from the repository root:
# docker build -f backend/Dockerfile -t sentinelai-api .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY backend/requirements.txt /app/backend/requirements.txt
RUN python -m pip install --upgrade pip \
    && python -m pip install -r /app/backend/requirements.txt

COPY ml/pyproject.toml /app/ml/pyproject.toml
COPY ml/src /app/ml/src
WORKDIR /app/ml
RUN python -m pip install -e ".[explain]"

COPY backend /app/backend
WORKDIR /app/backend

EXPOSE 8000

# Use this image for two separate services:
# Web:    gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers ${WEB_CONCURRENCY:-2} --timeout 120
# Worker: python manage.py process_detection_runs --watch --poll-interval 5
CMD ["sh", "-c", "gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers ${WEB_CONCURRENCY:-2} --timeout 120"]
