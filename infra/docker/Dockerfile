FROM python:3.10-slim@sha256:f2f844ecf32f9290eb5a0bf911aa69e965e14050315203488fecd99f040c094a

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app
ENV WORKERS=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY backend/ backend/
COPY infra/docker/entrypoint-api.sh /entrypoint-api.sh

RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --home /app --shell /usr/sbin/nologin app \
    && chmod +x /entrypoint-api.sh \
    && chown -R app:app /app

USER 10001:10001

EXPOSE 8000

# uvicorn backend.app.main:app --workers $WORKERS (see entrypoint-api.sh)
ENTRYPOINT ["/entrypoint-api.sh"]
