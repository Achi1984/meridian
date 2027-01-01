"""GT21–40, descriptive attribution on the frozen Guide20 ledger."""
import csv
import hashlib
import math
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'guide50'))
import gt50

BTC_SHA = '2e7aee3e8badaca54e974573cc600df3f9c745654f2b29e9cc180486d9c05410'
REGIME_SHA = '989d3ed5ed77286f4fda854384fa1482c0fb05c5d5fb172553d3c8a830fb2f47'
FIELDS = ['ts', 'prior_close', 'entry_close', 'state']
PANEL = HERE / 'regimes.csv'
WEEK = 168 * gt50.HOUR


def build(source, target=PANEL):
    if hashlib.sha256(source.read_bytes()).hexdigest() != BTC_SHA:
        raise ValueError('BTC input differs from GT01')
    prices = gt50.load_btc(source)
    starts = sorted({t['start'] for t in gt50.read(prices)})
    with target.open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(FIELDS)
        for t in starts:
            writer.writerow([t, prices[t-WEEK], prices[t], gt50.regime(prices, t)])


def decode(records):
    prices, stamps = {}, set()
    for r in records:
        ts = int(r['ts'])
        if ts in stamps or ts % (4*gt50.HOUR) != 0:
            raise ValueError('invalid entry timestamp')
        stamps.add(ts)
        for k, field in ((ts-WEEK, 'prior_close'), (ts, 'entry_close')):
            p = Decimal(r[field])
            if not p.is_finite() or p <= 0 or prices.setdefault(k, p) != p:
                raise ValueError('invalid or inconsistent close')
        if gt50.regime(prices, ts) != int(r['state']):
            raise ValueError('wrong state')
    return prices, stamps


def load_rows(path=PANEL):
    if hashlib.sha256(path.read_bytes()).hexdigest() != REGIME_SHA:
        raise ValueError('changed regime table')
    with path.open(newline='') as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError('schema')
        prices, stamps = decode(reader)
    rows = gt50.read(prices)
    if {r['start'] for r in rows} != stamps:
        raise ValueError('coverage')
    return rows


def components(t):
    entry, exit_px = t['entry'], t['exit']
    r = abs(entry - t['stop']) + .0016*entry
    turnover = (entry + exit_px) / r
    return (t['side']*(exit_px-entry)/r, t['funding']/r, -.0005*turnover, -.0003*turnover)


def groups(rows):
    yield 'Alle', rows
    yield 'Nettoverlust', [t for t in rows if t['base'] < 0]
    yield 'Netto ≥ 0', [t for t in rows if t['base'] >= 0]
    for state, regime in [(1,'Aufwärts'),(-1,'Abwärts'),(0,'Seitwärts')]:
        for side, direction in [(1,'Long'),(-1,'Short')]:
            for fast, stop in [(True,'früh'),(False,'spät')]:
                yield f'{regime} · {direction} · {stop}', [
                    t for t in rows if t['state']==state and t['side']==side
                    and t['fast']==fast and not t['forced']]
    counts = Counter(t['start'] for t in rows)
    yield 'Eine Position je Start', [t for t in rows if counts[t['start']]==1]
    yield 'Zeitgleiche Einstiege', [t for t in rows if counts[t['start']]>1]
    for year in (2024,2025,2026):
        yield f'Ohne {year}', [t for t in rows if t['year']!=year]


def metrics(rows):
    if not rows:
        raise ValueError('empty slice')
    parts = [sum(col) for col in zip(*(components(t) for t in rows))]
    base = sum(t['base'] for t in rows)
    if not math.isclose(sum(parts),base,abs_tol=1e-8):
        raise ValueError('attribution mismatch')
    days = gt50.totals(rows,'day')
    stress = sum(t['stress'] for t in rows)
    return [*parts, base, stress, base-max(days.values())]


def report(rows):
    num = gt50.number
    slices = list(groups(rows))
    losing = slices[1][1]
    nonnegative_price = sum(components(t)[0] >= 0 for t in losing)
    nonnegative_funded = sum(sum(components(t)[:2]) >= 0 for t in losing)
    starts = Counter(t['start'] for t in rows)
    equal = sum(t['base']/starts[t['start']] for t in rows)
    stress = sum(t['stress']/starts[t['start']] for t in rows)
    biggest = max(gt50.totals(rows,'start').values())
    print('# GT21–40 · Woher kommen Gewinne und Verluste?\n')
    print(f'Von {len(losing)} Nettoverlusten waren {len(losing)-nonnegative_price} schon durch den '
          f'Kursverlauf negativ. Nach Funding, vor Gebühren und Slippage, waren {nonnegative_funded} '
          'der Nettoverlust-Trades noch mindestens ausgeglichen. Die Kosten allein erklären daher '
          'nur wenige Vorzeichenwechsel.\n')
    print(f'An {len(starts)} Einstiegszeitpunkten entstand ein Gesamtergebnis von {num(metrics(rows)[4])} R. '
          f'Davon stammen {num(biggest)} R aus einem einzigen Zeitpunkt. Teilt man eine Risikoeinheit '
          f'je Start gleichmäßig auf die gleichzeitigen Einstiege auf, bleiben {num(equal)} R, bei '
          f'doppelten Kosten {num(stress)} R. Die Rechnung berücksichtigt keine bereits offenen '
          'Positionen und beschreibt keine Kontorendite.\n')
    print('| ID | Gruppe | Trades | Starts | Kurs | Funding | Gebühr | Slippage | Netto | 2× Kosten | Ohne besten Tag |')
    print('|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    for i,(label,subset) in enumerate(slices,21):
        cells = [f'GT{i}', label, str(len(subset)),str(len({t['start'] for t in subset}))]
        print('| '+' | '.join(cells+[num(x) for x in metrics(subset)])+' |')
    print('\n## Lesart\n')
    print('- Alle Beiträge in R des ursprünglichen Stopps inklusive 16 Basispunkten des Einstiegskurses. '
          'Gebühr und Slippage sind mit 5 und 3 Basispunkten je Seite modelliert. Funding bleibt im '
          'Kostenstress unverändert. Die Gruppen überlappen sich. Rundungsdifferenzen sind möglich.')
    print('- GT24–35 verwenden den BTC-Schluss der letzten abgeschlossenen Stunde vor dem Einstieg '
          'gegenüber 168 Stunden zuvor. Über +2 % gilt als aufwärts, unter −2 % als abwärts. '
          'Die Grenzen selbst gehören zu seitwärts. Früh bedeutet Stopp innerhalb der ersten sechs '
          'Vierstundenkerzen, spät danach. Die zehn Endbewertungen ohne Stopp fehlen nur in diesen '
          'zwölf Zeilen. Der Stoppzeitpunkt ist beim Einstieg unbekannt.')
    print('- GT36–37 zählen alle Märkte am selben UTC-Einstieg. GT38–40 lassen je einen '
          'Kalenderabschnitt weg. 2026 reicht nur bis Ende November. Der beste Tag wird je Zeile '
          'nach Summe aller Basis-R am UTC-Einstiegstag entfernt. Das sind rückblickende Belastungstests.')
    print('- Reproduktion mit `python3 gt110.py` aus [Guide20](../guide20/ledger.txt), '
          '[GT01–20](../guide50/gt50.py) und [995 Kursbeobachtungen](regimes.csv). '
          'Optional lässt sich die Tabelle mit `python3 gt110.py btc.csv` aus der geprüften BTC-Datei neu erzeugen.')


if __name__ == '__main__':
    if len(sys.argv)>1:
        build(Path(sys.argv[1]))
    report(load_rows())
