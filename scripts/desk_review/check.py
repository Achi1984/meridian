"""Offline diagnostic report for the fixed examples. No operational inputs."""
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
import json

from shadow import preview


def display(value):
    return f"{value:+.5f}" if abs(value) >= Decimal('0.000005') else "0.00000"


def example(equity=10000):
    account = dict(equity=equity, day_start=equity, week_start=equity,
                   peak=10000, open_risk=0, group_risk={}, stopped=False)
    plan = dict(side='long', group='btc', now_ms=10000000, quote_ms=9999999,
                heartbeat_ms=9999900, bid=43999, ask=44000, normal_spread=1,
                stop=41000, step=0.0001, cost_bp_per_side=10, gap_per_unit=20,
                min_notional=5, normal_qty=0.02)
    return account, plan


def audit(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 5:
        raise ValueError('review batch must contain one to five records')
    seen = set()
    for row in rows:
        key = row['source']
        if type(key) is not int or key <= 0 or key in seen:
            raise ValueError('missing or duplicate source')
        seen.add(key)
        if row['kind'] not in ('synthetic', 'monitoring') or row['decision'] not in ('hold', 'reject'):
            raise ValueError('no promotion path')
        if not all(isinstance(row[k], str) and row[k].strip() for k in ('rule', 'finding', 'gap')):
            raise ValueError('incomplete evidence')
    return rows


def briefing():
    rows = audit(json.loads(Path(__file__).with_name('review.json').read_text(encoding='utf-8')))
    print('## Meridian · Prüfbericht · Stand 29.12.2026')
    print('Keine Handelsfreigabe. Eingefrorene Befunde und synthetische Risikobeispiele.')
    for row in rows:
        print(f"\n- **{row['rule']}** (#{row['source']}, {row['kind']}, {row['decision']}) "
              f"{row['finding']} Offener Punkt: {row['gap']}")
    print('\n### Risikomodell · Beispiel Long')
    for equity in (10000, 9500, 9000):
        result = preview(*example(equity))
        if result['status'] == 'blocked':
            print(f"- Kapital {equity} · gesperrt ({result['reason']})")
        else:
            q = Fraction(result['quantity'])
            size = Decimal(q.numerator)/Decimal(q.denominator)
            print(f"- Kapital {equity} · {size} BTC · Planverlust {result['planned_risk']} USDT")
    print('\nVollständiges Versuchsregister und unabhängige Marktevidenz fehlen. Keine neue Auswahl.')


if __name__ == '__main__':
    import argparse
    from replay import contributions, stress
    parser = argparse.ArgumentParser()
    parser.add_argument("--btc", type=Path)
    args = parser.parse_args()
    rows = contributions(args.btc.read_bytes()) if args.btc else []
    checks = list(stress(rows)) if rows else []
    briefing()
    if not checks:
        print("BTC-Rohdaten in diesem Lauf nicht nachgerechnet.")
    for factor, delta, low, high in checks:
        print(f"BTC · {factor}× Gebühren · Δ {delta:+.4f} USDT · ohne je ein Paar {low:+.4f} bis {high:+.4f}")

    if rows:
        print("\n### BTC-Short · Teilausstieg minus bisheriger Ausstieg in USDT")
        print("Positive Werte sprechen im jeweiligen Paar für den Teilausstieg. Reihenfolge laut Journal.")
        print("\n| Paar | Kurs | Gebühren | Funding | Rest | Netto | Ohne dieses Paar |")
        print("|---|---:|---:|---:|---:|---:|---:|")
        totals = tuple(map(sum, zip(*rows)))
        for index, row in enumerate(rows, 1):
            values = (*row, totals[-1]-row[-1])
            print(f"| {index} | " + " | ".join(display(v) for v in values) + " |")
        print("| Gesamt | " + " | ".join(display(v) for v in totals) + " | – |")
        if checks[0][2] < 0 < checks[0][3]:
            print("\nDas Weglassen eines einzelnen Paars kann das Vorzeichen ändern. Keine Freigabe.")
