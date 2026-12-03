"""A stub of the third-party push-notification provider.

    uv run --project course/checks python SPC-07/tools/push_stub.py --port 9100 [--latency-ms 800] [--p99-ms 4000] [--fail-rate 0.02] [--rate-limit 50]

POST /v1/push {"device": "...", "title": "...", "body": "..."} -> 202 {"id": "..."} after a delay drawn
from the latency settings (median --latency-ms, a tail up to --p99-ms), or 503 with probability
--fail-rate, or 429 above --rate-limit requests per second. The provider gives no delivery receipt:
202 means accepted, not delivered. GET /stats shows counts.
"""

from __future__ import annotations

import argparse
import json
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=9100)
    p.add_argument("--latency-ms", type=float, default=800)
    p.add_argument("--p99-ms", type=float, default=4000)
    p.add_argument("--fail-rate", type=float, default=0.02)
    p.add_argument("--rate-limit", type=int, default=50)
    p.add_argument("--seed", type=int, default=1)
    a = p.parse_args()
    rng = random.Random(a.seed)
    lock = threading.Lock()
    stats = {"accepted": 0, "failed": 0, "limited": 0}
    window = {"second": 0, "count": 0}

    class H(BaseHTTPRequestHandler):
        def _send(self, status, body):
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self._send(200, stats) if self.path == "/stats" else self._send(404, {"error": "not found"})

        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if self.path != "/v1/push":
                return self._send(404, {"error": "not found"})
            with lock:
                now = int(time.time())
                if window["second"] != now:
                    window.update(second=now, count=0)
                window["count"] += 1
                limited = window["count"] > a.rate_limit
                r, tail = rng.random(), rng.random()
            if limited:
                stats["limited"] += 1
                return self._send(429, {"error": "rate limited"})
            delay = a.latency_ms * (0.5 + tail) if r > 0.01 else a.p99_ms
            time.sleep(delay / 1000)
            if rng.random() < a.fail_rate:
                stats["failed"] += 1
                return self._send(503, {"error": "provider unavailable"})
            stats["accepted"] += 1
            self._send(202, {"id": f"push_{stats['accepted']:06d}"})

        def log_message(self, *args):
            pass

    print(f"push_stub on http://127.0.0.1:{a.port}/v1/push", flush=True)
    ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()


if __name__ == "__main__":
    main()
