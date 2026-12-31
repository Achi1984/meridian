"""TS41 · Unabhängige Python-Referenz zur wöchentlichen USD-Abrechnung.

Reine Kontrollrechnung, keine Strategie und keine Marktdaten. Alle Zeiten UTC.
Woche k (0..52): Montagssignal 2024-01-01 + 7k Tage 00:00, Eintritt Dienstag
00:00, Austritt nächster Dienstag 00:00. Funding zählt im Intervall
(Eintritt, Austritt]: Slot am Eintritt zählt nicht, Slot am Austritt zählt.
Vorzeichen: Funding-Rate > 0 -> Long zahlt, Short erhält.
PnL je Position = Seite*Menge*(Austritt-Eintritt) + Funding - Kosten.
Funding = -Seite*Menge*Markpreis(Slot)*Rate(Slot), mit Markpreis, nicht Indexpreis.
Kosten = Satz*(Menge*Eintrittspreis + Menge*Austrittspreis), also auf Ein- und Ausstiegswert.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal

WEEKS = 53
START_MONDAY = datetime(2024, 1, 1, tzinfo=timezone.utc)
SLOT = timedelta(hours=8)
POSITIONS = 4


def to_utc(t) -> datetime:
    """datetime (naiv = UTC), ISO-String oder Epoche (s oder ms) -> UTC."""
    if isinstance(t, (int, float)):
        t = datetime.fromtimestamp(t / 1000 if abs(t) > 1e11 else t, timezone.utc)
    elif isinstance(t, str):
        t = datetime.fromisoformat(t.replace("Z", "+00:00"))
    if t.tzinfo is None:
        return t.replace(tzinfo=timezone.utc)
    return t.astimezone(timezone.utc)


def normalize_slot(t, slot: timedelta = SLOT) -> datetime:
    """Auf den Beginn des UTC-Slots abrunden (00/08/16 Uhr bei 8 h)."""
    t = to_utc(t)
    day = t.replace(hour=0, minute=0, second=0, microsecond=0)
    return day + ((t - day) // slot) * slot


def week_bounds(k: int) -> tuple[datetime, datetime, datetime]:
    """(Montagssignal, Eintritt, Austritt) der Woche k."""
    if not 0 <= k < WEEKS:
        raise ValueError("Woche außerhalb 0..52")
    signal = START_MONDAY + timedelta(days=7 * k)
    entry = signal + timedelta(days=1)
    return signal, entry, entry + timedelta(days=7)


def funding_slots(entry: datetime, exit_: datetime, slot: timedelta = SLOT) -> list[datetime]:
    """Alle Slots t mit entry < t <= exit."""
    t = normalize_slot(entry, slot)
    if t <= to_utc(entry):
        t += slot
    out = []
    while t <= to_utc(exit_):
        out.append(t)
        t += slot
    return out


@dataclass(frozen=True)
class Position:
    side: int  # +1 Long, -1 Short
    qty: Decimal
    entry_price: Decimal
    exit_price: Decimal
    marks: dict  # Slot -> Markpreis
    rates: dict  # Slot -> Funding-Rate


def _norm_map(m: dict, slot: timedelta) -> dict:
    out: dict = {}
    for t, v in m.items():
        s = normalize_slot(t, slot)
        if s in out:
            raise ValueError(f"doppelter Slot {s.isoformat()}")
        out[s] = Decimal(str(v))
    return out


def position_pnl(p: Position, entry, exit_, fee_rate, slot: timedelta = SLOT) -> dict:
    if p.side not in (1, -1):
        raise ValueError("side muss +1 oder -1 sein")
    fee_rate = Decimal(str(fee_rate))
    marks, rates = _norm_map(p.marks, slot), _norm_map(p.rates, slot)
    funding = Decimal(0)
    for s in funding_slots(entry, exit_, slot):
        if s not in marks or s not in rates:
            raise ValueError(f"fehlender Slot {s.isoformat()}")
        funding += -p.side * p.qty * marks[s] * rates[s]
    price = p.side * p.qty * (p.exit_price - p.entry_price)
    fees = fee_rate * (p.qty * p.entry_price + p.qty * p.exit_price)
    return {"price": price, "funding": funding, "fees": fees, "pnl": price + funding - fees}


def week_pnl(k: int, positions: list[Position], fee_rate, slot: timedelta = SLOT) -> dict:
    if len(positions) != POSITIONS:
        raise ValueError("genau vier Positionen erforderlich")
    _, entry, exit_ = week_bounds(k)
    parts = [position_pnl(p, entry, exit_, fee_rate, slot) for p in positions]
    return {key: sum((x[key] for x in parts), Decimal(0)) for key in ("price", "funding", "fees", "pnl")}


def run(weeks: list[list[Position]], fee_rate, slot: timedelta = SLOT) -> list[dict]:
    if len(weeks) != WEEKS:
        raise ValueError("genau 53 Wochen erforderlich")
    return [week_pnl(k, w, fee_rate, slot) for k, w in enumerate(weeks)]
