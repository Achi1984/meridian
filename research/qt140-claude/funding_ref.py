"""Isolierte Forschung QT131-135 (#3505): Finanzierungskontrolle, nur Standardbibliothek."""
from math import fsum, isfinite


def _num(x, name):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not isfinite(x):
        raise ValueError(f"{name} muss eine endliche Zahl sein")
    return float(x)


def stress(gross, fees, notionals, bps):
    """Netto in USD bei adverser Belastung.

    gross: Ergebnis vor Kosten, vorzeichenbehaftet.
    fees: Gebuehren, nichtnegativ.
    notionals: vorzeichenbehaftete Exposures je Fundingtermin.
    bps: nichtnegative Belastung je Termin in Basispunkten.
    Die Belastung wirkt stets adverse auf |notional|: netto = gross - fees - sum(|n| * bps / 1e4).
    Fehlt ein Betrag (None, auch in notionals), ist das Ergebnis None.
    Nicht endliche oder unzulaessig negative Werte loesen ValueError aus.
    """
    if notionals is None or any(v is None for v in (gross, fees, bps)):
        return None
    items = list(notionals)
    if any(n is None for n in items):
        return None
    g = _num(gross, "gross")
    f = _num(fees, "fees")
    b = _num(bps, "bps")
    if f < 0:
        raise ValueError("fees darf nicht negativ sein")
    if b < 0:
        raise ValueError("bps darf nicht negativ sein")
    load = fsum(abs(_num(n, "notional")) * b / 10000.0 for n in items)
    return float(g - f - load)
