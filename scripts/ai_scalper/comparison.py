"""Read-only, paired paper replay of the retained synchronized order books."""

import argparse
import json
import sqlite3
import time
from collections import Counter
from contextlib import closing
from pathlib import Path

from engine import FEE, SLIP, Arena, InsufficientDepth, mid, signals


def cost_gate(history, raw):
    """Use only the completed signal window. Range is a screen, not a forecast."""
    if not any(raw):
        return raw
    if len(history) != 301:
        return (0, 0, 0)
    book = history[-1]
    prices = list(map(mid, history))
    last = prices[-1]
    spread = (book["asks"][0][0] - book["bids"][0][0]) / last
    friction = 2 * (FEE + SLIP) + spread
    if (max(prices) - min(prices)) / last < 2 * friction:
        return (0, 0, 0)
    drift = last / prices[-61] - 1
    # S2 is a reversal. Never require it to follow the preceding trend.
    return (
        raw[0] if raw[0] * drift >= friction / 2 else 0,
        raw[1],
        raw[2] if raw[2] * drift >= friction / 2 else 0,
    )


class Trial:
    def __init__(self, filtered):
        self.arena = Arena()
        self.filtered = filtered
        self.thin = 0

    def step(self, group, cache):
        ar = self.arena
        ts = group[0]["ts"]
        if ar.ts is not None and ts > ar.ts + 1:
            for history in ar.history.values():
                history.clear()
            for bot in ar.bots:
                bot.pending = "Datenlücke" if bot.pos else None
            ar.ts = ts - 1

        def decide(history):
            if len(history) < 301:
                return (0, 0, 0)
            # Same synchronized tape and complete 301s windows only.
            key = (ts, history[-1]["symbol"])
            if key not in cache:
                raw = signals(history)
                cache[key] = (raw, cost_gate(history, raw))
            return cache[key][self.filtered]

        try:
            ar.tick(group, decide)
        except InsufficientDepth:
            # Engine preflights every open exit before booking any fill.
            self.thin += 1
            return False
        return True

    def report(self):
        return {
            "filtered": self.filtered,
            "seconds": self.arena.count,
            "asof": self.arena.ts,
            "thin_seconds": self.thin,
            "bots": [
                {
                    **b.report(len(self.arena.history["BTC"]) == 301),
                    "exit_counts": dict(Counter(
                        t["reason"] for t in self.arena.log if t["bot"] == b.id
                    )),
                }
                for b in self.arena.bots
            ],
        }


def compare(db, start, end, pause=0.13):
    if start >= end or pause < 0:
        raise ValueError("invalid window")
    split = (start + end) // 2
    periods = [(start, end), (start, split), (split + 1, end)]
    pairs = [[Trial(False), Trial(True)] for _ in periods]
    limits = db.execute("select min(ts),max(ts) from ticks").fetchone()
    if limits[0] is None or start < limits[0] or end > limits[1]:
        raise ValueError("outside retained tape")
    for offset in range(start, end + 1, 60):
        rows = db.execute(
            "select ts,batch from ticks where ts between ? and ? order by ts",
            (offset, min(offset + 59, end)),
        ).fetchall()
        for ts, doc in rows:
            group = json.loads(doc)
            if not group or group[0]["ts"] != ts:
                raise ValueError("tape timestamp mismatch")
            cache = {}
            for k in (0, 1 if ts <= split else 2):
                for trial in pairs[k]:
                    trial.step(group, cache)
        time.sleep(pause)
    results = []
    for (lo, hi), pair in zip(periods, pairs, strict=True):
        if any(t.arena.ts != hi or t.arena.count < 301 for t in pair):
            raise ValueError("short window or missing final valuation")
        results.append({"start": lo, "end": hi, "runs": [t.report() for t in pair]})
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("ledger", type=Path)
    p.add_argument("start", type=int)
    p.add_argument("end", type=int)
    args = p.parse_args()
    with closing(sqlite3.connect(args.ledger.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        print(json.dumps(compare(db, args.start, args.end), allow_nan=False))
