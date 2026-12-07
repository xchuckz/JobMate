FROM python:3.12-slim AS builder
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends gcc && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12-slim
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b libfontconfig1 fonts-liberation \
    && rm -rf /var/lib/apt/lists/*
COPY --from=builder /install /usr/local

RUN useradd -m -u 1000 appuser
USER appuser

COPY --chown=appuser:appuser data/ /app/data/
COPY --chown=appuser:appuser libs/ /app/libs/
COPY --chown=appuser:appuser services/resume-service/ /app/services/resume-service/

ENV PYTHONPATH=/app:/app/services/resume-service
ENV PYTHONUNBUFFERED=1

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8001/healthz || exit 1

EXPOSE 8001
CMD ["uvicorn", "services.resume-service.main:app", "--host", "0.0.0.0", "--port", "8001"]
