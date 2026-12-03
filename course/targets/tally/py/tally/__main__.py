"""python -m tally serve [--port 8080] [--seed N]   |   python -m tally worker [--once]"""

from __future__ import annotations

import argparse
import time

from tally.app import App, serve
from tally.log import RequestLog, stderr_sink
from tally.seed import seed
from tally.worker import run_once


def main() -> None:
    p = argparse.ArgumentParser(prog="tally")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve")
    s.add_argument("--port", type=int, default=8080)
    s.add_argument("--seed", type=int, default=0, help="create this many synthetic accounts first")
    w = sub.add_parser("worker")
    w.add_argument("--once", action="store_true")
    args = p.parse_args()
    app = App(log=RequestLog(stderr_sink))
    if args.cmd == "serve":
        if args.seed:
            seed(app, args.seed)
        print(f"tally on http://127.0.0.1:{args.port}  (tokens: alice-token, bob-token, carol-token, admin-token)", flush=True)
        serve(app, port=args.port)
    else:
        while True:
            run_once(app)
            if args.once:
                return
            time.sleep(10)


if __name__ == "__main__":
    main()
