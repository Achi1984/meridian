"""Unabhängige Referenz: Kostenzerlegung eines linearen Longs in USDT."""
import math


def _num(name, v, positive=False, nonneg=False):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError(f"{name} muss eine endliche Zahl sein")
    if positive and v <= 0:
        raise ValueError(f"{name} muss > 0 sein")
    if nonneg and v < 0:
        raise ValueError(f"{name} muss >= 0 sein")
    return float(v)


def legs(entry, exit_price, notional, funding_per_unit, entry_bp, exit_bp):
    """Gibt (Kursbeitrag, Einstiegsgebühr<=0, Ausstiegsgebühr<=0, Fundingbeitrag) zurück.

    Menge = notional / entry. Gebühr Einstieg auf notional, Ausstieg auf Menge*exit.
    funding_per_unit ist der gezahlte Betrag je Stück (positiv = gezahlt), der
    Beitrag ist daher -Menge*funding_per_unit.
    """
    entry = _num("entry", entry, positive=True)
    exit_price = _num("exit_price", exit_price, positive=True)
    notional = _num("notional", notional, nonneg=True)
    funding_per_unit = _num("funding_per_unit", funding_per_unit)
    entry_bp = _num("entry_bp", entry_bp, nonneg=True)
    exit_bp = _num("exit_bp", exit_bp, nonneg=True)
    qty = notional / entry
    price = qty * (exit_price - entry)
    fee_in = -notional * entry_bp / 10000.0
    fee_out = -qty * exit_price * exit_bp / 10000.0
    fund = -qty * funding_per_unit
    out = (price, fee_in + 0.0, fee_out + 0.0, fund + 0.0)
    if not all(math.isfinite(x) for x in out):
        raise ValueError("Ergebnis nicht endlich")
    return out
