"""A simulated load balancer: a TCP proxy that behaves like the one in front of dispatch.

    uv run --project course/checks python SPC-07/tools/lb_sim.py --listen 9000 --upstream 127.0.0.1:8000 [--idle-timeout 60] [--max-conn 200]

- closes a connection when no bytes have moved in either direction for --idle-timeout seconds
  (production: 60 s), which is what happens to a quiet SSE stream or WebSocket;
- refuses connections beyond --max-conn (production: 10,000 per node; 200 here, scaled down);
- logs one line per connection: opened, closed by client / upstream / idle timeout, bytes each way.
"""

from __future__ import annotations

import argparse
import asyncio
import time


async def pipe(reader, writer, state, key):
    try:
        while data := await reader.read(65536):
            state["last"] = time.monotonic()
            state[key] += len(data)
            writer.write(data)
            await writer.drain()
    except (ConnectionError, asyncio.CancelledError):
        pass
    finally:
        state.setdefault("closed_by", key)


async def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--listen", type=int, required=True)
    p.add_argument("--upstream", required=True)
    p.add_argument("--idle-timeout", type=float, default=60.0)
    p.add_argument("--max-conn", type=int, default=200)
    a = p.parse_args()
    host, port = a.upstream.rsplit(":", 1)
    active = 0

    async def handle(cr, cw):
        nonlocal active
        if active >= a.max_conn:
            print(f"refused: {active} connections open (max {a.max_conn})", flush=True)
            cw.close()
            return
        active += 1
        n = id(cw) % 100000
        try:
            ur, uw = await asyncio.open_connection(host, int(port))
        except OSError as e:
            print(f"conn {n}: upstream unreachable: {e}", flush=True)
            cw.close()
            active -= 1
            return
        state = {"last": time.monotonic(), "up": 0, "down": 0}
        print(f"conn {n}: opened ({active} open)", flush=True)
        tasks = [asyncio.create_task(pipe(cr, uw, state, "up")), asyncio.create_task(pipe(ur, cw, state, "down"))]
        while not any(t.done() for t in tasks):
            await asyncio.sleep(0.5)
            if time.monotonic() - state["last"] > a.idle_timeout:
                state["closed_by"] = "idle timeout"
                break
        for t in tasks:
            t.cancel()
        for w in (cw, uw):
            w.close()
        active -= 1
        who = {"up": "client", "down": "upstream"}.get(state["closed_by"], state["closed_by"])
        print(f"conn {n}: closed by {who}; {state['up']} bytes up, {state['down']} down", flush=True)

    server = await asyncio.start_server(handle, "127.0.0.1", a.listen)
    print(f"lb_sim on 127.0.0.1:{a.listen} -> {a.upstream}, idle timeout {a.idle_timeout} s", flush=True)
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
