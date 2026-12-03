"""Material the checks need but you shouldn't read first: zlib + base85, so a search won't show it.
Decoding it is easy and turns the exercise into a different one. Don't."""

from __future__ import annotations

import base64
import json
import zlib
from pathlib import Path


def seal(data, path: Path) -> None:
    path.write_bytes(base64.b85encode(zlib.compress(json.dumps(data, sort_keys=True).encode(), 9)) + b"\n")


def unseal(path: Path):
    return json.loads(zlib.decompress(base64.b85decode(path.read_bytes().strip())))
