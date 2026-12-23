"""Read-only trade filter audit. Usage: python attribution.py /path/to/ledger.sqlite

A matched sample of original closes, not a Sentinel equity simulation.
No scan raster, competing orders, portfolio cooldown or re-sizing after vetoes.
"""
import argparse
import json
import math
import sqlite3
from contextlib import closing
from pathlib import Path

from engine import Bot, SYMS, FEE, fill, validate
from sentinel import MIN_SCORE, WINDOW, scout, veto


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(a, b):
    require(math.isclose(a, b, rel_tol=1e-10, abs_tol=1e-8), "ledger mismatch")


def event(raw, ts, symbol):
    batch = json.loads(raw)
    require(len(batch) == len(SYMS) and {e["symbol"] for e in batch} == set(SYMS),
            "invalid batch")
    for e in batch:
        validate(e)
        require(e["ts"] == ts, "timestamp mismatch")
    return next(e for e in batch if e["symbol"] == symbol)


def assess(db, trade, cash):
    opened, closed = trade["opened"], trade["ts"]
    symbol, qty = trade["symbol"], trade["qty"]
    d = {"long": 1, "short": -1}[trade["side"]]
    require(opened < closed and qty > 0 and symbol in SYMS, "invalid trade")
    check(trade["fees"], FEE * (trade["entry"] + trade["exit"]) * qty)
    check(trade["net"], d * (trade["exit"] - trade["entry"]) * qty - trade["fees"])
    row = dict(trade, cashBefore=cash, signalAt=opened-1,
               gapExit=trade["reason"] == "Datenlücke", status="missingWindow",
               exitFee=trade["exit"] * qty * FEE, exitSpread=None, exitSlippage=None,
               signalVeto=None, fillVeto=None, score=None, scoutDirection=None,
               vetoPass=None, combinedPass=None)
    exit_tick = db.execute("SELECT batch FROM ticks WHERE ts=?", (closed,)).fetchone()
    if exit_tick:
        e = event(exit_tick[0], closed, symbol)
        price, fee, spread, slip = fill(e, -d, qty)
        check(price, trade["exit"])
        row.update(exitFee=fee, exitSpread=spread, exitSlippage=slip)
    ticks = db.execute("SELECT ts,batch FROM ticks WHERE ts BETWEEN ? AND ? ORDER BY ts",
                       (opened-WINDOW, opened)).fetchall()
    if len(ticks) != WINDOW+1:
        return row
    events = [event(raw, ts, symbol) for ts, raw in ticks]
    account = Bot("audit")
    account.cash = cash
    probe = Bot("fill-check")
    probe.cash = cash
    probe.enter(events[-1], d)
    require(probe.pos is not None, "entry not reproducible")
    check(probe.pos["qty"], qty)
    check(probe.pos["entry"], trade["entry"])
    _, _, spread, slip = fill(events[-1], d, qty)
    first = veto(events[:-1], d, account)
    second = None if first else veto(events[1:], d, account)
    direction, score = scout(events[:-1]) or (None, None)
    passed = not (first or second)
    row.update(status="evaluated", signalVeto=first, fillVeto=second,
               entrySpread=spread, entrySlippage=slip, score=score,
               scoutDirection=direction, vetoPass=passed,
               combinedPass=passed and direction == d and score >= MIN_SCORE)
    return row


def summarize(rows):
    def stats(items):
        return dict(trades=len(items), wins=sum(r["net"] > 0 for r in items),
                    net=math.fsum(r["net"] for r in items),
                    gains=math.fsum(max(0, r["net"]) for r in items),
                    losses=math.fsum(min(0, r["net"]) for r in items),
                    fees=math.fsum(r["fees"] for r in items))
    known = [r for r in rows if r["status"] == "evaluated"]
    out = dict(all=stats(rows), missingWindow=stats([r for r in rows if r["status"] != "evaluated"]),
               evaluated=stats(known), gapExits=stats([r for r in rows if r["gapExit"]]))
    for key in ("vetoPass", "combinedPass"):
        out[key] = {label: stats([r for r in known if r[key] == flag])
                    for label, flag in (("kept", True), ("removed", False))}
    return out


def audit(path):
    uri = Path(path).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        # No long transaction or streaming cursor: the worker uses SQLite
        # rollback journals. Pin the immutable close records by ledger time.
        # Ticks may expire while reading; such windows stay unknown.
        state = json.loads(db.execute("SELECT doc FROM state WHERE id=1").fetchone()[0])
        require(state["version"] == 1, "unsupported ledger")
        cash = {b["id"]: 1000. for b in state["bots"]}
        rows = []
        trades = db.execute("SELECT ts,bot,doc FROM trades WHERE ts<=? ORDER BY ts,bot",
                            (state["ts"],)).fetchall()
        for ts, bot, raw in trades:
            trade = json.loads(raw)
            require(trade["ts"] == ts and trade["bot"] == bot, "trade mismatch")
            rows.append(assess(db, trade, cash[bot]))
            cash[bot] += trade["net"]
        by_bot = {}
        for b in state["bots"]:
            key = b["id"]
            group = [r for r in rows if r["bot"] == key]
            check(cash[key], b["cash"])
            require(len(group) == b["trades"], "incomplete trade history")
            by_bot[key] = summarize(group)
        return dict(asof=state["ts"], mode="matched_original_closes", minScore=MIN_SCORE,
                    notes="USDT. Independent original bots, potentially overlapping trades. "
                          "Gap exits are a subset. Missing windows excluded from both filters. "
                          "Exit spread and slippage already in fills. No portfolio replay.",
                    total=summarize(rows), byBot=by_bot, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger")
    print(json.dumps(audit(parser.parse_args().ledger), allow_nan=False, ensure_ascii=False))
