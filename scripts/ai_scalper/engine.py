"""One synchronized second at a time. No account or order API."""

import itertools
from collections import deque
from math import isfinite
from statistics import median

from shadow import Shadow
from shadow import features as features_for_entry

SYMS = ("BTC", "ETH", "SOL")
LOT = {"BTC": 0.0001, "ETH": 0.001, "SOL": 0.01}
FEE, SLIP = 0.0005, 0.0002
STOP, TAKE, MAX_AGE = 0.003, 0.006, 300


def mid(e):
    return (e["bids"][0][0] + e["asks"][0][0]) / 2


def executable(e):
    # Old recordings were admitted only after the strict delivery check.
    return e.get("executionReady", True) is True


def validate(e):
    if type(e.get("executionReady", True)) is not bool:
        raise ValueError("execution flag")
    if e["symbol"] not in SYMS or type(e["ts"]) is not int or e["ts"] <= 0:
        raise ValueError("symbol/time")
    if not all(isfinite(e[x]) and e[x] >= 0 for x in ("buy", "sell")):
        raise ValueError("flow")
    if (
        type(e["funding_ts"]) is not int
        or not 0 < e["funding_ts"] - e["ts"] <= 86400
        or not isfinite(e["rate"])
    ):
        raise ValueError("funding")
    for key, sign in [("asks", 1), ("bids", -1)]:
        levels = e[key]
        if len(levels) != 5 or any(
            not isfinite(x) or x <= 0 for pair in levels for x in pair
        ):
            raise ValueError("book")
        if any(sign * (b[0] - a[0]) <= 0 for a, b in itertools.pairwise(levels)):
            raise ValueError("order")
    if e["bids"][0][0] >= e["asks"][0][0]:
        raise ValueError("crossed")


class InsufficientDepth(ValueError):
    """The recorded book cannot fill the whole simulated order."""


def fill(e, side, qty):
    levels = e["asks" if side == 1 else "bids"]
    left, amount = qty, 0.0
    for p, q in levels:
        size = min(q, left)
        amount += size * p
        left -= size
    if left > qty * 1e-10:
        raise InsufficientDepth("depth")
    price = amount / qty * (1 + side * SLIP)
    spread = abs(levels[0][0] - mid(e)) * qty
    slip = abs(price - levels[0][0]) * qty
    return price, price * qty * FEE, spread, slip


def signals(h):
    if len(h) < 301:
        return (0, 0, 0)
    a = list(h)
    e = a[-1]
    m = mid(e)

    def vol(x):
        return x["buy"] + x["sell"]

    flow = sum(x["buy"] - x["sell"] for x in a[-5:])
    total = sum(map(vol, a[-5:]))
    imbalances = []
    for x in a[-3:]:
        b, s = (sum(q for _, q in x[k]) for k in ("bids", "asks"))
        imbalances.append((b - s) / (b + s))
    d = 1 if flow > 0 else -1
    s1 = (
        d
        if total
        and abs(flow) / total > 0.45
        and min(d * v for v in imbalances) > 0.3
        and d * (m / mid(a[-6]) - 1) > 0.0002
        else 0
    )
    history = list(map(mid, a[:-5]))
    last = list(map(mid, a[-5:]))
    low, high = min(history), max(history)
    down = min(last) < low * 0.9995 and m > low and flow > 0
    up = max(last) > high * 1.0005 and m < high and flow < 0
    s2 = int(down) - int(up)
    normal = median(sum(map(vol, a[j : j + 10])) for j in range(0, 290, 10))
    s3 = 0
    if normal > 0 and sum(map(vol, a[-10:])) > 2 * normal:
        ref = list(map(mid, a[:-10]))
        if m > max(ref) * 1.0003 and flow > 0:
            s3 = 1
        if m < min(ref) * 0.9997 and flow < 0:
            s3 = -1
    return s1, s2, s3


def eligible(e):
    return (
        executable(e) and e["funding_ts"] - e["ts"] > MAX_AGE + 10
        and (e["asks"][0][0] - e["bids"][0][0]) / mid(e) <= 0.0004
    )


