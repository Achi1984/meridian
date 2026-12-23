"""Local OKX paper experiment. No order API, keys, or external model calls.

A decision uses completed seconds only. A single portfolio competes for entries.
Rejected setups are independent, possibly overlapping, one-trade simulations.
Their summed realized PnL is not an investable equity curve.
"""

import logging
from collections import deque
from statistics import median

from engine import (
    MAX_AGE, SYMS, Bot, InsufficientDepth, executable, fill, mid, validate,
)

MIN_SCORE = 85
WINDOW = 301


def scout(history):
    """Propose a direction from a burst of executed flow, without account data."""
    if len(history) != WINDOW:
        return None
    h = list(history)
    volume = [e["buy"] + e["sell"] for e in h]
    baseline = median(sum(volume[i:i+10]) for i in range(1, 291, 10))
    total = sum(volume[-10:])
    flow = sum(e["buy"] - e["sell"] for e in h[-10:])
    if baseline <= 0 or total < baseline * 1.5 or abs(flow) < total * 0.3:
        return None
    d = 1 if flow > 0 else -1
    last = mid(h[-1])
    move = d * (last / mid(h[-61]) - 1)
    if move <= 0:
        return None
    bid, ask = (sum(q for _, q in h[-1][k]) for k in ("bids", "asks"))
    breakout = d * last > max(d * mid(e) for e in h[:-10])
    score = (
        min(25, int(10 * total / baseline))
        + min(25, int(40 * abs(flow) / total))
        + min(20, int(10000 * move))
        + (15 if breakout else 0)
        + (15 if d * (bid - ask) / (bid + ask) >= 0.2 else 0)
    )
    return d, score


def veto(history, direction, account):
    """Independent of the Scout score. Dry-run both sides at actual paper size."""
    e = history[-1]
    if not executable(e):
        return "Datenlücke"
    if account.paused:
        return "Tageslimit"
    if account.pos or account.pending:
        return "Position aktiv"
    if account.cool > e["ts"]:
        return "Handelspause"
    if e["funding_ts"] - e["ts"] <= MAX_AGE + 10:
        return "Funding"
    if (e["asks"][0][0] - e["bids"][0][0]) / mid(e) > 0.0002:
        return "Spread"
    probe = Bot("probe")
    probe.cash = account.cash
    probe.enter(e, direction)
    if not probe.pos:
        return "Buchtiefe"
    p = probe.pos
    reverse, fee, _, _ = fill(e, -direction, p["qty"])
    friction = abs(p["entry"] - reverse) + (p["fee"] + fee) / p["qty"]
    prices = list(map(mid, history))
    if max(prices) - min(prices) < 2 * friction:
        return "Kosten"
    return None


def _check_exit(bot, events):
    if bot.pos:
        p = bot.pos
        e = events[p["symbol"]]
        if e["ts"] >= p["deadline"] or e["funding_ts"] > p["deadline"]:
            raise ValueError("unreconciled funding")
        fill(e, -p["d"], p["qty"])


