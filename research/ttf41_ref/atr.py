"""Unabhängige ATR14-Referenz (nur stdlib, keine externen Daten).

ATR14 = einfaches Mittel der letzten 14 True Ranges.
TR_t = max(high - low, |high - close_{t-1}|, |low - close_{t-1}|).
Dafür sind 15 Kerzen nötig (die älteste liefert nur den Vortagesschluss).
"""
from __future__ import annotations

import math
from typing import NamedTuple, Sequence

PERIOD = 14


class Candle(NamedTuple):
    open: float
    high: float
    low: float
    close: float


class InsufficientHistoryError(ValueError):
    """Weniger als period + 1 Kerzen."""


class InvalidOHLCError(ValueError):
    """Kerze mit nicht-numerischen, nicht-endlichen, nicht-positiven oder widersprüchlichen Werten."""


def _validate(index: int, candle: Sequence[float]) -> Candle:
    try:
        o, h, l, c = candle
    except (TypeError, ValueError):
        raise InvalidOHLCError(f"Kerze {index}: erwartet (open, high, low, close)") from None
    for name, v in (("open", o), ("high", h), ("low", l), ("close", c)):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise InvalidOHLCError(f"Kerze {index}: {name} ist nicht numerisch")
        if not math.isfinite(v):
            raise InvalidOHLCError(f"Kerze {index}: {name} ist nicht endlich")
        if v <= 0:
            raise InvalidOHLCError(f"Kerze {index}: {name} ist nicht positiv")
    if l > h:
        raise InvalidOHLCError(f"Kerze {index}: low > high")
    if not (l <= o <= h) or not (l <= c <= h):
        raise InvalidOHLCError(f"Kerze {index}: open/close außerhalb von low..high")
    return Candle(float(o), float(h), float(l), float(c))


def true_ranges(candles: Sequence[Sequence[float]]) -> list[float]:
    """True Ranges ab der zweiten Kerze (Länge n-1). Validiert alle Kerzen."""
    checked = [_validate(i, c) for i, c in enumerate(candles)]
    return [
        max(cur.high - cur.low, abs(cur.high - prev.close), abs(cur.low - prev.close))
        for prev, cur in zip(checked, checked[1:])
    ]


def atr14(candles: Sequence[Sequence[float]]) -> float:
    """ATR14 der zeitlich aufsteigend sortierten Kerzen (open, high, low, close)."""
    if len(candles) < PERIOD + 1:
        raise InsufficientHistoryError(
            f"{PERIOD + 1} Kerzen nötig, {len(candles)} vorhanden"
        )
    trs = true_ranges(candles)[-PERIOD:]
    return sum(trs) / PERIOD
