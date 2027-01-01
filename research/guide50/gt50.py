"""GT01–20. Descriptive slices of the frozen Guide20 trend ledger. No new entries."""
import csv
import hashlib
import json
import math
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEDGER = HERE.parent / 'guide20' / 'ledger.txt'
if not LEDGER.exists():
    LEDGER = HERE / 'ledger.txt'
EXPECTED = '5ff4d95afda25390ede9db1ff2d1b696f4c5dfc58aba0c9531a2556549c115f3'
HOUR = 3600


def load_btc(path):
    prices = {}
    last = None
    with path.open(encoding='utf-8-sig', newline='') as stream:
        for record in csv.DictReader(stream):
            ts, close = int(record['ts']), Decimal(record['close'])
            if ts % HOUR or (last is not None and ts != last + HOUR):
                raise ValueError(f'gap, duplicate or unaligned BTC hour at {ts}')
            if not close.is_finite() or close <= 0:
                raise ValueError(f'invalid BTC close at {ts}')
            prices[ts + HOUR] = close
            last = ts
    return prices


def regime(prices, start):
    """Price keys are close times. Timestamp start is the next bar's opening time."""
    now = prices[start]
    then = prices[start - 168*HOUR]
    return int(now*100 > then*102) - int(now*100 < then*98)


def early_stop(t):
    if t['end'] < t['start'] or (t['end']-t['start']) % (4*HOUR):
        raise ValueError('bad 4h exit')
    return not t['forced'] and t['end']-t['start'] < 24*HOUR


def net(t, bp):
    e, x = t['entry'], t['exit']
    return (t['side']*(x-e)+t['funding']-(e+x)*bp/10000)/(abs(e-t['stop'])+.0016*e)


def read(prices):
    raw = LEDGER.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPECTED:
        raise ValueError('changed Guide20 ledger')
    rows = []
    for line in raw.decode().splitlines():
        if not line.startswith('FILL '):
            continue
        _, symbol, year, data = line.split(' ', 3)
        t = json.loads(data)
        if t['lane'] == 'trend':
            rows.append(dict(symbol=symbol, year=int(year), day=t['start']//86400,
                             state=regime(prices, t['start']), fast=early_stop(t),
                             base=net(t, 8), stress=net(t, 16), **t))
    if len(rows) != 1990 or not math.isclose(sum(t['base'] for t in rows), 219.88538, abs_tol=.00001):
        raise ValueError('unexpected baseline')
    return rows


def totals(rows, field):
    d = defaultdict(float)
    for t in rows:
        d[t[field]] += t['base']
    return d


def groups(rows):
    states = [(1,'BTC aufwärts'), (-1,'BTC abwärts'), (0,'BTC seitwärts')]
    yield 'Alle', rows
    for s, label in states:
        yield label, [t for t in rows if t['state']==s]
    for s, label in states:
        for side, direction in [(1,'Long'), (-1,'Short')]:
            yield label+' · '+direction, [t for t in rows if t['state']==s and t['side']==side]
    aligned = [t for t in rows if t['state']==t['side']]
    yield 'Mit BTC', aligned
    yield 'Gegen BTC', [t for t in rows if t['state']==-t['side']]
    for y in (2024,2025,2026):
        yield str(y) if y<2026 else 'Jän–Nov 2026', [t for t in rows if t['year']==y]
    yield 'Stopp bis 24 h', [t for t in rows if t['fast']]
    yield 'Stopp später', [t for t in rows if not t['fast'] and not t['forced']]
    yield 'Mit BTC ohne Top 10', sorted(aligned,key=lambda t:t['base'],reverse=True)[10:]
    yield 'Mit BTC ohne 2024', [t for t in aligned if t['year']!=2024]
    by_market = totals(aligned,'symbol')
    best = max(by_market, key=by_market.get, default=None)
    yield f'Mit BTC ohne {best}', [t for t in aligned if t['symbol']!=best]


def number(v, decimals=2):
    return f'{v:.{decimals}f}'.replace('.',',')


