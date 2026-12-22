"""Reproduce the V12.79–82 offline study. See RESULTS.md for conventions."""
from collections import defaultdict
import csv
from hashlib import sha256
import json
from math import ceil, fsum
from pathlib import Path
from statistics import median
import sys
import zipfile

from exits import atr14
from study import ARCHIVE, FEE, settle, signal, validate

WATCH = ('ALGO', 'ICP', 'ENA', 'ETC', 'LTC')
BARS = (16, 24, 32)
MODES = ('fixed', 'protect', 'cap', 'both')
SPLIT = 42*96


def common(bars, start, end):
    """No entry until every paired variant is flat. Boundary trades excluded."""
    i = start
    while i + max(BARS) < end:
        if signal(bars, i):
            yield i
            i += max(BARS)
        else:
            i += 1


def path(bars, rates, i, j):
    """Reconstruct net liquidation returns on completed candles only."""
    price = bars[i]['open']
    accrued = 0.
    for k in range(i,j):
        b = bars[k]
        if k > i:
            accrued += b['open']*rates.get(b['time'],0.)
        x = b['close']
        yield (x-price-FEE*(price+x)-accrued)/price


def calibrate(bars, rates, train, duration):
    """Median winner peak and 80th percentile winner adverse excursion."""
    peaks, dips = [], []
    for i in train:
        j = i + duration
        if j >= SPLIT:
            raise ValueError('trade crosses calibration boundary')
        if settle(bars,rates,i,j)['net'] > 0:
            marks = list(path(bars,rates,i,j))
            peaks.append(max(0.,max(marks)))
            dips.append(max(0.,-min(marks)))
    n = len(peaks)
    if n == 0:
        return 0,.02,.03
    arm = (n*median(peaks)+5*.02)/(n+5)
    cap = (n*sorted(dips)[ceil(.8*n)-1]+5*.03)/(n+5)
    return n,max(.005,arm),max(.005,cap)


def triggers(marks, arm, cap):
    """Offsets from entry. Close decisions execute at next open."""
    duration = len(marks)
    protect = stop = duration
    peak = 0.
    for offset,net in enumerate(marks,1):
        peak = max(peak,net)
        if peak >= arm and net <= peak/2:
            protect = min(protect,offset)
        if net <= -cap:
            stop = min(stop,offset)
    return dict(fixed=duration,protect=protect,cap=stop,both=min(protect,stop))


def paired(bars,rates,indices,duration,arm,cap):
    rows = defaultdict(list)
    for i in indices:
        marks = list(path(bars,rates,i,i+duration))
        for mode,offset in triggers(marks,arm,cap).items():
            data = settle(bars,rates,i,i+offset)
            rows[mode].append(dict(**data,changed=offset<duration))
    return rows


def traits(coin,bars,indices):
    def med(values):
        return median(values) if indices else None
    return dict(coin=coin,n=len(indices),
                atr_pct=med([100*atr14(bars,i-1)/bars[i-1]['close'] for i in indices]),
                volume_multiple=med([bars[i-1]['volume']/median(b['volume'] for b in bars[i-97:i-1])
                                     for i in indices]),
                pullback_pct=med([100*(1-bars[i-1]['close']/bars[i-1]['high']) for i in indices]),
                prior_day_pct=med([100*(bars[i-1]['close']/bars[i-96]['open']-1) for i in indices]))


def totals(rows,key):
    return fsum(r[key] for r in rows)


