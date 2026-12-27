"""Counts and times every request, in the form Prometheus reads."""

from time import perf_counter

from fastapi import FastAPI, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

REQUESTS = Counter("http_requests_total", "Requests answered", ["method", "path", "status"])
DURATION = Histogram(
    "http_request_duration_seconds",
    "Time taken to answer",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5),
)
INFO = Gauge("app_info", "The running version", ["version"])

# Kubernetes and Prometheus call these all the time, which would hide real traffic.
IGNORED = {"/healthz", "/metrics"}
METHODS = {"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"}


class MetricsMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"] in IGNORED:
            await self.app(scope, receive, send)
            return

        # An app that fails before it answers sends a 500.
        status = 500

        async def record_status(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        start = perf_counter()
        try:
            await self.app(scope, receive, record_status)
        except Exception:
            status = 500
            raise
        finally:
            # Use the route's pattern, not the address. Otherwise random addresses
            # would each create a new series and flood Prometheus.
            path = getattr(scope.get("route"), "path", "unmatched")
            method = scope["method"] if scope["method"] in METHODS else "OTHER"
            REQUESTS.labels(method, path, str(status)).inc()
            DURATION.labels(method, path).observe(perf_counter() - start)


def add_metrics(app: FastAPI, version: str) -> None:
    INFO.clear()
    INFO.labels(version).set(1)
    app.add_middleware(MetricsMiddleware)

    @app.get("/metrics", include_in_schema=False)
    def metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
