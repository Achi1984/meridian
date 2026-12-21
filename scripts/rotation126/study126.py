"""Exploratory daily portfolios, 1,000 USDT each, no execution."""
import csv,json,sys
from pathlib import Path
from collections import Counter
from statistics import median
from fetch126 import CORE,START,END,DAY,dt
from model126 import indicator,breakout,allow
HOUR=3600000
COST=.001
RULES='long short both switch bull early fear rotation season early_bull'.split()

def charges(rates,t):
    # Entry just after UTC funding. Exit just after the funding at t + 24h.
    last=t
    rate=0.
    for j in range(1,25):
        at=t+j*HOUR
        if at in rates:
            step,r=rates[at]
            if at-last!=step*HOUR: return None
            last=at
            rate+=r
    return rate if last==t+DAY else None

def write(path,rows):
    with open(path,'w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def simulate(rule,hold,bars,pay,signals,phases,start=START,end=END,protect=False,weight=.2):
    net=fees=funding=peak=dd=0.
    trades=[]
    held={}
    gaps=set()
    year={}
    path=[]
    halted=False
    pauses=0
    for t in range(start,end,DAY):
        year.setdefault(dt(t).year,net)
        for c,(side,at,entry,q,pnl) in sorted(held.items()):
            o=bars[c][t][0]
            r=pay[c].get(t-DAY)
            if r is None:
                gaps.add((c,t-DAY))
                r=0.
            cost=side*q*bars[c][t-DAY][0]*r
            funding+=cost
            delta=side*q*(o-bars[c][t-DAY][0])-cost
            net+=delta
            pnl+=delta
            held[c]=(side,at,entry,q,pnl)
            if t==at+hold*DAY or t==end-DAY:
                fee=q*o*COST
                fees+=fee
                net-=fee
                trades.append(dict(rule=rule,days=hold,coin=c,side=side,start=str(dt(at).date()),exit=str(dt(t).date()),net=pnl-fee))
                del held[c]
        liquidation=net-sum(q*bars[c][t][0]*COST for c,(_,_,_,q,_) in held.items())
        pause=False
        if protect and held:
            halted=liquidation<=.85*(1000+peak)-1000
            pause=bool(path and liquidation<=.97*(1000+path[-1])-1000)
            if halted or pause:
                pauses+=int(pause)
                for c,(side,at,entry,q,pnl) in sorted(held.items()):
                    fee=q*bars[c][t][0]*COST
                    net-=fee
                    fees+=fee
                    trades.append(dict(rule=rule,days=hold,coin=c,side=side,start=str(dt(at).date()),exit=str(dt(t).date()),net=pnl-fee))
                    del held[c]
        elif protect:
            halted=halted or liquidation<=.85*(1000+peak)-1000
            pause=bool(path and liquidation<=.97*(1000+path[-1])-1000)
            pauses+=int(pause)
        if not (pause or halted) and start<t and t+hold*DAY<end and net>-1000:
            b=phases[t-DAY]
            for _,c,side in signals.get(t-DAY,[]):
                if len(held)>=3: break
                if c in held or not allow(rule,b,side): continue
                price=bars[c][t][0]
                amount=min(1000.,1000+net)*weight
                fee=amount*COST
                if protect and liquidation-2*fee <= max(.85*(1000+peak),.97*(1000+path[-1]))-1000:
                    continue
                liquidation-=2*fee
                fees+=fee
                net-=fee
                held[c]=(side,t,price,amount/price,-fee)
        mark=net-sum(q*bars[c][t][0]*COST for c,(_,_,_,q,_) in held.items())
        peak=max(peak,mark)
        dd=max(dd,100*(peak-mark)/(1000+peak))
        path.append(mark)
    if held or abs(sum(x['net'] for x in trades)-net)>1e-6: raise ValueError('ledger')
    annual=[round(b-a,2) for a,b in zip(year.values(),list(year.values())[1:]+[net])]
    return dict(rule=rule,days=hold,n=len(trades),net=round(net,2),fees=round(fees,2),funding=round(funding,2),
                stress=round(net-fees,2),dd=round(dd,2),missing=len(gaps),
                ex3=round(net-sum(sorted([x['net'] for x in trades if x['net']>0],reverse=True)[:3]),2),
                last12=round(net-path[-366],2) if len(path)>365 else None,annual=annual,halted=halted,pauses=pauses),trades

def run(root,out):
    out.mkdir(exist_ok=True)
    def read(name): return json.loads((root/(name+'.json')).read_text())
    def ints(x): return {int(t):v for t,v in x.items()}
    caps=ints(read('caps'))
    bars={c:ints(a) for c,a in read('bars').items()}
    for c,part in read('repair')['bars'].items():
        for d,row in ints(part).items():
            if d in bars[c] or d%DAY or len(row)!=5 or min(row)<=0: raise ValueError('invalid repair')
            bars[c][d]=row
    rates={c:ints(a) for c,a in read('rates').items()}
    mood=ints(read('mood'))
    days=range(START,END,DAY)
    closes={c:{t:r[3] for t,r in a.items()} for c,a in bars.items()}
    coverage=[dict(coin=c,missing=sum(t not in bars[c] for t in days)) for c in CORE]
    write(out/'coverage.csv',coverage)
    full=[r['coin'] for r in coverage if not r['missing'] and r['coin']!='BTC']
    if len(full)<6: raise ValueError(coverage)
    pay={c:{t:charges(rates[c],t) for t in days} for c in full}
    phases={}
    signals={}
    for t in days:
        phases[t]=indicator(closes,caps,mood,t,phases.get(t-DAY),phases.get(t-7*DAY))
        signals[t]=sorted((-bars[c][t-DAY][4],c,d) for c in full if (d:=breakout(bars[c],t)))
    write(out/'phases.csv',[dict(date=str(dt(t).date()),**v) for t,v in phases.items()])
    rows=[]
    alltrades=[]
    protected=[]
    smaller=[]
    for h in (3,7,14):
        for r in RULES:
            row,trades=simulate(r,h,bars,pay,signals,phases)
            rows.append(row)
            protected.append(simulate(r,h,bars,pay,signals,phases,protect=True)[0])
            alltrades.extend(trades)
            for w in (.05,.1):
                small,_=simulate(r,h,bars,pay,signals,phases,protect=True,weight=w)
                smaller.append(dict(weight=w,**small))
    write(out/'protected.csv',protected)
    write(out/'sizing.csv',smaller)
    write(out/'summary.csv',rows)
    write(out/'trades.csv',alltrades)
    counts=Counter(b['phase'] for b in phases.values())
    lines=['# Meridian · Erholung und Marktwechsel','',
           '1. Dezember 2021 bis 30. November 2026 UTC · Binance USD-M · Start je 1.000 USDT','',
           f"{counts['bull']} bullische, {counts['bear']} bärische, {counts['neutral']} neutrale und {counts['unknown']} unklare Tage. Frühwarnung an {sum(x['watch'] for x in phases.values())} Tagen.",'',
           f"Fear & Greed verfügbar für {sum(x['fear'] is not None for x in phases.values())} von {len(phases)} Tagen. Ohne Wert bleibt die Regel fear inaktiv. Doppelte Kosten betreffen Gebühren und Ausführung bei unverändertem Funding.",'',
           '## Was folgte auf die erste Warnung?','',
           'Nur das erste Signal pro 30 Tagen mit vollständigem Nachlauf. Veränderung zwischen Schlusskursen über 30 Tage, ohne Handelskosten. Altcoins als Median des festen Testkorbs.','',
           '| Warnung | BTC % | Altcoins % |','|---|---:|---:|']
    last=0
    outcomes=[]
    for t,b in phases.items():
        if not b['watch'] or t-last<30*DAY or t+29*DAY>=END: continue
        def ret(c): return 100*(closes[c][t+29*DAY]/closes[c][t-DAY]-1)
        last=t
        outcomes.append(median(ret(c) for c in full))
        lines.append(f"| {dt(t):%Y-%m-%d} | {ret('BTC'):+.2f} | {outcomes[-1]:+.2f} |")
    lines+=['',f"Positiver Altcoin-Median in {sum(x>0 for x in outcomes)} von {len(outcomes)} Fällen.",'',
            '## Vergleich nach Kosten','',
            '| Regel | Tage | Trades | Netto | Doppelte Kosten | Ohne beste 3 | DD % | Letzte 12 Monate | Funding-Lücken |','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for x in rows:
        lines.append('| {rule} | {days} | {n} | {net:+.2f} | {stress:+.2f} | {ex3:+.2f} | {dd:.2f} | {last12:+.2f} | {missing} |'.format(**x))
    lines+=['','## Zusätzliche Kontogrenzen am Tageswechsel','',
            'Am UTC-Tageswechsel ab 3 % Tagesverlust schließen und bis zum nächsten Tag pausieren, bei 15 % vom Hoch dauerhaft stoppen. Die Messung erfolgt täglich. Intraday-Verluste können größer sein.','',
            '| Regel | Tage | Trades | Netto | DD % | Dauerstopp |','|---|---:|---:|---:|---:|---|']
    for x in protected:
        lines.append('| {rule} | {days} | {n} | {net:+.2f} | {dd:.2f} | {halted} |'.format(**x))
    lines+=['','## Kleinere Positionen mit denselben Tagesgrenzen','',
            'Nach Einsicht in die ersten Ergebnisse ergänzt. Die Zahlen sind explorativ. [Alle 60 Kombinationen](sizing.csv).','',
            '| Regel | Tage | Anteil | Trades | Netto | Doppelte Kosten | Ohne beste 3 | DD % | Dauerstopp |','|---|---:|---:|---:|---:|---:|---:|---:|---|']
    for x in smaller:
        if x['days']==14 and x['rule'] in ('switch','bull','early_bull','early'):
            lines.append('| {rule} | {days} | {weight:.0%} | {n} | {net:+.2f} | {stress:+.2f} | {ex3:+.2f} | {dd:.2f} | {halted} |'.format(**x))
    lines+=['','Testkorb mit durchgängigen Tageskursen · '+', '.join(full),'',
            'Das Barometer verwendet historische Monatskörbe, die Handelssimulation eine feste Auswahl langjähriger Kontrakte. Diese Auswahl begünstigt Überlebende. Funding-Lücken werden mit null nur zur Diagnose ausgewiesen. Keine Freigabe.','',
            '[Methodik](https://github.com/Achi1984/meridian/blob/main/scripts/rotation126/README.md) · [Kosten](summary.csv) · [Abdeckung](coverage.csv)']
    (out/'Study.md').write_text('\n'.join(lines)+'\n')

if __name__=='__main__': run(Path(sys.argv[1]),Path(sys.argv[2]))
