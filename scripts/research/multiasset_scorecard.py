"""Publish the paired forward comparison as a human-readable snapshot."""
import json
from pathlib import Path
import sys


def render(card):
    accounts = card['accounts']
    status = {'pending': 'Ausstehend', 'completed': 'Abgeschlossen',
              'in_progress': 'Läuft'}[card['status']]
    rows = []
    for key, label in [('trendVolCapped', 'Trend mit Volatilitätsgrenze'),
                       ('holdVolCapped', 'Halten mit Volatilitätsgrenze')]:
        ledger = accounts[key]
        rows.append(f"| {label} | {ledger['netLiquidationUsd']:.2f} | {ledger['netPnlUsd']:+.2f}"
                    f" | {ledger['maxCloseDrawdownPct']:.2f} % |")
    gap = card['trendMinusHoldUsd']
    if gap is None:
        comparison = ('Die erste planmäßige Veröffentlichung für den 7. Dezember ist am '
                      '8. Dezember 2026 um 11:17 Uhr Wiener Zeit fällig.')
    elif card['leader'] == 'tie':
        comparison = 'Gleichstand beim Netto-PnL.'
    else:
        comparison = f'Der Trend liegt um {abs(gap):.4f} USD ' + ('vor Halten.' if gap > 0 else 'hinter Halten.')
    return '\n'.join([
        '# Meridian · ETF-Vorwärtsvergleich', '',
        f"**{status}** · {card['pairedSessions']} gemeinsame NYSE-Handelstage.", '',
        f"Testzeitraum {card['scheduledForwardStart']} bis {card['scheduledForwardEnd']}.",
        f"Marktdaten bis {card['marketDataThrough']}. Berechnet am {card['generatedAt']} (UTC).", '',
        '| Papierkonto | Liquidationswert (USD) | Netto-PnL (USD) | Max. Rückgang |',
        '|---|---:|---:|---:|', *rows, '', comparison, '',
        'Je 1.000 USD Startkapital für SPY, GLD und SLV. Jede Position wird beim Einstieg anhand '
        'der Schwankungen der letzten 20 Handelstage begrenzt. Das Modell berechnet je Kauf und Verkauf 0,10 % Kosten.',
        '', 'Der Lauf rekonstruiert alle abgeschlossenen Sitzungen aus Tageskursen. '
        'Auch nachgeholte Sitzungen enthalten modellierte Eröffnungspreise. '
        'Die Zeitangabe oben bezeichnet die tatsächliche Berechnung.', '',
    ])


if __name__ == '__main__':
    data = json.loads(Path(sys.argv[1]).read_text())
    Path(sys.argv[2]).write_text(render(data['forwardScorecard']))
