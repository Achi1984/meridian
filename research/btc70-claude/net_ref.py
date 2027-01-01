"""Referenz fuer den Nettoertrag eines linearen USDT-Kontrakts (isolierte Forschung).

Rendite als Dezimalzahl auf die eingesetzte Margin (Einstiegspreis / Hebel).
Keine Liquidation, keine Order- oder Betriebslogik.
"""
import math


def net(entry, exit, carry, side, bp, leverage):
    """Nettorendite auf Margin je Basiseinheit.

    side: 1 Long, -1 Short.
    carry: Summe (Fundingrate * Preis) je Basiseinheit; positiv kostet Long
        (und bringt Short), negativ umgekehrt.
    bp: Gebuehr in Basispunkten je Seite auf den jeweiligen Umsatz
        (Einstieg: entry, Ausstieg: exit).
    """
    if side not in (1, -1):
        raise ValueError("side muss 1 oder -1 sein")
    vals = (entry, exit, carry, bp, leverage)
    if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in vals):
        raise ValueError("Eingaben muessen endliche Zahlen sein")
    if entry <= 0 or exit <= 0:
        raise ValueError("Preise muessen positiv sein")
    if leverage <= 0:
        raise ValueError("leverage muss positiv sein")
    if bp < 0:
        raise ValueError("bp darf nicht negativ sein")
    pnl = side * (exit - entry)
    fees = bp / 10000.0 * (entry + exit)
    return (pnl - side * carry - fees) / (entry / leverage)