class Sentinel:
    def __init__(self):
        self.bot = Bot("Sentinel")
        self.history = {sym: deque(maxlen=WINDOW) for sym in SYMS}
        self.start = self.asof = None
        self.stopped = self.thin = False
        self.gaps = self.approved = self.rejected = self.vetoes = 0
        self.next_scan = 0
        self.next_symbol = dict.fromkeys(SYMS, 0)
        self.recent = deque(maxlen=5)
        self.queued = None
        self.shadows = []
        self.closed = self.wins = self.skipped = 0
        self.total = 0.0

    def _reject(self, row, reason, track=True):
        self.rejected += 1
        self.vetoes += int(bool(reason))
        row.update(decision="Veto" if reason else "Beobachten",
                   reason=reason or "Score unter 85")
        if not track:
            self.skipped += 1
            return
        trial = Bot("Reject")
        trial.pending = (row["symbol"], 1 if row["side"] == "long" else -1)
        self.shadows.append(trial)

    def _advance_shadows(self, ts, events):
        remaining = []
        for trial in self.shadows:
            try:
                _check_exit(trial, events)
                trial.step(ts, events, [], [])
            except ValueError:
                self.skipped += 1
                continue
            if trial.trades:
                self.closed += 1
                self.wins += trial.wins
                self.total += trial.cash - 1000
            elif trial.pos:
                remaining.append(trial)
            else:
                self.skipped += 1
        self.shadows = remaining

    def _scan(self, ts):
        # At most one proposal per minute per asset, including rejected setups.
        self.next_scan = ts + 5
        candidates = []
        for symbol in SYMS:
            if ts < self.next_symbol[symbol] or not executable(self.history[symbol][-1]):
                continue
            proposal = scout(self.history[symbol])
            if proposal:
                direction, score = proposal
                candidates.append((score, symbol, direction))
                self.next_symbol[symbol] = ts + 60
        for score, symbol, direction in sorted(candidates, reverse=True):
            row = dict(ts=ts, symbol=symbol, score=score,
                       side="long" if direction == 1 else "short")
            self.recent.appendleft(row)
            reason = veto(self.history[symbol], direction, self.bot)
            if reason or score < MIN_SCORE:
                self._reject(row, reason)
            else:
                row.update(decision="Freigabe", reason="Risiko geprüft")
                self.approved += 1
                self.queued = row
                self.bot.pending = (symbol, direction)

    def _tick(self, group):
        events = {e["symbol"]: e for e in group}
        if len(group) != len(SYMS) or set(events) != set(SYMS):
            raise ValueError("incomplete")
        ts = group[0]["ts"]
        for e in group:
            validate(e)
            if e["ts"] != ts or (self.asof is not None and ts <= self.asof):
                raise ValueError("timestamp")
        if self.start is None:
            self.start = ts
        if self.asof is not None and ts > self.asof + 1:
            self.gaps += 1
            for h in self.history.values():
                h.clear()
            self.bot.pending = "Datenlücke" if self.bot.pos else None
            if self.queued:
                self.approved -= 1
                self._reject(self.queued, "Datenlücke", track=False)
                self.queued = None
            self.skipped += len(self.shadows)
            self.shadows.clear()
        self.asof = ts
        for sym, h in self.history.items():
            h.append(events[sym])
        self._advance_shadows(ts, events)
        try:
            _check_exit(self.bot, events)
        except InsufficientDepth:
            if not self.thin:
                self.gaps += 1
            self.thin = True
            self.bot.pending = "Datenlücke"
            for h in self.history.values():
                h.clear()
            return
        self.thin = False
        if self.queued:
            # One second later the book or funding deadline may have changed.
            symbol, direction = self.bot.pending
            self.bot.pending = None
            reason = veto(self.history[symbol], direction, self.bot)
            if reason:
                self.approved -= 1
                self._reject(self.queued, reason, track=False)
            else:
                self.bot.pending = (symbol, direction)
            self.queued = None
        self.bot.step(ts, events, [], [])
        if len(self.history["BTC"]) == WINDOW and ts >= self.next_scan:
            self._scan(ts)

    def observe(self, group):
        if self.stopped:
            return
        try:
            self._tick(group)
        except Exception as exc:
            self.stopped = True
            logging.error("Sentinel paper halted: %s", type(exc).__name__)

    def summary(self):
        b = self.bot
        window = len(self.history["BTC"])
        state = (
            "Datenstopp" if self.stopped or self.thin else
            "Offen" if b.pos else
            "Tageslimit" if b.paused else
            "Bereit" if window == WINDOW else "Vorlauf"
        )
        return {
            "version": 1, "mode": "paper", "start": self.start, "asof": self.asof,
            "state": state, "window": window, "gaps": self.gaps,
            "signals": self.approved + self.rejected, "approved": self.approved,
            "rejected": self.rejected, "vetoes": self.vetoes,
            "equity": round(b.equity, 4), "net": round(b.equity - 1000, 4),
            "trades": b.trades, "wins": b.wins,
            "open": {key: b.pos[key] for key in ("symbol", "side", "entry", "ts")}
                    if b.pos else None,
            "shadow": {"trades": self.closed, "wins": self.wins,
                       "net": round(self.total, 4), "open": len(self.shadows),
                       "skipped": self.skipped},
            "recent": [dict(row) for row in self.recent],
        }
