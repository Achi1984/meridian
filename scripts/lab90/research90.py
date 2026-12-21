"""Reproduce the 24-hour paired exit experiment from archive 17409008188."""
from collections import defaultdict
import csv
from hashlib import sha256
import json
from math import fsum
from pathlib import Path
import sys
import zipfile

from paper import signal, FEE
from study import ARCHIVE, settle, validate

WATCH = ('ENA', 'LTC', 'ICP', 'ETC')
FIXED = (240,480,720,1440)
RULES = (*FIXED,'trend')
WINDOWS = (('early',100,4032),('late',4032,5760))


def entries(bars,start,end):
    i = start
    while i+96 < end:
        if signal(bars,i):
            yield i
            i += 96
        else:
            i += 1


def trend_exit(bars,rates,i):
    """Review every 4 hours. Hold only while profitable with directional efficiency >= 20%."""
    entry = bars[i]['open']
    for k in range(i+16,i+96,16):
        prices = [bars[k-16]['open']] + [b['close'] for b in bars[k-16:k]]
        distance = fsum(abs(y-x) for x,y in zip(prices,prices[1:]))
        funding = fsum(b['open']*rates.get(b['time'],0.) for b in bars[i+1:k])
        x = prices[-1]
        if (distance == 0 or x-prices[0] < .20*distance or
                x-entry-FEE*(entry+x)-funding <= 0):
            return k
    return i+96


def paired(bars,rates,i):
    """Fixed reference notional. Forward 480m signals may overlap in this research panel."""
    if i < 0 or i+96 >= len(bars):
        raise ValueError('incomplete horizon')
    for rule in RULES:
        k = trend_exit(bars,rates,i) if rule=='trend' else i+rule//15
        yield rule, dict(**settle(bars,rates,i,k),minutes=(k-i)*15)


def without(values,n):
    """Drop up to n positive winners, never drop losses."""
    positives = sorted((v for v in values if v>0),reverse=True)
    return fsum(values)-fsum(positives[:n])


def summarize(coin,window,rule,rows):
    net = [r['net'] for r in rows]
    stress = [r['stress'] for r in rows]
    n = len(rows)
    return dict(coin=coin,window=window,rule=rule,n=n,
                mean_min=fsum(r['minutes'] for r in rows)/n if n else None,
                fees_slip=fsum(r['cost'] for r in rows),funding=fsum(r['funding'] for r in rows),
                net=fsum(net),stress=fsum(stress),ex1=without(net,1),ex3=without(net,3),
                stress_ex1=without(stress,1),stress_ex3=without(stress,3))


def run(path):
    if sha256(Path(path).read_bytes()).hexdigest()!=ARCHIVE:
        raise ValueError('archive mismatch')
    rows=defaultdict(list)
    with zipfile.ZipFile(path) as z:
        def read(name):
            return json.loads(z.read('alt-results/'+name+'.json'))
        coins=sorted(r['coin'] for r in read('results')['coverage'] if r['status']=='ok')
        if len(coins)!=46 or len(set(coins))!=46 or not set(WATCH)<=set(coins):
            raise ValueError('universe')
        for coin in coins:
            raw=read(coin)
            bars=raw['bars']
            rates={int(t):v for t,v in raw['rates'].items()}
            validate(bars,rates)
            groups=(coin,'ALL','FOUR') if coin in WATCH else (coin,'ALL')
            for window,start,end in WINDOWS:
                for i in entries(bars,start,end):
                    for mode,trade in paired(bars,rates,i):
                        for group in groups:
                            rows[group,window,mode].append(trade)
    return [summarize(group,w,m,rows[group,w,m]) for group in coins+['FOUR','ALL']
            for w,_,_ in WINDOWS for m in RULES]


