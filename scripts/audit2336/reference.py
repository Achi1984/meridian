"""Unabhängige Referenzrechnung für Trailing und Squeeze (#2336).

Nur Standardbibliothek, reine Funktionen, keine Daten- oder Netzzugriffe.
Annahmen (aus dem Auftrag, nicht aus Daten):
- Short-Position. Squeeze = Preis steigt bei hohem Taker-Kaufanteil.
- Kerzen sind abgeschlossene 1-Minuten-Kerzen, Index = Minute, lückenlos.
- Signal aus Minute i ist erst nach deren Abschluss bekannt; Einstieg frühestens
  zum Open von Minute i+2.
- Trailing aus Tiefs: das Tief der Minute j wirkt erst ab Minute j+1.
- OI und Funding sind statisch (ein Wert, kein Zeitverlauf).
"""
from __future__ import annotations

from dataclasses import dataclass

WINDOW = 60
ENTRY_DELAY = 2


@dataclass(frozen=True)
class Candle:
    open: float
    high: float
    low: float
    close: float
    quote_volume: float      # Gesamtumsatz in USDT
    taker_buy_quote: float   # Taker-Kaufumsatz in USDT


@dataclass(frozen=True)
class Trade:
    signal_minute: int
    entry_minute: int
    entry_price: float
    exit_minute: int
    exit_price: float
    reason: str  # "stop" oder "ende"


def buy_pressure(candles, i, window=WINDOW):
    """Taker-Kaufumsatz / Gesamtumsatz über Minuten i-window+1..i.

    None, wenn das Fenster unvollständig ist oder der Umsatz 0 beträgt."""
    if i < window - 1 or i >= len(candles):
        return None
    w = candles[i - window + 1:i + 1]
    total = sum(c.quote_volume for c in w)
    if total <= 0:
        return None
    return sum(c.taker_buy_quote for c in w) / total


def window_return(candles, i, window=WINDOW):
    """Schluss der Minute i / Open der ersten Minute des Fensters - 1."""
    if i < window - 1 or i >= len(candles):
        return None
    first_open = candles[i - window + 1].open
    if first_open <= 0:
        return None
    return candles[i].close / first_open - 1.0


def is_squeeze_signal(candles, i, min_pressure, min_return,
                      oi=None, min_oi=None, funding=None, max_funding=None):
    """Signal nach Abschluss von Minute i. OI und Funding sind statische Filter."""
    if min_oi is not None and (oi is None or oi < min_oi):
        return False
    if max_funding is not None and (funding is None or funding > max_funding):
        return False
    p = buy_pressure(candles, i)
    r = window_return(candles, i)
    if p is None or r is None:
        return False
    return p >= min_pressure and r >= min_return


def trailing_stop_exit(candles, entry_minute, entry_price, stop_pct, trail_pct):
    """Short ab Open von entry_minute. Liefert (Minute, Preis, Grund).

    Stop in Minute j = min(entry_price, tiefstes Low der Minuten entry..j-1)
    ... jeweils * (1 + pct). Das Low von j selbst zählt erst ab j+1.
    Anfangsstop = entry_price*(1+stop_pct); Trailing-Stop = Tief*(1+trail_pct),
    es gilt der niedrigere (engere) Wert. Gap über den Stop: Fill zum Open.
    """
    stop = entry_price * (1.0 + stop_pct)
    for j in range(entry_minute, len(candles)):
        c = candles[j]
        if c.open >= stop:
            return j, c.open, "stop"
        if c.high >= stop:
            return j, stop, "stop"
        stop = min(stop, c.low * (1.0 + trail_pct))  # wirkt ab j+1
    return len(candles) - 1, candles[-1].close, "ende"


def run(candles, min_pressure, min_return, stop_pct, trail_pct, **filters):
    """Alle Trades. Mehrfachtrigger: Signale bei offener Position und Signale,
    deren Einstieg (i+2) nicht nach dem Ausstieg liegt, werden verworfen."""
    trades = []
    busy_until = -1  # letzte belegte Minute
    for i in range(WINDOW - 1, len(candles)):
        entry = i + ENTRY_DELAY
        if entry >= len(candles) or entry <= busy_until:
            continue
        if not is_squeeze_signal(candles, i, min_pressure, min_return, **filters):
            continue
        price = candles[entry].open
        ex_min, ex_price, why = trailing_stop_exit(
            candles, entry, price, stop_pct, trail_pct)
        trades.append(Trade(i, entry, price, ex_min, ex_price, why))
        busy_until = ex_min
    return trades
