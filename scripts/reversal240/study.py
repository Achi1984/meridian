"""Paired reversal exits, 15m candles. Run study.py final.zip to regenerate tables."""
from collections import defaultdict
import csv
import hashlib
import json
from math import fsum, isfinite
from pathlib import Path
import sys
import zipfile

from paper import signal, BAR, DAY, FEE

ARCHIVE = '5dba9b5517ea388bb595a3708ed431cf150dafe72906ee36badc9065f68dcebe'
MINUTES = (120, 180, 240)
MODES = ('fixed', 'protect', 'momentum', 'both')


def exit_index(bars, rates, i, j, mode):
    """Decision after close, execution at next open, mandatory exit at open j."""
    if mode not in MODES or i < 0 or j <= i:
        raise ValueError('exit specification')
    if mode == 'fixed':
        return j
    entry = bars[i]['open']
    peak = funded = 0.
    falling = 0
    for k in range(i, j-1):
        b = bars[k]
        if k != i:
            funded += b['open'] * rates.get(b['time'], 0.)
        x = b['close']
        net = (x-entry-FEE*(entry+x)-funded)/entry
        if peak >= .005:
            falling = falling + 1 if x < bars[k-1]['close'] else 0
            if ((mode in ('protect', 'both') and net <= peak/2) or
                    (mode in ('momentum', 'both') and falling >= 2)):
                return k+1
        peak = max(peak, net)
    return j


def settle(bars, rates, i, k):
    x, y = bars[i]['open'], bars[k]['open']
    qty = 1000/x
    funding = qty*fsum(b['open']*rates.get(b['time'],0.) for b in bars[i+1:k+1])
    cost = FEE*(1000+qty*y)
    net = qty*(y-x)-cost-funding
    return dict(net=net, stress=net-cost, funding=funding, cost=cost)


def scan(bars, rates, start, end, minutes):
    results = {m:[] for m in MODES}
    free = start
    for i in range(start, end):
        if i < free or not signal(bars, i):
            continue
        free = i+minutes//15
        if free >= end:
            return results, 1
        for mode in MODES:
            k = exit_index(bars,rates,i,free,mode)
            r = settle(bars,rates,i,k)
            results[mode].append(dict(**r, at=bars[i]['time'], early_exit=k<free,
                                      ref=results['fixed'][-1]['net'] if mode!='fixed' else r['net']))
    return results, 0


