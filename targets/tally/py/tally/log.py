"""Request log: one JSON object per request. Ops ship it to the log store, where support staff can read it."""

from __future__ import annotations

import json
import sys
from typing import Callable


class RequestLog:
    def __init__(self, sink: Callable[[str], None] | None = None):
        self.records: list[dict] = []
        self._sink = sink

    def write(self, **fields) -> None:
        self.records.append(fields)
        if self._sink:
            self._sink(json.dumps(fields, sort_keys=True))


def stderr_sink(line: str) -> None:
    print(line, file=sys.stderr, flush=True)
