# Stage 1: Build dependencies
FROM python:3.12-slim AS builder
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends gcc libpq-dev && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Stage 2: Runtime image
FROM python:3.12-slim
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 curl libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b libfontconfig1 fonts-liberation \
    && rm -rf /var/lib/apt/lists/*
COPY --from=builder /install /usr/local

# Run as non-root user (Section 8 Security)
RUN useradd -m -u 1000 appuser
USER appuser

COPY --chown=appuser:appuser data/ /app/data/
COPY --chown=appuser:appuser libs/ /app/libs/
COPY --chown=appuser:appuser services/api/ /app/services/api/
COPY --chown=appuser:appuser services/resume-service/ /app/services/resume-service/
COPY --chown=appuser:appuser services/interview-service/ /app/services/interview-service/

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/healthz || exit 1

EXPOSE 8000
CMD ["uvicorn", "services.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
