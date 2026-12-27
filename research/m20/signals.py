"""M20.31–40, offline diagnostics. All timestamps are aware and all returns fractional."""
import csv
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from math import isfinite, fsum
from pathlib import Path
from statistics import correlation, mean
from zoneinfo import ZoneInfo

UTC = timezone.utc
END = datetime(2026, 12, 1, tzinfo=UTC)
LAGS = (1, 5, 15, 30, 60)


def stamp(t):
    if not isinstance(t, datetime) or t.utcoffset() is None or t >= END:
        raise ValueError("outside historical sample or timezone missing")
    return t.astimezone(UTC)


def valid(*xs):
    return all(type(x) in (float, int) and isfinite(x) for x in xs)


def gb_results():
    """Frozen original benchmark at its own fees. No refit."""
    data = Path(__file__).with_name("gb_original.csv").read_bytes()
    if sha256(data).hexdigest() != "42e2a202f5cfafc89de0fa94b14b474ab2b2de1dad3e6bbfebe386987e818e32":
        raise ValueError("unexpected GB snapshot")
    return {r["rule"]: (int(r["n"]), float(r["bp"]), float(r["double"]))
            for r in csv.DictReader(data.decode().splitlines())}


def osiris(at, received, families):
    """Normalized family -> (observed_at, scalar). None means unavailable."""
    at = stamp(at)
    if received is None or stamp(received) > at:
        return None, None
    def read(key):
        when, value = families.get(key, (None, None))
        if (when is not None and stamp(when) <= received
                and at - when <= timedelta(seconds=90) and valid(value)):
            return value
    score, flow, pct, short = map(read, ("SCORE", "FLOW", "PCT_5M", "SHORT_5M"))
    long = score >= 1 and flow > 0 if valid(score, flow) else None
    veto = pct > 0 and flow > 0 and short > 0 if valid(pct, flow, short) and short >= 0 else None
    return long, veto


def coverage(samples):
    """Each candidate must have one row, including quota or outage gaps."""
    results = [osiris(*s) for s in samples]
    return len(results), *(sum(r[i] is not None for r in results) for i in (0, 1))


def pressure(at, low15, high15, close, prev5, volume5, buy5, btc15,
             bar_low, bar_high, volume, buy):
    """GB26 warning and GB28 confirmation, all completed bars."""
    stamp(at)
    if (not valid(low15, high15, close, prev5, volume5, buy5, btc15, bar_low,
                  bar_high, volume, buy) or not 0 < low15 <= high15 or prev5 <= 0
            or not 0 < bar_low <= close <= bar_high or not 0 <= buy5 <= volume5
            or not 0 <= buy <= volume):
        raise ValueError("invalid bar")
    warning = (btc15 <= 0 and close < prev5 and high15 > low15 and
               low15 <= close <= low15 + (high15 - low15)/4 and buy5 < volume5/2)
    continuation = (bar_high > bar_low and close <= bar_low + (bar_high-bar_low)/4
                    and buy < volume/2)
    return warning, continuation


def weak_bounce(signal_at, known_at, close, after5, old_low):
    if stamp(known_at) - stamp(signal_at) != timedelta(minutes=5):
        raise ValueError("GB27 requires a completed five-minute interval")
    if not valid(close, after5, old_low) or min(close, after5, old_low) <= 0:
        raise ValueError("invalid prices")
    return close < after5 < old_low


def lag_report(driver, follower):
    """Exact minute return pairs within identical exchange session IDs. No filling."""
    for series in (driver, follower):
        for t, (session, value) in series.items():
            stamp(t)
            if t.second or t.microsecond or session is None or not valid(value):
                raise ValueError("invalid minute")
    report = {}
    for lag in LAGS:
        pairs = []
        for t, (session, x) in driver.items():
            match = follower.get(t + timedelta(minutes=lag))
            if match and match[0] == session:
                pairs.append((x, match[1]))
        corr = None
        if len(pairs) >= 3:
            x, y = zip(*pairs)
            if min(len(set(x)), len(set(y))) >= 2:
                corr = correlation(x, y)
        report[lag] = len(pairs), corr
    return report


def weekend(friday, monday, crypto_start, crypto_end, equity_open, equity_after):
    """Regular sessions only. Crypto measured through Monday open, equity thereafter."""
    fri, mon = (stamp(t).astimezone(ZoneInfo("America/New_York")) for t in (friday, monday))
    if (fri.weekday() != 4 or mon.date() - fri.date() != timedelta(days=3)
            or fri.time().isoformat() != "16:00:00" or mon.time().isoformat() != "09:30:00"
            or not valid(crypto_start, crypto_end, equity_open) or
            min(crypto_start, crypto_end, equity_open) <= 0):
        raise ValueError("expected regular Fri close and Mon open")
    result = {}
    for t, price in equity_after.items():
        minutes = (stamp(t) - stamp(monday)).total_seconds()/60
        if minutes not in LAGS or not valid(price) or price <= 0:
            raise ValueError("invalid horizon or price")
        result[int(minutes)] = price/equity_open - 1
    return crypto_end/crypto_start - 1, result


def vintage(at, revisions):
    """One indicator, latest known period and latest available revision."""
    at = stamp(at)
    seen = {}
    for period, released, received, value in revisions:
        key = stamp(period), stamp(released), stamp(received)
        if not key[0] <= key[1] <= key[2] or not valid(value):
            raise ValueError("invalid vintage")
        if key[2] <= at:
            if key in seen and seen[key] != value:
                raise ValueError("contradictory revisions")
            seen[key] = value
    return seen[max(seen)] if seen else None


def squeeze(at, price_return, oi_return, funding, short_liquidations):
    """Fixed diagnostic only. Values observed at the decision timestamp."""
    stamp(at)
    if not valid(price_return, oi_return, funding, short_liquidations) or short_liquidations < 0:
        return None
    return price_return > 0 and oi_return > 0 and funding < 0 and short_liquidations > 0


def venue_net(at, gross, signed_funding, fee_bp, half_spread_bp, slippage_bp):
    """Symmetric one-way assumptions per venue. Funding credits positive."""
    stamp(at)
    if not valid(gross, signed_funding, fee_bp, half_spread_bp, slippage_bp) or min(
            fee_bp, half_spread_bp, slippage_bp) < 0:
        raise ValueError("invalid venue assumptions")
    return gross + signed_funding - 2*(fee_bp+half_spread_bp+slippage_bp)/10000


def robust(rows):
    """Fixed-notional trades (entry, exit, gross fraction, signed funding fraction)."""
    groups = {"2022-23": [], "2024-Nov26": []}
    for entry, exit_at, gross, funding in rows:
        a, b = stamp(entry), stamp(exit_at)
        if a.year < 2022 or b <= a or (a.year < 2024 <= b.year):
            raise ValueError("invalid or cross-window trade")
        groups["2022-23" if a.year < 2024 else "2024-Nov26"].append((b, gross, funding))
    report = {}
    for window, trades in groups.items():
        for bp in (7, 14):
            net, weeks = [], defaultdict(list)
            for t, gross, funding in trades:
                value = venue_net(t, gross, funding, bp, 0, 0)
                net.append(value)
                weeks[t.isocalendar()[:2]].append(value)
            def trimmed(values):
                return fsum(sorted(values)[:-5]) if len(values) > 5 else None
            report[window, bp] = dict(n=len(net), weeks=len(weeks),
                mean_bp=mean(net)*10000 if net else None, total=fsum(net) if net else None,
                ex5_trades=trimmed(net), ex5_weeks=trimmed([fsum(w) for w in weeks.values()]))
    return report
