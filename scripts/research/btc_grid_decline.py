"""Paired BTC-USDT spot-grid inventory experiment, using already collected 15m candles."""
from collections import deque
from datetime import datetime, timezone
import math

from btc_grid_paper import BAR, FEE, SLIP, quotes, settle
from btc_grid_window import valuation

DAY = 96 * BAR
LOOKBACK = 16
DISCOVERY = int(datetime(2026, 12, 3, tzinfo=timezone.utc).timestamp() * 1000)
FORWARD = DISCOVERY + DAY


def buy_gate(closes, paused):
    """Apply a signed version of the existing adaptive grid's 0.55 drift threshold."""
    displacement = closes[-1] - closes[0]
    travel = sum(abs(b - a) for a, b in zip(closes, closes[1:]))
    if paused:
        return not (displacement >= 0 and closes[-3] < closes[-2] < closes[-1])
    return travel > 0 and displacement < -0.55 * travel


def cohort(rows, as_of, start, end, archive_at=None):
    cutoff = min(as_of // BAR * BAR, end)
    scope = {"startInclusive": start, "endExclusive": end, "barsExpected": (end - start) // BAR}
    if archive_at is not None and start >= archive_at:
        return {**scope, "status": "archived", "barsCovered": 0}
    if cutoff <= start:
        return {**scope, "status": "scheduled" if as_of < start else "waiting", "barsCovered": 0}
    needed = [row for row in rows if start - LOOKBACK * BAR <= row["timestamp"] < cutoff]
    if [r["timestamp"] for r in needed] != list(range(start - LOOKBACK * BAR, cutoff, BAR)):
        return {**scope, "status": "unavailable", "reason": "incomplete_or_unordered_15m_history"}
    bars = []
    for row in needed:
        o, h, l, c = values = tuple(row[key] for key in ("open", "high", "low", "close"))
        if (row["closed"] is not True or not all(type(v) in (float, int) and math.isfinite(v)
                                               and v > 0 for v in values)
                or not l <= min(o, c) <= max(o, c) <= h):
            return {**scope, "status": "unavailable", "reason": "invalid_15m_candle"}
        bars.append(values)

    anchor = bars[LOOKBACK - 1][3]
    accounts = {name: {"cash": 500., "btc": 500 / anchor, "fees": 0., "fills": 0,
                       "cycles": 0, "buyFills": 0, "sellFills": 0}
                for name in ("fixed", "buyPause")}
    lots = {name: deque() for name in accounts}
    peak = dict.fromkeys(accounts, 1000.)
    max_dd = dict.fromkeys(accounts, 0.)
    max_dd_pct = dict.fromkeys(accounts, 0.)
    phase_bars = dict.fromkeys(("normal", "paused", "recovery"), 0)
    excess = dict.fromkeys(phase_bars, 0.)
    paused = False
    recovery_left = pause_count = resume_count = 0
    previous_gap = 0.
    for i in range(LOOKBACK, len(bars)):
        window = bars[i - LOOKBACK:i]
        was_paused = paused
        paused = buy_gate([bar[3] for bar in window], was_paused)
        if paused and not was_paused:
            pause_count += 1
            recovery_left = 0
        if was_paused and not paused:
            resume_count += 1
            recovery_left = LOOKBACK
        phase = "paused" if paused else "recovery" if recovery_left else "normal"
        phase_bars[phase] += 1
        recovery_left = max(0, recovery_left - 1)
        marks = {}
        for name, account in accounts.items():
            orders = quotes(window, account, True, anchor)
            if (name == "buyPause" and paused) or (archive_at is not None and needed[i]["timestamp"] >= archive_at):
                orders = [order for order in orders if order[0] == -1]
            mark = settle(account, orders, bars[i], 1, lots[name], count_sides=True)
            marks[name] = mark
            peak[name] = max(peak[name], mark)
            max_dd[name] = max(max_dd[name], peak[name] - mark)
            max_dd_pct[name] = max(max_dd_pct[name], (peak[name] - mark) / peak[name])
        current_gap = marks["buyPause"] - marks["fixed"]
        excess[phase] += current_gap - previous_gap
        previous_gap = current_gap

    arms = {}
    close = bars[-1][3]
    for name, account in accounts.items():
        arms[name] = dict(valuation(account["cash"], account["btc"], close),
                          fees=account["fees"], fills=account["fills"], cycles=account["cycles"],
                          buyFills=account["buyFills"], sellFills=account["sellFills"],
                          maxDrawdownUSDT=max_dd[name], maxDrawdownFraction=max_dd_pct[name])
    return {**scope, "status": "final" if cutoff == end else "collecting", "valuationAt": cutoff,
            "anchorPrice": anchor, "markPrice": close, "barsCovered": len(bars) - LOOKBACK,
            "arms": arms, "pauseEvents": pause_count, "resumeEvents": resume_count,
            "lastAppliedPhase": phase, "barsByPhase": phase_bars,
            "markExcessChangeByPhaseUSDT": excess, "markExcessVsFixedUSDT": previous_gap}


def report(rows, now, archive_at=None, prior=None):
    def evaluate(name, start, end):
        boundary = archive_at
        if prior is not None:
            snapshot = prior.get(name, {})
            if snapshot.get("status") in ("final", "unavailable"):
                return snapshot
            # A cohort without published inventory must never be endowed during retirement.
            if not snapshot.get("arms"):
                return {"startInclusive": start, "endExclusive": end, "barsExpected": (end-start)//BAR,
                        "status": "archived", "barsCovered": 0}
            boundary = min(archive_at, snapshot.get("archiveAt", snapshot["valuationAt"]))
        result = cohort(rows, now, start, end, boundary)
        if boundary is not None:
            result["archiveAt"] = boundary
        return result

    return {"protocol": "btc-fixed-grid-buy-pause-v1", "market": "OKX BTC-USDT spot",
            "bar": "15m", "currency": "USDT", "feeRate": FEE, "penetrationRate": SLIP,
            "retrospective": evaluate("retrospective", DISCOVERY, FORWARD),
            "forward": evaluate("forward", FORWARD, FORWARD + 7 * DAY)}
