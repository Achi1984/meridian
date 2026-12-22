"""Historical V12.63–65 only. Run study.py final.zip [--json]."""
from collections import defaultdict
import hashlib
import json
from math import fsum, isfinite
from pathlib import Path
import sys
import zipfile

from paper import signal, BAR, DAY, FEE

ARCHIVE = '5dba9b5517ea388bb595a3708ed431cf150dafe72906ee36badc9065f68dcebe'
MINUTES = (60, 120, 180, 240, 360)


def trade(bars, rates, i, j, size):
    """Net liquidation envelope. Exit at open of j, never use that bar's range."""
    x = bars[i]['open']
    qty = size/x
    funded = 0.
    def net(price):
        return qty*(price-x)-FEE*(size+qty*price)-funded
    peaks, troughs, closes = [], [], []
    for k in range(i, j+1):
        b = bars[k]
        if k != i:
            funded += qty*b['open']*rates.get(b['time'], 0.)
        if k < j:
            peaks.append(net(b['high']))
            troughs.append(net(b['low']))
            closes.append(net(b['close']))
    price = bars[j]['open']
    pnl = net(price)
    cost = FEE*(size+qty*price)
    return dict(at=bars[i]['time'], size=size, net=pnl, stress=pnl-cost,
                cost=cost, funding=funded, peak=max(peaks), best_close=max(closes),
                mfe=max(0.,pnl,max(peaks)), mae=min(0.,pnl,min(troughs)))


def scan(bars, rates, btc, start, end, minutes, dynamic):
    if minutes not in MINUTES or not 97 <= start <= end <= min(len(bars),len(btc)):
        raise ValueError('bad window')
    rows, free = [], start
    for i in range(start, end):
        if i < free or not signal(bars,i):
            continue
        j = i + minutes//15
        down = btc[i-1]['close'] <= .99*btc[i-96]['open']
        size = 1000 if down or not dynamic else 500
        if j >= end:
            return rows, dict(at=bars[i]['time'], size=size, due=bars[i]['time']+minutes*60000)
        rows.append(trade(bars,rates,i,j,size))
        free = j
    return rows, None


def summary(rows):
    days = defaultdict(float)
    losers = [r for r in rows if r['net'] < 0]
    for r in rows:
        days[r['at']//DAY] += r['stress']
    totals = {k:fsum(r[k] for r in rows) for k in ('net','stress','size','cost','funding')}
    return dict(**totals, n=len(rows), losses=len(losers),
                ex_day=totals['stress']-max(days.values(),default=0.),
                worst=min((r['mae'] for r in rows),default=None),
                best=max((r['mfe'] for r in rows),default=None),
                green_high=sum(r['peak']>0 for r in losers),
                green_close=sum(r['best_close']>0 for r in losers),
                loser_peak=max((r['peak'] for r in losers),default=None))


def validate(bars,btc,rates):
    if len(bars)!=5760 or len(btc)!=len(bars):
        raise ValueError('history')
    t0=bars[0]['time']
    if (t0%DAY or set(rates)!=set(range(t0,t0+60*DAY,32*BAR))
            or not all(isfinite(x) and abs(x)<1 for x in rates.values())):
        raise ValueError('funding')
    for series in (bars,btc):
        for i,b in enumerate(series):
            if (b['time']!=t0+i*BAR or not (0<b['low']<=min(b['open'],b['close'])
                    <=max(b['open'],b['close'])<=b['high'] and b['volume']>0)
                    or not all(isfinite(b[k]) for k in ('open','close','high','low','volume'))):
                raise ValueError('misaligned data')


def history(path):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=ARCHIVE:
        raise ValueError('archive mismatch')
    results=[]
    with zipfile.ZipFile(path) as z:
        btc=json.loads(z.read('archive/output/history.json'))['bars']
        for coin in ('ALGO','ICP'):
            raw=json.loads(z.read('alt-results/'+coin+'.json'))
            bars=raw['bars']
            rates={int(t):v for t,v in raw['rates'].items()}
            validate(bars,btc,rates)
            for dynamic in (False,True):
                for minutes in MINUTES:
                    early,p1=scan(bars,rates,btc,100,4032,minutes,dynamic)
                    late,p2=scan(bars,rates,btc,4032,len(bars),minutes,dynamic)
                    results.append(dict(coin=coin,dynamic=dynamic,minutes=minutes,
                                        early=summary(early),late=summary(late),
                                        total=summary(early+late),pending=[p1,p2]))
    return results


def report(results):
    lines=['# V12.63–65 · BTC-Gewichtung, Kursverlauf und Haltedauer','',
           'Archiv 17409008188 vom 22. Oktober bis 20. Dezember 2026. Die ersten 100 Viertelstunden dienen dem Vorlauf. Die zweite Periode beginnt am 3. Dezember ohne offene Position. Die Daten wurden bereits zur Strategieauswahl verwendet.','',
           'Fest bedeutet 1.000 USDT je Einstieg. BTC setzt bei einem Rückgang von mindestens 1 % über die letzten 96 abgeschlossenen Viertelstunden 1.000 USDT ein, sonst 500. Keine Wiederanlage oder Kontobegrenzung. Pro Variante nur eine Position. Die Haltedauer verändert auch die Zahl der möglichen Einstiege.','',
           'Alle Beträge in USDT. Netto enthält 7 Basispunkte je Seite inklusive Schlupf und Funding nach Einstieg bis einschließlich Ausstieg. Stress verdoppelt nur die 7 Basispunkte. Ohne Tag entfernt aus dem Stresswert den besten UTC-Einstiegstag. Offen zählt am Periodenende nicht abgerechnete Signale beider Fenster.','',
           '| Coin | Größe | Min. | Trades | Offen | Netto früh | Netto spät | Netto | Stress | Ohne Tag |',
           '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for v in results:
        t=v['total']
        lines.append(f"| {v['coin']} | {'BTC' if v['dynamic'] else 'Fest'} | {v['minutes']} | {t['n']} | {sum(p is not None for p in v['pending'])} | {v['early']['net']:.2f} | {v['late']['net']:.2f} | {t['net']:.2f} | {t['stress']:.2f} | {t['ex_day']:.2f} |")
    lines += ['', '## Zwischengewinne und Rückgänge','',
              'MAE und MFE sind die größte negative bzw. positive Nettoabweichung eines einzelnen Trades bei hypothetischer Glattstellung. „Im Plus“ zählt spätere Verlusttrades mit positivem Netto am Kerzenhoch bzw. am Viertelstundenschluss. Ein Hoch ist keine garantierte Ausführung. Die letzte Spalte zeigt das höchste zwischenzeitliche Netto unter den Verlusttrades.','',
              '| Coin | Größe | Min. | MAE | MFE | Verluste | Im Plus am Hoch | Im Plus am Schluss | Höchstes Plus vor Verlust |',
              '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for v in results:
        t=v['total']
        peak=f"{t['loser_peak']:.2f}" if t['green_high'] else '–'
        lines.append(f"| {v['coin']} | {'BTC' if v['dynamic'] else 'Fest'} | {v['minutes']} | {t['worst']:.2f} | {t['best']:.2f} | {t['losses']} | {t['green_high']} | {t['green_close']} | {peak} |")
    return '\n'.join(lines)


if __name__=='__main__':
    data=history(sys.argv[1])
    print(json.dumps(data,allow_nan=False) if '--json' in sys.argv else report(data))
