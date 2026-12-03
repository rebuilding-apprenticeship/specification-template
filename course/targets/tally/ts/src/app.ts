/** HTTP routes. `App.handle()` is the whole API as a function, so tests don't need a socket;
 * `serve()` puts the same function behind a real HTTP server. */

import http from "node:http";
import * as accounts from "./accounts.ts";
import * as ledger from "./ledger.ts";
import * as refunds from "./refunds.ts";
import * as transfers from "./transfers.ts";
import { DEV_TOKENS, Principal, authenticate, headerValue } from "./auth.ts";
import type { TokenTable } from "./auth.ts";
import { SystemClock } from "./clock.ts";
import type { Clock } from "./clock.ts";
import { TallyError } from "./errors.ts";
import { RequestLog, dumps } from "./log.ts";
import { StubRates } from "./rates.ts";
import { Store } from "./store.ts";

export type Body = Record<string, unknown>;
export type Headers = Record<string, string>;

export class Response {
  status: number;
  body: Body | unknown[];
  headers: Headers;

  constructor(status: number, body: Body | unknown[], headers: Headers = {}) {
    this.status = status;
    this.body = body;
    this.headers = headers;
  }
}

// (app, principal, params, query, body, headers) -> Response
export type Handler = (p: Principal, params: Record<string, string>, query: Record<string, string>, body: Body,
                       headers: Headers) => Response;

// [method, path pattern, handler name]. Public API: clients depend on every route here.
// Each handler is the App method named "_" + name.
export const ROUTES: [string, string, string][] = [
  ["GET", String.raw`/healthz`, "healthz"],
  ["POST", String.raw`/accounts`, "createAccount"],
  ["GET", String.raw`/accounts`, "listAccounts"],
  ["GET", String.raw`/accounts/(?<account_id>[\w-]+)`, "getAccount"],
  ["GET", String.raw`/accounts/(?<account_id>[\w-]+)/balance`, "balance"],
  ["GET", String.raw`/accounts/(?<account_id>[\w-]+)/transactions`, "transactions"],
  ["POST", String.raw`/transfers`, "createTransfer"],
  ["POST", String.raw`/refunds`, "createRefund"],
];

/** re.fullmatch: the whole path must match. `\w` is widened to Unicode letters and digits, as in Python. */
function fullmatch(pattern: string, path: string): RegExpExecArray | null {
  const source = pattern.replaceAll(String.raw`\w`, String.raw`\p{L}\p{N}_`);
  return new RegExp(`^(?:${source})$`, "u").exec(path);
}

/** urlsplit + dict(parse_qsl): the path, and the query's non-blank values (the last one wins). */
function splitTarget(target: string): [string, Record<string, string>] {
  const noFragment = target.split("#", 1)[0];
  const q = noFragment.indexOf("?");
  const path = q < 0 ? noFragment : noFragment.slice(0, q);
  const query: Record<string, string> = {};
  if (q >= 0) {
    for (const [k, v] of new URLSearchParams(noFragment.slice(q + 1))) {
      if (v !== "") query[k] = v;
    }
  }
  return [path, query];
}

export interface AppOptions {
  store?: Store;
  clock?: Clock;
  tokens?: TokenTable;
  log?: RequestLog;
  rates?: StubRates;
}

export class App {
  store: Store;
  clock: Clock;
  tokens: TokenTable;
  log: RequestLog;
  rates: StubRates;

  constructor({ store, clock, tokens, log, rates }: AppOptions = {}) {
    this.store = store ?? new Store();
    this.clock = clock ?? new SystemClock();
    this.tokens = tokens !== undefined ? tokens : { ...DEV_TOKENS };
    this.log = log ?? new RequestLog();
    this.rates = rates ?? new StubRates({ clock: this.clock });
  }

  // --- the API as a function --------------------------------------------------------------
  handle(method: string, target: string, headers: Headers | null = null, body: unknown = null): Response {
    const h = headers ?? {};
    const started = performance.now();
    const [path, query] = splitTarget(target);
    let principal: Principal | null = null;
    let response: Response | null = null;
    try {
      for (const [m, pattern, name] of ROUTES) {
        const match = fullmatch(pattern, path);
        if (match && m === method) {
          if (name !== "healthz") {
            principal = authenticate(h, this.tokens);
          }
          if (body !== null && body !== undefined && (typeof body !== "object" || Array.isArray(body))) {
            throw new TallyError(400, "invalid_json", "the body must be a JSON object");
          }
          const handler = (this as unknown as Record<string, Handler>)["_" + name];
          response = handler.call(this, principal!, { ...match.groups }, query, (body as Body | null) ?? {}, h);
          break;
        }
      }
      if (response === null) {
        throw new TallyError(404, "not_found", `no route for ${method} ${path}`);
      }
    } catch (e) {
      if (!(e instanceof TallyError)) throw e;
      response = new Response(e.status, e.body());
    }
    this.log.write({ method, path, status: response.status, owner: principal ? principal.owner : null,
                     ms: Math.round((performance.now() - started) * 100) / 100 });
    return response;
  }

