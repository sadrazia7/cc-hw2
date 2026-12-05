"""Per-replica HTTP metrics and a shared queue depth measurement."""
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

BUCKETS = (0.001, 0.003, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2, 5)
ROUTES = {"/health", "/join", "/next", "/metrics"}


class Metrics:
    def __init__(self, backend):
        self.backend = backend
        self.registry = CollectorRegistry()
        self.requests = Counter(
            "http_requests_total", "HTTP responses", ["method", "route", "status"],
            registry=self.registry,
        )
        self.errors = Counter(
            "http_errors_total", "HTTP error responses", ["route", "status"],
            registry=self.registry,
        )
        self.duration = Histogram(
            "http_request_duration_seconds", "HTTP response time", ["method", "route"],
            buckets=BUCKETS, registry=self.registry,
        )
        self.db_duration = Histogram(
            "queue_db_operation_duration_seconds", "Redis round-trip time", ["operation"],
            buckets=BUCKETS, registry=self.registry,
        )
        self.depth = Gauge("queue_depth", "Shared Redis list length", registry=self.registry)
        self.depth.set_function(self.read_depth)
        backend.observe = self.db_duration.labels

    def read_depth(self):
        try:
            return self.backend.length()
        except ConnectionError:
            return float("nan")

    def observe(self, method, route, status, elapsed):
        route = route if route in ROUTES else "unknown"
        self.requests.labels(method, route, status).inc()
        self.duration.labels(method, route).observe(elapsed)
        if status >= 400:
            self.errors.labels(route, status).inc()

    def exposition(self):
        return 200, generate_latest(self.registry), CONTENT_TYPE_LATEST
