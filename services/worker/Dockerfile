FROM python:3.12-slim AS builder
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends gcc && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12-slim
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends libpq5 curl && rm -rf /var/lib/apt/lists/*
COPY --from=builder /install /usr/local

RUN useradd -m -u 1000 appuser
USER appuser

COPY --chown=appuser:appuser data/ /app/data/
COPY --chown=appuser:appuser libs/ /app/libs/
COPY --chown=appuser:appuser services/ /app/services/

ENV PYTHONPATH=/app:/app/services/worker:/app/services/resume-service:/app/services/interview-service
ENV PYTHONUNBUFFERED=1

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import celery; print('worker active')" || exit 1

CMD ["celery", "-A", "services.worker.tasks", "worker", "--loglevel=info", "--concurrency=2"]
