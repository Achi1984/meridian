"""Public OKX SWAP snapshots for paper research. No authentication or orders.

Each ts closes [ts-1, ts) UTC. Allow 400 ms transport grace, then emit the
three books together or skip the entire second. Isolated holes keep the
socket but still force the ledger's gap exit and a fresh signal warmup.
Synchronise the host clock with UTC. Trades are aggregated taker
prints, not individual matches. No print means zero observed flow. OKX gives
no contiguous sequence on this channel so silent omissions cannot be ruled out.
Funding is a forecast, never a settled rate. Base units use pinned contract
sizes (recheck public/instruments before deployment). See https://www.okx.com/docs-v5/en/
"""

import asyncio
import itertools
import json
import logging
import math
import time
from contextlib import aclosing

URL = "wss://ws.okx.com/ws/v5/public"
CONTRACT = {"BTC": 0.01, "ETH": 0.1, "SOL": 1.0}
CHANNELS = ("books5", "trades", "funding-rate")
GRACE = 0.4
MAX_SKIPS = 2
logger = logging.getLogger(__name__)


class FeedError(ValueError):
    pass


class MissingSecond(FeedError):
    """A bad bucket on a potentially healthy stream."""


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
        self.closed_books = {}
        self.closed_ids = {}
        self.warmup = {s: [] for s in CONTRACT}
        self.skips = 0
        self.tainted = None
        self.delivered_ms = None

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
            elif k == self.end + 1 and (
                s not in self.pending or t > self.pending[s][0]
            ):
                self.pending[s] = item
            elif k > self.end + 1:
                raise FeedError("future funding")
            return
        if k <= self.start:
            return
        if k == self.end - 1:
            if self.skips:
                # Late data invalidates retained observations for this asset.
                self.warmup[s].clear()
                return
            if channel == "books5" and t < self.closed_books[s]:
                return  # A newer full snapshot already superseded this one.
            if channel == "trades" and row["tradeId"] in self.closed_ids[s]:
                return  # Already included in the sealed second.
            raise MissingSecond(f"{s} late {channel} data")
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
            side = row["side"]
            if side not in ("buy", "sell"):
                raise FeedError("invalid taker side")
            flow = self.flow.setdefault(key, {"buy": 0.0, "sell": 0.0})
            flow[side] += value
            # Only volume actually printed at the extreme price is usable
            # evidence for a passive fill. Never infer a price from the book.
            if row.get("px") is None:
                return
            price = positive(row["px"])
            name = "buyHigh" if side == "buy" else "sellLow"
            best = flow.get(name)
            if best is None or (price > best[0] if side == "buy" else price < best[0]):
                flow[name] = [price, value]
                flow[name+"Ms"] = t
            elif price == best[0]:
                best[1] += value
                flow[name+"Ms"] = max(t, flow[name+"Ms"])
        else:
            raise FeedError("unexpected channel")

    def receive(self, s, channel, row):
        try:
            self.add(s, channel, row)
        except MissingSecond as exc:
            # Never retroactively alter a sealed decision or move flow into
            # another second. Invalidate continuity at the next boundary.
            self.tainted = str(exc)

    def _advance(self, accepted):
        self.closed_books.clear()
        self.closed_ids.clear()
        for s in CONTRACT:
            key = self.end, s
            book = self.books.pop(key, None)
            ids = self.ids.pop(key, set())
            self.flow.pop(key, None)
            if accepted:
                self.closed_books[s] = book[0]
                self.closed_ids[s] = ids
        self.funding.update(self.pending)
        self.pending.clear()
        self.tainted = None
        self.delivered_ms = None
        self.end += 1

    def close(self):
        if self.tainted:
            for history in self.warmup.values():
                history.clear()
            raise MissingSecond(self.tainted)
        output = []
        missing = []
        end = self.end
        for s, m in CONTRACT.items():
            key = (end, s)
            if key not in self.books or end * 1000 - self.books[key][0] > 750:
                missing.append(f"{s} stale or absent depth")
                self.warmup[s].clear()
                continue
            stamp, book = self.books[key]
            ready = self.delivered_ms is None or stamp > self.delivered_ms
            bids, asks = levels(book["bids"], m, -1), levels(book["asks"], m, 1)
            if bids[0][0] >= asks[0][0]:
                raise FeedError(f"{s} crossed book")
            if s not in self.funding:
                raise FeedError(f"{s} absent funding")
            t, when, rate = self.funding[s]
            if not 0 < end * 1000 - t <= 120000 or when <= end:
                missing.append(f"{s} stale funding")
                self.warmup[s].clear()
                continue
            flow = self.flow.get(key, {})
            output.append(
                dict(
                    symbol=s,
                    ts=end,
                    bookMs=stamp,
                    executionReady=ready,
                    bids=bids,
                    asks=asks,
                    funding_ts=when,
                    rate=rate,
                    buy=flow.get("buy", 0.0),
                    sell=flow.get("sell", 0.0),
                    sellLow=flow.get("sellLow"),
                    buyHigh=flow.get("buyHigh"),
                    sellLowMs=flow.get("sellLowMs"),
                    buyHighMs=flow.get("buyHighMs"),
                )
            )
        if missing:
            # NEVER send a partial group to the ledger. Only save genuine,
            # complete observations for the unaffected Maker histories.
            for e in output:
                h = self.warmup[e["symbol"]]
                if not h or h[-1]["ts"] != end:
                    h.append(dict(e, executionReady=False))
                    del h[:-MAX_SKIPS]
            raise MissingSecond(", ".join(missing))
        for e in output:
            h = self.warmup[e["symbol"]]
            if h:
                e["makerHistory"] = h[:]
                h.clear()
            if not e["executionReady"]:
                logger.warning("observation only at %d: %s book before decision", end, e["symbol"])
        if self.skips:
            logger.warning("feed resumed at %d after %d skipped seconds", end, self.skips)
        self._advance(True)
        self.skips = 0
        return output

    def close_or_skip(self, lag=0.0):
        if lag >= 1:
            raise FeedError("consumer lag across multiple buckets")
        if lag > 0.5:
            self.tainted = "consumer lag"
        try:
            return self.close()
        except MissingSecond as exc:
            self.skips += 1
            logger.warning("feed gap at %d: %s (%d consecutive)", self.end, exc, self.skips)
            if self.skips > MAX_SKIPS:
                raise FeedError("repeated incomplete seconds") from exc
            self._advance(False)
            return []


