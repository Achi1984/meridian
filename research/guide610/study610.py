"""Read-only Guide610 summaries."""
from datetime import datetime,timezone
from math import fsum
from collections import defaultdict
from prepare610 import ROOT,read
from study410 import table

def impact(removed,added):
    return (fsum(max(0,-r) for r in removed),fsum(max(0,r) for r in removed),
            fsum(added),fsum(added)-fsum(removed))


def gt(check=None):
    raw=read(ROOT/'guide560/changes.csv')
    for j,p in enumerate(('Alt','Transfer')):
        rows=[r for r in raw if r['panel']==p and r['action']!='veto']
        y=[r for r in rows if r['year']=='2026']
        top=max((r for r in y if r['action']=='remove'),key=lambda r:float(r['net']))
        groups=[('2026',y),('2024–25',[r for r in rows if r['year'] in ('2024','2025')])]
        for months,n,tag in [(6,2,'H'),(3,4,'Q')]:
            for i in range(n):
                groups.append((tag+str(i+1),[r for r in y if
                    (datetime.fromtimestamp(int(r['start']),timezone.utc).month-1)//months==i]))
        groups.extend([('ohneTop',[r for r in y if r!=top]),('ohne-'+top['coin'],[r for r in y if r['coin']!=top['coin']])])
        for i,(tag,g) in enumerate(groups):
            values=[]
            for field in ('net','stress'):
                rem,add=([float(r[field]) for r in g if r['action']==a] for a in ('remove','add'))
                result=impact(rem,add)
                if check:
                    check(rem,add,result)
                values.append(result)
            yield [f'GT{231+j*10+i}',p,tag,len(rem),len(add),*values[0],values[1][-1]]


def data():
    groups=defaultdict(list)
    for r in read('trades.csv'):
        for k in ('start','end','side','neutral','rising'):
            r[k]=int(r[k])
        for k in ('entry','exit','funding','size'):
            r[k]=float(r[k])
        for name in r['modes'].split('+'):
            groups[name].append(r)
    return groups


def measure(g,size='vol'):
    equity=top=1000.
    dd=0.
    values=[]
    costs=[]
    misses=makers=0
    last=0
    for r in sorted(g,key=lambda r:r['start']):
        assert last<=r['start'] and r['neutral']
        last=r['end']
        if r['kind']=='miss':
            misses+=1
            continue
        maker=r['kind']=='maker'
        makers+=maker
        amount=100 if size=='fixed' else r['size']*(.5 if size=='half' and r['rising'] else 1)
        e,x=r['entry'],r['exit']
        q=amount/e
        fee=q*((5 if maker else 11)*e+11*x)/10000
        v=q*(r['side']*(x-e)+r['funding'])-fee
        values.append(v)
        costs.append(fee)
        equity+=v
        top=max(top,equity)
        dd=max(dd,top-equity)
    net=fsum(values)
    cost=fsum(costs)
    stress=[v-c for v,c in zip(values,costs)]
    return [len(values),makers,misses,net+cost,cost,net,net-cost,dd,
            fsum(sorted(stress)[:-3]) if len(values)>3 else '-']


def lf():
    d=data()
    groups=[]
    for tag in ('Haupt','2024','2025','2026','Zusatz','23','D24','D25'):
        for k in ('all','neutral'):
            g=[r for r in d[k] if r['window']==tag or
               (tag=='Haupt' and len(r['window'])==4) or (tag=='Zusatz' and len(r['window'])!=4)]
            groups.append((tag,k,g))
    a,b=([r for r in d[k] if len(r['window'])==4] for k in ('all','neutral'))
    for side in (1,-1):
        groups.append(('Long' if side==1 else 'Short','neutral',[r for r in b if r['side']==side]))
    for tag,x,y in [('Neu',b,a),('Entfallen',a,b)]:
        starts={r['start'] for r in y}
        groups.append((tag,'Differenz',[r for r in x if r['start'] not in starts]))
    for i,(tag,k,g) in enumerate(groups):
        n,_,_,*v=measure(g)
        yield [f'LF{191+i}',tag,k,n,*v]


def pf():
    d=data()
    for j,name in enumerate(('Haupt','Zusatz')):
        for i,(label,k,s) in enumerate([('Fix','neutral','fixed'),('Vol','neutral','vol'),
                ('Limit','maker','vol'),('Mix','mix','vol'),('Halb','mix','half')]):
            g=[r for r in d[k] if (len(r['window'])==4)==(j==0)]
            yield [f'PF{141+j*5+i}',name,label,*measure(g,s)]


if __name__=='__main__':
    print('# Guide610 · Ergebnisse')
    table('Beitrag des 2-ATR-Filters in R','ID Gruppe Teil Raus Neu Vermieden Verpasst Folge Δ Δ2×',gt())
    table('WLD in USDT','ID Fenster Lauf N Brutto Kosten Netto 2× DD 2×ex3',lf())
    table('Ausführung in USDT','ID Fenster Regel N Maker Verpasst Brutto Kosten Netto 2× DD 2×ex3',pf())
    mix=data()['mix']
    table('Nachträgliche Aufteilung von PF145 und PF150','Fenster N Maker Verpasst Brutto Kosten Netto 2× DD 2×ex3',
          [[tag,*measure([r for r in mix if r['window']==tag],'half')]
           for tag in ('2024','2025','2026','23','D24','D25')])