class Bot:
    def __init__(self, id):
        self.signals_seen = self.rejected = 0
        self.id = id
        self.model = Shadow()
        self.cash = self.peak = self.day_start = 1000.0
        self.day = None
        self.paused = False
        self.dd = self.fees = self.slip = self.spread = 0.0
        self.pending = self.pos = None
        self.cool = self.trades = self.wins = 0
        self.equity = 1000.0

    def costs(self, f):
        self.fees += f[1]
        self.spread += f[2]
        self.slip += f[3]

    def enter(self, e, d):
        if not executable(e):
            return
        # Budget includes both sides' fees, crossing and estimated impact.
        qty = min(
            self.cash, self.cash * 0.0025 / (STOP + 2 * (FEE + SLIP) + 0.0004)
        ) / mid(e)
        lot = LOT[e["symbol"]]
        qty = int(qty / lot) * lot
        if not qty:
            return
        try:
            f = fill(e, d, qty)
            reverse = fill(e, -d, qty)
        except ValueError:
            return
        entry = f[0]
        if (
            abs(entry - reverse[0]) * qty
            + entry * STOP * qty
            + f[1]
            + reverse[1] * 1.01
        ) > self.cash * 0.0025:
            return
        self.costs(f)
        x = features_for_entry(e, d)
        self.pos = {
            "x": x,
            "forecast": self.model.predict(x),
            "symbol": e["symbol"],
            "side": "long" if d == 1 else "short",
            "d": d,
            "qty": qty,
            "entry": entry,
            "fee": f[1],
            "ts": e["ts"],
            "stop": entry * (1 - d * STOP),
            "target": entry * (1 + d * TAKE),
            "deadline": e["funding_ts"],
        }

    def step(self, ts, events, ideas, log):
        self.signals_seen += sum(bool(d) for s, d in ideas)
        if self.day != ts // 86400:
            self.day = ts // 86400
            self.day_start = self.equity
            self.paused = False
        if self.pending and not self.pos:
            symbol, d = self.pending
            self.pending = None
            if eligible(events[symbol]) and not self.paused:
                self.enter(events[symbol], d)
            if not self.pos:
                self.rejected += 1
        self.equity = self.cash
        if self.pos:
            p = self.pos
            e = events[p["symbol"]]
            p["deadline"] = min(p["deadline"], e["funding_ts"])
            if ts >= p["deadline"]:
                raise ValueError("funding boundary requires reconciliation")
            f = fill(e, -p["d"], p["qty"])
            net = p["d"] * (f[0] - p["entry"]) * p["qty"] - p["fee"] - f[1]
            self.equity += net
            if self.pending and executable(e):
                self.costs(f)
                self.cash = self.equity
                if self.pending != "Datenlücke":
                    self.model.observe(p["x"], p["forecast"], net)
                self.wins += int(net > 0)
                self.trades += 1
                log.append(
                    {
                        "ts": ts,
                        "bot": self.id,
                        "symbol": p["symbol"],
                        "side": p["side"],
                        "net": net,
                        "forecast": p["forecast"],
                        "reason": self.pending,
                        "entry": p["entry"],
                        "exit": f[0],
                        "opened": p["ts"],
                        "qty": p["qty"],
                        "fees": p["fee"] + f[1],
                    }
                )
                self.pos = self.pending = None
                self.cool = ts + 30
            elif not self.pending:
                d = p["d"]
                if self.equity <= self.day_start * 0.98:
                    self.pending = "Tageslimit"
                elif d * (f[0] - p["stop"]) <= 0:
                    self.pending = "Stop"
                elif d * (f[0] - p["target"]) >= 0:
                    self.pending = "Ziel"
                elif (
                    ts - p["ts"] >= MAX_AGE - 1
                    or min(p["deadline"], e["funding_ts"]) - ts <= 5
                ):
                    self.pending = "Zeitlimit"
        self.peak = max(self.peak, self.equity)
        self.dd = max(self.dd, 100 * (1 - self.equity / self.peak))
        self.paused |= self.equity <= self.day_start * 0.98 or self.equity <= 0
        if not (self.paused or self.pos or self.pending or ts < self.cool):
            for s, d in ideas:
                if d and eligible(events[s]):
                    self.pending = (s, d)
                    break

    def report(self, ready):
        state = (
            "Tageslimit"
            if self.paused
            else "Offen"
            if self.pos
            else "Signal"
            if self.pending
            else "Bereit"
            if ready
            else "Vorlauf"
        )
        return {
            "id": self.id,
            "signals": self.signals_seen,
            "rejected": self.rejected,
            "shadow": self.model.report(),
            "equity": self.equity,
            "realized": self.cash - 1000,
            "open_pnl": self.equity - self.cash,
            "fees": self.fees,
            "slippage": self.slip,
            "spread": self.spread,
            "funding": 0,
            "trades": self.trades,
            "wins": self.wins,
            "drawdown": self.dd,
            "state": state,
            "position": self.pos.copy() if self.pos else None,
        }


class Arena:
    def __init__(self):
        self.history = {s: deque(maxlen=301) for s in SYMS}
        self.bots = [Bot("S" + str(i)) for i in range(1, 4)]
        self.count = 0
        self.ts = None
        self.log = []

    def tick(self, batch, strategy=signals):
        if len(batch) != 3 or {x["symbol"] for x in batch} != set(SYMS):
            raise ValueError("incomplete batch")
        ts = batch[0]["ts"]
        for x in batch:
            validate(x)
            if x["ts"] != ts or (self.ts is not None and ts != self.ts + 1):
                raise ValueError("gap or duplicate")
        events = {e["symbol"]: e for e in batch}
        # Validate all exits before any bot can book a partial batch.
        for b in self.bots:
            p = b.pos
            if p:
                e = events[p["symbol"]]
                if ts >= p["deadline"] or e["funding_ts"] > p["deadline"]:
                    raise ValueError("funding schedule changed or crossed")
                fill(e, -p["d"], p["qty"])
        self.count += 1
        self.ts = ts
        ideas = {}
        for s in SYMS:
            self.history[s].append(events[s])
            ideas[s] = strategy(self.history[s])
        for i, b in enumerate(self.bots):
            b.step(ts, events, [(s, ideas[s][i]) for s in SYMS], self.log)

    def report(self, mode):
        return {
            "asof": self.ts,
            "seconds": self.count,
            "mode": mode,
            "bots": [b.report(len(self.history["BTC"]) == 301) for b in self.bots],
            "recent": self.log[-20:][::-1],
        }