async def stream():
    # Keep socket lifetime and retry policy in the existing worker. A malformed
    # exchange frame must not escape as a fatal JSON/shape error.
    try:
        async with aclosing(_stream()) as source:
            async for event in source:
                yield event
    except FeedError:
        raise
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, OverflowError) as exc:
        raise FeedError("malformed feed frame") from exc


async def _stream():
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
                if clock is None:
                    raise FeedError("subscription timeout")
                group = clock.close_or_skip(lag=-wait)
                for event in group:
                    yield event
                if group:
                    # The consumer has processed all symbols. The next fill
                    # must use a snapshot strictly newer than this instant.
                    clock.delivered_ms = int(time.time() * 1000)
                deadline = clock.end + GRACE
                continue
            try:
                raw = await asyncio.wait_for(ws.recv(), wait)
            except TimeoutError:
                continue
            msg = json.loads(raw)
            if msg.get("event") not in (None, "subscribe"):
                raise FeedError("unexpected OKX event")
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
                    clock.receive(s, c, row)
                elif c == "funding-rate":
                    rates[s] = row
            if clock is None and len(acks) == len(args) and len(rates) == len(CONTRACT):
                clock = Seconds(int(time.time()) + 1)
                for sym, row in rates.items():
                    clock.add(sym, "funding-rate", row)
                deadline = clock.end + GRACE
