"""Synthetic mechanics only. No data loader, selection or promotion path.

Input: 12 consecutive aligned weeks, integer cents. Funding is signed cash
received. Risk is the declared budget per week, not a realized loss bound.
"""
from fractions import Fraction

START = 100_000
WEEKS = 12


def _validate(rows):
    if len(rows) != WEEKS:
        raise ValueError('require twelve complete weeks')
    for index, row in enumerate(rows):
        if len(row) != 6 or any(type(x) is not int for x in row):
            raise ValueError('expected week and five integer values')
        week, gross, fee, slip, funding, risk = row
        if week != index or min(fee, slip) < 0 or risk <= 0 or risk > START:
            raise ValueError('invalid week, cost or risk')


def _path(rows, factor, excluded):
    equity = peak = START
    worst = Fraction(0)
    for week, gross, fee, slip, funding, risk in rows:
        if week in excluded:
            continue
        if risk > equity:
            raise ValueError('insufficient equity for declared risk')
        equity += gross + funding - factor*(fee + slip)
        if equity <= 0:
            raise ValueError('insolvent path')
        peak = max(peak, equity)
        worst = max(worst, Fraction(peak-equity, peak))
    return equity - START, float(worst)


def compare(control, candidate):
    _validate(control)
    _validate(candidate)
    gains = []
    for left, right in zip(control, candidate):
        if left[-1] != right[-1]:
            raise ValueError('unequal weekly budgets')
        def net(row):
            return row[1] - row[2] - row[3] + row[4]
        gains.append(net(right) - net(left))
    # Freeze exclusions before changing costs. Nonpositive differences are always retained.
    removed = sorted((i for i in range(WEEKS) if gains[i] > 0),
                     key=lambda i: (-gains[i], i))[:5]
    result = dict(removed=removed, paired_weeks=WEEKS, synthetic=True)
    for key, factor, skipped in [('base', 1, []), ('double', 2, []),
                                 ('trimmed', 1, removed), ('combined', 2, removed)]:
        a, a_dd = _path(control, factor, skipped)
        b, b_dd = _path(candidate, factor, skipped)
        result[key] = dict(control=a, candidate=b, delta=b-a, control_dd=a_dd,
                           candidate_dd=b_dd, weeks=WEEKS-len(skipped))
    return result


if __name__ == '__main__':
    control = [(i, 100, 10, 5, 0, 500) for i in range(WEEKS)]
    candidate = [(i, 400 if i < 5 else 50, 20, 10, -5, 500) for i in range(WEEKS)]
    report = compare(control, candidate)
    print('## Mechaniktest · 12 künstliche Wochen · keine Marktevidenz')
    print('Beide starten mit 1.000 Einheiten und jeweils 5 Einheiten Wochenbudget.')
    print('Entfernt werden die bis zu fünf höchsten positiven Nettodifferenzen bei einfachen Kosten.')
    print('Doppelt zählt für Gebühren und Slippage. Funding bleibt unverändert.')
    print('\n| Fall | Wochen | Netto Kontrolle | Netto Variante | Differenz | Wochen-Drawdown Kontrolle / Variante |')
    print('|---|---:|---:|---:|---:|---:|')
    for name, key in [('Einfach', 'base'), ('Doppelt', 'double'),
                      ('Ohne Spitzenwochen', 'trimmed'), ('Beides', 'combined')]:
        r = report[key]
        print(f"| {name} | {r['weeks']} | {r['control']/100:.2f} | {r['candidate']/100:.2f} | "
              f"{r['delta']/100:+.2f} | {r['control_dd']:.2%} / {r['candidate_dd']:.2%} |")