def run(archive):
    if sha256(Path(archive).read_bytes()).hexdigest() != ARCHIVE:
        raise ValueError('archive mismatch')
    table,features = [],[]
    with zipfile.ZipFile(archive) as z:
        def load(name):
            return json.loads(z.read('alt-results/'+name+'.json'))
        coins = sorted(x['coin'] for x in load('results')['coverage'] if x['status']=='ok')
        if len(set(coins)) != 46 or len(coins)!=46 or not set(WATCH)<=set(coins):
            raise ValueError('incomplete universe')
        for coin in coins:
            raw = load(coin)
            bars = raw['bars']
            rates = {int(k):v for k,v in raw['rates'].items()}
            validate(bars,rates)
            train = list(common(bars,100,SPLIT))
            test = list(common(bars,SPLIT,len(bars)))
            features.append(traits(coin,bars,train))
            for d in BARS:
                n,arm,cap = calibrate(bars,rates,train,d)
                a = paired(bars,rates,train,d,arm,cap)
                b = paired(bars,rates,test,d,arm,cap)
                for mode in MODES:
                    pairs = list(zip(b['fixed'],b[mode]))
                    table.append(dict(coin=coin,minutes=d*15,rule=mode,
                                      fit_wins=n,arm_pct=100*arm,cap_pct=100*cap,
                                      train_n=len(train),train_net=totals(a[mode],'net'),
                                      train_stress=totals(a[mode],'stress'),
                                      test_n=len(test),net=totals(b[mode],'net'),
                                      stress=totals(b[mode],'stress'),fees_slip=totals(b[mode],'cost'),
                                      funding=totals(b[mode],'funding'),
                                      changed=sum(r['changed'] for r in b[mode]),
                                      saved=sum(x['net']<0<=y['net'] for x,y in pairs),
                                      harmed=sum(x['net']>0 and y['net']<x['net'] for x,y in pairs),
                                      delta_losses=fsum(y['net']-x['net'] for x,y in pairs if x['net']<0)))
    return table,features


def write_csv(name,data):
    with Path(__file__).with_name(name).open('w',encoding='utf-8',newline='') as f:
        out = csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
        out.writeheader()
        for row in data:
            out.writerow({k:f'{v:.5f}' if type(v)==float else v for k,v in row.items()})


