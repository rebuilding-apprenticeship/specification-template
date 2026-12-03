"""HTTP routes. `App.handle()` is the whole API as a function, so tests don't need a socket;
`serve()` puts the same function behind a real HTTP server."""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

from tally import accounts, ledger, refunds, transfers
from tally.auth import DEV_TOKENS, Principal, authenticate, require_owner_or_admin
from tally.clock import SystemClock
from tally.errors import TallyError
from tally.log import RequestLog
from tally.rates import StubRates
from tally.store import Store


@dataclass
class Response:
    status: int
    body: dict | list
    headers: dict[str, str] = field(default_factory=dict)


Handler = "callable(app, principal, params, query, body, headers) -> Response"

# (method, path pattern, handler name). Public API: clients depend on every route here.
ROUTES: list[tuple[str, str, str]] = [
    ("GET", r"/healthz", "healthz"),
    ("POST", r"/accounts", "create_account"),
    ("GET", r"/accounts", "list_accounts"),
    ("GET", r"/accounts/(?P<account_id>[\w-]+)", "get_account"),
    ("GET", r"/accounts/(?P<account_id>[\w-]+)/balance", "balance"),
    ("GET", r"/accounts/(?P<account_id>[\w-]+)/transactions", "transactions"),
    ("POST", r"/transfers", "create_transfer"),
    ("POST", r"/refunds", "create_refund"),
]


class App:
    def __init__(self, store: Store | None = None, clock=None, tokens: dict | None = None, log: RequestLog | None = None, rates=None):
        self.store = store or Store()
        self.clock = clock or SystemClock()
        self.tokens = tokens if tokens is not None else dict(DEV_TOKENS)
        self.log = log or RequestLog()
        self.rates = rates or StubRates(clock=self.clock)

    # --- the API as a function --------------------------------------------------------------
    def handle(self, method: str, target: str, headers: dict[str, str] | None = None, body: object = None) -> Response:
        headers = headers or {}
        started = time.perf_counter()
        url = urlsplit(target)
        query = dict(parse_qsl(url.query))
        principal: Principal | None = None
        try:
            for m, pattern, name in ROUTES:
                match = re.fullmatch(pattern, url.path)
                if match and m == method:
                    if name != "healthz":
                        principal = authenticate(headers, self.tokens)
                    if body is not None and not isinstance(body, dict):
                        raise TallyError(400, "invalid_json", "the body must be a JSON object")
                    response = getattr(self, "_" + name)(principal, match.groupdict(), query, body or {}, headers)
                    break
            else:
                raise TallyError(404, "not_found", f"no route for {method} {url.path}")
        except TallyError as e:
            response = Response(e.status, e.body())
        self.log.write(method=method, path=url.path, status=response.status, owner=principal.owner if principal else None,
                       ms=round((time.perf_counter() - started) * 1000, 2))
        return response

    # --- routes -------------------------------------------------------------------------------
    def _healthz(self, p, params, query, body, headers):
        return Response(200, {"ok": True})

    def _create_account(self, p, params, query, body, headers):
        return Response(201, accounts.account_json(accounts.create_account(self.store, p, body, self.clock.now())))

    def _list_accounts(self, p, params, query, body, headers):
        return Response(200, {"accounts": [accounts.account_json(a) for a in accounts.list_accounts(self.store, p)]})

    def _get_account(self, p, params, query, body, headers):
        return Response(200, accounts.account_json(accounts.get_account(self.store, p, params["account_id"])))

    def _balance(self, p, params, query, body, headers):
        acc = accounts.get_account(self.store, p, params["account_id"])
        return Response(200, ledger.balance_json(self.store, acc.id, acc.currency, self.clock.now()))

    def _transactions(self, p, params, query, body, headers):
        acc = accounts.get_account(self.store, p, params["account_id"])
        return Response(200, ledger.transactions(self.store, acc.id, query, self.clock.now()))

    def _create_transfer(self, p, params, query, body, headers):
        key = next((v for k, v in headers.items() if k.lower() == "idempotency-key"), None)
        status, out = transfers.create_transfer(self.store, p, body, self.clock.now(), key)
        replayed = out.pop("replayed", False)
        return Response(status, out, {"Idempotent-Replayed": "true"} if replayed else {})

    def _create_refund(self, p, params, query, body, headers):
        return Response(201, refunds.create_refund(self.store, p, body, self.clock.now()))


def build_app(**kwargs) -> App:
    return App(**kwargs)


def serve(app: App, host: str = "127.0.0.1", port: int = 8080) -> None:
    class H(BaseHTTPRequestHandler):
        def _go(self, method):
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            try:
                body = json.loads(raw) if raw else None
            except json.JSONDecodeError:
                body = "invalid"
            r = app.handle(method, self.path, dict(self.headers.items()), body)
            data = json.dumps(r.body).encode()
            self.send_response(r.status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            for k, v in r.headers.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self._go("GET")

        def do_POST(self):
            self._go("POST")

        def do_PUT(self):
            self._go("PUT")

        def do_DELETE(self):
            self._go("DELETE")

        def log_message(self, *args):
            pass

    ThreadingHTTPServer((host, port), H).serve_forever()
