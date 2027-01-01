"""Unabhängige Referenz: Gold-Nominalwert (M13.01, Referenz für #2250).

Nur Standardbibliothek, Decimal-Rechnung. Keine Plattform- oder Orderanbindung.
"""
from dataclasses import dataclass
from decimal import Decimal, ROUND_FLOOR

NOMINAL_CAP_USD = Decimal("40000")
NOMINAL_CAP_FRACTION = Decimal("0.40")
RISK_FRACTION = Decimal("0.006")
STOP_FRACTION = Decimal("0.015")


class Gesperrt(ValueError):
    """Eingaben unvollständig oder ungültig: keine Order."""


@dataclass(frozen=True)
class Ergebnis:
    nominal_usd: Decimal  # Obergrenze aus Kappe und Risiko
    lots: Decimal         # auf Lotschritt abgerundet, 0 wenn unter Mindestlot
    handelbar: bool
    grund: str = ""


def _dec(name, value, positive=True):
    if value is None or isinstance(value, float) or isinstance(value, bool):
        raise Gesperrt(f"{name} fehlt oder ist kein exakter Wert")
    try:
        d = Decimal(value)
    except Exception:
        raise Gesperrt(f"{name} nicht lesbar")
    if not d.is_finite() or (positive and d <= 0):
        raise Gesperrt(f"{name} muss endlich und positiv sein")
    return d


def max_nominal(balance_usd):
    """min(40000, 40 % Kontostand, Risikogrenze 0,6 % / 1,5 % Stop). Kein Hebel."""
    bal = _dec("Kontostand", balance_usd)
    risk_nominal = bal * RISK_FRACTION / STOP_FRACTION
    return min(NOMINAL_CAP_USD, bal * NOMINAL_CAP_FRACTION, risk_nominal)


def size_lots(balance_usd, price_usd, units_per_lot, lot_step, min_lot):
    """Lots für Gold. Fehlende/ungültige Einheiten -> Gesperrt."""
    nominal = max_nominal(balance_usd)
    price = _dec("Preis", price_usd)
    units = _dec("Einheiten je Lot", units_per_lot)
    step = _dec("Lotschritt", lot_step)
    minimum = _dec("Mindestlot", min_lot)
    raw = nominal / (price * units)
    lots = (raw / step).to_integral_value(rounding=ROUND_FLOOR) * step
    if lots < minimum:
        return Ergebnis(nominal, Decimal(0), False, "unter Mindestlot, kein Aufrunden")
    return Ergebnis(nominal, lots, True)
