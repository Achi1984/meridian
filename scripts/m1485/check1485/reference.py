"""Unabhängige Referenzrechnung für Funding und Gebühren (M14.82, #2453).

Nur Standardbibliothek, nur synthetische Eingaben.
"""
from __future__ import annotations

import math

NOMINAL = 100.0  # USDT beim Einstieg


def _zahl(name: str, wert: object) -> float:
    if isinstance(wert, bool) or not isinstance(wert, (int, float)):
        raise ValueError(f"{name} muss eine Zahl sein")
    wert = float(wert)
    if not math.isfinite(wert):
        raise ValueError(f"{name} muss endlich sein")
    return wert


def net(entry: float, exit: float, paid: float, bps: float, side: str) -> float:
    """Nettoergebnis in USDT für 100 USDT Nominal.

    paid: signierte Fundingkosten des Longs in USDT (positiv: Long zahlt,
    Short erhält; negativ umgekehrt). bps: Gebühr je Seite auf das jeweilige
    Nominal (Einstieg 100, Ausstieg 100 * exit / entry).
    """
    if side not in ("long", "short"):
        raise ValueError("side muss 'long' oder 'short' sein")
    entry = _zahl("entry", entry)
    exit = _zahl("exit", exit)
    paid = _zahl("paid", paid)
    bps = _zahl("bps", bps)
    if entry <= 0 or exit <= 0:
        raise ValueError("entry und exit müssen positiv sein")
    if bps < 0:
        raise ValueError("bps darf nicht negativ sein")

    rendite = exit / entry - 1.0
    if side == "long":
        brutto = NOMINAL * rendite
        funding = -paid
    else:
        brutto = -NOMINAL * rendite
        funding = paid
    gebuehr = bps / 10_000.0 * (NOMINAL + NOMINAL * exit / entry)
    return brutto + funding - gebuehr
