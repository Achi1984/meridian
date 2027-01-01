"""Offline rule checks only. Rates are fractions, quantities use common coin units."""
from dataclasses import dataclass
from math import isfinite


def valid(*values):
    return all(type(x) in (float, int) and isfinite(x) for x in values)


@dataclass(frozen=True)
class Payment:
    end: int  # UTC seconds
    hours: int
    rate: float  # settled payment, not a forecast


def average(payments, hours, now):
    """Time-weighted 8h rate over a window ending at the last settlement."""
    if not payments or not valid(hours, now) or hours <= 0:
        return None
    end = payments[-1].end
    if not valid(end) or not 0 <= now - end < 28800:
        return None
    remaining, total = hours, 0.
    for p in reversed(payments):
        if (not valid(p.end, p.hours, p.rate) or p.hours not in (1, 2, 4, 8)
                or p.end != end or abs(p.rate) >= 1):
            return None
        used = min(remaining, p.hours)
        total += p.rate * used / p.hours
        remaining -= used
        if not remaining:
            return round(total * 8 / hours, 14)
        end -= p.hours * 3600
    return None


def carry_entry(payments, now, spot_impact, perp_impact, *, eligible, fresh,
                leverage, cost=.0038):
    """Caller confirms universe, expected settlement schedule and freshness."""
    rate = average(payments, 168, now)
    if (eligible is not True or fresh is not True or rate is None or rate <= .0002
            or any(p.rate <= 0 for p in payments[-3:])
            or not valid(spot_impact, perp_impact, leverage, cost)
            or not 0 < leverage <= 2 or not 0 < cost < 1
            or not all(0 <= i <= .0005 for i in (spot_impact, perp_impact))):
        return "BLOCK", None
    # One half only. Re-evaluate the second tranche independently later.
    return "HALF", cost / (3 * rate)


def carry_watch(payments, now, spot, short, margin_left, pending_seconds=None,
                *, fresh):
    """Margin fraction relative to initial margin. Reconcile residual legs first."""
    if not valid(spot, short) or min(spot, short) < 0:
        return "RECONCILE"
    if pending_seconds is not None:
        if not valid(pending_seconds) or pending_seconds < 0:
            return "RECONCILE"
        if pending_seconds >= 60:
            return "CANCEL_UNWIND"
    if spot == short == 0:
        return "FLAT" if pending_seconds is None else "WAIT"
    if short and not valid(margin_left):
        return "RECONCILE"
    if short and margin_left <= .30:
        return "CLOSE"
    if max(spot, short) > 1.02 * min(spot, short):
        return "WAIT" if pending_seconds is not None else "CLOSE"
    rate = average(payments, 72, now)
    if fresh is not True or rate is None:
        return "RECONCILE"
    return "HOLD" if rate > .00005 else "CLOSE"


@dataclass(frozen=True)
class Scan:
    mint_disabled: bool
    freeze_disabled: bool
    extensions_safe: bool
    liquidity_secured: bool
    pool_usd: float
    age_minutes: float
    top_ten_share: float
    buyers: int
    trades: int
    roundtrip_loss: float  # executable quote for the full ticket
    clean: bool  # caller verified origin, related wallets, red flags and timing


def gates(s):
    if not isinstance(s, Scan):
        return "MISSING"
    for field in ("mint_disabled", "freeze_disabled", "extensions_safe",
                  "liquidity_secured", "clean"):
        if getattr(s, field) is not True:
            return field
    if not valid(s.pool_usd, s.age_minutes, s.top_ten_share,
                 s.buyers, s.trades, s.roundtrip_loss):
        return "MISSING"
    if s.pool_usd < 100000:
        return "POOL"
    if s.age_minutes <= 60:
        return "AGE"
    if not 0 < s.top_ten_share < .25:
        return "HOLDERS"
    if type(s.buyers) != int or type(s.trades) != int or not 150 <= s.buyers <= s.trades:
        return "BUYERS"
    if s.buyers / s.trades < .30:
        return "VOLUME"
    if not 0 <= s.roundtrip_loss < .05:
        return "QUOTE"
    return "PASS"


def ticket(s, scan_seconds, price_ratio, opened, sol_return, wallet_usd,
           gas_sol, *, unique, simulation_ok):
    """Unique means no repeated mint today or shared creator/theme among open tickets."""
    if (gates(s) != "PASS" or unique is not True or simulation_ok is not True
            or not valid(scan_seconds, price_ratio, sol_return, wallet_usd, gas_sol)
            or type(opened) != int or not 0 <= opened < 5
            or not 0 <= scan_seconds <= 60 or not 0 < price_ratio <= 1.30
            or sol_return < -.08 or wallet_usd < 100 or gas_sol < .05):
        return 0
    return 10


def sell(stage, peak, quote_ratio, elapsed, quote_age, *, alert=False):
    """Return intent and updated peak. Increment stage only on confirmed fills.
    Fractions refer to the original ticket. No executable price means no booked sale.
    """
    if (type(stage) != int or stage not in (0, 1, 2)
            or not valid(peak, elapsed, quote_age) or peak < (1, 2, 3)[stage]
            or elapsed < 0 or quote_age < 0):
        return "RECONCILE", peak
    if quote_age >= 15 or alert is not False:
        return "EXIT_ALERT", peak
    if not valid(quote_ratio) or quote_ratio <= 0:
        return "REQUOTE", peak
    peak = max(peak, quote_ratio)
    if not stage:
        if quote_ratio <= .65:
            return "STOP", peak
        if quote_ratio >= 2:
            return "SELL_50", peak
        if elapsed >= 21600 and peak < 1.5:
            return "TIME", peak
    elif quote_ratio <= max(1., .65 * peak):
        return "TRAIL", peak
    elif stage == 1 and quote_ratio >= 3:
        return "SELL_25", peak
    return "HOLD", peak