  // --- routes -------------------------------------------------------------------------------
  _healthz(p: Principal, params: Record<string, string>, query: Record<string, string>, body: Body, headers: Headers): Response {
    return new Response(200, { ok: true });
  }

  _createAccount(p: Principal, params: Record<string, string>, query: Record<string, string>, body: Body, headers: Headers): Response {
    return new Response(201, accounts.accountJson(accounts.createAccount(this.store, p, body, this.clock.now())));
  }

  _listAccounts(p: Principal, params: Record<string, string>, query: Record<string, string>, body: Body, headers: Headers): Response {
    return new Response(200, { accounts: accounts.listAccounts(this.store, p).map(accounts.accountJson) });
  }

  _getAccount(p: Principal, params: Record<string, string>, query: Record<string, string>, body: Body, headers: Headers): Response {
    return new Response(200, accounts.accountJson(accounts.getAccount(this.store, p, params.account_id)));
  }

  _balance(p: Principal, params: Record<string, string>, query: Record<string, string>, body: Body, headers: Headers): Response {
    const acc = accounts.getAccount(this.store, p, params.account_id);
    return new Response(200, ledger.balanceJson(this.store, acc.id, acc.currency, this.clock.now()));
  }

  _transactions(p: Principal, params: Record<string, string>, query: Record<string, string>, body: Body, headers: Headers): Response {
    const acc = accounts.getAccount(this.store, p, params.account_id);
    return new Response(200, ledger.transactions(this.store, acc.id, query, this.clock.now()));
  }

  _createTransfer(p: Principal, params: Record<string, string>, query: Record<string, string>, body: Body, headers: Headers): Response {
    const key = headerValue(headers, "idempotency-key") ?? null;
    const [status, out] = transfers.createTransfer(this.store, p, body, this.clock.now(), key);
    const replayed = out.replayed ?? false;
    delete out.replayed;
    return new Response(status, out, replayed ? { "Idempotent-Replayed": "true" } : {});
  }

  _createRefund(p: Principal, params: Record<string, string>, query: Record<string, string>, body: Body, headers: Headers): Response {
    return new Response(201, refunds.createRefund(this.store, p, body, this.clock.now()));
  }
}

export function buildApp(options: AppOptions = {}): App {
  return new App(options);
}

const METHODS = new Set(["GET", "POST", "PUT", "DELETE"]);

/** Serves the app over HTTP. Returns the listening server (Python's serve() blocks instead). */
export function serve(app: App, host = "127.0.0.1", port = 8080): http.Server {
  const server = http.createServer((req, res) => {
    const method = req.method ?? "GET";
    if (!METHODS.has(method)) {
      // what Python's BaseHTTPRequestHandler does for a method it has no do_X for
      res.writeHead(501, { "Content-Type": "text/plain" });
      res.end(`Unsupported method ('${method}')`);
      return;
    }
    const chunks: Buffer[] = [];
    req.on("data", (c: Buffer) => chunks.push(c));
    req.on("end", () => {
      try {
        const lengthHeader = (req.headers["content-length"] ?? "").trim();
        if (lengthHeader !== "" && !/^[+-]?\d+$/.test(lengthHeader)) throw new Error("bad Content-Length");
        const length = Number(lengthHeader || 0);
        const raw = length ? Buffer.concat(chunks).subarray(0, length) : Buffer.alloc(0);
        let body: unknown = null;
        if (raw.length) {
          try {
            body = JSON.parse(raw.toString("utf8"));
          } catch {
            body = "invalid";
          }
        }
        const headers: Headers = {};
        for (const [k, v] of Object.entries(req.headers)) {
          if (v !== undefined) headers[k] = Array.isArray(v) ? v[v.length - 1] : v;
        }
        const r = app.handle(method, req.url ?? "/", headers, body);
        const data = Buffer.from(dumps(r.body));
        res.writeHead(r.status, { "Content-Type": "application/json", "Content-Length": String(data.length), ...r.headers });
        res.end(data);
      } catch (e) {
        // an unexpected error: like Python's server, log it and drop the connection without a response
        console.error(e);
        res.destroy();
      }
    });
  });
  server.listen(port, host);
  return server;
}