def table_row(index, label, rows):
    fields = [f'GT{index:02}',label,str(len(rows))]
    if not rows:
        fields.extend(['—']*8)
    else:
        days = totals(rows,'day')
        r = sum(t['base'] for t in rows)
        fields.extend([str(len(days)),str(sum(t['base']<0 for t in rows)),
                       str(sum(t['fast'] for t in rows)),number(r),number(r/len(rows),3),
                       number(sum(t['stress'] for t in rows)),number(r-max(days.values())),
                       number(sum(t['base'] for t in rows if t['year']==2025))
                       if any(t['year']==2025 for t in rows) else '—'])
    return '| '+' | '.join(fields)+' |'


def report(path):
    rows = read(load_btc(path))
    sliced = list(groups(rows))
    print('# GT01–20 · Trendtrades nach Bitcoin-Marktphase\n')
    print('Die 1.990 Trades aus [Guide20](../guide20/ledger.txt) bleiben unverändert. '
          'Die Gruppen zeigen historische Beiträge und keine neuen Kontosimulationen. '
          'Die Summen mehrerer Zeilen überschneiden sich.\n')
    print('| ID | Auswahl | Trades | UTC-Tage | Verluste | Frühstopps | R | R/Trade | 2× Kosten R | Ohne besten Tag R | 2025 R |')
    print('|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    for idx, (name, sample) in enumerate(sliced, 1):
        print(table_row(idx, name, sample))
    print('\n## Einordnung\n')
    for name, sample in sliced[15:17]:
        if sample:
            lost = [t for t in sample if t['base']<0]
            print(f'- {name} · {len(lost)} von {len(sample)} Abschlüssen waren negativ '
                  f'({number(len(lost)*100/len(sample),1)} %). Diese Verluste summierten sich auf '
                  f'{number(sum(t["base"] for t in lost))} R vor Verrechnung mit Gewinnen.')
    print(f'- {sum(t["forced"] for t in rows)} Endbewertungen ohne Stopp sind in GT16/17 ausgeschlossen.')
    print('- GT16 ist ein Näherungswert für Fehlausbrüche. Er verwendet den ersten Stopp innerhalb '
          'von sechs 4h-Kerzen, inklusive nachgezogener Stopps. Eine tatsächliche Rückkehr unter '
          'oder über das ursprüngliche Ausbruchsniveau lässt sich damit nicht belegen. '
          'Der Austrittszeitpunkt ist erst nach dem Einstieg bekannt.\n')
    print('## Methode\n')
    print('BTCUSDT-Stundenschluss unmittelbar vor dem Einstieg gegen denselben Schluss 168 Stunden zuvor. '
          'Über +2 % gilt als aufwärts, unter −2 % als abwärts, dazwischen einschließlich der Grenzen als seitwärts. '
          'Mit BTC bedeutet Long bei Anstieg oder Short bei Rückgang. Seitwärts gehört zu keiner Richtungsgruppe. '
          'Die Einteilung setzt zum Kerzenwechsel verfügbare Kurse voraus.\n')
    print('R bezieht sich auf den ursprünglichen Stoppabstand plus 16 Basispunkte des Einstiegskurses. '
          'Die Abrechnung umfasst gebuchtes Funding und 8 bzw. 16 Basispunkte je Seite. '
          'Verluste zählen negative Nettoergebnisse bei einfachen Kosten. Der beste UTC-Tag fasst '
          'alle Einstiege desselben Tages der jeweiligen Zeile zusammen. GT18 und GT20 entfernen '
          'rückblickend die stärksten Einzeltrades bzw. den stärksten Markt nach Basis-R. '
          'Diese Diagnosen sind keine handelbaren Filter.\n')
    print('Reproduktion mit `python3 gt50.py btc.csv`. BTC-Datei SHA-256 `'+hashlib.sha256(path.read_bytes()).hexdigest()+'`.')


if __name__ == '__main__':
    report(Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'btc.csv')
