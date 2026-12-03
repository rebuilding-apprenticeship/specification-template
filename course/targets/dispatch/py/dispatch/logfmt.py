"""One line per event: `<utc time> <event> key=value key=value`.

The ops dashboard greps these, so don't change the format.
"""
from datetime import datetime, timezone

from dispatch import db

ECHO = False  # set True to also print every line as it is written


def ts(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def f1(x):
    return "%.1f" % x


def log(now, event, **fields):
    line = ts(now) + " " + event
    for k, v in fields.items():
        line += " %s=%s" % (k, v)
    db.log_lines.append(line)
    if ECHO:
        print(line)
    return line
