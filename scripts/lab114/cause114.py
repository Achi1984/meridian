"""V12.109. Ledger reconciliation and a separate, paired event study."""
from collections import defaultdict
import csv
from datetime import datetime, timezone
from math import fsum, isclose
from pathlib import Path

from replay108 import START, FIRST, LAST, MID, BAR, FEE, HOLD, DEPTH, correlations


def iso(i):
    return datetime.fromtimestamp((START+i*BAR)/1000,timezone.utc).strftime('%Y-%m-%d %H:%M')


def write(path, rows):
    with path.open('w', newline='') as f:
        writer=csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in row.items()})


def paired(data,signals,start=FIRST,end=LAST,hold=HOLD):
    """Equal notional, same liquid signal and time. No portfolio allocation."""
    groups=defaultdict(list)
    excluded=0
    for i,requests in signals.items():
        if not start<=i<end:
            continue
        j=i+hold
        for row in requests:
            _,coin,liquid=row[:3]
            if not liquid:
                continue
            op,cl,lo,rates,gaps,hi=data[coin][:6]
            if j>=end or 0. in op[i:j+1] or any(i<g<=j for g in gaps):
                excluded+=1
                continue
            # 100 USDT notional per side, either taker buys or sells at the same Open.
            qty=100./op[i]
            gross=(op[j]-op[i])*qty
            cost=FEE*(100.+op[j]*qty)
            funding=fsum(qty*op[t]*rates.get(t,0.) for t in range(i+1,j+1))
            long=gross-cost-funding
            short=-gross-cost+funding
            move=hi[i-1]/op[i-4]-1.
            severity='2–<5 %' if move<.05 else '5–<10 %' if move<.10 else '≥10 %'
            limit=cl[i-1]*(1-DEPTH)
            fill='Durchhandel' if op[i]>limit>lo[i] else 'kein Durchhandel oder sofort ausführbar'
            year='Jahr 1' if i<MID else 'Jahr 2'
            item=(gross,cost,funding,long,short)
            for label in ('Alle',year,severity,fill):
                groups[label].append(item)
    rows=[]
    for label,items in sorted(groups.items()):
        g,c,f,l,s=zip(*items)
        n=len(items)
        rows.append(dict(group=label,n=n,gross_long=fsum(g)/n,cost=fsum(c)/n,
             funding_paid_long=fsum(f)/n,net_long=fsum(l)/n,net_short=fsum(s)/n,
             long_win_pct=100*sum(v>0 for v in l)/n,short_win_pct=100*sum(v>0 for v in s)/n,
             worst_short=min(s),best_short=max(s)))
    return rows,excluded


def decompose(ledger):
    groups=defaultdict(list)
    for t in ledger:
        if not isclose(t['gross']-t['cost']-t['funding'],t['net'],abs_tol=1e-7):
            raise ValueError('trade accounting discrepancy')
        for pair in [('all','Alle'),('coin',t['coin']),('month',iso(t['exit_i'])[:7])]:
            groups[pair].append(t)
    rows=[]
    for (group,key),ts in sorted(groups.items()):
        row=dict(group=group,key=key,n=len(ts),winners=sum(t['net']>0 for t in ts))
        row.update({k:fsum(t[k] for t in ts) for k in ('gross','cost','funding','net')})
        row['losses']=fsum(t['net'] for t in ts if t['net']<0)
        rows.append(row)
    return rows