def summary(coin, minutes, mode, a, b, pending):
    rows = a+b
    days = defaultdict(float)
    for r in rows:
        days[r['at']//DAY] += r['stress']
    total = {k:fsum(r[k] for r in rows) for k in ('net','stress','funding','cost')}
    return dict(coin=coin, minutes=minutes, mode=mode, n=len(rows), pending=pending,
                n1=len(a), n2=len(b), net1=fsum(x['net'] for x in a), net2=fsum(x['net'] for x in b),
                stress1=fsum(x['stress'] for x in a), stress2=fsum(x['stress'] for x in b),
                **total, ex_day=total['stress']-max(days.values(),default=0.),
                changed=sum(r['early_exit'] for r in rows),
                losers=sum(r['ref']<0 for r in rows),
                saved=sum(r['ref']<0<=r['net'] for r in rows),
                harmed=sum(r['ref']>0 and r['net']<r['ref'] for r in rows),
                flipped=sum(r['ref']>0 and r['net']<0 for r in rows),
                loss_delta=fsum(r['net']-r['ref'] for r in rows if r['ref']<0),
                other_delta=fsum(r['net']-r['ref'] for r in rows if r['ref']>=0))


def validate(bars,rates):
    if len(bars)!=5760:
        raise ValueError('history')
    t0=bars[0]['time']
    if (t0%DAY or not any(set(rates)==set(range(t0,t0+60*DAY,h*4*BAR)) for h in (1,2,4,8))
            or not all(isfinite(x) and abs(x)<1 for x in rates.values())):
        raise ValueError('funding')
    for i,b in enumerate(bars):
        if (b['time']!=t0+i*BAR or not (0<b['low']<=min(b['open'],b['close'])
                <=max(b['open'],b['close'])<=b['high'] and b['volume']>0)
                or not all(isfinite(b[k]) for k in ('open','close','high','low','volume'))):
            raise ValueError('invalid series')


def history(path):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=ARCHIVE:
        raise ValueError('archive mismatch')
    results=[]
    aggregate=defaultdict(list)
    pending=defaultdict(int)
    with zipfile.ZipFile(path) as z:
        coverage=json.loads(z.read('alt-results/results.json'))['coverage']
        for coin in sorted(c['coin'] for c in coverage if c['status']=='ok'):
            raw=json.loads(z.read('alt-results/'+coin+'.json'))
            bars=raw['bars']
            rates={int(t):v for t,v in raw['rates'].items()}
            validate(bars,rates)
            for minutes in MINUTES:
                a,p=scan(bars,rates,100,4032,minutes)
                b,q=scan(bars,rates,4032,len(bars),minutes)
                pending[minutes]+=p+q
                for m in MODES:
                    results.append(summary(coin,minutes,m,a[m],b[m],p+q))
                    aggregate[minutes,m,1]+=a[m]
                    aggregate[minutes,m,2]+=b[m]
    for minutes in MINUTES:
        for m in MODES:
            results.append(summary('TOTAL',minutes,m,aggregate[minutes,m,1],
                                   aggregate[minutes,m,2],pending[minutes]))
    return results


def report(data):
    lines=['# V12.69–71 · Gewinnsicherung im direkten Vergleich','',
           'Archiv 17409008188, 22. Oktober bis 20. Dezember 2026. 46 Märkte mit geprüften Daten. 100 Kerzen Vorlauf, ab 3. Dezember zweites Fenster ohne Übernahme offener Trades. Bereits für die Strategieauswahl verwendete Daten. Kein unabhängiger Nachweis.','',
           'Ausgangspunkt sind die Zwischengewinne früherer Verlusttrades. Nur abgeschlossene Viertelstunden zählen. Nach mindestens 0,5 % Netto am Schluss aktiviert sich die Sicherung. protect reagiert auf die Rückgabe von mindestens der Hälfte des höchsten Netto-Schlussgewinns, momentum auf zwei aufeinanderfolgende tiefere Schlusskurse nach Aktivierung. both nimmt den ersten Auslöser. Abrechnung jeweils zum nächsten Open, spätestens wie fixed zum Zeitlimit. Kurslücken können Gewinne aufzehren.','',
           '1.000 USDT nominal je Trade, 7 Basispunkte je Seite inklusive Schlupf und tatsächliches Funding nach Einstieg bis einschließlich Ausstieg. Stress verdoppelt die Handelskosten für dieselben Ausführungen. Ohne Tag entfernt im Stress den besten UTC-Einstiegstag. Jede Ausstiegsregel erhält identische Einstiege je Coin und Haltedauer. Kein Wiedereinstieg vor dem festen Zeitlimit. Offene Vergleichspaare sind vollständig ausgeschlossen. Die Summen über Märkte erlauben parallele Positionen und sind keine Kontorenditen.','',
           'Gerettet zählt Verluste der festen Regel mit alternativem Netto ab null. Gekürzt zählt alle schlechter gestellten Gewinner, einschließlich der ins Minus gedrehten. Δ Verlust und Δ Rest zeigen den Nettounterschied gegenüber der festen Variante getrennt nach ursprünglich negativen und übrigen Trades.','',
           '[Alle Ergebnisse nach Coin und Fenster](variants.csv) · n1/n2 sind abgeschlossene Trades, pending zählt ausgeschlossene Paare, flipped zählt ins Minus gedrehte Gewinner, funding ist bei positivem Vorzeichen eine Belastung.']
    for coin in ('ALGO','ICP','TOTAL'):
        lines+=['','## '+('Alle 46 Coins' if coin=='TOTAL' else coin),'',
                '| Min. | Regel | Anzahl | Offen | Netto | Stress | Ohne Tag | Gerettet | Gekürzt | Δ Verlust | Δ Rest |',
                '|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for r in data:
            if r['coin']==coin:
                lines.append('| {minutes} | {mode} | {n} | {pending} | {net:.2f} | {stress:.2f} | {ex_day:.2f} | {saved} | {harmed} | {loss_delta:.2f} | {other_delta:.2f} |'.format(**r))
    lines+=['','## Fester Ausstieg nach 240 Minuten','',
            'Alle Märkte mit positivem Stress in beiden Zeitfenstern und positivem Gesamtstress ohne besten Tag. Die Auswahl ist rückblickend und berücksichtigt keine Korrektur für Mehrfachtests.','',
            '| Coin | Früh n | Spät n | Netto | Stress früh | Stress spät | Ohne Tag |',
            '|---|---:|---:|---:|---:|---:|---:|']
    for r in data:
        if (r['coin']!='TOTAL' and r['mode']=='fixed' and r['minutes']==240
                and min(r['stress1'],r['stress2'],r['ex_day'])>0):
            lines.append('| {coin} | {n1} | {n2} | {net:.2f} | {stress1:.2f} | {stress2:.2f} | {ex_day:.2f} |'.format(**r))
    return '\n'.join(lines)+'\n'


if __name__=='__main__':
    data=history(sys.argv[1])
    folder=Path(__file__).parent
    (folder/'RESULTS.md').write_text(report(data),encoding='utf-8')
    with (folder/'variants.csv').open('w',newline='',encoding='utf-8') as f:
        out=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
        out.writeheader()
        for row in data:
            out.writerow({k:f'{v:.4f}' if type(v)==float else v for k,v in row.items()})
