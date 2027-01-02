"""Offline by default. No scheduler, credential storage, orders or exchange SDK."""
from math import isfinite
import re
from threading import Lock


def check_time(ms):
    if type(ms) is not int or not 0 <= ms < 1798761600000:
        raise ValueError("invalid or locked UTC time")


def evaluate(payload, symbol, received_ms):
    check_time(received_ms)
    if not isinstance(payload, dict) or (
        payload.get("symbol"), payload.get("exchange"), payload.get("interval")
    ) != (symbol, "binance", "5m"):
        raise ValueError("unexpected instrument or interval")
    data = payload.get("data")
    if not isinstance(data, dict):
        raise ValueError("missing data")

    def read(group, name, low=None, high=None):
        row = data.get(group)
        if not isinstance(row, dict):
            return None
        ts, x = row.get("timestamp"), row.get(name)
        if type(ts) is not int or not 0 <= received_ms - ts <= 90000:
            return None
        if type(x) not in (int, float) or not isfinite(x):
            return None
        if (low is not None and x < low) or (high is not None and x > high):
            return None
        return x

    flow = read("trades", "FLOW", -1, 1)
    surge = read("volsurge", "SCORE", 0)
    move = read("movers", "PCT_5M", -100)
    shorts = read("liquidations", "SHORT_5M", 0)
    return dict(symbol=symbol, source="binance", available_ms=received_ms,
                OS01=None if None in (surge, flow) else surge >= 1 and flow > 0,
                OS02=None if None in (move, flow, shorts) else
                move > 0 and flow > 0 and shorts > 0)


class Probe:
    """One offline session. Transport returns (http_status, parsed_json).
    Inject a millisecond UTC clock. Never pass a credential in the URL.
    """
    def __init__(self, transport, clock):
        self.transport, self.clock = transport, clock
        self.calls = []
        self.stopped = False
        self.lock = Lock()

    def sample(self, symbol):
        if not re.fullmatch(r"[A-Z0-9]{1,30}USDT", symbol):
            raise ValueError("invalid symbol")
        with self.lock:
            now = self.clock()
            check_time(now)
            if self.stopped or (self.calls and now < self.calls[-1]):
                raise RuntimeError("session blocked")
            if any(sum(now - t < window for t in self.calls) >= cap
                   for window, cap in [(60000, 10), (86400000, 100)]):
                raise RuntimeError("quota")
            self.calls.append(now)
            url = f"https://osiristrader.com/api/v1/metrics/{symbol}?interval=5m"
            status, body = self.transport(url)
            if status != 200:
                self.stopped = status in (401, 403, 429)
                raise RuntimeError("HTTP request refused")
            received = self.clock()
            if received < now or received - now > 90000:
                raise ValueError("clock or latency")
            return evaluate(body, symbol, received)


def https_transport(key, connection_factory=None):
    """Optional one-request transport. No retries, redirects or response logging."""
    from http.client import HTTPSConnection
    import json
    if not key or not key.isascii() or not key.isprintable() or " " in key:
        raise ValueError("invalid credential")
    factory = connection_factory or HTTPSConnection

    def send(url):
        prefix = "https://osiristrader.com"
        path = url.removeprefix(prefix)
        if not re.fullmatch(r"/api/v1/metrics/[A-Z0-9]{1,30}USDT\?interval=5m", path):
            raise ValueError("unsupported route")
        conn = factory("osiristrader.com", timeout=8)
        try:
            conn.request("GET", path, headers={"Authorization": "Bearer " + key})
            response = conn.getresponse()
            if response.status != 200:
                return response.status, None
            raw = response.read(1048577)
            if len(raw) > 1048576:
                raise ValueError("oversized response")
            return 200, json.loads(raw)
        finally:
            conn.close()
    return send