def report(data):
    lines=['# V12.88–90 · Haltedauer und Abhängigkeit von Einzelgewinnen','',
           'Archiv 17409008188, SHA-256 `'+ARCHIVE+'`. Früh umfasst 22.10.–02.12.2026 UTC mit 100 Viertelstunden Vorlauf. Spät umfasst 03.–20.12.2026. Die vier Coins wurden bereits anhand dieses Archivs ausgewählt. Beide Zeiträume sind historische Vergleiche ohne unabhängige Bestätigung.','',
           'Alle fünf Varianten verwenden dieselben Reversal-Einstiege pro Coin mit 24 Stunden Sperre. Nur vollständige 24-Stunden-Horizonte innerhalb des jeweiligen Fensters zählen. Dadurch entfallen Signale gegenüber den eigenständigen 480-Minuten-Konten. Bei der begleitenden Auswertung der tatsächlichen 480-Minuten-Signale können sich längere Vergleichspositionen überschneiden. Sie dienen nur der Forschung. Die Summen im historischen Vergleich beruhen auf je 1.000 USDT nominal pro Signal und können parallele Positionen enthalten. Sie sind keine Kontorenditen.','',
           'Die dynamische Regel prüft alle vier Stunden den Nettogewinn zum letzten Schlusskurs inklusive geschätzter Ausstiegskosten und bis dahin bekannter Fundingraten. Nur bei positivem Netto und einer Trendstärke von mindestens 20 % hält sie weiter. Die Trendstärke ist der Anstieg vom ersten Open bis zum letzten Schlusskurs der vier Stunden geteilt durch die Summe der absoluten Kursänderungen über diesen Pfad aus Open und 16 Schlusskursen. Bei Stillstand oder schwächerem Trend erfolgt der Ausstieg zum nächsten Open, spätestens nach 24 Stunden.','',
           'Je Seite 0,07 % einschließlich angenommener Slippage. Funding zu historischen Raten mit dem Kerzenöffnungskurs als Näherung nach Einstieg bis einschließlich Ausstieg. Stress verdoppelt Gebühren und Slippage bei gleichen Ausführungen. Ohne 1 bzw. 3 entfernt je Zeile bis zu ein bzw. drei positive Spitzenergebnisse aus dem jeweiligen Szenario. Bei kleinen Stichproben kann das alle Gewinner entfernen. Beträge in USDT.','',
           '[Alle Ergebnisse nach Coin und Fenster](comparison.csv) · n = 0 bezeichnet fehlende Beobachtungen. Die Spalten ex1 und ex3 beziehen sich auf normale Kosten, stress_ex1 und stress_ex3 auf doppelte Handelskosten.']
    for c,label in [('FOUR','ENA, LTC, ICP und ETC zusammen'),('ALL','Alle 46 Märkte')]+[(s,s) for s in WATCH]:
        lines+=['','## '+label,'',
                '| Fenster | Regel | n | Ø Min. | Netto | Stress | Netto ohne 1 | Netto ohne 3 | Stress ohne 3 |',
                '|---|---|---:|---:|---:|---:|---:|---:|---:|']
        for r in data:
            if r['coin']==c and r['n']:
                lines.append('| {window} | {rule} | {n} | {mean_min:.0f} | {net:.2f} | {stress:.2f} | {ex1:.2f} | {ex3:.2f} | {stress_ex3:.2f} |'.format(**r))
    lines+=['','## Reproduktion','','```sh','export PYTHONPATH=scripts/lab90:scripts/reversal240:scripts:scripts/v12',
            'python3 -m unittest discover -s scripts/lab90','python3 scripts/lab90/research90.py final.zip','```']
    return '\n'.join(lines)+'\n'


if __name__=='__main__':
    data=run(sys.argv[1])
    out=Path(__file__).parent
    with (out/'comparison.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
        writer.writeheader()
        for row in data:
            writer.writerow({k:f'{v:.5f}' if type(v)==float else v for k,v in row.items()})
    (out/'RESULTS.md').write_text(report(data),encoding='utf-8')
