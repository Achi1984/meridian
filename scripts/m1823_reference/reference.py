"""M18.23 unabhängige Referenzrechnung (reine Python-Standardbibliothek).

Grenzen: Handgerechnete Formeln für Signal, Hedge und Holm. Keine Rohdaten,
keine Datenzugriffe, keine Bestätigung von Rohdatenergebnissen.
"""
import math

N_TESTS = 320  # 12*25 + 20


def signal(eth, btc, eth_prev, btc_prev):
    """True, wenn Z > 0 mit Z = (eth-btc) - (eth_prev-btc_prev). Z <= 0 -> False."""
    z = (eth - btc) - (eth_prev - btc_prev)
    return z > 0


def hedged(alt_net, beta, anchor_return, anchor_funding, anchor_fee_cost):
    """Netto-Dezimalrendite pro Bruttonominal (Alt-Short + Anker-Hedge).

    alt_net: Rendite des Alt-Shorts je Alt-Nominal, bereits nach Kosten/Funding.
    beta: signiertes Beta; Ankernominal = beta * Alt-Nominal (beta>0 -> Anker long).
    anchor_return: einfache, nach Teilgewichten gemittelte Long-Rendite des Ankers.
    anchor_funding: vorzeichenbehafteter kumulierter Fundingabzug des Long-Ankers
        (positiv = Long zahlt; ein Short-Anker erhält das Gegenteil).
    anchor_fee_cost: positive Gesamtgebühr je Anker-Nominal (richtungsunabhängig).
    Brutto = 1 + |beta| (Alt-Nominal 1).
    """
    anchor_pnl = beta * (anchor_return - anchor_funding) - abs(beta) * anchor_fee_cost
    return (alt_net + anchor_pnl) / (1.0 + abs(beta))


def holm(p):
    """Holm-Bonferroni-angepasste p-Werte (Reihenfolge wie Eingabe) für genau 320 Werte."""
    if len(p) != N_TESTS:
        raise ValueError("holm erwartet genau %d p-Werte" % N_TESTS)
    for v in p:
        if not (isinstance(v, (int, float)) and not math.isnan(v) and 0.0 <= v <= 1.0):
            raise ValueError("p-Werte müssen in [0, 1] liegen")
    m = len(p)
    order = sorted(range(m), key=lambda i: p[i])
    adj = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p[i]))
        adj[i] = running
    return adj
