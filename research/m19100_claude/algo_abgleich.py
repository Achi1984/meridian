"""M19.99 ALGO-Abgleich: unabhängige Referenz. Nur synthetisch, offline, ohne Netz/Orders.

Paarung ausschließlich über (Konto, Signalzeit in ms). Doppelte Schlüssel
werden abgelehnt, nichts wird geraten. Offene (nur Algo) und fehlende
(nur Gegenseite) Fälle werden getrennt. Netto-Differenz nur über Paare.
Sperre: Signalzeiten ab 2027-01-01 00:00 Europe/Vienna werden abgelehnt.
"""
from dataclasses import dataclass
from decimal import Decimal
from datetime import datetime
from zoneinfo import ZoneInfo

SPERRE_MS = int(datetime(2027, 1, 1, tzinfo=ZoneInfo("Europe/Vienna")).timestamp() * 1000)


class AbgleichFehler(ValueError):
    pass


@dataclass(frozen=True)
class Eintrag:
    konto: str
    signal_ms: int
    usdt: Decimal


@dataclass(frozen=True)
class Ergebnis:
    paare: tuple  # (algo, gegenseite)
    offen: tuple  # nur Algo-Signal, Gegenseite fehlt noch
    fehlend: tuple  # nur Gegenseite, kein Algo-Signal
    netto_differenz_usdt: Decimal  # Summe(Gegenseite - Algo) über Paare


def _pruefe(e, seite):
    if not isinstance(e.konto, str) or not e.konto:
        raise AbgleichFehler(f"{seite}: Konto fehlt")
    if isinstance(e.signal_ms, bool) or not isinstance(e.signal_ms, int):
        raise AbgleichFehler(f"{seite}: Signalzeit muss ganze Millisekunden sein")
    if e.signal_ms < 0:
        raise AbgleichFehler(f"{seite}: Signalzeit negativ")
    if e.signal_ms >= SPERRE_MS:
        raise AbgleichFehler(f"{seite}: Signalzeit ab 2027 Europe/Vienna gesperrt")
    if not isinstance(e.usdt, Decimal) or not e.usdt.is_finite():
        raise AbgleichFehler(f"{seite}: USDT muss endliches Decimal sein")


def _index(eintraege, seite):
    idx = {}
    for e in eintraege:
        _pruefe(e, seite)
        k = (e.konto, e.signal_ms)
        if k in idx:
            raise AbgleichFehler(f"{seite}: doppelter Schlüssel {k}")
        idx[k] = e
    return idx


def abgleich(algo, gegenseite):
    a = _index(algo, "algo")
    g = _index(gegenseite, "gegenseite")
    schluessel = sorted(a.keys() & g.keys())
    paare = tuple((a[k], g[k]) for k in schluessel)
    offen = tuple(a[k] for k in sorted(a.keys() - g.keys()))
    fehlend = tuple(g[k] for k in sorted(g.keys() - a.keys()))
    netto = sum((y.usdt - x.usdt for x, y in paare), Decimal(0))
    return Ergebnis(paare, offen, fehlend, netto)
