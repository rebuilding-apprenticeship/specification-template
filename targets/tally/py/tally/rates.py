"""A stub of the rates service (the real one is run by the treasury team over HTTP).

`rates.get("USD", "EUR")` returns {"base", "quote", "rate", "as_of"}; rate is a decimal string with
six places, meaning 1 unit of base buys `rate` units of quote (in major units, not minor units).
Tests can make it slow or failing: StubRates(latency_ms=200), rates.fail = True.
"""

from __future__ import annotations

import time
from datetime import datetime

from tally.clock import iso

DEFAULT_RATES = {("USD", "EUR"): "0.920000", ("EUR", "USD"): "1.086957", ("USD", "GBP"): "0.790000",
                 ("GBP", "USD"): "1.265823", ("USD", "JPY"): "151.200000", ("JPY", "USD"): "0.006614",
                 ("USD", "KWD"): "0.307500", ("KWD", "USD"): "3.252033", ("EUR", "GBP"): "0.858700", ("GBP", "EUR"): "1.164551"}


class RatesUnavailable(Exception):
    pass


class StubRates:
    def __init__(self, rates: dict | None = None, latency_ms: int = 0, fail: bool = False, clock=None):
        self.rates = dict(DEFAULT_RATES if rates is None else rates)
        self.latency_ms = latency_ms
        self.fail = fail
        self.clock = clock
        self.calls = 0

    def get(self, base: str, quote: str) -> dict:
        self.calls += 1
        if self.latency_ms:
            time.sleep(self.latency_ms / 1000)
        if self.fail:
            raise RatesUnavailable("rates service unavailable")
        rate = self.rates.get((base, quote))
        if rate is None:
            raise RatesUnavailable(f"no rate for {base}/{quote}")
        now = self.clock.now() if self.clock else datetime.now().astimezone()
        return {"base": base, "quote": quote, "rate": rate, "as_of": iso(now)}
