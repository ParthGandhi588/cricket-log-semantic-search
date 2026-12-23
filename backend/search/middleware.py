import json
import logging
import threading
import time
import uuid
from collections import defaultdict
from datetime import datetime, timezone

logger = logging.getLogger("telemetry")

_metrics_lock = threading.Lock()
_metrics = {
    "total_requests": 0,
    "requests_by_path": defaultdict(int),
    "errors_by_path": defaultdict(int),
    "total_latency_ms_by_path": defaultdict(float),
}


def get_metrics_snapshot() -> dict:
    """Return a thread-safe snapshot of API request and latency metrics."""
    with _metrics_lock:
        endpoints = {}
        for path, count in _metrics["requests_by_path"].items():
            total_ms = _metrics["total_latency_ms_by_path"][path]
            endpoints[path] = {
                "requests": count,
                "errors": _metrics["errors_by_path"][path],
                "avg_latency_ms": round(total_ms / count, 2) if count else 0.0,
            }
        return {
            "total_requests": _metrics["total_requests"],
            "endpoints": endpoints,
        }


class TelemetryMiddleware:
    """Logs structured JSON telemetry and records latency metrics per request."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        request.request_id = request_id
        start = time.perf_counter()

        response = self.get_response(request)

        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        response["X-Request-ID"] = request_id
        response["X-Latency-Ms"] = str(latency_ms)

        with _metrics_lock:
            _metrics["total_requests"] += 1
            _metrics["requests_by_path"][request.path] += 1
            _metrics["total_latency_ms_by_path"][request.path] += latency_ms
            if response.status_code >= 400:
                _metrics["errors_by_path"][request.path] += 1

        logger.info(
            json.dumps(
                {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.path,
                    "status_code": response.status_code,
                    "latency_ms": latency_ms,
                }
            )
        )
        return response
