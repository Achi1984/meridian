"""Public OKX SWAP snapshots for paper research. No authentication or orders.

Each ts closes [ts-1, ts) UTC. Allow 400 ms transport grace, then emit the
three books together or raise. Synchronise the host clock with UTC. Reconnect
explicitly with fresh signal warmup after faults. Trades are aggregated taker
prints, not individual matches. No print means zero observed flow. OKX gives
no contiguous sequence on this channel so silent omissions cannot be ruled out.
Funding is a forecast, never a settled rate. Base units use pinned contract
sizes (recheck public/instruments before deployment). See https://www.okx.com/docs-v5/en/
"""

import asyncio
import itertools
import json
import math
import time

URL = "wss://ws.okx.com/ws/v5/public"
CONTRACT = {"BTC": 0.01, "ETH": 0.1, "SOL": 1.0}
CHANNELS = ("books5", "trades", "funding-rate")
GRACE = 0.4


class FeedError(ValueError):
    pass


def positive(x):
    v = float(x)
    if not math.isfinite(v) or v <= 0:
        raise FeedError("invalid level or quantity")
    return v


def levels(rows, multiplier, direction):
    data = [[positive(r[0]), positive(r[1]) * multiplier] for r in rows]
    if len(data) != 5 or any(
        (b[0] - a[0]) * direction <= 0 for a, b in itertools.pairwise(data)
    ):
        raise FeedError("incomplete or unsorted depth")
    return data


class Seconds:
    def __init__(self, start):
        self.start = start
        self.end = start + 1
        self.books = {}
        self.flow = {}
        self.funding = {}
        self.pending = {}
        self.ids = {}

    def add(self, s, channel, row):
        t = int(row["ts"])
        k = t // 1000 + 1
        if channel == "funding-rate":
            rate = float(row["fundingRate"])
            if not math.isfinite(rate) or abs(rate) >= 1:
                raise FeedError("invalid funding")
            item = (t, int(row["fundingTime"]) // 1000, rate)
            if k <= self.end:
                if s not in self.funding or t > self.funding[s][0]:
                    self.funding[s] = item
            else:
                self.pending[s] = item
            return
        if k <= self.start:
            return
        if k < self.end or k > self.end + 1:
            raise FeedError(f"{s} late or future {channel} data")
        key = (k, s)
        if channel == "books5":
            if key not in self.books or t >= self.books[key][0]:
                self.books[key] = (t, row)
        elif channel == "trades":
            seen = self.ids.setdefault(key, set())
            if row["tradeId"] in seen:
                return
            seen.add(row["tradeId"])
            value = positive(row["sz"]) * CONTRACT[s]
            self.flow.setdefault(key, {"buy": 0.0, "sell": 0.0})[row["side"]] += value
        else:
            raise FeedError("unexpected channel")

    def close(self):
        output = []
        end = self.end
        for s, m in CONTRACT.items():
            key = (end, s)
            if key not in self.books or end * 1000 - self.books[key][0] > 750:
                raise FeedError(f"{s} stale or absent depth at {end}")
            _, book = self.books.pop(key)
            bids, asks = levels(book["bids"], m, -1), levels(book["asks"], m, 1)
            if bids[0][0] >= asks[0][0]:
                raise FeedError(f"{s} crossed book")
            if s not in self.funding:
                raise FeedError(f"{s} absent funding")
            t, when, rate = self.funding[s]
            if not 0 < end * 1000 - t <= 120000 or when <= end:
                raise FeedError(f"{s} stale funding")
            output.append(
                dict(
                    symbol=s,
                    ts=end,
                    bids=bids,
                    asks=asks,
                    funding_ts=when,
                    rate=rate,
                    **self.flow.pop(key, {"buy": 0.0, "sell": 0.0}),
                )
            )
            self.ids.pop(key, None)
        self.funding.update(self.pending)
        self.pending.clear()
        self.end += 1
        return output


async def stream():
    from websockets.asyncio.client import connect

    args = [
        {"channel": c, "instId": f"{s}-USDT-SWAP"} for s in CONTRACT for c in CHANNELS
    ]
    async with connect(URL, open_timeout=15, close_timeout=2) as ws:
        await ws.send(json.dumps({"op": "subscribe", "args": args}))
        deadline = time.time() + 20
        acks, rates = set(), {}
        clock = None
        while True:
            wait = deadline - time.time()
            if wait <= 0:
                if clock is None or wait < -0.5:
                    raise FeedError("subscription timeout or consumer lag")
                for event in clock.close():
                    yield event
                deadline = clock.end + GRACE
                continue
            try:
                raw = await asyncio.wait_for(ws.recv(), wait)
            except TimeoutError:
                continue
            msg = json.loads(raw)
            if msg.get("event") not in (None, "subscribe"):
                raise FeedError(f"OKX event {msg.get('event')} {msg.get('code', '')}")
            arg = msg["arg"]
            if arg not in args:
                raise FeedError("unexpected subscription")
            s, c = arg["instId"].split("-")[0], arg["channel"]
            if msg.get("event") == "subscribe":
                acks.add((s, c))
            for row in msg.get("data", []):
                if row.get("instId", arg["instId"]) != arg["instId"]:
                    raise FeedError("instrument mismatch")
                if int(row["ts"]) > time.time() * 1000 + 500:
                    raise FeedError("clock skew")
                if clock is not None:
                    clock.add(s, c, row)
                elif c == "funding-rate":
                    rates[s] = row
            if clock is None and len(acks) == len(args) and len(rates) == len(CONTRACT):
                clock = Seconds(int(time.time()) + 1)
                for sym, row in rates.items():
                    clock.add(sym, "funding-rate", row)
                deadline = clock.end + GRACE
