from fastapi import APIRouter, Response, status
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST, Counter, Histogram

router = APIRouter(tags=["Operations & Health"])

# Prometheus metrics
HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total", "Total HTTP Requests", ["method", "endpoint", "status"]
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds", "HTTP Request Latency", ["endpoint"]
)

@router.get("/healthz", status_code=status.HTTP_200_OK)
def liveness():
    """Kubernetes liveness probe."""
    return {"status": "ok", "check": "liveness"}

@router.get("/readyz", status_code=status.HTTP_200_OK)
def readiness():
    """Kubernetes readiness probe."""
    return {"status": "ready", "check": "readiness"}

@router.get("/metrics")
def prometheus_metrics():
    """Prometheus metrics endpoint."""
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
