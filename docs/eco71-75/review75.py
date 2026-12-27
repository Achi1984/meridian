"""Offline-only. Separate asset units and alternative books."""
import csv,json,sys
from datetime import datetime,timezone
from decimal import Decimal as D
from pathlib import Path
from verify72 import ROOT,check,run,near
def read(name):return json.loads((ROOT/name).read_bytes(),parse_float=D)
def current(k):return read('current75/'+k+'.json')
def stamp(v):
    if v>10**11:v=v/1000
    check(0<v<1798758000,'time')
    return datetime.fromtimestamp(float(v),timezone.utc).strftime('%Y-%m-%d %H:%M')
def fmt(x):
    if x==None:return ''
    if isinstance(x,D):return f'{x:.6f}'.replace('.',',')
    return str(x)
def build():
    rows=[]
    def add(group,name,t,unit,closed,opened,net,fee,fund,note,real=None,cap=None,stress=None,src=''):
        rows.append([group,name,t,unit,closed,opened,real,net,fee,fund,cap,stress,note,src])
    v=run()
    a=current('report')
    check(not a['capture_failed'] and len(a['accounts'])==25,'scope')
    for b,r in zip(a['accounts'],v['rows'],strict=True):
        check(b['branch']==r['branch'],'key')
        n=b['branch']
        note='Journalabgleich' if r['provenance']=='matched_extract' else 'Kontobericht'
        if n.startswith('v12-algo'):note+=' · Modellpreis vor Aufruf'
        if n in ('mr-paper-mr08','mr-paper-mr09'):note+=' · MR08/09 überschneiden sich'
        add('01 Paper' if b['role']=='paper' else '02 Vorwärtstest',n,stamp(b['observed_ms']),'USDT',
            b['closed'],b['open'],b['total_net_usdt'],r['fees'],r['funding_cashflow'],note,
            b['realized_net_usdt'],b['initial_usdt'],b['stress_total_usdt'],b['source_blob_sha'])
    for role,which in [('paper','01'),('forward','02'),('all','0')]:
        sub=[r for r in rows if r[0].startswith(which)]
        for idx,key in [(6,'realized'),(7,'marked'),(8,'fees'),(9,'funding_cashflow')]:
            check(near(sum(r[idx] for r in sub),v[role][key]),key)
    for x in read('extra75.json'):
        add(x['Gruppe'],x['Konto'],x['Datenstand UTC'],x['Einheit'],x['Abschlüsse'],x['Offen'],x['Netto'],
            x['Kosten laut Quelle'],x['Funding laut Quelle'],x['Hinweise'],None,x['Startkapital'],x['Stress netto'],x['Quelle'])
    p=current('portfolio')
    for name,b in p['comparisons'].items():
        add('20 Portfolio Schatten',name,stamp(b['next']),'USDT',b['closed'],len(b['positions']),b['equity']-b['initial'],
          b['equity_cost'],-b['funding'],'Alternativrechnung',b['net'],b['initial'],b['stress'],'v12-portfolio-5000/state.json')
    l=current('ls')
    for k,b in l['accounts'].items():
        tr=b['trades']
        sums=lambda key:sum(t[key] for t in tr)
        if not b['open']:check(near(sums('net'),b['equity']-1000),'LS')
        add('21 LS',k,stamp(l['until']),'USDT',len(tr),b['open'],b['equity']-1000,sums('fees'),sums('funding'),
            'Gebühren und Funding der Abschlüsse laut Journal · 2 bp modellierte Slippage',sums('net'),1000,None,'v12-data/output/forward.json')
    fib=current('fib-demo')
    for k in ('4H','1H','30m','15m'):
        tr=[t for t in fib['paper'] if t['frame']==k and t['state']=='closed']
        fee=net=D(0)
        for t in tr:
            e,x=D(t['entry']),D(t['exit'])
            cost=(e+x)*D('.0001')*D('.0005')
            check(near((x-e)*D('.0001')*(1 if t['side']=='buy' else -1)-cost,D(t['net'])),'fib')
            fee+=cost
            net+=D(t['net'])
        add('22 Fib',k,stamp(fib['asOf']),'USD',len(tr),None,None,fee,None,'0,0001 BTC je Modellposition',net,src='fib-demo.json')
    rank=current('top100-runner-rank-comparison')
    for k in ('top50','top100'):
        b=rank[k]
        add('23 Rangvergleich',k,stamp(rank['asOf']),'USDT',b['closed'],int(bool(b['openEventId'])),None,None,None,
            '20 bp je Seite · Einzelslot',D(b['realizedNetUSDT']),100,src='top100-runner-rank-comparison.json')
    inter=current('btc-intermarket-paper')
    s=inter['summary']
    for k,n in [('baselineAllNet',s['closedBaseline']),('pairedFilterNet',s['paired']-s['filteredOut'])]:
        add('24 Intermarket',k,stamp(inter['lastCheckedAt']),'USDT',n,0,None,None,None,'Kostenabdeckung offen',s[k],src='btc-intermarket-paper.json')
    neon=current('neon')[0]
    for k in ('Control','OI','Adaptive'):
        check('| '+k+' | 1000.00 | +0.00 | 0 | frei |' in neon['prefix'],'M19')
        add('25 ALGO M19',k,neon['checked_at'],'USDT',0,0,0,None,None,'Keine Abschlüsse',0,1000,src='Neon · algo_paper')
    cub=current('cub')
    trades=cub['trades']
    check(all(t['demo'] and t['fees']==0 and t['closedAt'][:7]=='2026-12' for t in trades),'demo')
    check(len(trades)==cub['summary']['closedTrades'] and round(sum(t['realizedPnl'] for t in trades),2)==cub['summary']['netResult'],'demo total')
    check({t['agentId'] for t in trades}<={x['id'] for x in cub['tasks']},'agent')
    for bot in cub['tasks']:
        tr=[t for t in trades if t['agentId']==bot['id']]
        add('26 Cubrik Demo',bot['name'],cub['summary']['readAt']+' Wien','USD',len(tr),None,None,0 if tr else None,None,
            bot['status']+' · nur geschlossene Trades, Gebühren laut Export',sum(t['realizedPnl'] for t in tr) if tr else None,src='Cubrik Demo')
    for b in current('older'):
        add('27 Archiv · '+b['Gruppe'],b['Konto'],b['Stand']+' Wien',b['Währung'],b['Abschlüsse'],b['Offen'],b['Ergebnis'],
            b['Handelskosten'],b['Funding_erhalten'],'Nur Altstand · '+b['Hinweis'],None,b['Kapital'],b['Stress_2x'],b['Quelle'])
    check(len(rows)==len(set((r[0],r[1]) for r in rows))==116,'inventory')
    return rows
header='Gruppe|Konto|Stand UTC außer markiert|Einheit|Zu|Offen|Realisiert|Netto laut Modell|Kosten|Funding|Start oder Referenz|Stress|Hinweise|Quelle'.split('|')
if __name__=='__main__':
    with open(sys.argv[1],'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(header)
        w.writerows([[fmt(x) for x in row] for row in build()])
