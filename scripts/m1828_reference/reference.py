"""M18.28 unabhängige Kontrolle (Gegenprüfung zu #2590). Nur Standardbibliothek.

Isolierter Entwurf: keine Rohdatenbestätigung, keine Anbindung an Konten oder Orders.
"""
from decimal import Decimal

ZERO = Decimal(0)
HALF = Decimal("0.5")
PEER_SHARE = Decimal("0.8")  # mindestens 8 von 10 Vergleichscoins


def _d(x):
    if x is None:
        return None
    if isinstance(x, Decimal):
        return x
    return Decimal(str(x))


def flags(altret, breadth, prior, volume, rotation, peerweak):
    """Sechs Näherungen: [Distribution, Akkumulation, Rotation, Marktschwäche,
    Sektordruck, Erholung]. None, wenn ein benötigter Eingang fehlt.

    volume = Änderung des Tagesumsatzes (>0 steigend), prior = Breite 24h vorher,
    rotation = Altcoin-Rendite minus BTC, peerweak = Anteil schwacher Peers.
    """
    altret, breadth, prior, volume, rotation, peerweak = (
        _d(v) for v in (altret, breadth, prior, volume, rotation, peerweak))

    def need(*vals):
        return all(v is not None for v in vals)

    dist = (altret >= ZERO and breadth < prior and volume > ZERO) if need(altret, breadth, prior, volume) else None
    accu = (altret < ZERO and breadth > prior and volume > ZERO) if need(altret, breadth, prior, volume) else None
    rot = (rotation > ZERO) if need(rotation) else None
    weak = (altret < ZERO and breadth < HALF) if need(altret, breadth) else None
    sector = (peerweak >= PEER_SHARE and breadth >= HALF) if need(peerweak, breadth) else None
    recov = (breadth >= HALF and breadth > prior and prior < HALF) if need(breadth, prior) else None
    return [dist, accu, rot, weak, sector, recov]


def risk_return(ret, stop, fee, side):
    """Netto-Rendite je Stopprisiko: ret / (stop + fee*(2 - side*stop)); side +1 Long, -1 Short."""
    ret, stop, fee, side = _d(ret), _d(stop), _d(fee), _d(side)
    if side not in (1, -1):
        raise ValueError("side muss +1 oder -1 sein")
    denom = stop + fee * (2 - side * stop)
    if denom <= 0:
        raise ValueError("Nenner muss positiv sein")
    return ret / denom


def holm(p):
    """Holm-Bonferroni-angepasste p-Werte in Eingabereihenfolge (monoton, höchstens 1)."""
    n = len(p)
    order = sorted(range(n), key=lambda i: p[i])
    out = [None] * n
    run = 0
    for rank, i in enumerate(order):
        run = max(run, min(1, (n - rank) * p[i]))
        out[i] = run
    return out