def report(table,features):
    lines = ['# V12.79–82 · Reversal mit identischen Einstiegen',
             '',
             'Die feste Haltedauer von 480 Minuten hat im zweiten Fenster den höchsten Gesamtertrag, im ersten den größten Verlust der drei festen Regeln. [Ohne den besten Einstiegstag](README.md) fällt die 480-Minuten-Summe bei doppelten Handelskosten im zweiten Fenster ins Minus. Die zusätzlichen Ausstiege schwächen das 480-Minuten-Ergebnis im zweiten Fenster. Für eine Umstellung fehlt ein unabhängiger Vorwärtstest.',
             '',
             '## V12.79 · Eigenschaften vor dem Einstieg',
             '',
             'Median der Coin-Mediane aus dem ersten Fenster. ALGO, ICP, ENA, ETC und LTC wurden bereits mit Kenntnis beider Fenster ausgewählt. Die Unterschiede sind beschreibend. Volumen und Schwankung liegen eng beieinander. Der Rücksetzer war für die fünf meist geringer. Daraus folgt keine belastbare Handelsregel.',
             '',
             '| Merkmal | Fünf beobachtete Coins | Übrige 41 |',
             '|---|---:|---:|']
    for k,label in [('n','Signale pro Coin'),('atr_pct','ATR14 relativ zum Schlusskurs (%)'),
                    ('volume_multiple','Volumen relativ zum Median der 96 vorherigen Kerzen'),
                    ('pullback_pct','Rückgang vom Hoch der Signalkerze bis Schluss (%)'),
                    ('prior_day_pct','Rendite der letzten 24 Stunden (%)')]:
        x,y = [median(r[k] for r in features if (r['coin'] in WATCH)==flag and r[k] is not None)
               for flag in (True,False)]
        lines.append(f'| {label} | {x:.2f} | {y:.2f} |')
    lines += ['','## V12.80–82 · Nettosummen in USDT','',
              'Alle 46 Märkte, davon 45 mit Signalen im zweiten Fenster. Jede Regel erhält dieselben 837 Einstiege im ersten und 473 im zweiten Fenster. Davon entfallen im zweiten Fenster 54 auf die fünf beobachteten Coins. Stress verdoppelt Gebühren und Slippage bei identischen Ausführungen. Die letzten beiden Spalten beziehen sich auf die fünf im zweiten Fenster.',
              '',
              '| Min. | Regel | 42 Tage | 18 Tage | Stress 18 Tage | Fünf | Fünf Stress |',
              '|---:|---|---:|---:|---:|---:|---:|']
    for d in BARS:
        for mode in MODES:
            rows = [r for r in table if r['rule']==mode and r['minutes']==d*15]
            w = [r for r in rows if r['coin'] in WATCH]
            stats = [totals(rows,k) for k in ('train_net','net','stress')]
            stats += [totals(w,k) for k in ('net','stress')]
            lines.append(f'| {d*15} | {mode} | '+' | '.join(f'{v:.2f}' for v in stats)+' |')
    lines += ['','### Feste Ausstiege im zweiten Fenster','','| Coin | Trades | 240 Min. | 360 Min. | 480 Min. |',
              '|---|---:|---:|---:|---:|']
    for coin in WATCH:
        rows = [r for r in table if r['coin']==coin and r['rule']=='fixed']
        lines.append(f"| {coin} | {rows[0]['test_n']} | "+" | ".join(f"{r['net']:.2f}" for r in rows)+' |')
    lines += ['','## Methode und Grenzen','',
              f'Archiv 17409008188 (SHA-256 `{ARCHIVE}`) vom 22.10. bis 20.12.2026 UTC. Die ersten 100 Viertelstunden dienen als Vorlauf. Kalibrierung bis einschließlich 02.12., anschließende Auswertung ab 03.12. Trades mit unvollständigem 480-Minuten-Horizont bleiben in allen Varianten außen vor. Keine Wiederanlage vor Ablauf von 480 Minuten. Damit entfallen einige Einstiege der früheren 240-Minuten-Studie. Die Ergebnisse sind Summen paralleler Signale mit je 1.000 USDT nominal und keine Kontorenditen.',
              '',
              'Je Seite 0,07 % inklusive angenommener Slippage. Funding aus historischen Raten zum Kerzenöffnungskurs als Näherung nach Einstieg bis einschließlich Ausstieg. Positive Fundingwerte sind Kosten. Nur abgeschlossene Kerzen lösen Signale aus. Ausführung zur nächsten Eröffnung. Gaps können die Verlustschwelle überschreiten.',
              '',
              'Je Coin und Haltedauer zählen nur Gewinner der festen Regel im ersten Fenster für die Schwellen. protect aktiviert sich ab dem Median ihres höchsten Netto-Schlussgewinns und reagiert bei Rückgabe der Hälfte. cap reagiert beim 80. Perzentil ihres größten zwischenzeitlichen Netto-Schlussverlusts. Beide Größen sind nichtnegativ und werden mit fünf zusätzlichen Beobachtungen zu 2 % bzw. 3 % gewichtet, mindestens 0,5 %. Bei fehlenden Gewinnern gelten 2 % und 3 %. both nutzt den ersten Auslöser. fixed wartet auf das Zeitlimit. Schwellen bleiben im zweiten Fenster eingefroren.',
              '',
              '[Alle 552 Varianten](paired.csv) · [Merkmale](traits.csv). train bezeichnet die Kalibrierung. Die übrigen Ergebnisfelder betreffen das zweite Fenster. saved zählt vermiedene Verluste, harmed geschmälerte Gewinner und delta_losses die Nettoänderung ursprünglicher Verluste gegenüber fixed bei gleicher Dauer. Bei test_n gleich null gibt es keine Beobachtung.',
              '',
              '## Reproduktion','','```sh','export PYTHONPATH=scripts/lab84:scripts/alt240:scripts/reversal240:scripts:scripts/v12',
              'python3 -m unittest discover -s scripts/lab84','python3 scripts/lab84/research84.py final.zip','```']
    return '\n'.join(lines)+'\n'


if __name__ == '__main__':
    data,features = run(sys.argv[1])
    write_csv('paired.csv',data)
    write_csv('traits.csv',features)
    Path(__file__).with_name('RESULTS.md').write_text(report(data,features),encoding='utf-8')
