"""Young cap50 maker replay. Research only. No network or account access.

One unlevered portfolio per variant, independent 1,000 USDT budgets.
Stress subtracts one extra set of fees at unchanged fills and quantities.
End marks include exit fees. Funding is positive for payments. Stops are
simulated at the worse of gap open and trigger, wall exits at next open.
"""
from collections import defaultdict
from datetime import datetime, timezone
from hashlib import sha256
from itertools import product
import json
from math import fsum, isclose
from pathlib import Path
import sys

from cause114 import write
from report114 import groups, panels, ROOT
from sim114 import (START, TEST, END, FIRST, LAST, BAR, FEE, MAKER, DEPTH, HOLD,
                    prepare, correlations, select, distance)
from gates120 import init_wall, mark_wall, size_cap, funding_gate

DAY = 86400000
PHASES = ('bull', 'neutral', 'bear', 'unknown')


def load(folder):
    meta = json.loads((folder/'manifest.json').read_text())
    if (meta['start'], meta['test_start'], meta['end_exclusive']) != (START, TEST, END):
        raise ValueError('calendar')
    periods, _ = panels({}, meta)
    cap = json.loads((ROOT/'cap50.json').read_text())
    data, signals = {}, defaultdict(list)
    for i, _, _ in periods['young']:
        t = START+i*BAR
        coins = groups(cap[str(t)]['members'], [], t)['young']
        for c in sorted(coins.intersection(meta['markets']).difference(data)):
            if not c.isalnum():
                raise ValueError('coin')
            raw = (folder/(c+'.json')).read_bytes()
            if sha256(raw).hexdigest() != meta['markets'][c]['sha256']:
                raise ValueError('hash mismatch '+c)
            item = json.loads(raw)
            if len(item['bars']) != LAST:
                raise ValueError('calendar '+c)
            data[c] = prepare(c, item, signals)
    for rows in signals.values():
        rows.sort()
    periods, coverage = panels(data, meta)
    return data, select(signals, periods['young']), [r for r in coverage if r['group']=='young']


