"""Independent synthetic-only feature contract for research issue #3135.

No data acquisition, broker, PineTS, model inference, or order interface.
Do not connect to a real feed until a versioned research contract is approved.
"""
import math
from dataclasses import dataclass

BAR_MS = 15 * 60 * 1000
DAY_MS = 96 * BAR_MS
CUTOFF_MS = 1798761600000  # 2027-01-01 00:00 UTC
SCHEMA = "meridian.closed-candle-confluence.synthetic.v1"
SYMBOLS = frozenset(("BTC", "ETH", "SOL", "LINK", "AVAX", "SUI"))
WARMUP = 250
LOOKBACK = 20
THRESHOLD = 70


@dataclass(frozen=True)
class Candle:
    venue: str
    instrument: str  # e.g. BTC-USDT-SWAP (synthetic only)
    start_ms: int
    end_ms: int  # exclusive boundary, normalize venue conventions upstream
    available_ms: int  # when this exact final version became known
    final: bool
    open: float
    high: float
    low: float
    close: float
    base_volume: float


def _integer(x):
    return type(x) is int


def _finite(x):
    return type(x) in (float, int) and abs(x) <= 1e15 and math.isfinite(x)


def _ema(values, n):
    # SMA seed, then causal exponential updates; independent convention.
    result = math.fsum(values[:n]) / n
    alpha = 2 / (n + 1)
    for value in values[n:]:
        result += alpha * (value - result)
    return result


def snapshot(candles, *, decision_ms, data_kind, venue, instrument):
    """Return one point-in-time research packet or fail closed with ValueError.

    Caller must provide immutable final versions observed by decision_ms.
    The synthetic label is a fixture convention, not a provenance/security
    boundary. Do not supply real datasets or attach execution.
    """
    if data_kind != "synthetic":
        raise ValueError("synthetic fixture only")
    if not _integer(decision_ms) or not 0 <= decision_ms < CUTOFF_MS:
        raise ValueError("decision outside permitted fixture window")
    if (not isinstance(venue, str) or not venue.strip()
            or not isinstance(instrument, str)
            or instrument not in {f"{s}-USDT-SWAP" for s in SYMBOLS}):
        raise ValueError("invalid series identifier")
    rows = tuple(candles)
    if len(rows) < WARMUP:
        raise ValueError("insufficient warmup")
    if not isinstance(rows[0], Candle) or not _integer(rows[0].start_ms):
        raise ValueError("invalid first candle")
    if rows[0].start_ms % DAY_MS:
        raise ValueError("history must start at UTC midnight")
    for i, row in enumerate(rows):
        if not isinstance(row, Candle):
            raise ValueError("invalid candle")
        if (row.venue, row.instrument) != (venue, instrument):
            raise ValueError("mixed series")
        if (not all(_integer(t) for t in (row.start_ms, row.end_ms, row.available_ms))
                or row.start_ms < 0 or row.start_ms % BAR_MS
                or row.end_ms != row.start_ms + BAR_MS
                or not row.end_ms <= row.available_ms <= decision_ms
                or row.final is not True):
            raise ValueError("invalid or not-yet-available final candle")
        if i and row.start_ms != rows[i - 1].end_ms:
            raise ValueError("gap, duplicate or out-of-order candle")
        if not all(_finite(v) for v in (row.open, row.high, row.low, row.close, row.base_volume)):
            raise ValueError("invalid numeric field")
        if (not 0 < row.low <= min(row.open, row.close)
                or max(row.open, row.close) > row.high or row.base_volume < 0):
            raise ValueError("invalid OHLCV bounds")
    last = rows[-1]
    if decision_ms - last.end_ms >= BAR_MS:
        raise ValueError("missing latest closed interval")
    closes = [r.close for r in rows]
    e9, e21, e50 = (_ema(closes, n) for n in (9, 21, 50))
    prior = rows[-(LOOKBACK + 1):-1]
    prior_high = max(r.high for r in prior)
    prior_low = min(r.low for r in prior)
    baseline = math.fsum(r.base_volume for r in prior) / LOOKBACK
    rvol = last.base_volume / baseline if baseline > 0 else None
    if rvol is not None and not math.isfinite(rvol):
        raise ValueError("nonfinite relative volume")
    session_start = last.start_ms - last.start_ms % DAY_MS
    session = [r for r in rows if r.start_ms >= session_start]
    total_volume = math.fsum(r.base_volume for r in session)
    # Typical-price OHLCV approximation, not trade-level VWAP.
    vwap = (math.fsum(((r.high + r.low + r.close) / 3) * (r.base_volume / total_volume)
                     for r in session) if total_volume > 0 else None)
    if vwap is not None and (not math.isfinite(vwap) or vwap <= 0):
        raise ValueError("nonfinite VWAP")
    span = last.high - last.low
    body = abs(last.close - last.open) / span if span > 0 else None
    upper = (last.high - max(last.open, last.close)) / span if span > 0 else None
    lower = (min(last.open, last.close) - last.low) / span if span > 0 else None
    volume_ok = rvol is not None and rvol >= 1.5
    long_factors = {
        "directional_body": body is not None and body >= .5 and last.close > last.open,
        "relative_volume": volume_ok,
        "ema_alignment": e9 > e21 > e50,
        "vwap_alignment": vwap is not None and last.close > vwap,
        "prior_range_break": last.close > prior_high,
    }
    short_factors = {
        "directional_body": body is not None and body >= .5 and last.close < last.open,
        "relative_volume": volume_ok,
        "ema_alignment": e9 < e21 < e50,
        "vwap_alignment": vwap is not None and last.close < vwap,
        "prior_range_break": last.close < prior_low,
    }
    long_score, short_score = 20 * sum(long_factors.values()), 20 * sum(short_factors.values())
    side, reason = "SKIP", "below_threshold_or_no_break"
    if body is None or vwap is None or rvol is None or last.base_volume <= 0:
        reason = "missing_or_degenerate_feature"
    elif long_score >= THRESHOLD and long_factors["prior_range_break"]:
        side, reason = "LONG", "fixed_rule"
    elif short_score >= THRESHOLD and short_factors["prior_range_break"]:
        side, reason = "SHORT", "fixed_rule"
    return {
        "schema": SCHEMA, "data_kind": data_kind, "venue": venue, "instrument": instrument,
        "bar_start_ms": last.start_ms, "bar_end_ms": last.end_ms,
        "bar_available_ms": last.available_ms, "decision_ms": decision_ms,
        "session_start_ms": session_start, "history_bars": len(rows),
        "features": {"open": last.open, "high": last.high, "low": last.low, "close": last.close,
                     "base_volume": last.base_volume, "body_fraction": body,
                     "upper_wick_fraction": upper, "lower_wick_fraction": lower,
                     "relative_volume_20": rvol, "ema9": e9, "ema21": e21, "ema50": e50,
                     "session_vwap_approx": vwap, "prior_high_20": prior_high,
                     "prior_low_20": prior_low},
        "long_factors": long_factors, "short_factors": short_factors,
        "long_score": long_score, "short_score": short_score,
        "research_label": side, "reason": reason, "execution_authorized": False,
    }
