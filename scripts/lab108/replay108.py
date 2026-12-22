"""V12.105–108. Independent 480-minute research portfolios, no live orders."""
from array import array
from collections import defaultdict
import csv
from datetime import datetime, timezone
from functools import lru_cache
from hashlib import sha256
import json
from math import fsum, isfinite
from pathlib import Path
from statistics import median
import sys

from paper import BAR, FEE, signal
from sim102 import EXECUTIONS, MAKER, DEPTH, HOLD


def stamp(y, m, d=1):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp()*1000)


START, TEST, HALF, END = stamp(2024,11,29), stamp(2024,12), stamp(2025,12), stamp(2026,12)
FIRST, MID, LAST = [(t-START)//BAR for t in (TEST, HALF, END)]
MONTHS = [(stamp(y,m)-START)//BAR for y in range(2024,2027)
          for m in range(1,13) if TEST <= stamp(y,m) < END]


def prepare(coin, item, signals, start=START):
    """Keep only compact execution data after computing candidates once."""
    bars = item['bars']
    length = len(bars)
    opens, closes, lows = [array('d',[0.])*length for _ in range(3)]
    run = 0
    for i,b in enumerate(bars):
        if b is None:
            run = 0
            continue
        if b['time'] != start+i*BAR or not (0 < b['low'] <= min(b['open'],b['close'])
                <= max(b['open'],b['close']) <= b['high'] and b['volume']>0 and b['quote']>0
                and all(isfinite(b[k]) for k in ('high','volume','quote'))):
            raise ValueError(f'bad candle {coin} {i}')
        run += 1
        opens[i], closes[i], lows[i] = b['open'], b['close'], b['low']
        if run >= 97 and i+1 < length and signal(bars,i+1):
            ratio = b['volume']/median(x['volume'] for x in bars[i-96:i])
            liquid = b['quote'] >= 100000 and fsum(x['quote'] for x in bars[i-95:i+1]) >= 10000000
            signals[i+1].append((-ratio,coin,liquid))
    rates = {int(t):r for t,r in item['rates'].items()}
    gaps = set(item['gaps'])
    if (any(not start <= t < start+length*BAR or t%BAR for t in gaps.union(rates))
            or gaps.intersection(rates) or any(not isfinite(r) or abs(r)>=1 for r in rates.values())):
        raise ValueError('bad funding '+coin)
    return opens,closes,lows,{(t-start)//BAR:r for t,r in rates.items()},\
        {(t-start)//BAR for t in gaps}


def correlations(data):
    @lru_cache(maxsize=400000)
    def corr(a,b,i):
        def centered(coin):
            bs=data[coin][1]
            returns=[bs[k]/bs[k-1]-1 for k in range(i-96,i)]
            mu=fsum(returns)/96
            return [x-mu for x in returns]
        x,y=centered(a),centered(b)
        den=(fsum(u*u for u in x)*fsum(v*v for v in y))**.5
        return 1. if den==0 else fsum(u*v for u,v in zip(x,y))/den
    return corr


def simulate(data, signals, corr, start, end, execution, volume, trail):
    """Reproduce V12.102 on complete panels with filters off at correlation 0.65."""
    if execution not in EXECUTIONS or not 97 <= start < end:
        raise ValueError('invalid simulation')
    fee=FEE if execution=='taker' else MAKER
    tally=dict(signals=0,orders=0,fills=0,marketable=0,unreached=0,early=0,
               queue_miss=0,corr_blocked=0,cash_blocked=0,volume_blocked=0,excluded=0)
    held={}
    cash=peak=equity=5000.
    cost=funding=dd=open_cost=0.
    closed=[]
    for i in range(start,end):
        candidates=signals.get(i)
        if not held and not candidates:
            continue
        for c,p in sorted(held.items()):
            opens,closes,_,rates,_=data[c]
            value=p['qty']*opens[i]
            pay=value*rates.get(i,0.)
            cash-=pay
            funding+=pay
            p['funding']+=pay
            # Only completed closes since fill can arm or trigger this rule.
            last=closes[i-1]
            p['best']=max(p['best'],last)
            protect=trail and p['best']>=1.03*p['entry'] and last<=.99*p['best']
            if i==p['exit'] or protect:
                tally['early']+=int(i<p['exit'])
                cash+=value*(1-FEE)
                cost+=value*FEE
                closed.append(value*(1-FEE)-p['basis']-p['funding'])
                del held[c]

        requests={}
        available=cash
        until=min(i+HOLD,end-1)
        for _,c,liquid in candidates or ():
            if c in held:
                continue
            tally['signals']+=1
            if volume and not liquid:
                tally['volume_blocked']+=1
                continue
            opens,_,_,_,gaps=data[c]
            # Offline exclusions apply equally to fixed and early-exit variants.
            if 0. in opens[i:until+1] or any(i<g<=until for g in gaps):
                tally['excluded']+=1
                continue
            if any(corr(c,d,i)>=.65 for d in (*held,*requests)):
                tally['corr_blocked']+=1
                continue
            if len(held)+len(requests)>=5 or available<1+fee:
                tally['cash_blocked']+=1
                continue
            amount=min(1000.,available/(1+fee))
            available-=amount*(1+fee)
            requests[c]=amount
            tally['orders']+=1

        # No intrabar recycling of reserved buying power after missed executions.
        for c,amount in requests.items():
            opens,closes,lows,_,_=data[c]
            x=opens[i]
            if execution!='taker':
                limit=closes[i-1]*(1-DEPTH)
                if x<=limit:
                    tally['marketable']+=1
                    continue
                if lows[i]>=limit:
                    tally['unreached']+=1
                    continue
                if execution=='queue' and lows[i]>=limit*(1-DEPTH):
                    tally['queue_miss']+=1
                    continue
                x=limit
            tally['fills']+=1
            cost+=amount*fee
            basis=amount*(1+fee)
            cash-=basis
            held[c]=dict(exit=i+HOLD,qty=amount/x,basis=basis,funding=0.,entry=x,best=x)
        gross=fsum(data[c][1][i]*p['qty'] for c,p in held.items())
        open_cost=gross*FEE
        equity=cash+gross-open_cost
        peak=max(peak,equity)
        dd=max(dd,100*(1-equity/peak))
    net=equity-5000
    stress=net-cost-open_cost
    best=fsum(sorted((x for x in closed if x>0), reverse=True)[:3])
    return dict(net=net,stress=stress,dd=dd,n=len(closed),open=len(held),
                realized=fsum(closed),cost=cost+open_cost,funding=funding,
                without3=net-best,**tally)


def load(folder):
    meta=json.loads((folder/'manifest.json').read_text())
    if (meta['start'],meta['test_start'],meta['end_exclusive'])!=(START,TEST,END):
        raise ValueError('wrong calendar')
    data={}
    signals=defaultdict(list)
    for c,m in sorted(meta['markets'].items()):
        if not c.isalnum():
            raise ValueError('bad coin')
        raw=(folder/(c+'.json')).read_bytes()
        if sha256(raw).hexdigest()!=m['sha256']:
            raise ValueError('hash mismatch '+c)
        item=json.loads(raw)
        if len(item['bars'])!=LAST:
            raise ValueError('calendar '+c)
        data[c]=prepare(c,item,signals)
    for rows in signals.values():
        rows.sort()
    return meta,data,signals


def select(signals,periods):
    selected={}
    for i,end,coins in periods:
        universe=set(coins)
        for k in range(i,end):
            if k in signals:
                selected[k]=[row for row in signals[k] if row[1] in universe]
    return selected


def study(meta,data,signals):
    corr=correlations(data)
    static=set(meta['candidates'])
    if len(static)!=50:
        raise ValueError('expected 50 candidates')
    coverage=[]
    results=[]
    for group in ('static50','volume100'):
        periods=[]
        for i,end in zip(MONTHS,MONTHS[1:]+[LAST]):
            pool=static if group=='static50' else meta['rankings'][str(START+i*BAR)]
            if not 0<len(pool)<=100 or len(set(pool))!=len(pool):
                raise ValueError('bad universe')
            eligible=set(pool).intersection(data)
            n=sum(any(data[c][0][i:end]) for c in eligible)
            full=sum(0. not in data[c][0][i:end] for c in eligible)
            if not n:
                raise ValueError('empty month '+group)
            coverage.append(dict(group=group,month=datetime.fromtimestamp(
                (START+i*BAR)/1000,timezone.utc).strftime('%Y-%m'),ranked=len(pool),any=n,full=full))
            periods.append((i,end,eligible))
        subset=select(signals,periods)
        for window,start,end in [('24m',FIRST,LAST),('first12',FIRST,MID),('last12',MID,LAST)]:
            for execution in EXECUTIONS:
                for volume in (False,True):
                    for trail in (False,True):
                        result=simulate(data,subset,corr,start,end,execution,volume,trail)
                        results.append(dict(group=group,window=window,execution=execution,
                            volume='on' if volume else 'off',exit='trail' if trail else 'fixed',**result))
            print(group,window,'completed',flush=True)
    return results,coverage


def report(rows,coverage,meta):
    lines=['# V12.105–108 · 24 Monate Reversal nach Kosten','',
           'Binance USD-M, 01.12.2024 bis 30.11.2026 UTC. Pro Rechnung 5.000 USDT, höchstens fünf Long-Positionen zu je maximal 1.000 USDT. Korrelation ab 0,65 über 96 abgeschlossene Viertelstundenrenditen sperrt neue Einstiege. Beide Jahre starten in den Einzelrechnungen separat mit 5.000 USDT. Der Zweijahreslauf ist durchgehend.','',
           'Taker kostet 0,07 % pro Seite inklusive angenommener Slippage. Maker kostet 0,02 % beim Einstieg und verlangt Durchhandel unter das Limit 0,05 % unter dem letzten Schluss. Queue verlangt zusätzlich 0,05 % Durchhandel. Bei sofort ausführbarem Limit am Open verfällt die Order, sonst spätestens nach 15 Minuten. Beide Modelle simulieren volle Ausführungen. Historische Orderbücher, Tickgrößen, Teilfüllungen und Latenz fehlen.','',
           'Alle Ausstiege erfolgen als Taker, spätestens nach 32 Kerzen ab Auftrag. Trail aktiviert ab +3 % auf Schlusskursbasis und verkauft nach 1 % Rücklauf vom höchsten Schluss zum nächsten Open. Volumenfilter bei mindestens 100.000 USDT in der Signalkerze und 10 Mio. USDT in den letzten 96 Kerzen inklusive Signal. Reale Spread- und Tiefenfilter sind nur im Vorwärtstest möglich.','',
           'Netto inklusive offener Positionen nach Ausstiegskosten und Funding ab dem ersten Termin nach Einstieg bis einschließlich Ausstieg, jeweils zum Open angenähert. Stress verdoppelt Handelskosten bei gleichen Ausführungen. DD misst den maximalen Rückgang in Prozent auf Viertelstundenschlüssen. Ohne Top 3 entfernt die größten positiven Abschlüsse ohne Neubelegung. Zahlen in USDT.','',
           f"Rangquelle {meta['source']} · {meta['universe_size']} geprüfte Kontrakte · {meta['rank_errors']} Fehler in den Rangdaten · {len(meta['markets'])} Märkte mit Intraday-Daten. Berücksichtigt werden USDT-Kontrakte mit ASCII-Symbol, vollständigem Vormonatsumsatz und näherungsweisem Ausschluss von Indizes, stabilen und gedeckten Werten. Die Ersatzliste bei fehlendem Archivindex ist rückblickend ausgewählt.",'',
           'Die statische Auswahl vom 21.12.2026 ist rückblickend und hat eine Veraltungswarnung. Der zweite Korb verwendet Vormonatsvolumen im verfügbaren Archiv. Unvollständige Historien, fehlendes Funding und Ausschlüsse im geplanten Haltefenster können beide Vergleiche verzerren. Fehlende Monate und Lücken werden nicht aufgefüllt. Die Auswahl der stärksten Variante unter vielen Versuchen ist explorativ.','']
    for group,title in [('static50','Statische Top 50'),('volume100','Monatliche Volumenrangliste bis Rang 100')]:
        lines+=['## '+title,'','| Einstieg | Volumen | Exit | Fills | Netto 24 M | Stress | DD % | Ohne Top 3 | Jahr 1 | Jahr 2 |',
                '|---|---|---|---:|---:|---:|---:|---:|---:|---:|']
        for r in rows:
            if r['window']=='24m' and r['group']==group:
                years=[x['net'] for x in rows if x['window']!='24m' and all(
                    x[k]==r[k] for k in ('group','execution','volume','exit'))]
                lines.append('| {execution} | {volume} | {exit} | {fills} | {net:+.2f} | {stress:+.2f} | {dd:.2f} | {without3:+.2f} | {:+.2f} | {:+.2f} |'.format(*years,**r))
        lines+=['']
    lines+=['## Monatliche Datenabdeckung','','Je Monat mit mindestens einer Kerze / mit vollständigen Kerzen / ausgewählt. Funding separat geprüft.','',
            '| Monat | Top 50 | Volumen |','|---|---|---|']
    for a,b in zip(coverage[:24],coverage[24:]):
        lines.append('| '+a['month']+' | '+' | '.join('{any}/{full}/{ranked}'.format(**x) for x in (a,b))+' |')
    return '\n'.join(lines)+'\n'


def main(folder,out):
    meta,data,signals=load(folder)
    rows,coverage=study(meta,data,signals)
    out.mkdir(exist_ok=True,parents=True)
    for name,records in [('results',rows),('coverage',coverage)]:
        with (out/(name+'.csv')).open('w',newline='') as f:
            writer=csv.DictWriter(f, fieldnames=list(records[0]), lineterminator='\n')
            writer.writeheader()
            for row in records:
                writer.writerow({k:round(v,5) if type(v)==float else v for k,v in row.items()})
    (out/'RESULTS.md').write_text(report(rows,coverage,meta))


if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
