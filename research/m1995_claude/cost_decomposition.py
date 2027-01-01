"""Unabhängige Referenz: Kostenzerlegung für ALGO Long (nur Offline, synthetisch).

Zerlegung eines Long-Trades:
  brutto  = (VWAP_aus - VWAP_ein) * Menge
  gebühr  = 7 bp je Seite auf den Nominalwert jeder Seite
  funding = signiert aus Sicht des Long: positive Rate => Long zahlt (negativ)
  netto   = brutto - gebühr + funding
BBO ist je Zeitpunkt optional. Schlupf gegen die Mitte (Mid) ist nur eine
Zuordnung innerhalb von brutto; fehlt das BBO, ist der Wert None (unbekannt),
nie 0. Das Netto hängt nicht vom BBO ab.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable, Optional, Sequence, Tuple

FEE_BP_PER_SIDE = Decimal("7")
BP = Decimal("10000")

Fill = Tuple[Decimal, Decimal]  # (Preis, Menge)
Bbo = Optional[Tuple[Decimal, Decimal]]  # (Bid, Ask) oder None


def vwap(fills: Sequence[Fill]) -> Decimal:
    qty = sum((q for _, q in fills), Decimal(0))
    if not fills or qty <= 0:
        raise ValueError("Fills mit positiver Gesamtmenge nötig")
    if any(p <= 0 or q <= 0 for p, q in fills):
        raise ValueError("Preis und Menge müssen positiv sein")
    return sum((p * q for p, q in fills), Decimal(0)) / qty


def mid(bbo: Bbo) -> Optional[Decimal]:
    if bbo is None:
        return None
    bid, ask = bbo
    if bid <= 0 or ask < bid:
        raise ValueError("ungültiges BBO")
    return (bid + ask) / 2


@dataclass(frozen=True)
class Decomposition:
    quantity: Decimal
    entry_vwap: Decimal
    exit_vwap: Decimal
    gross: Decimal
    fees: Decimal
    funding: Decimal
    net: Decimal
    entry_slippage: Optional[Decimal]  # Kosten vs. Mid, None = BBO fehlt
    exit_slippage: Optional[Decimal]
    slippage_known: bool


def decompose(
    entry_fills: Sequence[Fill],
    exit_fills: Sequence[Fill],
    funding: Iterable[Tuple[Decimal, Decimal]] = (),
    entry_bbo: Bbo = None,
    exit_bbo: Bbo = None,
    fee_bp: Decimal = FEE_BP_PER_SIDE,
) -> Decomposition:
    """funding: Paare (Rate je Intervall, Nominal); positive Rate => Long zahlt."""
    qty_in = sum((q for _, q in entry_fills), Decimal(0))
    qty_out = sum((q for _, q in exit_fills), Decimal(0))
    if qty_in != qty_out:
        raise ValueError("Ein- und Ausstiegsmenge müssen übereinstimmen")
    v_in, v_out = vwap(entry_fills), vwap(exit_fills)
    gross = (v_out - v_in) * qty_in
    fees = (v_in * qty_in + v_out * qty_out) * fee_bp / BP
    fund = -sum((r * n for r, n in funding), Decimal(0))
    m_in, m_out = mid(entry_bbo), mid(exit_bbo)
    s_in = None if m_in is None else (v_in - m_in) * qty_in
    s_out = None if m_out is None else (m_out - v_out) * qty_out
    return Decomposition(
        quantity=qty_in, entry_vwap=v_in, exit_vwap=v_out, gross=gross,
        fees=fees, funding=fund, net=gross - fees + fund,
        entry_slippage=s_in, exit_slippage=s_out,
        slippage_known=s_in is not None and s_out is not None,
    )
