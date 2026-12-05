"""HTTP API for the lab queue. Responses are UTF-8 plain text."""
import json
import os
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import perf_counter
from urllib.parse import urlsplit

from app.queue import join, take


class QueueServer(ThreadingHTTPServer):
    request_queue_size = 512


def serve(host: str, port: int, data_dir: str) -> None:
    store = os.environ.get("QUEUE_BACKEND", "file")
    metrics = None
    if store == "redis":
        from app.redis_backend import RedisQueue
        from app.telemetry import Metrics

        backend = RedisQueue(os.environ["REDIS_URL"])
        metrics = Metrics(backend)
        enqueue = backend.join
        dequeue = backend.take
    elif store == "file":
        directory = Path(data_dir)
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / "queue.txt"
        enqueue = partial(join, path)
        dequeue = partial(take, path)
    else:
        raise ValueError(f"Unknown QUEUE_BACKEND: {store}")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.respond()

        def do_POST(self):
            self.respond()

        def respond(self):
            started = perf_counter()
            route = urlsplit(self.path).path
            content_type = "text/plain; charset=utf-8"
            if route == "/metrics" and self.command == "GET" and metrics:
                status, payload, content_type = metrics.exposition()
            else:
                status, body = self.dispatch(route)
                payload = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            try:
                self.wfile.write(payload)
            finally:
                if metrics:
                    metrics.observe(self.command, route, status, perf_counter() - started)

        def dispatch(self, route):
            if (self.command, route) == ("GET", "/health"):
                return 200, "ok"
            if (self.command, route) == ("POST", "/join"):
                try:
                    size = int(self.headers.get("Content-Length", "0"))
                    if not 0 < size <= 65536:
                        raise ValueError("invalid body length")
                    data = json.loads(self.rfile.read(size))
                    if not isinstance(data, dict):
                        raise TypeError("invalid body")
                    return 200, str(enqueue(data.get("name")))
                except (ValueError, TypeError):
                    return 400, "invalid name"
                except ConnectionError:
                    return 503, "database unavailable"
            if (self.command, route) == ("POST", "/next"):
                try:
                    return 200, dequeue()
                except LookupError:
                    return 404, "empty"
                except ConnectionError:
                    return 503, "database unavailable"
            return 404, "not found"

    with QueueServer((host, port), Handler) as server:
        server.serve_forever()


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    data_dir = os.environ.get("DATA_DIR", "/data")
    serve("0.0.0.0", port, data_dir)


if __name__ == "__main__":
    main()