def report(data,signals,out):
    from sim114 import simulate
    out=Path(out)
    out.mkdir(exist_ok=True,parents=True)
    ledger=[]
    r=simulate(data,signals,correlations(data),FIRST,LAST,'maker','long','fixed',ledger=ledger)
    rows=decompose(ledger)
    total=next(x for x in rows if x['group']=='all')
    baseline=Path(__file__).resolve().parents[1]/'lab108'/'results.csv'
    with baseline.open() as f:
        prior=next(x for x in csv.DictReader(f) if (x['group'],x['window'],x['execution'],
                   x['volume'],x['exit'])==('volume100','24m','maker','on','fixed'))
    if (r['open'] or r['n']!=total['n'] or r['n']!=int(prior['n']) or
        any(not isclose(total[k],r[k],abs_tol=1e-6) or
            not isclose(total[k],float(prior[k]),abs_tol=6e-6) for k in ('net','cost','funding'))):
        raise ValueError('unreconciled V12.108 control')
    write(out/'causes.csv',rows)
    pairs,excluded=paired(data,signals)
    write(out/'pairs.csv',pairs)
    by_time=defaultdict(list)
    for t in ledger:
        by_time[t['exit_i']].append(t['net'])
    milestones={}
    balance=5000.
    for i in sorted(by_time):
        balance+=fsum(by_time[i])
        for threshold in (2500,500,1):
            if balance<threshold:
                milestones.setdefault(threshold,iso(i))
    coins=sorted((x for x in rows if x['group']=='coin'),key=lambda x:x['net'])
    months=[x for x in rows if x['group']=='month']
    drag=-fsum(x['net'] for x in coins if x['net']<0)
    share=-100*fsum(min(0,x['net']) for x in coins[:5])/drag if drag else 0
    lines=['# V12.109 · Wo die Verluste entstehen','',
        'Binance USD-M, 01.12.2024 bis 30.11.2026 UTC. Kontrolle der V12.108 mit monatlicher Umsatz-Top-100, Long, Maker, Umsatzfilter und festem Ausstieg. Die Summe aller Abschlüsse stimmt mit dem früheren Lauf überein. Alle Beträge in USDT.','',
        f"{total['n']} Abschlüsse, davon {total['winners']} positiv. Kursbeitrag {total['gross']:+.2f}, Handelskosten −{total['cost']:.2f}, Fundingbeitrag {-total['funding']:+.2f}. Netto {total['net']:+.2f}. Der Kursbeitrag allein hätte bei gleichen Positionen das Startkapital um {-100*total['gross']/5000:.2f} % verringert.",'',
        'Erstmals unter der jeweiligen Schwelle nach realisierten Abschlüssen, offene Positionen unbewertet. UTC.','']
    for k in (2500,500,1):
        lines.append(f"- Unter {k} USDT · {milestones.get(k,'nicht erreicht')}")
    lines+=['',f"Letzter Abschluss {iso(max(by_time))} UTC. {r['cash_blocked']} Signale wurden wegen Kapazität oder fehlenden Kapitals blockiert. Monate ohne Handel liefern keine zusätzliche Evidenz.",'',
            f"Die fünf schwächsten Coins erklären {share:.1f} % der Summe aller negativen Coin-Salden. Die Werte hängen auch von Positionsgröße und zeitlicher Reihenfolge ab.",'']
    for title,part in [('Schwächste Coins',coins[:5]),('Abschlussmonate',months)]:
        lines+=['## '+title,'','| Gruppe | Anzahl | Kurs | Kosten | Fundingbeitrag | Netto |',
                '|---|---:|---:|---:|---:|---:|']
        for x in part:
            lines.append(f"| {x['key']} | {x['n']} | {x['gross']:+.2f} | {x['cost']:.2f} | {-x['funding']:+.2f} | {x['net']:+.2f} |")
        lines+=['']
    lines+=['## Gegenprobe mit identischen Einstiegen','',
        f'Jedes liquide Signal wird unabhängig mit 100 USDT Long und 100 USDT Short bewertet. Beide Seiten nutzen Taker am gleichen Open, 32 Kerzen später denselben Ausstieg, jeweils 0,07 % pro Seite sowie entgegengesetztes Funding. {excluded} Fälle ohne vollständiges Fenster oder mit Datenlücken entfallen. Die Signale überlappen sich. Die Mittelwerte sind keine Portfoliorenditen und berücksichtigen keine Liquidationen.','',
        'Gruppen nach Einstiegsjahr, Hoch der Signalkerze relativ zur Eröffnung vier Kerzen vor dem Einstieg sowie nachträglich festgestellter Ausführbarkeit des Long-Limits. Letzteres dient nur zur Diagnose der Auswahl durch den Einstieg. Gruppen überschneiden sich.','',
        '| Gruppe | Signale | Long Ø netto | Short Ø netto | Short positiv | Schlechtester Short |',
        '|---|---:|---:|---:|---:|---:|']
    for x in pairs:
        lines.append(f"| {x['group']} | {x['n']} | {x['net_long']:+.4f} | {x['net_short']:+.4f} | {x['short_win_pct']:.2f} % | {x['worst_short']:+.2f} |")
    lines+=['','[Alle Coin- und Monatssalden](causes.csv) · [Gegenprobe](pairs.csv). In den CSV-Dateien ist positives Funding eine Zahlung der Long-Seite.']
    (out/'causes.md').write_text('\n'.join(lines)+'\n')
    return total