def simulate(data, signals, corr, phases, side, risk, wall, funding_filter, barometer,
             start=FIRST, end=LAST):
    if side not in ('long', 'short') or risk not in ('fixed', 'adaptive') or not 97 <= start < end:
        raise ValueError('variant')
    variant = f'{side}_{risk}_w{int(wall)}_f{int(funding_filter)}_b{int(barometer)}'
    sign = 1 if side == 'long' else -1
    gate = init_wall()
    cash = peak = equity = 1000.
    cost = funding = dd = open_cost = 0.
    held = {}
    daily, trades = [], []
    flatten = None
    halt_utc = ""
    tally = dict(signals=0, volume_blocked=0, phase_blocked=0, funding_blocked=0,
                 funding_unknown=0, funding_costly=0,
                 corr_blocked=0, cash_blocked=0, orders=0, marketable=0, unreached=0,
                 excluded=0, fills=0, stops=0, gap_exits=0)

    def book(c, i, x, reason):
        nonlocal cash, cost
        p = held.pop(c)
        value = p['qty']*x
        gross = sign*(value-p['amount'])
        exit_fee = value*FEE
        fees = p['amount']*MAKER + exit_fee
        if reason != 'open':
            cash += p['amount'] + gross - exit_fee
            cost += exit_fee
        trades.append(dict(variant=variant, coin=c, entry_i=p['at'], exit_i=i,
                           phase=p['phase'], entry=p['entry'], exit=x,
                           amount=p['amount'], gross=gross, cost=fees,
                           funding=p['funding'], net=gross-fees-p['funding'], reason=reason))

    for i in range(start, end):
        t = START+i*BAR
        phase = phases[t//DAY*DAY]
        if phase not in PHASES:
            raise ValueError('phase')
        for c, p in sorted(held.items()):
            opens, closes, _, rates, gaps, _ = data[c]
            if opens[i] == 0 or i in gaps:
                # Missing data known only now. Do not select fills on future completeness.
                tally['gap_exits'] += 1
                book(c, i-1, closes[i-1], 'gap')
                continue
            pay = sign*p['qty']*opens[i]*rates.get(i, 0.)
            cash -= pay
            funding += pay
            p['funding'] += pay
            if flatten or i == p['at']+HOLD:
                book(c, i, opens[i], flatten or 'time')
        blocked = flatten or equity <= 0 or (wall and (gate['halted'] or gate['paused']))
        requests = {}
        available = cash
        for _, c, liquid in (() if blocked else signals.get(i, ())):
            if c in held:
                continue
            tally['signals'] += 1
            if not liquid:
                tally['volume_blocked'] += 1
                continue
            if barometer and phase != ('bull' if sign == 1 else 'bear'):
                tally['phase_blocked'] += 1
                continue
            if funding_filter:
                rates = data[c][3]
                history = [(START+k*BAR, rates[k]) for k in range(max(0, i-192), i) if k in rates]
                reason = funding_gate(side, t, history)['block']
                if reason:
                    tally['funding_costly' if reason == 'funding costly' else 'funding_unknown'] += 1
                    tally['funding_blocked'] += 1
                    continue
            if len(held)+len(requests) >= 3 or available < 1+MAKER:
                tally['cash_blocked'] += 1
                continue
            if any(corr(c, d, i) >= .65 for d in (*held, *requests)):
                tally['corr_blocked'] += 1
                continue
            dist = distance(data[c], i) if risk == 'adaptive' else None
            amount = size_cap(risk, equity, available, dist, side=side)
            if amount < 1:
                tally['cash_blocked'] += 1
                continue
            available -= amount*(1+MAKER)
            requests[c] = amount, dist
            tally['orders'] += 1

        # No missed limit or intrabar exit can fund another order this bar.
        for c, (amount, dist) in requests.items():
            opens, closes, lows, _, _, highs = data[c]
            limit = closes[i-1]*(1-sign*DEPTH)
            extreme = lows[i] if sign == 1 else highs[i]
            if not opens[i]:
                tally['excluded'] += 1
            elif sign*(opens[i]-limit) <= 0:
                tally['marketable'] += 1
            elif sign*(extreme-limit) >= 0:
                tally['unreached'] += 1
            else:
                tally['fills'] += 1
                cost += amount*MAKER
                cash -= amount*(1+MAKER)
                held[c] = dict(at=i, qty=amount/limit, amount=amount, funding=0.,
                               entry=limit, phase=phase,
                               stop=None if dist is None else limit*(1-sign*dist))
        if risk == 'adaptive':
            for c, p in list(held.items()):
                opens, _, lows, _, _, highs = data[c]
                stop = p['stop']
                if lows[i] <= stop if sign == 1 else highs[i] >= stop:
                    x = min(opens[i], stop) if sign == 1 else max(opens[i], stop)
                    tally['stops'] += 1
                    book(c, i, x, 'stop')
        value = fsum(data[c][1][i]*p['qty'] for c, p in held.items())
        open_cost = value*FEE
        collateral = value if sign == 1 else 2*fsum(p['amount'] for p in held.values())-value
        equity = cash+collateral-open_cost
        peak = max(peak, equity)
        dd = max(dd, 100*(1-equity/peak))
        flatten = mark_wall(gate, t+BAR, equity) if wall else None
        if flatten == 'halt' and not halt_utc:
            halt_utc = datetime.fromtimestamp((t+BAR)/1000, timezone.utc).isoformat()
        if (t+BAR) % DAY == 0:
            date = datetime.fromtimestamp(t/1000, timezone.utc).date().isoformat()
            daily.append(dict(variant=variant, date=date, equity=equity))

    count = len(held)
    closed = [x['net'] for x in trades]
    for c in sorted(held):
        book(c, end-1, data[c][1][end-1], 'open')
    net = equity-1000.
    if len(trades) != tally['fills'] or not isclose(fsum(x['net'] for x in trades), net, abs_tol=1e-6):
        raise ValueError('ledger discrepancy')
    best = fsum(sorted((x for x in closed if x > 0), reverse=True)[:3])
    summary = dict(variant=variant, side=side, risk=risk, wall=wall, funding_filter=funding_filter,
                   barometer=barometer, net=net, stress=net-cost-open_cost, dd=dd,
                   n=len(closed), open=count, realized=fsum(closed), gross=net+cost+open_cost+funding,
                   cost=cost+open_cost, funding=funding, without3=net-best,
                   halted=int(gate['halted']), halt_utc=halt_utc, daily_halts=gate['daily_halts'], **tally)
    return summary, daily, trades


def matrix(out, summaries, breakdown):
    lines = [
        '# Junge Altcoins · 32 Portfolios nach Kosten', '',
        '1. Dezember 2024 bis 30. November 2026 UTC, Binance USD-M. Jeder Lauf startet '
        'mit 1.000 USDT. Die bereits untersuchte Periode dient der Diagnose. '
        'Alle Beträge in USDT, Rückgang in Prozent vom bisherigen Hoch auf 15-Minuten-Basis.', '',
        '## Was änderte sich in bullischen Phasen?', '',
        'Die Zuordnung erfolgt nach der Phase beim Einstieg. Die folgenden vier Läufe '
        'haben weder Kontostopp noch Funding- oder Phasenfilter. Jede Zelle zeigt '
        'Nettoergebnis und Anzahl ausgeführter Einstiege. Unterschiede in den '
        'Ausführungen und im verfügbaren Kapital verhindern einen paarweisen Vergleich.', '',
        '| Richtung | Ausstieg | Bullisch | Neutral | Bärisch | Unklar |',
        '|---|---|---:|---:|---:|---:|',
    ]
    for row in summaries:
        if row['wall'] or row['funding_filter'] or row['barometer']:
            continue
        by_phase = {r['entry_phase']: r for r in breakdown if r['variant']==row['variant']}
        cells = [f"{by_phase[p]['net']:+.2f} ({by_phase[p]['fills']})" for p in PHASES]
        lines.append(f"| {row['side']} | {row['risk']} | " + ' | '.join(cells) + ' |')
    lines.extend(['', 'Die gesonderten Läufe mit Phasenfilter ändern auch die Kapitalbelegung '
                  'und die Auswahl gleichzeitig möglicher Einstiege. Ihre Beträge können daher '
                  'von der Aufteilung oben abweichen.', ''])
    for wall in (1,0):
        lines.extend(['## '+('Mit Kontostopp' if wall else 'Ohne Kontostopp · Kontrollgruppe'), '',
                      '| Richtung | Ausstieg | Filter | Fills | Netto | Gebühren | Funding | Rückgang % | Doppelte Gebühren | Ohne beste 3 | Halt ab UTC |',
                      '|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|'])
        for r in summaries:
            if r['wall'] != wall:
                continue
            filters = ('keiner','Phase','Funding','beide')[2*r['funding_filter']+r['barometer']]
            lines.append(f"| {r['side']} | {r['risk']} | {filters} | {r['fills']} | {r['net']:+.2f} | "
                         f"{r['cost']:.2f} | {r['funding']:+.2f} | {r['dd']:.2f} | {r['stress']:+.2f} | "
                         f"{r['without3']:+.2f} | {r['halt_utc'][:10] or '–'} |")
        lines.append('')
    lines.extend([
        '## Leseschlüssel', '',
        '- Historischer Top-50-Korb nach Marktkapitalisierung. Alter unter 365 Tagen zum '
        'Monatsbeginn gemäß Aufnahmedatum der Datenquelle. Fehlende Kontrakte stehen in coverage.csv.',
        '- Höchstens drei gleichzeitige Positionen zu je maximal 200 USDT. '
        'Ab 0,65 Korrelation zu einer belegten oder reservierten Position entfällt der Einstieg.',
        '- fixed hält bis 480 Minuten ohne Kursstopp. adaptive setzt zusätzlich zwei ATR '
        'aus 14 Kerzen als Stoppabstand, begrenzt auf 1 bis 8 %, und plant inklusive Gebühren '
        'höchstens 0,5 % Kontorisiko. Kurslücken und Funding können den Verlust erhöhen.',
        '- Der Kontostopp pausiert nach 3 % Tagesverlust, bei 15 % Rückgang vom Hoch '
        'bleibt das Konto gesperrt. Abrechnung zum nächsten Eröffnungskurs. '
        'Spätere Tage bleiben mit dem Restguthaben im Verlauf.',
        '- Der Phasenfilter erlaubt Long nur in bullischen, Short nur in bärischen Phasen. '
        'Der Fundingfilter sperrt bei unklarer Datenlage oder über 0,10 % geschätzten '
        'Kosten je acht Stunden. Maßgeblich ist der höhere Wert aus letzter Rate und '
        '24-Stunden-Mittel, jeweils auf acht Stunden normiert.',
        '- Maker-Limit 0,05 % vom letzten Schlusskurs, Ausführung nur bei Durchhandel '
        'und nicht marktgängiger Eröffnung. 0,02 % Einstieg, 0,07 % Ausstieg, '
        'historisches Funding in allen Läufen. Positive Fundingbeträge sind Kosten. '
        'Kein historisches Orderbuch, keine Warteschlange, Lotrundung oder zusätzliche Slippage. '
        'Bei einer Datenlücke wird der letzte bekannte Schlusskurs als Ausstieg angesetzt.',
        '- Doppelte Gebühren und Abzug der drei besten positiven Abschlüsse sind '
        'Sensitivitätsrechnungen bei unveränderter Handelsfolge. Keine Neuberechnung der Positionsgrößen.',
        '', 'Details stehen in summary.csv und phases.csv.'])
    (out/'matrix.md').write_text('\n'.join(lines)+'\n')


def study(folder, out):
    days = json.loads((out/'barometer.json').read_text())
    phases = {int(t): v['phase'] for t, v in days.items()}
    data, signals, coverage = load(folder)
    write(out/'coverage.csv', coverage)
    corr = correlations(data)
    summaries, daily, breakdown, ledger = [], [], [], []
    for args in product(('short','long'), ('fixed','adaptive'), (0,1), (0,1), (0,1)):
        row, curve, trades = simulate(data, signals, corr, phases, *args)
        summaries.append(row)
        daily.extend(curve)
        ledger.extend(trades)
        for phase in PHASES:
            subset = [r for r in trades if r['phase'] == phase]
            breakdown.append(dict(variant=row['variant'], entry_phase=phase,
                                  days=sum(phases[t] == phase for t in range(TEST, END, DAY)),
                                  fills=len(subset), **{k:fsum(r[k] for r in subset)
                                  for k in ('gross','cost','funding','net')}))
    matrix(out, summaries, breakdown)
    write(out/'summary.csv', summaries)
    write(out/'daily.csv', daily)
    write(out/'phases.csv', breakdown)
    if ledger:
        write(out/'trades.csv', ledger)


if __name__ == '__main__':
    study(Path(sys.argv[1]), Path(sys.argv[2]))
