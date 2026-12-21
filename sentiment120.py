"""Exploratory monthly breadth vs sentiment check, no execution."""
import json,sys,statistics,math
from pathlib import Path
from bar120 import names,DAY,dt,next_month
p=Path(sys.argv[1])
o=Path(sys.argv[2])
caps=json.load(open('scripts/lab114/cap50.json'))
daily=json.load(open(p/'daily120.json'))
sent=json.load(open(p/'sentiment.json'))
bar=json.load(open(o/'barometer.json'))
lines=['# Monatsanfang und nachfolgender Marktverlauf','',
       'Je Monat ein Messpunkt, 24 getrennte Monate. Fear & Greed von [Alternative.me](https://alternative.me/crypto/fear-and-greed-index/) mit einem Tag Verzögerung. Marktbarometer aus den vorangegangenen Tageskerzen. Ergebnis vom Vortagesschluss bis Monatsende, ohne Gebühren oder Funding. Der Altcoin-Korb wird täglich über die verfügbaren Kontrakte gleich gewichtet. Nur Marktdiagnose, keine Strategie.','',
       '| Monat | Fear & Greed | Phase | BTC % | Altcoins % |','|---|---:|---|---:|---:|']
rows=[]
for k in sorted(caps):
 t=int(k)
 close=next_month(t)-DAY
 f=sent.get(str((t-DAY)//1000))
 b=bar[k]['phase']
 btc=daily['BTC']
 rb=100*(btc[str(close)]/btc[str(t-DAY)]-1)
 ra=1
 for d in range(t,close+DAY,DAY):
    rr=[s[str(d)]/s[str(d-DAY)] for c in names(caps,d) if (s:=daily.get(c)) and str(d) in s and str(d-DAY) in s]
    if len(rr)<25: raise ValueError('incomplete')
    ra*=statistics.mean(rr)
 ra=100*(ra-1)
 rows.append((f,b,rb,ra))
 lines.append(f'| {dt(t):%Y-%m} | {f} | {b} | {rb:+.2f} | {ra:+.2f} |')
lines+=['','## Wie oft stieg der Markt im Folgemonat ab dem Messzeitpunkt?','','| Zustand | Monate | BTC positiv | Altcoins positiv | Median Altcoins % |','|---|---:|---:|---:|---:|']
for label,sub in [('Fear & Greed unter 25',[r for r in rows if r[0]!=None and r[0]<25])]+[(b,[r for r in rows if r[1]==b]) for b in ('bear','neutral','bull')]+[('Alle',rows)]:
 if sub: lines.append(f'| {label} | {len(sub)} | {sum(r[2]>0 for r in sub)} | {sum(r[3]>0 for r in sub)} | {statistics.median(r[3] for r in sub):+.2f} |')
lines+=['','Kleine Teilgruppen, bereits ausgewerteter Zeitraum und rückwirkend bezogene Daten. Die Beobachtungen reichen für keine gesicherte Umkehrregel.']
(o/'sentiment.md').write_text('\n'.join(lines)+'\n')
