"""Prespecified research grid. No account or order interface."""
from datetime import datetime, timezone
from pathlib import Path
import json,sys
from sim114 import (load,select,correlations,simulate,START,BAR,FIRST,MID,LAST,MONTHS)
from cause114 import report,write

ROOT=Path(__file__).parent
GROUPS={'volume100':'Umsatz Top 100','cap50':'Marktkapitalisierung Top 50',
        'old':'Kapitalisierung · ab 365 Tagen','young':'Kapitalisierung · unter 365 Tagen',
        'both':'Schnittmenge beider Listen','established':'Schnittmenge · ab 365 Tagen'}


def groups(members,vol,t):
    now=datetime.fromtimestamp(t/1000,timezone.utc).date()
    age={c:(now-datetime.strptime(row[2],'%Y-%m-%d').date()).days for c,row in members.items()}
    if min(age.values())<0: raise ValueError('listing in future')
    cap=set(members)
    old={c for c,a in age.items() if a>=365}
    return dict(volume100=set(vol),cap50=cap,old=old,young=cap-old,both=cap&set(vol),
                established=old&set(vol))


def panels(data,meta):
    caps=json.loads((ROOT/'cap50.json').read_text())
    ranks=json.loads((ROOT.parent/'lab108/ranks.json').read_text())
    if meta['rankings']!=ranks: raise ValueError('volume snapshot differs')
    result={k:[] for k in GROUPS}
    coverage=[]
    identities={}
    for i,j in zip(MONTHS,MONTHS[1:]+[LAST]):
        t=START+i*BAR
        key=str(t)
        x=caps[key]
        if datetime.strptime(x['date'],'%Y%m%d').replace(tzinfo=timezone.utc).timestamp()*1000+86400000>=t:
            raise ValueError('rank not known')
        for coin,(_,slug,added,mc) in x['members'].items():
            if not mc>0 or identities.setdefault(coin,slug)!=slug or added.replace('-','')>x['date']:
                raise ValueError('inconsistent identity or capitalization '+coin)
        g=groups(x['members'],ranks[key],t)
        if len(g['volume100'])!=100 or len(g['cap50'])!=50:
            raise ValueError('incomplete rank')
        for name,coins in g.items():
            present=coins.intersection(data)
            active={c for c in present if any(data[c][0][i:j])}
            full=sum(0. not in data[c][0][i:j] for c in active)
            result[name].append((i,j,present))
            coverage.append(dict(month=key,snapshot=x['date'],group=name,ranked=len(coins),
                                 available=len(active),full=full,missing=' '.join(sorted(coins-active))))
    return result,coverage


def study(folder,out):
    out.mkdir(exist_ok=True,parents=True)
    meta,data,all_signals=load(folder)
    periods,coverage=panels(data,meta)
    write(out/'coverage.csv',coverage)
    corr=correlations(data)
    rows=[]
    for name,p in periods.items():
        signals=select(all_signals,p)
        if name=='volume100':
            print(report(data,signals,out),flush=True)
        for side in ('long','short'):
            for method in ('maker','taker','queue'):
                for risk in ('fixed','adaptive','wall'):
                    for window,start,end in [('24m',FIRST,LAST),('first',FIRST,MID),('last',MID,LAST)]:
                        ledger=[]
                        r=simulate(data,signals,corr,start,end,method,side,risk,ledger=ledger)
                        rows.append(dict(group=name,window=window,side=side,method=method,risk=risk,
                                         gross=r['net']+r['funding']+r['cost'],**r))
                    if method=='maker':
                        r=simulate(data,signals,corr,FIRST,LAST,method,side,risk,causal=True)
                        rows.append(dict(group=name,window='gap',side=side,method=method,risk=risk,
                                         gross=r['net']+r['funding']+r['cost'],**r))
        print(name,len(rows),flush=True)
        write(out/'results.csv',rows)
    summary(rows,coverage,out)


def summary(rows,coverage,out):
    lines=['# V12.109–114 · 24 Monate Long und Short','',
        '[Verlustanalyse](causes.md) · [Vergleiche](results.csv) · [Abdeckung](coverage.csv) · [Methode](README.md) · [Abgleich der zehn Bilder](DESK.md)','',
        'Binance USD-M vom 01.12.2024 bis 30.11.2026 UTC. Je Szenario 5.000 USDT, keine Wiederauffüllung. Positive Fundingbeiträge sind Gutschriften. Netto enthält offene Positionen abzüglich Ausstiegskosten. Stress verdoppelt Gebühren und modellierte Slippage bei gleichen Stückzahlen. Negative Stresswerte unter −5.000 sind rechnerische Belastungen, keine handelbaren Kontostände.','',
        'DD ist der maximale Rückgang in Prozent auf Viertelstundenschlüssen. Die beiden Jahre starten jeweils separat bei 5.000. Die Spalte Sperre zeigt eine dauerhafte Unterbrechung des Handels. Auch bei einer frühen Sperre bleibt das Konto bis zum Ende in der Tabelle. Der Zeitraum ist mehrfach ausgewertet und kein unabhängiger Zukunftstest.','']
    for name,label in GROUPS.items():
        c=[x['available'] for x in coverage if x['group']==name]
        lines+=['## '+label,'',f'Je Monat {min(c)} bis {max(c)} Märkte mit mindestens einer verfügbaren Kerze.','',
                '| Seite | Einstieg | Risiko | Fills | Netto | Stress | DD % | Kurs | Kosten | Funding | Jahr 1 | Jahr 2 | Sperre |',
                '|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|']
        for r in rows:
            if r['window']!='24m' or r['group']!=name: continue
            ys=[x['net'] for x in rows if x['window'] in ('first','last') and all(x[k]==r[k] for k in ('group','method','side','risk'))]
            lines.append('| {side} | {method} | {risk} | {fills} | {net:+.2f} | {stress:+.2f} | {dd:.2f} | {gross:+.2f} | {cost:.2f} | {:+.2f} | {:+.2f} | {:+.2f} | {} |'.format(-r['funding'],*ys,'ja' if r['halted'] else '–',**r))
        lines+=['']
    (out/'RESULTS.md').write_text('\n'.join(lines)+'\n')

if __name__=='__main__':
    study(Path(sys.argv[1]),Path(sys.argv[2]))
